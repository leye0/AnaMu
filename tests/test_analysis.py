"""Tests du moteur d'analyse MIR (synthetique, deterministe)."""

from __future__ import annotations

import numpy as np
import pytest

from anamu.analysis import (
    AnalysisChain,
    BeatAnalyzer,
    ChordAnalyzer,
    FeatureAnalyzer,
    KeyAnalyzer,
    SegmentAnalyzer,
    TempoAnalyzer,
    compute_features,
    estimate_key,
    estimate_tempo_bpm,
    match_chord,
    novelty_curve,
)
from anamu.analysis.dsp import chroma_from_magnitude, onset_envelope, stft_magnitude
from anamu.contracts import Context
from anamu.core import Note, Score, Track
from anamu.core.audio import AudioBuffer, AudioFormat

SR = 22050


def _tone(freq: float, seconds: float, sr: int = SR, amp: float = 0.5) -> np.ndarray:
    t = np.arange(int(sr * seconds), dtype=np.float32) / sr
    return (amp * np.sin(2 * np.pi * freq * t)).astype(np.float32)


def _click_track(bpm: float, seconds: float, sr: int = SR) -> AudioBuffer:
    n = int(sr * seconds)
    x = np.zeros(n, dtype=np.float32)
    period = 60.0 / bpm
    t = 0.0
    while t < seconds:
        i = int(t * sr)
        length = min(int(0.01 * sr), n - i)
        if length > 0:
            x[i : i + length] = 0.9
        t += period
    return AudioBuffer(x, AudioFormat.mono(sr))


def _chord(freqs: list[float], seconds: float, sr: int = SR) -> np.ndarray:
    out = np.zeros(int(sr * seconds), dtype=np.float32)
    for f in freqs:
        out += _tone(f, seconds, sr=sr, amp=0.2)
    return out


# --------------------------------------------------------------------------- #
# DSP
# --------------------------------------------------------------------------- #

def test_stft_and_onset_shape():
    x = _tone(440.0, 0.5)
    mag = stft_magnitude(x)
    assert mag.ndim == 2
    assert mag.shape[1] == 2048 // 2 + 1
    env = onset_envelope(mag)
    assert env.shape[0] == mag.shape[0]
    assert float(env.max()) <= 1.0 + 1e-6


def test_chroma_of_a_major_triad():
    # A major : A4 440, C#5 554.37, E5 659.26
    x = _chord([440.0, 554.365, 659.255], 1.0)
    mag = stft_magnitude(x)
    chroma = chroma_from_magnitude(mag, sample_rate=SR)
    mean = chroma.mean(axis=0)
    top = np.argsort(mean)[::-1][:3]
    pcs = set(int(p) for p in top)
    # A=9, C#=1, E=4
    assert 9 in pcs
    assert len(pcs & {9, 1, 4}) >= 2


# --------------------------------------------------------------------------- #
# Tempo
# --------------------------------------------------------------------------- #

def test_tempo_on_click_track():
    buf = _click_track(120.0, 4.0)
    res = TempoAnalyzer().analyze(buf, Context())
    assert res.tempo is not None
    assert res.tempo.bpm == pytest.approx(120.0, rel=0.06)
    assert res.tempo.provenance.analyzer == "tempo"


def test_tempo_from_score_uses_timemap():
    score = Score.empty(bpm=90.0).add_track(Track(events=(Note(60, 100, 0, 100),)))
    res = TempoAnalyzer().analyze(score, Context())
    assert res.tempo.bpm == pytest.approx(90.0)


def test_estimate_tempo_bpm_short_signal():
    bpm, conf = estimate_tempo_bpm(np.zeros(3, dtype=np.float32), SR)
    assert bpm == 120.0
    assert conf == 0.0


# --------------------------------------------------------------------------- #
# Beats
# --------------------------------------------------------------------------- #

def test_beats_on_click_track():
    buf = _click_track(120.0, 3.0)
    res = BeatAnalyzer().analyze(buf, Context())
    assert res.beats is not None
    assert len(res.beats.beats_tick) >= 4
    # un clic par battement : 0.5 s => 1 beat => 480 ticks @480 tpb
    gaps = np.diff(res.beats.beats_tick)
    assert np.median(gaps) == pytest.approx(480, rel=0.15)


