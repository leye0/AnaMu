"""Suivi de battements (Ellis 2007 simplifie) + estimation de la phase de mesure."""

from __future__ import annotations

import numpy as np

from anamu_pipeline.analysis.dsp import HOP, onset_envelope, stft_magnitude, to_mono_f32
from anamu_pipeline.analysis.tempo import estimate_tempo_bpm
from anamu_pipeline.contracts.ports import Context, Media
from anamu_pipeline.core import AnalysisResult, BeatGrid, Provenance, Score, TempoEstimate
from anamu_pipeline.core.audio import AudioBuffer
from anamu_pipeline.core.timemap import TimeMap


def track_beats(
    env: np.ndarray,
    period_frames: float,
    alpha: float = 2.0,
) -> list[int]:
    """Retourne les indices de frames des battements (backtracking DP, Ellis).

    `env` est normalisee dans [0, 1] ; `alpha` est la penalite d'ecart de tempo
    exprimee en "battements d'energie" (Echelle adaptee a l'enveloppe [0, 1]).
    """
    n = len(env)
    if n == 0 or period_frames <= 0:
        return []
    lag_min = max(1, int(round(period_frames * 0.5)))
    lag_max = max(lag_min + 1, int(round(period_frames * 2.0)))
    lag_max = min(lag_max, n - 1)
    if lag_max <= lag_min:
        return [0] if n else []

    c = env.astype(np.float64)
    delta = np.full(n, -np.inf, dtype=np.float64)
    psi = np.arange(n, dtype=np.int32)
    delta[0] = c[0]

    lags = np.arange(lag_min, lag_max + 1)
    log_pen = alpha * np.abs(np.log2(lags / period_frames))

    for t in range(1, n):
        prev = t - lags
        ok = prev >= 0
        if not ok.any():
            delta[t] = c[t]
            continue
        scores = delta[prev[ok]] - log_pen[ok]
        best_local = int(np.argmax(scores))
        best_lag = int(lags[ok][best_local])
        delta[t] = c[t] + float(scores[best_local])
        psi[t] = t - best_lag

    # on termine la chaine sur une fin de piste solide
    start_window = max(0, n - lag_max - 1)
    t = start_window + int(np.argmax(delta[start_window:]))
    if not np.isfinite(delta[t]):
        t = int(np.argmax(delta))

    beats: list[int] = []
    seen: set[int] = set()
    while True:
        if t in seen:
            break
        seen.add(t)
        beats.append(t)
        nxt = int(psi[t])
        if nxt >= t or t == 0:
            break
        t = nxt
    beats.reverse()
    out: list[int] = []
    for b in beats:
        if not out or b > out[-1]:
            out.append(b)
    return out


def choose_downbeat_phase(
    env: np.ndarray,
    beat_frames: list[int],
    numerator: int,
) -> int:
    """Choisit la phase (0..numerator-1) qui maximise l'energie d'attaque."""
    if not beat_frames or numerator <= 1:
        return 0
    n = len(env)
    best_phase = 0
    best_score = -1.0
    for phase in range(numerator):
        idxs = [beat_frames[i] for i in range(phase, len(beat_frames), numerator)]
        idxs = [i for i in idxs if 0 <= i < n]
        score = float(env[idxs].sum()) if idxs else -1.0
        if score > best_score:
            best_score = score
            best_phase = phase
    return best_phase


class BeatAnalyzer:
    """Adaptateur `Analyzer` : grille de battements + downbeats."""

    name = "beats"
    version = "1.0.0"

    def analyze(self, input: Media, ctx: Context) -> AnalysisResult:
        prov = Provenance(self.name, self.version)
        if isinstance(input, Score):
            return self._from_score(input, prov)

        if not isinstance(input, AudioBuffer):
            raise TypeError(f"entree non supportee: {type(input).__name__}")

        x = to_mono_f32(input)
        mag = stft_magnitude(x)
        env = onset_envelope(mag)
        bpm, conf = estimate_tempo_bpm(env, input.sample_rate)
        fps = input.sample_rate / HOP
        period = fps * 60.0 / bpm
        frames = track_beats(env, period)

        timemap: TimeMap | None = ctx.timemap
        if timemap is None:
            timemap = TimeMap.constant(bpm=bpm, ticks_per_beat=480)
        seconds_per_frame = HOP / input.sample_rate
        beats_tick = tuple(timemap.seconds_to_tick(f * seconds_per_frame) for f in frames)

        meter = timemap.meter_at_tick(0)
        phase = choose_downbeat_phase(env, frames, meter.numerator)
        downs = tuple(beats_tick[i] for i in range(phase, len(beats_tick), meter.numerator))

        res = AnalysisResult().with_beats(
            BeatGrid(beats_tick=beats_tick, downbeats_tick=downs, confidence=conf, provenance=prov)
        )
        return res.with_tempo(TempoEstimate(bpm=bpm, confidence=conf, provenance=prov))

    def _from_score(self, score: Score, prov: Provenance) -> AnalysisResult:
        tpb = score.timemap.ticks_per_beat
        last = score.last_tick
        meter = score.timemap.meter_at_tick(0)
        beats = tuple(range(0, last + 1, tpb))
        downs = tuple(beats[i] for i in range(0, len(beats), meter.numerator))
        return AnalysisResult().with_beats(
            BeatGrid(beats_tick=beats, downbeats_tick=downs, confidence=1.0, provenance=prov)
        )
