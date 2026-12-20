"""Detection de tonalite par correlation de profils Krumhansl-Schmuckler."""

from __future__ import annotations

import numpy as np

from anamu_pipeline.analysis.dsp import chroma_from_magnitude, stft_magnitude, to_mono_f32
from anamu_pipeline.contracts.ports import Context, Media
from anamu_pipeline.core import AnalysisResult, KeyEstimate, Provenance, Score
from anamu_pipeline.core.audio import AudioBuffer

TONICS = ("C", "C#", "D", "D#", "E", "F", "F#", "G", "G#", "A", "A#", "B")

MAJOR_PROFILE = np.array(
    [6.35, 2.23, 3.48, 2.33, 4.38, 4.09, 2.52, 5.19, 2.39, 3.66, 2.29, 2.88],
    dtype=np.float64,
)
MINOR_PROFILE = np.array(
    [6.33, 2.68, 3.52, 5.38, 2.60, 3.53, 2.54, 4.75, 3.98, 2.69, 3.34, 3.17],
    dtype=np.float64,
)


def _pearson(a: np.ndarray, b: np.ndarray) -> float:
    if a.size == 0 or b.size == 0:
        return 0.0
    am = a - a.mean()
    bm = b - b.mean()
    denom = float(np.linalg.norm(am) * np.linalg.norm(bm))
    if denom <= 0:
        return 0.0
    return float(np.dot(am, bm) / denom)


def estimate_key(chroma_mean: np.ndarray) -> tuple[str, str, float]:
    """Retourne (tonic, mode, confiance) a partir d'un vecteur chroma moyen (12)."""
    best = ("C", "major", -1.0)
    for mode, profile in (("major", MAJOR_PROFILE), ("minor", MINOR_PROFILE)):
        for root in range(12):
            rotated = np.roll(profile, root)
            score = _pearson(chroma_mean, rotated)
            if score > best[2]:
                best = (TONICS[root], mode, score)
    tonic, mode, score = best
    conf = float(np.clip((score + 1.0) / 2.0, 0.0, 1.0))
    return tonic, mode, conf


class KeyAnalyzer:
    """Adaptateur `Analyzer` : tonalite (tonic + mode)."""

    name = "key"
    version = "1.0.0"

    def analyze(self, input: Media, ctx: Context) -> AnalysisResult:
        prov = Provenance(self.name, self.version)
        if isinstance(input, Score):
            return self._from_score(input, prov)
        if not isinstance(input, AudioBuffer):
            raise TypeError(f"entree non supportee: {type(input).__name__}")

        x = to_mono_f32(input)
        mag = stft_magnitude(x)
        chroma = chroma_from_magnitude(mag, sample_rate=input.sample_rate)
        if chroma.shape[0] == 0:
            tonic, mode, conf = "C", "major", 0.0
        else:
            tonic, mode, conf = estimate_key(chroma.mean(axis=0))
        return AnalysisResult().with_key(
            KeyEstimate(tonic=tonic, mode=mode, confidence=conf, provenance=prov)
        )

    def _from_score(self, score: Score, prov: Provenance) -> AnalysisResult:
        counts = np.zeros(12, dtype=np.float64)
        for n in score.all_notes:
            counts[n.pitch % 12] += n.duration_ticks * n.velocity
        if counts.sum() <= 0:
            tonic, mode, conf = "C", "major", 0.0
        else:
            tonic, mode, conf = estimate_key(counts)
        return AnalysisResult().with_key(
            KeyEstimate(tonic=tonic, mode=mode, confidence=conf, provenance=prov)
        )
