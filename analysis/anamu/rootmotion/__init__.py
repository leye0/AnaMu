"""Chaînes de dominantes et mouvements de fondamentales — chantier 15.

Module pur consommant les lectures sonority existantes
(`sonority.sequence.SequenceAnalysis`, `sonority.reading.Lecture`) : pour
chaque pas adjacent d'une séquence, fondamentales, intervalle en classes
de hauteur modulo 12 et éligibilité au calcul de chaîne sont exposés.

- `core` : classification des pas (`classify_root_motion`), ruptures
  explicites (renversement, basse étrangère, sans fondamentale, qualité
  non lue) sans jamais fabriquer d'intervalle de chaîne ;
- `core` (au-dessus de la classification) : chaînes maximales de quintes
  descendantes entre sonorités regroupées (`detect_descending_fifth_chains`) :
  répétitions contiguës de même fondamentale/qualité/figure fondamentale
  regroupées avant comptage, runs d'au moins deux arêtes +5 modulo 12 ;
  fonction et modulation ne sont jamais déduites de la régularité.
- `parallel` : déplacements parallèles de même gabarit, indépendamment
  des quintes (`detect_parallel_chains`) : runs maximaux d'au moins deux
  arêtes où la qualité reste identique et où toutes les touches
  appariées par `sequence_voice_leading` se déplacent littéralement du
  même nombre non nul de demi-tons ; appariement non uniforme = rupture,
  touches insuffisantes = inconnu, arêtes +5 en classes exclues (jamais
  aussi rendues en quintes) ; ni fonction tonale ni arrivée de
  dominante ne sont déduites de cette géométrie.
"""

from __future__ import annotations

from .core import (
    FUNCTION_MODULATION_NOTICE,
    DescendingFifthChain,
    DescendingFifthEdge,
    RegroupedSonority,
    RootMotionAnalysis,
    RootMotionStep,
    RuptureReason,
    analyze_root_motion,
    classify_root_motion,
    detect_descending_fifth_chains,
    find_descending_fifth_chains,
    lecture_rupture_reasons,
    regroup_contiguous_repeats,
    regrouped_root_motion_steps,
    root_motion_step,
)

from .parallel import (
    GEOMETRY_NOTICE,
    PARALLEL_NOTICE,
    ParallelAnalysis,
    ParallelChain,
    ParallelEdge,
    ParallelStep,
    ParallelStepStatus,
    analyze_parallel,
    classify_parallel_steps,
    detect_parallel_chains,
    find_parallel_chains,
)

__all__ = [
    "FUNCTION_MODULATION_NOTICE",
    "GEOMETRY_NOTICE",
    "PARALLEL_NOTICE",
    "DescendingFifthChain",
    "DescendingFifthEdge",
    "ParallelAnalysis",
    "ParallelChain",
    "ParallelEdge",
    "ParallelStep",
    "ParallelStepStatus",
    "RegroupedSonority",
    "RootMotionAnalysis",
    "RootMotionStep",
    "RuptureReason",
    "analyze_parallel",
    "analyze_root_motion",
    "classify_parallel_steps",
    "classify_root_motion",
    "detect_descending_fifth_chains",
    "detect_parallel_chains",
    "find_descending_fifth_chains",
    "find_parallel_chains",
    "lecture_rupture_reasons",
    "regroup_contiguous_repeats",
    "regrouped_root_motion_steps",
    "root_motion_step",
]
