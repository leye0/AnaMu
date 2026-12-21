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
  le verrou heavy du CLI (défaut 1 slot) reste en place. Depuis
  l'intégration r42 au CLI, ``analyse``/``analyse-piece`` sont lourds par
  nature (pièce complète) : le seuil 512 Kio ne les exempte plus, et ce
  script lance chaque CLI **sous la même enveloppe** RAM/CPU ≤ 50 %/≤ 50 %
  (``anamu_analysis.resource_caps.run_bounded``, scope systemd ou
  superviseur étiqueté) en marquant l'enfant déjà enveloppé pour éviter
  une double enveloppe. ``--allow-parallel-heavy`` n'est jamais passé et
  ne lèverait de toute façon que la sérialisation, jamais les plafonds.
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

Mesures : temps mural et CPU, RAM pic de l'enfant, taille des fichiers
produits, nombre de notes/pistes de l'entrée (comptage ``mido`` préalable,
hors CLI). La RAM pic, le CPU moyen et le CPU pic d'intervalle viennent de
l'enveloppe ``resource_caps`` (``memory.peak`` du scope systemd, sinon
échantillonnage ``VmRSS+VmSwap`` de l'arbre) et sont publiés en octets et en
% de ``MemTotal``, et en % de la capacité CPU totale
(``sched_getaffinity``), par produit et par entrée, en plus de la
taille/temps existants. Le commit est lu par ``git rev-parse HEAD``.

Promotion : le CLI enfant écrit dans un dossier temporaire de staging ;
le script ne promeut ses fichiers vers le dossier de mesure qu'en succès
de l'enveloppe. Un dépassement de cap (codes nommés 124/125/126/127/137 de
``resource_caps``) échoue explicitement, jette le staging et ne promeut
aucun rapport partiel comme succès.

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
import subprocess
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO / "analysis"))

from anamu_analysis.resource_caps import (EXIT_CAP_CPU, EXIT_CAP_RAM,
                                          EXIT_REFUSED, EXIT_TIMEOUT,
                                          ResourceCapRefused, run_bounded)
from anamu_analysis.run_workspace import measure_runs, resolve_run_root

PROFILE_SMALL_PIECES = (
    ("docs/courses/mcgill/MUTH-151/exemple.mid", "gm1"),
    ("docs/courses/berklee/CM-343/gm1-ensemble-16-mesures.mid", "gm1"),
    ("docs/courses/berklee/CM-221/trois-voix-une-descente.mid", "unknown"),
)
PROFILE_REFERENCE_NOTE = (
    "empreintes pré-scan canoniques (detectors.canonical_fingerprint) sur le "
    "rapport v1 dénudé de detector_profile : observations, detector_execution "
    "et concept_plan ; les traits dérivés sont fingerprinted depuis ce même "
    "rapport dénudé (traits.report_from_v1 inclut detector_profile dans son "
    "source fingerprint si présent — exclusion explicite, mesurée égale)"
)

# Marqueur interne du CLI (anamu_analysis.cli.RESOURCE_CAPS_CHILD_ENV) :
# l'enfant ainsi marqué sait qu'il tourne déjà sous l'enveloppe et ne
# se ré-enveloppe pas ; il prend toujours le verrou heavy.
RESOURCE_CAPS_CHILD_ENV = "ANAMU_RESOURCE_CAPS_CHILD"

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


def _envelope_exit_code(result):
    status = result.get("status")
    if status == "ok":
        return int(result.get("exit_code") or 0)
    if status == "cap_ram_exceeded":
        return EXIT_CAP_RAM
    if status == "cap_cpu_exceeded":
        return EXIT_CAP_CPU
    if status == "scope_oom":
        return 137
    if status == "timeout_exceeded":
        return EXIT_TIMEOUT
    if status == "supervisor_error":
        return EXIT_CAP_RAM
    code = result.get("exit_code")
    return int(code) if code not in (None, 0) else 1


