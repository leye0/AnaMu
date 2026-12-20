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
- `symbolic` : chaînes de dominantes sur suite de chiffrages romains
  (`ExtendedDominantPath`) : runs maximaux de nœuds décrivant une
  dominante à pas +5 modulo 12, `dominant_count`, `target_pc` et arête
  terminale vers la cible racinaire observée, distinguée de la dernière
  dominante et sans verdict cadentiel ; module d'évaluation, il ne
  construit pas la chaîne appliquée.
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
from .symbolic import (
    NOTICE,
    ExtendedDominantEdge,
    ExtendedDominantPath,
    ExtendedDominantTerminalEdge,
    analyze_extended_dominant_paths,
    find_extended_dominant_paths,
    maximal_extended_dominant_path,
    roman_root_pc,
)

__all__ = [
    "FUNCTION_MODULATION_NOTICE",
    "NOTICE",
    "DescendingFifthChain",
    "DescendingFifthEdge",
    "ExtendedDominantEdge",
    "ExtendedDominantPath",
    "ExtendedDominantTerminalEdge",
    "RegroupedSonority",
    "RootMotionAnalysis",
    "RootMotionStep",
    "RuptureReason",
    "analyze_extended_dominant_paths",
    "analyze_root_motion",
    "classify_root_motion",
    "detect_descending_fifth_chains",
    "find_descending_fifth_chains",
    "find_extended_dominant_paths",
    "lecture_rupture_reasons",
    "maximal_extended_dominant_path",
    "regroup_contiguous_repeats",
    "regrouped_root_motion_steps",
    "roman_root_pc",
    "root_motion_step",
]
