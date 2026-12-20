"""Modele musical pur — Score, Track, Event, TimeMap, AnalysisResult, GenerationSpec.

Contrainte d'architecture : ce paquet ne depend pas de numpy pour le symbolique.
`anamu_pipeline.core.audio` utilise numpy (buffers audio uniquement).
"""

from __future__ import annotations

from anamu_pipeline.core.analysis import (
    AnalysisResult,
    BeatGrid,
    ChordLabel,
    KeyEstimate,
    Provenance,
    Segment,
    TempoEstimate,
)
from anamu_pipeline.core.events import (
    ControlChange,
    Event,
    KeySignatureEvent,
    Marker,
    Note,
    TimeSignatureEvent,
    event_tick,
)
from anamu_pipeline.core.score import Score, Track
from anamu_pipeline.core.spec import GenerationSpec, normalize_tonic, tonic_to_pc
from anamu_pipeline.core.timemap import MeterEvent, TempoEvent, TimeMap

__all__ = [
    "AnalysisResult",
    "BeatGrid",
    "ChordLabel",
    "ControlChange",
    "Event",
    "GenerationSpec",
    "KeyEstimate",
    "KeySignatureEvent",
    "Marker",
    "MeterEvent",
    "Note",
    "Provenance",
    "Score",
    "Segment",
    "TempoEvent",
    "TempoEstimate",
    "TimeMap",
    "TimeSignatureEvent",
    "Track",
    "event_tick",
    "normalize_tonic",
    "tonic_to_pc",
]
