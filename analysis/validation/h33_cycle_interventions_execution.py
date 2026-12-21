"""H33: native proof path for cycle interventions (substitution, interpolation,
deviation, pleonastic pair, plagal contents) on existing pedagogical MIDI.

Each witness file is checked against its git blob SHA-1, then analysed by the
native engine through its CLI (``analyse --midi-profile gm1``) in a subprocess;
the produced ``report.json`` is read back and the expected facts are asserted
in that JSON. Harmonic-intent witnesses reuse the versioned specs under
``analysis/validation/intents/`` through the same CLI
(``--harmonic-intent``). The bulky CLI reports are deleted after extraction;
this script emits one compact JSON line per witness plus a final summary line
with ``status: complete`` only when every expected fact below was observed.
On failure it prints the named failures and exits non-zero without any
promoted status. This script is not a test suite.

Witnesses and expected facts (all on the ``gm1`` route unless noted):

- CM-212 ``tonicisation-ou-region-en-sol.mid``: IV-for-II edge, adjacent
  predominant interpolation and pleonastic pair (4,2) with both anchors marked
  ``interpolation_candidate`` and observed degrees unchanged, the pleonastic
  edge left ``unresolved``, and a formula whose interpolated position carries
  its own ``interpolation_candidate`` basis between template degrees.
- OLART-234 ``cadencer-sans-conclure.mid``: five IV-for-II units in minor,
  root-third dyad arrivals whose unobserved fifth stays explicit.
- HR-112 ``exemple.mid``: applied-dominant substitution (slot view distinct
  from observed degrees) and a Beaudet deviation type 1 alternative kept
  concurrent with the preferred cycle edge.
- HR-212 ``dominante-resout-devie-ou-glisse.mid``: IV-for-II units, the
  concurrent subdominant formula on the same span, and the deceptive arrival
  (tonic-substitute slot on degree 6).
- OCOMP-367 ``exemple.mid`` (only applied-interpolation witness in the stock
  sweep): applied-dominant interpolation beside applied substitution in the
  same unit, both slots distinct from observed degrees.
- CM-320 ``six-croches-deux-reliefs.mid``: four VI-start plagal candidates
  (start degree 6, preparation degree 4) with explicit neapolitan abstention.
- OLART-234 ``la-meme-ligne-devient-la-basse.mid``: VI tonic-substitute head
  preferred over the concurrent dry jump on the same edge.
- MTE-1221 ``meme-touche-fa-diese-sol-bemol.mid``: deviation types 2 and 3,
  and IV substitution preferred over the concurrent type-3 glide.

Intent witnesses: CM-212/HR-112/HR-212 intervention-kind specs (exact span
supported, shifted span not demonstrated, substitution-only vs allowed,
historical HR-212 statuses preserved) and the CM-320 plagal spec; the
unknown-profile run on CM-212 must stay blocked.

Counter-cases asserted on every report: no invented note (every anchor note
id belongs to the analysed features), observed degrees never rewritten by
slot options, concurrent readings preserved (overlapping units, unresolved
pleonastic edge, alternative edges and formulas), and no imposed reduction
(``phrase_boundary`` / ``global_segmentation`` and plagal cadence/closure
stay ``not_established``; formula catalogue identity stays not established).

Abstentions asserted in these witness files: no
``interpolated_sequence_candidate``, no plagal start degree 3 and no
neapolitan preparation. Their stock-wide census (240 pedagogical MIDI) is
reported in ``analysis/examples/cycle-interventions-execution.md``; it is not
replayed here.

Run from the repository root: ``python analysis/validation/h33_cycle_interventions_execution.py``.
CLI intermediates go to ``$H33_OUT`` or the mandated run root (r42 run_workspace).
"""
from __future__ import annotations

import hashlib
import json
import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
ANALYSIS = ROOT / "analysis"
sys.path.insert(0, str(ANALYSIS))
from anamu_analysis.compact_report import read_report_value
from anamu_analysis.run_workspace import resolve_run_root  # noqa: E402

