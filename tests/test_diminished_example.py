"""Tests du parcours exécutable et du pont harmony (chantier 10, L5-L6)."""

from __future__ import annotations

from anamu.diminished import (
    chord_from_spelling,
    harmony_bridge,
    roman_for_reading,
    spell_diminished7,
)
from anamu.diminished.core import readings
from anamu.diminished.example import main, render, walkthrough
from anamu.harmony.pitch import Key


class TestParcours:
    def test_walkthrough(self) -> None:
        report = walkthrough()
        assert len(report.collections) == 3
        assert len(report.spellings) == 4
        assert len(report.targets) == 8
        assert len(report.deferred_v) == 4
        assert len(report.reinterprets) >= 1

    def test_roles_exposes(self) -> None:
        report = walkthrough()
        roles = {row["role"] for row in report.passage}
        assert "neighbor" in roles
        assert "passing" in roles

    def test_summary_et_to_dict(self) -> None:
        report = walkthrough()
        summary = report.summary()
        assert summary["spellings"] == 4
        data = report.to_dict()
        assert data["spellings"][0]["label"].endswith("°7")

    def test_render_stable(self) -> None:
        text = render(walkthrough())
        assert "F#°7" in text
        assert "Collections distinctes : 3" in text

    def test_main(self, capsys) -> None:
        code = main([])
        assert code == 0
        out = capsys.readouterr().out
        assert "Septiemes diminuees" in out

    def test_main_json(self, capsys) -> None:
        code = main(["--json"])
        assert code == 0
        out = capsys.readouterr().out
        assert '"spellings"' in out


class TestPont:
    def test_chord_depuis_graphie(self) -> None:
        chord = chord_from_spelling(spell_diminished7("C#"))
        assert chord.root == 1
        assert chord.pcs == (1, 4, 7, 10)

    def test_roman_vii(self) -> None:
        key = Key.parse("C")
        reading = next(r for r in readings({11, 2, 5, 8}) if r.root_pc == 11)
        roman = roman_for_reading(reading, key)
        assert roman.label() == "vii°7"
        assert roman.alter == 0

    def test_roman_chromatique(self) -> None:
        key = Key.parse("C")
        reading = next(r for r in readings({1, 4, 7, 10}) if r.root_pc == 1)
        roman = roman_for_reading(reading, key)
        assert "°7" in roman.label()
        assert roman.alter in (-1, 1)

    def test_bridge_pertes(self) -> None:
        key = Key.parse("C")
        note = harmony_bridge(spell_diminished7("C#"), key)
        assert any("basse" in loss for loss in note.losses)
        data = note.to_dict()
        assert "°7" in data["roman"]
