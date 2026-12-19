"""Tests des primitives de hauteur, tonalité et orthographe (C03)."""

from __future__ import annotations

import pytest

from anamu.harmony.pitch import (
    HARMONIC_MINOR_STEPS,
    MAJOR_STEPS,
    NATURAL_MINOR_STEPS,
    Key,
    accidental,
    letter_index,
    parse_tonic,
    pc,
    pc_name,
)


class TestPc:
    def test_normalisation(self) -> None:
        assert pc(12) == 0
        assert pc(-1) == 11
        assert pc(13) == 1

    def test_noms(self) -> None:
        assert pc_name(1) == "C#"
        assert pc_name(1, flats=True) == "Db"
        assert pc_name(10) == "A#"
        assert pc_name(10, flats=True) == "Bb"

    def test_alteration(self) -> None:
        assert accidental(-1) == "b"
        assert accidental(0) == ""
        assert accidental(1) == "#"
        assert accidental(3) == ""


class TestTonic:
    def test_parse(self) -> None:
        assert parse_tonic("C") == 0
        assert parse_tonic("F#") == 6
        assert parse_tonic("Bb") == 10
        assert parse_tonic("Ex") == 6  # E double-diese

    def test_parse_invalide(self) -> None:
        with pytest.raises(ValueError):
            parse_tonic("H")
        with pytest.raises(ValueError):
            parse_tonic("")

    def test_letter_index(self) -> None:
        assert letter_index("C") == 0
        assert letter_index("Bb") == 6
        assert letter_index("F#") == 3


class TestKey:
    def test_parse(self) -> None:
        assert Key.parse("C") == Key(0, "major")
        assert Key.parse("Am") == Key(9, "minor")
        assert Key.parse("Bb majeur") == Key(10, "major")
        assert Key.parse("F#", mode="minor") == Key(6, "minor")

    def test_parse_invalide(self) -> None:
        with pytest.raises(ValueError):
            Key.parse("")
        with pytest.raises(ValueError):
            Key.parse("C", mode="dorian")

    def test_gamme_majeure(self) -> None:
        key = Key.parse("C")
        assert key.steps == MAJOR_STEPS
        assert key.scale == (0, 2, 4, 5, 7, 9, 11)
        assert key.diatonic(4)
        assert not key.diatonic(6)

    def test_gamme_mineure(self) -> None:
        majeur = Key.parse("A")
        minor = Key.parse("Am")
        assert minor.steps == NATURAL_MINOR_STEPS
        assert minor.scale == (9, 11, 0, 2, 4, 5, 7)
        assert majeur.scale == (9, 11, 1, 2, 4, 6, 8)
        assert HARMONIC_MINOR_STEPS[-1] == 11

    def test_degre_pc(self) -> None:
        key = Key.parse("C")
        assert key.degree_pc(1) == 0
        assert key.degree_pc(5) == 7
        assert key.degree_pc(2, -1) == 1  # bII = Db
        with pytest.raises(ValueError):
            key.degree_pc(0)
        with pytest.raises(ValueError):
            key.degree_pc(8)

    def test_sensible_mineur(self) -> None:
        minor = Key.parse("Am")
        assert minor.degree_pc(7) == 7  # G naturel
        assert minor.degree_pc(7, 1) == 8  # G# sensible

    def test_orthographe(self) -> None:
        key = Key.parse("C")
        assert key.letter(1) == "C"
        assert key.letter(2) == "D"
        assert key.spelling(2, -1) == "Db"
        assert key.spelling(7, -1) == "Bb"
        assert key.spelling(4) == "F"

        bemol = Key.parse("Bb")
        assert bemol.letter(1) == "B"
        assert bemol.spelling(2) == "C"
        assert bemol.spelling(4) == "Eb"

    def test_orthographe_par_classe(self) -> None:
        key = Key.parse("C")
        assert key.spelling_of(1) == "C#"
        assert key.spelling_of(1, prefer="flat") == "Db"
        assert key.spelling_of(3, prefer="flat") == "Eb"
        assert key.spelling_of(6) == "F#"
        assert key.spelling_of(10, prefer="flat") == "Bb"
        with pytest.raises(ValueError):
            key.spelling_of(0, prefer="middle")

    def test_lettre_tonique_conservee(self) -> None:
        assert Key.parse("Bb").letter(1) == "B"
        assert Key.parse("Bb").spelling(2) == "C"
        assert Key.parse("Bb").spelling(4) == "Eb"
        assert Key.parse("F#").letter(1) == "F"
        # egalite sans tenir compte de l'orthographe
        assert Key.parse("Bb") == Key(10, "major")

    def test_to_dict(self) -> None:
        assert Key.parse("Am").to_dict() == {"tonic": "A", "mode": "minor"}
        assert Key.parse("Bb").to_dict() == {"tonic": "Bb", "mode": "major"}
