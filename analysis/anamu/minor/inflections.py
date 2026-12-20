"""Inflexions des degrés variables : sixte haussée, sensible haussée.

H08 — observations d'inflexion sur les degrés 6 et 7 du mineur.

Chaque infflexion est **observée** (graphie exacte depuis la tonique), jamais
inférée d'une seule classe de hauteur. Les explications concurrentes sont
conservées : une sixte haussée est compatible avec le mélodique ascendant,
le dorien et le degré 6 du majeur ; la validation de son caractère distinctif
relève de :mod:`anamu.minor.evidence`, pas de la présente observation.

États nommés :

- ``raised_sixth``  — sixte haussée (``6``, intervalle 9) ;
- ``lowered_sixth`` — sixte basse (``b6``, intervalle 8) ;
- ``raised_seventh``  — sensible haussée (``7``, intervalle 11) ;
- ``lowered_seventh`` — sous-tonique (``b7``, intervalle 10).

Hors degrés variables : toute hauteur orthographiée dont l'intervalle depuis
la tonique est hors de l'union des formes et hors des intervalles variables
8/9/10/11 reçoit un nom observé fondé sur sa lettre et son altération par
rapport au degré homonyme du mineur naturel (``lowered_second``,
``raised_third``, ``raised_fourth``…). Elle est qualifiée
``borrowed_from_major`` uniquement si elle coïncide avec le degré majeur
homonyme (``major_degree_alteration == 0``), ``chromatic`` sinon. Aucun
degré de forme n'est fabriqué et aucune forme mineure n'est étendue :
``explaining_forms`` reste vide et les lectures concurrentes éventuelles
sont conservées dans ``qualifications``.
"""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum

from .collections import (
    FORM_INTERVALS,
    FORM_VARIABLE_STATES,
    LETTERS,
    NATURAL_PC,
    Inflection,
    MinorError,
    MinorForm,
    Pitch,
    VariableDegree,
    degree_interval,
    inflection_of_interval,
    major_degree_alteration,
    parse_pitch,
)

__all__ = [
    "AUGMENTED_SECOND_PAIR",
    "SIGNATURE_INFLECTIONS",
    "ChromaticDegreeInflection",
    "ChromaticInflectionObservation",
    "ChromaticQualifier",
    "DegreeInflection",
    "InflectionObservation",
    "InflectionQualifier",
    "OutsideCollectionInflectionObservation",
    "OutsideDegreeInflection",
    "OutsideInflectionObservation",
    "OutsideQualifier",
    "classify_chromatic_pitch",
    "classify_non_collection_pitch",
    "classify_outside_collection_pitch",
    "classify_outside_pitch",
    "classify_variable_pitch",
    "degree_by_letter",
    "forms_explaining",
    "inflection_spelling",
    "is_lowered_seventh",
    "is_lowered_sixth",
    "is_raised_seventh",
    "is_raised_sixth",
    "outside_inflection_name",
    "outside_qualifications",
    "signature_inflections",
    "spell_variable_degree",
]

#: Paire de degrés formant la seconde augmentée caractéristique du mineur
#: harmonique : ``b6`` suivi de ``7``.
AUGMENTED_SECOND_PAIR: tuple[int, int] = (8, 11)

#: Inflexions qui distinguent chaque forme du mineur naturel de référence.
SIGNATURE_INFLECTIONS: dict[MinorForm, tuple[VariableDegree, ...]] = {
    MinorForm.NATURAL: (),
    MinorForm.HARMONIC: (VariableDegree(7, Inflection.RAISED),),
    MinorForm.MELODIC_ASC: (
        VariableDegree(6, Inflection.RAISED),
        VariableDegree(7, Inflection.RAISED),
    ),
    MinorForm.MELODIC_DESC: (),
}


