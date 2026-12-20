"""Tests de la couche phrase / analyse de clôture (chantier 04)."""

from __future__ import annotations

from anamu.domains.harmony.cadences import CadenceKind, ClosureStrength
from anamu.domains.harmony.chords import parse_roman
from anamu.domains.harmony.phrase import (
    ANALYSIS_KEY,
    HARMONY_KEY,
    HarmonicEvent,
    ProgressionAnalysis,
    analyze_events,
    analyze_payload,
    attach_analysis,
    events_from_symbols,
    harmony_payload,
)
from anamu.domains.harmony.planning import (
    CadencePlan,
    propose_closing_extension,
)
from anamu.domains.harmony.tonal import Degree, Key, Mode

C = Key(0, Mode.MAJOR)
AM = Key(9, Mode.MINOR)


def test_events_from_symbols_and_weights():
    events = events_from_symbols(["I", "IV", "V", "I"], C, weights=[1, 1, 2, 2])
    assert len(events) == 4
    assert events[2].weight == 2.0
    assert events[0].symbol == "I"
    assert not any(e.elided for e in events)

    elided = events_from_symbols(["V", "I"], C, elided_indices=[1])
    assert elided[1].elided
    assert elided[0].chord.applied_to is None

    with_soprano = events_from_symbols(["V", "I"], C, sopranos=[2, 1])
    assert with_soprano[0].chord.soprano == Degree(2)
    assert with_soprano[1].chord.soprano == Degree(1)


def test_harmonic_event_dict_roundtrip():
    event = HarmonicEvent(
        chord=parse_roman("V7", C).with_soprano(Degree(2)),
        weight=2.0,
        elided=True,
        label="dominante forte",
    )
    again = HarmonicEvent.from_dict(event.to_dict())
    assert again.chord == event.chord
    assert again.weight == 2.0
    assert again.elided
    assert again.label == "dominante forte"
    assert again.symbol == "dominante forte"


def test_analyze_full_phrase():
    events = events_from_symbols(
        ["I", "ii6", "I64", "V", "I", "V", "vi", "IV", "V", "I"],
        C,
        weights=[1, 1, 1, 2, 2, 1, 1, 1, 2, 2],
    )
    final = events[-1].chord.with_soprano(Degree(1))
    events = events[:-1] + (HarmonicEvent(chord=final, weight=2.0),)
    analysis = analyze_events(events, C, phrase_end_indices=[3, 5, 6, 9])
    kinds = [c.verdict.kind for c in analysis.cadences]
    assert CadenceKind.HALF in kinds
    assert CadenceKind.DECEPTIVE in kinds
    assert CadenceKind.PERFECT_AUTHENTIC in kinds
    assert analysis.strongest_closure is not None
    assert analysis.strongest_closure.strength is ClosureStrength.PERFECT
    counts = analysis.counts_by_kind()
    assert counts.get("deceptive") == 1
    assert analysis.avoided_arrivals == ()
    lines = analysis.summary_lines()
    assert any("perfect_authentic" in ln for ln in lines)
    assert any("arrivees evitees: 0" in ln for ln in lines)


def test_analyze_avoided_and_elided():
    events = events_from_symbols(["V", "V/V", "V", "I"], C, weights=[1, 1, 1, 1])
    analysis = analyze_events(events, C, phrase_end_indices=[1])
    assert analysis.avoided_arrivals
    assert analysis.avoided_arrivals[0].verdict.kind is CadenceKind.AVOIDED

    elided_events = events_from_symbols(["V", "I"], C, elided_indices=[1])
    elided_analysis = analyze_events(elided_events, C, phrase_end_indices=[1])
    assert elided_analysis.elided_arrivals


def test_infer_phrase_ends_from_weights():
    events = events_from_symbols(["I", "IV", "V", "I"], C, weights=[1, 1, 2, 2])
    analysis = analyze_events(events, C)
    assert analysis.closures
    assert any(a.verdict.kind is CadenceKind.IMPERFECT_AUTHENTIC for a in analysis.closures)


def test_harmony_payload_and_analyze_payload():
    events = events_from_symbols(["V", "I"], C, weights=[1, 2])
    payload = harmony_payload(events, C, phrase_end_indices=[1])
    assert payload["key"] == C.to_dict()
    assert payload["phrase_end_indices"] == [1]
    analysis = analyze_payload(payload)
    assert analysis.key == C
    assert analysis.cadences
    assert analysis.cadences[0].verdict.kind is CadenceKind.IMPERFECT_AUTHENTIC


def test_analysis_dict_roundtrip():
    events = events_from_symbols(["I", "V", "I"], C, weights=[1, 2, 2])
    analysis = analyze_events(events, C, phrase_end_indices=[2])
    data = analysis.to_dict()
    again = ProgressionAnalysis.from_dict(data)
    assert len(again.cadences) == len(analysis.cadences)
    assert [c.verdict.kind for c in again.cadences] == [
        c.verdict.kind for c in analysis.cadences
    ]
    assert again.counts_by_kind() == analysis.counts_by_kind()


def test_attach_analysis_document_bridge():
    events = events_from_symbols(["V", "I"], C)
    payload = harmony_payload(events, C, phrase_end_indices=[1])
    analysis = analyze_payload(payload)
    merged = attach_analysis(payload, analysis)
    assert ANALYSIS_KEY in merged
    assert merged[HARMONY_KEY] if HARMONY_KEY in merged else merged["events"]
    assert ProgressionAnalysis.from_dict(merged[ANALYSIS_KEY]).cadences


def test_minor_key_phrase():
    events = events_from_symbols(["i", "iv6", "V", "i"], AM, weights=[1, 1, 2, 2])
    analysis = analyze_events(events, AM, phrase_end_indices=[2, 3])
    kinds = [c.verdict.kind for c in analysis.cadences]
    assert CadenceKind.PHRYGIAN_HALF in kinds
    assert kinds[-1] in (CadenceKind.PERFECT_AUTHENTIC, CadenceKind.IMPERFECT_AUTHENTIC)


def test_propose_closing_extension():
    existing = events_from_symbols(["I", "ii6"], C)
    chords = [e.chord for e in existing]
    plan = CadencePlan(kind=CadenceKind.PERFECT_AUTHENTIC, key=C, soprano_at_arrival=Degree(1))
    extensions = propose_closing_extension(chords, plan)
    assert extensions
    for ext in extensions:
        assert len(ext.chords) > len(chords)
        assert ext.verdict.kind is CadenceKind.PERFECT_AUTHENTIC
        assert any("extension" in n for n in ext.notes)