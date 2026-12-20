"""Pas de fondamentales d'une séquence de sonorités — chantier 15.

Adapte le contrat historique ``harmony.root_motion_chain`` aux lectures
sonority existantes (`sonority.sequence.SequenceAnalysis`/`Step`,
`sonority.reading.Lecture`) : pour chaque pas adjacent, les fondamentales,
l'intervalle modulo 12 et l'éligibilité au calcul de chaîne sont exposés,
sans réimplémenter `harmonic_sequences.py` ni modifier le moteur historique.

L'intervalle est **recalculé** en classes de hauteur modulo 12
(`(cible - source) % 12`, dans 0..11) : la normalisation historique des
`Step` (repli dans -6..+6) n'est pas héritée, pas plus qu'une direction
littérale. En classes, +5 correspond à l'équivalence d'une quinte
descendante ; la direction littérale (quinte descendante contre quarte
ascendante) n'est jamais affirmée quand seules les classes sont connues.

Un pas n'est éligible que si ses **deux** lectures sont éligibles, jamais
converties en position fondamentale :

- lecture renversée (basse membre du noyau, hors fondamentale) : rupture ;
- basse étrangère (basse indépendante, hors noyau) : rupture ;
- lecture sans fondamentale (fondamentale absente, déclarée non lue) :
  rupture ;
- qualité non lue (tierce absente — quinte seule — ou incomplétude hors
  coquille : la qualité maj/min ne peut pas être tranchée) : rupture.

Une coquille sans quinte (fondamentale + tierce [+ septième], quinte omise)
reste admissible seulement si la fondamentale est lue (présente) et portée
par la basse, c'est-à-dire en position fondamentale. Toute rupture est
explicite, avec sa raison, et aucun intervalle de chaîne n'est fabriqué
pour le pas concerné (`interval_pc=None`) ; les fondamentales candidates
restent exposées à titre de contexte.
"""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum

from ..sonority.qualities import Quality
from ..sonority.reading import Lecture
from ..sonority.sequence import SequenceAnalysis, Step

__all__ = [
    "RuptureReason",
    "RootMotionStep",
    "RootMotionAnalysis",
    "lecture_rupture_reasons",
    "root_motion_step",
    "classify_root_motion",
    "analyze_root_motion",
]


class RuptureReason(str, Enum):
    """Raison explicite pour laquelle une lecture ne peut pas entrer en chaîne."""

    INVERTED = "inverted"
    FOREIGN_BASS = "foreign_bass"
    ROOTLESS = "rootless"
    QUALITY_UNREAD = "quality_unread"


_ADMISSIBLE_KINDS = ("complet", "coquille")


def lecture_rupture_reasons(lecture: Lecture) -> tuple[RuptureReason, ...]:
    """Raisons pour lesquelles une lecture ne peut pas entrer en chaîne.

    Vide si la lecture est éligible : fondamentale lue et portée par la
    basse (position fondamentale, basse non étrangère), qualité lue
    (accord complet, ou coquille sans quinte dans ces conditions).
    """
    reasons: list[RuptureReason] = []
    root_present = lecture.fundamental.root_present and not lecture.rootless
    bass_is_root = lecture.bass_pc == lecture.root
    if not root_present:
        reasons.append(RuptureReason.ROOTLESS)
    if lecture.foreign_bass or lecture.inversion.independent_bass:
        reasons.append(RuptureReason.FOREIGN_BASS)
    elif not lecture.inversion.is_root_position:
        reasons.append(RuptureReason.INVERTED)
    kind = lecture.completeness.kind
    if kind == "coquille":
        if not (root_present and bass_is_root):
            if RuptureReason.INVERTED not in reasons and RuptureReason.FOREIGN_BASS not in reasons:
                reasons.append(RuptureReason.INVERTED)
            if not root_present and RuptureReason.ROOTLESS not in reasons:
                reasons.append(RuptureReason.ROOTLESS)
    elif kind != "sans fondamentale" and kind not in _ADMISSIBLE_KINDS:
        reasons.append(RuptureReason.QUALITY_UNREAD)
    return tuple(reasons)


def _interval_label(interval_pc: int) -> str:
    if interval_pc == 5:
        return (
            "+5 demi-tons modulo 12 (classes de hauteur) : équivalent en "
            "classes à une quinte descendante ; direction littérale "
            "inconnue (quinte descendante ou quarte ascendante)"
        )
    unit = "demi-ton" if interval_pc == 1 else "demi-tons"
    return f"+{interval_pc} {unit} modulo 12 (classes de hauteur)"


