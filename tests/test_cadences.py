"""Tests de classification des cadences et de la clôture (chantier 04)."""

from __future__ import annotations

from anamu.domains.harmony.cadences import (
    CadenceKind,
    CadenceSubtype,
    ClosureStrength,
    assess_closure,
    classify_cadence,
    closure_profile,
    detect_phrase_cadences,
    dominant_resolutions,
    find_avoided_resolutions,
    is_cadential_six_four,
    is_dominant_function,
    is_phrygian_six,
    is_subdominant_function,
    is_tonic,
)
from anamu.domains.harmony.chords import parse_roman
from anamu.domains.harmony.tonal import Degree, Key, Mode

C = Key(0, Mode.MAJOR)
AM = Key(9, Mode.MINOR)


def sym(symbol: str, key: Key = C, soprano: int | None = None):
    chord = parse_roman(symbol, key)
    if soprano is not None:
        chord = chord.with_soprano(Degree(soprano))
    return chord


def test_predicates():
    assert is_tonic(sym("I"), C)
    assert not is_tonic(sym("vi"), C)
    assert is_dominant_function(sym("V"), C)
    assert is_dominant_function(sym("V7"), C)
    assert is_dominant_function(sym("vii°"), C)
    assert is_dominant_function(sym("V/V"), C)
    assert not is_dominant_function(sym("IV"), C)
    assert is_subdominant_function(sym("IV"), C)
    assert is_subdominant_function(sym("iv"), C)
    assert not is_subdominant_function(sym("ii"), C)
    assert is_cadential_six_four(sym("I64"))
    assert not is_cadential_six_four(sym("I6"))
    assert is_phrygian_six(sym("iv6", AM), AM)
    assert not is_phrygian_six(sym("iv6", AM), C)


def test_perfect_authentic():
    verdict = classify_cadence(sym("V"), sym("I", soprano=1), C)
    assert verdict.kind is CadenceKind.PERFECT_AUTHENTIC
    assert verdict.strength is ClosureStrength.PERFECT
    assert verdict.expected_degree == 1
    assert verdict.resolved_degree == 1


def test_perfect_authentic_with_seventh_and_six_four():
    v7 = classify_cadence(sym("V7"), sym("I", soprano=1), C)
    assert v7.kind is CadenceKind.PERFECT_AUTHENTIC
    six_four = classify_cadence(
        sym("V"), sym("I", soprano=1), C, preceded_by_cadential_six_four=True
    )
    assert six_four.kind is CadenceKind.PERFECT_AUTHENTIC
    assert six_four.used_cadential_six_four


def test_imperfect_authentic_variants():
    v3 = classify_cadence(sym("V"), sym("I", soprano=3), C)
    assert v3.kind is CadenceKind.IMPERFECT_AUTHENTIC
    assert v3.subtype is CadenceSubtype.SOPRANO_THIRD

    v5 = classify_cadence(sym("V"), sym("I", soprano=5), C)
    assert v5.kind is CadenceKind.IMPERFECT_AUTHENTIC
    assert v5.subtype is CadenceSubtype.SOPRANO_FIFTH

    inverted = classify_cadence(sym("V"), sym("I6", soprano=5), C)
    assert inverted.kind is CadenceKind.IMPERFECT_AUTHENTIC
    assert inverted.subtype is CadenceSubtype.INVERTED_TONIC

    no_soprano = classify_cadence(sym("V"), sym("I"), C)
    assert no_soprano.kind is CadenceKind.IMPERFECT_AUTHENTIC


def test_half_cadences():
    basic = classify_cadence(sym("I"), sym("V"), C)
    assert basic.kind is CadenceKind.HALF
    assert basic.strength is ClosureStrength.PLAGAL
    assert basic.resolved_degree == 5

    from_iv = classify_cadence(sym("ii6"), sym("V"), C)
    assert from_iv.kind is CadenceKind.HALF

    phrygian = classify_cadence(sym("iv6", AM), sym("V", AM), AM)
    assert phrygian.kind is CadenceKind.PHRYGIAN_HALF
    assert phrygian.subtype is CadenceSubtype.PHRYGIAN_IV6


def test_six_four_to_dominant_is_half():
    verdict = classify_cadence(sym("I64"), sym("V"), C)
    assert verdict.kind is CadenceKind.HALF
    assert verdict.subtype is CadenceSubtype.CADENTIAL_SIX_FOUR
    assert verdict.used_cadential_six_four


def test_deceptive_cadence():
    vi = classify_cadence(sym("V"), sym("vi"), C)
    assert vi.kind is CadenceKind.DECEPTIVE
    assert vi.subtype is CadenceSubtype.DECEPTIVE_TO_VI
    assert vi.resolved_degree == 6

    other = classify_cadence(sym("V"), sym("IV6"), C)
    assert other.kind is CadenceKind.DECEPTIVE
    assert other.subtype is CadenceSubtype.DECEPTIVE_TO_OTHER


def test_plagal_cadence():
    plagal = classify_cadence(sym("IV"), sym("I", soprano=1), C)
    assert plagal.kind is CadenceKind.PLAGAL
    assert plagal.strength is ClosureStrength.PLAGAL
    minor_plagal = classify_cadence(sym("iv", AM), sym("i", AM), AM)
    assert minor_plagal.kind is CadenceKind.PLAGAL


