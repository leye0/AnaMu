"""Suivi des degrés variables dans les lignes ascendantes et descendantes.

H08 — « suivre les degrés variables dans les lignes ascendantes et descendantes ».

Une ligne mélodique est parcourue note à note ; pour chaque hauteur :

- la **direction** par rapport à la note précédente (ascendante, descendante,
  répétition) est observée, pas supposée ;
- si la hauteur est un degré variable (6 ou 7, intervalle 8/9/10/11), son
  **inflexion** est enregistrée ;
- si la hauteur est hors de l'union des formes et hors des intervalles
  variables, son **inflexion externe** est nommée séparément (lettre +
  altération, ``borrowed_from_major`` ou ``chromatic``) sans degré de forme
  fabriqué et sans changer la convention ni les formes des autres notes ;
- la compatibilité avec la convention classique du mineur mélodique est
  rapportée : montée → sixte et sensible haussées, descente → sous-tonique et
  sixte basse. Toute divergence est nommée, jamais corrigée.

États distincts : ``follows_classical_convention``, ``diverges_from_classical_convention``,
``no_variable_degrees``. Une ligne peut être expliquée par plusieurs formes :
le suivi ne tranche pas, il rapporte les formes par segment et pour l'ensemble.

Classification d'usage (:class:`LineUsage`), distincte de ``ConventionState``
et fondée uniquement sur les inflexions observées et la direction des
segments : ``bidirectional_jazz_melodic`` quand sixte haussée et sensible
haussée apparaissent dans des segments ascendants **et** descendants ;
``dorian_borrowing`` quand sixte haussée coexiste avec sous-tonique sans
sensible haussée déterminante. Les lignes mixtes ou insuffisamment
déterminées restent sans usage nommé (``None``) ; les divergences nommées
et les explications concurrentes de ``evidence`` sont conservées telles
quelles, jamais corrigées. Aucune analyse d'accords n'est introduite.

Contexte harmonique observé, sans analyse d'accords : quand une septième
haussée (intervalle 11) est immédiatement suivie, dans la ligne, d'une hauteur
de tonique (intervalle 0 depuis la tonique), ce fait mélodique est exposé
comme ``leading_tone_resolution``. Aucun accord n'est lu ni inféré : ni
dominante, ni progression. En l'absence de résolution immédiate observée,
rien n'est affirmé.

Direction : avec octave explicite (``A3``, ``F#4``), la hauteur absolue décide ;
sans octave, l'intervalle le plus court en classes de hauteur est utilisé.
Cas limite sans octave : un écart d'exactement 6 demi-tons (triton) n'a pas
d'intervalle le plus court — +6 et -6 sont égaux — donc la direction est
**ambiguë** (``Direction.AMBIGUOUS``, jamais ascendante par défaut). Un pas
ambigu n'appartient à aucun segment ascendant ou descendant, ne fonde aucune
divergence de convention, mais son inflexion et son évidence restent
enregistrées ; le résumé sérialisable expose ces pas.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, replace
from enum import Enum

from .collections import (
    FORM_INTERVALS,
    Inflection,
    MinorError,
    MinorForm,
    Pitch,
    degree_interval,
    parse_pitch,
)
from .inflections import (
    DegreeInflection,
    InflectionObservation,
    OutsideInflectionObservation,
    classify_outside_pitch,
    classify_variable_pitch,
    forms_explaining,
)

__all__ = [
    "ConventionState",
    "Direction",
    "LineAnalysis",
    "LineSegment",
    "LineStep",
    "LineUsage",
    "follow_chromatic_inflections",
    "follow_outside_inflections",
    "follow_variable_degrees",
    "track_line",
]

_NOTE_RE = re.compile(r"^([A-Ga-g][#b♯♭xX]*)(-?\d+)?$")


class Direction(str, Enum):
    ASCENDING = "ascending"
    DESCENDING = "descending"
    REPEAT = "repeat"
    ORIGIN = "origin"
    #: Triton sans octave des deux côtés : +6 et -6 sont équiprobables.
    AMBIGUOUS = "ambiguous"


class ConventionState(str, Enum):
    FOLLOWS = "follows_classical_convention"
    DIVERGES = "diverges_from_classical_convention"
    NO_VARIABLE_DEGREES = "no_variable_degrees"


class LineUsage(str, Enum):
    """Usage non classique nommé, distinct de :class:`ConventionState`.

    Classé uniquement à partir des inflexions de degrés variables observées
    et de la direction des segments portant ces inflexions :

    - ``BIDIRECTIONAL_JAZZ_MELODIC`` — sixte haussée et sensible haussée
      observées dans au moins un segment ascendant et au moins un segment
      descendant (usage bidirectionnel du mélodique dit jazz) ;
    - ``DORIAN_BORROWING`` — sixte haussée observée coexistant avec une
      sous-tonique, sans sensible haussée déterminante (emprunt dorien).

    Toute autre ligne (mixte ou insuffisamment déterminée) ne reçoit aucun
    usage nommé : le champ vaut ``None``. L'usage ne remplace jamais la
    convention classique ni ses divergences nommées.
    """

    BIDIRECTIONAL_JAZZ_MELODIC = "bidirectional_jazz_melodic"
    DORIAN_BORROWING = "dorian_borrowing"


@dataclass(frozen=True, slots=True)
class LineNote:
    """Hauteur de ligne avec octave optionnel pour la direction absolue."""

    pitch: Pitch
    octave: int | None = None

    @property
    def height(self) -> int | None:
        if self.octave is None:
            return None
        return self.pitch.pc + 12 * self.octave


def parse_line_note(text: str) -> LineNote:
    """``A``, ``F#``, ``Bb3``, ``C#4`` — graphie avec octave optionnel."""
    raw = text.strip()
    match = _NOTE_RE.match(raw)
    if not match:
        raise MinorError(f"hauteur de ligne illisible: {text!r}")
    pitch = parse_pitch(match.group(1))
    octave = int(match.group(2)) if match.group(2) is not None else None
    return LineNote(pitch, octave)


