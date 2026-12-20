"""Tests du pont vers le vocabulaire harmonique (chantier 01)."""

from __future__ import annotations

from anamu.harmony.pitch import Key
from anamu.sonority import Quality, Sonority, lire
from anamu.sonority.bridge import HarmonyBridge, bridge, to_harmony_chord, to_roman

C = Key.parse("C")
AM = Key.parse("Am")


class TestBridge:
    def test_triade_complete(self) -> None:
        s = Sonority.from_keys([60, 64, 67])
        lecture = lire(s)
        chord = to_harmony_chord(lecture)
        assert chord.root == 0
        assert chord.quality.value == "maj"
        assert chord.bass_pc == 0

    def test_septieme(self) -> None:
        s = Sonority.from_keys([60, 64, 67, 70])
        lecture = lire(s)
        chord = to_harmony_chord(lecture)
        assert chord.quality.value == "dom7"

    def test_renversement(self) -> None:
        s = Sonority.from_keys([64, 67, 72])
        lecture = lire(s)
        chord = to_harmony_chord(lecture)
        assert chord.bass_pc == 4
        assert chord.inversion == 1

    def test_roman_c(self) -> None:
        s = Sonority.from_keys([60, 64, 67])
        lecture = lire(s)
        roman = to_roman(lecture, C)
        assert roman.label() == "I"

    def test_roman_am(self) -> None:
        s = Sonority.from_keys([57, 60, 64])
        lecture = lire(s)
        roman = to_roman(lecture, AM)
        assert roman.label() == "i"

    def test_bridge_pertes_coquille(self) -> None:
        s = Sonority.from_keys([60, 64, 70])
        lecture = lire(s)
        result = bridge(lecture, C)
        assert isinstance(result, HarmonyBridge)
        assert any("incomplet" in loss for loss in result.losses)

    def test_bridge_pertes_sans_fondamentale(self) -> None:
        s = Sonority.from_keys([64, 70])
        lecture = lire(s, root=0, quality=Quality.DOM7)
        result = bridge(lecture, C)
        assert any("sans fondamentale" in loss for loss in result.losses)

    def test_bridge_pertes_basse_independante(self) -> None:
        s = Sonority.from_keys([59, 60, 64, 67])
        lecture = lire(s, root=0, quality=Quality.MAJ)
        result = bridge(lecture, C)
        assert any("basse independante" in loss for loss in result.losses)

    def test_bridge_aucune_perte_complete(self) -> None:
        s = Sonority.from_keys([60, 64, 67, 70])
        lecture = lire(s)
        result = bridge(lecture, C)
        assert result.losses == ()

    def test_to_dict(self) -> None:
        s = Sonority.from_keys([60, 64, 67])
        lecture = lire(s)
        result = bridge(lecture, C)
        data = result.to_dict()
        assert data["roman"] == "I"
        assert isinstance(data["losses"], list)
