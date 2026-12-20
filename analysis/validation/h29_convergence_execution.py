"""H29: native reproduction of the historical memory and cadential-bridge witnesses.

Read-only over the repository MIDI files. Each file is checked against its
git blob SHA-1 before the native engine runs. The script fails with a named
reason (non-zero exit, ``status: echec`` and no promoted status) if a blob
differs, if a historical observation is missing, or if any count diverges.

Memory part (-- the four historical observations of
``analysis/examples/memory-harmonic-execution.md`` -- exercised through the
native ``memory_context`` detector on the two OLART-234 studies, context
length 4 only, the published historical perimeter):

- exemple.mid at ticks 12960 and 20640: current sonority G7
  [55, 62, 65, 71], dominant root 7, expected target C (pc 0). At 12960 the
  only historical destinations (recent and long) are C major
  [48, 60, 64, 72] with arrival mode major; the retrospective actual
  arrival [45, 60, 64, 72] (A minor) is deceptive-compatible in C major
  (``major_key_deceptive_compatible`` true, no arrival mode). At 20640 the
  recent scope contains only A minor [45, 60, 64, 72]
  (deceptive-compatible, no arrival mode), the long scope contains both
  A minor and C major [48, 60, 64, 72] (arrival mode major), and the
  retrospective actual arrival is C major.
- double-retour-chez-haydn.mid at ticks 24000 and 26400: current sonority
  B7 [47, 57, 63, 78], dominant root 11, expected target E (pc 4). At 24000
  the only historical (long) destination is [44, 59, 64, 76], an E-major
  collection on G# whose ``arrival_modes`` is empty (the existing tonal
  core does not recognise a root-position arrival there); the retrospective
  actual arrival is that same unrecognised collection. At 26400 the
  historical destination and the retrospective actual arrival converge on
  root-position E major [40, 59, 68, 76] with arrival mode major.

Cadential-bridge part (-- the ten promotions, 24->33 units and 45->63
formula readings of ``analysis/examples/cadential-anchor-alignment-execution.md``
-- exercised through the native ``jazz_voicing_context`` detector on the
ten pedagogical MIDI, with the before counts recomputed in the same run
from the ordinary three-class anchors through the same native
``functional_units`` / ``harmonic_syntax`` kernels):

- promotions are the ``promoted_root_third_arrival`` alignments; the
  non-promotions stay explicit (``both_collections_already_observed``,
  ``inverted_endpoint_not_promoted``, ``missing_or_nonmatching_coattack_endpoint``,
  ``active_and_coattack_collections_differ``), in particular HR-214 (modal
  passage: no alignment, no promotion) and HR-213 (jazz sevenths: no
  alignment, no promotion).
- promoted destinations are root-third dyads (two pitch classes, root in
  the bass, third of the stated mode, fifth absent) reached from a
  root-position dominant coattack whose collection is concordant with the
  literal active events on both endpoints; the bridge evidence
  (``no_independent_confirmation``) is preserved, never upgraded.

This script is not a test suite. It only runs the native engine on the
verified witnesses and asserts the historical invariants. Run from the
repository root: ``python analysis/validation/h29_convergence_execution.py``.
On success it prints one JSON line per witness plus a final summary line
with ``status: complete``; on failure it prints the named failures and
exits non-zero without any promoted status.
"""
from __future__ import annotations

import hashlib
import json
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
ANALYSIS = ROOT / "analysis"
if str(ANALYSIS) not in sys.path:
    sys.path.insert(0, str(ANALYSIS))

from anamu_analysis.midi_io import read_midi
from anamu_analysis.detectors import (
    memory_context,
    jazz_voicing_context,
    harmonic_paths,
)
from anamu_analysis.functional_units import functional_units
from anamu_analysis.harmonic_syntax import harmonic_syntax

FAILURES: list[str] = []


def fail(reason: str) -> None:
    FAILURES.append(reason)


