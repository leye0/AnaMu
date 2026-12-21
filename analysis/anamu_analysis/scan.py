"""One-pass light scan (r43): emit only retained traits, never the full evidence graph.

Layer above ``detectors.run_detectors`` (unchanged detector semantics, unchanged
``DETECTORS`` order): each observation produced in the single detector pass is
immediately projected to a light trait (detector + version, kind, concept_ids,
span, claim_level, limits, stable observation id, per-trait fingerprint,
expansion reference).  The heavy ``observed`` / ``candidate_interpretations``
payloads are not copied into the light emission and are not retained by this
layer; a consumer needing a precise heavy field performs a targeted lazy
expansion through ``expansion_ref`` (next r43 chantier) instead of receiving
the complete evidence graph by default.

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

The shared note/event index is ``features`` itself, built once by the single
``read_midi`` call in ``engine.analyse`` and passed unchanged to every
detector; this layer adds no second read and no per-detector index.
"""
from __future__ import annotations

import hashlib
import json

from .detectors import run_detectors
from .traits import _Context, _derive_scope, Rational

SCAN_VERSION = "r43-scan-light/1"

__all__ = ["SCAN_VERSION", "project_observation", "project_observations", "run_scan"]


def _canonical(value):
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"))


def _context(features):
    return _Context(
        midi_ticks_per_quarter=Rational.from_value((features or {}).get("ticks_per_quarter")) if features else None,
        midi_end_tick=Rational.from_value((features or {}).get("end_tick")) if features else None,
        has_midi_features=isinstance(features, dict),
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
            "mode": "lazy_full_observation",
            "chantier": "r43-expansion-paresseuse-evidence",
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
