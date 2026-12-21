"""Versioned trait schema: derived, additive view over the v1 analysis report.

The historical ``report.json`` produced by :mod:`anamu_analysis.engine`
(``schema_version: 1``) is unchanged and remains readable as-is.  This module
defines a separate, product-facing contract on top of it:

* :class:`Trait` -- one localized musical trait derived from one existing
  observation of a v1 report;
* :class:`DoctoralAnalysisReport` -- the versioned container of traits;
* a deterministic JSON codec (:func:`dumps` / :func:`loads`,
  :func:`write_report` / :func:`read_report`) whose ``schema_version`` is
  :data:`SCHEMA_VERSION`, distinct from the integer ``1`` of the v1 report.

Derivation never invents musical data.  Every value copied into a trait comes
from the source observation/report, and every place where the source does not
determine a value is carried explicitly with one of four availability states
(:class:`Availability`):

``available``
    The value is present in the source (possibly an empty list/dict).
``unknown``
    The field is present in the source but its value is not determined there
    (e.g. ``span_ticks: null``, an unparseable span, a missing coordinate
    system), or the source value has an unexpected shape.
``not_provided``
    The field/input is absent from the source report or observation.
``not_applicable``
    The field does not apply to this trait (e.g. ticks-per-quarter for a
    decoded-audio-sample coordinate system).

Scopes are explicit: a scope records its coordinate system, its
ticks-per-quarter as a rational, and its start/end ticks as rationals, plus
the source path the span was read from.  The coordinate system is taken from
the observation when stated there; when converting a whole v1 report it may
also be identified as ``midi_ticks`` from the report-level MIDI features
(provenance recorded in ``coordinate_system_source``), because the remaining
v1 observations are computed from those MIDI features.  Standalone
observations without that context keep an ``unknown`` coordinate system
rather than guessing one.

Each trait carries the IDs of the source observations it derives from
(``evidence_observation_ids``; positional IDs are assigned only when the
source observation has no usable ``id``, and that assignment is recorded),
its candidate interpretations as ``alternatives`` without selecting one,
its ``limits`` (the source ``not_established`` list), its ``concept_ids``,
and input fingerprints (canonical-JSON SHA-256 of the source report and of
the individual input modalities present in the source).
"""
from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from fractions import Fraction
import hashlib
import json
from pathlib import Path
from typing import Any

SCHEMA_VERSION = "anamu.doctoral-analysis/1"
TRAIT_DERIVATION = "v1_observations_to_traits/1"

__all__ = [
    "SCHEMA_VERSION",
    "TRAIT_DERIVATION",
    "Availability",
    "Rational",
    "Scope",
    "Trait",
    "DoctoralAnalysisReport",
    "canonical_fingerprint",
    "trait_from_observation",
    "report_from_v1",
    "to_json_value",
    "from_json_value",
    "dumps",
    "loads",
    "write_report",
    "read_report",
]


class Availability(str, Enum):
    AVAILABLE = "available"
    UNKNOWN = "unknown"
    NOT_PROVIDED = "not_provided"
    NOT_APPLICABLE = "not_applicable"


def _jsonable(value: Any) -> Any:
    if value is None or isinstance(value, (str, int, bool)):
        return value
    if isinstance(value, float):
        return value
    if isinstance(value, Fraction):
        return {"$fraction": [value.numerator, value.denominator]}
    if isinstance(value, dict):
        return {str(k): _jsonable(v) for k, v in value.items()}
    if isinstance(value, (list, tuple)):
        return [_jsonable(v) for v in value]
    if isinstance(value, (set, frozenset)):
        return [_jsonable(v) for v in sorted(value, key=repr)]
    return str(value)


def canonical_fingerprint(value: Any) -> str:
    canonical = json.dumps(_jsonable(value), ensure_ascii=False, sort_keys=True,
                           separators=(",", ":"))
    return "sha256:" + hashlib.sha256(canonical.encode("utf-8")).hexdigest()


