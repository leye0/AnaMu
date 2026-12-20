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

__all__ = [
    "FUNCTION_MODULATION_NOTICE",
    "DescendingFifthChain",
    "DescendingFifthEdge",
    "RegroupedSonority",
    "RootMotionAnalysis",
    "RootMotionStep",
    "RuptureReason",
    "analyze_root_motion",
    "classify_root_motion",
    "detect_descending_fifth_chains",
    "find_descending_fifth_chains",
    "lecture_rupture_reasons",
    "regroup_contiguous_repeats",
    "regrouped_root_motion_steps",
    "root_motion_step",
]
