"""Déplacements parallèles de même gabarit — chantier 15.

Détecte, **indépendamment des chaînes de quintes** de `rootmotion.core`,
les runs maximaux d'au moins deux déplacements parallèles entre sonorités
consécutives d'une `sonority.sequence.SequenceAnalysis` (ou, par
commodité, d'une suite brute de sonorités/touches relue par
`analyze_sequence`) :

- la qualité lue reste **strictement identique** d'un bout à l'autre de
  chaque arête (donc de tout le run) ;
- toutes les touches appariées par l'appariement glouton existant
  (`sonority.voice_leading.sequence_voice_leading`) se déplacent du
  **même nombre non nul de demi-tons littéraux** : le décalage est lu sur
  les touches enregistrées appariées, jamais déduit des seules classes
  de hauteur.

Un appariement non uniforme — par exemple un déplacement uniforme en
classes de hauteur mais avec un saut d'octave qui rompt l'uniformité
des touches — est une **rupture** explicite (`shift=None`), jamais un
décalage uniforme fabriqué. Un appariement provenant de touches
insuffisantes (aucune ou une seule touche appariée, ou des nombres de
touches distincts des deux côtés, donc des touches non appariées) est
**inconnu** explicite, sans identité de voix inventée : l'appariement
glouton ne crée pas d'identité de voix, il couple seulement les touches
les plus proches. Un décalage nul (répétition) ou un changement de
qualité coupe aussi le run.

Une arête dont l'intervalle de fondamentales en classes (`core`) vaut
+5 modulo 12 est exclue des chaînes parallèles (raison
``descending_fifth_overlap``) : une chaîne parallèle n'est donc jamais
aussi rendue comme chaîne de quintes descendantes pour les mêmes
arêtes ; la détection des quintes reste celle de `rootmotion.core`.

Cette géométrie de déplacement parallèle ne prouve ni l'absence de
fonction tonale ni l'arrivée d'une dominante : elle décrit un
déplacement littéral uniforme de touches, rien de plus.
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass
from enum import Enum

from ..sonority.models import Sonority
from ..sonority.qualities import Quality
from ..sonority.sequence import SequenceAnalysis, Step, analyze_sequence
from ..sonority.voice_leading import VoiceLeading, VoiceMove, sequence_voice_leading
from .core import classify_root_motion

__all__ = [
    "PARALLEL_NOTICE",
    "GEOMETRY_NOTICE",
    "ParallelStepStatus",
    "ParallelStep",
    "ParallelEdge",
    "ParallelChain",
    "ParallelAnalysis",
    "classify_parallel_steps",
    "analyze_parallel",
    "detect_parallel_chains",
    "find_parallel_chains",
]


#: Mention portée par chaque chaîne détectée.
PARALLEL_NOTICE = (
    "déplacement parallèle géométrique : toutes les touches appariées "
    "se déplacent littéralement du même nombre de demi-tons, qualité "
    "identique ; cette géométrie ne prouve ni l'absence de fonction "
    "tonale ni l'arrivée d'une dominante"
)

GEOMETRY_NOTICE = PARALLEL_NOTICE

#: Entrée acceptée : séquence déjà lue, ou suite brute de sonorités/touches.
ParallelSource = SequenceAnalysis | Sequence[Sonority | Sequence[int]]


class ParallelStepStatus(str, Enum):
    """Statut explicite d'un pas adjacent au regard du déplacement parallèle."""

    UNIFORM = "uniform"
    RUPTURE = "rupture"
    UNKNOWN = "unknown"


@dataclass(frozen=True, slots=True)
class ParallelStep:
    """Classification d'un pas adjacent source -> cible.

    `shift` est le décalage littéral commun en demi-tons, présent
    seulement si toutes les touches appariées se déplacent du même
    nombre ; il vaut `None` quand l'appariement n'est pas uniforme ou
    provient de touches insuffisantes. `root_interval_pc` est un
    contexte en classes de hauteur modulo 12, jamais la source du
    décalage.
    """

    from_index: int
    to_index: int
    from_root: int
    to_root: int
    from_quality: Quality
    to_quality: Quality
    shift: int | None
    status: ParallelStepStatus
    reasons: tuple[str, ...]
    moves: tuple[VoiceMove, ...]
    from_keys: tuple[int, ...]
    to_keys: tuple[int, ...]
    root_interval_pc: int

    @property
    def index(self) -> int:
        return self.to_index

    @property
    def literal_shift(self) -> int | None:
        return self.shift

    @property
    def intervals(self) -> tuple[int, ...]:
        return tuple(m.interval for m in self.moves)

    @property
    def eligible(self) -> bool:
        return self.status is ParallelStepStatus.UNIFORM

    @property
    def is_parallel(self) -> bool:
        return self.eligible

    @property
    def rupture(self) -> bool:
        return self.status is ParallelStepStatus.RUPTURE

    @property
    def unknown(self) -> bool:
        return self.status is ParallelStepStatus.UNKNOWN

    @property
    def rupture_reasons(self) -> tuple[str, ...]:
        return self.reasons

    def to_dict(self) -> dict[str, object]:
        return {
            "index": self.index,
            "from_index": self.from_index,
            "to_index": self.to_index,
            "status": self.status.value,
            "eligible": self.eligible,
            "rupture": self.rupture,
            "unknown": self.unknown,
            "shift": self.shift,
            "literal_shift": self.shift,
            "intervals": list(self.intervals),
            "moves": [m.to_dict() for m in self.moves],
            "from_keys": list(self.from_keys),
            "to_keys": list(self.to_keys),
            "from_root": self.from_root,
            "to_root": self.to_root,
            "root_interval_pc": self.root_interval_pc,
            "from_quality": self.from_quality.value,
            "to_quality": self.to_quality.value,
            "reasons": list(self.reasons),
            "rupture_reasons": list(self.reasons),
            "pairing": "glouton (sequence_voice_leading), sans identite de voix",
            "voice_identity_established": False,
        }


