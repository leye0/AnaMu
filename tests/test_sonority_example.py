"""Tests du parcours de demonstration H01 (chantier 01)."""

from __future__ import annotations

import json
import subprocess
import sys

from anamu.sonority.example import render, summary, walkthrough


class TestWalkthrough:
    def test_tous_les_cas_executes(self) -> None:
        reports = walkthrough()
        assert len(reports) >= 10

    def test_triade_complete(self) -> None:
        reports = {r.title: r for r in walkthrough()}
        triade = reports["Triade majeure complete (do)"]
        assert triade.root == 0
        assert triade.quality == "maj"
        assert triade.kind == "complet"
        assert triade.figure == ""

    def test_coquille(self) -> None:
        reports = {r.title: r for r in walkthrough()}
        coquille = reports["Coquille do7 sans quinte"]
        assert coquille.root == 0
        assert coquille.quality == "dom7"
        assert coquille.kind == "coquille"
        assert coquille.incomplete
        assert 7 in coquille.missing_core

    def test_sans_fondamentale(self) -> None:
        reports = {r.title: r for r in walkthrough()}
        sans = reports["Coquille sans fondamentale (mi-si bemol)"]
        assert sans.rootless
        assert sans.kind == "sans fondamentale"

    def test_renversement_6(self) -> None:
        reports = {r.title: r for r in walkthrough()}
        sixte = reports["Renversement 6 (mi-sol-do)"]
        assert sixte.figure == "6"
        assert sixte.bass_pc == 4

    def test_renversement_64(self) -> None:
        reports = {r.title: r for r in walkthrough()}
        sixquarte = reports["Renversement 6/4 (sol-do-mi)"]
        assert sixquarte.figure == "6/4"
        assert sixquarte.bass_pc == 7

    def test_basse_independante(self) -> None:
        reports = {r.title: r for r in walkthrough()}
        basse = reports["Basse independante (si-do-mi-sol)"]
        assert basse.foreign_bass

    def test_note_etrangere(self) -> None:
        reports = {r.title: r for r in walkthrough()}
        etrangere = reports["Note etrangere candidate (do-mi-sol-fa diese)"]
        assert etrangere.non_chord_tones
        assert 66 in etrangere.non_chord_tones

    def test_quinte_seule(self) -> None:
        reports = {r.title: r for r in walkthrough()}
        puissance = reports["Quinte seule / puissance (do-sol)"]
        assert puissance.kind == "quinte seule"

    def test_symetrie_diminuee(self) -> None:
        reports = {r.title: r for r in walkthrough()}
        dim = reports["Septieme diminuee symetrique (do-mib-solb-la)"]
        assert dim.quality == "dim7"

    def test_summary(self) -> None:
        counts = summary()
        assert counts["cases"] >= 10
        assert counts["complete"] >= 1
        assert counts["coquille"] >= 1
        assert counts["sans_fondamentale"] >= 1
        assert counts["basse_independante"] >= 1
        assert counts["notes_etrangeres"] >= 1

    def test_render_textuel(self) -> None:
        text = render()
        assert "Sonorites" in text
        assert "Arpeges" in text
        assert "basse independante" in text


class TestCLI:
    def test_module_executable(self) -> None:
        import os

        env = {**os.environ, "PYTHONPATH": "src"}
        result = subprocess.run(
            [sys.executable, "-m", "anamu.sonority"],
            capture_output=True,
            text=True,
            timeout=30,
            env=env,
        )
        assert result.returncode == 0
        assert "fondamentale" in result.stdout

    def test_module_json(self) -> None:
        import os

        env = {**os.environ, "PYTHONPATH": "src"}
        result = subprocess.run(
            [sys.executable, "-m", "anamu.sonority", "--json"],
            capture_output=True,
            text=True,
            timeout=30,
            env=env,
        )
        assert result.returncode == 0
        payload = json.loads(result.stdout)
        assert payload["summary"]["cases"] >= 10
        assert len(payload["cases"]) >= 10
