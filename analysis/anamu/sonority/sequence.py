"""Analyse de sequences de sonorites — chantier 01 (H01).

Unifie a l'echelle d'une **progression** les renversements, basses
independantes et notes etrangeres : chaque sonorite est lue par le meme noyau
(`lire`), puis les **mouvements** entre lectures sont exposes.

Cas vises :

- enchainement de renversements (basse descendante/ascendante, figures
  successives) ;
- basse a pedale ou basse independante repetee ;
- transition complet -> incomplet (coquille, sans fondamentale) ;
- notes etrangeres recurrentes vs. isolees.

Aucun mouvement n'est qualifie de « bonne conduite » : le module decrit,
il ne juge pas.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Sequence

from .models import Sonority
from .qualities import Quality
from .reading import Lecture, lire, lire_avec_alternatives


@dataclass(frozen=True, slots=True)
class Step:
    """Lecture d'une sonorite dans une sequence + contexte du pas precedent."""

    index: int
    lecture: Lecture
    bass_interval: int | None
    root_interval: int | None
    figure_change: bool
    completeness_change: bool
    shared_pcs: tuple[int, ...]
    foreign_bass: bool
    non_chord_tones: tuple[int, ...]

    @property
    def root(self) -> int:
        return self.lecture.root

    @property
    def quality(self) -> Quality:
        return self.lecture.quality

    @property
    def figure(self) -> str:
        return self.lecture.figure

    @property
    def bass_pc(self) -> int:
        return self.lecture.bass_pc

    def to_dict(self) -> dict[str, object]:
        return {
            "index": self.index,
            "root": self.root,
            "quality": self.quality.value,
            "figure": self.figure,
            "bass_pc": self.bass_pc,
            "bass_interval": self.bass_interval,
            "root_interval": self.root_interval,
            "figure_change": self.figure_change,
            "completeness_change": self.completeness_change,
            "shared_pcs": list(self.shared_pcs),
            "foreign_bass": self.foreign_bass,
            "non_chord_tones": list(self.non_chord_tones),
        }


@dataclass(frozen=True, slots=True)
class SequenceAnalysis:
    """Analyse d'une progression de sonorites."""

    steps: tuple[Step, ...]
    bass_motion: tuple[int, ...]
    root_motion: tuple[int, ...]
    figure_pattern: tuple[str, ...]
    completeness_pattern: tuple[str, ...]
    pedal_bass: bool
    has_independent_bass: bool
    has_rootless: bool
    recurrent_non_chord: tuple[int, ...]

    @property
    def length(self) -> int:
        return len(self.steps)

    @property
    def inversion_steps(self) -> int:
        return sum(1 for s in self.steps if s.figure not in ("",) and not s.foreign_bass)

    @property
    def incomplete_steps(self) -> int:
        return sum(1 for s in self.steps if s.lecture.incomplete)

    def to_dict(self) -> dict[str, object]:
        return {
            "length": self.length,
            "steps": [s.to_dict() for s in self.steps],
            "bass_motion": list(self.bass_motion),
            "root_motion": list(self.root_motion),
            "figure_pattern": list(self.figure_pattern),
            "completeness_pattern": list(self.completeness_pattern),
            "pedal_bass": self.pedal_bass,
            "has_independent_bass": self.has_independent_bass,
            "has_rootless": self.has_rootless,
            "recurrent_non_chord": list(self.recurrent_non_chord),
            "inversion_steps": self.inversion_steps,
            "incomplete_steps": self.incomplete_steps,
        }

    def summary(self) -> str:
        lines = [
            f"progression de {self.length} sonorites",
            f"  figures: {', '.join(self.figure_pattern)}",
            f"  basse: {self.bass_motion}",
            f"  fondamentales: {self.root_motion}",
            f"  completude: {', '.join(self.completeness_pattern)}",
        ]
        if self.pedal_bass:
            lines.append("  basse a pedale detectee")
        if self.has_independent_bass:
            lines.append("  basse independante dans la progression")
        if self.has_rootless:
            lines.append("  accord sans fondamentale dans la progression")
        if self.recurrent_non_chord:
            lines.append(f"  notes etrangeres recurrentes: {list(self.recurrent_non_chord)}")
        return "\n".join(lines)


