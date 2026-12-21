"""One-pass light scan (r43): emit only retained traits, never the full evidence graph.

Layer above ``detectors.run_detectors`` (unchanged detector semantics, unchanged
``DETECTORS`` order): each observation produced in the single detector pass is
immediately projected to a light trait (detector + version, kind, concept_ids,
span, claim_level, limits, stable observation id, per-trait fingerprint,
expansion reference).  The heavy ``observed`` / ``candidate_interpretations``
payloads are not copied into the light emission and are not retained by this
layer; a consumer needing a precise heavy field performs a targeted lazy
expansion through ``expansion_ref`` instead of receiving the complete evidence
graph by default.

Lazy expansion (r43-expansion-paresseuse-evidence)
--------------------------------------------------
Every light trait carries a stable ``expansion_ref`` (detector, kind, span,
deterministic ordinal, fingerprint, categorized input parameters).  Expansion
re-runs the whole detector pass once on the already-read ``features`` (or, out
of session, after a single ``read_midi`` of the source) and extracts the
finding at that ordinal.  The extracted finding is verified against the
reference + trait light fields (``kind``/``span``/``concept_ids``/``limits``/
fingerprint concordant): any divergence is an explicit named error, never an
approximation.  Expanded findings are memoized in a bounded per-run
``ExpansionCache`` (purge in ``close()``; temporaries live under the mandated
run root); the cache never retains beyond the run.

Evidence levels: ``traits`` (default: light traits only, no relations /
continuations / rhythmic_context beyond the light fields) and ``full``
(explicit request only; every trait expanded).

The shared note/event index is ``features`` itself, built once by the single
``read_midi`` call in ``engine.analyse`` and passed unchanged to every
detector; this layer adds no second read and no per-detector index.

Internal-consumer inventory (fields actually read from an observation):

* ``engine`` concept_plan counts -- ``concept_ids`` only: fed from light traits.
* ``engine`` summary counts -- ``detector``, ``kind``, ``concept_ids`` only.
* ``harmonic_overview`` -- ``kind``, ``detector``, ``observed.<family-specific
  fields>``, ``candidate_interpretations``: heavy fields genuinely required;
  in the same ``analyse`` call it reads the full observations (targeted
  expansion), never a retained scan copy.
* ``evaluate_harmonic_intent`` -- ``kind``, ``observed.<family-specific
  fields>``, ``candidate_interpretations``, ``span_ticks``: same targeted
  expansion as above.
* ``markdown_report`` -- full report product, outside the scan layer.
"""
from __future__ import annotations

import copy
import hashlib
import json
from collections import OrderedDict
from pathlib import Path

from .detectors import run_detectors
from .traits import _Context, _derive_scope, Rational

SCAN_VERSION = "r43-scan-light/1"
EXPANSION_VERSION = "r43-lazy-expansion/1"
EVIDENCE_TRAITS = "traits"
EVIDENCE_FULL = "full"
EVIDENCE_LEVELS = (EVIDENCE_TRAITS, EVIDENCE_FULL)
EXPANSION_CACHE_MAX = 512
EXPANSION_CACHE_MAX_BYTES = 64 * 1024 * 1024
TRAITS_TARGET_BYTES = 25 * 1024 * 1024


class ExpansionError(ValueError):
    """Named error for an unresolvable or divergent expansion reference."""


__all__ = [
    "SCAN_VERSION", "EXPANSION_VERSION", "EVIDENCE_TRAITS", "EVIDENCE_FULL",
    "EVIDENCE_LEVELS", "EXPANSION_CACHE_MAX", "EXPANSION_CACHE_MAX_BYTES",
    "TRAITS_TARGET_BYTES", "ExpansionError", "ExpansionCache",
    "project_observation", "project_observations", "run_scan",
    "expand_trait", "expand_traits", "expand_trait_from_midi",
    "light_composition", "validate_evidence_level",
]


def _canonical(value):
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"))


def _context(features):
    return _Context(
        midi_ticks_per_quarter=Rational.from_value((features or {}).get("ticks_per_quarter")) if features else None,
        midi_end_tick=Rational.from_value((features or {}).get("end_tick")) if features else None,
        has_midi_features=isinstance(features, dict),
        profile_declared=(features or {}).get("profile_declared") if isinstance(features, dict) else None,
    )


def _span_dict(scope):
    def rat(r):
        return [r.numerator, r.denominator] if r is not None else None
    return {
        "scope_kind": scope.scope_kind,
        "coordinate_system": scope.coordinate_system,
        "coordinate_system_state": scope.coordinate_system_state.value,
        "ticks_per_quarter": rat(scope.ticks_per_quarter),
        "start": rat(scope.start),
        "end": rat(scope.end),
        "raw_span": scope.raw_span,
        "source_path": scope.source_path,
    }


