"""Savoir tonal : hauteurs, modes, degrés, fonctions et contexte de tonalité.

Module pur (sans DSP ni I/O) partagé par l'analyse et la composition : les mêmes
relations servent à décrire une œuvre et à évaluer une réalisation proposée.
"""

from __future__ import annotations

from .degrees import (
    CHORD_QUALITIES,
    MODES,
    Mode,
    degree_alteration,
    degree_name,
    degrees_for_pc,
    diatonic_quality,
    is_diatonic_pc,
    mode_by_name,
    roman_for_degree,
    scale_pcs,
    scale_pitches,
)
from .pitch import (
    LETTERS,
    NATURAL_PC,
    Pitch,
    PitchError,
    parse_pitch,
    pc_to_name,
    semitones,
    spellings_for_pc,
)

__all__ = [
    "CHORD_QUALITIES",
    "LETTERS",
    "MODES",
    "NATURAL_PC",
    "Mode",
    "Pitch",
    "PitchError",
    "degree_alteration",
    "degree_name",
    "degrees_for_pc",
    "diatonic_quality",
    "is_diatonic_pc",
    "mode_by_name",
    "parse_pitch",
    "pc_to_name",
    "roman_for_degree",
    "scale_pcs",
    "scale_pitches",
    "semitones",
    "spellings_for_pc",
]