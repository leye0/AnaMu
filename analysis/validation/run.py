"""Execute existing musical CLI routes; no assertions or test suite."""
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import time

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "analysis"))
from anamu_analysis.compact_report import read_report_value
REQUESTS = Path(__file__).resolve().parent / "requests"
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from anamu_analysis.run_workspace import (dated_run_dir, enforce_quota,
                                          keep_requested, measure_runs,
                                          purge_run, resolve_run_root)  # noqa: E402
COMMANDS = {
    "analyse", "score-notation", "score-counterpoint", "score-entries",
    "score-motifs", "score-collections", "percussion-study", "audio-study",
    "spectral-study", "spectral-voicing", "midi-correspondence", "transposition-study", "transposition-projection", "score-navigation", "navigation-projection", "written-ornament-study",
}


def valid_name(value):
    if not isinstance(value, str) or not re.fullmatch(r"[a-zA-Z0-9][a-zA-Z0-9_-]{0,100}", value):
        raise ValueError("Invalid request or case identifier")
    return value


def select_request():
    explicit = os.environ.get("REQUEST_NAME", "").strip()
    if explicit:
        return REQUESTS / (valid_name(explicit) + ".json")
    branch = os.environ.get("BRANCH_NAME", "")
    if branch.startswith("agent/"):
        slug = branch.removeprefix("agent/").replace("/", "--")
        if re.fullmatch(r"[a-zA-Z0-9][a-zA-Z0-9_-]{0,100}", slug):
            candidate = REQUESTS / (slug + ".json")
            if candidate.is_file():
                return candidate
    return REQUESTS / "baseline.json"


def write_json(path, obj):
    path.write_text(json.dumps(obj, ensure_ascii=False, separators=(",", ":")) + "\n", encoding="utf-8")


def fields(report, selectors):
    result = {}
    for key in selectors:
        if not isinstance(key, str):
            raise ValueError("Report fields must be dotted strings")
        node = report
        for part in key.split("."):
            if not isinstance(node, dict) or part not in node:
                node = None
                break
            node = node[part]
        result[key] = node
    return result


def main():
    # Mandated run root ($ANAMU_RUN_ROOT/$TMPDIR/project data/tmp), never the
    # repo .cache by default; RUNNER_TEMP (GitHub Actions) stays accepted as
    # an explicit host choice. Each validation run writes in a dated folder
    # under anamu-runs/ (exist_ok-safe, never a fixed shared folder): purged
    # at the end by default, kept only on explicit opt-in (--keep /
    # $ANAMU_RUN_KEEP=1 / proof marking), and quota-evicted oldest-first when
    # kept. On GitHub Actions the folder is uploaded as an artifact before
    # any purge (workflow path uses the dated glob).
    runner_temp = os.environ.get("RUNNER_TEMP", "").strip()
    keep = keep_requested()
    if runner_temp:
        base = Path(runner_temp)
        out = dated_run_dir("anamu-musical", root=base)
    else:
        base = resolve_run_root()
        out = dated_run_dir("anamu-musical", root=base)
        enforce_quota(base)
    print(json.dumps({"run_root": str(base), "run_out": str(out),
                      "quota_bytes": enforce_quota(base)["quota_bytes"]}), flush=True)
    request = select_request()
    raw = request.read_bytes()
    spec = json.loads(raw)
    cases = spec["cases"]
    if not isinstance(cases, list) or not 1 <= len(cases) <= 12:
        raise ValueError("A request must specify 1–12 musical passages")
    prepared = []
    names = set()
    for case in cases:
        name = valid_name(case["id"])
        args = case["args"]
        if name in names or not isinstance(args, list) or not args or not all(isinstance(a, str) for a in args):
            raise ValueError("Invalid or duplicate case")
        if args[0] not in COMMANDS or any(a.split("=", 1)[0] in {"--repo", "--out"} for a in args):
            raise ValueError("Use an existing musical CLI command; output and repo are controlled")
        names.add(name)
        prepared.append((name, args, case.get("report_fields", [])))
    commit = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip()
    meta = {"commit": commit, "request": request.relative_to(ROOT).as_posix(),
            "request_sha256": hashlib.sha256(raw).hexdigest(), "cases": []}
    print(json.dumps({"commit": commit, "request": meta["request"]}), flush=True)
    write_json(out / "execution.json", meta)
    for name, args, selectors in prepared:
        folder = out / name
        folder.mkdir(exist_ok=True)
        cmd = [sys.executable, "-m", "anamu_analysis", "--repo", str(ROOT), *args, "--out", str(folder)]
        print("\n=== " + name + " ===\n" + json.dumps(cmd, ensure_ascii=False), flush=True)
        start = time.monotonic()
        status = {"id": name, "command": cmd}
        with (folder / "execution.log").open("w", encoding="utf-8") as log:
            try:
                result = subprocess.run(cmd, cwd=ROOT, stdout=log, stderr=subprocess.STDOUT, timeout=180, check=False)
                status["exit_code"] = result.returncode
            except subprocess.TimeoutExpired:
                status["exit_code"] = None
                status["reason"] = "timeout"
        status["seconds"] = round(time.monotonic() - start, 3)
        report = folder / "report.json"
        status["report_present"] = report.is_file()
        if report.is_file():
            status["report_sha256"] = hashlib.sha256(report.read_bytes()).hexdigest()
            if selectors:
                status["observations"] = fields(read_report_value(report), selectors)
        meta["cases"].append(status)
        write_json(out / "execution.json", meta)
        # Bound logs (12000-char tail); full per-case files stay in the run folder.
        print((folder / "execution.log").read_text(encoding="utf-8", errors="replace")[-12000:], flush=True)
        summary = json.dumps(status, ensure_ascii=False)
        print(summary if len(summary) <= 16000 else summary[:16000] + " … (full metadata in artifact)", flush=True)
    quota_report = enforce_quota(base)
    print(json.dumps({"quota": quota_report}), flush=True)
    measured = measure_runs(base)
    print(json.dumps({"runs_total_bytes": measured["total_bytes"],
                      "runs_evictable_bytes": measured["evictable_bytes"],
                      "runs_quota_bytes": measured["quota_bytes"],
                      "run_kept": keep, "run_out": str(out)}), flush=True)
    ok = all(c["exit_code"] == 0 and c["report_present"] for c in meta["cases"])
    if not keep and not runner_temp:
        purged = purge_run(out)
        print(json.dumps({"run_purged": purged, "run_out": str(out)}), flush=True)
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
