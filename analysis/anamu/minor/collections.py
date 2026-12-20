"""Collections mineures et degrés variables.

H08 — Mineur naturel, harmonique, mélodique et inflexions de degrés.

Module pur (aucun DSP, aucune I/O) qui modélise les trois formes du mineur et
les **degrés variables** (6 et 7) dont l'inflexion distingue ces formes :

- mineur naturel (éolien) : ``b6``, ``b7`` ;
- mineur harmonique : ``b6``, ``7`` (sensible haussée) ;
- mineur mélodique **ascendant** : ``6``, ``7`` (sixte haussée + sensible) ;
- mineur mélodique **descendant** : ``b7``, ``b6`` (identique au naturel).

La troisième (b3) est constante dans les trois formes ; seuls les degrés 6 et 7
sont variables. Aucun degré n'est fabriqué hors collection : une hauteur
extérieure renvoie ``no_matching_observation`` (``None``) plutôt qu'un chiffrage
forcé.

Orthographe exacte : une collection est sept lettres consécutives depuis la
tonique ; l'altération de chaque lettre est dérivée de l'interval visé, jamais
de la seule classe de hauteur.
"""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum

__all__ = [
    "FORM_INTERVALS",
    "FORM_VARIABLE_STATES",
    "LETTERS",
    "LOWERED_SEVENTH_INTERVAL",
    "LOWERED_SIXTH_INTERVAL",
    "RAISED_SEVENTH_INTERVAL",
    "RAISED_SIXTH_INTERVAL",
    "VARIABLE_DEGREES",
    "Inflection",
    "MinorError",
    "MinorForm",
    "Pitch",
    "VariableDegree",
    "degree_for_pitch",
    "degree_for_pc",
    "degree_interval",
    "form_for_variable_states",
    "inflection_of_interval",
    "interval_for_degree",
    "is_variable_degree",
    "major_degree_alteration",
    "minor_scale",
    "parse_pitch",
    "pitch_class",
    "variable_degree_state",
    "variable_states_for_form",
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
}

_ALTER_TEXT: dict[int, str] = {-2: "bb", -1: "b", 0: "", 1: "#", 2: "##"}

#: Intervalles des degrés variables depuis la tonique (semitons).
RAISED_SIXTH_INTERVAL = 9
LOWERED_SIXTH_INTERVAL = 8
RAISED_SEVENTH_INTERVAL = 11
LOWERED_SEVENTH_INTERVAL = 10

#: Les degrés variables du mineur : la sixte et la septième.
VARIABLE_DEGREES: tuple[int, ...] = (6, 7)

_MAJOR_INTERVALS: tuple[int, ...] = (0, 2, 4, 5, 7, 9, 11)


class MinorError(ValueError):
    """Entrée illisible ou degré hors périmètre."""


@dataclass(frozen=True, slots=True)
class Pitch:
    """Lettre + altération ; la classe de hauteur en est dérivée."""

    letter: str
    alter: int = 0

    def __post_init__(self) -> None:
        letter = self.letter.upper() if len(self.letter) == 1 else self.letter
        if letter not in LETTERS:
            raise MinorError(f"lettre inconnue: {self.letter!r}")
        if abs(self.alter) > 2:
            raise MinorError(f"altération hors périmètre: {self.alter}")
        object.__setattr__(self, "letter", letter)

    @property
    def pc(self) -> int:
        return (NATURAL_PC[self.letter] + self.alter) % 12

    @property
    def name(self) -> str:
        return f"{self.letter}{_ALTER_TEXT[self.alter]}"


def parse_pitch(text: str) -> Pitch:
    """``C``, ``F#``, ``Bb``, ``Ebb`` — graphie exacte en objet :class:`Pitch`."""
    raw = text.strip().replace("♯", "#").replace("♭", "b")
    if not raw:
        raise MinorError("graphie vide")
    letter = raw[0].upper()
    if letter not in LETTERS:
        raise MinorError(f"lettre inconnue: {text!r}")
    alter = 0
    rest = raw[1:]
    if rest in ("x", "X"):
        alter = 2
    else:
        for symbol in rest:
            if symbol == "#":
                alter += 1
            elif symbol == "b":
                alter -= 1
            else:
                raise MinorError(f"altération illisible: {text!r}")
    return Pitch(letter, alter)


