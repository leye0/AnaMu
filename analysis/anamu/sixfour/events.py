"""Identités d'événements, réattaques et position sur grille — H07.b.

Une tranche groupée ne mélange pas attaque et tenue : chaque hauteur active
porte l'identité de l'événement qui la produit, la distinction
**réattaque / tenue** est observée (chevauchement de durées), jamais supposée,
et la position sur la grille déclarée (unité de temps) est conservée telle
quelle, sans accent perçu inventé.
"""

from __future__ import annotations

from dataclasses import dataclass
from fractions import Fraction
from typing import Iterable, Sequence

from .figures import FigureJudge, SixFourFigure, Slice, exact_six_four
from .pitch import Pitch

__all__ = [
    "FigureGroup",
    "NoteEvent",
    "SliceRecord",
    "build_slices",
    "group_figures",
    "note_event",
]


@dataclass(frozen=True, slots=True)
class NoteEvent:
    """Événement noté : graphie, attaque, durée, voix, identité."""

    pitch: Pitch
    onset: Fraction
    duration: Fraction
    voice: str = ""
    event_id: str = ""

    def __post_init__(self) -> None:
        if self.duration <= 0:
            raise ValueError("durée strictement positive requise")
        if self.onset < 0:
            raise ValueError("attaque négative hors périmètre")

    @property
    def offset(self) -> Fraction:
        return self.onset + self.duration

    def sounds_at(self, time: Fraction) -> bool:
        return self.onset <= time < self.offset


def note_event(
    pitch: str | Pitch,
    onset: Fraction | int | float,
    duration: Fraction | int | float,
    voice: str = "",
    event_id: str = "",
) -> NoteEvent:
    """Fabrique un événement depuis une graphie et des positions en fractions."""
    from .pitch import parse_pitch

    p = parse_pitch(pitch) if isinstance(pitch, str) else pitch
    return NoteEvent(p, Fraction(onset), Fraction(duration), voice, event_id)


@dataclass(frozen=True, slots=True)
class SliceRecord:
    """Tranche datée : actives, réattaques, tenues, position de grille.

    ``judge`` dit comment ``figure`` juge la tranche (``sounding`` pour les
    témoins MIDI à graphie convention, ``written`` historique sinon) ; le
    statut de graphie est porté par la ``Slice`` embarquée.
    """

    onset: Fraction
    pitches: tuple[Pitch, ...]
    bass: Pitch
    reattacks: frozenset[Pitch]
    held: frozenset[Pitch]
    grid: Fraction
    event_ids: tuple[str, ...]
    slice: Slice
    judge: FigureJudge = "written"

    @property
    def figure(self) -> SixFourFigure | None:
        verdict = exact_six_four(self.slice, judge=self.judge)
        return verdict.figure if verdict.is_exact else None

    def as_dict(self) -> dict:
        return {
            "onset": str(self.onset),
            "grid": str(self.grid),
            "bass": self.bass.full_name,
            "pitches": [p.full_name for p in self.pitches],
            "reattacks": sorted(p.full_name for p in self.reattacks),
            "held": sorted(p.full_name for p in self.held),
            "event_ids": list(self.event_ids),
        }


def build_slices(
    events: Sequence[NoteEvent],
    beat: Fraction | int = 1,
) -> tuple[SliceRecord, ...]:
    """Tranches datées : réattaques et tenues dérivées des chevauchements réels.

    ``beat`` est l'unité de grille déclarée ; la position est ``onset / beat``.
    """
    unit = Fraction(beat)
    if unit <= 0:
        raise ValueError("grille strictement positive")
    if not events:
        return ()
    onsets = sorted({e.onset for e in events})
    records: list[SliceRecord] = []
    for onset in onsets:
        active = [e for e in events if e.sounds_at(onset)]
        pitches = tuple(
            sorted((e.pitch for e in active), key=lambda p: (p.midi, p.letter, p.alter))
        )
        reattacks = frozenset(
            e.pitch for e in active if e.onset == onset
        )
        held = frozenset(p for p in pitches if p not in reattacks)
        bass = min(pitches, key=lambda p: (p.midi, p.letter, p.alter))
        event_ids = tuple(
            e.event_id or f"e{i}:{e.pitch.full_name}@{e.onset}"
            for i, e in enumerate(sorted(active, key=lambda e: (e.pitch.midi, e.onset)))
        )
        sl = Slice(pitches, bass, onset=onset)
        records.append(
            SliceRecord(
                onset=onset,
                pitches=pitches,
                bass=bass,
                reattacks=reattacks,
                held=held,
                grid=Fraction(onset) / unit,
                event_ids=event_ids,
                slice=sl,
            )
        )
    return tuple(records)


@dataclass(frozen=True, slots=True)
class FigureGroup:
    """Figure groupée : tranches à basse constante et même triade exacte."""

    identity: str
    records: tuple[SliceRecord, ...]
    triad_label: str
    bass: Pitch
    reattack_count: int
    held_count: int
    grid_positions: tuple[Fraction, ...]

    @property
    def count(self) -> int:
        return len(self.records)

    def as_dict(self) -> dict:
        return {
            "identity": self.identity,
            "triad": self.triad_label,
            "bass": self.bass.full_name,
            "slices": [r.as_dict() for r in self.records],
            "reattacks": self.reattack_count,
            "held": self.held_count,
            "grid_positions": [str(g) for g in self.grid_positions],
        }


def group_figures(records: Iterable[SliceRecord]) -> tuple[FigureGroup, ...]:
    """Regroupe les tranches consécutives partageant triade exacte et basse enregistrée.

    L'identité d'un groupe est portée par les ``event_ids`` des tranches ; les
    réattaques et tenues sont comptées, jamais fusionnées.
    """
    groups: list[FigureGroup] = []
    current: list[SliceRecord] = []
    current_key: tuple[int, str] | None = None

    def flush() -> None:
        nonlocal current, current_key
        if not current or current_key is None:
            current = []
            current_key = None
            return
        fig = current[0].figure
        reattacks = sum(len(r.reattacks) for r in current)
        held = sum(len(r.held) for r in current)
        ids = tuple(i for r in current for i in r.event_ids)
        groups.append(
            FigureGroup(
                identity="|".join(ids),
                records=tuple(current),
                triad_label=fig.triad.label if fig else "inconnue",
                bass=current[0].bass,
                reattack_count=reattacks,
                held_count=held,
                grid_positions=tuple(r.grid for r in current),
            )
        )
        current = []
        current_key = None

    for rec in records:
        fig = rec.figure
        key = (fig.triad.root_pc, rec.bass.full_name) if fig else None
        if key is not None and key == current_key:
            current.append(rec)
        else:
            flush()
            if key is not None:
                current = [rec]
                current_key = key
    flush()
    return tuple(groups)