@dataclass(frozen=True)
class Rational:
    numerator: int
    denominator: int = 1

    def __post_init__(self):
        if isinstance(self.numerator, bool) or isinstance(self.denominator, bool):
            raise ValueError("Rational components must be integers")
        if not isinstance(self.numerator, int) or not isinstance(self.denominator, int):
            raise ValueError("Rational components must be integers")
        reduced = Fraction(self.numerator, self.denominator)
        object.__setattr__(self, "numerator", reduced.numerator)
        object.__setattr__(self, "denominator", reduced.denominator)

    @classmethod
    def from_value(cls, value: Any) -> Rational | None:
        if isinstance(value, bool) or value is None:
            return None
        if isinstance(value, int):
            return cls(value, 1)
        if isinstance(value, Fraction):
            return cls(value.numerator, value.denominator)
        if isinstance(value, float):
            return cls(int(value), 1) if value.is_integer() else None
        if isinstance(value, str):
            try:
                frac = Fraction(value.strip())
            except (ValueError, ZeroDivisionError):
                return None
            return cls(frac.numerator, frac.denominator)
        if isinstance(value, dict) and set(value) == {"numerator", "denominator"}:
            try:
                return cls(value["numerator"], value["denominator"])
            except (TypeError, ValueError, ZeroDivisionError):
                return None
        if isinstance(value, (list, tuple)) and len(value) == 2:
            return cls.from_value(value[0]) and _pair(value)
        return None

    def to_json(self) -> dict:
        return {"numerator": self.numerator, "denominator": self.denominator}


def _pair(value) -> Rational | None:
    num, den = value
    if isinstance(num, bool) or isinstance(den, bool):
        return None
    if isinstance(num, int) and isinstance(den, int) and den != 0:
        return Rational(num, den)
    n = Rational.from_value(num)
    d = Rational.from_value(den)
    if n is None or d is None or n.denominator != 1 or d.denominator != 1 or d.numerator == 0:
        return None
    return Rational(n.numerator, d.numerator)


@dataclass(frozen=True)
class Scope:
    scope_kind: str = "unknown"
    availability: Availability = Availability.UNKNOWN
    coordinate_system: str | None = None
    coordinate_system_state: Availability = Availability.UNKNOWN
    coordinate_system_source: str | None = None
    ticks_per_quarter: Rational | None = None
    ticks_per_quarter_state: Availability = Availability.UNKNOWN
    start: Rational | None = None
    start_state: Availability = Availability.UNKNOWN
    end: Rational | None = None
    end_state: Availability = Availability.UNKNOWN
    raw_span: Any = None
    source_path: str | None = None

    def __post_init__(self):
        if self.scope_kind not in ("point", "span", "whole_piece", "unknown"):
            raise ValueError(f"Unknown scope kind: {self.scope_kind!r}")
        for name in ("coordinate_system", "ticks_per_quarter", "start", "end"):
            state = Availability(getattr(self, name + "_state"))
            value = getattr(self, name)
            if state is Availability.AVAILABLE and value is None:
                raise ValueError(f"{name} requires a value when state is available")
            if state is not Availability.AVAILABLE and value is not None:
                raise ValueError(f"{name} must be None when state is {state.value}")
        if self.start is not None and self.end is not None:
            if (self.start.numerator * self.end.denominator
                    > self.end.numerator * self.start.denominator):
                raise ValueError("Scope end precedes its start")


@dataclass(frozen=True)
class Trait:
    trait_id: str
    kind: str | None = None
    kind_state: Availability = Availability.UNKNOWN
    detector: str | None = None
    detector_state: Availability = Availability.NOT_PROVIDED
    detector_version: Any = None
    detector_version_state: Availability = Availability.NOT_PROVIDED
    claim_level: str | None = None
    claim_level_state: Availability = Availability.NOT_PROVIDED
    scope: Scope = field(default_factory=Scope)
    evidence_observation_ids: tuple = ()
    concept_ids: tuple = ()
    concept_ids_state: Availability = Availability.NOT_PROVIDED
    alternatives: tuple = ()
    alternatives_state: Availability = Availability.NOT_PROVIDED
    limits: tuple = ()
    limits_state: Availability = Availability.NOT_PROVIDED
    observed: Any = None
    observed_state: Availability = Availability.NOT_PROVIDED
    input_fingerprint: str | None = None
    input_fingerprints: dict = field(default_factory=dict)
    source_observation_id: str | None = None
    source_observation_index: int | None = None
    source_observation_id_state: Availability = Availability.NOT_PROVIDED
    unmapped_source_fields: dict = field(default_factory=dict)

    def __post_init__(self):
        if not self.trait_id:
            raise ValueError("Trait requires a trait_id")
        for name in ("kind", "detector", "detector_version", "claim_level",
                     "source_observation_id"):
            state = Availability(getattr(self, name + "_state"))
            value = getattr(self, name)
            if state is Availability.AVAILABLE and value is None:
                raise ValueError(f"{name} requires a value when state is available")
            if state is not Availability.AVAILABLE and value is not None:
                raise ValueError(f"{name} must be None when state is {state.value}")
        if self.kind_state is Availability.AVAILABLE and not self.kind:
            raise ValueError("kind requires a non-empty value when state is available")