def spell_variable_degree(tonic: Pitch | str, degree: int, inflection: Inflection) -> Pitch:
    """Graphie exacte du degré variable inflechi depuis la tonique."""
    root = parse_pitch(tonic) if isinstance(tonic, str) else tonic
    variable = VariableDegree(degree, inflection)
    index = degree - 1
    letter = LETTERS[(LETTERS.index(root.letter) + index) % 7]
    natural = NATURAL_PC[letter] - root.pc
    alter = variable.interval - natural
    while alter > 6:
        alter -= 12
    while alter < -6:
        alter += 12
    if abs(alter) > 2:
        raise MinorError(f"altération hors périmètre au degré {degree}: {alter}")
    return Pitch(letter, alter)


def inflection_spelling(tonic: Pitch | str, observation: "DegreeInflection") -> Pitch:
    """Graphie de l'observation d'inflexion pour une tonique donnée."""
    return spell_variable_degree(tonic, observation.degree, observation.inflection)


def is_raised_sixth(tonic: Pitch | str, pitch: Pitch | str) -> bool:
    """``True`` si la hauteur est la sixte haussée (VI) de la tonique."""
    root = parse_pitch(tonic) if isinstance(tonic, str) else tonic
    target = parse_pitch(pitch) if isinstance(pitch, str) else pitch
    return degree_interval(root, target) == 9


def is_lowered_sixth(tonic: Pitch | str, pitch: Pitch | str) -> bool:
    root = parse_pitch(tonic) if isinstance(tonic, str) else tonic
    target = parse_pitch(pitch) if isinstance(pitch, str) else pitch
    return degree_interval(root, target) == 8


def is_raised_seventh(tonic: Pitch | str, pitch: Pitch | str) -> bool:
    """``True`` si la hauteur est la sensible haussée (7) de la tonique."""
    root = parse_pitch(tonic) if isinstance(tonic, str) else tonic
    target = parse_pitch(pitch) if isinstance(pitch, str) else pitch
    return degree_interval(root, target) == 11


def is_lowered_seventh(tonic: Pitch | str, pitch: Pitch | str) -> bool:
    root = parse_pitch(tonic) if isinstance(tonic, str) else tonic
    target = parse_pitch(pitch) if isinstance(pitch, str) else pitch
    return degree_interval(root, target) == 10


@dataclass(frozen=True, slots=True)
class DegreeInflection:
    """Inflexion observée d'un degré variable (6 ou 7)."""

    degree: int
    inflection: Inflection

    def __post_init__(self) -> None:
        if self.degree not in (6, 7):
            raise MinorError(f"degré variable attendu 6 ou 7: {self.degree}")

    @property
    def label(self) -> str:
        return VariableDegree(self.degree, self.inflection).label

    @property
    def interval(self) -> int:
        return VariableDegree(self.degree, self.inflection).interval

    @property
    def is_raised_sixth(self) -> bool:
        return self.degree == 6 and self.inflection is Inflection.RAISED

    @property
    def is_raised_seventh(self) -> bool:
        return self.degree == 7 and self.inflection is Inflection.RAISED

    @property
    def variable(self) -> VariableDegree:
        return VariableDegree(self.degree, self.inflection)


@dataclass(frozen=True, slots=True)
class InflectionObservation:
    """Inflexion observée à une position, avec graphie et formes explicatives.

    ``position`` est l'indice dans une ligne ou ``None`` hors ligne. Les
    ``explaining_forms`` sont toutes les formes qui contiennent cette inflexion :
    l'observation ne tranche pas entre elles.
    """

    inflection: DegreeInflection
    pitch: Pitch
    position: int | None = None
    explaining_forms: tuple[MinorForm, ...] = ()

    @property
    def label(self) -> str:
        return self.inflection.label

    @property
    def is_raised_sixth(self) -> bool:
        return self.inflection.is_raised_sixth

    @property
    def is_raised_seventh(self) -> bool:
        return self.inflection.is_raised_seventh


