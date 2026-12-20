"""Validation du VI haussé distinctif et des explications concurrentes.

H08 — « Valider le VI haussé distinctif ».

La sixte haussée (degré 6 à la sixte majeure de la tonique) est compatible avec
plusieurs explications :

- **mineur mélodique ascendant** : sixte haussée **et** sensible haussée, en
  contexte mineur (tierce basse observée) — cas distinctif de H08 ;
- **dorien** : sixte haussée avec sous-tonique (b7) — inflexion dorienne, pas
  une preuve du mélodique ;
- **degré 6 du majeur** : aucune preuve mineure, la sixte haussée est le
  degré 6 ordinaire d'un centre majeur ;
- **septième non observée** : les explications dorienne et mélodique restent
  toutes deux ouvertes — état ``ambiguous_multiple_explanations``.

La validation rapporte les explications conservées et un verdict distinctif ;
elle ne supprime jamais une explication concurrente non éliminée par la preuve.

Contexte harmonique observé, sans analyse d'accords : quand la ligne porte une
septième haussée immédiatement suivie de la tonique (``leading_tone_resolution``,
voir ``lines``), ce fait mélodique est ajouté comme raison nommée supplémentaire
à ``RaisedSixthEvidence.reasons`` et au résumé du rapport. Il ne change jamais
l'état (``DistinctivenessState``), les explications concurrentes ni les autres
raisons ; aucun accord n'est lu, calculé ou exigé en entrée.
"""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum

from .collections import Inflection, MinorForm, Pitch
from .inflections import DegreeInflection, InflectionObservation
from .lines import LineAnalysis, track_line

__all__ = [
    "CompetingExplanation",
    "DistinctivenessState",
    "RaisedSixthEvidence",
    "VariableDegreeReport",
    "minor_evidence_labels",
    "validate_raised_sixth",
    "variable_degree_report",
]


class DistinctivenessState(str, Enum):
    DISTINCTIVE_MELODIC_MINOR = "distinctive_melodic_minor"
    COMPATIBLE_DORIEN = "compatible_with_dorian"
    COMPATIBLE_MAJOR = "compatible_with_major_degree_sixth"
    AMBIGUOUS = "ambiguous_multiple_explanations"
    NOT_OBSERVED = "raised_sixth_not_observed"


class CompetingExplanation(str, Enum):
    MELODIC_MINOR_ASC = "melodic_minor_ascending"
    DORIEN = "dorian"
    MAJOR_DEGREE_SIXTH = "major_degree_sixth"
    SEVENTH_NOT_OBSERVED = "seventh_not_observed"


#: Interval de la tierce basse (b3) — preuve de contexte mineur.
MINOR_THIRD_INTERVAL = 3
#: Interval de la tierce majeure (3) — absence de preuve mineure.
MAJOR_THIRD_INTERVAL = 4


def minor_evidence_labels(analysis: LineAnalysis) -> tuple[str, ...]:
    """Marqueurs de contexte mineur observés dans la ligne.

    ``lowered_third_observed`` : la b3 (intervalle 3) apparaît. Aucune preuve
    mineure n'est inventée en son absence — le majeur reste ouvert.
    """
    labels: list[str] = []
    if any(step.interval_from_tonic == MINOR_THIRD_INTERVAL for step in analysis.steps):
        labels.append("lowered_third_observed")
    return tuple(labels)