@dataclass(frozen=True)
class DoctoralAnalysisReport:
    schema_version: str = SCHEMA_VERSION
    traits: tuple = ()
    observation_index: tuple = ()
    observations_state: Availability = Availability.NOT_PROVIDED
    source_schema_version: Any = None
    source_schema_version_state: Availability = Availability.NOT_PROVIDED
    engine_version: str | None = None
    engine_version_state: Availability = Availability.NOT_PROVIDED
    knowledge_source_fingerprint: str | None = None
    knowledge_source_fingerprint_state: Availability = Availability.NOT_PROVIDED
    input_fingerprint: str | None = None
    input_fingerprints: dict = field(default_factory=dict)
    input_modalities: Any = None
    input_modalities_state: Availability = Availability.NOT_PROVIDED
    limits: tuple = ()
    limits_state: Availability = Availability.NOT_PROVIDED
    complete_piece_analysis: bool | None = None
    complete_piece_analysis_state: Availability = Availability.NOT_PROVIDED
    provenance: dict = field(default_factory=dict)

    def __post_init__(self):
        if self.schema_version != SCHEMA_VERSION:
            raise ValueError(f"Unsupported trait schema_version: {self.schema_version!r}")
        for name in ("source_schema_version", "engine_version",
                     "knowledge_source_fingerprint", "complete_piece_analysis"):
            state = Availability(getattr(self, name + "_state"))
            value = getattr(self, name)
            if state is Availability.AVAILABLE and value is None:
                raise ValueError(f"{name} requires a value when state is available")
            if state is not Availability.AVAILABLE and value is not None:
                raise ValueError(f"{name} must be None when state is {state.value}")

    @property
    def summary(self) -> dict:
        by_kind = {}
        for trait in self.traits:
            key = trait.kind if trait.kind_state is Availability.AVAILABLE else "unknown"
            by_kind[key] = by_kind.get(key, 0) + 1
        by_scope = {}
        for trait in self.traits:
            by_scope[trait.scope.scope_kind] = by_scope.get(trait.scope.scope_kind, 0) + 1
        return {
            "traits": len(self.traits),
            "observations": len(self.observation_index),
            "traits_by_kind": dict(sorted(by_kind.items())),
            "traits_by_scope_kind": dict(sorted(by_scope.items())),
            "complete_piece_analysis": (
                self.complete_piece_analysis
                if self.complete_piece_analysis_state is Availability.AVAILABLE else None),
        }


_CONSUMED_KEYS = {
    "id", "kind", "detector", "detector_version", "claim_level", "concept_ids",
    "span_ticks", "observed", "candidate_interpretations", "not_established",
    "coordinate_system",
}

_SPAN_PATHS = (
    ("span_ticks",),
    ("observed", "span_ticks"),
    ("observed", "figure_span_ticks"),
    ("observed", "edge_span_ticks"),
    ("observed", "chord_span_ticks"),
    ("observed", "dissonance_span_ticks"),
    ("observed", "rhythmic_relation", "span_ticks"),
    ("observed", "rhythmic_role", "span_ticks"),
    ("observed", "projection", "span_ticks"),
    ("observed", "trajectory", "span_ticks"),
    ("observed", "profile", "span_ticks"),
)

_POINT_PATHS = (
    ("observed", "arrival_tick"),
    ("observed", "boundary_tick"),
    ("observed", "transition_tick"),
    ("observed", "articulation", "tick"),
    ("observed", "tick"),
)

_TICK_SYSTEMS = {"midi_ticks", "score_ticks"}


