"""H32: plagal unit candidates -- CM-211 witnesses and isolated IV/ii-I pairs.

Read-only over the repository MIDI files. Each named file is checked against
its git blob SHA-1 before the native engine runs. The script fails with a
named reason (non-zero exit, ``status: echec`` and no promoted status) if a
blob differs, if an expected plagal candidate is missing or unexpected, if
any plagal candidate claims a cadence, phrase boundary or closure, carries a
dominant-to-target at its preparation anchor, or loses its explicit tonic,
mode and preparation degree.

Scope of the witnesses, all executed through the native
``jazz_voicing_context`` detector (which runs ``functional_units`` on the
bridge anchors):

- CM-211 ``six-quartes-trois-fonctions.mid``: the three surrounding-tonic
  plagal candidates already emitted before this lot are located by tick and
  qualified from their anchor context (preceding functional terminal, next
  linked anchor, last-anchor position). The historical h29 count for this
  file is preserved exactly: 4 functional + 3 plagal = 7 units. The
  reinterpretation of the cadential six-four at tick 11520 to the dominant
  triad at 12480 as an isolated IV-I in G is *not* emitted: the tonic anchor
  there is the principal dominant of the C-major unit 7680-13440.
- OLART-234 ``meme-retour-autre-destination.mid``: two isolated root-position
  IV-I pairs in C major (F at 11520-12000 and 21120-21600) are emitted as
  bounded ``plagal_unit_candidate`` rows (``anchor_shape`` =
  ``isolated_preparation_tonic``), beside the pre-existing surrounding-tonic
  candidate at 0-2400. The chained C-G reinterpretations that reuse a plagal
  terminal tonic as preparation stay excluded.
- OLART-234 ``le-second-theme-revient-dabord.mid``: two isolated pairs with
  an inverted preparation (IV with bass_interval 4 in D major) at
  18240-20160 and 29760-31680, examined as internal progressions.
- OLART-234 ``cadencer-sans-conclure.mid``: no isolated candidate at
  13920-14400 (Gm-Fm): the F minor anchor starts a C-minor functional unit
  on the bridge anchors and, on the ordinary anchors, itself reads as iv
  toward the following G7 dominant in C minor, so the pair is a subordinate
  reading inside another center on either anchor basis.
- CM-211 / CM-212 (both files) and the nine MIDI of the historical
  functional-units lot: counted, with no plagal candidate expected anywhere
  except CM-211.
- IV-V-I counter-cases: in CM-211 the F-G7-C spans ending at 24960 and 42240
  are functional units, and no plagal candidate ends on those tonics from
  the dominant anchor. The same check is repeated on the three consecutive
  real CM-211 anchors (F, G7, C) fed to the native ``functional_units``
  kernel as an extracted-anchor counter-case.

This script is not a test suite. It only runs the native engine on the
verified witnesses. Run from the repository root:
``python analysis/validation/h32_plagal_execution.py``.
On success it prints one JSON line per file plus a final summary line with
``status: complete``; on failure it prints the named failures and exits
non-zero without any promoted status.
"""
from __future__ import annotations

import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
ANALYSIS = ROOT / "analysis"
if str(ANALYSIS) not in sys.path:
    sys.path.insert(0, str(ANALYSIS))

from anamu_analysis.midi_io import read_midi
from anamu_analysis.detectors import jazz_voicing_context, pitched_segments
from anamu_analysis.harmonic_paths import harmonic_paths, harmonic_anchors
from anamu_analysis.arrival_bridge import bridge_arrival_anchors
from anamu_analysis.functional_units import functional_units, dominants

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


