"""H32 corpus sweep: native functional units, boundaries, candidate USH
partitions and extended plagal gestures over every pedagogical MIDI in the
repository (``docs/courses/**/*.mid`` / ``.midi``).

Read-only: the sweep never writes into ``docs/courses``. For each file it
records, from the native detectors only (no local musical adapter):

- the git blob SHA-1 recomputed from the current bytes (the file's
  fingerprint on this checkout) and the byte size;
- pitched attacks (non-drum notes with a positive gate), ordinary coattack
  anchors (>= 3 pitch classes), and the bridge-anchor basis used by the
  detector (ordinary anchors plus promoted cadential root-third arrivals);
- functional unit candidates and plagal unit candidates emitted on the
  bridge anchors (``jazz_voicing_context``), with their spans in ticks,
  tonics, modes, terminals / anchor shapes, and preparation degrees;
- the same counts recomputed directly from the native ``functional_units``
  kernel on the ordinary anchors, so the effect of the cadential bridge
  promotion is named per file instead of hidden;
- boundary relation count/status and candidate USH partition count /
  enumeration status from the native detector scopes;
- a named per-file status: ``observed`` (native run completed, whatever
  the unit count, including zero), ``budget_blocked`` (a named native
  budget stopped the corresponding layer), or ``echec_motive`` (the file
  could not be read / analysed, with the exception named). A zero unit
  count on a fully observed file is ``observed`` with an explicit
  ``zero_units_note``; it is never presented as absence of musical
  structure.

Named historical checks, replayed natively on the same sweep:

- the nine MIDI of the historical functional-units lot (21 units in
  ``analysis/examples/functional-units-execution.md``) are located by path,
  their blobs are compared with the historical table, and their current
  native counts are reported; any difference from the historical table is
  named with its motif (new perimeter: bridge anchors, plagal candidates,
  boundary relations, candidate partitions), never silently absorbed.
- MTE-12041: no unit in F (tonic_pc 5) -- absence of the historical C->F
  false positive -- on either anchor basis.
- MTE-12042: in the C-major unit spanning ticks [0, 7680], the A7 anchor
  (rank 1, tick 1920, keys [45, 57, 61, 64, 67]) carries no observed degree
  in C major, occupies substitution slot 6 (VI), and is recorded as an
  applied-dominant substitution candidate (replaced_degree 6, destination
  degree 2, local dominant root 9 / seventh); the D-minor unit
  [1920, 3840] is preserved beside it.
- HR-212 ``dominante-resout-devie-ou-glisse.mid``: the deceptive arrival
  G7 -> Am at ticks 26880 -> 28800 inside the C-major unit [23040, 28800]
  (principal dominant anchor 12, degree-6 destination anchor 13) is present
  on the bridge basis; the same span on the ordinary basis is reported
  beside it (basis difference named on the adjacent unit [5760, ...],
  whose terminal changes with the promoted anchor).
- the historical cadential-bridge reproduction 24 -> 33 units over the ten
  h29 bridge MIDI is recomputed through the h29 script's own machinery.

Isolated plagal candidates (``anchor_shape ==
isolated_preparation_tonic``) that were not part of the historical
functional-units lot are enumerated per file with their tick spans,
distinctly from functional units and from surrounding-tonic plagal
candidates. For the two OLART-234 files validated by the plagal lot
(``le-second-theme-revient-dabord.mid`` 2 pairs,
``meme-retour-autre-destination.mid`` 2 isolated pairs) the exact spans
are asserted; every other file's isolated candidates are reported as
newly covered observations of this sweep, without any cadence verdict.

No count in this report is an independent truth: every count is the
output of the native ``functional_units`` / ``jazz_voicing_context`` /
``ush_candidate_partitions`` kernels on the stated anchor basis, with the
stated budgets (4096 anchors, 512 units / 4096 boundary rows, USH
enumeration bounds) and horizons (12 anchor edges, 4 quarters per onset
gap). Per-file limits are carried in the JSON (``limits``) and summarised
in ``analysis/examples/h32-corpus-execution.md``.

This script is not a test suite. Run from the repository root:
``python analysis/validation/h32_corpus_sweep.py``.
On success it prints one JSON line per file plus a final summary line with
``status: complete``; on failure it prints the named failures and exits
non-zero without any promoted status. An optional ``--output PATH``
(written outside the repository, e.g. under the operator's tmp dir) also
persists the full JSON report; without it nothing is written.
"""
from __future__ import annotations

