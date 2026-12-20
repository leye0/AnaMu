"""Serialisation JSON du Score (persistance lisible, round-trip exact)."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Mapping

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
from anamu_pipeline.core.audio import AudioBuffer
from anamu_pipeline.core.events import TimeSignatureEvent
from anamu_pipeline.core.timemap import MeterEvent, TempoEvent

JSON_FORMAT = Format(name="score-json", mime="application/json", extensions=(".json", ".anamu_pipeline.json"))


def _event_to_dict(e: Any) -> dict[str, Any]:
    if isinstance(e, Note):
        return {
            "type": "note",
            "pitch": e.pitch,
            "velocity": e.velocity,
            "start_tick": e.start_tick,
            "duration_ticks": e.duration_ticks,
            "channel": e.channel,
        }
    if isinstance(e, ControlChange):
        return {
            "type": "control_change",
            "controller": e.controller,
            "value": e.value,
            "tick": e.tick,
            "channel": e.channel,
        }
    if isinstance(e, TimeSignatureEvent):
        return {
            "type": "time_signature",
            "tick": e.tick,
            "numerator": e.numerator,
            "denominator": e.denominator,
        }
    if isinstance(e, KeySignatureEvent):
        return {
            "type": "key_signature",
            "tick": e.tick,
            "sharps": e.sharps,
            "mode": e.mode,
        }
    if isinstance(e, Marker):
        return {"type": "marker", "tick": e.tick, "text": e.text}
    raise TypeError(f"evenement non serialisable: {type(e).__name__}")


def _event_from_dict(d: Mapping[str, Any]):
    t = d.get("type")
    if t == "note":
        return Note(
            pitch=int(d["pitch"]),
            velocity=int(d["velocity"]),
            start_tick=int(d["start_tick"]),
            duration_ticks=int(d["duration_ticks"]),
            channel=int(d.get("channel", 0)),
        )
    if t == "control_change":
        return ControlChange(
            controller=int(d["controller"]),
            value=int(d["value"]),
            tick=int(d["tick"]),
            channel=int(d.get("channel", 0)),
        )
    if t == "time_signature":
        return TimeSignatureEvent(
            tick=int(d["tick"]),
            numerator=int(d["numerator"]),
            denominator=int(d["denominator"]),
        )
    if t == "key_signature":
        return KeySignatureEvent(
            tick=int(d["tick"]),
            sharps=int(d["sharps"]),
            mode=str(d.get("mode", "major")),
        )
    if t == "marker":
        return Marker(tick=int(d["tick"]), text=str(d["text"]))
    raise ValueError(f"type d'evenement inconnu: {t!r}")


def score_to_dict(score: Score) -> dict[str, Any]:
    tm = score.timemap
    return {
        "format": "anamu_pipeline.score",
        "version": 1,
        "metadata": dict(score.metadata),
        "timemap": {
            "ticks_per_beat": tm.ticks_per_beat,
            "tempo_events": [{"tick": e.tick, "bpm": e.bpm} for e in tm.tempo_events],
            "meter_events": [
                {"tick": e.tick, "numerator": e.numerator, "denominator": e.denominator}
                for e in tm.meter_events
            ],
        },
        "tracks": [
            {
                "name": t.name,
                "program": t.program,
                "channel": t.channel,
                "is_drum": t.is_drum,
                "events": [_event_to_dict(e) for e in t.events],
            }
            for t in score.tracks
        ],
    }


def score_from_dict(data: Mapping[str, Any]) -> Score:
    tm_data = data.get("timemap", {})
    tpb = int(tm_data.get("ticks_per_beat", 480))
    tempos = tuple(
        TempoEvent(tick=int(e["tick"]), bpm=float(e["bpm"]))
        for e in tm_data.get("tempo_events", [{"tick": 0, "bpm": 120.0}])
    )
    meters = tuple(
        MeterEvent(
            tick=int(e["tick"]),
            numerator=int(e["numerator"]),
            denominator=int(e["denominator"]),
        )
        for e in tm_data.get("meter_events", [{"tick": 0, "numerator": 4, "denominator": 4}])
    )
    timemap = TimeMap(ticks_per_beat=tpb, tempo_events=tempos, meter_events=meters)
    tracks = tuple(
        Track(
            name=str(t.get("name", "")),
            program=int(t.get("program", 0)),
            channel=int(t.get("channel", 0)),
            is_drum=bool(t.get("is_drum", False)),
            events=tuple(_event_from_dict(e) for e in t.get("events", ())),
        )
        for t in data.get("tracks", ())
    )
    return Score(metadata=dict(data.get("metadata", {})), timemap=timemap, tracks=tracks)


class ScoreJsonCodec:
    """FormatCodec JSON pour le Score symbolique."""

    name = "score-json"

    def sniff(self, path: PathLike) -> Format | None:
        p = Path(path)
        if not p.is_file() or p.suffix.lower() != ".json":
            return None
        try:
            text = p.read_text(encoding="utf-8", errors="replace")[:2048]
        except OSError:
            return None
        if '"format": "anamu_pipeline.score"' in text or '"format":"anamu_pipeline.score"' in text:
            return JSON_FORMAT
        return None

    def read(self, path: PathLike) -> Score:
        p = Path(path)
        return score_from_dict(json.loads(p.read_text(encoding="utf-8")))

    def write(self, model: Media, path: PathLike) -> None:
        if isinstance(model, AudioBuffer):
            raise TypeError("ScoreJsonCodec.write attend un Score")
        if not isinstance(model, Score):
            raise TypeError(f"attendu Score, recu {type(model).__name__}")
        p = Path(path)
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(
            json.dumps(score_to_dict(model), indent=2, ensure_ascii=False, sort_keys=True) + "\n",
            encoding="utf-8",
        )


def write_score_json(path: PathLike, score: Score) -> None:
    ScoreJsonCodec().write(score, path)


def read_score_json(path: PathLike) -> Score:
    return ScoreJsonCodec().read(path)
