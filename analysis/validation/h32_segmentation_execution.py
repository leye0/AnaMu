"""H32: candidate USH partitions assembled from functional-unit candidates.

Read-only over the existing pedagogical MIDI files. Each file is checked
against its git blob SHA-1 before the native engine runs. The script fails
with a named reason (non-zero exit, ``status: echec`` and no promoted
status) if a blob differs, if an expected partition is missing, if a
partition silently merges overlapping units, if any output promotes
phrase / global segmentation / modulation / closure beyond
``not_established``, or if observed degrees, substitution slots and local
arrivals are collapsed into one another.

Witnesses (native ``functional_units`` kernel on ordinary coattack anchors,
the new ``ush_candidate_partitions`` assembly, plus the native
``jazz_voicing_context`` detector exposure):

- HR-112 (``docs/courses/berklee/HR-112/exemple.mid``): the C-major unit
  [0..2], the too-wide D-minor unit [0..4] and the second C-major unit
  [2..6] overlap/nest, so exactly two maximal concurrent partitions are
  produced, units [0, 2] and [1]. The wide partition leaves anchors 5-6
  uncovered after its last unit; the nested C-major unit competing inside
  the wide D-minor segment is recorded, never absorbed. The C-major local
  arrival (1 -> 2) carried by the wide unit stays a nested local arrival,
  distinct from its observed degrees.
- CM-211 (``docs/courses/berklee/CM-211/six-quartes-trois-fonctions.mid``):
  all seven units are disjoint or share one boundary anchor (4, 13, 22,
  24), so one maximal partition assembles them all, with anchors 16-17
  uncovered between units and beyond-horizon ruptures on the edges
  17 -> 18 (uncovered zone) and 8 -> 9 (between units 1 and 2, PPQ 480,
  horizon four quarters = 1920 ticks).
- Extracted-anchor counter-case (real CM-211 anchors 0..8 and 18..22 fed
  through the native kernel as a subset, not a new MIDI piece): the single
  partition covers every subset anchor, yet the transition between units
  1 and 2 crosses a 21120-tick jump beyond the horizon and is flagged as
  a temporal rupture with no uncovered anchor.

This script is not a test suite. It only runs the native engine on the
verified witnesses and asserts the historical invariants. Run from the
repository root: ``python analysis/validation/h32_segmentation_execution.py``.
On success it prints one JSON line per witness plus a final summary line
with ``status: complete``; on failure it prints the named failures and
exits non-zero without any promoted status.
"""
from __future__ import annotations

import copy
import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
ANALYSIS = ROOT / "analysis"
if str(ANALYSIS) not in sys.path:
    sys.path.insert(0, str(ANALYSIS))

from anamu_analysis.midi_io import read_midi
from anamu_analysis.detectors import jazz_voicing_context
from anamu_analysis.harmonic_paths import harmonic_paths
from anamu_analysis.functional_units import functional_units
from anamu_analysis.ush_segmentation import ush_candidate_partitions

FAILURES: list[str] = []

HR112 = "docs/courses/berklee/HR-112/exemple.mid"
HR112_BLOB = "d4f4ce1055ef66ef67c9257e08d7284de273464b"
CM211 = "docs/courses/berklee/CM-211/six-quartes-trois-fonctions.mid"
CM211_BLOB = "903eba91fc5867c8d6389a128cdbb040e8fef521"


def fail(reason: str) -> None:
    FAILURES.append(reason)


def emit(obj: dict) -> None:
    print(json.dumps(obj, ensure_ascii=False, allow_nan=False, default=str), flush=True)


def blob_sha(raw: bytes) -> str:
    return hashlib.sha1(b"blob " + str(len(raw)).encode() + b"\0" + raw).hexdigest()


def verify_blob(rel_path: str, expected_sha: str) -> bool:
    raw = (ROOT / rel_path).read_bytes()
    actual = blob_sha(raw)
    if actual != expected_sha:
        fail(f"blob_mismatch:{rel_path}:{actual}!={expected_sha}")
        return False
    return True


def attack_count(features: dict) -> int:
    return len([n for n in features["notes"]
                if n["channel"] != 9 and n["release_tick"] is not None
                and n["release_tick"] > n["onset_tick"]])