import hashlib
import importlib.util
import json
import sys
import time
import traceback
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

# Historical functional-units lot (analysis/examples/functional-units-execution.md):
# (file, blob, attacks, ordinary anchors, units then)
HISTORICAL_NINE = [
    ("docs/courses/berklee/HR-114/exemple.mid",
     "eeb3fdb800e61bf4d3512419db0eefe60c7a36b9", 46, 7, 2),
    ("docs/courses/udem/MTE-12042/exemple.mid",
     "d9cfd98c3c532c0c672595f4e83b04bab724ce50", 35, 8, 3),
    ("docs/courses/berklee/CM-212/exemple.mid",
     "b2101b340652b80c0295bfd536bc4f6dc66af07a", 15, 5, 2),
    ("docs/courses/mcgill/MUTH-151/exemple.mid",
     "01d28b82458c73425e26d8c29ee2522f8824df67", 26, 6, 2),
    ("docs/courses/udem/MTE-12041/exemple.mid",
     "9d14c4030e03a5fbefa674efa85fa1491ff85845", 34, 8, 2),
    ("docs/courses/berklee/HR-112/exemple.mid",
     "d4f4ce1055ef66ef67c9257e08d7284de273464b", 35, 7, 3),
    ("docs/courses/udem/MTE-1220/exemple.mid",
     "01f38833456eb6364afbcf3d908c15592f76f586", 17, 4, 1),
    ("docs/courses/mcgill/MUTH-150/exemple.mid",
     "10b92adfd8f3dbf41b134e7ac860c9526e2f4627", 16, 4, 1),
    ("docs/courses/berklee/HR-212/dominante-resout-devie-ou-glisse.mid",
     "592bfb038863ab39d81b03fa150dd163644c4dd2", 100, 23, 5),
]
HISTORICAL_NINE_UNITS = 21
HISTORICAL_BRIDGE_UNITS = (24, 33)

MTE12042 = "docs/courses/udem/MTE-12042/exemple.mid"
MTE12041 = "docs/courses/udem/MTE-12041/exemple.mid"
HR212 = "docs/courses/berklee/HR-212/dominante-resout-devie-ou-glisse.mid"

# OLART-234 isolated pairs validated by the plagal lot (exact spans).
OLART_ISOLATED = {
    "docs/courses/berklee-online/OLART-234/le-second-theme-revient-dabord.mid":
        [[18240, 20160], [29760, 31680]],
    "docs/courses/berklee-online/OLART-234/meme-retour-autre-destination.mid":
        [[11520, 12000], [21120, 21600]],
}

BUDGET_STATUSES = (
    "blocked_anchor_budget", "blocked_unit_budget", "blocked_pair_budget",
    "truncated_pair_budget", "truncated_partition_budget",
    "truncated_search_budget",
)


def fail(reason: str) -> None:
    FAILURES.append(reason)


def emit(obj: dict) -> None:
    print(json.dumps(obj, ensure_ascii=False, allow_nan=False, default=str), flush=True)


def blob_sha(raw: bytes) -> str:
    return hashlib.sha1(b"blob " + str(len(raw)).encode() + b"\0" + raw).hexdigest()


def attack_count(features: dict) -> int:
    return len([n for n in features["notes"]
                if n["channel"] != 9 and n["release_tick"] is not None
                and n["release_tick"] > n["onset_tick"]])


def is_budget(status) -> bool:
    return isinstance(status, str) and (
        status.startswith("blocked_") or status.startswith("truncated_"))


def plagal_detail(relations) -> list:
    return [{"span_ticks": r["span_ticks"], "anchor_shape": r.get("anchor_shape"),
             "tonic_pc": r["tonic_pc"], "mode": r["mode"],
             "preparation_degrees": r.get("preparation_degrees")}
            for r in relations if r["kind"] == "plagal_unit_candidate"]


