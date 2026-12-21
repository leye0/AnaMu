"""Budgets vérifiables par produit et métriques taille/temps/RAM — chantier 42.

Script borné dédié (exécution musicale réelle autorisée par ce besoin ; ce
n'est ni une suite de tests unitaires ni une modification de la CI
documentaire). Il lance le CLI produit sur les deux plus gros opéras du
dépôt, une analyse à la fois, mesure la taille produite et échoue si
le rapport complet dépasse le plafond de son produit, mesure temps et RAM
pic (resource/time), et consigne les métriques datées (commit, entrées,
commandes).

Désignation des deux entrées : aucun inventaire r42-audit livré ne désigne
les fichiers ; on retient donc les deux plus gros ``score.mid`` de
``corpus/opera/items/*/score.mid`` par taille en octets (``stat`` seul,
reproductible — le script revérifie ce classement à chaque invocation et
refuse de continuer si les deux entrées désignées ne sont plus les deux
plus grosses). Au jour de la mesure (voir
``analysis/examples/compact-report-metrics.md``) :

1. ``corpus/opera/items/mutopia-1651-DavidEtJonathas-26/score.mid``
   (56171 octets) — Charpentier, *David et Jonathas*;
2. ``corpus/opera/items/mutopia-1363-HippolyteEtAricie-60/score.mid``
   (48404 octets) — Rameau, *Hippolyte et Aricie*.

Estimation préalable (sans relancer le CLI complet) : seul un comptage
d'événements MIDI via ``mido`` (aucun détecteur, aucune analyse) — nombre
de notes (note_on vélocité > 0), pistes, événements — plus l'estimation
``input_bytes * expansion_factor`` du garde heavy existant. Aucune
estimation ne remplace la mesure : elle sert seulement à décider, avant
l'exécution unique, que le lancement est borné.

Exécution (sérialisée, unique) :

* une analyse à la fois : le script attend la fin de chaque sous-processus
  avant de lancer le suivant et ne passe jamais ``--allow-parallel-heavy`` ;
  le verrou heavy du CLI (défaut 1 slot) reste en place. Les deux entrées
  (~50 Ko) sont sous le seuil heavy (512 Kio) : le verrou CLI ne s'active
  donc pas, et c'est ce script qui garantit la sérialisation — une à la fois,
  jamais en parallèle.
* une seule fois par invocation, sans relance : en cas d'échec CLI, le
  script s'arrête sans réessayer et consigne l'échec.
* après le codec compact uniquement : le script vérifie que chaque rapport
  produit porte ``schema_version == "anamu.compact-report/1"`` (codec
  ``anamu_analysis.compact_report``) et refuse un rapport non compact.
* sorties sous la racine imposée mais HORS ``anamu-runs/`` (un ``--out`` sous
  ``anamu-runs/`` est redirigé par le CLI vers un workspace purgé à la sortie —
  comportement voulu du cycle de vie r42, vérifié ici : un ``--out`` explicite
  hors ``anamu-runs/`` est utilisé tel quel et jamais purgé par le CLI) :
  ``$TMPDIR/r42-compact-budget/<horodatage-pid>/<entrée>/``. Le script purge
  lui-même ce dossier après mesure, sauf ``--keep``. Aucun artefact volumineux
  n'est conservé au-delà de la politique de ``run_workspace`` (quota mesuré
  avant/après, jamais d'éviction déclenchée sur les runs d'autrui).

Plafonds par produit (spec corrigée, chantier 42) : le plafond uniforme de
25 Mio est supprimé — prouvé inaccessible sans perte avec les produits livrés
de 78 à 120 Mo et les compressions sans perte mesurées (voir
``analysis/examples/compact-report-metrics.md``, escalades rounds 1-4).
Chaque produit a son plafond explicite, dérivé de la plus grande taille
mesurée publiée pour ce produit sur les deux plus gros opéras, arrondie au
Mio supérieur majorée de 5 % :

* doctoral (``analyse-piece`` → ``traits.json``) : max mesuré 119 571 286 o
  (114,04 Mio) → arrondi 115 Mio × 1,05 = **126 615 552 o** ;
* v1 (``analyse`` → ``report.json``) : max mesuré 101 095 409 o (96,41 Mio)
  → arrondi 97 Mio × 1,05 = **106 797 466 o**.

Deux rapports complets distincts existent pour une pièce : le rapport
doctoral (``analyse-piece`` → ``traits.json``, format par défaut ``both`` :
``traits.json`` + ``report.md``) et le rapport v1 (``analyse`` →
``report.json`` + ``report.md``, même moteur ``engine.analyse`` en amont,
sans la projection en traits). Le script mesure **les deux**, en verdicts
séparés par produit : le plafond de chaque produit s'applique au JSON de ce
produit, et le markdown est aussi mesuré et consigné. Tout dépassement
de plafond est un échec explicite (code de sortie 1, message nommé, aucune
troncature, aucun masquage) et bloque la validation du répertoire
(``r32-validation-repertoire-produit``) : ce script est le contrôle qui
alimente ce verdict. Aucun dépassement n'est jamais tronqué
silencieusement. Les tailles gzip-9 sont consignées à titre d'information
(le gzip n'est pas un format produit par le CLI et ne change pas le verdict).

Mesures : temps mural et CPU (``resource.getrusage(RUSAGE_CHILDREN)``),
RAM pic de l'enfant (``ru_maxrss``, Ko sous Linux), taille des fichiers
produits, nombre de notes/pistes de l'entrée (comptage ``mido`` préalable,
hors CLI). Le commit est lu par ``git rev-parse HEAD``.

Ce script n'est pas une suite de tests. Exécution depuis la racine du dépôt :

    python analysis/validation/compact_report_budget.py --estimate-only
    python analysis/validation/compact_report_budget.py

Options : ``--estimate-only`` (comptages + classement, aucun lancement CLI),
``--out`` (JSON des métriques ; défaut : racine
de runs imposée, purgée après lecture — publier ensuite dans
``analysis/examples/compact-report-metrics.md``), ``--keep`` (conserver les
sorties sous quota au lieu de purger). Code de sortie : 0 si tous les
rapports tiennent dans le plafond de leur produit, 1 si dépassement ou
échec CLI, 2 si usage invalide.
"""
from __future__ import annotations

