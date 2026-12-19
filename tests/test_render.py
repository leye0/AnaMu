"""Tests du rendu audio : synth, mixage, Score -> AudioBuffer."""

from __future__ import annotations

import numpy as np
import pytest

from anamu.contracts import Context
from anamu.core import Note, Score, Track
from anamu.core.audio import AudioBuffer, AudioFormat
from anamu.generation import MelodicComposer
from anamu.core import GenerationSpec
from anamu.render import (
    ScoreRenderer,
    SimpleSynth,
    adsr,
    oscillator,
    place_signal,
    render_note,
    soft_clip,
)


def _score() -> Score:
    track = Track(
        name="melody",
        events=(
            Note(60, 100, start_tick=0, duration_ticks=480),
            Note(64, 100, start_tick=480, duration_ticks=480),
            Note(67, 100, start_tick=960, duration_ticks=480),
        ),
    )
    return Score.empty(bpm=120.0).add_track(track)


# --------------------------------------------------------------------------- #
# Synth
# --------------------------------------------------------------------------- #

def test_adsr_envelope_shape():
    env = adsr(1000, sample_rate=1000, attack=0.1, decay=0.1, sustain=0.5, release=0.1)
    assert env.shape == (1000,)
    assert env[0] == pytest.approx(0.0)
    assert float(env.max()) <= 1.0 + 1e-6
    assert float(env[-1]) == pytest.approx(0.0)
    assert env[500] == pytest.approx(0.5, abs=0.05)


def test_oscillator_waveforms():
    for wf in ("sine", "saw", "square", "triangle"):
        sig = oscillator(440.0, 1000, 44100, waveform=wf)
        assert sig.shape == (1000,)
        assert np.all(np.isfinite(sig))
        assert np.max(np.abs(sig)) <= 1.0 + 1e-6
    with pytest.raises(ValueError):
        oscillator(440.0, 10, 44100, waveform="noise")


def test_render_note_amplitude_scales_with_velocity():
    soft = render_note(60, 20, 0.2, 8000)
    loud = render_note(60, 120, 0.2, 8000)
    assert float(np.max(np.abs(loud))) > float(np.max(np.abs(soft)))


# --------------------------------------------------------------------------- #
# Mixage
# --------------------------------------------------------------------------- #

def test_place_signal_and_soft_clip():
    target = np.zeros((100, 2), dtype=np.float32)
    sig = np.ones(50, dtype=np.float32)
    place_signal(target, sig, start_frame=10, gain=0.5, pan=0.0)
    assert target[10, 0] == pytest.approx(0.5 * np.cos(np.pi / 4), rel=1e-5)
    assert float(target.sum()) > 0.0

    clipped = soft_clip(np.array([10.0, -10.0], dtype=np.float32))
    assert np.all(np.abs(clipped) <= 1.0)


def test_place_signal_bounds():
    target = np.zeros((10, 1), dtype=np.float32)
    place_signal(target, np.ones(100, dtype=np.float32), 5)
    assert target.shape == (10, 1)
    place_signal(target, np.ones(5, dtype=np.float32), 100)
    place_signal(target, np.zeros(0, dtype=np.float32), 0)


# --------------------------------------------------------------------------- #
# Renderer
# --------------------------------------------------------------------------- #

def test_score_renderer_basic():
    score = _score()
    renderer = ScoreRenderer(sample_rate=22050)
    buf = renderer.render(score, Context())
    assert buf.n_channels == 2
    assert buf.sample_rate == 22050
    # 3 notes @0.5 s @120 bpm + marge
    assert buf.duration_seconds > 1.0
    assert buf.peak() <= 1.0 + 1e-6
    assert buf.rms() > 0.0


def test_score_renderer_is_deterministic():
    score = _score()
    renderer = ScoreRenderer(sample_rate=16000)
    a = renderer.render(score, Context())
    b = renderer.render(score, Context())
    assert np.allclose(a.samples, b.samples)


def test_score_renderer_mono_and_params():
    score = _score()
    renderer = ScoreRenderer(sample_rate=16000)
    ctx = Context(params={"channels": 1, "sample_rate": 8000, "normalize": False})
    buf = renderer.render(score, ctx)
    assert buf.n_channels == 1
    assert buf.sample_rate == 8000


def test_score_renderer_empty_score():
    buf = ScoreRenderer(sample_rate=8000).render(Score.empty(), Context())
    assert buf.n_frames == 0


def test_render_generated_score():
    spec = GenerationSpec(seed=99, length_beats=4.0, tempo_bpm=100.0)
    score = MelodicComposer().generate(spec)
    buf = ScoreRenderer(sample_rate=22050).render(score, Context())
    assert buf.n_frames > 0
    assert buf.rms() > 0.0
    # export WAV via IO
    import tempfile
    from pathlib import Path

    from anamu.io import read_wav, write_wav

    with tempfile.TemporaryDirectory() as td:
        p = Path(td) / "out.wav"
        write_wav(p, buf)
        back = read_wav(p)
        assert back.n_frames == buf.n_frames
        assert back.sample_rate == buf.sample_rate
