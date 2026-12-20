"""Classification des figures 6/4 — tests H07.d."""

from anamu.sixfour.classify import FigureKind, classify_six_four
from anamu.sixfour.events import build_slices, note_event
from anamu.sixfour.resolution import Mode


def _records(*specs):
    events = []
    for onset, duration, *pitches in specs:
        for p in pitches:
            events.append(note_event(p, onset, duration))
    return build_slices(events)


def test_cadential_reading_unique():
    recs = _records(
        (0, 1, "C3", "E3", "G3"),
        (1, 1, "G3", "C4", "E4"),
        (2, 1, "G3", "B3", "D4"),
    )
    reading = classify_six_four(recs[0], recs[1], recs[2], mode=Mode.MAJOR)
    assert reading.primary is FigureKind.CADENTIAL
    assert not reading.ambiguous
    assert any("résolution locale" in e for e in reading.readings[0].evidence)
    assert reading.as_dict()["primary"] == "cadentielle"


def test_cadential_reading_minor_mode():
    recs = _records(
        (0, 1, "C3", "Eb3", "G3"),
        (1, 1, "G3", "C4", "Eb4"),
        (2, 1, "G3", "B3", "D4"),
    )
    reading = classify_six_four(recs[0], recs[1], recs[2], mode=Mode.MINOR)
    assert reading.primary is FigureKind.CADENTIAL


def test_passing_reading_conjunct_bass():
    recs = _records(
        (0, 1, "C3", "E3", "G3"),
        (1, 1, "D3", "G3", "B3"),
        (2, 1, "E3", "G3", "C4"),
    )
    reading = classify_six_four(recs[0], recs[1], recs[2], mode=Mode.MAJOR)
    assert reading.primary is FigureKind.PASSING
    passing = [r for r in reading.readings if r.kind is FigureKind.PASSING][0]
    assert any("pas écrits" in e for e in passing.evidence)


def test_passing_rejected_on_leap():
    recs = _records(
        (0, 1, "C3", "E3", "G3"),
        (1, 1, "D3", "G3", "B3"),
        (2, 1, "A3", "C4", "E4"),
    )
    reading = classify_six_four(recs[0], recs[1], recs[2], mode=Mode.MAJOR)
    passing = [r for r in reading.readings if r.kind is FigureKind.PASSING][0]
    assert not passing.supported
    assert any("non conjointe" in c for c in passing.counterevidence)


def test_pedal_reading_over_held_bass():
    recs = _records(
        (0, 1, "C3", "E3", "G3"),
        (1, 1, "C3", "F3", "A3"),
        (2, 1, "C3", "E3", "G3"),
    )
    reading = classify_six_four(
        recs[0], recs[1], recs[2], previous=recs[:1], mode=Mode.MAJOR
    )
    assert reading.primary is FigureKind.PEDAL
    cadential = [r for r in reading.readings if r.kind is FigureKind.CADENTIAL][0]
    assert not cadential.supported
    assert any("pédale" in c for c in cadential.counterevidence)
    assert any("pédale" in n for n in reading.notes)


def test_arpeggiated_reading_same_collection():
    recs = _records(
        (0, 1, "E3", "C4", "G4"),
        (1, 1, "G3", "C4", "E4"),
        (2, 1, "E3", "C4", "G4"),
    )
    reading = classify_six_four(recs[0], recs[1], recs[2], mode=Mode.MAJOR)
    assert reading.primary is FigureKind.ARPEGGIATED
    arp = [r for r in reading.readings if r.kind is FigureKind.ARPEGGIATED][0]
    assert any("même triade" in e for e in arp.evidence)
    assert any("membres" in e for e in arp.evidence)


def test_undetermined_preserves_all_counters():
    recs = _records(
        (0, 1, "C3", "C4", "E4"),
        (1, 1, "G3", "C4", "E4"),
        (2, 1, "A3", "C4", "F4"),
    )
    reading = classify_six_four(recs[0], recs[1], recs[2], mode=Mode.MAJOR)
    assert reading.primary is FigureKind.UNDETERMINED
    assert all(not r.supported for r in reading.readings)
    assert any("aucune fonction supportée" in n for n in reading.notes)


def test_classify_without_neighbours_is_undetermined():
    recs = _records((0, 1, "G3", "C4", "E4"))
    reading = classify_six_four(None, recs[0], None, mode=Mode.MAJOR)
    assert reading.primary is FigureKind.UNDETERMINED
    assert reading.grid == "0"
