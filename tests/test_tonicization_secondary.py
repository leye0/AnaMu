"""H05 — dominantes appliquées : construction, preuve chromatique, résolution, cibles."""

import pytest

from anamu.tonicization.pitch import Key, parse_pitch
from anamu.tonicization.secondary import (
    Evidence,
    applied_chain,
    build_applied,
    resolve,
    root_pitch,
    spelled_pitches,
)
from anamu.tonicization.targets import (
    TargetNature,
    available_targets,
    target_profile,
)


def _c_major() -> Key:
    return Key(parse_pitch("C"), "major")


def _a_minor() -> Key:
    return Key(parse_pitch("A"), "minor")


def test_build_applied_spellings_and_labels_in_c_major():
    key = _c_major()
    v7_ii = build_applied(key, 2)
    assert v7_ii.label() == "V7/ii"
    assert v7_ii.root().name == "A"
    assert [p.name for p in v7_ii.spelled()] == ["A", "C#", "E", "G"]
    v7_v = build_applied(key, 5)
    assert v7_v.label() == "V7/V"
    assert [p.name for p in v7_v.spelled()] == ["D", "F#", "A", "C"]
    v7_iv = build_applied(key, 4)
    assert v7_iv.label() == "V7/IV"
    assert [p.name for p in v7_iv.spelled()] == ["C", "E", "G", "Bb"]
    v7_vi = build_applied(key, 6)
    assert v7_vi.label() == "V7/vi"
    assert [p.name for p in v7_vi.spelled()] == ["E", "G#", "B", "D"]
    v7_iii = build_applied(key, 3)
    assert v7_iii.label() == "V7/iii"
    assert [p.name for p in v7_iii.spelled()] == ["B", "D#", "F#", "A"]


def test_build_applied_minor_key_target_spelling():
    key = _a_minor()
    v7_iv = build_applied(key, 4)  # A7 en la mineur → iv = ré mineur
    assert v7_iv.label() == "V7/iv"
    assert v7_iv.root().name == "A"
    assert [p.name for p in v7_iv.spelled()] == ["A", "C#", "E", "G"]
    v7_v = build_applied(key, 5)  # B7 = dominante de mi (V de la mineur)
    assert v7_v.label() == "V7/V"
    assert [p.name for p in v7_v.spelled()] == ["B", "D#", "F#", "A"]
    assert v7_v.claimed


def test_evidence_chromatic_versus_ambiguous_diatonic():
    key = _c_major()
    # Septième chromatique : revendiquable.
    assert build_applied(key, 5).evidence() is Evidence.CHROMATIC_APPLIED
    assert build_applied(key, 5).claimed
    # Triade diatonique V/IV (do en do) : le faux positif historique I–IV.
    v_iv = build_applied(key, 4, seventh=False)
    assert v_iv.evidence() is Evidence.AMBIGUOUS_DIATONIC
    assert not v_iv.claimed
    # Cible interdite : abstention, jamais fabriquée.
    deg7 = build_applied(key, 5)
    assert deg7.target_degree in (2, 3, 4, 5, 6)
    with pytest.raises(ValueError):
        build_applied(key, 1)
    with pytest.raises(ValueError):
        build_applied(key, 7)


def test_resolution_moves_leading_tone_up_seventh_down():
    key = _c_major()
    v7_v = build_applied(key, 5)
    moves = v7_v.resolution_moves()
    assert len(moves) == 2
    (lead_from, lead_to, d1), (sev_from, sev_to, d2) = moves
    assert (lead_from.name, lead_to.name, d1) == ("F#", "G", "up")
    assert (sev_from.name, sev_to.name, d2) == ("C", "B", "down")
    # La sensible monte bien d'un demi-ton.
    assert (lead_to.pc - lead_from.pc) % 12 == 1
    assert (sev_from.pc - sev_to.pc) % 12 == 1
    # resolve() = mouvement principal.
    assert resolve(key, v7_v)[2] == "up"
    # Triade appliquée : un seul mouvement guidé.
    triad = build_applied(key, 5, seventh=False)
    assert len(triad.resolution_moves()) == 1


def test_inversion_and_diminished_variants():
    key = _c_major()
    inv = build_applied(key, 2, inversion=1)
    assert inv.label() == "V6/5/ii"
    assert inv.figure == "6/5"
    dim = build_applied(key, 5, diminished=True)
    assert dim.label() == "vii°7/V"
    assert [p.name for p in dim.spelled()] == ["F#", "A", "C", "Eb"]
    assert dim.evidence() is Evidence.CHROMATIC_APPLIED
    with pytest.raises(ValueError):
        build_applied(key, 5, diminished=True, seventh=False)
    with pytest.raises(ValueError):
        build_applied(key, 5, inversion=5)


def test_applied_chain_far_regions():
    key = _c_major()
    chain = applied_chain(key, 5, depth=2)
    assert [x.label() for x in chain] == ["V7/V/V", "V7/V"]
    assert [x.root().name for x in chain] == ["A", "D"]
    assert all(x.claimed for x in chain)
    deep = applied_chain(key, 4, depth=3)
    assert [x.label() for x in deep] == ["V7/V/V/IV", "V7/V/IV", "V7/IV"]
    with pytest.raises(ValueError):
        applied_chain(key, 5, depth=0)
    with pytest.raises(ValueError):
        applied_chain(key, 1, depth=1)


def test_targets_profiles_and_nature():
    key = _c_major()
    profiles = {p.degree: p for p in available_targets(key)}
    assert set(profiles) == {2, 3, 4, 5, 6}
    assert profiles[5].nature is TargetNature.CADENTIAL_CAPABLE
    assert profiles[5].label == "G"
    assert profiles[3].nature is TargetNature.NON_CADENTIAL
    assert profiles[3].label == "E"
    assert profiles[4].fifths == 1
    assert profiles[3].distance_class == "very_far"
    with pytest.raises(ValueError):
        target_profile(key, 1)
    with pytest.raises(ValueError):
        target_profile(key, 7)
    assert profiles[5].cadential
    d = profiles[5].as_dict()
    assert d["nature"] == "cadential_capable"
    assert d["fifths_distance"] == -1


def test_root_pitch_spelled_pitches_helpers():
    key = _c_major()
    root = root_pitch(key, build_applied(key, 5).roman())
    assert root.name == "D"
    members = spelled_pitches(root, "dom7")
    assert [p.name for p in members] == ["D", "F#", "A", "C"]
    with pytest.raises(ValueError):
        spelled_pitches(root, "inconnue")


def test_as_dict_serializable():
    data = build_applied(_c_major(), 2).as_dict()
    assert data["label"] == "V7/ii"
    assert data["claimed"] is True
    assert data["expected_arrival"] == "ii"
    assert data["resolution"][0]["direction"] == "up"