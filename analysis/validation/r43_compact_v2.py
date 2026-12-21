"""Internement généralisé du codec compact /2 — r43 (chantier 43).

Confrontation canonique bornée et auto-nettoyante :

* pour chaque pièce réelle du corpus déclaré, l'original v1 de
  ``engine.analyse`` et ses projections doctorale complète (/1) et légère
  (``evidence_level='traits'``) sont re-encodées en compact ``/2`` (défaut)
  et en compact ``/1`` historique ; ``expand_value(compact(x))`` doit être
  canoniquement égal à ``x`` (en mémoire) et la relecture fichier à la
  projection JSON de ``x`` -- tout écart est un échec bloquant ;
* les statistiques par table embarquées dans l'enveloppe /2 (définitions,
  références, octets économisés) sont re-comptées depuis l'enveloppe par
  ``compact_report.table_statistics`` et doivent coïncider ;
* la part ``rhythmic_context`` est publiée : octets canoniques des
  observations de ce détecteur, occurrences stage-1 des valeurs répétées
  internées sous ces observations (codec /2), définitions vs occurrences ;
* compatibilité : fichiers historiques v1 et doctoral /1 en JSON plein et
  enveloppes compactes /1 sont relus inchangés par ``read_report_value`` /
  ``traits.loads`` ; erreurs explicites vérifiées (conflit d'id de note,
  collision de marqueur du payload, référence manquante) ;
* producteurs CLI : un run ``analyse-piece`` léger réel écrit un rapport
  dont l'enveloppe porte ``anamu.compact-report/2`` (grep + relecture).

Chaque pièce est traitée une fois, dans un sous-processus lancé sous
l'enveloppe ``resource_caps`` (RAM/CPU ≤ 50 %), sérialisé, jamais relancé ;
un échec ne promeut aucun partiel.  Sorties sous la racine de runs imposée
(``$TMPDIR``), purgées après mesure sauf ``--keep``.

    python analysis/validation/r43_compact_v2.py --estimate-only
    python analysis/validation/r43_compact_v2.py
    python analysis/validation/r43_compact_v2.py --include-big-operas

Code de sortie : 0 si toutes les égalités et cohérences tiennent, 1 si
écart/échec, 2 si usage invalide.  Ce script n'est ni une suite de tests ni
une modification de la CI.
"""
from __future__ import annotations

import argparse
import gc
import hashlib
import json
import os
import shutil
import subprocess
import sys
import time
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO / "analysis"))

from anamu_analysis.resource_caps import (EXIT_CAP_CPU, EXIT_CAP_RAM,
                                          EXIT_REFUSED, EXIT_TIMEOUT,
                                          ResourceCapRefused, run_bounded)
from anamu_analysis.run_workspace import resolve_run_root

CORPUS_SMALL = (
    ("corpus/opera/items/mutopia-1363-HippolyteEtAricie-25/score.mid", "unknown"),
    ("corpus/opera/items/mutopia-1363-HippolyteEtAricie-40/score.mid", "unknown"),
    ("corpus/opera/items/mutopia-1652-LWV61Phaeton-49/score.mid", "unknown"),
    ("corpus/opera/items/mutopia-1651-DavidEtJonathas-39/score.mid", "unknown"),
)
GM1_MEDIUM = ("corpus/opera/items/mutopia-1652-LWV61Phaeton-49/score.mid", "gm1")
BIG_OPERAS = (
    ("corpus/opera/items/mutopia-1651-DavidEtJonathas-26/score.mid", "unknown"),
    ("corpus/opera/items/mutopia-1363-HippolyteEtAricie-60/score.mid", "unknown"),
)


