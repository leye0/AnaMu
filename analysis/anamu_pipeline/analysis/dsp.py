"""Primitives DSP partagees : STFT, enveloppe d'onset, chroma.

numpy uniquement ; aucun etat global. Toutes les fonctions sont deterministes.
"""

from __future__ import annotations

import numpy as np
from numpy.typing import NDArray

from anamu_pipeline.core.audio import AudioBuffer

F32 = NDArray[np.float32]
N_FFT = 2048
HOP = 512

_NOTE_BASE = 69.0  # A4 = 440 Hz = MIDI 69
_A4 = 440.0


def to_mono_f32(audio: AudioBuffer) -> F32:
    buf = audio.to_mono()
    return np.ascontiguousarray(buf.samples[:, 0], dtype=np.float32)


def frame_signal(x: NDArray, frame: int = N_FFT, hop: int = HOP) -> NDArray:
    if x.ndim != 1:
        raise ValueError("x doit etre 1D")
    if len(x) < frame:
        x = np.pad(x, (0, frame - len(x)))
    n = 1 + (len(x) - frame) // hop
    idx = np.arange(frame)[None, :] + hop * np.arange(n)[:, None]
    return x[idx].astype(np.float32)


def stft_magnitude(x: NDArray, n_fft: int = N_FFT, hop: int = HOP) -> F32:
    frames = frame_signal(x, frame=n_fft, hop=hop)
    window = np.hanning(n_fft).astype(np.float32)
    spec = np.fft.rfft(frames * window, axis=1)
    return np.abs(spec).astype(np.float32)


def onset_envelope(mag: F32) -> F32:
    """Flux spectral positif (enveloppe d'onset), normalisee en [0, 1]."""
    if mag.shape[0] == 0:
        return np.zeros(0, dtype=np.float32)
    diff = np.diff(mag, axis=0, prepend=mag[:1])
    flux = np.maximum(diff, 0.0).sum(axis=1)
    peak = float(flux.max())
    if peak > 0:
        flux = flux / peak
    return flux.astype(np.float32)


def hz_to_midi(hz: NDArray | float) -> NDArray | float:
    hz_arr = np.asarray(hz, dtype=np.float64)
    with np.errstate(divide="ignore"):
        midi = _NOTE_BASE + 12.0 * np.log2(hz_arr / _A4)
    return midi


def midi_to_hz(midi: NDArray | float) -> NDArray | float:
    return _A4 * (2.0 ** ((np.asarray(midi, dtype=np.float64) - _NOTE_BASE) / 12.0))


def chroma_from_magnitude(mag: F32, n_fft: int = N_FFT, sample_rate: int = 44100) -> F32:
    """Projection des bins spectraux sur 12 classes de hauteur (chroma)."""
    n_bins = mag.shape[1]
    freqs = np.fft.rfftfreq(n_fft, d=1.0 / sample_rate)[:n_bins]
    midi = hz_to_midi(freqs)
    valid = np.isfinite(midi) & (freqs > 0)
    pcs = np.zeros(n_bins, dtype=np.int64)
    pcs[valid] = np.round(midi[valid]).astype(np.int64) % 12

    chroma = np.zeros((mag.shape[0], 12), dtype=np.float32)
    weights = mag[:, valid]
    pcs_v = pcs[valid]
    for pc in range(12):
        mask = pcs_v == pc
        if mask.any():
            chroma[:, pc] = weights[:, mask].sum(axis=1)
    norm = np.linalg.norm(chroma, axis=1, keepdims=True)
    norm[norm == 0] = 1.0
    return (chroma / norm).astype(np.float32)


def rms_envelope(x: NDArray, frame: int = N_FFT, hop: int = HOP) -> F32:
    frames = frame_signal(x, frame=frame, hop=hop)
    return np.sqrt(np.mean(np.square(frames, dtype=np.float32), axis=1)).astype(np.float32)


def zero_crossing_rate(x: NDArray, frame: int = N_FFT, hop: int = HOP) -> F32:
    frames = frame_signal(x, frame=frame, hop=hop)
    signs = np.signbit(frames)
    return (np.diff(signs.astype(np.int8), axis=1) != 0).mean(axis=1).astype(np.float32)


def spectral_centroid(mag: F32, sample_rate: int, n_fft: int = N_FFT) -> F32:
    n_bins = mag.shape[1]
    freqs = np.fft.rfftfreq(n_fft, d=1.0 / sample_rate)[:n_bins]
    total = mag.sum(axis=1)
    total_safe = np.where(total <= 0, 1.0, total)
    cent = (mag * freqs[None, :]).sum(axis=1) / total_safe
    return cent.astype(np.float32)
