"""Codec MIDI Standard MIDI File (format 0/1) en pur Python.

Pas de dependance `mido` : lecture/écriture SMF, running status, meta
tempo / time signature / key signature / marker, note on/off appariees.
"""

from __future__ import annotations

import struct
from pathlib import Path

from anamu_pipeline.contracts.ports import Format, Media, PathLike
from anamu_pipeline.core import (
    ControlChange,
    KeySignatureEvent,
    Marker,
    Note,
    Score,
    TimeMap,
    Track,
)
from anamu_pipeline.core.events import TimeSignatureEvent
from anamu_pipeline.core.timemap import MeterEvent, TempoEvent
from anamu_pipeline.core.audio import AudioBuffer

MIDI_FORMAT = Format(name="midi", mime="audio/midi", extensions=(".mid", ".midi", ".smf"))

_META_TEXT = 0x01
_META_TRACK_NAME = 0x03
_META_MARKER = 0x06
_META_END = 0x2F
_META_TEMPO = 0x51
_META_TIMESIG = 0x58
_META_KEYSIG = 0x59


def _read_vlq(data: bytes, i: int) -> tuple[int, int]:
    value = 0
    for _ in range(4):
        if i >= len(data):
            raise ValueError("VLQ tronque")
        byte = data[i]
        i += 1
        value = (value << 7) | (byte & 0x7F)
        if not byte & 0x80:
            return value, i
    raise ValueError("VLQ trop long")


def _write_vlq(value: int) -> bytes:
    if value < 0:
        raise ValueError("VLQ negatif")
    out = [value & 0x7F]
    value >>= 7
    while value:
        out.append(0x80 | (value & 0x7F))
        value >>= 7
    return bytes(reversed(out))


class _RawEvent:
    __slots__ = ("tick", "data", "order")

    def __init__(self, tick: int, data: bytes, order: int) -> None:
        self.tick = tick
        self.data = data
        self.order = order


def _parse_track(raw: bytes) -> list[_RawEvent]:
    events: list[_RawEvent] = []
    i = 0
    tick = 0
    running: int | None = None
    order = 0
    n = len(raw)
    while i < n:
        delta, i = _read_vlq(raw, i)
        tick += delta
        if i >= n:
            raise ValueError("evenement tronque")
        status = raw[i]
        if status < 0x80:
            if running is None:
                raise ValueError("running status sans statut anterieur")
            status = running
            payload_start = i
        else:
            i += 1
            payload_start = i
            if status < 0xF0:
                running = status
            elif status in (0xF0, 0xF7):
                running = None
            else:
                running = None

        if status == 0xFF:
            if i >= n:
                raise ValueError("meta tronque")
            meta_type = raw[i]
            i += 1
            length, i = _read_vlq(raw, i)
            body = raw[i : i + length]
            i += length
            if len(body) != length:
                raise ValueError("corps meta tronque")
            data = bytes([0xFF, meta_type]) + _write_vlq(length) + body
            events.append(_RawEvent(tick, data, order))
            order += 1
            if meta_type == _META_END:
                break
        elif status in (0xF0, 0xF7):
            length, i = _read_vlq(raw, i)
            body = raw[i : i + length]
            i += length
            events.append(_RawEvent(tick, bytes([status]) + _write_vlq(length) + body, order))
            order += 1
        else:
            hi = status & 0xF0
            if hi in (0xC0, 0xD0):
                need = 1
            else:
                need = 2
            body = raw[i : i + need]
            if len(body) != need:
                raise ValueError("evenement canal tronque")
            i += need
            events.append(_RawEvent(tick, bytes([status]) + body, order))
            order += 1
    return events


def _iter_raw_tracks(data: bytes) -> list[list[_RawEvent]]:
    if len(data) < 14 or data[:4] != b"MThd":
        raise ValueError("pas un fichier MIDI (MThd absent)")
    (hlength,) = struct.unpack(">I", data[4:8])
    if hlength < 6:
        raise ValueError("en-tete MThd trop court")
    fmt, ntrks, division = struct.unpack(">HHH", data[8:14])
    if division & 0x8000:
        raise NotImplementedError("division SMPTE non supportee")
    if division == 0:
        raise ValueError("division MIDI nulle")
    i = 8 + hlength
    tracks: list[list[_RawEvent]] = []
    while i < len(data) and len(tracks) < ntrks:
        cid, body, i = _chunk(data, i)
        if cid != b"MTrk":
            continue
        tracks.append(_parse_track(body))
    return tracks


def _chunk(data: bytes, i: int) -> tuple[bytes, bytes, int]:
    if i + 8 > len(data):
        raise ValueError("chunk tronque")
    cid = data[i : i + 4]
    (length,) = struct.unpack(">I", data[i + 4 : i + 8])
    start = i + 8
    end = start + length
    if end > len(data):
        raise ValueError("corps de chunk tronque")
    return cid, data[start:end], end


