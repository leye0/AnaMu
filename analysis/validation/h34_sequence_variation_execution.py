"""H34: bounded internal variation of a multi-sonority marche model.

Read-only over the repository MIDI files of the harmonic-syntax lot
(``analysis/examples/harmonic-syntax-execution.md``). Each file is
checked against its git blob SHA-1 before the native engine runs.
Declared original realizations built in memory with ``mido`` (no corpus
file, written under the temp directory by the runner if needed) witness
the varied reproduction; they are labelled constructed, never corpus.

What is exercised, through the native ``sequence_candidates`` kernel
(and ``jazz_voicing_context`` on HR-216):

- HR-216 E7-A7 then D7-G7 stays detected exactly, with
  ``internal_deviations`` explicitly empty and
  ``variation_basis == 'exact_chromatic_transposition'``;
- a real varied reproduction on HR-216 (model G7-Cmaj7-Fmaj7 at ticks
  5760-11520, reproduction D7-G7-Cmaj7 at 11520-15360, anchored head and
  tail, single interior deviation Cmaj7 -> G7 at position 1 of block 1)
  is detected with that deviation localized and quantified;
- two constructed declared realizations are detected with every
  deviating interior position enumerated (shape-only deviation, and
  shape-plus-root deviation);
- the HR-212 parallel-dominant ending G7-Ab7-Bb7 is not promoted to a
  varied reproduction (its head does not anchor), nor is a constructed
  single-sonority parallelism;
- no deviating position is silently absorbed: on every varied
  candidate the model block (first block) keeps the model shapes/roots
  verbatim and every deviation is listed expected vs observed;
- exact candidates on the whole lot keep ``internal_deviations == []``.

This script is not a test suite. It runs the native kernels on the
verified witnesses and asserts the contracts above. Run from the
repository root: ``python analysis/validation/h34_sequence_variation_execution.py``.
On success it prints one JSON line per witness plus a final summary
with ``status: complete``; on failure it exits non-zero naming the
failure. No CI, no push.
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
from anamu_analysis.detectors import jazz_voicing_context
from anamu_analysis.harmonic_paths import harmonic_paths
from anamu_analysis.harmonic_syntax import sequence_candidates, shape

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


# Harmonic-syntax lot (analysis/examples/harmonic-syntax-execution.md):
# the nine functional-units entries plus OLART-234 and HR-216.
LOT = [
    ("HR-114", "docs/courses/berklee/HR-114/exemple.mid",
     "eeb3fdb800e61bf4d3512419db0eefe60c7a36b9", 46),
    ("MTE-12042", "docs/courses/udem/MTE-12042/exemple.mid",
     "d9cfd98c3c532c0c672595f4e83b04bab724ce50", 35),
    ("CM-212", "docs/courses/berklee/CM-212/exemple.mid",
     "b2101b340652b80c0295bfd536bc4f6dc66af07a", 15),
    ("MUTH-151", "docs/courses/mcgill/MUTH-151/exemple.mid",
     "01d28b82458c73425e26d8c29ee2522f8824df67", 26),
    ("MTE-12041", "docs/courses/udem/MTE-12041/exemple.mid",
     "9d14c4030e03a5fbefa674efa85fa1491ff85845", 34),
    ("HR-112", "docs/courses/berklee/HR-112/exemple.mid",
     "d4f4ce1055ef66ef67c9257e08d7284de273464b", 35),
    ("MTE-1220", "docs/courses/udem/MTE-1220/exemple.mid",
     "01f38833456eb6364afbcf3d908c15592f76f586", 17),
    ("MUTH-150", "docs/courses/mcgill/MUTH-150/exemple.mid",
     "10b92adfd8f3dbf41b134e7ac860c9526e2f4627", 16),
    ("HR-212", "docs/courses/berklee/HR-212/dominante-resout-devie-ou-glisse.mid",
     "592bfb038863ab39d81b03fa150dd163644c4dd2", 100),
    ("OLART-234", "docs/courses/berklee-online/OLART-234/cadencer-sans-conclure.mid",
     "87448c2edcdd58508b2e5c509a8155a259decf68", 108),
    ("HR-216", "docs/courses/berklee/HR-216/exemple.mid",
     "3355aaf3d7b24531202f8d05b1988cf91d254c84", 45),
]


def summarize_candidate(c: dict) -> dict:
    return {
        "span_ticks": c["span_ticks"], "model_size": c["model_size"],
        "reproduction_shift_pc": c["reproduction_shift_pc"],
        "variation_basis": c["variation_basis"],
        "internal_deviations": [
            {k: d[k] for k in ("position_in_model", "block_index",
                               "model_anchor_index", "reproduction_anchor_index",
                               "expected_shape", "observed_shape",
                               "expected_root_pc", "observed_root_pc",
                               "root_deviation_pc", "shape_deviates", "root_deviates")}
            for d in c["internal_deviations"]],
    }


def check_no_silent_absorption(where: str, anchors, c: dict) -> None:
    """Model block verbatim; every deviation enumerated expected vs observed."""
    n = c["model_size"]
    first_block = c["blocks"][0]
    # Direct check: first block shapes/roots equal the model anchors.
    start = next(i for i, a in enumerate(anchors)
                 if a["tick"] == c["span_ticks"][0]
                 and a["attack_group_index"] == first_block[0]["attack_group_index"])
    for o in range(n):
        if shape(anchors[start + o]) is None:
            fail(f"model_shape_none:{where}:{o}")
            continue
        if list(shape(anchors[start + o])) != sorted({(k - anchors[start + o]["root_pc"]) % 12 for k in first_block[o]["keys"]}):
            fail(f"model_block_rewritten:{where}:{o}")
        if anchors[start + o]["root_pc"] != first_block[o]["root_pc"]:
            fail(f"model_root_rewritten:{where}:{o}")
    for d in c["internal_deviations"]:
        mi, ri = d["model_anchor_index"], d["reproduction_anchor_index"]
        if list(shape(anchors[mi])) != d["expected_shape"]:
            fail(f"deviation_expected_shape:{where}:{mi}")
        if list(shape(anchors[ri])) != d["observed_shape"]:
            fail(f"deviation_observed_shape:{where}:{ri}")
        if d["expected_root_pc"] != (d["model_root_pc"] + c["reproduction_shift_pc"]) % 12:
            fail(f"deviation_expected_root:{where}:{mi}")
        if d["observed_root_pc"] != anchors[ri]["root_pc"]:
            fail(f"deviation_observed_root:{where}:{ri}")
        if d["root_deviation_pc"] != (d["observed_root_pc"] - d["expected_root_pc"]) % 12:
            fail(f"deviation_root_delta:{where}:{ri}")
        if d["shape_deviates"] != (d["observed_shape"] != d["expected_shape"]):
            fail(f"deviation_shape_flag:{where}:{ri}")
        if d["root_deviates"] != (d["observed_root_pc"] != d["expected_root_pc"]):
            fail(f"deviation_root_flag:{where}:{ri}")
    if not c["internal_deviations"] and c["variation_basis"] != "exact_chromatic_transposition":
        fail(f"exact_basis:{where}")
    if c["internal_deviations"] and c["variation_basis"] != "anchored_internal_variation":
        fail(f"varied_basis:{where}")
    if c["internal_deviations"] and c["model_size"] < 3:
        fail(f"varied_needs_three:{where}")


def constructed_anchors(events):
    """Declared original realization anchors (not corpus, not MIDI files)."""
    anchors = []
    for idx, (tick, root, intervals, bass) in enumerate(events):
        keys = sorted({root + 60 + iv for iv in intervals} | {bass})
        anchors.append({
            "tick": tick, "attack_group_index": idx, "root_pc": root,
            "keys": keys, "active_keys": list(keys),
            "note_ids": [f"constructed:{idx}:{k}" for k in keys],
            "held_note_ids": []})
    return anchors


CONSTRUCTED_SHAPE_ONLY = [
    (0, 9, (0, 3, 7, 10), 45),      # Am7 model head
    (1920, 5, (0, 4, 7, 11), 41),   # Fmaj7 model interior
    (3840, 2, (0, 3, 7, 10), 38),   # Dm7 model tail
    (5760, 0, (0, 3, 7, 10), 36),   # Cm7 head exact (+3)
    (7680, 8, (0, 4, 7, 10), 44),   # Ab7 interior: expected Abmaj7, shape deviates only
    (9600, 5, (0, 3, 7, 10), 41),   # Fm7 tail exact (+3)
]
CONSTRUCTED_ROOT_AND_SHAPE = [
    (0, 9, (0, 3, 7, 10), 45),
    (1920, 5, (0, 4, 7, 11), 41),
    (3840, 2, (0, 3, 7, 10), 38),
    (5760, 0, (0, 3, 7, 10), 36),
    (7680, 3, (0, 4, 7, 10), 39),   # Eb7 interior: expected root 8 / maj7, both deviate
    (9600, 5, (0, 3, 7, 10), 41),
]
CONSTRUCTED_PARALLEL_DOMINANTS = [
    (0, 7, (0, 4, 7, 10), 43),
    (1920, 8, (0, 4, 7, 10), 44),
    (3840, 10, (0, 4, 7, 10), 46),
]


def main() -> int:
    rows = []
    lot_candidates = {}
    for label, rel_path, sha, exp_attacks in LOT:
        if not verify_blob(rel_path, sha):
            rows.append({"label": label, "file": rel_path, "status": "echec",
                         "reason": f"blob_mismatch:{rel_path}"})
            continue
        features = read_midi(ROOT / rel_path, "gm1")
        attacks = attack_count(features)
        if attacks != exp_attacks:
            fail(f"attack_count:{rel_path}:{attacks}!={exp_attacks}")
        paths = harmonic_paths(features)
        if paths.get("status") != "observed":
            fail(f"harmonic_paths_status:{rel_path}:{paths.get('status')}")
            rows.append({"label": label, "file": rel_path, "status": "echec"})
            continue
        anchors = paths["anchors"]
        ppq = features["ticks_per_quarter"]
        cands = list(sequence_candidates(anchors, ppq))
        for c in cands:
            check_no_silent_absorption(f"lot:{label}", anchors, c)
            if not c["internal_deviations"] and c["variation_basis"] != "exact_chromatic_transposition":
                fail(f"exact_deviations_not_empty:{label}")
        lot_candidates[label] = cands
        rows.append({
            "label": label, "file": rel_path, "blob_sha1": sha,
            "attacks": attacks, "anchor_count": len(anchors),
            "candidates": [summarize_candidate(c) for c in cands],
        })
        emit(rows[-1])

    # HR-216 exact witness: E7-A7 then D7-G7, deviations explicitly empty.
    hr216 = lot_candidates.get("HR-216") or []
    exact216 = [c for c in hr216 if c["span_ticks"] == [0, 5760] and c["model_size"] == 2]
    if len(exact216) != 1:
        fail(f"hr216_exact_count:{len(exact216)}")
    elif exact216[0]["internal_deviations"] != [] or exact216[0]["reproduction_shift_pc"] != 10:
        fail("hr216_exact_deviations_or_shift")
    # HR-216 real varied witness.
    varied216 = [c for c in hr216 if c["variation_basis"] == "anchored_internal_variation"
                 and c["span_ticks"] == [5760, 15360] and c["model_size"] == 3]
    if len(varied216) != 1:
        fail(f"hr216_varied_count:{len(varied216)}")
    elif len(varied216[0]["internal_deviations"]) != 1:
        fail("hr216_varied_deviation_count")
    else:
        d = varied216[0]["internal_deviations"][0]
        if (d["position_in_model"], d["block_index"], d["expected_shape"],
                d["observed_shape"], d["expected_root_pc"], d["observed_root_pc"],
                d["root_deviation_pc"], d["shape_deviates"], d["root_deviates"]) != \
                (1, 1, [0, 4, 7, 11], [0, 4, 7, 10], 7, 7, 0, True, False):
            fail(f"hr216_varied_deviation:{d}")
    # Native detector path on HR-216 (same anchors contract).
    feats216 = read_midi(ROOT / "docs/courses/berklee/HR-216/exemple.mid", "gm1")
    obs216 = [o["observed"] for o in jazz_voicing_context(feats216)
              if o["kind"] == "multi_sonority_sequence_candidate"]
    if len(obs216) != len(hr216):
        fail(f"hr216_detector_count:{len(obs216)}!={len(hr216)}")
    for c in obs216:
        if "internal_deviations" not in c or "variation_basis" not in c:
            fail("hr216_detector_fields_missing")

    # HR-212: parallel dominant ending must not become a varied reproduction.
    hr212 = lot_candidates.get("HR-212") or []
    ending_varied = [c for c in hr212 if c["span_ticks"][1] == 48000
                     and c["variation_basis"] == "anchored_internal_variation"]
    if ending_varied:
        fail(f"hr212_ending_promoted:{[c['span_ticks'] for c in ending_varied]}")
    # No candidate on HR-212 may be varied at all in this lot run
    # (recorded as observed count; a varied candidate elsewhere is
    # reported, not hidden).
    hr212_varied = [c for c in hr212 if c["internal_deviations"]]

    # Constructed declared realizations (anchors built in memory).
    constructed = []
    for name, events, expect in (
            ("shape_only", CONSTRUCTED_SHAPE_ONLY,
             {"deviations": 1, "shape": (True, False), "root_delta": 0}),
            ("root_and_shape", CONSTRUCTED_ROOT_AND_SHAPE,
             {"deviations": 1, "shape": (True, True), "root_delta": 7})):
        anchors = constructed_anchors(events)
        cands = list(sequence_candidates(anchors, 480))
        picked = [c for c in cands if c["variation_basis"] == "anchored_internal_variation"
                  and c["span_ticks"] == [0, 9600]]
        if len(picked) != 1:
            fail(f"constructed_{name}_count:{len(picked)}")
            constructed.append({"name": name, "status": "echec", "candidates": []})
            continue
        c = picked[0]
        check_no_silent_absorption(f"constructed:{name}", anchors, c)
        if len(c["internal_deviations"]) != expect["deviations"]:
            fail(f"constructed_{name}_deviation_count")
        else:
            d = c["internal_deviations"][0]
            if (d["shape_deviates"], d["root_deviates"]) != expect["shape"] \
                    or d["root_deviation_pc"] != expect["root_delta"] \
                    or d["position_in_model"] != 1 or d["block_index"] != 1:
                fail(f"constructed_{name}_deviation:{d}")
        constructed.append({"name": name, "status": "observed",
                            "declared": "original constructed realization, anchors built in memory; not corpus",
                            "candidates": [summarize_candidate(c) for c in cands]})
    # Constructed single-sonority parallelism: never a varied reproduction
    # (it may be an exact two-sonority paraphrase at most; the ending of
    # HR-212 in repository form is the witness above).
    par_anchors = constructed_anchors(CONSTRUCTED_PARALLEL_DOMINANTS)
    par_cands = list(sequence_candidates(par_anchors, 480))
    par_varied = [c for c in par_cands if c["internal_deviations"]]
    if par_varied:
        fail("constructed_parallel_promoted_varied")

    total_exact = sum(1 for cs in lot_candidates.values() for c in cs if not c["internal_deviations"])
    total_varied = sum(1 for cs in lot_candidates.values() for c in cs if c["internal_deviations"])
    ok = not FAILURES
    summary = {
        "h34_sequence_variation": {
            "status": "complete" if ok else "echec",
            "promoted_status": bool(ok),
            "lot": rows,
            "hr216_exact": [summarize_candidate(c) for c in exact216],
            "hr216_varied_real": [summarize_candidate(c) for c in varied216],
            "hr212_ending_span_ticks": [44160, 48000],
            "hr212_candidates": [summarize_candidate(c) for c in hr212],
            "hr212_varied_count": len(hr212_varied),
            "constructed": constructed,
            "constructed_parallel_dominants_varied_count": len(par_varied),
            "totals": {"lot_exact": total_exact, "lot_varied": total_varied},
            "failures": FAILURES,
            "limits": [
                "Chromatic path only, one constant displacement; anchored head/tail (first and last positions exact), interior positions only may deviate; model of at least three sonorities for a variation.",
                "Every deviation enumerated expected vs observed (shape, root, root delta in semitones mod 12); the model block is never rewritten; exact candidates carry internal_deviations explicitly empty.",
                "HR-212 ending G7-Ab7-Bb7: head does not anchor a three-sonority model, so no varied (or exact plurisonore) candidate is emitted on that ending; parallel single-sonority motion stays out as before.",
                "Systematic quality variation of a diatonic displacement is the separate diatonic candidate (diatonic_sequence_candidates); it is not duplicated by this chromatic variation.",
                "Constructed witnesses are declared original realizations built in memory (anchors), not corpus MIDI; real witnesses are the verified repository files above.",
                "No tonal sequence type, modulation or voice identity is established; concurrent readings on the same anchors are not independent proofs.",
            ],
        }
    }
    emit(summary)
    if not ok:
        print("H34 sequence variation validation FAILED: " + "; ".join(FAILURES), file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