# (label, file, blob, expected functional units, expected plagal candidates)
# Plagal expectation: (span_ticks, anchor_shape, tonic_pc, mode, preparation_degrees)
CASES = [
    ("CM-211 six-quartes", "docs/courses/berklee/CM-211/six-quartes-trois-fonctions.mid",
     "903eba91fc5867c8d6389a128cdbb040e8fef521", 4,
     [([24960, 28800], "surrounding_tonic", 0, "major", [2]),
      ([42240, 46080], "surrounding_tonic", 0, "major", [2]),
      ([46080, 48000], "surrounding_tonic", 0, "major", [4])]),
    ("CM-211 exemple", "docs/courses/berklee/CM-211/exemple.mid",
     "76cc32ea5c5752bb5c10b7fde83cab9879f45f6f", 0, []),
    ("CM-212 exemple", "docs/courses/berklee/CM-212/exemple.mid",
     "b2101b340652b80c0295bfd536bc4f6dc66af07a", 2, []),
    ("CM-212 tonicisation", "docs/courses/berklee/CM-212/tonicisation-ou-region-en-sol.mid",
     "6303dfee2f152a3158213ff471cd490a168e9e7e", 9, []),
    ("OLART-234 exemple", "docs/courses/berklee-online/OLART-234/exemple.mid",
     "b09c0a7f89583904efbe81279de9be170f622ad0", 0, []),
    ("OLART-234 double-retour", "docs/courses/berklee-online/OLART-234/double-retour-chez-haydn.mid",
     "5bd0835d0a12fe51f9fc2e52a1548368dc42cccb", 7, []),
    ("OLART-234 cadencer-sans-conclure", "docs/courses/berklee-online/OLART-234/cadencer-sans-conclure.mid",
     "87448c2edcdd58508b2e5c509a8155a259decf68", 5, []),
    ("OLART-234 la-meme-ligne-devient-la-basse",
     "docs/courses/berklee-online/OLART-234/la-meme-ligne-devient-la-basse.mid",
     "42e1d68190c190207efd08cd021e731f5e4af91e", 1, []),
    ("OLART-234 la-tonique-avant-le-theme",
     "docs/courses/berklee-online/OLART-234/la-tonique-avant-le-theme.mid",
     "9598f9b54f52eae747458f73d9dd42b7ad0fc229", 12, []),
    ("OLART-234 le-cor-devance-lorchestre",
     "docs/courses/berklee-online/OLART-234/le-cor-devance-lorchestre.mid",
     "9e36a11ee981756e7e2d2536d5382822cbf27d3a", 2, []),
    ("OLART-234 le-second-theme-revient-dabord",
     "docs/courses/berklee-online/OLART-234/le-second-theme-revient-dabord.mid",
     "978d8e74da3dd85096bbc9ed529747dc123125f5", 10,
     [([18240, 20160], "isolated_preparation_tonic", 2, "major", [4]),
      ([29760, 31680], "isolated_preparation_tonic", 2, "major", [4])]),
    ("OLART-234 meme-retour-autre-destination",
     "docs/courses/berklee-online/OLART-234/meme-retour-autre-destination.mid",
     "4134b6badf03c3ff668b4398e9b9723b4c50bc16", 6,
     [([0, 2400], "surrounding_tonic", 0, "major", [4]),
      ([11520, 12000], "isolated_preparation_tonic", 0, "major", [4]),
      ([21120, 21600], "isolated_preparation_tonic", 0, "major", [4])]),
    ("OLART-234 relais-du-theme", "docs/courses/berklee-online/OLART-234/relais-du-theme.mid",
     "0cc383526d7517297ed5b0c82d612232b6407557", 0, []),
    ("OLART-234 un-motif-quatre-parcours",
     "docs/courses/berklee-online/OLART-234/un-motif-quatre-parcours.mid",
     "59d0b33412c744b0b42d26b80f869b3e45a26e39", 8, []),
    # Historical functional-units lot (nine MIDI). CM-212/exemple already above.
    ("lot HR-114", "docs/courses/berklee/HR-114/exemple.mid",
     "eeb3fdb800e61bf4d3512419db0eefe60c7a36b9", 2, []),
    ("lot MTE-12042", "docs/courses/udem/MTE-12042/exemple.mid",
     "d9cfd98c3c532c0c672595f4e83b04bab724ce50", 3, []),
    ("lot MUTH-151", "docs/courses/mcgill/MUTH-151/exemple.mid",
     "01d28b82458c73425e26d8c29ee2522f8824df67", 2, []),
    ("lot MTE-12041", "docs/courses/udem/MTE-12041/exemple.mid",
     "9d14c4030e03a5fbefa674efa85fa1491ff85845", 2, []),
    ("lot HR-112", "docs/courses/berklee/HR-112/exemple.mid",
     "d4f4ce1055ef66ef67c9257e08d7284de273464b", 3, []),
    ("lot MTE-1220", "docs/courses/udem/MTE-1220/exemple.mid",
     "01f38833456eb6364afbcf3d908c15592f76f586", 1, []),
    ("lot MUTH-150", "docs/courses/mcgill/MUTH-150/exemple.mid",
     "10b92adfd8f3dbf41b134e7ac860c9526e2f4627", 1, []),
    ("lot HR-212", "docs/courses/berklee/HR-212/dominante-resout-devie-ou-glisse.mid",
     "592bfb038863ab39d81b03fa150dd163644c4dd2", 5, []),
]

