"""Savoir tonal : hauteurs, modes, degrés, fonctions et contexte de tonalité.

Module pur (sans DSP ni I/O) partagé par l'analyse et la composition : les mêmes
relations servent à décrire une œuvre et à évaluer une réalisation proposée.
"""

from __future__ import annotations

from .chords import (
    QUALITY_INTERVALS,
    Chord,
    ChordError,
    normalize_quality,
    parse_chord,
)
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
from .function import (
    DegreeReading,
    HarmonicFunction,
    RomanChord,
    RomanError,
    function_for,
    is_compatible,
    parse_roman,
    read_chord,
    read_chord_all,
    readings_for_centers,
    roman_pcs,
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
    "QUALITY_INTERVALS",
    "Chord",
    "ChordError",
    "DegreeReading",
    "HarmonicFunction",
    "Mode",
    "Pitch",
    "PitchError",
    "RomanChord",
    "RomanError",
    "degree_alteration",
    "degree_name",
    "degrees_for_pc",
    "diatonic_quality",
    "function_for",
    "is_compatible",
    "is_diatonic_pc",
    "mode_by_name",
    "normalize_quality",
    "parse_chord",
    "parse_pitch",
    "parse_roman",
    "pc_to_name",
    "read_chord",
    "read_chord_all",
    "readings_for_centers",
    "roman_for_degree",
    "roman_pcs",
    "scale_pcs",
    "scale_pitches",
    "semitones",
    "spellings_for_pc",
]