def classify_variable_pitch(
    tonic: Pitch | str, pitch: Pitch | str, position: int | None = None
) -> InflectionObservation | None:
    """Classe une hauteur comme inflexion de degré variable, ou ``None``.

    La classification est en **intervalle exact** depuis la tonique (8/9/10/11) :
    elle ne dépend pas de la forme. Toute autre hauteur retourne ``None``
    (``no_matching_observation``) — y compris les degrés stables 1-5.
    """
    root = parse_pitch(tonic) if isinstance(tonic, str) else tonic
    target = parse_pitch(pitch) if isinstance(pitch, str) else pitch
    interval = degree_interval(root, target)
    if interval not in (8, 9, 10, 11):
        return None
    degree = 6 if interval in (8, 9) else 7
    inflection = inflection_of_interval(degree, interval)
    observation = DegreeInflection(degree, inflection)
    return InflectionObservation(
        inflection=observation,
        pitch=target,
        position=position,
        explaining_forms=forms_explaining(observation),
    )


def forms_explaining(observation: DegreeInflection) -> tuple[MinorForm, ...]:
    """Formes dont les degrés variables portent exactement cette inflexion.

    L'inflexion de l'autre degré variable n'est pas contrainte : une sixte
    haussée est compatible avec le mélodique ascendant **et** avec une
    collection qui n'a pas encore observé sa septième.
    """
    return tuple(
        form
        for form, states in FORM_VARIABLE_STATES.items()
        if states[observation.degree] == observation.inflection
    )


def signature_inflections(form: MinorForm) -> tuple[VariableDegree, ...]:
    """Inflexions qui distinguent la forme du mineur naturel.

    Mélodique descendant et naturel partagent les mêmes degrés variables :
    aucune signature propre. La sixte haussée + sensible du mélodique
    ascendant, et la seule sensible du harmonique, sont les signatures.
    """
    return SIGNATURE_INFLECTIONS[form]


# ---------------------------------------------------------------------------
# Inflexions hors union des formes et hors degrés variables (8/9/10/11)
# ---------------------------------------------------------------------------

#: Intervalles des degrés variables : jamais requalifiés en inflexion externe.
_VARIABLE_INTERVALS: tuple[int, ...] = (8, 9, 10, 11)

#: Union des intervalles des formes mineures définies dans le module.
_MINOR_UNION_INTERVALS: frozenset[int] = frozenset(
    interval for intervals in FORM_INTERVALS.values() for interval in intervals
)

#: Référence d'altération : degrés homonymes du mineur naturel.
_NATURAL_MINOR_INTERVALS: tuple[int, ...] = FORM_INTERVALS[MinorForm.NATURAL]

_DEGREE_NAMES: dict[int, str] = {
    1: "tonic",
    2: "second",
    3: "third",
    4: "fourth",
    5: "fifth",
    6: "sixth",
    7: "seventh",
}

_RAISED_PREFIXES: dict[int, str] = {
    1: "raised",
    2: "double_raised",
    3: "triple_raised",
    4: "quadruple_raised",
    5: "quintuple_raised",
    6: "sextuple_raised",
}

_LOWERED_PREFIXES: dict[int, str] = {
    1: "lowered",
    2: "double_lowered",
    3: "triple_lowered",
    4: "quadruple_lowered",
    5: "quintuple_lowered",
    6: "sextuple_lowered",
}


class InflectionQualifier(str, Enum):
    """Qualification d'une inflexion hors union des formes mineures."""

    BORROWED_FROM_MAJOR = "borrowed_from_major"
    CHROMATIC = "chromatic"


#: Alias historiques de :class:`InflectionQualifier`.
OutsideQualifier = InflectionQualifier
ChromaticQualifier = InflectionQualifier


def degree_by_letter(tonic: Pitch | str, pitch: Pitch | str) -> int:
    """Degré 1-7 déterminé par la seule lettre de la hauteur depuis la tonique."""
    root = parse_pitch(tonic) if isinstance(tonic, str) else tonic
    target = parse_pitch(pitch) if isinstance(pitch, str) else pitch
    return (LETTERS.index(target.letter) - LETTERS.index(root.letter)) % 7 + 1


