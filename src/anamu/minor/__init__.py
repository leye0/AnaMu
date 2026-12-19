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

__all__ = [
    "FORM_INTERVALS",
    "FORM_VARIABLE_STATES",
    "VARIABLE_DEGREES",
    "Inflection",
    "MinorError",
    "MinorForm",
    "Pitch",
    "VariableDegree",
    "degree_for_pitch",
    "degree_for_pc",
    "degree_interval",
    "form_for_variable_states",
    "inflection_of_interval",
    "interval_for_degree",
    "is_variable_degree",
    "major_degree_alteration",
    "minor_scale",
    "parse_pitch",
    "pitch_class",
    "variable_degree_state",
    "variable_states_for_form",
]
