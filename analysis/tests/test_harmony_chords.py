"""Dominantes alterees du jazz (7b9, 7#9, 7sus4) : chiffrage et realisation.

Aller-retour stable parse -> libelle -> realisation -> etiquette, en majeur
et en mineur, avec les classes de hauteur attendues. Aucun ensemble exact
des trois nouvelles qualites ne coincide avec une qualite preexistante
(transpositions verifiees) : la reconnaissance exacte les rend uniques,
tandis qu'une sonorite partielle compatible avec plusieurs lectures reste
declaree ambiguë par `recognize`.
"""

from __future__ import annotations

import pytest

from anamu.harmony.chords import (
    ALTERED_DOMINANTS,
    INTERVALS,
    SEVENTHS,
    Quality,
    is_seventh,
    label,
    parse_roman,
    realize,
    recognize,
)
from anamu.harmony.pitch import Key

KEYS = [Key.parse("C"), Key.parse("Am")]

#: (texte, intervalles, pcs attendues en C majeur racine Sol, pcs en la mineur racine Mi)
ALTERED_CASES = [
    ("V7b9", (0, 4, 10, 13), (7, 11, 5, 8), (4, 8, 2, 5)),
    ("V7#9", (0, 4, 10, 15), (7, 11, 5, 10), (4, 8, 2, 7)),
    ("V7sus4", (0, 5, 7, 10), (7, 0, 2, 5), (4, 9, 11, 2)),
]


@pytest.mark.parametrize("key", KEYS, ids=["C-majeur", "A-mineur"])
@pytest.mark.parametrize(("text", "intervals", "pcs_c", "pcs_am"), ALTERED_CASES)
def test_aller_retour_complet_majeur_et_mineur(key, text, intervals, pcs_c, pcs_am):
    roman = parse_roman(text, key)
    assert roman.label() == text
    assert parse_roman(roman.label(), key) == roman
    assert INTERVALS[roman.quality] == intervals
    assert roman.quality in ALTERED_DOMINANTS
    assert is_seventh(roman.quality)

    chord = realize(roman, key)
    expected = pcs_c if key.mode == "major" else pcs_am
    assert chord.pcs == expected
    assert set(chord.pcs) == set(expected)
    assert chord.root == expected[0]
    assert chord.bass_pc == chord.root
    # etiquetage de l'accord absolu : meme chiffrage
    assert label(chord, key) == roman


@pytest.mark.parametrize("key", KEYS, ids=["C-majeur", "A-mineur"])
@pytest.mark.parametrize("text", ["V7b9", "V7#9", "V7sus4"])
def test_reconnaissance_exacte_sans_equivalence(key, text):
    chord = realize(parse_roman(text, key), key)
    result = recognize(chord.pcs, key)
    assert result.exact
    assert result.roman.label() == text
    assert result.chord.quality is chord.quality
    assert result.candidates == (text,)
    assert not result.ambiguous


def test_reconnaissance_avec_basse_preserve_le_renversement():
    key = Key.parse("C")
    roman = parse_roman("V6/5b9", key)
    chord = realize(roman, key)
    assert chord.bass_pc == 11  # tierce a la basse (6/5)
    result = recognize(chord.pcs, key, bass_pc=chord.bass_pc)
    assert result.roman.label() == "V6/5b9"
    assert parse_roman(result.roman.label(), key) == roman


def test_ambiguite_declaree_sur_sonorite_partielle():
    """Sol-Re-Fa (7,2,5) : compatible avec V7, V7sus4 et Ger+6 — non tranche."""
    key = Key.parse("C")
    result = recognize((7, 2, 5), key)
    assert not result.exact
    assert result.ambiguous
    assert "V7sus4" in result.candidates
    assert "V7" in result.candidates
    assert "Ger+6" in result.candidates


@pytest.mark.parametrize(
    ("text", "expected_label"),
    [
        ("V7", "V7"),
        ("V6/5", "V6/5"),
        ("vii°7", "vii°7"),
        ("ii7", "ii7"),
        ("Imaj7", "Imaj7"),
        ("It+6", "It+6"),
        ("Fr+6", "Fr+6"),
        ("Ger+6", "Ger+6"),
    ],
)
def test_regression_qualites_preexistantes(text, expected_label):
    key = Key.parse("C")
    roman = parse_roman(text, key)
    assert roman.label() == expected_label
    assert parse_roman(roman.label(), key) == roman
    assert label(realize(roman, key), key).label() == expected_label


def test_regression_intervalles_internes_inchanges():
    assert INTERVALS[Quality.MAJ] == (0, 4, 7)
    assert INTERVALS[Quality.DOM7] == (0, 4, 7, 10)
    assert INTERVALS[Quality.MAJ7] == (0, 4, 7, 11)
    assert INTERVALS[Quality.MIN7] == (0, 3, 7, 10)
    assert INTERVALS[Quality.DIM7] == (0, 3, 6, 9)
    assert INTERVALS[Quality.HALFDIM7] == (0, 3, 6, 10)
    assert INTERVALS[Quality.ITA6] == (0, 4, 10)
    assert INTERVALS[Quality.GER6] == (0, 4, 7, 10)
    assert INTERVALS[Quality.FRA6] == (0, 4, 6, 10)
    for quality in (
        Quality.DOM7,
        Quality.MAJ7,
        Quality.MIN7,
        Quality.DIM7,
        Quality.HALFDIM7,
    ):
        assert quality in SEVENTHS


def test_regression_equivalence_v7_ger6_toujours_declaree():
    key = Key.parse("C")
    result = recognize((7, 11, 2, 5), key)
    assert result.exact
    assert result.ambiguous
    assert set(result.candidates) == {"V7", "Ger+6"}


@pytest.mark.parametrize("bad", ["V7b9x", "V7#9x", "V7sus4x", "V9b7", "V7b5"])
def test_chiffrages_invalides_rejetes(bad):
    with pytest.raises(ValueError):
        parse_roman(bad, Key.parse("C"))


@pytest.mark.parametrize(
    "text",
    ["V7b9/V", "V7#9/V", "V7sus4/V", "V6/5b9", "V6/5#9", "V4/2sus4"],
)
def test_formes_renversees_et_secondaires_parsees(text):
    roman = parse_roman(text, Key.parse("C"))
    assert roman.label() == text
    assert parse_roman(roman.label(), Key.parse("C")) == roman
    assert roman.is_altered_dominant