@dataclass(frozen=True, slots=True)
class RootMotionStep:
    """Un pas adjacent source -> cible d'une séquence de sonorités."""

    from_index: int
    to_index: int
    from_root: int
    to_root: int
    from_quality: Quality
    to_quality: Quality
    from_bass_pc: int
    to_bass_pc: int
    from_figure: str
    to_figure: str
    from_completeness: str
    to_completeness: str
    from_root_present: bool
    to_root_present: bool
    interval_pc: int | None
    rupture_reasons: tuple[str, ...]

    @property
    def index(self) -> int:
        return self.to_index

    @property
    def eligible(self) -> bool:
        return self.interval_pc is not None

    @property
    def rupture(self) -> bool:
        return not self.eligible

    @property
    def is_plus_five_pc(self) -> bool:
        return self.interval_pc == 5

    @property
    def literal_direction_known(self) -> bool:
        return False

    @property
    def interval_label(self) -> str | None:
        if self.interval_pc is None:
            return None
        return _interval_label(self.interval_pc)

    def to_dict(self) -> dict[str, object]:
        return {
            "index": self.index,
            "from_index": self.from_index,
            "to_index": self.to_index,
            "from_root": self.from_root,
            "to_root": self.to_root,
            "from_quality": self.from_quality.value,
            "to_quality": self.to_quality.value,
            "from_bass_pc": self.from_bass_pc,
            "to_bass_pc": self.to_bass_pc,
            "from_figure": self.from_figure,
            "to_figure": self.to_figure,
            "from_completeness": self.from_completeness,
            "to_completeness": self.to_completeness,
            "from_root_present": self.from_root_present,
            "to_root_present": self.to_root_present,
            "interval_pc": self.interval_pc,
            "interval_label": self.interval_label,
            "eligible": self.eligible,
            "rupture": self.rupture,
            "rupture_reasons": list(self.rupture_reasons),
            "literal_direction": None,
            "literal_direction_known": False,
        }


def root_motion_step(previous: Step, current: Step) -> RootMotionStep:
    """Classifie le pas `previous` -> `current` sans hériter de `Step.root_interval`."""
    reasons: list[str] = []
    for side, lecture in (("source", previous.lecture), ("target", current.lecture)):
        for reason in lecture_rupture_reasons(lecture):
            reasons.append(f"{side}_{reason.value}")
    eligible = not reasons
    interval_pc = (current.root - previous.root) % 12 if eligible else None
    return RootMotionStep(
        from_index=previous.index,
        to_index=current.index,
        from_root=previous.root % 12,
        to_root=current.root % 12,
        from_quality=previous.quality,
        to_quality=current.quality,
        from_bass_pc=previous.bass_pc % 12,
        to_bass_pc=current.bass_pc % 12,
        from_figure=previous.figure,
        to_figure=current.figure,
        from_completeness=previous.lecture.completeness.kind,
        to_completeness=current.lecture.completeness.kind,
        from_root_present=previous.lecture.fundamental.root_present,
        to_root_present=current.lecture.fundamental.root_present,
        interval_pc=interval_pc,
        rupture_reasons=tuple(reasons),
    )


@dataclass(frozen=True, slots=True)
class RootMotionAnalysis:
    """Pas de fondamentales d'une séquence, éligibles et ruptures explicites."""

    steps: tuple[RootMotionStep, ...]
    roots: tuple[int, ...] = ()
    qualities: tuple[Quality, ...] = ()
    sonority_count: int = 0

    @property
    def length(self) -> int:
        return len(self.steps)

    @property
    def eligible_steps(self) -> tuple[RootMotionStep, ...]:
        return tuple(s for s in self.steps if s.eligible)

    @property
    def rupture_steps(self) -> tuple[RootMotionStep, ...]:
        return tuple(s for s in self.steps if s.rupture)

    @property
    def eligible_intervals(self) -> tuple[int, ...]:
        return tuple(
            s.interval_pc for s in self.steps if s.interval_pc is not None
        )

    def to_dict(self) -> dict[str, object]:
        return {
            "sonority_count": self.sonority_count,
            "step_count": self.length,
            "eligible_count": len(self.eligible_steps),
            "rupture_count": len(self.rupture_steps),
            "roots": list(self.roots),
            "qualities": [q.value for q in self.qualities],
            "steps": [s.to_dict() for s in self.steps],
            "eligible_intervals": list(self.eligible_intervals),
        }

    def summary(self) -> str:
        lines = [
            f"{self.sonority_count} sonorites, {self.length} pas de fondamentales",
            f"  fondamentales (classes): {list(self.roots)}",
            f"  intervalles eligibles modulo 12: {list(self.eligible_intervals)}",
        ]
        for step in self.steps:
            if step.rupture:
                lines.append(
                    f"  pas {step.from_index}->{step.to_index} : rupture "
                    f"({', '.join(step.rupture_reasons)}), aucun intervalle de chaine"
                )
            elif step.is_plus_five_pc:
                lines.append(
                    f"  pas {step.from_index}->{step.to_index} : {step.interval_label}"
                )
        return "\n".join(lines)


def classify_root_motion(sequence: SequenceAnalysis) -> RootMotionAnalysis:
    """Classifie chaque pas adjacent d'une `SequenceAnalysis` existante."""
    steps = tuple(
        root_motion_step(sequence.steps[i - 1], sequence.steps[i])
        for i in range(1, len(sequence.steps))
    )
    return RootMotionAnalysis(
        steps=steps,
        roots=tuple(s.root % 12 for s in sequence.steps),
        qualities=tuple(s.quality for s in sequence.steps),
        sonority_count=len(sequence.steps),
    )


analyze_root_motion = classify_root_motion
