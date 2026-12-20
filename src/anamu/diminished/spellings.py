"""Graphies réelles de la septième diminuée — chantier 10 (H10).

Une même collection de quatre classes de hauteur admet **quatre graphies**
(lettres empilées par tierces), une par fondamentale candidate. La réinter-
prétation enharmonique d'une diminuée est exactement le passage d'une graphie
à une autre ; ce module produit les lettres et altérations réelles, jamais la
seule classe de hauteur.

Règles :

- lettres empilées par tierces (Fond. – 3e – 5e – 7e) ;
- altération calculée pour atteindre la classe de hauteur voulue ;
- `spelling_score` mesure l'écart maximal à une graphie usuelle (|alt| ≤ 2) :
  la lecture la mieux orthographiée est proposée, jamais imposée en silence.
"""

from __future__ import annotations

import re
from collections.abc import Iterable
from dataclasses import dataclass

from anamu.diminished.core import (
    DIM7_INTERVALS,
    DiminishedCollection,
    DiminishedReading,
    is_diminished7,
)
from anamu.diminished.core import readings as collection_readings

LETTERS: tuple[str, ...] = ("C", "D", "E", "F", "G", "A", "B")
LETTER_PC: dict[str, int] = {"C": 0, "D": 2, "E": 4, "F": 5, "G": 7, "A": 9, "B": 11}

_NAME_RE = re.compile(r"^([A-Ga-g])([#bx♯♭]*)$")


def _pc(value: int) -> int:
    return int(value) % 12


@dataclass(frozen=True, slots=True)
class SpelledNote:
    """Une note écrite : lettre + altération sémitonique (-3..3)."""

    letter: str
    alter: int

    def __post_init__(self) -> None:
        if self.letter.upper() not in LETTER_PC:
            raise ValueError(f"lettre illisible : {self.letter!r}")
        if not -3 <= int(self.alter) <= 3:
            raise ValueError(f"altération hors gabarit : {self.alter}")

    def name(self) -> str:
        sign = {3: "x", 2: "##", 1: "#", 0: "", -1: "b", -2: "bb", -3: "bbb"}[int(self.alter)]
        return f"{self.letter.upper()}{sign}"

    def pc(self) -> int:
        return _pc(LETTER_PC[self.letter.upper()] + int(self.alter))

    def to_dict(self) -> dict[str, object]:
        return {"letter": self.letter.upper(), "alter": int(self.alter), "name": self.name()}


def parse_note_name(value: str) -> SpelledNote:
    """`C#` | `Bb` | `Fx` | `Ebb` -> graphie. Non chromatique = erreur."""
    text = value.strip().replace("♯", "#").replace("♭", "b")
    match = _NAME_RE.match(text)
    if not match:
        raise ValueError(f"note illisible : {value!r}")
    alter = 0
    for symbol in match.group(2):
        alter += {"#": 1, "b": -1, "x": 2}[symbol]
    return SpelledNote(match.group(1), alter)


@dataclass(frozen=True, slots=True)
class DiminishedSpelling:
    """Graphie réelle des quatre sons, lettres empilées par tierces."""

    root: SpelledNote
    third: SpelledNote
    fifth: SpelledNote
    seventh: SpelledNote

    @property
    def notes(self) -> tuple[SpelledNote, ...]:
        return (self.root, self.third, self.fifth, self.seventh)

    @property
    def root_pc(self) -> int:
        return self.root.pc()

    @property
    def pcs(self) -> tuple[int, ...]:
        return tuple(note.pc() for note in self.notes)

    @property
    def spelling_score(self) -> int:
        """Altération la plus extrême employée (0 = graphie usuelle)."""
        return max(abs(int(note.alter)) for note in self.notes)

    @property
    def well_spelled(self) -> bool:
        return self.spelling_score <= 2

    def name(self) -> str:
        return f"{self.root.name()}°7"

    def to_dict(self) -> dict[str, object]:
        return {
            "root": self.root.name(),
            "notes": [note.name() for note in self.notes],
            "pcs": list(self.pcs),
            "spelling_score": self.spelling_score,
            "well_spelled": self.well_spelled,
            "label": self.name(),
        }