# Spans that must stay absent (subordinate or chained reinterpretations).
ABSENT = [
    ("docs/courses/berklee/CM-211/six-quartes-trois-fonctions.mid", [11520, 12480]),
    ("docs/courses/berklee-online/OLART-234/cadencer-sans-conclure.mid", [13920, 14400]),
    ("docs/courses/berklee-online/OLART-234/meme-retour-autre-destination.mid", [2400, 2880]),
    ("docs/courses/berklee-online/OLART-234/meme-retour-autre-destination.mid", [12000, 12480]),
    ("docs/courses/berklee-online/OLART-234/meme-retour-autre-destination.mid", [21600, 22080]),
]

# CM-211 qualification context per plagal span:
# (start_is_functional_terminal, next_gap_ticks_or_None, is_last_anchor,
#  preparation bass_interval)
CM211_CONTEXT = {
    (24960, 28800): (True, 960, False, 3),
    (42240, 46080): (True, 960, False, 3),
    (46080, 48000): (False, None, True, 7),
}


def check_plagal_invariants(label: str, rel_path: str, row: dict) -> None:
    span = row["span_ticks"]
    where = f"{rel_path}:{span}"
    if row.get("cadence") != "not_established":
        fail(f"plagal_cadence_claimed:{where}:{row.get('cadence')}")
    if row.get("phrase_boundary") != "not_established":
        fail(f"plagal_phrase_claimed:{where}:{row.get('phrase_boundary')}")
    if row.get("closure") != "not_established":
        fail(f"plagal_closure_claimed:{where}:{row.get('closure')}")
    if row.get("principal_dominant_index") is not None:
        fail(f"plagal_principal_dominant:{where}")
    if row.get("tonic_in_bass") is not True or row.get("arrival_bass_pc") != row.get("tonic_pc"):
        fail(f"plagal_tonic_not_in_bass:{where}")
    if row.get("target_pc") != row.get("tonic_pc"):
        fail(f"plagal_target_not_explicit:{where}")
    if row.get("mode") not in ("major", "minor"):
        fail(f"plagal_mode_missing:{where}:{row.get('mode')}")
    degrees = row.get("preparation_degrees") or []
    if not degrees or not set(degrees) <= {2, 4}:
        fail(f"plagal_preparation_degree:{where}:{degrees}")
    prep_pos = row["preparation_anchor_index"] - row["start_index"]
    prep_anchor = row["anchors"][prep_pos]
    if prep_anchor["tick"] != row["anchors"][row["arrival_anchor_index"] - row["start_index"]]["tick"] \
            and prep_anchor["tick"] >= row["anchors"][-1]["tick"]:
        fail(f"plagal_anchor_order:{where}")
    for root_pc, _quality in dominants(prep_anchor):
        if (root_pc + 5) % 12 == row["tonic_pc"]:
            fail(f"plagal_dominant_to_target_at_preparation:{where}:root={root_pc}")
    arrival = row["anchors"][-1]
    if arrival["root_pc"] != row["tonic_pc"] or min(arrival["active_keys"]) % 12 != row["tonic_pc"]:
        fail(f"plagal_arrival_root:{where}")


def bridge_anchors(features):
    paths = harmonic_paths(features)
    dyad = harmonic_anchors(features, min_pitch_classes=2)
    bridge = bridge_arrival_anchors(
        [frame for segment in pitched_segments(features) for frame in segment],
        paths["anchors"], dyad)
    return paths["anchors"], bridge["anchors"]


