"""Sixte et quarte cadentielle, de passage, de pédale et arpégiante — H07.

Figures triadiques exactes 6/4 : inventaire littéral à grave enregistré
constant, identités d'événements et réattaques, résolutions locales
(majeur/mineur, décalées, concurrence du retour de pédale), classification
cadentielle / de passage / de pédale / arpégiante sans fonction imposée,
basses doublées, tenues et trajectoires interrompues, arpégiation avec
lignes correspondantes, graphies et intervalles écrits.

Module pur (sans DSP ni I/O) ; parcours exécutable : ``python -m anamu.sixfour``.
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
    FigureVerdict,
    SixFourFigure,
    Slice,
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

__all__ = [
    "ArpeggioSegment",
    "BassGroup",
    "BassTrace",
    "CaseReport",
    "FigureGroup",
    "FigureKind",
    "FigureReading",
    "FigureVerdict",
    "LineCorrespondence",
    "Mode",
    "NoteEvent",
    "Pitch",
    "PitchError",
    "ResolutionKind",
    "ResolutionReport",
    "SixFourFigure",
    "Slice",
    "SliceRecord",
    "TriadFacts",
    "TriadQuality",
    "WalkthroughReport",
    "WrittenInterval",
    "analyze_bass",
    "arpeggio_segments",
    "bass_events_from",
    "build_slices",
    "classify_six_four",
    "corresponding_lines",
    "enharmonic_pair",
    "exact_six_four",
    "expected_targets",
    "group_figures",
    "inventory_constant_bass",
    "main",
    "note_event",
    "noted_line",
    "parse_pitch",
    "parse_slice",
    "render",
    "resolve_local",
    "simple_number",
    "triad_readings",
    "walkthrough",
    "written_interval",
]