def check_candidate_only(rel_path: str, report: dict) -> None:
    if report.get("status") != "observed":
        fail(f"ush_report_status:{rel_path}:{report.get('status')}")
    if report.get("partition_status") != "candidate":
        fail(f"ush_partition_status_not_candidate:{rel_path}")
    for field in ("phrase_boundary", "global_segmentation", "modulation", "closure"):
        if report.get(field) != "not_established":
            fail(f"ush_report_{field}_promoted:{rel_path}:{report.get(field)!r}")
    for p in report.get("partitions") or []:
        if p.get("status") != "candidate":
            fail(f"ush_partition_status_not_candidate:{rel_path}:p{p.get('partition_index')}")
        for field in ("phrase_boundary", "global_segmentation", "modulation", "closure"):
            if p.get(field) != "not_established":
                fail(f"ush_partition_{field}_promoted:{rel_path}:p{p.get('partition_index')}")
        for seg in p.get("segments") or []:
            if seg.get("status") != "candidate":
                fail(f"ush_segment_status_not_candidate:{rel_path}:u{seg.get('unit_index')}")
            for field in ("phrase_boundary", "global_segmentation", "closure"):
                if seg.get(field) != "not_established":
                    fail(f"ush_segment_{field}_promoted:{rel_path}:u{seg.get('unit_index')}")
        horizon = report.get("anchor_count")
        covered = set(p.get("covered_anchor_indices") or [])
        uncovered = set(p.get("uncovered_anchor_indices") or [])
        if horizon is not None and covered | uncovered != set(range(horizon)):
            fail(f"ush_coverage_not_anchor_horizon:{rel_path}:p{p.get('partition_index')}")
        if covered & uncovered:
            fail(f"ush_coverage_overlap:{rel_path}:p{p.get('partition_index')}")
        zoned = [a for z in p.get("uncovered_anchor_zones") or [] for a in z["anchor_indices"]]
        if sorted(zoned) != sorted(uncovered):
            fail(f"ush_uncovered_zones_mismatch:{rel_path}:p{p.get('partition_index')}")


def segment(report: dict, partition_index: int, unit_index: int) -> dict:
    for seg in report["partitions"][partition_index]["segments"]:
        if seg["unit_index"] == unit_index:
            return seg
    fail(f"segment_missing:p{partition_index}:u{unit_index}")
    return {}


def obs_at(seg: dict, anchor_index: int):
    return next((r["observed_degree_options"] for r in
                 seg.get("observed_degree_options_per_anchor") or []
                 if r["anchor_index"] == anchor_index), None)


def slots_at(seg: dict, anchor_index: int):
    return next((r["substitution_slot_options"] for r in
                 seg.get("substitution_slot_options_per_anchor") or []
                 if r["anchor_index"] == anchor_index), None)