def run_case(case) -> dict:
    label, rel_path, sha, exp_func, exp_plagals = case
    if not verify_blob(rel_path, sha):
        return {"file": rel_path, "label": label, "status": "echec",
                "reason": f"blob_mismatch:{rel_path}"}
    features = read_midi(ROOT / rel_path, "gm1")
    observations = jazz_voicing_context(features)
    units = [o["observed"] for o in observations
             if o["kind"] in ("functional_unit_candidate", "plagal_unit_candidate")]
    funcs = [r for r in units if r["kind"] == "functional_unit_candidate"]
    plagals = [r for r in units if r["kind"] == "plagal_unit_candidate"]
    if len(funcs) != exp_func:
        fail(f"functional_count:{rel_path}:{len(funcs)}!={exp_func}")
    got = [(r["span_ticks"], r["anchor_shape"], r["tonic_pc"], r["mode"],
            r["preparation_degrees"]) for r in plagals]
    if got != [tuple([list(span), shape, tonic, mode, degs])
               for span, shape, tonic, mode, degs in exp_plagals]:
        fail(f"plagal_candidates:{rel_path}:{got}!={exp_plagals}")
    for row in plagals:
        check_plagal_invariants(label, rel_path, row)
    return {
        "label": label,
        "file": rel_path,
        "blob_sha1": sha,
        "end_tick": features["end_tick"],
        "functional_units": len(funcs),
        "plagal_candidates": [
            {"span_ticks": r["span_ticks"], "anchor_shape": r["anchor_shape"],
             "tonic_pc": r["tonic_pc"], "mode": r["mode"],
             "preparation_degrees": r["preparation_degrees"],
             "preparation_bass_intervals": [
                 p["bass_interval"] for p in r["preparation_degree_readings"]
                 if p["degree"] in (2, 4)],
             "arrival_keys": r["anchors"][-1]["keys"],
             "preparation_keys": r["anchors"][r["preparation_anchor_index"] - r["start_index"]]["keys"],
             "cadence": r["cadence"], "phrase_boundary": r["phrase_boundary"],
             "closure": r["closure"]}
            for r in plagals],
    }


def check_cm211_context() -> dict:
    rel_path = "docs/courses/berklee/CM-211/six-quartes-trois-fonctions.mid"
    features = read_midi(ROOT / rel_path, "gm1")
    ordinary, anchors = bridge_anchors(features)
    units = functional_units(anchors, features["ticks_per_quarter"])
    plagals = [r for r in units["relations"] if r["kind"] == "plagal_unit_candidate"]
    contexts = {}
    for row in plagals:
        key = tuple(row["span_ticks"])
        start, end = row["start_index"], row["end_index"]
        start_is_terminal = any(
            u["kind"] == "functional_unit_candidate" and u["end_index"] == start
            for u in units["relations"])
        next_gap = (anchors[end + 1]["tick"] - row["span_ticks"][1]
                    if end + 1 < len(anchors) else None)
        is_last = end == len(anchors) - 1
        bass_interval = next(p["bass_interval"] for p in row["preparation_degree_readings"]
                             if p["degree"] in (2, 4))
        got = (start_is_terminal, next_gap, is_last, bass_interval)
        contexts[str(key)] = {
            "start_is_functional_terminal": start_is_terminal,
            "next_anchor_gap_ticks": next_gap,
            "is_last_anchor": is_last,
            "preparation_bass_interval": bass_interval,
        }
        if CM211_CONTEXT.get(key) != got:
            fail(f"cm211_plagal_context:{key}:{got}!={CM211_CONTEXT.get(key)}")
    # IV-V-I spans in the full file: functional units ending on the tonic,
    # no plagal candidate ending there from the dominant anchor.
    for end_tick, dom_tick in ((24960, 23040), (42240, 40320)):
        if not any(u["kind"] == "functional_unit_candidate" and u["span_ticks"][1] == end_tick
                   for u in units["relations"]):
            fail(f"cm211_iv_vi_functional_missing:{end_tick}")
        for row in plagals:
            prep_tick = row["anchors"][row["preparation_anchor_index"] - row["start_index"]]["tick"]
            if row["span_ticks"][1] == end_tick and prep_tick == dom_tick:
                fail(f"cm211_iv_vi_plagal:{end_tick}:{prep_tick}")
    # Extracted-anchor counter-case: the three consecutive real anchors
    # F (21120), G7 (23040), C (24960) run through the native kernel.
    sub = [dict(a) for a in ordinary[11:14]]
    if [a["tick"] for a in sub] != [21120, 23040, 24960]:
        fail("cm211_countercase_anchor_identity")
    sub_units = functional_units(sub, features["ticks_per_quarter"])
    sub_kinds = [(r["kind"], r["span_ticks"]) for r in sub_units["relations"]]
    if any(r["kind"] == "plagal_unit_candidate" for r in sub_units["relations"]):
        fail(f"cm211_countercase_plagal_emitted:{sub_kinds}")
    if not any(r["kind"] == "functional_unit_candidate" and r["tonic_pc"] == 0
               and r["mode"] == "major" for r in sub_units["relations"]):
        fail(f"cm211_countercase_functional_missing:{sub_kinds}")
    return {
        "cm211_plagal_contexts": contexts,
        "cm211_iv_vi_countercase": {
            "anchor_ticks": [a["tick"] for a in sub],
            "relations": [list(k) for k in sub_kinds],
        },
    }


