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

Au-dessus de cette classification, les chaînes de quintes descendantes
sont détectées : les répétitions contiguës identiques (même fondamentale,
même qualité, même figure en position fondamentale) sont d'abord
regroupées en conservant la liste des indices d'origine, puis les runs
maximaux d'au moins deux déplacements successifs de fondamentale à +5
demi-tons modulo 12 sont rendus, toutes qualités exactes en position
fondamentale confondues. Une seule arête +5 n'est pas une chaîne ; un
changement d'intervalle ou une rupture d'éligibilité coupe le run sans
fusion au travers du pas fautif. Aucune fonction tonale ni modulation
n'est déduite de la seule régularité des fondamentales.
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
    "RegroupedSonority",
    "DescendingFifthEdge",
    "DescendingFifthChain",
    "FUNCTION_MODULATION_NOTICE",
    "lecture_rupture_reasons",
    "root_motion_step",
    "classify_root_motion",
    "analyze_root_motion",
    "regroup_contiguous_repeats",
    "regrouped_root_motion_steps",
    "detect_descending_fifth_chains",
    "find_descending_fifth_chains",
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


# --------------------------------------------------------------------------- #
# Chaînes de quintes descendantes (runs maximaux d'arêtes +5)
# --------------------------------------------------------------------------- #

#: Mention portée par chaque chaîne détectée.
FUNCTION_MODULATION_NOTICE = (
    "fonction tonale et modulation non établies par la seule régularité "
    "des fondamentales : chaîne descriptive en classes de hauteur "
    "modulo 12, sans déduction de fonction, de cadence ni de modulation"
)


@dataclass(frozen=True, slots=True)
class RegroupedSonority:
    """Sonorité d'origine, ou groupe de répétitions contiguës identiques.

    Deux sonorités adjacentes n'appartiennent au même groupe que si
    fondamentale, qualité **et** figure sont identiques (figure brute de
    la lecture : position fondamentale = ``""``). Les indices d'origine
    sont conservés tels quels, dans l'ordre.
    """

    root: int
    quality: Quality
    figure: str
    original_indices: tuple[int, ...]

    @property
    def representative_index(self) -> int:
        return self.original_indices[0]

    @property
    def is_repetition_group(self) -> bool:
        return len(self.original_indices) > 1

    def to_dict(self) -> dict[str, object]:
        return {
            "root": self.root,
            "quality": self.quality.value,
            "figure": self.figure,
            "original_indices": list(self.original_indices),
        }


def _regroup_sequence(sequence: SequenceAnalysis) -> tuple[RegroupedSonority, ...]:
    groups: list[RegroupedSonority] = []
    for step in sequence.steps:
        root = step.root % 12
        if (
            groups
            and groups[-1].root == root
            and groups[-1].quality is step.quality
            and groups[-1].figure == step.figure
            and step.index == groups[-1].original_indices[-1] + 1
        ):
            groups[-1] = RegroupedSonority(
                root=groups[-1].root,
                quality=groups[-1].quality,
                figure=groups[-1].figure,
                original_indices=groups[-1].original_indices + (step.index,),
            )
        else:
            groups.append(
                RegroupedSonority(
                    root=root,
                    quality=step.quality,
                    figure=step.figure,
                    original_indices=(step.index,),
                )
            )
    return tuple(groups)


def regroup_contiguous_repeats(sequence: SequenceAnalysis) -> tuple[RegroupedSonority, ...]:
    """Regroupe les répétitions contiguës de même fondamentale/qualité/figure fondamentale."""
    return _regroup_sequence(sequence)


def _grouped_steps(
    sequence: SequenceAnalysis,
) -> tuple[tuple[RegroupedSonority, ...], tuple[RootMotionStep, ...]]:
    groups = _regroup_sequence(sequence)
    raw_steps = classify_root_motion(sequence).steps
    step_by_from_index = {s.from_index: s for s in raw_steps}
    grouped: list[RootMotionStep] = []
    for current, nxt in zip(groups, groups[1:]):
        from_index = current.original_indices[-1]
        step = step_by_from_index.get(from_index)
        if step is None:
            continue
        grouped.append(
            RootMotionStep(
                from_index=from_index,
                to_index=nxt.original_indices[0],
                from_root=step.from_root,
                to_root=step.to_root,
                from_quality=step.from_quality,
                to_quality=step.to_quality,
                from_bass_pc=step.from_bass_pc,
                to_bass_pc=step.to_bass_pc,
                from_figure=step.from_figure,
                to_figure=step.to_figure,
                from_completeness=step.from_completeness,
                to_completeness=step.to_completeness,
                from_root_present=step.from_root_present,
                to_root_present=step.to_root_present,
                interval_pc=step.interval_pc,
                rupture_reasons=step.rupture_reasons,
            )
        )
    return groups, tuple(grouped)


