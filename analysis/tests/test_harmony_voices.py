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

from anamu.harmony.chords import parse_roman, realize
from anamu.harmony.pitch import Key
from anamu.harmony.voices import (
    ALTO_RANGE,
    BASS_RANGE,
    LOCKABLE_VOICES,
    SOPRANO_RANGE,
    TENOR_RANGE,
    Voicing,
    check_voice_leading,
    diagnose_voicings,
    realize_pair,
    voicings_for,
)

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


# --------------------------------------------------------------------------- #
# Diagnostic des blocages : verrou / tessiture / alternatives closes
# --------------------------------------------------------------------------- #


def _assert_in_current_ranges(voicing) -> None:
    assert SOPRANO_RANGE[0] <= voicing.soprano <= SOPRANO_RANGE[1]
    assert ALTO_RANGE[0] <= voicing.alto <= ALTO_RANGE[1]
    assert TENOR_RANGE[0] <= voicing.tenor <= TENOR_RANGE[1]
    assert BASS_RANGE[0] <= voicing.bass <= BASS_RANGE[1]
    assert voicing.soprano >= voicing.alto >= voicing.tenor >= voicing.bass


def test_diagnostic_verrou_hors_tons_d_accord_nommes():
    """73 (Do#) sur V en Do majeur : aucun ton de V ; cause nommant le verrou."""
    roman_v = parse_roman("V", KEY_C)
    diag = diagnose_voicings(roman_v, KEY_C, soprano=73)
    assert diag.blocked
    assert diag.strict == ()
    assert voicings_for(roman_v, KEY_C, soprano=73) == ()  # contrat historique inchangé
    assert any(
        c.kind == "locked_pitch_not_in_chord"
        and c.voice == "soprano"
        and c.lock == 73
        and "verrou soprano=73" in c.detail
        and "V" in c.detail
        for c in diag.causes
    )
    # alternative : verrou relâché signalé comme tel, jamais présentée comme stricte
    released = [a for a in diag.alternatives if a.kind == "lock_released"]
    assert released and all(a.lock_released for a in released)
    for alt in diag.alternatives:
        _assert_in_current_ranges(alt.voicing)
        assert alt.voicing in voicings_for(
            alt.roman, KEY_C, soprano=alt.voicing.soprano, limit=256
        )
        assert set(realize(alt.roman, KEY_C).pcs) <= set(alt.voicing.pcs)


def test_diagnostic_tessiture_soprano_nommes():
    """48 est un ton de I mais hors tessiture soprano 60..79 : cause de registre."""
    roman_i = parse_roman("I", KEY_C)
    diag = diagnose_voicings(roman_i, KEY_C, soprano=48)
    assert diag.blocked
    assert any(
        c.kind == "range"
        and c.voice == "soprano"
        and "60..79" in c.detail
        for c in diag.causes
    )
    assert diag.alternatives
    assert all(a.lock_released for a in diag.alternatives)


def test_diagnostic_espacement_avec_alternative_meme_verrou():
    """79 (Sol) sur I : ton d'accord dans la tessiture, bloqué par l'espacement ;
    I6 au même verrou 79 est une alternative close légitime."""
    roman_i = parse_roman("I", KEY_C)
    assert voicings_for(roman_i, KEY_C, soprano=79) == ()
    diag = diagnose_voicings(roman_i, KEY_C, soprano=79)
    assert diag.blocked
    assert any(
        c.kind == "spacing" and c.voice == "soprano" and c.lock == 79
        for c in diag.causes
    )
    same = [a for a in diag.alternatives if a.kind == "same_lock"]
    assert same
    for alt in same:
        assert not alt.lock_released
        assert alt.voicing.soprano == 79  # même verrou respecté
        _assert_in_current_ranges(alt.voicing)
        assert alt.voicing in voicings_for(alt.roman, KEY_C, soprano=79, limit=256)


def test_diagnostic_sans_blocage_sans_cause_ni_alternative():
    """Demande réalisable : strict non vide, aucune cause ni alternative inventée."""
    diag = diagnose_voicings(parse_roman("I", KEY_C), KEY_C, soprano=60)
    assert not diag.blocked
    assert diag.strict
    assert diag.causes == ()
    assert diag.alternatives == ()