def _spell_from_root_name(root_name: str) -> DiminishedSpelling:
    root = parse_note_name(root_name)
    root_pc = root.pc()
    members: list[SpelledNote] = [root]
    for offset, letter_shift in zip(DIM7_INTERVALS[1:], (2, 4, 6), strict=True):
        letter = LETTERS[(LETTERS.index(root.letter.upper()) + letter_shift) % 7]
        natural = LETTER_PC[letter]
        target = _pc(root_pc + offset)
        alter = ((target - natural + 18) % 12) - 6
        if not -3 <= alter <= 3:
            raise ValueError(f"graphie hors gabarit pour {root_name!r} en {letter}")
        members.append(SpelledNote(letter, alter))
    return DiminishedSpelling(*members)  # type: ignore[arg-type]


def spell_diminished7(root_name: str) -> DiminishedSpelling:
    """Graphie réelle de la septième diminuée de fondamentale `root_name`."""
    spelling = _spell_from_root_name(root_name)
    if not is_diminished7(spelling.pcs):
        raise ValueError(f"graphie non diminuée : {root_name!r}")
    return spelling


def spell_reading(reading: DiminishedReading) -> DiminishedSpelling:
    """Graphie réelle d'une lecture (fondamentale → lettres empilées)."""
    root_pc = _pc(reading.root_pc)
    # lettre de fondamentale : on choisit la graphie la mieux orthographiée
    best: DiminishedSpelling | None = None
    for letter in LETTERS:
        natural = LETTER_PC[letter]
        alter = ((root_pc - natural + 18) % 12) - 6
        if not -3 <= alter <= 3:
            continue
        suffix = "#" * alter if alter > 0 else "b" * (-alter)
        try:
            candidate = _spell_from_root_name(f"{letter}{suffix}")
        except ValueError:
            continue
        if candidate.root_pc != root_pc:
            continue
        if best is None or candidate.spelling_score < best.spelling_score:
            best = candidate
    if best is None:
        raise ValueError(f"graphie introuvable pour la fondamentale {root_pc}")
    return best


def spelling_candidates(pcs: Iterable[int]) -> tuple[DiminishedSpelling, ...]:
    """Les quatre graphies réelles de la collection ; vide si non diminuée."""
    observed = tuple(int(v) % 12 for v in pcs)
    if not is_diminished7(observed):
        return ()
    return tuple(spell_reading(reading) for reading in collection_readings(observed))


def best_spelling(pcs: Iterable[int]) -> DiminishedSpelling | None:
    """Graphie la mieux orthographiée de la collection (score minimal, ordre stable)."""
    candidates = spelling_candidates(pcs)
    if not candidates:
        return None
    return min(candidates, key=lambda s: (s.spelling_score, s.root_pc))


def respell(spelling: DiminishedSpelling, new_root_name: str) -> DiminishedSpelling:
    """Réinterprétation enharmonique : même sonorité, autre fondamentale écrite.

    Les classes de hauteur sont conservées ; les lettres changent. C'est la
    réinterprétation attendue entre deux lectures d'une diminuée.
    """
    target = spell_diminished7(new_root_name)
    if DiminishedCollection(frozenset(spelling.pcs)).pcs != DiminishedCollection(
        frozenset(target.pcs)
    ).pcs:
        raise ValueError(
            f"réinterprétation impossible : {spelling.name()} et {target.name()} "
            f"n'appartiennent pas à la même collection"
        )
    return target


def enharmonic_shift(spelling: DiminishedSpelling, new_root_name: str) -> dict[str, str]:
    """Notes réécrites par la réinterprétation (graphie avant → après)."""
    target = respell(spelling, new_root_name)
    return {
        before.name(): after.name()
        for before, after in zip(spelling.notes, target.notes, strict=True)
        if before.name() != after.name()
    }