def _coerce_note(value: Pitch | LineNote | str) -> LineNote:
    if isinstance(value, LineNote):
        return value
    if isinstance(value, Pitch):
        return LineNote(value)
    return parse_line_note(value)


def _direction(source: LineNote, target: LineNote) -> tuple[Direction, int]:
    """Direction et intervalle signé entre deux notes consécutives.

    Avec octaves explicites des deux côtés, la hauteur absolue décide
    (y compris pour un triton). Sinon — octave manquante d'un ou des deux
    côtés — la direction vient de l'intervalle le plus court en classes de
    hauteur, sauf pour un écart de 6 demi-tons où les deux sens sont
    égaux : direction ``AMBIGUOUS`` (l'intervalle signé rapporté vaut +6,
    valeur d'égalité sans signification directionnelle).
    """
    if source.height is not None and target.height is not None:
        delta = target.height - source.height
        if delta > 0:
            return Direction.ASCENDING, delta
        if delta < 0:
            return Direction.DESCENDING, delta
        return Direction.REPEAT, 0
    diff = (target.pitch.pc - source.pitch.pc) % 12
    if diff == 6:
        return Direction.AMBIGUOUS, 6
    signed = diff - 12 if diff > 6 else diff
    if signed > 0:
        return Direction.ASCENDING, signed
    if signed < 0:
        return Direction.DESCENDING, signed
    return Direction.REPEAT, 0


