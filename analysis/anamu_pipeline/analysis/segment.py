"""Segmentation structurelle par courbe de nouveaute chroma."""

from __future__ import annotations

import numpy as np

from anamu_pipeline.analysis.dsp import HOP, chroma_from_magnitude, stft_magnitude, to_mono_f32
from anamu_pipeline.contracts.ports import Context, Media
from anamu_pipeline.core import AnalysisResult, Provenance, Score, Segment
from anamu_pipeline.core.audio import AudioBuffer

NOVELTY_THRESHOLD = 0.22
SMOOTH = 9
MIN_SEGMENT_FRAMES = 12


def novelty_curve(chroma: np.ndarray, smooth: int = SMOOTH) -> np.ndarray:
    """Courbe de nouveaute : somme des hausses de distance chroma consecutive."""
    if chroma.shape[0] < 2:
        return np.zeros(max(chroma.shape[0], 0), dtype=np.float64)
    dist = np.linalg.norm(np.diff(chroma, axis=0), axis=1)
    curve = np.concatenate([[0.0], dist])
    if smooth > 1 and curve.size >= smooth:
        kernel = np.ones(smooth, dtype=np.float64) / smooth
        curve = np.convolve(curve, kernel, mode="same")
    peak = curve.max()
    if peak > 0:
        curve = curve / peak
    return curve


def find_boundaries(
    curve: np.ndarray,
    threshold: float = NOVELTY_THRESHOLD,
    min_gap: int = MIN_SEGMENT_FRAMES,
) -> list[int]:
    """Indices de pics locaux au-dessus du seuil (bornes de segments)."""
    bounds: list[int] = []
    n = len(curve)
    for i in range(1, n - 1):
        if curve[i] >= threshold and curve[i] >= curve[i - 1] and curve[i] >= curve[i + 1]:
            if not bounds or i - bounds[-1] >= min_gap:
                bounds.append(i)
    return bounds


class SegmentAnalyzer:
    """Adaptateur `Analyzer` : decoupage en sections A/B/C ..."""

    name = "segments"
    version = "1.0.0"

    def analyze(self, input: Media, ctx: Context) -> AnalysisResult:
        prov = Provenance(self.name, self.version)
        if isinstance(input, Score):
            return self._from_score(input)
        if not isinstance(input, AudioBuffer):
            raise TypeError(f"entree non supportee: {type(input).__name__}")

        x = to_mono_f32(input)
        mag = stft_magnitude(x)
        chroma = chroma_from_magnitude(mag, sample_rate=input.sample_rate)
        curve = novelty_curve(chroma)
        bounds = find_boundaries(curve)
        seconds_per_frame = HOP / input.sample_rate
        timemap = ctx.timemap

        n_frames = chroma.shape[0]
        points = [0, *bounds, max(n_frames - 1, 0)]
        labels: list[Segment] = []
        alphabet = "ABCDEFGHIJKLMNOPQRSTUVWXYZ"
        for i in range(len(points) - 1):
            start_f, end_f = points[i], points[i + 1]
            if end_f <= start_f:
                continue
            start_t = start_f * seconds_per_frame
            end_t = (end_f + 1) * seconds_per_frame
            if timemap is not None:
                start_tick = timemap.seconds_to_tick(start_t)
                end_tick = timemap.seconds_to_tick(end_t)
            else:
                start_tick = int(round(start_t * 2.0 * 480))
                end_tick = int(round(end_t * 2.0 * 480))
            if end_tick <= start_tick:
                end_tick = start_tick + 1
            labels.append(
                Segment(
                    start_tick=start_tick,
                    end_tick=end_tick,
                    label=alphabet[i % len(alphabet)],
                )
            )
        return AnalysisResult().add_provenance(prov).with_segments(tuple(labels))

    def _from_score(self, score: Score) -> AnalysisResult:
        if not score.tracks:
            return AnalysisResult()
        last = score.last_tick
        labels = (
            Segment(start_tick=0, end_tick=max(1, last), label="A"),
        )
        return AnalysisResult().with_segments(labels)
