"""Hauteurs, degres et orthographe — primitives du module harmonique (C03).

Toutes les hauteurs sont des classes de hauteur (pitch class) 0..11 avec C = 0.
Le module ne depend que de la bibliotheque standard : il est consomme par
`anamu.harmony.chords`, jamais l'inverse, et ne connait ni le document, ni le
registre d'operations (frontiere C03 — architecture.md §1).

Conventions :
- les degres vont de 1 a 7 ; `alter` est semitonique **par rapport a la gamme**
  du contexte (-1 = bemol, +1 =Diese) ;
- l'orthographe (lettre + alteration) est derivee du degre, jamais de la classe
  de hauteur seule : `Db` s'ecrit `bII` en `C` majeur, `Bb` s'ecrit `bVII`.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import Literal

Mode = Literal["major", "minor"]

PC_SHARP: tuple[str, ...] = ("C", "C#", "D", "D#", "E", "F", "F#", "G", "G#", "A", "A#", "B")
PC_FLAT: tuple[str, ...] = ("C", "Db", "D", "Eb", "E", "F", "Gb", "G", "Ab", "A", "Bb", "B")

LETTERS: tuple[str, ...] = ("C", "D", "E", "F", "G", "A", "B")
LETTER_PC: dict[str, int] = {"C": 0, "D": 2, "E": 4, "F": 5, "G": 7, "A": 9, "B": 11}

MAJOR_STEPS: tuple[int, ...] = (0, 2, 4, 5, 7, 9, 11)
NATURAL_MINOR_STEPS: tuple[int, ...] = (0, 2, 3, 5, 7, 8, 10)
#: harmonique : la septieme est le sensible (utile pour le degre 7 altere)
HARMONIC_MINOR_STEPS: tuple[int, ...] = (0, 2, 3, 5, 7, 8, 11)

ALTER_SIGN: dict[int, str] = {-2: "bb", -1: "b", 0: "", 1: "#", 2: "##"}

_NAME_RE = re.compile(r"^([A-Ga-g])([#b♯♭]*|x)$")


def pc(value: int) -> int:
    """Classe de hauteur normalisee dans 0..11."""
    return int(value) % 12


def pc_name(pitch_class: int, *, flats: bool = False) -> str:
    """Nom standard (dièses par défaut, bémols si demandé)."""
    table = PC_FLAT if flats else PC_SHARP
    return table[pc(pitch_class)]


def accidental(diff: int) -> str:
    """Texte d'une alteration semitonique (-2..2), hors gabarit = vide."""
    return ALTER_SIGN.get(int(diff), "")


def _wrap_diff(raw: int) -> int:
    """Ramene une difference pc->lettre dans -6..6 puis dans le gabarit -2..2."""
    value = raw % 12
    if value > 6:
        value -= 12
    if abs(value) > 2:
        return 0
    return value


def letter_index(tonic_name: str) -> int:
    """Index de lettre (0 = C) d'une tonique ecrite (ex. 'Bb' -> 1)."""
    match = _NAME_RE.match(tonic_name.strip())
    if not match:
        raise ValueError(f"tonique illisible: {tonic_name!r}")
    return LETTERS.index(match.group(1).upper())


def parse_tonic(value: str) -> int:
    """'C' | 'F#' | 'Bb' | 'do'?  -> classe de hauteur. Non chromatique = erreur."""
    text = value.strip().replace("♯", "#").replace("♭", "b")
    match = _NAME_RE.match(text)
    if not match:
        raise ValueError(f"tonique illisible: {value!r}")
    base = LETTER_PC[match.group(1).upper()]
    alter = 0
    for symbol in match.group(2):
        if symbol == "#":
            alter += 1
        elif symbol == "b":
            alter -= 1
        elif symbol == "x":
            alter += 2
    return pc(base + alter)


_MODE_WORDS = {
    "major": "major",
    "maj": "major",
    "majeur": "major",
    "ionien": "major",
    "minor": "minor",
    "min": "minor",
    "mineur": "minor",
    "aeolien": "minor",
}