@dataclass(frozen=True, slots=True)
class LineStep:
    """Une note de la ligne : direction, degré variable, formes compatibles.

    ``outside_inflection`` porte l'inflexion externe éventuelle (hors union
    des formes, hors degrés variables), séparément de ``variable`` ; pour
    ces hauteurs ``degree_in_form`` reste ``None`` dans toutes les formes.
    """

    index: int
    note: LineNote
    direction: Direction
    interval_from_tonic: int
    variable: InflectionObservation | None
    degree_in_form: dict[MinorForm, int | None]
    outside_inflection: OutsideInflectionObservation | None = None
    leading_tone_resolution: bool = False

    @property
    def pitch(self) -> Pitch:
        return self.note.pitch

    @property
    def is_variable(self) -> bool:
        return self.variable is not None

    @property
    def is_raised_sixth(self) -> bool:
        return self.variable is not None and self.variable.is_raised_sixth

    @property
    def is_raised_seventh(self) -> bool:
        return self.variable is not None and self.variable.is_raised_seventh

    @property
    def is_leading_tone_resolution(self) -> bool:
        return self.leading_tone_resolution

    @property
    def outside(self) -> OutsideInflectionObservation | None:
        return self.outside_inflection

    @property
    def chromatic_inflection(self) -> OutsideInflectionObservation | None:
        return self.outside_inflection

    @property
    def chromatic(self) -> OutsideInflectionObservation | None:
        return self.outside_inflection

    @property
    def is_outside(self) -> bool:
        return self.outside_inflection is not None

    @property
    def is_chromatic(self) -> bool:
        return self.outside_inflection is not None

    @property
    def is_borrowed_from_major(self) -> bool:
        return self.outside_inflection is not None and self.outside_inflection.is_borrowed_from_major


@dataclass(frozen=True, slots=True)
class LineSegment:
    """Segment de direction constante.

    Un segment ``AMBIGUOUS`` ne contient que le pas ambigu lui-même : il
    n'est ni ascendant ni descendant et n'appartient à aucun run orienté.
    """

    direction: Direction
    start: int
    end: int  # inclus
    steps: tuple[LineStep, ...]

    @property
    def variable_events(self) -> tuple[InflectionObservation, ...]:
        return tuple(s.variable for s in self.steps if s.variable is not None)

    @property
    def outside_events(self) -> tuple[OutsideInflectionObservation, ...]:
        return tuple(s.outside_inflection for s in self.steps if s.outside_inflection is not None)

    @property
    def chromatic_events(self) -> tuple[OutsideInflectionObservation, ...]:
        return self.outside_events

    @property
    def outside_inflections(self) -> tuple[OutsideInflectionObservation, ...]:
        return self.outside_events

    @property
    def is_ascending_run(self) -> bool:
        return self.direction is Direction.ASCENDING

    @property
    def is_descending_run(self) -> bool:
        return self.direction is Direction.DESCENDING


#: Libellés de divergence par rapport à la convention classique du mélodique.
DIVERGENCE_LABELS: dict[str, str] = {
    "lowered_sixth_in_ascending_run": "lowered_sixth_in_ascending_run",
    "lowered_seventh_in_ascending_run": "lowered_seventh_in_ascending_run",
    "raised_sixth_in_descending_run": "raised_sixth_in_descending_run",
    "raised_seventh_in_descending_run": "raised_seventh_in_descending_run",
}


def _divergence_for(event: InflectionObservation, direction: Direction) -> str | None:
    """Nom de la divergence par rapport à la convention mélodique classique.

    Un pas ``AMBIGUOUS`` ne produit aucune divergence : sa direction n'est
    pas supposée, donc ni ascension ni descente ne peuvent être invoquées.
    """
    if direction is Direction.ASCENDING:
        if event.inflection.degree == 6 and event.inflection.inflection is Inflection.LOWERED:
            return DIVERGENCE_LABELS["lowered_sixth_in_ascending_run"]
        if event.inflection.degree == 7 and event.inflection.inflection is Inflection.LOWERED:
            return DIVERGENCE_LABELS["lowered_seventh_in_ascending_run"]
    if direction is Direction.DESCENDING:
        if event.inflection.degree == 6 and event.inflection.inflection is Inflection.RAISED:
            return DIVERGENCE_LABELS["raised_sixth_in_descending_run"]
        if event.inflection.degree == 7 and event.inflection.inflection is Inflection.RAISED:
            return DIVERGENCE_LABELS["raised_seventh_in_descending_run"]
    return None


