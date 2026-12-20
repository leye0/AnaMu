"""Modes, échelles et degrés.

Un degré n'est jamais déduit d'une seule classe de hauteur : il est calculé par
rapport à un centre (tonique + mode) déclaré. Quand la hauteur n'appartient pas à
la collection du centre, il n'y a aucun degré — l'état ``no_matching_observation``
est préféré à un chiffrage forcé.
"""

from __future__ import annotations

from dataclasses import dataclass

from .pitch import LETTERS, NATURAL_PC, Pitch, PitchError

__all__ = [
    "CHORD_QUALITIES",
    "MODES",
    "Mode",
    "degree_alteration",
    "degree_name",
    "degrees_for_pc",
    "diatonic_quality",
    "is_diatonic_pc",
    "mode_by_name",
    "roman_for_degree",
    "scale_pcs",
    "scale_pitches",
]

_MAJOR_INTERVALS = (0, 2, 4, 5, 7, 9, 11)


@dataclass(frozen=True, slots=True)
class Mode:
    """Collection diatonique à sept degrés, définie par intervalles depuis la tonique."""

    name: str
    intervals: tuple[int, ...]
    aliases: tuple[str, ...] = ()
    minor_leaning: bool = False

    def __post_init__(self) -> None:
        if len(self.intervals) != 7 or len(set(self.intervals)) != 7:
            raise ValueError(f"le mode {self.name} doit porter sept hauteurs distinctes")
        if any(not 0 <= i < 12 for i in self.intervals):
            raise ValueError(f"intervalles hors 0-11 pour {self.name}")

    @property
    def pcs(self) -> frozenset[int]:
        return frozenset(self.intervals)


MODES: dict[str, Mode] = {}


def _register(mode: Mode) -> Mode:
    MODES[mode.name] = mode
    for alias in mode.aliases:
        MODES[alias] = mode
    return mode


_register(Mode("ionian", _MAJOR_INTERVALS, ("major", "majeur")))
_register(Mode("dorian", (0, 2, 3, 5, 7, 9, 10), minor_leaning=True))
_register(Mode("phrygian", (0, 1, 3, 5, 7, 8, 10), minor_leaning=True))
_register(Mode("lydian", (0, 2, 4, 6, 7, 9, 11)))
_register(Mode("mixolydian", (0, 2, 4, 5, 7, 9, 10)))
_register(Mode("aeolian", (0, 2, 3, 5, 7, 8, 10), ("natural_minor", "minor", "mineur"), True))
_register(Mode("locrian", (0, 1, 3, 5, 6, 8, 10), minor_leaning=True))
_register(Mode("harmonic_minor", (0, 2, 3, 5, 7, 8, 11), ("harmonic", "mineur harmonique"), True))
_register(Mode("melodic_minor", (0, 2, 3, 5, 7, 9, 11), ("jazz_minor", "mineur mélodique"), True))


def mode_by_name(name: str) -> Mode:
    key = name.strip().lower().replace("-", "_").replace(" ", "_")
    if key not in MODES:
        raise PitchError(f"mode inconnu: {name!r}")
    return MODES[key]


def scale_pcs(tonic_pc: int, mode: Mode | str) -> frozenset[int]:
    """Classes de hauteur de la collection, indépendamment de la graphie."""
    resolved = mode_by_name(mode) if isinstance(mode, str) else mode
    return frozenset((tonic_pc + interval) % 12 for interval in resolved.intervals)


def scale_pitches(tonic: Pitch, mode: Mode | str) -> tuple[Pitch, ...]:
    """Collection orthographiée : sept lettres consécutives à partir de la tonique."""
    resolved = mode_by_name(mode) if isinstance(mode, str) else mode
    start = LETTERS.index(tonic.letter)
    pitches = []
    for step, interval in enumerate(resolved.intervals):
        letter = LETTERS[(start + step) % 7]
        natural = NATURAL_PC[letter] - tonic.pc
        alter = interval - natural
        while alter > 6:
            alter -= 12
        while alter < -6:
            alter += 12
        pitches.append(Pitch(letter, alter))
    return tuple(pitches)


