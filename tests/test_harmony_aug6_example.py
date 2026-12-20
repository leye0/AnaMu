"""Tests du parcours exécutable des sixtes augmentées (H12)."""

from __future__ import annotations

import json

from anamu.harmony.aug6_example import KEYS, main, render, walkthrough


class TestWalkthrough:
    def test_rapport_complet(self) -> None:
        report = walkthrough()
        assert len(report.comparisons) == len(KEYS)
        summary = report.summary()
        assert summary["keys"] == 2
        assert summary["variants"] == 6  # trois variantes par tonalité
        assert summary["parallel_fifth_risks"] == 2  # Ger+6 dans les deux tonalités
        assert summary["deceptive_readings"] == 4  # It+6 et Ger+6 déceptifs par tonalité

    def test_serialisable_et_stable(self) -> None:
        first = json.dumps(walkthrough().to_dict(), sort_keys=True)
        second = json.dumps(walkthrough().to_dict(), sort_keys=True)
        assert first == second

    def test_render(self) -> None:
        text = render(walkthrough())
        assert "Ab C F#" in text
        assert "F A D#" in text
        assert "It+6" in text
        assert "Fr+6" in text
        assert "Ger+6" in text
        assert "route 6/4 : G C E puis V" in text
        assert "quintes parallèles" in text

    def test_main(self, capsys: object) -> None:
        assert main([]) == 0
        assert main(["--json"]) == 0