OUT_BASE = Path(os.environ.get("H33_OUT") or (resolve_run_root() / "anamu-runs" / "h33"))

FAILURES: list[str] = []
ABSTENTION_COUNTS = {"interpolated_sequence_candidate": 0,
                     "plagal_start_degree_3": 0,
                     "neapolitan_preparation_true": 0}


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


def run_cli(label: str, rel_path: str, intent_spec: Path | None = None,
            profile: str = "gm1") -> dict:
    """Run the native CLI ``analyse`` and read back its report.json."""
    out_dir = OUT_BASE / label
    out_dir.mkdir(parents=True, exist_ok=True)
    cmd = [sys.executable, "-m", "anamu_analysis", "analyse", str(ROOT / rel_path),
           "--midi-profile", profile, "--out", str(out_dir)]
    if intent_spec is not None:
        cmd += ["--harmonic-intent", str(intent_spec)]
    env = dict(os.environ)
    env["PYTHONPATH"] = str(ANALYSIS) + os.pathsep + env.get("PYTHONPATH", "")
    proc = subprocess.run(cmd, cwd=ROOT, env=env, capture_output=True, text=True,
                          timeout=900)
    report_path = out_dir / "report.json"
    if proc.returncode != 0 or not report_path.exists():
        fail(f"cli_failed:{label}:{proc.returncode}:{proc.stderr[-400:]}")
        return {}
    report = read_report_value(report_path)
    report_path.unlink(missing_ok=True)
    (out_dir / "report.md").unlink(missing_ok=True)
    return report


def observations(report: dict, kind: str) -> list[dict]:
    return [o["observed"] for o in report.get("observations") or []
            if o.get("kind") == kind]


def check_generic(label: str, report: dict) -> dict:
    """No invented note, no imposed reduction, on every unit/plagal/formula."""
    note_ids = {n["id"] for n in report["features"]["notes"]}
    units = observations(report, "functional_unit_candidate")
    plagals = observations(report, "plagal_unit_candidate")
    formulas = observations(report, "harmonic_formula_candidate")
    for unit in units:
        if unit.get("phrase_boundary") != "not_established" \
                or unit.get("global_segmentation") != "not_established":
            fail(f"{label}_unit_promoted_reduction:{unit.get('span_ticks')}")
        for row in unit.get("rows") or []:
            for nid in row["anchor"].get("note_ids") or []:
                if nid not in note_ids:
                    fail(f"{label}_invented_note:{nid}")
    for row in plagals:
        for field in ("cadence", "phrase_boundary", "closure", "global_segmentation"):
            if row.get(field) != "not_established":
                fail(f"{label}_plagal_{field}_promoted:{row.get('span_ticks')}")
        if row.get("principal_dominant_index") is not None:
            fail(f"{label}_plagal_principal_dominant:{row.get('span_ticks')}")
        if row.get("tonic_in_bass") is not True:
            fail(f"{label}_plagal_tonic_not_in_bass:{row.get('span_ticks')}")
        if not row.get("neapolitan_preparation"):
            if row.get("neapolitan_abstention") != \
                    "no_neapolitan_family_in_preparation_shapes_for_anchor_and_target":
                fail(f"{label}_plagal_neapolitan_abstention_missing:{row.get('span_ticks')}")
    for formula in formulas:
        if formula.get("catalogue_identity") != "not_established":
            fail(f"{label}_formula_catalogue_promoted:{formula.get('span_ticks')}")
    ABSTENTION_COUNTS["interpolated_sequence_candidate"] += len(
        observations(report, "interpolated_sequence_candidate"))
    ABSTENTION_COUNTS["plagal_start_degree_3"] += sum(
        1 for p in plagals if p.get("start_degree") == 3)
    ABSTENTION_COUNTS["neapolitan_preparation_true"] += sum(
        1 for p in plagals if p.get("neapolitan_preparation"))
    return {"units": len(units), "plagals": len(plagals), "formulas": len(formulas)}


def find_unit(units: list[dict], span: list[int]) -> dict:
    for unit in units:
        if unit.get("span_ticks") == span:
            return unit
    fail(f"unit_missing:span={span}")
    return {}


