"""Sixte et quarte cadentielle, de passage, de pédale et arpégiante — H07.

Figures triadiques exactes 6/4 : inventaire littéral, identités d'événements,
résolutions locales (majeur/mineur, décalées), classification
cadentielle / de passage / de pédale / arpégiante sans fonction imposée,
basses doublées et tenues, arpégiation de la basse, graphies et intervalles
écrits.

Module pur (sans DSP ni I/O) ; parcours exécutable : ``python -m anamu.sixfour``.
"""

from __future__ import annotations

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
    parse_pitch,
    simple_number,
    written_interval,
)

__all__ = [
    "BassGroup",
    "FigureVerdict",
    "Pitch",
    "PitchError",
    "SixFourFigure",
    "Slice",
    "TriadFacts",
    "TriadQuality",
    "WrittenInterval",
    "enharmonic_pair",
    "exact_six_four",
    "inventory_constant_bass",
    "parse_pitch",
    "parse_slice",
    "simple_number",
    "triad_readings",
    "written_interval",
]
