"""Tests des graphies réelles et de la réinterprétation (chantier 10, L2)."""

from __future__ import annotations

import pytest

from anamu.diminished.core import readings
from anamu.diminished.spellings import (
    SpelledNote,
    best_spelling,
    enharmonic_shift,
    parse_note_name,
    respell,
    spell_diminished7,
    spell_reading,
    spelling_candidates,
)


class TestSpelledNote:
    def test_nom_et_classe(self) -> None:
        assert SpelledNote("C", 1).name() == "C#"
        assert SpelledNote("B", -1).pc() == 10
        assert SpelledNote("F", -2).name() == "Fbb"

    def test_parse(self) -> None:
        assert parse_note_name("Bb").pc() == 10
        assert parse_note_name("Fx").pc() == 7
        assert parse_note_name("Ebb").alter == -2
        with pytest.raises(ValueError):
            parse_note_name("H")


class TestGraphies:
    def test_croise_diminuee(self) -> None:
        spelling = spell_diminished7("C#")
        assert spelling.name() == "C#°7"
        assert [n.name() for n in spelling.notes] == ["C#", "E", "G", "Bb"]
        assert spelling.pcs == (1, 4, 7, 10)
        assert spelling.well_spelled

    def test_la_diesis(self) -> None:
        spelling = spell_diminished7("A#")
        assert [n.name() for n in spelling.notes] == ["A#", "C#", "E", "G"]

    def test_quatre_graphies(self) -> None:
        candidates = spelling_candidates({1, 4, 7, 10})
        assert len(candidates) == 4
        roots = {c.root_pc for c in candidates}
        assert roots == {1, 4, 7, 10}

    def test_meilleure_graphie(self) -> None:
        best = best_spelling({1, 4, 7, 10})
        assert best is not None
        assert best.root_pc == 1
        assert best.name() == "C#°7"

    def test_non_diminuee_vide(self) -> None:
        assert spelling_candidates({0, 4, 7}) == ()
        assert best_spelling({0, 4, 7}) is None

    def test_spell_reading(self) -> None:
        reading = readings({1, 4, 7, 10})[0]
        assert spell_reading(reading).name() == "C#°7"

    def test_to_dict(self) -> None:
        data = spell_diminished7("C#").to_dict()
        assert data["label"] == "C#°7"
        assert data["notes"] == ["C#", "E", "G", "Bb"]
        assert data["spelling_score"] == 1


class TestReinterpretation:
    def test_respell_conserve_les_classes(self) -> None:
        source = spell_diminished7("C#")
        target = respell(source, "A#")
        assert sorted(source.pcs) == sorted(target.pcs)
        assert target.name() == "A#°7"

    def test_enharmonic_shift(self) -> None:
        shift = enharmonic_shift(spell_diminished7("C#"), "A#")
        assert shift == {"C#": "A#", "E": "C#", "G": "E", "Bb": "G"}

    def test_respell_hors_collection(self) -> None:
        with pytest.raises(ValueError):
            respell(spell_diminished7("C#"), "C")