def functional_detail(relations) -> list:
    return [{"span_ticks": r["span_ticks"], "tonic_pc": r["tonic_pc"],
             "mode": r["mode"], "terminal": r.get("terminal")}
            for r in relations if r["kind"] == "functional_unit_candidate"]


def sweep_file(rel_path: str) -> dict:
    path = ROOT / rel_path
    raw = path.read_bytes()
    row = {
        "file": rel_path,
        "blob_sha1": blob_sha(raw),
        "bytes": len(raw),
        "status": None,
    }
    try:
        features = read_midi(path, "gm1")
    except Exception as exc:  # named failure motif, never a silent skip
        row["status"] = "echec_motive"
        row["failure"] = f"{type(exc).__name__}: {exc}"
        fail(f"sweep_read_failure:{rel_path}:{type(exc).__name__}")
        return row
    try:
        attacks = attack_count(features)
        paths = harmonic_paths(features)
        ordinary_anchors = paths.get("anchor_count")
        ord_status = paths.get("status")
        ord_relations: list = []
        ord_units_status = None
        ord_boundary_status = None
        if ord_status == "observed":
            units0 = functional_units(paths["anchors"], features["ticks_per_quarter"])
            ord_units_status = units0.get("status")
            ord_relations = units0.get("relations") or []
            ord_boundary_status = units0.get("boundary_relation_status")
        observations = jazz_voicing_context(features)
        bridge_units = [o["observed"] for o in observations
                        if o["kind"] in ("functional_unit_candidate",
                                         "plagal_unit_candidate")]
        unit_scope = next((o["observed"] for o in observations
                           if o["kind"] == "functional_unit_scope"), {})
        boundary_scope = next((o["observed"] for o in observations
                               if o["kind"] == "candidate_boundary_scope"), {})
        ush_scope = next((o["observed"] for o in observations
                          if o["kind"] == "ush_candidate_partition_scope"), {})
    except Exception as exc:
        row["status"] = "echec_motive"
        row["failure"] = f"{type(exc).__name__}: {exc}"
        fail(f"sweep_engine_failure:{rel_path}:{type(exc).__name__}")
        return row

    bridge_func = [r for r in bridge_units if r["kind"] == "functional_unit_candidate"]
    bridge_plagal = [r for r in bridge_units if r["kind"] == "plagal_unit_candidate"]
    ord_func = [r for r in ord_relations if r["kind"] == "functional_unit_candidate"]
    ord_plagal = [r for r in ord_relations if r["kind"] == "plagal_unit_candidate"]

    blocked = []
    for label, status in (
            ("ordinary_anchors", ord_status),
            ("ordinary_units", ord_units_status),
            ("ordinary_boundary", ord_boundary_status),
            ("bridge_units", unit_scope.get("status")),
            ("bridge_boundary", boundary_scope.get("status")),
            ("ush_enumeration", ush_scope.get("enumeration_status")),
            ("ush_status", ush_scope.get("status"))):
        if is_budget(status):
            blocked.append(f"{label}={status}")

    # No-outcome promotion may slip through on any emitted row.
    promoted_bad = []
    for r in bridge_units:
        if r.get("phrase_boundary") != "not_established":
            promoted_bad.append(f"phrase:{r['span_ticks']}")
        if r["kind"] == "functional_unit_candidate" \
                and r.get("global_segmentation") != "not_established":
            promoted_bad.append(f"global:{r['span_ticks']}")
        if r["kind"] == "plagal_unit_candidate" and (
                r.get("cadence") != "not_established"
                or r.get("closure") != "not_established"):
            promoted_bad.append(f"plagal:{r['span_ticks']}")
    for r in ord_relations:
        if r.get("phrase_boundary") != "not_established":
            promoted_bad.append(f"ordinary_phrase:{r['span_ticks']}")
    if promoted_bad:
        fail(f"sweep_promotion:{rel_path}:{promoted_bad}")

    if blocked:
        status = "budget_blocked"
    else:
        status = "observed"

    zero_note = None
    if status == "observed" and not bridge_units:
        if attacks == 0:
            zero_note = ("no pitched attack (channel!=9 notes with positive "
                         "gate); nothing for coattack-anchor kernels to observe")
        elif not ordinary_anchors:
            zero_note = ("pitched attacks present but no ordinary coattack "
                         "anchor (>=3 pitch classes at one onset); anchor "
                         "kernels have no input, which is not an absence of "
                         "musical structure")
        else:
            zero_note = ("anchors present but no functional or plagal unit "
                         "candidate satisfies the native kernel conditions "
                         "on this sweep; not an absence of musical structure")

    row.update({
        "status": status,
        "blocked_budgets": blocked,
        "attacks": attacks,
        "ppq": features["ticks_per_quarter"],
        "end_tick": features["end_tick"],
        "ordinary_anchor_status": ord_status,
        "ordinary_anchors": ordinary_anchors,
        "ordinary_units_status": ord_units_status,
        "ordinary_boundary_status": ord_boundary_status,
        "ordinary_functional_units": len(ord_func),
        "ordinary_plagal_candidates": len(ord_plagal),
        "ordinary_functional_detail": functional_detail(ord_relations),
        "ordinary_plagal_detail": plagal_detail(ord_relations),
        "anchor_basis": unit_scope.get("anchor_basis"),
        "bridge_anchor_count": unit_scope.get("anchor_count"),
        "ordinary_anchor_count_scope": unit_scope.get("ordinary_anchor_count"),
        "promoted_anchor_count": unit_scope.get("promoted_anchor_count"),
        "bridge_units_status": unit_scope.get("status"),
        "bridge_functional_units": len(bridge_func),
        "bridge_plagal_candidates": len(bridge_plagal),
        "bridge_functional_detail": functional_detail(bridge_units),
        "bridge_plagal_detail": plagal_detail(bridge_units),
        "boundary_relation_status": boundary_scope.get("status"),
        "boundary_relations": boundary_scope.get("boundary_relation_count"),
        "ush_status": ush_scope.get("status"),
        "ush_enumeration_status": ush_scope.get("enumeration_status"),
        "ush_partition_count": ush_scope.get("partition_count"),
        "bridge_promotion_deviations": promoted_bad,
        "zero_units_note": zero_note,
        "isolated_plagal_bridge": [
            {"span_ticks": d["span_ticks"], "tonic_pc": d["tonic_pc"],
             "mode": d["mode"], "preparation_degrees": d["preparation_degrees"]}
            for d in plagal_detail(bridge_units)
            if d["anchor_shape"] == "isolated_preparation_tonic"],
        "isolated_plagal_ordinary": [
            {"span_ticks": d["span_ticks"], "tonic_pc": d["tonic_pc"],
             "mode": d["mode"], "preparation_degrees": d["preparation_degrees"]}
            for d in plagal_detail(ord_relations)
            if d["anchor_shape"] == "isolated_preparation_tonic"],
    })
    # Keep full functional rows for the named historical checks only.
    if rel_path in (MTE12042, HR212, MTE12041):
        row["_bridge_functional_rows"] = bridge_func
        row["_ordinary_functional_rows"] = ord_func
    return row