def _sha(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def _canon(value) -> str:
    return json.dumps(value, ensure_ascii=False, sort_keys=True,
                      separators=(",", ":"))


def _canon_bytes(value) -> int:
    return len(_canon(value).encode("utf-8"))


def _json_projection(value):
    return json.loads(json.dumps(value, ensure_ascii=False))


def _aggregate_fingerprints(items) -> str:
    digest = hashlib.sha256()
    for item in items:
        digest.update(_sha(_canon(item)).encode("ascii"))
    return digest.hexdigest()


def _count_midi(path: Path) -> dict:
    import io
    import mido
    raw = path.read_bytes()
    midi = mido.MidiFile(file=io.BytesIO(raw), clip=False)
    notes = events = 0
    for track in midi.tracks:
        events += len(track)
        notes += sum(1 for e in track if e.type == "note_on" and e.velocity > 0)
    return {"bytes": len(raw), "notes": notes, "tracks": len(midi.tracks),
            "events": events}


def git_head() -> str:
    try:
        out = subprocess.run(["git", "rev-parse", "HEAD"], cwd=REPO,
                             capture_output=True, text=True, timeout=30)
        return out.stdout.strip() if out.returncode == 0 else "unknown"
    except (OSError, subprocess.TimeoutExpired):
        return "unknown"


# ---------------------------------------------------------------------------
# Worker (sous enveloppe) : une pièce, verdict + métriques dans un petit JSON
# ---------------------------------------------------------------------------

def _check_codec(value, label, record, failures, staging_dir: Path):
    from anamu_analysis.compact_report import (
        LEGACY_COMPACT_SCHEMA_VERSION, canonical_equal, compact_value,
        dumps_compact, expand_value, loads_report_value, read_report_value,
        table_statistics)
    from anamu_analysis import traits

    canon = _canon(value)
    # File equality is judged against the JSON projection of the original
    # (integer dict keys become strings, as in every historical file):
    # canonical text of the in-memory dict may order multi-digit integer
    # keys numerically where the file form orders them lexicographically.
    canon_file = _canon(_json_projection(value))
    entry = {"plain_canonical_bytes": len(canon.encode("utf-8")),
             "fingerprint": _sha(canon),
             "plain_projection_canonical_bytes": len(canon_file.encode("utf-8"))}
    # /1 historique : aller-retour exact, forme inchangée.
    env1 = compact_value(value, schema_version=LEGACY_COMPACT_SCHEMA_VERSION)
    if env1.get("schema_version") != LEGACY_COMPACT_SCHEMA_VERSION:
        failures.append(f"{label}: legacy envelope schema_version != /1")
    entry["legacy1_bytes"] = _canon_bytes(env1)
    if _canon(expand_value(env1)) != canon:
        failures.append(f"{label}: canonical_mismatch expansion /1 != original")
    legacy_path = staging_dir / f"legacy1-{label}.json"
    legacy_path.write_text(
        dumps_compact(value, schema_version=LEGACY_COMPACT_SCHEMA_VERSION),
        encoding="utf-8")
    if _canon(read_report_value(legacy_path)) != canon_file:
        failures.append(f"{label}: reader_mismatch fichier /1 relu != original")
    legacy_path.unlink(missing_ok=True)
    del env1
    gc.collect()

    # /2 : aller-retour exact, stats embarquées == recount, relecture fichier.
    env2 = compact_value(value)
    if env2.get("schema_version") != "anamu.compact-report/2":
        failures.append(f"{label}: envelope schema_version != anamu.compact-report/2")
    entry["v2_bytes"] = _canon_bytes(env2)
    entry["tables"] = env2["statistics"]["tables"]
    entry["stage1_repeated"] = env2["statistics"]["stage1_repeated"]
    entry["rhythmic_context_stage1"] = env2["statistics"]["rhythmic_context_stage1"]
    if table_statistics(env2) != env2["statistics"]["tables"]:
        failures.append(f"{label}: statistics mismatch embarquées vs recount")
    if env2["statistics"]["plain_canonical_bytes"] != entry["plain_canonical_bytes"]:
        failures.append(f"{label}: plain_canonical_bytes embarqué faux")
    if _canon(expand_value(env2)) != canon:
        failures.append(f"{label}: canonical_mismatch expansion /2 != original")
    text2 = json.dumps(env2, ensure_ascii=False, sort_keys=True,
                       separators=(",", ":")) + "\n"
    if _canon(loads_report_value(text2)) != canon_file:
        failures.append(f"{label}: reader_mismatch fichier /2 relu != original")
    del env2, text2
    gc.collect()

    # Fichier historique plein (JSON non compact) relu sans modification.
    plain_path = staging_dir / f"plain-{label}.json"
    plain_path.write_text(json.dumps(value, ensure_ascii=False), encoding="utf-8")
    if _canon(read_report_value(plain_path)) != canon_file:
        failures.append(f"{label}: reader_mismatch fichier historique relu != original")
    if label.startswith("doctoral") and value.get("schema_version") in (
            "anamu.doctoral-analysis/1", "anamu.doctoral-analysis/2"):
        reread = traits.read_report(plain_path)
        if _canon(traits.to_json_value(reread)) != canon_file:
            failures.append(f"{label}: reader_mismatch traits.read_report != original")
    plain_path.unlink(missing_ok=True)
    record[label] = entry


def _check_errors(failures):
    from anamu_analysis.compact_report import compact_value, expand_value

    def expect_error(label, thunk):
        try:
            thunk()
        except ValueError:
            return
        failures.append(f"explicit_error_missing: {label} n'a pas levé ValueError")

    note = {"id": "n1", "onset_tick": 0, "release_tick": 10, "midi_key": 60,
            "track": 0, "channel": 0, "velocity": 90}
    expect_error("note id conflict /2",
                 lambda: compact_value({"observations": [note, dict(note, release_tick=12)]}))
    expect_error("note id conflict /1",
                 lambda: compact_value({"observations": [note, dict(note, release_tick=12)]},
                                       schema_version="anamu.compact-report/1"))
    expect_error("payload marker collision",
                 lambda: compact_value({"x": {"$list": "lst:abc"}}))
    expect_error("missing $list reference",
                 lambda: expand_value({"schema_version": "anamu.compact-report/2",
                                       "tables": {"lists": {}}, "payload": {"$list": "lst:missing"}}))
    expect_error("cyclic $list reference",
                 lambda: expand_value({"schema_version": "anamu.compact-report/2",
                                       "tables": {"lists": {"lst:a": {"$list": "lst:a"}}},
                                       "payload": {"$list": "lst:a"}}))


def _worker(midi_rel: str, out_json: Path, profile: str = "unknown") -> int:
    from anamu_analysis import traits
    from anamu_analysis.engine import analyse

    failures: list[str] = []
    result: dict = {"input": midi_rel, "midi_profile": profile,
                    "started_at": datetime.now(timezone.utc).isoformat()}
    staging = out_json.parent
    v1 = analyse(REPO / midi_rel, profile=profile, repo=REPO)
    observations = v1.get("observations") or []
    rhythmic = [o for o in observations
                if isinstance(o, dict) and o.get("detector") == "rhythmic_context"]
    rhythmic_bytes = sum(_canon_bytes(o) for o in rhythmic)
    observations_bytes = sum(_canon_bytes(o) for o in observations) or 1
    result["v1_summary"] = {
        "schema_version": v1.get("schema_version"),
        "observations": len(observations),
        "observations_by_detector": dict(sorted(Counter(
            str(o.get("detector")) for o in observations if isinstance(o, dict)).items())),
        "fingerprint": _sha(_canon(v1)),
        "observations_fingerprint_aggregate": _aggregate_fingerprints(observations),
        "rhythmic_context": {
            "observations": len(rhythmic),
            "canonical_bytes": rhythmic_bytes,
            "share_of_observations_bytes": round(rhythmic_bytes / observations_bytes, 6),
        },
    }
    _check_codec(v1, "v1", result, failures, staging)
    gc.collect()
    doctoral_full = traits.to_json_value(traits.report_from_v1(v1))
    result["doctoral_full_schema"] = doctoral_full.get("schema_version")
    _check_codec(doctoral_full, "doctoral_full", result, failures, staging)
    del doctoral_full
    gc.collect()
    doctoral_traits = traits.to_json_value(
        traits.report_from_v1(v1, evidence_level="traits"))
    result["doctoral_traits_schema"] = doctoral_traits.get("schema_version")
    _check_codec(doctoral_traits, "doctoral_traits", result, failures, staging)
    del doctoral_traits, v1
    gc.collect()
    _check_errors(failures)
    result["verdict"] = "pass" if not failures else "fail"
    result["failures"] = failures
    out_json.parent.mkdir(parents=True, exist_ok=True)
    out_json.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n",
                        encoding="utf-8")
    print(json.dumps({"input": midi_rel, "verdict": result["verdict"],
                      "failures": failures}, ensure_ascii=False))
    return 0 if not failures else 1


