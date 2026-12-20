"""Tests de repartition a quatre voix (chantier 01 — H01)."""

from __future__ import annotations

import json

import pytest

from anamu.harmony.voices import (
    ALTO_RANGE,
    BASS_RANGE,
    MAX_ADJACENT_SPAN,
    SOPRANO_RANGE,
    TENOR_RANGE,
)
from anamu.sonority import Quality, Sonority, lire
from anamu.sonority.four_voice import (
    ROLE_ORDER,
    STATE_EXCESS,
    STATE_FOUR,
    STATE_MISSING,
    FourVoiceLayout,
    four_voice_layout,
    member_for,
)


def _layout(keys: list[int], *, root: int | None = None, quality: Quality | None = None):
    sonority = Sonority.from_keys(keys)
    if root is None or quality is None:
        lecture = lire(sonority)
    else:
        lecture = lire(sonority, root=root, quality=quality)
    return lecture, four_voice_layout(sonority, lecture)


class TestQuatreTouches:
    def test_roles_deterministes(self) -> None:
        # do3 sol3 do4 mi4 : triade de do avec doublure de la fondamentale
        lecture, layout = _layout([48, 55, 60, 64])
        assert layout.state == STATE_FOUR
        assert layout.is_complete_four_voice
        assert tuple(v.role for v in layout.voices) == ROLE_ORDER
        assert tuple(v.key for v in layout.voices) == (48, 55, 60, 64)
        assert lecture.root == 0
        assert lecture.quality is Quality.MAJ

    def test_roles_independants_de_l_ordre_saisi(self) -> None:
        sonority = Sonority(keys=(64, 48, 55, 60))
        lecture = lire(sonority)
        layout = four_voice_layout(sonority, lecture)
        assert tuple(v.key for v in layout.voices) == (48, 55, 60, 64)
        assert tuple(v.role for v in layout.voices) == ROLE_ORDER

    def test_membres_portes(self) -> None:
        _, layout = _layout([48, 55, 60, 64])
        assert tuple(v.member for v in layout.voices) == (
            "fondamentale",
            "quinte",
            "fondamentale",
            "tierce",
        )
        assert tuple(v.interval for v in layout.voices) == (0, 7, 0, 4)

    def test_ecarts_adjacents(self) -> None:
        _, layout = _layout([48, 55, 60, 64])
        assert tuple(g.semitones for g in layout.gaps) == (7, 5, 4)
        assert tuple((g.lower_role, g.upper_role) for g in layout.gaps) == (
            ("basse", "tenor"),
            ("tenor", "alto"),
            ("alto", "soprano"),
        )
        assert not any(g.over_max_span for g in layout.gaps)

    def test_doublures_par_role(self) -> None:
        _, layout = _layout([48, 55, 60, 64])
        assert len(layout.doublings) == 1
        doubling = layout.doublings[0]
        assert doubling.member == "fondamentale"
        assert doubling.pitch_class == 0
        assert doubling.roles == ("basse", "alto")

    def test_sans_croisement(self) -> None:
        _, layout = _layout([48, 55, 60, 64])
        assert not layout.has_crossing
        assert layout.crossing_pairs == ()

    def test_renversement_membres(self) -> None:
        # mi3 do4 mi4 sol4 : do majeur en 6
        lecture, layout = _layout([52, 60, 64, 67])
        assert lecture.figure == "6"
        assert tuple(v.member for v in layout.voices) == (
            "tierce",
            "fondamentale",
            "tierce",
            "quinte",
        )
        assert layout.doublings[0].roles == ("basse", "alto")
        assert layout.doublings[0].member == "tierce"

    def test_septieme_et_extension(self) -> None:
        # do4 mi4 sib4 re5 -> dom7 (do mi sib) avec 9e (re) a la voix aigue
        lecture, layout = _layout([60, 64, 70, 74])
        assert lecture.quality is Quality.DOM7
        assert tuple(v.member for v in layout.voices) == (
            "fondamentale",
            "tierce",
            "septieme",
            "extension",
        )

    def test_note_etrangere_marquee(self) -> None:
        sonority = Sonority.from_keys([60, 64, 67, 61])
        lecture = lire(sonority, root=0, quality=Quality.MAJ)
        layout = four_voice_layout(sonority, lecture)
        by_key = {v.key: v for v in layout.voices}
        assert by_key[61].member == "etrangere"
        assert by_key[61].interval == 1
        assert 61 in lecture.foreign_notes

    def test_croisement_unisson(self) -> None:
        _, layout = _layout([60, 60, 64, 67])
        assert layout.has_crossing
        assert layout.crossing_pairs == (("basse", "tenor"),)


