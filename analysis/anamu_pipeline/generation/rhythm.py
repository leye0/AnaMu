"""Cellules rythmiques et generation de patterns en unites de battement."""

from __future__ import annotations

import random

# durees en battements (fractions de beat), somme = 1 ou 2 ou 4
RHYTHM_CELLS: tuple[tuple[float, ...], ...] = (
    (1.0,),
    (0.5, 0.5),
    (0.5, 0.5, 1.0),
    (1.0, 0.5, 0.5),
    (1.5, 0.5),
    (0.5, 1.5),
    (2.0,),
    (0.5, 0.5, 0.5, 0.5),
    (1.0, 1.0),
    (0.75, 0.25),
    (0.25, 0.75),
    (1.0, 0.5, 0.5, 1.0),
)

# poids d'echantillonnage selon la densite (0 = aere, 1 = dense)
_DENSE_CELLS = {1, 7, 3, 10, 11, 9}


def pick_cell(rng: random.Random, density: float = 0.5) -> tuple[float, ...]:
    """Choisit une cellule rythmique ; `density` biaise vers les motifs denses."""
    weights = []
    for i, cell in enumerate(RHYTHM_CELLS):
        base = 1.0
        if i in _DENSE_CELLS:
            base = 0.4 + 1.6 * density
        else:
            base = 1.4 - 0.8 * density
        weights.append(max(base, 0.05) * len(cell))
    total = sum(weights)
    r = rng.random() * total
    acc = 0.0
    for cell, w in zip(RHYTHM_CELLS, weights):
        acc += w
        if r <= acc:
            return cell
    return RHYTHM_CELLS[0]


def build_rhythm(
    total_beats: float,
    rng: random.Random,
    density: float = 0.5,
    grid: float = 0.25,
) -> list[tuple[float, float]]:
    """Sequence (offset_beats, duree_beats) couvrant `total_beats`."""
    out: list[tuple[float, float]] = []
    pos = 0.0
    eps = 1e-9
    while pos < total_beats - eps:
        cell = pick_cell(rng, density=density)
        for dur in cell:
            if pos >= total_beats - eps:
                break
            d = min(dur, total_beats - pos)
            d = round(d / grid) * grid or grid
            d = min(d, total_beats - pos)
            out.append((pos, d))
            pos += d
    return out


def quantize(value: float, grid: float) -> float:
    return round(value / grid) * grid