@dataclass(frozen=True)
class _Context:
    source_fingerprint: str | None = None
    input_fingerprints: dict = field(default_factory=dict)
    midi_ticks_per_quarter: Rational | None = None
    midi_end_tick: Rational | None = None
    score_ticks_per_quarter: Rational | None = None
    score_end_tick: Rational | None = None
    has_midi_features: bool = False


def _get_path(value, path):
    current = value
    for key in path:
        if not isinstance(current, dict) or key not in current:
            return False, None
        current = current[key]
    return True, current


def _str_or_none(value):
    return value if isinstance(value, str) and value else None


def _list_field(obs, key):
    if key not in obs:
        return (), Availability.NOT_PROVIDED
    value = obs[key]
    if isinstance(value, (list, tuple)):
        return tuple(_jsonable(v) for v in value), Availability.AVAILABLE
    return (), Availability.UNKNOWN


def _derive_scope(obs, context: _Context) -> Scope:
    raw = None
    source_path = None
    start = end = None
    scope_availability = Availability.UNKNOWN
    for path in _SPAN_PATHS:
        present, value = _get_path(obs, path)
        if present and value is not None:
            raw, source_path = _jsonable(value), ".".join(path)
            break
    if raw is None:
        for path in _POINT_PATHS:
            present, value = _get_path(obs, path)
            if present and value is not None:
                point = Rational.from_value(value)
                if point is not None:
                    raw, source_path = [point.numerator, point.numerator], ".".join(path)
                    start = end = point
                break
    if raw is not None and start is None:
        if isinstance(raw, (list, tuple)) and len(raw) == 2:
            start, end = Rational.from_value(raw[0]), Rational.from_value(raw[1])
        elif isinstance(raw, (int, str)) and not isinstance(raw, bool):
            start = end = Rational.from_value(raw)
    if start is not None and end is not None and end.numerator * start.denominator < start.numerator * end.denominator:
        start, end = None, None

    system = _str_or_none(obs.get("coordinate_system"))
    system_source = "observation.coordinate_system" if system else None
    if system is None and isinstance(obs.get("observed"), dict):
        system = _str_or_none(obs["observed"].get("coordinate_system"))
        system_source = "observation.observed.coordinate_system" if system else None
    if system is None and context.has_midi_features:
        system, system_source = "midi_ticks", "source_report.features"
    system_state = Availability.AVAILABLE if system else Availability.UNKNOWN

    observed = obs.get("observed") if isinstance(obs, dict) else None
    explicit_tpq = Rational.from_value(observed.get("ticks_per_quarter")) if isinstance(observed, dict) else None
    if explicit_tpq is not None:
        tpq, tpq_state = explicit_tpq, Availability.AVAILABLE
    elif system == "midi_ticks":
        tpq = context.midi_ticks_per_quarter
        tpq_state = Availability.AVAILABLE if tpq else Availability.UNKNOWN
    elif system == "score_ticks":
        tpq = context.score_ticks_per_quarter
        tpq_state = Availability.AVAILABLE if tpq else Availability.UNKNOWN
    elif system is not None and system not in _TICK_SYSTEMS:
        tpq, tpq_state = None, Availability.NOT_APPLICABLE
    else:
        tpq, tpq_state = None, Availability.UNKNOWN

    if start is not None and end is not None:
        scope_availability = Availability.AVAILABLE
        whole_end = (context.midi_end_tick if system == "midi_ticks"
                     else context.score_end_tick if system == "score_ticks" else None)
        zero = Rational(0)
        if start == zero and whole_end is not None and end == whole_end and end != zero:
            scope_kind = "whole_piece"
        elif start == end:
            scope_kind = "point"
        else:
            scope_kind = "span"
        start_state = end_state = Availability.AVAILABLE
    elif "span_ticks" in obs:
        scope_kind, start_state, end_state = "unknown", Availability.UNKNOWN, Availability.UNKNOWN
    else:
        scope_kind, start_state, end_state = "unknown", Availability.UNKNOWN, Availability.NOT_PROVIDED
    return Scope(
        scope_kind=scope_kind, availability=scope_availability,
        coordinate_system=system, coordinate_system_state=system_state,
        coordinate_system_source=system_source,
        ticks_per_quarter=tpq, ticks_per_quarter_state=tpq_state,
        start=start, start_state=start_state, end=end, end_state=end_state,
        raw_span=raw, source_path=source_path,
    )


