"""Équivalence sémantique et compatibilité lecteur après compaction — r42.

Confrontation canonique, bornée et auto-nettoyante (chantier 42) :

* pour chaque pièce réelle du corpus déclaré, l'original en mémoire est le
  dict v1 de ``engine.analyse`` et sa projection doctorale
  (``traits.report_from_v1`` / ``traits.to_json_value``) ;
* ``compact_report.expand_value(compact_value(original))`` doit être
  canoniquement égal à l'original (JSON trié) : tout écart est un échec
  bloquant (``canonical_mismatch``), jamais une approximation ; les
  relectures fichier sont jugées contre la projection JSON de l'original
  (les dicts moteur à clés entières y deviennent des chaînes, comme dans
  tout fichier historique) ;
* les comptages par kind/detector et les empreintes canoniques (SHA-256 du
  rapport complet, empreinte agrégée par observation/trait dans l'ordre) sont
  publiés identiques avant/après expansion ;
* les lecteurs adaptés relisent les deux formes : l'enveloppe compacte via
  ``compact_report.loads_report_value`` / ``traits.loads`` et le fichier
  historique (v1 ``schema_version: 1`` / doctoral
  ``anamu.doctoral-analysis/1`` écrit en JSON plein) via les mêmes lecteurs,
  sans modifier la source ;
* le markdown doctoral rendu depuis les traits expansés
  (``traits.doctoral_markdown``) est octet pour octet identique à celui rendu
  depuis l'original.

Exécution : chaque pièce est traitée une fois, sérialisée, dans un
sous-processus lancé sous l'enveloppe ``resource_caps`` du chantier 42
(RAM/CPU ≤ 50 %, scope systemd ou superviseur étiqueté, verrou heavy côté
CLI non concerné car le worker appelle le moteur en processus). Le worker
n'écrit qu'un petit JSON de métriques, en staging, promu seulement
en succès de l'enveloppe et verdict ``pass`` du worker. Un dépassement de cap
(kodes 124/125/126/127/137) ou un écart canonique arrête le run avec échec
explicite, sans promotion et sans relance parallèle de la même pièce.

Sorties sous la racine de runs imposée (``$TMPDIR/r42-equivalence/…``),
purgées après mesure sauf ``--keep``. ``--estimate-only`` : comptages MIDI
seuls (aucun détecteur). ``--include-big-operas`` : ajoute les deux plus
gros opéras mesurés par ``compact_report_budget.py`` (David/Hippolyte).

Ce script n'est ni une suite de tests ni une modification de la CI.
Exécution depuis la racine du dépôt :

    python analysis/validation/r42_compact_equivalence.py --estimate-only
    python analysis/validation/r42_compact_equivalence.py
    python analysis/validation/r42_compact_equivalence.py --include-big-operas

Code de sortie : 0 si toutes les égalités canoniques et les enveloppes
tiennent, 1 si écart/dépassement/échec, 2 si usage invalide.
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

# Corpus déclaré : petites pièces réelles d'abord (notes comptées par mido,
# aucune analyse), puis une pièce moyenne riche en observations —
# ``motif_reduction`` y émet ses nœuds enrichis réutilisant les ids natifs,
# le cas qui a révélé le conflit d'interning corrigé dans
# ``compact_report._is_note_record`` (notes natives seules).
CORPUS_SMALL = (
    ("corpus/opera/items/mutopia-1363-HippolyteEtAricie-25/score.mid", "unknown"),   # 410 o, 16 notes
    ("corpus/opera/items/mutopia-1363-HippolyteEtAricie-40/score.mid", "unknown"),   # 591 o, 29 notes
    ("corpus/opera/items/mutopia-1652-LWV61Phaeton-49/score.mid", "unknown"),        # 962 o, 55 notes
    ("corpus/opera/items/mutopia-1651-DavidEtJonathas-39/score.mid", "unknown"),     # 33751 o, 2797 notes
)
# Variante codec-only en profil gm1 déclaré : c'est elle qui débloque les
# détecteurs motif (dont motif_reduction, nœuds enrichis réutilisant les ids
# natifs) et les contextes internés ; le profil par défaut ``unknown`` des
# rapports historiques les bloque et laisse les tables contexts vides.
# Aucune affirmation musicale n'est tirée de ce profilage.
# (Une tentative gm1 sur DavidEtJonathas-39, 2797 notes, a dépassé le
# plafond RAM du scope après 346 s : OOM explicite, aucun partiel promu,
# aucune relance — voir compact-report-metrics.md, section équivalence.)
GM1_MEDIUM = ("corpus/opera/items/mutopia-1652-LWV61Phaeton-49/score.mid", "gm1")
# Deux plus gros opéras (désignation reprise de compact_report_budget).
BIG_OPERAS = (
    ("corpus/opera/items/mutopia-1651-DavidEtJonathas-26/score.mid", "unknown"),     # 56171 o
    ("corpus/opera/items/mutopia-1363-HippolyteEtAricie-60/score.mid", "unknown"),   # 48404 o
)


def _sha(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def _canon(value) -> str:
    return json.dumps(value, ensure_ascii=False, sort_keys=True,
                      separators=(",", ":"))


def _json_projection(value):
    """Forme qu'un fichier JSON (historique ou compact) peut porter.

    Le dict moteur en mémoire contient des dicts à clés entières
    (``Counter`` sérialisés, ex. ``chromatic_residual_counts``) que toute
    écriture JSON convertit en clés chaînes : les lecteurs de fichiers
    historiques ont toujours vu cette forme. L'égalité fichier se juge donc
    contre la projection JSON de l'original, l'égalité en mémoire
    (``expand_value(compact_value(x))``) restant jugée sur ``x`` brut.
    """
    return json.loads(json.dumps(value, ensure_ascii=False))


def _count_nonstring_key_dicts(value) -> int:
    count = 0
    stack = [value]
    while stack:
        node = stack.pop()
        if isinstance(node, dict):
            if any(not isinstance(k, str) for k in node):
                count += 1
            stack.extend(node.values())
        elif isinstance(node, (list, tuple)):
            stack.extend(node)
    return count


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
# Worker (sous enveloppe) : une pièce, dicts en mémoire, petit JSON de sortie
# ---------------------------------------------------------------------------

def _worker(midi_rel: str, out_json: Path, profile: str = "unknown") -> int:
    from anamu_analysis import traits
    from anamu_analysis.compact_report import (canonical_equal, compact_value,
                                               dumps_compact, expand_value,
                                               loads_report_value)
    from anamu_analysis.engine import analyse

    failures: list[str] = []
    result: dict = {"input": midi_rel, "midi_profile": profile,
                    "started_at": datetime.now(timezone.utc).isoformat()}

    v1 = analyse(REPO / midi_rel, profile=profile, repo=REPO)
    observations = v1.get("observations") or []
    result["v1"] = {
        "schema_version": v1.get("schema_version"),
        "observations": len(observations),
        "observations_by_kind": dict(sorted(Counter(
            str(o.get("kind")) for o in observations if isinstance(o, dict)).items())),
        "observations_by_detector": dict(sorted(Counter(
            str(o.get("detector")) for o in observations if isinstance(o, dict)).items())),
        "fingerprint": _sha(_canon(v1)),
        "observations_fingerprint_aggregate": _aggregate_fingerprints(observations),
        "notes_features": len((v1.get("features") or {}).get("notes") or []),
        "dicts_with_nonstring_keys_in_memory": _count_nonstring_key_dicts(v1),
    }

    # v1 : expansion(compact) == original, en mémoire et par le fichier.
    compact_v1 = compact_value(v1)
    result["v1"]["tables"] = {k: len(v) for k, v in compact_v1["tables"].items()}
    expanded_v1 = expand_value(compact_v1)
    if not canonical_equal(expanded_v1, v1):
        failures.append("canonical_mismatch: v1 expansion(compact) != original")
    text_v1 = dumps_compact(v1)
    result["v1"]["compact_bytes"] = len(text_v1.encode("utf-8"))
    result["v1"]["plain_canonical_bytes"] = len(_canon(v1).encode("utf-8"))
    if not canonical_equal(loads_report_value(text_v1), _json_projection(v1)):
        failures.append("canonical_mismatch: v1 fichier compact relu != projection JSON de l'original")
    # Fichier historique v1 (JSON plein, schema_version 1) lu par le même lecteur.
    plain_v1_path = out_json.parent / "historical-v1.json"
    plain_v1_path.write_text(json.dumps(v1, ensure_ascii=False), encoding="utf-8")
    from anamu_analysis.compact_report import read_report_value
    if not canonical_equal(read_report_value(plain_v1_path), _json_projection(v1)):
        failures.append("reader_mismatch: v1 historique relu != original")
    plain_v1_path.unlink(missing_ok=True)
    del compact_v1, expanded_v1, text_v1
    gc.collect()

    # Doctoral : originals, expansion, lecteurs, markdown.
    doctoral = traits.report_from_v1(v1)
    doctoral_dict = traits.to_json_value(doctoral)
    trait_list = doctoral_dict.get("traits") or []
    result["doctoral"] = {
        "schema_version": doctoral_dict.get("schema_version"),
        "traits": len(trait_list),
        "traits_by_kind": dict(sorted(Counter(
            str(t.get("kind")) for t in trait_list).items())),
        "fingerprint": _sha(_canon(doctoral_dict)),
        "traits_fingerprint_aggregate": _aggregate_fingerprints(trait_list),
        "alternatives_total": sum(len(t.get("alternatives") or []) for t in trait_list),
        "limits_total": sum(len(t.get("limits") or []) for t in trait_list),
    }
    compact_doc = compact_value(doctoral_dict)
    result["doctoral"]["tables"] = {k: len(v) for k, v in compact_doc["tables"].items()}
    expanded_doc = expand_value(compact_doc)
    if not canonical_equal(expanded_doc, doctoral_dict):
        failures.append("canonical_mismatch: doctoral expansion(compact) != original")
    del compact_doc
    gc.collect()

    md_original = traits.doctoral_markdown(doctoral)
    md_expanded = traits.doctoral_markdown(traits.from_json_value(expanded_doc))
    result["doctoral"]["markdown_bytes"] = len(md_original.encode("utf-8"))
    result["doctoral"]["markdown_sha256"] = _sha(md_original)
    result["doctoral"]["markdown_expanded_sha256"] = _sha(md_expanded)
    if md_expanded != md_original:
        failures.append("markdown_mismatch: rendu depuis traits expansés != original")
    del md_original, md_expanded
    gc.collect()

    # Lecteur doctoral : compact (défaut) et historique /1 en JSON plein.
    compact_text = traits.dumps(doctoral)
    result["doctoral"]["compact_bytes"] = len(compact_text.encode("utf-8"))
    reread = traits.loads(compact_text)
    if not canonical_equal(traits.to_json_value(reread), _json_projection(doctoral_dict)):
        failures.append("reader_mismatch: traits.loads(compact) != projection JSON de l'original")
    del reread, compact_text
    gc.collect()
    plain_doc_path = out_json.parent / "historical-doctoral.json"
    plain_doc_path.write_text(json.dumps(doctoral_dict, ensure_ascii=False),
                              encoding="utf-8")
    reread_hist = traits.read_report(plain_doc_path)
    if not canonical_equal(traits.to_json_value(reread_hist), _json_projection(doctoral_dict)):
        failures.append("reader_mismatch: doctoral /1 historique relu != original")
    plain_doc_path.unlink(missing_ok=True)
    del reread_hist
    gc.collect()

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
    status = result.get("status")
    if status == "ok":
        return int(result.get("exit_code") or 0)
    return {"cap_ram_exceeded": EXIT_CAP_RAM, "cap_cpu_exceeded": EXIT_CAP_CPU,
            "scope_oom": 137, "timeout_exceeded": EXIT_TIMEOUT,
            "supervisor_error": EXIT_CAP_RAM}.get(status, 1)


def run_one(midi_rel: str, out_dir: Path, profile: str = "unknown") -> dict:
    out_dir.mkdir(parents=True, exist_ok=True)
    staging = out_dir.parent / (out_dir.name + f".staging-{os.getpid()}")
    metrics_dir = out_dir.parent / (out_dir.name + f".resource-caps-{os.getpid()}")
    shutil.rmtree(staging, ignore_errors=True)
    shutil.rmtree(metrics_dir, ignore_errors=True)
    staging.mkdir(parents=True, exist_ok=True)
    metrics_dir.mkdir(parents=True, exist_ok=True)
    cmd = [sys.executable, str(Path(__file__).resolve()), "--worker", midi_rel,
           "--worker-profile", profile,
           "--worker-out", str(staging / "result.json")]
    record: dict = {"input": midi_rel, "midi_profile": profile,
                    "command": "[resource_caps.run_bounded] " + " ".join(cmd),
                    "envelope": "anamu_analysis.resource_caps.run_bounded (RAM/CPU <= 50%)",
                    "started_at": datetime.now(timezone.utc).isoformat()}
    env = {**os.environ, "PYTHONPATH": str(REPO / "analysis")}
    result = refused = None
    try:
        result = run_bounded(cmd, heavy=True, label="r42-equivalence",
                             run_dir=metrics_dir, env=env, cwd=REPO)
    except ResourceCapRefused as exc:
        refused = str(exc)
    if refused is not None:
        record.update({"status": "resource_cap_refused", "returncode": EXIT_REFUSED,
                       "refusal_detail": refused, "partial_report_promoted": False})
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
        "task": "r42-equivalence-semantique-compatibilite",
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
    run_dir = root / "r42-equivalence" / f"run-{stamp}-{os.getpid()}"
    run_dir.mkdir(parents=True, exist_ok=False)
    runs: list[dict] = []
    failures: list[dict] = []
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
    finally:
        sizes = {str(p): p.stat().st_size for p in run_dir.rglob("*") if p.is_file()}
        if not args.keep:
            shutil.rmtree(run_dir, ignore_errors=True)
    peak_ram_pct = max((r.get("peak_ram_percent_total") or 0) for r in runs) if runs else None
    peak_cpu_pct = max((r.get("peak_interval_cpu_percent_capacity") or 0) for r in runs) if runs else None
    report.update({
        "run_dir": str(run_dir),
        "run_dir_kept": bool(args.keep),
        "run_dir_files_bytes": sizes,
        "runs": runs,
        "peak_ram_percent_total_max": peak_ram_pct,
        "peak_interval_cpu_percent_capacity_max": peak_cpu_pct,
        "verdict": "fail" if failures else "pass",
        "failures": failures,
        "blocking": ("r32-validation-repertoire-produit et génération chantier 41 "
                     "tant que l'équivalence n'est pas enregistrée" if failures else None),
    })
    out_path = args.out or (root / "r42-equivalence" / f"equivalence-metrics-{stamp}.json")
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps({"verdict": report["verdict"], "failures": failures,
                      "metrics_json": str(out_path),
                      "peak_ram_percent_total_max": peak_ram_pct,
                      "peak_interval_cpu_percent_capacity_max": peak_cpu_pct,
                      "runs": [{k: r.get(k) for k in ("input", "status", "wall_seconds",
                                                        "peak_ram_percent_total",
                                                        "mean_cpu_percent_capacity",
                                                        "peak_interval_cpu_percent_capacity",
                                                        "envelope_mechanism")}
                               for r in runs]}, ensure_ascii=False, indent=2))
    return 1 if failures else 0


if __name__ == "__main__":
    raise SystemExit(main())