def _header_division(data: bytes) -> int:
    (hlength,) = struct.unpack(">I", data[4:8])
    fmt, ntrks, division = struct.unpack(">HHH", data[8:14])
    if division & 0x8000:
        raise NotImplementedError("division SMPTE non supportee")
    return int(division)


class MidiCodec:
    """Adaptateur FormatCodec pour les fichiers SMF."""

    name = "midi"

    def sniff(self, path: PathLike) -> Format | None:
        p = Path(path)
        if not p.is_file():
            return None
        try:
            with open(p, "rb") as fh:
                head = fh.read(8)
        except OSError:
            return None
        if len(head) >= 8 and head[:4] == b"MThd":
            return MIDI_FORMAT
        return None

    def read(self, path: PathLike) -> Score:
        p = Path(path)
        data = p.read_bytes()
        tpb = _header_division(data)
        raw_tracks = _iter_raw_tracks(data)

        tempo_events: list[TempoEvent] = []
        meter_events: list[MeterEvent] = []
        tracks: list[Track] = []

        for raws in raw_tracks:
            name = ""
            program = 0
            used_channel = 0
            is_drum = False
            open_notes: dict[tuple[int, int], list[tuple[int, int]]] = {}
            notes: list[Note] = []
            others: list = []

            for ev in raws:
                d = ev.data
                if d[0] == 0xFF:
                    meta_type = d[1]
                    length, j = _read_vlq(d, 2)
                    body = d[j : j + length]
                    if meta_type == _META_TEMPO and length == 3:
                        usec = int.from_bytes(body, "big")
                        if usec > 0:
                            tempo_events.append(TempoEvent(ev.tick, 60_000_000.0 / usec))
                    elif meta_type == _META_TIMESIG and length >= 2:
                        num = body[0] if body[0] else 4
                        den = 1 << (body[1] if body[1] < 8 else 2)
                        meter_events.append(MeterEvent(ev.tick, num, den))
                    elif meta_type == _META_KEYSIG and length >= 2:
                        sf = struct.unpack("b", body[:1])[0]
                        mi = body[1]
                        others.append(
                            KeySignatureEvent(
                                tick=ev.tick,
                                sharps=max(-7, min(7, int(sf))),
                                mode="minor" if mi == 1 else "major",
                            )
                        )
                    elif meta_type == _META_MARKER and body:
                        others.append(Marker(tick=ev.tick, text=body.decode("utf-8", "replace")))
                    elif meta_type in (_META_TRACK_NAME, _META_TEXT) and body and not name:
                        name = body.decode("utf-8", "replace")
                    continue

                status = d[0]
                hi = status & 0xF0
                ch = status & 0x0F
                if hi == 0x90 and len(d) >= 3:
                    pitch, vel = d[1], d[2]
                    if vel > 0:
                        open_notes.setdefault((ch, pitch), []).append((ev.tick, vel))
                        used_channel = ch
                        if ch == 9:
                            is_drum = True
                    else:
                        stack = open_notes.get((ch, pitch))
                        if stack:
                            start, velocity = stack.pop(0)
                            notes.append(
                                Note(
                                    pitch=pitch,
                                    velocity=velocity,
                                    start_tick=start,
                                    duration_ticks=max(1, ev.tick - start),
                                    channel=ch,
                                )
                            )
                elif hi == 0x80 and len(d) >= 3:
                    pitch = d[1]
                    stack = open_notes.get((ch, pitch))
                    if stack:
                        start, velocity = stack.pop(0)
                        notes.append(
                            Note(
                                pitch=pitch,
                                velocity=velocity,
                                start_tick=start,
                                duration_ticks=max(1, ev.tick - start),
                                channel=ch,
                            )
                        )
                elif hi == 0xB0 and len(d) >= 3:
                    others.append(ControlChange(controller=d[1], value=d[2], tick=ev.tick, channel=ch))
                elif hi == 0xC0 and len(d) >= 2:
                    program = d[1]
                    used_channel = ch

            # notes restantes ouvertes : duree d'un battement par defaut
            for (ch, pitch), stack in open_notes.items():
                for start, velocity in stack:
                    notes.append(
                        Note(
                            pitch=pitch,
                            velocity=velocity,
                            start_tick=start,
                            duration_ticks=max(1, tpb),
                            channel=ch,
                        )
                    )

            events = tuple(notes) + tuple(others)
            if events or name:
                tracks.append(
                    Track(
                        name=name,
                        program=program,
                        channel=used_channel,
                        is_drum=is_drum,
                        events=events,
                    )
                )

        timemap = TimeMap(
            ticks_per_beat=tpb,
            tempo_events=tuple(tempo_events) if tempo_events else (TempoEvent(0, 120.0),),
            meter_events=tuple(meter_events) if meter_events else (MeterEvent(0, 4, 4),),
        )
        return Score(timemap=timemap, tracks=tuple(tracks))

    def write(self, model: Media, path: PathLike) -> None:
        if isinstance(model, AudioBuffer):
            raise TypeError("MidiCodec.write attend un Score")
        if not isinstance(model, Score):
            raise TypeError(f"attendu Score, recu {type(model).__name__}")
        p = Path(path)
        p.parent.mkdir(parents=True, exist_ok=True)

        tpb = model.timemap.ticks_per_beat
        tempo_raws = self._tempo_track(model.timemap)
        track_chunks = [self._encode_track(tempo_raws)]
        for track in model.tracks:
            track_chunks.append(self._encode_track(self._track_events(track)))

        header = b"MThd" + struct.pack(">IHHH", 6, 1, len(track_chunks), tpb)
        p.write_bytes(header + b"".join(track_chunks))

    # ------------------------------------------------------------------ #

    @staticmethod
    def _tempo_track(timemap: TimeMap) -> list[tuple[int, bytes]]:
        out: list[tuple[int, bytes]] = []
        for ev in timemap.meter_events:
            den_pow = {1: 0, 2: 1, 4: 2, 8: 3, 16: 4, 32: 5}[ev.denominator]
            body = bytes([ev.numerator, den_pow, 24, 8])
            out.append((ev.tick, bytes([0xFF, _META_TIMESIG]) + _write_vlq(4) + body))
        for ev in timemap.tempo_events:
            usec = int(round(60_000_000.0 / float(ev.bpm)))
            usec = max(1, min(usec, 0xFFFFFF))
            body = usec.to_bytes(3, "big")
            out.append((ev.tick, bytes([0xFF, _META_TEMPO]) + _write_vlq(3) + body))
        out.append((0, bytes([0xFF, _META_END]) + _write_vlq(0)))
        return out

    @staticmethod
    def _track_events(track: Track) -> list[tuple[int, bytes]]:
        out: list[tuple[int, bytes]] = []
        if track.name:
            body = track.name.encode("utf-8")
            out.append((0, bytes([0xFF, _META_TRACK_NAME]) + _write_vlq(len(body)) + body))
        ch = track.channel & 0x0F
        out.append((0, bytes([0xC0 | ch, track.program & 0x7F])))

        pairs: list[tuple[int, int, bytes]] = []  # (tick, order, data)
        for ev in track.events:
            if isinstance(ev, Note):
                pairs.append((ev.start_tick, 1, bytes([0x90 | (ev.channel & 0x0F), ev.pitch, ev.velocity])))
                pairs.append(
                    (
                        ev.end_tick,
                        0,
                        bytes([0x80 | (ev.channel & 0x0F), ev.pitch, 64]),
                    )
                )
            elif isinstance(ev, ControlChange):
                pairs.append(
                    (ev.tick, 2, bytes([0xB0 | (ev.channel & 0x0F), ev.controller, ev.value]))
                )
            elif isinstance(ev, KeySignatureEvent):
                sf = max(-7, min(7, ev.sharps))
                mi = 1 if ev.mode == "minor" else 0
                body = struct.pack("bB", sf, mi)
                pairs.append((ev.tick, 3, bytes([0xFF, _META_KEYSIG]) + _write_vlq(2) + body))
            elif isinstance(ev, Marker):
                body = ev.text.encode("utf-8")
                pairs.append((ev.tick, 3, bytes([0xFF, _META_MARKER]) + _write_vlq(len(body)) + body))
            elif isinstance(ev, TimeSignatureEvent):
                den_pow = {1: 0, 2: 1, 4: 2, 8: 3, 16: 4, 32: 5}[ev.denominator]
                body = bytes([ev.numerator, den_pow, 24, 8])
                pairs.append((ev.tick, 2, bytes([0xFF, _META_TIMESIG]) + _write_vlq(4) + body))

        pairs.sort(key=lambda x: (x[0], x[1]))
        for tick, _, data in pairs:
            out.append((tick, data))
        out.append((max((t for t, _ in out), default=0), bytes([0xFF, _META_END]) + _write_vlq(0)))
        return out

    @staticmethod
    def _encode_track(events: list[tuple[int, bytes]]) -> bytes:
        body = bytearray()
        last_tick = 0
        for tick, data in events:
            delta = max(0, tick - last_tick)
            body += _write_vlq(delta)
            body += data
            last_tick = tick
        return b"MTrk" + struct.pack(">I", len(body)) + bytes(body)


def read_midi(path: PathLike) -> Score:
    return MidiCodec().read(path)


def write_midi(path: PathLike, score: Score) -> None:
    MidiCodec().write(score, path)
