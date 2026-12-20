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

from anamu.harmony.harmonize import cadence_proposals, harmonize_soprano
from anamu.harmony.pitch import Key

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