def check_named_cases(rows_by_file: dict) -> dict:
    """Re-verify the three named historical motifs on the swept rows."""
    out = {}

    # MTE-12041: no F-major (tonic_pc 5) unit on either basis.
    row41 = rows_by_file.get(MTE12041) or {}
    f_bridge = [d for d in row41.get("bridge_functional_detail") or []
                if d["tonic_pc"] == 5]
    f_ordinary = [d for d in row41.get("ordinary_functional_detail") or []
                  if d["tonic_pc"] == 5]
    if f_bridge or f_ordinary:
        fail(f"mte12041_f_unit_reappeared:bridge={f_bridge}:ordinary={f_ordinary}")
    out["mte_12041_no_f_unit"] = {
        "bridge_f_units": f_bridge, "ordinary_f_units": f_ordinary,
        "bridge_units": row41.get("bridge_functional_detail"),
        "ordinary_units": row41.get("ordinary_functional_detail"),
    }

    # MTE-12042: A7 in slot VI of the C-major unit [0, 7680].
    row42 = rows_by_file.get(MTE12042) or {}
    bridge_rows = row42.get("_bridge_functional_rows") or []
    cmajor = [r for r in bridge_rows
              if r["tonic_pc"] == 0 and r["mode"] == "major"
              and r["span_ticks"] == [0, 7680]]
    slot_ok = False
    detail42 = None
    if len(cmajor) == 1:
        unit = cmajor[0]
        anchor_rows = {r["anchor_index"]: r for r in unit.get("rows") or []}
        slot_rows = {r["anchor_index"]: r
                     for r in unit.get("structural_slot_options") or []}
        a7 = anchor_rows.get(1) or {}
        slot1 = slot_rows.get(1) or {}
        subs = [iv for iv in unit.get("interventions") or []
                if iv.get("kind") == "applied_dominant_substitution_candidate"
                and iv.get("indices") == [1, 2]
                and iv.get("replaced_degree") == 6
                and iv.get("destination_degree") == 2
                and (iv.get("local_dominant") or {}).get("root_pc") == 9
                and (iv.get("local_dominant") or {}).get("quality") == "seventh"]
        detail42 = {
            "a7_anchor_index": 1,
            "a7_tick": (a7.get("anchor") or {}).get("tick"),
            "a7_keys": (a7.get("anchor") or {}).get("keys"),
            "a7_observed_degrees_in_c_major": slot1.get("observed_degree_options"),
            "a7_substitution_slot_options": slot1.get("substitution_slot_options"),
            "applied_dominant_substitution": subs[:1] or None,
            "d_minor_unit_preserved": any(
                r["tonic_pc"] == 2 and r["mode"] == "minor"
                and r["span_ticks"] == [1920, 3840] for r in bridge_rows),
        }
        slot_ok = (
            detail42["a7_tick"] == 1920
            and detail42["a7_keys"] == [45, 57, 61, 64, 67]
            and detail42["a7_observed_degrees_in_c_major"] == []
            and detail42["a7_substitution_slot_options"] == [6]
            and len(subs) == 1
            and detail42["d_minor_unit_preserved"])
    if not slot_ok:
        fail(f"mte12042_a7_slot_vi_not_reverified:{detail42!r}")
    out["mte_12042_a7_slot_vi"] = detail42

    # HR-212: deceptive G7 -> Am arrival inside the C-major unit.
    row212 = rows_by_file.get(HR212) or {}
    bridge212 = row212.get("_bridge_functional_rows") or []
    deceptive = [r for r in bridge212 if r.get("terminal") == "deceptive"]
    hr_detail = None
    hr_ok = len(deceptive) == 1
    if hr_ok:
        unit = deceptive[0]
        v = unit.get("principal_dominant_index")
        rows212 = {r["anchor_index"]: r for r in unit.get("rows") or []}
        dom_row = rows212.get(v) or {}
        dest_row = rows212.get(v + 1) if isinstance(v, int) else None
        dest_row = dest_row or {}
        dom_anchor, dest_anchor = dom_row.get("anchor") or {}, dest_row.get("anchor") or {}
        dom_is_g7 = any(d.get("root_pc") == 7 and d.get("quality") == "seventh"
                        for d in dom_row.get("dominant_candidates") or [])
        dest_degrees = [d.get("degree") for d in dest_row.get("degree_readings") or []]
        hr_detail = {
            "unit_span_ticks": unit.get("span_ticks"),
            "tonic_pc": unit.get("tonic_pc"), "mode": unit.get("mode"),
            "terminal": unit.get("terminal"),
            "principal_dominant_index": v,
            "dominant_tick": dom_anchor.get("tick"),
            "dominant_root_pc": dom_anchor.get("root_pc"),
            "dominant_is_g7": dom_is_g7,
            "destination_index": (v + 1) if isinstance(v, int) else None,
            "destination_tick": dest_anchor.get("tick"),
            "destination_root_pc": dest_anchor.get("root_pc"),
            "destination_degrees_in_c_major": dest_degrees,
            "ordinary_basis_same_span": [
                d for d in row212.get("ordinary_functional_detail") or []
                if d["span_ticks"] == unit.get("span_ticks")],
        }
        hr_ok = (
            unit.get("tonic_pc") == 0 and unit.get("mode") == "major"
            and unit.get("span_ticks") == [23040, 28800]
            and v == 12
            and dom_anchor.get("tick") == 26880
            and dom_anchor.get("root_pc") == 7 and dom_is_g7
            and dest_anchor.get("tick") == 28800
            and dest_anchor.get("root_pc") == 9
            and 6 in dest_degrees)
    if not hr_ok:
        fail(f"hr212_deceptive_arrival_not_reverified:{hr_detail!r}")
    out["hr_212_deceptive_arrival"] = hr_detail
    return out


