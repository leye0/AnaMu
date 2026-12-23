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

Assemblage (additive, same schema version)
------------------------------------------
On top of the one-observation-to-one-trait derivation above, converting a
whole v1 report also assembles the observations in ``provenance`` (the
historical JSON keys stay intact; older readers ignore the extra keys):

* ``operators_invoked`` -- one row per detector actually invoiced for the
  piece (``detector_execution``), with its status and, when it ran, the
  ``detector``/``detector_version`` carried by its observations;
* ``evidence_groups`` -- deduplication by proof identity: observations
  whose ``observed`` payload is byte-identical are a single fact emitted
  by several routes and are listed once per route, never twice.  Traits
  sharing source note IDs (``note_ids``/``active_note_ids``/``ids``/
  ``target_note_ids``/``inside_note_ids``/``attack_note_ids`` in their
  ``observed``) or a shared ``harmonic_overview`` arrival reading are
  declared ``non_independent`` (mirroring ``harmonic_overview``'s own
  ``_independence`` and its "same source events ... are not independent
  proof" limit) -- co-location never establishes independence;
* ``scales_attested`` -- the DOM scales (note, phrase, section, work)
  each backed by a concrete emitted mechanism on this piece: note
  traits exist only where an observation targets a single note,
  phrase traits only where a phrase-hierarchy observation emits
  partition units (concurrent alternatives preserved, none selected),
  section traits only where a section observation was emitted, work
  traits only for whole-piece observations / overview scopes.  A scale
  with no such mechanism is reported ``not_attested`` with its reason,
  never invented;
* ``assembled_traits`` -- overview arrival readings (one fact per tick
  and target, however many bases) and phrase-partition units are
  surfaced as references to the source observations already present;
  they add no new musical claim and re-state no observation.

No musical theory is reimplemented here: every trait, group and scale
row cites the existing operator that produced it (detector name and
version from the observation), or the ``harmonic_overview`` synthesis
already computed by ``engine.analyse`` from those same observations.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from fractions import Fraction
import hashlib
import json
from pathlib import Path
from typing import Any

try:
    import orjson as _orjson
except ImportError:
    _orjson = None

SCHEMA_VERSION = "anamu.doctoral-analysis/1"
TRAITS_SCHEMA_VERSION = "anamu.doctoral-analysis/2"
TRAIT_DERIVATION = "v1_observations_to_traits/1"
ASSEMBLY_VERSION = "assemblage_traits/1"
OVERVIEW_OPERATOR = "harmonic_overview (anamu_analysis.harmonic_overview.harmonic_overview)"

__all__ = [
    "SCHEMA_VERSION",
    "TRAITS_SCHEMA_VERSION",
    "TRAIT_DERIVATION",
    "ASSEMBLY_VERSION",
    "Availability",
    "Rational",
    "Scope",
    "Trait",
    "DoctoralAnalysisReport",
    "canonical_fingerprint",
    "trait_from_observation",
    "report_from_v1",
    "render_markdown",
    "doctoral_markdown",
    "to_json_value",
    "from_json_value",
    "dumps",
    "loads",
    "write_report",
    "read_report",
    "expand_report",
    "ExpansionError",
    "trait_facets",
    "report_trait_facets",
]


class Availability(str, Enum):
    AVAILABLE = "available"
    UNKNOWN = "unknown"
    NOT_PROVIDED = "not_provided"
    NOT_APPLICABLE = "not_applicable"


class ExpansionError(ValueError):
    """Named error for an unresolvable or divergent traits-codec expansion."""


def _jsonable(value: Any) -> Any:
    # Fast path (même sortie canonique, revérifiée sur David/Hippolyte) :
    # un conteneur dict/list composé uniquement de types JSON natifs
    # (str/int/float/bool/None, clés str) est déjà directement
    # sérialisable — on le retourne TEL QUEL (aucune copie) quand il est
    # intégralement natif. Dès qu'une valeur non native (Fraction, set,
    # clé non-str…) apparaît, on retombe sur la conversion complète
    # historique ``_jsonable_slow``. ``json.dumps`` ne mute jamais sa
    # cible, et les consommateurs traitent le résultat comme une valeur
    # fraîche en lecture — l'identité de sortie canonique est prouvée par
    # les empreintes (mêmes sha256 qu'avec la copie structurante).
    if _is_native_json(value):
        return value
    return _jsonable_slow(value)


def _is_native_json(value: Any) -> bool:
    # Parcours itératif borné par la taille réelle du graphe ; retourne
    # False au premier élément non natif. Les scalaires natifs passent
    # en O(1) ; un conteneur sans élément non natif passe en O(n) sans
    # construire de copie.
    stack = [value]
    while stack:
        v = stack.pop()
        tv = type(v)
        if tv is str or tv is int or tv is float or tv is bool or v is None:
            continue
        if tv is dict:
            for k, item in v.items():
                if type(k) is not str:
                    return False
                stack.append(item)
            continue
        if tv is list:
            stack.extend(v)
            continue
        return False
    return True


def _jsonable_slow(value: Any) -> Any:
    if value is None or isinstance(value, (str, int, bool)):
        return value
    if isinstance(value, float):
        return value
    if isinstance(value, Fraction):
        return {"$fraction": [value.numerator, value.denominator]}
    if isinstance(value, dict):
        return {str(k): _jsonable_slow(v) for k, v in value.items()}
    if isinstance(value, (list, tuple)):
        return [_jsonable_slow(v) for v in value]
    if isinstance(value, (set, frozenset)):
        return [_jsonable_slow(v) for v in sorted(value, key=repr)]
    return str(value)


def _integer_canonical_bytes(value):
    """Native encoding only where bytes match the historical JSON contract.

    Floats keep stdlib formatting (including exponents and nonfinite values).
    Non-string keys keep the historical stringification/collision policy.
    The bounded chunk caller avoids building a whole-piece byte buffer.
    """
    if _orjson is None:
        return None
    stack=[value]
    while stack:
        item=stack.pop();kind=type(item)
        if kind in (str,int,bool) or item is None or kind is Fraction:
            continue
        if kind is dict:
            if any(type(key) is not str for key in item):return None
            stack.extend(item.values())
        elif kind in (list,tuple,set,frozenset):
            stack.extend(item)
        else:
            return None
    def default(item):
        if isinstance(item,Fraction):
            return {'$fraction':[item.numerator,item.denominator]}
        if isinstance(item,(set,frozenset)):
            return sorted(item,key=repr)
        raise TypeError(type(item).__name__)
    try:
        return _orjson.dumps(value,default=default,option=_orjson.OPT_SORT_KEYS)
    except (TypeError,OverflowError):
        # Includes integers outside orjson's range and unsupported nesting.
        return None


def _canonical_chunks(value, depth=0):
    # Split the outer report and its observation list before normalizing.
    # The former path cloned and serialized the complete evidence graph at
    # once, even for a light report. Two levels preserve the exact canonical
    # bytes while bounding temporary allocations to individual subdocuments.
    if depth < 2 and isinstance(value, dict):
        normalized = {str(key): item for key, item in value.items()}
        yield "{"
        for index, key in enumerate(sorted(normalized)):
            if index:
                yield ","
            yield json.dumps(key, ensure_ascii=False) + ":"
            yield from _canonical_chunks(normalized[key], depth + 1)
        yield "}"
    elif depth < 2 and isinstance(value, (list, tuple)):
        yield "["
        for index, item in enumerate(value):
            if index:
                yield ","
            yield from _canonical_chunks(item, depth + 1)
        yield "]"
    else:
        native=_integer_canonical_bytes(value)
        yield native if native is not None else json.dumps(
            _jsonable(value), ensure_ascii=False, sort_keys=True,separators=(",", ":"))


def canonical_fingerprint(value: Any) -> str:
    digest = hashlib.sha256()
    for chunk in _canonical_chunks(value):
        digest.update(chunk if isinstance(chunk,bytes) else chunk.encode("utf-8"))
    return "sha256:" + digest.hexdigest()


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
    expansion_ref: dict = field(default_factory=dict)
    evidence_state: Availability = Availability.NOT_APPLICABLE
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
    evidence_level: str | None = None
    provenance: dict = field(default_factory=dict)

    def __post_init__(self):
        if self.schema_version not in (SCHEMA_VERSION, TRAITS_SCHEMA_VERSION):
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
    profile_declared: str | None = None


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


def _expansion_ref_for(obs, index, observation_id, context):
    scope = _derive_scope(obs, context)
    def rat(r):
        return [r.numerator, r.denominator] if r is not None else None
    return {
        "observation_index": index,
        "observation_id": observation_id,
        "detector": obs.get("detector"),
        "kind": obs.get("kind"),
        "span": {
            "scope_kind": scope.scope_kind,
            "coordinate_system": scope.coordinate_system,
            "coordinate_system_state": scope.coordinate_system_state.value,
            "ticks_per_quarter": rat(scope.ticks_per_quarter),
            "start": rat(scope.start),
            "end": rat(scope.end),
            "raw_span": _jsonable(scope.raw_span),
            "source_path": scope.source_path,
        },
        "concept_ids": [str(c) for c in (obs.get("concept_ids") or [])] if isinstance(obs.get("concept_ids"), (list, tuple)) else [],
        "limits": [str(x) for x in (obs.get("not_established") or [])] if isinstance(obs.get("not_established"), (list, tuple)) else [],
        "mode": "lazy_full_observation",
        "expansion_version": "r43-lazy-expansion/1",
        "chantier": "r43-expansion-paresseuse-evidence",
        "input_parameters": {
            "categorization": "detector_pass_inputs",
            "detector": obs.get("detector"),
            "detector_version": _jsonable(obs.get("detector_version")),
            "profile_declared": getattr(context, "profile_declared", None),
        },
    }


def trait_from_observation(observation, index=0, context: _Context | None = None, *, evidence_level="full") -> Trait:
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

    if evidence_level == "traits":
        alternatives, alt_state = (), Availability.NOT_PROVIDED
        observed_value, observed_state = None, Availability.NOT_PROVIDED
    else:
        alternatives, alt_state = _list_field(obs, "candidate_interpretations")
        if "observed" in obs:
            observed_value, observed_state = _jsonable(obs["observed"]), Availability.AVAILABLE
        else:
            observed_value, observed_state = None, Availability.NOT_PROVIDED
    limits, limits_state = _list_field(obs, "not_established")

    kind_label = kind or "unknown-kind"
    trait_id = f"trait:{fingerprint.split(':', 1)[-1][:16]}:{index:06d}:{kind_label}"
    unmapped = {k: _jsonable(v) for k, v in obs.items() if k not in _CONSUMED_KEYS}
    if not isinstance(observation, dict):
        unmapped["__raw_observation__"] = _jsonable(observation)
        kind, kind_state = None, Availability.UNKNOWN
        observed_value, observed_state = None, Availability.UNKNOWN

    ref = _expansion_ref_for(obs, index, observation_id, context)
    if evidence_level == "traits":
        alternatives = ()
        alt_state = Availability.NOT_PROVIDED
        observed_value = None
        observed_state = Availability.NOT_PROVIDED
        evidence_state = Availability.NOT_PROVIDED
    elif evidence_level == "full":
        evidence_state = Availability.AVAILABLE
    else:
        raise ValueError(f"unknown evidence level: {evidence_level!r} (supported: traits, full)")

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
        expansion_ref=ref, evidence_state=evidence_state,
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
        profile_declared=(features.get("profile_declared") if isinstance(features, dict) else None),
    )