def trait_from_observation(observation, index=0, context: _Context | None = None) -> Trait:
    context = context or _Context()
    obs = observation if isinstance(observation, dict) else {}
    fingerprint = context.source_fingerprint or canonical_fingerprint(observation)
    fingerprints = dict(context.input_fingerprints) or {"observation": fingerprint}

    raw_id = obs.get("id")
    if isinstance(raw_id, str) and raw_id:
        observation_id, id_state = raw_id, Availability.AVAILABLE
    else:
        observation_id = f"observation:{index:06d}"
        id_state = Availability.AVAILABLE

    kind = _str_or_none(obs.get("kind"))
    kind_state = (Availability.AVAILABLE if kind else
                  Availability.UNKNOWN if "kind" in obs else Availability.NOT_PROVIDED)
    detector = _str_or_none(obs.get("detector"))
    detector_state = (Availability.AVAILABLE if detector else
                      Availability.UNKNOWN if "detector" in obs else Availability.NOT_PROVIDED)
    if "detector_version" in obs and obs["detector_version"] is not None:
        detector_version, dv_state = _jsonable(obs["detector_version"]), Availability.AVAILABLE
    elif "detector_version" in obs:
        detector_version, dv_state = None, Availability.UNKNOWN
    else:
        detector_version, dv_state = None, Availability.NOT_PROVIDED
    claim = _str_or_none(obs.get("claim_level"))
    claim_state = (Availability.AVAILABLE if claim else
                   Availability.UNKNOWN if "claim_level" in obs else Availability.NOT_PROVIDED)

    if "concept_ids" in obs and isinstance(obs["concept_ids"], (list, tuple)):
        concepts = tuple(str(c) for c in obs["concept_ids"])
        concepts_state = Availability.AVAILABLE
    elif "concept_ids" in obs:
        concepts, concepts_state = (), Availability.UNKNOWN
    else:
        concepts, concepts_state = (), Availability.NOT_PROVIDED

    alternatives, alt_state = _list_field(obs, "candidate_interpretations")
    limits, limits_state = _list_field(obs, "not_established")
    if "observed" in obs:
        observed_value, observed_state = _jsonable(obs["observed"]), Availability.AVAILABLE
    else:
        observed_value, observed_state = None, Availability.NOT_PROVIDED

    kind_label = kind or "unknown-kind"
    trait_id = f"trait:{fingerprint.split(':', 1)[-1][:16]}:{index:06d}:{kind_label}"
    unmapped = {k: _jsonable(v) for k, v in obs.items() if k not in _CONSUMED_KEYS}
    if not isinstance(observation, dict):
        unmapped["__raw_observation__"] = _jsonable(observation)
        kind, kind_state = None, Availability.UNKNOWN
        observed_value, observed_state = None, Availability.UNKNOWN

    return Trait(
        trait_id=trait_id, kind=kind, kind_state=kind_state,
        detector=detector, detector_state=detector_state,
        detector_version=detector_version, detector_version_state=dv_state,
        claim_level=claim, claim_level_state=claim_state,
        scope=_derive_scope(obs, context),
        evidence_observation_ids=(observation_id,),
        concept_ids=concepts, concept_ids_state=concepts_state,
        alternatives=alternatives, alternatives_state=alt_state,
        limits=limits, limits_state=limits_state,
        observed=observed_value, observed_state=observed_state,
        input_fingerprint=fingerprint, input_fingerprints=fingerprints,
        source_observation_id=observation_id, source_observation_index=index,
        source_observation_id_state=id_state,
        unmapped_source_fields=unmapped,
    )