def test_diagnostic_couverture_ou_espacement_selon_chord_tone():
    """Chaque ton d'accord verrouillé bloqué reçoit une cause nommée
    (espacement ou couverture), jamais un silence."""
    roman_v7 = parse_roman("V7", KEY_C)
    tones = realize(roman_v7, KEY_C).pcs
    blocked = [
        p
        for p in range(SOPRANO_RANGE[0], SOPRANO_RANGE[1] + 1)
        if p % 12 in tones and not voicings_for(roman_v7, KEY_C, soprano=p, limit=1)
    ]
    assert blocked  # cas réels d'espacement/couverture en Do majeur
    for pitch in blocked:
        diag = diagnose_voicings(roman_v7, KEY_C, soprano=pitch)
        assert diag.blocked
        assert diag.causes
        assert all(c.lock == pitch for c in diag.causes)
        assert all(c.kind in {"spacing", "degree_coverage"} for c in diag.causes)


def test_voix_verrouillables_et_registres_actuels():
    assert LOCKABLE_VOICES == ("soprano", "alto", "tenor", "bass")


# --------------------------------------------------------------------------- #
# Notes étrangères libres : classification et résolutions contrôlées
# --------------------------------------------------------------------------- #
#
# Conventions : appoggiature = approche par saut ou par pas + résolution
# descendante par pas vers un ton d'accord (non-résolution = violation dure) ;
# broderie = pas hors du ton d'accord puis retour au même ton (non-retour =
# avertissement). Les hauteurs étrangères non classées (passage, sans
# contexte) ne sont jamais admises comme libres.


def _foreign_helpers():
    from anamu.harmony.voices import (
        ForeignToneKind,
        check_foreign_resolutions,
        classify_foreign_tone,
        classify_foreign_tones,
        foreign_voicings_for,
    )

    return (
        ForeignToneKind,
        check_foreign_resolutions,
        classify_foreign_tone,
        classify_foreign_tones,
        foreign_voicings_for,
    )


def test_classification_appoggiature_pas_descendant():
    """Fa65 sur I entre Do72 et Mi64 : appoggiature résolue vers Mi (ancre pc4)."""
    _, _, classify_one, classify_all, _ = _foreign_helpers()
    romans = tuple(parse_roman(x, KEY_C) for x in ("I", "I", "I"))
    tone = classify_one(KEY_C, (72, 65, 64), romans, 1)
    assert tone.kind.value == "appoggiatura"
    assert tone.resolved_to == 2
    assert tone.anchor == 4
    assert [t.kind.value for t in classify_all(KEY_C, (72, 65, 64), romans)] == [
        "chord_tone", "appoggiatura", "chord_tone",
    ]


def test_classification_broderie_retour_meme_ton():
    """Re74 sur I entre Do72 et Do72 : broderie, ancre Do (pc0)."""
    _, _, classify_one, _, _ = _foreign_helpers()
    romans = tuple(parse_roman(x, KEY_C) for x in ("I", "I", "I"))
    tone = classify_one(KEY_C, (72, 74, 72), romans, 1)
    assert tone.kind.value == "neighbor"
    assert tone.resolved_to == 2
    assert tone.anchor == 0


def test_classification_non_classee_sans_contexte_ou_en_passage():
    """Passage (72-74-76), tête (65-64) et queue (72-65) : non classées."""
    _, _, _, classify_all, _ = _foreign_helpers()
    iii = tuple(parse_roman(x, KEY_C) for x in ("I", "I", "I"))
    assert classify_all(KEY_C, (72, 74, 76), iii)[1].kind.value == "unclassified"
    ii = tuple(parse_roman(x, KEY_C) for x in ("I", "I"))
    assert classify_all(KEY_C, (65, 64), ii)[0].kind.value == "unclassified"
    assert classify_all(KEY_C, (72, 65), ii)[1].kind.value == "unclassified"
    # tons d'accord partout : aucun rôle libre inventé
    assert all(
        t.kind.value == "chord_tone"
        for t in classify_all(KEY_C, (72, 71, 72), tuple(
            parse_roman(x, KEY_C) for x in ("I", "V", "I")
        ))
    )