def emit(obj: dict) -> None:
    print(json.dumps(obj, ensure_ascii=False, allow_nan=False, default=str), flush=True)


def blob_sha(raw: bytes) -> str:
    return hashlib.sha1(b"blob " + str(len(raw)).encode() + b"\0" + raw).hexdigest()


def verify_blob(rel_path: str, expected_sha: str) -> bool:
    """Named failure ``blob_mismatch:<path>`` if the git blob differs."""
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


# ---------------------------------------------------------------------------
# Memory witnesses (historical perimeter: ensemble, context_groups == 4)
# ---------------------------------------------------------------------------

MEMORY_CASES = [
    {
        "file": "docs/courses/berklee-online/OLART-234/exemple.mid",
        "blob": "b09c0a7f89583904efbe81279de9be170f622ad0",
        "attacks": 57,
        "expected_harmonic_observations": 4,
        "queries": [
            {
                "tick": 12960,
                "current_keys": [55, 62, 65, 71],
                "dominant_root_pc": 7,
                "expected_target_pc": 0,
                "recent_destinations": [([48, 60, 64, 72], ["major"], False)],
                "long_destinations": [([48, 60, 64, 72], ["major"], False)],
                "actual_keys": [45, 60, 64, 72],
                "actual_arrival_modes": [],
                "actual_deceptive": True,
            },
            {
                "tick": 20640,
                "current_keys": [55, 62, 65, 71],
                "dominant_root_pc": 7,
                "expected_target_pc": 0,
                "recent_destinations": [([45, 60, 64, 72], [], True)],
                "long_destinations": [
                    ([45, 60, 64, 72], [], True),
                    ([48, 60, 64, 72], ["major"], False),
                ],
                "actual_keys": [48, 60, 64, 72],
                "actual_arrival_modes": ["major"],
                "actual_deceptive": False,
            },
        ],
    },
    {
        "file": "docs/courses/berklee-online/OLART-234/double-retour-chez-haydn.mid",
        "blob": "5bd0835d0a12fe51f9fc2e52a1548368dc42cccb",
        "attacks": 179,
        "expected_harmonic_observations": 12,
        "queries": [
            {
                "tick": 24000,
                "current_keys": [47, 57, 63, 78],
                "dominant_root_pc": 11,
                "expected_target_pc": 4,
                "recent_destinations": [],
                "long_destinations": [([44, 59, 64, 76], [], False)],
                "actual_keys": [44, 59, 64, 76],
                "actual_arrival_modes": [],
                "actual_deceptive": False,
            },
            {
                "tick": 26400,
                "current_keys": [47, 57, 63, 78],
                "dominant_root_pc": 11,
                "expected_target_pc": 4,
                "recent_destinations": [],
                "long_destinations": [([40, 59, 68, 76], ["major"], False)],
                "actual_keys": [40, 59, 68, 76],
                "actual_arrival_modes": ["major"],
                "actual_deceptive": False,
            },
        ],
    },
]


def destination_signature(destinations):
    """(keys, arrival_modes, deceptive) triples, order-insensitive."""
    sig = set()
    for keys, modes, deceptive in destinations:
        sig.add((tuple(keys), tuple(modes), bool(deceptive)))
    return sig


def witness_destinations(obs_scope_candidates):
    """Historical destinations witnessed under one memory scope.

    Every witness must concern the same seventh root (``same_seventh_root``);
    a ``not_comparable`` witness is a named divergence here because the
    historical perimeter only published comparable seventh destinations.
    """
    out = []
    for cand in obs_scope_candidates:
        for w in cand["witnesses"]:
            if w["status"] != "same_seventh_root" or w["destination"] is None:
                fail(f"memory_witness_not_comparable:{w['status']}")
                continue
            rel = w["relation"] or {}
            out.append((tuple(w["destination"]["keys"]),
                        tuple(rel.get("arrival_modes") or []),
                        bool(rel.get("major_key_deceptive_compatible"))))
    return set(out)


