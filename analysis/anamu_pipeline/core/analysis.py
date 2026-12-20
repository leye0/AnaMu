"""Resultats d'analyse MIR : estimations avec confiance et provenance."""

from __future__ import annotations

from dataclasses import dataclass, field
from types import MappingProxyType
from typing import Any, Mapping

PROVENANCE_NAME_MAX = 128


@dataclass(frozen=True, slots=True)
class Provenance:
    """Qui a produit une estimation (nom d'analyseur + version)."""

    analyzer: str
    version: str

    def __post_init__(self) -> None:
        if not self.analyzer or len(self.analyzer) > PROVENANCE_NAME_MAX:
            raise ValueError("analyzer invalide")
        if not self.version or len(self.version) > PROVENANCE_NAME_MAX:
            raise ValueError("version invalide")


def _check_confidence(value: float, name: str = "confidence") -> None:
    if not isinstance(value, (int, float)) or isinstance(value, bool):
        raise TypeError(f"{name} doit etre numerique")
    if not (0.0 <= float(value) <= 1.0):
        raise ValueError(f"{name} doit etre dans [0, 1], recu {value}")


@dataclass(frozen=True, slots=True)
class TempoEstimate:
    bpm: float
    confidence: float
    provenance: Provenance

    def __post_init__(self) -> None:
        if not (1.0 <= float(self.bpm) <= 1000.0):
            raise ValueError(f"bpm hors bornes: {self.bpm}")
        _check_confidence(self.confidence)


@dataclass(frozen=True, slots=True)
class BeatGrid:
    beats_tick: tuple[int, ...]
    downbeats_tick: tuple[int, ...]
    confidence: float
    provenance: Provenance

    def __post_init__(self) -> None:
        beats = tuple(int(b) for b in self.beats_tick)
        downs = tuple(int(b) for b in self.downbeats_tick)
        if any(b < 0 for b in beats) or any(b < 0 for b in downs):
            raise ValueError("ticks de beats doivent etre >= 0")
        if tuple(sorted(beats)) != beats:
            raise ValueError("beats_tick doit etre trie")
        if tuple(sorted(downs)) != downs:
            raise ValueError("downbeats_tick doit etre trie")
        _check_confidence(self.confidence)
        object.__setattr__(self, "beats_tick", beats)
        object.__setattr__(self, "downbeats_tick", downs)


@dataclass(frozen=True, slots=True)
class KeyEstimate:
    tonic: str
    mode: str
    confidence: float
    provenance: Provenance

    def __post_init__(self) -> None:
        if self.mode not in ("major", "minor"):
            raise ValueError(f"mode invalide: {self.mode!r}")
        if not self.tonic or len(self.tonic) > 8:
            raise ValueError(f"tonic invalide: {self.tonic!r}")
        _check_confidence(self.confidence)

    @property
    def name(self) -> str:
        return f"{self.tonic} {self.mode}"


@dataclass(frozen=True, slots=True)
class ChordLabel:
    start_tick: int
    end_tick: int
    symbol: str
    confidence: float

    def __post_init__(self) -> None:
        if self.start_tick < 0 or self.end_tick <= self.start_tick:
            raise ValueError(f"intervalle d'accord invalide: {self.start_tick}->{self.end_tick}")
        if not self.symbol:
            raise ValueError("symbol d'accord vide")
        _check_confidence(self.confidence)


@dataclass(frozen=True, slots=True)
class Segment:
    start_tick: int
    end_tick: int
    label: str

    def __post_init__(self) -> None:
        if self.start_tick < 0 or self.end_tick <= self.start_tick:
            raise ValueError(f"segment invalide: {self.start_tick}->{self.end_tick}")
        if not self.label:
            raise ValueError("label de segment vide")