def outside_qualifications(degree: int, interval: int) -> tuple[InflectionQualifier, ...]:
    """Qualification(s) d'une hauteur hors union pour un degré homonyme donné.

    ``borrowed_from_major`` uniquement quand l'altération par rapport au
    degré majeur homonyme est nulle (``major_degree_alteration == 0``) ;
    ``chromatic`` sinon — faute de collection nommée compatible dans ce
    module. Les lectures concurrentes éventuelles sont conservées telles
    quelles par l'observation qui les porte.
    """
    if major_degree_alteration(degree, interval) == 0:
        return (InflectionQualifier.BORROWED_FROM_MAJOR,)
    return (InflectionQualifier.CHROMATIC,)


@dataclass(frozen=True, slots=True)
class OutsideDegreeInflection:
    """Inflexion hors formes nommée par degré (lettre) et altération.

    ``alteration`` est l'écart en demi-tons par rapport au degré homonyme
    du mineur naturel (référence stable des degrés 1-5) : ``-1`` pour
    ``lowered_second``, ``+1`` pour ``raised_third`` / ``raised_fourth``.
    Le nom ne dépend jamais de la seule classe de hauteur : ``A#``
    (``raised_tonic``) et ``Bb`` (``lowered_second``) en la mineur ont la
    même classe de hauteur mais pas le même nom.
    """

    degree: int
    alteration: int

    def __post_init__(self) -> None:
        if not 1 <= self.degree <= 7:
            raise MinorError(f"degré hors 1-7: {self.degree}")
        if self.alteration == 0 or abs(self.alteration) > 6:
            raise MinorError(f"altération d'inflexion externe invalide: {self.alteration}")

    @property
    def degree_name(self) -> str:
        return _DEGREE_NAMES[self.degree]

    @property
    def name(self) -> str:
        prefixes = _RAISED_PREFIXES if self.alteration > 0 else _LOWERED_PREFIXES
        return f"{prefixes[abs(self.alteration)]}_{self.degree_name}"

    @property
    def label(self) -> str:
        return self.name

    @property
    def interval_from_tonic(self) -> int:
        return (_NATURAL_MINOR_INTERVALS[self.degree - 1] + self.alteration) % 12

    # Alias explicite du même intervalle observé.
    @property
    def interval(self) -> int:
        return self.interval_from_tonic


#: Alias de :class:`OutsideDegreeInflection`.
ChromaticDegreeInflection = OutsideDegreeInflection


