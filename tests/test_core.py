"""Tests du modele core : TimeMap, evenements, Score/Track, spec, resultats."""

from __future__ import annotations

import pytest

from anamu.core import (
    AnalysisResult,
    BeatGrid,
    ChordLabel,
    ControlChange,
    GenerationSpec,
    KeyEstimate,
    KeySignatureEvent,
    Marker,
    Note,
    Provenance,
    Score,
    Segment,
    TempoEstimate,
    TimeMap,
    TimeSignatureEvent,
    Track,
    tonic_to_pc,
)


# --------------------------------------------------------------------------- #
# TimeMap
# --------------------------------------------------------------------------- #

def test_timemap_constant_tick_seconds():
    tm = TimeMap.constant(bpm=120.0, ticks_per_beat=480)
    # 120 bpm => 0.5 s / battement
    assert tm.tick_to_seconds(0) == 0.0
    assert tm.tick_to_seconds(480) == pytest.approx(0.5)
    assert tm.tick_to_seconds(960) == pytest.approx(1.0)
    assert tm.seconds_to_tick(0.5) == 480
    assert tm.seconds_to_tick(1.0) == 960


def test_timemap_tempo_change_is_exact():
    tm = TimeMap.constant(bpm=120.0, ticks_per_beat=480).with_tempo(960, 60.0)
    # 0..960 ticks @120bpm = 1.0 s ; ensuite 60bpm => 1.0 s / battement
    assert tm.tick_to_seconds(960) == pytest.approx(1.0)
    assert tm.tick_to_seconds(1440) == pytest.approx(2.0)  # +1 beat @60bpm
    assert tm.seconds_to_tick(1.0) == 960
    assert tm.seconds_to_tick(2.0) == 1440
    assert tm.bpm_at_tick(0) == 120.0
    assert tm.bpm_at_tick(960) == 60.0


def test_timemap_tick_seconds_roundtrip():
    tm = TimeMap.constant(bpm=120.0, ticks_per_beat=480).with_tempo(480, 90.0)
    for tick in (0, 1, 100, 480, 1000, 5000):
        sec = tm.tick_to_seconds(tick)
        assert tm.seconds_to_tick(sec) == tick


def test_timemap_bar_beat():
    tm = TimeMap.constant(bpm=120.0, ticks_per_beat=480, numerator=4, denominator=4)
    assert tm.tick_to_bar_beat(0) == (0, 0.0)
    assert tm.tick_to_bar_beat(480) == (0, 1.0)
    assert tm.tick_to_bar_beat(1920) == (1, 0.0)
    assert tm.tick_to_bar_beat(1920 + 960) == (1, 2.0)


def test_timemap_meter_change_resets_bar():
    tm = TimeMap.constant(bpm=120.0, ticks_per_beat=480, numerator=4, denominator=4)
    tm = tm.with_meter(1920, 3, 4)
    assert tm.tick_to_bar_beat(1920) == (1, 0.0)
    # apres changement : barres de 3 beats
    assert tm.tick_to_bar_beat(1920 + 1440) == (2, 0.0)


def test_timemap_validation():
    with pytest.raises(ValueError):
        TimeMap(ticks_per_beat=0)
    with pytest.raises(ValueError):
        TimeMap.constant(bpm=0.0)
    with pytest.raises(ValueError):
        TimeMap.constant(numerator=0)


# --------------------------------------------------------------------------- #
# Evenements
# --------------------------------------------------------------------------- #

def test_note_valid_and_immutability():
    n = Note(pitch=60, velocity=100, start_tick=0, duration_ticks=240)
    assert n.end_tick == 240
    with pytest.raises(Exception):
        n.pitch = 61  # type: ignore[misc]


def test_note_validation():
    with pytest.raises(ValueError):
        Note(pitch=128, velocity=100, start_tick=0, duration_ticks=10)
    with pytest.raises(ValueError):
        Note(pitch=60, velocity=0, start_tick=0, duration_ticks=10)
    with pytest.raises(ValueError):
        Note(pitch=60, velocity=100, start_tick=-1, duration_ticks=10)
    with pytest.raises(ValueError):
        Note(pitch=60, velocity=100, start_tick=0, duration_ticks=0)


