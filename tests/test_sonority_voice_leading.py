"""Tests de conduite des voix (chantier 01 — H01)."""

from __future__ import annotations

from anamu.sonority import Sonority
from anamu.sonority.voice_leading import sequence_voice_leading, voice_leading


class TestVoiceLeading:
    def test_tons_communs(self) -> None:
        # do mi sol -> do mi la (do et mi communs)
        vl = voice_leading([60, 64, 67], [60, 64, 69])
        assert vl.has_common_tones
        assert set(vl.common_tones) >= {60, 64}

    def test_sans_ton_commun(self) -> None:
        vl = voice_leading([60, 64, 67], [62, 65, 69])
        assert not vl.has_common_tones

    def test_mouvement_conjoint(self) -> None:
        # do mi sol -> ré fa la (tous mouvements de 2 demi-tons)
        vl = voice_leading([60, 64, 67], [62, 65, 69])
        assert vl.all_stepwise
        assert vl.leap_count == 0

    def test_mouvement_disjoint(self) -> None:
        # do -> sol (quinte)
        vl = voice_leading([60], [67])
        assert vl.leap_count == 1
        assert not vl.all_stepwise

    def test_moves_intervals(self) -> None:
        vl = voice_leading([60, 64, 67], [62, 65, 69])
        # appariement glouton : intervalles 2, 1, 2 — tous conjoints
        assert all(move.conjoint for move in vl.moves)
        assert set(m.interval for m in vl.moves) == {1, 2}

    def test_ton_commun_flag(self) -> None:
        vl = voice_leading([60, 64], [60, 67])
        common = [m for m in vl.moves if m.common_tone]
        assert len(common) >= 1

    def test_paralleles_octaves(self) -> None:
        # do+do -> ré+ré (octaves paralleles)
        vl = voice_leading([60, 72], [62, 74])
        assert vl.parallel_octaves

    def test_paralleles_quintes(self) -> None:
        # do+sol -> ré+la (quintes paralleles)
        vl = voice_leading([60, 67], [62, 69])
        assert vl.parallel_fifths

    def test_pas_paralleles(self) -> None:
        # do mi -> ré fa (mouvement parallele de tierces, pas de quinte/octave)
        vl = voice_leading([60, 64], [62, 65])
        assert not vl.parallel_fifths
        assert not vl.parallel_octaves

    def test_sonority_objets(self) -> None:
        vl = voice_leading(Sonority.from_keys([60, 64]), Sonority.from_keys([62, 65]))
        assert vl.size == 2

    def test_tailles_differentes(self) -> None:
        vl = voice_leading([60, 64, 67], [62, 65])
        assert vl.size == 2  # appariement glouton

    def test_vide(self) -> None:
        vl = voice_leading([], [60])
        assert vl.size == 0

    def test_to_dict(self) -> None:
        vl = voice_leading([60, 64], [62, 65])
        data = vl.to_dict()
        assert "moves" in data
        assert "common_tones" in data
        assert "parallel_fifths" in data


class TestSequenceVoiceLeading:
    def test_progression(self) -> None:
        progression = [
            [60, 64, 67],
            [62, 65, 69],
            [64, 67, 72],
        ]
        results = sequence_voice_leading(progression)
        assert len(results) == 2
        assert all(isinstance(vl, type(results[0])) for vl in results)

    def test_tons_communs_dans_progression(self) -> None:
        progression = [
            [60, 64, 67],
            [60, 64, 69],
        ]
        results = sequence_voice_leading(progression)
        assert results[0].has_common_tones

    def test_vide(self) -> None:
        assert sequence_voice_leading([]) == ()
        assert sequence_voice_leading([[60, 64]]) == ()