@dataclass(frozen=True)
class AnalysisResult:
    """Sortie d'une chaine d'analyseurs ; chaque champ est optionnel."""

    tempo: TempoEstimate | None = None
    beats: BeatGrid | None = None
    key: KeyEstimate | None = None
    chords: tuple[ChordLabel, ...] = ()
    segments: tuple[Segment, ...] = ()
    features: Mapping[str, float] = field(default_factory=dict)
    provenances: tuple[Provenance, ...] = ()
    meta: Mapping[str, Any] = field(default_factory=dict)

    def __post_init__(self) -> None:
        chords = tuple(self.chords)
        segs = tuple(self.segments)
        for c in chords:
            if not isinstance(c, ChordLabel):
                raise TypeError(f"attendu ChordLabel, recu {type(c).__name__}")
        for s in segs:
            if not isinstance(s, Segment):
                raise TypeError(f"attendu Segment, recu {type(s).__name__}")
        feats = {str(k): float(v) for k, v in dict(self.features).items()}
        provs = tuple(self.provenances)
        for p in provs:
            if not isinstance(p, Provenance):
                raise TypeError(f"attendu Provenance, recu {type(p).__name__}")
        object.__setattr__(self, "chords", chords)
        object.__setattr__(self, "segments", segs)
        object.__setattr__(self, "features", MappingProxyType(feats))
        object.__setattr__(self, "provenances", provs)
        object.__setattr__(self, "meta", MappingProxyType(dict(self.meta)))

    def with_tempo(self, tempo: TempoEstimate) -> AnalysisResult:
        return AnalysisResult(
            tempo=tempo,
            beats=self.beats,
            key=self.key,
            chords=self.chords,
            segments=self.segments,
            features=dict(self.features),
            provenances=self.provenances,
            meta=dict(self.meta),
        )

    def with_beats(self, beats: BeatGrid) -> AnalysisResult:
        return AnalysisResult(
            tempo=self.tempo,
            beats=beats,
            key=self.key,
            chords=self.chords,
            segments=self.segments,
            features=dict(self.features),
            provenances=self.provenances,
            meta=dict(self.meta),
        )

    def with_key(self, key: KeyEstimate) -> AnalysisResult:
        return AnalysisResult(
            tempo=self.tempo,
            beats=self.beats,
            key=key,
            chords=self.chords,
            segments=self.segments,
            features=dict(self.features),
            provenances=self.provenances,
            meta=dict(self.meta),
        )

    def with_chords(self, chords: tuple[ChordLabel, ...]) -> AnalysisResult:
        return AnalysisResult(
            tempo=self.tempo,
            beats=self.beats,
            key=self.key,
            chords=tuple(chords),
            segments=self.segments,
            features=dict(self.features),
            provenances=self.provenances,
            meta=dict(self.meta),
        )

    def with_segments(self, segments: tuple[Segment, ...]) -> AnalysisResult:
        return AnalysisResult(
            tempo=self.tempo,
            beats=self.beats,
            key=self.key,
            chords=self.chords,
            segments=tuple(segments),
            features=dict(self.features),
            provenances=self.provenances,
            meta=dict(self.meta),
        )

    def with_features(self, features: Mapping[str, float]) -> AnalysisResult:
        feats = dict(self.features)
        feats.update(features)
        return AnalysisResult(
            tempo=self.tempo,
            beats=self.beats,
            key=self.key,
            chords=self.chords,
            segments=self.segments,
            features=feats,
            provenances=self.provenances,
            meta=dict(self.meta),
        )

    def add_provenance(self, provenance: Provenance) -> AnalysisResult:
        return AnalysisResult(
            tempo=self.tempo,
            beats=self.beats,
            key=self.key,
            chords=self.chords,
            segments=self.segments,
            features=dict(self.features),
            provenances=(*self.provenances, provenance),
            meta=dict(self.meta),
        )

    def to_dict(self) -> dict[str, Any]:
        return {
            "tempo": None
            if self.tempo is None
            else {
                "bpm": self.tempo.bpm,
                "confidence": self.tempo.confidence,
                "provenance": {"analyzer": self.tempo.provenance.analyzer,
                               "version": self.tempo.provenance.version},
            },
            "beats": None
            if self.beats is None
            else {
                "beats_tick": list(self.beats.beats_tick),
                "downbeats_tick": list(self.beats.downbeats_tick),
                "confidence": self.beats.confidence,
                "provenance": {"analyzer": self.beats.provenance.analyzer,
                               "version": self.beats.provenance.version},
            },
            "key": None
            if self.key is None
            else {
                "tonic": self.key.tonic,
                "mode": self.key.mode,
                "confidence": self.key.confidence,
                "provenance": {"analyzer": self.key.provenance.analyzer,
                               "version": self.key.provenance.version},
            },
            "chords": [
                {"start_tick": c.start_tick, "end_tick": c.end_tick,
                 "symbol": c.symbol, "confidence": c.confidence}
                for c in self.chords
            ],
            "segments": [
                {"start_tick": s.start_tick, "end_tick": s.end_tick, "label": s.label}
                for s in self.segments
            ],
            "features": dict(self.features),
            "provenances": [
                {"analyzer": p.analyzer, "version": p.version} for p in self.provenances
            ],
            "meta": dict(self.meta),
        }
