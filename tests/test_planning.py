"""Tests des plans de cadence et des arrivées évitées volontaires (chantier 04)."""

from __future__ import annotations

from anamu.domains.harmony.cadences import CadenceKind, ClosureStrength
from anamu.domains.harmony.chords import format_roman
from anamu.domains.harmony.planning import (
    _ARRIVAL_TONES,
    CadencePlan,
    check_arrival_melody,
    evaluate_realization,
    propose_compatible_plans,
    propose_evasions,
    propose_realizations,
)
from anamu.domains.harmony.tonal import Degree, Key, Mode

C = Key(0, Mode.MAJOR)
AM = Key(9, Mode.MINOR)


def test_propose_perfect_authentic():
    plan = CadencePlan(kind=CadenceKind.PERFECT_AUTHENTIC, key=C, soprano_at_arrival=Degree(1))
    realizations = propose_realizations(plan)
    assert realizations
    for real in realizations:
        assert real.verdict.kind is CadenceKind.PERFECT_AUTHENTIC
        assert real.verdict.strength is ClosureStrength.PERFECT
    symbols = [real.symbols() for real in realizations]
    assert ("V", "I") in symbols
    assert ("I64", "V", "I") in symbols


def test_propose_imperfect_authentic():
    plan = CadencePlan(kind=CadenceKind.IMPERFECT_AUTHENTIC, key=C)
    realizations = propose_realizations(plan)
    assert realizations
    for real in realizations:
        assert real.verdict.kind is CadenceKind.IMPERFECT_AUTHENTIC


def test_propose_half_and_phrygian():
    half = propose_realizations(CadencePlan(kind=CadenceKind.HALF, key=C))
    assert half
    assert all(r.verdict.kind is CadenceKind.HALF for r in half)

    phrygian = propose_realizations(CadencePlan(kind=CadenceKind.PHRYGIAN_HALF, key=AM))
    assert phrygian
    assert all(r.verdict.kind is CadenceKind.PHRYGIAN_HALF for r in phrygian)

    no_phrygian_major = propose_realizations(CadencePlan(kind=CadenceKind.PHRYGIAN_HALF, key=C))
    assert no_phrygian_major == ()


def test_propose_deceptive_plagal_avoided():
    deceptive = propose_realizations(CadencePlan(kind=CadenceKind.DECEPTIVE, key=C))
    assert deceptive
    assert all(r.verdict.kind is CadenceKind.DECEPTIVE for r in deceptive)

    plagal = propose_realizations(CadencePlan(kind=CadenceKind.PLAGAL, key=C))
    assert plagal
    assert all(r.verdict.kind is CadenceKind.PLAGAL for r in plagal)

    avoided = propose_realizations(CadencePlan(kind=CadenceKind.AVOIDED, key=C))
    assert avoided
    assert all(r.verdict.kind is CadenceKind.AVOIDED for r in avoided)


def test_strite_plan_filters_mismatch():
    strict = CadencePlan(kind=CadenceKind.PERFECT_AUTHENTIC, key=C, strict=True)
    for real in propose_realizations(strict):
        assert real.verdict.kind is CadenceKind.PERFECT_AUTHENTIC


def test_evaluate_realization_ok_and_mismatch():
    plan = CadencePlan(kind=CadenceKind.PERFECT_AUTHENTIC, key=C, soprano_at_arrival=Degree(1))
    realizations = propose_realizations(plan)
    good = realizations[0]
    issues = evaluate_realization(plan, good.chords)
    assert not [i for i in issues if i.severity == "error"]

    from anamu.domains.harmony.chords import parse_roman

    wrong = (parse_roman("V", C), parse_roman("I", C))
    issues = evaluate_realization(plan, wrong)
    codes = {i.code for i in issues}
    assert "kind_mismatch" in codes
    assert "soprano_mismatch" in codes or "soprano_unknown" in codes


