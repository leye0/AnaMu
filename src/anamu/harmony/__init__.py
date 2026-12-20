"""Harmonie et polyphonie — C03 (D01/D02).

Zone exclusive du chantier 03 : vocabulaire accordial et chiffrage, fonctions
harmoniques (tonique / pré-dominante / dominante), préparation de la dominante
et conduite des voix associée. Le module est **pur** : aucune dépendance au
document, au registre d'intégration ni au savoir C02 (`anamu.tonal`), la
relation entre domaines passera par contrat (architecture.md, frontières C02/C03).

Sous-modules :
- `pitch`     : classes de hauteur, tonalités, degrés et orthographe ;
- `chords`    : `Chord` / `RomanChord`, réalisation, étiquetage, reconnaissance ;
- `functions` : lectures fonctionnelles, pré-dominantes dont napolitaine ;
- `progression` : analyse de la préparation de V et des cadences ;
- `voices`    : réalisation à quatre voix et contrôle de la conduite ;
- `harmonize` : harmonisation d'une voix verrouillée et propositions de cadence.
"""

from __future__ import annotations

from anamu.harmony.chords import (
    AUG6_LABELS,
    AUG_SIXTHS,
    CHROMATIC_VOCAB,
    INTERVALS,
    SEVENTHS,
    TRIADS,
    Chord,
    Quality,
    Recognition,
    RomanChord,
    base_quality,
    default_quality,
    harmonic_alter,
    is_seventh,
    label,
    parse_roman,
    realize,
    recognize,
)
from anamu.harmony.functions import (
    HarmonyFunction,
    describes_dominant,
    function_of,
    is_augmented_sixth,
    is_cadential_64,
    is_neapolitan,
    predominant_candidates,
)
from anamu.harmony.harmonize import (
    Harmonization,
    cadence_proposals,
    harmonize_soprano,
)
from anamu.harmony.pitch import (
    ALTER_SIGN,
    HARMONIC_MINOR_STEPS,
    LETTERS,
    LETTER_PC,
    MAJOR_STEPS,
    NATURAL_MINOR_STEPS,
    PC_FLAT,
    PC_SHARP,
    Key,
    Mode,
    accidental,
    letter_index,
    parse_tonic,
    pc,
    pc_name,
)
from anamu.harmony.progression import (
    Cadence,
    CadenceKind,
    Motion,
    MotionKind,
    PredominantOption,
    ProgressionAnalysis,
    SequenceKind,
    analyze,
    cadence_at,
    classify_motion,
    prepare_v,
)
from anamu.harmony.voices import (
    VoiceCheck,
    VoiceLeading,
    Voicing,
    check_voice_leading,
    realize_pair,
    voicings_for,
)

__all__ = [
    "ALTER_SIGN",
    "AUG6_LABELS",
    "AUG_SIXTHS",
    "CHROMATIC_VOCAB",
    "HARMONIC_MINOR_STEPS",
    "INTERVALS",
    "LETTERS",
    "LETTER_PC",
    "MAJOR_STEPS",
    "NATURAL_MINOR_STEPS",
    "PC_FLAT",
    "PC_SHARP",
    "SEVENTHS",
    "TRIADS",
    "Cadence",
    "CadenceKind",
    "Chord",
    "Harmonization",
    "HarmonyFunction",
    "Key",
    "Mode",
    "Motion",
    "MotionKind",
    "PredominantOption",
    "ProgressionAnalysis",
    "Quality",
    "Recognition",
    "RomanChord",
    "SequenceKind",
    "VoiceCheck",
    "VoiceLeading",
    "Voicing",
    "accidental",
    "analyze",
    "base_quality",
    "cadence_at",
    "cadence_proposals",
    "check_voice_leading",
    "classify_motion",
    "default_quality",
    "describes_dominant",
    "harmonic_alter",
    "harmonize_soprano",
    "is_augmented_sixth",
    "is_cadential_64",
    "is_neapolitan",
    "is_seventh",
    "label",
    "letter_index",
    "function_of",
    "parse_tonic",
    "parse_roman",
    "pc",
    "pc_name",
    "predominant_candidates",
    "prepare_v",
    "realize",
    "realize_pair",
    "recognize",
    "voicings_for",
]
