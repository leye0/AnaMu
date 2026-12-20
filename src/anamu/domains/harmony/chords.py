"""Accords tonals et notation en chiffres romains (chantier 04).

Un `TonalChord` porte le degré, la qualité, le renversement, la basse et
optionnellement le degré de soprano — exactement ce dont la classification
des cadences a besoin, sans duplication de théorie harmonique complète.

Les dominantes appliquées chaînées (V/V/V, V7/V/V) portent leur cible
immédiate dans `applied_to` et la chaîne complète dans `applied_chain`.
"""

from __future__ import annotations

import re
from collections.abc import Mapping
from dataclasses import dataclass, replace
from enum import Enum, IntEnum
from typing import Any

from anamu.domains.harmony.tonal import Degree, Key, Mode


class ChordQuality(str, Enum):
    MAJOR = "major"
    MINOR = "minor"
    DIMINISHED = "diminished"
    AUGMENTED = "augmented"
    DOMINANT_SEVENTH = "dominant_seventh"
    MAJOR_SEVENTH = "major_seventh"
    MINOR_SEVENTH = "minor_seventh"
    DIMINISHED_SEVENTH = "diminished_seventh"
    HALF_DIMINISHED_SEVENTH = "half_diminished_seventh"
    MINOR_MAJOR_SEVENTH = "minor_major_seventh"


class Inversion(IntEnum):
    ROOT = 0
    FIRST = 1
    SECOND = 2
    THIRD = 3


_SEVENTH_QUALITIES = frozenset(
    {
        ChordQuality.DOMINANT_SEVENTH,
        ChordQuality.MAJOR_SEVENTH,
        ChordQuality.MINOR_SEVENTH,
        ChordQuality.DIMINISHED_SEVENTH,
        ChordQuality.HALF_DIMINISHED_SEVENTH,
        ChordQuality.MINOR_MAJOR_SEVENTH,
    }
)

_ROMAN_RE = re.compile(
    r"""^
    (?P<acc1>[b#]*)
    (?P<roman>[IViv]+)
    (?P<acc2>[b#]*)
    (?P<fig>7|65|63|64|6|43|42|2|6/4)?
    (?P<marker>ø7|ø|°7|°|\+)?
    (?P<slashes>(?:/[b#]*[IViv]+)+)?
    $""",
    re.VERBOSE,
)

_TARGET_RE = re.compile(r"^([b#]*)([IViv]+)$")

_FIG_INVERSION = {
    "": 0,
    "6": 1,
    "63": 1,
    "64": 2,
    "7": 0,
    "65": 1,
    "43": 2,
    "42": 3,
    "2": 3,
    "6/4": 2,
}

_ROMAN_DEGREE = {"i": 1, "ii": 2, "iii": 3, "iv": 4, "v": 5, "vi": 6, "vii": 7}

_MEMBER_OFFSETS = {
    ChordQuality.MAJOR: (0, 2, 4),
    ChordQuality.MINOR: (0, 2, 4),
    ChordQuality.DIMINISHED: (0, 2, 4),
    ChordQuality.AUGMENTED: (0, 2, 4),
    ChordQuality.DOMINANT_SEVENTH: (0, 2, 4, 6),
    ChordQuality.MAJOR_SEVENTH: (0, 2, 4, 6),
    ChordQuality.MINOR_SEVENTH: (0, 2, 4, 6),
    ChordQuality.DIMINISHED_SEVENTH: (0, 2, 4, 6),
    ChordQuality.HALF_DIMINISHED_SEVENTH: (0, 2, 4, 6),
    ChordQuality.MINOR_MAJOR_SEVENTH: (0, 2, 4, 6),
}


def _degree_from_roman(token: str) -> tuple[Degree, bool]:
    """Retourne (degre, est_majuscule) a partir d'un symbole romain sans alteration."""
    lowered = token.lower()
    if lowered not in _ROMAN_DEGREE:
        raise ValueError(f"chiffre romain inconnu: {token!r}")
    return Degree(_ROMAN_DEGREE[lowered]), token.isupper()


def _alteration(prefix: str) -> int:
    value = 0
    for ch in prefix:
        value += 1 if ch == "#" else -1
    return value


def _target_token(degree: Degree) -> str:
    """Un niveau de cible appliquée, ex. 'V', 'ii', 'bVI' (casse par degré)."""
    prefix = ""
    if degree.alteration > 0:
        prefix = "#" * degree.alteration
    elif degree.alteration < 0:
        prefix = "b" * (-degree.alteration)
    roman = ("I", "II", "III", "IV", "V", "VI", "VII")[degree.number - 1]
    if degree.number in (2, 3, 6, 7):
        roman = roman.lower()
    return f"{prefix}{roman}"


