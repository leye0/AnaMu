"""Graphies exactes, registres et intervalles écrits — H07.

Module pur (aucun DSP, aucune I/O) : une hauteur notée est une **graphie**
(lettre + altération + octave), jamais une simple classe de hauteur. Les
intervalles écrits sont dérivés des lettres ; l'écart chromatique est
conservé à côté, sans confondre les deux.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Sequence

__all__ = [
    "LETTERS",
    "NATURAL_PC",
    "Pitch",
    "PitchError",
    "WrittenInterval",
    "enharmonic_pair",
    "noted_line",
    "parse_pitch",
    "simple_number",
    "written_interval",
]

LETTERS: tuple[str, ...] = ("C", "D", "E", "F", "G", "A", "B")

NATURAL_PC: dict[str, int] = {"C": 0, "D": 2, "E": 4, "F": 5, "G": 7, "A": 9, "B": 11}

_ACCIDENTALS: dict[str, int] = {
    "#": 1,
    "♯": 1,
    "b": -1,
    "♭": -1,
    "x": 2,
    "X": 2,
    "##": 2,
    "bb": -2,
    "bbb": -3,
}

_ALTER_TEXT: dict[int, str] = {
    -3: "bbb",
    -2: "bb",
    -1: "b",
    0: "",
    1: "#",
    2: "##",
    3: "x",
}

#: Semitons de l'intervalle juste/majeur par nombre diatonique (1–8).
_PERFECT_NUMBERS: dict[int, tuple[str, int]] = {
    1: ("unisson", 0),
    4: ("quarte", 5),
    5: ("quinte", 7),
    8: ("octave", 12),
}

_MAJOR_NUMBERS: dict[int, tuple[str, int]] = {
    2: ("seconde", 2),
    3: ("tierce", 4),
    6: ("sixte", 9),
    7: ("septième", 11),
}


class PitchError(ValueError):
    """Graphie illisible ou hors périmètre."""


@dataclass(frozen=True, slots=True)
class Pitch:
    """Lettre + altération + octave (octave scientifique : C4 = do médian)."""

    letter: str
    alter: int = 0
    octave: int = 4

    def __post_init__(self) -> None:
        letter = self.letter.upper() if len(self.letter) == 1 else self.letter
        if letter not in LETTERS:
            raise PitchError(f"lettre inconnue: {self.letter!r}")
        if abs(self.alter) > 3:
            raise PitchError(f"altération hors périmètre: {self.alter}")
        object.__setattr__(self, "letter", letter)

    @property
    def pc(self) -> int:
        return (NATURAL_PC[self.letter] + self.alter) % 12

    @property
    def midi(self) -> int:
        return (self.octave + 1) * 12 + NATURAL_PC[self.letter] + self.alter

    @property
    def name(self) -> str:
        return f"{self.letter}{_ALTER_TEXT[self.alter]}"

    @property
    def full_name(self) -> str:
        return f"{self.name}{self.octave}"

    def transposed_letters(self, diatonic_steps: int) -> str:
        """Lettre obtenue après ``diatonic_steps`` pas diatoniques."""
        index = (LETTERS.index(self.letter) + diatonic_steps) % 7
        return LETTERS[index]


@dataclass(frozen=True, slots=True)
class WrittenInterval:
    """Intervalle écrit entre deux graphies."""

    number: int
    semitones: int
    label: str
    direction: int

    def as_dict(self) -> dict[str, int | str]:
        return {
            "number": self.number,
            "semitones": self.semitones,
            "label": self.label,
            "direction": self.direction,
        }


def parse_pitch(text: str) -> Pitch:
    """``C4``, ``F#3``, ``Bb5``, ``Ebb4``, ``Gx2`` — graphie exacte."""
    raw = text.strip().replace("♯", "#").replace("♭", "b")
    if not raw:
        raise PitchError("graphie vide")
    letter = raw[0].upper()
    if letter not in LETTERS:
        raise PitchError(f"lettre inconnue: {text!r}")
    i = 1
    alter = 0
    while i < len(raw) and not raw[i].isdigit() and raw[i] != "-":
        token = raw[i]
        if raw.startswith("bb", i):
            token = "bb"
        elif raw.startswith("##", i):
            token = "##"
        elif raw.startswith("bbb", i):
            token = "bbb"
        if token not in _ACCIDENTALS:
            raise PitchError(f"altération illisible: {text!r}")
        alter += _ACCIDENTALS[token]
        i += len(token)
    tail = raw[i:]
    if tail in ("", "-"):
        raise PitchError(f"octave manquante: {text!r}")
    try:
        octave = int(tail)
    except ValueError as exc:
        raise PitchError(f"octave illisible: {text!r}") from exc
    return Pitch(letter, alter, octave)


def simple_number(number: int) -> int:
    """Nombre diatonique simple (1 à 7) d'un nombre éventuellement composé."""
    return ((max(number, 1) - 1) % 7) + 1


def _quality_label(number: int, semitones: int) -> str:
    simple = simple_number(number)
    octaves = (max(number, 1) - 1) // 7
    simple_semitones = semitones % 12 if semitones >= 0 else semitones
    if simple in _PERFECT_NUMBERS:
        base_name, base = _PERFECT_NUMBERS[simple]
        perfect = True
    else:
        base_name, base = _MAJOR_NUMBERS[simple]
        perfect = False
    delta = simple_semitones - base
    if octaves:
        base_name = f"{base_name} composée ×{octaves}"
    if delta == 0:
        return f"{base_name} {'juste' if perfect else 'majeure'}"
    if delta == -1:
        return f"{base_name} {'diminuée' if perfect else 'mineure'}"
    if delta == 1:
        return f"{base_name} augmentée"
    return f"{base_name} ({delta:+d} demi-tons)"


def written_interval(lower: Pitch, upper: Pitch) -> WrittenInterval:
    """Intervalle écrit de ``lower`` vers ``upper`` (nombre diatonique + qualité)."""
    lower_index = LETTERS.index(lower.letter)
    upper_index = LETTERS.index(upper.letter)
    lower_abs = lower.octave * 7 + lower_index
    upper_abs = upper.octave * 7 + upper_index
    if upper_abs < lower_abs:
        return written_interval(upper, lower)
    number = upper_abs - lower_abs + 1
    semitones = upper.midi - lower.midi
    direction = 1 if semitones > 0 else (0 if semitones == 0 else -1)
    return WrittenInterval(number, semitones, _quality_label(number, semitones), direction)


def enharmonic_pair(a: Pitch, b: Pitch) -> bool:
    """Même hauteur MIDI, graphies distinctes conservées."""
    return a.midi == b.midi and (a.letter, a.alter) != (b.letter, b.alter)


def noted_line(pitches: Sequence[Pitch]) -> tuple[WrittenInterval, ...]:
    """Ligne notée : intervalles écrits successifs entre les graphies consécutives.

    Les directions et nombres diatoniques sont observés ; aucune pulsation ni
    accent n'est supposé — la ligne est donnée telle qu'écrite.
    """
    return tuple(written_interval(a, b) for a, b in zip(pitches, tuple(pitches)[1:]))
