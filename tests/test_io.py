"""Tests IO : WAV, MIDI SMF, JSON Score, sniffing."""

from __future__ import annotations

import numpy as np
import pytest

from anamu.core import (
    ControlChange,
    KeySignatureEvent,
    Marker,
    Note,
    Score,
    TimeMap,
    Track,
)
from anamu.core.audio import AudioBuffer, AudioFormat
from anamu.io import (
    FormatSniffer,
    MidiCodec,
    ScoreJsonCodec,
    WavCodec,
    read_midi,
    read_score_json,
    read_wav,
    sniff,
    write_midi,
    write_score_json,
    write_wav,
)


def _demo_score() -> Score:
    tm = TimeMap.constant(bpm=100.0, ticks_per_beat=480, numerator=3, denominator=4)
    tm = tm.with_tempo(960, 140.0)
    track = Track(
        name="lead",
        program=42,
        channel=1,
        events=(
            Note(60, 100, start_tick=0, duration_ticks=240),
            Note(64, 90, start_tick=240, duration_ticks=240),
            Note(67, 110, start_tick=480, duration_ticks=480),
            ControlChange(controller=7, value=90, tick=100, channel=1),
            KeySignatureEvent(tick=0, sharps=2, mode="minor"),
            Marker(tick=480, text="Refrain"),
        ),
    )
    track2 = Track(name="bass", program=33, channel=2, events=(Note(36, 100, 0, 960),))
    return Score(
        metadata={"title": "demo"},
        timemap=tm,
        tracks=(track, track2),
    )


# --------------------------------------------------------------------------- #
# WAV
# --------------------------------------------------------------------------- #

def test_wav_roundtrip(tmp_path):
    fmt = AudioFormat(sample_rate=22050, channels=2)
    t = np.linspace(0, 1.0, 22050, endpoint=False, dtype=np.float32)
    left = 0.5 * np.sin(2 * np.pi * 440.0 * t)
    right = 0.25 * np.sin(2 * np.pi * 220.0 * t)
    buf = AudioBuffer(np.stack([left, right], axis=1), fmt)

    path = tmp_path / "a.wav"
    write_wav(path, buf)
    back = read_wav(path)
    assert back.format.sample_rate == 22050
    assert back.n_channels == 2
    assert back.n_frames == buf.n_frames
    # quantification 16 bits
    assert np.max(np.abs(back.samples - buf.samples)) < 1e-3
    assert sniff(path) is not None
    assert sniff(path).name == "wav"


def test_wav_mono_and_silence(tmp_path):
    buf = AudioBuffer.silence(1000, AudioFormat.mono(8000))
    assert buf.peak() == 0.0
    assert buf.duration_seconds == pytest.approx(0.125)
    path = tmp_path / "s.wav"
    WavCodec().write(buf, path)
    back = read_wav(path)
    assert back.n_channels == 1
    assert back.n_frames == 1000


# --------------------------------------------------------------------------- #
# MIDI
# --------------------------------------------------------------------------- #

def test_midi_roundtrip(tmp_path):
    score = _demo_score()
    path = tmp_path / "a.mid"
    write_midi(path, score)

    assert sniff(path) is not None
    assert sniff(path).name == "midi"

    back = read_midi(path)
    assert back.timemap.ticks_per_beat == 480
    assert back.timemap.bpm_at_tick(0) == pytest.approx(100.0, rel=1e-4)
    assert back.timemap.bpm_at_tick(960) == pytest.approx(140.0, rel=1e-4)
    assert back.timemap.meter_at_tick(0).numerator == 3

    assert len(back.tracks) == 2
    lead = back.tracks[0]
    assert lead.name == "lead"
    assert lead.program == 42
    notes = lead.notes
    assert len(notes) == 3
    assert [(n.pitch, n.start_tick, n.duration_ticks, n.velocity) for n in notes] == [
        (60, 0, 240, 100),
        (64, 240, 240, 90),
        (67, 480, 480, 110),
    ]
    markers = [e for e in lead.events if isinstance(e, Marker)]
    assert markers and markers[0].text == "Refrain"
    keys = [e for e in lead.events if isinstance(e, KeySignatureEvent)]
    assert keys and keys[0].sharps == 2 and keys[0].mode == "minor"
    ccs = [e for e in lead.events if isinstance(e, ControlChange)]
    assert ccs and ccs[0].controller == 7 and ccs[0].value == 90

    assert back.tracks[1].notes[0].pitch == 36
    assert back.metadata == {} or isinstance(back.metadata, dict)


def test_midi_note_pairing_off_event(tmp_path):
    from anamu.core.timemap import MeterEvent, TempoEvent

    # construit un SMF minimal avec note off explicite (status 0x80)
    def vlq(v: int) -> bytes:
        out = [v & 0x7F]
        v >>= 7
        while v:
            out.append(0x80 | (v & 0x7F))
            v >>= 7
        return bytes(reversed(out))

    body = bytearray()
    body += vlq(0) + bytes([0xFF, 0x51, 0x03, 0x07, 0xA1, 0x20])  # tempo 120
    body += vlq(0) + bytes([0xFF, 0x2F, 0x00])
    track0 = b"MTrk" + len(body).to_bytes(4, "big") + bytes(body)

    body2 = bytearray()
    body2 += vlq(0) + bytes([0x90, 60, 100])
    body2 += vlq(240) + bytes([0x80, 60, 0])
    body2 += vlq(0) + bytes([0xFF, 0x2F, 0x00])
    track1 = b"MTrk" + len(body2).to_bytes(4, "big") + bytes(body2)

    data = b"MThd" + (6).to_bytes(4, "big") + (1).to_bytes(2, "big") + (2).to_bytes(2, "big") + (480).to_bytes(2, "big")
    path = tmp_path / "off.mid"
    path.write_bytes(data + track0 + track1)
    score = read_midi(path)
    assert len(score.all_notes) == 1
    n = score.all_notes[0]
    assert (n.pitch, n.start_tick, n.duration_ticks) == (60, 0, 240)


def test_midi_rejects_audio(tmp_path):
    with pytest.raises(TypeError):
        MidiCodec().write(AudioBuffer.silence(10, AudioFormat.mono()), tmp_path / "x.mid")


# --------------------------------------------------------------------------- #
# JSON
# --------------------------------------------------------------------------- #

def test_score_json_roundtrip(tmp_path):
    score = _demo_score()
    path = tmp_path / "a.json"
    write_score_json(path, score)
    assert sniff(path).name == "score-json"
    back = read_score_json(path)

    assert back.timemap.ticks_per_beat == score.timemap.ticks_per_beat
    assert len(back.timemap.tempo_events) == len(score.timemap.tempo_events)
    assert len(back.tracks) == 2
    assert back.tracks[0].name == "lead"
    assert back.all_notes == score.all_notes
    assert back.metadata["title"] == "demo"


def test_json_codec_rejects_audio(tmp_path):
    with pytest.raises(TypeError):
        ScoreJsonCodec().write(AudioBuffer.silence(4, AudioFormat.mono()), tmp_path / "x.json")


# --------------------------------------------------------------------------- #
# Sniffing
# --------------------------------------------------------------------------- #

def test_sniff_unknown_and_missing(tmp_path):
    assert sniff(tmp_path / "missing.mid") is None
    unknown = tmp_path / "x.bin"
    unknown.write_bytes(b"\x00\x01\x02\x03" * 10)
    assert sniff(unknown) is None
    with pytest.raises(ValueError):
        FormatSniffer().require(unknown)
