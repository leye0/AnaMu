"""Sixte et quarte cadentielle, de passage, de pédale et arpégiante — H07.

Figures triadiques exactes 6/4 : inventaire littéral à grave enregistré
constant, identités d'événements et réattaques, résolutions locales
(majeur/mineur, décalées, concurrence du retour de pédale), classification
cadentielle / de passage / de pédale / arpégiante sans fonction imposée,
basses doublées, tenues et trajectoires interrompues, arpégiation avec
lignes correspondantes, graphies et intervalles écrits.

Module pur (sans DSP ni I/O dans les fonctions pures) ; parcours
exécutable : ``python -m anamu.sixfour`` ; ingestion des témoins MIDI
réels H07 : ``python -m anamu.sixfour.witness_midi`` (lecture seule via
``git show origin/main:…``, graphie des hauteurs MIDI nues marquée
``convention``, jamais un fait de source) ; concordance des routes
sonante et écrite sur les œuvres à double média :
``python -m anamu.sixfour.concordance`` (alignement déclaré sur
attaque, durée et hauteur de concert ; graphies source conservées à
côté des hauteurs de concert ; témoins sans partition sans graphie
attribuée).
"""

from __future__ import annotations

from .bass import (
    ArpeggioSegment,
    BassTrace,
    LineCorrespondence,
    analyze_bass,
    arpeggio_segments,
    bass_events_from,
    corresponding_lines,
)
from .classify import FigureKind, FigureReading, classify_six_four
from .events import FigureGroup, NoteEvent, SliceRecord, build_slices, group_figures, note_event
from .example import CaseReport, WalkthroughReport, main, render, walkthrough
from .figures import (
    BassGroup,
    FigureJudge,
    FigureVerdict,
    SixFourFigure,
    Slice,
    SpellingStatus,
    TriadFacts,
    TriadQuality,
    exact_six_four,
    inventory_constant_bass,
    parse_slice,
    triad_readings,
)
from .pitch import (
    Pitch,
    PitchError,
    WrittenInterval,
    enharmonic_pair,
    noted_line,
    parse_pitch,
    simple_number,
    written_interval,
)
from .resolution import Mode, ResolutionKind, ResolutionReport, expected_targets, resolve_local
from .witness_midi import (
    CONVENTION_SPELLING,
    EXPECTED_BLOB_SHA,
    WITNESS_PATHS,
    MidiWitnessError,
    RawNote,
    SpellingConvention,
    WitnessInventory,
    conventional_pitch,
    decode_notes,
    inventory_witness,
    notes_to_events,
    slices_at_boundaries,
)

__all__ = [
    "CONVENTION_SPELLING",
    "EXPECTED_BLOB_SHA",
    "WITNESS_PATHS",
    "ArpeggioSegment",
    "BassGroup",
    "BassTrace",
    "CaseReport",
    "FigureGroup",
    "FigureJudge",
    "FigureKind",
    "FigureReading",
    "FigureVerdict",
    "LineCorrespondence",
    "Mode",
    "MidiWitnessError",
    "NoteEvent",
    "Pitch",
    "PitchError",
    "RawNote",
    "ResolutionKind",
    "ResolutionReport",
    "SixFourFigure",
    "Slice",
    "SpellingStatus",    "SliceRecord",
    "SpellingConvention",
    "TriadFacts",
    "TriadQuality",
    "WalkthroughReport",
    "WitnessInventory",
    "WrittenInterval",
    "analyze_bass",
    "conventional_pitch",
    "arpeggio_segments",
    "bass_events_from",
    "build_slices",
    "classify_six_four",
    "corresponding_lines",
    "decode_notes",
    "enharmonic_pair",
    "exact_six_four",
    "expected_targets",
    "group_figures",
    "inventory_constant_bass",
    "inventory_witness",
    "main",
    "note_event",
    "noted_line",
    "notes_to_events",
    "parse_pitch",
    "parse_slice",
    "render",
    "resolve_local",
    "simple_number",
    "slices_at_boundaries",
    "triad_readings",
    "walkthrough",
    "written_interval",
]