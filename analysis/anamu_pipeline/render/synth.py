"""Synthese simple : oscillateurs, enveloppe ADSR, voix soustractive."""

from __future__ import annotations

import numpy as np
from numpy.typing import NDArray

from anamu_pipeline.analysis.dsp import midi_to_hz

Waveform = str  # "sine" | "saw" | "square" | "triangle"


def adsr(
    n_frames: int,
    sample_rate: int,
    attack: float = 0.01,
    decay: float = 0.08,
    sustain: float = 0.7,
    release: float = 0.12,
) -> NDArray[np.float32]:
    """Enveloppe ADSR bornee a `n_frames` echantillons."""
    if n_frames <= 0:
        return np.zeros(0, dtype=np.float32)
    a = max(1, int(attack * sample_rate))
    d = max(1, int(decay * sample_rate))
    r = max(1, int(release * sample_rate))
    sustain = float(np.clip(sustain, 0.0, 1.0))
    total = n_frames
    env = np.zeros(total, dtype=np.float32)

    # attack
    na = min(a, total)
    env[:na] = np.linspace(0.0, 1.0, na, endpoint=False, dtype=np.float32)
    if total <= na:
        return env
    # decay
    nd = min(d, total - na)
    env[na : na + nd] = np.linspace(1.0, sustain, nd, endpoint=False, dtype=np.float32)
    if total <= na + nd:
        return env
    # sustain
    ns = max(0, total - na - nd - r)
    env[na + nd : na + nd + ns] = sustain
    # release
    nr = total - (na + nd + ns)
    if nr > 0:
        start = env[na + nd + ns - 1] if (na + nd + ns) > 0 else sustain
        env[na + nd + ns :] = np.linspace(start, 0.0, nr, dtype=np.float32)
    return env


def oscillator(
    freq: float,
    n_frames: int,
    sample_rate: int,
    waveform: Waveform = "sine",
    phase: float = 0.0,
) -> NDArray[np.float32]:
    if n_frames <= 0:
        return np.zeros(0, dtype=np.float32)
    t = np.arange(n_frames, dtype=np.float64) / sample_rate
    ph = 2.0 * np.pi * freq * t + phase
    if waveform == "sine":
        out = np.sin(ph)
    elif waveform == "saw":
        out = 2.0 * ((freq * t + phase / (2 * np.pi)) % 1.0) - 1.0
    elif waveform == "square":
        out = np.where((freq * t + phase / (2 * np.pi)) % 1.0 < 0.5, 1.0, -1.0)
    elif waveform == "triangle":
        x = (freq * t + phase / (2 * np.pi)) % 1.0
        out = 4.0 * np.abs(x - 0.5) - 1.0
    else:
        raise ValueError(f"waveform inconnu: {waveform!r}")
    return out.astype(np.float32)


def render_note(
    pitch: int,
    velocity: int,
    duration_seconds: float,
    sample_rate: int,
    waveform: Waveform = "sine",
    gain: float = 1.0,
) -> NDArray[np.float32]:
    """Rend une note simple : oscillateur + ADSR, amplitude proportionnelle a la velocite."""
    n = max(1, int(round(duration_seconds * sample_rate)))
    freq = float(midi_to_hz(pitch))
    sig = oscillator(freq, n, sample_rate, waveform=waveform)
    env = adsr(n, sample_rate)
    amp = (velocity / 127.0) * 0.35 * gain
    return (sig * env * amp).astype(np.float32)


class SimpleSynth:
    """Synthe a oscillateur unique par note (v1 : sine/saw/square/triangle)."""

    name = "simple-synth"
    version = "1.0.0"

    def __init__(self, waveform: Waveform = "triangle", gain: float = 1.0) -> None:
        self.waveform = waveform
        self.gain = gain

    def note(self, pitch: int, velocity: int, duration_seconds: float, sample_rate: int) -> NDArray[np.float32]:
        return render_note(
            pitch, velocity, duration_seconds, sample_rate,
            waveform=self.waveform, gain=self.gain,
        )