def test_foreign_voicings_couvre_l_accorde_sans_la_soprano_etrangere():
    """Fa65 sur I : alto/ténor/basse couvrent I ; soprano 72 (ton) -> ()."""
    _, _, _, _, foreign_voicings_for = _foreign_helpers()
    I = parse_roman("I", KEY_C)
    voicings = foreign_voicings_for(I, KEY_C, soprano=65, limit=16)
    assert voicings
    for v in voicings:
        assert v.soprano == 65
        assert {0, 4, 7} <= {v.alto % 12, v.tenor % 12, v.bass % 12}
    assert foreign_voicings_for(I, KEY_C, soprano=72) == ()


def test_resolution_appoggiature_non_resolue_violation_dure():
    """Montée au lieu de la descente par pas : violation dure nommée."""
    _, check_foreign, classify_one, _, _ = _foreign_helpers()
    I = parse_roman("I", KEY_C)
    romans = (I, I, I)
    tone = classify_one(KEY_C, (72, 65, 64), romans, 1)
    appoggiatura = Voicing(soprano=65, alto=64, tenor=55, bass=48)
    resolved = check_foreign(
        appoggiatura, Voicing(soprano=64, alto=55, tenor=48, bass=48),
        KEY_C, I, I, first_tone=tone, previous_pitch=72,
    )
    assert resolved.ok and resolved.violations == ()
    unresolved = check_foreign(
        appoggiatura, Voicing(soprano=67, alto=60, tenor=52, bass=48),
        KEY_C, I, I, first_tone=tone, previous_pitch=72,
    )
    assert not unresolved.ok
    assert "appoggiature non résolue par pas descendant" in unresolved.violations


def test_resolution_broderie_non_retour_avertissement_sans_violation():
    """Broderie qui ne revient pas au ton d'appui : avertissement, pas de dure."""
    _, check_foreign, classify_one, _, _ = _foreign_helpers()
    I = parse_roman("I", KEY_C)
    tone = classify_one(KEY_C, (72, 74, 72), (I, I, I), 1)
    neighbor = Voicing(soprano=74, alto=64, tenor=55, bass=48)
    returned = check_foreign(
        neighbor, Voicing(soprano=72, alto=64, tenor=55, bass=48),
        KEY_C, I, I, first_tone=tone, previous_pitch=72,
    )
    assert returned.ok and returned.violations == () and returned.warnings == ()
    not_returned = check_foreign(
        neighbor, Voicing(soprano=64, alto=55, tenor=48, bass=48),
        KEY_C, I, I, first_tone=tone, previous_pitch=72,
    )
    assert not_returned.ok
    assert not_returned.violations == ()
    assert any("broderie" in w for w in not_returned.warnings)


def test_check_voice_leading_historique_inchange_sans_notes_etrangeres():
    """check_voice_leading sur tons d'accord : comportement inchangé (V->I)."""
    a = Voicing(soprano=72, alto=64, tenor=55, bass=48)
    b = Voicing(soprano=71, alto=62, tenor=55, bass=55)
    check = check_voice_leading(a, b, KEY_C, I_C, V_C)
    assert check.ok


# --------------------------------------------------------------------------- #
# Dominantes altérées du jazz : résolutions déclarées b9 / sus4 / #9
# --------------------------------------------------------------------------- #
#
# Conventions (cf. `check_voice_leading`) : b9 descend d'un demi-ton vers 5
# (fondamentale de la dominante ; degré 5 de la tonalité pour V primaire),
# sus4 descend 4→3 par pas descendant vers la tierce majeure de la dominante,
# #9 suit son geste déclaré — descente d'un demi-ton vers la 9 naturelle —
# en avertissement seulement (couleur jazz souple). Le contrôle se déclenche
# vers la cible attendue (I, cible déclarée d'une secondaire) ou vers la
# même dominante revenue à sa tierce majeure.