# ---------------------------------------------------------------------------
# Runner (enveloppe) : sérialisé, jamais relancé, promotion seulement en succès
# ---------------------------------------------------------------------------

def _envelope_exit_code(result: dict) -> int:
    if result.get("status") == "ok":
        return int(result.get("exit_code") or 0)
    return {"cap_ram_exceeded": EXIT_CAP_RAM, "cap_cpu_exceeded": EXIT_CAP_CPU,
            "scope_oom": 137, "timeout_exceeded": EXIT_TIMEOUT,
            "supervisor_error": EXIT_CAP_RAM}.get(result.get("status"), 1)


def run_one(midi_rel: str, out_dir: Path, profile: str = "unknown") -> dict:
    out_dir.mkdir(parents=True, exist_ok=True)
    staging = out_dir.parent / (out_dir.name + f".staging-{os.getpid()}")
    metrics_dir = out_dir.parent / (out_dir.name + f".resource-caps-{os.getpid()}")
    shutil.rmtree(staging, ignore_errors=True)
    shutil.rmtree(metrics_dir, ignore_errors=True)
    staging.mkdir(parents=True, exist_ok=True)
    metrics_dir.mkdir(parents=True, exist_ok=True)
    cmd = [sys.executable, str(Path(__file__).resolve()), "--worker", midi_rel,
           "--worker-profile", profile, "--worker-out", str(staging / "result.json")]
    record: dict = {"input": midi_rel, "midi_profile": profile,
                    "command": "[resource_caps.run_bounded] " + " ".join(cmd),
                    "envelope": "anamu_analysis.resource_caps.run_bounded (RAM/CPU <= 50%)",
                    "started_at": datetime.now(timezone.utc).isoformat()}
    env = {**os.environ, "PYTHONPATH": str(REPO / "analysis")}
    result = refused = None
    try:
        result = run_bounded(cmd, heavy=True, label="r43-compact-v2",
                             run_dir=metrics_dir, env=env, cwd=REPO)
    except ResourceCapRefused as exc:
        refused = str(exc)
    if refused is not None:
        record.update({"status": "resource_cap_refused",
                       "returncode": EXIT_REFUSED, "refusal_detail": refused,
                       "partial_report_promoted": False})
        shutil.rmtree(staging, ignore_errors=True)
        return record
    caps = result.get("caps") or {}
    ram_total = caps.get("ram_total_bytes") or 0
    cpu_total = caps.get("cpu_total_cores") or 0
    peak_ram = int(result.get("peak_ram_bytes") or 0)
    mean_cores = float(result.get("mean_cpu_cores") or 0.0)
    peak_cores = float(result.get("peak_interval_cpu_cores") or 0.0)
    record.update({
        "returncode": _envelope_exit_code(result),
        "child_exit_code": result.get("exit_code"),
        "envelope_status": result.get("status"),
        "envelope_mechanism": result.get("mechanism"),
        "kernel_enforced": bool(result.get("kernel_enforced")),
        "wall_seconds": result.get("wall_seconds"),
        "cpu_seconds": result.get("cpu_seconds"),
        "ram_total_bytes": ram_total,
        "cpu_total_cores": cpu_total,
        "memory_max_bytes": caps.get("memory_max_bytes"),
        "peak_ram_bytes": peak_ram,
        "peak_ram_percent_total": round(100.0 * peak_ram / ram_total, 4) if ram_total else None,
        "mean_cpu_percent_capacity": round(100.0 * mean_cores / cpu_total, 4) if cpu_total else None,
        "peak_interval_cpu_percent_capacity": round(100.0 * peak_cores / cpu_total, 4) if cpu_total else None,
        "peak_ram_source": result.get("peak_ram_source"),
    })
    worker_json = staging / "result.json"
    if result.get("status") != "ok" or record["returncode"] != 0 or not worker_json.is_file():
        record["status"] = ("resource_cap_exceeded"
                            if str(result.get("status", "")).startswith(("cap_", "scope_"))
                            or result.get("status") == "timeout_exceeded"
                            else "worker_failure")
        record["partial_report_promoted"] = False
        shutil.rmtree(staging, ignore_errors=True)
        return record
    worker = json.loads(worker_json.read_text(encoding="utf-8"))
    record["worker"] = worker
    record["status"] = "ok" if worker.get("verdict") == "pass" else "canonical_mismatch"
    if worker.get("verdict") != "pass":
        record["partial_report_promoted"] = False
        shutil.rmtree(staging, ignore_errors=True)
        return record
    shutil.copyfile(worker_json, out_dir / "result.json")
    if result.get("metrics_path") and Path(result["metrics_path"]).is_file():
        shutil.copyfile(result["metrics_path"], out_dir / "resource-caps.json")
    shutil.rmtree(staging, ignore_errors=True)
    record["partial_report_promoted"] = True
    return record


