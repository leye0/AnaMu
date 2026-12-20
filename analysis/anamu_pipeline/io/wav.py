"""Lecture/écriture WAV via la stdlib `wave` (PCM 8/16/24/32 bits).

Le contrat `FormatCodec` permet d'echanger avec soundfile/FLAC plus tard
sans toucher au reste de la chaine.
"""

from __future__ import annotations

import wave
from pathlib import Path

import numpy as np

from anamu_pipeline.contracts.ports import Format, Media, PathLike
from anamu_pipeline.core import Score
from anamu_pipeline.core.audio import AudioBuffer, AudioFormat

WAV_FORMAT = Format(name="wav", mime="audio/wav", extensions=(".wav", ".wave"))


def _to_float32(raw: bytes, sampwidth: int, channels: int) -> np.ndarray:
    if sampwidth == 1:
        data = np.frombuffer(raw, dtype=np.uint8).astype(np.float32)
        data = (data - 128.0) / 128.0
    elif sampwidth == 2:
        data = np.frombuffer(raw, dtype="<i2").astype(np.float32) / 32768.0
    elif sampwidth == 3:
        n = len(raw) // 3
        arr = np.frombuffer(raw, dtype=np.uint8).reshape(n, 3)
        # 24 bits little-endian sign-extends
        vals = (
            arr[:, 0].astype(np.int32)
            | (arr[:, 1].astype(np.int32) << 8)
            | (arr[:, 2].astype(np.int32) << 16)
        )
        vals = np.where(vals >= 1 << 23, vals - (1 << 24), vals)
        data = vals.astype(np.float32) / float(1 << 23)
    elif sampwidth == 4:
        data = np.frombuffer(raw, dtype="<i4").astype(np.float32) / float(1 << 31)
    else:
        raise ValueError(f"sampwidth WAV non supporte: {sampwidth}")
    return data.reshape(-1, channels)


def _to_pcm16(samples: np.ndarray) -> bytes:
    clipped = np.clip(samples, -1.0, 1.0)
    ints = np.round(clipped * 32767.0).astype("<i2")
    return ints.tobytes()


class WavCodec:
    """Adaptateur FormatCodec pour le format WAV PCM."""

    name = "wav"

    def sniff(self, path: PathLike) -> Format | None:
        p = Path(path)
        if not p.is_file():
            return None
        try:
            with open(p, "rb") as fh:
                head = fh.read(12)
        except OSError:
            return None
        if len(head) >= 12 and head[:4] == b"RIFF" and head[8:12] == b"WAVE":
            return WAV_FORMAT
        return None

    def read(self, path: PathLike) -> AudioBuffer:
        p = Path(path)
        with wave.open(str(p), "rb") as wf:
            channels = wf.getnchannels()
            sampwidth = wf.getsampwidth()
            rate = wf.getframerate()
            nframes = wf.getnframes()
            raw = wf.readframes(nframes)
        samples = _to_float32(raw, sampwidth, channels)
        return AudioBuffer(samples, AudioFormat(sample_rate=rate, channels=channels))

    def write(self, model: Media, path: PathLike) -> None:
        if isinstance(model, Score):
            raise TypeError("WavCodec.write attend un AudioBuffer (rendre le Score d'abord)")
        if not isinstance(model, AudioBuffer):
            raise TypeError(f"attendu AudioBuffer, recu {type(model).__name__}")
        p = Path(path)
        p.parent.mkdir(parents=True, exist_ok=True)
        raw = _to_pcm16(model.samples)
        with wave.open(str(p), "wb") as wf:
            wf.setnchannels(model.n_channels)
            wf.setsampwidth(2)
            wf.setframerate(model.sample_rate)
            wf.writeframes(raw)

    def read_frames(self, path: PathLike) -> tuple[np.ndarray, AudioFormat]:
        buf = self.read(path)
        return buf.samples, buf.format


def write_wav(path: PathLike, buffer: AudioBuffer) -> None:
    WavCodec().write(buffer, path)


def read_wav(path: PathLike) -> AudioBuffer:
    return WavCodec().read(path)
