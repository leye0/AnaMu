"""H32: confrontation of adjacent/overlapping USH candidate boundaries.

Read-only over the existing pedagogical MIDI files. Each file is checked
against its git blob SHA-1 before the native engine runs. The script fails
with a named reason (non-zero exit, ``status: echec`` and no promoted
status) if a blob differs, if an expected confrontation is missing, or if
any output promotes ``phrase_boundary`` / ``global_segmentation`` beyond
``not_established``.

Witnesses (native ``functional_units`` kernel on ordinary coattack anchors,
plus the native ``jazz_voicing_context`` detector exposure):

- HR-112 (``docs/courses/berklee/HR-112/exemple.mid``): the too-wide
  candidate unit starting at anchor 0 in D minor ([0..4]) must confront the
  C-major tonic arrival (1 -> 2) that its ``nested_local_arrivals`` already
  carried without confrontation: a boundary relation must match that
  arrival against the sibling C-major unit's terminal arrival and mark it
  strictly interior to the wide unit.
- CM-211 (``docs/courses/berklee/CM-211/six-quartes-trois-fonctions.mid``):
  adjacent candidate units sharing one boundary anchor (4, 13, 22, 24)
  must be related explicitly by a ``shared_anchor_adjacent`` confrontation
  without merging their readings (both readings preserved, both units still
  emitted separately).
- Every emitted unit and boundary relation keeps ``phrase_boundary`` and
  ``global_segmentation`` at ``not_established`` (plagal candidates carry no
  global segmentation field; boundary rows carry both fields explicitly).
- The historical cadential-bridge unit counts (24 before -> 33 after over
  the ten pedagogical MIDI) are recomputed through the same native
  ``functional_units`` / ``harmonic_syntax`` kernels used by
  ``h29_convergence_execution.py`` and must be reproduced exactly; the unit
  count itself is unchanged by the added boundary confrontation layer.

This script is not a test suite. It only runs the native engine on the
verified witnesses and asserts the historical invariants. Run from the
repository root: ``python analysis/validation/h32_boundaries_execution.py``.
On success it prints one JSON line per witness plus a final summary line
with ``status: complete``; on failure it prints the named failures and
exits non-zero without any promoted status.
"""
from __future__ import annotations

import hashlib
import importlib.util
import json
import subprocess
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

FAILURES: list[str] = []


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


def check_not_established(rel_path: str, units: dict) -> None:
    """No unit or boundary row may promote phrase/segmentation verdicts."""
    for i, u in enumerate(units["relations"]):
        if u.get("phrase_boundary") != "not_established":
            fail(f"phrase_boundary_promoted:{rel_path}:unit[{i}]={u.get('phrase_boundary')!r}")
        g = u.get("global_segmentation")
        if g is not None and g != "not_established":
            fail(f"global_segmentation_promoted:{rel_path}:unit[{i}]={g!r}")
    for k, r in enumerate(units.get("boundary_relations") or []):
        if r.get("phrase_boundary") != "not_established":
            fail(f"boundary_phrase_promoted:{rel_path}:row[{k}]={r.get('phrase_boundary')!r}")
        if r.get("global_segmentation") != "not_established":
            fail(f"boundary_global_promoted:{rel_path}:row[{k}]={r.get('global_segmentation')!r}")
        if r.get("readings_preserved") is not True:
            fail(f"boundary_readings_not_preserved:{rel_path}:row[{k}]")


HR112 = "docs/courses/berklee/HR-112/exemple.mid"
HR112_BLOB = "d4f4ce1055ef66ef67c9257e08d7284de273464b"
CM211 = "docs/courses/berklee/CM-211/six-quartes-trois-fonctions.mid"
CM211_BLOB = "903eba91fc5867c8d6389a128cdbb040e8fef521"


