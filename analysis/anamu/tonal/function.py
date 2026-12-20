"""Chiffres romains, degrés chiffrés et fonctions harmoniques.

Une lecture d'accord est toujours rattachée à un centre déclaré (tonique + mode).
Le même accord admet plusieurs lectures concurrentes quand plusieurs centres sont
vraisemblables : le module renvoie chacune d'elles sans en imposer une seule.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from enum import Enum

from .chords import QUALITY_INTERVALS, Chord
from .degrees import (
    Mode,
    degree_alteration,
    degrees_for_pc,
    diatonic_quality,
    mode_by_name,
    roman_for_degree,
    scale_pcs,
)
from .pitch import LETTERS, NATURAL_PC, Pitch, parse_pitch

__all__ = [
    "DegreeReading",
    "HarmonicFunction",
    "RomanChord",
    "RomanError",
    "cadence_credits",
    "function_for",
    "is_cadence",
    "is_compatible",
    "parse_roman",
    "read_chord",
    "read_chord_all",
    "readings_for_centers",
    "realize_roman",
    "roman_pcs",
]

_MAJOR_INTERVALS = (0, 2, 4, 5, 7, 9, 11)


class RomanError(ValueError):
    """Chiffre romain ou figure illisible."""


class HarmonicFunction(str, Enum):
    """Rôle fonctionnel d'un accord *pour un centre donné*."""

    TONIC = "TONIC"
    SUBDOMINANT = "SUBDOMINANT"
    DOMINANT = "DOMINANT"
    TONICIZATION = "TONICIZATION"

    def __str__(self) -> str:  # pragma: no cover - confort d'affichage
        return self.value