def run_memory_case(case) -> dict:
    rel_path = case["file"]
    if not verify_blob(rel_path, case["blob"]):
        return {"file": rel_path, "status": "echec", "reason": f"blob_mismatch:{rel_path}"}
    features = read_midi(ROOT / rel_path, "gm1")
    attacks = attack_count(features)
    if attacks != case["attacks"]:
        fail(f"memory_attack_count:{rel_path}:{attacks}!={case['attacks']}")
    observations = memory_context(features)
    harmonic = [o for o in observations if o["kind"] == "memory_harmonic_destination"]
    if len(harmonic) != case["expected_harmonic_observations"]:
        fail(f"memory_harmonic_observation_count:{rel_path}:{len(harmonic)}"
             f"!={case['expected_harmonic_observations']}")

    found = []
    for expected in case["queries"]:
        tick = expected["tick"]
        # Historical perimeter: context_groups == 4, ensemble scope.
        matches = [o for o in harmonic
                   if o["observed"]["query_tick"] == tick
                   and o["observed"]["context_groups"] == 4]
        if len(matches) != 1:
            fail(f"memory_query_missing_or_duplicated:{rel_path}:{tick}:n={len(matches)}")
            continue
        d = matches[0]["observed"]
        if d["current"]["keys"] != expected["current_keys"]:
            fail(f"memory_current_sonority:{rel_path}:{tick}:{d['current']['keys']}"
                 f"!={expected['current_keys']}")
        if d["dominant_root_pc"] != expected["dominant_root_pc"]:
            fail(f"memory_dominant_root:{rel_path}:{tick}:{d['dominant_root_pc']}"
                 f"!={expected['dominant_root_pc']}")
        if d["expected_target_pc"] != expected["expected_target_pc"]:
            fail(f"memory_expected_target:{rel_path}:{tick}:{d['expected_target_pc']}"
                 f"!={expected['expected_target_pc']}")
        scopes = {s["scope"]: s for s in d["scopes"]}
        for scope_name, expected_dests in (
                ("recent", expected["recent_destinations"]),
                ("long", expected["long_destinations"])):
            if scope_name not in scopes:
                if expected_dests:
                    fail(f"memory_scope_absent:{rel_path}:{tick}:{scope_name}")
                continue
            got = witness_destinations(scopes[scope_name]["candidates"])
            want = destination_signature(expected_dests)
            if got != want:
                fail(f"memory_destinations:{rel_path}:{tick}:{scope_name}:{sorted(got)}!={sorted(want)}")
        actual = d.get("retrospective_actual") or {}
        dest = (actual.get("destination") or {}).get("keys")
        rel = actual.get("relation") or {}
        if dest != expected["actual_keys"]:
            fail(f"memory_actual_destination:{rel_path}:{tick}:{dest}!={expected['actual_keys']}")
        if (rel.get("arrival_modes") or []) != expected["actual_arrival_modes"]:
            fail(f"memory_actual_arrival_modes:{rel_path}:{tick}:{rel.get('arrival_modes')}"
                 f"!={expected['actual_arrival_modes']}")
        if bool(rel.get("major_key_deceptive_compatible")) != expected["actual_deceptive"]:
            fail(f"memory_actual_deceptive:{rel_path}:{tick}:"
                 f"{rel.get('major_key_deceptive_compatible')}!={expected['actual_deceptive']}")
        found.append({
            "tick": tick,
            "current_keys": d["current"]["keys"],
            "dominant_root_pc": d["dominant_root_pc"],
            "expected_target_pc": d["expected_target_pc"],
            "recent_destinations": sorted(
                [list(k) for k, _, _ in
                 (witness_destinations(scopes["recent"]["candidates"]) if "recent" in scopes else set())]),
            "long_destinations": sorted(
                [list(k) for k, _, _ in witness_destinations(scopes["long"]["candidates"])]),
            "actual_keys": dest,
            "actual_arrival_modes": rel.get("arrival_modes"),
            "actual_deceptive_compatible": rel.get("major_key_deceptive_compatible"),
        })
    return {
        "file": rel_path,
        "blob_sha1": case["blob"],
        "attacks": attacks,
        "harmonic_observations": len(harmonic),
        "historical_queries_context4": found,
    }