def _note_ids_of(observed) -> set:
    # Parcours itératif (même ensemble terminal, ordre sans effet — le
    # jeu retourné est consommé par des tris/ensembles en aval) :
    # l'ancien parcours récursif par observation coûtait ~2,6 s sur
    # David (profil r42, 21 déc. 2026). Aucune clé nouvelle n'est lue.
    _ID_KEYS = ("note_ids", "active_note_ids", "ids", "target_note_ids",
                "inside_note_ids", "attack_note_ids")
    found = set()
    stack = [observed]
    while stack:
        value = stack.pop()
        if isinstance(value, dict):
            for key, item in value.items():
                if key in _ID_KEYS and isinstance(item, (list, tuple)):
                    found.update(str(i) for i in item if isinstance(i, str))
                else:
                    stack.append(item)
        elif isinstance(value, (list, tuple)):
            stack.extend(value)
    return found


def _assembled_block(report, observations, context):
    """Operators invoked, proof-identity groups, attested scales, assembled traits.

    Pure re-reading of the v1 report: no observation is recomputed and no
    musical claim is added (see module docstring).
    """
    obs = [o if isinstance(o, dict) else {} for o in observations]
    versions = {}
    for o in obs:
        det = _str_or_none(o.get("detector"))
        if det and "detector_version" in o:
            versions.setdefault(det, o.get("detector_version"))

    # -- operators actually invoked for this piece --
    operators = []
    execution = report.get("detector_execution") if isinstance(report, dict) else None
    if isinstance(execution, list):
        for row in execution:
            if not isinstance(row, dict) or not _str_or_none(row.get("id")):
                continue
            det = row["id"]
            operators.append({
                "detector": det,
                "detector_version": _jsonable(versions.get(det)) if det in versions else None,
                "detector_version_state": (Availability.AVAILABLE.value if det in versions
                                           else Availability.NOT_PROVIDED.value),
                "execution_status": row.get("status"),
                "observation_count": row.get("observation_count"),
            })
    else:
        for det in sorted(versions):
            operators.append({"detector": det, "detector_version": _jsonable(versions[det]),
                              "detector_version_state": Availability.AVAILABLE.value,
                              "execution_status": None, "observation_count": None})
    operators.sort(key=lambda r: r["detector"])

    # -- proof identity: identical observed payload = one fact, several routes --
    # (une passe fusionnée avec le parcours des note_ids ci-dessous :
    # mêmes empreintes canoniques et mêmes ensembles, coût divisé par
    # deux sur les opéras — profil r42, 21 déc. 2026)
    by_payload = {}
    note_sets = []
    for i, o in enumerate(obs):
        observed = o.get("observed")
        note_sets.append(_note_ids_of(observed))
        if "observed" not in o:
            continue
        by_payload.setdefault(canonical_fingerprint(observed), []).append(i)
    exact_groups = [{"kind": "identical_observed_payload",
                     "observation_indices": idx,
                     "detectors": [obs[i].get("detector") for i in idx],
                     "counted_as": "single_fact_multiple_routes",
                     "independence": "not_established"}
                    for idx in by_payload.values() if len(idx) > 1]

    # -- shared evidence routes (source notes / overview readings) --
    # Connected components over shared source notes, plus exact-slice
    # groups (same span and same note set): every member is a distinct
    # observation, but all routes in a component/group rest on common
    # source events, so none of them independently confirms another.
    parent = list(range(len(obs)))

    def _find(x):
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x

    by_note = {}
    for i, notes in enumerate(note_sets):
        for n in notes:
            if n in by_note:
                ra, rb = _find(by_note[n]), _find(i)
                if ra != rb:
                    parent[ra] = rb
            else:
                by_note[n] = i
    components = {}
    for i in range(len(obs)):
        components.setdefault(_find(i), []).append(i)
    shared_components = [{"observation_indices": idx,
                          "detectors": sorted({obs[i].get("detector") for i in idx if obs[i].get("detector")}),
                          "size": len(idx),
                          "independence": "not_established",
                          "basis": "shared_source_note_ids_connected_component"}
                         for idx in components.values() if len(idx) > 1]
    shared_components.sort(key=lambda r: (-r["size"], r["observation_indices"]))

    by_slice = {}
    for i, o in enumerate(obs):
        if note_sets[i]:
            by_slice.setdefault((tuple(o.get("span_ticks") or []), frozenset(note_sets[i])), []).append(i)
    slice_groups = [{"span_ticks": _jsonable(list(span)),
                     "observation_indices": idx,
                     "detectors": sorted({obs[i].get("detector") for i in idx if obs[i].get("detector")}),
                     "note_ids": sorted(notes),
                     "independence": "not_established",
                     "basis": "same_span_and_same_source_note_ids"}
                    for (span, notes), idx in by_slice.items() if len(idx) > 1]
    slice_groups.sort(key=lambda r: (-len(r["observation_indices"]), str(r["span_ticks"])))

    overviews = report.get("harmonic_overviews") if isinstance(report, dict) else None
    overview_readings = []
    if isinstance(overviews, list):
        for ov in overviews:
            if not isinstance(ov, dict):
                continue
            for a in ov.get("arrivals") or []:
                if not isinstance(a, dict):
                    continue
                idx = sorted({r.get("observation_index") for r in a.get("readings") or []
                              if isinstance(r, dict) and isinstance(r.get("observation_index"), int)})
                if len(idx) > 1:
                    overview_readings.append({
                        "tick": a.get("tick"), "observation_indices": idx,
                        "bases": sorted({r.get("basis") for r in a.get("readings") or []
                                         if isinstance(r, dict) and isinstance(r.get("basis"), str)}),
                        "independence": "not_established",
                        "basis": "shared_harmonic_overview_arrival_reading",
                        "operator": OVERVIEW_OPERATOR})
    overview_readings.sort(key=lambda r: (str(r["tick"]), r["observation_indices"]))

    # -- scales attested by an emitted mechanism on this piece --
    note_trait_idx = [i for i, o in enumerate(obs)
                      if isinstance(o.get("observed"), dict)
                      and isinstance(o["observed"].get("target_note_ids"), list)
                      and len(o["observed"]["target_note_ids"]) == 1]
    phrase_alternatives = []
    for i, o in enumerate(obs):
        if o.get("kind") not in ("harmonic_phrase_hierarchy", "written_harmonic_phrase_hierarchy"):
            continue
        for cand in o.get("candidate_interpretations") or []:
            if not isinstance(cand, dict):
                continue
            for alt in cand.get("alternatives") or []:
                if isinstance(alt, dict) and alt.get("units"):
                    phrase_alternatives.append({
                        "observation_index": i, "detector": o.get("detector"),
                        "detector_version": _jsonable(o.get("detector_version")),
                        "alternative_id": alt.get("id"),
                        "policies": alt.get("policies"),
                        "selection": alt.get("selection"),
                        "units": [_jsonable(u.get("span_ticks")) for u in alt.get("units") or []
                                  if isinstance(u, dict)]})

    def _scale(name, mechanisms):
        return {"scale": name,
                "state": "attested" if mechanisms else "not_attested",
                "mechanisms": mechanisms}

    section_idx = [i for i, o in enumerate(obs) if "section" in str(o.get("kind") or "")]
    whole_idx = [i for i, o in enumerate(obs)
                 if isinstance(o.get("span_ticks"), (list, tuple)) and len(o["span_ticks"]) == 2
                 and context.midi_end_tick is not None
                 and Rational.from_value(o["span_ticks"][0]) == Rational(0)
                 and Rational.from_value(o["span_ticks"][1]) == context.midi_end_tick]
    scales = [
        _scale("note", [{"observation_index": i, "kind": obs[i].get("kind"),
                         "detector": obs[i].get("detector"),
                         "detector_version": _jsonable(obs[i].get("detector_version")),
                         "note_id": obs[i]["observed"]["target_note_ids"][0]} for i in note_trait_idx]),
        _scale("phrase", phrase_alternatives),
        _scale("section", [{"observation_index": i, "kind": obs[i].get("kind"),
                            "detector": obs[i].get("detector"),
                            "detector_version": _jsonable(obs[i].get("detector_version"))} for i in section_idx]),
        _scale("whole_piece", [{"observation_index": i, "kind": obs[i].get("kind"),
                                "detector": obs[i].get("detector"),
                                "detector_version": _jsonable(obs[i].get("detector_version"))} for i in whole_idx]),
    ]

    assembled = []
    if isinstance(overviews, list):
        for ov in overviews:
            if not isinstance(ov, dict):
                continue
            for a in ov.get("arrivals") or []:
                if not isinstance(a, dict):
                    continue
                refs = sorted({r.get("observation_index") for r in a.get("readings") or []
                               if isinstance(r, dict) and isinstance(r.get("observation_index"), int)})
                assembled.append({
                    "assembled_kind": "overview_arrival",
                    "tick": a.get("tick"),
                    "coordinate_system": ov.get("coordinate_system"),
                    "observation_indices": refs,
                    "bases": sorted({r.get("basis") for r in a.get("readings") or []
                                     if isinstance(r, dict) and isinstance(r.get("basis"), str)}),
                    "center_candidates": _jsonable(a.get("center_candidates")),
                    "status": a.get("status"),
                    "operator": OVERVIEW_OPERATOR,
                    "counted_as": "single_fact_per_tick_and_target",
                    "independence": "not_established"})
    for p in phrase_alternatives:
        assembled.append({
            "assembled_kind": "phrase_partition_unit",
            "observation_index": p["observation_index"],
            "detector": p["detector"], "detector_version": p["detector_version"],
            "alternative_id": p["alternative_id"], "policies": p["policies"],
            "selection": p["selection"], "units": p["units"],
            "counted_as": "concurrent_alternatives_never_selected",
            "independence": "not_established"})
    assembled.sort(key=lambda r: (r["assembled_kind"], str(r.get("tick")), str(r.get("observation_index"))))

    return {
        "assembly_version": ASSEMBLY_VERSION,
        "operators_invoked": operators,
        "evidence_groups": {
            "identical_observed_groups": exact_groups,
            "shared_note_components": shared_components,
            "shared_slice_groups": slice_groups,
            "shared_overview_readings": overview_readings,
            "note": "co-located routes share source events; independence is never established from co-location alone (harmonic_overview limit)",
        },
        "scales_attested": scales,
        "assembled_traits": assembled,
        "counts": {
            "observations": len(obs),
            "operators_invoked": len(operators),
            "identical_observed_groups": len(exact_groups),
            "shared_note_components": len(shared_components),
            "shared_slice_groups": len(slice_groups),
            "shared_overview_readings": len(overview_readings),
            "assembled_traits": len(assembled),
            "note_traits": len(note_trait_idx),
            "phrase_alternatives": len(phrase_alternatives),
            "section_observations": len(section_idx),
            "whole_piece_observations": len(whole_idx),
        },
    }


