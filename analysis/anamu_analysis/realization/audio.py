"""Mixage et export WAV extraits du prototype archive (mixer.py, io/wav.py)."""

from __future__ import annotations

import wave
from dataclasses import dataclass
from pathlib import Path

import numpy as np
from numpy.typing import NDArray


@dataclass(frozen=True, slots=True)
class AudioFormat:
    sample_rate: int
    channels: int

    def __post_init__(self) -> None:
        if not isinstance(self.sample_rate, int) or isinstance(self.sample_rate, bool) or self.sample_rate <= 0:
            raise ValueError(f"sample_rate invalide: {self.sample_rate!r}")
        if not isinstance(self.channels, int) or isinstance(self.channels, bool) or self.channels <= 0:
            raise ValueError(f"channels invalide: {self.channels!r}")


@dataclass(frozen=True)
class AudioBuffer:
    """Buffer audio plan (frames, canaux) en float32, plages nominatives [-1, 1]."""

    samples: NDArray[np.float32]
    format: AudioFormat

    def __post_init__(self) -> None:
        arr = np.asarray(self.samples, dtype=np.float32)
        if arr.ndim == 1:
            arr = arr.reshape(-1, 1)
        if arr.ndim != 2:
            raise ValueError(f"samples doit etre 1D ou 2D, recu shape={arr.shape}")
        if arr.shape[1] != self.format.channels:
            raise ValueError(
                f"nombre de canaux incoherent: samples={arr.shape[1]} format={self.format.channels}"
            )
        if not np.all(np.isfinite(arr)):
            raise ValueError("samples contient des NaN/Inf")
        object.__setattr__(self, "samples", arr)

    @property
    def n_frames(self) -> int:
        return int(self.samples.shape[0])

    @property
    def sample_rate(self) -> int:
        return self.format.sample_rate

    @property
    def duration_seconds(self) -> float:
        return self.n_frames / self.format.sample_rate

    def peak(self) -> float:
        return float(np.max(np.abs(self.samples))) if self.n_frames else 0.0

    def normalize(self, target_peak: float = 0.98) -> AudioBuffer:
        if not (0.0 < target_peak <= 1.0):
            raise ValueError(f"target_peak doit etre dans (0, 1], recu {target_peak!r}")
        peak = self.peak()
        if peak <= 0.0:
            return self
        return AudioBuffer(self.samples * (target_peak / peak), self.format)


def soft_clip(x: NDArray[np.float32], drive: float = 1.0) -> NDArray[np.float32]:
    """Ecrasement doux (tanh) pour eviter le depassement numerique."""
    return np.tanh(x * drive).astype(np.float32)


def place_signal(
    target: NDArray[np.float32],
    signal: NDArray[np.float32],
    start_frame: int,
    *,
    gain: float = 1.0,
    pan: float = 0.0,
) -> None:
    """Ajoute `signal` (mono) dans `target` (frames, canaux) a `start_frame`."""
    if signal.size == 0 or target.size == 0:
        return
    if start_frame >= target.shape[0] or start_frame < 0:
        return
    n = min(signal.shape[0], target.shape[0] - start_frame)
    if n <= 0:
        return
    seg = signal[:n].astype(np.float32) * float(gain)
    channels = target.shape[1]
    if channels == 1:
        target[start_frame : start_frame + n, 0] += seg
        return
    angle = (float(np.clip(pan, -1.0, 1.0)) + 1.0) * (np.pi / 4.0)
    target[start_frame : start_frame + n, 0] += np.cos(angle) * seg
    if channels >= 2:
        target[start_frame : start_frame + n, 1] += np.sin(angle) * seg
    for c in range(2, channels):
        target[start_frame : start_frame + n, c] += seg / max(channels - 1, 1)


def _to_pcm16(samples: NDArray[np.float32]) -> bytes:
    clipped = np.clip(samples, -1.0, 1.0)
    ints = np.round(clipped * 32767.0).astype("<i2")
    return ints.tobytes()


def write_wav(path: str | Path, buffer: AudioBuffer) -> None:
    """Ecriture WAV PCM 16 bits via la stdlib `wave` (extraite du prototype)."""
    p = Path(path)
    p.parent.mkdir(parents=True, exist_ok=True)
    with wave.open(str(p), "wb") as wf:
        wf.setnchannels(buffer.format.channels)
        wf.setsampwidth(2)
        wf.setframerate(buffer.format.sample_rate)
        wf.writeframes(_to_pcm16(buffer.samples))