# ---------------------------------------------------------------------------
# Cadential bridge witnesses (ten pedagogical MIDI)
# ---------------------------------------------------------------------------

BRIDGE_CASES = [
    # file, blob, attacks, promotions, units avant, units après, formules avant, formules après
    ("docs/courses/berklee/CM-211/six-quartes-trois-fonctions.mid",
     "903eba91fc5867c8d6389a128cdbb040e8fef521", 108, 0, 7, 7, 12, 12),
    ("docs/courses/mcgill/MUTH-251/exemple.mid",
     "eeba8bf3a0337b88424b4014a722d202befcf760", 22, 0, 1, 1, 0, 0),
    ("docs/courses/berklee/HR-214/exemple.mid",
     "ba02e2c01adf996765433944420a868f5a756d28", 64, 0, 0, 0, 0, 0),
    ("docs/courses/udem/MTE-1221/meme-touche-fa-diese-sol-bemol.mid",
     "17700a57c7d95f4dfb825c63042113fa8970d928", 64, 1, 4, 5, 8, 8),
    ("docs/courses/berklee-online/OLART-234/cadencer-sans-conclure.mid",
     "87448c2edcdd58508b2e5c509a8155a259decf68", 108, 5, 1, 5, 2, 13),
    ("docs/courses/berklee/CM-212/tonicisation-ou-region-en-sol.mid",
     "6303dfee2f152a3158213ff471cd490a168e9e7e", 132, 4, 5, 9, 14, 21),
    ("docs/courses/berklee/CM-227/exemple.mid",
     "bacd38e1defbafc97003df379972b9c52ec7538b", 17, 0, 1, 1, 2, 2),
    ("docs/courses/mcgill/MUTH-251/diminue-ornement-ou-dominante.mid",
     "8f41d6c7c4aed04d3ac0dcbb8084ada742d68752", 64, 0, 2, 2, 3, 3),
    ("docs/courses/berklee/CM-212/exemple.mid",
     "b2101b340652b80c0295bfd536bc4f6dc66af07a", 15, 0, 2, 2, 3, 3),
    ("docs/courses/berklee/HR-213/exemple.mid",
     "3d8f53e6a5205a34146cbeb06063894123bdc506", 30, 0, 1, 1, 1, 1),
]

# Historical promoted arrivals: (file, arrival_tick) -> (target_pc, modes, arrival_keys)
EXPECTED_PROMOTIONS = {
    ("docs/courses/berklee-online/OLART-234/cadencer-sans-conclure.mid", 2880): (2, ["minor"], [38, 50, 53, 62]),
    ("docs/courses/berklee-online/OLART-234/cadencer-sans-conclure.mid", 5760): (2, ["minor"], [38, 50, 53, 62]),
    ("docs/courses/berklee-online/OLART-234/cadencer-sans-conclure.mid", 12480): (2, ["minor"], [38, 50, 53, 62]),
    ("docs/courses/berklee-online/OLART-234/cadencer-sans-conclure.mid", 15360): (0, ["minor"], [36, 48, 51, 60]),
    ("docs/courses/berklee-online/OLART-234/cadencer-sans-conclure.mid", 19200): (2, ["minor"], [38, 50, 53, 62]),
    ("docs/courses/berklee/CM-212/tonicisation-ou-region-en-sol.mid", 11520): (7, ["major"], [43, 55, 59, 67]),
    ("docs/courses/berklee/CM-212/tonicisation-ou-region-en-sol.mid", 44160): (7, ["major"], [43, 55, 59, 67]),
    ("docs/courses/berklee/CM-212/tonicisation-ou-region-en-sol.mid", 51840): (7, ["major"], [43, 55, 59, 67]),
    ("docs/courses/berklee/CM-212/tonicisation-ou-region-en-sol.mid", 61440): (7, ["major"], [43, 55, 59, 67]),
    ("docs/courses/udem/MTE-1221/meme-touche-fa-diese-sol-bemol.mid", 26880): (1, ["major"], [49, 53, 61, 65]),
}


