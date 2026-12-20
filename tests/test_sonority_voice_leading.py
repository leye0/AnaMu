"""Tests de conduite des voix (chantier 01 — H01)."""

from __future__ import annotations

import json

import pytest

from anamu.sonority import Sonority
from anamu.sonority.four_voice import ROLE_ORDER, four_voice_layout
from anamu.sonority.voice_leading import (
    ASSIGNMENT_GREEDY,
    ASSIGNMENT_IDENTITY,
    INTERVAL_FIFTH,
    INTERVAL_OCTAVE,
    role_voice_leading,
    sequence_role_voice_leading,
    sequence_voice_leading,
    voice_leading,
)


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


class TestRoleVoiceLeading:
    def test_appariement_par_identite_de_role(self) -> None:
        # do3 sol3 do4 mi4 -> re3 la3 re4 fa4
        rl = role_voice_leading([48, 55, 60, 64], [50, 57, 62, 65])
        assert tuple(m.role for m in rl.moves) == ROLE_ORDER
        assert tuple(m.from_key for m in rl.moves) == (48, 55, 60, 64)
        assert tuple(m.to_key for m in rl.moves) == (50, 57, 62, 65)

    def test_appariement_deterministe(self) -> None:
        a = role_voice_leading([48, 55, 60, 64], [50, 57, 62, 65])
        b = role_voice_leading([64, 48, 60, 55], [65, 50, 62, 57])
        assert a == b

    def test_mouvements_intervalle_conjoint_ton_commun(self) -> None:
        # do3 sol3 do4 mi4 -> do3 sol3 do4 sol4 (trois tons communs)
        rl = role_voice_leading([48, 55, 60, 64], [48, 55, 60, 67])
        by_role = {m.role: m for m in rl.moves}
        assert by_role["basse"].interval == 0
        assert by_role["basse"].conjoint
        assert by_role["basse"].common_tone
        assert by_role["soprano"].interval == 3
        assert not by_role["soprano"].conjoint
        assert not by_role["soprano"].common_tone
        assert rl.common_tone_roles == ("basse", "tenor", "alto")
        assert rl.has_common_tones
        assert rl.stepwise_count == 3
        assert rl.leap_count == 1

    def test_entrees_sonorite_ou_repartition_equivalentes(self) -> None:
        keys = [48, 55, 60, 64]
        from_layout = four_voice_layout(Sonority.from_keys(keys))
        expected = role_voice_leading(keys, [50, 57, 62, 65])
        assert role_voice_leading(Sonority.from_keys(keys), [50, 57, 62, 65]) == expected
        assert role_voice_leading(from_layout, [50, 57, 62, 65]) == expected

    def test_paralleles_quintes_entre_identites(self) -> None:
        # do3 sol3 si3 mi4 -> re3 la3 re4 fa4 : quintes paralleles basse-tenor
        rl = role_voice_leading([48, 55, 59, 64], [50, 57, 62, 65])
        assert rl.parallel_fifths
        assert not rl.parallel_octaves
        assert len(rl.parallels) == 1
        event = rl.parallels[0]
        assert event.interval_size == INTERVAL_FIFTH
        assert event.kind == "quinte"
        assert event.roles == ("basse", "tenor")
        assert event.assignment == ASSIGNMENT_IDENTITY
        assert rl.greedy_only_parallels == ()

    def test_paralleles_octaves_entre_identites(self) -> None:
        # do3 do4 mi4 sol4 -> re3 re4 fa4 la4
        rl = role_voice_leading([48, 60, 64, 67], [50, 62, 66, 69])
        assert rl.parallel_octaves
        events = [e for e in rl.parallels if e.interval_size == INTERVAL_OCTAVE]
        assert len(events) == 1
        assert events[0].roles == ("basse", "tenor")
        assert events[0].kind == "octave"

    def test_parallele_reel_confirme_sous_glouton(self) -> None:
        # meme parallele vu par les deux appariements
        rl = role_voice_leading([48, 55, 59, 64], [50, 57, 62, 65])
        assert rl.parallel_fifths
        assert rl.greedy_parallel_fifths
        assert rl.greedy_only_parallels == ()

    def test_parallele_seulement_glouton_distingue(self) -> None:
        # l'appariement glouton croise les voix et invente un parallele que
        # l'affectation par identites ne confirme pas
        rl = role_voice_leading([60, 67, 72, 79], [48, 62, 69, 77])
        assert not rl.parallel_fifths
        assert not rl.parallel_octaves
        assert rl.parallels == ()
        assert rl.greedy_parallel_fifths
        assert len(rl.greedy_only_parallels) == 1
        only = rl.greedy_only_parallels[0]
        assert only.assignment == ASSIGNMENT_GREEDY
        assert only.interval_size == INTERVAL_FIFTH
        assert only.roles == ("basse", "tenor")
        assert rl.greedy_only_parallel_fifths
        assert not rl.greedy_only_parallel_octaves

    def test_conflit_identite_declare_et_resolu(self) -> None:
        # doublure : deux touches pour le role basse
        rl = role_voice_leading(
            {"basse": [48, 50], "tenor": [55], "alto": [60], "soprano": [64]},
            {"basse": 52, "tenor": 55, "alto": 60, "soprano": 64},
        )
        assert len(rl.identity_conflicts) == 1
        conflict = rl.identity_conflicts[0]
        assert conflict.role == "basse"
        assert conflict.side == "from"
        assert conflict.keys == (48, 50)
        assert conflict.kept_key == 48
        basse = next(m for m in rl.moves if m.role == "basse")
        assert basse.from_key == 48
        assert basse.to_key == 52

    def test_conflit_identite_deterministe_quel_que_soit_l_ordre(self) -> None:
        left = role_voice_leading(
            {"basse": [48, 50], "tenor": [55], "alto": [60], "soprano": [64]},
            {"basse": 52, "tenor": 55, "alto": 60, "soprano": 64},
        )
        right = role_voice_leading(
            {"basse": [50, 48], "tenor": [55], "alto": [60], "soprano": [64]},
            {"basse": 52, "tenor": 55, "alto": 60, "soprano": 64},
        )
        assert left == right

    def test_conflit_identite_cote_arrivee(self) -> None:
        rl = role_voice_leading(
            {"basse": 48, "tenor": 55, "alto": 60, "soprano": 64},
            {"basse": [52, 54], "tenor": 55, "alto": 60, "soprano": 64},
        )
        conflict = rl.identity_conflicts[0]
        assert conflict.side == "to"
        assert conflict.keys == (52, 54)
        assert conflict.kept_key == 52

    def test_role_inconnu_explicite(self) -> None:
        with pytest.raises(ValueError, match="role inconnu"):
            role_voice_leading(
                {"basse": 48, "trombone": 55},
                {"basse": 48, "tenor": 55},
            )

    def test_voix_manquantes_declarees(self) -> None:
        rl = role_voice_leading([48, 55, 60, 64], [50, 57, 62])
        assert rl.missing_to_roles == ("soprano",)
        assert rl.missing_from_roles == ()
        assert tuple(m.role for m in rl.moves) == ("basse", "tenor", "alto")
        assert rl.size == 3

    def test_touches_excedentes_declarees(self) -> None:
        rl = role_voice_leading([48, 55, 60, 64, 67], [50, 57, 62, 65])
        assert rl.extra_from_keys == (67,)
        assert rl.extra_to_keys == ()
        assert rl.size == 4

    def test_to_dict(self) -> None:
        rl = role_voice_leading(
            {"basse": [48, 50], "tenor": [55], "alto": [60], "soprano": [64]},
            {"basse": 52, "tenor": 55, "alto": 60, "soprano": 64},
        )
        data = rl.to_dict()
        assert [m["role"] for m in data["moves"]] == list(ROLE_ORDER)
        assert "parallel_fifths" in data
        assert "greedy_only_parallels" in data
        assert "identity_conflicts" in data
        assert json.loads(json.dumps(data)) == data