def slot_at(unit: dict, anchor_index: int) -> dict:
    for slot in unit.get("structural_slot_options") or []:
        if slot["anchor_index"] == anchor_index:
            return slot
    fail(f"slot_missing:anchor={anchor_index}:unit={unit.get('span_ticks')}")
    return {}


def edge_at(unit: dict, indices: list[int]) -> dict:
    for edge in unit.get("edges") or []:
        if edge["indices"] == indices:
            return edge
    fail(f"edge_missing:{indices}:unit={unit.get('span_ticks')}")
    return {}


def intervention_at(unit: dict, kind: str) -> dict:
    for iv in unit.get("interventions") or []:
        if iv["kind"] == kind:
            return iv
    fail(f"intervention_missing:{kind}:unit={unit.get('span_ticks')}")
    return {}


def check_slot(label: str, unit: dict, anchor_index: int, observed, subst, interp) -> None:
    slot = slot_at(unit, anchor_index)
    got = (slot.get("observed_degree_options"), slot.get("substitution_slot_options"),
           slot.get("interpolation_candidate"))
    if got != (observed, subst, interp):
        fail(f"{label}_slot{anchor_index}:got={got}:want={(observed, subst, interp)}")


def intent_statuses(report: dict) -> dict:
    return {c["id"]: c["status"] for c in
            (report.get("harmonic_intent") or {}).get("constraints") or []}


def split_spec(source: Path, prefix: str, out_name: str, extra: Path | None = None) -> Path:
    spec = json.loads(source.read_text(encoding="utf-8"))
    picked = [c for c in spec["constraints"] if c["id"].startswith(prefix)]
    if extra is not None:
        other = json.loads(extra.read_text(encoding="utf-8"))
        picked = other["constraints"] + picked
    out = OUT_BASE / "specs" / out_name
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps({"coordinate_system": spec["coordinate_system"],
                               "constraints": picked}), encoding="utf-8")
    return out


CM212 = "docs/courses/berklee/CM-212/tonicisation-ou-region-en-sol.mid"
CM212_BLOB = "6303dfee2f152a3158213ff471cd490a168e9e7e"
OLART_CAD = "docs/courses/berklee-online/OLART-234/cadencer-sans-conclure.mid"
OLART_CAD_BLOB = "87448c2edcdd58508b2e5c509a8155a259decf68"
HR112 = "docs/courses/berklee/HR-112/exemple.mid"
HR112_BLOB = "d4f4ce1055ef66ef67c9257e08d7284de273464b"
HR212 = "docs/courses/berklee/HR-212/dominante-resout-devie-ou-glisse.mid"
HR212_BLOB = "592bfb038863ab39d81b03fa150dd163644c4dd2"
OCOMP = "docs/courses/berklee-online/OCOMP-367/exemple.mid"
OCOMP_BLOB = "5697111c8b7630c99530f61c8b3738b22d123e59"
CM320 = "docs/courses/berklee/CM-320/six-croches-deux-reliefs.mid"
CM320_BLOB = "8db972a6663ed46bf1ba938d5978cb9019606a76"
OLART_BASSE = "docs/courses/berklee-online/OLART-234/la-meme-ligne-devient-la-basse.mid"
OLART_BASSE_BLOB = "42e1d68190c190207efd08cd021e731f5e4af91e"
MTE1221 = "docs/courses/udem/MTE-1221/meme-touche-fa-diese-sol-bemol.mid"
MTE1221_BLOB = "17700a57c7d95f4dfb825c63042113fa8970d928"


