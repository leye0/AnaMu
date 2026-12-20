"""Synthese simple extraite du prototype archive (synth.py) : oscillateurs, enveloppe ADSR."""

from __future__ import annotations

import math
from typing import Literal

import numpy as np
from numpy.typing import NDArray

Waveform = Literal["sine", "saw", "square", "triangle"]
WAVEFORMS: tuple[Waveform, ...] = ("sine", "saw", "square", "triangle")

_A4_HZ = 440.0
_A4_MIDI = 69


def midi_to_hz(midi: float) -> float:
    """Frequence temperee egale : 440 Hz pour le MIDI 69 (A4)."""
    return _A4_HZ * (2.0 ** ((float(midi) - _A4_MIDI) / 12.0))


def adsr(
    n_frames: int,
    sample_rate: int,
    *,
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
    na = min(a, total)
    env[:na] = np.linspace(0.0, 1.0, na, endpoint=False, dtype=np.float32)
    if total <= na:
        return env
    nd = min(d, total - na)
    env[na : na + nd] = np.linspace(1.0, sustain, nd, endpoint=False, dtype=np.float32)
    if total <= na + nd:
        return env
    ns = max(0, total - na - nd - r)
    env[na + nd : na + nd + ns] = sustain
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
    if waveform not in WAVEFORMS:
        raise ValueError(f"waveform inconnu: {waveform!r}")
    if not (math.isfinite(freq) and freq > 0):
        raise ValueError(f"frequence invalide: {freq!r}")
    t = np.arange(n_frames, dtype=np.float64) / sample_rate
    if waveform == "sine":
        out = np.sin(2.0 * np.pi * freq * t + phase)
    elif waveform == "saw":
        out = 2.0 * ((freq * t + phase / (2 * np.pi)) % 1.0) - 1.0
    elif waveform == "square":
        out = np.where((freq * t + phase / (2 * np.pi)) % 1.0 < 0.5, 1.0, -1.0)
    else:  # triangle
        x = (freq * t + phase / (2 * np.pi)) % 1.0
        out = 4.0 * np.abs(x - 0.5) - 1.0
    return out.astype(np.float32)


def render_note(
    pitch: int,
    velocity: int,
    duration_seconds: float,
    sample_rate: int,
    *,
    waveform: Waveform = "triangle",
    gain: float = 1.0,
    adsr_params: dict[str, float] | None = None,
) -> NDArray[np.float32]:
    """Rend une note simple : oscillateur + ADSR, amplitude proportionnelle a la velocite."""
    n = max(1, int(round(duration_seconds * sample_rate)))
    freq = midi_to_hz(pitch)
    sig = oscillator(freq, n, sample_rate, waveform=waveform)
    env = adsr(n, sample_rate, **(adsr_params or {}))
    amp = (velocity / 127.0) * 0.35 * gain
    return (sig * env * amp).astype(np.float32)
