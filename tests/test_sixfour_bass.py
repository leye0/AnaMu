"""Basses doublées, tenues, interruptions et arpégiation — tests H07.e / H07.g."""

from fractions import Fraction

from anamu.sixfour.bass import (
    analyze_bass,
    arpeggio_segments,
    bass_events_from,
    corresponding_lines,
)
from anamu.sixfour.events import build_slices, note_event


def test_bass_events_reattack_observed():
    events = [
        note_event("G2", 0, 1, event_id="g0"),
        note_event("G2", 2, 1, event_id="g1"),
    ]
    line = bass_events_from(events)
    assert len(line) == 2
    assert line[0].reattack is False
    assert line[1].reattack is True
    assert line[1].onset == 2


def test_doubling_registers_in_bass_line():
    events = [
        note_event("C2", 0, 1, event_id="c2"),
        note_event("C3", 0, 1, event_id="c3"),
        note_event("G2", 0, 1, event_id="g2"),
        note_event("E3", 0, 1, event_id="e3"),
    ]
    trace = analyze_bass(events, slice_onsets=(Fraction(0),))
    doubled = [d for d in trace.doublings if d.pc == 0]
    assert len(doubled) == 1
    assert doubled[0].registers == ("C2", "C3")
    assert any("doublure" in n for n in trace.notes)


def test_held_bass_across_slices():
    events = [
        note_event("G2", 0, 2, event_id="g0"),
        note_event("C3", 0, 1, event_id="c0"),
        note_event("E3", 0, 1, event_id="e0"),
        note_event("C3", 1, 1, event_id="c1"),
        note_event("E3", 1, 1, event_id="e1"),
    ]
    trace = analyze_bass(events, slice_onsets=(Fraction(0), Fraction(1)))
    held = [h for h in trace.held if h.pitch.full_name == "G2"]
    assert len(held) == 1
    assert held[0].covered_slices == 2
    assert any("tenue" in n for n in trace.notes)


def test_interruption_detected_on_bass_gap():
    events = [
        note_event("C2", 0, 1, event_id="c0"),
        note_event("C2", 2, 1, event_id="c1"),
    ]
    trace = analyze_bass(events, slice_onsets=(Fraction(0), Fraction(2)))
    assert len(trace.interruptions) == 1
    interruption = trace.interruptions[0]
    assert interruption.after == 1
    assert interruption.next_onset == 2
    assert interruption.gap == 1
    assert any("interruption" in n for n in trace.notes)


def test_analyze_bass_reports_continuous_line_without_flags():
    events = [
        note_event("C2", 0, 1, event_id="c0"),
        note_event("C2", 1, 1, event_id="c1"),
    ]
    trace = analyze_bass(events, slice_onsets=(Fraction(0), Fraction(1)))
    assert trace.doublings == ()
    assert trace.held == ()
    assert trace.interruptions == ()
    assert any("continue" in n for n in trace.notes)
    assert trace.as_dict()["notes"]


def test_arpeggio_segment_with_exact_six_four():
    events = []
    specs = [
        (0, "C3", "E4", "G4"),
        (1, "E3", "G3", "C4"),
        (2, "G3", "C4", "E4"),
        (3, "E3", "G3", "C4"),
    ]
    for onset, *pitches in specs:
        for p in pitches:
            events.append(note_event(p, onset, 1))
    records = build_slices(events)
    segments = arpeggio_segments(records)
    assert len(segments) == 1
    seg = segments[0]
    assert seg.triad.root_pc == 0
    assert seg.count == 4
    assert seg.has_six_four
    assert seg.six_four_onsets == (Fraction(2),)
    assert [p.full_name for p in seg.bass_pitches] == ["C3", "E3", "G3", "E3"]
    assert seg.as_dict()["triad"]["root_pc"] == 0


def test_arpeggio_segments_split_on_foreign_collection():
    events = []
    specs = [
        (0, "C3", "E4", "G4"),
        (1, "E3", "G3", "C4"),
        (2, "F3", "A3", "C4"),
        (3, "C4", "E4", "G4"),
    ]
    for onset, *pitches in specs:
        for p in pitches:
            events.append(note_event(p, onset, 1))
    records = build_slices(events)
    segments = arpeggio_segments(records)
    # Un seul arpège éligible : la tranche isolée F3 (une seule attaque) n'est
    # pas un arpège — contre-cas conservé, jamais promu.
    assert len(segments) == 1
    assert segments[0].triad.root_pc == 0
    assert segments[0].count == 2
    assert [p.full_name for p in segments[0].bass_pitches] == ["C3", "E3"]


def test_corresponding_lines_same_motif_octave_apart():
    events = []
    specs = [
        (0, "C3", "E4", "G4"),
        (1, "E3", "G3", "C4"),
        (2, "G3", "C4", "E4"),
        (5, "F3", "A3", "C4"),
        (6, "C4", "E4", "G4"),
        (7, "E4", "G4", "C5"),
        (8, "G4", "C5", "E5"),
    ]
    for onset, *pitches in specs:
        for p in pitches:
            events.append(note_event(p, onset, 1))
    records = build_slices(events)
    segments = arpeggio_segments(records)
    c_segments = [s for s in segments if s.triad.root_pc == 0 and s.count == 3]
    assert len(c_segments) >= 2
    pairs = corresponding_lines(records)
    assert len(pairs) >= 1
    pair = pairs[0]
    assert pair.same_pattern
    assert pair.octave_related
    assert pair.as_dict()["same_pattern"] is True