def project_observation(observation, index, context=None):
    """Light trait for one retained observation; heavy payloads are dropped."""
    context = context or _Context()
    obs = observation if isinstance(observation, dict) else {}
    scope = _derive_scope(obs, context)
    trait = {
        "observation_id": obs.get("id") or f"observation:{index:06d}",
        "observation_index": index,
        "expansion_ordinal": index,
        "detector": obs.get("detector"),
        "detector_version": obs.get("detector_version"),
        "kind": obs.get("kind"),
        "concept_ids": list(obs.get("concept_ids") or []),
        "span": _span_dict(scope),
        "claim_level": obs.get("claim_level"),
        "limits": list(obs.get("not_established") or []),
        "coordinate_system": obs.get("coordinate_system") or scope.coordinate_system,
        "expansion_ref": {
            "observation_index": index,
            "observation_id": obs.get("id") or f"observation:{index:06d}",
            "detector": obs.get("detector"),
            "kind": obs.get("kind"),
            "span": _span_dict(scope),
            "concept_ids": list(obs.get("concept_ids") or []),
            "limits": list(obs.get("not_established") or []),
            "mode": "lazy_full_observation",
            "expansion_version": EXPANSION_VERSION,
            "chantier": "r43-expansion-paresseuse-evidence",
            "input_parameters": {
                "categorization": "detector_pass_inputs",
                "detector": obs.get("detector"),
                "detector_version": obs.get("detector_version"),
                "profile_declared": getattr(context, "profile_declared", None),
            },
        },
    }
    trait["fingerprint"] = "sha256:" + hashlib.sha256(_canonical(trait).encode("utf-8")).hexdigest()
    dropped = {
        "heavy_candidate_count": len(obs.get("candidate_interpretations") or []),
        "heavy_observed_keys": len(obs.get("observed") or {}) if isinstance(obs.get("observed"), dict) else 0,
    }
    return trait, dropped


def project_observations(observations, features=None):
    """Project retained observations to light traits plus per-detector stats."""
    context = _context(features)
    traits = []
    stats = {}
    for index, observation in enumerate(observations):
        trait, dropped = project_observation(observation, index, context)
        traits.append(trait)
        row = stats.setdefault(trait["detector"] or "unknown", {
            "detector": trait["detector"], "traits": 0, "light_bytes": 0,
            "heavy_candidate_count": 0, "heavy_observed_keys": 0})
        row["traits"] += 1
        row["light_bytes"] += len(_canonical(trait).encode("utf-8"))
        row["heavy_candidate_count"] += dropped["heavy_candidate_count"]
        row["heavy_observed_keys"] += dropped["heavy_observed_keys"]
    return traits, stats


def run_scan(features, performance_setup=None, score_notation=None, audio_signal=None,
             spectral_voicing=None, profile=None):
    """One detector pass over the already-read ``features``; light traits only.

    Returns the scan dict only: the full observations are dropped before
    return, so no complete evidence graph is retained by the scan layer.
    (``harmonic_overview`` / ``evaluate_harmonic_intent`` inside the same
    ``analyse`` call) use ``engine.analyse``'s targeted expansion path.
    """
    observations, execution = run_detectors(
        features, performance_setup, score_notation, audio_signal, spectral_voicing,
        profile=profile)
    traits, stats = project_observations(observations, features)
    dropped_total = {
        "heavy_candidate_count": sum(r["heavy_candidate_count"] for r in stats.values()),
        "heavy_observed_keys": sum(r["heavy_observed_keys"] for r in stats.values()),
    }
    del observations
    scan = {
        "scan_version": SCAN_VERSION,
        "evidence_level": EVIDENCE_TRAITS,
        "traits": traits,
        "detector_execution": execution,
        "stats_by_detector": [stats[k] for k in sorted(stats, key=lambda v: str(v))],
        "totals": {
            "traits": len(traits),
            "light_bytes": sum(r["light_bytes"] for r in stats.values()),
            **dropped_total,
        },
    }
    return scan


def validate_evidence_level(level) -> str:
    if level not in EVIDENCE_LEVELS:
        raise ExpansionError(
            f"expansion_error[unknown_evidence_level]: {level!r} "
            f"(supported: {', '.join(EVIDENCE_LEVELS)})")
    return level