_DEGREES = {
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

_ROMAN_RE = re.compile(r"^(?P<alt>[#b♯♭]*)(?P<num>[ivIV]+)(?P<rest>.*)$")
_SECONDARY_RE = re.compile(r"^[#b♯♭]*[ivIV]+$")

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

#: Qualités explicites autorisées derrière un chiffre romain (Imaj7, ii7, ...).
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

_MINOR_QUALITIES = frozenset({"min", "min7", "min7b5", "min6"})
_DIM_QUALITIES = frozenset({"dim", "dim7"})
_SEVENTH_QUALITIES = frozenset({"dom7", "dim7", "min7", "maj7", "min7b5", "aug7"})

#: Qualités qui s'écrivent avec un chiffre romain minuscule (ii, vii°, iiø7).
_LOWER_NUMERAL = frozenset({"min", "min7", "min7b5", "min6", "dim", "dim7"})


@dataclass(frozen=True, slots=True)
class RomanChord:
    """Accord exprimé en degré : ``bVI``, ``V7``, ``ii7``, ``V/V``, ``vii°7``."""

    degree: int
    alteration: int
    quality: str
    figure: str | None = None
    inversion: int | None = None
    target_degree: int | None = None
    target_alteration: int = 0
    target_minor: bool = False
    source: str = ""

    @property
    def target_is_secondary(self) -> bool:
        return self.target_degree is not None

    def root_pc(self, tonic_pc: int) -> int:
        """Classe de hauteur de la fondamentale, altération déclarée comprise.

        Pour une dominante secondaire (``V/V``, ``V7/ii``), le degré annoncé est
        mesuré depuis la **cible** elle-même transformée en tonique temporaire.
        """
        if self.target_degree is not None:
            target = (
                tonic_pc + _MAJOR_INTERVALS[self.target_degree - 1] + self.target_alteration
            ) % 12
            return (target + _MAJOR_INTERVALS[self.degree - 1] + self.alteration) % 12
        return (tonic_pc + _MAJOR_INTERVALS[self.degree - 1] + self.alteration) % 12

    def label(self) -> str:
        """Forme normalisée : ``V7``, ``ii6``, ``V4/3``, ``vii°7``, ``V7/ii``."""
        text = roman_for_degree(self.degree, self.alteration, minor=self.quality in _LOWER_NUMERAL)
        figure = self.figure or ""
        markers = {
            "sus2": "sus2",
            "sus4": "sus4",
            "dim": "°",
            "dim7": "°7",
            "aug": "+",
            "aug7": "+7",
            "min7b5": "ø7",
            "maj7": "maj7",
            "dom7": "7",
            "min7": "7",
        }
        if figure in ("", "7"):
            text += markers.get(self.quality, "")
        else:
            short = {"dim7": "°", "aug7": "+", "min7b5": "ø"}
            if self.quality in ("dim", "dim7", "aug", "aug7", "min7b5", "maj7"):
                text += short.get(self.quality, markers.get(self.quality, ""))
            text += figure
        if self.target_degree is not None:
            text += "/" + roman_for_degree(
                self.target_degree, self.target_alteration, minor=self.target_minor
            )
        return text


def roman_pcs(chord: RomanChord, tonic_pc: int) -> frozenset[int]:
    """Classes de hauteur annoncées par un chiffre romain pour une tonique donnée."""
    root = chord.root_pc(tonic_pc)
    return frozenset((root + interval) % 12 for interval in QUALITY_INTERVALS[chord.quality])


#: Symbole de qualité inverse de `normalize_quality` (sens composition).
_QUALITY_SYMBOL: dict[str, str] = {
    "maj": "",
    "min": "m",
    "dom7": "7",
    "maj7": "maj7",
    "min7": "m7",
    "dim": "dim",
    "dim7": "dim7",
    "aug": "aug",
    "aug7": "aug7",
    "min7b5": "m7b5",
    "maj6": "6",
    "min6": "m6",
    "sus2": "sus2",
    "sus4": "sus4",
}


def _spell(letter: str, pc: int) -> Pitch:
    """Orthographie une classe de hauteur avec la lettre imposée (altération −6..+6)."""
    alter = (pc - NATURAL_PC[letter]) % 12
    if alter > 6:
        alter -= 12
    return Pitch(letter, alter)


def realize_roman(
    roman: RomanChord | str,
    tonic: Pitch | str,
    mode: Mode | str = "major",
) -> Chord:
    """Réalise un chiffre romain en `Chord` orthographié pour un centre donné.

    Sens **composition** de `read_chord` : degré, altération et figure produisent
    un symbole d'accord. Une dominante secondaire (``V/V``) est mesurée depuis sa
    cible ; la figure (``6``, ``4/3``) place le membre correspondant à la basse.
    """
    r = parse_roman(roman) if isinstance(roman, str) else roman
    t = parse_pitch(tonic) if isinstance(tonic, str) else tonic
    mode_by_name(mode)  # valide le mode annoncé

    if r.target_degree is not None:
        target_letter = (LETTERS.index(t.letter) + r.target_degree - 1) % 7
        root_letter = (target_letter + r.degree - 1) % 7
    else:
        root_letter = (LETTERS.index(t.letter) + r.degree - 1) % 7
    root = _spell(LETTERS[root_letter], r.root_pc(t.pc))

    quality = r.quality
    bass: Pitch | None = None
    if r.inversion:
        intervals = QUALITY_INTERVALS[quality]
        if r.inversion >= len(intervals):
            raise RomanError(f"renversement hors accord: {r.inversion}")
        bass = _spell(
            LETTERS[(root_letter + 2 * r.inversion) % 7],
            (root.pc + intervals[r.inversion]) % 12,
        )
    suffix = _QUALITY_SYMBOL.get(quality, quality)
    symbol = f"{root}{suffix}" + (f"/{bass}" if bass is not None else "")
    return Chord(root=root, quality=quality, bass=bass, symbol=symbol)


def _accidental_count(text: str) -> int:
    total = 0
    for char in text:
        if char in ("#", "♯"):
            total += 1
        elif char in ("b", "♭"):
            total -= 1
        else:
            raise RomanError(f"altération illisible: {text!r}")
    return total


def _normalize_figure(text: str) -> str | None:
    """Figure de continuo : ``6``, ``64``, ``6/4``, ``65``, ``43`` ... → forme canonique."""
    if text in ("", "7", "6", "6/4", "6/5", "4/3", "4/2", "2"):
        return text
    compact = {"64": "6/4", "65": "6/5", "43": "4/3", "42": "4/2"}
    return compact.get(text)


def _parse_rest(rest: str, minor_case: bool) -> tuple[str, str | None, int | None]:
    """Retourne (qualité, figure, renversement) à partir du suffixe du chiffre romain."""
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


def parse_roman(text: str) -> RomanChord:
    """Analyse ``I``, ``bVI``, ``#iv°``, ``V7``, ``V4/3``, ``V/V``, ``V7/ii``."""
    raw = text.strip()
    if not raw:
        raise RomanError("chiffre romain vide")

    body = raw
    target_degree: int | None = None
    target_alt = 0
    target_minor = False
    if "/" in raw:
        head, tail = raw.rsplit("/", 1)
        if _SECONDARY_RE.fullmatch(tail or ""):
            body = head
            match_target = _ROMAN_RE.match(tail)
            if match_target is None or match_target.group("num") not in _DEGREES:
                raise RomanError(f"cible illisible: {tail!r}")
            numeral = match_target.group("num")
            target_degree = _DEGREES[numeral]
            target_alt = _accidental_count(match_target.group("alt"))
            target_minor = numeral[0].islower()

    match = _ROMAN_RE.match(body)
    if match is None:
        raise RomanError(f"chiffre romain illisible: {text!r}")
    numeral = match.group("num")
    if numeral not in _DEGREES:
        raise RomanError(f"chiffre romain illisible: {text!r}")
    degree = _DEGREES[numeral]
    minor_case = numeral[0].islower()
    alteration = _accidental_count(match.group("alt"))
    quality, figure, inversion = _parse_rest(match.group("rest"), minor_case)
    return RomanChord(
        degree=degree,
        alteration=alteration,
        quality=quality,
        figure=figure,
        inversion=inversion,
        target_degree=target_degree,
        target_alteration=target_alt,
        target_minor=target_minor,
        source=raw,
    )


#: Degré → rôle fonctionnel de base, indépendant de la qualité.
_BASE_FUNCTION: dict[int, HarmonicFunction] = {
    1: HarmonicFunction.TONIC,
    2: HarmonicFunction.SUBDOMINANT,
    3: HarmonicFunction.TONIC,
    4: HarmonicFunction.SUBDOMINANT,
    5: HarmonicFunction.DOMINANT,
    6: HarmonicFunction.TONIC,
    7: HarmonicFunction.DOMINANT,
}


def function_for(degree: int, quality: str, mode: Mode | str) -> HarmonicFunction:
    """Fonction d'un degré pour un mode donné, qualité comprise."""
    if not 1 <= degree <= 7:
        raise RomanError(f"degré hors 1-7: {degree}")
    resolved = mode_by_name(mode) if isinstance(mode, str) else mode
    if quality in _DIM_QUALITIES or quality == "min7b5":
        if degree == 7:
            return HarmonicFunction.DOMINANT
        if degree == 2:
            return HarmonicFunction.SUBDOMINANT
    if degree == 7 and resolved.minor_leaning and quality not in _DIM_QUALITIES | {"min7b5"}:
        return HarmonicFunction.SUBDOMINANT
    return _BASE_FUNCTION[degree]


def _figure_for(quality: str, inversion: int | None) -> str | None:
    """Figure de continuo correspondant à un renversement (None si fondamentale à la basse)."""
    if inversion in (None, 0):
        return None
    if len(QUALITY_INTERVALS.get(quality, ())) == 4:
        return {1: "6/5", 2: "4/3", 3: "4/2"}.get(inversion)
    return {1: "6", 2: "6/4"}.get(inversion)


@dataclass(frozen=True, slots=True)
class DegreeReading:
    """Lecture d'un accord pour un centre donné, avec son état d'observation."""

    chord: Chord
    tonic_pc: int
    mode: str
    degree: int | None
    alteration: int
    quality: str
    function: HarmonicFunction | None
    status: str
    compatible: bool
    target_pc: int | None = None
    inversion: int | None = None

    #: États alignés sur l'architecture : aucune interprétation fabriquée.
    OBSERVED = "observed"
    QUALITY_MISMATCH = "quality_mismatch"
    TONICIZATION_CANDIDATE = "tonicization_candidate"
    NO_MATCHING_OBSERVATION = "no_matching_observation"

    @property
    def label(self) -> str:
        """Forme chiffrée de la lecture (``I``, ``V7``, ``ii6``, ``V7/ii``)."""
        if self.degree is None:
            return self._secondary_label()
        return RomanChord(
            degree=self.degree,
            alteration=self.alteration,
            quality=self.quality,
            figure=_figure_for(self.quality, self.inversion),
            inversion=self.inversion,
        ).label()

    def _secondary_label(self) -> str:
        """Libellé d'une dominante secondaire : ``V7/ii`` ; « — » si indéterminé."""
        if self.target_pc is None:
            return "—"
        targets = degrees_for_pc(self.tonic_pc, self.mode, self.target_pc)
        if not targets:
            return "—"
        target = targets[0]
        expected = diatonic_quality(self.tonic_pc, self.mode, self.target_pc, size=3)
        return RomanChord(
            degree=5,
            alteration=0,
            quality=self.quality,
            target_degree=target,
            target_alteration=degree_alteration(self.mode, target),
            target_minor=expected in _LOWER_NUMERAL,
        ).label()

    @property
    def center_name(self) -> str:
        from .context import center_name

        return center_name(self.tonic_pc, self.mode)

    @property
    def function_name(self) -> str:
        return self.function.value if self.function is not None else "—"


def _degree_reading(chord: Chord, tonic_pc: int, mode: Mode, mode_label: str) -> DegreeReading | None:
    degrees = degrees_for_pc(tonic_pc, mode, chord.root_pc)
    if not degrees:
        return None
    degree = degrees[0]
    alteration = degree_alteration(mode, degree)
    size = chord.size if chord.size in (3, 4) else 4
    expected = diatonic_quality(tonic_pc, mode, chord.root_pc, size=size)
    compatible = expected == chord.quality
    return DegreeReading(
        chord=chord,
        tonic_pc=tonic_pc,
        mode=mode_label,
        degree=degree,
        alteration=alteration,
        quality=chord.quality,
        function=function_for(degree, expected or chord.quality, mode),
        status=DegreeReading.OBSERVED if compatible else DegreeReading.QUALITY_MISMATCH,
        compatible=compatible,
        inversion=chord.inversion,
    )


def _tonicization_reading(
    chord: Chord, tonic_pc: int, mode: Mode, mode_label: str
) -> DegreeReading | None:
    """Lecture comme dominante secondaire d'un degré du centre (root = cible + 7)."""
    if chord.quality not in ("dom7", "maj"):
        return None
    wanted = (chord.root_pc - 7) % 12
    degrees = degrees_for_pc(tonic_pc, mode, wanted)
    if not degrees:
        return None
    target_degree = degrees[0]
    alteration = degree_alteration(mode, target_degree)
    target_pc = (tonic_pc + _MAJOR_INTERVALS[target_degree - 1] + alteration) % 12
    return DegreeReading(
        chord=chord,
        tonic_pc=tonic_pc,
        mode=mode_label,
        degree=None,
        alteration=0,
        quality=chord.quality,
        function=HarmonicFunction.TONICIZATION,
        status=DegreeReading.TONICIZATION_CANDIDATE,
        compatible=True,
        target_pc=target_pc,
        inversion=chord.inversion,
    )


def _foreign_reading(chord: Chord, tonic_pc: int, mode_label: str) -> DegreeReading:
    return DegreeReading(
        chord=chord,
        tonic_pc=tonic_pc,
        mode=mode_label,
        degree=None,
        alteration=0,
        quality=chord.quality,
        function=None,
        status=DegreeReading.NO_MATCHING_OBSERVATION,
        compatible=False,
        inversion=chord.inversion,
    )


def read_chord_all(chord: Chord, tonic_pc: int, mode: Mode | str) -> tuple[DegreeReading, ...]:
    """Toutes les lectures possibles de l'accord pour un centre, par priorité.

    Priorité : lecture diatonique exacte, puis dominante secondaire candidate,
    puis degré atteint mais qualité divergente, puis absence d'observation.
    """
    resolved = mode_by_name(mode) if isinstance(mode, str) else mode
    mode_label = mode if isinstance(mode, str) else resolved.name
    readings: list[DegreeReading] = []
    degree_reading = _degree_reading(chord, tonic_pc, resolved, mode_label)
    if degree_reading is not None and degree_reading.compatible:
        return (degree_reading,)
    tonicization = _tonicization_reading(chord, tonic_pc, resolved, mode_label)
    if degree_reading is not None and degree_reading.degree == 1:
        # Le degré 1 du centre est décisif : même à qualité divergente (tierce de
        # Picardie, mélange de modes), il prime sur une dominante secondaire qui
        # ne serait qu'une hypothèse. L'alternative reste listée en second.
        return (
            (degree_reading, tonicization)
            if tonicization is not None
            else (degree_reading,)
        )
    if tonicization is not None:
        readings.append(tonicization)
    if degree_reading is not None:
        readings.append(degree_reading)
    if not readings:
        readings.append(_foreign_reading(chord, tonic_pc, mode_label))
    return tuple(readings)


def read_chord(chord: Chord, tonic_pc: int, mode: Mode | str) -> DegreeReading:
    """Lecture prioritaire d'un accord pour un centre (voir `read_chord_all`)."""
    return read_chord_all(chord, tonic_pc, mode)[0]


def is_cadence(previous: DegreeReading | None, current: DegreeReading) -> bool:
    """Vrai si la transition prev→cur est une cadence pour le centre concerné.

    Critère volontairement étroit : dominante sur le degré 5 ou 7 (observée, ou à
    qualité divergente comme la V du mineur harmonique) suivie d'un accord sur le
    degré 1, observé ou à qualité divergente (tierce de Picardie). Une arrivée
    trompeuse (V→vi, V→iii) n'est pas comptée.
    """
    if previous is None:
        return False
    arrival_on_tonic = (
        current.status in (DegreeReading.OBSERVED, DegreeReading.QUALITY_MISMATCH)
        and current.function is HarmonicFunction.TONIC
        and current.degree == 1
    )
    if not arrival_on_tonic:
        return False
    if previous.status == DegreeReading.TONICIZATION_CANDIDATE:
        return previous.target_pc == current.chord.root_pc
    return (
        previous.function is HarmonicFunction.DOMINANT
        and previous.status in (DegreeReading.OBSERVED, DegreeReading.QUALITY_MISMATCH)
        and previous.degree in (5, 7)
    )


def cadence_credits(readings: list[DegreeReading]) -> dict[int, int]:
    """Cadences retenues dans une suite de lectures d'un même centre : index → 1.

    Une cadence ne crédite le centre que s'il avait **déjà** observé son propre
    degré plus tôt dans la suite : une simple paire V–I en tête de séquence ne
    suffit pas à installer un centre, ce qui évite un chiffrage prématuré.
    """
    credits: dict[int, int] = {}
    seen_tonic = False
    previous: DegreeReading | None = None
    for index, reading in enumerate(readings):
        if previous is not None and seen_tonic and is_cadence(previous, reading):
            credits[index] = 1
        if reading.status == DegreeReading.OBSERVED and reading.degree == 1:
            seen_tonic = True
        previous = reading
    return credits


def readings_for_centers(
    chord: Chord, centers: list[tuple[int, str]] | tuple[tuple[int, str], ...]
) -> tuple[DegreeReading, ...]:
    """Lecture prioritaire de l'accord pour chaque centre candidat déclaré."""
    return tuple(read_chord(chord, tonic_pc, mode) for tonic_pc, mode in centers)


def is_compatible(chord: Chord, tonic_pc: int, mode: Mode | str) -> bool:
    """Vrai si l'accord s'inscrit exactement dans la collection du centre."""
    return chord.pitch_classes <= scale_pcs(tonic_pc, mode)