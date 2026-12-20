"""Tests — harmonisation de soprano portant la suspension 6-5 / 4-3.

Le soprano verrouille la suspension (preparee sur I6/4, resolue par pas
descendant sur V) ; `harmonize_soprano` ne rend que des candidats qui
satisfont `check_voice_leading`, donc sans violation de suspension. Le
traitement historique du 6/4 en tons d'accord (patrons cadence_proposals,
dont I6/4-V-I) reste produisable sur les melodie sans porteur de suspension.

Melodies de reference (Do majeur, suite I6/4 -> V -> I) :
- (72, 71, 72) : soprano Do72 (quarte) -> Si71 (tierce de V), suspension 4-3 ;
- (76, 74, 76) : soprano Mi76 (sixte) -> Re74 (quinte de V), suspension 6-5.
"""

from __future__ import annotations

from anamu.harmony.harmonize import (
    cadence_proposals,
    diagnose_harmonization,
    harmonize_soprano,
)
from anamu.harmony.chords import parse_roman
from anamu.harmony.pitch import Key
from anamu.harmony.voices import SOPRANO_RANGE, voicings_for

KEY_C = Key.parse("C")


def _suspension_violations(harmonizations) -> list[str]:
    return [
        v
        for h in harmonizations
        for check in h.checks
        for v in check.violations
        if "suspension" in v
    ]


def test_soprano_porte_suspension_4_3_sur_i64_v_i():
    """Melodie Do72-Si71-Do72 : suspension 4-3 au soprano, controles satisfaits."""
    results = harmonize_soprano(KEY_C, (72, 71, 72), ["I6/4", "V", "I"], limit=16)
    assert results
    assert all(h.ok for h in results)
    assert _suspension_violations(results) == []
    assert all(
        h.voicings[0].soprano == 72 and h.voicings[1].soprano == 71 and h.voicings[2].soprano == 72
        for h in results
    )
    assert any(h.checks[0].ok for h in results)


def test_soprano_porte_suspension_6_5_sur_i64_v_i():
    """Melodie Mi76-Re74-Mi76 : suspension 6-5 au soprano, controles satisfaits."""
    results = harmonize_soprano(KEY_C, (76, 74, 76), ["I6/4", "V", "I"], limit=16)
    assert results
    assert all(h.ok for h in results)
    assert _suspension_violations(results) == []
    assert all(
        h.voicings[0].soprano == 76 and h.voicings[1].soprano == 74 and h.voicings[2].soprano == 76
        for h in results
    )


def test_traitement_historique_6_4_en_tons_d_accord_conserve():
    """Les patrons de cadence (tour 2) restent produisables, I6/4-V-I compris."""
    results = cadence_proposals(KEY_C, (72, 71, 72), limit=8)
    origins = {h.origin for h in results}
    assert "cadence_proposals:I6/4-V-I" in origins
    assert results
    assert all(h.ok for h in results)
    assert _suspension_violations(results) == []


def test_cadence_proposals_soprano_en_suspension_6_5():
    """La melodie Mi76-Re74-Mi76 n'est compatible qu'avec le patron I6/4-V-I."""
    results = cadence_proposals(KEY_C, (76, 74, 76), limit=8)
    assert results
    assert {h.origin for h in results} == {"cadence_proposals:I6/4-V-I"}
    assert all(h.ok for h in results)
    assert _suspension_violations(results) == []


# --------------------------------------------------------------------------- #
# Diagnostic des blocages : tuple vide inchangé, causes nommées, alternatives
# --------------------------------------------------------------------------- #


def test_diagnostic_verrou_hors_tons_d_accord_pas_seulement_tuple_vide():
    """73 sur I : harmonize_soprano reste (), le diagnostic nomme le verrou."""
    assert harmonize_soprano(KEY_C, (73, 71, 72), ["I", "V", "I"]) == ()
    diag = diagnose_harmonization(KEY_C, (73, 71, 72), ["I", "V", "I"])
    assert diag.strict == ()
    assert diag.blocked
    assert any(
        c.kind == "locked_pitch_not_in_chord"
        and c.lock == 73
        and "verrou soprano=73" in c.detail
        and "étape 0" in c.detail
        for c in diag.causes
    )
    # aucune harmonisation partielle présentée comme complète
    assert diag.strict == ()


