"""r43 light-scan equivalence vs the frozen pre-scan reference (blocking).

Reference (never regenerated here): the fingerprints published by
r43-profilage-timings-modules in ``analysis/examples/compact-report-metrics.md``
("Référence pré-scan figée"), itself anchored on 42.6.  This script hardcodes
those published values and compares, piece by piece on the declared corpus
(3 small pieces + the 2 designated operas), in one serialized bounded run
per piece under ``resource_caps`` (RAM/CPU <= 50 %):

1. frozen fingerprints of the stripped v1 report: ``observations``,
   ``detector_execution`` (executed/blocked + reasons) and ``concept_plan``
   must be canonically equal to the frozen values;
2. light-scan trait projection == reference-trait projection, field by field
   (observation id, detector/version, kind, concept_ids, span
   scope/start/end/raw_span, claim_level, limits), with counts by
   detector/kind/concept; the same projection is checked on the doctoral
   light (``traits`` evidence level) traits;
3. lazy expansion of every published scan trait == the historical
   observation at the same ordinal (canonical, minus the ``_expansion``
   marker injected by the expansion itself), and ``traits.expand_report``
   of the light doctoral report == the full ``report_from_v1`` traits
   (kind/observed/alternatives/limits);
4. doctoral markdown regenerated from the expanded traits is byte-identical
   to the markdown of the full historical traits.

Any mismatch is listed in ``mismatches`` and makes the run exit non-zero in
aggregate mode: there is no tolerance and the frozen reference is never
regenerated or adjusted.  The frozen *traits* fingerprint (full trait JSON)
is reported for transparency but is not used as a blocking equality: the
dependent lazy-expansion task legitimately added ``expansion_ref`` /
``evidence_state`` fields to every trait and the trait ids embed the source
report fingerprint (which hashes the implementation files of the scan layer
itself), so that raw hash cannot be reproduced verbatim after those tasks;
the semantic projection defined by the task spec (item 1) is compared
instead, anchored by the frozen observations fingerprint equality above.
Short outputs only: per-piece JSON records under ``$TMPDIR``.
"""
import argparse
import hashlib
import json
import os
import sys
import time
from collections import Counter
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO / "analysis"))

