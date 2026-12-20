"""Modele de Markov sur les degres d'echelle — generative et deterministe."""

from __future__ import annotations

import random
from dataclasses import dataclass

import numpy as np

from anamu_pipeline.generation.harmony import MODE_INTERVALS


@dataclass
class MarkovMelodyModel:
    """Chaine de Markov d'ordre 1 sur les degres d'echelle (0..n_states-1)."""

    transition: np.ndarray  # (n, n) lignes normalisees

    @property
    def n_states(self) -> int:
        return int(self.transition.shape[0])

    @classmethod
    def default(cls, n_states: int = 15, step_weight: float = 1.0) -> MarkovMelodyModel:
        """Prior intervalique : marche en step >> saut ; retour au centre doux."""
        if n_states < 3:
            raise ValueError("n_states doit etre >= 3")
        n = n_states
        mat = np.zeros((n, n), dtype=np.float64)
        center = (n - 1) / 2.0
        for i in range(n):
            for j in range(n):
                dist = abs(j - i)
                w = step_weight ** dist
                if dist == 0:
                    w *= 0.35  # eviter les repetitions immediates
                if dist > 4:
                    w *= 0.05
                # legere attraction vers le centre du registre
                w *= 1.0 + 0.4 * np.exp(-((j - center) ** 2) / (2 * (n / 3.0) ** 2))
                mat[i, j] = w
            s = mat[i].sum()
            mat[i] = mat[i] / s if s > 0 else 1.0 / n
        return cls(transition=mat)

    @classmethod
    def train(cls, melodies: list[list[int]], n_states: int = 15, smoothing: float = 1.0) -> MarkovMelodyModel:
        mat = np.full((n_states, n_states), smoothing, dtype=np.float64)
        for mel in melodies:
            for a, b in zip(mel, mel[1:]):
                if 0 <= a < n_states and 0 <= b < n_states:
                    mat[a, b] += 1.0
        mat /= mat.sum(axis=1, keepdims=True)
        return cls(transition=mat)

    def next_state(self, current: int, rng: random.Random) -> int:
        if not (0 <= current < self.n_states):
            current = min(max(current, 0), self.n_states - 1)
        row = self.transition[current]
        # random.Random reste reproductible entre versions CPython
        r = rng.random()
        acc = 0.0
        for j, p in enumerate(row):
            acc += float(p)
            if r <= acc:
                return j
        return self.n_states - 1

    def generate(self, n_notes: int, start: int | None = None, rng: random.Random | None = None) -> list[int]:
        if n_notes < 0:
            raise ValueError("n_notes doit etre >= 0")
        rng = rng or random.Random(0)
        if start is None:
            start = self.n_states // 2
        out = [min(max(start, 0), self.n_states - 1)]
        for _ in range(n_notes - 1):
            out.append(self.next_state(out[-1], rng))
        return out[:n_notes]


def degrees_to_pitches(
    degrees: list[int], tonic: str, mode: str, center: int = 67
) -> list[int]:
    """Mappe des degres d'echelle vers des notes MIDI autour de `center`."""
    intervals = MODE_INTERVALS[mode]
    n = len(intervals)
    root_pc = ("C", "C#", "D", "D#", "E", "F", "F#", "G", "G#", "A", "A#", "B").index(tonic)
    base = 12 * (center // 12) + root_pc
    if base > center:
        base -= 12
    out: list[int] = []
    for d in degrees:
        octave, idx = divmod(int(d), n)
        p = base + 12 * octave + intervals[idx]
        out.append(min(max(p, 0), 127))
    return out