def check_promoted(rel_path: str, row: dict) -> None:
    """Root-third discipline of one ``promoted_root_third_arrival`` alignment."""
    support = row["support"]
    ce = row["cadential_evidence"]
    arrival_keys = row["arrival_frame"]["keys"]
    source_keys = row["source_frame"]["keys"]
    if row.get("no_independent_confirmation") != "same_encoded_events":
        fail(f"bridge_independent_confirmation_upgraded:{rel_path}:{support['arrival_tick']}")
    if not row["source_collection_concordant"] or not row["destination_collection_concordant"]:
        fail(f"bridge_collection_not_concordant:{rel_path}:{support['arrival_tick']}")
    if not (ce.get("dominant_root_position") and ce.get("arrival_tonic_in_bass")):
        fail(f"bridge_not_root_position:{rel_path}:{support['arrival_tick']}")
    pcs = {k % 12 for k in arrival_keys}
    target = support["target_pc"]
    if min(arrival_keys) % 12 != target:
        fail(f"bridge_root_not_in_bass:{rel_path}:{support['arrival_tick']}")
    if len(pcs) != 2:
        fail(f"bridge_destination_not_root_third:{rel_path}:{support['arrival_tick']}:{sorted(pcs)}")
    expected_pcs = None
    for mode in support["modes"]:
        third = 4 if mode == "major" else 3
        if pcs == {(target) % 12, (target + third) % 12}:
            expected_pcs = pcs
            break
    if expected_pcs is None:
        fail(f"bridge_third_class_mismatch:{rel_path}:{support['arrival_tick']}:{sorted(pcs)}")
    if 7 in {(p - target) % 12 for p in pcs}:
        fail(f"bridge_fifth_invented:{rel_path}:{support['arrival_tick']}")
    if not row["missing_fifth_modes"]:
        fail(f"bridge_missing_fifth_modes_empty:{rel_path}:{support['arrival_tick']}")
    # Source must be a root-position dominant coattack collection.
    src_target = (support["target_pc"] - 5) % 12
    if min(source_keys) % 12 != src_target:
        # source bass is the dominant root for V7/V shapes in this corpus
        if min(source_keys) % 12 != (target + 7) % 12:
            fail(f"bridge_source_bass_not_dominant_root:{rel_path}:{support['arrival_tick']}")


