"""Fondements tonals minimaux pour les cadences (chantier 04).

Coordonnees exactes : classes de hauteur 0-11 (0 = Do), degrés d'échelle 1-7
avec altération en demi-tons. Aucune théorie de cadence ici : uniquement le
cadre tonal nécessaire à la classification et à la planification.
"""

from __future__ import annotations

import re
from collections.abc import Mapping
from dataclasses import dataclass
from enum import Enum
from typing import Any

PC_COUNT = 12
MINOR_NATURAL = (0, 2, 3, 5, 7, 8, 10)
MINOR_HARMONIC = (0, 2, 3, 5, 7, 8, 11)
MINOR_MELODIC_ASC = (0, 2, 3, 5, 7, 9, 11)
MAJOR_SCALE = (0, 2, 4, 5, 7, 9, 11)

PC_NAMES = ("C", "C#", "D", "D#", "E", "F", "F#", "G", "G#", "A", "A#", "B")
_FLAT_NAMES = {1: "Db", 3: "Eb", 6: "Gb", 8: "Ab", 10: "Bb"}
_PC_BY_NAME = {name: pc for pc, name in enumerate(PC_NAMES)}
_PC_BY_NAME.update({name: pc for name, pc in _FLAT_NAMES.items()})
_PC_BY_NAME.update(
    {
        "E#": 5,
        "B#": 0,
        "Fb": 4,
        "Cb": 11,
        "Dbb": 1,
        "Abb": 7,
        "Bbb": 9,
        "Gbb": 5,
        "Ebb": 2,
    }
)


class Mode(str, Enum):
    MAJOR = "major"
    MINOR = "minor"


@dataclass(frozen=True, slots=True)
class Degree:
    """Degre d'echelle 1-7 avec alteration en demi-tons (ex. #5 = +1)."""

    number: int
    alteration: int = 0

    def __post_init__(self) -> None:
        if self.number < 1 or self.number > 7:
            raise ValueError(f"degre hors 1-7: {self.number}")

    def transpose(self, steps: int) -> Degree:
        """Avance de `steps` degrés diatoniques, en conservant l'altération."""
        zero = self.number - 1 + steps
        return Degree((zero % 7) + 1, self.alteration)

    def to_dict(self) -> dict[str, Any]:
        return {"number": self.number, "alteration": self.alteration}

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> Degree:
        return cls(number=int(data["number"]), alteration=int(data.get("alteration", 0)))

    def __str__(self) -> str:
        acc = ""
        if self.alteration > 0:
            acc = "#" * self.alteration
        elif self.alteration < 0:
            acc = "b" * (-self.alteration)
        return f"{acc}{self.number}"


_KEY_NAME_RE = re.compile(
    r"^([A-Ga-g])([#b]*)(?:(m|min|maj|majeur|mineur))?$",
    re.IGNORECASE,
)
_MINOR_SUFFIXES = {"m", "min", "mineur"}


@dataclass(frozen=True, slots=True)
class Key:
    """Tonalite : tonique en classe de hauteur + mode."""

    tonic_pc: int
    mode: Mode = Mode.MAJOR

    def __post_init__(self) -> None:
        if not 0 <= self.tonic_pc < PC_COUNT:
            raise ValueError(f"classe de hauteur hors 0-11: {self.tonic_pc}")

    @classmethod
    def from_name(cls, name: str) -> Key:
        """Parse 'C', 'Eb', 'F#m', 'C#min', 'Bbm', 'Dbm' (ASCII simple)."""
        raw = name.strip()
        match = _KEY_NAME_RE.match(raw)
        if not match:
            raise ValueError(f"tonalite invalide: {name!r}")
        letter, accidentals, suffix = match.groups()
        base = {"C": 0, "D": 2, "E": 4, "F": 5, "G": 7, "A": 9, "B": 11}[letter.upper()]
        shift = 0
        for ch in accidentals:
            shift += 1 if ch == "#" else -1
        mode = Mode.MINOR if (suffix or "").lower() in _MINOR_SUFFIXES else Mode.MAJOR
        return cls(tonic_pc=(base + shift) % PC_COUNT, mode=mode)

    @property
    def name(self) -> str:
        base = PC_NAMES[self.tonic_pc]
        suffix = "m" if self.mode is Mode.MINOR else ""
        return f"{base}{suffix}"

    def scale_pcs(self, minor_form: str = "harmonic") -> tuple[int, ...]:
        """Degres 1-7 en classes de hauteur ; mineur : natural|harmonic|melodic."""
        if self.mode is Mode.MAJOR:
            steps = MAJOR_SCALE
        elif minor_form == "natural":
            steps = MINOR_NATURAL
        elif minor_form == "melodic":
            steps = MINOR_MELODIC_ASC
        else:
            steps = MINOR_HARMONIC
        return tuple((self.tonic_pc + s) % PC_COUNT for s in steps)

    def degree_pc(self, degree: Degree, minor_form: str = "harmonic") -> int:
        scale = self.scale_pcs(minor_form)
        return (scale[degree.number - 1] + degree.alteration) % PC_COUNT

    def degree_from_pc(self, pc: int) -> Degree:
        """Degre diatonique le plus proche de la classe de hauteur."""
        if not 0 <= pc < PC_COUNT:
            raise ValueError(f"classe de hauteur hors 0-11: {pc}")
        scale = self.scale_pcs("natural")
        best = 1
        best_alt = 12
        for idx, spc in enumerate(scale):
            alt = (pc - spc) % PC_COUNT
            if alt > 6:
                alt -= PC_COUNT
            if abs(alt) < abs(best_alt):
                best = idx + 1
                best_alt = alt
        return Degree(best, best_alt)

    def to_dict(self) -> dict[str, Any]:
        return {"tonic_pc": self.tonic_pc, "mode": self.mode.value}

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> Key:
        return cls(tonic_pc=int(data["tonic_pc"]), mode=Mode(str(data.get("mode", "major"))))


def pc_distance(from_pc: int, to_pc: int) -> int:
    """Intervalle ascendant exact en demi-tons (0-11)."""
    return (to_pc - from_pc) % PC_COUNT


def normalize_pc(pc: int) -> int:
    return pc % PC_COUNT