def report_from_v1(report, *, evidence_level="full") -> DoctoralAnalysisReport:
    if evidence_level not in ("traits", "full"):
        raise ValueError(
            f"unknown evidence level: {evidence_level!r} (supported: traits, full)")
    if not isinstance(report, dict):
        raise ValueError("report_from_v1 expects a v1 report mapping")
    if report.get("schema_version") == SCHEMA_VERSION:
        raise ValueError("Already a doctoral trait report; use loads()")
    if report.get("schema_version") == TRAITS_SCHEMA_VERSION:
        raise ValueError("Already a doctoral trait report; use loads()")
    context = _report_context(report)
    provenance = {
        "derivation": TRAIT_DERIVATION,
        "evidence_level": evidence_level,
        "source_report_fingerprint": context.source_fingerprint,
        "coordinate_system": (
            "explicit in the observation when stated; otherwise identified "
            "from the source report MIDI features for MIDI-derived observations"),
        "v1_report_unchanged": True,
    }
    if isinstance(report.get("musical_reading"), dict):
        provenance["musical_reading"] = _jsonable(report["musical_reading"])
    if isinstance(report.get("observations"), list) and evidence_level == "full":
        provenance["assemblage"] = _assembled_block(report, report["observations"], context)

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
            trait = trait_from_observation(observation, i, context, evidence_level=evidence_level)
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
        schema_version=(TRAITS_SCHEMA_VERSION if evidence_level == "traits" else SCHEMA_VERSION),
        traits=traits, observation_index=index_rows, observations_state=obs_state,
        source_schema_version=source_version, source_schema_version_state=source_version_state,
        engine_version=engine_version, engine_version_state=engine_state,
        knowledge_source_fingerprint=knowledge_fp, knowledge_source_fingerprint_state=knowledge_state,
        input_fingerprint=context.source_fingerprint,
        input_fingerprints=context.input_fingerprints,
        input_modalities=modalities, input_modalities_state=modalities_state,
        limits=report_limits, limits_state=limits_state,
        complete_piece_analysis=complete, complete_piece_analysis_state=complete_state,
        evidence_level=evidence_level,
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
    out["evidence_state"] = Availability(trait.evidence_state).value
    out["expansion_ref"] = _jsonable(trait.expansion_ref or {})
    out["input_fingerprint"] = trait.input_fingerprint
    out["input_fingerprints"] = _jsonable(trait.input_fingerprints)
    out["unmapped_source_fields"] = _jsonable(trait.unmapped_source_fields)
    return out