def test_avoided_arrivals():
    applied = classify_cadence(sym("V"), sym("V/V"), C)
    assert applied.kind is CadenceKind.AVOIDED
    assert applied.subtype is CadenceSubtype.UNRESOLVED_DOMINANT

    to_ii = classify_cadence(sym("V"), sym("ii"), C)
    assert to_ii.kind is CadenceKind.AVOIDED

    abandoned = classify_cadence(sym("I64"), sym("ii"), C)
    assert abandoned.kind is CadenceKind.AVOIDED
    assert abandoned.subtype is CadenceSubtype.ABANDONED_PRE_CADENCE


def test_elided_arrival():
    elided = classify_cadence(sym("V"), sym("I", soprano=1), C, elided=True)
    assert elided.kind is CadenceKind.ELIDED
    assert elided.subtype is CadenceSubtype.ELIDED_ARRIVAL
    assert elided.strength is ClosureStrength.EVASIVE


def test_no_cadence():
    none = classify_cadence(sym("I"), sym("ii"), C)
    assert none.kind is CadenceKind.NONE
    assert none.strength is ClosureStrength.NONE


def test_assess_closure_profile():
    prog = [
        sym("I"),
        sym("IV"),
        sym("V"),
        sym("I", soprano=3),
        sym("V"),
        sym("vi"),
        sym("ii"),
        sym("V"),
        sym("I", soprano=1),
    ]
    ends = [2, 5, 8]
    assessments = closure_profile(prog, C, phrase_end_indices=ends)
    assert len(assessments) == 3
    assert assessments[0].verdict.kind is CadenceKind.HALF
    assert assessments[1].verdict.kind is CadenceKind.DECEPTIVE
    assert assessments[2].verdict.kind is CadenceKind.PERFECT_AUTHENTIC
    assert assessments[2].is_closure
    assert assessments[2].strength is ClosureStrength.PERFECT


def test_detect_phrase_cadences_skips_none():
    prog = [sym("I"), sym("ii"), sym("V"), sym("I", soprano=1)]
    found = detect_phrase_cadences(prog, C, phrase_end_indices=[1, 2, 3])
    kinds = [f.verdict.kind for f in found]
    assert CadenceKind.NONE not in kinds
    assert kinds[-1] is CadenceKind.PERFECT_AUTHENTIC
    assert found[-1].index == 3


def test_detect_with_elision_and_six_four():
    prog = [
        sym("I64"),
        sym("V"),
        sym("I", soprano=1),
    ]
    found = detect_phrase_cadences(prog, C, phrase_end_indices=[2])
    assert found[0].verdict.used_cadential_six_four

    elided_found = detect_phrase_cadences(
        [sym("V"), sym("I", soprano=1)],
        C,
        phrase_end_indices=[1],
        elided_indices=[1],
    )
    assert elided_found[0].verdict.kind is CadenceKind.ELIDED


def test_closure_assessment_notes():
    avoided = assess_closure(sym("V"), sym("ii"), C)
    assert avoided.is_closure is False
    assert any("it" in n for n in avoided.notes)

    strong = assess_closure(sym("V"), sym("I", soprano=1), C)
    assert strong.is_closure
    assert strong.strength is ClosureStrength.PERFECT


def test_verdict_dict_roundtrip():
    verdict = classify_cadence(sym("V"), sym("I", soprano=1), C)
    data = verdict.to_dict()
    again = type(verdict).from_dict(data)
    assert again.kind == verdict.kind
    assert again.strength == verdict.strength
    assert again.used_cadential_six_four == verdict.used_cadential_six_four


def test_dominant_resolutions_and_avoided():
    prog = [
        sym("I"),
        sym("V"),
        sym("I", soprano=1),
        sym("V"),
        sym("V/V"),
        sym("V"),
        sym("vi"),
        sym("I"),
    ]
    resolutions = dominant_resolutions(prog, C)
    assert len(resolutions) == 4
    kinds = [r.verdict.kind for r in resolutions]
    assert kinds[0] is CadenceKind.PERFECT_AUTHENTIC
    assert kinds[1] is CadenceKind.AVOIDED
    assert kinds[2] is CadenceKind.HALF
    assert kinds[3] is CadenceKind.DECEPTIVE

    avoided = find_avoided_resolutions(prog, C)
    assert [a.index for a in avoided] == [3]


def test_applied_resolution_rules():
    resolved = classify_cadence(sym("V/V"), sym("V"), C)
    assert resolved.kind is CadenceKind.HALF
    assert resolved.resolved_degree == 5

    local = classify_cadence(sym("V/ii"), sym("ii"), C)
    assert local.kind is CadenceKind.AVOIDED
    assert "sans clôture tonale" in local.reason

    unresolved_applied = classify_cadence(sym("V"), sym("V/V"), C)
    assert unresolved_applied.kind is CadenceKind.AVOIDED

    deceptive_applied = classify_cadence(sym("V/V"), sym("vi"), C)
    assert deceptive_applied.kind is CadenceKind.DECEPTIVE


def test_deceptive_borrowed_vi_subtype():
    bvi = classify_cadence(sym("V"), sym("bVI"), C)
    assert bvi.kind is CadenceKind.DECEPTIVE
    assert bvi.subtype is CadenceSubtype.DECEPTIVE_TO_OTHER
    plain_vi = classify_cadence(sym("V"), sym("vi"), C)
    assert plain_vi.subtype is CadenceSubtype.DECEPTIVE_TO_VI


def test_dominant_resolutions_empty_on_short():
    assert dominant_resolutions([], C) == ()
    assert dominant_resolutions([sym("I")], C) == ()