def run_hr112() -> dict:
    rel = HR112
    if not verify_blob(rel, HR112_BLOB):
        return {"file": rel, "status": "echec", "reason": f"blob_mismatch:{rel}"}
    features = read_midi(ROOT / rel, "gm1")
    attacks = attack_count(features)
    if attacks != 35:
        fail(f"hr112_attack_count:{attacks}!=35")
    units = functional_units(harmonic_paths(features)["anchors"], features["ticks_per_quarter"])
    if units.get("status") != "observed":
        fail(f"hr112_units_status:{units.get('status')}")
        return {"file": rel, "status": "echec"}
    check_not_established(rel, units)
    if len(units["relations"]) != 3:
        fail(f"hr112_unit_count:{len(units['relations'])}!=3")
    # The too-wide D-minor candidate starting at 0.
    wide = units["relations"][1]
    if not (wide["kind"] == "functional_unit_candidate" and wide["tonic_pc"] == 2
            and wide["mode"] == "minor" and wide["start_index"] == 0 and wide["end_index"] == 4):
        fail(f"hr112_wide_unit_identity:{wide.get('kind')}/{wide.get('tonic_pc')}/"
             f"{wide.get('start_index')}..{wide.get('end_index')}")
    nested = wide.get("nested_local_arrivals") or []
    if not any(a["tonic_pc"] == 0 and a["mode"] == "major"
               and a["source_index"] == 1 and a["arrival_index"] == 2 for a in nested):
        fail("hr112_nested_c_arrival_missing_from_wide_unit")
    # The confrontation itself: wide unit (index 1) vs the C-major unit
    # (index 0, terminal arrival 1 -> 2), matched and strictly interior.
    hits = []
    for r in units.get("boundary_relations") or []:
        for c in r.get("nested_arrival_confrontations") or []:
            arr = c["arrival"]
            if (c["outer_unit_index"] == 1 and c["inner_unit_index"] == 0
                    and arr["tonic_pc"] == 0 and arr["mode"] == "major"
                    and arr["source_index"] == 1 and arr["arrival_index"] == 2
                    and c["arrival_matches_inner_terminal"] is True
                    and c["arrival_strictly_interior"] is True
                    and r["geometry"] == "nested"):
                hits.append(r)
    if len(hits) != 1:
        fail(f"hr112_c_arrival_confrontation_count:{len(hits)}!=1")
    # Disagreement between the two boundary candidates must be explicit:
    # same expanded start (0), different minimal dominant start (1 vs 3).
    if hits:
        d = hits[0]["boundary_candidate_disagreement"] or {}
        if not (d.get("expanded_start_agrees") is True
                and d.get("minimal_dominant_start_agrees") is False
                and d.get("expanded_start_indices") == [0, 0]
                and d.get("minimal_dominant_start_indices") == [1, 3]):
            fail(f"hr112_boundary_disagreement:{d!r}")
    # Detector exposure must carry the same confrontation.
    exposed = [o for o in jazz_voicing_context(features)
               if o["kind"] == "candidate_boundary_confrontation"]
    if not any(any(c["arrival_matches_inner_terminal"] is True
                   and c["arrival"]["tonic_pc"] == 0
                   for c in r["observed"].get("nested_arrival_confrontations") or [])
               for r in exposed):
        fail("hr112_detector_boundary_confrontation_missing")
    return {
        "file": rel, "blob_sha1": HR112_BLOB, "attacks": attacks,
        "units": len(units["relations"]),
        "boundary_relations": len(units.get("boundary_relations") or []),
        "wide_unit": {"index": 1, "tonic_pc": 2, "mode": "minor",
                      "span_indices": [0, 4],
                      "expanded_start_index": 0, "minimal_dominant_start_index": 3},
        "c_arrival_confrontation": {
            "outer_unit_index": 1, "inner_unit_index": 0,
            "arrival_tonic_pc": 0, "arrival_mode": "major",
            "source_index": 1, "arrival_index": 2,
            "matches_inner_terminal": True, "strictly_interior": True,
            "geometry": "nested"} if hits else None,
    }


