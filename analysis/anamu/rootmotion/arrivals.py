"""Arrivées de dominante annotées arête par arête — chantier 15.

Ce module consomme les deux détecteurs déjà livrés — chaînes maximales de
quintes descendantes (`rootmotion.core.detect_descending_fifth_chains`) et
déplacements parallèles de même gabarit
(`rootmotion.parallel.detect_parallel_chains`) — et évalue, **séparément de
la régularité** qui a produit chaque chaîne, si une arête porte une arrivée
de dominante compatible :

- la source doit être une dominante candidate établie : une qualité de
  septième de dominante **lue** (`sonority.qualities.Quality.DOM7`) en
  position fondamentale, fondamentale portée par la basse — c'est-à-dire
  une lecture source sans rupture au sens de
  `rootmotion.core.lecture_rupture_reasons` ;
- la fondamentale cible attendue vaut la fondamentale source +5 demi-tons
  modulo 12 ;
- cette cible attendue doit être **effectivement observée** : la
  fondamentale cible lue vaut exactement cette classe attendue.

Une triade majeure seule ne suffit jamais à déclarer une source dominante
candidate : sans septième de dominante lue, la qualité reste sans conclusion
hors cible déclarée par ailleurs, et l'arête est rendue avec zéro arrivée
compatible explicite, sans effacer la chaîne détectée. Une source dom7 dont
la cible observée n'est pas la fondamentale attendue est rendue comme cible
différente (`different_target`), jamais comme arrivée. Toute rupture de
lecture (renversement, basse étrangère, sans fondamentale, qualité non lue)
rend l'arête **inconcluante** plutôt qu'une absence fabriquée.

L'absence d'arrivée compatible sur une arête ne certifie ni l'absence de
fonction ni l'absence de tonalité. Aucun verdict de cadence, de centre tonal
ou de modulation n'est porté sur les arêtes annotées :
`harmony.progression.cadence_at` reste l'autorité cadentielle.
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass
from enum import Enum

from ..sonority.models import Sonority
from ..sonority.qualities import Quality
from ..sonority.sequence import SequenceAnalysis, analyze_sequence
from .core import (
    DescendingFifthChain,
    DescendingFifthEdge,
    detect_descending_fifth_chains,
    lecture_rupture_reasons,
)
from .parallel import ParallelChain, ParallelStep, detect_parallel_chains

__all__ = [
    "ARRIVAL_NOTICE",
    "DESCENDING_FIFTH_CHAIN_KIND",
    "PARALLEL_CHAIN_KIND",
    "DominantArrivalAnalysis",
    "DominantArrivalEdge",
    "DominantArrivalSource",
    "DominantArrivalStatus",
    "AnnotatedDescendingFifthChain",
    "AnnotatedParallelChain",
    "annotate_dominant_arrivals",
    "analyze_dominant_arrivals",
    "detect_dominant_arrivals",
    "find_dominant_arrivals",
    "annotate_descending_fifth_chain",
    "annotate_descending_fifth_chains",
    "annotate_parallel_chain",
    "annotate_parallel_chains",
    "annotate_chain",
]

#: Mention portée par chaque arête et chaîne annotée.
ARRIVAL_NOTICE = (
    "arrivée de dominante compatible seulement si la source est une "
    "septième de dominante lue en position fondamentale à la basse et "
    "si la fondamentale cible observée vaut la source +5 modulo 12 ; "
    "l'absence d'arrivée compatible ne certifie ni l'absence de "
    "fonction ni l'absence de tonalité ; aucun verdict de cadence, de "
    "centre tonal ou de modulation n'est porté ici "
    "(harmony.progression.cadence_at reste l'autorité cadentielle)"
)

DESCENDING_FIFTH_CHAIN_KIND = "descending_fifth_chain"
PARALLEL_CHAIN_KIND = "parallel_chain"

#: Entrée acceptée : séquence déjà lue, ou suite brute relue par `analyze_sequence`.
DominantArrivalSource = SequenceAnalysis | Sequence[Sonority | Sequence[int]]


class DominantArrivalStatus(str, Enum):
    """Statut explicite d'une arête au regard de l'arrivée de dominante."""

    COMPATIBLE_ARRIVAL = "compatible_arrival"
    DIFFERENT_TARGET = "different_target"
    SOURCE_NOT_ESTABLISHED_DOMINANT = "source_not_established_dominant"
    INCONCLUSIVE = "inconclusive"


def _classify(
    from_quality: Quality,
    matches_expected: bool,
    source_rupture_reasons: tuple[str, ...],
    target_rupture_reasons: tuple[str, ...],
) -> tuple[DominantArrivalStatus, bool, tuple[str, ...]]:
    candidate = from_quality is Quality.DOM7 and not source_rupture_reasons
    if source_rupture_reasons or target_rupture_reasons:
        reasons: list[str] = []
        reasons.extend(f"source_{r}" for r in source_rupture_reasons)
        reasons.extend(f"target_{r}" for r in target_rupture_reasons)
        reasons.append("rupture_explicite_sans_arrivee_conclue")
        return DominantArrivalStatus.INCONCLUSIVE, candidate, tuple(reasons)
    if from_quality is not Quality.DOM7:
        if from_quality is Quality.MAJ:
            return (
                DominantArrivalStatus.SOURCE_NOT_ESTABLISHED_DOMINANT,
                False,
                (
                    "source_quality_maj_not_dom7",
                    "major_triad_alone_inconclusive_outside_declared_target",
                ),
            )
        return (
            DominantArrivalStatus.SOURCE_NOT_ESTABLISHED_DOMINANT,
            False,
            ("source_quality_not_dom7",),
        )
    if matches_expected:
        return (
            DominantArrivalStatus.COMPATIBLE_ARRIVAL,
            True,
            (
                "dom7_source_established_root_position",
                "observed_target_root_at_expected_plus_5",
            ),
        )
    return (
        DominantArrivalStatus.DIFFERENT_TARGET,
        True,
        (
            "dom7_source_established_root_position",
            "observed_target_root_differs_from_expected_plus_5",
        ),
    )


@dataclass(frozen=True, slots=True)
class DominantArrivalEdge:
    """Une arête annotée : arrivée compatible, ou son absence explicite.

    `compatible_arrival_count` vaut 1 pour une arrivée compatible et 0 dans
    tous les autres cas, y compris sur les arêtes des chaînes détectées qui
    ne portent aucune arrivée : le zéro est rendu par arête, jamais omis.
    """

    from_index: int
    to_index: int
    from_root_pc: int
    to_root_pc: int
    from_quality: Quality
    to_quality: Quality
    status: DominantArrivalStatus
    reasons: tuple[str, ...]
    source_dominant_candidate: bool
    chain_kinds: tuple[str, ...] = ()
    from_group_index: int | None = None
    to_group_index: int | None = None
    from_original_indices: tuple[int, ...] = ()
    to_original_indices: tuple[int, ...] = ()
    notice: str = ARRIVAL_NOTICE

    @property
    def expected_target_root_pc(self) -> int:
        return (self.from_root_pc + 5) % 12

    @property
    def observed_target_root_pc(self) -> int:
        return self.to_root_pc

    @property
    def target_matches_expected(self) -> bool:
        return self.to_root_pc == self.expected_target_root_pc

    @property
    def is_compatible_arrival(self) -> bool:
        return self.status is DominantArrivalStatus.COMPATIBLE_ARRIVAL

    @property
    def compatible_arrival(self) -> bool:
        return self.is_compatible_arrival

    @property
    def compatible_arrival_count(self) -> int:
        return 1 if self.is_compatible_arrival else 0

    @property
    def is_different_target(self) -> bool:
        return self.status is DominantArrivalStatus.DIFFERENT_TARGET

    @property
    def different_target(self) -> bool:
        return self.is_different_target

    @property
    def in_descending_fifth_chain(self) -> bool:
        return DESCENDING_FIFTH_CHAIN_KIND in self.chain_kinds

    @property
    def in_parallel_chain(self) -> bool:
        return PARALLEL_CHAIN_KIND in self.chain_kinds

    def to_dict(self) -> dict[str, object]:
        return {
            "from_index": self.from_index,
            "to_index": self.to_index,
            "from_root_pc": self.from_root_pc,
            "from_root": self.from_root_pc,
            "to_root_pc": self.to_root_pc,
            "to_root": self.to_root_pc,
            "from_quality": self.from_quality.value,
            "to_quality": self.to_quality.value,
            "expected_target_root_pc": self.expected_target_root_pc,
            "expected_target_pc": self.expected_target_root_pc,
            "observed_target_root_pc": self.observed_target_root_pc,
            "target_matches_expected": self.target_matches_expected,
            "status": self.status.value,
            "is_compatible_arrival": self.is_compatible_arrival,
            "compatible_arrival": self.compatible_arrival,
            "compatible_arrival_count": self.compatible_arrival_count,
            "source_dominant_candidate": self.source_dominant_candidate,
            "source_is_established_dominant": self.source_dominant_candidate,
            "established_dominant_source": self.source_dominant_candidate,
            "different_target": self.is_different_target,
            "is_different_target": self.is_different_target,
            "chain_kinds": list(self.chain_kinds),
            "in_descending_fifth_chain": self.in_descending_fifth_chain,
            "in_parallel_chain": self.in_parallel_chain,
            "from_group_index": self.from_group_index,
            "to_group_index": self.to_group_index,
            "from_original_indices": list(self.from_original_indices),
            "to_original_indices": list(self.to_original_indices),
            "reasons": list(self.reasons),
            "notice": self.notice,
            "cadential_verdict": None,
            "cadence_established": False,
            "tonal_centre_established": False,
            "tonal_center_established": False,
            "modulation_established": False,
            "function_established": False,
            "tonality_established": False,
        }


def _make_edge(
    *,
    from_index: int,
    to_index: int,
    from_root_pc: int,
    to_root_pc: int,
    from_quality: Quality,
    to_quality: Quality,
    source_rupture_reasons: tuple[str, ...] = (),
    target_rupture_reasons: tuple[str, ...] = (),
    chain_kinds: tuple[str, ...] = (),
    from_group_index: int | None = None,
    to_group_index: int | None = None,
    from_original_indices: tuple[int, ...] = (),
    to_original_indices: tuple[int, ...] = (),
) -> DominantArrivalEdge:
    from_root_pc %= 12
    to_root_pc %= 12
    status, candidate, reasons = _classify(
        from_quality,
        to_root_pc == (from_root_pc + 5) % 12,
        source_rupture_reasons,
        target_rupture_reasons,
    )
    return DominantArrivalEdge(
        from_index=from_index,
        to_index=to_index,
        from_root_pc=from_root_pc,
        to_root_pc=to_root_pc,
        from_quality=from_quality,
        to_quality=to_quality,
        status=status,
        reasons=reasons,
        source_dominant_candidate=candidate,
        chain_kinds=chain_kinds,
        from_group_index=from_group_index,
        to_group_index=to_group_index,
        from_original_indices=from_original_indices,
        to_original_indices=to_original_indices,
    )


@dataclass(frozen=True, slots=True)
class AnnotatedDescendingFifthChain:
    """Chaîne de quintes détectée, conservée telle quelle, arêtes annotées."""

    chain: DescendingFifthChain
    arrivals: tuple[DominantArrivalEdge, ...]
    notice: str = ARRIVAL_NOTICE

    @property
    def edges(self) -> tuple[DominantArrivalEdge, ...]:
        return self.arrivals

    @property
    def annotated_edges(self) -> tuple[DominantArrivalEdge, ...]:
        return self.arrivals

    @property
    def edge_count(self) -> int:
        return len(self.arrivals)

    @property
    def compatible_arrival_count(self) -> int:
        return sum(e.compatible_arrival_count for e in self.arrivals)

    @property
    def compatible_arrivals(self) -> tuple[DominantArrivalEdge, ...]:
        return tuple(e for e in self.arrivals if e.is_compatible_arrival)

    @property
    def per_edge_compatible_arrival_counts(self) -> tuple[int, ...]:
        return tuple(e.compatible_arrival_count for e in self.arrivals)

    @property
    def roots(self) -> tuple[int, ...]:
        return self.chain.roots

    @property
    def qualities(self) -> tuple[Quality, ...]:
        return self.chain.qualities

    def to_dict(self) -> dict[str, object]:
        return {
            "chain": self.chain.to_dict(),
            "detected_chain_preserved": True,
            "edge_count": self.edge_count,
            "compatible_arrival_count": self.compatible_arrival_count,
            "per_edge_compatible_arrival_counts": list(
                self.per_edge_compatible_arrival_counts
            ),
            "compatible_arrivals": [e.to_dict() for e in self.compatible_arrivals],
            "arrivals": [e.to_dict() for e in self.arrivals],
            "annotated_edges": [e.to_dict() for e in self.arrivals],
            "edges": [e.to_dict() for e in self.arrivals],
            "notice": self.notice,
            "cadence_established": False,
            "tonal_centre_established": False,
            "tonal_center_established": False,
            "modulation_established": False,
        }


@dataclass(frozen=True, slots=True)
class AnnotatedParallelChain:
    """Chaîne parallèle détectée, conservée telle quelle, arêtes annotées."""

    chain: ParallelChain
    arrivals: tuple[DominantArrivalEdge, ...]
    notice: str = ARRIVAL_NOTICE

    @property
    def edges(self) -> tuple[DominantArrivalEdge, ...]:
        return self.arrivals

    @property
    def annotated_edges(self) -> tuple[DominantArrivalEdge, ...]:
        return self.arrivals

    @property
    def edge_count(self) -> int:
        return len(self.arrivals)

    @property
    def compatible_arrival_count(self) -> int:
        return sum(e.compatible_arrival_count for e in self.arrivals)

    @property
    def compatible_arrivals(self) -> tuple[DominantArrivalEdge, ...]:
        return tuple(e for e in self.arrivals if e.is_compatible_arrival)

    @property
    def per_edge_compatible_arrival_counts(self) -> tuple[int, ...]:
        return tuple(e.compatible_arrival_count for e in self.arrivals)

    @property
    def roots(self) -> tuple[int, ...]:
        return self.chain.roots

    @property
    def qualities(self) -> tuple[Quality, ...]:
        return self.chain.qualities

    def to_dict(self) -> dict[str, object]:
        return {
            "chain": self.chain.to_dict(),
            "detected_chain_preserved": True,
            "edge_count": self.edge_count,
            "compatible_arrival_count": self.compatible_arrival_count,
            "per_edge_compatible_arrival_counts": list(
                self.per_edge_compatible_arrival_counts
            ),
            "compatible_arrivals": [e.to_dict() for e in self.compatible_arrivals],
            "arrivals": [e.to_dict() for e in self.arrivals],
            "annotated_edges": [e.to_dict() for e in self.arrivals],
            "edges": [e.to_dict() for e in self.arrivals],
            "notice": self.notice,
            "cadence_established": False,
            "tonal_centre_established": False,
            "tonal_center_established": False,
            "modulation_established": False,
        }


def annotate_descending_fifth_chain(
    chain: DescendingFifthChain,
) -> AnnotatedDescendingFifthChain:
    """Annote les arêtes d'une chaîne de quintes déjà détectée.

    Les arêtes rendues par `detect_descending_fifth_chains` ne proviennent
    que de lectures éligibles en position fondamentale : aucune rupture
    n'est donc réinventée ici, et seules la qualité source lue et la
    fondamentale cible observée départagent l'arrivée compatible.
    """
    arrivals = tuple(
        _make_edge(
            from_index=edge.from_original_indices[-1],
            to_index=edge.to_original_indices[0],
            from_root_pc=edge.from_root,
            to_root_pc=edge.to_root,
            from_quality=edge.from_quality,
            to_quality=edge.to_quality,
            chain_kinds=(DESCENDING_FIFTH_CHAIN_KIND,),
            from_group_index=edge.from_group_index,
            to_group_index=edge.to_group_index,
            from_original_indices=edge.from_original_indices,
            to_original_indices=edge.to_original_indices,
        )
        for edge in chain.edges
    )
    return AnnotatedDescendingFifthChain(chain=chain, arrivals=arrivals)


def annotate_descending_fifth_chains(
    chains: Sequence[DescendingFifthChain],
) -> tuple[AnnotatedDescendingFifthChain, ...]:
    """Annote chaque chaîne de quintes détectée, sans en effacer aucune."""
    return tuple(annotate_descending_fifth_chain(c) for c in chains)


def _annotate_parallel_step(step: ParallelStep) -> DominantArrivalEdge:
    return _make_edge(
        from_index=step.from_index,
        to_index=step.to_index,
        from_root_pc=step.from_root,
        to_root_pc=step.to_root,
        from_quality=step.from_quality,
        to_quality=step.to_quality,
        chain_kinds=(PARALLEL_CHAIN_KIND,),
    )


def annotate_parallel_chain(chain: ParallelChain) -> AnnotatedParallelChain:
    """Annote les arêtes d'une chaîne parallèle déjà détectée.

    L'objet chaîne parallèle ne porte pas la lecture de basse : l'annotation
    depuis ce seul objet départage donc sur la qualité lue et les
    fondamentales exposées par le détecteur. L'annotation depuis une
    séquence (`annotate_dominant_arrivals`) relit en sus les ruptures des
    deux lectures.
    """
    arrivals = tuple(_annotate_parallel_step(step) for step in chain.edges)
    return AnnotatedParallelChain(chain=chain, arrivals=arrivals)


def annotate_parallel_chains(
    chains: Sequence[ParallelChain],
) -> tuple[AnnotatedParallelChain, ...]:
    """Annote chaque chaîne parallèle détectée, sans en effacer aucune."""
    return tuple(annotate_parallel_chain(c) for c in chains)


def annotate_chain(
    chain: DescendingFifthChain | ParallelChain,
) -> AnnotatedDescendingFifthChain | AnnotatedParallelChain:
    """Annote une chaîne détectée, de quintes ou parallèle."""
    if isinstance(chain, DescendingFifthChain):
        return annotate_descending_fifth_chain(chain)
    if isinstance(chain, ParallelChain):
        return annotate_parallel_chain(chain)
    raise TypeError(f"chaîne non reconnue : {type(chain).__name__}")


@dataclass(frozen=True, slots=True)
class DominantArrivalAnalysis:
    """Arêtes adjacentes annotées et chaînes détectées conservées.

    `edges` couvre chaque pas adjacent de la séquence, arêtes de chaîne et
    arêtes hors chaîne comprises : une source dom7 vers une cible différente
    de l'attendue y est rendue comme cible différente même hors chaîne.
    `descending_fifth_chains` et `parallel_chains` conservent les chaînes
    détectées telles quelles, annotées arête par arête.
    """

    edges: tuple[DominantArrivalEdge, ...]
    descending_fifth_chains: tuple[AnnotatedDescendingFifthChain, ...] = ()
    parallel_chains: tuple[AnnotatedParallelChain, ...] = ()
    sonority_count: int = 0
    notice: str = ARRIVAL_NOTICE

    @property
    def length(self) -> int:
        return len(self.edges)

    @property
    def arrivals(self) -> tuple[DominantArrivalEdge, ...]:
        return self.edges

    @property
    def annotated_edges(self) -> tuple[DominantArrivalEdge, ...]:
        return self.edges

    @property
    def chain_edges(self) -> tuple[DominantArrivalEdge, ...]:
        return tuple(e for e in self.edges if e.chain_kinds)

    @property
    def compatible_arrivals(self) -> tuple[DominantArrivalEdge, ...]:
        return tuple(e for e in self.edges if e.is_compatible_arrival)

    @property
    def compatible_arrival_count(self) -> int:
        return sum(e.compatible_arrival_count for e in self.edges)

    @property
    def different_target_edges(self) -> tuple[DominantArrivalEdge, ...]:
        return tuple(e for e in self.edges if e.is_different_target)

    @property
    def per_edge_compatible_arrival_counts(self) -> tuple[int, ...]:
        return tuple(e.compatible_arrival_count for e in self.edges)

    @property
    def descending_fifth_compatible_arrival_count(self) -> int:
        return sum(
            c.compatible_arrival_count for c in self.descending_fifth_chains
        )

    @property
    def parallel_compatible_arrival_count(self) -> int:
        return sum(c.compatible_arrival_count for c in self.parallel_chains)

    def to_dict(self) -> dict[str, object]:
        return {
            "sonority_count": self.sonority_count,
            "edge_count": len(self.edges),
            "adjacent_edge_count": len(self.edges),
            "chain_edge_count": len(self.chain_edges),
            "compatible_arrival_count": self.compatible_arrival_count,
            "descending_fifth_compatible_arrival_count": (
                self.descending_fifth_compatible_arrival_count
            ),
            "parallel_compatible_arrival_count": (
                self.parallel_compatible_arrival_count
            ),
            "per_edge_compatible_arrival_counts": list(
                self.per_edge_compatible_arrival_counts
            ),
            "edges": [e.to_dict() for e in self.edges],
            "arrivals": [e.to_dict() for e in self.edges],
            "annotated_edges": [e.to_dict() for e in self.edges],
            "compatible_arrivals": [e.to_dict() for e in self.compatible_arrivals],
            "different_target_edges": [
                e.to_dict() for e in self.different_target_edges
            ],
            "descending_fifth_chains": [
                c.to_dict() for c in self.descending_fifth_chains
            ],
            "descending_fifth_chain_count": len(self.descending_fifth_chains),
            "parallel_chains": [c.to_dict() for c in self.parallel_chains],
            "parallel_chain_count": len(self.parallel_chains),
            "detected_chains_preserved": True,
            "notice": self.notice,
            "absence_of_compatible_arrival_establishes_neither_absence_of_function_nor_absence_of_tonality": True,
            "cadential_verdict": None,
            "cadence_established": False,
            "tonal_centre_established": False,
            "tonal_center_established": False,
            "modulation_established": False,
            "cadence_authority": "harmony.progression.cadence_at",
        }

    def summary(self) -> str:
        lines = [
            f"{self.sonority_count} sonorites, {len(self.edges)} aretes annotees",
            f"  {len(self.descending_fifth_chains)} chaine(s) de quintes "
            f"conservee(s), {len(self.parallel_chains)} chaine(s) "
            f"parallele(s) conservee(s)",
            f"  arrivees compatibles : {self.compatible_arrival_count}",
        ]
        for edge in self.edges:
            kinds = ",".join(edge.chain_kinds) or "hors-chaine"
            lines.append(
                f"  arete {edge.from_index}->{edge.to_index} "
                f"({edge.from_root_pc} {edge.from_quality.value} -> "
                f"{edge.to_root_pc} {edge.to_quality.value}) [{kinds}] : "
                f"{edge.status.value}, arrivees compatibles="
                f"{edge.compatible_arrival_count} "
                f"(cible attendue {edge.expected_target_root_pc}, "
                f"cible observee {edge.observed_target_root_pc})"
            )
        return "\n".join(lines)


def _coerce_sequence(source: DominantArrivalSource) -> SequenceAnalysis:
    """Accepte une `SequenceAnalysis` ou une suite brute relue par `analyze_sequence`."""
    if isinstance(source, SequenceAnalysis):
        return source
    return analyze_sequence(source)


def annotate_dominant_arrivals(
    source: DominantArrivalSource,
) -> DominantArrivalAnalysis:
    """Annote chaque arête des chaînes détectées, et chaque pas adjacent.

    Les chaînes de quintes et les chaînes parallèles sont détectées par
    leurs modules existants, puis conservées telles quelles dans le
    résultat ; chaque arête de chaîne reçoit son nombre explicite
    d'arrivées compatibles (0 ou 1), évalué séparément de la régularité.
    Les pas adjacents hors chaîne sont annotés aussi : une source dom7
    dont la cible observée diffère de la fondamentale attendue y est
    rendue comme cible différente, jamais comme arrivée. Aucun verdict
    de cadence, de centre tonal ou de modulation n'est porté.
    """
    sequence = _coerce_sequence(source)
    fifth_chains = detect_descending_fifth_chains(sequence)
    parallel_chains = detect_parallel_chains(sequence)

    fifth_by_frontier: dict[tuple[int, int], DescendingFifthEdge] = {}
    for chain in fifth_chains:
        for edge in chain.edges:
            key = (edge.from_original_indices[-1], edge.to_original_indices[0])
            fifth_by_frontier[key] = edge
    parallel_keys: set[tuple[int, int]] = set()
    for chain in parallel_chains:
        for step in chain.edges:
            parallel_keys.add((step.from_index, step.to_index))

    edges: list[DominantArrivalEdge] = []
    for previous, current in zip(sequence.steps, sequence.steps[1:]):
        key = (previous.index, current.index)
        kinds: list[str] = []
        fifth_edge = fifth_by_frontier.get(key)
        if fifth_edge is not None:
            kinds.append(DESCENDING_FIFTH_CHAIN_KIND)
        if key in parallel_keys:
            kinds.append(PARALLEL_CHAIN_KIND)
        source_ruptures = tuple(
            r.value for r in lecture_rupture_reasons(previous.lecture)
        )
        target_ruptures = tuple(
            r.value for r in lecture_rupture_reasons(current.lecture)
        )
        edges.append(
            _make_edge(
                from_index=previous.index,
                to_index=current.index,
                from_root_pc=previous.root,
                to_root_pc=current.root,
                from_quality=previous.quality,
                to_quality=current.quality,
                source_rupture_reasons=source_ruptures,
                target_rupture_reasons=target_ruptures,
                chain_kinds=tuple(kinds),
                from_group_index=(
                    fifth_edge.from_group_index if fifth_edge is not None else None
                ),
                to_group_index=(
                    fifth_edge.to_group_index if fifth_edge is not None else None
                ),
                from_original_indices=(
                    fifth_edge.from_original_indices if fifth_edge is not None else ()
                ),
                to_original_indices=(
                    fifth_edge.to_original_indices if fifth_edge is not None else ()
                ),
            )
        )

    by_frontier = {(e.from_index, e.to_index): e for e in edges}
    annotated_fifth = tuple(
        AnnotatedDescendingFifthChain(
            chain=chain,
            arrivals=tuple(
                by_frontier[
                    (edge.from_original_indices[-1], edge.to_original_indices[0])
                ]
                for edge in chain.edges
            ),
        )
        for chain in fifth_chains
    )
    annotated_parallel = tuple(
        AnnotatedParallelChain(
            chain=chain,
            arrivals=tuple(
                by_frontier[(step.from_index, step.to_index)]
                for step in chain.edges
            ),
        )
        for chain in parallel_chains
    )
    return DominantArrivalAnalysis(
        edges=tuple(edges),
        descending_fifth_chains=annotated_fifth,
        parallel_chains=annotated_parallel,
        sonority_count=len(sequence.steps),
    )


analyze_dominant_arrivals = annotate_dominant_arrivals
detect_dominant_arrivals = annotate_dominant_arrivals
find_dominant_arrivals = annotate_dominant_arrivals