def run_hr112() -> dict:
    rel = HR112
    if not verify_blob(rel, HR112_BLOB):
        return {"file": rel, "status": "echec", "reason": f"blob_mismatch:{rel}"}
    features = read_midi(ROOT / rel, "gm1")
    attacks = attack_count(features)
    if attacks != 35:
        fail(f"hr112_attack_count:{attacks}!=35")
    anchors = harmonic_paths(features)["anchors"]
    if len(anchors) != 7:
        fail(f"hr112_anchor_count:{len(anchors)}!=7")
    units = functional_units(anchors, features["ticks_per_quarter"])
    if units.get("status") != "observed" or len(units["relations"]) != 3:
        fail(f"hr112_units:{units.get('status')}:{len(units.get('relations') or [])}")
    before = copy.deepcopy(units)
    report = ush_candidate_partitions(units, anchors=anchors,
                                      ppq=features["ticks_per_quarter"])
    if units != before:
        fail("hr112_ush_input_mutated")
    check_candidate_only(rel, report)
    if report.get("enumeration_status") != "complete":
        fail(f"hr112_enumeration:{report.get('enumeration_status')}")
    chains = [p["unit_indices"] for p in report["partitions"]]
    if chains != [[0, 2], [1]]:
        fail(f"hr112_partition_chains:{chains}!=[[0, 2], [1]]")
    # Concurrent partitions, never a silent consolidation of 0/1 or 1/2.
    for p in report["partitions"]:
        if 0 in p["unit_indices"] and 1 in p["unit_indices"]:
            fail("hr112_silent_consolidation_0_1")
        if 1 in p["unit_indices"] and 2 in p["unit_indices"]:
            fail("hr112_silent_consolidation_1_2")
    p0, p1 = report["partitions"]
    if p0["covered_anchor_indices"] != list(range(7)) or p0["uncovered_anchor_indices"] != []:
        fail(f"hr112_p0_coverage:{p0['covered_anchor_indices']}/{p0['uncovered_anchor_indices']}")
    if p0["shared_boundary_anchor_indices"] != [2]:
        fail(f"hr112_p0_shared:{p0['shared_boundary_anchor_indices']}")
    if p1["covered_anchor_indices"] != [0, 1, 2, 3, 4] or p1["uncovered_anchor_indices"] != [5, 6]:
        fail(f"hr112_p1_coverage:{p1['covered_anchor_indices']}/{p1['uncovered_anchor_indices']}")
    zones = p1["uncovered_anchor_zones"]
    if len(zones) != 1 or zones[0]["position"] != "after_last_unit" \
            or zones[0]["anchor_range"] != [5, 6] or zones[0]["tick_range"] != [9600, 11520] \
            or zones[0]["beyond_search_horizon"] is not False \
            or zones[0]["temporal_ruptures_beyond_search_horizon"] != []:
        fail(f"hr112_p1_uncovered_zone:{zones!r}")
    unresolved = [(tuple(z["unit_indices"]), z["geometry"]) for z in report["unresolved_overlap_zones"]]
    if unresolved != [((0, 1), "nested"), ((1, 2), "overlapping")]:
        fail(f"hr112_unresolved_zones:{unresolved}")
    for p in report["partitions"]:
        if len(p["unresolved_overlap_zones"]) != 2:
            fail(f"hr112_partition_unresolved_count:p{p['partition_index']}")
    if p0["excluded_conflicting_unit_indices"] != [1] \
            or p0["excluded_conflicting_units"][0]["geometries"] != ["nested", "overlapping"]:
        fail(f"hr112_p0_excluded:{p0['excluded_conflicting_units']!r}")
    if p1["excluded_conflicting_unit_indices"] != [0, 2]:
        fail(f"hr112_p1_excluded:{p1['excluded_conflicting_unit_indices']}")
    nested_competing = [(n["unit_index"], n["enclosing_unit_index"], n["relation"])
                        for n in p1["nested_competing_units"]]
    if nested_competing != [(0, 1, "strictly_nested_inside_segment")]:
        fail(f"hr112_p1_nested_competing:{nested_competing}")
    # Distinct serialized views: observed degrees vs substitution slots vs
    # nested local arrivals are separate fields with separate values.
    seg2 = segment(report, 0, 2)
    if obs_at(seg2, 3) != [] or slots_at(seg2, 3) != [6]:
        fail(f"hr112_seg2_anchor3_observed_vs_slot:{obs_at(seg2, 3)}/{slots_at(seg2, 3)}")
    seg1 = segment(report, 1, 1)
    if obs_at(seg1, 2) != [] or slots_at(seg1, 2) != []:
        fail(f"hr112_seg1_anchor2_degrees:{obs_at(seg1, 2)}/{slots_at(seg1, 2)}")
    nested = seg1.get("nested_local_arrivals") or []
    if not any(a["tonic_pc"] == 0 and a["mode"] == "major"
               and a["source_index"] == 1 and a["arrival_index"] == 2 for a in nested):
        fail(f"hr112_seg1_nested_c_arrival:{nested!r}")
    if seg1.get("tonic_pc") != 2:
        fail("hr112_seg1_tonic_not_d_minor")
    # Without anchor ticks/PPQ the beyond-horizon status stays unknown.
    blind = ush_candidate_partitions(units)
    blind_zone = blind["partitions"][1]["uncovered_anchor_zones"][0]
    if blind_zone["beyond_search_horizon"] is not None or blind_zone["tick_range"] is not None:
        fail(f"hr112_blind_horizon_not_unknown:{blind_zone!r}")
    if [p["unit_indices"] for p in blind["partitions"]] != chains:
        fail("hr112_blind_partitions_differ")
    # Serialized round-trip keeps the three views distinct.
    roundtripped = json.loads(json.dumps(report, ensure_ascii=False, allow_nan=False))
    if [p["unit_indices"] for p in roundtripped["partitions"]] != chains:
        fail("hr112_serialized_roundtrip_chains")
    # Detector exposure: same two partitions, unit counts unchanged.
    observations = jazz_voicing_context(features)
    exposed = [o["observed"] for o in observations if o["kind"] == "ush_candidate_partition"]
    if [p["unit_indices"] for p in exposed] != chains:
        fail(f"hr112_detector_partitions:{[p.get('unit_indices') for p in exposed]}")
    unit_findings = [o for o in observations
                     if o["kind"] in ("functional_unit_candidate", "plagal_unit_candidate")]
    if len(unit_findings) != 3:
        fail(f"hr112_detector_unit_count:{len(unit_findings)}!=3")
    return {
        "file": rel, "blob_sha1": HR112_BLOB, "attacks": attacks,
        "anchors": len(anchors), "units": 3,
        "partitions": [
            {"partition_index": p["partition_index"], "status": p["status"],
             "unit_indices": p["unit_indices"],
             "covered_anchor_indices": p["covered_anchor_indices"],
             "uncovered_anchor_indices": p["uncovered_anchor_indices"],
             "uncovered_anchor_zones": [
                 {"position": z["position"], "anchor_range": z["anchor_range"],
                  "tick_range": z["tick_range"],
                  "beyond_search_horizon": z["beyond_search_horizon"]}
                 for z in p["uncovered_anchor_zones"]],
             "shared_boundary_anchor_indices": p["shared_boundary_anchor_indices"],
             "excluded_conflicting_unit_indices": p["excluded_conflicting_unit_indices"],
             "nested_competing_units": [
                 {"unit_index": n["unit_index"], "enclosing_unit_index": n["enclosing_unit_index"]}
                 for n in p["nested_competing_units"]]}
            for p in report["partitions"]],
        "unresolved_overlap_zones": [
            {"unit_indices": z["unit_indices"], "geometry": z["geometry"],
             "anchor_range": z["anchor_range"]} for z in report["unresolved_overlap_zones"]],
        "seg1_nested_local_arrivals": nested,
        "blind_without_anchor_ticks_beyond_search_horizon": blind_zone["beyond_search_horizon"],
        "detector_partitions": [p["unit_indices"] for p in exposed],
    }