@dataclass(frozen=True, slots=True)
class LineAnalysis:
    """Résultat du suivi note à note d'une ligne mineure.

    ``outside_events`` liste les inflexions externes (hors union, hors
    degrés variables) séparément de ``variable_events`` : elles ne
    comptent ni comme degrés variables ni comme divergences de convention.
    """

    tonic: Pitch
    steps: tuple[LineStep, ...]
    segments: tuple[LineSegment, ...]
    variable_events: tuple[InflectionObservation, ...]
    divergences: tuple[str, ...]
    convention: ConventionState
    usage: LineUsage | None
    whole_line_forms: tuple[MinorForm, ...]
    segment_forms: tuple[tuple[MinorForm, ...], ...]
    is_classical_melodic: bool
    outside_events: tuple[OutsideInflectionObservation, ...] = ()

    @property
    def chromatic_events(self) -> tuple[OutsideInflectionObservation, ...]:
        return self.outside_events

    @property
    def outside_inflections(self) -> tuple[OutsideInflectionObservation, ...]:
        return self.outside_events

    @property
    def chromatic_inflections(self) -> tuple[OutsideInflectionObservation, ...]:
        return self.outside_events

    @property
    def borrowed_from_major_events(self) -> tuple[OutsideInflectionObservation, ...]:
        return tuple(e for e in self.outside_events if e.is_borrowed_from_major)

    @property
    def ambiguous_steps(self) -> tuple[LineStep, ...]:
        return tuple(s for s in self.steps if s.direction is Direction.AMBIGUOUS)

    @property
    def leading_tone_resolutions(self) -> tuple[LineStep, ...]:
        """Septièmes haussées immédiatement suivies de la tonique dans la ligne.

        Fait mélodique observé uniquement : aucun accord, aucune fonction de
        dominante ou progression n'en est inférée. Le libellé sérialisé est
        ``leading_tone_resolution``.
        """
        return tuple(s for s in self.steps if s.leading_tone_resolution)

    @property
    def leading_tone_resolution(self) -> bool:
        return any(s.leading_tone_resolution for s in self.steps)

    @property
    def raised_sixths(self) -> tuple[InflectionObservation, ...]:
        return tuple(e for e in self.variable_events if e.is_raised_sixth)

    @property
    def raised_sevenths(self) -> tuple[InflectionObservation, ...]:
        return tuple(e for e in self.variable_events if e.is_raised_seventh)

    @property
    def lowered_sixths(self) -> tuple[InflectionObservation, ...]:
        return tuple(
            e for e in self.variable_events if e.inflection == DegreeInflection(6, Inflection.LOWERED)
        )

    @property
    def lowered_sevenths(self) -> tuple[InflectionObservation, ...]:
        return tuple(
            e for e in self.variable_events if e.inflection == DegreeInflection(7, Inflection.LOWERED)
        )

    def summary(self) -> dict[str, object]:
        """Résumé sérialisable pour rapports et preuves."""
        outside_summaries = [e.summary() for e in self.outside_events]
        return {
            "tonic": self.tonic.name,
            "step_count": len(self.steps),
            "variable_event_count": len(self.variable_events),
            "raised_sixth_count": len(self.raised_sixths),
            "raised_seventh_count": len(self.raised_sevenths),
            "lowered_sixth_count": len(self.lowered_sixths),
            "lowered_seventh_count": len(self.lowered_sevenths),
            "outside_inflection_count": len(self.outside_events),
            "outside_inflections": list(outside_summaries),
            "chromatic_inflection_count": len(self.outside_events),
            "chromatic_inflections": list(outside_summaries),
            "borrowed_from_major_count": len(self.borrowed_from_major_events),
            "borrowed_from_major_inflections": [
                e.summary() for e in self.borrowed_from_major_events
            ],
            "convention": self.convention.value,
            "usage": self.usage.value if self.usage is not None else None,
            "divergences": list(self.divergences),
            "ambiguous_step_count": len(self.ambiguous_steps),
            "ambiguous_step_positions": [s.index for s in self.ambiguous_steps],
            "leading_tone_resolution_count": len(self.leading_tone_resolutions),
            "leading_tone_resolution_positions": [
                s.index for s in self.leading_tone_resolutions
            ],
            "leading_tone_resolutions": [
                "leading_tone_resolution" for _ in self.leading_tone_resolutions
            ],
            "whole_line_forms": [f.value for f in self.whole_line_forms],
            "is_classical_melodic": self.is_classical_melodic,
        }