def regrouped_root_motion_steps(
    sequence: SequenceAnalysis,
) -> tuple[RootMotionStep, ...]:
    """Pas entre groupes de répétitions : arêtes inter-groupes héritées du pas frontalier.

    Le pas entre deux groupes est celui qui relie la dernière occurrence
    du groupe source à la première du groupe cible, avec son intervalle
    recalculé et son éligibilité hérités du module de classification.
    """
    return _grouped_steps(sequence)[1]


@dataclass(frozen=True, slots=True)
class DescendingFifthEdge:
    """Une arête inter-groupes +5 modulo 12 d'une chaîne."""

    from_group_index: int
    to_group_index: int
    from_root: int
    to_root: int
    from_quality: Quality
    to_quality: Quality
    from_original_indices: tuple[int, ...]
    to_original_indices: tuple[int, ...]
    interval_pc: int = 5

    def to_dict(self) -> dict[str, object]:
        return {
            "from_group_index": self.from_group_index,
            "to_group_index": self.to_group_index,
            "from_root": self.from_root,
            "to_root": self.to_root,
            "from_quality": self.from_quality.value,
            "to_quality": self.to_quality.value,
            "from_original_indices": list(self.from_original_indices),
            "to_original_indices": list(self.to_original_indices),
            "interval_pc": self.interval_pc,
        }


@dataclass(frozen=True, slots=True)
class DescendingFifthChain:
    """Run maximal d'au moins deux arêtes +5 successives entre groupes regroupés."""

    groups: tuple[RegroupedSonority, ...]
    edges: tuple[DescendingFifthEdge, ...]
    notice: str = FUNCTION_MODULATION_NOTICE

    @property
    def edge_count(self) -> int:
        return len(self.edges)

    @property
    def roots(self) -> tuple[int, ...]:
        return tuple(g.root for g in self.groups)

    @property
    def qualities(self) -> tuple[Quality, ...]:
        return tuple(g.quality for g in self.groups)

    @property
    def original_indices(self) -> tuple[tuple[int, ...], ...]:
        return tuple(g.original_indices for g in self.groups)

    def to_dict(self) -> dict[str, object]:
        return {
            "edge_count": self.edge_count,
            "interval_pc": 5,
            "roots": list(self.roots),
            "qualities": [q.value for q in self.qualities],
            "original_indices": [list(idxs) for idxs in self.original_indices],
            "groups": [g.to_dict() for g in self.groups],
            "edges": [e.to_dict() for e in self.edges],
            "notice": self.notice,
            "function_established": False,
            "modulation_established": False,
        }


def detect_descending_fifth_chains(
    sequence: SequenceAnalysis,
) -> tuple[DescendingFifthChain, ...]:
    """Runs maximaux d'au moins deux arêtes +5 entre sonorités regroupées.

    Les répétitions contiguës identiques sont regroupées avant comptage ;
    chaque arête inter-groupes est héritée du pas frontalier entre la
    dernière occurrence du groupe source et la première du groupe cible.
    Un run se termine à la première rupture ou au premier intervalle
    différent de +5 ; les sous-chaînes maximales sont rendues séparément,
    sans fusion au travers du pas fautif. Une seule arête n'est pas une
    chaîne. Toutes qualités exactes en position fondamentale sont
    confondues. Aucune fonction tonale ni modulation n'est déduite.
    """
    groups, steps = _grouped_steps(sequence)
    chains: list[DescendingFifthChain] = []
    last_index_to_group = {
        g.original_indices[-1]: i for i, g in enumerate(groups)
    }
    first_index_to_group = {
        g.original_indices[0]: i for i, g in enumerate(groups)
    }

    run_groups: list[int] = []
    run_edges: list[DescendingFifthEdge] = []

    def flush() -> None:
        if len(run_edges) >= 2:
            chains.append(
                DescendingFifthChain(
                    groups=tuple(groups[i] for i in run_groups),
                    edges=tuple(run_edges),
                )
            )
        run_groups.clear()
        run_edges.clear()

    for step in steps:
        src = last_index_to_group.get(step.from_index)
        dst = first_index_to_group.get(step.to_index)
        if src is None or dst is None or dst != src + 1:
            flush()
            continue
        if step.interval_pc == 5:
            if run_groups and run_groups[-1] != src:
                flush()
            if not run_groups:
                run_groups.append(src)
            run_groups.append(dst)
            run_edges.append(
                DescendingFifthEdge(
                    from_group_index=src,
                    to_group_index=dst,
                    from_root=step.from_root,
                    to_root=step.to_root,
                    from_quality=step.from_quality,
                    to_quality=step.to_quality,
                    from_original_indices=groups[src].original_indices,
                    to_original_indices=groups[dst].original_indices,
                )
            )
        else:
            flush()
    flush()
    return tuple(chains)


find_descending_fifth_chains = detect_descending_fifth_chains
