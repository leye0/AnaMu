"""Etiquetage d'accords par appariement de gabarits chroma par battement."""

from __future__ import annotations

import numpy as np

from anamu_pipeline.analysis.dsp import HOP, N_FFT, chroma_from_magnitude, stft_magnitude, to_mono_f32
from anamu_pipeline.analysis.tempo import estimate_tempo_bpm
from anamu_pipeline.contracts.ports import Context, Media
from anamu_pipeline.core import AnalysisResult, ChordLabel, Provenance, Score
from anamu_pipeline.core.audio import AudioBuffer

TONICS = ("C", "C#", "D", "D#", "E", "F", "F#", "G", "G#", "A", "A#", "B")

_TEMPLATES: dict[str, tuple[int, ...]] = {
    "maj": (1, 0, 0, 0, 1, 0, 0, 1, 0, 0, 0, 0),
    "min": (1, 0, 0, 1, 0, 0, 0, 1, 0, 0, 0, 0),
    "7": (1, 0, 0, 0, 1, 0, 0, 1, 0, 0, 1, 0),
    "maj7": (1, 0, 0, 0, 1, 0, 0, 1, 0, 0, 0, 1),
    "min7": (1, 0, 0, 1, 0, 0, 0, 1, 0, 0, 1, 0),
    "sus4": (1, 0, 0, 0, 0, 1, 0, 1, 0, 0, 0, 0),
    "dim": (1, 0, 0, 1, 0, 0, 1, 0, 0, 0, 0, 0),
    "aug": (1, 0, 0, 0, 1, 0, 0, 0, 1, 0, 0, 0),
}
_SUFFIX = {"maj": "", "min": "m", "7": "7", "maj7": "maj7", "min7": "m7", "sus4": "sus4",
           "dim": "dim", "aug": "aug"}


def _build_bank() -> list[tuple[str, np.ndarray]]:
    bank: list[tuple[str, np.ndarray]] = []
    for root in range(12):
        for kind, tmpl in _TEMPLATES.items():
            vec = np.zeros(12, dtype=np.float64)
            for i, v in enumerate(tmpl):
                vec[(root + i) % 12] = v
            norm = np.linalg.norm(vec)
            if norm > 0:
                vec = vec / norm
            bank.append((f"{TONICS[root]}{_SUFFIX[kind]}", vec))
    return bank


_CHORD_BANK = _build_bank()


def match_chord(chroma_vec: np.ndarray, min_score: float = 0.55) -> tuple[str, float]:
    """Retourne (symbole, score) ou ('N', 0.0) si rien de convaincant."""
    best_name, best_score = "N", -1.0
    for name, vec in _CHORD_BANK:
        score = float(np.dot(chroma_vec, vec))
        if score > best_score:
            best_score = score
            best_name = name
    if best_score < min_score:
        return "N", 0.0
    return best_name, float(np.clip(best_score, 0.0, 1.0))


class ChordAnalyzer:
    """Adaptateur `Analyzer` : sequence d'accords par fenetre de battement."""

    name = "chords"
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
        if chroma.shape[0] == 0:
            return AnalysisResult()

        bpm, _ = estimate_tempo_bpm(
            np.maximum(np.diff(mag, axis=0, prepend=mag[:1]), 0.0).sum(axis=1),
            input.sample_rate,
        )
        fps = input.sample_rate / HOP
        hop_beats = max(1, int(round(fps * 60.0 / bpm)))
        timemap = ctx.timemap
        seconds_per_frame = HOP / input.sample_rate

        labels: list[ChordLabel] = []
        prev_symbol = None
        seg_start = 0
        for i in range(0, chroma.shape[0], hop_beats):
            window = chroma[i : i + hop_beats]
            symbol, conf = match_chord(window.mean(axis=0))
            if prev_symbol is not None and symbol != prev_symbol:
                start_t = seg_start * seconds_per_frame
                end_t = i * seconds_per_frame
                start_tick = (
                    timemap.seconds_to_tick(start_t) if timemap else int(round(start_t * bpm / 60 * 480))
                )
                end_tick = (
                    timemap.seconds_to_tick(end_t) if timemap else int(round(end_t * bpm / 60 * 480))
                )
                if end_tick > start_tick and prev_symbol != "N":
                    labels.append(
                        ChordLabel(
                            start_tick=start_tick,
                            end_tick=end_tick,
                            symbol=prev_symbol,
                            confidence=conf,
                        )
                    )
                seg_start = i
            if symbol != prev_symbol:
                seg_start = i
                prev_symbol = symbol

        if prev_symbol and prev_symbol != "N":
            start_t = seg_start * seconds_per_frame
            end_t = chroma.shape[0] * seconds_per_frame
            start_tick = timemap.seconds_to_tick(start_t) if timemap else int(round(start_t * bpm / 60 * 480))
            end_tick = timemap.seconds_to_tick(end_t) if timemap else int(round(end_t * bpm / 60 * 480))
            if end_tick > start_tick:
                labels.append(
                    ChordLabel(start_tick=start_tick, end_tick=end_tick, symbol=prev_symbol, confidence=conf)
                )

        return AnalysisResult().add_provenance(prov).with_chords(tuple(labels))

    def _from_score(self, score: Score) -> AnalysisResult:
        labels: list[ChordLabel] = []
        for track in score.tracks:
            notes = track.notes
            if not notes:
                continue
            start = min(n.start_tick for n in notes)
            end = max(n.end_tick for n in notes)
            chroma = np.zeros(12, dtype=np.float64)
            for n in notes:
                chroma[n.pitch % 12] += n.duration_ticks
            norm = np.linalg.norm(chroma)
            if norm > 0:
                chroma = chroma / norm
            symbol, conf = match_chord(chroma)
            if symbol != "N":
                labels.append(ChordLabel(start_tick=start, end_tick=end, symbol=symbol, confidence=conf))
        return AnalysisResult().with_chords(tuple(labels))
