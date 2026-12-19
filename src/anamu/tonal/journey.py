"""Parcours d'une progression complète : narration trame par trame.

Le module assemble `tonal.context` et `tonal.function` en un récit examinable :

- chaque trame porte ses lectures concurrentes et la fonction du centre régional ;
- les cadences ne sont fermées que pour un centre qui avait déjà observé sa
  tonique (voir `cadence_credits`) ;
- les transitions entre régions sont explicitées, pivot observé ou non ;
- aucune région ni centre unique n'est imposé là où la donnée reste indécise.

C'est l'entrée de haut niveau destinée aux parcours complets : elle ne fait
aucun I/O et reste déterministe.
"""

from __future__ import annotations

from dataclasses import dataclass
from itertools import pairwise

from .chords import Chord, parse_chord
from .context import (
    NO_DATA,
    CenterScore,
    Region,
    WorkAnalysis,
    analyze_work,
    candidate_centers,
    center_name,
)
from .function import DegreeReading, cadence_credits, read_chord_all

__all__ = [
    "JourneyReport",
    "JourneyStep",
    "RegionTransition",
    "analyze_journey",
    "describe_journey",
]

#: États d'une transition entre deux régions ancrées.
PIVOT_CANDIDATE = "pivot_candidate"
NO_PIVOT_OBSERVED = "no_pivot_observed"


@dataclass(frozen=True, slots=True)
class JourneyStep:
    """Une trame du parcours : accord, lectures et drapeaux d'événements."""

    index: int
    chord: str
    region_center: str | None
    primary: DegreeReading | None
    readings: tuple[DegreeReading, ...]
    closes_cadence: bool
    pivot_frame: bool
    status: str

    @property
    def primary_label(self) -> str:
        return "—" if self.primary is None else self.primary.label

    @property
    def primary_function(self) -> str:
        return "—" if self.primary is None else self.primary.function_name

    def as_dict(self) -> dict[str, object]:
        return {
            "index": self.index,
            "chord": self.chord,
            "region_center": self.region_center,
            "primary": self.primary_label,
            "primary_function": self.primary_function,
            "readings": [f"{r.label}@{r.center_name}" for r in self.readings],
            "closes_cadence": self.closes_cadence,
            "pivot_frame": self.pivot_frame,
            "status": self.status,
        }


@dataclass(frozen=True, slots=True)
class RegionTransition:
    """Passage d'une région ancrée à la suivante, pivot observé ou non."""

    at: int
    from_center: str
    to_center: str
    pivot_frame_index: int | None
    status: str
    evidence: tuple[str, ...] = ()

    @property
    def label(self) -> str:
        return f"{self.from_center} → {self.to_center}"

    def as_dict(self) -> dict[str, object]:
        return {
            "at": self.at,
            "from_center": self.from_center,
            "to_center": self.to_center,
            "pivot_frame_index": self.pivot_frame_index,
            "status": self.status,
            "evidence": list(self.evidence),
        }


@dataclass(frozen=True, slots=True)
class JourneyReport:
    """Récit structuré d'une progression complète."""

    steps: tuple[JourneyStep, ...]
    regions: tuple[Region, ...]
    transitions: tuple[RegionTransition, ...]
    hierarchy: tuple[CenterScore, ...]
    cadences: tuple[tuple[int, str], ...]
    work: WorkAnalysis
    status: str

    @property
    def no_data(self) -> bool:
        return self.status == NO_DATA

    @property
    def observed_pivots(self) -> tuple[RegionTransition, ...]:
        return tuple(t for t in self.transitions if t.status == PIVOT_CANDIDATE)

    @property
    def leading_center(self) -> str | None:
        """Centre en tête de la hiérarchie globale, ``None`` si indécis."""
        if len(self.hierarchy) > 1 and self.hierarchy[0].rank() == self.hierarchy[1].rank():
            return None
        return self.hierarchy[0].name if self.hierarchy else None

    def as_dict(self) -> dict[str, object]:
        return {
            "status": self.status,
            "leading_center": self.leading_center,
            "steps": [s.as_dict() for s in self.steps],
            "regions": [r.as_dict() for r in self.regions],
            "transitions": [t.as_dict() for t in self.transitions],
            "hierarchy": [c.as_dict() for c in self.hierarchy],
            "cadences": [{"index": i, "center": c} for i, c in self.cadences],
        }

    def lines(self) -> tuple[str, ...]:
        """Rendu textuel déterministe du parcours (sans I/O)."""
        out: list[str] = []
        for step in self.steps:
            marks: list[str] = []
            if step.closes_cadence:
                marks.append("cadence")
            if step.pivot_frame:
                marks.append("pivot")
            head = f"{step.index:3d}  {step.chord:<6} {step.primary_label} ({step.primary_function})"
            if step.region_center is not None:
                head += f" @ {step.region_center}"
            concurrent = " | ".join(
                f"{r.label}@{r.center_name}" for r in step.readings if r.center_name != step.region_center
            )
            if concurrent:
                head += f"  [{concurrent}]"
            if marks:
                head += "  <" + ",".join(marks) + ">"
            out.append(head)
        out.append("-- régions --")
        for region in self.regions:
            out.append(f"[{region.start}–{region.end}] {region.label} ({region.status})")
        out.append("-- transitions --")
        for transition in self.transitions:
            detail = (
                f"pivot en trame {transition.pivot_frame_index} ({', '.join(transition.evidence)})"
                if transition.status == PIVOT_CANDIDATE
                else transition.status
            )
            out.append(f"@{transition.at}  {transition.label}  {detail}")
        out.append("-- cadences --")
        out.append(
            " ".join(f"{index}@{center}" for index, center in self.cadences) or "—"
        )
        return tuple(out)

    def summary(self) -> str:
        """Phrase courte de clôture du parcours."""
        if self.no_data:
            return "aucune donnée"
        lead = self.leading_center or "centre indécis"
        return (
            f"{self.status} — {len(self.steps)} trames, {len(self.regions)} régions, "
            f"{len(self.observed_pivots)} pivots observés, {len(self.cadences)} cadences ; "
            f"centre global : {lead}"
        )


