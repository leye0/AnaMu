"""Mineur naturel, harmonique, mélodique et inflexions de degrés — H08.

Module pur (sans DSP ni I/O) de la théorie du mineur :

- `collections` : les trois formes, les degrés variables 6 et 7, orthographe ;
- `inflections` : observations d'inflexion (sixte haussée, sensible haussée) ;
- `lines` : suivi note à note des degrés variables dans les lignes ascendantes
  et descendantes ;
- `evidence` : validation du VI haussé distinctif face aux explications
  concurrentes (dorien, majeur, harmonique).

Points d'entrée principaux : voir les sous-modules.
"""

from __future__ import annotations

from .collections import (
    FORM_INTERVALS,
    FORM_VARIABLE_STATES,
    VARIABLE_DEGREES,
    Inflection,
    MinorError,
    MinorForm,
    Pitch,
    VariableDegree,
    degree_for_pitch,
    degree_for_pc,
    degree_interval,
    form_for_variable_states,
    inflection_of_interval,
    interval_for_degree,
    is_variable_degree,
    major_degree_alteration,
    minor_scale,
    parse_pitch,
    pitch_class,
    variable_degree_state,
    variable_states_for_form,
)
from .evidence import (
    CompetingExplanation,
    DistinctivenessState,
    RaisedSixthEvidence,
    VariableDegreeReport,
    minor_evidence_labels,
    validate_raised_sixth,
    variable_degree_report,
)
from .inflections import (
    AUGMENTED_SECOND_PAIR,
    SIGNATURE_INFLECTIONS,
    DegreeInflection,
    InflectionObservation,
    classify_variable_pitch,
    forms_explaining,
    inflection_spelling,
    is_lowered_seventh,
    is_lowered_sixth,
    is_raised_seventh,
    is_raised_sixth,
    signature_inflections,
    spell_variable_degree,
)
from .lines import (
    ConventionState,
    Direction,
    LineAnalysis,
    LineSegment,
    LineStep,
    LineUsage,
    follow_variable_degrees,
    track_line,
)

__all__ = [
    "AUGMENTED_SECOND_PAIR",
    "CompetingExplanation",
    "ConventionState",
    "DegreeInflection",
    "Direction",
    "DistinctivenessState",
    "FORM_INTERVALS",
    "FORM_VARIABLE_STATES",
    "Inflection",
    "InflectionObservation",
    "LineAnalysis",
    "LineSegment",
    "LineStep",
    "LineUsage",
    "MinorError",
    "MinorForm",
    "Pitch",
    "RaisedSixthEvidence",
    "SIGNATURE_INFLECTIONS",
    "VARIABLE_DEGREES",
    "VariableDegree",
    "VariableDegreeReport",
    "classify_variable_pitch",
    "degree_for_pitch",
    "degree_for_pc",
    "degree_interval",
    "follow_variable_degrees",
    "form_for_variable_states",
    "forms_explaining",
    "inflection_of_interval",
    "inflection_spelling",
    "interval_for_degree",
    "is_lowered_seventh",
    "is_lowered_sixth",
    "is_raised_seventh",
    "is_raised_sixth",
    "is_variable_degree",
    "major_degree_alteration",
    "minor_evidence_labels",
    "minor_scale",
    "parse_pitch",
    "pitch_class",
    "signature_inflections",
    "spell_variable_degree",
    "track_line",
    "validate_raised_sixth",
    "variable_degree_report",
    "variable_degree_state",
    "variable_states_for_form",
]
