"""Tests des fondamentales, renversements et accords incomplets (chantier 01 — H01)."""

from __future__ import annotations

import pytest

from anamu.sonority import (
    Quality,
    Sonority,
    ambiguity,
    analyze_completeness,
    best_fundamental,
    figure_for,
    fundamental_candidates,
    inversion_state,
    rootless,
    rootless_candidates,
    shell_candidates,
    shell_voicing,
    symmetric_readings,
)
from anamu.sonority.inversion import Inversion


class TestFondamentales:
    def test_triade_complete(self) -> None:
        s = Sonority.from_keys([60, 64, 67])  # C E G
        best = best_fundamental(s)
        assert best.root == 0
        assert best.quality is Quality.MAJ
        assert best.exact
        assert not best.is_incomplete
        assert not best.is_rootless
        assert best.missing_core == ()

    def test_triade_mineure(self) -> None:
        s = Sonority.from_keys([57, 60, 64])  # A C E
        best = best_fundamental(s)
        assert best.root == 9
        assert best.quality is Quality.MIN
        assert best.exact

    def test_septieme_complete(self) -> None:
        s = Sonority.from_keys([60, 64, 67, 70])  # C E G Bb
        best = best_fundamental(s)
        assert best.root == 0
        assert best.quality is Quality.DOM7
        assert best.exact

    def test_candidates_exposes(self) -> None:
        s = Sonority.from_keys([60, 64, 67])
        candidates = fundamental_candidates(s, limit=8)
        assert candidates[0].root == 0
        assert candidates[0].quality is Quality.MAJ
        assert len(candidates) >= 2

    def test_quinte_absente_coquille(self) -> None:
        s = Sonority.from_keys([60, 64, 70])  # C E Bb (coquille C7 sans quinte)
        best = best_fundamental(s)
        assert best.root == 0
        assert best.quality is Quality.DOM7
        assert best.is_shell
        assert best.is_incomplete
        assert 7 in best.missing_core
        assert best.missing_shell == ()  # coquille (0,4,10) complete

    def test_coquilles_explicites(self) -> None:
        s = Sonority.from_keys([60, 64, 70])
        shells = shell_candidates(s)
        assert any(c.root == 0 and c.quality is Quality.DOM7 for c in shells)

    def test_sans_fondamentale(self) -> None:
        s = Sonority.from_keys([64, 70])  # E Bb — guides de C7
        cands = rootless_candidates(s)
        assert cands
        c7 = next(c for c in cands if c.root == 0 and c.quality is Quality.DOM7)
        assert c7.is_rootless
        assert 0 in c7.missing_core
        assert rootless(s, root=0)  # declaree absente, pas fabriquee

    def test_symetrie_diminuee(self) -> None:
        s = Sonority.from_keys([60, 63, 66, 69])  # C Eb Gb A
        readings = symmetric_readings(s)
        roots = {r.root for r in readings}
        assert roots == {0, 3, 6, 9}
        assert all(r.quality is Quality.DIM7 for r in readings)

    def test_symetrie_augmentee(self) -> None:
        s = Sonority.from_keys([60, 64, 68])  # C E G#
        readings = symmetric_readings(s)
        roots = {r.root for r in readings}
        assert roots == {0, 4, 8}
        assert all(r.quality is Quality.AUG for r in readings)

    def test_ambiguite_exposee(self) -> None:
        s = Sonority.from_keys([60, 63, 66, 69])
        tied = ambiguity(s, bass_pc=1)  # basse hors symetrie pour ne pas trancher
        assert len(tied) >= 1

    def test_quinte_seule(self) -> None:
        s = Sonority.from_keys([60, 67])  # C G
        candidates = fundamental_candidates(s, limit=6)
        majors = [c for c in candidates if c.root == 0 and c.quality is Quality.MAJ]
        assert majors
        assert 4 in majors[0].missing_core  # tierce absente

    def test_observed_conserve(self) -> None:
        s = Sonority.from_keys([60, 64, 67])
        best = best_fundamental(s)
        assert best.observed == (0, 4, 7)


class TestRenversements:
    def test_fondamentale(self) -> None:
        state = inversion_state(0, Quality.MAJ, 0)
        assert state.figure == ""
        assert state.position == 0
        assert state.is_root_position
        assert state.label == "fondamentale"

    def test_sixte(self) -> None:
        state = inversion_state(0, Quality.MAJ, 4)  # C/E
        assert state.figure == "6"
        assert state.position == 1
        assert state.bass_member == "tierce"

    def test_six_quarte(self) -> None:
        state = inversion_state(0, Quality.MAJ, 7)  # C/G
        assert state.figure == "6/4"
        assert state.position == 2

    def test_septieme_figures(self) -> None:
        assert figure_for(0, Quality.DOM7, 0) == "7"
        assert figure_for(0, Quality.DOM7, 4) == "6/5"
        assert figure_for(0, Quality.DOM7, 7) == "4/3"
        assert figure_for(0, Quality.DOM7, 10) == "4/2"

    def test_basse_independante(self) -> None:
        state = inversion_state(0, Quality.MAJ, 1)  # C maj / C#
        assert state.independent_bass
        assert state.figure == ""
        assert state.position == -1
        assert state.label.startswith("basse etrangere")

    def test_extension_ne_change_pas_figure(self) -> None:
        # la 9e (D) comme basse d'un Cmaj7 : extension, pas renversement
        state = inversion_state(0, Quality.MAJ7, 2)
        assert state.independent_bass


class TestIncomplets:
    def test_complet(self) -> None:
        s = Sonority.from_keys([60, 64, 67])
        constat = analyze_completeness(s, 0, Quality.MAJ)
        assert constat.is_complete
        assert constat.missing_core == ()

    def test_coquille(self) -> None:
        s = Sonority.from_keys([60, 64, 70])
        constat = analyze_completeness(s, 0, Quality.DOM7)
        assert constat.is_shell
        assert constat.missing_core == (7,)
        assert "quinte juste" in constat.missing_names

    def test_sans_fondamentale_constat(self) -> None:
        s = Sonority.from_keys([64, 67, 70])  # E G Bb
        constat = analyze_completeness(s, 0, Quality.DOM7)
        assert constat.is_rootless
        assert not constat.root_present
        assert 0 in constat.missing_core

    def test_shell_voicing_predicat(self) -> None:
        s = Sonority.from_keys([60, 64, 70])
        assert shell_voicing(s, 0, Quality.DOM7)
        assert not shell_voicing(Sonority.from_keys([60, 64, 67, 70]), 0, Quality.DOM7)

    def test_rootless_predicat(self) -> None:
        assert rootless(Sonority.from_keys([64, 70]), 0)
        assert not rootless(Sonority.from_keys([60, 64, 70]), 0)

    def test_quinte_seule_kind(self) -> None:
        s = Sonority.from_keys([60, 67, 73])  # C G C
        constat = analyze_completeness(s, 0, Quality.MAJ)
        assert constat.missing_core == (4,)
        assert constat.is_power  # fondamentale + quinte, tierce absente