def _as_chord(item: Chord | str) -> Chord:
    return item if isinstance(item, Chord) else parse_chord(item)


def analyze_journey(
    chords: list[Chord | str] | tuple[Chord | str, ...],
    centers: tuple[tuple[int, str], ...] | None = None,
    window: int = 4,
    limit: int = 4,
) -> JourneyReport:
    """Parcours narratif d'une séquence d'accords, trame par trame."""
    sequence = [_as_chord(item) for item in chords]
    work = analyze_work(sequence, centers=centers, window=window, limit=limit)
    if not sequence:
        return JourneyReport(
            steps=(),
            regions=(),
            transitions=(),
            hierarchy=(),
            cadences=(),
            work=work,
            status=NO_DATA,
        )

    center_list = list(centers) if centers is not None else list(candidate_centers())
    readings_by_frame: list[dict[tuple[int, str], DegreeReading]] = [
        {center: read_chord_all(chord, center[0], center[1])[0] for center in center_list}
        for chord in sequence
    ]

    cadence_flags: dict[tuple[int, str], set[int]] = {}
    cadences: list[tuple[int, str]] = []
    for center in center_list:
        readings = [readings_by_frame[index][center] for index in range(len(sequence))]
        indices = cadence_credits(readings)
        if indices:
            cadence_flags[center] = set(indices)
            cadences.extend((index, center_name(*center)) for index in sorted(indices))
    cadences.sort()

    pivot_frames = {p.frame_index for p in work.pivots if p.frame_index is not None}

    steps: list[JourneyStep] = []
    for index, chord in enumerate(sequence):
        frame = work.frames[index]
        region_center = work.center_at(index)
        primary = None if region_center is None else readings_by_frame[index].get(region_center)
        readings = tuple(
            readings_by_frame[index][key]
            for key in frame.supported
            if key in readings_by_frame[index]
        )[: max(limit, 1)]
        steps.append(
            JourneyStep(
                index=index,
                chord=str(chord),
                region_center=None if region_center is None else center_name(*region_center),
                primary=primary,
                readings=readings,
                closes_cadence=(
                    region_center is not None
                    and index in cadence_flags.get(region_center, frozenset())
                ),
                pivot_frame=index in pivot_frames,
                status=frame.status,
            )
        )

    anchored = [region for region in work.regions if region.center is not None]
    transitions: list[RegionTransition] = []
    for (previous, following), pivot in zip(pairwise(anchored), work.pivots, strict=True):
        transitions.append(
            RegionTransition(
                at=following.start,
                from_center=previous.label,
                to_center=following.label,
                pivot_frame_index=pivot.frame_index,
                status=pivot.status,
                evidence=pivot.evidence,
            )
        )

    return JourneyReport(
        steps=tuple(steps),
        regions=work.regions,
        transitions=tuple(transitions),
        hierarchy=work.hierarchy,
        cadences=tuple(cadences),
        work=work,
        status=work.status,
    )


def describe_journey(
    chords: list[Chord | str] | tuple[Chord | str, ...],
    centers: tuple[tuple[int, str], ...] | None = None,
    window: int = 4,
    limit: int = 4,
) -> str:
    """Rendu textuel complet du parcours (chaîne déterministe, sans I/O)."""
    report = analyze_journey(chords, centers=centers, window=window, limit=limit)
    return "\n".join(report.lines())