def run_bridge_case(case) -> dict:
    rel_path, sha, exp_attacks, exp_prom, exp_u0, exp_u1, exp_f0, exp_f1 = case
    if not verify_blob(rel_path, sha):
        return {"file": rel_path, "status": "echec", "reason": f"blob_mismatch:{rel_path}"}
    features = read_midi(ROOT / rel_path, "gm1")
    attacks = attack_count(features)
    if attacks != exp_attacks:
        fail(f"bridge_attack_count:{rel_path}:{attacks}!={exp_attacks}")

    observations = jazz_voicing_context(features)
    def by_kind(kind):
        return [o for o in observations if o["kind"] == kind]

    align_scope = by_kind("cadential_anchor_alignment_scope")
    if len(align_scope) != 1:
        fail(f"bridge_alignment_scope_count:{rel_path}:{len(align_scope)}")
        align_scope_row = {}
    else:
        align_scope_row = align_scope[0]["observed"]
    unit_scope = by_kind("functional_unit_scope")
    syntax_scope = by_kind("harmonic_syntax_scope")
    alignments = [o["observed"] for o in by_kind("cadential_anchor_alignment")]
    promoted = [r for r in alignments if r["status"] == "promoted_root_third_arrival"]
    status_counts = Counter(r["status"] for r in alignments)

    if align_scope_row.get("promoted_anchor_count") != exp_prom:
        fail(f"bridge_promoted_anchor_count:{rel_path}:"
             f"{align_scope_row.get('promoted_anchor_count')}!={exp_prom}")
    if len(promoted) != exp_prom:
        fail(f"bridge_promoted_relation_count:{rel_path}:{len(promoted)}!={exp_prom}")
    for row in promoted:
        check_promoted(rel_path, row)
        key = (rel_path, row["support"]["arrival_tick"])
        expected = EXPECTED_PROMOTIONS.get(key)
        if expected is None:
            fail(f"bridge_unexpected_promotion:{rel_path}:{row['support']['arrival_tick']}")
        else:
            tgt, modes, keys = expected
            if row["support"]["target_pc"] != tgt or row["support"]["modes"] != modes \
                    or row["arrival_frame"]["keys"] != keys:
                fail(f"bridge_promotion_identity:{rel_path}:{row['support']['arrival_tick']}:"
                     f"{row['support']}!={expected}")
    for (f, tick) in EXPECTED_PROMOTIONS:
        if f == rel_path and tick not in {r["support"]["arrival_tick"] for r in promoted}:
            fail(f"bridge_historical_promotion_missing:{rel_path}:{tick}")

    # After counts: native functional units / formula candidates. The
    # detector emits both functional_unit_candidate and
    # plagal_unit_candidate rows; the historical unit count is their sum
    # (CM-211: 4 functional + 3 plagal = 7 before and after).
    unit_obs = [o for o in observations
                if o["kind"] in ("functional_unit_candidate", "plagal_unit_candidate")]
    formula_obs = by_kind("harmonic_formula_candidate")
    units_after = len(unit_obs)
    formulas_after = len(formula_obs)
    unit_scope_row = unit_scope[0]["observed"] if len(unit_scope) == 1 else {}
    if unit_scope_row.get("promoted_anchor_count") != exp_prom:
        fail(f"bridge_unit_scope_promoted:{rel_path}:{unit_scope_row.get('promoted_anchor_count')}!={exp_prom}")
    if units_after != exp_u1:
        fail(f"bridge_units_after:{rel_path}:{units_after}!={exp_u1}")
    if formulas_after != exp_f1:
        fail(f"bridge_formulas_after:{rel_path}:{formulas_after}!={exp_f1}")

    # Before counts: same native kernels on the ordinary three-class anchors.
    if align_scope_row.get("status") == "blocked" or align_scope_row.get("original_anchor_count") is None:
        fail(f"bridge_alignment_scope_blocked:{rel_path}:{align_scope_row.get('status')}")
        units_before = formulas_before = None
    else:
        paths = harmonic_paths(features)
        if paths.get("status") != "observed":
            fail(f"bridge_harmonic_paths_status:{rel_path}:{paths.get('status')}")
            units_before = formulas_before = None
        else:
            units0 = functional_units(paths["anchors"], features["ticks_per_quarter"])
            syntax0 = harmonic_syntax(paths["anchors"], units0, features["ticks_per_quarter"])
            units_before = len(units0["relations"])
            formulas_before = len([r for r in syntax0["relations"]
                                   if r["kind"] == "harmonic_formula_candidate"])
            if units_before != exp_u0:
                fail(f"bridge_units_before:{rel_path}:{units_before}!={exp_u0}")
            if formulas_before != exp_f0:
                fail(f"bridge_formulas_before:{rel_path}:{formulas_before}!={exp_f0}")

    # Explicit non-promotions for the named counter-cases.
    if rel_path.endswith("HR-214/exemple.mid"):
        if alignments or exp_prom != 0:
            fail(f"bridge_hr214_modal_promoted:{len(alignments)}")
    if rel_path.endswith("HR-213/exemple.mid"):
        if promoted:
            fail(f"bridge_hr213_jazz_promoted:{len(promoted)}")

    promotion_rows = []
    for r in promoted:
        promotion_rows.append({
            "arrival_tick": r["support"]["arrival_tick"],
            "target_pc": r["support"]["target_pc"],
            "modes": r["support"]["modes"],
            "arrival_keys": r["arrival_frame"]["keys"],
            "source_tick": r["support"]["source_tick"],
            "missing_fifth_modes": r["missing_fifth_modes"],
        })
    promotion_rows.sort(key=lambda r: r["arrival_tick"])

    return {
        "file": rel_path,
        "blob_sha1": sha,
        "attacks": attacks,
        "promotions": exp_prom,
        "promoted_anchor_count": align_scope_row.get("promoted_anchor_count"),
        "original_anchor_count": align_scope_row.get("original_anchor_count"),
        "alignment_statuses": dict(status_counts),
        "units_before": units_before,
        "units_after": units_after,
        "formulas_before": formulas_before,
        "formulas_after": formulas_after,
        "promotion_ticks": [r["arrival_tick"] for r in promotion_rows],
        "promotions_detail": promotion_rows,
        "no_independent_confirmation": "same_encoded_events",
    }