def check_historical_nine(rows_by_file: dict) -> dict:
    """Compare the nine historical files with the 2026-12-02 table.

    Differences are named, never absorbed: the motif is the perimeter
    change (bridge anchors vs ordinary anchors; plagal candidates,
    boundary relations and candidate partitions added by H32), read off
    the swept row itself (promoted anchors, basis, status fields).
    """
    entries = []
    total_then = total_ordinary_now = total_bridge_now = 0
    for rel_path, blob, attacks, ordinary_anchors, units_then in HISTORICAL_NINE:
        row = rows_by_file.get(rel_path)
        if row is None:
            fail(f"historical_nine_file_not_swept:{rel_path}")
            continue
        blob_now = row.get("blob_sha1")
        blob_ok = blob_now == blob
        if not blob_ok:
            fail(f"historical_nine_blob_mismatch:{rel_path}:{blob_now}!={blob}")
        ordinary_now = row.get("ordinary_functional_units")
        bridge_now = row.get("bridge_functional_units")
        total_then += units_then
        total_ordinary_now += ordinary_now or 0
        total_bridge_now += bridge_now or 0
        motifs = []
        if not blob_ok:
            motifs.append("blob_differs_from_historical_table")
        if ordinary_now != units_then:
            motifs.append(
                f"ordinary_basis_functional_count_now_{ordinary_now}_"
                f"vs_historical_{units_then}")
        if (row.get("bridge_plagal_candidates") or 0) != (row.get("ordinary_plagal_candidates") or 0) \
                or (row.get("bridge_plagal_candidates") or 0):
            motifs.append(
                "plagal_candidates_present_in_current_perimeter"
                "(historical_table_counted_functional_units_only)")
        if row.get("promoted_anchor_count"):
            motifs.append(
                f"bridge_promotes_{row['promoted_anchor_count']}_anchor(s):"
                "functional_units_now_on_bridge_anchors")
        if bridge_now != ordinary_now:
            motifs.append(
                f"bridge_functional_{bridge_now}_vs_ordinary_{ordinary_now}:"
                "cadential_root_third_promotions_change_the_count")
        entries.append({
            "file": rel_path,
            "historical_blob": blob,
            "vc_blob_sha1": blob_now,
            "blob_matches_historical_table": blob_ok,
            "historical_attacks": attacks,
            "attacks_now": row.get("attacks"),
            "historical_ordinary_anchors": ordinary_anchors,
            "ordinary_anchors_now": row.get("ordinary_anchors"),
            "ordinary_anchor_count_scope_now": row.get("ordinary_anchor_count_scope"),
            "promoted_anchor_count_now": row.get("promoted_anchor_count"),
            "historical_units": units_then,
            "ordinary_functional_units_now": ordinary_now,
            "bridge_functional_units_now": bridge_now,
            "ordinary_plagal_candidates_now": row.get("ordinary_plagal_candidates"),
            "bridge_plagal_candidates_now": row.get("bridge_plagal_candidates"),
            "boundary_relations_now": row.get("boundary_relations"),
            "ush_partition_count_now": row.get("ush_partition_count"),
            "status_now": row.get("status"),
            "difference_motifs": motifs,
        })
    if total_then != HISTORICAL_NINE_UNITS:
        fail(f"historical_nine_table_total:{total_then}!=21")
    summary = {
        "historical_units_total": total_then,
        "ordinary_functional_units_now_total": total_ordinary_now,
        "bridge_functional_units_now_total": total_bridge_now,
        "ordinary_matches_historical": total_ordinary_now == total_then,
        "entries": entries,
        "motif_rule": (
            "A difference between the historical table (ordinary anchors, "
            "functional units only) and the current sweep is named per file "
            "above. The current detector perimeter additionally runs on "
            "bridge anchors (cadential root-third promotions), emits "
            "plagal candidates, boundary relations and candidate USH "
            "partitions; those layers are counted separately and never "
            "merged into the historical functional-unit total."),
    }
    return summary