@dataclass(frozen=True, slots=True)
class OutsideInflectionObservation:
    """Inflexion externe observée, sans degré de forme fabriqué.

    Séparée des :class:`InflectionObservation` de degrés variables :
    ``explaining_forms`` est toujours vide (aucune forme mineure n'est
    étendue pour l'absorber) et ``degree_in_form`` vaut ``None``.
    ``qualifications`` conserve toutes les qualifications portées, la
    première étant la qualification principale (``qualifier``).
    """

    inflection: OutsideDegreeInflection
    pitch: Pitch
    qualifier: InflectionQualifier
    position: int | None = None
    qualifications: tuple[InflectionQualifier, ...] = ()

    def __post_init__(self) -> None:
        qualifier = InflectionQualifier(self.qualifier)
        object.__setattr__(self, "qualifier", qualifier)
        qualifications = tuple(InflectionQualifier(q) for q in self.qualifications)
        if not qualifications:
            qualifications = (qualifier,)
        elif qualifier not in qualifications:
            qualifications = (qualifier, *qualifications)
        object.__setattr__(self, "qualifications", qualifications)

    @property
    def name(self) -> str:
        return self.inflection.name

    @property
    def label(self) -> str:
        return self.inflection.name

    @property
    def degree(self) -> int:
        return self.inflection.degree

    @property
    def degree_name(self) -> str:
        return self.inflection.degree_name

    @property
    def alteration(self) -> int:
        return self.inflection.alteration

    @property
    def interval_from_tonic(self) -> int:
        return self.inflection.interval_from_tonic

    @property
    def interval(self) -> int:
        return self.inflection.interval_from_tonic

    @property
    def qualification(self) -> InflectionQualifier:
        return self.qualifier

    @property
    def is_borrowed_from_major(self) -> bool:
        return self.qualifier is InflectionQualifier.BORROWED_FROM_MAJOR

    @property
    def borrowed_from_major(self) -> bool:
        return self.is_borrowed_from_major

    @property
    def is_chromatic(self) -> bool:
        return self.qualifier is InflectionQualifier.CHROMATIC

    @property
    def chromatic(self) -> bool:
        return self.is_chromatic

    @property
    def explaining_forms(self) -> tuple[MinorForm, ...]:
        """Aucune forme mineure expliquée : la collection n'est pas étendue."""
        return ()

    @property
    def degree_in_form(self) -> None:
        """Aucun degré de forme : ``None`` pour toute forme candidate."""
        return None

    def summary(self) -> dict[str, object]:
        """Résumé sérialisable de l'observation externe."""
        return {
            "position": self.position,
            "pitch": self.pitch.name,
            "name": self.name,
            "label": self.label,
            "degree": self.degree,
            "degree_name": self.degree_name,
            "alteration": self.alteration,
            "interval_from_tonic": self.interval_from_tonic,
            "qualifier": self.qualifier.value,
            "qualifications": [q.value for q in self.qualifications],
            "explaining_forms": [],
        }

    def to_dict(self) -> dict[str, object]:
        return self.summary()


#: Alias de :class:`OutsideInflectionObservation`.
ChromaticInflectionObservation = OutsideInflectionObservation
OutsideCollectionInflectionObservation = OutsideInflectionObservation


def classify_outside_pitch(
    tonic: Pitch | str, pitch: Pitch | str, position: int | None = None
) -> OutsideInflectionObservation | None:
    """Nomme une hauteur hors union des formes et hors degrés variables.

    Retourne ``None`` quand l'intervalle est dans l'union des formes
    (degrés stables inclus) ou dans les intervalles variables 8/9/10/11 —
    la classification 6/7 de :func:`classify_variable_pitch` est inchangée
    et prioritaire. Sinon, le degré vient de la lettre depuis la tonique
    et l'altération de l'écart au degré homonyme du mineur naturel.
    """
    root = parse_pitch(tonic) if isinstance(tonic, str) else tonic
    target = parse_pitch(pitch) if isinstance(pitch, str) else pitch
    interval = degree_interval(root, target)
    if interval in _VARIABLE_INTERVALS or interval in _MINOR_UNION_INTERVALS:
        return None
    degree = degree_by_letter(root, target)
    delta = interval - _NATURAL_MINOR_INTERVALS[degree - 1]
    while delta > 6:
        delta -= 12
    while delta < -6:
        delta += 12
    if delta == 0:
        return None
    qualifications = outside_qualifications(degree, interval)
    return OutsideInflectionObservation(
        inflection=OutsideDegreeInflection(degree, delta),
        pitch=target,
        qualifier=qualifications[0],
        position=position,
        qualifications=qualifications,
    )


#: Alias explicites de :func:`classify_outside_pitch`.
classify_chromatic_pitch = classify_outside_pitch
classify_outside_collection_pitch = classify_outside_pitch
classify_non_collection_pitch = classify_outside_pitch


def outside_inflection_name(tonic: Pitch | str, pitch: Pitch | str) -> str | None:
    """Nom d'inflexion externe (ex. ``lowered_second``) ou ``None``."""
    observation = classify_outside_pitch(tonic, pitch)
    return observation.name if observation is not None else None
