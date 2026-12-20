"""Hauteurs, tonalités et degrés — H05 (dominantes secondaires et cibles locales).

Module pur (aucun DSP, aucune I/O). L'orthographe est **exacte** : une hauteur
est une lettre + une altération ; la classe de hauteur en découle et n'est
jamais la source d'une graphie. Une collection est sept lettres consécutives
depuis la tonique ; l'altération de chaque degré est dérivée de l'intervalle
visé, jamais de la seule classe de hauteur.

Vocabulaire utile au chantier : la **dominante d'un degré cible** (sensible du
degré cible) et les altérations relatives à la tonalité de référence, base de
la preuve chromatique d'une dominante secondaire.
"""

from __future__ import annotations

from dataclasses import dataclass

__all__ = [
    "LETTERS",
    "MAJOR_INTERVALS",
    "MINOR_INTERVALS",
    "Key",
    "Pitch",
    "TonicizationError",
    "degree_alteration",
    "degree_pitch",
    "diatonic_quality",
    "fifths_distance",
    "leading_tone_pitch",
    "parse_pitch",
    "pitch_class",
    "scale_pcs",
]

LETTERS: tuple[str, ...] = ("C", "D", "E", "F", "G", "A", "B")

_NATURAL_PC: dict[str, int] = {"C": 0, "D": 2, "E": 4, "F": 5, "G": 7, "A": 9, "B": 11}

_ACCIDENTALS: dict[str, int] = {
    "#": 1,
    "♯": 1,
    "b": -1,
    "♭": -1,
    "x": 2,
    "X": 2,
    "##": 2,
    "bb": -2,
}

_ALTER_TEXT: dict[int, str] = {-2: "bb", -1: "b", 0: "", 1: "#", 2: "##"}

#: Intervalles diatoniques depuis la tonique (semitons).
MAJOR_INTERVALS: tuple[int, ...] = (0, 2, 4, 5, 7, 9, 11)
MINOR_INTERVALS: tuple[int, ...] = (0, 2, 3, 5, 7, 8, 10)

#: Qualités diatoniques des triades sur chaque degré (index degré-1).
_MAJOR_TRIADS: tuple[str, ...] = ("maj", "min", "min", "maj", "maj", "min", "dim")
_MINOR_TRIADS: tuple[str, ...] = ("min", "dim", "maj", "min", "min", "maj", "maj")


class TonicizationError(ValueError):
    """Hauteur, tonalité ou degré illisible."""


@dataclass(frozen=True, slots=True)
class Pitch:
    """Hauteur orthographiée : lettre + altération exacte."""

    letter: str
    alter: int = 0

    def __post_init__(self) -> None:
        if self.letter not in _NATURAL_PC:
            raise TonicizationError(f"lettre illisible: {self.letter!r}")
        if self.alter < -2 or self.alter > 2:
            raise TonicizationError(f"altération hors limites: {self.alter}")

    @property
    def pc(self) -> int:
        return (_NATURAL_PC[self.letter] + self.alter) % 12

    @property
    def name(self) -> str:
        return f"{self.letter}{_ALTER_TEXT[self.alter]}"

    def transpose(self, semitones: int) -> Pitch:
        """Transposition diatonique par lettres n'est pas prévue ici.

        La transposition chromatique exacte conserve la lettre quand elle reste
        disponible, sinon elle suit l'index de lettre le plus proche. Utile pour
        les voix de résolution (sensible → tonique) sans fabriquer de graphie
        impossible.
        """
        target_pc = (self.pc + semitones) % 12
        best: Pitch | None = None
        for letter in LETTERS:
            for alter in (-2, -1, 0, 1, 2):
                candidate = Pitch(letter, alter)
                if candidate.pc != target_pc:
                    continue
                if best is None or _spelling_cost(candidate, self) < _spelling_cost(best, self):
                    best = candidate
        if best is None:  # pragma: no cover - couvert par la borne d'altération
            raise TonicizationError(f"aucune graphie pour {semitones} demi-tons depuis {self.name}")
        return best

    def __str__(self) -> str:  # pragma: no cover - confort d'affichage
        return self.name


def _spelling_cost(candidate: Pitch, origin: Pitch) -> tuple[int, int, int]:
    letter_index = LETTERS.index(candidate.letter)
    origin_index = LETTERS.index(origin.letter)
    letter_distance = min((letter_index - origin_index) % 7, (origin_index - letter_index) % 7)
    return (abs(candidate.alter), letter_distance, abs(candidate.alter - origin.alter))


def parse_pitch(text: str) -> Pitch:
    """Analyse ``C``, ``F#``, ``Bb``, ``Ebb``, ``F♯``."""
    raw = text.strip()
    if not raw:
        raise TonicizationError("hauteur vide")
    letter = raw[0].upper()
    if letter not in _NATURAL_PC:
        raise TonicizationError(f"lettre illisible: {text!r}")
    rest = raw[1:]
    if rest == "":
        return Pitch(letter, 0)
    alter = 0
    cursor = 0
    while cursor < len(rest):
        chunk = rest[cursor : cursor + 2]
        if chunk in _ACCIDENTALS:
            alter += _ACCIDENTALS[chunk]
            cursor += 2
            continue
        char = rest[cursor]
        if char not in _ACCIDENTALS:
            raise TonicizationError(f"altération illisible: {text!r}")
        alter += _ACCIDENTALS[char]
        cursor += 1
    if alter < -2 or alter > 2:
        raise TonicizationError(f"altération hors limites: {text!r}")
    return Pitch(letter, alter)


