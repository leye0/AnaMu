"""Chaînes de dominantes et mouvements de fondamentales — chantier 15.

Module pur consommant les lectures sonority existantes
(`sonority.sequence.SequenceAnalysis`, `sonority.reading.Lecture`) : pour
chaque pas adjacent d'une séquence, fondamentales, intervalle en classes
de hauteur modulo 12 et éligibilité au calcul de chaîne sont exposés.

- `core` : classification des pas (`classify_root_motion`), ruptures
  explicites (renversement, basse étrangère, sans fondamentale, qualité
  non lue) sans jamais fabriquer d'intervalle de chaîne.
"""

from __future__ import annotations

from .core import (
    RootMotionAnalysis,
    RootMotionStep,
    RuptureReason,
    analyze_root_motion,
    classify_root_motion,
    lecture_rupture_reasons,
    root_motion_step,
)

__all__ = [
    "RootMotionAnalysis",
    "RootMotionStep",
    "RuptureReason",
    "analyze_root_motion",
    "classify_root_motion",
    "lecture_rupture_reasons",
    "root_motion_step",
]