@dataclass(frozen=True, slots=True)
class RaisedSixthEvidence:
    """Preuve du VI haussé avec ses explications concurrentes conservées."""

    tonic: Pitch
    occurrences: tuple[InflectionObservation, ...]
    minor_evidence: tuple[str, ...]
    seventh_inflections: tuple[DegreeInflection, ...]
    competing_explanations: tuple[CompetingExplanation, ...]
    state: DistinctivenessState
    reasons: tuple[str, ...]
    in_ascending_runs: tuple[InflectionObservation, ...]

    @property
    def is_distinctive(self) -> bool:
        return self.state is DistinctivenessState.DISTINCTIVE_MELODIC_MINOR

    @property
    def raised_seventh_count(self) -> int:
        return sum(1 for d in self.seventh_inflections if d.inflection is Inflection.RAISED)

    @property
    def lowered_seventh_count(self) -> int:
        return sum(1 for d in self.seventh_inflections if d.inflection is Inflection.LOWERED)

    @property
    def has_leading_tone_resolution(self) -> bool:
        """Septième haussée immédiatement suivie de la tonique dans la ligne.

        Raison supplémentaire seulement : ne change ni ``state`` ni les
        explications concurrentes. Derivation depuis les raisons nommées,
        aucun accord lu ou inféré.
        """
        return "leading_tone_resolution" in self.reasons

    def summary(self) -> dict[str, object]:
        return {
            "tonic": self.tonic.name,
            "raised_sixth_count": len(self.occurrences),
            "state": self.state.value,
            "is_distinctive": self.is_distinctive,
            "minor_evidence": list(self.minor_evidence),
            "competing_explanations": [e.value for e in self.competing_explanations],
            "reasons": list(self.reasons),
            "leading_tone_resolution": self.has_leading_tone_resolution,
            "leading_tone_resolution_count": 1 if self.has_leading_tone_resolution else 0,
            "in_ascending_runs": len(self.in_ascending_runs),
        }


def validate_raised_sixth(
    analysis_or_notes: LineAnalysis | tuple | list,
    tonic: Pitch | str | None = None,
) -> RaisedSixthEvidence:
    """Valide le caractère distinctif du VI haussé dans une ligne mineure.

    Accepte un :class:`LineAnalysis` (tonique déduite) ou une suite de notes
    avec sa tonique. Le verdict ``distinctive_melodic_minor`` exige :
    sixte haussée observée, preuve mineure (b3) et sensible haussée observée
    **dans le même segment de direction** — seule combinaison qui élimine le
    dorien et le degré 6 du majeur. Les septièmes des autres segments ne
    contaminent pas le contexte de la sixte haussée.
    """
    if isinstance(analysis_or_notes, LineAnalysis):
        analysis = analysis_or_notes
    else:
        if tonic is None:
            raise ValueError("tonique requise pour une ligne brute")
        analysis = track_line(analysis_or_notes, tonic)

    raised_sixths = tuple(
        e
        for e in analysis.variable_events
        if e.inflection == DegreeInflection(6, Inflection.RAISED)
    )
    minor_labels = minor_evidence_labels(analysis)
    has_minor = bool(minor_labels)

    in_ascending = tuple(
        e
        for e in raised_sixths
        if _is_in_ascending_run(analysis, e)
    )

    reasons: list[str] = []
    competing: list[CompetingExplanation] = []

    if not raised_sixths:
        reasons.append("raised_sixth_not_observed")
        if analysis.leading_tone_resolution:
            reasons.append("leading_tone_resolution")
        return RaisedSixthEvidence(
            tonic=analysis.tonic,
            occurrences=(),
            minor_evidence=minor_labels,
            seventh_inflections=(),
            competing_explanations=(),
            state=DistinctivenessState.NOT_OBSERVED,
            reasons=tuple(reasons),
            in_ascending_runs=(),
        )

    seventh_infs = tuple(e.inflection for e in analysis.variable_events if e.inflection.degree == 7)

    if not has_minor:
        competing.append(CompetingExplanation.MAJOR_DEGREE_SIXTH)
        reasons.append("no_minor_evidence_major_degree_sixth_still_open")
    else:
        reasons.append("lowered_third_observed")

    # Contexte de septième par segment portant une sixte haussée.
    context_sevenths = _seventh_context_for_raised_sixths(analysis, raised_sixths)
    for ctx in context_sevenths:
        reasons.append(ctx)

    has_context_raised_7 = any("raised_seventh_in_context" in ctx for ctx in context_sevenths)
    has_context_lowered_7 = any("lowered_seventh_in_context" in ctx for ctx in context_sevenths)
    has_context_missing_7 = any("seventh_not_in_context" in ctx for ctx in context_sevenths)

    if has_context_raised_7 and not has_context_lowered_7 and not has_context_missing_7:
        competing.append(CompetingExplanation.MELODIC_MINOR_ASC)
        reasons.append("raised_seventh_co_occurs_rules_out_dorian")
    elif has_context_lowered_7 and not has_context_raised_7 and not has_context_missing_7:
        competing.append(CompetingExplanation.DORIEN)
        reasons.append("lowered_seventh_co_occurs_dorian_compatible")
    else:
        if has_context_raised_7:
            competing.append(CompetingExplanation.MELODIC_MINOR_ASC)
        if has_context_lowered_7:
            competing.append(CompetingExplanation.DORIEN)
        if has_context_missing_7:
            competing.append(CompetingExplanation.SEVENTH_NOT_OBSERVED)
        if not has_context_raised_7 and not has_context_lowered_7:
            competing.append(CompetingExplanation.MELODIC_MINOR_ASC)
            competing.append(CompetingExplanation.DORIEN)
        reasons.append("seventh_context_mixed_or_missing_explanations_kept")

    if in_ascending:
        reasons.append("raised_sixth_in_ascending_run_supports_melodic_convention")

    if analysis.leading_tone_resolution:
        reasons.append("leading_tone_resolution")

    if has_minor and has_context_raised_7 and not has_context_lowered_7 and not has_context_missing_7:
        state = DistinctivenessState.DISTINCTIVE_MELODIC_MINOR
    elif has_minor and has_context_lowered_7 and not has_context_raised_7 and not has_context_missing_7:
        state = DistinctivenessState.COMPATIBLE_DORIEN
    elif not has_minor:
        state = DistinctivenessState.COMPATIBLE_MAJOR
    else:
        state = DistinctivenessState.AMBIGUOUS

    return RaisedSixthEvidence(
        tonic=analysis.tonic,
        occurrences=raised_sixths,
        minor_evidence=minor_labels,
        seventh_inflections=seventh_infs,
        competing_explanations=tuple(competing),
        state=state,
        reasons=tuple(reasons),
        in_ascending_runs=in_ascending,
    )


