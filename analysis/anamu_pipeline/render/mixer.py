"""Mixage : insertion de pistes dans un buffer, gain, panoramique, soft-clip."""

from __future__ import annotations

import numpy as np
from numpy.typing import NDArray

from anamu_pipeline.core.audio import AudioBuffer, AudioFormat


def soft_clip(x: NDArray, drive: float = 1.0) -> NDArray:
    """Ecrasement doux (tanh) pour eviter le depassement numerique."""
    return np.tanh(x * drive).astype(np.float32)


def place_signal(
    target: NDArray[np.float32],
    signal: NDArray[np.float32],
    start_frame: int,
    gain: float = 1.0,
    pan: float = 0.0,
) -> None:
    """Ajoute `signal` (mono) dans `target` (frames, canaux) a `start_frame`."""
    if signal.size == 0 or target.size == 0:
        return
    if start_frame >= target.shape[0]:
        return
    n = min(signal.shape[0], target.shape[0] - start_frame)
    if n <= 0:
        return
    seg = signal[:n].astype(np.float32) * float(gain)
    channels = target.shape[1]
    if channels == 1:
        target[start_frame : start_frame + n, 0] += seg
        return
    # pan -1 = gauche, +1 = droite (loi constante puissance)
    angle = (float(np.clip(pan, -1.0, 1.0)) + 1.0) * (np.pi / 4.0)
    left = np.cos(angle) * seg
    right = np.sin(angle) * seg
    target[start_frame : start_frame + n, 0] += left
    if channels >= 2:
        target[start_frame : start_frame + n, 1] += right
    for c in range(2, channels):
        target[start_frame : start_frame + n, c] += seg / max(channels - 1, 1)


def mixdown(
    tracks: list[NDArray[np.float32]],
    n_frames: int,
    fmt: AudioFormat,
    master_gain: float = 1.0,
    normalize: bool = True,
) -> AudioBuffer:
    target = np.zeros((n_frames, fmt.channels), dtype=np.float32)
    for sig in tracks:
        place_signal(target, sig, 0, gain=master_gain)
    buf = AudioBuffer(target, fmt)
    if normalize:
        buf = buf.normalize(0.95)
    return buf