def pitch_class(value: Pitch | str) -> int:
    """Classe de hauteur 0-11 d'une graphie ou d'un :class:`Pitch`."""
    pitch = parse_pitch(value) if isinstance(value, str) else value
    return pitch.pc


class Inflection(str, Enum):
    """Inflexion d'un degré variable par rapport au mineur naturel."""

    LOWERED = "lowered"  # b6 / b7 — sixte basse, sous-tonique
    RAISED = "raised"  # 6 / 7 — sixte haussée, sensible haussée


class MinorForm(str, Enum):
    """Les trois formes du mineur, direction explicite pour le mélodique."""

    NATURAL = "natural"
    HARMONIC = "harmonic"
    MELODIC_ASC = "melodic_asc"
    MELODIC_DESC = "melodic_desc"


@dataclass(frozen=True, slots=True)
class VariableDegree:
    """Un degré variable (6 ou 7) avec son inflexion."""

    degree: int
    inflection: Inflection

    def __post_init__(self) -> None:
        if self.degree not in VARIABLE_DEGREES:
            raise MinorError(f"degré variable attendu 6 ou 7: {self.degree}")

    @property
    def interval(self) -> int:
        return interval_for_degree(self.degree, self.inflection)

    @property
    def label(self) -> str:
        """``b6``, ``6``, ``b7``, ``7`` — libellé du degré chiffré."""
        prefix = "b" if self.inflection is Inflection.LOWERED else ""
        return f"{prefix}{self.degree}"

    @property
    def is_raised_sixth(self) -> bool:
        return self.degree == 6 and self.inflection is Inflection.RAISED

    @property
    def is_raised_seventh(self) -> bool:
        return self.degree == 7 and self.inflection is Inflection.RAISED


#: Intervalles des collections, indexés par degré (1-7).
FORM_INTERVALS: dict[MinorForm, tuple[int, ...]] = {
    MinorForm.NATURAL: (0, 2, 3, 5, 7, 8, 10),
    MinorForm.HARMONIC: (0, 2, 3, 5, 7, 8, 11),
    MinorForm.MELODIC_ASC: (0, 2, 3, 5, 7, 9, 11),
    MinorForm.MELODIC_DESC: (0, 2, 3, 5, 7, 8, 10),
}

#: États des degrés variables dans chaque forme.
FORM_VARIABLE_STATES: dict[MinorForm, dict[int, Inflection]] = {
    MinorForm.NATURAL: {6: Inflection.LOWERED, 7: Inflection.LOWERED},
    MinorForm.HARMONIC: {6: Inflection.LOWERED, 7: Inflection.RAISED},
    MinorForm.MELODIC_ASC: {6: Inflection.RAISED, 7: Inflection.RAISED},
    MinorForm.MELODIC_DESC: {6: Inflection.LOWERED, 7: Inflection.LOWERED},
}


def interval_for_degree(degree: int, inflection: Inflection) -> int:
    """Interval exact depuis la tonique pour un degré variable inflechi."""
    if degree not in VARIABLE_DEGREES:
        raise MinorError(f"degré variable attendu 6 ou 7: {degree}")
    if degree == 6:
        return RAISED_SIXTH_INTERVAL if inflection is Inflection.RAISED else LOWERED_SIXTH_INTERVAL
    return RAISED_SEVENTH_INTERVAL if inflection is Inflection.RAISED else LOWERED_SEVENTH_INTERVAL


def inflection_of_interval(degree: int, interval: int) -> Inflection:
    """Inflexion correspondant à un interval observé depuis la tonique."""
    if degree not in VARIABLE_DEGREES:
        raise MinorError(f"degré variable attendu 6 ou 7: {degree}")
    target = interval % 12
    raised = RAISED_SIXTH_INTERVAL if degree == 6 else RAISED_SEVENTH_INTERVAL
    if target == raised:
        return Inflection.RAISED
    lowered = LOWERED_SIXTH_INTERVAL if degree == 6 else LOWERED_SEVENTH_INTERVAL
    if target == lowered:
        return Inflection.LOWERED
    raise MinorError(f"interval {interval} ni sixte ni septième pour le degré {degree}")


