"""Savoir tonal : hauteurs, modes, degrés, fonctions et contexte de tonalité.

Module pur (sans DSP ni I/O) partagé par l'analyse et la composition : les mêmes
relations servent à décrire une œuvre et à évaluer une réalisation proposée.

Points d'entrée principaux :

- `parse_pitch` / `scale_pitches` : graphie exacte et collections diatoniques ;
- `parse_chord` / `parse_roman` : symboles d'accords et chiffres romains ;
- `read_chord` / `readings_for_centers` : lecture d'un accord **par centre** ;
- `analyze_chords` : hiérarchie de centres concurrents sur une séquence ;
- `analyze_work` : régions, pivots et lectures au fil d'une œuvre complète ;
- `analyze_journey` / `describe_journey` : parcours narratif trame par trame
  (fonctions concurrentes, cadences fermées, transitions) ;
- `cadence_credits` : cadences réellement observées, sans chiffrage prématuré ;
- `analyze_borrowings` / `classify_chord` / `exchange_catalog` : emprunts modaux
  et échange majeur/mineur (lectures concurrentes, aucun emprunt forcé).

Parcours d'exemple (aucun chiffrage prématuré) : `python -m anamu.tonal`.
"""

from __future__ import annotations

from .chords import (
    QUALITY_INTERVALS,
    Chord,
    ChordError,
    normalize_quality,
    parse_chord,
)
from .context import (
    DEFAULT_MODES,
    CenterScore,
    FrameAnalysis,
    Pivot,
    Region,
    TonalContext,
    WorkAnalysis,
    analyze_chords,
    analyze_work,
    candidate_centers,
    center_name,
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
from .borrowing import (
    EXCHANGE_SOURCES,
    PARALLEL_MODES,
    BorrowedDegree,
    BorrowingReport,
    ChordPhenomena,
    ExchangeCatalog,
    Phenomenon,
    PhenomenonReading,
    analyze_borrowings,
    classify_chord,
    exchange_catalog,
    home_variant_modes,
    is_home_explained,
)
from .example import (
    WORK_PROGRESSION,
    WalkthroughReport,
    render,
    walkthrough,
)
from .function import (
    DegreeReading,
    HarmonicFunction,
    RomanChord,
    RomanError,
    cadence_credits,
    function_for,
    is_cadence,
    is_compatible,
    parse_roman,
    read_chord,
    read_chord_all,
    readings_for_centers,
    realize_roman,
    roman_pcs,
)
from .journey import (
    JourneyReport,
    JourneyStep,
    RegionTransition,
    analyze_journey,
    describe_journey,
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
    "DEFAULT_MODES",
    "EXCHANGE_SOURCES",
    "PARALLEL_MODES",
    "LETTERS",
    "MODES",
    "NATURAL_PC",
    "QUALITY_INTERVALS",
    "WORK_PROGRESSION",
    "CenterScore",
    "Chord",
    "ChordError",
    "DegreeReading",
    "FrameAnalysis",
    "HarmonicFunction",
    "JourneyReport",
    "JourneyStep",
    "Mode",
    "Pitch",
    "PitchError",
    "Pivot",
    "Region",
    "RegionTransition",
    "RomanChord",
    "RomanError",
    "TonalContext",
    "WalkthroughReport",
    "WorkAnalysis",
    "analyze_chords",
    "analyze_journey",
    "analyze_work",
    "cadence_credits",
    "candidate_centers",
    "center_name",
    "degree_alteration",
    "degree_name",
    "degrees_for_pc",
    "describe_journey",
    "diatonic_quality",
    "function_for",
    "is_cadence",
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
    "realize_roman",
    "render",
    "roman_for_degree",
    "roman_pcs",
    "scale_pcs",
    "scale_pitches",
    "semitones",
    "spellings_for_pc",
    "walkthrough",
    "BorrowedDegree",
    "BorrowingReport",
    "ChordPhenomena",
    "ExchangeCatalog",
    "Phenomenon",
    "PhenomenonReading",
    "analyze_borrowings",
    "classify_chord",
    "exchange_catalog",
    "home_variant_modes",
    "is_home_explained",
]