def run_cm212() -> dict:
    label, rel = "cm212", CM212
    if not verify_blob(rel, CM212_BLOB):
        return {"file": rel, "status": "echec"}
    report = run_cli(label, rel)
    counts = check_generic(label, report)
    units = observations(report, "functional_unit_candidate")
    formulas = observations(report, "harmonic_formula_candidate")
    pleo_unit = find_unit(units, [14400, 21120])
    adj = intervention_at(pleo_unit, "adjacent_predominant_interpolation_candidate")
    if adj.get("indices") != [9, 10, 11] or adj.get("degrees") != [[4], [2], [5]]:
        fail(f"cm212_adjacent_predominant:{adj!r}")
    pleo = intervention_at(pleo_unit, "pleonastic_pair_candidate")
    if pleo.get("indices") != [9, 10] or pleo.get("degrees") != [4, 2]:
        fail(f"cm212_pleonastic:{pleo!r}")
    check_slot(label, pleo_unit, 9, [4], [], True)
    check_slot(label, pleo_unit, 10, [2], [], True)
    pleo_edge = edge_at(pleo_unit, [9, 10])
    if pleo_edge.get("preferred") != "unresolved" or pleo_edge.get("alternatives") != []:
        fail(f"cm212_pleonastic_edge_not_unresolved:{pleo_edge!r}")
    iv_unit = find_unit(units, [0, 5760])
    iv_edge = edge_at(iv_unit, [1, 2])
    if iv_edge.get("preferred") != "iv_for_ii_substitution_candidate":
        fail(f"cm212_iv_edge:{iv_edge!r}")
    check_slot(label, iv_unit, 1, [4], [2], False)
    interp_formulas = []
    for formula in formulas:
        for pos in formula.get("interpolated_positions") or []:
            interp_formulas.append({"span_ticks": formula.get("span_ticks"),
                                    "anchor_index": pos.get("anchor_index"),
                                    "basis": pos.get("basis"),
                                    "between_template_degrees": pos.get("between_template_degrees")})
    wanted = {"span_ticks": [15360, 21120], "anchor_index": 10,
              "basis": "interpolation_candidate", "between_template_degrees": [4, 5]}
    if wanted not in interp_formulas:
        fail(f"cm212_formula_interpolated_position_missing:{interp_formulas!r}")
    # Intent par intervention (spec versionnee h33).
    spec = split_spec(ANALYSIS / "validation" / "intents" / "h33-intervention-kind.json",
                      "cm212", "cm212-spec.json")
    intent = run_cli("cm212-intent", rel, intent_spec=spec)
    statuses = intent_statuses(intent)
    expected = {"cm212-interpolated-iv-v-i-exact": "supported",
                "cm212-interpolated-shifted-one-anchor": "not_demonstrated",
                "cm212-pleonastic-exact": "supported",
                "cm212-interpolated-position-exact": "supported",
                "cm212-avoid-interpolation-exact": "avoidance_conflict"}
    if statuses != expected:
        fail(f"cm212_intent_statuses:{statuses}!={expected}")
    constraints = {c["id"]: c for c in intent["harmonic_intent"]["constraints"]}
    wits = constraints.get("cm212-interpolated-iv-v-i-exact", {}).get("matching_witnesses") or []
    if not wits or wits[0].get("intervention_kind") != "adjacent_predominant_interpolation_candidate" \
            or not isinstance(wits[0].get("observation_index"), int):
        fail(f"cm212_intent_witness_kind:{wits!r}")
    unknown = run_cli("cm212-intent-unknown", rel, intent_spec=spec, profile="unknown")
    unk = intent_statuses(unknown)
    if not unk or any(s != "blocked_input_or_detector" for s in unk.values()):
        fail(f"cm212_unknown_not_blocked:{unk}")
    return {"file": rel, "blob_sha1": CM212_BLOB, "attacks": len(report["features"]["notes"]),
            "counts": counts,
            "pleonastic_unit_span": pleo_unit.get("span_ticks"),
            "pleonastic_indices": pleo.get("indices"), "pleonastic_degrees": pleo.get("degrees"),
            "adjacent_predominant_indices": adj.get("indices"),
            "interpolated_position_witness": wanted,
            "interpolated_position_count_in_file": len(interp_formulas),
            "intent_statuses": statuses, "unknown_profile_statuses": unk}


