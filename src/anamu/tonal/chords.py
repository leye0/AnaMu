"""Symboles d'accords : analyse, qualités et ensembles de classes de hauteur.

Un symbole (``Cmaj7``, ``F#m7b5``, ``Bb7/D``) est décomposé en fondamentale
orthographiée, qualité normalisée et basse éventuelle. Aucune interprétation
tonale n'est faite ici : elle appartient à `anamu.tonal.function`.
"""

from __future__ import annotations

from dataclasses import dataclass

from .degrees import CHORD_QUALITIES
from .pitch import LETTERS, Pitch, parse_pitch, split_accidentals

__all__ = [
    "QUALITY_INTERVALS",
    "Chord",
    "ChordError",
    "normalize_quality",
    "parse_chord",
]


class ChordError(ValueError):
    """Symbole d'accord illisible ou qualité inconnue."""


#: Intervalles reconnus par symbole, triades et septièmes compris.
QUALITY_INTERVALS: dict[str, tuple[int, ...]] = {
    **CHORD_QUALITIES,
    "aug7": (0, 4, 8, 10),
    "sus2": (0, 2, 7),
    "sus4": (0, 5, 7),
}

_QUALITY_ALIASES: dict[str, str] = {
    "": "maj",
    "maj": "maj",
    "major": "maj",
    "m": "min",
    "min": "min",
    "minor": "min",
    "-": "min",
    "7": "dom7",
    "dom7": "dom7",
    "dominant7": "dom7",
    "maj7": "maj7",
    "ma7": "maj7",
    "M7": "maj7",
    "Δ": "maj",
    "Δ7": "maj7",
    "m7": "min7",
    "min7": "min7",
    "-7": "min7",
    "dim": "dim",
    "diminished": "dim",
    "°": "dim",
    "o": "dim",
    "dim7": "dim7",
    "°7": "dim7",
    "o7": "dim7",
    "aug": "aug",
    "augmented": "aug",
    "+": "aug",
    "m7b5": "min7b5",
    "min7b5": "min7b5",
    "ø": "min7b5",
    "ø7": "min7b5",
    "6": "maj6",
    "maj6": "maj6",
    "m6": "min6",
    "min6": "min6",
    "sus": "sus4",
    "sus4": "sus4",
    "sus2": "sus2",
    "aug7": "aug7",
}


def normalize_quality(token: str) -> str:
    """Normalise le suffixe d'un symbole vers une qualité canonique."""
    stripped = token.strip()
    if stripped in _QUALITY_ALIASES:
        return _QUALITY_ALIASES[stripped]
    lowered = stripped.lower()
    if lowered in _QUALITY_ALIASES:
        return _QUALITY_ALIASES[lowered]
    raise ChordError(f"qualité inconnue: {token!r}")


@dataclass(frozen=True, slots=True)
class Chord:
    """Accord symbolique : fondamentale, qualité, basse éventuelle, symbole source."""

    root: Pitch
    quality: str
    bass: Pitch | None = None
    symbol: str = ""

    def __post_init__(self) -> None:
        if self.quality not in QUALITY_INTERVALS:
            raise ChordError(f"qualité non reconnue: {self.quality!r}")

    @property
    def root_pc(self) -> int:
        return self.root.pc

    @property
    def intervals(self) -> tuple[int, ...]:
        return QUALITY_INTERVALS[self.quality]

    @property
    def size(self) -> int:
        return len(self.intervals)

    @property
    def pitch_classes(self) -> frozenset[int]:
        """Classes de hauteur de l'accord, indépendamment du registre."""
        return frozenset((self.root_pc + interval) % 12 for interval in self.intervals)

    @property
    def stack(self) -> tuple[int, ...]:
        """Classes empilées dans l'ordre fondamentale, tierce, quinte, septième."""
        return tuple((self.root_pc + interval) % 12 for interval in self.intervals)

    @property
    def inversion(self) -> int | None:
        """Position du renversement (0 = fondamentale à la basse), si la basse est dans l'accord."""
        if self.bass is None:
            return None
        bass_pc = self.bass.pc
        if bass_pc not in self.pitch_classes:
            return None
        return self.stack.index(bass_pc)

    @property
    def is_inverted(self) -> bool:
        inversion = self.inversion
        return inversion is not None and inversion > 0

    def contains(self, pc: int) -> bool:
        return (pc % 12) in self.pitch_classes

    def __str__(self) -> str:
        if self.symbol:
            return self.symbol
        if self.bass is not None and self.bass.pc != self.root_pc:
            return f"{self.root.name}{self.quality}/{self.bass.name}"
        return f"{self.root.name}{self.quality}"


def _split_root(text: str) -> tuple[Pitch, str]:
    if not text:
        raise ChordError("symbole d'accord vide")
    head = text[0]
    if head.upper() not in LETTERS:
        raise ChordError(f"fondamentale attendue dans {text!r}")
    rest, alter = split_accidentals(text[1:])
    return Pitch(head.upper(), alter), rest


def parse_chord(symbol: str) -> Chord:
    """Analyse un symbole d'accord : ``C``, ``Am7``, ``G7/B``, ``F#m7b5``, ``Bb°7``."""
    raw = symbol.strip()
    if not raw:
        raise ChordError("symbole d'accord vide")

    bass: Pitch | None = None
    body = raw
    if "/" in raw:
        head, tail = raw.rsplit("/", 1)
        if tail and tail[0].upper() in LETTERS:
            bass = parse_pitch(tail)
            body = head
            if not body:
                raise ChordError(f"fondamentale manquante dans {symbol!r}")

    root, rest = _split_root(body)
    quality = normalize_quality(rest)
    chord = Chord(root=root, quality=quality, bass=bass, symbol=raw)
    if bass is not None and bass.pc not in chord.pitch_classes:
        raise ChordError(f"basse {bass.name} hors de l'accord {symbol!r}")
    return chord