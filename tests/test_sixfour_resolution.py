"""Résolutions locales, décalées et retour de pédale — tests H07.c / H07.f."""

from anamu.sixfour.events import build_slices, note_event
from anamu.sixfour.resolution import Mode, ResolutionKind, expected_targets, resolve_local


def _records(*specs):
    """specs : (onset, duration, *pitches) → tranches datées."""
    events = []
    for onset, duration, *pitches in specs:
        for p in pitches:
            events.append(note_event(p, onset, duration))
    return build_slices(events)


def test_expected_targets_major_and_minor():
    from anamu.sixfour.pitch import parse_pitch

    third, fifth = expected_targets(parse_pitch("G3"), Mode.MAJOR)
    assert third.full_name == "B3"
    assert fifth.full_name == "D4"
    third_m, fifth_m = expected_targets(parse_pitch("G3"), Mode.MINOR)
    assert third_m.full_name == "B3"
    assert fifth_m.full_name == "D4"


def test_simultaneous_resolution_major():
    recs = _records(
        (0, 1, "G3", "C4", "E4"),
        (1, 1, "G3", "B3", "D4"),
    )
    report = resolve_local(recs[0], recs[1:], mode=Mode.MAJOR)
    assert report.kind is ResolutionKind.SIMULTANEOUS
    assert report.fully_resolved
    assert report.bass_preserved
    assert report.fourth_resolved_at == 1
    assert report.sixth_resolved_at == 1
    assert report.as_dict()["kind"] == "simultanée"


def test_simultaneous_resolution_minor_with_leading_tone():
    recs = _records(
        (0, 1, "G3", "C4", "Eb4"),
        (1, 1, "G3", "B3", "D4"),
    )
    report = resolve_local(recs[0], recs[1:], mode=Mode.MINOR)
    assert report.kind is ResolutionKind.SIMULTANEOUS
    assert report.fully_resolved
    assert any("sensible" in n for n in report.notes)


def test_delayed_resolution_spans_two_slices():
    recs = _records(
        (0, 1, "G3", "C4", "E4"),
        (1, 1, "G3", "C4", "D4"),
        (2, 1, "G3", "B3", "D4"),
    )
    report = resolve_local(recs[0], recs[1:], mode=Mode.MAJOR)
    assert report.kind is ResolutionKind.DELAYED
    assert report.sixth_resolved_at == 1
    assert report.fourth_resolved_at == 2
    assert any("décalée" in n for n in report.notes)


def test_interrupted_when_only_one_voice_reaches_target():
    recs = _records(
        (0, 1, "G3", "C4", "E4"),
        (1, 1, "G3", "C4", "D4"),
        (2, 1, "A3", "C4", "F4"),
    )
    report = resolve_local(recs[0], recs[1:], mode=Mode.MAJOR)
    assert report.kind is ResolutionKind.INTERRUPTED
    assert report.sixth_to_fifth
    assert not report.fourth_to_third
    assert any("interrompue" in n for n in report.notes)


def test_pedal_return_competes_with_local_resolution():
    recs = _records(
        (0, 1, "C3", "E3", "G3"),
        (1, 1, "C3", "F3", "A3"),
        (2, 1, "C3", "E3", "G3"),
    )
    report = resolve_local(recs[1], recs[2:], mode=Mode.MAJOR, previous=recs[:1])
    assert report.kind is ResolutionKind.SIMULTANEOUS
    assert report.fully_resolved
    assert any("pédale" in c for c in report.competing)
    assert any("concurrente" in n for n in report.notes)


def test_pedal_return_without_stepwise_resolution():
    recs = _records(
        (0, 1, "C3", "E3", "G3"),
        (1, 1, "C3", "F3", "A3"),
        (2, 1, "C3", "E4", "G4"),
    )
    report = resolve_local(recs[1], recs[2:], mode=Mode.MAJOR, previous=recs[:1])
    assert report.kind is ResolutionKind.PEDAL_RETURN
    assert not report.fully_resolved
    assert any("pédale" in c for c in report.competing)


def test_not_observed_when_nothing_follows():
    recs = _records((0, 1, "G3", "C4", "E4"))
    report = resolve_local(recs[0], (), mode=Mode.MAJOR)
    assert report.kind is ResolutionKind.NOT_OBSERVED
    assert report.as_dict()["fourth_resolved_at"] is None
