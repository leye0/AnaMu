"""Phrases, progression harmonique et analyse de clôture (chantier 04).

Pont avec le contrat applicatif : une progression harmonique voyage dans le
`payload` générique d'un `MusicalDocument` sous la clé `harmony`, et
l'analyse (cadences, demi-cadences, arrivées évitées, profil de clôture)
y revient sous la clé `cadence_analysis`.
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from typing import Any

from anamu.domains.harmony.cadences import (
    CadenceKind,
    CadenceVerdict,
    ClosureAssessment,
    PhraseCadence,
    closure_profile,
    detect_phrase_cadences,
    is_cadential_six_four,
    is_dominant_function,
)
from anamu.domains.harmony.chords import TonalChord, format_roman, parse_roman
from anamu.domains.harmony.tonal import Degree, Key

HARMONY_KEY = "harmony"
ANALYSIS_KEY = "cadence_analysis"
ANALYSIS_SCHEMA_VERSION = 1


@dataclass(frozen=True, slots=True)
class HarmonicEvent:
    """Événement harmonique : accord, poids métrique, éventuelle élision."""

    chord: TonalChord
    weight: float = 1.0
    elided: bool = False
    label: str = ""

    def __post_init__(self) -> None:
        if self.weight < 0:
            raise ValueError("poids metrique negatif")

    @property
    def symbol(self) -> str:
        return self.label or format_roman(self.chord)

    def to_dict(self) -> dict[str, Any]:
        data: dict[str, Any] = {
            "chord": self.chord.to_dict(),
            "weight": self.weight,
            "elided": self.elided,
        }
        if self.label:
            data["label"] = self.label
        return data

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> HarmonicEvent:
        if "roman" in data:
            chord = parse_roman(str(data["roman"]), None)
            soprano = data.get("soprano")
            if soprano is not None:
                chord = chord.with_soprano(Degree.from_dict(soprano))
        else:
            chord = TonalChord.from_dict(data["chord"])
        return cls(
            chord=chord,
            weight=float(data.get("weight", 1.0)),
            elided=bool(data.get("elided", False)),
            label=str(data.get("label", "")),
        )


@dataclass(frozen=True, slots=True)
class ProgressionAnalysis:
    """Résultat d'analyse d'une progression harmonique."""

    key: Key | None
    events: tuple[HarmonicEvent, ...]
    cadences: tuple[PhraseCadence, ...]
    closures: tuple[ClosureAssessment, ...]
    schema_version: int = ANALYSIS_SCHEMA_VERSION

    @property
    def avoided_arrivals(self) -> tuple[PhraseCadence, ...]:
        return tuple(c for c in self.cadences if c.verdict.kind is CadenceKind.AVOIDED)

    @property
    def elided_arrivals(self) -> tuple[PhraseCadence, ...]:
        return tuple(c for c in self.cadences if c.verdict.kind is CadenceKind.ELIDED)

    @property
    def strongest_closure(self) -> ClosureAssessment | None:
        if not self.closures:
            return None
        return max(self.closures, key=lambda c: int(c.strength))

    def counts_by_kind(self) -> dict[str, int]:
        counts: dict[str, int] = {}
        for cadence in self.cadences:
            kind = cadence.verdict.kind.value
            counts[kind] = counts.get(kind, 0) + 1
        return counts

    def summary_lines(self) -> tuple[str, ...]:
        lines: list[str] = []
        for cadence in self.cadences:
            symbols = format_roman(cadence.penultimate) + " -> " + format_roman(cadence.final)
            lines.append(
                f"[{cadence.index}] {cadence.verdict.kind.value}: {symbols} "
                f"({cadence.verdict.reason})"
            )
        strongest = self.strongest_closure
        if strongest is not None:
            lines.append(
                f"cloture maximale: {strongest.verdict.kind.value} "
                f"(force {int(strongest.strength)})"
            )
        lines.append(f"arrivees evitees: {len(self.avoided_arrivals)}")
        return tuple(lines)

    def to_dict(self) -> dict[str, Any]:
        return {
            "schema_version": self.schema_version,
            "key": self.key.to_dict() if self.key else None,
            "events": [e.to_dict() for e in self.events],
            "cadences": [c.to_dict() for c in self.cadences],
            "closures": [c.to_dict() for c in self.closures],
            "counts_by_kind": self.counts_by_kind(),
            "avoided_count": len(self.avoided_arrivals),
            "elided_count": len(self.elided_arrivals),
        }

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> ProgressionAnalysis:
        key_data = data.get("key")
        events = tuple(HarmonicEvent.from_dict(e) for e in data.get("events", ()))
        key = Key.from_dict(key_data) if key_data else None
        if "cadences" in data and "closures" in data:
            cadences = tuple(
                PhraseCadence(
                    index=int(entry["index"]),
                    verdict=CadenceVerdict.from_dict(entry["verdict"]),
                    penultimate=TonalChord.from_dict(entry["penultimate"]),
                    final=TonalChord.from_dict(entry["final"]),
                )
                for entry in data["cadences"]
            )
            closures = tuple(ClosureAssessment.from_dict(c) for c in data["closures"])
        else:
            chords = [e.chord for e in events]
            elided = [i for i, e in enumerate(events) if e.elided]
            cadences = detect_phrase_cadences(chords, key, elided_indices=elided)
            closures = closure_profile(chords, key, elided_indices=elided)
        return cls(
            key=key,
            events=events,
            cadences=cadences,
            closures=closures,
            schema_version=int(data.get("schema_version", ANALYSIS_SCHEMA_VERSION)),
        )


def analyze_events(
    events: Sequence[HarmonicEvent],
    key: Key | None = None,
    *,
    phrase_end_indices: Sequence[int] | None = None,
) -> ProgressionAnalysis:
    """Analyse cadences et clôture d'une suite d'événements harmoniques."""
    chords = [e.chord for e in events]
    elided = [i for i, e in enumerate(events) if e.elided]
    if phrase_end_indices is None:
        phrase_end_indices = _infer_phrase_ends(events)
    cadences = detect_phrase_cadences(
        chords, key, phrase_end_indices=phrase_end_indices, elided_indices=elided
    )
    closures = closure_profile(
        chords, key, phrase_end_indices=phrase_end_indices, elided_indices=elided
    )
    return ProgressionAnalysis(
        key=key,
        events=tuple(events),
        cadences=cadences,
        closures=closures,
    )


def _infer_phrase_ends(events: Sequence[HarmonicEvent]) -> list[int]:
    """Fins de phrase candidates : points de poids maximal après un geste cadentiel."""
    if len(events) < 2:
        return []
    ends: list[int] = []
    max_weight = max((e.weight for e in events), default=1.0)
    for idx in range(1, len(events)):
        event = events[idx]
        prev = events[idx - 1]
        cadential = (
            is_dominant_function(prev.chord)
            or is_cadential_six_four(prev.chord)
            or is_dominant_function(event.chord)
        )
        if event.weight >= max_weight and cadential:
            ends.append(idx)
    return ends


def events_from_symbols(
    symbols: Sequence[str],
    key: Key | None = None,
    *,
    weights: Sequence[float] | None = None,
    sopranos: Sequence[int | None] | None = None,
    elided_indices: Sequence[int] = (),
) -> tuple[HarmonicEvent, ...]:
    """Construit des événements à partir de symboles romains ('V7', 'vi'...).

    `sopranos` porte le degré de soprano (1-7) par événement ; une entrée
    None laisse le soprano non renseigné.
    """
    elided_set = set(elided_indices)
    out: list[HarmonicEvent] = []
    for idx, symbol in enumerate(symbols):
        chord = parse_roman(symbol, key)
        if sopranos is not None and idx < len(sopranos):
            soprano = sopranos[idx]
            if soprano is not None:
                chord = chord.with_soprano(Degree(soprano))
        weight = 1.0
        if weights is not None and idx < len(weights):
            weight = float(weights[idx])
        out.append(HarmonicEvent(chord=chord, weight=weight, elided=idx in elided_set))
    return tuple(out)


def harmony_payload(
    events: Sequence[HarmonicEvent],
    key: Key | None = None,
    *,
    phrase_end_indices: Sequence[int] | None = None,
) -> dict[str, Any]:
    """Payload `harmony` prêt à insérer dans un MusicalDocument."""
    data: dict[str, Any] = {
        "schema_version": ANALYSIS_SCHEMA_VERSION,
        "events": [e.to_dict() for e in events],
    }
    if key is not None:
        data["key"] = key.to_dict()
    if phrase_end_indices is not None:
        data["phrase_end_indices"] = list(phrase_end_indices)
    return data


def analyze_payload(payload: Mapping[str, Any]) -> ProgressionAnalysis:
    """Analyse un payload `harmony` (sorti d'un document ou saisi directement)."""
    key_data = payload.get("key")
    key = Key.from_dict(key_data) if key_data else None
    events = tuple(HarmonicEvent.from_dict(e) for e in payload.get("events", ()))
    ends = payload.get("phrase_end_indices")
    return analyze_events(
        events,
        key,
        phrase_end_indices=list(ends) if ends is not None else None,
    )


def attach_analysis(payload: Mapping[str, Any], analysis: ProgressionAnalysis) -> dict[str, Any]:
    """Retourne une copie du payload avec `cadence_analysis` renseigné."""
    merged = dict(payload)
    merged[ANALYSIS_KEY] = analysis.to_dict()
    return merged
