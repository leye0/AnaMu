"""Tests — suspensions 6-5 / 4-3 de l'accord d'attente (I6/4 -> V).

Lecture double suspension sur la dominante : sur I6/4 (prolongation de V),
la sixte (tierce de l'accord d'attente, ici Do majeur : Mi) et la quarte
(fondamentale, Do) au-dessus de la basse 5 (Sol) sont des notes etrangeres a
V, preparees comme tons de l'accord d'attente ; elles doivent descendre par
pas vers la quinte (Re, degre 2) ou la tierce (Si, sensible) de V. Toute autre
conduite est une violation dure nommee « suspension ... non resolue ».

Cas de reference (Do majeur) :
- suspension alto Mi64 -> Si59 (saut, pas une descente par pas) : violation 6-5 ;
- suspension soprano Do72 -> Re74 (montee) : violation 4-3 ;
- double suspension Do72 -> Si71 et Mi64 -> Re62, tenue du tenor Sol55 :
  aucune violation de suspension.
"""

from __future__ import annotations

import pytest

from anamu.harmony.chords import parse_roman
from anamu.harmony.pitch import Key
from anamu.harmony.voices import Voicing, check_voice_leading, realize_pair, voicings_for

KEY_C = Key.parse("C")
I64_C = parse_roman("I6/4", KEY_C)
V_C = parse_roman("V", KEY_C)
I_C = parse_roman("I", KEY_C)

# I6/4 en Do majeur : soprano Do72 (quarte au-dessus de la basse Sol48),
# alto Mi64 (sixte), tenor Sol55 (basse doublee, exclue du controle).
A_DOUBLE = Voicing(soprano=72, alto=64, tenor=55, bass=48)


def test_suspension_4_3_non_resolue_violation_dure():
    """La quarte (Do72) qui monte vers Re74 au lieu de descendre vers Si71."""
    b = Voicing(soprano=74, alto=62, tenor=59, bass=48)
    check = check_voice_leading(A_DOUBLE, b, KEY_C, I64_C, V_C)
    assert not check.ok
    assert any("suspension 4-3 non résolue" in v and "soprano" in v for v in check.violations)


def test_suspension_6_5_non_resolue_violation_dure():
    """La sixte (Mi64) qui saute vers Si59 au lieu de descendre par pas vers Re62."""
    b = Voicing(soprano=71, alto=59, tenor=50, bass=48)
    check = check_voice_leading(A_DOUBLE, b, KEY_C, I64_C, V_C)
    assert not check.ok
    assert any("suspension 6-5 non résolue" in v and "alto" in v for v in check.violations)


def test_suspension_06_5_saut_octave_non_resolue():
    """Descente vers la bonne classe de hauteur mais par saut d'octave : refusée."""
    b = Voicing(soprano=71, alto=50, tenor=55, bass=48)
    check = check_voice_leading(A_DOUBLE, b, KEY_C, I64_C, V_C)
    assert any("suspension 6-5 non résolue" in v and "alto" in v for v in check.violations)


def test_double_suspension_preparee_et_resolue_acceptee():
    """4-3 (Do72->Si71) et 6-5 (Mi64->Re62), tenor/basse tenus : aucune violation."""
    b = Voicing(soprano=71, alto=62, tenor=55, bass=48)
    check = check_voice_leading(A_DOUBLE, b, KEY_C, I64_C, V_C)
    assert check.violations == ()
    assert check.ok


def test_suspension_soprano_6_5_resolue_par_pas():
    """Suspension au soprano : Mi76 (sixte) -> Re74 (quinte), pas descendant."""
    a = Voicing(soprano=76, alto=67, tenor=60, bass=48)
    b = Voicing(soprano=74, alto=67, tenor=59, bass=48)
    check = check_voice_leading(a, b, KEY_C, I64_C, V_C)
    assert not any("suspension" in v for v in check.violations)
    assert check.ok


def test_controle_limite_a_i64_vers_dominante():
    """Le meme mouvement hors I6/4 -> dominante n'est pas soumis au controle."""
    # I (pas I6/4) -> V : Do72 -> Re74 est une conduite libre, pas une suspension.
    check = check_voice_leading(A_DOUBLE, Voicing(soprano=74, alto=62, tenor=59, bass=48), KEY_C, I_C, V_C)
    assert not any("suspension" in v for v in check.violations)


def test_realize_pair_strict_ne_retient_que_des_resolutions():
    """realize_pair strict sur I6/4 -> V ne garde que des suspensions resolues."""
    pairs = realize_pair(KEY_C, I64_C, V_C, limit=32)
    assert pairs
    for pair in pairs:
        assert pair.check.ok
        assert not any("suspension" in v for v in pair.check.violations)
        assert pair.first in voicings_for(I64_C, KEY_C, soprano=pair.first.soprano, limit=256)


def test_realize_pair_mineur_suspensions_resolues():
    """En mineur (i6/4 -> V), la quarte descend vers la sensible elevee."""
    key = Key(tonic=Key.parse("A").tonic, mode="minor")
    i64 = parse_roman("I6/4", key)
    v = parse_roman("V", key)
    pairs = realize_pair(key, i64, v, limit=32)
    assert pairs
    for pair in pairs:
        assert pair.check.ok
        assert not any("suspension" in v_ for v_ in pair.check.violations)


@pytest.mark.parametrize(
    "tonic,mode",
    [("C", "major"), ("G", "major"), ("A", "minor"), ("D", "minor")],
)
def test_suspension_resolue_dans_plusieurs_tonalites(tonic, mode):
    """Chaque tonalite garde au moins une paire I6/4 -> V entierement resolue."""
    key = Key(tonic=Key.parse(tonic).tonic, mode=mode)  # type: ignore[arg-type]
    pairs = realize_pair(key, parse_roman("I6/4", key), parse_roman("V", key), limit=16)
    assert pairs
    assert all(pair.check.ok for pair in pairs)