def _degrees_for_all_forms(tonic_pc: int, pc: int) -> dict[MinorForm, int | None]:
    result: dict[MinorForm, int | None] = {}
    for form, intervals in FORM_INTERVALS.items():
        degree = None
        for index, interval in enumerate(intervals):
            if (tonic_pc + interval) % 12 == pc % 12:
                degree = index + 1
                break
        result[form] = degree
    return result


def track_line(
    notes: tuple[Pitch | LineNote | str, ...] | list[Pitch | LineNote | str],
    tonic: Pitch | str,
) -> LineAnalysis:
    """Parcourt la ligne note à note et rapporte les degrés variables.

    ``notes`` accepte des :class:`Pitch`, des :class:`LineNote` ou des graphies
    (``"F#"``, ``"Bb3"``). La tonique sert de référence d'intervalle ; la forme
    n'est pas imposée : les degrés sont calculés pour chaque forme candidate.
    """
    if not notes:
        raise MinorError("ligne vide")
    root = parse_pitch(tonic) if isinstance(tonic, str) else tonic
    coerced = [_coerce_note(n) for n in notes]

    steps: list[LineStep] = []
    events: list[InflectionObservation] = []
    outside_events: list[OutsideInflectionObservation] = []
    divergences: list[str] = []
    previous_step: LineStep | None = None
    previous: LineNote | None = None
    for index, note in enumerate(coerced):
        if previous is None:
            direction = Direction.ORIGIN
        else:
            direction, _ = _direction(previous, note)
        interval = degree_interval(root, note.pitch)
        variable = classify_variable_pitch(root, note.pitch, position=index)
        outside: OutsideInflectionObservation | None = None
        if variable is not None:
            events.append(variable)
            label = _divergence_for(variable, direction)
            if label is not None:
                divergences.append(label)
        else:
            outside = classify_outside_pitch(root, note.pitch, position=index)
            if outside is not None:
                outside_events.append(outside)
        degrees = _degrees_for_all_forms(root.pc, note.pitch.pc)
        step = LineStep(
            index=index,
            note=note,
            direction=direction,
            interval_from_tonic=interval,
            variable=variable,
            degree_in_form=degrees,
            outside_inflection=outside,
        )
        # Résolution de sensible observée : septième haussée immédiatement
        # suivie de la tonique. Le pas se porte sur la septième haussée ;
        # la note suivante (intervalle 0) ne la porte pas. ``leading_tone_
        # resolution`` sur une étape non sensible vaut toujours False.
        if (
            previous_step is not None
            and previous_step.is_raised_seventh
            and interval == 0
        ):
            previous_step = replace(previous_step, leading_tone_resolution=True)
            steps[-1] = previous_step
        steps.append(step)
        previous_step = step
        previous = note

    segments = _segment_steps(steps)
    whole_forms = _forms_for_all_pitches(root.pc, coerced)
    segment_forms = tuple(_forms_for_all_pitches(root.pc, [s.note for s in seg.steps]) for seg in segments)

    if not events:
        convention = ConventionState.NO_VARIABLE_DEGREES
    elif divergences:
        convention = ConventionState.DIVERGES
    else:
        convention = ConventionState.FOLLOWS

    is_classical = _is_classical_melodic(steps, segments, events)
    usage = _classify_usage(segments, events)

    return LineAnalysis(
        tonic=root,
        steps=tuple(steps),
        segments=segments,
        variable_events=tuple(events),
        divergences=tuple(divergences),
        convention=convention,
        usage=usage,
        whole_line_forms=whole_forms,
        segment_forms=segment_forms,
        is_classical_melodic=is_classical,
        outside_events=tuple(outside_events),
    )


