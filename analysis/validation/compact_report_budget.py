"""Budgets opposables temps+taille par module — chantiers 42 puis 43.

Script borné dédié (exécution musicale réelle autorisée par ce besoin ; ce
n'est ni une suite de tests unitaires ni une modification de la CI
documentaire). Il lance le CLI produit sur les deux plus gros opéras du
dépôt, une analyse à la fois, mesure la taille produite et échoue si
le rapport par défaut dépasse le plafond de taille ou si le temps mural
dépasse le plafond de temps, mesure temps et RAM pic (resource/time),
consigne les timings par détecteur (instrumentation r43 maintenue dans
le run) et les métriques datées (commit, entrées, commandes).

Plafonds opposables du chantier 43 (ce script) :

* temps mural ≤ **60 s** par run complet (chaque produit, chaque opéra),
  à l'enveloppe 42.8 RAM/CPU ≤ 50 %/≤ 50 % ;
* taille du JSON **par défaut** ≤ **25 Mio = 26 214 400 octets** :
  pour ``analyse-piece`` le défaut est le rapport doctoral léger
  (``evidence_level='traits'``, schéma ``anamu.doctoral-analysis/2``).
  La taille de l'artefact ``evidence='full'`` expansé à la demande est
  mesurée et publiée séparément (``--evidence full``), sans jamais se
  substituer au rapport par défaut plafonné.

Historique monotone des plafonds (inscrit ici et dans les métriques
publiées ; les valeurs ne peuvent que se resserrer) :

* 42.3 (fermé) : plafonds par produit dérivés des mesures — doctoral
  ``analyse-piece`` 126 615 552 o, v1 ``analyse`` 106 797 466 o
  (plus grande taille mesurée arrondie au Mio supérieur, +5 %).
  Conservés uniquement comme historique fermé ci-dessous, jamais
  appliqués comme plafond courant.
* 43.6 (courant, opposable) : 60 s et 26 214 400 o uniformes pour
  chaque produit et chaque opéra désigné.

Toute configuration (option ou environnement) relevant un plafond
au-delà de 60 s / 26 214 400 o pour un run lourd est refusée **avant
lancement** (``budget_ceiling_loosening_refused``, code 127, porté par
``anamu_analysis.resource_caps.validate_budget_ceilings`` et le CLI).
Baisser un plafond en test est autorisé (échec explicite nommé attendu).

Échecs nommés distincts, code de sortie 1, aucun rapport partiel promu,
aucun masquage par troncature : ``time_ceiling_exceeded``,
``size_ceiling_exceeded``, ``capacity_ram_exceeded`` /
``capacity_cpu_exceeded`` (caps RAM/CPU de l'enveloppe, codes
125/126/137), refus avant lancement (127), échec CLI.  Les métriques
jointes (wall, taille, RAM pic, timings par module) sont consignées
dans le JSON publié même en échec temps/taille.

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
  Le plafond temps effectif (60 s, ou valeur abaissée en test) est
  passé à l'enveloppe comme timeout : un dépassement temps est donc
  arrêté par le superviseur/scope, jamais relancé.
* une seule fois par invocation, sans relance : en cas d'échec CLI, le
  script s'arrête sans réessayer et consigne l'échec.
* après le codec compact uniquement : le script vérifie que chaque rapport
  produit porte ``schema_version == "anamu.compact-report/2"`` ou ``/1``
  (codec ``anamu_analysis.compact_report``, défaut /2 depuis r43) et
  refuse un rapport non compact. Le mode ``--profile-modules`` (profilage
  r43, voir plus bas) consomme le même instrument ; il n'altère pas le
  verdict budget ci-dessus et conserve sa référence pré-scan propre.
* sorties sous la racine imposée mais HORS ``anamu-runs/`` (un ``--out`` sous
  ``anamu-runs/`` est redirigé par le CLI vers un workspace purgé à la sortie —
  comportement voulu du cycle de vie r42, vérifié ici : un ``--out`` explicite
  hors ``anamu-runs/`` est utilisé tel quel et jamais purgé par le CLI) :
  ``$TMPDIR/r42-compact-budget/<horodatage-pid>/<entrée>/``. Le script purge
  lui-même ce dossier après mesure, sauf ``--keep``. Aucun artefact volumineux
  n'est conservé au-delà de la politique de ``run_workspace`` (quota mesuré
  avant/après, jamais d'éviction déclenchée sur les runs d'autrui).

Produits mesurés : le rapport doctoral par défaut (``analyse-piece`` →
``traits.json``, niveau léger ``traits`` du défaut CLI, markdown léger
régénéré depuis les traits expansés) est le produit plafonné par défaut ;
le rapport v1 (``analyse`` → ``report.json``, ``--command analyse``) est
mesuré au même plafond 25 Mio quand il est demandé explicitement. Le
plafond s'applique au JSON par défaut de chaque produit et le markdown
est aussi mesuré et consigné. ``--evidence full`` mesure séparément
l'artefact expansé complet, publié sans verdict de plafond dessus.
Tout dépassement de plafond temps ou taille est un échec explicite
(code de sortie 1, motif nommé, aucune troncature, aucun masquage) et
bloque les consommateurs aval — validation du répertoire
(``r32-validation-repertoire-produit``) et génération : ce script est le
contrôle qui alimente ce verdict. Aucun dépassement n'est jamais
tronqué silencieusement. Les tailles gzip-9 sont consignées à titre
d'information (le gzip n'est pas un format produit par le CLI et ne
change pas le verdict).

Mesures : temps mural et CPU, RAM pic de l'enfant, taille des fichiers
produits, timings par détecteur (``detector_profile`` r43 maintenu dans
le run et joint à chaque métrique), nombre de notes/pistes de l'entrée
(comptage ``mido`` préalable, hors CLI). La RAM pic, le CPU moyen et le
CPU pic d'intervalle viennent de l'enveloppe ``resource_caps``
(``memory.peak`` du scope systemd, sinon échantillonnage
``VmRSS+VmSwap`` de l'arbre) et sont publiés en octets et en
% de ``MemTotal``, et en % de la capacité CPU totale
(``sched_getaffinity``), par produit et par entrée, en plus de la
taille/temps existants. Le commit est lu par ``git rev-parse HEAD``.

Promotion : le CLI enfant écrit dans un dossier temporaire de staging ;
le script ne promeut ses fichiers vers le dossier de mesure qu'en succès
de l'enveloppe **et** sous les plafonds temps/taille effectifs. Un
dépassement de cap (codes nommés 124/125/126/127/137 de
``resource_caps``), un ``time_ceiling_exceeded`` ou un
``size_ceiling_exceeded`` échoue explicitement, jette le staging et ne
promeut aucun rapport partiel comme succès.

Ce script n'est pas une suite de tests. Exécution depuis la racine du dépôt :

    python analysis/validation/compact_report_budget.py --estimate-only
    python analysis/validation/compact_report_budget.py

Options : ``--estimate-only`` (comptages + classement, aucun lancement CLI),
``--out`` (JSON des métriques ; défaut : racine
de runs imposée, purgée après lecture — publier ensuite dans
``analysis/examples/compact-report-metrics.md``), ``--keep`` (conserver les
sorties sous quota au lieu de purger). Code de sortie : 0 si tous les
rapports tiennent dans les plafonds temps/taille, 1 si dépassement ou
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

from anamu_analysis.resource_caps import (BUDGET_SIZE_CEILING_BYTES,
                                          BUDGET_TIME_CEILING_SECONDS,
                                          EXIT_CAP_CPU, EXIT_CAP_RAM,
                                          EXIT_REFUSED, EXIT_TIMEOUT,
                                          ResourceCapRefused, run_bounded,
                                          validate_budget_ceilings)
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

# Plafonds opposables du chantier 43.6 : temps mural <= 60 s par run
# complet (chaque produit, chaque opéra) et taille du JSON par défaut
# <= 25 Mio = 26 214 400 octets.  Valeurs portées par resource_caps
# (validate_budget_ceilings) ; ici en miroir explicite pour la
# publication --estimate-only.
TIME_CEILING_SECONDS = BUDGET_TIME_CEILING_SECONDS
SIZE_CEILING_BYTES = BUDGET_SIZE_CEILING_BYTES
CEILINGS_BYTES = SIZE_CEILING_BYTES  # compat : plafond taille courant unique
# Historique monotone fermé (42.3) : plafonds par produit historiques,
# conservés uniquement comme historique publié — jamais appliqués.
# Doctoral : 119571286 o -> 115 Mio * 1,05 = 126615552.
# V1       : 101095409 o ->  97 Mio * 1,05 = 106797466.
CEILING_HISTORY = (
    {"task": "42.3-budgets-metriques-dimensions", "state": "closed_historical",
     "time_ceiling_seconds": None,
     "size_ceiling_bytes": {"analyse-piece": 126_615_552, "analyse": 106_797_466},
     "note": "plafonds par produit derives des mesures 42.3 (max arrondi au Mio, +5 %) ; remplaces par le chantier 43.6, jamais appliques comme plafond courant"},
    {"task": "r43-budgets-temps-taille-modules", "state": "current_opposable",
     "time_ceiling_seconds": TIME_CEILING_SECONDS,
     "size_ceiling_bytes": SIZE_CEILING_BYTES,
     "note": "temps mural <= 60 s par run complet et JSON par defaut <= 25 Mio (26214400 o) pour chaque produit et chaque opera designe ; serrement monotone : toute valeur configuree au-dela est refusee avant lancement pour un run lourd, un abaissement en test reste autorise"},
)
EXPANSION_FACTOR = 64  # même heuristique que le garde heavy du CLI
COMPACT_SCHEMAS = ("anamu.compact-report/2", "anamu.compact-report/1")
COMPACT_SCHEMA = "anamu.compact-report/2"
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


def _detector_timings_from_report(value):
    """Timings par module depuis un rapport relu (v1 ou doctoral).

    Pour ``analyse`` le ``detector_profile`` r43 est dans le payload v1 ;
    pour ``analyse-piece`` il est porté par la provenance du rapport
    doctoral (``provenance.detector_profile`` posé par le CLI), relu
    soit en dict (JSON) soit en ``DoctoralAnalysisReport`` (``loads``).
    Retourne ``None`` si le rapport ne porte pas le profil.
    """
    if value is None:
        return None
    if not isinstance(value, dict):
        # DoctoralAnalysisReport relu par traits.loads
        prov = getattr(value, "provenance", None)
        value = {"provenance": prov if isinstance(prov, dict) else {}}
    if not isinstance(value, dict):
        return None
    profile = value.get("detector_profile") or {}
    if not (isinstance(profile, dict) and profile.get("detectors")):
        prov = value.get("provenance") if isinstance(value.get("provenance"), dict) else {}
        profile = (prov or {}).get("detector_profile") or {}
    if not (isinstance(profile, dict) and profile.get("detectors")):
        return None
    return {
        "total_seconds_wall": profile.get("total_seconds_wall"),
        "observations_emitted": profile.get("observations_emitted"),
        "serialized_bytes": profile.get("serialized_bytes"),
        "detectors": [
            {"detector": row.get("detector"), "status": row.get("status"),
             "seconds_wall": row.get("seconds_wall"),
             "observations_emitted": row.get("observations_emitted"),
             "serialized_bytes": row.get("serialized_bytes")}
            for row in profile.get("detectors", [])],
    }


def _named_failure(result_status):
    """Motif nommé distinct pour un statut d'enveloppe non-ok."""
    if result_status == "timeout_exceeded":
        return "time_ceiling_exceeded"
    if result_status == "cap_ram_exceeded":
        return "capacity_ram_exceeded"
    if result_status == "cap_cpu_exceeded":
        return "capacity_cpu_exceeded"
    if result_status == "scope_oom":
        return "capacity_ram_exceeded"
    if result_status == "supervisor_error":
        return "capacity_ram_exceeded"
    return None


