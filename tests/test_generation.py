"""Tests de la generation : determinisme, harmonie, rythme, regles."""

from __future__ import annotations

import random

import pytest

from anamu.contracts import Context
from anamu.core import GenerationSpec, Note
from anamu.generation import (
    MarkovMelodyModel,
    MelodicComposer,
    RandomComposer,
    RuleSet,
    build_rhythm,
    degrees_to_pitches,
    fix_leaps,
    parse_chord_symbol,
    resolve_progression,
    scale_pitches,
)


def _spec(seed: int = 42, **kw) -> GenerationSpec:
    base = dict(seed=seed, length_beats=8.0, tempo_bpm=120.0, tonic="C", mode="major")
    base.update(kw)
    return GenerationSpec(**base)


# --------------------------------------------------------------------------- #
# Harmonie
# --------------------------------------------------------------------------- #

def test_parse_chord_symbols():
    assert parse_chord_symbol("C", "C", "major").symbol == "C"
    assert parse_chord_symbol("Am", "C", "major").symbol == "Am"
    assert parse_chord_symbol("F#m7", "C", "major").symbol == "F#m7"
    iv = parse_chord_symbol("IV", "C", "major")
    assert iv.root == 5  # F
    v7 = parse_chord_symbol("V7", "C", "major")
    assert v7.root == 7  # G
    assert v7.kind == "7"
    ii = parse_chord_symbol("ii", "C", "major")
    assert ii.root == 2 and ii.kind == "m"
    with pytest.raises(ValueError):
        parse_chord_symbol("XYZ", "C", "major")


def test_resolve_progression_covers_bars():
    spec = _spec(length_beats=8.0, time_signature=(4, 4), chord_progression=("I", "V", "vi", "IV"))
    chords = resolve_progression(spec)
    assert len(chords) == 2  # 8 beats / 4 = 2 barres
    assert chords[0].symbol == "C"
    assert chords[1].symbol == "G"


def test_scale_pitches():
    pitches = scale_pitches("C", "major", lo=60, hi=72)
    assert 60 in pitches and 61 not in pitches and 64 in pitches and 72 in pitches


# --------------------------------------------------------------------------- #
# Markov & rythme
# --------------------------------------------------------------------------- #

def test_markov_default_is_deterministic():
    model = MarkovMelodyModel.default(n_states=15)
    a = model.generate(20, start=7, rng=random.Random(1))
    b = model.generate(20, start=7, rng=random.Random(1))
    assert a == b
    assert all(0 <= d < 15 for d in a)


def test_markov_train_learns_transitions():
    corpus = [[0, 1, 2, 3], [0, 1, 2, 3], [0, 1, 2, 3]]
    model = MarkovMelodyModel.train(corpus, n_states=5, smoothing=0.1)
    # depuis 2, le successeur 3 doit dominer
    nxt = [model.next_state(2, random.Random(i)) for i in range(50)]
    assert nxt.count(3) > 30


def test_degrees_to_pitches_respects_scale():
    pitches = degrees_to_pitches([0, 1, 2, 7], "C", "major", center=67)
    assert pitches[0] % 12 == 0
    assert pitches[1] % 12 == 2
    assert pitches[3] % 12 == 0  # octave superieure


def test_build_rhythm_covers_and_quantizes():
    rng = random.Random(0)
    rhythm = build_rhythm(4.0, rng, density=0.5, grid=0.25)
    assert rhythm[0][0] == 0.0
    total = sum(d for _, d in rhythm)
    assert total == pytest.approx(4.0, abs=0.25)
    for off, dur in rhythm:
        assert off % 0.25 == 0
        assert dur > 0


# --------------------------------------------------------------------------- #
# Regles
# --------------------------------------------------------------------------- #

def test_fix_leaps_and_ruleset():
    pitches = fix_leaps([60, 90, 30, 61], lo=48, hi=84, max_leap=12)
    assert all(48 <= p <= 84 for p in pitches)
    for a, b in zip(pitches, pitches[1:]):
        assert abs(b - a) <= 12
    rules = RuleSet(avoid_repeats=True)
    out = rules.post_process([60, 60, 60], lo=48, hi=84)
    assert out[0] != out[1]


# --------------------------------------------------------------------------- #
# Compositeurs
# --------------------------------------------------------------------------- #

def test_melodic_composer_deterministic():
    spec = _spec(seed=7)
    composer = MelodicComposer()
    a = composer.generate(spec)
    b = composer.generate(spec)
    assert a.all_notes == b.all_notes
    assert len(a.tracks) == 3
    assert [t.name for t in a.tracks] == ["harmony", "melody", "bass"]
    assert a.metadata["seed"] == 7
    # chaque note dans le registre
    for n in a.all_notes:
        assert 0 <= n.pitch <= 127
        assert n.duration_ticks > 0


def test_melodic_composer_seed_changes_output():
    composer = MelodicComposer()
    a = composer.generate(_spec(seed=1))
    b = composer.generate(_spec(seed=2))
    assert a.all_notes != b.all_notes


def test_melodic_composer_respects_length():
    spec = _spec(seed=3, length_beats=16.0)
    score = MelodicComposer().generate(spec)
    assert score.last_tick <= spec.total_ticks + spec.ticks_per_beat
    assert score.duration_seconds > 0


def test_random_composer():
    spec = _spec(seed=5, length_beats=4.0)
    score = RandomComposer().generate(spec, Context.seeded(5))
    assert len(score.tracks) == 1
    assert len(score.all_notes) > 0
    again = RandomComposer().generate(spec, Context.seeded(5))
    assert again.all_notes == score.all_notes
