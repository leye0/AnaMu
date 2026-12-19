"""Hauteurs, lettres et altérations.

Modèle exact de notation : une hauteur est une lettre naturelle plus une altération
entière. La classe de hauteur (0-11) en est dérivée, jamais l'inverse, afin de ne
pas perdre la graphie quand elle est disponible (degrés, fonctions, cadres tonaux).
"""

from __future__ import annotations

from dataclasses import dataclass, replace

__all__ = [
    "LETTERS",
    "NATURAL_PC",
    "Pitch",
    "PitchError",
    "parse_pitch",
    "pc_to_name",
    "semitones",
    "spellings_for_pc",
]

LETTERS: tuple[str, ...] = ("C", "D", "E", "F", "G", "A", "B")

NATURAL_PC: dict[str, int] = {"C": 0, "D": 2, "E": 4, "F": 5, "G": 7, "A": 9, "B": 11}

_ACCIDENTALS: dict[str, int] = {
    "#": 1,
    "♯": 1,
    "s": 1,
    "b": -1,
    "♭": -1,
    "x": 2,
    "X": 2,
    "##": 2,
    "𝄪": 2,
    "bb": -2,
    "𝄫": -2,
}

_MAX_ALTER = 2


class PitchError(ValueError):
    """Entrée de hauteur illisible ou altération hors périmètre."""


@dataclass(frozen=True, slots=True)
class Pitch:
    """Lettre + altération. `pc` est une propriété dérivée modulo 12."""

    letter: str
    alter: int = 0
    octave: int | None = None

    def __post_init__(self) -> None:
        letter = self.letter.upper() if len(self.letter) == 1 else self.letter
        if letter not in LETTERS:
            raise PitchError(f"lettre inconnue: {self.letter!r}")
        if abs(self.alter) > _MAX_ALTER + 1:
            raise PitchError(f"altération hors périmètre: {self.alter}")
        object.__setattr__(self, "letter", letter)

    @property
    def pc(self) -> int:
        """Classe de hauteur 0-11 (C = 0)."""
        return (NATURAL_PC[self.letter] + self.alter) % 12

    @property
    def name(self) -> str:
        return f"{self.letter}{_accidental_text(self.alter)}"

    @property
    def spelled_name(self) -> str:
        if self.octave is None:
            return self.name
        return f"{self.name}{self.octave}"

    def with_octave(self, octave: int | None) -> Pitch:
        return replace(self, octave=octave)

    def transposed(self, semitones: int) -> Pitch:
        """Transposition chromatique *en conservant la graphie de la lettre*."""
        return Pitch(self.letter, self.alter + semitones, self.octave)

    def enharmonic(self, prefer_flats: bool = False) -> Pitch:
        """Graphie la plus simple de la même classe de hauteur, côté bémol demandé."""
        candidates = spellings_for_pc(self.pc)
        if not candidates:
            raise PitchError(f"aucune graphie simple pour la classe {self.pc}")
        return min(candidates, key=lambda p: _spelling_key(p, prefer_flats))

    def __str__(self) -> str:
        return self.spelled_name


def _accidental_text(alter: int) -> str:
    if alter >= 0:
        return "#" * alter
    return "b" * (-alter)


def _parse_accidentals(text: str) -> tuple[str, int]:
    i = 0
    alter = 0
    while i < len(text):
        two = text[i : i + 2]
        if two in _ACCIDENTALS and two not in ("s", "X", "b"):
            alter += _ACCIDENTALS[two]
            i += 2
            continue
        one = text[i]
        if one in _ACCIDENTALS:
            alter += _ACCIDENTALS[one]
            i += 1
            continue
        break
    return text[i:], alter


def parse_pitch(text: str) -> Pitch:
    """Analyse ``C``, ``F#``, ``Bb``, ``Ebb``, ``F##``, ``Gx`` (+ octave optionnel)."""
    raw = text.strip()
    if not raw:
        raise PitchError("hauteur vide")
    letter = raw[0]
    if letter.upper() in LETTERS:
        letter = letter.upper()
    else:
        raise PitchError(f"lettre inconnue dans {text!r}")
    rest, alter = _parse_accidentals(raw[1:])
    octave: int | None = None
    if rest:
        sign = -1 if rest.startswith("-") else 1
        digits = rest[1:] if rest[0] in "+-" else rest
        if not digits.isdigit():
            raise PitchError(f"suffixe inattendu dans {text!r}: {rest!r}")
        octave = sign * int(digits)
    if abs(alter) > _MAX_ALTER + 1:
        raise PitchError(f"altération illisible dans {text!r}")
    return Pitch(letter, alter, octave)


def _spelling_key(pitch: Pitch, prefer_flats: bool) -> tuple[int, bool, str]:
    side = pitch.alter > 0 if prefer_flats else pitch.alter < 0
    return (abs(pitch.alter), side, pitch.letter)


def spellings_for_pc(pc: int, max_alter: int = 1) -> tuple[Pitch, ...]:
    """Toutes les graphies simples désignant une classe de hauteur donnée."""
    if not 0 <= pc <= 11:
        raise PitchError(f"classe hors 0-11: {pc}")
    found = []
    for letter in LETTERS:
        alter = pc - NATURAL_PC[letter]
        if abs(alter) <= max_alter:
            found.append(Pitch(letter, alter))
    return tuple(found)


def pc_to_name(pc: int, prefer_flats: bool = False) -> str:
    """Graphie courte d'une classe de hauteur, sans chercher un contexte."""
    candidates = spellings_for_pc(pc)
    if not candidates:
        raise PitchError(f"aucune graphie simple pour la classe {pc}")
    return min(candidates, key=lambda p: _spelling_key(p, prefer_flats)).name


def semitones(lower: Pitch, upper: Pitch) -> int:
    """Distance chromatique entre deux hauteurs.

    Avec octaves explicites, la distance est signée et complète (montante ou
    descendante). Sans octave, seule la classe reste disponible : la distance est
    alors rendue ascendante modulo 12 (0-11), sans inventer de direction.
    """
    if lower.octave is not None and upper.octave is not None:
        return ((upper.octave - lower.octave) * 12) + upper.pc - lower.pc
    return (upper.pc - lower.pc) % 12