def test_evaluate_too_short():
    plan = CadencePlan(kind=CadenceKind.HALF, key=C)
    from anamu.domains.harmony.chords import parse_roman

    issues = evaluate_realization(plan, (parse_roman("V", C),))
    assert issues[0].code == "too_short"


def test_propose_evasions():
    options = propose_evasions(C, target=CadenceKind.PERFECT_AUTHENTIC, note="fuite voulue")
    assert options
    strategies = {o.strategy for o in options}
    assert "substitution_rompue" in strategies
    assert "prolongation_ou_derivation" in strategies
    assert "elision" in strategies
    for option in options:
        assert option.verdict.kind is not CadenceKind.PERFECT_AUTHENTIC
        assert option.symbols()
        assert "fuite voulue" in option.notes


def test_plan_dict_roundtrip():
    plan = CadencePlan(
        kind=CadenceKind.PERFECT_AUTHENTIC,
        key=AM,
        soprano_at_arrival=Degree(1),
        strict=True,
        label="fin de section",
    )
    again = CadencePlan.from_dict(plan.to_dict())
    assert again.kind == plan.kind
    assert again.key == plan.key
    assert again.soprano_at_arrival == plan.soprano_at_arrival
    assert again.strict
    assert again.label == "fin de section"


def test_realization_dict():
    plan = CadencePlan(kind=CadenceKind.DECEPTIVE, key=C)
    real = propose_realizations(plan)[0]
    data = real.to_dict()
    assert data["verdict"]["kind"] == "deceptive"
    assert format_roman(real.chords[-1]) == "vi"


def test_half_applied_template_resolves():
    half = propose_realizations(CadencePlan(kind=CadenceKind.HALF, key=C))
    symbols = [r.symbols() for r in half]
    assert ("V/V", "V") in symbols
    assert all(r.verdict.kind is CadenceKind.HALF for r in half)


def test_check_arrival_melody_blocks_pac():
    plan = CadencePlan(kind=CadenceKind.PERFECT_AUTHENTIC, key=C)
    blocked = check_arrival_melody(plan, Degree(3))
    assert blocked
    assert blocked[0].code == "melody_blocks_cadence"
    assert blocked[0].severity == "error"

    allowed = check_arrival_melody(plan, Degree(1))
    assert allowed == ()

    half = CadencePlan(kind=CadenceKind.HALF, key=C)
    assert check_arrival_melody(half, Degree(7)) == ()
    half_locked = CadencePlan(kind=CadenceKind.HALF, key=C, soprano_at_arrival=Degree(5))
    mismatch = check_arrival_melody(half_locked, Degree(7))
    assert any(i.code == "soprano_mismatch" for i in mismatch)


def test_propose_compatible_plans_after_melody_conflict():
    plan = CadencePlan(kind=CadenceKind.PERFECT_AUTHENTIC, key=C, label="fin A")
    alternatives = propose_compatible_plans(plan, Degree(3))
    assert alternatives
    best = alternatives[0]
    assert best.kind is CadenceKind.IMPERFECT_AUTHENTIC
    assert best.soprano_at_arrival == Degree(3)
    assert "alternative" in best.label
    realizations = propose_realizations(best)
    assert realizations
    assert realizations[0].verdict.kind is CadenceKind.IMPERFECT_AUTHENTIC

    plan_deceptive = CadencePlan(kind=CadenceKind.DECEPTIVE, key=C)
    alts = propose_compatible_plans(plan_deceptive, Degree(6))
    assert all(a.kind is not CadenceKind.DECEPTIVE for a in alts)
    assert all(Degree(6).number in _ARRIVAL_TONES[a.kind] for a in alts)


def test_propose_compatible_plans_empty_for_impossible_note():
    plan = CadencePlan(kind=CadenceKind.PERFECT_AUTHENTIC, key=C)
    alternatives = propose_compatible_plans(plan, Degree(4))
    assert alternatives == ()