def to_json_value(report: DoctoralAnalysisReport) -> dict:
    if not isinstance(report, DoctoralAnalysisReport):
        raise TypeError("to_json_value expects a DoctoralAnalysisReport")
    level = report.evidence_level or (report.provenance or {}).get("evidence_level") \
        or ("full" if report.schema_version == SCHEMA_VERSION else "traits")
    out = {
        "schema_version": report.schema_version,
        "evidence_level": level,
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
        expansion_ref=dict(data.get("expansion_ref") or {}),
        evidence_state=Availability(data.get("evidence_state", "not_applicable")),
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
    if data.get("schema_version") not in (SCHEMA_VERSION, TRAITS_SCHEMA_VERSION):
        raise ValueError(
            f"Unsupported schema_version {data.get('schema_version')!r}; "
            f"expected {SCHEMA_VERSION!r} or {TRAITS_SCHEMA_VERSION!r} "
            f"(v1 reports use schema_version 1)")
    def state(name):
        return Availability(data.get(name + "_state", "not_provided"))
    prov = dict(data.get("provenance") or {})
    level = data.get("evidence_level") or prov.get("evidence_level") \
        or ("full" if data.get("schema_version") == SCHEMA_VERSION else "traits")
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
        evidence_level=level,
        provenance=prov,
    )


def dumps(report: DoctoralAnalysisReport, *, pretty: bool = False) -> str:
    """Serialize a doctoral report with the compact codec by default.

    The historical ``anamu.doctoral-analysis/1`` dict is wrapped by
    :mod:`anamu_analysis.compact_report` (own ``anamu.compact-report/2``
    envelope since r43: interned notes/contexts plus the generalized
    repeated lists/objects tables; the ``/1`` compact envelope remains
    readable unchanged); :func:`loads` expands it back, and historical
    ``/1`` files keep reading unchanged.  ``pretty=True`` is the
    explicit, size-bounded option of the codec.  Light ``/2`` reports
    (evidence_level ``traits``) carry expansion references instead of heavy
    payloads and expand on demand via :func:`expand_report`.
    """
    from .compact_report import dumps_compact
    return dumps_compact(to_json_value(report), pretty=pretty)


def loads(text: str) -> DoctoralAnalysisReport:
    from .compact_report import loads_report_value
    return from_json_value(loads_report_value(text))


def write_report(path, report: DoctoralAnalysisReport, *, pretty: bool = False) -> Path:
    target = Path(path)
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(dumps(report, pretty=pretty), encoding="utf-8")
    return target


def read_report(path) -> DoctoralAnalysisReport:
    return loads(Path(path).read_text(encoding="utf-8"))


def trait_facets(trait: Trait) -> dict:
    """Lightweight searchable facets of one trait (r32 trait index).

    Deliberately excludes ``observed``/``alternatives`` payloads: the
    trait index (and any search over it) consumes the traits-only level
    by default, and cites these facets plus provenance.  Full evidence
    is materialized on demand only, via :func:`expand_report`.
    """
    return {
        "trait_id": trait.trait_id,
        "kind": trait.kind,
        "kind_state": Availability(trait.kind_state).value,
        "detector": trait.detector,
        "detector_state": Availability(trait.detector_state).value,
        "claim_level": trait.claim_level,
        "scope_kind": trait.scope.scope_kind
        if isinstance(getattr(trait, "scope", None), Scope) else "unknown",
        "concept_ids": list(trait.concept_ids),
        "evidence_observation_ids": list(trait.evidence_observation_ids),
        "source_observation_id": trait.source_observation_id,
        "source_observation_index": trait.source_observation_index,
        "input_fingerprint": trait.input_fingerprint,
        "limits": list(trait.limits),
        "limits_state": Availability(trait.limits_state).value,
        "evidence_state": Availability(trait.evidence_state).value,
        "expansion_ref_mode": (trait.expansion_ref or {}).get("mode"),
    }


def report_trait_facets(report: DoctoralAnalysisReport) -> list:
    """Facets of every trait of a report, traits-only (see :func:`trait_facets`)."""
    if not isinstance(report, DoctoralAnalysisReport):
        raise TypeError("report_trait_facets expects a DoctoralAnalysisReport")
    return [trait_facets(t) for t in report.traits]


def expand_report(report: DoctoralAnalysisReport, *, observations=None,
                  trait_ids=None, detector=None, kind=None,
                  source_report=None, detector_execution=None,
                  harmonic_overviews=None):
    """Targeted lazy expansion of a light traits report (r43).

    ``observations`` are the full detector findings of the current run
    (in-session) in detector order; each selected trait's stable
    ``expansion_ref`` is resolved against them and verified
    (kind/detector/span/concepts/limits concordant), otherwise an explicit
    named ``ExpansionError`` is raised.  With no selector, every trait is
    expanded (explicit ``full`` request); with ``trait_ids``/``detector``/
    ``kind``, only the matching traits are materialized.  The result is a
    full ``/1`` report identical (observed/alternatives/limits) to the
    historical expansion for the selected traits.
    """
    if not isinstance(report, DoctoralAnalysisReport):
        raise TypeError("expand_report expects a DoctoralAnalysisReport")
    if observations is None:
        raise ExpansionError(
            "expansion_error[missing_observations]: expand_report requires "
            "the recomputed detector findings (in-session features or one "
            "out-of-session MIDI read)")
    rows = {t.trait_id: t for t in report.traits}
    by_ref_id = {(t.expansion_ref or {}).get("observation_id"): t
                 for t in report.traits if (t.expansion_ref or {}).get("observation_id")}
    selected = []
    if trait_ids:
        for tid in trait_ids:
            trait = rows.get(tid) or by_ref_id.get(tid)
            if trait is None:
                raise ExpansionError(
                    f"expansion_error[unknown_trait]: {tid!r} not among the published traits")
            selected.append(trait)
    else:
        selected = list(report.traits)
        if detector is not None:
            selected = [t for t in selected if t.detector == detector]
        if kind is not None:
            selected = [t for t in selected if t.kind == kind]
    out_traits = []
    _selected_ids = {id(t) for t in selected}
    for trait in report.traits:
        if id(trait) not in _selected_ids:
            out_traits.append(trait)
            continue
        ref = trait.expansion_ref or {}
        if not ref:
            raise ExpansionError(
                f"expansion_error[missing_expansion_ref]: trait {trait.trait_id!r} "
                "carries no stable expansion reference")
        index = ref.get("observation_index")
        if not isinstance(index, int) or isinstance(index, bool) or index < 0 or index >= len(observations):
            raise ExpansionError(
                f"expansion_error[reference_out_of_range]: trait {trait.trait_id!r} "
                f"observation_index={index!r} out of range "
                f"({len(observations)} recomputed findings)")
        found = observations[index]
        checks = []
        if ref.get("kind") is not None and found.get("kind") != ref.get("kind"):
            checks.append(f"kind expected {ref.get('kind')!r} got {found.get('kind')!r}")
        if ref.get("detector") is not None and found.get("detector") != ref.get("detector"):
            checks.append(f"detector expected {ref.get('detector')!r} got {found.get('detector')!r}")
        if ref.get("observation_id") is not None and found.get("id") not in (None, ref.get("observation_id")):
            checks.append(f"observation_id expected {ref.get('observation_id')!r} got {found.get('id')!r}")
        if "concept_ids" in ref and list(found.get("concept_ids") or []) != list(ref.get("concept_ids") or []):
            checks.append("concept_ids divergent")
        if "limits" in ref and list(found.get("not_established") or []) != list(ref.get("limits") or []):
            checks.append("limits divergent")
        scope = trait.scope
        def rat(r):
            return [r.numerator, r.denominator] if r is not None else None
        span = ref.get("span") or {}
        if scope.scope_kind != span.get("scope_kind"):
            checks.append(f"span.scope_kind expected {span.get('scope_kind')!r} got {scope.scope_kind!r}")
        if rat(scope.start) != span.get("start") or rat(scope.end) != span.get("end"):
            checks.append("span.start/end divergent")
        if _jsonable(scope.raw_span) != span.get("raw_span"):
            checks.append("span.raw_span divergent")
        if checks:
            raise ExpansionError(
                f"expansion_error[reference_divergent]: trait {trait.trait_id!r} "
                f"observation_index={index}: " + "; ".join(checks))
        alternatives, alt_state = _list_field(found, "candidate_interpretations")
        if "observed" in found:
            observed_value, observed_state = _jsonable(found["observed"]), Availability.AVAILABLE
        else:
            observed_value, observed_state = None, Availability.NOT_PROVIDED
        out_traits.append(Trait(
            trait_id=trait.trait_id, kind=trait.kind, kind_state=trait.kind_state,
            detector=trait.detector, detector_state=trait.detector_state,
            detector_version=trait.detector_version,
            detector_version_state=trait.detector_version_state,
            claim_level=trait.claim_level, claim_level_state=trait.claim_level_state,
            scope=trait.scope,
            evidence_observation_ids=trait.evidence_observation_ids,
            concept_ids=trait.concept_ids, concept_ids_state=trait.concept_ids_state,
            alternatives=alternatives, alternatives_state=alt_state,
            limits=trait.limits, limits_state=trait.limits_state,
            observed=observed_value, observed_state=observed_state,
            expansion_ref=ref, evidence_state=Availability.AVAILABLE,
            input_fingerprint=trait.input_fingerprint,
            input_fingerprints=trait.input_fingerprints,
            source_observation_id=trait.source_observation_id,
            source_observation_index=trait.source_observation_index,
            source_observation_id_state=trait.source_observation_id_state,
            unmapped_source_fields=trait.unmapped_source_fields,
        ))
    prov = dict(report.provenance or {})
    prov["evidence_level"] = "full"
    if not (trait_ids or detector is not None or kind is not None) and "assemblage" not in prov:
        if source_report is not None:
            prov["assemblage"] = _assembled_block(
                source_report, list(observations), _report_context(source_report))
        elif detector_execution is not None or harmonic_overviews is not None:
            pseudo = {"detector_execution": detector_execution,
                      "harmonic_overviews": harmonic_overviews}
            ends = [t.scope.end for t in report.traits
                    if t.scope.scope_kind == "whole_piece" and t.scope.end is not None]
            ctx = _Context(has_midi_features=True,
                           midi_end_tick=max(ends) if ends else None)
            prov["assemblage"] = _assembled_block(pseudo, list(observations), ctx)
    return DoctoralAnalysisReport(
        schema_version=SCHEMA_VERSION,
        traits=tuple(out_traits),
        observation_index=report.observation_index,
        observations_state=report.observations_state,
        source_schema_version=report.source_schema_version,
        source_schema_version_state=report.source_schema_version_state,
        engine_version=report.engine_version, engine_version_state=report.engine_version_state,
        knowledge_source_fingerprint=report.knowledge_source_fingerprint,
        knowledge_source_fingerprint_state=report.knowledge_source_fingerprint_state,
        input_fingerprint=report.input_fingerprint,
        input_fingerprints=report.input_fingerprints,
        input_modalities=report.input_modalities,
        input_modalities_state=report.input_modalities_state,
        limits=report.limits, limits_state=report.limits_state,
        complete_piece_analysis=report.complete_piece_analysis,
        complete_piece_analysis_state=report.complete_piece_analysis_state,
        evidence_level="full",
        provenance=prov,
    )