#: Une arête de chaîne parallèle est un pas classifié uniforme.
ParallelEdge = ParallelStep


@dataclass(frozen=True, slots=True)
class ParallelChain:
    """Run maximal d'au moins deux arêtes parallèles uniformes consécutives."""

    edges: tuple[ParallelStep, ...]
    notice: str = PARALLEL_NOTICE

    @property
    def steps(self) -> tuple[ParallelStep, ...]:
        return self.edges

    @property
    def edge_count(self) -> int:
        return len(self.edges)

    @property
    def shifts(self) -> tuple[int, ...]:
        return tuple(e.shift for e in self.edges if e.shift is not None)

    @property
    def literal_shifts(self) -> tuple[int, ...]:
        return self.shifts

    @property
    def constant_shift(self) -> bool:
        shifts = self.shifts
        return len(shifts) == len(self.edges) and len(set(shifts)) == 1

    @property
    def is_constant_shift(self) -> bool:
        return self.constant_shift

    @property
    def quality(self) -> Quality:
        return self.edges[0].from_quality

    @property
    def qualities(self) -> tuple[Quality, ...]:
        if not self.edges:
            return ()
        return (self.edges[0].from_quality,) + tuple(
            e.to_quality for e in self.edges
        )

    @property
    def roots(self) -> tuple[int, ...]:
        if not self.edges:
            return ()
        return (self.edges[0].from_root,) + tuple(e.to_root for e in self.edges)

    @property
    def sonority_indices(self) -> tuple[int, ...]:
        if not self.edges:
            return ()
        return (self.edges[0].from_index,) + tuple(
            e.to_index for e in self.edges
        )

    @property
    def original_indices(self) -> tuple[int, ...]:
        return self.sonority_indices

    def to_dict(self) -> dict[str, object]:
        return {
            "edge_count": self.edge_count,
            "shifts": list(self.shifts),
            "literal_shifts": list(self.literal_shifts),
            "constant_shift": self.constant_shift,
            "quality": self.quality.value if self.edges else None,
            "qualities": [q.value for q in self.qualities],
            "roots": list(self.roots),
            "sonority_indices": list(self.sonority_indices),
            "original_indices": list(self.original_indices),
            "edges": [e.to_dict() for e in self.edges],
            "steps": [e.to_dict() for e in self.edges],
            "notice": self.notice,
            "tonal_function_established": False,
            "dominant_arrival_established": False,
            "descending_fifth_chain": False,
            "is_descending_fifth_chain": False,
        }


@dataclass(frozen=True, slots=True)
class ParallelAnalysis:
    """Pas classifiés et chaînes parallèles d'une séquence de sonorités."""

    steps: tuple[ParallelStep, ...]
    chains: tuple[ParallelChain, ...]
    sonority_count: int = 0

    @property
    def length(self) -> int:
        return len(self.steps)

    @property
    def eligible_steps(self) -> tuple[ParallelStep, ...]:
        return tuple(s for s in self.steps if s.eligible)

    @property
    def parallel_chains(self) -> tuple[ParallelChain, ...]:
        return self.chains

    def to_dict(self) -> dict[str, object]:
        return {
            "sonority_count": self.sonority_count,
            "step_count": self.length,
            "eligible_count": len(self.eligible_steps),
            "steps": [s.to_dict() for s in self.steps],
            "chains": [c.to_dict() for c in self.chains],
            "parallel_chains": [c.to_dict() for c in self.chains],
        }

    def summary(self) -> str:
        lines = [
            f"{self.sonority_count} sonorites, {self.length} pas classes",
            f"  {len(self.chains)} chaine(s) parallele(s)",
        ]
        for step in self.steps:
            if step.unknown:
                lines.append(
                    f"  pas {step.from_index}->{step.to_index} : inconnu "
                    f"({', '.join(step.reasons)}), aucun decalage uniforme"
                )
            elif step.rupture:
                lines.append(
                    f"  pas {step.from_index}->{step.to_index} : rupture "
                    f"({', '.join(step.reasons)})"
                )
            else:
                lines.append(
                    f"  pas {step.from_index}->{step.to_index} : "
                    f"decalage litteral uniforme {step.shift:+d} demi-tons"
                )
        for chain in self.chains:
            lines.append(
                f"  chaine {list(chain.sonority_indices)} : decalages "
                f"{list(chain.shifts)}, constant_shift={chain.constant_shift}"
            )
        return "\n".join(lines)