def run_cm211() -> dict:
    rel = CM211
    if not verify_blob(rel, CM211_BLOB):
        return {"file": rel, "status": "echec", "reason": f"blob_mismatch:{rel}"}
    features = read_midi(ROOT / rel, "gm1")
    attacks = attack_count(features)
    if attacks != 108:
        fail(f"cm211_attack_count:{attacks}!=108")
    anchors = harmonic_paths(features)["anchors"]
    if len(anchors) != 27:
        fail(f"cm211_anchor_count:{len(anchors)}!=27")
    units = functional_units(anchors, features["ticks_per_quarter"])
    if units.get("status") != "observed" or len(units["relations"]) != 7:
        fail(f"cm211_units:{units.get('status')}:{len(units.get('relations') or [])}")
    before = copy.deepcopy(units)
    report = ush_candidate_partitions(units, anchors=anchors,
                                      ppq=features["ticks_per_quarter"])
    if units != before:
        fail("cm211_ush_input_mutated")
    check_candidate_only(rel, report)
    if report.get("enumeration_status") != "complete":
        fail(f"cm211_enumeration:{report.get('enumeration_status')}")
    chains = [p["unit_indices"] for p in report["partitions"]]
    if chains != [[0, 1, 2, 3, 4, 5, 6]]:
        fail(f"cm211_partition_chains:{chains}")
    p = report["partitions"][0]
    if p["uncovered_anchor_indices"] != [16, 17]:
        fail(f"cm211_uncovered:{p['uncovered_anchor_indices']}")
    zones = p["uncovered_anchor_zones"]
    if len(zones) != 1 or zones[0]["position"] != "between_units" \
            or zones[0]["anchor_range"] != [16, 17] \
            or zones[0]["tick_range"] != [29760, 30720] \
            or zones[0]["beyond_search_horizon"] is not True:
        fail(f"cm211_uncovered_zone:{zones!r}")
    ruptures = zones[0]["temporal_ruptures_beyond_search_horizon"] if zones else []
    if [(e["edge_index"], e["tick_gap"]) for e in ruptures] != [(17, 3840)]:
        fail(f"cm211_zone_ruptures:{ruptures!r}")
    if p["shared_boundary_anchor_indices"] != [4, 13, 22, 24]:
        fail(f"cm211_shared_boundaries:{p['shared_boundary_anchor_indices']}")
    if p["excluded_conflicting_unit_indices"] != [] or report["unresolved_overlap_zones"] != []:
        fail("cm211_unexpected_conflicts")
    transitions = {(t["from_unit_index"], t["to_unit_index"]): t
                   for t in p["segment_transitions"]}
    t12 = transitions.get((1, 2)) or {}
    if t12.get("anchor_indices_between") != [] \
            or t12.get("tick_gap_between_segment_anchors") != 3840 \
            or t12.get("beyond_search_horizon") is not True:
        fail(f"cm211_transition_1_2:{t12!r}")
    t34 = transitions.get((3, 4)) or {}
    if t34.get("anchor_indices_between") != [16, 17] \
            or t34.get("beyond_search_horizon") is not True:
        fail(f"cm211_transition_3_4:{t34!r}")
    seg0 = segment(report, 0, 0)
    if obs_at(seg0, 2) != [4] or slots_at(seg0, 2) != [2]:
        fail(f"cm211_seg0_anchor2_observed_vs_slot:{obs_at(seg0, 2)}/{slots_at(seg0, 2)}")
    for unit_index, anchor_index, degrees in ((3, 14, [2]), (5, 23, [2]), (6, 25, [4])):
        seg = segment(report, 0, unit_index)
        if obs_at(seg, anchor_index) != degrees:
            fail(f"cm211_plagal_seg{unit_index}_prep_degrees:{obs_at(seg, anchor_index)}")
        if seg.get("nested_local_arrivals_present_in_source") is not False:
            fail(f"cm211_plagal_seg{unit_index}_nested_source_flag")
    observations = jazz_voicing_context(features)
    exposed = [o["observed"] for o in observations if o["kind"] == "ush_candidate_partition"]
    if [q["unit_indices"] for q in exposed] != chains:
        fail(f"cm211_detector_partitions:{[q.get('unit_indices') for q in exposed]}")
    unit_findings = [o for o in observations
                     if o["kind"] in ("functional_unit_candidate", "plagal_unit_candidate")]
    if len(unit_findings) != 7:
        fail(f"cm211_detector_unit_count:{len(unit_findings)}!=7")
    json.loads(json.dumps(report, ensure_ascii=False, allow_nan=False))
    return {
        "file": rel, "blob_sha1": CM211_BLOB, "attacks": attacks,
        "anchors": len(anchors), "units": 7, "ppq": features["ticks_per_quarter"],
        "partitions": [
            {"partition_index": 0, "status": p["status"],
             "unit_indices": p["unit_indices"],
             "covered_anchor_indices": p["covered_anchor_indices"],
             "uncovered_anchor_indices": p["uncovered_anchor_indices"],
             "uncovered_anchor_zones": [
                 {"position": z["position"], "anchor_range": z["anchor_range"],
                  "tick_range": z["tick_range"],
                  "beyond_search_horizon": z["beyond_search_horizon"],
                  "rupture_edges": [e["edge_index"] for e in
                                    z["temporal_ruptures_beyond_search_horizon"]]}
                 for z in zones],
             "shared_boundary_anchor_indices": p["shared_boundary_anchor_indices"],
             "segment_transitions_beyond_horizon": [
                 {"from_unit_index": t["from_unit_index"], "to_unit_index": t["to_unit_index"],
                  "tick_gap_between_segment_anchors": t["tick_gap_between_segment_anchors"],
                  "anchor_indices_between": t["anchor_indices_between"]}
                 for t in p["segment_transitions"] if t["beyond_search_horizon"] is True],
             "excluded_conflicting_unit_indices": p["excluded_conflicting_unit_indices"]}],
    }