def is_variable_degree(degree: int) -> bool:
    return degree in VARIABLE_DEGREES


def variable_states_for_form(form: MinorForm) -> dict[int, Inflection]:
    """États des degrés 6 et 7 dans une forme, sans copie mutable externe."""
    return dict(FORM_VARIABLE_STATES[form])


def variable_degree_state(form: MinorForm, degree: int) -> VariableDegree:
    """État du degré variable ``degree`` dans la forme ``form``."""
    if degree not in VARIABLE_DEGREES:
        raise MinorError(f"degré variable attendu 6 ou 7: {degree}")
    return VariableDegree(degree, FORM_VARIABLE_STATES[form][degree])


def form_for_variable_states(
    sixth: Inflection, seventh: Inflection
) -> tuple[MinorForm, ...]:
    """Formes dont les degrés 6 et 7 portent exactement ces inflexions.

    Le mineur mélodique descendant coïncide avec le naturel : les deux sont
    retournés quand les deux degrés sont baissés.
    """
    matches = [
        form
        for form, states in FORM_VARIABLE_STATES.items()
        if states[6] == sixth and states[7] == seventh
    ]
    return tuple(matches)


def minor_scale(tonic: Pitch | str, form: MinorForm) -> tuple[Pitch, ...]:
    """Collection orthographiée : sept lettres consécutives depuis la tonique."""
    root = parse_pitch(tonic) if isinstance(tonic, str) else tonic
    intervals = FORM_INTERVALS[form]
    start = LETTERS.index(root.letter)
    pitches: list[Pitch] = []
    for step, interval in enumerate(intervals):
        letter = LETTERS[(start + step) % 7]
        natural = NATURAL_PC[letter] - root.pc
        alter = interval - natural
        while alter > 6:
            alter -= 12
        while alter < -6:
            alter += 12
        if abs(alter) > 2:
            raise MinorError(f"altération hors périmètre au degré {step + 1}: {alter}")
        pitches.append(Pitch(letter, alter))
    return tuple(pitches)


def degree_for_pitch(
    tonic: Pitch | str, form: MinorForm, pitch: Pitch | str
) -> int | None:
    """Degré 1-7 de la graphie exacte dans la collection, ou ``None``.

    La correspondance exige la **même graphie** (lettre + altération) que la
    collection orthographiée : ``A#`` n'est pas le ``Bb`` de do mineur. Retour
    ``None`` = ``no_matching_observation`` : aucun degré n'est inventé.
    """
    root = parse_pitch(tonic) if isinstance(tonic, str) else tonic
    target = parse_pitch(pitch) if isinstance(pitch, str) else pitch
    for index, interval in enumerate(FORM_INTERVALS[form]):
        letter = LETTERS[(LETTERS.index(root.letter) + index) % 7]
        natural = NATURAL_PC[letter] - root.pc
        alter = interval - natural
        while alter > 6:
            alter -= 12
        while alter < -6:
            alter += 12
        if target.letter == letter and target.alter == alter:
            return index + 1
    return None


def degree_for_pc(tonic: int, form: MinorForm, pc: int) -> tuple[int, ...]:
    """Degrés possibles d'une classe de hauteur pour un centre mineur.

    Route MIDI / sans graphie : les degrés sont ceux dont l'interval coïncide
    modulo 12. Tuple vide = ``no_matching_observation``.
    """
    wanted = pc % 12
    return tuple(
        index + 1
        for index, interval in enumerate(FORM_INTERVALS[form])
        if (tonic % 12 + interval) % 12 == wanted
    )


def degree_interval(tonic: Pitch | str, pitch: Pitch | str) -> int:
    """Interval exact en semitons depuis la tonique (0-11)."""
    root = parse_pitch(tonic) if isinstance(tonic, str) else tonic
    target = parse_pitch(pitch) if isinstance(pitch, str) else pitch
    return (target.pc - root.pc) % 12


def major_degree_alteration(degree: int, interval: int) -> int:
    """Altération du degré par rapport au degré majeur homonyme (``b3``, ``6``)."""
    if not 1 <= degree <= 7:
        raise MinorError(f"degré hors 1-7: {degree}")
    return interval - _MAJOR_INTERVALS[degree - 1]