def run_olart_cadencer() -> dict:
    label, rel = "olart234-cadencer", OLART_CAD
    if not verify_blob(rel, OLART_CAD_BLOB):
        return {"file": rel, "status": "echec"}
    report = run_cli(label, rel)
    counts = check_generic(label, report)
    units = observations(report, "functional_unit_candidate")
    expected_spans = [[1920, 2880], [2880, 5760], [11520, 12480], [14400, 15360], [17760, 19200]]
    if [u.get("span_ticks") for u in units] != expected_spans:
        fail(f"olart_unit_spans:{[u.get('span_ticks') for u in units]}")
    iv_edges = sum(1 for u in units for e in u.get("edges") or []
                   if e.get("preferred") == "iv_for_ii_substitution_candidate")
    if iv_edges != 5:
        fail(f"olart_iv_edges:{iv_edges}!=5")
    first = find_unit(units, [1920, 2880])
    if first.get("tonic_pc") != 2 or first.get("mode") != "minor":
        fail(f"olart_first_tonic:{first.get('tonic_pc')}/{first.get('mode')}")
    check_slot(label, first, 3, [4], [2], False)
    dyad = [r for row in first.get("rows") or [] if row["anchor_index"] == 5
            for r in row.get("degree_readings") or []]
    if not dyad or any(r.get("chord_size") != 2 or "unobserved_fifth_pc" not in r for r in dyad):
        fail(f"olart_dyad_fifth_invented_or_missing:{dyad!r}")
    scope = observations(report, "functional_unit_scope")
    promoted = scope[0].get("promoted_anchor_count") if scope else None
    if promoted != 5:
        fail(f"olart_promoted_anchors:{promoted}!=5")
    return {"file": rel, "blob_sha1": OLART_CAD_BLOB,
            "attacks": len(report["features"]["notes"]), "counts": counts,
            "unit_spans": expected_spans, "iv_for_ii_edges": iv_edges,
            "promoted_anchor_count": promoted,
            "dyad_unobserved_fifth_pc": dyad[0].get("unobserved_fifth_pc") if dyad else None}


def run_hr112() -> dict:
    label, rel = "hr112", HR112
    if not verify_blob(rel, HR112_BLOB):
        return {"file": rel, "status": "echec"}
    report = run_cli(label, rel)
    counts = check_generic(label, report)
    units = observations(report, "functional_unit_candidate")
    spans = [u.get("span_ticks") for u in units]
    if spans != [[0, 3840], [0, 7680], [3840, 11520]]:
        fail(f"hr112_unit_spans_concurrent:{spans}")
    applied_unit = find_unit(units, [3840, 11520])
    applied = intervention_at(applied_unit, "applied_dominant_substitution_candidate")
    if applied.get("indices") != [3, 4] or applied.get("replaced_degree") != 6 \
            or applied.get("destination_degree") != 2 \
            or applied.get("local_dominant") != {"root_pc": 9, "quality": "seventh",
                                                  "expected_target_pc": 2}:
        fail(f"hr112_applied_substitution:{applied!r}")
    check_slot(label, applied_unit, 3, [], [6], False)
    check_slot(label, applied_unit, 4, [2], [], False)
    wide = find_unit(units, [0, 7680])
    edge = edge_at(wide, [0, 1])
    type1 = [a for a in edge.get("alternatives") or []
             if a.get("kind") == "deviation_type1_semantic_reinterpretation_candidate"]
    if not type1 or type1[0].get("election") != "not_established" \
            or edge.get("preferred") != "cycle_neighbor":
        fail(f"hr112_deviation_type1_not_concurrent:{edge!r}")
    # Intention : substitution seule vs autorisee.
    spec = split_spec(ANALYSIS / "validation" / "intents" / "h33-intervention-kind.json",
                      "hr112", "hr112-spec.json")
    intent = run_cli("hr112-intent", rel, intent_spec=spec)
    statuses = intent_statuses(intent)
    expected = {"hr112-applied-substitution-only": "substitution_only",
                "hr112-applied-substitution-allowed": "supported"}
    if statuses != expected:
        fail(f"hr112_intent_statuses:{statuses}!={expected}")
    return {"file": rel, "blob_sha1": HR112_BLOB,
            "attacks": len(report["features"]["notes"]), "counts": counts,
            "concurrent_unit_spans": spans,
            "applied_substitution": {"indices": applied.get("indices"),
                                     "replaced_degree": applied.get("replaced_degree"),
                                     "destination_degree": applied.get("destination_degree")},
            "deviation_type1_preferred_edge": edge.get("preferred"),
            "intent_statuses": statuses}


