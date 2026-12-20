"""Identités d'événements, réattaques et grille — tests H07.b."""

from fractions import Fraction

from anamu.sixfour.events import build_slices, group_figures, note_event
from anamu.sixfour.figures import parse_slice


def test_build_slices_distinguishes_reattack_and_held():
    events = [
        note_event("G3", 0, 2, voice="basse", event_id="b1"),
        note_event("C4", 0, 1, voice="soprano", event_id="s1"),
        note_event("E4", 0, 2, voice="alto", event_id="a1"),
        note_event("C4", 1, 1, voice="soprano", event_id="s2"),
    ]
    records = build_slices(events, beat=1)
    assert len(records) == 2
    first, second = records
    assert first.grid == 0
    assert second.grid == 1
    assert first.reattacks == frozenset(first.pitches)
    assert first.held == frozenset()
    assert second.reattacks == frozenset(
        p for p in second.pitches if p.full_name == "C4"
    )
    assert second.held == frozenset(
        p for p in second.pitches if p.full_name in {"G3", "E4"}
    )
    assert "b1" in first.event_ids and "s1" in first.event_ids
    assert "s2" in second.event_ids


def test_grid_position_uses_declared_beat():
    events = [
        note_event("G3", Fraction(1, 2), Fraction(1, 2)),
        note_event("C4", Fraction(1, 2), Fraction(1, 2)),
        note_event("E4", Fraction(1, 2), Fraction(1, 2)),
    ]
    records = build_slices(events, beat=Fraction(1, 2))
    assert records[0].grid == 1


def test_group_figures_groups_constant_bass_exact_slices():
    events = [
        note_event("G3", 0, 1, event_id="g0"),
        note_event("C4", 0, 1, event_id="c0"),
        note_event("E4", 0, 1, event_id="e0"),
        note_event("G3", 1, 1, event_id="g1"),
        note_event("C4", 1, 1, event_id="c1"),
        note_event("E4", 1, 1, event_id="e1"),
        note_event("C4", 2, 1, event_id="c2"),
        note_event("F4", 2, 1, event_id="f2"),
        note_event("A4", 2, 1, event_id="a2"),
    ]
    records = build_slices(events)
    groups = group_figures(records)
    assert len(groups) == 2
    first, second = groups
    assert first.count == 2
    assert first.bass.full_name == "G3"
    assert first.reattack_count == 6
    assert first.grid_positions == (0, 1)
    assert "g0" in first.identity and "e1" in first.identity
    assert second.count == 1
    assert second.triad_label == "5:majeure"


def test_group_figures_breaks_on_bass_change():
    events = [
        note_event("G3", 0, 1),
        note_event("C4", 0, 1),
        note_event("E4", 0, 1),
        note_event("A3", 1, 1),
        note_event("C4", 1, 1),
        note_event("E4", 1, 1),
    ]
    records = build_slices(events)
    groups = group_figures(records)
    assert len(groups) == 1
    assert groups[0].count == 1


def test_slice_record_exposes_figure():
    events = [note_event(p, 0, 1) for p in ("G3", "C4", "E4")]
    records = build_slices(events)
    assert records[0].figure is not None
    assert records[0].figure.triad.root_pc == 0
    assert records[0].as_dict()["bass"] == "G3"
