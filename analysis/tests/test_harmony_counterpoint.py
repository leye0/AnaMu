"""Tests — imitation entre deux voix (`anamu.harmony.counterpoint`).

Deux lignes extraites d'une suite de voicings, durées égales par étape :
- détection : sujet C-E-G... et sa réponse réelle (transposition
  chromatique exacte) au délai/intervalle déclarés ; réponse tonale
  (transposition diatonique, écarts chromatiques non constants)
  distinguée dans le rapport ; paire sans figure commune -> rien ;
- construction : réponse réelle et réponse tonale insérées dans la
  suite, tous les joints concernés sans violation dure de
  `check_voice_leading` (revérifiés indépendamment ici) ;
- résultats déterministes et sérialisables (`to_dict`).
"""

from __future__ import annotations

import json

import pytest

from anamu.harmony.chords import parse_roman
from anamu.harmony.counterpoint import (
    AnswerKind,
    JointCheck,
    build_imitative_answer,
    detect_imitations,
    diatonic_transpose,
    extract_line,
)
from anamu.harmony.pitch import Key
from anamu.harmony.voices import Voicing, check_voice_leading

KEY_C = Key.parse("C")
# alto/tenor constants hors des lignes suivies (72/71/... soprano, basse)
ALTO, TENOR = 65, 57


def _suite(soprano: list[int], bass: list[int]) -> tuple[Voicing, ...]:
    assert len(soprano) == len(bass)
    return tuple(Voicing(soprano=s, alto=ALTO, tenor=TENOR, bass=b) for s, b in zip(soprano, bass))


# Sujet soprano Do5-Re5-Mi5 (72-74-76) aux etapes 0..2 ; basse : reponse
# Sol3-La3-Si3 (55-57-59) = transposition chromatique exacte de -17 demi-tons,
# entree a l'etape 3 (delai 3). Le reste ne prolonge pas la figure.
REAL_SOPRANO = [72, 74, 76, 67, 69, 71, 67]
REAL_BASS = [48, 43, 45, 55, 57, 59, 43]

# Sujet soprano Mi5-Fa5-Sol5 (76-77-79) ; reponse tonale a -4 pas de lettre
# (Mi->La descendant par quarte...) : La4-Si4-Do5 (69-71-72), ecarts -7/-6/-7.
TONAL_SOPRANO = [76, 77, 79, 72, 74, 71, 69]
TONAL_BASS = [48, 50, 52, 69, 71, 72, 50]

# Aucune figure commune de longueur 3, ni reelle ni tonale.
NONE_SOPRANO = [72, 76, 74, 79, 77]
NONE_BASS = [48, 55, 50, 57, 53]


def test_detection_reponse_reelle_exacte():
    detections = detect_imitations(_suite(REAL_SOPRANO, REAL_BASS), KEY_C, min_length=3)
    hit = [d for d in detections if d.leader_start == 0 and d.follower_start == 3]
    assert hit, detections
    d = hit[0]
    assert d.kind is AnswerKind.REAL
    assert d.transposition_semitones == -17
    assert d.transposition_diatonic_steps is None
    assert d.delay_steps == 3
    assert d.length == 3
    assert d.leader_pitches == (72, 74, 76)
    assert d.follower_pitches == (55, 57, 59)
    assert extract_line(_suite(REAL_SOPRANO, REAL_BASS), "soprano") == tuple(REAL_SOPRANO)


def test_detection_reponse_reelle_sans_tonalite():
    """Sans Key, la reponse reelle reste detectee (pas de lecture tonale)."""
    detections = detect_imitations(_suite(REAL_SOPRANO, REAL_BASS), None, min_length=3)
    exact = [d for d in detections if d.kind is AnswerKind.REAL and d.leader_start == 0 and d.follower_start == 3]
    assert exact and exact[0].transposition_semitones == -17


def test_reponse_tonale_dist_honore_distinction():
    """Reponse tonale : intervall chromatique non constant, degres constants."""
    detections = detect_imitations(_suite(TONAL_SOPRANO, TONAL_BASS), KEY_C, min_length=3)
    hit = [d for d in detections if d.leader_start == 0 and d.follower_start == 3]
    assert hit, detections
    d = hit[0]
    assert d.kind is AnswerKind.TONAL
    assert d.transposition_diatonic_steps == -4
    assert d.transposition_semitones == -7  # ecart de la premiere note seulement
    assert d.length == 3
    assert d.delay_steps == 3
    diffs = [f - l for f, l in zip(d.follower_pitches, d.leader_pitches)]
    assert len(set(diffs)) > 1  # pas une transposition chromatique exacte
    report = d.to_dict()
    assert report["kind"] == "TONAL"
    assert report["transposition_diatonic_steps"] == -4
    # diatonic_transpose reproduit la reponse tonale a partir du sujet
    assert tuple(diatonic_transpose(p, KEY_C, -4) for p in d.leader_pitches) == d.follower_pitches


def test_aucune_detection_sans_figure_commune():
    """Cas negatif : aucune figure commune, ni reelle ni tonale."""
    assert detect_imitations(_suite(NONE_SOPRANO, NONE_BASS), KEY_C, min_length=3) == ()
    assert detect_imitations(_suite(NONE_SOPRANO, NONE_BASS), None, min_length=3) == ()


