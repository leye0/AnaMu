"""Tests de la lecture unifiee et des arpeges (chantier 01 — H01)."""

from __future__ import annotations

import pytest

from anamu.sonority import (
    Attack,
    Quality,
    Sonority,
    group_arpeggio,
    lire,
    lire_arpege,
    lire_avec_alternatives,
)


class TestLecture:
    def test_lecture_complete(self) -> None:
        s = Sonority.from_keys([60, 64, 67, 70])  # C E G Bb
        lecture = lire(s)
        assert lecture.root == 0
        assert lecture.quality is Quality.DOM7
        assert lecture.figure == "7"
        assert not lecture.incomplete
        assert not lecture.rootless
        assert not lecture.foreign_bass
        assert lecture.foreign_notes == ()
        assert lecture.non_chord_tones == ()

    def test_lecture_coquille(self) -> None:
        s = Sonority.from_keys([60, 64, 70])  # C E Bb
        lecture = lire(s)
        assert lecture.root == 0
        assert lecture.quality is Quality.DOM7
        assert lecture.incomplete
        assert lecture.completeness.is_shell

    def test_lecture_sans_fondamentale(self) -> None:
        s = Sonority.from_keys([64, 70])  # E Bb
        lecture = lire(s, root=0, quality=Quality.DOM7)
        assert lecture.rootless
        assert lecture.completeness.is_rootless
        assert not lecture.completeness.root_present

    def test_renversement_unifie(self) -> None:
        s = Sonority.from_keys([64, 67, 72])  # E G C
        lecture = lire(s)
        assert lecture.root == 0
        assert lecture.bass_pc == 4
        assert lecture.figure == "6"

    def test_basse_independante(self) -> None:
        s = Sonority.from_keys([59, 60, 64, 67])  # B C E G
        lecture = lire(s, root=0, quality=Quality.MAJ)
        # B n'est pas membre de la triade majeure de do
        assert lecture.foreign_bass
        assert lecture.figure == ""
        assert lecture.inversion.independent_bass

    def test_notes_etrangeres_candidates(self) -> None:
        # C E G + F# (note etrangere candidate)
        s = Sonority.from_keys([60, 64, 67, 66])
        lecture = lire(s, root=0, quality=Quality.MAJ)
        assert 66 in lecture.non_chord_tones
        assert 66 in lecture.foreign_notes
        assert 60 not in lecture.non_chord_tones

    def test_extension_n_est_pas_note_etrangere(self) -> None:
        # C7 avec 9e (D) : extension admise, pas note etrangere
        s = Sonority.from_keys([60, 64, 67, 70, 62])
        lecture = lire(s, root=0, quality=Quality.DOM7)
        assert 62 not in lecture.non_chord_tones

    def test_alternatives(self) -> None:
        s = Sonority.from_keys([60, 63, 66, 69])
        lectures = lire_avec_alternatives(s, limit=8)
        assert len(lectures) >= 2
        assert lectures[0].fundamental.score >= lectures[1].fundamental.score

    def test_to_dict(self) -> None:
        s = Sonority.from_keys([60, 64, 67])
        data = lire(s).to_dict()
        assert data["fundamental"]["root"] == 0
        assert data["inversion"]["figure"] == ""
        assert data["completeness"]["kind"] == "complet"


class TestArpeges:
    def test_groupe_recouvrant(self) -> None:
        attacks = (
            Attack(key=60, onset=0, duration=10),
            Attack(key=64, onset=5, duration=10),
            Attack(key=67, onset=8, duration=10),
        )
        groups = group_arpeggio(attacks, max_gap=0)
        assert len(groups) == 1
        assert groups[0].sonority.keys == (60, 64, 67)

    def test_groupe_separe(self) -> None:
        attacks = (
            Attack(key=60, onset=0, duration=5),
            Attack(key=64, onset=20, duration=5),
        )
        groups = group_arpeggio(attacks, max_gap=0)
        assert len(groups) == 2
        assert groups[1].gap_before == 15

    def test_arpege_avec_ecart(self) -> None:
        attacks = (
            Attack(key=60, onset=0, duration=5),
            Attack(key=64, onset=8, duration=5),
            Attack(key=67, onset=16, duration=5),
        )
        groups = group_arpeggio(attacks, max_gap=4)
        assert len(groups) == 1
        assert groups[0].sonority.keys == (60, 64, 67)

    def test_ecart_negatif_interdit(self) -> None:
        with pytest.raises(ValueError):
            group_arpeggio((), max_gap=-1)

    def test_lire_arpege(self) -> None:
        attacks = (
            Attack(key=60, onset=0, duration=5),
            Attack(key=64, onset=6, duration=5),
            Attack(key=67, onset=12, duration=5),
        )
        lectures = lire_arpege(attacks, max_gap=3)
        assert len(lectures) == 1
        lecture = lectures[0][0]
        assert lecture.root == 0
        assert lecture.quality is Quality.MAJ
        assert lecture.fundamental.exact

    def test_arpege_incomplet(self) -> None:
        # arpège C - E - Bb (coquille C7 sans quinte)
        attacks = (
            Attack(key=60, onset=0, duration=5),
            Attack(key=64, onset=6, duration=5),
            Attack(key=70, onset=12, duration=5),
        )
        lectures = lire_arpege(attacks, max_gap=3, limit=2)
        lecture = lectures[0][0]
        assert lecture.root == 0
        assert lecture.quality is Quality.DOM7
        assert lecture.incomplete

    def test_groupe_vide(self) -> None:
        assert group_arpeggio(()) == ()
