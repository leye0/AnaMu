"""Chiffres romains avec cible appliquée ``V7/V``, ``vii°7/ii``, ``V7/V/V``.

Module pur. Convention de casse alignée sur le reste du dépôt : la capitale
porte une tierce majeure par défaut, la minuscule une tierce mineure ; ``°``
marque le diminué. Une cible ``/x`` est elle-même un chiffre romain, donc
récursive : ``V7/V/V`` est la dominante de la dominante de la dominante
(cible locale éloignée par le cycle des quintes).

Aucun degré n'est fabriqué : une forme illisible lève ``RomanError``.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field

__all__ = [
    "Roman",
    "RomanError",
    "label_for_degree",
    "parse_roman",
]


class RomanError(ValueError):
    """Chiffre romain illisible."""


_DEGREE_NUMERALS = {
    1: "I",
    2: "II",
    3: "III",
    4: "IV",
    5: "V",
    6: "VI",
    7: "VII",
}

_NUMERALS: dict[str, int] = {
    "I": 1,
    "II": 2,
    "III": 3,
    "IV": 4,
    "V": 5,
    "VI": 6,
    "VII": 7,
    "i": 1,
    "ii": 2,
    "iii": 3,
    "iv": 4,
    "v": 5,
    "vi": 6,
    "vii": 7,
}

#: Forme complète : chiffre + qualité + figure de continuo, puis cible ``/x``.
#: Les figures contenant une barre (``4/3``, ``6/5``...) sont absorbées par
#: ``rest`` avant toute lecture de cible — sinon ``V4/3`` serait lu ``V4`` de ``3``.
_ROMAN_FULL_RE = re.compile(
    r"^(?P<alt>[#b♯♭xX]*)(?P<num>[ivIV]+)"
    r"(?P<rest>(?:°|º|o|ø|\+)?"
    r"(?:maj7|M7|m7|min7|m7b5|dim7|dim|aug7|aug)?"
    r"(?:6/4|6/5|4/3|4/2|65|64|43|42|6|7|2)?)"
    r"(?:/(?P<target>.*))?$"
)

#: Qualités explicites autorisées derrière le chiffre (``Imaj7``, ``ii7``...).
_EXPLICIT_QUALITIES = {
    "maj7": "maj7",
    "M7": "maj7",
    "m7": "min7",
    "min7": "min7",
    "m7b5": "min7b5",
    "dim": "dim",
    "dim7": "dim7",
    "aug": "aug",
    "aug7": "aug7",
}

_FIGURES: dict[str, tuple[str | None, int]] = {
    "": (None, 0),
    "7": (None, 0),
    "6": (None, 1),
    "6/4": (None, 2),
    "6/5": (None, 1),
    "4/3": (None, 2),
    "4/2": (None, 3),
    "2": (None, 3),
}

_SEVENTH_FIGURES = frozenset({"7", "6/5", "4/3", "4/2", "2"})

#: Qualités mineures (chiffre minuscule).
_LOWER_NUMERAL = frozenset({"min", "min7", "min7b5", "min6", "dim", "dim7"})

_MARKERS = {
    "dim": "°",
    "dim7": "°7",
    "aug": "+",
    "aug7": "+7",
    "min7b5": "ø7",
    "maj7": "maj7",
    "dom7": "7",
    "min7": "7",
}

_SHORT_FIGURE = {"dim7": "°", "aug7": "+", "min7b5": "ø", "dim": "°", "aug": "+", "min7b5": "ø"}


def _accidental_count(text: str) -> int:
    if text == "":
        return 0
    total = 0
    for char in text:
        if char in ("#", "♯"):
            total += 1
        elif char in ("b", "♭"):
            total -= 1
        elif char in ("x", "X"):
            total += 2
        else:
            raise RomanError(f"altération illisible: {text!r}")
    return total


def _alter_prefix(alter: int) -> str:
    if alter == 0:
        return ""
    if alter > 0:
        return "#" * alter
    return "b" * (-alter)


def label_for_degree(degree: int, alter: int = 0, *, minor: bool = False) -> str:
    """Forme normalisée ``bVI``, ``V``, ``ii``."""
    if degree not in _DEGREE_NUMERALS:
        raise RomanError(f"degré hors 1-7: {degree!r}")
    numeral = _DEGREE_NUMERALS[degree]
    if minor:
        numeral = numeral.lower()
    return f"{_alter_prefix(alter)}{numeral}"


@dataclass(frozen=True, slots=True)
class Roman:
    """Accord chiffré : ``bVI``, ``V7``, ``ii6``, ``V/V``, ``V7/ii``, ``V7/V/V``."""

    degree: int
    alter: int = 0
    quality: str = "maj"
    figure: str | None = None
    inversion: int | None = None
    target: Roman | None = field(default=None, compare=True)
    source: str = ""

    def __post_init__(self) -> None:
        if not 1 <= self.degree <= 7:
            raise RomanError(f"degré hors 1-7: {self.degree!r}")

    @property
    def seventh(self) -> bool:
        return self.quality in ("dom7", "min7", "maj7", "dim7", "min7b5", "aug7")

    @property
    def is_secondary(self) -> bool:
        return self.target is not None

    @property
    def chain_depth(self) -> int:
        """Nombre de cibles emboîtées : ``V/V`` → 1, ``V/V/V`` → 2."""
        depth = 0
        node: Roman | None = self.target
        while node is not None:
            depth += 1
            node = node.target
        return depth

    @property
    def local_target(self) -> Roman:
        """Dernière cible de la chaîne (le degré momentanément visé)."""
        node: Roman = self
        while node.target is not None:
            node = node.target
        return node

    @property
    def minor_case(self) -> bool:
        return self.quality in _LOWER_NUMERAL

    def label(self) -> str:
        """Forme normalisée : ``V7``, ``ii6``, ``V4/3``, ``vii°7``, ``V7/ii``."""
        text = label_for_degree(self.degree, self.alter, minor=self.minor_case)
        figure = self.figure or ""
        if figure in ("", "7"):
            text += _MARKERS.get(self.quality, "")
        else:
            short = _SHORT_FIGURE.get(self.quality, _MARKERS.get(self.quality, ""))
            if self.quality in ("dim", "dim7", "aug", "aug7", "min7b5", "maj7"):
                text += short
            text += figure
        if self.target is not None:
            text += "/" + self.target.label()
        return text

    def root_interval(self) -> int:
        """Intervalle diatonique (semitons, gamme majeure) de la fondamentale."""
        return (0, 2, 4, 5, 7, 9, 11)[self.degree - 1] + self.alter

    def __str__(self) -> str:  # pragma: no cover - confort d'affichage
        return self.label()


def _parse_rest(rest: str, minor_case: bool) -> tuple[str, str | None, int | None]:
    stripped = rest.strip()
    marker = ""
    tail = stripped
    if stripped[:1] in ("°", "º", "o", "ø", "+"):
        marker = stripped[0]
        tail = stripped[1:]
    if marker == "" and tail in _EXPLICIT_QUALITIES:
        return _EXPLICIT_QUALITIES[tail], None, None
    figure = _normalize_figure(tail)
    if figure is None:
        raise RomanError(f"suffixe de chiffre romain illisible: {rest!r}")
    inversion = _FIGURES[figure][1]
    is_seventh = figure in _SEVENTH_FIGURES

    if marker in ("°", "º", "o"):
        return ("dim7" if is_seventh else "dim"), figure or None, inversion
    if marker == "ø":
        return "min7b5", figure or None, inversion
    if marker == "+":
        return ("aug7" if is_seventh else "aug"), figure or None, inversion
    if is_seventh:
        return ("min7" if minor_case else "dom7"), figure or None, inversion
    return ("min" if minor_case else "maj"), figure or None, inversion


def _normalize_figure(text: str) -> str | None:
    if text in ("", "7", "6", "6/4", "6/5", "4/3", "4/2", "2"):
        return text
    compact = {"64": "6/4", "65": "6/5", "43": "4/3", "42": "4/2"}
    return compact.get(text)


def parse_roman(text: str) -> Roman:
    """Analyse ``I``, ``bVI``, ``#iv°``, ``V7``, ``V4/3``, ``V/V``, ``V7/V/V``.

    La cible est lue de façon récursive : ``V7/V/V`` = dominante septième de
    (dominante de V). Les figures à barre (``4/3``, ``6/5``, ``6/4``, ``4/2``)
    ne sont jamais confondues avec une cible. La casse est significative pour
    la qualité.
    """
    raw = text.strip()
    if not raw:
        raise RomanError("chiffre romain vide")

    match = _ROMAN_FULL_RE.match(raw)
    if match is None:
        raise RomanError(f"chiffre romain illisible: {text!r}")
    numeral = match.group("num")
    if numeral not in _NUMERALS:
        raise RomanError(f"chiffre romain illisible: {text!r}")
    target_raw = match.group("target")
    target: Roman | None = None
    if target_raw is not None:
        if target_raw == "":
            raise RomanError(f"cible illisible: {text!r}")
        target = parse_roman(target_raw)
    degree = _NUMERALS[numeral]
    minor_case = numeral[0].islower()
    alteration = _accidental_count(match.group("alt"))
    quality, figure, inversion = _parse_rest(match.group("rest"), minor_case)
    return Roman(
        degree=degree,
        alter=alteration,
        quality=quality,
        figure=figure,
        inversion=inversion,
        target=target,
        source=raw,
    )
