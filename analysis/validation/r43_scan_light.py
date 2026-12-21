"""r43 light-scan validation: scan projection vs frozen pre-scan reference.

Frozen detector_execution / concept_plan fingerprints are those published in
``analysis/examples/compact-report-metrics.md`` (r43 pre-scan reference).
One ``engine.analyse(..., light_scan=True)`` per piece; the scan projection
(kinds, concept_ids, spans, claim_levels, stable ids) is compared to the
traits projection derived by ``traits.report_from_v1`` from the same report,
and execution/concept_plan fingerprints are compared to the frozen values.
Heavy (full observations) vs light (scan traits) serialized bytes are
measured per detector.  ``read_midi`` calls are counted by wrapping
``engine.read_midi``.  Operas run serialized under ``resource_caps``.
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
    "muth151": ("docs/courses/mcgill/MUTH-151/exemple.mid", "gm1",
                "sha256:9d5d5de6acaa62cfb905b337116c9a6492c9f463f4e2abb785512843c5513553",
                "sha256:a0e5e26e96d4d526f7c6e99d08c7ab96f96f5a2904845255c8a77dbcc8034d32"),
    "cm343": ("docs/courses/berklee/CM-343/gm1-ensemble-16-mesures.mid", "gm1",
              "sha256:03041086737bbce5aca1f89fb5c088c5183b6575d018dd809f57c5d193a51bcd",
              "sha256:d1f35553466c089c1ccf83224cffafd5e3d80ab65130ba6b10aa2a3691792195"),
    "cm221": ("docs/courses/berklee/CM-221/trois-voix-une-descente.mid", "unknown",
              "sha256:89c4b4ef22ea8fac6f187f193b17b3b5f600c171e5d8c7a0f18d22e40933bb2a",
              "sha256:73b0942052a54b035f77154f093026e8fba4bffb4fc6fcc2b02dbb6b9ffdc2ab"),
    "david": ("corpus/opera/items/mutopia-1651-DavidEtJonathas-26/score.mid", "unknown",
              "sha256:1d35ec89de1955023ffaf00127a068855db32d9aa33ebdc1b1f7157ced7033b7",
              "sha256:ae7596af10daf2e2ec348202a575397e176a205586649f1342ad63e94044d28f"),
    "hippolyte": ("corpus/opera/items/mutopia-1363-HippolyteEtAricie-60/score.mid", "unknown",
                  "sha256:8417d71bd9aad3e068e218268c098fb34a55e783473914a32cfd1f579bbd058f",
                  "sha256:16de35e931ad624d238e5291bdcb38ff9422b1c7fe6281ddadcfaa6730120559"),
}
HEAVY_KEYS = {"observed", "candidate_interpretations"}

def _norm_rat(value):
    if value is None:
        return None
    if isinstance(value, dict):
        return (value.get("numerator"), value.get("denominator"))
    if isinstance(value, (list, tuple)) and len(value) == 2:
        return (value[0], value[1])
    return ("raw", value)

def run_one(name):
    from anamu_analysis import engine
    from anamu_analysis.detectors import fingerprint_prescan_report, _profile_jsonable
    from anamu_analysis.traits import report_from_v1, to_json_value
    rel, profile, frozen_exec, frozen_plan = PIECES[name]
    calls = {"n": 0}
    original = engine.read_midi
    def counting(path, prof="unknown"):
        calls["n"] += 1
        return original(path, prof)
    engine.read_midi = counting
    started = time.perf_counter()
    try:
        report = engine.analyse(REPO / rel, profile, REPO, light_scan=True)
    finally:
        engine.read_midi = original
    seconds = time.perf_counter() - started
    scan = report["scan"]
    stripped = {k: v for k, v in report.items() if k not in ("scan", "detector_profile")}
    fps = fingerprint_prescan_report(stripped)
    traits_json = to_json_value(report_from_v1(stripped))["traits"]
    def proj_traits(rows):
        return [(t.get("kind"), tuple(t.get("concept_ids") or ()),
                 _norm_rat((t.get("scope") or {}).get("start")),
                 _norm_rat((t.get("scope") or {}).get("end")),
                 json.dumps((t.get("scope") or {}).get("raw_span"), sort_keys=True),
                 t.get("claim_level")) for t in rows]
    def proj_scan(rows):
        return [(t.get("kind"), tuple(t.get("concept_ids") or ()),
                 _norm_rat((t.get("span") or {}).get("start")),
                 _norm_rat((t.get("span") or {}).get("end")),
                 json.dumps((t.get("span") or {}).get("raw_span"), sort_keys=True),
                 t.get("claim_level")) for t in rows]
    ref_proj, scan_proj = proj_traits(traits_json), proj_scan(scan["traits"])
    heavy_bytes, heavy_by_detector = 0, {}
    for obs in report["observations"]:
        size = len(json.dumps(_profile_jsonable(obs), ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode())
        heavy_bytes += size
        heavy_by_detector[obs.get("detector")] = heavy_by_detector.get(obs.get("detector"), 0) + size
    light_by_detector = {}
    for row in scan["stats_by_detector"]:
        light_by_detector[row["detector"]] = row["light_bytes"]
    heavy_keys_present = sorted({k for t in scan["traits"] for k in t.keys() & HEAVY_KEYS})
    ids_equal = [t["observation_id"] for t in scan["traits"]] == [o.get("id") for o in report["observations"]]
    return {
        "piece": name, "input": rel, "profile": profile, "seconds": round(seconds, 3),
        "midi_reads": calls["n"], "scan_midi_reads": scan["midi_reads"],
        "traits": len(scan["traits"]),
        "projection_equal": ref_proj == scan_proj,
        "projection_mismatches": sum(1 for a, b in zip(ref_proj, scan_proj) if a != b) + abs(len(ref_proj) - len(scan_proj)),
        "ids_equal": ids_equal,
        "execution_fingerprint_equal_frozen": fps["detector_execution"] == frozen_exec,
        "concept_plan_fingerprint_equal_frozen": fps["concept_plan"] == frozen_plan,
        "blocked_reasons": [r.get("reason") for r in report["detector_execution"] if r.get("status") == "blocked"],
        "heavy_keys_in_light_emission": heavy_keys_present,
        "light_bytes": scan["totals"]["light_bytes"], "heavy_bytes": heavy_bytes,
        "light_to_heavy_ratio": (scan["totals"]["light_bytes"] / heavy_bytes) if heavy_bytes else None,
        "heavy_candidate_count_dropped": scan["totals"]["heavy_candidate_count"],
        "heavy_observed_keys_dropped": scan["totals"]["heavy_observed_keys"],
        "by_detector": [{"detector": d, "heavy_bytes": heavy_by_detector.get(d, 0),
                          "light_bytes": light_by_detector.get(d, 0)}
                         for d in sorted(set(heavy_by_detector) | set(light_by_detector), key=str)],
    }

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--one", choices=sorted(PIECES))
    ap.add_argument("--out", required=True)
    args = ap.parse_args()
    if args.one:
        record = run_one(args.one)
        Path(args.out).write_text(json.dumps(record, ensure_ascii=False, indent=1), encoding="utf-8")
        print(json.dumps({k: record[k] for k in ("piece", "traits", "projection_equal", "midi_reads",
              "execution_fingerprint_equal_frozen", "concept_plan_fingerprint_equal_frozen",
              "light_bytes", "heavy_bytes", "seconds")}, ensure_ascii=False))
        return
    from anamu_analysis.resource_caps import run_bounded
    tmp = Path(os.environ.get("TMPDIR", "/mnt/new-home/leon-linux/home/leon/projects/devagent/data/tmp"))
    env = dict(os.environ, PYTHONPATH=str(REPO / "analysis"))
    records = []
    for name in PIECES:
        out = tmp / f"r43-scan-{name}.json"
        result = run_bounded([sys.executable, str(Path(__file__).resolve()), "--one", name, "--out", str(out)],
                             label=f"r43-scan-{name}", cwd=str(REPO), env=env, timeout_seconds=1200,
                             run_dir=str(tmp / f"r43-scan-caps-{name}"))
        record = json.loads(out.read_text(encoding="utf-8"))
        record["bounded_exit_code"] = result.get("exit_code")
        record["bounded_peak_ram_bytes"] = result.get("peak_ram_bytes")
        records.append(record)
        print(name, "exit", record["bounded_exit_code"], "proj_eq", record["projection_equal"],
              "midi_reads", record["midi_reads"], "traits", record["traits"], flush=True)
    Path(args.out).write_text(json.dumps(records, ensure_ascii=False, indent=1), encoding="utf-8")
    ok = all(r["projection_equal"] and r["midi_reads"] == 1 and r["ids_equal"]
             and r["execution_fingerprint_equal_frozen"] and r["concept_plan_fingerprint_equal_frozen"]
             and not r["heavy_keys_in_light_emission"] and r["bounded_exit_code"] in (0, None) for r in records)
    print("ALL_OK", ok)

if __name__ == "__main__":
    main()
