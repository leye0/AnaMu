"""Tests des lectures fonctionnelles : tonique, pré-dominante, dominante (C03)."""

from __future__ import annotations

import pytest

from anamu.harmony.chords import Quality, RomanChord, parse_roman
from anamu.harmony.functions import (
    HarmonyFunction,
    describes_dominant,
    function_of,
    is_augmented_sixth,
    is_cadential_64,
    is_neapolitan,
    predominant_candidates,
)
from anamu.harmony.pitch import Key

C = Key.parse("C")
AM = Key.parse("Am")


class TestFunctionOf:
    @pytest.mark.parametrize(
        "text,expected",
        [
            ("I", HarmonyFunction.TONIC),
            ("I6", HarmonyFunction.TONIC),
            ("iii", HarmonyFunction.TONIC),
            ("vi", HarmonyFunction.TONIC),
            ("ii", HarmonyFunction.PREDOMINANT),
            ("ii6", HarmonyFunction.PREDOMINANT),
            ("IV", HarmonyFunction.PREDOMINANT),
            ("IV6", HarmonyFunction.PREDOMINANT),
            ("iv", HarmonyFunction.PREDOMINANT),
            ("N6", HarmonyFunction.PREDOMINANT),
            ("bII6", HarmonyFunction.PREDOMINANT),
            ("V", HarmonyFunction.DOMINANT),
            ("V7", HarmonyFunction.DOMINANT),
            ("v", HarmonyFunction.DOMINANT),
            ("vii°", HarmonyFunction.DOMINANT),
            ("viiø7", HarmonyFunction.DOMINANT),
            ("V/V", HarmonyFunction.DOMINANT),
            ("V7/vi", HarmonyFunction.DOMINANT),
        ],
    )
    def test_lectures(self, text: str, expected: HarmonyFunction) -> None:
        assert function_of(parse_roman(text, C)) is expected

    def test_indetermine(self) -> None:
        # bVII majeur modal : ni dominante ni pré-dominante établie
        assert function_of(parse_roman("bVII", AM)) is HarmonyFunction.UNDETERMINED
        # VII majeur non diminue (altération hors convention vii°)
        assert function_of(RomanChord(7, 0, Quality.MAJ)) is HarmonyFunction.UNDETERMINED

    def test_fonction_par_degre_meme_altere(self) -> None:
        # la fonction suit le degré : les emprunts restent de la fonction tonique
        assert function_of(RomanChord(3, -1, Quality.MAJ)) is HarmonyFunction.TONIC
        assert function_of(RomanChord(6, -1, Quality.MAJ)) is HarmonyFunction.TONIC

    def test_napolitaine_preparation(self) -> None:
        # bII (fondamentale, sans 6) reste une pré-dominante
        neo = RomanChord(2, -1, Quality.MAJ)
        assert function_of(neo) is HarmonyFunction.PREDOMINANT
        assert function_of(neo, C) is HarmonyFunction.PREDOMINANT

    def test_mineur(self) -> None:
        assert function_of(parse_roman("ii°", AM)) is HarmonyFunction.PREDOMINANT
        assert function_of(parse_roman("iv", AM)) is HarmonyFunction.PREDOMINANT
        assert function_of(parse_roman("V", AM)) is HarmonyFunction.DOMINANT
        assert function_of(parse_roman("VII", AM)) is HarmonyFunction.DOMINANT


class TestPredicates:
    def test_napolitaine(self) -> None:
        assert is_neapolitan(parse_roman("N6", C))
        assert is_neapolitan(parse_roman("bII6", C))
        assert not is_neapolitan(parse_roman("ii", C))
        assert not is_neapolitan(parse_roman("bII7", C))

    def test_accord_attente(self) -> None:
        assert is_cadential_64(RomanChord(1, 0, Quality.MAJ, inversion=2))
        assert not is_cadential_64(RomanChord(1, 0, Quality.MAJ, inversion=2, secondary="V"))
        assert not is_cadential_64(RomanChord(1, 0, Quality.MAJ, inversion=1))

    def test_decrit_dominante(self) -> None:
        assert describes_dominant(parse_roman("V", C))
        assert describes_dominant(parse_roman("V7/V", C))
        assert describes_dominant(parse_roman("vii°", C))
        assert not describes_dominant(parse_roman("I", C))
        assert not describes_dominant(parse_roman("ii", C))


class TestPredominantCandidates:
    def test_majeur(self) -> None:
        got = predominant_candidates(C)
        assert got == ("ii", "ii6", "IV", "IV6", "bII6")
        assert "N6" not in got  # forme canonique bII6 (parse -> N6)

    def test_mineur(self) -> None:
        got = predominant_candidates(AM)
        assert got[0] == "ii°"
        assert "iv" in got and "iv6" in got
        assert "bII6" in got

    def test_options(self) -> None:
        assert predominant_candidates(C, neapolitan=False) == ("ii", "ii6", "IV", "IV6")
        sevenths = predominant_candidates(C, seventh=True)
        assert "ii7" in sevenths and "ii6/5" in sevenths and "IV7" in sevenths

    def test_tous_parse_et_predominants(self) -> None:
        for key in (C, AM):
            for text in predominant_candidates(key, seventh=True):
                roman = parse_roman(text, key)
                assert function_of(roman) is HarmonyFunction.PREDOMINANT, text


class TestAugmentedSixth:
    def test_fonction_pre_dominante(self) -> None:
        for text in ("It+6", "Ger+6", "Fr+6"):
            roman = parse_roman(text, C)
            assert function_of(roman) is HarmonyFunction.PREDOMINANT
            assert is_augmented_sixth(roman)
            assert not is_neapolitan(roman)
        assert is_augmented_sixth(parse_roman("It+6", AM))
        assert not is_augmented_sixth(parse_roman("N6", C))
        assert not is_augmented_sixth(parse_roman("V7", C))

    def test_candidats(self) -> None:
        got = predominant_candidates(C, aug6=True)
        assert got == ("ii", "ii6", "IV", "IV6", "bII6", "It+6", "Fr+6", "Ger+6")
        minor = predominant_candidates(AM, aug6=True, neapolitan=False)
        assert "It+6" in minor and "Ger+6" in minor

    def test_tous_parse_et_pre_dominants(self) -> None:
        for key in (C, AM):
            for text in predominant_candidates(key, seventh=True, aug6=True):
                assert function_of(parse_roman(text, key)) is HarmonyFunction.PREDOMINANT, text