def test_b9_resolue_par_descente_vers_5():
    """Ab68 (b9 de Sol7b9) -> Sol67 : pas descendant, aucune violation."""
    a = Voicing(soprano=71, alto=68, tenor=65, bass=55)
    b = Voicing(soprano=72, alto=67, tenor=64, bass=48)
    check = check_voice_leading(
        a, b, KEY_C, parse_roman("V7b9", KEY_C), parse_roman("I", KEY_C)
    )
    assert check.violations == ()
    assert check.ok


def test_b9_non_resolue_signalee():
    """Ab68 -> La69 (montée) : violation dure nommée b9."""
    a = Voicing(soprano=71, alto=68, tenor=65, bass=55)
    b = Voicing(soprano=72, alto=69, tenor=64, bass=48)
    check = check_voice_leading(
        a, b, KEY_C, parse_roman("V7b9", KEY_C), parse_roman("I", KEY_C)
    )
    assert not check.ok
    assert any("b9" in v and "non résolue" in v and "alto" in v for v in check.violations)


def test_sus4_resolue_4_3_vers_dominante_majeure():
    """Do72 (sus4 de Sol7sus4) -> Si71 sur V7 : 4→3 par pas descendant."""
    a = Voicing(soprano=72, alto=65, tenor=62, bass=55)
    b = Voicing(soprano=71, alto=65, tenor=62, bass=55)
    check = check_voice_leading(
        a, b, KEY_C, parse_roman("V7sus4", KEY_C), parse_roman("V7", KEY_C)
    )
    assert check.violations == ()
    assert check.ok


def test_sus4_tenue_sans_4_3_signalee():
    """Do72 tenu sans descente vers Si : violation dure nommée sus4."""
    a = Voicing(soprano=72, alto=65, tenor=62, bass=55)
    b = Voicing(soprano=72, alto=67, tenor=64, bass=48)
    check = check_voice_leading(
        a, b, KEY_C, parse_roman("V7sus4", KEY_C), parse_roman("I", KEY_C)
    )
    assert not check.ok
    assert any(
        "sus4" in v and "4→3" in v and "soprano" in v for v in check.violations
    )


def test_sharp9_geste_declare_suivi_ou_signale_en_avertissement():
    """Bb70 (#9) -> La69 : geste suivi, aucun avertissement #9 ; -> Si71 : averti."""
    a = Voicing(soprano=71, alto=70, tenor=65, bass=55)
    suivi = check_voice_leading(
        a,
        Voicing(soprano=72, alto=69, tenor=64, bass=48),
        KEY_C,
        parse_roman("V7#9", KEY_C),
        parse_roman("I", KEY_C),
    )
    assert not any("#9" in w for w in suivi.warnings)
    non_suivi = check_voice_leading(
        a,
        Voicing(soprano=72, alto=71, tenor=64, bass=48),
        KEY_C,
        parse_roman("V7#9", KEY_C),
        parse_roman("I", KEY_C),
    )
    assert any("#9" in w and "alto" in w for w in non_suivi.warnings)
    assert not any("#9" in v for v in non_suivi.violations)


def test_realize_pair_b9_vers_tonique_resolue():
    """Des paires strictes V7b9 -> I existent, b9 toujours descendue vers 5."""
    pairs = realize_pair(KEY_C, parse_roman("V7b9", KEY_C), I_C, limit=16)
    assert pairs
    assert all(pair.check.ok for pair in pairs)
    assert any(
        pc_a == 8 and vb == va - 1
        for pair in pairs
        for va, vb in zip(pair.first.parts, pair.second.parts)
        if (pc_a := va % 12) == 8
    )


def test_realize_pair_sus4_vers_dominante_majeure_resolue():
    """Des paires strictes V7sus4 -> V7 existent (sus4 résolue 4→3)."""
    pairs = realize_pair(
        KEY_C, parse_roman("V7sus4", KEY_C), parse_roman("V7", KEY_C), limit=16
    )
    assert pairs
    assert all(pair.check.ok for pair in pairs)


def test_realize_pair_b9_secondaire_vers_sa_cible():
    """V7b9/V -> V : la b9 (Mi♭) descend vers la fondamentale de la secondaire."""
    pairs = realize_pair(
        KEY_C, parse_roman("V7b9/V", KEY_C), parse_roman("V", KEY_C), limit=8
    )
    assert pairs
    assert all(pair.check.ok for pair in pairs)

