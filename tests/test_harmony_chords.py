"""Tests du vocabulaire accordial, du chiffrage et de la reconnaissance (C03)."""

from __future__ import annotations

import pytest

from anamu.harmony.chords import (
    INTERVALS,
    Chord,
    Quality,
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
from anamu.harmony.pitch import Key

C = Key.parse("C")
AM = Key.parse("Am")


class TestQualites:
    def test_intervalles(self) -> None:
        assert INTERVALS[Quality.MAJ] == (0, 4, 7)
        assert INTERVALS[Quality.DIM7] == (0, 3, 6, 9)
        assert INTERVALS[Quality.HALFDIM7] == (0, 3, 6, 10)

    def test_base_et_septieme(self) -> None:
        assert base_quality(Quality.DOM7) is Quality.MAJ
        assert base_quality(Quality.HALFDIM7) is Quality.DIM
        assert is_seventh(Quality.MIN7)
        assert not is_seventh(Quality.MIN)

    def test_qualite_defaut(self) -> None:
        assert default_quality(C, 2) is Quality.MIN
        assert default_quality(C, 5) is Quality.MAJ
        assert default_quality(AM, 2) is Quality.DIM
        assert default_quality(AM, 1) is Quality.MIN

    def test_sensible_mineur(self) -> None:
        assert harmonic_alter(AM, 7, 0) == 1
        assert harmonic_alter(C, 7, 0) == 0
        assert harmonic_alter(AM, 7, -1) == -1


class TestChord:
    def test_pcs_et_basse(self) -> None:
        chord = Chord(root=0, quality=Quality.MAJ, bass=4)  # C/E
        assert chord.pcs == (0, 4, 7)
        assert chord.bass_pc == 4
        assert chord.inversion == 1
        assert not chord.has_seventh

    def test_basse_etrangere(self) -> None:
        chord = Chord(root=0, quality=Quality.MAJ, bass=1)
        assert chord.inversion == -1

    def test_septieme(self) -> None:
        chord = Chord(root=7, quality=Quality.DOM7)  # G7
        assert chord.pcs == (7, 11, 2, 5)
        assert chord.has_seventh


class TestRomanChord:
    def test_labels(self) -> None:
        assert RomanChord(1, 0, Quality.MAJ).label() == "I"
        assert RomanChord(2, 0, Quality.MIN).label() == "ii"
        assert RomanChord(2, 0, Quality.MIN, inversion=1).label() == "ii6"
        assert RomanChord(2, -1, Quality.MAJ, inversion=1).label() == "N6"
        assert RomanChord(2, -1, Quality.MAJ).label() == "N"
        assert RomanChord(5, 0, Quality.DOM7).label() == "V7"
        assert RomanChord(5, 0, Quality.DOM7, inversion=1).label() == "V6/5"
        assert RomanChord(7, 0, Quality.DIM).label() == "vii°"
        assert RomanChord(7, 0, Quality.HALFDIM7).label() == "viiø7"
        assert RomanChord(5, 0, Quality.MAJ, secondary="V").label() == "V/V"
        assert RomanChord(1, 0, Quality.MAJ7).label() == "Imaj7"

    def test_degre_fonction_et_napolitaine(self) -> None:
        assert RomanChord(5, 0, Quality.MAJ, secondary="V").function_degree == 5
        assert RomanChord(2, -1, Quality.MAJ, inversion=1).is_neapolitan
        assert RomanChord(2, 0, Quality.MIN).is_neapolitan is False

    def test_validation(self) -> None:
        with pytest.raises(ValueError):
            RomanChord(0)
        with pytest.raises(ValueError):
            RomanChord(8)
        with pytest.raises(ValueError):
            RomanChord(1, inversion=-1)


class TestRealize:
    def test_diatoniques(self) -> None:
        assert realize(RomanChord(1, 0, Quality.MAJ), C) == Chord(0, Quality.MAJ)
        assert realize(RomanChord(2, 0, Quality.MIN), C) == Chord(2, Quality.MIN)
        assert realize(RomanChord(5, 0, Quality.MAJ, inversion=1), C) == Chord(
            7, Quality.MAJ, bass=11
        )

    def test_napolitaine(self) -> None:
        chord = realize(parse_roman("N6", C), C)
        assert chord == Chord(1, Quality.MAJ, bass=5)  # Db/F
        assert chord.pcs == (1, 5, 8)

    def test_mineur_harmonique(self) -> None:
        # V en mineur porte la sensible : G# pour A mineur
        assert realize(RomanChord(5, 0, Quality.MAJ), AM) == Chord(4, Quality.MAJ)
        assert realize(RomanChord(7, 0, Quality.DIM), AM) == Chord(8, Quality.DIM)

    def test_dominante_secondaire(self) -> None:
        chord = realize(RomanChord(5, 0, Quality.DOM7, secondary="V"), C)
        assert chord == Chord(2, Quality.DOM7)  # D7 -> G


class TestParseRoman:
    @pytest.mark.parametrize(
        "text,expected",
        [
            ("I", "I"),
            ("ii6", "ii6"),
            ("V7", "V7"),
            ("V6/5", "V6/5"),
            ("bII6", "N6"),
            ("N6", "N6"),
            ("N", "N"),
            ("vii°", "vii°"),
            ("vii°7", "vii°7"),
            ("viiø7", "viiø7"),
            ("ii°6", "ii°6"),
            ("ii°6/5", "ii°6/5"),
            ("V/V", "V/V"),
            ("V7/V", "V7/V"),
            ("Imaj7", "Imaj7"),
            ("bVI", "bVI"),
        ],
    )
    def test_roundtrip(self, text: str, expected: str) -> None:
        assert parse_roman(text, C).label() == expected

    def test_figures_septieme(self) -> None:
        assert parse_roman("V4/3", C).inversion == 2
        assert parse_roman("V4/2", C).inversion == 3
        assert parse_roman("ii7", C).quality is Quality.MIN7
        assert parse_roman("ii6/5", C).quality is Quality.MIN7

    def test_invalide(self) -> None:
        for bad in ("", "X", "H7", "ii6/x", "b", "iix"):
            with pytest.raises(ValueError):
                parse_roman(bad, C)

    def test_casse_significative(self) -> None:
        assert parse_roman("V", C).quality is Quality.MAJ
        assert parse_roman("v", C).quality is Quality.MIN
        assert parse_roman("II", C).quality is Quality.MAJ
        assert parse_roman("bVI", C).quality is Quality.MAJ
        assert parse_roman("bVII", AM).quality is Quality.MAJ
        assert parse_roman("vii", C).quality is Quality.DIM

    def test_mineur_qualites(self) -> None:
        assert parse_roman("ii", AM).quality is Quality.MIN
        assert parse_roman("ii°", AM).quality is Quality.DIM
        assert parse_roman("iv", AM).quality is Quality.MIN
        assert parse_roman("V", AM).quality is Quality.MAJ
        assert parse_roman("v", AM).quality is Quality.MIN


class TestLabel:
    def test_retour(self) -> None:
        assert label(Chord(0, Quality.MAJ), C).label() == "I"
        assert label(Chord(1, Quality.MAJ, bass=5), C).label() == "N6"
        # C#/Db ambigu : la lecture etablie est la dominante secondaire de ii
        assert label(Chord(2, Quality.DOM7), C).label() == "V7/V"
        assert label(Chord(7, Quality.DIM), AM).label() == "vii°"

    def test_napolitaine_reconnue(self) -> None:
        assert label(Chord(1, Quality.MAJ), C).is_neapolitan


class TestRecognize:
    def test_accord_exact(self) -> None:
        rec = recognize([0, 4, 7], C)
        assert rec.exact
        assert rec.roman.label() == "I"
        assert not rec.ambiguous

    def test_ambiguite_declaree(self) -> None:
        rec = recognize([0, 7, 2], C)  # C-G-D : quinte + neuvieme
        assert rec.candidates
        assert rec.score < 1.0

    def test_basse_imposee(self) -> None:
        rec = recognize([1, 5, 8], C, bass_pc=5)
        assert rec.chord == Chord(1, Quality.MAJ, bass=5)
        assert rec.roman.label() == "N6"

    def test_vide(self) -> None:
        with pytest.raises(ValueError):
            recognize([], C)


class TestAugmentedSixth:
    def test_parse_et_label(self) -> None:
        assert parse_roman("It+6", C).label() == "It+6"
        assert parse_roman("Ger+6", C).label() == "Ger+6"
        assert parse_roman("Fr+6", C).label() == "Fr+6"
        assert parse_roman("It6", C).label() == "It+6"
        assert parse_roman("ger6", C).label() == "Ger+6"

    def test_fondamentale_selon_mode(self) -> None:
        # majeur : b6 (Ab en do) ; mineur : 6 naturelle (fa en la)
        it_maj = parse_roman("It+6", C)
        it_min = parse_roman("It+6", AM)
        assert (it_maj.degree, it_maj.alter) == (6, -1)
        assert (it_min.degree, it_min.alter) == (6, 0)
        assert it_maj.is_augmented_sixth and it_min.is_augmented_sixth

    def test_realise(self) -> None:
        # It+6 en do : Ab-C-F# ; Ger+6 : Ab-C-Eb-F# ; Fr+6 : Ab-C-D-F#
        assert realize(parse_roman("It+6", C), C) == Chord(8, Quality.ITA6)
        assert realize(parse_roman("It+6", C), C).pcs == (8, 0, 6)
        assert set(realize(parse_roman("Ger+6", C), C).pcs) == {8, 0, 3, 6}
        assert set(realize(parse_roman("Fr+6", C), C).pcs) == {8, 0, 2, 6}
        # en la mineur : F-A-D#
        assert realize(parse_roman("It+6", AM), AM).pcs == (5, 9, 3)

    def test_intervalle_caracteristique(self) -> None:
        # la sixte augmentee b6 -> #4 (10 demi-tons depuis la fondamentale)
        assert 10 in INTERVALS[Quality.ITA6]
        assert INTERVALS[Quality.GER6] == (0, 4, 7, 10)
        assert INTERVALS[Quality.FRA6] == (0, 4, 6, 10)

    def test_label_depuis_accord(self) -> None:
        assert label(Chord(8, Quality.GER6), C).label() == "Ger+6"
        assert label(Chord(8, Quality.ITA6), C).label() == "It+6"
        assert label(Chord(5, Quality.FRA6), AM).label() == "Fr+6"

    def test_rejet(self) -> None:
        with pytest.raises(ValueError):
            parse_roman("Ger+6/V", C)
        with pytest.raises(ValueError):
            parse_roman("It+7", C)

    def test_reconnaissance_ambigu_ger6(self) -> None:
        # Ger+6 (Ab-C-Eb-F#) = enharmonie d'une septieme de dominante
        rec = recognize([8, 0, 3, 6], C, bass_pc=8)
        assert rec.ambiguous
        assert "Ger+6" in rec.candidates