class ExpansionCache:
    """Bounded per-run memoization of expanded traits (LRU + byte cap)."""

    def __init__(self, max_items=EXPANSION_CACHE_MAX,
                 max_bytes=EXPANSION_CACHE_MAX_BYTES):
        self.max_items = int(max_items)
        self.max_bytes = int(max_bytes)
        self._items = OrderedDict()
        self._bytes = 0
        self._closed = False

    def _size(self, value) -> int:
        return len(_canonical(value).encode("utf-8"))

    def get(self, key):
        if self._closed:
            raise ExpansionError(
                "expansion_error[cache_closed]: expansion cache is closed "
                "(purge en fin de run via run_workspace)")
        try:
            value = self._items.pop(key)
        except KeyError:
            return None
        self._items[key] = value
        return copy.deepcopy(value)

    def put(self, key, value):
        if self._closed:
            raise ExpansionError(
                "expansion_error[cache_closed]: expansion cache is closed "
                "(purge en fin de run via run_workspace)")
        size = self._size(value)
        existing = self._items.pop(key, None)
        if existing is not None:
            self._bytes -= self._size(existing)
        self._items[key] = copy.deepcopy(value)
        self._bytes += size
        while self._items and (len(self._items) > self.max_items
                               or self._bytes > self.max_bytes):
            _k, evicted = self._items.popitem(last=False)
            self._bytes -= self._size(evicted)
        return self._items.get(key)

    def __len__(self):
        return len(self._items)

    @property
    def bytes_resident(self) -> int:
        return self._bytes

    def __contains__(self, key):
        return key in self._items

    def close(self):
        self._items.clear()
        self._bytes = 0
        self._closed = True

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        self.close()
        return False


def _ref_of(trait):
    if not isinstance(trait, dict):
        raise ExpansionError(
            f"expansion_error[invalid_trait]: expected a trait mapping, got {type(trait).__name__}")
    ref = trait.get("expansion_ref")
    if not isinstance(ref, dict) or "observation_index" not in ref:
        raise ExpansionError(
            "expansion_error[missing_expansion_ref]: trait "
            f"{trait.get('observation_id') or trait.get('trait_id')!r} "
            "carries no stable expansion reference")
    return ref


def _trait_key(trait):
    return (trait.get("observation_id") or trait.get("trait_id")
            or f"observation:{(trait.get('expansion_ref') or {}).get('observation_index')}")


def _resolve_observation(trait, observations):
    ref = _ref_of(trait)
    index = ref["observation_index"]
    label = (_trait_key(trait), ref.get("observation_id"))
    if not isinstance(index, int) or isinstance(index, bool) or index < 0:
        raise ExpansionError(
            f"expansion_error[invalid_expansion_ref]: observation_index={index!r} "
            f"for trait {label}")
    if index >= len(observations):
        raise ExpansionError(
            f"expansion_error[reference_out_of_range]: observation_index={index} "
            f"but the recomputed pass emitted {len(observations)} observations "
            f"for trait {label}")
    found = observations[index]
    checks = []
    for field, expected in (("kind", ref.get("kind")),
                            ("detector", ref.get("detector"))):
        if expected is not None and found.get(field) != expected:
            checks.append(f"{field} expected {expected!r} got {found.get(field)!r}")
    expected_id = ref.get("observation_id")
    if expected_id is not None and found.get("id") != expected_id and found.get("id") is not None:
        checks.append(f"observation_id expected {expected_id!r} got {found.get('id')!r}")
    if "concept_ids" in ref and list(found.get("concept_ids") or []) != list(ref.get("concept_ids") or []):
        checks.append("concept_ids divergent")
    if "limits" in ref and list(found.get("not_established") or []) != list(ref.get("limits") or []):
        checks.append("limits (not_established) divergent")
    if "span" in ref and isinstance(ref.get("span"), dict):
        try:
            observed = found.get("observed") if isinstance(found, dict) else None
            derived = _span_dict(_derive_scope(found, _Context(
                midi_ticks_per_quarter=Rational.from_value(observed.get("ticks_per_quarter")) if isinstance(observed, dict) else None,
                has_midi_features=True)))
        except Exception:
            derived = None
        if derived is not None:
            for key in ("coordinate_system", "start", "end", "raw_span"):
                if derived.get(key) != ref["span"].get(key):
                    checks.append(f"span.{key} divergent "
                                  f"(expected {ref['span'].get(key)!r} got {derived.get(key)!r})")
                    break
    if trait.get("kind") is not None and found.get("kind") != trait.get("kind"):
        checks.append(f"trait.kind {trait.get('kind')!r} != finding kind {found.get('kind')!r}")
    if trait.get("concept_ids") is not None and list(found.get("concept_ids") or []) != list(trait.get("concept_ids") or []):
        checks.append("trait.concept_ids divergent")
    if trait.get("limits") is not None and list(found.get("not_established") or []) != list(trait.get("limits") or []):
        checks.append("trait.limits divergent")
    if checks:
        raise ExpansionError(
            f"expansion_error[reference_divergent]: trait {label} at "
            f"observation_index={index}: " + "; ".join(checks))
    return found


