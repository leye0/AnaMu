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


# --------------------------------------------------------------------------- #
# Quintes / octaves directes (arrivees similaires sur consonnance parfaite)
# Rigueur declaree pour le couple soprano/basse ; avertissement de convention
# distinct des violations dures de paralleles.
# --------------------------------------------------------------------------- #


def _direct_warnings(check):
    return [w for w in check.warnings if "directe" in w]


def test_octave_directe_soprano_basse_similaire_avertissement():
    """Soprano La69->Do72 et basse Do48->Do60 ( memes sens, classe 9 -> 0)."""
    a = Voicing(soprano=69, alto=64, tenor=60, bass=48)
    b = Voicing(soprano=72, alto=67, tenor=64, bass=60)
    check = check_voice_leading(a, b, KEY_C, I_C, I_C)
    assert check.violations == ()
    assert check.ok
    direct = _direct_warnings(check)
    assert len(direct) == 1
    assert "octave directe" in direct[0]
    assert "soprano/bass" in direct[0]


def test_quinte_directe_soprano_basse_similaire_avertissement():
    """Soprano Do72->La69 et basse Sol55->Re50 (memes sens, classe 5 -> 7)."""
    a = Voicing(soprano=72, alto=64, tenor=60, bass=55)
    b = Voicing(soprano=69, alto=64, tenor=60, bass=50)
    check = check_voice_leading(a, b, KEY_C, I_C, I_C)
    assert check.violations == ()
    direct = _direct_warnings(check)
    assert len(direct) == 1
    assert "quinte directe" in direct[0]
    assert "soprano/bass" in direct[0]


def test_arrivee_similaire_sur_tierce_ou_sixte_non_signalee():
    """Mouvement similaire du couple extreme, arrivee imparfaite : rien."""
    a = Voicing(soprano=69, alto=64, tenor=60, bass=48)  # classe soprano/basse 9
    tierce = Voicing(soprano=72, alto=64, tenor=60, bass=57)  # classe 3
    sixte = Voicing(soprano=72, alto=64, tenor=60, bass=52)  # classe 8
    for b in (tierce, sixte):
        check = check_voice_leading(a, b, KEY_C, I_C, I_C)
        assert _direct_warnings(check) == []


def test_arrivee_contraire_ou_oblique_sur_parfaite_non_signalee():
    """Mouvement contraire ou oblique vers une octave : pas de directe."""
    a = Voicing(soprano=69, alto=64, tenor=60, bass=48)  # classe 9
    contraire = Voicing(soprano=72, alto=64, tenor=60, bass=36)  # classe 0, sens inverses
    oblique_soprano = Voicing(soprano=72, alto=64, tenor=60, bass=48)  # basse tenue
    check = check_voice_leading(a, contraire, KEY_C, I_C, I_C)
    assert _direct_warnings(check) == []
    check = check_voice_leading(a, oblique_soprano, KEY_C, I_C, I_C)
    assert _direct_warnings(check) == []
    # oblique dans l'autre sens : soprano tenue, basse seule en mouvement
    c = Voicing(soprano=72, alto=64, tenor=60, bass=50)  # classe 10
    d = Voicing(soprano=72, alto=64, tenor=60, bass=48)  # classe 0
    check = check_voice_leading(c, d, KEY_C, I_C, I_C)
    assert _direct_warnings(check) == []


def test_paralleles_restent_violations_dures_sans_directe():
    """Octaves/quintes paralleles : violation dure, jamais redeclaree directe."""
    a_oct = Voicing(soprano=72, alto=64, tenor=60, bass=48)  # classe 0
    b_oct = Voicing(soprano=74, alto=64, tenor=60, bass=50)  # classe 0
    check = check_voice_leading(a_oct, b_oct, KEY_C, I_C, I_C)
    assert not check.ok
    assert any("parallèles soprano/bass" in v for v in check.violations)
    assert _direct_warnings(check) == []

    a_fifth = Voicing(soprano=67, alto=64, tenor=60, bass=48)  # classe 7
    b_fifth = Voicing(soprano=69, alto=64, tenor=60, bass=50)  # classe 7
    check = check_voice_leading(a_fifth, b_fifth, KEY_C, I_C, I_C)
    assert not check.ok
    assert any("quinte parallèles soprano/bass" in v for v in check.violations)
    assert _direct_warnings(check) == []


def test_quinte_diminuee_vers_parfaite_tolerée_non_signalee():
    """Classe 6 -> 7 par mouvement similaire : toleree, usage declare."""
    a = Voicing(soprano=66, alto=64, tenor=60, bass=48)  # classe 6
    b = Voicing(soprano=69, alto=64, tenor=60, bass=50)  # classe 7
    check = check_voice_leading(a, b, KEY_C, I_C, I_C)
    assert check.violations == ()
    assert _direct_warnings(check) == []


def test_directe_non_signalee_entre_voix_interieures():
    """Rigueur declaree aux voix extremes : alto/tenor similaires sans signal."""
    a = Voicing(soprano=76, alto=64, tenor=55, bass=48)
    b = Voicing(soprano=76, alto=72, tenor=60, bass=48)  # alto/tenor : classe 9 -> 0
    check = check_voice_leading(a, b, KEY_C, I_C, I_C)
    assert _direct_warnings(check) == []