def _quality_for(
    upper: bool, seventh: bool, degree: int, key: Key | None
) -> ChordQuality:
    if seventh:
        if upper:
            return ChordQuality.DOMINANT_SEVENTH
        return ChordQuality.MINOR_SEVENTH
    if upper:
        return ChordQuality.MAJOR
    if degree == 7:
        return ChordQuality.DIMINISHED
    if key is not None and key.mode is Mode.MINOR and degree == 1:
        return ChordQuality.MINOR
    return ChordQuality.MINOR


@dataclass(frozen=True, slots=True)
class TonalChord:
    """Accord tonal : degré, qualité, renversement, basse, soprano optionnel.

    `applied_to` porte la cible immédiate d'un accord secondaire (V/V, V7/vi...).
    `applied_chain` porte la chaîne appliquée complète, cible immédiate en tête
    et cible ultime en fin (V/V/V : applied_to=V, applied_chain=(V, V)) ; elle
    vaut () pour un accord non appliqué et (applied_to,) pour un seul niveau.
    """

    degree: Degree
    quality: ChordQuality = ChordQuality.MAJOR
    inversion: Inversion = Inversion.ROOT
    bass: Degree | None = None
    soprano: Degree | None = None
    applied_to: Degree | None = None
    applied_chain: tuple[Degree, ...] = ()

    def __post_init__(self) -> None:
        if int(self.inversion) < 0 or int(self.inversion) > 3:
            raise ValueError(f"renversement hors 0-3: {self.inversion}")
        chain = tuple(self.applied_chain)
        if self.applied_to is None and chain:
            object.__setattr__(self, "applied_to", chain[0])
        elif self.applied_to is not None and not chain:
            chain = (self.applied_to,)
        elif self.applied_to is not None and chain and chain[0] != self.applied_to:
            raise ValueError("applied_to doit être le premier niveau de applied_chain")
        object.__setattr__(self, "applied_chain", chain)
        if self.bass is None:
            object.__setattr__(self, "bass", self.implied_bass())

    @property
    def is_seventh(self) -> bool:
        return self.quality in _SEVENTH_QUALITIES

    @property
    def is_applied(self) -> bool:
        """Accord secondaire : au moins un niveau de cible appliquée."""
        return self.applied_to is not None

    @property
    def is_tonic_quality(self) -> bool:
        return self.quality in (ChordQuality.MAJOR, ChordQuality.MINOR)

    @property
    def is_dominant_quality(self) -> bool:
        return self.quality in (
            ChordQuality.MAJOR,
            ChordQuality.DOMINANT_SEVENTH,
            ChordQuality.AUGMENTED,
        )

    @property
    def is_subdominant_quality(self) -> bool:
        return self.quality in (
            ChordQuality.MAJOR,
            ChordQuality.MINOR,
            ChordQuality.MINOR_SEVENTH,
            ChordQuality.HALF_DIMINISHED_SEVENTH,
        )

    @property
    def is_diminished(self) -> bool:
        return self.quality in (
            ChordQuality.DIMINISHED,
            ChordQuality.DIMINISHED_SEVENTH,
        )

    def implied_bass(self) -> Degree:
        """Degre de la note de basse selon le renversement (0: fondamentale)."""
        offsets = _MEMBER_OFFSETS[self.quality]
        idx = min(int(self.inversion), len(offsets) - 1)
        return self.degree.transpose(offsets[idx])

    def with_soprano(self, soprano: Degree) -> TonalChord:
        return replace(self, soprano=soprano)

    def to_dict(self) -> dict[str, Any]:
        data: dict[str, Any] = {
            "degree": self.degree.to_dict(),
            "quality": self.quality.value,
            "inversion": int(self.inversion),
            "bass": self.bass.to_dict() if self.bass else None,
        }
        if self.soprano is not None:
            data["soprano"] = self.soprano.to_dict()
        if self.applied_to is not None:
            data["applied_to"] = self.applied_to.to_dict()
        if len(self.applied_chain) > 1:
            data["applied_chain"] = [d.to_dict() for d in self.applied_chain]
        return data

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> TonalChord:
        bass = data.get("bass")
        soprano = data.get("soprano")
        applied = data.get("applied_to")
        chain_data = data.get("applied_chain")
        chain = tuple(Degree.from_dict(d) for d in chain_data) if chain_data else ()
        return cls(
            degree=Degree.from_dict(data["degree"]),
            quality=ChordQuality(str(data.get("quality", "major"))),
            inversion=Inversion(int(data.get("inversion", 0))),
            bass=Degree.from_dict(bass) if bass else None,
            soprano=Degree.from_dict(soprano) if soprano else None,
            applied_to=Degree.from_dict(applied) if applied else None,
            applied_chain=chain,
        )