def _report_context(report) -> _Context:
    features = report.get("features") if isinstance(report, dict) else None
    score = None
    if isinstance(report, dict) and isinstance(report.get("score_notation"), dict):
        candidate = report["score_notation"].get("score")
        score = candidate if isinstance(candidate, dict) else None
    fingerprints = {}
    source_fp = canonical_fingerprint(report)
    fingerprints["source_report"] = source_fp
    if isinstance(features, dict) and features.get("sha256"):
        fingerprints["midi"] = features["sha256"]
    modalities = report.get("input_modalities") if isinstance(report, dict) else None
    if isinstance(modalities, dict):
        for name, entry in modalities.items():
            if isinstance(entry, dict) and entry.get("sha256"):
                fingerprints.setdefault(str(name), entry["sha256"])
    if isinstance(report, dict) and report.get("knowledge_source_fingerprint"):
        fingerprints["knowledge_source"] = report["knowledge_source_fingerprint"]
    return _Context(
        source_fingerprint=source_fp,
        input_fingerprints=fingerprints,
        midi_ticks_per_quarter=Rational.from_value(features.get("ticks_per_quarter")) if isinstance(features, dict) else None,
        midi_end_tick=Rational.from_value(features.get("end_tick")) if isinstance(features, dict) else None,
        score_ticks_per_quarter=Rational.from_value(score.get("ticks_per_quarter")) if score else None,
        score_end_tick=Rational.from_value(score.get("end_tick")) if score else None,
        has_midi_features=isinstance(features, dict),
    )


def report_from_v1(report) -> DoctoralAnalysisReport:
    if not isinstance(report, dict):
        raise ValueError("report_from_v1 expects a v1 report mapping")
    if report.get("schema_version") == SCHEMA_VERSION:
        raise ValueError("Already a doctoral trait report; use loads()")
    context = _report_context(report)
    provenance = {
        "derivation": TRAIT_DERIVATION,
        "source_report_fingerprint": context.source_fingerprint,
        "coordinate_system": (
            "explicit in the observation when stated; otherwise identified "
            "from the source report MIDI features for MIDI-derived observations"),
        "v1_report_unchanged": True,
    }

    if "schema_version" in report and report["schema_version"] is not None:
        source_version, source_version_state = _jsonable(report["schema_version"]), Availability.AVAILABLE
    elif "schema_version" in report:
        source_version, source_version_state = None, Availability.UNKNOWN
    else:
        source_version, source_version_state = None, Availability.NOT_PROVIDED
    engine_version = _str_or_none(report.get("engine_version"))
    engine_state = (Availability.AVAILABLE if engine_version else
                    Availability.UNKNOWN if "engine_version" in report else Availability.NOT_PROVIDED)
    knowledge_fp = _str_or_none(report.get("knowledge_source_fingerprint"))
    knowledge_state = (Availability.AVAILABLE if knowledge_fp else
                       Availability.UNKNOWN if "knowledge_source_fingerprint" in report
                       else Availability.NOT_PROVIDED)

    if "observations" not in report:
        traits, index_rows, obs_state = (), (), Availability.NOT_PROVIDED
    elif not isinstance(report["observations"], list):
        traits, index_rows, obs_state = (), (), Availability.UNKNOWN
    else:
        traits, index_rows = [], []
        for i, observation in enumerate(report["observations"]):
            trait = trait_from_observation(observation, i, context)
            traits.append(trait)
            obs = observation if isinstance(observation, dict) else {}
            raw_id = obs.get("id")
            index_rows.append({
                "observation_id": trait.source_observation_id,
                "index": i,
                "observation_id_provenance": (
                    "source" if isinstance(raw_id, str) and raw_id
                    else "assigned_positional_by_traits_codec"),
                "kind": trait.kind,
                "detector": trait.detector,
                "concept_ids": list(trait.concept_ids),
            })
        traits, index_rows, obs_state = tuple(traits), tuple(index_rows), Availability.AVAILABLE

    if "input_modalities" in report and report["input_modalities"] is not None:
        modalities, modalities_state = _jsonable(report["input_modalities"]), Availability.AVAILABLE
    elif "input_modalities" in report:
        modalities, modalities_state = None, Availability.UNKNOWN
    else:
        modalities, modalities_state = None, Availability.NOT_PROVIDED

    if "limits" in report and isinstance(report["limits"], (list, tuple)):
        report_limits = tuple(_jsonable(v) for v in report["limits"])
        limits_state = Availability.AVAILABLE
    elif "limits" in report:
        report_limits, limits_state = (), Availability.UNKNOWN
    else:
        report_limits, limits_state = (), Availability.NOT_PROVIDED

    summary = report.get("summary") if isinstance(report.get("summary"), dict) else {}
    if isinstance(summary.get("complete_piece_analysis"), bool):
        complete, complete_state = summary["complete_piece_analysis"], Availability.AVAILABLE
    elif "complete_piece_analysis" in summary:
        complete, complete_state = None, Availability.UNKNOWN
    else:
        complete, complete_state = None, Availability.NOT_PROVIDED

    return DoctoralAnalysisReport(
        traits=traits, observation_index=index_rows, observations_state=obs_state,
        source_schema_version=source_version, source_schema_version_state=source_version_state,
        engine_version=engine_version, engine_version_state=engine_state,
        knowledge_source_fingerprint=knowledge_fp, knowledge_source_fingerprint_state=knowledge_state,
        input_fingerprint=context.source_fingerprint,
        input_fingerprints=context.input_fingerprints,
        input_modalities=modalities, input_modalities_state=modalities_state,
        limits=report_limits, limits_state=limits_state,
        complete_piece_analysis=complete, complete_piece_analysis_state=complete_state,
        provenance=provenance,
    )