def follow_variable_degrees(
    notes: tuple[Pitch | LineNote | str, ...] | list[Pitch | LineNote | str],
    tonic: Pitch | str,
) -> tuple[InflectionObservation, ...]:
    """Ne garde que les inflexions de degrés variables, dans l'ordre de la ligne."""
    return track_line(notes, tonic).variable_events


def follow_outside_inflections(
    notes: tuple[Pitch | LineNote | str, ...] | list[Pitch | LineNote | str],
    tonic: Pitch | str,
) -> tuple[OutsideInflectionObservation, ...]:
    """Ne garde que les inflexions externes, dans l'ordre de la ligne."""
    return track_line(notes, tonic).outside_events


def follow_chromatic_inflections(
    notes: tuple[Pitch | LineNote | str, ...] | list[Pitch | LineNote | str],
    tonic: Pitch | str,
) -> tuple[OutsideInflectionObservation, ...]:
    """Alias de :func:`follow_outside_inflections`."""
    return track_line(notes, tonic).outside_events


def _segment_steps(steps: list[LineStep]) -> tuple[LineSegment, ...]:
    segments: list[LineSegment] = []
    if not steps:
        return ()
    current_dir = steps[0].direction
    start = 0
    for index, step in enumerate(steps):
        if step.direction is not current_dir:
            segments.append(
                LineSegment(direction=current_dir, start=start, end=index - 1, steps=tuple(steps[start:index]))
            )
            current_dir = step.direction
            start = index
    segments.append(
        LineSegment(direction=current_dir, start=start, end=len(steps) - 1, steps=tuple(steps[start:]))
    )
    return tuple(segments)


def _forms_for_all_pitches(tonic_pc: int, notes: list[LineNote]) -> tuple[MinorForm, ...]:
    """Formes dont la collection contient toutes les hauteurs de la liste."""
    pcs = {n.pitch.pc % 12 for n in notes}
    matches = []
    for form, intervals in FORM_INTERVALS.items():
        scale_pcs = {(tonic_pc + interval) % 12 for interval in intervals}
        if pcs <= scale_pcs:
            matches.append(form)
    return tuple(matches)