def run_h29_reproduction() -> dict:
    spec = importlib.util.spec_from_file_location(
        "h29_convergence_execution",
        ROOT / "analysis/validation/h29_convergence_execution.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    mb_before = list(mod.FAILURES)
    units_before = units_after = 0
    for case in mod.BRIDGE_CASES:
        row = mod.run_bridge_case(case)
        units_before += row.get("units_before") or 0
        units_after += row.get("units_after") or 0
    new_failures = mod.FAILURES[len(mb_before):]
    if (units_before, units_after) != HISTORICAL_BRIDGE_UNITS:
        fail(f"h29_units_reproduction:{units_before}->{units_after}!=24->33")
    for f in new_failures:
        fail(f"h29_reproduction:{f}")
    return {"units_before_after": [units_before, units_after],
            "bridge_failures": new_failures}


def main() -> int:
    output_path = None
    args = sys.argv[1:]
    if "--output" in args:
        i = args.index("--output")
        if i + 1 >= len(args):
            print("--output requires a path", file=sys.stderr)
            return 2
        output_path = Path(args[i + 1])
        if not output_path.is_absolute():
            output_path = (ROOT / output_path).resolve()
        # Refuse to write anywhere inside the repository tree.
        try:
            output_path.relative_to(ROOT)
            print(f"refusing to write report inside repository: {output_path}",
                  file=sys.stderr)
            return 2
        except ValueError:
            pass

    files = sorted(
        p.relative_to(ROOT).as_posix()
        for p in (ROOT / "docs" / "courses").rglob("*")
        if p.is_file() and p.suffix.lower() in (".mid", ".midi"))
    if not files:
        fail("sweep_no_midi_found")

    rows = []
    started = time.time()
    for rel_path in files:
        row = sweep_file(rel_path)
        rows.append(row)
        emit(row)
    elapsed = round(time.time() - started, 3)

    rows_by_file = {r["file"]: r for r in rows}
    named = check_named_cases(rows_by_file)
    historical = check_historical_nine(rows_by_file)
    repro = run_h29_reproduction()
    emit({"h32_named_cases": named})
    emit({"h32_historical_nine": historical})
    emit({"h32_h29_reproduction": repro})

    # OLART-234 isolated-pair assertion (plagal lot witnesses).
    for rel_path, expected_spans in OLART_ISOLATED.items():
        got = [d["span_ticks"] for d in
               (rows_by_file.get(rel_path) or {}).get("isolated_plagal_bridge") or []]
        if got != expected_spans:
            fail(f"olart_isolated_plagal:{rel_path}:{got}!={expected_spans}")

    observed = [r for r in rows if r["status"] == "observed"]
    blocked_rows = [r for r in rows if r["status"] == "budget_blocked"]
    failed_rows = [r for r in rows if r["status"] == "echec_motive"]
    isolated_bridge = [
        {"file": r["file"], **d} for r in rows
        for d in r.get("isolated_plagal_bridge") or []]
    isolated_ordinary = [
        {"file": r["file"], **d} for r in rows
        for d in r.get("isolated_plagal_ordinary") or []]
    historical_files = {entry[0] for entry in HISTORICAL_NINE}
    isolated_new = [d for d in isolated_bridge
                    if d["file"] not in historical_files]

    ok = not FAILURES
    summary = {
        "h32_corpus_sweep": {
            "status": "complete" if ok else "echec",
            "promoted_status": bool(ok),
            "files_swept": len(rows),
            "files_observed": len(observed),
            "files_budget_blocked": len(blocked_rows),
            "files_echec_motive": len(failed_rows),
            "elapsed_seconds": elapsed,
            "attacks_total": sum(r.get("attacks") or 0 for r in rows),
            "ordinary_anchors_total": sum(r.get("ordinary_anchors") or 0 for r in rows),
            "ordinary_functional_units_total": sum(
                r.get("ordinary_functional_units") or 0 for r in rows),
            "bridge_functional_units_total": sum(
                r.get("bridge_functional_units") or 0 for r in rows),
            "ordinary_plagal_candidates_total": sum(
                r.get("ordinary_plagal_candidates") or 0 for r in rows),
            "bridge_plagal_candidates_total": sum(
                r.get("bridge_plagal_candidates") or 0 for r in rows),
            "boundary_relations_total_bridge": sum(
                r.get("boundary_relations") or 0 for r in rows),
            "ush_partitions_total_bridge": sum(
                r.get("ush_partition_count") or 0 for r in rows),
            "zero_unit_files_observed": sum(
                1 for r in observed
                if not (r.get("bridge_functional_units") or 0)
                and not (r.get("bridge_plagal_candidates") or 0)),
            "isolated_plagal_bridge_total": len(isolated_bridge),
            "isolated_plagal_ordinary_total": len(isolated_ordinary),
            "isolated_plagal_files_bridge": sorted(
                {d["file"] for d in isolated_bridge}),
            "isolated_plagal_new_vs_historical_nine": isolated_new,
            "budget_blocked_files": [
                {"file": r["file"], "blocked_budgets": r.get("blocked_budgets")}
                for r in blocked_rows],
            "echec_motive_files": [
                {"file": r["file"], "failure": r.get("failure")}
                for r in failed_rows],
            "named_cases": named,
            "historical_nine": historical,
            "h29_units_before_after_reproduced": repro["units_before_after"],
            "failures": FAILURES,
            "limits": [
                "Counts are native-kernel outputs on the stated anchor basis "
                "(ordinary coattack anchors >=3 pitch classes, or bridge "
                "anchors = ordinary + promoted cadential root-third "
                "arrivals), with the kernel budgets (4096 anchors; 512 "
                "units / 4096 boundary rows; USH enumeration bounds) and "
                "horizons (12 anchor edges, 4 quarters per onset gap). No "
                "count is an independent truth about the repertoire.",
                "A zero unit count on an observed file means no candidate "
                "satisfies the native kernel conditions on this sweep; "
                "per-file zero_units_note distinguishes no pitched attack, "
                "no coattack anchor, and anchors without candidate. It is "
                "never an absence of musical structure.",
                "Budget-blocked layers (blocked_*/truncated_*) are named "
                "per file and counted as budget_blocked, never as absence; "
                "truncation of the USH enumeration does not negate units "
                "or boundary relations already emitted.",
                "Plagal candidates (surrounding-tonic or isolated "
                "preparation-tonic) are bounded preparation-to-tonic "
                "candidates only: no cadence, phrase boundary or closure "
                "is established for any of them, and isolated pairs are "
                "distinct from functional units in every count.",
                "Boundary relations are anchor-index geometry between "
                "candidate units of the same sweep; candidate USH "
                "partitions are maximal compatible chains. Neither "
                "establishes a phrase boundary, a global segmentation, a "
                "tonal center or a modulation; concurrent readings are "
                "preserved unmerged.",
                "The historical nine-file table and the 24->33 bridge "
                "totals are reproduced as named comparisons; every "
                "difference carries its perimeter motif (ordinary vs "
                "bridge anchors, functional-only vs plagal-inclusive "
                "counting, added H32 layers) instead of being absorbed.",
                "Fingerprints are git blob SHA-1 recomputed from the "
                "bytes on this checkout; they verify the swept bytes "
                "against the nine historical blobs and record the current "
                "corpus state, without promoting any file's status.",
                "This sweep runs functional_units, boundary_relations and "
                "ush_candidate_partitions through jazz_voicing_context "
                "plus a direct ordinary-anchor kernel pass; it does not "
                "run aural, score, lyric or cultural judgement, and no "
                "unit count certifies a musical competence.",
            ],
        }
    }
    emit(summary)

    if output_path is not None:
        report_rows = []
        for r in rows:
            clean = {k: v for k, v in r.items() if not k.startswith("_")}
            report_rows.append(clean)
        payload = {
            "files": report_rows,
            "named_cases": named,
            "historical_nine": historical,
            "h29_reproduction": repro,
            "summary": summary["h32_corpus_sweep"],
        }
        output_path.parent.mkdir(parents=True, exist_ok=True)
        output_path.write_text(
            json.dumps(payload, ensure_ascii=False, indent=1, default=str),
            encoding="utf-8")

    if not ok:
        print("H32 corpus sweep FAILED: " + "; ".join(FAILURES), file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
