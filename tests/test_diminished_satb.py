"""Tests de la réalisation SATB des résolutions (chantier 10, L7)."""

from __future__ import annotations

import pytest

from anamu.diminished.core import DiminishedCollection, DiminishedReading, readings
from anamu.diminished.satb import realize_resolution
from anamu.harmony.pitch import Key


def _reading(root_pc: int) -> DiminishedReading:
    return DiminishedReading(root_pc, DiminishedCollection.from_root(root_pc))


class TestRealizeResolution:
    def test_vii_vers_i_do(self) -> None:
        key = Key.parse("C")
        result = realize_resolution(_reading(11), key, target_quality="major")
        assert result.realized
        assert result.source_roman.label() == "vii°7"
        assert result.target_roman is not None
        assert result.target_roman.label() == "I"
        assert not result.losses

    def test_vii_vers_i_do_mineur(self) -> None:
        key = Key.parse("Am")
        result = realize_resolution(_reading(8), key, target_quality="minor")
        assert result.realized
        assert result.target_roman.label() == "i"

    def test_guides_accompagnent(self) -> None:
        key = Key.parse("C")
        result = realize_resolution(_reading(11), key)
        assert len(result.guides) == 4
        motions = {g.motion_semitones for g in result.guides}
        assert 1 in motions

    def test_paire_sans_violation_dure(self) -> None:
        key = Key.parse("C")
        result = realize_resolution(_reading(11), key, limit=4)
        assert all(pair.check.ok for pair in result.pairs)

    def test_lecture_chromatique(self) -> None:
        key = Key.parse("C")
        result = realize_resolution(_reading(1), key, target_quality="minor")
        # C#°7 -> ré mineur : degré altére exprimable dans do majeur
        assert result.realized
        assert result.target_roman is not None

    def test_to_dict(self) -> None:
        key = Key.parse("C")
        data = realize_resolution(_reading(11), key).to_dict()
        assert data["source"] == "vii°7"
        assert data["pair_count"] > 0
        assert data["losses"] == []

    def test_qualite_inconnue(self) -> None:
        key = Key.parse("C")
        with pytest.raises(ValueError):
            realize_resolution(_reading(11), key, target_quality="dorian")

    def test_toutes_lectures_do(self) -> None:
        """Les quatre lectures de la collection en do trouvent-elles une paire ?"""
        key = Key.parse("C")
        for reading in readings({1, 4, 7, 10}):
            result = realize_resolution(reading, key, target_quality="major")
            assert isinstance(result.realized, bool)
            if not result.losses:
                assert result.pairs