def run_cm211() -> dict:
    rel = CM211
    if not verify_blob(rel, CM211_BLOB):
        return {"file": rel, "status": "echec", "reason": f"blob_mismatch:{rel}"}
    features = read_midi(ROOT / rel, "gm1")
    attacks = attack_count(features)
    if attacks != 108:
        fail(f"cm211_attack_count:{attacks}!=108")
    units = functional_units(harmonic_paths(features)["anchors"], features["ticks_per_quarter"])
    if units.get("status") != "observed":
        fail(f"cm211_units_status:{units.get('status')}")
        return {"file": rel, "status": "echec"}
    check_not_established(rel, units)
    if len(units["relations"]) != 7:
        fail(f"cm211_unit_count:{len(units['relations'])}!=7")
    shared = {r["shared_boundary_anchor_index"]: r
              for r in (units.get("boundary_relations") or [])
              if r["geometry"] == "shared_anchor_adjacent"}
    for anchor in (4, 13, 22, 24):
        if anchor not in shared:
            fail(f"cm211_shared_boundary_anchor_missing:{anchor}")
    # No fusion: both units sharing an anchor remain separate candidates.
    for anchor, r in shared.items():
        i, j = r["first_unit_index"], r["second_unit_index"]
        if units["relations"][i] is units["relations"][j]:
            fail(f"cm211_merged_readings_at_shared_anchor:{anchor}")
        if r["first"]["end_index"] != anchor or r["second"]["start_index"] != anchor:
            fail(f"cm211_shared_anchor_direction:{anchor}:"
                 f"{r['first']['end_index']}!={r['second']['start_index']}")
    exposed = [o for o in jazz_voicing_context(features)
               if o["kind"] == "candidate_boundary_confrontation"]
    exposed_anchors = {r["observed"]["shared_boundary_anchor_index"] for r in exposed}
    for anchor in (4, 13, 22, 24):
        if anchor not in exposed_anchors:
            fail(f"cm211_detector_shared_anchor_missing:{anchor}")
    return {
        "file": rel, "blob_sha1": CM211_BLOB, "attacks": attacks,
        "units": len(units["relations"]),
        "boundary_relations": len(units.get("boundary_relations") or []),
        "shared_boundary_anchors": sorted(shared),
        "shared_anchor_pairs": [
            {"anchor_index": a, "first_unit_index": shared[a]["first_unit_index"],
             "second_unit_index": shared[a]["second_unit_index"],
             "first_kind": shared[a]["first"]["kind"],
             "second_kind": shared[a]["second"]["kind"]}
            for a in sorted(shared)],
    }


def run_h29_reproduction() -> dict:
    """Recompute the historical 24 -> 33 unit counts via the h29 script's
    own bridge-case machinery (native kernels, ordinary anchors before)."""
    spec = importlib.util.spec_from_file_location(
        "h29_convergence_execution", ROOT / "analysis/validation/h29_convergence_execution.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    mb_before = list(mod.FAILURES)
    units_before = units_after = 0
    for case in mod.BRIDGE_CASES:
        row = mod.run_bridge_case(case)
        units_before += row.get("units_before") or 0
        units_after += row.get("units_after") or 0
    new_failures = mod.FAILURES[len(mb_before):]
    if (units_before, units_after) != (24, 33):
        fail(f"h29_units_reproduction:{units_before}->{units_after}!=24->33")
    for f in new_failures:
        fail(f"h29_reproduction:{f}")
    return {"units_before_after": [units_before, units_after],
            "bridge_failures": new_failures}


def main() -> int:
    rows = []
    for runner in (run_hr112, run_cm211):
        row = runner()
        rows.append(row)
        emit(row)
    repro = run_h29_reproduction()
    emit(repro)

    ok = not FAILURES
    summary = {
        "h32_boundaries": {
            "status": "complete" if ok else "echec",
            "promoted_status": bool(ok),
            "witnesses": rows,
            "h29_units_before_after_reproduced": repro["units_before_after"],
            "failures": FAILURES,
            "limits": [
                "Boundary relations are anchor-index geometry between candidate "
                "units from the same sweep; they confront readings without "
                "fusing or selecting them.",
                "A nested arrival matched against the sibling terminal arrival "
                "is a confrontation, not a resolution: the too-wide candidate "
                "start is not corrected and no segmentation is chosen.",
                "Shared-anchor adjacency links two candidates at one anchor; "
                "the anchor is not established as a phrase boundary.",
                "phrase_boundary and global_segmentation remain "
                "not_established in every emitted unit and boundary row.",
                "The historical bridge counts (24->33 units) are recomputed "
                "through the native functional_units/harmonic_syntax kernels "
                "on ordinary anchors, exactly as h29_convergence_execution "
                "does; adding boundary confrontations does not change them.",
                "Pair budget explicit (512 units / 4096 rows); a truncated "
                "budget status is never presented as absence of confrontation.",
            ],
        }
    }
    emit(summary)
    if not ok:
        print("H32 boundary validation FAILED: " + "; ".join(FAILURES), file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