def test_resultats_deterministes_et_serialisables():
    suite = _suite(REAL_SOPRANO, REAL_BASS)
    first = detect_imitations(suite, KEY_C, min_length=3)
    second = detect_imitations(suite, KEY_C, min_length=3)
    assert first == second
    dump1 = json.dumps([d.to_dict() for d in first], sort_keys=True)
    dump2 = json.dumps([d.to_dict() for d in second], sort_keys=True)
    assert dump1 == dump2
    assert json.loads(dump1)[0]["kind"] in ("REAL", "TONAL")


def _romans(n: int) -> tuple:
    return tuple(parse_roman("I", KEY_C) for _ in range(n))


def test_construction_reponse_reelle_sans_violation_dure():
    """Motif soprano Do5-Si4-Sol4 (72-71-67), reponse basse a -12, delai 3."""
    soprano = [72, 71, 67, 69, 67, 65, 67]
    bass = [48, 48, 48, 48, 48, 48, 48]
    voicings = _suite(soprano, bass)
    romans = _romans(len(voicings))
    answer = build_imitative_answer(
        voicings,
        romans,
        KEY_C,
        motif_start=0,
        motif_length=3,
        delay_steps=3,
        kind=AnswerKind.REAL,
        transposition_semitones=-12,
    )
    assert answer.kind is AnswerKind.REAL
    assert answer.delay_steps == 3
    assert answer.follower_start == 3
    assert answer.motif_pitches == (72, 71, 67)
    assert answer.answer_pitches == (60, 59, 55)
    assert answer.transposition_semitones == -12
    assert answer.ok
    # joints concernes : entree (2->3), internes (3->4, 4->5), sortie (5->6)
    assert [j.step for j in answer.joints] == [2, 3, 4, 5]
    for joint in answer.joints:
        assert isinstance(joint, JointCheck)
        assert joint.check.ok, joint.check.violations
        recheck = check_voice_leading(
            answer.voicings[joint.step],
            answer.voicings[joint.step + 1],
            KEY_C,
            romans[joint.step],
            romans[joint.step + 1],
        )
        assert recheck.violations == ()
    # les autres voix et les etapes hors reponse sont inchangees
    assert extract_line(answer.voicings, "bass")[:3] == (48, 48, 48)
    assert extract_line(answer.voicings, "soprano") == tuple(soprano)
    assert extract_line(answer.voicings, "alto") == (ALTO,) * len(soprano)
    # la detection retrouve la reponse construite
    det = detect_imitations(answer.voicings, KEY_C, min_length=3)
    assert any(
        d.kind is AnswerKind.REAL and d.leader_start == 0 and d.follower_start == 3 and d.transposition_semitones == -12
        for d in det
    )
    json.dumps(answer.to_dict(), sort_keys=True)


def test_construction_reponse_tonale_repli_octave():
    """Motif basse Mi3-Fa3-Sol3 (52-53-55), reponse tonale soprano a +5 pas.

    La forme nominale (60-62-64) croiserait l'alto (65) : le repli d'octave
    +12 (72-74-76) est retenu, sans violation dure sur les joints concernes.
    """
    soprano = [72, 72, 72, 72, 72, 72, 72]
    bass = [52, 53, 55, 48, 48, 48, 48]
    voicings = _suite(soprano, bass)
    romans = _romans(len(voicings))
    # alto/tenor au-dessus de la forme nominale : conflit de croisement
    voicings = tuple(
        Voicing(soprano=v.soprano, alto=65, tenor=60, bass=v.bass) for v in voicings
    )
    answer = build_imitative_answer(
        voicings,
        romans,
        KEY_C,
        motif_start=0,
        motif_length=3,
        delay_steps=3,
        leader_voice="bass",
        follower_voice="soprano",
        kind=AnswerKind.TONAL,
        transposition_diatonic_steps=5,
    )
    assert answer.kind is AnswerKind.TONAL
    assert answer.transposition_diatonic_steps == 5
    assert answer.answer_pitches == (72, 74, 76)  # nominale 60-62-64 + 12
    assert answer.ok
    for joint in answer.joints:
        recheck = check_voice_leading(
            answer.voicings[joint.step],
            answer.voicings[joint.step + 1],
            KEY_C,
            romans[joint.step],
            romans[joint.step + 1],
        )
        assert recheck.violations == ()
    report = answer.to_dict()
    assert report["kind"] == "TONAL"
    assert report["transposition_diatonic_steps"] == 5
    json.dumps(report, sort_keys=True)


def test_construction_impossible_quintes_paralleles():
    """Quintes/octaves paralleles entre les lignes : aucune variante ne passe."""
    soprano = [72, 79, 76, 72, 79, 76, 72]
    bass = [48, 48, 48, 48, 48, 48, 48]
    voicings = _suite(soprano, bass)
    with pytest.raises(ValueError, match="aucune réponse imitative"):
        build_imitative_answer(
            voicings,
            _romans(len(voicings)),
            KEY_C,
            motif_start=0,
            motif_length=3,
            delay_steps=3,
            kind=AnswerKind.REAL,
            transposition_semitones=-12,
        )