def run_hr212() -> dict:
    label, rel = "hr212", HR212
    if not verify_blob(rel, HR212_BLOB):
        return {"file": rel, "status": "echec"}
    report = run_cli(label, rel)
    counts = check_generic(label, report)
    units = observations(report, "functional_unit_candidate")
    formulas = observations(report, "harmonic_formula_candidate")
    iv_units = 0
    for span, edge_idx, anchor in (([0, 5760], [1, 2], 1), ([17280, 23040], [8, 9], 8),
                                   ([34560, 40320], [17, 18], 17)):
        unit = find_unit(units, span)
        if edge_at(unit, edge_idx).get("preferred") == "iv_for_ii_substitution_candidate":
            iv_units += 1
        check_slot(label, unit, anchor, [4], [2], False)
    if iv_units != 3:
        fail(f"hr212_iv_units:{iv_units}!=3")
    deceptive = find_unit(units, [23040, 28800])
    if deceptive.get("terminal") != "deceptive":
        fail(f"hr212_deceptive_terminal:{deceptive.get('terminal')}")
    if edge_at(deceptive, [12, 13]).get("preferred") != "tonic_substitute_deceptive_candidate":
        fail(f"hr212_deceptive_edge:{edge_at(deceptive, [12, 13])!r}")
    check_slot(label, deceptive, 13, [6], [1], False)
    names = {f.get("name") for f in formulas if f.get("span_ticks") == [1920, 5760]}
    if names != {"predominant_dominant_tonic", "subdominant_dominant_tonic"}:
        fail(f"hr212_concurrent_formulas:{names}")
    substituted = [f for f in formulas if f.get("span_ticks") == [1920, 5760]
                   and f.get("name") == "predominant_dominant_tonic"]
    pos = (substituted[0].get("positions") or [{}])[0] if substituted else {}
    if pos.get("basis") != "structural_substitution" or pos.get("observed_degrees") != [4] \
            or pos.get("substitution_options") != [2]:
        fail(f"hr212_formula_position:{pos!r}")
    # Intentions historiques + predicat d'intervention, en un seul parcours CLI.
    spec = split_spec(ANALYSIS / "validation" / "intents" / "h33-intervention-kind.json",
                      "hr212", "hr212-spec.json",
                      extra=ANALYSIS / "validation" / "intents" / "hr212.json")
    intent = run_cli("hr212-intent", rel, intent_spec=spec)
    statuses = intent_statuses(intent)
    expected = {"iv-v-i": "supported", "strict-ii-v-i": "substitution_only",
                "alternative-slot": "supported", "avoid-iv-v-i": "avoidance_conflict",
                "deceptive-arrival": "supported",
                "unfulfilled-authentic": "not_demonstrated",
                "hr212-iv-for-ii-substitution-only": "substitution_only",
                "hr212--interpolated-alone-not-supported": "not_demonstrated"}
    if statuses != expected:
        fail(f"hr212_intent_statuses:{statuses}!={expected}")
    return {"file": rel, "blob_sha1": HR212_BLOB,
            "attacks": len(report["features"]["notes"]), "counts": counts,
            "iv_for_ii_units": iv_units,
            "deceptive_unit_span": deceptive.get("span_ticks"),
            "concurrent_formula_names_span1920": sorted(names),
            "intent_statuses": statuses}


