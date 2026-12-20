"""Fonctions des dominantes alterees du jazz : lecture DOMINANT."""

from __future__ import annotations

import pytest

from anamu.harmony.chords import parse_roman
from anamu.harmony.functions import (
    HarmonyFunction,
    describes_dominant,
    function_of,
)
from anamu.harmony.pitch import Key

KEYS = [Key.parse("C"), Key.parse("Am")]


@pytest.mark.parametrize("key", KEYS, ids=["C-majeur", "A-mineur"])
@pytest.mark.parametrize("text", ["V7b9", "V7#9", "V7sus4"])
def test_dominantes_alterees_lues_dominantes(key, text):
    roman = parse_roman(text, key)
    assert function_of(roman, key) is HarmonyFunction.DOMINANT
    assert describes_dominant(roman)


@pytest.mark.parametrize("key", KEYS, ids=["C-majeur", "A-mineur"])
@pytest.mark.parametrize(
    "text",
    ["V7b9/V", "V7#9/V", "V7sus4/V", "V7b9/IV", "V7#9/ii", "V7sus4/ii"],
)
def test_dominantes_alterees_secondaires_lues_dominantes(key, text):
    roman = parse_roman(text, key)
    assert roman.secondary
    assert roman.is_altered_dominant
    assert function_of(roman, key) is HarmonyFunction.DOMINANT
    assert describes_dominant(roman)


def test_regression_autres_fonctions_inchangees():
    key = Key.parse("C")
    assert function_of(parse_roman("I", key)) is HarmonyFunction.TONIC
    assert function_of(parse_roman("vi", key)) is HarmonyFunction.TONIC
    assert function_of(parse_roman("ii", key)) is HarmonyFunction.PREDOMINANT
    assert function_of(parse_roman("IV", key)) is HarmonyFunction.PREDOMINANT
    assert function_of(parse_roman("N6", key)) is HarmonyFunction.PREDOMINANT
    assert function_of(parse_roman("Ger+6", key)) is HarmonyFunction.PREDOMINANT
    assert function_of(parse_roman("V7", key)) is HarmonyFunction.DOMINANT
    assert function_of(parse_roman("vii°7", key)) is HarmonyFunction.DOMINANT
    assert function_of(parse_roman("bVII", key)) is HarmonyFunction.UNDETERMINED
    assert not describes_dominant(parse_roman("ii", key))
    assert describes_dominant(parse_roman("V/V", key))