def pitch_class(text: str | Pitch) -> int:
    """Classe de hauteur d'une graphie ou d'une hauteur."""
    return text.pc if isinstance(text, Pitch) else parse_pitch(text).pc


@dataclass(frozen=True, slots=True)
class Key:
    """Tonalité : tonique orthographiée + mode ``major`` / ``minor``."""

    tonic: Pitch
    mode: str = "major"

    def __post_init__(self) -> None:
        if self.mode not in ("major", "minor"):
            raise TonicizationError(f"mode illisible: {self.mode!r}")

    @property
    def tonic_pc(self) -> int:
        return self.tonic.pc

    @property
    def intervals(self) -> tuple[int, ...]:
        return MAJOR_INTERVALS if self.mode == "major" else MINOR_INTERVALS

    @property
    def name(self) -> str:
        mode_text = "majeur" if self.mode == "major" else "mineur"
        return f"{self.tonic.name} {mode_text}"

    def scale_pcs(self) -> tuple[int, ...]:
        """Classes de hauteur de la collection (mineur **naturel** en mineur)."""
        return tuple((self.tonic_pc + interval) % 12 for interval in self.intervals)

    def degree_pitch(self, degree: int) -> Pitch:
        """Graphie exacte du degré 1–7 (lettres consécutives depuis la tonique)."""
        return degree_pitch(self, degree)

    def degree_alteration(self, degree: int) -> int:
        return degree_alteration(self, degree)

    def diatonic_quality(self, degree: int) -> str:
        return diatonic_quality(self, degree)

    def leading_tone_pitch(self, degree: int) -> Pitch:
        """Sensible du degré cible : demi-ton sous sa fondamentale (graphie exacte)."""
        return leading_tone_pitch(self, degree)

    def __str__(self) -> str:  # pragma: no cover - confort d'affichage
        return self.name


def _check_degree(degree: int) -> int:
    if not isinstance(degree, int) or not 1 <= degree <= 7:
        raise TonicizationError(f"degré hors 1-7: {degree!r}")
    return degree


def scale_pcs(key: Key) -> tuple[int, ...]:
    return key.scale_pcs()


def degree_pitch(key: Key, degree: int) -> Pitch:
    """Graphie du degré : lettre de la tonique décalée, altération dérivée."""
    _check_degree(degree)
    tonic_index = LETTERS.index(key.tonic.letter)
    letter = LETTERS[(tonic_index + degree - 1) % 7]
    target_pc = (key.tonic_pc + key.intervals[degree - 1]) % 12
    natural = _NATURAL_PC[letter]
    for alter in (0, 1, -1, 2, -2):
        if (natural + alter) % 12 == target_pc:
            return Pitch(letter, alter)
    raise TonicizationError(f"degré illisible: {degree} dans {key.name}")  # pragma: no cover


def degree_alteration(key: Key, degree: int) -> int:
    """Altération du degré relativement au majeur de la même tonique.

    0 si le degré partage la graphie du majeur ; −1 pour le 3e/6e/7e du
    mineur naturel, etc. Sert à la preuve chromatique (une dominante
    secondaire porte une altération absente de la collection de référence).
    """
    _check_degree(degree)
    pitch = degree_pitch(key, degree)
    major_pitch = degree_pitch(Key(key.tonic, "major"), degree)
    return pitch.alter - major_pitch.alter


def diatonic_quality(key: Key, degree: int) -> str:
    """Qualité de la triade diatonique sur ce degré."""
    _check_degree(degree)
    table = _MAJOR_TRIADS if key.mode == "major" else _MINOR_TRIADS
    return table[degree - 1]


def leading_tone_pitch(key: Key, degree: int) -> Pitch:
    """Sensible du degré cible : fondamentale du degré moins un demi-ton exact.

    La graphie suit la lettre inférieure si elle donne le bon demi-ton
    (``B`` sous ``C``), sinon la lettre du degré avec altération négative
    (``F#`` sous ``G``, ``C#`` sous ``D``).
    """
    root = degree_pitch(key, degree)
    semitone_below_pc = (root.pc - 1) % 12
    letter_index = LETTERS.index(root.letter)
    lower_letter = LETTERS[(letter_index - 1) % 7]
    lower_natural = _NATURAL_PC[lower_letter]
    for alter in (0, 1, -1, 2, -2):
        if (lower_natural + alter) % 12 == semitone_below_pc:
            return Pitch(lower_letter, alter)
    for alter in (0, -1, 1, -2, 2):  # pragma: no cover - repli jamais atteint sur les 7 lettres
        if (root.pc + alter) % 12 == semitone_below_pc:
            return Pitch(root.letter, alter)
    raise TonicizationError(f"sensible illisible pour le degré {degree}")  # pragma: no cover


def fifths_distance(key: Key, degree: int) -> int:
    """Distance en quintes du degré cible depuis la tonique (éloignement simple).

    0 pour le degré 1 ; positif vers le cycle des quintes descendantes
    (le degré 5 est à −1 quinte, le degré 2 à +2 quintes...). Sert à classer
    les cibles locales éloignées, sans certifier aucune modulation.
    """
    _check_degree(degree)
    # Position sur le cycle de quintes : 1 → 0, 5 → −1, 2 → +2, 6 → −3, 3 → +4,
    # 7 → −5, 4 → +1 (formule issue des intervalles majeurs).
    table = {1: 0, 5: -1, 2: 2, 6: -3, 3: 4, 7: -5, 4: 1}
    base = table[degree]
    if key.mode == "minor" and degree in (6, 7):
        # Le mineur naturel b6/b7 décale le cycle : on garde la distance du
        # degré diatonique, signalée comme approximation déclarée.
        return base
    return base