def test_diagnostic_tessiture_soprano_nommes_avec_registre():
    """48 sur I : ton d'accord, mais hors tessiture soprano (60..79)."""
    assert harmonize_soprano(KEY_C, (48, 71, 72), ["I", "V", "I"]) == ()
    diag = diagnose_harmonization(KEY_C, (48, 71, 72), ["I", "V", "I"])
    assert diag.strict == ()
    assert any(
        c.kind == "range" and c.voice == "soprano" and "60..79" in c.detail
        for c in diag.causes
    )


def test_diagnostic_blocage_de_conduite_nomme_sans_partielle():
    """72-74-72 sur I6/4-V-I : chaque étape seule est réalisable, aucune chaîne
    ne passe la conduite (suspension 4-3) ; cause de conduite, strict vide."""
    assert harmonize_soprano(KEY_C, (72, 74, 72), ["I6/4", "V", "I"]) == ()
    diag = diagnose_harmonization(KEY_C, (72, 74, 72), ["I6/4", "V", "I"])
    assert diag.strict == ()
    assert any(c.kind == "voice_leading" for c in diag.causes)
    released = [a for a in diag.alternatives if a.kind == "lock_released"]
    assert released and all(a.lock_released for a in released)


def test_diagnostic_alternatives_closes_dans_registres_actuels():
    """79 sur I : alternative même verrou (I6) dans SOPRANO_RANGE, voicing réel
    de voicings_for ; l'alternative relâchée est signalée comme telle."""
    diag = diagnose_harmonization(KEY_C, (79, 71, 72), ["I", "V", "I"])
    assert diag.strict == ()
    assert any(c.kind == "spacing" for c in diag.causes)
    assert diag.alternatives
    for alt in diag.alternatives:
        v = alt.voicing
        assert SOPRANO_RANGE[0] <= v.soprano <= SOPRANO_RANGE[1]
        assert v in voicings_for(alt.roman, KEY_C, soprano=v.soprano, limit=256)
        if alt.kind == "same_lock":
            assert not alt.lock_released
            assert v.soprano == 79
        else:
            assert alt.lock_released
            assert "relâché" in alt.detail


def test_diagnostic_succes_sans_cause_ni_alternative():
    """Demande réalisable : strict identique à harmonize_soprano, rien d'inventé."""
    diag = diagnose_harmonization(KEY_C, (72, 71, 72), ["I6/4", "V", "I"])
    assert diag.strict
    assert diag.strict == harmonize_soprano(KEY_C, (72, 71, 72), ["I6/4", "V", "I"])
    assert diag.causes == ()
    assert diag.alternatives == ()


# --------------------------------------------------------------------------- #
# Notes étrangères libres : appoggiature et broderie (chantier 03)
# --------------------------------------------------------------------------- #
#
# Une hauteur hors des tons de son accord n'est admise que classée libre :
# - appoggiature : approche par saut ou par pas, résolution descendante par
#   pas vers un ton d'accord (72-65-64 sur I,I,I : Fa65 -> Mi64) ;
# - broderie : pas hors du ton d'accord puis retour au même ton
#   (72-74-72 sur I,I,I : Do72 -> Re74 -> Do72).
# Toute autre hauteur étrangère donne () — jamais une partielle complète.


def test_appoggiature_resolue_par_pas_descendant_harmonisee_sans_violation_dure():
    """Fa65 (non-ton de I) abordé par saut depuis Do72, résolu par pas
    descendant vers Mi64 (ton de I) : harmonisé, classé appoggiature."""
    from anamu.harmony.voices import ForeignToneKind, classify_foreign_tones

    results = harmonize_soprano(KEY_C, (72, 65, 64), ["I", "I", "I"], limit=16)
    assert results
    assert all(h.ok for h in results)
    assert all(not check.violations for h in results for check in h.checks)
    romans = tuple(parse_roman(x, KEY_C) for x in ("I", "I", "I"))
    expected = classify_foreign_tones(KEY_C, (72, 65, 64), romans)
    assert expected[1].kind is ForeignToneKind.APPOGGIATURA
    assert expected[1].resolved_to == 2
    assert all(h.foreign_tones == expected for h in results)
    assert all(h.voicings[1].soprano == 65 and h.voicings[2].soprano == 64 for h in results)
    # provenance déclarée dans la sérialisation
    assert results[0].to_dict()["foreign_tones"][1]["kind"] == "appoggiatura"