@dataclass(frozen=True, slots=True)
class Key:
    """Tonalite : tonique (classe de hauteur) + mode.

    `degree_pc` construit sur la gamme naturelle du mode ; le mode mineur
    utilise la gamme naturelle (le degre sensible est exprime par `alter=1`),
    ce qui permet de representer `iv` naturel et `V` harmonique sans ambiguity.

    `tonic_letter` conserve la lettre ecrite de la tonique (`'Bb'` reste un `B`,
    pas un `A#`). Il est sans effet sur l'identite (egalite) de la tonalite ;
    construit a la main sans lettre, la derivation choisit la lettre au cout
    minimal puis prefere le diese (voir `tonic_letter_index`).
    """

    tonic: int
    mode: Mode = "major"
    tonic_letter: int | None = field(default=None, compare=False)

    def __post_init__(self) -> None:
        object.__setattr__(self, "tonic", pc(self.tonic))
        if self.mode not in ("major", "minor"):
            raise ValueError(f"mode inconnu: {self.mode!r}")
        if self.tonic_letter is not None and not 0 <= int(self.tonic_letter) <= 6:
            raise ValueError(f"index de lettre attendu entre 0 et 6: {self.tonic_letter}")

    # -- construction ------------------------------------------------------ #

    @classmethod
    def parse(cls, value: str, mode: Mode | str | None = None) -> Key:
        """Parse `'C'`, `'Bb'`, `'C majeur'`, `'Am'` (tonique + mode optionnel)."""
        text = value.strip()
        if not text:
            raise ValueError("tonalite vide")
        parts = text.split()
        name = parts[0]
        resolved: str | None = None
        if len(parts) > 1:
            resolved = _MODE_WORDS.get(parts[1].lower())
            if resolved is None:
                raise ValueError(f"mode illisible: {parts[1]!r}")
        elif len(parts) == 1 and name.lower().endswith("m") and len(name) > 1:
            # 'Am' / 'C#m' : m final = mineur, sauf 'Amaj'
            if not name.lower().endswith("maj"):
                resolved = "minor"
                name = name[:-1]
        if mode is not None:
            resolved = _MODE_WORDS.get(str(mode).lower())
            if resolved is None:
                raise ValueError(f"mode inconnu: {mode!r}")
        return cls(
            tonic=parse_tonic(name),
            mode=resolved or "major",  # type: ignore[arg-type]
            tonic_letter=letter_index(name),
        )

    # -- gammes ------------------------------------------------------------ #

    @property
    def steps(self) -> tuple[int, ...]:
        return MAJOR_STEPS if self.mode == "major" else NATURAL_MINOR_STEPS

    @property
    def scale(self) -> tuple[int, ...]:
        return tuple(pc(self.tonic + step) for step in self.steps)

    @property
    def scale_set(self) -> frozenset[int]:
        return frozenset(self.scale)

    def diatonic(self, pitch_class: int) -> bool:
        return pc(pitch_class) in self.scale_set

    def degree_pc(self, degree: int, alter: int = 0) -> int:
        """Classe de hauteur du degre 1..7 (alter semitonique relatif a la gamme)."""
        if degree < 1 or degree > 7:
            raise ValueError(f"degres attendus entre 1 et 7: {degree}")
        return pc(self.tonic + self.steps[degree - 1] + alter)

    # -- orthographe ------------------------------------------------------ #

    @property
    def tonic_letter_index(self) -> int:
        """Index de lettre de la tonique (stocke a l'analyse, sinon derive).

        Derivation sans nom : lettre au cout minimal puis preference pour le
        diese (`F#` plutot que `Gb`). `Key.parse` conserve toujours la lettre.
        """
        if self.tonic_letter is not None:
            return int(self.tonic_letter)
        tonic = self.tonic
        best_index, best_key = 0, (99, 99)
        for index, letter in enumerate(LETTERS):
            diff = _wrap_diff(tonic - LETTER_PC[letter])
            rank = (abs(diff), 0 if diff >= 0 else 1)
            if rank < best_key:
                best_index, best_key = index, rank
        return best_index

    def letter(self, degree: int) -> str:
        if degree < 1 or degree > 7:
            raise ValueError(f"degres attendus entre 1 et 7: {degree}")
        return LETTERS[(self.tonic_letter_index + degree - 1) % 7]

    def spelling(self, degree: int, alter: int = 0) -> str:
        """Orthographe du degre : lettre deduite du degre + alteration semitonique."""
        letter = self.letter(degree)
        diff = _wrap_diff(self.degree_pc(degree, alter) - LETTER_PC[letter])
        return letter + accidental(diff)

    def spelling_of(self, pitch_class: int, *, prefer: str = "sharp") -> str:
        """Orthographe d'une classe de hauteur dans cette tonalite.

        Plusieurs orthographes ont le meme cout (|alter| minimal) : `prefer`
        arbitre alors `"sharp"` (defaut, comme `pc_name`) ou `"flat"`. Ex. en
        `C` majeur, 1 vaut `C#` en sharp et `Db` en flat (bII napolitain).
        """
        if prefer not in ("sharp", "flat"):
            raise ValueError(f"preference inconnue: {prefer!r}")
        pitch = pc(pitch_class)
        found: list[tuple[int, int, int, str]] = []
        for degree in range(1, 8):
            for alter in range(-2, 3):
                if self.degree_pc(degree, alter) != pitch:
                    continue
                sign_rank = (0 if alter >= 0 else 1) if prefer == "sharp" else (0 if alter <= 0 else 1)
                found.append((abs(alter), sign_rank, degree, self.spelling(degree, alter)))
        if not found:  # pragma: no cover - 12 classes toujours atteignables
            raise ValueError(f"classe de hauteur illisible: {pitch}")
        return min(found)[3]

    def to_dict(self) -> dict[str, str]:
        return {"tonic": self.spelling(1), "mode": self.mode}


__all__ = [
    "ALTER_SIGN",
    "HARMONIC_MINOR_STEPS",
    "LETTERS",
    "LETTER_PC",
    "MAJOR_STEPS",
    "Mode",
    "NATURAL_MINOR_STEPS",
    "PC_FLAT",
    "PC_SHARP",
    "Key",
    "accidental",
    "letter_index",
    "parse_tonic",
    "pc",
    "pc_name",
]