def analyze_sequence(
    sonorities: Sequence[Sonority | Sequence[int]],
    *,
    bass_pcs: Sequence[int | None] | None = None,
) -> SequenceAnalysis:
    """Lit une progression de sonorites et expose les mouvements.

    Chaque element est une `Sonority` ou un iterable de touches MIDI.
    `bass_pcs` force la basse de lecture (sinon basse enregistree).
    """
    items: list[Sonority] = []
    for entry in sonorities:
        if isinstance(entry, Sonority):
            items.append(entry)
        else:
            items.append(Sonority.from_keys(int(k) for k in entry))  # type: ignore[union-attr]
    if not items:
        raise ValueError("progression vide")
    if bass_pcs is not None and len(bass_pcs) != len(items):
        raise ValueError("bass_pcs doit avoir la meme longueur que la progression")

    lectures: list[Lecture] = []
    for i, sonority in enumerate(items):
        bass = None if bass_pcs is None else bass_pcs[i]
        lectures.append(lire(sonority, bass_pc=bass))

    steps: list[Step] = []
    for i, lecture in enumerate(lectures):
        if i == 0:
            steps.append(
                Step(
                    index=0,
                    lecture=lecture,
                    bass_interval=None,
                    root_interval=None,
                    figure_change=False,
                    completeness_change=False,
                    shared_pcs=lecture.sonority.pitch_classes,
                    foreign_bass=lecture.foreign_bass,
                    non_chord_tones=lecture.non_chord_tones,
                )
            )
            continue
        previous = lectures[i - 1]
        bass_interval = (lecture.bass_pc - previous.bass_pc) % 12
        if bass_interval > 6:
            bass_interval -= 12
        root_interval = (lecture.root - previous.root) % 12
        if root_interval > 6:
            root_interval -= 12
        shared = tuple(
            sorted(set(lecture.sonority.pitch_classes) & set(previous.sonority.pitch_classes))
        )
        steps.append(
            Step(
                index=i,
                lecture=lecture,
                bass_interval=bass_interval,
                root_interval=root_interval,
                figure_change=lecture.figure != previous.figure,
                completeness_change=lecture.completeness.kind != previous.completeness.kind,
                shared_pcs=shared,
                foreign_bass=lecture.foreign_bass,
                non_chord_tones=lecture.non_chord_tones,
            )
        )

    bass_motion = tuple(s.bass_interval for s in steps if s.bass_interval is not None)
    root_motion = tuple(s.root_interval for s in steps if s.root_interval is not None)
    figure_pattern = tuple(s.figure or "fondamentale" for s in steps)
    completeness_pattern = tuple(s.lecture.completeness.kind for s in steps)

    pedal = len(items) >= 2 and all(items[i].bass_pc == items[0].bass_pc for i in range(len(items)))
    has_independent = any(s.foreign_bass for s in steps)
    has_rootless = any(s.lecture.rootless for s in steps)

    # notes etrangeres recurrentes : presentes dans au moins la moitie des pas
    non_chord_counts: dict[int, int] = {}
    for s in steps:
        for key in s.non_chord_tones:
            non_chord_counts[key] = non_chord_counts.get(key, 0) + 1
    threshold = max(2, (len(steps) + 1) // 2)
    recurrent = tuple(sorted(k for k, c in non_chord_counts.items() if c >= threshold))

    return SequenceAnalysis(
        steps=tuple(steps),
        bass_motion=bass_motion,
        root_motion=root_motion,
        figure_pattern=figure_pattern,
        completeness_pattern=completeness_pattern,
        pedal_bass=pedal,
        has_independent_bass=has_independent,
        has_rootless=has_rootless,
        recurrent_non_chord=recurrent,
    )


def inversion_chain(sonorities: Sequence[Sonority | Sequence[int]]) -> tuple[str, ...]:
    """Figures successives d'une progression (raccourci d'analyse)."""
    return analyze_sequence(sonorities).figure_pattern


def bass_line(sonorities: Sequence[Sonority | Sequence[int]]) -> tuple[int, ...]:
    """Classes de hauteur de basse successives."""
    items = [
        s if isinstance(s, Sonority) else Sonority.from_keys(int(k) for k in s)
        for s in sonorities
    ]
    return tuple(s.bass_pc for s in items)