def _coerce_sequence(
    source: ParallelSource,
) -> SequenceAnalysis:
    """Accepte une `SequenceAnalysis` ou une suite brute relue par `analyze_sequence`."""
    if isinstance(source, SequenceAnalysis):
        return source
    return analyze_sequence(source)


def _parallel_step(
    previous: Step,
    current: Step,
    leading: VoiceLeading,
    core_interval_pc: int | None,
) -> ParallelStep:
    intervals = tuple(m.interval for m in leading.moves)
    common_shift: int | None = None
    if intervals and all(i == intervals[0] for i in intervals):
        common_shift = intervals[0]

    insufficient = (
        not leading.moves
        or len(leading.moves) < 2
        or len(leading.from_keys) != len(leading.to_keys)
        or len(leading.moves) != len(leading.from_keys)
    )

    reasons: list[str] = []
    if insufficient:
        reasons.append("insufficient_paired_keys")
        if len(leading.from_keys) != len(leading.to_keys):
            reasons.append("unpaired_keys")
    if previous.quality is not current.quality:
        reasons.append("quality_change")
    if intervals and common_shift is None:
        reasons.append("non_uniform_shift")
    if common_shift == 0:
        reasons.append("zero_shift")
    if (
        common_shift not in (None, 0)
        and core_interval_pc == 5
    ):
        reasons.append("descending_fifth_overlap")

    if insufficient:
        status = ParallelStepStatus.UNKNOWN
    elif reasons:
        status = ParallelStepStatus.RUPTURE
    else:
        status = ParallelStepStatus.UNIFORM

    shift = None if insufficient else common_shift
    return ParallelStep(
        from_index=previous.index,
        to_index=current.index,
        from_root=previous.root % 12,
        to_root=current.root % 12,
        from_quality=previous.quality,
        to_quality=current.quality,
        shift=shift,
        status=status,
        reasons=tuple(reasons),
        moves=leading.moves,
        from_keys=leading.from_keys,
        to_keys=leading.to_keys,
        root_interval_pc=(current.root - previous.root) % 12,
    )


def classify_parallel_steps(
    source: ParallelSource,
) -> tuple[ParallelStep, ...]:
    """Classifie chaque pas adjacent : uniforme, rupture ou inconnu explicite.

    L'appariement des touches vient de
    `sonority.voice_leading.sequence_voice_leading` appliqué aux
    sonorités lues de la séquence ; aucun décalage n'est déduit des
    seules classes de hauteur.
    """
    sequence = _coerce_sequence(source)
    sonorities: tuple[Sonority, ...] = tuple(
        step.lecture.sonority for step in sequence.steps
    )
    leadings = sequence_voice_leading(sonorities)
    core_by_from_index = {
        s.from_index: s.interval_pc for s in classify_root_motion(sequence).steps
    }
    return tuple(
        _parallel_step(
            sequence.steps[i - 1],
            sequence.steps[i],
            leadings[i - 1],
            core_by_from_index.get(sequence.steps[i - 1].index),
        )
        for i in range(1, len(sequence.steps))
    )


def _chains_from_steps(
    steps: tuple[ParallelStep, ...],
) -> tuple[ParallelChain, ...]:
    chains: list[ParallelChain] = []
    run: list[ParallelStep] = []

    def flush() -> None:
        if len(run) >= 2:
            chains.append(ParallelChain(edges=tuple(run)))
        run.clear()

    for step in steps:
        if not step.eligible:
            flush()
            continue
        if run and step.from_index != run[-1].to_index:
            flush()
        run.append(step)
    flush()
    return tuple(chains)


def detect_parallel_chains(
    source: ParallelSource,
) -> tuple[ParallelChain, ...]:
    """Runs maximaux d'au moins deux arêtes parallèles uniformes consécutives.

    Une seule arête uniforme ne produit aucune chaîne. Toute rupture ou
    tout inconnu coupe le run sans fusion au travers du pas fautif. Les
    arêtes relevant aussi d'une chaîne de quintes descendantes en
    classes (+5 modulo 12, éligibles dans `rootmotion.core`) sont
    exclues : aucune arête d'une chaîne parallèle rendue ici ne peut
    être aussi une arête de chaîne de quintes. Aucune fonction tonale
    ni arrivée de dominante n'est déduite de cette géométrie.
    """
    return _chains_from_steps(classify_parallel_steps(source))


find_parallel_chains = detect_parallel_chains


def analyze_parallel(
    source: ParallelSource,
) -> ParallelAnalysis:
    """Pas classifiés et chaînes parallèles d'une séquence de sonorités."""
    sequence = _coerce_sequence(source)
    steps = classify_parallel_steps(sequence)
    return ParallelAnalysis(
        steps=steps,
        chains=_chains_from_steps(steps),
        sonority_count=len(sequence.steps),
    )