def main() -> int:
    memory_rows = []
    for case in MEMORY_CASES:
        row = run_memory_case(case)
        memory_rows.append(row)
        emit(row)

    bridge_rows = []
    for case in BRIDGE_CASES:
        row = run_bridge_case(case)
        bridge_rows.append(row)
        emit(row)

    total_promotions = sum(r.get("promotions") or 0 for r in bridge_rows)
    units_before = sum(r.get("units_before") or 0 for r in bridge_rows)
    units_after = sum(r.get("units_after") or 0 for r in bridge_rows)
    formulas_before = sum(r.get("formulas_before") or 0 for r in bridge_rows)
    formulas_after = sum(r.get("formulas_after") or 0 for r in bridge_rows)

    if total_promotions != 10:
        fail(f"bridge_total_promotions:{total_promotions}!=10")
    if (units_before, units_after) != (24, 33):
        fail(f"bridge_total_units:{units_before}->{units_after}!=24->33")
    if (formulas_before, formulas_after) != (45, 63):
        fail(f"bridge_total_formulas:{formulas_before}->{formulas_after}!=45->63")

    ok = not FAILURES
    summary = {
        "h29_convergence": {
            "status": "complete" if ok else "echec",
            "promoted_status": bool(ok),
            "memory": memory_rows,
            "bridge": bridge_rows,
            "bridge_totals": {
                "promotions": total_promotions,
                "units_before_after": [units_before, units_after],
                "formulas_before_after": [formulas_before, formulas_after],
            },
            "failures": FAILURES,
            "limits": [
                "Native detectors only (memory_context, jazz_voicing_context and the "
                "same functional_units/harmonic_syntax kernels on ordinary anchors for "
                "the before counts); no local adapter, no new musical mechanism.",
                "Memory destinations are witnessed historical sonorities under the "
                "same seventh root, not predictions; retrospective actual arrivals "
                "are evaluated after the fact and are not selected by the memory.",
                "The E-major collection on G# at Haydn tick 24000 keeps empty "
                "arrival_modes natively: the tonal core does not recognise a "
                "root-position arrival there, and this validation does not upgrade it.",
                "Bridge alignments share the same encoded events as the cadential "
                "arrivals (no_independent_confirmation=same_encoded_events); counts "
                "are candidate readings, not independent truths.",
                "No fifth is invented for root-third destinations; inversions and "
                "non-concordant endpoints stay unpromoted and explicit.",
            ],
        }
    }
    emit(summary)
    if not ok:
        print("H29 convergence validation FAILED: " + "; ".join(FAILURES), file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