def run_extra_witnesses() -> dict:
    rows = {}

    # OCOMP-367 : seule appliquee interpolee du stock balaye.
    if verify_blob(OCOMP, OCOMP_BLOB):
        report = run_cli("ocomp367", OCOMP)
        counts = check_generic("ocomp367", report)
        units = observations(report, "functional_unit_candidate")
        unit = find_unit(units, [9600, 28800])
        interp = intervention_at(unit, "applied_dominant_interpolation_candidate")
        if interp.get("indices") != [5, 6, 7] \
                or interp.get("predecessor_degree") != 1 \
                or interp.get("destination_degree") != 4:
            fail(f"ocomp_applied_interpolation:{interp!r}")
        check_slot("ocomp367", unit, 6, [], [], True)
        subst = intervention_at(unit, "applied_dominant_substitution_candidate")
        if subst.get("indices") != [8, 9] or subst.get("replaced_degree") != 1:
            fail(f"ocomp_applied_substitution_contrast:{subst!r}")
        check_slot("ocomp367", unit, 8, [], [1], False)
        rows["ocomp367"] = {"file": OCOMP, "blob_sha1": OCOMP_BLOB,
                            "attacks": len(report["features"]["notes"]), "counts": counts,
                            "applied_interpolation_indices": interp.get("indices"),
                            "applied_substitution_indices": subst.get("indices")}

    # CM-320 : depart plagal VI, abstention napolitaine explicite.
    if verify_blob(CM320, CM320_BLOB):
        report = run_cli("cm320", CM320)
        counts = check_generic("cm320", report)
        plagals = observations(report, "plagal_unit_candidate")
        spans = [p.get("span_ticks") for p in plagals
                 if p.get("start_degree") == 6]
        expected_spans = [[7200, 10080], [27360, 30240], [47520, 50400], [67680, 70560]]
        if spans != expected_spans:
            fail(f"cm320_plagal_vi_spans:{spans}!={expected_spans}")
        for p in plagals:
            if p.get("span_ticks") in expected_spans and (
                    p.get("preparation_degrees") != [4]
                    or p.get("preparation_families") != ["diatonic_predominant"]
                    or p.get("neapolitan_preparation") is not False):
                fail(f"cm320_plagal_vi_shape:{p.get('span_ticks')}:{p!r}")
        spec = ANALYSIS / "validation" / "intents" / "h33-plagal-unit.json"
        intent = run_cli("cm320-intent", CM320, intent_spec=spec)
        statuses = intent_statuses(intent)
        expected = {"require-vi-start-plagal": "supported",
                    "avoid-neapolitan-on-witness": "not_observed_not_proven_absent"}
        if statuses != expected:
            fail(f"cm320_intent_statuses:{statuses}!={expected}")
        rows["cm320"] = {"file": CM320, "blob_sha1": CM320_BLOB,
                         "attacks": len(report["features"]["notes"]), "counts": counts,
                         "plagal_vi_spans": spans, "intent_statuses": statuses}

    # OLART-234 la-meme-ligne : tete substituante VI preferee au saut sec.
    if verify_blob(OLART_BASSE, OLART_BASSE_BLOB):
        report = run_cli("olart-basse", OLART_BASSE)
        counts = check_generic("olart-basse", report)
        unit = find_unit(observations(report, "functional_unit_candidate"), [20160, 23040])
        edge = edge_at(unit, [13, 14])
        kinds = [a.get("kind") for a in edge.get("alternatives") or []]
        if kinds != ["tonic_substitute_head_candidate", "jump_to_dominant_candidate"] \
                or edge.get("preferred") != "tonic_substitute_head_candidate":
            fail(f"olart_basse_head_edge:{edge!r}")
        check_slot("olart-basse", unit, 13, [6], [1], False)
        rows["olart-basse"] = {"file": OLART_BASSE, "blob_sha1": OLART_BASSE_BLOB,
                               "attacks": len(report["features"]["notes"]), "counts": counts,
                               "head_edge_alternatives": kinds,
                               "head_edge_preferred": edge.get("preferred")}

    # MTE-1221 : deviations types 2 et 3, substitution > deviation.
    if verify_blob(MTE1221, MTE1221_BLOB):
        report = run_cli("mte1221", MTE1221)
        counts = check_generic("mte1221", report)
        units = observations(report, "functional_unit_candidate")
        german = find_unit(units, [5760, 13440])
        for indices in ([3, 4], [4, 5]):
            kinds = [a.get("kind") for a in edge_at(german, indices).get("alternatives") or []]
            if "deviation_type2_enharmonic_reinterpretation_candidate" not in kinds:
                fail(f"mte1221_deviation_type2:{indices}:{kinds}")
        glide = edge_at(german, [5, 6])
        type3 = [a for a in glide.get("alternatives") or []
                 if a.get("kind") == "deviation_type3_chromatic_glide_candidate"]
        if not type3 or not type3[0].get("chromatic_connection"):
            fail(f"mte1221_deviation_type3:{glide!r}")
        first = find_unit(units, [0, 5760])
        both = edge_at(first, [1, 2])
        kinds = [a.get("kind") for a in both.get("alternatives") or []]
        if kinds != ["iv_for_ii_substitution_candidate",
                     "deviation_type3_chromatic_glide_candidate"] \
                or both.get("preferred") != "iv_for_ii_substitution_candidate":
            fail(f"mte1221_substitution_over_deviation:{both!r}")
        rows["mte1221"] = {"file": MTE1221, "blob_sha1": MTE1221_BLOB,
                           "attacks": len(report["features"]["notes"]), "counts": counts,
                           "deviation_type2_edges": [[3, 4], [4, 5]],
                           "substitution_over_deviation_edge": both.get("indices")}
    return rows


