"""Collections exactes 6/4 et inventaire littéral — H07.a.

Une **figure triadique exacte 6/4** est une tranche verticale dont les
classes de hauteur actives forment exactement une triade (trois classes
distinctes, pas d'étrangère) et dont la basse enregistrée porte la **quinte**
de cette triade. Les doublures sont permises ; toute classe étrangère ou
toute basse hors quinte refuse la figure exacte et l'explique — jamais de
triade fabriquée.

Les lectures concurrentes (triade diminuée ou augmentée : plusieurs
fondamentales) sont conservées, jamais tranchées en silence.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from typing import Iterable, Sequence

from .pitch import Pitch, PitchError, parse_pitch, simple_number, written_interval

__all__ = [
    "BassGroup",
    "FigureVerdict",
    "SixFourFigure",
    "Slice",
    "TriadFacts",
    "TriadQuality",
    "exact_six_four",
    "inventory_constant_bass",
    "parse_slice",
    "triad_readings",
]


class TriadQuality(Enum):
    MAJOR = "majeure"
    MINOR = "mineure"
    AUGMENTED = "augmentée"
    DIMINISHED = "diminuée"


_TRIAD_INTERVALS: dict[TriadQuality, tuple[int, int]] = {
    TriadQuality.MAJOR: (4, 7),
    TriadQuality.MINOR: (3, 7),
    TriadQuality.AUGMENTED: (4, 8),
    TriadQuality.DIMINISHED: (3, 6),
}


@dataclass(frozen=True, slots=True)
class TriadFacts:
    """Une lecture de triade : fondamentale, qualité, membres."""

    root_pc: int
    quality: TriadQuality

    @property
    def third_pc(self) -> int:
        return (self.root_pc + _TRIAD_INTERVALS[self.quality][0]) % 12

    @property
    def fifth_pc(self) -> int:
        return (self.root_pc + _TRIAD_INTERVALS[self.quality][1]) % 12

    @property
    def member_pcs(self) -> frozenset[int]:
        return frozenset((self.root_pc, self.third_pc, self.fifth_pc))

    @property
    def label(self) -> str:
        return f"{self.root_pc}:{self.quality.value}"

    def as_dict(self) -> dict[str, int | str]:
        return {
            "root_pc": self.root_pc,
            "quality": self.quality.value,
            "third_pc": self.third_pc,
            "fifth_pc": self.fifth_pc,
        }


def triad_readings(pcs: Iterable[int]) -> tuple[TriadFacts, ...]:
    """Toutes les lectures de triade pour un ensemble de classes exactement triadique.

    Retourne ``()`` si les classes ne forment pas une triade à trois notes.
    Diminuée et augmentée : plusieurs fondamentales sont conservées.
    """
    distinct = frozenset(int(pc) % 12 for pc in pcs)
    if len(distinct) != 3:
        return ()
    readings: list[TriadFacts] = []
    for root in sorted(distinct):
        third = (root + 4) % 12
        fifth = (root + 7) % 12
        if {root, third, fifth} == distinct:
            readings.append(TriadFacts(root, TriadQuality.MAJOR))
            continue
        third = (root + 3) % 12
        fifth = (root + 7) % 12
        if {root, third, fifth} == distinct:
            readings.append(TriadFacts(root, TriadQuality.MINOR))
            continue
        third = (root + 4) % 12
        fifth = (root + 8) % 12
        if {root, third, fifth} == distinct:
            readings.append(TriadFacts(root, TriadQuality.AUGMENTED))
            continue
        third = (root + 3) % 12
        fifth = (root + 6) % 12
        if {root, third, fifth} == distinct:
            readings.append(TriadFacts(root, TriadQuality.DIMINISHED))
    return tuple(readings)


@dataclass(frozen=True, slots=True)
class Slice:
    """Tranche verticale : graphies actives à un instant, basse observée."""

    pitches: tuple[Pitch, ...]
    bass: Pitch | None = None
    onset: object | None = None
    label: str = ""

    def __post_init__(self) -> None:
        if not self.pitches:
            raise PitchError("tranche vide")
        object.__setattr__(self, "pitches", tuple(self.pitches))

    @property
    def bass_pitch(self) -> Pitch:
        if self.bass is not None:
            return self.bass
        return min(self.pitches, key=lambda p: (p.midi, p.letter, p.alter))

    @property
    def pcs(self) -> frozenset[int]:
        return frozenset(p.pc for p in self.pitches)

    @property
    def doublings(self) -> dict[int, int]:
        counts: dict[int, int] = {}
        for p in self.pitches:
            counts[p.pc] = counts.get(p.pc, 0) + 1
        return counts


def parse_slice(*names: str, bass: str | None = None, label: str = "") -> Slice:
    """Construit une tranche depuis des graphies : ``parse_slice("G3", "C4", "E4")``."""
    pitches = tuple(parse_pitch(n) for n in names)
    return Slice(pitches, parse_pitch(bass) if bass else None, label=label)


@dataclass(frozen=True, slots=True)
class FigureVerdict:
    """Verdict littéral d'une tranche face à la figure exacte 6/4."""

    is_exact: bool
    reasons: tuple[str, ...] = ()
    extras: frozenset[int] = frozenset()
    readings: tuple[TriadFacts, ...] = ()
    figure: "SixFourFigure | None" = None

    def as_dict(self) -> dict:
        return {
            "is_exact": self.is_exact,
            "reasons": list(self.reasons),
            "extras": sorted(self.extras),
            "readings": [r.as_dict() for r in self.readings],
            "figure": self.figure.as_dict() if self.figure else None,
        }