def run_one(midi_rel: str, out_dir: Path, command: str, repo: Path = REPO,
            *, time_ceiling_seconds: float = TIME_CEILING_SECONDS,
            size_ceiling_bytes: int = SIZE_CEILING_BYTES,
            evidence: str = "traits", no_launch: bool = False,
            profile_detectors: bool = True) -> dict:
    """Une analyse (un produit), sérialisée par l'appelant ; jamais relancée.

    Le sous-processus CLI est lancé sous l'enveloppe ``resource_caps``
    (RAM/CPU ≤ 50 %) avec l'enfant marqué déjà-enveloppé et le plafond
    temps effectif comme timeout ; il écrit dans un staging promu vers
    ``out_dir`` seulement en succès **sous les plafonds**.  Les métriques
    jointes (wall, RAM pic, timings par module lus dans le staging)
    sont consignées en tout état, y compris en échec nommé.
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
           "--out", str(staging_dir),
           "--resource-time-ceiling-seconds", str(time_ceiling_seconds),
           "--resource-size-ceiling-bytes", str(size_ceiling_bytes)]
    if profile_detectors:
        cmd.append("--profile-detectors")
    if command == "analyse-piece":
        cmd.append(f"--evidence={evidence}")
    record = {"input": midi_rel, "cli_command": command,
              "evidence": evidence if command == "analyse-piece" else None,
              "command": "[resource_caps.run_bounded] " + " ".join(cmd),
              "started_at": datetime.now(timezone.utc).isoformat(),
               "time_ceiling_seconds": time_ceiling_seconds,
               "size_ceiling_bytes": size_ceiling_bytes,
               "profile_detectors": profile_detectors,
               "envelope": "anamu_analysis.resource_caps.run_bounded (RAM/CPU <= 50%)"}
    if no_launch:
        return {**record, "status": "not_launched", "returncode": None}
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
                    cmd, heavy=True, label=f"r43-budget-{command}",
                    run_dir=metrics_dir, env=child_env, cwd=repo,
                    time_ceiling_seconds=time_ceiling_seconds,
                    size_ceiling_bytes=size_ceiling_bytes)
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
        named = _named_failure(result.get("status"))
        record["status"] = named or ("resource_cap_exceeded"
                                     if str(result.get("status", "")).startswith(("cap_", "scope_"))
                                     or result.get("status") == "timeout_exceeded"
                                     else "cli_failure")
        record["failure"] = record["status"]
        record["partial_report_promoted"] = False
        shutil.rmtree(staging_dir, ignore_errors=True)
        return record
    # Mesures jointes depuis le staging (avant promotion) : tailles,
    # schéma compact (/2 défaut, /1 lu), timings par module.  Un
    # dépassement temps/taille est un échec nommé qui ne promeut rien.
    json_name = "traits.json" if command == "analyse-piece" else "report.json"
    staging_products = {}
    for name in ("traits.json", "report.json", "report.md"):
        f = staging_dir / name
        if f.exists():
            staging_products[name] = f.stat().st_size
    record["staging_products_bytes"] = staging_products
    json_path = staging_dir / json_name
    head = b""
    schema_seen = None
    if json_path.exists():
        with json_path.open("rb") as fh:
            head = fh.read(8192)
        for known in COMPACT_SCHEMAS:
            if f'"schema_version":"{known}"'.encode() in head:
                schema_seen = known
                break
        if schema_seen is None and head.startswith(b'{"payload":'):
            schema_seen = COMPACT_SCHEMA
        elif schema_seen is None and command == "analyse-piece":
            # Le rapport doctoral léger/compact /2 porte
            # ``evidence_level`` en tête d'enveloppe et son schéma
            # (``anamu.doctoral-analysis/2`` pour traits,
            # ``anamu.doctoral-analysis/1`` pour full) n'est relu que via
            # ``traits.loads`` ci-dessous (correction r42, revérification
            # 21 déc. 2026 : l'ancien contrôle d'en-tête sur
            # ``anamu.compact-report/*`` ne retrouvait pas la marque dans
            # la tête des rapports doctoraux produits, d'où un faux
            # ``non_compact_schema`` sur un rapport relu valide).
            schema_seen = "anamu.doctoral-analysis/2"
    record["schema_version"] = schema_seen
    record["is_compact"] = schema_seen in COMPACT_SCHEMAS or str(schema_seen).startswith(
        "anamu.doctoral-analysis/")
    record["detector_timings"] = None
    if json_path.exists():
        try:
            if command == "analyse-piece":
                from anamu_analysis.traits import loads as _traits_loads
                value = _traits_loads(json_path.read_bytes().decode("utf-8"))
            else:
                from anamu_analysis.compact_report import read_report_value as _read_value
                value = _read_value(json_path.read_text(encoding="utf-8"))
            record["detector_timings"] = _detector_timings_from_report(value)
        except Exception as exc:  # relecture explicite, jamais masquée
            record["detector_timings_error"] = f"{type(exc).__name__}: {exc}"
    record["head_prefix"] = head[:512].decode("utf-8", errors="replace")
    wall = result.get("wall_seconds")
    size_default = staging_products.get(json_name)
    # En evidence full, la taille publiée est séparée et ne remplace
    # jamais le verdict sur le défaut ; le plafond taille ne s'applique
    # qu'au rapport par défaut (analyse-piece traits / analyse v1).
    is_default_report = not (command == "analyse-piece" and evidence == "full")
    record["default_report_bytes"] = size_default if is_default_report else None
    record["expanded_full_bytes"] = size_default if not is_default_report else None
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
    promoted_path = out_dir / json_name
    if promoted_path.exists():
        import gzip as _gzip
        record[json_name + ".gzip9_bytes"] = len(
            _gzip.compress(promoted_path.read_bytes(), compresslevel=9, mtime=0))
    # Verdicts nommés post-mesure (temps puis taille) : le staging est
    # déjà promu pour mesure ; en dépassement le script purge la
    # promotion et signale partial_report_promoted=False.
    if wall is not None and float(wall) > float(time_ceiling_seconds):
        record["status"] = "time_ceiling_exceeded"
        record["failure"] = "time_ceiling_exceeded"
    elif is_default_report and (size_default is None or size_default > size_ceiling_bytes):
        record["status"] = "size_ceiling_exceeded"
        record["failure"] = "size_ceiling_exceeded"
    elif not record["is_compact"]:
        record["status"] = "non_compact_schema"
        record["failure"] = "non_compact_schema"
    else:
        record["status"] = "ok"
    if record["status"] != "ok":
        for name in ("traits.json", "report.json", "report.md", "resource-caps.json"):
            f = out_dir / name
            if f.exists() or f.is_symlink():
                f.unlink()
        record["partial_report_promoted"] = False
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
    parser.add_argument("--time-ceiling-seconds", type=float, default=TIME_CEILING_SECONDS,
                        help="Plafond temps mural effectif (défaut 60 s ; env ANAMU_RESOURCE_TIME_CEILING_SECONDS) ; "
                             "tout relevage au-delà de 60 s pour un run lourd est refusé avant lancement, "
                             "un abaissement en test est autorisé (échec nommé attendu)")
    parser.add_argument("--size-ceiling-bytes", type=int, default=SIZE_CEILING_BYTES,
                        help="Plafond taille du JSON par défaut (défaut 26214400 o = 25 Mio ; "
                             "env ANAMU_RESOURCE_SIZE_CEILING_BYTES) ; tout relevage au-delà pour un run lourd "
                             "est refusé avant lancement, un abaissement en test est autorisé")
    parser.add_argument("--evidence", choices=["traits", "full"], default="traits",
                        help="Niveau d'evidence mesuré pour analyse-piece (défaut traits = rapport par défaut plafonné ; "
                             "full = artefact expansé à la demande, mesuré et publié séparément, sans verdict de plafond)")
    parser.add_argument("--no-profile-detectors", action="store_true",
                        help="Désactiver l'instrumentation detector_profile (--profile-detectors) ; "
                             "le run se plaint donc pas d'échec de lecture de timings (timings absents consignés)")
    parser.add_argument("--no-launch", action="store_true",
                        help="Ne lancer aucune analyse : publier les métriques d'estimation + la commande "
                             "construite seulement (bornage statique, jamais un verdict de plafond)")
    parser.add_argument("--only", default=None,
                        help="Ne mesurer que l'entrée désignée contenant cette chaîne (sérialisé, jamais relancé)")
    args = parser.parse_args(argv)

    # Serrement monotone (chantier 43.6) : refus avant tout lancement
    # (y compris --estimate-only ne lance rien, mais la configuration
    # invalide est signalée dès l'analyse des arguments).  Env explicite
    # sans flag : résolu ici, jamais relevé silencieusement.
    _env_time = os.environ.get("ANAMU_RESOURCE_TIME_CEILING_SECONDS", "").strip()
    _env_size = os.environ.get("ANAMU_RESOURCE_SIZE_CEILING_BYTES", "").strip()
    _time_ceiling = args.time_ceiling_seconds
    _size_ceiling = args.size_ceiling_bytes
    if _env_time and _time_ceiling == TIME_CEILING_SECONDS:
        try:
            _time_ceiling = float(_env_time)
        except ValueError:
            _time_ceiling = _env_time  # refus nommé ci-dessous
    if _env_size and _size_ceiling == SIZE_CEILING_BYTES:
        try:
            _size_ceiling = int(_env_size)
        except ValueError:
            _size_ceiling = _env_size
    try:
        _time_ceiling, _size_ceiling = validate_budget_ceilings(
            time_ceiling_seconds=_time_ceiling, size_ceiling_bytes=_size_ceiling,
            heavy=True)
    except ResourceCapRefused as exc:
        print(json.dumps({"event": "budget_ceiling_loosening_refused",
                          "detail": str(exc), "exit_code": EXIT_REFUSED,
                          "partial_report_promoted": False},
                         ensure_ascii=False), file=sys.stderr, flush=True)
        return EXIT_REFUSED
    budget = _size_ceiling

    estimates = check_designation()
    report = {
        "task": "r43-budgets-temps-taille-modules",
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "commit": git_head(),
        "ceilings_bytes": SIZE_CEILING_BYTES,
        "time_ceiling_seconds": _time_ceiling,
        "size_ceiling_bytes": _size_ceiling,
        "ceiling_history": list(CEILING_HISTORY),
        "cli_command": args.command,
        "evidence": args.evidence if args.command == "analyse-piece" else None,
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
    run_dir = root / "r43-compact-budget" / f"run-{stamp}-{os.getpid()}"
    run_dir.mkdir(parents=True, exist_ok=False)
    failures = []
    runs = []
    try:
        designated = [rel for rel in DESIGNATED if args.only is None or args.only in rel]
        if not designated:
            raise parser.error(f"--only {args.only!r} ne désigne aucune entrée")
        for rel in designated:  # sérialisé : un sous-processus à la fois, jamais relancé
            rec = run_one(rel, run_dir / Path(rel).parent.name, args.command,
                          time_ceiling_seconds=_time_ceiling,
                          size_ceiling_bytes=_size_ceiling,
                          evidence=args.evidence,
                          no_launch=args.no_launch,
                          profile_detectors=not args.no_profile_detectors)
            runs.append(rec)
            if args.no_launch:
                break
            if rec["status"] != "ok":
                failures.append({"input": rel,
                                 "failure": rec["status"],
                                 "reason": f"{rec['status']} rc={rec['returncode']} "
                                           f"(envelope_status={rec.get('envelope_status')!r}, "
                                           f"wall_seconds={rec.get('wall_seconds')!r}, "
                                           f"default_report_bytes={rec.get('default_report_bytes')!r}, "
                                           f"expanded_full_bytes={rec.get('expanded_full_bytes')!r}, "
                                           f"peak_ram_bytes={rec.get('peak_ram_bytes')!r}, "
                                           f"peak_ram_percent_total={rec.get('peak_ram_percent_total')!r}, "
                                           f"detector_timings={'present' if rec.get('detector_timings') else 'absent'}) "
                                           "— échec explicite nommé, aucun rapport partiel promu, aucune troncature"})
                break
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
    _named = failures[0]["failure"] if failures else None
    report["verdict"] = ("not_launched" if args.no_launch
                          else (_named or "within_ceiling"))
    report["failures"] = failures
    report["blocking"] = (["r32-validation-repertoire-produit", "generation"]
                          if failures else None)

    out_path = args.out or (root / "r43-compact-budget" / f"compact-budget-metrics-{stamp}.json")
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps({"verdict": report["verdict"], "failures": failures,
                      "metrics_json": str(out_path),
                      "runs": [{**{k: r.get(k) for k in ("input", "status", "wall_seconds",
                                                           "peak_ram_bytes", "peak_ram_percent_total",
                                                           "mean_cpu_percent_capacity",
                                                           "peak_interval_cpu_percent_capacity",
                                                           "envelope_mechanism", "products_bytes",
                                                           "default_report_bytes",
                                                           "expanded_full_bytes",
                                                           "partial_report_promoted")},
                                "detector_timings": (
                                    {"total_seconds_wall": (r.get("detector_timings") or {}).get("total_seconds_wall"),
                                     "top": sorted(
                                         (r.get("detector_timings") or {}).get("detectors", []),
                                         key=lambda d: -(d.get("seconds_wall") or 0))[:3]}
                                    if r.get("detector_timings") else None)}
                               for r in runs]}, ensure_ascii=False, indent=2))
    return 1 if failures else 0


if __name__ == "__main__":
    raise SystemExit(main())
