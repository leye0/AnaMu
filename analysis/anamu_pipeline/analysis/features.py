"""Features audio de bas niveau (RMS, ZCR, centroides spectraux)."""

from __future__ import annotations

import numpy as np

from anamu_pipeline.analysis.dsp import (
    N_FFT,
    rms_envelope,
    spectral_centroid,
    stft_magnitude,
    to_mono_f32,
    zero_crossing_rate,
)
from anamu_pipeline.contracts.ports import Context, Media
from anamu_pipeline.core import AnalysisResult, Provenance, Score
from anamu_pipeline.core.audio import AudioBuffer


def compute_features(x: np.ndarray, sample_rate: int) -> dict[str, float]:
    if x.size == 0:
        return {
            "rms": 0.0,
            "zcr": 0.0,
            "spectral_centroid": 0.0,
            "duration_seconds": 0.0,
            "n_frames": 0.0,
        }
    mag = stft_magnitude(x)
    rms = rms_envelope(x)
    zcr = zero_crossing_rate(x)
    cent = spectral_centroid(mag, sample_rate=sample_rate, n_fft=N_FFT)
    return {
        "rms": float(np.mean(rms)) if rms.size else 0.0,
        "rms_peak": float(np.max(rms)) if rms.size else 0.0,
        "zcr": float(np.mean(zcr)) if zcr.size else 0.0,
        "spectral_centroid": float(np.mean(cent)) if cent.size else 0.0,
        "duration_seconds": float(x.size / sample_rate) if sample_rate else 0.0,
        "n_frames": float(mag.shape[0]),
    }


class FeatureAnalyzer:
    """Adaptateur `Analyzer` : features numeriques dans AnalysisResult.features."""

    name = "features"
    version = "1.0.0"

    def analyze(self, input: Media, ctx: Context) -> AnalysisResult:
        prov = Provenance(self.name, self.version)
        if isinstance(input, Score):
            feats = {
                "n_notes": float(len(input.all_notes)),
                "n_tracks": float(len(input.tracks)),
                "duration_seconds": float(input.duration_seconds),
                "n_events": float(sum(len(t) for t in input.tracks)),
            }
            return AnalysisResult().add_provenance(prov).with_features(feats)

        if not isinstance(input, AudioBuffer):
            raise TypeError(f"entree non supportee: {type(input).__name__}")

        x = to_mono_f32(input)
        feats = compute_features(x, input.sample_rate)
        return AnalysisResult().add_provenance(prov).with_features(feats)
