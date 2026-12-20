"""Estimation de tempo par autocorrelation de l'enveloppe d'onset."""

from __future__ import annotations

import numpy as np

from anamu_pipeline.analysis.dsp import HOP, N_FFT, onset_envelope, stft_magnitude, to_mono_f32
from anamu_pipeline.contracts.ports import Context, Media
from anamu_pipeline.core import AnalysisResult, Provenance, Score, TempoEstimate
from anamu_pipeline.core.audio import AudioBuffer

MIN_BPM = 40.0
MAX_BPM = 240.0
PRIOR_BPM = 120.0


def estimate_tempo_bpm(
    env: np.ndarray,
    sample_rate: int,
    hop: int = HOP,
    min_bpm: float = MIN_BPM,
    max_bpm: float = MAX_BPM,
) -> tuple[float, float]:
    """Retourne (bpm, confiance) a partir d'une enveloppe d'onset."""
    n = len(env)
    if n < 8:
        return PRIOR_BPM, 0.0
    x = env.astype(np.float64)
    x = x - x.mean()
    nfft = 1 << (2 * n - 1).bit_length()
    spec = np.fft.rfft(x, n=nfft)
    ac = np.fft.irfft(spec * np.conj(spec), n=nfft)[:n]
    if ac[0] <= 0:
        return PRIOR_BPM, 0.0
    ac = ac / ac[0]

    fps = sample_rate / hop
    lag_min = max(1, int(round(fps * 60.0 / max_bpm)))
    lag_max = min(n - 1, int(round(fps * 60.0 / min_bpm)))
    if lag_max <= lag_min:
        return PRIOR_BPM, 0.0

    segment = ac[lag_min : lag_max + 1]
    # biais log-normal vers 120 bpm (pratique MIR standard)
    lags = np.arange(lag_min, lag_max + 1, dtype=np.float64)
    bpms = 60.0 * fps / lags
    prior = np.exp(-0.5 * (np.log2(bpms / PRIOR_BPM) / 1.0) ** 2)
    scores = segment * prior
    best = int(np.argmax(scores))
    bpm = float(bpms[best])
    conf = float(np.clip(segment[best], 0.0, 1.0))
    return bpm, conf


class TempoAnalyzer:
    """Adaptateur `Analyzer` : estime le tempo (BPM) d'un signal ou d'un Score."""

    name = "tempo"
    version = "1.0.0"

    def analyze(self, input: Media, ctx: Context) -> AnalysisResult:
        prov = Provenance(self.name, self.version)
        if isinstance(input, Score):
            tps = [input.timemap.bpm_at_tick(0)]
            for ev in input.timemap.tempo_events:
                tps.append(float(ev.bpm))
            bpm = float(np.median(tps)) if tps else PRIOR_BPM
            return AnalysisResult().with_tempo(TempoEstimate(bpm=bpm, confidence=1.0, provenance=prov))

        if not isinstance(input, AudioBuffer):
            raise TypeError(f"entree non supportee: {type(input).__name__}")

        x = to_mono_f32(input)
        mag = stft_magnitude(x)
        env = onset_envelope(mag)
        bpm, conf = estimate_tempo_bpm(env, input.sample_rate)
        return AnalysisResult().with_tempo(TempoEstimate(bpm=bpm, confidence=conf, provenance=prov))