# ---------------------------------------------------------------------------
# Doctoral markdown rendering: a faithful projection of a DoctoralAnalysisReport
# ---------------------------------------------------------------------------
# The renderer below reads ONLY a DoctoralAnalysisReport (traits, their
# scopes/alternatives/limits, the report-level limits/modalities/fingerprints
# and the assemblage provenance block).  It never sees the v1 report, never
# calls a detector and adds no musical theory: every sentence about the piece
# is either (a) a structural statement about the traits themselves, counts
# included, or (b) a transcription of a value stored in a trait (its kind,
# scope, claim level, observed scalars, candidate relations, limits) followed
# by the trait_id(s) that support it.  Sections whose axis has no trait on
# this piece say so explicitly instead of inventing an analysis.  The JSON
# trait report remains the machine source; this markdown is a projection of
# it, so a reader can rebuild the origin of every trait (operator, version,
# fingerprint, source observation) from the annex.

_PITCH_CLASS_NAMES = (
    "do", "do♯/ré♭", "ré", "ré♯/mi♭", "mi", "fa",
    "fa♯/sol♭", "sol", "sol♯/la♭", "la", "la♯/si♭", "si",
)

# Trait kind -> doctoral axis.  A kind not listed here falls back to the
# "Autres traits localisés" axis; nothing is dropped.
_AXES = (
    ("Forme, sections et syntaxe formelle", {
        "harmonic_phrase_hierarchy", "written_harmonic_phrase_hierarchy",
        "ush_candidate_partition", "ush_candidate_partition_scope",
        "independent_formal_axes", "opening_model_extents",
        "candidate_boundary_scope", "functional_unit_scope",
        "cadential_anchor_alignment", "cadential_anchor_alignment_scope",
        "nested_harmonic_return",
    }),
    ("Harmonie : sonorités, centres et syntaxe", {
        "active_key_sonority", "active_pitch_class_structure",
        "attack_collection_region", "key_duration_collection_region",
        "attack_pitch_support", "duration_pitch_support",
        "measure_collection_relation", "composite_harmony_profile",
        "sonority_candidates", "layered_harmony_scope",
        "triad_layer_background", "nontertiary_layer_background",
        "voicing_geometry", "voicing_transition",
        "rootless_guide_shell_alternatives",
        "harmonic_syntax_scope", "harmonic_path_scope",
        "altered_dominant_scope", "dominant_contrast_scope",
        "diminished_path_scope", "conditional_continuation_context",
        "contextual_continuation_scope", "causal_continuation_retrieval",
        "affine_continuation_retrieval",
    }),
    ("Cadences et configurations d'arrivée", {
        "cadential_shape", "cadential_trajectory", "dominant_context",
        "dominant_context_occurrence", "terminal_dominant_direction",
        "plagal_unit_candidate",
    }),
    ("Relations de sixte-quarte et substitutions", {
        "six_four_context", "tonal_context", "chromatic_context",
        "third_related_sonorities", "literal_third_relations",
    }),
    ("Mélodie, motifs et transformations", {
        "melodic_harmony_roles", "melodic_harmony_scope", "melodic_search_scope",
        "melodic_dominant_alteration", "successive_pitch_class_relation",
        "cross_line_melodic_transform", "source_partition_recurrence",
        "source_partition_recurrence_scope",
        "source_partition_maximal_recurrence", "exact_recurrence",
        "motif_harmonic_context", "motif_internal_alignment",
        "motif_alignment_scope", "motif_boundary_extent_alternatives",
        "motif_extent_alternatives", "motif_prefix_scope",
        "motif_prefix_variation", "motif_reduction_alternatives",
        "motif_rhythmic_permutations", "motif_segmented_rewrites",
        "motif_sparse_family_variants", "motif_combined_rewrites",
        "motif_order_rewriting", "motif_piecewise_transformations",
        "motif_measured_block_returns", "motif_maximal_retrogrades",
        "motif_direct_transpositions", "maximal_direct_pitch_transpositions",
        "motif_family_bridge_scope", "autonomous_motif_families",
        "autonomous_cross_line_imitations", "free_cell_sequence_paths",
        "free_motif_cycles", "cyclic_motif_process",
        "motif_transformation_network", "motif_development",
        "motif_metric_returns", "observed_midi_idiom_scope",
        "diatonic_collection_endpoint_evidence",
        "bass_free_modal_compatibility", "mode_collection_scope",
        "tonal_mode_scope",
    }),
    ("Rythme, métrique et pulsation", {
        "rhythmic_grid_profile", "rational_subdivision_context",
        "unequal_pair_context", "metric_displacement_context",
        "contextual_pulse_grid", "contextual_phase_change",
        "stable_surface_pulse_readings", "floating_pulse_run",
        "layer_pulse_relation", "cross_boundary_pulse",
        "metric_grouping_change", "metric_grouping_context",
        "rhythmic_preparation_contrast", "rhythmic_arrival_context",
        "rhythmic_transformed_preparation", "rhythmic_ostinato_run",
        "rhythmic_period_transition", "rhythmic_cycle_phase_motion",
        "relative_rhythmic_process", "pulse_levels",
        "performance_timing_profile", "declared_timing",
        "notated_timing", "multiaxis_accent_context",
        "local_clock_placement_contrast", "declared_clock_trajectory",
        "multiscale_density_profile",
    }),
    ("Contrepoint et conduite des lignes", {
        "contrapuntal_ornament", "pair_suspension_trajectory",
        "contrary_step_perfect_arrival", "source_line_articulation_boundary",
        "aligned_note_against_note_run", "line_pair_motion",
        "polyphonic_rhythmic_role", "two_line_rhythm",
        "octave_exchange_projection", "attack_sampled_polyphonic_envelope",
        "pair_ornament_episodes", "voice_identity_candidates",
        "unison_order_trajectory", "registered_exchange",
        "repeated_line_background_comparison",
        "persistent_bass_support", "persistent_interior_support",
        "harmonic_register_continuity",
    }),
    ("Texture, instrumentation déclarée et couches", {
        "texture_profile", "texture_inventory_change",
        "multiscale_layer_texture", "synchronized_layer_run",
        "vertical_consonance_profiles", "midi_inventory",
        "encoded_velocity_distribution", "literal_sustain_commands",
        "agogic_context_contrast", "local_spacing_contrast",
        "attack_rate_contrast", "ordered_layer_lag",
        "layer_timing_change", "layer_timing_return",
        "layer_translation_context", "partial_layer_correspondence",
        "reference_layer_gap", "reference_layer_change",
        "two_measure_timeline", "posttonal_layer_context",
        "reharmonization_scope",
    }),
    ("Synthèses et portées de recherche (scopes)", {
        "harmonic_rhythm_profile", "harmonic_phrase_hierarchy",
        "within_work_memory_scope", "relational_memory_scope",
        "tonal_installation_comparison", "written_tonal_installation_comparison",
        "written_harmonic_evidence", "declared_harmony_symbols",
        "ornament_metric_context", "ornament_episodes",
        "metric_harmonic_reduction", "local_reduction",
        "hypermetric_dynamic_recurrence", "hypermetric_grouping_change",
        "hypermetric_section_contrast", "hypermetric_competing_groupings",
        "measure_period_recurrence",
    }),
)
_AXIS_OF_KIND = {}
for _axis_name, _kinds in _AXES:
    for _kind in _kinds:
        _AXIS_OF_KIND.setdefault(_kind, _axis_name)