def degree_alteration(mode: Mode | str, degree: int) -> int:
    """Altération d'un degré par rapport au degré majeur homonyme (b3, #4, ...)."""
    resolved = mode_by_name(mode) if isinstance(mode, str) else mode
    if not 1 <= degree <= 7:
        raise PitchError(f"degré hors 1-7: {degree}")
    return resolved.intervals[degree - 1] - _MAJOR_INTERVALS[degree - 1]


def degrees_for_pc(tonic_pc: int, mode: Mode | str, pc: int) -> tuple[int, ...]:
    """Degrés possibles d'une classe de hauteur pour un centre donné.

    Retourne un tuple vide quand la hauteur est hors collection : aucune
    interprétation n'est inventée pour un centre qui ne la contient pas.
    """
    resolved = mode_by_name(mode) if isinstance(mode, str) else mode
    wanted = pc % 12
    return tuple(
        index + 1
        for index, interval in enumerate(resolved.intervals)
        if (tonic_pc + interval) % 12 == wanted
    )


def is_diatonic_pc(tonic_pc: int, mode: Mode | str, pc: int) -> bool:
    return bool(degrees_for_pc(tonic_pc, mode, pc))


def degree_name(degree: int, alteration: int = 0) -> str:
    """``V``, ``bVI``, ``#iv`` — degré chiffré avec son altération."""
    if not 1 <= degree <= 7:
        raise PitchError(f"degré hors 1-7: {degree}")
    prefix = "" if alteration == 0 else ("#" * alteration if alteration > 0 else "b" * -alteration)
    return f"{prefix}{degree}"


_ROMAN = {1: "I", 2: "II", 3: "III", 4: "IV", 5: "V", 6: "VI", 7: "VII"}


def roman_for_degree(degree: int, alteration: int = 0, minor: bool = False) -> str:
    """Chiffre romain du degré, casse conforme à la qualité (ii, vii° géré ailleurs)."""
    if not 1 <= degree <= 7:
        raise PitchError(f"degré hors 1-7: {degree}")
    prefix = "" if alteration == 0 else ("#" * alteration if alteration > 0 else "b" * -alteration)
    numeral = _ROMAN[degree]
    if minor:
        numeral = numeral.lower()
    return f"{prefix}{numeral}"


#: Qualités triadiques/septièmes reconnues par la collection diatonique.
CHORD_QUALITIES: dict[str, tuple[int, ...]] = {
    "maj": (0, 4, 7),
    "min": (0, 3, 7),
    "dim": (0, 3, 6),
    "aug": (0, 4, 8),
    "maj7": (0, 4, 7, 11),
    "min7": (0, 3, 7, 10),
    "dom7": (0, 4, 7, 10),
    "dim7": (0, 3, 6, 9),
    "min7b5": (0, 3, 6, 10),
    "min6": (0, 3, 7, 9),
    "maj6": (0, 4, 7, 9),
}


def diatonic_quality(tonic_pc: int, mode: Mode | str, root_pc: int, size: int = 3) -> str | None:
    """Qualité obtenue en empilant la collection (tierces exactes) sur une fondamentale.

    ``size`` vaut 3 (triade) ou 4 (accord de septième). Retourne ``None`` quand la
    fondamentale n'est pas dans la collection du centre.
    """
    if size not in (3, 4):
        raise PitchError(f"empilement attendu 3 ou 4: {size}")
    resolved = mode_by_name(mode) if isinstance(mode, str) else mode
    if root_pc not in scale_pcs(tonic_pc, resolved):
        return None
    degrees = resolved.intervals
    start = next(i for i, interval in enumerate(degrees) if (tonic_pc + interval) % 12 == root_pc)
    built = [(tonic_pc + degrees[(start + 2 * step) % 7]) % 12 for step in range(size)]
    intervals = tuple(sorted((p - root_pc) % 12 for p in built))
    for quality, shape in CHORD_QUALITIES.items():
        if len(shape) == size and shape == intervals:
            return quality
    return None