def test_other_events():
    cc = ControlChange(controller=7, value=64, tick=10)
    assert cc.controller == 7
    ts = TimeSignatureEvent(tick=0, numerator=3, denominator=4)
    assert ts.numerator == 3
    ks = KeySignatureEvent(tick=0, sharps=2, mode="minor")
    assert ks.sharps == 2
    mk = Marker(tick=100, text="Refrain")
    assert mk.text == "Refrain"
    with pytest.raises(ValueError):
        TimeSignatureEvent(tick=0, numerator=4, denominator=3)
    with pytest.raises(ValueError):
        KeySignatureEvent(tick=0, sharps=8)


# --------------------------------------------------------------------------- #
# Score / Track
# --------------------------------------------------------------------------- #

def test_track_sorts_events():
    t = Track(
        name="lead",
        events=(
            Note(64, 90, start_tick=240, duration_ticks=120),
            Note(60, 90, start_tick=0, duration_ticks=120),
            Marker(120, "x"),
        ),
    )
    ticks = [e.start_tick if isinstance(e, Note) else e.tick for e in t.events]
    assert ticks == sorted(ticks)
    assert len(t.notes) == 2
    assert t.last_tick == 360
    assert t.pitch_range == (60, 64)


def test_track_transpose():
    t = Track(events=(Note(60, 90, 0, 100), Marker(0, "m")))
    up = t.transpose(12)
    assert up.notes[0].pitch == 72
    with pytest.raises(ValueError):
        Track(events=(Note(127, 90, 0, 10),)).transpose(1)


def test_score_basics():
    s = (
        Score.empty(bpm=100.0)
        .add_track(Track(name="a", events=(Note(60, 100, 0, 480),)))
        .add_track(Track(name="b", events=(Note(48, 100, 0, 960),)))
        .with_metadata(title="test")
    )
    assert len(s) == 2
    assert s.last_tick == 960
    assert s.duration_seconds == pytest.approx(960 / 480 * 60 / 100)
    assert s.metadata["title"] == "test"
    assert len(s.all_notes) == 2
    assert s.ticks_per_beat == 480


# --------------------------------------------------------------------------- #
# AnalysisResult
# --------------------------------------------------------------------------- #

def test_analysis_result_and_dict():
    prov = Provenance("tempo-v1", "1.0.0")
    res = (
        AnalysisResult()
        .with_tempo(TempoEstimate(128.0, 0.9, prov))
        .with_key(KeyEstimate("A", "minor", 0.8, prov))
        .with_chords((ChordLabel(0, 480, "Am", 0.7),))
        .with_segments((Segment(0, 960, "A"),))
        .with_features({"rms": 0.1})
        .add_provenance(prov)
    )
    d = res.to_dict()
    assert d["tempo"]["bpm"] == 128.0
    assert d["key"]["tonic"] == "A"
    assert d["chords"][0]["symbol"] == "Am"
    assert d["features"]["rms"] == 0.1
    assert res.key.name == "A minor"

    with pytest.raises(ValueError):
        TempoEstimate(50.0, 1.5, prov)
    with pytest.raises(ValueError):
        ChordLabel(10, 10, "C", 0.5)
    with pytest.raises(ValueError):
        BeatGrid((2, 1), (), 0.5, prov)


# --------------------------------------------------------------------------- #
# GenerationSpec
# --------------------------------------------------------------------------- #

def test_generation_spec():
    spec = GenerationSpec(seed=42, length_beats=8.0, tonic="Db", mode="minor")
    assert spec.tonic == "C#"
    assert spec.tonic_pc == 1
    assert spec.total_ticks == 8 * 480
    assert spec.n_bars == 2
    d = spec.to_dict()
    assert d["seed"] == 42
    assert GenerationSpec.from_mapping(d) == spec


def test_generation_spec_validation():
    with pytest.raises(ValueError):
        GenerationSpec(seed=1, density=2.0)
    with pytest.raises(ValueError):
        GenerationSpec(seed=1, mode="bad")
    with pytest.raises(ValueError):
        GenerationSpec(seed=1, pitch_range=(90, 10))
    with pytest.raises(ValueError):
        GenerationSpec(seed=1, tempo_bpm=1000.0)
    assert tonic_to_pc("A") == 9