def run_extracted_countercase() -> dict:
    rel = CM211
    features = read_midi(ROOT / rel, "gm1")
    anchors = harmonic_paths(features)["anchors"]
    subset = anchors[0:9] + anchors[18:23]
    units = functional_units(subset, features["ticks_per_quarter"])
    if len(units.get("relations") or []) != 3:
        fail(f"extracted_unit_count:{len(units.get('relations') or [])}!=3")
        return {"status": "echec", "reason": "extracted_unit_count"}
    report = ush_candidate_partitions(units, anchors=subset,
                                      ppq=features["ticks_per_quarter"])
    check_candidate_only(rel, report)
    chains = [p["unit_indices"] for p in report["partitions"]]
    if chains != [[0, 1, 2]]:
        fail(f"extracted_partition_chains:{chains}")
    p = report["partitions"][0]
    if p["uncovered_anchor_indices"] != []:
        fail(f"extracted_uncovered:{p['uncovered_anchor_indices']}")
    transitions = {(t["from_unit_index"], t["to_unit_index"]): t
                   for t in p["segment_transitions"]}
    t = transitions.get((1, 2)) or {}
    if t.get("tick_gap_between_segment_anchors") != 21120 \
            or t.get("beyond_search_horizon") is not True \
            or [(e["edge_index"], e["tick_gap"]) for e in
                t.get("temporal_ruptures_beyond_search_horizon") or []] != [(8, 21120)]:
        fail(f"extracted_transition_rupture:{t!r}")
    return {
        "kind": "extracted_real_cm211_anchors_countercase_not_new_midi",
        "source_anchor_ranges": [[0, 8], [18, 22]],
        "subset_anchor_ticks": [a["tick"] for a in subset],
        "units": 3,
        "partitions": [{"unit_indices": p["unit_indices"],
                        "covered_anchor_indices": p["covered_anchor_indices"],
                        "uncovered_anchor_indices": p["uncovered_anchor_indices"],
                        "ruptured_transitions": [
                            {"from_unit_index": x["from_unit_index"],
                             "to_unit_index": x["to_unit_index"],
                             "tick_gap_between_segment_anchors": x["tick_gap_between_segment_anchors"],
                             "rupture_edges": [e["edge_index"] for e in
                                               x["temporal_ruptures_beyond_search_horizon"]]}
                            for x in p["segment_transitions"]
                            if x["beyond_search_horizon"] is True]}],
    }