_OTHER_AXIS = "Autres traits localisés"

# Scalar vocabulary copied from trait payloads.  Keys ending in ``_pc`` (or
# named ``*_center_pc``/``tonic_pc``/``root_pc``/``expected_target_pc``/
# ``candidate_tonic_pc``/``dominant_root_pc``) are pitch-class integers in the
# source payloads; the renderer may gloss them with the fixed chromatic names
# above, which is labelling, not theory.  Unknown scalar keys are transcribed
# verbatim in evidence tables rather than interpreted.
_PC_KEYS = {
    "pc", "center_pc", "tonic_pc", "root_pc", "expected_target_pc",
    "candidate_tonic_pc", "dominant_root_pc", "reference_center_pc",
    "ordinary_dominant_root_pc", "substitute_root_pc", "target_pc",
    "old_center_pc", "candidate_root_pc", "lowest_active_key",
}
_RELATION_KEYS = ("relation", "status", "claim_level", "mode", "quality",
                  "direction", "change_type", "change_count")


def _md(value):
    text = "" if value is None else str(value)
    return text.replace("|", "\\|").replace("\n", " ").replace("\r", " ")


def _rat_text(value):
    if value is None:
        return "—"
    return str(value.numerator) if value.denominator == 1 else f"{value.numerator}/{value.denominator}"


def _scope_text(scope: Scope) -> str:
    system = scope.coordinate_system or "système non déclaré"
    tpq = _rat_text(scope.ticks_per_quarter) if scope.ticks_per_quarter_state is Availability.AVAILABLE else \
        {"unknown": "ticks/noire indéterminé", "not_provided": "ticks/noire non fourni",
         "not_applicable": "sans objet"}.get(scope.ticks_per_quarter_state.value, "—")
    start = _rat_text(scope.start) if scope.start_state is Availability.AVAILABLE else \
        "début indéterminé" if scope.start_state is Availability.UNKNOWN else "début non fourni"
    end = _rat_text(scope.end) if scope.end_state is Availability.AVAILABLE else \
        "fin indéterminée" if scope.end_state is Availability.UNKNOWN else "fin non fournie"
    if scope.scope_kind == "point":
        where = f"tick {start}"
    elif scope.scope_kind == "whole_piece":
        where = f"pièce entière ({start}–{end})"
    else:
        where = f"ticks {start}–{end}"
    return f"{where} · {system} · {tpq} ticks/noire"


def _state_word(state) -> str:
    return Availability(state).value


def _trait_ref(trait: Trait) -> str:
    return f"`{trait.trait_id}`"


def _pc_gloss(key, value):
    if key in _PC_KEYS and isinstance(value, int) and not isinstance(value, bool) and 0 <= value <= 11:
        return f" ({_PITCH_CLASS_NAMES[value]})"
    return ""


def _scalars_of(value, prefix="", depth=0, limit=8):
    """First scalar leaves of a payload, as (dotted key, value) pairs."""
    out = []
    if depth > 3 or len(out) >= limit:
        return out
    if isinstance(value, dict):
        for key in sorted(value, key=str):
            if len(out) >= limit:
                break
            child = value[key]
            path = f"{prefix}.{key}" if prefix else str(key)
            if isinstance(child, (dict, list)):
                out.extend(_scalars_of(child, path, depth + 1, limit))
            elif child is not None and not isinstance(child, (list, tuple)):
                out.append((path, child))
    elif isinstance(value, (list, tuple)):
        for i, child in enumerate(value[:3]):
            if len(out) >= limit:
                break
            path = f"{prefix}[{i}]"
            if isinstance(child, (dict, list)):
                out.extend(_scalars_of(child, path, depth + 1, limit))
            elif child is not None:
                out.append((path, child))
    return out


def _compact(value, width=180):
    text = json.dumps(_jsonable(value), ensure_ascii=False, sort_keys=True)
    return text if len(text) <= width else text[:width] + "…"


def _relation_summary(trait: Trait) -> str:
    """Transcribe the candidate relations a trait carries, without electing one."""
    parts = []
    observed = trait.observed if isinstance(trait.observed, dict) else {}
    for key in _RELATION_KEYS:
        value = observed.get(key)
        if isinstance(value, str) and value:
            parts.append(f"{key} = `{value}`")
    alts = [a for a in trait.alternatives if isinstance(a, dict)]
    relations = []
    for alt in alts:
        for key in ("relation", "status", "candidate_relation"):
            if isinstance(alt.get(key), str) and alt[key] not in relations:
                relations.append(alt[key])
    if relations:
        parts.append("lectures candidates non sélectionnées : " +
                     ", ".join(f"`{r}`" for r in relations))
    elif trait.alternatives_state is Availability.AVAILABLE and trait.alternatives:
        parts.append(f"{len(trait.alternatives)} alternative(s) consignée(s) au JSON")
    return "; ".join(parts)


def _trait_limits_text(trait: Trait) -> str:
    if trait.limits_state is Availability.NOT_PROVIDED:
        return "limites du trait : non fournies par l'observation source"
    if trait.limits_state is Availability.UNKNOWN:
        return "limites du trait : indéterminées dans l'observation source"
    if not trait.limits:
        return "limites du trait : aucune limite consignée dans l'observation source"
    joined = "; ".join(str(x) for x in trait.limits[:4])
    if len(trait.limits) > 4:
        joined += f" ; … (+{len(trait.limits) - 4} au JSON)"
    return "limites du trait : " + joined


def _trait_evidence_row(trait: Trait) -> str:
    scalars = _scalars_of(trait.observed, limit=6)
    cell = "; ".join(f"{k} = {_md(v)}{_pc_gloss(k.rsplit('.', 1)[-1].split('[')[0], v) if isinstance(v, int) else ''}"
                     for k, v in scalars)
    if not cell:
        cell = "payload non scalaire au premier niveau (voir JSON)" if trait.observed is not None else "observed non fourni"
    return f"| {_md(trait.trait_id)} | {_md(_scope_text(trait.scope))} | {_md(cell)} |"