def _classify_usage(
    segments: tuple[LineSegment, ...],
    events: list[InflectionObservation],
) -> LineUsage | None:
    """Usage non classique nommé d'après inflexions observées et directions.

    - **bidirectionnel jazz** : sixte haussée et sensible haussée observées
      chacune dans au moins un segment ascendant et au moins un segment
      descendant. Aucune inflexion abaissée concurrente (sixte basse ou
      sous-tonique) ne doit contaminer ce profil : une ligne mixte qui
      porte aussi des abaissements reste sans usage nommé.
    - **emprunt dorien** : sixte haussée observée coexistant avec une
      sous-tonique, sans sensible haussée déterminante. « Déterminante »
      suit la sémantique ``evidence`` : une sensible haussée dans le même
      segment qu'une sixte haussée écarte le dorien pour ce contexte ; une
      sensible haussée isolée dans un autre segment ne produit pas, à elle
      seule, de verdict global — le profil mixte reste alors sans usage
      nommé plutôt que d'élire un camp.

    Les lignes insuffisamment déterminées (sixte haussée seule, sans
    septième observée) et les lignes mixtes incompatibles ne reçoivent
    aucun usage (``None``) : leurs divergences nommées et les explications
    concurrentes d'``evidence`` (dont ``compatible_with_dorian`` au niveau
    du VI haussé) sont conservées telles quelles.
    """
    lowered = tuple(
        e
        for e in events
        if e.inflection.inflection is Inflection.LOWERED
    )

    def in_ascending(event: InflectionObservation) -> bool:
        return any(
            seg.is_ascending_run and event in seg.variable_events for seg in segments
        )

    def in_descending(event: InflectionObservation) -> bool:
        return any(
            seg.is_descending_run and event in seg.variable_events for seg in segments
        )

    raised_sixths = [e for e in events if e.is_raised_sixth]
    raised_sevenths = [e for e in events if e.is_raised_seventh]
    lowered_sevenths = [
        e
        for e in events
        if e.inflection == DegreeInflection(7, Inflection.LOWERED)
    ]

    # Bidirectionnel jazz : 6↑ et 7↑ dans les deux sens, sans abaissement.
    if raised_sixths and raised_sevenths and not lowered:
        if (
            any(in_ascending(e) for e in raised_sixths)
            and any(in_descending(e) for e in raised_sixths)
            and any(in_ascending(e) for e in raised_sevenths)
            and any(in_descending(e) for e in raised_sevenths)
        ):
            return LineUsage.BIDIRECTIONAL_JAZZ_MELODIC

    # Emprunt dorien : 6↑ avec b7, sans sensible haussée déterminante.
    # Déterminante = sensible haussée dans le segment d'une sixte haussée
    # (même contexte que validate_raised_sixth). Une sensible haussée hors
    # de tout segment portant une sixte haussée rend le profil mixte :
    # aucun usage nommé n'est élu.
    if raised_sixths and lowered_sevenths:
        raised_seventh_determining = _has_determining_raised_seventh(
            segments, raised_sixths, raised_sevenths
        )
        raised_seventh_elsewhere = any(
            not _shares_segment_with_raised_sixth(segments, e, raised_sixths)
            for e in raised_sevenths
        )
        if not raised_seventh_determining and not raised_seventh_elsewhere:
            return LineUsage.DORIAN_BORROWING

    return None


def _segment_index_for(analysis_segments: tuple[LineSegment, ...], event: InflectionObservation) -> int | None:
    if event.position is None:
        return None
    for index, segment in enumerate(analysis_segments):
        if segment.start <= event.position <= segment.end:
            return index
    return None


def _shares_segment_with_raised_sixth(
    segments: tuple[LineSegment, ...],
    event: InflectionObservation,
    raised_sixths: list[InflectionObservation],
) -> bool:
    event_segment = _segment_index_for(segments, event)
    if event_segment is None:
        return False
    return any(
        _segment_index_for(segments, sixth) == event_segment for sixth in raised_sixths
    )


def _has_determining_raised_seventh(
    segments: tuple[LineSegment, ...],
    raised_sixths: list[InflectionObservation],
    raised_sevenths: list[InflectionObservation],
) -> bool:
    """Sensible haussée dans le même segment qu'une sixte haussée."""
    return any(
        _shares_segment_with_raised_sixth(segments, seventh, raised_sixths)
        for seventh in raised_sevenths
    )


def _is_classical_melodic(
    steps: list[LineStep],
    segments: tuple[LineSegment, ...],
    events: list[InflectionObservation],
) -> bool:
    """La ligne suit-elle le mineur mélodique classique (montée/descente) ?

    Vrai quand les segments ascendants n'utilisent que les inflexions du
    mélodique ascendant (6 haussé, 7 haussée) et les segments descendants que
    celles du mélodique descendant / naturel (b7, b6). Une ligne sans degrés
    variables n'est pas « classique » : l'état est ``no_variable_degrees``.
    Les segments ``AMBIGUOUS`` ne tranchent ni dans un sens ni dans l'autre.
    """
    if not events:
        return False
    for segment in segments:
        for event in segment.variable_events:
            if segment.is_ascending_run:
                if event.inflection.inflection is Inflection.LOWERED:
                    return False
            elif segment.is_descending_run:
                if event.inflection.inflection is Inflection.RAISED:
                    return False
    return True