def main() -> int:
    rows = []
    for case in CASES:
        row = run_case(case)
        rows.append(row)
        emit(row)

    by_file = {r["file"]: r for r in rows if "plagal_candidates" in r}
    for rel_path, span in ABSENT:
        row = by_file.get(rel_path)
        if row is None:
            fail(f"absent_span_file_missing:{rel_path}")
            continue
        if any(p["span_ticks"] == span for p in row["plagal_candidates"]):
            fail(f"plagal_subordinate_or_chained_emitted:{rel_path}:{span}")

    context = check_cm211_context()
    emit(context)

    total_plagal = sum(len(r.get("plagal_candidates") or []) for r in rows)
    isolated = sum(1 for r in rows for p in (r.get("plagal_candidates") or [])
                   if p["anchor_shape"] == "isolated_preparation_tonic")
    cm211 = by_file.get("docs/courses/berklee/CM-211/six-quartes-trois-fonctions.mid") or {}
    cm211_total = (cm211.get("functional_units", 0)
                   + len(cm211.get("plagal_candidates") or []))
    if cm211_total != 7:
        fail(f"cm211_total_units:{cm211_total}!=7")
    if isolated != 4:
        fail(f"isolated_total:{isolated}!=4")
    if total_plagal != 8:
        fail(f"plagal_total_lot:{total_plagal}!=8")

    ok = not FAILURES
    emit({
        "h32_plagal": {
            "status": "complete" if ok else "echec",
            "promoted_status": bool(ok),
            "files": len(rows),
            "plagal_total_in_lot": total_plagal,
            "isolated_plagal_total_in_lot": isolated,
            "cm211_units_functional_plus_plagal": cm211_total,
            "failures": FAILURES,
            "limits": [
                "Native detector only (jazz_voicing_context running functional_units "
                "on bridge anchors); no local adapter and no new segmentation.",
                "Plagal candidates are bounded unit candidates: preparation degree, "
                "mode, explicit target and tonic in the bass are recorded, but no "
                "cadence, phrase boundary or closure is established, and the "
                "cadential classification of anamu/domains/harmony/cadences.py is "
                "not duplicated.",
                "Isolated pairs are suppressed when the tonic anchor belongs to a "
                "functional unit in another center or reads as a predominant toward "
                "the immediately following dominant in another center, when the "
                "preparation anchor is a principal dominant elsewhere, or when it "
                "terminates an earlier plagal candidate; a dominant-to-target at "
                "the preparation anchor always excludes the pair.",
                "CM-211 qualifications come from anchor context only (functional "
                "terminal at the start anchor, next linked anchor, last-anchor "
                "position); a final anchor alone does not establish a boundary.",
                "The extracted-anchor IV-V-I counter-case reuses three consecutive "
                "real CM-211 anchors through the native kernel; it is not a new "
                "MIDI piece and the positive witnesses are full-file executions.",
            ],
        }
    })
    if not ok:
        print("H32 plagal validation FAILED: " + "; ".join(FAILURES), file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