def _axis_sections(report: DoctoralAnalysisReport):
    by_axis = {}
    for trait in report.traits:
        kind = trait.kind if trait.kind_state is Availability.AVAILABLE else None
        by_axis.setdefault(_AXIS_OF_KIND.get(kind, _OTHER_AXIS), []).append(trait)
    return by_axis


def _render_axis(lines, name, traits, per_axis_limit):
    lines += [f"## {name}", ""]
    if not traits:
        lines += ["Aucun trait sur cet axe dans le rapport de traits : le moteur n'a "
                  "produit aucune observation de ce type pour cette pièce. Cette absence "
                  "est une limite du rendu, pas une affirmation analytique.", ""]
        return
    kinds = sorted({t.kind for t in traits if t.kind_state is Availability.AVAILABLE}) or ["kind indéterminé"]
    lines += [f"{len(traits)} trait(s) sur cet axe (types : " +
              ", ".join(f"`{_md(k)}`" for k in kinds) +
              "). Chaque ligne du tableau ci-dessous est la transcription d'un trait ; "
              "aucune lecture n'est sélectionnée.", "",
              "| Trait | Portée localisée | Valeurs observées (premiers scalaires du payload) |",
              "|---|---|---|"]
    shown = traits[:per_axis_limit]
    for trait in shown:
        lines.append(_trait_evidence_row(trait))
    if len(traits) > len(shown):
        lines += ["", f"_{len(traits) - len(shown)} trait(s) supplémentaire(s) sur cet axe : "
                  "voir l'annexe complète et le JSON._"]
    lines.append("")
    # Candidate readings and per-trait limits, in the body, not only in JSON.
    with_alts = [t for t in traits if t.alternatives]
    lines += ["### Lectures concurrentes et limites par trait", ""]
    if with_alts:
        for trait in with_alts[:per_axis_limit]:
            rel = _relation_summary(trait)
            lines.append(f"- {_trait_ref(trait)} : {rel} ; {_trait_limits_text(trait)}.")
        if len(with_alts) > per_axis_limit:
            lines.append(f"- … (+{len(with_alts) - per_axis_limit} trait(s) avec alternatives : voir annexe/JSON).")
    else:
        lines.append("- Aucun trait de cet axe ne consigne d'alternative candidate dans le rapport de traits.")
    lines += [""]