@dataclass(frozen=True, slots=True)
class VariableDegreeReport:
    """Résumé de l'usage des degrés variables dans une ligne."""

    analysis: LineAnalysis
    raised_sixth: RaisedSixthEvidence

    @property
    def variable_event_count(self) -> int:
        return len(self.analysis.variable_events)

    @property
    def forms_whole_line(self) -> tuple[MinorForm, ...]:
        return self.analysis.whole_line_forms

    def summary(self) -> dict[str, object]:
        base = self.analysis.summary()
        base["raised_sixth_evidence"] = self.raised_sixth.summary()
        return base


def variable_degree_report(
    notes: tuple | list, tonic: Pitch | str
) -> VariableDegreeReport:
    """Rapport combiné : suivi de ligne + validation du VI haussé."""
    analysis = track_line(notes, tonic)
    evidence = validate_raised_sixth(analysis)
    return VariableDegreeReport(analysis=analysis, raised_sixth=evidence)


def _is_in_ascending_run(analysis: LineAnalysis, event: InflectionObservation) -> bool:
    if event.position is None:
        return False
    for segment in analysis.segments:
        if segment.start <= event.position <= segment.end:
            return segment.is_ascending_run
    return False


def _seventh_context_for_raised_sixths(
    analysis: LineAnalysis, raised_sixths: tuple[InflectionObservation, ...]
) -> tuple[str, ...]:
    """Contexte de septième dans le segment de chaque sixte haussée.

    Retourne un libellé par sixte haussée : ``raised_seventh_in_context``,
    ``lowered_seventh_in_context``, ``both_sevenths_in_context`` ou
    ``seventh_not_in_context``. Les septièmes des autres segments sont hors
    contexte et ne sont pas comptées.
    """
    labels: list[str] = []
    for sixth in raised_sixths:
        segment = _segment_for(analysis, sixth.position)
        if segment is None:
            labels.append("seventh_not_in_context")
            continue
        sevenths = [
            e.inflection
            for e in segment.variable_events
            if e.inflection.degree == 7
        ]
        has_raised = any(d.inflection is Inflection.RAISED for d in sevenths)
        has_lowered = any(d.inflection is Inflection.LOWERED for d in sevenths)
        if has_raised and has_lowered:
            labels.append("both_sevenths_in_context")
        elif has_raised:
            labels.append("raised_seventh_in_context")
        elif has_lowered:
            labels.append("lowered_seventh_in_context")
        else:
            labels.append("seventh_not_in_context")
    return tuple(labels)


def _segment_for(analysis: LineAnalysis, position: int | None):
    if position is None:
        return None
    for segment in analysis.segments:
        if segment.start <= position <= segment.end:
            return segment
    return None