def _state_json(prefix, mapping, name, state):
    mapping[name] = getattr(prefix, name)
    mapping[name + "_state"] = Availability(getattr(prefix, name + "_state")).value


def _scope_json(scope: Scope) -> dict:
    return {
        "scope_kind": scope.scope_kind,
        "availability": Availability(scope.availability).value,
        "coordinate_system": scope.coordinate_system,
        "coordinate_system_state": Availability(scope.coordinate_system_state).value,
        "coordinate_system_source": scope.coordinate_system_source,
        "ticks_per_quarter": scope.ticks_per_quarter.to_json() if scope.ticks_per_quarter else None,
        "ticks_per_quarter_state": Availability(scope.ticks_per_quarter_state).value,
        "start": scope.start.to_json() if scope.start else None,
        "start_state": Availability(scope.start_state).value,
        "end": scope.end.to_json() if scope.end else None,
        "end_state": Availability(scope.end_state).value,
        "raw_span": _jsonable(scope.raw_span),
        "source_path": scope.source_path,
    }


def _trait_json(trait: Trait) -> dict:
    out = {"trait_id": trait.trait_id}
    for name in ("kind", "detector", "detector_version", "claim_level",
                 "source_observation_id"):
        _state_json(trait, out, name, None)
    out["source_observation_index"] = trait.source_observation_index
    out["scope"] = _scope_json(trait.scope)
    out["evidence_observation_ids"] = list(trait.evidence_observation_ids)
    _state_json(trait, out, "concept_ids", None)
    out["concept_ids"] = list(trait.concept_ids)
    _state_json(trait, out, "alternatives", None)
    out["alternatives"] = _jsonable(list(trait.alternatives))
    _state_json(trait, out, "limits", None)
    out["limits"] = _jsonable(list(trait.limits))
    _state_json(trait, out, "observed", None)
    out["observed"] = _jsonable(trait.observed)
    out["input_fingerprint"] = trait.input_fingerprint
    out["input_fingerprints"] = _jsonable(trait.input_fingerprints)
    out["unmapped_source_fields"] = _jsonable(trait.unmapped_source_fields)
    return out


def to_json_value(report: DoctoralAnalysisReport) -> dict:
    if not isinstance(report, DoctoralAnalysisReport):
        raise TypeError("to_json_value expects a DoctoralAnalysisReport")
    out = {
        "schema_version": report.schema_version,
        "report_kind": "doctoral_analysis_traits",
        "trait_derivation": TRAIT_DERIVATION,
        "input_fingerprint": report.input_fingerprint,
        "input_fingerprints": _jsonable(report.input_fingerprints),
        "provenance": _jsonable(report.provenance),
        "observation_index": _jsonable(list(report.observation_index)),
        "observations_state": Availability(report.observations_state).value,
        "traits": [_trait_json(t) for t in report.traits],
        "summary": report.summary,
    }
    for name in ("source_schema_version", "engine_version",
                 "knowledge_source_fingerprint", "input_modalities",
                 "complete_piece_analysis"):
        _state_json(report, out, name, None)
        out[name] = _jsonable(getattr(report, name))
    _state_json(report, out, "limits", None)
    out["limits"] = _jsonable(list(report.limits))
    return out