def render_markdown(report: DoctoralAnalysisReport, *, per_axis_limit: int = 60,
                    annex_limit: int | None = None) -> str:
    """Render a doctoral markdown report from traits only.

    Pure projection of ``report``: no v1 report, no detector call, no musical
    theory added here.  Every factual statement either describes the trait
    collection itself or transcribes a stored trait value followed by its
    trait_id.  ``per_axis_limit`` bounds the per-axis evidence tables (the
    annex and the JSON stay complete); ``annex_limit`` optionally bounds the
    annex rows (default: complete).
    """
    if not isinstance(report, DoctoralAnalysisReport):
        raise TypeError("render_markdown expects a DoctoralAnalysisReport")
    summary = report.summary
    by_axis = _axis_sections(report)
    axis_names = [name for name, _ in _AXES] + [_OTHER_AXIS]
    assembler = report.provenance.get("assemblage") if isinstance(report.provenance, dict) else None
    assembler = assembler if isinstance(assembler, dict) else {}
    modalities = report.input_modalities if isinstance(report.input_modalities, dict) else {}
    not_interpreted = [name for name, info in modalities.items()
                       if isinstance(info, dict) and info.get("state") == "provided_not_interpreted"]
    whole = [t for t in report.traits if t.scope.scope_kind == "whole_piece"]
    lines = [f"# AnaMu — rapport doctoral d'analyse", "",
             "Projection markdown du rapport de traits "
             f"`{SCHEMA_VERSION}` (dérivation `{TRAIT_DERIVATION}`). Le JSON de traits "
             "est la source machine ; ce document n'ajoute aucun fait musical : toute "
             "affirmation sur la pièce renvoie à au moins un trait localisé, et toute "
             "valeur transcrite est suivie de son `trait_id`.", "",
             "## Synthèse", ""]
    complete = report.complete_piece_analysis if report.complete_piece_analysis_state is Availability.AVAILABLE else None
    lines += [f"- Traits dans le rapport : **{summary.get('traits', 0)}** ; observations "
              f"source indexées : **{summary.get('observations', 0)}** ; traits à portée "
              f"pièce entière : **{len(whole)}**.",
              f"- `complete_piece_analysis` (rapport source) : "
              f"`{complete}` — {'le rapport source établit une analyse complète' if complete is True else 'le rapport source n\'établit pas une analyse complète de la pièce' if complete is False else 'non fourni/indéterminé dans le rapport source'}.",
              f"- Empreinte du rapport source : `{report.input_fingerprint}`.",
              f"- Version du moteur (rapport source) : "
              f"`{report.engine_version}` (état : {_state_word(report.engine_version_state)})."]
    if report.observation_index:
        idx0 = report.observation_index[0]
        lines.append(f"- Index d'observation : {len(report.observation_index)} entrées "
                     f"(première : `{_md(idx0.get('observation_id'))}` à l'indice "
                     f"`{_md(idx0.get('index'))}` — voir annexe).")
    lines += ["", "Axes couverts par des traits (les axes sans trait sont déclarés plus bas) :"]
    present = [n for n in axis_names if by_axis.get(n)]
    lines += [f"- {_md(n)} : {len(by_axis[n])} trait(s)" for n in present] or ["- aucun"]
    lines += ["", "## Entrées et modalités interprétées", "",
              "| Modalité | État dans le rapport source | Adaptateur | Empreinte |",
              "|---|---|---|---|"]
    for name in ("midi", "audio", "score", "lyrics", "context"):
        info = modalities.get(name) if isinstance(modalities, dict) else None
        if isinstance(info, dict):
            lines.append(f"| {_md(name)} | {_md(info.get('state'))} | "
                         f"{_md(info.get('adapter_status') or '—')} | {_md(info.get('sha256') or '—')} |")
        else:
            lines.append(f"| {_md(name)} | not_provided/non consignée | — | — |")
    if not_interpreted:
        lines += ["", "Modalités fournies mais **non interprétées** (aucune analyse n'est "
                  "fabriquée à partir d'elles) : " +
                  ", ".join(f"`{_md(n)}`" for n in not_interpreted) + "."]
    else:
        lines += ["", "Aucune modalité fournie n'est marquée `provided_not_interpreted` "
                  "dans le rapport source."]
    lines += ["", "Empreintes d'entrée consignées dans le rapport de traits :"]
    for key in sorted(report.input_fingerprints or {}):
        lines.append(f"- `{_md(key)}` : `{_md((report.input_fingerprints or {}).get(key))}`")
    if not report.input_fingerprints:
        lines.append("- aucune (état : voir annexe, provenance).")

    for name in axis_names:
        _render_axis(lines, name, by_axis.get(name, []), per_axis_limit)

    # Interpretation: only transcribes candidate relations/limits already in traits.
    lines += ["## Interprétation : lectures concurrentes conservées", "",
              "Cette section ne tranche rien : elle rassemble, trait par trait, les "
              "relations candidates consignées dans les traits. Le choix éventuel "
              "d'une lecture appartient au lecteur, au regard des preuves localisées.", ""]
    with_alts = [t for t in report.traits if t.alternatives]
    lines.append(f"Traits ({len(with_alts)} trait(s) portent au moins une alternative) — "
                 f"échantillon borné à {per_axis_limit} traits, exhaustif au JSON :")
    for trait in with_alts[:per_axis_limit]:
        rel = _relation_summary(trait)
        lines.append(f"- {_trait_ref(trait)} [{_md(trait.kind or 'kind indéterminé')}] : {rel or 'alternatives au JSON'} ; "
                     f"{_trait_limits_text(trait)} . Portée : {_md(_scope_text(trait.scope))}.")
    if not with_alts:
        lines.append("- Aucune alternative candidate n'est consignée dans les traits de ce rapport.")
    lines += ["", "## Limites, entrées non interprétées et incertitudes", ""]
    lines += ["### Limites du rapport source", ""]
    if report.limits_state is Availability.AVAILABLE and report.limits:
        lines += [f"- {_md(limit)}" for limit in report.limits]
    elif report.limits_state is Availability.AVAILABLE:
        lines.append("- (liste vide dans le rapport de traits)")
    else:
        lines.append(f"- Limites du rapport : état `{_state_word(report.limits_state)}` "
                     "(voir annexe).")
    lines += ["", "### Entrées non interprétées", ""]
    if not_interpreted:
        lines += [f"- `{_md(n)}` : fournie, état `provided_not_interpreted`, adaptateur "
                  f"`{_md((modalities.get(n) or {}).get('adapter_status'))}` — non lue musicalement." for n in not_interpreted]
    else:
        lines.append("- Aucune modalité n'est marquée non interprétée dans ce rapport.")
    lines += ["", "### Incertitudes portées par les traits", ""]
    unknown_scope = [t for t in report.traits if t.scope.availability is not Availability.AVAILABLE]
    lines.append(f"- Traits dont la portée n'est pas entièrement disponible : "
                 f"**{len(unknown_scope)}** / {len(report.traits)} (voir annexe pour le détail par trait).")
    for trait in unknown_scope[:per_axis_limit]:
        sc = trait.scope
        lines.append(f"  - {_trait_ref(trait)} : portée `{_md(sc.scope_kind)}`, système "
                     f"`{_md(sc.coordinate_system)}` (état {_state_word(sc.coordinate_system_state)}), "
                     f"début { _rat_text(sc.start) if sc.start else '—'} (état {_state_word(sc.start_state)}), "
                     f"fin {_rat_text(sc.end) if sc.end else '—'} (état {_state_word(sc.end_state)}).")
    if len(unknown_scope) > per_axis_limit:
        lines.append(f"  - … (+{len(unknown_scope) - per_axis_limit} au JSON/annexe).")
    no_limits = [t for t in report.traits if t.limits_state is not Availability.AVAILABLE]
    lines.append(f"- Traits sans limites disponibles (`not_established` absent/indéterminé) : "
                 f"**{len(no_limits)}**.")
    lines += ["", "### Échelles non attestées", ""]
    scales = assembler.get("scales_attested") if isinstance(assembler.get("scales_attested"), list) else []
    if scales:
        for row in scales:
            if isinstance(row, dict):
                mech = row.get("mechanisms") or []
                state_r = row.get("state")
                note = "" if state_r == "attested" else \
                    " — aucun mécanisme émis sur cette échelle pour cette pièce ; ne pas l'inventer."
                lines.append(f"- Échelle `{_md(row.get('scale'))}` : `{_md(state_r)}` "
                             f"({len(mech)} mécanisme(s) cité(s) dans l'assemblage){note}.")
    else:
        lines.append("- Assemblage absent du rapport de traits : échelles non consignées (voir annexe).")
    lines += ["", "### Indépendance des preuves", ""]
    groups = assembler.get("evidence_groups") if isinstance(assembler.get("evidence_groups"), dict) else {}
    counts = assembler.get("counts") if isinstance(assembler.get("counts"), dict) else {}
    if groups:
        for key in ("identical_observed_groups", "shared_note_components",
                    "shared_slice_groups", "shared_overview_readings"):
            sub = groups.get(key)
            n = len(sub) if isinstance(sub, list) else counts.get(key, 0)
            lines.append(f"- `{_md(key)}` : {n} groupe(s) ; les routes co-localisées partagent "
                         "des événements source et ne sont pas des preuves indépendantes "
                         "(consigné dans l'assemblage).")
    else:
        lines.append("- Aucun groupe de preuves consigné dans l'assemblage de ce rapport.")

    # Annex: complete provenance so a human can rebuild each trait's origin.
    lines += ["", "## Annexe — provenance complète des traits", "",
              "Source machine : le JSON de traits (`anamu.doctoral-analysis/1`). "
              "Chaque ligne donne opérateur, version, empreinte et observation source "
              "du trait, pour reconstruire d'où vient chaque trait.", "",
              f"- Dérivation : `{TRAIT_DERIVATION}` ; assemblage : "
              f"`{_md(assembler.get('assembly_version') or 'non consigné')}`.",
              f"- Empreinte du rapport source (provenance) : "
              f"`{_md((report.provenance or {}).get('source_report_fingerprint'))}`.",
              f"- Empreinte d'entrée du rapport : `{report.input_fingerprint}`.",
              f"- Schéma source : `{report.source_schema_version}` "
              f"(état {_state_word(report.source_schema_version_state)}) ; moteur : "
              f"`{report.engine_version}` (état {_state_word(report.engine_version_state)}) ; "
              f"connaissances : `{report.knowledge_source_fingerprint}` "
              f"(état {_state_word(report.knowledge_source_fingerprint_state)}).",
              "", "### Traits", "",
              "| Trait | Source (observation, indice) | Opérateur (version/état) | Claim | Portée | Empreinte d'entrée | Concepts |",
              "|---|---|---|---|---|---|---|"]
    traits_sorted = sorted(report.traits, key=lambda t: (t.source_observation_index if t.source_observation_index is not None else 10**9, t.trait_id))
    shown = traits_sorted if annex_limit is None else traits_sorted[:annex_limit]
    for trait in shown:
        lines.append(
            f"| {_md(trait.trait_id)} | {_md(trait.source_observation_id)} "
            f"(#{_md(trait.source_observation_index)}) | "
            f"{_md(trait.detector or '—')} ({_md(trait.detector_version) if trait.detector_version_state is Availability.AVAILABLE else _state_word(trait.detector_version_state)}) | "
            f"{_md(trait.claim_level) if trait.claim_level_state is Availability.AVAILABLE else _state_word(trait.claim_level_state)} | "
            f"{_md(_scope_text(trait.scope))} | {_md(trait.input_fingerprint) or '—'} | "
            f"{_md(', '.join(str(c) for c in trait.concept_ids) or '—')} |")
    if annex_limit is not None and len(traits_sorted) > len(shown):
        lines.append(f"| … | +{len(traits_sorted) - len(shown)} trait(s) au JSON | | | | | |")
    lines += ["", "### Opérateurs invoqués (assemblage)", ""]
    operators = assembler.get("operators_invoked") if isinstance(assembler.get("operators_invoked"), list) else []
    if operators:
        lines += ["| Détecteur | Version | Statut d'exécution | Observations |", "|---|---|---|---:|"]
        for row in operators:
            if isinstance(row, dict):
                version = row.get("detector_version")
                lines.append(f"| {_md(row.get('detector'))} | "
                             f"{_md(version) if version is not None else _md(row.get('detector_version_state') or '—')} | "
                             f"{_md(row.get('execution_status'))} | {_md(row.get('observation_count'))} |")
    else:
        lines.append("- Aucun assemblage d'opérateurs consigné.")
    lines += ["", "### Traits assemblés (références, aucun fait nouveau)", ""]
    assembled = assembler.get("assembled_traits") if isinstance(assembler.get("assembled_traits"), list) else []
    if assembled:
        for row in assembled[:per_axis_limit]:
            if isinstance(row, dict):
                lines.append(f"- `{_md(row.get('assembled_kind'))}` tick `{_md(row.get('tick'))}` "
                             f"indice(s) {_md(row.get('observation_indices') or row.get('observation_index'))} "
                             f"— {_md(_compact({k: row.get(k) for k in ('status', 'bases', 'center_candidates', 'operator', 'counted_as', 'independence') if row.get(k) is not None}))}.")
        if len(assembled) > per_axis_limit:
            lines.append(f"- … (+{len(assembled) - per_axis_limit} au JSON).")
    else:
        lines.append("- Aucun trait assemblé consigné dans ce rapport.")
    lines += ["", "---",
              "_Rendu généré uniquement depuis les traits du rapport JSON "
              "(`render_markdown`, `anamu.doctoral-analysis/1`). Aucune théorie "
              "musicale n'est ajoutée par le gabarit ; les absences sont déclarées._", ""]
    return "\n".join(lines)


def doctoral_markdown(report: DoctoralAnalysisReport, **kwargs) -> str:
    """Alias for :func:`render_markdown` (doctoral report wording)."""
    return render_markdown(report, **kwargs)