def parse_roman(symbol: str, key: Key | None = None) -> TonalChord:
    """Parse 'V7', 'vi', 'iv6', 'I64', 'V65', 'V/V', 'V/V/V', 'V7/V/V', 'bVI'.

    Les figures suivent la convention d'inversion classique
    (6, 64, 7, 65, 43, 42, 2) ; '°' et 'ø' imposent la qualité diminuée.
    Les barres successives chaînent les cibles appliquées : V/V/V est la
    dominante de V/V, elle-même dominante de V.
    """
    raw = symbol.strip()
    quality_override: ChordQuality | None = None
    if raw.endswith(("ø7", "ø")):
        quality_override = ChordQuality.HALF_DIMINISHED_SEVENTH
        raw = raw[: -2] if raw.endswith("ø7") else raw[:-1]
    elif raw.endswith(("°7", "°")):
        quality_override = (
            ChordQuality.DIMINISHED_SEVENTH if raw.endswith("°7") else ChordQuality.DIMINISHED
        )
        raw = raw[: -2] if raw.endswith("°7") else raw[:-1]
    elif raw.endswith("+"):
        quality_override = ChordQuality.AUGMENTED
        raw = raw[:-1]

    match = _ROMAN_RE.match(raw)
    if not match:
        raise ValueError(f"chiffre romain invalide: {symbol!r}")

    marker = match.group("marker") or ""
    if quality_override is None and marker:
        quality_override = {
            "ø7": ChordQuality.HALF_DIMINISHED_SEVENTH,
            "ø": ChordQuality.HALF_DIMINISHED_SEVENTH,
            "°7": ChordQuality.DIMINISHED_SEVENTH,
            "°": ChordQuality.DIMINISHED,
            "+": ChordQuality.AUGMENTED,
        }[marker]

    degree, upper = _degree_from_roman(match.group("roman"))
    alter = _alteration(match.group("acc1") or "") + _alteration(match.group("acc2") or "")
    if alter:
        degree = Degree(degree.number, alter)

    fig = match.group("fig") or ""
    inversion = Inversion(_FIG_INVERSION.get(fig, 0))
    has_fig_seventh = fig in {"7", "65", "43", "42", "2"}

    if quality_override is None:
        quality = _quality_for(upper, has_fig_seventh, degree.number, key)
    else:
        quality = quality_override
        if quality in _SEVENTH_QUALITIES and not has_fig_seventh and fig not in {"", "7"}:
            pass

    applied_chain: tuple[Degree, ...] = ()
    slashes = match.group("slashes") or ""
    if slashes:
        levels: list[Degree] = []
        for part in slashes.split("/")[1:]:
            token = _TARGET_RE.match(part)
            if token is None:
                raise ValueError(f"cible appliquée invalide: {symbol!r}")
            target_degree, _ = _degree_from_roman(token.group(2))
            target_alter = _alteration(token.group(1) or "")
            levels.append(Degree(target_degree.number, target_alter))
        applied_chain = tuple(levels)

    return TonalChord(
        degree=degree,
        quality=quality,
        inversion=inversion,
        applied_to=applied_chain[0] if applied_chain else None,
        applied_chain=applied_chain,
    )


def format_target(chord: TonalChord) -> str:
    """Cible appliquée en notation slash : 'V', 'ii', 'V/V' (vide si non appliqué)."""
    if chord.applied_to is None:
        return ""
    chain = chord.applied_chain or (chord.applied_to,)
    return "/".join(_target_token(d) for d in chain)


def format_roman(chord: TonalChord) -> str:
    """Forme textuelle compacte, ex. 'V7', 'vi', 'iv6', 'I64', 'V/V', 'V/V/V'."""
    upper = chord.quality in (
        ChordQuality.MAJOR,
        ChordQuality.AUGMENTED,
        ChordQuality.DOMINANT_SEVENTH,
        ChordQuality.MAJOR_SEVENTH,
    )
    roman = ("I", "II", "III", "IV", "V", "VI", "VII")[chord.degree.number - 1]
    if not upper:
        roman = roman.lower()
    prefix = ""
    if chord.degree.alteration > 0:
        prefix = "#" * chord.degree.alteration
    elif chord.degree.alteration < 0:
        prefix = "b" * (-chord.degree.alteration)

    figs = {
        (False, 0): "",
        (False, 1): "6",
        (False, 2): "64",
        (True, 0): "7",
        (True, 1): "65",
        (True, 2): "43",
        (True, 3): "42",
    }
    fig = figs.get((chord.is_seventh, int(chord.inversion)), "")

    if chord.quality is ChordQuality.DIMINISHED:
        body = f"{roman}°"
    elif chord.quality is ChordQuality.DIMINISHED_SEVENTH:
        body = f"{roman}°7"
    elif chord.quality is ChordQuality.HALF_DIMINISHED_SEVENTH:
        body = f"{roman}ø7"
    elif chord.quality is ChordQuality.AUGMENTED:
        body = f"{roman}+"
    elif chord.is_seventh:
        body = f"{roman}{fig}"
    else:
        body = f"{roman}{fig}"

    text = f"{prefix}{body}"
    if chord.applied_to is not None:
        text = f"{text}/{format_target(chord)}"
    return text