def _cli_producer_check(run_dir: Path) -> dict:
    """grep des producteurs CLI + run réel léger en /2 par défaut."""
    cli_text = (REPO / "analysis/anamu_analysis/cli.py").read_text(encoding="utf-8")
    traits_text = (REPO / "analysis/anamu_analysis/traits.py").read_text(encoding="utf-8")
    grep = {
        "cli_write_compact_report": "write_compact_report" in cli_text,
        "traits_dumps_compact": ("dumps_compact" in traits_text
                                 and "anamu.compact-report/2" in traits_text),
    }
    out_dir = run_dir / "cli-producer"
    midi_rel = CORPUS_SMALL[0][0]
    cmd = [sys.executable, "-m", "anamu_analysis", "--repo", str(REPO),
           "analyse-piece", str(REPO / midi_rel), "--explicit-light-piece",
           "--evidence", "full", "--out", str(out_dir)]
    env = {**os.environ, "PYTHONPATH": str(REPO / "analysis")}
    started = time.time()
    try:
        proc = subprocess.run(cmd, capture_output=True, text=True, timeout=600,
                              cwd=REPO, env=env)
    except (OSError, subprocess.TimeoutExpired) as exc:
        return {"grep": grep, "status": "error", "detail": str(exc)}
    record = {"grep": grep, "status": "ok" if proc.returncode == 0 else "fail",
              "returncode": proc.returncode,
              "wall_seconds": round(time.time() - started, 3),
              "command": " ".join(cmd)}
    traits_path = out_dir / "traits.json"
    if traits_path.is_file():
        from anamu_analysis.compact_report import read_report_value
        envelope = json.loads(traits_path.read_text(encoding="utf-8"))
        record["schema_version"] = envelope.get("schema_version")
        record["traits_json_bytes"] = traits_path.stat().st_size
        expanded = read_report_value(traits_path)
        record["expanded_schema_version"] = expanded.get("schema_version")
        if envelope.get("schema_version") != "anamu.compact-report/2":
            record["status"] = "fail"
    else:
        record["status"] = "fail"
        record["detail"] = (proc.stdout[-2000:] + proc.stderr[-2000:])
    return record


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--estimate-only", action="store_true",
                        help="Comptages MIDI seulement ; aucun lancement")
    parser.add_argument("--include-big-operas", action="store_true",
                        help="Ajoute les deux plus gros opéras du dépôt")
    parser.add_argument("--include-gm1-medium", action="store_true",
                        help="Ajoute la variante codec-only gm1 de la pièce moyenne")
    parser.add_argument("--only", action="append", default=None, metavar="REL[:PROFILE]",
                        help="Restreint le corpus à ces entrées (répétable)")
    parser.add_argument("--out", type=Path, default=None,
                        help="JSON des métriques (défaut : racine de runs imposée)")
    parser.add_argument("--keep", action="store_true",
                        help="Conserver les sorties sous quota au lieu de purger")
    parser.add_argument("--worker", metavar="MIDI_REL", default=None,
                        help="Mode interne : confrontation d'une pièce (sous enveloppe par l'appelant)")
    parser.add_argument("--worker-profile", default="unknown")
    parser.add_argument("--worker-out", type=Path, default=None)
    parser.add_argument("--no-cli-check", action="store_true",
                        help="Saute le run CLI léger de vérification du producteur")
    args = parser.parse_args(argv)

    if args.worker:
        if not args.worker_out:
            parser.error("--worker exige --worker-out")
        return _worker(args.worker, args.worker_out, args.worker_profile)

    corpus = list(CORPUS_SMALL)
    if args.include_gm1_medium:
        corpus.append(GM1_MEDIUM)
    if args.include_big_operas:
        corpus += list(BIG_OPERAS)
    if args.only:
        wanted = []
        for item in args.only:
            rel, _, prof = item.partition(":")
            wanted.append((rel, prof or "unknown"))
        corpus = [entry for entry in corpus if entry in wanted]
        missing = [w for w in wanted if w not in corpus]
        if missing:
            parser.error(f"--only hors corpus déclaré ou profil absent : {missing}")
    estimates = {f"{rel}#{prof}": _count_midi(REPO / rel) for rel, prof in corpus}
    report: dict = {
        "task": "r43-internement-rhythmic-context-codec",
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "commit": git_head(),
        "corpus": [{"input": rel, "midi_profile": prof} for rel, prof in corpus],
        "estimates_mido": estimates,
        "mode": "estimate_only" if args.estimate_only else "measure_once_serialized_bounded",
    }
    if args.estimate_only:
        print(json.dumps(report, ensure_ascii=False, indent=2))
        return 0

    root = resolve_run_root()
    stamp = time.strftime("%Y%m%dT%H%M%S", time.localtime())
    run_dir = root / "r43-compact-v2" / f"run-{stamp}-{os.getpid()}"
    run_dir.mkdir(parents=True, exist_ok=False)
    runs: list[dict] = []
    failures: list[dict] = []
    sizes: dict = {}
    cli_check = None
    try:
        for rel, prof in corpus:  # sérialisé : un worker à la fois, jamais relancé
            suffix = "" if prof == "unknown" else f"-{prof}"
            rec = run_one(rel, run_dir / (Path(rel).parent.name + suffix), prof)
            runs.append(rec)
            if rec["status"] != "ok":
                failures.append({"input": rel, "midi_profile": prof,
                                 "reason": f"{rec['status']} rc={rec['returncode']} "
                                           f"(envelope_status={rec.get('envelope_status')!r}, "
                                           f"peak_ram_percent_total={rec.get('peak_ram_percent_total')!r}) "
                                           "— échec explicite, aucun rapport partiel promu"})
                break
        if not failures and not args.no_cli_check:
            cli_check = _cli_producer_check(run_dir)
            if cli_check.get("status") != "ok":
                failures.append({"input": "cli-producer",
                                 "reason": f"cli_check={cli_check.get('status')} "
                                           f"schema={cli_check.get('schema_version')!r} "
                                           f"grep={cli_check.get('grep')}"})
    finally:
        sizes = {str(p): p.stat().st_size for p in run_dir.rglob("*") if p.is_file()}
        if not args.keep:
            shutil.rmtree(run_dir, ignore_errors=True)
    report.update({
        "run_dir": str(run_dir),
        "run_dir_kept": bool(args.keep),
        "run_dir_files_bytes": sizes,
        "runs": runs,
        "cli_producer_check": cli_check,
        "peak_ram_percent_total_max": max(
            (r.get("peak_ram_percent_total") or 0) for r in runs) if runs else None,
        "peak_interval_cpu_percent_capacity_max": max(
            (r.get("peak_interval_cpu_percent_capacity") or 0) for r in runs) if runs else None,
        "verdict": "fail" if failures else "pass",
        "failures": failures,
    })
    out_path = args.out or (root / "r43-compact-v2" / f"compact-v2-metrics-{stamp}.json")
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    summary = [{
        "input": r.get("input"), "midi_profile": r.get("midi_profile"),
        "status": r.get("status"), "wall_seconds": r.get("wall_seconds"),
        "peak_ram_percent_total": r.get("peak_ram_percent_total"),
        "worker_v1": (r.get("worker") or {}).get("v1"),
    } for r in runs]
    print(json.dumps({"verdict": report["verdict"], "failures": failures,
                      "metrics_json": str(out_path), "runs": summary,
                      "cli_producer_check": cli_check}, ensure_ascii=False, indent=2))
    return 1 if failures else 0


if __name__ == "__main__":
    raise SystemExit(main())