# Frozen pre-scan reference, verbatim from compact-report-metrics.md
# (r43-profilage-timings-modules, tableau "Référence pré-scan figée").
# Do not update after scan changes: a divergence must fail, not be absorbed.
PIECES = {
    "muth151": {
        "input": "docs/courses/mcgill/MUTH-151/exemple.mid", "profile": "gm1",
        "observations": 245,
        "fp_observations": "sha256:a2a66a8669d1785d20d04d98fad2ca0d47b78fd9b1bf03f35ff94cf89413f02b",
        "fp_detector_execution": "sha256:9d5d5de6acaa62cfb905b337116c9a6492c9f463f4e2abb785512843c5513553",
        "fp_concept_plan": "sha256:a0e5e26e96d4d526f7c6e99d08c7ab96f96f5a2904845255c8a77dbcc8034d32",
        "fp_traits_frozen": "sha256:f0d9cbd3302b7d23d1050c0539004b963ff3c9990a4a9e6ed85ec464e595b1ce",
    },
    "cm343": {
        "input": "docs/courses/berklee/CM-343/gm1-ensemble-16-mesures.mid", "profile": "gm1",
        "observations": 1655,
        "fp_observations": "sha256:b6eab736278c3f7cbdddfb153b1212094d8650fb0c0bb2cbcf9946d624739a75",
        "fp_detector_execution": "sha256:03041086737bbce5aca1f89fb5c088c5183b6575d018dd809f57c5d193a51bcd",
        "fp_concept_plan": "sha256:d1f35553466c089c1ccf83224cffafd5e3d80ab65130ba6b10aa2a3691792195",
        "fp_traits_frozen": "sha256:0d33c002894be29e2c26349b0ba401b1b0df6ce0c6e823a146d3e52a1ab61d08",
    },
    "cm221": {
        "input": "docs/courses/berklee/CM-221/trois-voix-une-descente.mid", "profile": "unknown",
        "observations": 770,
        "fp_observations": "sha256:27c7ccbe427712a6768d4461a79db8d0331e5f92e0944d697f9e4bada718409b",
        "fp_detector_execution": "sha256:89c4b4ef22ea8fac6f187f193b17b3b5f600c171e5d8c7a0f18d22e40933bb2a",
        "fp_concept_plan": "sha256:73b0942052a54b035f77154f093026e8fba4bffb4fc6fcc2b02dbb6b9ffdc2ab",
        "fp_traits_frozen": "sha256:4629dcc2674d2cc304c9dc057aab57f9bbd98f63d62b53ca3fdc720b28b4d79c",
    },
    "david": {
        "input": "corpus/opera/items/mutopia-1651-DavidEtJonathas-26/score.mid", "profile": "unknown",
        "observations": 13829,
        "fp_observations": "sha256:bb93c4fa51cf6053e006bdc469ff035191b6d16079852f0ded98d08a31f80164",
        "fp_detector_execution": "sha256:1d35ec89de1955023ffaf00127a068855db32d9aa33ebdc1b1f7157ced7033b7",
        "fp_concept_plan": "sha256:ae7596af10daf2e2ec348202a575397e176a205586649f1342ad63e94044d28f",
        "fp_traits_frozen": "sha256:1bc005eaec0486f5ea51850b7f9b1102eb6ce18196232fac450736e38f992f58",
    },
    "hippolyte": {
        "input": "corpus/opera/items/mutopia-1363-HippolyteEtAricie-60/score.mid", "profile": "unknown",
        "observations": 9429,
        "fp_observations": "sha256:9c0144aedffc200c56c76bcd82898a3b0ebf7098af9568e11561071464ef4b33",
        "fp_detector_execution": "sha256:8417d71bd9aad3e068e218268c098fb34a55e783473914a32cfd1f579bbd058f",
        "fp_concept_plan": "sha256:16de35e931ad624d238e5291bdcb38ff9422b1c7fe6281ddadcfaa6730120559",
        "fp_traits_frozen": "sha256:069da177a0f2f1ec8cfe2def35e9886cbd37056a6860ce42f2c18f22d7ae437d",
    },
}


def canon(value):
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"))


def _rat(value):
    if value is None:
        return None
    if isinstance(value, dict) and "numerator" in value:
        return (value.get("numerator"), value.get("denominator"))
    if isinstance(value, (list, tuple)) and len(value) == 2:
        return (value[0], value[1])
    return ("raw", canon(value))


def proj_scan_trait(t):
    span = t.get("span") or {}
    return (
        t.get("observation_id"), t.get("detector"), canon(t.get("detector_version")),
        t.get("kind"), tuple(t.get("concept_ids") or ()),
        span.get("scope_kind"), _rat(span.get("start")), _rat(span.get("end")),
        canon(span.get("raw_span")), span.get("coordinate_system"),
        t.get("claim_level"), tuple(t.get("limits") or ()),
    )


def proj_ref_trait(t):
    scope = t.get("scope") or {}
    return (
        t.get("source_observation_id"), t.get("detector"), canon(t.get("detector_version")),
        t.get("kind"), tuple(t.get("concept_ids") or ()),
        scope.get("scope_kind"), _rat(scope.get("start")), _rat(scope.get("end")),
        canon(scope.get("raw_span")), scope.get("coordinate_system"),
        t.get("claim_level"), tuple(t.get("limits") or ()),
    )


def counts(rows, proj):
    by_detector, by_kind, by_concept = Counter(), Counter(), Counter()
    for row in rows:
        p = proj(row)
        by_detector[p[1]] += 1
        by_kind[p[3]] += 1
        for concept in p[4]:
            by_concept[concept] += 1
    return {
        "by_detector": dict(sorted(by_detector.items(), key=lambda kv: str(kv[0]))),
        "by_kind": dict(sorted(by_kind.items(), key=lambda kv: str(kv[0]))),
        "by_concept": dict(sorted(by_concept.items())),
    }