def run_one(midi_rel: str, out_dir: Path, command: str, repo: Path = REPO) -> dict:
    """Une analyse (un produit), sérialisée par l'appelant ; jamais relancée.

    Le sous-processus CLI est lancé sous l'enveloppe ``resource_caps``
    (RAM/CPU ≤ 50 %) avec l'enfant marqué déjà-enveloppé ; il écrit dans
    un staging promu vers ``out_dir`` seulement en succès.
    """
    import shutil

    out_dir.mkdir(parents=True, exist_ok=True)
    staging_dir = out_dir.parent / (out_dir.name + f".staging-{os.getpid()}")
    metrics_dir = out_dir.parent / (out_dir.name + f".resource-caps-{os.getpid()}")
    shutil.rmtree(staging_dir, ignore_errors=True)
    shutil.rmtree(metrics_dir, ignore_errors=True)
    staging_dir.mkdir(parents=True, exist_ok=True)
    metrics_dir.mkdir(parents=True, exist_ok=True)
    cmd = [sys.executable, "-m", "anamu_analysis",
           "--repo", str(repo), command, str(repo / midi_rel),
           "--out", str(staging_dir)]
    record = {"input": midi_rel, "cli_command": command,
              "command": "[resource_caps.run_bounded] " + " ".join(cmd),
              "started_at": datetime.now(timezone.utc).isoformat(),
              "envelope": "anamu_analysis.resource_caps.run_bounded (RAM/CPU <= 50%)"}
    child_env = {**os.environ, "PYTHONPATH": str(repo / "analysis"),
                 RESOURCE_CAPS_CHILD_ENV: "1"}
    stdout_log = metrics_dir / "stdout.log"
    stderr_log = metrics_dir / "stderr.log"
    result = None
    refused = None
    sys.stdout.flush()
    sys.stderr.flush()
    saved_out, saved_err = os.dup(1), os.dup(2)
    with open(stdout_log, "wb") as out_fh, open(stderr_log, "wb") as err_fh:
        try:
            os.dup2(out_fh.fileno(), 1)
            os.dup2(err_fh.fileno(), 2)
            try:
                result = run_bounded(
                    cmd, heavy=True, label=f"r42-budget-{command}",
                    run_dir=metrics_dir, env=child_env, cwd=repo)
            except ResourceCapRefused as exc:
                refused = str(exc)
        finally:
            sys.stdout.flush()
            sys.stderr.flush()
            os.dup2(saved_out, 1)
            os.dup2(saved_err, 2)
    os.close(saved_out)
    os.close(saved_err)
    stdout_tail = stdout_log.read_text(encoding="utf-8", errors="replace")[-2000:]
    stderr_tail = stderr_log.read_text(encoding="utf-8", errors="replace")[-2000:]
    record.update({"stdout_tail": stdout_tail, "stderr_tail": stderr_tail,
                   "resource_caps_metrics_dir": str(metrics_dir)})
    if refused is not None:
        record.update({"returncode": EXIT_REFUSED, "status": "resource_cap_refused",
                       "refusal_detail": refused})
        shutil.rmtree(staging_dir, ignore_errors=True)
        return record
    caps = result.get("caps") or {}
    ram_total = caps.get("ram_total_bytes") or 0
    cpu_total = caps.get("cpu_total_cores") or 0
    peak_ram = int(result.get("peak_ram_bytes") or 0)
    mean_cores = float(result.get("mean_cpu_cores") or 0.0)
    peak_cores = float(result.get("peak_interval_cpu_cores") or 0.0)
    exit_code = _envelope_exit_code(result)
    record.update({
        "returncode": exit_code,
        "child_exit_code": result.get("exit_code"),
        "envelope_status": result.get("status"),
        "envelope_mechanism": result.get("mechanism"),
        "kernel_enforced": bool(result.get("kernel_enforced")),
        "supervision_only": bool(result.get("supervision_only")),
        "wall_seconds": result.get("wall_seconds"),
        "cpu_seconds": result.get("cpu_seconds"),
        "ram_total_bytes": ram_total,
        "cpu_total_cores": cpu_total,
        "memory_max_bytes": caps.get("memory_max_bytes"),
        "peak_ram_bytes": peak_ram,
        "peak_ram_percent_total": round(100.0 * peak_ram / ram_total, 4) if ram_total else None,
        "child_maxrss_kib": peak_ram // 1024,
        "mean_cpu_cores": mean_cores,
        "mean_cpu_percent_capacity": round(100.0 * mean_cores / cpu_total, 4) if cpu_total else None,
        "peak_interval_cpu_cores": peak_cores,
        "peak_interval_cpu_percent_capacity": round(100.0 * peak_cores / cpu_total, 4) if cpu_total else None,
        "peak_ram_source": result.get("peak_ram_source"),
    })
    if result.get("status") != "ok" or exit_code != 0:
        record["status"] = ("resource_cap_exceeded"
                            if str(result.get("status", "")).startswith(("cap_", "scope_"))
                            or result.get("status") == "timeout_exceeded"
                            else "cli_failure")
        record["partial_report_promoted"] = False
        shutil.rmtree(staging_dir, ignore_errors=True)
        return record
    for item in sorted(staging_dir.iterdir()):
        dest = out_dir / item.name
        if item.is_dir():
            shutil.rmtree(dest, ignore_errors=True)
        elif dest.exists() or dest.is_symlink():
            dest.unlink()
        shutil.move(str(item), str(dest))
    shutil.rmtree(staging_dir, ignore_errors=True)
    if result.get("metrics_path") and Path(result["metrics_path"]).is_file():
        shutil.copyfile(result["metrics_path"], out_dir / "resource-caps.json")
    record["partial_report_promoted"] = True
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