class TestTexturesHorsQuatreTouches:
    def test_trois_touches_voix_manquantes(self) -> None:
        # variante a trois sons du voicing do3 sol3 do4 mi4
        _, layout = _layout([48, 55, 64])
        assert layout.state == STATE_MISSING
        assert layout.size == 3
        assert tuple(v.role for v in layout.voices) == ("basse", "tenor", "alto")
        assert layout.missing_roles == ("soprano",)
        assert len(layout.voices) == 3  # aucune voix fabriquee
        assert tuple(v.member for v in layout.voices) == (
            "fondamentale",
            "quinte",
            "tierce",
        )
        assert tuple(g.semitones for g in layout.gaps) == (7, 9)
        assert layout.extra_keys == ()

    def test_cinq_touches_voix_excedentes(self) -> None:
        _, layout = _layout([48, 60, 64, 67, 72])
        assert layout.state == STATE_EXCESS
        assert layout.size == 5
        assert len(layout.voices) == 4
        assert layout.missing_roles == ()
        assert tuple(v.role for v in layout.voices) == ROLE_ORDER
        # aucune touche supprimee : l'excedant reste nomme
        assert tuple(k.key for k in layout.extra_keys) == (72,)
        assert layout.extra_keys[0].member == "fondamentale"
        assert tuple(layout.keys) == (48, 60, 64, 67, 72)

    def test_une_touche(self) -> None:
        _, layout = _layout([60])
        assert layout.state == STATE_MISSING
        assert layout.missing_roles == ROLE_ORDER[1:]
        assert len(layout.voices) == 1


class TestSansLecture:
    def test_membre_inconnu_explicite(self) -> None:
        sonority = Sonority.from_keys([48, 55, 60, 64])
        layout = four_voice_layout(sonority)
        assert all(v.member == "inconnu" for v in layout.voices)
        assert all(v.interval is None for v in layout.voices)

    def test_member_for_sans_lecture(self) -> None:
        assert member_for(60, None) == ("inconnu", None)

    def test_lecture_comme_source(self) -> None:
        sonority = Sonority.from_keys([48, 55, 60, 64])
        lecture = lire(sonority)
        layout = four_voice_layout(lecture)
        assert layout.voices[0].member == "fondamentale"

    def test_lecture_doublee_refusee(self) -> None:
        sonority = Sonority.from_keys([48, 55, 60, 64])
        lecture = lire(sonority)
        assert four_voice_layout(sonority, lecture).voices[0].member == "fondamentale"
        with pytest.raises(ValueError):
            four_voice_layout(lecture, lecture=lecture)


class TestMembres:
    def test_member_for(self) -> None:
        maj = lire(Sonority.from_keys([60, 64, 67]))
        assert member_for(60, maj) == ("fondamentale", 0)
        assert member_for(64, maj) == ("tierce", 4)
        assert member_for(67, maj) == ("quinte", 7)
        assert member_for(61, maj) == ("etrangere", 1)

    def test_member_for_septieme_extension(self) -> None:
        dom7 = lire(Sonority.from_keys([60, 64, 67, 70]))
        assert member_for(70, dom7) == ("septieme", 10)
        assert member_for(74, dom7) == ("extension", 2)


class TestBornesHarmonyVoices:
    def test_constantes_non_dupliquees(self) -> None:
        from anamu.sonority import four_voice as fv

        assert fv.ROLE_RANGES["basse"] == BASS_RANGE
        assert fv.ROLE_RANGES["tenor"] == TENOR_RANGE
        assert fv.ROLE_RANGES["alto"] == ALTO_RANGE
        assert fv.ROLE_RANGES["soprano"] == SOPRANO_RANGE
        _, layout = _layout([48, 55, 60, 64])
        assert layout.max_adjacent_span == MAX_ADJACENT_SPAN

    def test_plage_declaree_par_role(self) -> None:
        _, layout = _layout([48, 55, 70, 72])
        by_role = {v.role: v for v in layout.voices}
        assert by_role["basse"].in_declared_range  # 48 dans BASS_RANGE
        assert by_role["tenor"].in_declared_range  # 55 dans TENOR_RANGE
        assert not by_role["alto"].in_declared_range  # 70 > max ALTO_RANGE
        assert by_role["alto"].declared_range == ALTO_RANGE
        assert by_role["soprano"].in_declared_range

    def test_espacement_max(self) -> None:
        _, layout = _layout([48, 61, 64, 67])
        assert layout.gaps[0].semitones == 13
        assert layout.gaps[0].over_max_span
        assert not layout.gaps[1].over_max_span


class TestSerialisation:
    def test_to_dict(self) -> None:
        _, layout = _layout([48, 55, 60, 64])
        data = layout.to_dict()
        assert data["state"] == STATE_FOUR
        assert data["size"] == 4
        assert data["expected_voices"] == 4
        assert data["max_adjacent_span"] == MAX_ADJACENT_SPAN
        assert [v["role"] for v in data["voices"]] == list(ROLE_ORDER)
        assert [d["roles"] for d in data["doublings"]] == [["basse", "alto"]]
        assert json.loads(json.dumps(data)) == data

    def test_to_dict_texture_incomplete(self) -> None:
        _, layout = _layout([48, 55, 64])
        data = layout.to_dict()
        assert data["state"] == STATE_MISSING
        assert data["missing_roles"] == ["soprano"]
        assert json.loads(json.dumps(data)) == data

    def test_aucune_qualification_normative(self) -> None:
        _, layout = _layout([48, 55, 60, 64])
        data = layout.to_dict()
        banned = {"ok", "violations", "warnings", "score", "good", "bad", "quality"}
        assert not (banned & set(data))
        assert not (banned & set(data["voices"][0]))
        assert isinstance(layout, FourVoiceLayout)
