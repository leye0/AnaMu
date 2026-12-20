"""Rendu symbolique -> audio : Score + synth -> AudioBuffer."""

from __future__ import annotations

import numpy as np

from anamu_pipeline.contracts.ports import Context
from anamu_pipeline.core import Note, Score
from anamu_pipeline.core.audio import AudioBuffer, AudioFormat
from anamu_pipeline.core.timemap import TimeMap
from anamu_pipeline.render.mixer import place_signal, soft_clip
from anamu_pipeline.render.synth import SimpleSynth, Waveform

DEFAULT_SAMPLE_RATE = 44100
DEFAULT_WAVEFORM: Waveform = "triangle"

_TRACK_GAIN = {
    "melody": 1.0,
    "harmony": 0.55,
    "bass": 0.8,
}


class ScoreRenderer:
    """Adaptateur `Renderer` : synthetise un Score en AudioBuffer."""

    name = "score-renderer"
    version = "1.0.0"

    def __init__(
        self,
        synth: SimpleSynth | None = None,
        sample_rate: int = DEFAULT_SAMPLE_RATE,
        waveform: Waveform = DEFAULT_WAVEFORM,
    ) -> None:
        self.synth = synth or SimpleSynth(waveform=waveform)
        self.sample_rate = sample_rate

    def render(self, score: Score, ctx: Context | None = None) -> AudioBuffer:
        ctx = ctx or Context()
        params = dict(ctx.params)
        sample_rate = int(params.get("sample_rate", self.sample_rate))
        channels = int(params.get("channels", 2))
        normalize = bool(params.get("normalize", True))

        timemap: TimeMap = ctx.timemap or score.timemap
        fmt = AudioFormat(sample_rate=sample_rate, channels=channels)

        last_seconds = timemap.tick_to_seconds(score.last_tick) if score.last_tick else 0.0
        tail = 0.5 if score.all_notes else 0.0
        n_frames = int(round((last_seconds + tail) * sample_rate))
        if n_frames <= 0:
            return AudioBuffer.silence(0, fmt)

        target = np.zeros((n_frames, channels), dtype=np.float32)
        for track in score.tracks:
            gain = float(params.get(f"gain.{track.name}", _TRACK_GAIN.get(track.name, 0.7)))
            pan = float(params.get(f"pan.{track.name}", 0.0))
            for note in track.notes:
                sig = self._render_note(note, timemap, sample_rate)
                start_sec = timemap.tick_to_seconds(note.start_tick)
                start_frame = int(round(start_sec * sample_rate))
                place_signal(target, sig, start_frame, gain=gain, pan=pan)

        target = soft_clip(target, drive=1.0)
        buf = AudioBuffer(target, fmt)
        if normalize:
            buf = buf.normalize(0.9)
        return buf

    def _render_note(self, note: Note, timemap: TimeMap, sample_rate: int) -> np.ndarray:
        start_sec = timemap.tick_to_seconds(note.start_tick)
        end_sec = timemap.tick_to_seconds(note.end_tick)
        duration = max(0.02, end_sec - start_sec)
        return self.synth.note(note.pitch, note.velocity, duration, sample_rate)


class MultiInstrumentRenderer:
    """Renderer avec timbre different par categorie de piste (basse = saw, melodie = sine)."""

    name = "multi-instrument-renderer"
    version = "1.0.0"

    _WAVEFORMS = {"bass": "saw", "harmony": "square", "melody": "sine"}

    def __init__(self, sample_rate: int = DEFAULT_SAMPLE_RATE) -> None:
        self.sample_rate = sample_rate

    def render(self, score: Score, ctx: Context | None = None) -> AudioBuffer:
        ctx = ctx or Context()
        sample_rate = int(ctx.params.get("sample_rate", self.sample_rate))
        channels = int(ctx.params.get("channels", 2))
        timemap: TimeMap = ctx.timemap or score.timemap
        fmt = AudioFormat(sample_rate=sample_rate, channels=channels)

        last_seconds = timemap.tick_to_seconds(score.last_tick) if score.last_tick else 0.0
        tail = 0.5 if score.all_notes else 0.0
        n_frames = int(round((last_seconds + tail) * sample_rate))
        if n_frames <= 0:
            return AudioBuffer.silence(0, fmt)

        target = np.zeros((n_frames, channels), dtype=np.float32)
        for track in score.tracks:
            wave = self._WAVEFORMS.get(track.name, "triangle")
            synth = SimpleSynth(waveform=wave)
            gain = _TRACK_GAIN.get(track.name, 0.7)
            pan = -0.25 if track.name == "harmony" else (0.25 if track.name == "melody" else 0.0)
            for note in track.notes:
                start_sec = timemap.tick_to_seconds(note.start_tick)
                end_sec = timemap.tick_to_seconds(note.end_tick)
                duration = max(0.02, end_sec - start_sec)
                sig = synth.note(note.pitch, note.velocity, duration, sample_rate)
                place_signal(target, sig, int(round(start_sec * sample_rate)), gain=gain, pan=pan)

        target = soft_clip(target, drive=1.0)
        buf = AudioBuffer(target, fmt)
        return buf.normalize(0.9)