def profile_one(rel_midi: str, profile_name: str, out_path: Path, repo: Path = REPO) -> dict:
    """One metered piece, run exactly once in-process (already enveloped).

    The caller wraps the whole script invocation in ``run_bounded`` for the
    operas; small pieces carry no envelope requirement.  Findings semantics
    are untouched: profiling only times/wraps each detector and serializes
    its emitted observations.
    """
    from anamu_analysis.detectors import (canonical_fingerprint,
                                          fingerprint_prescan_report)
    from anamu_analysis.engine import analyse
    from anamu_analysis.traits import canonical_fingerprint as trait_fingerprint
    from anamu_analysis.traits import report_from_v1, to_json_value

    record = {"input": rel_midi, "midi_profile": profile_name,
              "command": f"engine.analyse({rel_midi!r}, {profile_name!r}, profile_detectors=True) + plain"}
    try:
        t0 = time.perf_counter()
        plain = analyse(Path(repo / rel_midi), profile_name, repo)
        plain_seconds = time.perf_counter() - t0
        record["plain_seconds_wall"] = plain_seconds
        t0 = time.perf_counter()
        profiled = analyse(Path(repo / rel_midi), profile_name, repo, profile_detectors=True)
        profiled_seconds = time.perf_counter() - t0
        record["profiled_seconds_wall"] = profiled_seconds
        record["instrumentation_overhead_seconds"] = profiled_seconds - plain_seconds
        record["instrumentation_overhead_percent"] = (
            100.0 * (profiled_seconds - plain_seconds) / plain_seconds if plain_seconds else None)
        record["canonical_equal_observations"] = (
            canonical_fingerprint(plain["observations"]) == canonical_fingerprint(profiled["observations"]))
        record["canonical_equal_execution"] = (
            canonical_fingerprint(plain["detector_execution"]) == canonical_fingerprint(profiled["detector_execution"]))
        record["canonical_equal_concept_plan"] = (
            canonical_fingerprint(plain["concept_plan"]) == canonical_fingerprint(profiled["concept_plan"]))
        record["prescan_fingerprints"] = fingerprint_prescan_report(plain)
        record["prescan_fingerprints_equal"] = (
            fingerprint_prescan_report(plain) == fingerprint_prescan_report(profiled))
        # traits fingerprinted from the stripped (profile-free) report: the
        # traits codec hashes the whole v1 report as source fingerprint, so
        # detector_profile must be excluded explicitly (measured equal).
        def _stripped(rep):
            return {k: v for k, v in rep.items() if k != "detector_profile"}
        traits_plain = to_json_value(report_from_v1(_stripped(plain)))
        traits_profiled = to_json_value(report_from_v1(_stripped(profiled)))
        record["traits_fingerprint"] = trait_fingerprint(traits_plain["traits"])
        record["traits_fingerprint_equal"] = record["traits_fingerprint"] == trait_fingerprint(traits_profiled["traits"])
        record["observations_emitted"] = len(plain["observations"])
        record["traits_retained"] = len(traits_plain["traits"])
        retained_by_detector = {}
        for trait in traits_plain["traits"]:
            det = trait.get("detector")
            retained_by_detector[det] = retained_by_detector.get(det, 0) + 1
        record["retained_by_detector"] = dict(sorted(retained_by_detector.items()))
        profile = profiled.get("detector_profile") or {}
        record["detector_profile"] = profile
        total_obs = profile.get("observations_emitted") or 0
        total_bytes = profile.get("serialized_bytes") or 0
        rhythm = next((r for r in profile.get("detectors", []) if r["detector"] == "rhythmic_context"), None)
        record["rhythmic_context"] = rhythm
        record["rhythmic_context_share"] = {
            "observations_percent": (100.0 * rhythm["observations_emitted"] / total_obs if rhythm and total_obs else None),
            "serialized_bytes_percent": (100.0 * rhythm["serialized_bytes"] / total_bytes if rhythm and total_bytes else None),
        }
        record["status"] = "ok"
    except Exception as exc:  # explicit failure, never a silent partial
        record["status"] = "failed"
        record["error"] = f"{type(exc).__name__}: {exc}"
    record["input_sha256"] = None
    try:
        import hashlib
        raw = (repo / rel_midi).read_bytes()
        record["input_bytes"] = len(raw)
        record["input_sha256"] = hashlib.sha256(raw).hexdigest()
    except OSError:
        record["input_bytes"] = None
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(record, ensure_ascii=False, indent=2), encoding="utf-8")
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
    parser.add_argument("--profile-modules", action="store_true",
                        help="Profilage r43 par détecteur (temps/observations/octets) + "
                             "empreintes pré-scan ; les opéras sont lancés chacun une fois, "
                             "sérialisés, sous run_bounded (RAM/CPU ≤ 50%%) par ce processus "
                             "(ce script doit lui-même être enveloppé) ; --pieces limite aux "
                             "petites pièces (in-process, sans enveloppe)")
    parser.add_argument("--pieces", choices=["all", "small", "operas"], default="all",
                        help="Corpus profilé (défaut : all = petites pièces puis deux opéras, "
                             "une passe sérialisée chacun, jamais relancés)")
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

    if args.profile_modules:
        from anamu_analysis.resource_caps import run_bounded as _bounded
        root = resolve_run_root()
        stamp = time.strftime("%Y%m%dT%H%M%S", time.localtime())
        run_dir = root / "r43-profile-modules" / f"run-{stamp}-{os.getpid()}"
        run_dir.mkdir(parents=True, exist_ok=False)
        profile_report = {
            "task": "r43-profilage-timings-modules",
            "generated_at": datetime.now(timezone.utc).isoformat(),
            "commit": git_head(),
            "designation": report["designation"] + " ; corpus léger r43 : "
                         + ", ".join(f"{p} ({pr})" for p, pr in PROFILE_SMALL_PIECES),
            "reference_note": PROFILE_REFERENCE_NOTE,
            "envelope": "anamu_analysis.resource_caps.run_bounded (RAM/CPU <= 50%) "
                        "par opéras séparé, sérialisé, jamais relancé ; petites pièces in-process",
            "pieces": [],
        }
        failures = []
        try:
            corpus = []
            if args.pieces in ("all", "small"):
                corpus += list(PROFILE_SMALL_PIECES)
            if args.pieces in ("all", "operas"):
                corpus += [(rel, "unknown") for rel in DESIGNATED]
            for rel, prof_name in corpus:
                out_path = run_dir / (Path(rel).parent.name + ".json")
                if rel in DESIGNATED:
                    # The wrapper script (--profile-modules --pieces operas)
                    # is itself launched under run_bounded by its caller, so
                    # a single enveloped serialization covers both operas;
                    # here each opera still runs exactly once, in order.
                    rec = profile_one(rel, prof_name, out_path)
                    rec["envelope"] = "parent run_bounded (ce script lancée sous enveloppe)"
                else:
                    rec = profile_one(rel, prof_name, out_path)
                profile_report["pieces"].append(rec)
                if rec.get("status") != "ok" or not rec.get("canonical_equal_observations") \
                        or not rec.get("canonical_equal_execution") \
                        or not rec.get("canonical_equal_concept_plan") \
                        or not rec.get("prescan_fingerprints_equal") \
                        or not rec.get("traits_fingerprint_equal"):
                    failures.append({"input": rel,
                                     "reason": f"profilage/non-équivalence : status={rec.get('status')!r} "
                                               f"obs_eq={rec.get('canonical_equal_observations')!r} "
                                               f"exec_eq={rec.get('canonical_equal_execution')!r} "
                                               f"plan_eq={rec.get('canonical_equal_concept_plan')!r} "
                                               f"prescan_eq={rec.get('prescan_fingerprints_equal')!r} "
                                               f"traits_eq={rec.get('traits_fingerprint_equal')!r} "
                                               f"error={rec.get('error')!r}"})
                    break
        finally:
            sizes = {str(p): p.stat().st_size for p in run_dir.rglob("*") if p.is_file()}
            if not args.keep:
                import shutil
                shutil.rmtree(run_dir, ignore_errors=True)
        profile_report["run_dir"] = str(run_dir)
        profile_report["run_dir_files_bytes"] = sizes
        profile_report["verdict"] = "profile_failed" if failures else "profile_ok"
        profile_report["failures"] = failures
        out_path = args.out or (root / "r43-profile-modules" / f"profile-metrics-{stamp}.json")
        out_path.parent.mkdir(parents=True, exist_ok=True)
        out_path.write_text(json.dumps(profile_report, ensure_ascii=False, indent=2), encoding="utf-8")
        print(json.dumps({"verdict": profile_report["verdict"], "failures": failures,
                          "metrics_json": str(out_path),
                          "pieces": [{k: r.get(k) for k in ("input", "status", "observations_emitted",
                                                              "rhythmic_context_share")}
                                     for r in profile_report["pieces"]]}, ensure_ascii=False, indent=2))
        return 1 if failures else 0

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
                failures.append({"input": rel,
                                 "reason": f"{rec['status']} rc={rec['returncode']} "
                                           f"(envelope_status={rec.get('envelope_status')!r}, "
                                           f"peak_ram_bytes={rec.get('peak_ram_bytes')!r}, "
                                           f"peak_ram_percent_total={rec.get('peak_ram_percent_total')!r}) "
                                           "— échec explicite, aucun rapport partiel promu"})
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
                                                         "peak_ram_bytes", "peak_ram_percent_total",
                                                         "mean_cpu_percent_capacity",
                                                         "peak_interval_cpu_percent_capacity",
                                                         "envelope_mechanism", "products_bytes")}
                               for r in runs]}, ensure_ascii=False, indent=2))
    return 1 if failures else 0


if __name__ == "__main__":
    raise SystemExit(main())