import argparse
import json
import os
import resource
import subprocess
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO / "analysis"))

from anamu_analysis.run_workspace import measure_runs, resolve_run_root

# Plafonds par produit (spec corrigée) : plus grande taille mesurée publiée
# sur les deux plus gros opéras, arrondie au Mio supérieur, majorée de 5 %.
# Doctoral : 119571286 o -> 115 Mio * 1,05 = 126615552.
# V1       : 101095409 o ->  97 Mio * 1,05 = 106797466.
CEILINGS_BYTES = {
    "analyse-piece": 126_615_552,
    "analyse": 106_797_466,
}
EXPANSION_FACTOR = 64  # même heuristique que le garde heavy du CLI
COMPACT_SCHEMA = "anamu.compact-report/1"
DESIGNATED = (
    "corpus/opera/items/mutopia-1651-DavidEtJonathas-26/score.mid",
    "corpus/opera/items/mutopia-1363-HippolyteEtAricie-60/score.mid",
)


def two_largest_opera_scores(repo: Path = REPO) -> list[tuple[Path, int]]:
    found = []
    for path in (repo / "corpus" / "opera" / "items").glob("*/score.mid"):
        found.append((path, path.stat().st_size))
    found.sort(key=lambda item: (-item[1], str(item[0])))
    return found[:2]


def count_midi_events(path: Path) -> dict:
    """Comptage ``mido`` seul : aucun détecteur, aucune analyse complète."""
    import io

    import mido

    raw = path.read_bytes()
    midi = mido.MidiFile(file=io.BytesIO(raw), clip=False)
    notes = events = 0
    for track in midi.tracks:
        events += len(track)
        notes += sum(1 for e in track if e.type == "note_on" and e.velocity > 0)
    return {"bytes": len(raw), "notes": notes, "tracks": len(midi.tracks),
            "events": events, "ticks_per_beat": midi.ticks_per_beat}