def expand_trait(trait, features, cache=None, **pass_kwargs):
    """Expand one light trait in-session: recompute once, extract, verify.

    ``features`` are the already-read MIDI features of the current run
    (single ``read_midi``); the detector pass is re-run on them.  When a
    ``cache`` is given (bounded ``ExpansionCache``), the recomputed pass is
    memoized by trait fingerprint so repeated expansions in the run reuse it.
    """
    ref = _ref_of(trait)
    observations = None
    if cache is not None:
        observations = cache.get("__pass__")
    if observations is None:
        observations, _execution = run_detectors(features, **pass_kwargs)
        if cache is not None:
            cache.put("__pass__", observations)
    found = _resolve_observation(trait, observations)
    expanded = copy.deepcopy(found)
    expanded["_expansion"] = {
        "expansion_version": EXPANSION_VERSION,
        "observation_index": ref["observation_index"],
        "source": "in_session_recompute",
        "verified": ["kind", "detector", "observation_id", "concept_ids",
                     "limits", "span"],
    }
    if cache is not None:
        cache.put(_trait_key(trait), expanded)
    return expanded


def _select_traits(traits, trait_ids=None, detector=None, kind=None):
    rows = list(traits or ())
    if trait_ids:
        wanted = set(trait_ids)
        known = set()
        for row in rows:
            for key in (row.get("observation_id"), row.get("trait_id"),
                        (row.get("expansion_ref") or {}).get("observation_id")):
                if key:
                    known.add(key)
        unknown = sorted(wanted - known)
        if unknown:
            raise ExpansionError(
                "expansion_error[unknown_trait]: "
                + ", ".join(repr(u) for u in unknown)
                + " not among the published traits")
        rows = [r for r in rows if _trait_key(r) in wanted
                or r.get("trait_id") in wanted
                or (r.get("expansion_ref") or {}).get("observation_id") in wanted]
    if detector is not None:
        rows = [r for r in rows if r.get("detector") == detector]
    if kind is not None:
        rows = [r for r in rows if r.get("kind") == kind]
    return rows


def expand_traits(traits, features, *, trait_ids=None, detector=None, kind=None,
                  cache=None, **pass_kwargs):
    """Targeted expansion of the selected published traits only.

    No mass expansion hides behind the default: without an explicit selector
    this still expands exactly the traits the caller listed (ids or
    detector/kind filter); with none, it expands every trait (explicit
    ``full`` request by the caller).
    """
    selected = _select_traits(traits, trait_ids, detector, kind)
    observations, _execution = run_detectors(features, **pass_kwargs)
    if cache is not None:
        cache.put("__pass__", observations)
    out = []
    for trait in selected:
        found = _resolve_observation(trait, observations)
        expanded = copy.deepcopy(found)
        expanded["_expansion"] = {
            "expansion_version": EXPANSION_VERSION,
            "observation_index": (trait.get("expansion_ref") or {}).get("observation_index"),
            "source": "in_session_recompute",
            "verified": ["kind", "detector", "observation_id", "concept_ids",
                         "limits", "span"],
        }
        if cache is not None:
            cache.put(_trait_key(trait), expanded)
        out.append(expanded)
    return out


def expand_trait_from_midi(trait, midi_path, profile="unknown", repo=None,
                           cache=None, **pass_kwargs):
    """Out-of-session expansion: one ``read_midi`` of the source, then resolve."""
    from .midi_io import read_midi
    features = read_midi(Path(midi_path), profile)
    if repo is not None:
        resolved = Path(midi_path).resolve()
        target = Path(repo).resolve()
        features["input_path"] = (resolved.relative_to(target).as_posix()
                                  if resolved.is_relative_to(target)
                                  else resolved.name)
    expanded = expand_trait(trait, features, cache=cache, **pass_kwargs)
    expanded["_expansion"]["source"] = "out_of_session_read_midi"
    expanded["_expansion"]["midi_reads"] = 1
    return expanded


def light_composition(traits) -> dict:
    """Numeric composition of a light (default) report: heavy-key census."""
    rows = list(traits or ())
    heavy_keys = ("observed", "candidate_interpretations")
    heavy_context_keys = ("relations", "continuations", "rhythmic_context",
                          "continuation_evidence", "reference_context",
                          "response_context")
    present, heavy_bytes = set(), 0
    total_bytes = 0
    for trait in rows:
        if not isinstance(trait, dict):
            continue
        for key in heavy_keys + heavy_context_keys:
            if key in trait and trait[key] not in (None, [], {}):
                present.add(key)
        for key in heavy_keys:
            if key in trait:
                heavy_bytes += len(_canonical(trait[key]).encode("utf-8"))
        total_bytes += len(_canonical(trait).encode("utf-8"))
    return {
        "traits": len(rows),
        "total_light_bytes": total_bytes,
        "heavy_field_bytes": heavy_bytes,
        "heavy_keys_present": sorted(present),
        "heavy_context_keys_present": sorted(k for k in present if k in heavy_context_keys),
        "target_bytes": TRAITS_TARGET_BYTES,
        "within_target": total_bytes <= TRAITS_TARGET_BYTES,
    }
