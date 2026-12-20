"""Tests des modeles de sonorite (chantier 01 — H01)."""

from __future__ import annotations

import pytest

from anamu.sonority.models import Attack, Sonority


class TestAttack:
    def test_valide(self) -> None:
        attack = Attack(key=60, onset=10, duration=20)
        assert attack.offset == 30
        assert attack.layer == ""

    def test_couches(self) -> None:
        attack = Attack(key=60, onset=0, duration=1, layer="basse")
        assert attack.layer == "basse"

    @pytest.mark.parametrize("key", [-1, 128])
    def test_hors_bornes(self, key: int) -> None:
        with pytest.raises(ValueError):
            Attack(key=key, onset=0, duration=1)

    def test_onset_negatif(self) -> None:
        with pytest.raises(ValueError):
            Attack(key=60, onset=-1, duration=1)

    def test_duree_nulle(self) -> None:
        with pytest.raises(ValueError):
            Attack(key=60, onset=0, duration=0)


class TestSonority:
    def test_basse_et_classes(self) -> None:
        s = Sonority.from_keys([67, 60, 64, 72])
        assert s.bass == 60
        assert s.bass_pc == 0
        assert s.pitch_classes == (0, 4, 7)
        assert s.size == 4
        assert s.distinct_count == 3

    def test_doublures(self) -> None:
        s = Sonority.from_keys([60, 64, 67, 72])  # C E G C
        assert s.doublings == (0,)
        assert s.registered_keys == (60, 64, 67, 72)

    def test_etalement_et_intervalles(self) -> None:
        s = Sonority.from_keys([60, 64, 67])
        assert s.span_semitones == 7
        assert s.adjacent_gaps == (4, 3)

    def test_vide_interdit(self) -> None:
        with pytest.raises(ValueError):
            Sonority(keys=())

    def test_from_attacks(self) -> None:
        attacks = (
            Attack(key=60, onset=0, duration=10),
            Attack(key=64, onset=5, duration=10),
            Attack(key=67, onset=8, duration=10),
        )
        s = Sonority.from_attacks(attacks)
        assert s.keys == (60, 64, 67)
        assert s.onset == 0
        assert s.span == 18

    def test_from_attacks_vide(self) -> None:
        with pytest.raises(ValueError):
            Sonority.from_attacks(())

    def test_to_dict(self) -> None:
        s = Sonority.from_keys([60, 64, 67])
        data = s.to_dict()
        assert data["keys"] == [60, 64, 67]
        assert data["bass"] == 60
        assert data["pitch_classes"] == [0, 4, 7]

    def test_with_keys_conserve_horloge(self) -> None:
        s = Sonority.from_keys([60, 64], onset=12, span=34)
        other = s.with_keys([62, 65])
        assert other.onset == 12
        assert other.span == 34
        assert other.keys == (62, 65)
