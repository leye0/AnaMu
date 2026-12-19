"""Tests de geometrie de voicing (chantier 01 — H01)."""

from __future__ import annotations

from anamu.sonority import Sonority
from anamu.sonority.voicing import (
    VoicingGeometry,
    register_distribution,
    register_name,
    spread_ratio,
    voicing_geometry,
)


class TestGeometrie:
    def test_triade_serre(self) -> None:
        s = Sonority.from_keys([60, 64, 67])
        geo = voicing_geometry(s)
        assert geo.close
        assert not geo.spread
        assert geo.span == 7
        assert geo.adjacent_gaps == (4, 3)
        assert geo.max_gap == 4

    def test_voicing_etale(self) -> None:
        # do1 - do2 - mi2 - sol2 : etalement de 2 octaves
        s = Sonority.from_keys([36, 48, 52, 55])
        geo = voicing_geometry(s)
        assert geo.spread
        assert not geo.close
        assert geo.span == 19

    def test_sonorite_unique(self) -> None:
        s = Sonority.from_keys([60])
        geo = voicing_geometry(s)
        assert geo.is_empty
        assert geo.close
        assert geo.adjacent_gaps == ()

    def test_doublures(self) -> None:
        s = Sonority.from_keys([60, 64, 67, 72])  # do mi sol do
        geo = voicing_geometry(s)
        assert geo.doublings == (0,)
        assert geo.distinct_count == 3

    def test_multiplicite(self) -> None:
        s = Sonority.from_keys([60, 64, 67, 72, 76])  # do mi sol do mi
        geo = voicing_geometry(s)
        assert dict(geo.pc_multiplicity) == {0: 2, 4: 2, 7: 1}

    def test_registres(self) -> None:
        s = Sonority.from_keys([48, 60, 72])
        geo = voicing_geometry(s)
        assert len(geo.registers) == 3
        assert geo.registers[0] == "petite"  # 48 = C3, cohérent avec test_distribution

    def test_croisement_doublure_dispersee(self) -> None:
        # meme classe a deux octaves de distance > 12
        s = Sonority.from_keys([48, 64, 67, 84])  # do3, mi4, sol4, do6
        geo = voicing_geometry(s)
        assert geo.has_voice_crossing

    def test_sans_croisement(self) -> None:
        s = Sonority.from_keys([60, 64, 67])
        geo = voicing_geometry(s)
        assert not geo.has_voice_crossing

    def test_to_dict(self) -> None:
        s = Sonority.from_keys([60, 64, 67])
        data = voicing_geometry(s).to_dict()
        assert data["span"] == 7
        assert data["close"] is True
        assert isinstance(data["pc_multiplicity"], list)


class TestRegistres:
    def test_noms(self) -> None:
        assert register_name(36) == "grande"  # C2
        assert register_name(60) == "une fois lignee"  # C4 = do central
        assert register_name(72) == "deux fois lignee"  # C5

    def test_distribution(self) -> None:
        s = Sonority.from_keys([48, 60, 72])
        dist = register_distribution(s)
        assert dist["petite"] == 1  # 48 = C3
        assert dist["une fois lignee"] == 1  # 60 = C4
        assert dist["deux fois lignee"] == 1  # 72 = C5


class TestSpreadRatio:
    def test_egal(self) -> None:
        s = Sonority.from_keys([60, 64, 67])
        ratio = spread_ratio(s)
        assert ratio > 1.0

    def test_unique(self) -> None:
        assert spread_ratio(Sonority.from_keys([60])) == 0.0

    def test_espacement_uniforme(self) -> None:
        s = Sonority.from_keys([60, 64, 68])
        ratio = spread_ratio(s)
        assert abs(ratio - 2.0) < 0.01
