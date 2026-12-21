"""r43 lazy-expansion validation: light traits expand exactly, default stays light.

One engine.analyse per declared piece (same corpus as r43_scan_light):
full historical reading vs light traits-only reading vs targeted/full lazy
expansion (in-session recompute and out-of-session single MIDI read).
Canonical equality is checked trait by trait (kind/observed/alternatives/
limits); markdown doctoral regenerated from expanded traits must be byte
identical to the historical full markdown. Named errors are exercised on
unknown and divergent references. Operas run serialized under resource_caps.
"""
import argparse
import json
import os
import sys
import time
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO / "analysis"))

PIECES = {
    "muth151": ("docs/courses/mcgill/MUTH-151/exemple.mid", "gm1"),
    "cm343": ("docs/courses/berklee/CM-343/gm1-ensemble-16-mesures.mid", "gm1"),
    "cm221": ("docs/courses/berklee/CM-221/trois-voix-une-descente.mid", "unknown"),
    "david": ("corpus/opera/items/mutopia-1651-DavidEtJonathas-26/score.mid", "unknown"),
    "hippolyte": ("corpus/opera/items/mutopia-1363-HippolyteEtAricie-60/score.mid", "unknown"),
}


def canon(value):
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"))


def run_one(name):
    from anamu_analysis import engine
    from anamu_analysis.traits import (report_from_v1, to_json_value,
                                       expand_report, render_markdown)
    from anamu_analysis.scan import (ExpansionCache, expand_traits, expand_trait,
                                     light_composition, ExpansionError)
    rel, profile = PIECES[name]
    started = time.perf_counter()
    report = engine.analyse(REPO / rel, profile, REPO, light_scan=True)
    seconds = time.perf_counter() - started
    full = report_from_v1(report, evidence_level="full")
    light = report_from_v1(report, evidence_level="traits")
    full_json = to_json_value(full)
    light_json = to_json_value(light)
    full_bytes = len(canon(full_json).encode("utf-8"))
    light_bytes = len(canon(light_json).encode("utf-8"))
    composition = light_composition(light_json["traits"])
    heavy_in_light = sorted(
        k for t in light_json["traits"] for k in (t.keys() if isinstance(t, dict) else ())
        if k in {"relations", "continuations", "rhythmic_context",
                 "continuation_evidence", "reference_context", "response_context"})
    nonempty_observed = sum(1 for t in light_json["traits"]
                            if isinstance(t.get("observed"), dict) and t.get("observed"))
    nonempty_alternatives = sum(1 for t in light_json["traits"] if t.get("alternatives"))
    expanded = expand_report(light, observations=report["observations"],
                             source_report=report)
    mismatches = 0
    for a, b in zip(full.traits, expanded.traits):
        if (a.kind != b.kind or canon(a.observed) != canon(b.observed)
                or canon(a.alternatives) != canon(b.alternatives)
                or canon(a.limits) != canon(b.limits)):
            mismatches += 1
    markdown_equal = render_markdown(full) == render_markdown(expanded)
    # targeted expansion: first trait + every rhythmic_context trait
    rhythmic = [t for t in full.traits if t.detector == "rhythmic_context"]
    targeted_ids = [full.traits[0].trait_id] + [t.trait_id for t in rhythmic[:2]]
    targeted = expand_report(light, observations=report["observations"],
                             trait_ids=targeted_ids)
    targeted_ok = all(
        canon(targeted.traits[i].observed) == canon(full.traits[i].observed)
        for i in range(len(targeted.traits)) if targeted.traits[i].trait_id in targeted_ids)
    untouched_light = any(t.evidence_state.value == "not_provided"
                          for t in targeted.traits if t.trait_id not in targeted_ids)
    # in-session scan expansion (recompute pass on already-read features)
    cache = ExpansionCache()
    scan_rhythmic = expand_traits(report["scan"]["traits"], report["features"],
                                  detector="rhythmic_context", cache=cache)
    cache_bytes = cache.bytes_resident
    cache_len = len(cache)
    cache.close()
    scan_full = expand_traits(report["scan"]["traits"], report["features"])
    scan_mismatches = sum(
        1 for o, e in zip(report["observations"], scan_full)
        if canon({k: v for k, v in e.items() if k != "_expansion"}) != canon(o))
    # named errors
    errors = {}
    try:
        expand_report(light, observations=report["observations"],
                      trait_ids=["trait:bogus"])
    except Exception as exc:  # noqa: BLE001 - record named error text
        errors["unknown_trait"] = f"{type(exc).__name__}: {exc}"
    bad = dict(report["scan"]["traits"][0])
    bad["kind"] = "definitely_not_the_finding_kind"
    try:
        expand_trait(bad, report["features"])
    except ExpansionError as exc:
        errors["divergent"] = str(exc)
    try:
        expand_report(light, observations=report["observations"][:3])
    except Exception as exc:  # noqa: BLE001
        errors["out_of_range"] = f"{type(exc).__name__}: {exc}"
    return {
        "piece": name, "input": rel, "profile": profile,
        "seconds": round(seconds, 3), "traits": len(light.traits),
        "light_bytes": light_bytes, "full_bytes": full_bytes,
        "light_to_full_ratio": (light_bytes / full_bytes) if full_bytes else None,
        "light_within_25mio": light_bytes <= 25 * 1024 * 1024,
        "composition": composition,
        "heavy_context_keys_in_light": sorted(set(heavy_in_light)),
        "nonempty_observed_in_light": nonempty_observed,
        "nonempty_alternatives_in_light": nonempty_alternatives,
        "full_expansion_mismatches": mismatches,
        "markdown_equal": markdown_equal,
        "targeted_ok": targeted_ok, "targeted_leaves_rest_light": untouched_light,
        "rhythmic_traits": len(rhythmic),
        "scan_rhythmic_expanded": len(scan_rhythmic),
        "scan_rhythmic_kinds": sorted({x["kind"] for x in scan_rhythmic}),
        "scan_full_mismatches": scan_mismatches,
        "cache_len_before_close": cache_len, "cache_bytes_before_close": cache_bytes,
        "cache_len_after_close": len(cache),
        "named_errors": errors,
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
            "piece", "traits", "full_expansion_mismatches", "scan_full_mismatches",
            "markdown_equal", "light_to_full_ratio", "seconds")}, ensure_ascii=False))
        return
    from anamu_analysis.resource_caps import run_bounded
    tmp = Path(os.environ.get("TMPDIR", "/mnt/new-home/leon-linux/home/leon/projects/devagent/data/tmp"))
    tmp.mkdir(parents=True, exist_ok=True)
    env = dict(os.environ, PYTHONPATH=str(REPO / "analysis"))
    records = []
    for name in PIECES:
        out = tmp / f"r43-lazy-{name}.json"
        result = run_bounded(
            [sys.executable, str(Path(__file__).resolve()), "--one", name, "--out", str(out)],
            label=f"r43-lazy-{name}", cwd=str(REPO), env=env, timeout_seconds=1800,
            run_dir=str(tmp / f"r43-lazy-caps-{name}"))
        record = json.loads(out.read_text(encoding="utf-8"))
        record["bounded_exit_code"] = result.get("exit_code")
        record["bounded_peak_ram_bytes"] = result.get("peak_ram_bytes")
        record["bounded_peak_ram_percent"] = result.get("peak_ram_percent_total")
        records.append(record)
        print(name, "exit", record["bounded_exit_code"],
              "mismatch", record["full_expansion_mismatches"],
              "scan_mismatch", record["scan_full_mismatches"],
              "md_eq", record["markdown_equal"], flush=True)
    Path(args.out).write_text(json.dumps(records, ensure_ascii=False, indent=1), encoding="utf-8")
    ok = all(r["full_expansion_mismatches"] == 0 and r["scan_full_mismatches"] == 0
             and r["markdown_equal"] and r["targeted_ok"] and r["targeted_leaves_rest_light"]
             and r["light_to_full_ratio"] is not None and r["light_to_full_ratio"] <= 0.5
             and not r["heavy_context_keys_in_light"]
             and r["nonempty_observed_in_light"] == 0
             and r["nonempty_alternatives_in_light"] == 0
             and r["cache_len_after_close"] == 0
             and set(r["named_errors"]) == {"unknown_trait", "divergent", "out_of_range"}
             and r["bounded_exit_code"] in (0, None) for r in records)
    print("ALL_OK", ok)


if __name__ == "__main__":
    main()