def test_appoggiature_abordee_par_pas_harmonisee():
    """Approche par pas (Sol67 -> Fa65 -> Mi64) : même admission libre."""
    from anamu.harmony.voices import ForeignToneKind

    results = harmonize_soprano(KEY_C, (67, 65, 64), ["I", "I", "I"], limit=16)
    assert results
    assert all(h.ok for h in results)
    assert all(
        h.foreign_tones[1].kind is ForeignToneKind.APPOGGIATURA for h in results
    )


def test_broderie_soprano_pas_hors_puis_retour_meme_ton():
    """Do72 -> Re74 (non-ton de I) -> Do72 : broderie acceptée, sans violation dure."""
    from anamu.harmony.voices import ForeignToneKind, classify_foreign_tones

    results = harmonize_soprano(KEY_C, (72, 74, 72), ["I", "I", "I"], limit=16)
    assert results
    assert all(h.ok for h in results)
    assert all(not check.violations for h in results for check in h.checks)
    romans = tuple(parse_roman(x, KEY_C) for x in ("I", "I", "I"))
    expected = classify_foreign_tones(KEY_C, (72, 74, 72), romans)
    assert expected[1].kind is ForeignToneKind.NEIGHBOR
    assert expected[1].resolved_to == 2
    assert expected[1].anchor == 0
    assert all(h.foreign_tones == expected for h in results)


def test_broderie_inferieure_soprano_acceptee():
    """Sol67 -> Fa65 -> Sol67 sur I,I,I : broderie inférieure acceptée."""
    from anamu.harmony.voices import ForeignToneKind

    results = harmonize_soprano(KEY_C, (67, 65, 67), ["I", "I", "I"], limit=16)
    assert results
    assert all(h.ok for h in results)
    assert all(
        h.foreign_tones[1].kind is ForeignToneKind.NEIGHBOR for h in results
    )


def test_hauteur_etrangere_non_classee_donne_tuple_vide():
    """Note de passage non classée (Do72-Re74-Mi76 sur I) : tuple vide."""
    from anamu.harmony.voices import ForeignToneKind, classify_foreign_tones

    romans = tuple(parse_roman(x, KEY_C) for x in ("I", "I", "I"))
    assert classify_foreign_tones(KEY_C, (72, 74, 76), romans)[1].kind is (
        ForeignToneKind.UNCLASSIFIED
    )
    assert harmonize_soprano(KEY_C, (72, 74, 76), ["I", "I", "I"]) == ()


def test_hauteur_etrangere_sans_contexte_donne_tuple_vide():
    """Étrangère en tête (sans approche) ou en queue (sans résolution) : ()."""
    assert harmonize_soprano(KEY_C, (65, 64), ["I", "I"]) == ()
    assert harmonize_soprano(KEY_C, (72, 65), ["I", "I"]) == ()
    assert harmonize_soprano(KEY_C, (73, 71, 72), ["I", "V", "I"]) == ()


def test_melodies_entierement_tons_d_accord_comportement_inchange():
    """Régression : mélodies en tons d'accord, voicings/contrôles historiques."""
    results = harmonize_soprano(KEY_C, (72, 71, 72), ["I", "V", "I"], limit=4)
    assert results
    assert results[0].voicings[0].to_dict() == {
        "soprano": 72, "alto": 64, "tenor": 55, "bass": 48,
    }
    assert results[0].voicings[1].to_dict() == {
        "soprano": 71, "alto": 62, "tenor": 55, "bass": 55,
    }
    assert all(h.ok for h in results)
    assert all(
        tone.kind.value == "chord_tone"
        for h in results
        for tone in h.foreign_tones
    )
    # cadence historique inchangée
    cad = cadence_proposals(KEY_C, (72, 71, 72), limit=2)
    assert cad and all(h.ok for h in cad)