def main() -> int:
    OUT_BASE.mkdir(parents=True, exist_ok=True)
    rows = []
    for runner in (run_cm212, run_olart_cadencer, run_hr112, run_hr212):
        row = runner()
        rows.append(row)
        emit(row)
    extra = run_extra_witnesses()
    emit(extra)
    rows.append(extra)
    if any(ABSTENTION_COUNTS.values()):
        fail(f"abstention_kinds_present_in_witnesses:{ABSTENTION_COUNTS}")
    ok = not FAILURES
    emit({
        "h33_cycle_interventions": {
            "status": "complete" if ok else "echec",
            "promoted_status": bool(ok),
            "witness_core": ["CM-212", "OLART-234/cadencer-sans-conclure",
                             "HR-112", "HR-212"],
            "witness_extra": ["OCOMP-367", "CM-320", "OLART-234/la-meme-ligne",
                              "MTE-1221"],
            "failures": FAILURES,
            "limits": [
                "Observed degrees are never rewritten: substitution slots, "
                "interpolation flags and local arrivals stay separate views; "
                "every anchor note id belongs to the analysed features.",
                "Concurrent readings are preserved (overlapping HR-112 units, "
                "unresolved pleonastic edge, IV + deviation-type-3 edge, "
                "VI head + dry jump, both HR-212 formulas on one span); "
                "preference orders alternatives without electing a reduction.",
                "No reduction is imposed: phrase_boundary and "
                "global_segmentation stay not_established on every unit, "
                "plagal cadence/closure stay not_established, and formula "
                "catalogue identity stays not_established.",
                "Plagal VI-start candidates are observed only with a diatonic "
                "preparation; every row carries the explicit neapolitan "
                "abstention when the neapolitan family is absent. No III-start "
                "plagal and no neapolitan preparation occur in the witness "
                "files (stock census in the execution report).",
                "No interpolated_sequence_candidate (Beaudet interpolation "
                "type 2 over internal sequences) occurs in the witness files; "
                "the 240-MIDI stock census is reported separately and is not "
                "replayed by this script.",
                "Intent statuses are exact-span, midi_ticks/gm1-scoped: a "
                "shifted span stays not_demonstrated, substitution-only stays "
                "distinct from supported, and the unknown profile stays "
                "blocked_input_or_detector.",
            ],
            "abstentions_in_witness_files": {
                **ABSTENTION_COUNTS,
                "note": "counted in the eight CLI reports read above; stock-wide "
                        "census (240 MIDI docs/courses) in cycle-interventions-execution.md",
            },
        }
    })
    if not ok:
        print("H33 cycle interventions validation FAILED: " + "; ".join(FAILURES),
              file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
