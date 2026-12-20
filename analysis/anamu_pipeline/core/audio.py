"""Buffers audio : float32 + metadonnees AudioFormat.

numpy est la seule dependance tierce admise pour la representation audio
(le modele symbolique (`anamu_pipeline.core.events`/`score`/`timemap`) reste pur).
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np
from numpy.typing import NDArray

FloatArray = NDArray[np.floating]


@dataclass(frozen=True, slots=True)
class AudioFormat:
    sample_rate: int
    channels: int

    def __post_init__(self) -> None:
        if not isinstance(self.sample_rate, int) or self.sample_rate <= 0:
            raise ValueError(f"sample_rate invalide: {self.sample_rate}")
        if not isinstance(self.channels, int) or self.channels <= 0:
            raise ValueError(f"channels invalide: {self.channels}")

    @classmethod
    def stereo(cls, sample_rate: int = 44100) -> AudioFormat:
        return cls(sample_rate=sample_rate, channels=2)

    @classmethod
    def mono(cls, sample_rate: int = 44100) -> AudioFormat:
        return cls(sample_rate=sample_rate, channels=1)


@dataclass(frozen=True)
class AudioBuffer:
    """Buffer audio plan (frames, canaux) en float32, plages nominatives [-1, 1]."""

    samples: FloatArray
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
    def n_channels(self) -> int:
        return int(self.samples.shape[1])

    @property
    def sample_rate(self) -> int:
        return self.format.sample_rate

    @property
    def duration_seconds(self) -> float:
        return self.n_frames / self.format.sample_rate

    def channel(self, index: int) -> FloatArray:
        return self.samples[:, index]

    def peak(self) -> float:
        return float(np.max(np.abs(self.samples))) if self.n_frames else 0.0

    def rms(self) -> float:
        if self.n_frames == 0:
            return 0.0
        return float(np.sqrt(np.mean(np.square(self.samples, dtype=np.float64))))

    def normalize(self, target_peak: float = 0.98) -> AudioBuffer:
        if not (0.0 < target_peak <= 1.0):
            raise ValueError(f"target_peak doit etre dans (0, 1], recu {target_peak}")
        peak = self.peak()
        if peak <= 0.0:
            return self
        return AudioBuffer(self.samples * (target_peak / peak), self.format)

    def to_mono(self) -> AudioBuffer:
        if self.n_channels == 1:
            return self
        mono = self.samples.mean(axis=1, dtype=np.float32)
        return AudioBuffer(mono.reshape(-1, 1), AudioFormat(self.sample_rate, 1))

    def ensure_channels(self, channels: int) -> AudioBuffer:
        if channels == self.n_channels:
            return self
        if self.n_channels == 1 and channels > 1:
            tiled = np.repeat(self.samples, channels, axis=1)
            return AudioBuffer(tiled, AudioFormat(self.sample_rate, channels))
        if channels == 1:
            return self.to_mono()
        raise ValueError(f"conversion canaux {self.n_channels}->{channels} non supportee")

    @classmethod
    def silence(cls, n_frames: int, fmt: AudioFormat) -> AudioBuffer:
        if n_frames < 0:
            raise ValueError("n_frames doit etre >= 0")
        return AudioBuffer(np.zeros((n_frames, fmt.channels), dtype=np.float32), fmt)

    @classmethod
    def concat(cls, buffers: list[AudioBuffer]) -> AudioBuffer:
        if not buffers:
            raise ValueError("concat requiert au moins un buffer")
        fmt = buffers[0].format
        for b in buffers[1:]:
            if b.format != fmt:
                raise ValueError("tous les buffers doivent partager le meme AudioFormat")
        return AudioBuffer(np.concatenate([b.samples for b in buffers], axis=0), fmt)
