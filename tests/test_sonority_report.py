"""Tests du rapport unifié H01 (chantier 01)."""

from __future__ import annotations

import pytest

from anamu.sonority import Sonority
from anamu.sonority.report import UnifiedReport, build_report


class TestRapportUnifie:
    def test_progression_complete(self) -> None:
        progression = [
            [60, 64, 67],
            [64, 67, 72],
            [67, 72, 76],
            [60, 64, 70],
        ]
        report = build_report(progression)
        assert isinstance(report, UnifiedReport)
        assert len(report.sonorities) == 4
        assert report.sequence.length == 4

    def test_lignes_sonorite(self) -> None:
        progression = [[60, 64, 67], [64, 67, 72]]
        report = build_report(progression)
        assert report.sonorities[0].root == 0
        assert report.sonorities[0].quality == "maj"
        assert report.sonorities[0].figure == ""
        assert report.sonorities[1].figure == "6"

    def test_geometrie_integree(self) -> None:
        progression = [[60, 64, 67], [36, 48, 52, 55]]
        report = build_report(progression)
        assert report.sonorities[0].close
        assert not report.sonorities[0].spread
        assert report.sonorities[1].spread

    def test_doublures(self) -> None:
        progression = [[60, 64, 67, 72]]
        report = build_report(progression)
        assert report.sonorities[0].doublings == (0,)

    def test_compteurs(self) -> None:
        progression = [
            [60, 64, 67],
            [64, 67, 72],
            [60, 64, 70],
        ]
        report = build_report(progression)
        assert report.summary["sonorites"] == 3
        assert report.summary["renversements"] >= 1
        assert report.summary["complets"] >= 1

    def test_coquille_compteur(self) -> None:
        progression = [[60, 64, 67], [60, 64, 70]]
        report = build_report(progression)
        assert report.summary["coquilles"] >= 1

    def test_sans_fondamentale_compteur(self) -> None:
        progression = [[60, 64, 67, 70], [64, 70]]
        report = build_report(progression, bass_pcs=[0, 0])
        assert report.summary["sans_fondamentale"] >= 1

    def test_basse_independante_compteur(self) -> None:
        progression = [[54, 60, 64, 67], [60, 64, 67]]
        report = build_report(progression)
        assert report.summary["basses_independantes"] >= 1

    def test_notes_etrangeres_compteur(self) -> None:
        progression = [[60, 64, 67, 66], [60, 64, 67]]
        report = build_report(progression, bass_pcs=[0, 0])
        assert report.summary["notes_etrangeres"] >= 1

    def test_to_dict(self) -> None:
        progression = [[60, 64, 67], [64, 67, 72]]
        data = build_report(progression).to_dict()
        assert "sonorities" in data
        assert "sequence" in data
        assert "summary" in data
        assert len(data["sonorities"]) == 2

    def test_render(self) -> None:
        progression = [[60, 64, 67], [64, 67, 72]]
        text = build_report(progression).render()
        assert "Rapport H01" in text
        assert "Sonorites" in text
        assert "Mouvements" in text
        assert "Compteurs" in text

    def test_vide_interdit(self) -> None:
        with pytest.raises(ValueError):
            build_report([])

    def test_sonority_objets(self) -> None:
        progression = [
            Sonority.from_keys([60, 64, 67]),
            Sonority.from_keys([64, 67, 72]),
        ]
        report = build_report(progression)
        assert len(report.sonorities) == 2

    def test_line_format(self) -> None:
        progression = [[60, 64, 67]]
        report = build_report(progression)
        line = report.sonorities[0].line()
        assert "[0]" in line
        assert "0 maj" in line
        assert "fondamentale" in line