def main() -> int:
    rows = []
    for runner in (run_hr112, run_cm211, run_extracted_countercase):
        row = runner()
        rows.append(row)
        emit(row)
    ok = not FAILURES
    emit({
        "h32_segmentation": {
            "status": "complete" if ok else "echec",
            "promoted_status": bool(ok),
            "witnesses": rows,
            "failures": FAILURES,
            "limits": [
                "Candidate partitions are maximal compatible chains of candidate "
                "units over anchor indices; compatibility allows at most one "
                "shared boundary anchor and excludes interior overlap, nesting "
                "and same-span concurrence within one partition.",
                "Where units overlap or nest (HR-112), concurrent maximal "
                "partitions and explicit unresolved overlap zones are produced; "
                "a nested competing unit is recorded, never absorbed into the "
                "enclosing segment.",
                "Every partition, segment and report keeps candidate status; "
                "phrase_boundary, global_segmentation, modulation and closure "
                "remain not_established, and no shared anchor is a phrase "
                "boundary.",
                "Uncovered anchor zones and beyond-horizon ruptures are "
                "reported per partition; without anchor ticks/PPQ their status "
                "stays unknown instead of being invented.",
                "Observed degrees, substitution slot options and nested local "
                "arrivals are serialized as three distinct views per segment; "
                "plagal segments expose only kernel-recorded preparation degrees.",
                "Enumeration is bounded (max_parts/search nodes/units) with "
                "explicit truncation status; the extracted-anchor counter-case "
                "reuses real CM-211 anchors through the native kernel and is "
                "not a new MIDI piece.",
            ],
        }
    })
    if not ok:
        print("H32 segmentation validation FAILED: " + "; ".join(FAILURES), file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