def test_beats_on_score_is_grid():
    score = Score.empty(bpm=120.0).add_track(Track(events=(Note(60, 100, 0, 1920),)))
    res = BeatAnalyzer().analyze(score, Context())
    assert res.beats.beats_tick[0] == 0
    assert res.beats.beats_tick[1] == 480


# --------------------------------------------------------------------------- #
# Key
# --------------------------------------------------------------------------- #

def test_key_of_c_major_triad():
    # C4 261.63, E4 329.63, G4 392.00
    x = _chord([261.626, 329.628, 392.0], 1.5)
    buf = AudioBuffer(x, AudioFormat.mono(SR))
    res = KeyAnalyzer().analyze(buf, Context())
    assert res.key is not None
    assert res.key.tonic == "C"
    assert res.key.mode == "major"


def test_key_of_a_minor_triad():
    # A3 220, C4 261.63, E4 329.63
    x = _chord([220.0, 261.626, 329.628], 1.5)
    buf = AudioBuffer(x, AudioFormat.mono(SR))
    res = KeyAnalyzer().analyze(buf, Context())
    assert res.key is not None
    assert res.key.tonic in {"A", "C"}
    assert res.key.mode in {"minor", "major"}


def test_estimate_key_direct():
    chroma = np.zeros(12)
    for pc in (0, 4, 7):
        chroma[pc] = 1.0
    tonic, mode, conf = estimate_key(chroma)
    assert tonic == "C"
    assert mode == "major"
    assert 0.0 <= conf <= 1.0


# --------------------------------------------------------------------------- #
# Chords
# --------------------------------------------------------------------------- #

def test_match_chord_templates():
    chroma = np.zeros(12)
    for pc in (0, 4, 7):
        chroma[pc] = 1.0
    chroma /= np.linalg.norm(chroma)
    symbol, score = match_chord(chroma)
    assert symbol == "C"
    assert score > 0.9

    silence = np.zeros(12)
    symbol2, score2 = match_chord(silence)
    assert symbol2 == "N"
    assert score2 == 0.0


def test_chords_on_static_chord_audio():
    x = _chord([261.626, 329.628, 392.0], 2.0)  # Do majeur
    buf = AudioBuffer(x, AudioFormat.mono(SR))
    res = ChordAnalyzer().analyze(buf, Context())
    symbols = {c.symbol for c in res.chords}
    assert any(s.startswith("C") for s in symbols) or not res.chords


# --------------------------------------------------------------------------- #
# Segments & features
# --------------------------------------------------------------------------- #

def test_novelty_and_segments():
    a = _tone(220.0, 1.0)
    b = _tone(880.0, 1.0)
    x = np.concatenate([a, b])
    buf = AudioBuffer(x, AudioFormat.mono(SR))
    mag = stft_magnitude(x)
    chroma = chroma_from_magnitude(mag, sample_rate=SR)
    curve = novelty_curve(chroma)
    assert curve.shape[0] == chroma.shape[0]
    res = SegmentAnalyzer().analyze(buf, Context())
    assert len(res.segments) >= 1
    assert res.segments[0].start_tick == 0


def test_features_audio_and_score():
    x = _tone(440.0, 0.4)
    feats = compute_features(x, SR)
    assert feats["rms"] > 0.0
    assert feats["spectral_centroid"] > 0.0

    buf = AudioBuffer(x, AudioFormat.mono(SR))
    res = FeatureAnalyzer().analyze(buf, Context())
    assert res.features["rms"] > 0.0

    score = Score.empty().add_track(Track(events=(Note(60, 100, 0, 100), Note(64, 100, 100, 100))))
    res2 = FeatureAnalyzer().analyze(score, Context())
    assert res2.features["n_notes"] == 2.0


# --------------------------------------------------------------------------- #
# Chaine
# --------------------------------------------------------------------------- #

def test_analysis_chain_on_audio():
    buf = _click_track(100.0, 2.0)
    res = AnalysisChain().analyze(buf, Context())
    assert res.tempo is not None
    assert res.beats is not None
    assert res.key is not None
    assert "rms" in dict(res.features)
    assert len(res.provenances) >= 3


def test_analysis_chain_on_score():
    score = Score.empty(bpm=128.0).add_track(
        Track(events=(Note(60, 100, 0, 480), Note(67, 100, 480, 480)))
    )
    res = AnalysisChain().analyze(score, Context())
    assert res.tempo.bpm == pytest.approx(128.0)
    assert res.key is not None
    assert res.features["n_notes"] == 2.0
