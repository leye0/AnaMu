"""Tests de la collection symétrique et des lectures (chantier 10, L1)."""

from __future__ import annotations

import pytest

from anamu.diminished.core import (
    DIM7_INTERVALS,
    DiminishedCollection,
    DiminishedReading,
    all_collections,
    collection_of,
    common_tones,
    is_diminished7,
    readings,
)


class TestCollection:
    def test_intervalles(self) -> None:
        assert DIM7_INTERVALS == (0, 3, 6, 9)

    def test_from_root(self) -> None:
        collection = DiminishedCollection.from_root(1)
        assert collection.pcs == frozenset({1, 4, 7, 10})
        assert collection.roots == (1, 4, 7, 10)
        assert collection.contains(10)
        assert not collection.contains(0)

    def test_rotation_invariante(self) -> None:
        collection = DiminishedCollection.from_root(0)
        assert collection.rotate(1).pcs == collection.pcs
        assert collection.rotate(2).pcs == collection.pcs

    def test_transposition(self) -> None:
        assert DiminishedCollection.from_root(4).transposition() == 1

    def test_collection_invalide(self) -> None:
        with pytest.raises(ValueError):
            DiminishedCollection(frozenset({0, 3, 6, 10}))
        with pytest.raises(ValueError):
            DiminishedCollection(frozenset({0, 4, 8}))

    def test_to_dict(self) -> None:
        data = DiminishedCollection.from_root(1).to_dict()
        assert data["pcs"] == [1, 4, 7, 10]
        assert data["transposition"] == 1


class TestLectures:
    def test_quatre_lectures(self) -> None:
        found = readings({1, 4, 7, 10})
        assert len(found) == 4
        assert {r.root_pc for r in found} == {1, 4, 7, 10}

    def test_notes_depuis_la_fondamentale(self) -> None:
        reading = readings({1, 4, 7, 10})[0]
        assert reading.notes == (1, 4, 7, 10)
        other = DiminishedReading(10, DiminishedCollection.from_root(10))
        assert other.notes == (10, 1, 4, 7)

    def test_non_diminuee_vide(self) -> None:
        assert readings({0, 4, 7}) == ()
        assert readings({0, 3, 6, 10}) == ()

    def test_fondamentale_hors_collection(self) -> None:
        with pytest.raises(ValueError):
            DiminishedReading(0, DiminishedCollection.from_root(1))

    def test_is_diminished7(self) -> None:
        assert is_diminished7({1, 4, 7, 10})
        assert not is_diminished7({1, 4, 7})
        assert not is_diminished7({1, 4, 7, 10, 2})

    def test_trois_collections(self) -> None:
        all_c = all_collections()
        assert len(all_c) == 3
        assert len({c.transposition() for c in all_c}) == 3
        assert collection_of(1) in all_c

    def test_tons_communs(self) -> None:
        assert common_tones({1, 4, 7, 10}, {0, 4, 7}) == frozenset({4, 7})
        assert common_tones({1, 4, 7, 10}, {2, 5, 9}) == frozenset()


class TestEquivalenceSonority:
    """Concordance avec `sonority.fundamental.symmetric_readings` (une seule connaissance)."""

    def test_lectures_concordantes(self) -> None:
        from anamu.sonority.fundamental import symmetric_readings
        from anamu.sonority.qualities import Quality as SonorityQuality

        for observed in ({1, 4, 7, 10}, {0, 3, 6, 9}, {2, 5, 8, 11}):
            vertical = {
                f.root
                for f in symmetric_readings(observed)
                if f.quality is SonorityQuality.DIM7
            }
            mine = {r.root_pc for r in readings(observed)}
            assert vertical == mine
            assert mine == set(observed)

    def test_demi_diminuee_refusee(self) -> None:
        from anamu.sonority.fundamental import symmetric_readings

        # demi-diminuee non symetrique : `readings` refuse (limite explicite —
        # septieme diminuee complete uniquement) alors que `sonority` y voit
        # une demi-diminuee + un renversement 6 mineur de meme collection.
        half_dim = {0, 3, 6, 10}
        assert readings(half_dim) == ()
        assert len(symmetric_readings(half_dim)) >= 1