class TestSequenceRoleVoiceLeading:
    def test_progression_paralleles_quintes_entre_identites(self) -> None:
        progression = [
            [48, 55, 59, 64],
            [50, 57, 62, 65],
            [52, 59, 64, 67],
        ]
        results = sequence_role_voice_leading(progression)
        assert len(results) == 2
        report = results[0].parallels
        assert len(report) == 1
        assert report[0].roles == ("basse", "tenor")
        assert report[0].interval_size == INTERVAL_FIFTH
        assert report[0].kind == "quinte"

    def test_vide(self) -> None:
        assert sequence_role_voice_leading([]) == ()
        assert sequence_role_voice_leading([[60, 64]]) == ()

    def test_to_dict(self) -> None:
        results = sequence_role_voice_leading([[48, 55, 59, 64], [50, 57, 62, 65]])
        data = [r.to_dict() for r in results]
        assert json.loads(json.dumps(data)) == data


class TestGloutonSansRolesInchange:
    """L'appariement glouton existant et ses resultats restent inchanges."""

    def test_resultats_epingles(self) -> None:
        vl = voice_leading([60, 64, 67], [62, 65, 69])
        assert vl.to_dict() == {
            "from_keys": [60, 64, 67],
            "to_keys": [62, 65, 69],
            "moves": [
                {
                    "from_key": 60,
                    "to_key": 62,
                    "interval": 2,
                    "conjoint": True,
                    "common_tone": False,
                },
                {
                    "from_key": 64,
                    "to_key": 65,
                    "interval": 1,
                    "conjoint": True,
                    "common_tone": False,
                },
                {
                    "from_key": 67,
                    "to_key": 69,
                    "interval": 2,
                    "conjoint": True,
                    "common_tone": False,
                },
            ],
            "common_tones": [],
            "stepwise_count": 3,
            "leap_count": 0,
            "parallel_fifths": True,
            "parallel_octaves": False,
        }

    def test_inchange_apres_appariement_par_roles(self) -> None:
        before = voice_leading([60, 67], [62, 69])
        role_voice_leading([60, 67, 72, 79], [48, 62, 69, 77])
        assert voice_leading([60, 67], [62, 69]) == before

    def test_tailles_differentes_toujours_glouton(self) -> None:
        vl = voice_leading([60, 64, 67], [62, 65])
        assert vl.size == 2