@dataclass(frozen=True, slots=True)
class SixFourFigure:
    """Figure triadique exacte 6/4 : basse = quinte, membres complets."""

    slice: Slice
    triad: TriadFacts
    bass: Pitch
    root_pitches: tuple[Pitch, ...]
    third_pitches: tuple[Pitch, ...]
    written_fourth: object | None
    written_sixth: object | None
    doublings: dict[int, int] = field(default_factory=dict)

    @property
    def label(self) -> str:
        return f"{self.triad.label}/5 (basse {self.bass.full_name})"

    def as_dict(self) -> dict:
        return {
            "label": self.label,
            "bass": self.bass.full_name,
            "triad": self.triad.as_dict(),
            "root_pitches": [p.full_name for p in self.root_pitches],
            "third_pitches": [p.full_name for p in self.third_pitches],
            "written_fourth": str(self.written_fourth) if self.written_fourth else None,
            "written_sixth": str(self.written_sixth) if self.written_sixth else None,
            "doublings": dict(sorted(self.doublings.items())),
        }


def exact_six_four(slice: Slice) -> FigureVerdict:
    """Évalue une tranche : figure triadique exacte 6/4 ou motif de refus.

    Aucune triade n'est fabriquée : classe étrangère, basse hors quinte,
    triade incomplète ou illisible produisent un verdict négatif motivé.
    """
    pitches = slice.pitches
    pcs = frozenset(p.pc for p in pitches)
    extras = frozenset()
    reasons: list[str] = []
    readings = triad_readings(pcs)
    if not readings:
        distinct = sorted(pcs)
        if len(distinct) < 3:
            reasons.append(f"triade incomplète: {len(distinct)} classe(s) active(s)")
        elif len(distinct) > 3:
            triad_like = [r for r in triad_readings(distinct[:3])]
            reasons.append(
                "classes actives non triadiques exactes"
                + (f" (premières trois non triadiques: {triad_like})" if not triad_like else "")
            )
            extras = frozenset(distinct)
        else:
            reasons.append(f"aucune triade exacte pour {distinct}")
        return FigureVerdict(False, tuple(reasons), extras, readings)

    bass = slice.bass_pitch
    matching = tuple(r for r in readings if r.fifth_pc == bass.pc)
    if not matching:
        return FigureVerdict(
            False,
            (
                f"basse {bass.full_name} (classe {bass.pc}) hors quinte de "
                f"{[r.label for r in readings]}",
            ),
            extras,
            readings,
        )

    members_by_pc: dict[int, list[Pitch]] = {}
    for p in pitches:
        members_by_pc.setdefault(p.pc, []).append(p)
    figure_readings: list[SixFourFigure] = []
    for triad in matching:
        root_pitches = tuple(members_by_pc.get(triad.root_pc, ()))
        third_pitches = tuple(members_by_pc.get(triad.third_pc, ()))
        fourths = []
        sixths = []
        for rp in root_pitches:
            wi = written_interval(bass, rp)
            if simple_number(wi.number) == 4 and wi.direction == 1:
                fourths.append(rp)
        for tp in third_pitches:
            wi = written_interval(bass, tp)
            if simple_number(wi.number) == 6 and wi.direction == 1:
                sixths.append(tp)
        if not fourths:
            reasons.append(
                f"aucune quarte écrite au-dessus de {bass.full_name} vers la fondamentale"
            )
            continue
        if not sixths:
            reasons.append(
                f"aucune sixte écrite au-dessus de {bass.full_name} vers la tierce"
            )
            continue
        figure_readings.append(
            SixFourFigure(
                slice=slice,
                triad=triad,
                bass=bass,
                root_pitches=root_pitches,
                third_pitches=third_pitches,
                written_fourth=fourths[0],
                written_sixth=sixths[0],
                doublings=dict(slice.doublings),
            )
        )
    if not figure_readings:
        return FigureVerdict(False, tuple(reasons), extras, matching)
    return FigureVerdict(True, ("figure triadique exacte 6/4",), extras, matching, figure_readings[0])


@dataclass(frozen=True, slots=True)
class BassGroup:
    """Regroupement littéral à grave enregistré constant."""

    bass: Pitch
    slices: tuple[Slice, ...]
    figures: tuple[SixFourFigure, ...]
    refusals: tuple[FigureVerdict, ...]

    @property
    def count(self) -> int:
        return len(self.figures)

    def as_dict(self) -> dict:
        return {
            "bass": self.bass.full_name,
            "slices": len(self.slices),
            "figures": [f.as_dict() for f in self.figures],
            "refusals": [v.as_dict() for v in self.refusals if not v.is_exact],
        }


def inventory_constant_bass(slices: Sequence[Slice]) -> tuple[BassGroup, ...]:
    """Inventaire littéral : tranches regroupées par basse enregistrée constante.

    Seules les tranches **exactes** alimentent l'inventaire de figures ; les
    refus sont conservés par groupe sans être effacés.
    """
    by_bass: dict[int, list[Slice]] = {}
    basses: dict[int, Pitch] = {}
    for sl in slices:
        b = sl.bass_pitch
        by_bass.setdefault(b.midi, []).append(sl)
        basses[b.midi] = b
    groups: list[BassGroup] = []
    for midi in sorted(by_bass):
        figures: list[SixFourFigure] = []
        refusals: list[FigureVerdict] = []
        for sl in by_bass[midi]:
            verdict = exact_six_four(sl)
            if verdict.is_exact and verdict.figure is not None:
                figures.append(verdict.figure)
            else:
                refusals.append(verdict)
        groups.append(
            BassGroup(
                bass=basses[midi],
                slices=tuple(by_bass[midi]),
                figures=tuple(figures),
                refusals=tuple(refusals),
            )
        )
    return tuple(groups)