def _scope_from_json(data) -> Scope:
    if not isinstance(data, dict):
        raise ValueError("Scope must be an object")
    def rat(name):
        value = data.get(name)
        return Rational.from_value(value) if value is not None else None
    return Scope(
        scope_kind=data.get("scope_kind", "unknown"),
        availability=Availability(data.get("availability", "unknown")),
        coordinate_system=data.get("coordinate_system"),
        coordinate_system_state=Availability(data.get("coordinate_system_state", "unknown")),
        coordinate_system_source=data.get("coordinate_system_source"),
        ticks_per_quarter=rat("ticks_per_quarter"),
        ticks_per_quarter_state=Availability(data.get("ticks_per_quarter_state", "unknown")),
        start=rat("start"), start_state=Availability(data.get("start_state", "unknown")),
        end=rat("end"), end_state=Availability(data.get("end_state", "unknown")),
        raw_span=data.get("raw_span"), source_path=data.get("source_path"),
    )


def _trait_from_json(data) -> Trait:
    if not isinstance(data, dict):
        raise ValueError("Trait must be an object")
    def state(name, default="not_provided"):
        return Availability(data.get(name + "_state", default))
    return Trait(
        trait_id=data["trait_id"], kind=data.get("kind"), kind_state=state("kind", "unknown"),
        detector=data.get("detector"), detector_state=state("detector"),
        detector_version=data.get("detector_version"), detector_version_state=state("detector_version"),
        claim_level=data.get("claim_level"), claim_level_state=state("claim_level"),
        scope=_scope_from_json(data.get("scope") or {}),
        evidence_observation_ids=tuple(data.get("evidence_observation_ids") or ()),
        concept_ids=tuple(data.get("concept_ids") or ()), concept_ids_state=state("concept_ids"),
        alternatives=tuple(data.get("alternatives") or ()), alternatives_state=state("alternatives"),
        limits=tuple(data.get("limits") or ()), limits_state=state("limits"),
        observed=data.get("observed"), observed_state=state("observed"),
        input_fingerprint=data.get("input_fingerprint"),
        input_fingerprints=dict(data.get("input_fingerprints") or {}),
        source_observation_id=data.get("source_observation_id"),
        source_observation_index=data.get("source_observation_index"),
        source_observation_id_state=state("source_observation_id"),
        unmapped_source_fields=dict(data.get("unmapped_source_fields") or {}),
    )


def from_json_value(data) -> DoctoralAnalysisReport:
    if not isinstance(data, dict):
        raise ValueError("Doctoral analysis report must be a JSON object")
    if data.get("schema_version") != SCHEMA_VERSION:
        raise ValueError(
            f"Unsupported schema_version {data.get('schema_version')!r}; "
            f"expected {SCHEMA_VERSION!r} (v1 reports use schema_version 1)")
    def state(name):
        return Availability(data.get(name + "_state", "not_provided"))
    return DoctoralAnalysisReport(
        schema_version=data["schema_version"],
        traits=tuple(_trait_from_json(t) for t in data.get("traits") or ()),
        observation_index=tuple(data.get("observation_index") or ()),
        observations_state=Availability(data.get("observations_state", "not_provided")),
        source_schema_version=data.get("source_schema_version"),
        source_schema_version_state=state("source_schema_version"),
        engine_version=data.get("engine_version"), engine_version_state=state("engine_version"),
        knowledge_source_fingerprint=data.get("knowledge_source_fingerprint"),
        knowledge_source_fingerprint_state=state("knowledge_source_fingerprint"),
        input_fingerprint=data.get("input_fingerprint"),
        input_fingerprints=dict(data.get("input_fingerprints") or {}),
        input_modalities=data.get("input_modalities"),
        input_modalities_state=state("input_modalities"),
        limits=tuple(data.get("limits") or ()), limits_state=state("limits"),
        complete_piece_analysis=data.get("complete_piece_analysis"),
        complete_piece_analysis_state=state("complete_piece_analysis"),
        provenance=dict(data.get("provenance") or {}),
    )


def dumps(report: DoctoralAnalysisReport) -> str:
    return json.dumps(to_json_value(report), ensure_ascii=False, indent=2, sort_keys=True) + "\n"


def loads(text: str) -> DoctoralAnalysisReport:
    return from_json_value(json.loads(text))


def write_report(path, report: DoctoralAnalysisReport) -> Path:
    target = Path(path)
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(dumps(report), encoding="utf-8")
    return target


def read_report(path) -> DoctoralAnalysisReport:
    return loads(Path(path).read_text(encoding="utf-8"))
