"""H29 task t_25c379bb: bounded register of concurrent harmonic-proof conflicts.

Native validation, in two parts:

- real engine runs (``analyse``) on MTE-1221 (``meme-touche-fa-diese-sol-bemol``
  MIDI: memory witnesses at tick 9600 absent from the arrival chronology, so
  the register must carry ``memory_target_vs_actual_arrival`` entries citing
  the memory observations) and on CM-212 ``exemple.mid`` (the register must be
  present and explicitly ``no_conflict_observed`` instead of omitted);
- minimal synthetic observations fed directly to ``harmonic_overview``
  (the established pattern of ``h29_motif_overview_execution`` for branches
  no repository MIDI exercises: a competing-centers date, a regional
  destination outside a shared phrase reference, a declared/hierarchy
  arrival disjoint from the literal arrival, a non-concordant memory link,
  and a score-route declared destination without written correspondence).
  These synthetic inputs exercise only the register assembly; they are not
  presented as musical witnesses.

No test suite: this script runs the native synthesis and re-reads the
emitted register, its statuses, bases, observation indices and limits.
Run from the repository root:
``python analysis/validation/h29_conflict_register_execution.py``
On success prints one JSON line per case plus a final summary line
(``status: complete``); on failure names the divergences and exits non-zero.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
ANALYSIS = ROOT / "analysis"
if str(ANALYSIS) not in sys.path:
    sys.path.insert(0, str(ANALYSIS))

from anamu_analysis.engine import analyse
from anamu_analysis.harmonic_overview import harmonic_overview, summarize_overview

FAILURES: list[str] = []


def fail(reason: str) -> None:
    FAILURES.append(reason)


def emit(obj: dict) -> None:
    print(json.dumps(obj, ensure_ascii=False, allow_nan=False, default=str), flush=True)


def check_register_shape(overview: dict, label: str) -> dict:
    reg = overview.get("harmonic_conflict_register")
    if not isinstance(reg, dict):
        fail(f"register_missing:{label}")
        return {}
    conflicts = reg.get("conflicts") or []
    if reg.get("status") not in ("conflicts_observed", "no_conflict_observed"):
        fail(f"register_status:{label}:{reg.get('status')}")
    if bool(conflicts) != (reg.get("status") == "conflicts_observed"):
        fail(f"register_status_count_mismatch:{label}")
    if reg.get("conflict_count") != len(conflicts):
        fail(f"register_count:{label}")
    if reg.get("resolution") != "none_elected_or_fused":
        fail(f"register_resolution:{label}")
    if "not_established" not in str(reg.get("independence")):
        fail(f"register_independence_limit:{label}")
    kind_counts = reg.get("conflict_kind_counts") or {}
    if sum(kind_counts.values()) != len(conflicts):
        fail(f"register_kind_counts_sum:{label}")
    for c in conflicts:
        if c.get("elected_center") is not None or c.get("resolution") != "none_elected_or_fused":
            fail(f"conflict_election:{label}:{c.get('kind')}:{c.get('tick')}")
        if not c.get("proofs") or not c.get("bases") or not c.get("observation_indices"):
            fail(f"conflict_proofs_incomplete:{label}:{c.get('kind')}:{c.get('tick')}")
        if c.get("independence") not in ("not_established", "not_assessed"):
            fail(f"conflict_independence:{label}:{c.get('kind')}:{c.get('tick')}:{c.get('independence')}")
    if not any("conflict register" in text for text in overview.get("limits") or []):
        fail(f"register_limit_missing:{label}")
    # The register is navigation only: it must never alter arrival dates.
    summary = summarize_overview(overview)
    if summary.get("harmonic_conflict_register_status") != reg.get("status"):
        fail(f"summary_register_status:{label}")
    if summary.get("harmonic_conflict_count") != len(conflicts):
        fail(f"summary_register_count:{label}")
    if summary.get("harmonic_conflict_kind_counts") != kind_counts:
        fail(f"summary_register_kind_counts:{label}")
    if len(summary.get("harmonic_conflict_examples") or []) != min(4, len(conflicts)):
        fail(f"summary_register_examples:{label}")
    return reg


def check_native(rel_path: str, expected_kinds: dict) -> dict:
    report = analyse(ROOT / rel_path, "gm1")
    overview = report["harmonic_overviews"][0]
    reg = check_register_shape(overview, rel_path)
    conflicts = reg.get("conflicts") or []
    if (reg.get("conflict_kind_counts") or {}) != expected_kinds:
        fail(f"native_kind_counts:{rel_path}:{reg.get('conflict_kind_counts')}!={expected_kinds}")
    row = {
        "file": rel_path,
        "register_status": reg.get("status"),
        "conflict_count": reg.get("conflict_count"),
        "conflict_kind_counts": reg.get("conflict_kind_counts"),
        "conflicts": [{
            "kind": c["kind"], "tick": c["tick"], "status": c["status"],
            "bases": c["bases"], "observation_indices": c["observation_indices"],
            "independence": c["independence"],
            "proof_statuses": [p.get("status") for p in c["proofs"]],
        } for c in conflicts],
    }
    return row


def obs(kind, detector, observed, candidates=None, span=None):
    return {"kind": kind, "detector": detector, "observed": observed,
            "candidate_interpretations": candidates or [],
            "span_ticks": span or [0, 3840]}


def check_synthetic() -> dict:
    literal = obs("cadential_shape", "cadential_context",
                  {"arrival_tick": 1920, "anchor_span_ticks": [960, 1920]},
                  [{"candidate_tonic_pc": 0, "tonic_modes": ["major"],
                    "relation": "perfect_authentic_criteria_compatible",
                    "dominant_quality": "dominant_quality"}])
    hierarchy = obs("harmonic_phrase_hierarchy", "harmonic_phrase",
                    {"coordinate_system": "midi_ticks", "span_ticks": [0, 3840]},
                    [{"arrivals": [{"id": "arrival:1", "source": "metric_projection",
                                     "target_pc": 7, "modes": ["major"],
                                     "span_ticks": [0, 1920], "candidate_cut_tick": 1920,
                                     "destination": {"onset_tick": 1920}}],
                      "opening_reference_candidates": [{"pc": 0, "mode": "major"}],
                      "closing_reference_candidates": [{"pc": 0, "mode": "major"}],
                      "shared_reference_candidates": [{"pc": 0, "mode": "major"}],
                      "alternatives": [{"policies": ["metric"], "units": [{}, {}],
                                        "internal_boundaries": [{"tick": 1920}]}]}],
                    span=[0, 3840])
    region = obs("tonal_installation_comparison", "tonal",
                 {"reference_center": {"pc": 0, "mode": "major"},
                  "destination_center": {"pc": 7, "mode": "major"},
                  "reference_arrival": {"tick": 0},
                  "destination_arrivals": [{"tick": 1920}],
                  "destination_support_span_ticks": [1920, 3840],
                  "continuation_evidence": "single_target_unresolved"})
    memory = obs("memory_harmonic_destination", "memory_context",
                 {"query_tick": 960, "context_groups": 2, "dominant_root_pc": 7,
                  "expected_target_pc": 0, "current": {"keys": [55, 62, 65, 71]},
                  "scopes": [{"scope": "long", "candidates": [{"witnesses": [
                      {"status": "same_seventh_root",
                       "destination": {"tick": 1920, "keys": [48, 55, 63, 72]},
                       "relation": {"arrival_modes": ["minor"],
                                    "major_key_deceptive_compatible": False}}]}]}],
                  "retrospective_actual": {
                      "destination": {"tick": 1920, "keys": [50, 55, 62, 65]},
                      "relation": {"arrival_modes": [],
                                   "major_key_deceptive_compatible": True}}})
    overview = harmonic_overview([literal, hierarchy, region, memory], 3840, 480)
    reg = check_register_shape(overview, "synthetic_midi")
    by_kind = {c["kind"]: c for c in reg.get("conflicts") or []}
    expected_kinds = {
        "competing_centers_same_date": 1,
        "regional_destination_vs_shared_phrase_reference": 1,
        "declared_head_vs_literal_arrival": 1,
        "memory_target_vs_actual_arrival": 2,
    }
    if (reg.get("conflict_kind_counts") or {}) != expected_kinds:
        fail(f"synthetic_kind_counts:{reg.get('conflict_kind_counts')}!={expected_kinds}")
    competing = by_kind.get("competing_centers_same_date") or {}
    comp_proofs = {tuple(sorted(p["bases"])): p for p in competing.get("proofs") or []}
    if set(competing.get("bases") or []) != {"literal_cadential_shape", "hierarchy:metric_projection"}:
        fail(f"synthetic_competing_bases:{competing.get('bases')}")
    if competing.get("observation_indices") != [0, 1]:
        fail(f"synthetic_competing_observations:{competing.get('observation_indices')}")
    if competing.get("tick") != 1920 or competing.get("independence") != "not_established":
        fail(f"synthetic_competing_tick_independence:{competing.get('tick')}:{competing.get('independence')}")
    if ("literal_cadential_shape",) not in comp_proofs or ("hierarchy:metric_projection",) not in comp_proofs:
        fail("synthetic_competing_per_center_bases")
    regional = by_kind.get("regional_destination_vs_shared_phrase_reference") or {}
    if [p.get("status") for p in regional.get("proofs") or []] != [
            "regional_destination_candidate", "shared_reference_candidate"]:
        fail(f"synthetic_regional_proof_statuses:{regional.get('proofs')}")
    declared_vs_literal = by_kind.get("declared_head_vs_literal_arrival") or {}
    if declared_vs_literal.get("independence") != "not_established":
        fail("synthetic_declared_vs_literal_independence")
    memory_entries = [c for c in reg.get("conflicts") or []
                      if c["kind"] == "memory_target_vs_actual_arrival"]
    if any(c["status"] != "same_target_other_mode" for c in memory_entries):
        fail(f"synthetic_memory_statuses:{[c['status'] for c in memory_entries]}")
    if any(p["proofs"][0].get("expected_target_pc") != 0 for p in memory_entries):
        fail("synthetic_memory_expected_target")
    if any(c["independence"] != "not_established" for c in memory_entries):
        fail("synthetic_memory_independence")

    # Score route: declared destination without written correspondence.
    # The co-located metric destination produces no entry (agreement side).
    written_region = obs("written_tonal_installation_comparison", "score",
                         {"reference_center": {"pc": 0, "mode": "major"},
                          "destination_center": {"pc": 7, "mode": "major"},
                          "reference_arrival": {"tick": 0},
                          "destination_arrivals": [{"tick": 1920}],
                          "destination_support_span_ticks": [1920, 3840],
                          "continuation_evidence": "single_target_unresolved"})
    declared = obs("declared_harmonic_hierarchy", "score",
                   {"coordinate_system": "score_ticks"},
                   [{"tonal_region_comparison": {
                       "region_count": 1,
                       "symbol_accompaniment_convergence":
                           "not_established_no_explicit_accompaniment_in_source",
                       "accompaniment_status": "no_explicit_accompaniment_established",
                       "policies": [
                           {"policy": "harmonic_only", "promoted": True, "destinations": [
                               {"status": "without_correspondence",
                                "reason": "same_target_mode_region_without_temporal_overlap_for_both_declarations",
                                "target_pc": 2, "mode": "major",
                                "head_quality": "major_quality",
                                "head_span_ticks": [960, 1920],
                                "without_correspondence_is_refutation": False,
                                "regional_links": []}]},
                           {"policy": "metric", "promoted": False, "destinations": [
                               {"status": "co_located_candidate_not_same_support",
                                "reason": None, "target_pc": 7, "mode": "major",
                                "head_quality": "major_quality",
                                "head_span_ticks": [1920, 2880],
                                "without_correspondence_is_refutation": False,
                                "regional_links": [{"region_index": 0}]}]}]}}])
    score_overview = harmonic_overview([written_region, declared], 3840, 480, "score_ticks")
    score_reg = check_register_shape(score_overview, "synthetic_score")
    if (score_reg.get("conflict_kind_counts") or {}) != {
            "declared_head_without_literal_regional_correspondence": 1}:
        fail(f"synthetic_score_kind_counts:{score_reg.get('conflict_kind_counts')}")
    entry = (score_reg.get("conflicts") or [{}])[0]
    head = (entry.get("proofs") or [{}])[0]
    if head.get("status") != "without_correspondence" or head.get("policy") != "harmonic_only":
        fail(f"synthetic_score_declared_proof:{head}")
    if head.get("without_correspondence_is_refutation") is not False:
        fail("synthetic_score_without_is_refutation_upgraded")
    literal_side = (entry.get("proofs") or [{}, {}])[1]
    if literal_side.get("convergence") != "not_established_no_explicit_accompaniment_in_source":
        fail(f"synthetic_score_literal_side:{literal_side}")

    # Empty synthesis: the register is present and declares no conflict.
    empty = harmonic_overview([], 4800, 480)
    empty_reg = check_register_shape(empty, "synthetic_empty")
    if empty_reg.get("status") != "no_conflict_observed" or empty_reg.get("conflicts") != []:
        fail(f"synthetic_empty_register:{empty_reg}")
    return {
        "synthetic_midi": {"register_status": reg.get("status"),
                           "conflict_kind_counts": reg.get("conflict_kind_counts")},
        "synthetic_score": {"register_status": score_reg.get("status"),
                            "conflict_kind_counts": score_reg.get("conflict_kind_counts")},
        "synthetic_empty": {"register_status": empty_reg.get("status"),
                            "conflict_count": empty_reg.get("conflict_count")},
        "competing_bases": competing.get("bases"),
        "competing_observation_indices": competing.get("observation_indices"),
    }


def main() -> int:
    rows = []
    # CM-212 exemple: rich-enough native run, no observable conflict under
    # the bounded definitions (no competing date, no non-concordant memory
    # link, no regional destination outside a shared reference set).
    rows.append(check_native("docs/courses/berklee/CM-212/exemple.mid", {}))
    # MTE-1221: two memory queries (context 2 and 4) whose historical
    # witness tick 9600 is absent from the arrival chronology.
    rows.append(check_native(
        "docs/courses/udem/MTE-1221/meme-touche-fa-diese-sol-bemol.mid",
        {"memory_target_vs_actual_arrival": 2}))
    for row in rows:
        emit(row)
    synthetic = check_synthetic()
    emit(synthetic)

    ok = not FAILURES
    emit({
        "h29_conflict_register": {
            "status": "complete" if ok else "echec",
            "promoted_status": bool(ok),
            "files": [r["file"] for r in rows],
            "synthetic": synthetic,
            "failures": FAILURES,
            "limits": [
                "The register is navigational co-location only: every entry cites "
                "source observation indices, bases, ticks and proof statuses; no "
                "center is elected, no proof is fused, and the metric policy is "
                "never promoted.",
                "Independence is declared not_established when source spans overlap "
                "or one observation serves both sides, and not_assessed otherwise; "
                "co-location alone never establishes independence.",
                "A regional destination outside a partition's shared reference set "
                "is an observable set disagreement to inspect, not a refutation: "
                "the shared set is an opening/closing intersection, not a global tonic.",
                "A declared destination without correspondence keeps its source "
                "status and reason, with without_correspondence_is_refutation "
                "preserved false; absence of explicit accompaniment stays a source limit.",
                "Branches no repository MIDI exercises (competing-centers date, "
                "regional/shared-set disagreement, disjoint declared-vs-literal "
                "arrival, score-route declared non-correspondence) are exercised "
                "on minimal synthetic observations fed to harmonic_overview, "
                "labelled as such and not presented as musical witnesses; the "
                "repository exemple scan found no competing_targets date.",
                "Validation is a native run (analyse / harmonic_overview) on real "
                "MIDI plus labelled synthetic overview inputs, not a test suite.",
            ],
        }
    })
    if not ok:
        print("H29 conflict-register validation FAILED: " + "; ".join(FAILURES), file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
