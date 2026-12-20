"""Tests du parcours exécutable du module harmonie (C03)."""

from __future__ import annotations

import json

from anamu.harmony.example import MELODY, PROGRESSIONS, main, render, walkthrough
from anamu.harmony.pitch import Key
from anamu.harmony.progression import SequenceKind


class TestWalkthrough:
    def test_rapport_complet(self) -> None:
        report = walkthrough()
        assert report.key == {"tonic": "C", "mode": "major"}
        assert len(report.analyses) == len(PROGRESSIONS)
        assert report.options
        assert report.harmonizations
        summary = report.summary()
        assert summary["progressions"] == 6
        assert summary["prepared"] >= 6  # chaque paire préparation-V est préparée

    def test_analyses_attendues(self) -> None:
        report = walkthrough()
        labels = [a.sequence_label for a in report.analyses]
        assert "ii-V-I" in labels
        assert "N6-V-I" in labels
        assert "Ger+6-V-I" in labels
        substitutions = [a for a in report.analyses if a.sequence is SequenceKind.SUBSTITUTED]
        assert len(substitutions) == 5  # tout sauf ii-V-I littéral

    def test_serialisable_et_stable(self) -> None:
        first = json.dumps(walkthrough().to_dict(), sort_keys=True)
        second = json.dumps(walkthrough().to_dict(), sort_keys=True)
        assert first == second

    def test_render(self) -> None:
        text = render(walkthrough())
        assert "tonalité C major" in text
        assert "It+6" in text
        assert "Ger+6" in text
        assert f"soprano=" in text

    def test_tonalite_mineure(self) -> None:
        report = walkthrough(Key.parse("Am"))
        assert report.key["mode"] == "minor"
        assert any("i" in a.sequence_label for a in report.analyses)

    def test_main(self, capsys: object) -> None:
        assert main([]) == 0
        assert main(["--json"]) == 0