def first_divergences(ref_rows, got_rows, proj_ref, proj_got, limit=5):
    out = []
    for i, (a, b) in enumerate(zip(ref_rows, got_rows)):
        if proj_ref(a) != proj_got(b):
            out.append({"index": i, "reference": list(map(str, proj_ref(a))),
                        "got": list(map(str, proj_got(b)))})
            if len(out) >= limit:
                break
    return out


def run_one(name):
    from anamu_analysis import engine
    from anamu_analysis.detectors import fingerprint_prescan_report, _profile_jsonable
    from anamu_analysis.traits import (canonical_fingerprint, expand_report,
                                       loads, dumps, report_from_v1,
                                       render_markdown, to_json_value)
    from anamu_analysis.scan import expand_traits

    spec = PIECES[name]
    mismatches = []
    calls = {"n": 0}
    original = engine.read_midi

    def counting(path, prof="unknown"):
        calls["n"] += 1
        return original(path, prof)

    engine.read_midi = counting
    started = time.perf_counter()
    try:
        report = engine.analyse(REPO / spec["input"], spec["profile"], REPO, light_scan=True)
    finally:
        engine.read_midi = original
    seconds = time.perf_counter() - started
    if calls["n"] != 1:
        mismatches.append(f"midi_reads={calls['n']} expected 1")

    stripped = {k: v for k, v in report.items() if k not in ("scan", "detector_profile")}
    fps = fingerprint_prescan_report(stripped)
    for key, field in (("observations", "fp_observations"),
                       ("detector_execution", "fp_detector_execution"),
                       ("concept_plan", "fp_concept_plan")):
        if fps[key] != spec[field]:
            mismatches.append(f"frozen fingerprint {key}: got {fps[key]} frozen {spec[field]}")
    if len(report["observations"]) != spec["observations"]:
        mismatches.append(
            f"observations count {len(report['observations'])} != frozen {spec['observations']}")

    execution = report["detector_execution"]
    exec_counts = Counter(r.get("status") for r in execution)
    blocked_reasons = sorted({r.get("reason") for r in execution if r.get("status") == "blocked"})
    concept_states = dict(sorted(Counter(p["state"] for p in report["concept_plan"]).items()))

    full = report_from_v1(stripped, evidence_level="full")
    light = report_from_v1(stripped, evidence_level="traits")
    full_json = to_json_value(full)
    light_json = to_json_value(light)
    ref_traits = full_json["traits"]
    scan_traits = report["scan"]["traits"]
    light_traits = light_json["traits"]

    scan_proj = [proj_scan_trait(t) for t in scan_traits]
    ref_proj = [proj_ref_trait(t) for t in ref_traits]
    light_proj = [proj_ref_trait(t) for t in light_traits]
    if scan_proj != ref_proj:
        mismatches.append(
            f"scan projection != reference traits projection "
            f"({sum(1 for a, b in zip(scan_proj, ref_proj) if a != b)} differing rows, "
            f"len {len(scan_proj)} vs {len(ref_proj)})")
    if light_proj != ref_proj:
        mismatches.append("light doctoral traits projection != reference traits projection")
    heavy_in_scan = sorted({k for t in scan_traits for k in t.keys()
                            if k in ("observed", "candidate_interpretations")})
    if heavy_in_scan:
        mismatches.append(f"heavy keys in scan emission: {heavy_in_scan}")
    if any(t.get("alternatives") for t in light_traits):
        mismatches.append("nonempty alternatives in light doctoral traits")
    if any(isinstance(t.get("observed"), dict) and t.get("observed") for t in light_traits):
        mismatches.append("nonempty observed in light doctoral traits")

    scan_counts = counts(scan_traits, proj_scan_trait)
    ref_counts = counts(ref_traits, proj_ref_trait)
    if scan_counts != ref_counts:
        mismatches.append("counts by detector/kind/concept differ scan vs reference")

    projection_fp = "sha256:" + hashlib.sha256(
        canon([list(map(str, p)) for p in ref_proj]).encode("utf-8")).hexdigest()
    traits_fp_current = canonical_fingerprint(ref_traits)
    traits_fp_without_additive = canonical_fingerprint(
        [{k: v for k, v in t.items() if k not in ("expansion_ref", "evidence_state")}
         for t in ref_traits])

    # Lazy expansion of every published scan trait vs historical observations.
    expanded_scan = expand_traits(scan_traits, report["features"])
    scan_mismatches = []
    for i, (obs, exp) in enumerate(zip(report["observations"], expanded_scan)):
        got = {k: v for k, v in exp.items() if k != "_expansion"}
        if canon(_profile_jsonable(got)) != canon(_profile_jsonable(obs)):
            keys = sorted({k for k in set(got) | set(obs)
                           if canon(_profile_jsonable(got.get(k))) != canon(_profile_jsonable(obs.get(k)))})
            scan_mismatches.append({"index": i, "detector": obs.get("detector"),
                                    "kind": obs.get("kind"), "differing_keys": keys})
            if len(scan_mismatches) >= 5:
                break
    if scan_mismatches or len(expanded_scan) != len(report["observations"]):
        mismatches.append(f"scan expansion mismatches: {scan_mismatches[:5]}")

    # Doctoral light -> expand_report vs full historical traits.
    expanded_doc = expand_report(light, observations=report["observations"],
                                 source_report=stripped)
    doc_mismatches = 0
    for a, b in zip(full.traits, expanded_doc.traits):
        if (a.kind != b.kind or canon(a.observed) != canon(b.observed)
                or canon(a.alternatives) != canon(b.alternatives)
                or canon(a.limits) != canon(b.limits)):
            doc_mismatches += 1
    if doc_mismatches:
        mismatches.append(f"doctoral expansion mismatches: {doc_mismatches}")

    md_full = render_markdown(full)
    md_expanded = render_markdown(expanded_doc)
    markdown_equal = md_full == md_expanded
    if not markdown_equal:
        mismatches.append("doctoral markdown from expanded traits differs from full reference")

    # Reader round-trip of the light doctoral report through the codec.
    roundtrip = loads(dumps(light))
    roundtrip_proj = [proj_ref_trait(t) for t in to_json_value(roundtrip)["traits"]]
    reader_ok = roundtrip_proj == light_proj
    if not reader_ok:
        mismatches.append("light doctoral report codec round-trip projection differs")

    return {
        "piece": name, "input": spec["input"], "profile": spec["profile"],
        "seconds": round(seconds, 3), "midi_reads": calls["n"],
        "observations": len(report["observations"]),
        "fingerprints_current": fps,
        "fingerprints_frozen": {
            "observations": spec["fp_observations"],
            "detector_execution": spec["fp_detector_execution"],
            "concept_plan": spec["fp_concept_plan"],
            "traits_published": spec["fp_traits_frozen"],
        },
        "frozen_equal": {k: fps[k] == spec[f"fp_{k}"] for k in
                         ("observations", "detector_execution", "concept_plan")},
        "traits_fingerprint_note": (
            "raw frozen traits fingerprint not reproducible verbatim after the "
            "dependent tasks: additive expansion_ref/evidence_state fields and "
            "source-report-fingerprint-derived trait ids (implementation files "
            "of the scan layer changed by construction); semantic projection "
            "compared instead, anchored by frozen observations equality"),
        "traits_fingerprint_current_full": traits_fp_current,
        "traits_fingerprint_without_additive_fields": traits_fp_without_additive,
        "projection_fingerprint": projection_fp,
        "projection_equal_scan_vs_reference": scan_proj == ref_proj,
        "projection_equal_light_vs_reference": light_proj == ref_proj,
        "projection_first_divergences": first_divergences(
            ref_traits, scan_traits, proj_ref_trait, proj_scan_trait),
        "counts_equal": scan_counts == ref_counts,
        "counts": scan_counts,
        "detector_execution_status_counts": dict(sorted(exec_counts.items(), key=lambda kv: str(kv[0]))),
        "detector_execution_blocked_reasons": blocked_reasons,
        "concept_plan_states": concept_states,
        "scan_expansion_mismatches": scan_mismatches,
        "doctoral_expansion_mismatches": doc_mismatches,
        "markdown_equal": markdown_equal,
        "markdown_sha256": "sha256:" + hashlib.sha256(md_full.encode("utf-8")).hexdigest(),
        "markdown_bytes": len(md_full.encode("utf-8")),
        "codec_roundtrip_projection_equal": reader_ok,
        "heavy_keys_in_scan_emission": heavy_in_scan,
        "mismatches": mismatches,
        "ok": not mismatches,
    }


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--one", choices=sorted(PIECES))
    ap.add_argument("--out", required=True)
    args = ap.parse_args()
    if args.one:
        record = run_one(args.one)
        Path(args.out).write_text(json.dumps(record, ensure_ascii=False, indent=1), encoding="utf-8")
        print(json.dumps({k: record[k] for k in (
            "piece", "observations", "ok", "mismatches", "projection_equal_scan_vs_reference",
            "markdown_equal", "seconds")}, ensure_ascii=False))
        return 0 if record["ok"] else 1
    from anamu_analysis.resource_caps import run_bounded
    tmp = Path(os.environ.get("TMPDIR", "/mnt/new-home/leon-linux/home/leon/projects/devagent/data/tmp"))
    tmp.mkdir(parents=True, exist_ok=True)
    env = dict(os.environ, PYTHONPATH=str(REPO / "analysis"))
    records = []
    for name in PIECES:
        out = tmp / f"r43-scan-equiv-{name}.json"
        result = run_bounded(
            [sys.executable, str(Path(__file__).resolve()), "--one", name, "--out", str(out)],
            label=f"r43-scan-equiv-{name}", cwd=str(REPO), env=env, timeout_seconds=1800,
            run_dir=str(tmp / f"r43-scan-equiv-caps-{name}"))
        record = json.loads(out.read_text(encoding="utf-8"))
        record["bounded_exit_code"] = result.get("exit_code")
        caps_path = tmp / f"r43-scan-equiv-caps-{name}" / "resource-caps.json"
        caps = json.loads(caps_path.read_text(encoding="utf-8")) if caps_path.is_file() else {}
        total_ram = (caps.get("caps") or {}).get("ram_total_bytes")
        record["bounded_peak_ram_bytes"] = caps.get("peak_ram_bytes", result.get("peak_ram_bytes"))
        record["bounded_peak_ram_percent"] = (
            round(100 * record["bounded_peak_ram_bytes"] / total_ram, 2)
            if total_ram and record["bounded_peak_ram_bytes"] else None)
        peak_cores = caps.get("peak_interval_cpu_cores")
        total_cores = (caps.get("caps") or {}).get("cpu_total_cores") or 4
        record["bounded_peak_cpu_percent"] = (
            round(100 * peak_cores / total_cores, 2) if peak_cores else None)
        records.append(record)
        print(name, "exit", record["bounded_exit_code"], "ok", record["ok"],
              "mismatches", len(record["mismatches"]),
              "ram%", record["bounded_peak_ram_percent"],
              "cpu%", record["bounded_peak_cpu_percent"], flush=True)
    Path(args.out).parent.mkdir(parents=True, exist_ok=True)
    Path(args.out).write_text(json.dumps(records, ensure_ascii=False, indent=1), encoding="utf-8")
    ok = all(r["ok"] and r["bounded_exit_code"] in (0, None) for r in records)
    print("ALL_OK", ok)
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