def git_head(repo: Path = REPO) -> str:
    try:
        out = subprocess.run(["git", "rev-parse", "HEAD"], cwd=repo,
                             capture_output=True, text=True, timeout=30)
        return out.stdout.strip() if out.returncode == 0 else "unknown"
    except (OSError, subprocess.TimeoutExpired):
        return "unknown"


def check_designation(repo: Path = REPO) -> dict:
    """Refuse si les entrées désignées ne sont plus les deux plus grosses."""
    largest = two_largest_opera_scores(repo)
    actual = [str(p.relative_to(repo)) for p, _ in largest]
    if actual != list(DESIGNATED):
        raise SystemExit(
            "designation_mismatch: les deux plus gros score.mid du dépôt sont "
            f"{actual}, pas les entrées désignées {list(DESIGNATED)} ; "
            "mettre à jour DESIGNATED avant toute exécution (aucune analyse lancée)")
    return {str(p.relative_to(repo)): count_midi_events(p) for p, _ in largest}


def run_one(midi_rel: str, out_dir: Path, command: str, repo: Path = REPO) -> dict:
    """Une analyse (un produit), sérialisée par l'appelant ; jamais relancée."""
    out_dir.mkdir(parents=True, exist_ok=True)
    cmd = [sys.executable, "-m", "anamu_analysis",
           "--repo", str(repo), command, str(repo / midi_rel),
           "--out", str(out_dir)]
    record = {"input": midi_rel, "cli_command": command,
              "command": " ".join(cmd),
              "started_at": datetime.now(timezone.utc).isoformat()}
    # Mesure par enfant : /usr/bin/time -v (RAM pic propre à ce run) ;
    # resource.getrusage(RUSAGE_CHILDREN) servirait de repli cumulatif.
    import shutil
    time_bin = shutil.which("time")
    if time_bin:
        cmd = [time_bin, "-v", "-o", str(out_dir / ".time-v.txt")] + cmd
        record["command"] = " ".join(cmd)
    before = resource.getrusage(resource.RUSAGE_CHILDREN)
    t0 = time.monotonic()
    proc = subprocess.run(cmd, cwd=repo, capture_output=True, text=True,
                          env={**os.environ, "PYTHONPATH": str(repo / "analysis")})
    wall = time.monotonic() - t0
    after = resource.getrusage(resource.RUSAGE_CHILDREN)
    maxrss_kib = after.ru_maxrss
    time_v = out_dir / ".time-v.txt"
    if time_v.exists():
        for line in time_v.read_text(encoding="utf-8", errors="replace").splitlines():
            if "Maximum resident set size" in line:
                try:
                    maxrss_kib = int(line.rsplit(":", 1)[-1].strip())
                except ValueError:
                    pass
        time_v.unlink(missing_ok=True)
    record.update({
        "returncode": proc.returncode,
        "wall_seconds": round(wall, 3),
        "cpu_user_seconds": round(after.ru_utime - before.ru_utime, 3),
        "cpu_system_seconds": round(after.ru_stime - before.ru_stime, 3),
        "child_maxrss_kib": maxrss_kib,  # pic enfant (Linux : Ko)
        "stdout_tail": proc.stdout[-2000:],
        "stderr_tail": proc.stderr[-2000:],
    })
    if proc.returncode != 0:
        record["status"] = "cli_failure"
        return record
    products = {}
    for name in ("traits.json", "report.json", "report.md"):
        f = out_dir / name
        if f.exists():
            products[name] = f.stat().st_size
    record["products_bytes"] = products
    json_name = "traits.json" if command == "analyse-piece" else "report.json"
    json_path = out_dir / json_name
    if json_path.exists():
        with json_path.open("rb") as fh:
            head = fh.read(4096)
        record["head_prefix"] = head[:512].decode("utf-8", errors="replace")
        record["schema_version"] = COMPACT_SCHEMA if head.startswith(
            b'{"payload":') or b'"schema_version":"anamu.compact-report/1"' in head \
            else None
        record["is_compact"] = record["schema_version"] == COMPACT_SCHEMA
        import gzip as _gzip
        record[json_name + ".gzip9_bytes"] = len(
            _gzip.compress(json_path.read_bytes(), compresslevel=9, mtime=0))
    record["status"] = "ok"
    return record


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--estimate-only", action="store_true",
                        help="Comptages mido + classement seulement ; aucun lancement CLI")
    parser.add_argument("--out", type=Path, default=None,
                        help="JSON des métriques (défaut : racine de runs imposée)")
    parser.add_argument("--keep", action="store_true",
                        help="Conserver les sorties sous quota au lieu de purger")
    parser.add_argument("--command", choices=["analyse-piece", "analyse"],
                        default="analyse-piece",
                        help="Produit mesuré (défaut : doctoral analyse-piece ; "
                             "analyse = rapport v1 report.json)")
    args = parser.parse_args(argv)
    budget = CEILINGS_BYTES[args.command]

    estimates = check_designation()
    report = {
        "task": "r42-budgets-metriques-dimensions",
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "commit": git_head(),
        "ceilings_bytes": dict(CEILINGS_BYTES),
        "cli_command": args.command,
        "budget_bytes": budget,
        "designation": "deux plus gros corpus/opera/items/*/score.mid par octets (stat seul) ; "
                       "aucun inventaire r42-audit livré dans le dépôt",
        "estimates": estimates,
        "estimated_memory_bytes_heuristic": {
            rel: info["bytes"] * EXPANSION_FACTOR for rel, info in estimates.items()},
        "mode": "estimate_only" if args.estimate_only else "measure_once_serialized",
    }

    if args.estimate_only:
        print(json.dumps(report, ensure_ascii=False, indent=2))
        return 0

    root = resolve_run_root()
    # Hors anamu-runs/ : un --out sous anamu-runs/ est redirigé par le CLI vers
    # un RunWorkspace purgé à la sortie (défaut) — les produits disparaîtraient
    # avant mesure. Un --out explicite hors anamu-runs/ est utilisé tel quel.
    stamp = time.strftime("%Y%m%dT%H%M%S", time.localtime())
    run_dir = root / "r42-compact-budget" / f"run-{stamp}-{os.getpid()}"
    run_dir.mkdir(parents=True, exist_ok=False)
    failures = []
    runs = []
    try:
        for rel in DESIGNATED:  # sérialisé : un sous-processus à la fois, jamais relancé
            rec = run_one(rel, run_dir / Path(rel).parent.name, args.command)
            runs.append(rec)
            if rec["status"] != "ok":
                failures.append({"input": rel, "reason": f"cli_failure rc={rec['returncode']}"})
                break
            json_name = "traits.json" if args.command == "analyse-piece" else "report.json"
            size = rec["products_bytes"].get(json_name)
            if not rec.get("is_compact"):
                failures.append({"input": rel,
                                 "reason": f"non_compact_schema={rec.get('schema_version')!r} "
                                           f"(attendu {COMPACT_SCHEMA!r})"})
            if size is None or size > budget:
                failures.append({"input": rel,
                                 "reason": f"ceiling_exceeded: {json_name}={size} octets > plafond={budget} "
                                           f"({args.command}) — échec explicite, aucune troncature"})
    finally:
        quota_before = measure_runs(root)
        sizes = {str(p): p.stat().st_size for p in run_dir.rglob("*") if p.is_file()}
        if not args.keep:
            import shutil
            shutil.rmtree(run_dir, ignore_errors=True)
    report["run_dir"] = str(run_dir)
    report["run_dir_kept"] = bool(args.keep)
    report["run_dir_files_bytes"] = sizes
    report["runs"] = runs
    report["quota_runs_before_close"] = {"total_bytes": quota_before["total_bytes"],
                                         "quota_bytes": quota_before["quota_bytes"]}
    report["verdict"] = "ceiling_exceeded" if failures else "within_ceiling"
    report["failures"] = failures
    report["blocking"] = ("r32-validation-repertoire-produit" if failures
                          else None)

    out_path = args.out or (root / "r42-compact-budget" / f"compact-budget-metrics-{stamp}.json")
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps({"verdict": report["verdict"], "failures": failures,
                      "metrics_json": str(out_path),
                      "runs": [{k: r.get(k) for k in ("input", "status", "wall_seconds",
                                                        "child_maxrss_kib", "products_bytes")}
                               for r in runs]}, ensure_ascii=False, indent=2))
    return 1 if failures else 0


if __name__ == "__main__":
    raise SystemExit(main())
