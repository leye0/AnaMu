"""H34: named Beaudet catalogue motifs beside the nine generic templates.

Read-only over the repository MIDI files of the h29 harmonic-syntax
historical batch (``analysis/examples/harmonic-convergence-native-execution.md``,
the reports harmonic-syntax and cadential-anchor). Each file is checked
against its git blob SHA-1 before the native engine runs. The script
fails with a named reason (non-zero exit, ``status: echec`` and no
promoted status) if a blob differs or a historical count diverges.

What is exercised, through the native ``jazz_voicing_context`` detector
and the ``functional_units`` / ``harmonic_syntax`` kernels:

- the nine generic FORMULAS are unchanged: per-file formula counts and
  the 45->63 before/after totals of the historical batch are recomputed
  with ``include_beaudet=False`` (ordinary three-class anchors) and after
  the native detector (which promotes root-third anchors), and must
  match h29 exactly;
- the recurrence ("rapprochements") counts 18->33 of the same batch are
  replayed from the generic readings only, and must match;
- every ``beaudet_*`` reading carries ``catalogue_identity`` of the form
  ``beaudet_motif_<n>``, its ``beaudet_motif`` number and a
  ``beaudet_source`` record whose pattern equals the reading template;
  every generic reading keeps ``catalogue_identity == 'not_established'``
  and carries no ``beaudet_source``;
- the registry itself: the eleven encoded names, their motif numbers,
  their patterns (each position a plain degree 1..7, length <= 6), the
  source pages/images and the figure / illustration-label degrees;
- the explicit abstentions: every encoded motif without a witness in a
  file yields a ``no_witness_in_batch`` row and no reading is fabricated
  for it; the not-encoded motifs and the combinations/marches are
  consigned in the report.

This script is not a test suite. It only runs the native engine on the
verified witnesses and asserts the historical invariants plus the
catalogue-identity contract. Run from the repository root:
``python analysis/validation/h34_catalogue_motifs_execution.py``.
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
from anamu_analysis.detectors import jazz_voicing_context, harmonic_paths
from anamu_analysis.functional_units import functional_units
from anamu_analysis.harmonic_syntax import (
    FORMULAS, BEAUDET_MOTIFS, BEAUDET_MOTIFS_NOT_ENCODED,
    BEAUDET_COMBINATIONS_NOT_ENCODED, MAX_FORMULA_LENGTH,
    formula_recurrences, harmonic_syntax,
)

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


# Historical batch: same files and blobs as h29 (harmonic-convergence).
# file, blob, attacks, promotions, units avant, units après, formules avant, formules après
BRIDGE_CASES = [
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

EXPECTED_BEUDET_NAMES = [
    'beaudet_01', 'beaudet_02_ii', 'beaudet_02_ii_open', 'beaudet_03_iv',
    'beaudet_06', 'beaudet_07', 'beaudet_08_iii', 'beaudet_11',
    'beaudet_12', 'beaudet_13', 'beaudet_16',
]

EXPECTED_BEUDET_PATTERNS = {
    'beaudet_01': [4, 5, 1],
    'beaudet_02_ii': [2, 5, 1],
    'beaudet_02_ii_open': [2, 5],
    'beaudet_03_iv': [4, 2, 5, 1],
    'beaudet_06': [6, 5, 1],
    'beaudet_07': [6, 5, 1],
    'beaudet_08_iii': [3, 4, 5, 1],
    'beaudet_11': [5, 1],
    'beaudet_12': [1, 6, 4, 2, 5, 1],
    'beaudet_13': [6, 4, 5, 1],
    'beaudet_16': [4, 5, 1],
}

EXPECTED_BEUDET_MOTIFS = {
    'beaudet_01': 1, 'beaudet_02_ii': 2, 'beaudet_02_ii_open': 2,
    'beaudet_03_iv': 3, 'beaudet_06': 6, 'beaudet_07': 7,
    'beaudet_08_iii': 8, 'beaudet_11': 11, 'beaudet_12': 12,
    'beaudet_13': 13, 'beaudet_16': 16,
}


def check_registry() -> dict:
    """Registry invariants: no pattern invented for an unverified motif."""
    if list(BEAUDET_MOTIFS) != EXPECTED_BEUDET_NAMES:
        fail(f"beaudet_registry_names:{sorted(BEAUDET_MOTIFS)}")
    for name, entry in BEAUDET_MOTIFS.items():
        pattern = list(entry['pattern'])
        if pattern != EXPECTED_BEUDET_PATTERNS.get(name):
            fail(f"beaudet_pattern:{name}:{pattern}")
        if entry['motif'] != EXPECTED_BEUDET_MOTIFS.get(name):
            fail(f"beaudet_motif_number:{name}:{entry['motif']}")
        if not (1 <= len(pattern) <= MAX_FORMULA_LENGTH):
            fail(f"beaudet_pattern_length:{name}:{pattern}")
        if any(not (1 <= d <= 7) for d in pattern):
            fail(f"beaudet_pattern_degree:{name}:{pattern}")
        for field in ('figure_degrees', 'source_page', 'source_image',
                      'illustration_page', 'illustration_label_image',
                      'illustration_label_degrees'):
            if not entry.get(field):
                fail(f"beaudet_source_missing:{name}:{field}")
    # The registry accounts for every catalogue number 1..20 either as an
    # encoded template or as a not-encoded entry. Motif 3 is the single
    # documented overlap: its secondary-dominant figure head is not
    # encoded while its plain-degree illustration kernel is.
    encoded_numbers = {e['motif'] for e in BEAUDET_MOTIFS.values()}
    not_encoded_numbers = {int(m) for m in BEAUDET_MOTIFS_NOT_ENCODED
                           if str(m).isdigit()}
    for n in range(1, 21):
        if n not in encoded_numbers and n not in not_encoded_numbers:
            fail(f"beaudet_motif_unaccounted:{n}")
    overlap = sorted(encoded_numbers & not_encoded_numbers)
    if overlap != [3]:
        fail(f"beaudet_motif_overlap:{overlap}")
    return {
        "encoded_names": list(BEAUDET_MOTIFS),
        "encoded_patterns": {k: list(v['pattern']) for k, v in BEAUDET_MOTIFS.items()},
        "encoded_motif_numbers": sorted(encoded_numbers),
        "not_encoded": {str(k): v for k, v in BEAUDET_MOTIFS_NOT_ENCODED.items()},
        "combinations_not_encoded": BEAUDET_COMBINATIONS_NOT_ENCODED,
    }


def check_reading(rel_path: str, row: dict) -> None:
    """catalogue_identity leaves not_established only for a named motif."""
    name = row['name']
    if name in FORMULAS:
        if row.get('catalogue_identity') != 'not_established':
            fail(f"generic_catalogue_identity:{rel_path}:{name}")
        if 'beaudet_source' in row or 'beaudet_motif' in row:
            fail(f"generic_beaudet_fields:{rel_path}:{name}")
    elif name in BEAUDET_MOTIFS:
        entry = BEAUDET_MOTIFS[name]
        expected_identity = f"beaudet_motif_{entry['motif']}"
        if row.get('catalogue_identity') != expected_identity:
            fail(f"beaudet_identity:{rel_path}:{name}:{row.get('catalogue_identity')}")
        if row.get('beaudet_motif') != entry['motif']:
            fail(f"beaudet_motif_field:{rel_path}:{name}")
        src = row.get('beaudet_source') or {}
        if src.get('name') != name or src.get('motif') != entry['motif']:
            fail(f"beaudet_source_identity:{rel_path}:{name}")
        if src.get('pattern') != list(entry['pattern']):
            fail(f"beaudet_source_pattern:{rel_path}:{name}")
        if row.get('terminal') != 'tonic_arrival':
            fail(f"beaudet_terminal:{rel_path}:{name}:{row.get('terminal')}")
        for field in ('figure_degrees', 'source_page', 'source_image',
                      'illustration_label_image', 'illustration_label_degrees'):
            if not src.get(field):
                fail(f"beaudet_source_field:{rel_path}:{name}:{field}")
    else:
        fail(f"unknown_formula_name:{rel_path}:{name}")


def run_case(case) -> dict:
    rel_path, sha, exp_attacks, exp_prom, exp_u0, exp_u1, exp_f0, exp_f1 = case
    if not verify_blob(rel_path, sha):
        return {"file": rel_path, "status": "echec", "reason": f"blob_mismatch:{rel_path}"}
    features = read_midi(ROOT / rel_path, "gm1")
    attacks = attack_count(features)
    if attacks != exp_attacks:
        fail(f"h34_attack_count:{rel_path}:{attacks}!={exp_attacks}")

    observations = jazz_voicing_context(features)

    def by_kind(kind):
        return [o for o in observations if o["kind"] == kind]

    formula_obs = by_kind("harmonic_formula_candidate")
    beaudet_obs = by_kind("beaudet_formula_candidate")
    formula_rows = [o["observed"] for o in formula_obs]
    for row in formula_rows:
        check_reading(rel_path, row)
    generic_after = formula_rows
    beaudet_after = [o["observed"] for o in beaudet_obs]
    for row in beaudet_after:
        check_reading(rel_path, row)
    by_name = Counter(r['name'] for r in beaudet_after)

    unit_obs = [o for o in observations
                if o["kind"] in ("functional_unit_candidate", "plagal_unit_candidate")]
    if len(unit_obs) != exp_u1:
        fail(f"h34_units_after:{rel_path}:{len(unit_obs)}!={exp_u1}")
    if len(generic_after) != exp_f1:
        fail(f"h34_formulas_after_generic:{rel_path}:{len(generic_after)}!={exp_f1}")

    # Before counts and recurrence replay: same native kernels on the
    # ordinary three-class anchors, generic templates only.
    paths = harmonic_paths(features)
    if paths.get("status") != "observed":
        fail(f"h34_harmonic_paths_status:{rel_path}:{paths.get('status')}")
        units_before = formulas_before = recurrences_before = None
        beaudet_before = report_before = None
    else:
        units0 = functional_units(paths["anchors"], features["ticks_per_quarter"])
        syntax0 = harmonic_syntax(paths["anchors"], units0, features["ticks_per_quarter"],
                                  include_beaudet=False)
        syntax0_b = harmonic_syntax(paths["anchors"], units0, features["ticks_per_quarter"],
                                    include_beaudet=True)
        units_before = len([r for r in units0["relations"]])
        generic0 = [r for r in syntax0["relations"] if r["kind"] == "harmonic_formula_candidate"]
        formulas_before = len(generic0)
        if units_before != exp_u0:
            fail(f"h34_units_before:{rel_path}:{units_before}!={exp_u0}")
        if formulas_before != exp_f0:
            fail(f"h34_formulas_before:{rel_path}:{formulas_before}!={exp_f0}")
        for row in generic0:
            check_reading(rel_path, row)
        recurrences_before = len(list(formula_recurrences(generic0)))
        beaudet_before = [r for r in syntax0_b["relations"]
                          if r["kind"] == "beaudet_formula_candidate"]
        for row in beaudet_before:
            check_reading(rel_path, row)
        report_before = syntax0_b.get("beaudet_motif_report") or {}

    # After recurrences replayed from the detector's generic readings.
    recurrences_after = len(list(formula_recurrences(generic_after)))

    # Per-motif abstentions on the "before" (ordinary-anchor) report:
    # every encoded motif is accounted, witnessed or explicitly absent.
    abstentions = []
    if report_before:
        report_names = {row['name'] for row in report_before.get('motifs') or []}
        if report_names != set(BEAUDET_MOTIFS):
            fail(f"h34_beaudet_report_names:{rel_path}:{sorted(report_names)}")
        before_names = {r['name'] for r in beaudet_before}
        for row in report_before.get('motifs') or []:
            if row['status'] == 'no_witness_in_batch':
                if row['name'] in before_names:
                    fail(f"h34_abstention_with_witness:{rel_path}:{row['name']}")
                if not row.get('abstention'):
                    fail(f"h34_abstention_missing_text:{rel_path}:{row['name']}")
                abstentions.append(row['name'])
            elif row['name'] not in before_names:
                fail(f"h34_witness_without_reading:{rel_path}:{row['name']}")
        if report_before.get('reading_count') != len(beaudet_before):
            fail(f"h34_beaudet_report_count:{rel_path}")

    return {
        "file": rel_path,
        "blob_sha1": sha,
        "attacks": attacks,
        "units_before": units_before,
        "units_after": len(unit_obs),
        "generic_formulas_before": formulas_before,
        "generic_formulas_after": len(generic_after),
        "generic_recurrences_before": recurrences_before,
        "generic_recurrences_after": recurrences_after,
        "beaudet_readings_before": len(beaudet_before) if beaudet_before is not None else None,
        "beaudet_readings_before_by_name": dict(sorted(
            Counter(r['name'] for r in beaudet_before).items())) if beaudet_before else {},
        "beaudet_readings_after": len(beaudet_after),
        "beaudet_readings_after_by_name": dict(sorted(by_name.items())),
        "beaudet_motifs_witnessed_before": sorted(
            {r['name'] for r in beaudet_before}) if beaudet_before else [],
        "beaudet_abstentions_before": abstentions,
    }


def main() -> int:
    registry = check_registry()
    emit({"registry": registry})

    rows = []
    for case in BRIDGE_CASES:
        row = run_case(case)
        rows.append(row)
        emit(row)

    units_before = sum(r.get("units_before") or 0 for r in rows)
    units_after = sum(r.get("units_after") or 0 for r in rows)
    formulas_before = sum(r.get("generic_formulas_before") or 0 for r in rows)
    formulas_after = sum(r.get("generic_formulas_after") or 0 for r in rows)
    rec_before = sum(r.get("generic_recurrences_before") or 0 for r in rows)
    rec_after = sum(r.get("generic_recurrences_after") or 0 for r in rows)

    if (units_before, units_after) != (24, 33):
        fail(f"h34_total_units:{units_before}->{units_after}!=24->33")
    if (formulas_before, formulas_after) != (45, 63):
        fail(f"h34_total_generic_formulas:{formulas_before}->{formulas_after}!=45->63")
    if (rec_before, rec_after) != (18, 33):
        fail(f"h34_total_generic_recurrences:{rec_before}->{rec_after}!=18->33")

    beaudet_total_before = sum((r.get("beaudet_readings_before") or 0) for r in rows)
    beaudet_total_after = sum((r.get("beaudet_readings_after") or 0) for r in rows)
    beaudet_by_name = {}
    for r in rows:
        for name, count in (r.get("beaudet_readings_before_by_name") or {}).items():
            beaudet_by_name[name] = beaudet_by_name.get(name, 0) + count
    witnessed_motifs = sorted(beaudet_by_name)
    unwitnessed = [n for n in EXPECTED_BEUDET_NAMES if n not in beaudet_by_name]

    ok = not FAILURES
    summary = {
        "h34_catalogue_motifs": {
            "status": "complete" if ok else "echec",
            "promoted_status": bool(ok),
            "registry": registry,
            "cases": rows,
            "generic_totals": {
                "units_before_after": [units_before, units_after],
                "formulas_before_after": [formulas_before, formulas_after],
                "recurrences_before_after": [rec_before, rec_after],
            },
            "beaudet_totals": {
                "readings_before": beaudet_total_before,
                "readings_after": beaudet_total_after,
                "readings_before_by_name": dict(sorted(beaudet_by_name.items())),
                "motifs_witnessed_in_batch_before": witnessed_motifs,
                "motifs_without_witness_in_batch_before": unwitnessed,
            },
            "failures": FAILURES,
            "limits": [
                "Native detectors/kernels only (jazz_voicing_context, "
                "functional_units, harmonic_syntax); before counts are the "
                "same kernels on ordinary three-class anchors with "
                "include_beaudet=False, after counts the native detector.",
                "Generic FORMULAS readings are unchanged by construction "
                "(separate registry, generic recurrences replayed from "
                "generic readings only) and verified against the h29 "
                "historical totals 24->33 units, 45->63 formulas, "
                "18->33 recurrences.",
                "Beaudet readings are suffix matches on the same "
                "functional units as the generic templates; overlapping "
                "readings describe the same events and are not "
                "independent proofs. catalogue_identity leaves "
                "not_established only on readings carrying the named "
                "motif and its verified source record.",
                "Motifs needing a secondary dominant, Neapolitan, "
                "inversion, optional chord or two-stave counterpoint "
                "stay explicitly unencoded; combinations (melange) and "
                "the twelve marche types are verified at the source "
                "but not encoded here.",
                "Unwitnessed encoded motifs abstain explicitly "
                "(no_witness_in_batch); absence in this batch is not a "
                "negative claim about the motif.",
            ],
        }
    }
    emit(summary)
    if not ok:
        print("H34 catalogue motifs validation FAILED: " + "; ".join(FAILURES), file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
