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
"""

from __future__ import annotations

from dataclasses import dataclass

from .collections import (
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
    parse_pitch,
)

__all__ = [
    "AUGMENTED_SECOND_PAIR",
    "SIGNATURE_INFLECTIONS",
    "DegreeInflection",
    "InflectionObservation",
    "classify_variable_pitch",
    "forms_explaining",
    "inflection_spelling",
    "is_lowered_seventh",
    "is_lowered_sixth",
    "is_raised_seventh",
    "is_raised_sixth",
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
