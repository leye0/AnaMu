"""Tests d'analyse de sequences de sonorites (chantier 01 — H01)."""

from __future__ import annotations

import pytest

from anamu.sonority import Sonority
from anamu.sonority.sequence import (
    SequenceAnalysis,
    analyze_sequence,
    bass_line,
    inversion_chain,
)


class TestAnalyseSequence:
    def test_progression_triades(self) -> None:
        # do majeur (do-mi-sol), ré mineur (ré-fa-la), sol majeur (sol-si-ré)
        progression = [
            [60, 64, 67],
            [62, 65, 69],
            [67, 71, 74],
        ]
        analysis = analyze_sequence(progression)
        assert analysis.length == 3
        assert analysis.figure_pattern == ("fondamentale", "fondamentale", "fondamentale")
        assert analysis.root_motion == (2, 5)  # do→ré, ré→sol

    def test_enchainement_renversements(self) -> None:
        # do majeur fondamentale -> do/E (6) -> do/G (6/4)
        progression = [
            [60, 64, 67],
            [64, 67, 72],
            [67, 72, 76],
        ]
        analysis = analyze_sequence(progression)
        assert analysis.figure_pattern == ("fondamentale", "6", "6/4")
        assert analysis.inversion_steps == 2
        assert any(s.figure_change for s in analysis.steps[1:])

    def test_basse_descendante(self) -> None:
        # do -> si -> la (basse descendante par demi-ton puis ton)
        progression = [
            [60, 64, 67],
            [59, 62, 66],
            [57, 60, 64],
        ]
        analysis = analyze_sequence(progression)
        assert analysis.bass_motion == (-1, -2)

    def test_basse_a_pedale(self) -> None:
        # pedale de do avec harmonies changeantes
        progression = [
            [48, 60, 64, 67],
            [48, 62, 65, 69],
            [48, 64, 67, 71],
        ]
        analysis = analyze_sequence(progression)
        assert analysis.pedal_bass
        assert all(m == 0 for m in analysis.bass_motion)

    def test_basse_independante_dans_progression(self) -> None:
        # fa diese a la basse (54), note etrangere a la meilleure lecture (do majeur)
        progression = [
            [54, 60, 64, 67],  # fa diese + do mi sol
            [60, 64, 67],
        ]
        analysis = analyze_sequence(progression)
        assert analysis.has_independent_bass

    def test_sans_fondamentale_dans_progression(self) -> None:
        # mi-si bemol avec basse forcee a do -> lecture sans fondamentale
        progression = [
            [60, 64, 67, 70],  # do7 complet
            [64, 70],  # mi si bemol (sans fondamentale)
        ]
        analysis = analyze_sequence(progression, bass_pcs=[0, 0])
        assert any(s.lecture.rootless for s in analysis.steps)

    def test_transition_complet_incomplet(self) -> None:
        progression = [
            [60, 64, 67, 70],  # complet
            [60, 64, 70],  # coquille
        ]
        analysis = analyze_sequence(progression)
        assert analysis.completeness_pattern == ("complet", "coquille")
        assert analysis.incomplete_steps == 1
        assert any(s.completeness_change for s in analysis.steps[1:])

    def test_notes_etrangeres_recurrentes(self) -> None:
        # fa diese (66) present dans les deux sonorites
        progression = [
            [60, 64, 67, 66],
            [60, 64, 67, 66],
        ]
        analysis = analyze_sequence(progression, bass_pcs=[0, 0])
        assert 66 in analysis.recurrent_non_chord

    def test_notes_etrangeres_isolees(self) -> None:
        progression = [
            [60, 64, 67, 66],  # fa diese isole
            [60, 64, 67],
        ]
        analysis = analyze_sequence(progression, bass_pcs=[0, 0])
        # fa diese n'apparait que dans 1 pas sur 2 -> pas recurrent
        assert 66 not in analysis.recurrent_non_chord

    def test_notes_etrangeres_recurrentes_trois(self) -> None:
        progression = [
            [60, 64, 67, 66],
            [60, 64, 67, 66],
            [60, 64, 67, 66],
        ]
        analysis = analyze_sequence(progression, bass_pcs=[0, 0, 0])
        assert 66 in analysis.recurrent_non_chord

    def test_partage_de_classes(self) -> None:
        progression = [
            [60, 64, 67],
            [60, 64, 69],  # do mi la
        ]
        analysis = analyze_sequence(progression)
        assert analysis.steps[1].shared_pcs == (0, 4)

    def test_vide_interdit(self) -> None:
        with pytest.raises(ValueError):
            analyze_sequence([])

    def test_bass_pcs_longueur(self) -> None:
        with pytest.raises(ValueError):
            analyze_sequence([[60, 64, 67]], bass_pcs=[0, 0])

    def test_sonority_objets(self) -> None:
        progression = [
            Sonority.from_keys([60, 64, 67]),
            Sonority.from_keys([64, 67, 72]),
        ]
        analysis = analyze_sequence(progression)
        assert analysis.figure_pattern == ("fondamentale", "6")

    def test_to_dict(self) -> None:
        analysis = analyze_sequence([[60, 64, 67], [64, 67, 72]])
        data = analysis.to_dict()
        assert data["length"] == 2
        assert data["figure_pattern"] == ["fondamentale", "6"]
        assert "bass_motion" in data

    def test_summary(self) -> None:
        analysis = analyze_sequence([[60, 64, 67], [64, 67, 72]])
        text = analysis.summary()
        assert "progression de 2 sonorites" in text
        assert "6" in text


class TestRaccourcis:
    def test_inversion_chain(self) -> None:
        progression = [
            [60, 64, 67],
            [64, 67, 72],
            [67, 72, 76],
        ]
        assert inversion_chain(progression) == ("fondamentale", "6", "6/4")

    def test_bass_line(self) -> None:
        progression = [
            [60, 64, 67],
            [64, 67, 72],
            [67, 72, 76],
        ]
        assert bass_line(progression) == (0, 4, 7)
