"""R46 — Benchmark d'échelle borné avant tout relèvement de budget (chantier 46).

Rejoue, en sous-processus séquentiels à timeout explicite (patron
``r44_benchmark_generation.py``), le chemin produit structuré sans réseau
(Intent -> plan -> symbolique -> critique -> exports -> réanalyse bornée
enveloppe 42/43 -> audio numpy actuel en repli mesuré) à 12 et 32
créneaux (référence actuelle, budgets chantier 44 inchangés), puis des
sondes à 48/64/96/120 créneaux déclarées par l'Intent
(``duration.bars``) et ``bars_per_chord=1``.

À chaque échelle le parent publie : temps par étape (relecture du
``run-report.json`` du run), compteurs d'appels ``harmonize_soprano``
et du faisceau (``voicings_for``, ``check_voice_leading``,
``check_foreign_resolutions``, ``classify_foreign_tones`` — compteurs
flushés en continu dans un fichier sous ``$TMPDIR``, lisibles même si
le worker est tué par le timeout), nombre d'événements exportés, et
constat MIDI relu sur le fichier généré (pistes, canaux, nombre de
``program_change`` — attendu 0 sur le chemin actuel).

Les sondes > 32 créneaux passent par ``compose()`` avec un budget
symbolique/audio **forcé explicite de sonde** (paramètres publics
existants, consignés tels quels dans la synthèse) : le refus produit
actuel ``refused_over_symbolic_limit`` est contourné uniquement pour
mesurer, jamais maquillé — les budgets proposés pour les paliers
33-64 et 65-120 sont calculés à partir des murs mesurés (formule
publiée dans la synthèse), et aucune constante de budget du moteur
n'est modifiée par cette tâche.

Un seul run lourd à la fois (sous-processus séquentiels, threads
numpy bornés à 1, réanalyse bornée chantier 42/43 en interne) ;
sorties volumineuses sous ``$TMPDIR/r46-benchmark-echelle`` purgées
après mesure sauf ``--keep`` ; synthèse bornée déposée dans
``analysis/examples/r46-benchmark-echelle.{md,json}``.

Aucune modification du moteur. Aucune suite de tests : parcours réel relu.

Usage : python3 analysis/validation/r46_benchmark_scale.py [--keep]
        [--scales 12,32,48,64,96,120]
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
import os
import platform
import shutil
import subprocess
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve()
ANALYSIS = HERE.parents[1]
REPO = ANALYSIS.parent
sys.path.insert(0, str(ANALYSIS))
os.environ.setdefault(
    "TMPDIR",
    "/mnt/new-home/leon-linux/home/leon/projects/devagent/data/tmp")

TMP_ROOT = Path(os.environ["TMPDIR"])
TMP = TMP_ROOT / "r46-benchmark-echelle"
OUTDIR = ANALYSIS / "examples"

REFERENCE_SCALES = (12, 32)
PROBE_SCALES = (48, 64, 96, 120)
ALL_SCALES = REFERENCE_SCALES + PROBE_SCALES

# Timeout explicite du sous-processus worker par échelle (secondes).
# Borne large mais finie : un statut « timeout » est un refus nommé par
# échelle, jamais une attente infinie ni un succès partiel.
SCALE_TIMEOUTS = {12: 240.0, 32: 300.0, 48: 360.0, 64: 420.0,
                  96: 540.0, 120: 660.0}

# Budgets forcés explicites des sondes > 32 (mesure seule ; le refus
# produit actuel au-delà de 32 créneaux reste la règle hors sonde).
PROBE_SYMBOLIC_BUDGET_SECONDS = 900.0
PROBE_AUDIO_BUDGET_SECONDS = 900.0

SEED = 42


def _env() -> dict:
    env = dict(os.environ)
    env.setdefault("TMPDIR", str(TMP_ROOT))
    env["PYTHONPATH"] = str(ANALYSIS) + (
        os.pathsep + env["PYTHONPATH"] if env.get("PYTHONPATH") else "")
    env.pop("ANAMU_HEAVY_MAX_CONCURRENT", None)
    for var in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS",
                "NUMEXPR_NUM_THREADS"):
        env.setdefault(var, "1")
    return env


def _emit(payload: dict) -> None:
    print(json.dumps({"r46": payload}, ensure_ascii=False), flush=True)


# --------------------------------------------------------------------- worker

def _worker_scale(args: list[str]) -> dict:
    """Un run produit complet à une échelle, compteurs flushés en continu."""
    slots_target = int(args[0])
    mode = args[1] if len(args) > 1 else "reference"
    counters_path = Path(os.environ["R46_COUNTERS"])
    counters = {"harmonize_soprano": 0, "harmonize_secondes_cumulees": 0.0,
                "voicings_for": 0, "check_voice_leading": 0,
                "check_foreign_resolutions": 0, "classify_foreign_tones": 0}

    def flush():
        counters_path.parent.mkdir(parents=True, exist_ok=True)
        tmp = counters_path.with_suffix(".tmp")
        tmp.write_text(json.dumps(counters), encoding="utf-8")
        tmp.replace(counters_path)

    import anamu.harmony.harmonize as hz
    import anamu.harmony.voices as voices

    orig_hs, orig_vf = hz.harmonize_soprano, voices.voicings_for
    orig_cvl, orig_cfr = voices.check_voice_leading, voices.check_foreign_resolutions
    orig_cft = voices.classify_foreign_tones

    def wrapped_hs(key, melody, items, *, limit=16, origin=""):
        t0 = time.monotonic()
        result = orig_hs(key, melody, items, limit=limit, origin=origin)
        counters["harmonize_secondes_cumulees"] += time.monotonic() - t0
        counters["harmonize_soprano"] += 1
        flush()
        return result

    def counted(name, orig):
        def wrapper(*a, **kw):
            result = orig(*a, **kw)
            counters[name] += 1
            if counters[name] % 1000 == 0:
                flush()
            return result
        return wrapper

    hz.harmonize_soprano = wrapped_hs
    hz.voicings_for = counted("voicings_for", orig_vf)
    hz.check_voice_leading = counted("check_voice_leading", orig_cvl)
    hz.check_foreign_resolutions = counted("check_foreign_resolutions", orig_cfr)
    hz.classify_foreign_tones = counted("classify_foreign_tones", orig_cft)
    voices.voicings_for = hz.voicings_for
    voices.check_voice_leading = hz.check_voice_leading
    voices.check_foreign_resolutions = hz.check_foreign_resolutions
    voices.classify_foreign_tones = hz.classify_foreign_tones
    flush()

    from anamu.composition_product import compose

    intent_data = {
        "schema_version": "1.0",
        "style_frame": "binary, cadence finale authentique", "form": "binary",
        "instrumentation": ["piano"],
        "duration": {"target_seconds": 60, "bars": slots_target},
        "tonality": {"tonic": "C", "mode": "major"},
        "desired_motifs_traits": ["cadence_authentique"], "constraints": [],
        "acceptance_criteria": ["cadence finale authentique relue sans écart"]}
    out_dir = TMP / f"scale-{slots_target}-{mode}"
    kwargs: dict = {}
    if mode == "probe":
        kwargs["symbolic_budget_seconds"] = PROBE_SYMBOLIC_BUDGET_SECONDS
        kwargs["audio_budget_seconds"] = PROBE_AUDIO_BUDGET_SECONDS
    t0 = time.monotonic()
    report = compose(intent_data=intent_data, no_llm=True, seed=SEED,
                     out_dir=out_dir, audio_engine="numpy",
                     plan_parameters={"bars_per_chord": 1}, **kwargs)
    flush()
    return {"slots_cible": slots_target, "mode": mode,
            "status": report.get("status"), "error": report.get("error"),
            "wall_secondes_worker": round(time.monotonic() - t0, 3),
            "out_dir": str(out_dir), "compteurs": dict(counters),
            "time_budgets": report.get("time_budgets"),
            "steps": _slim_steps(report)}


def _slim_steps(report: dict) -> list[dict]:
    out = []
    for s in report.get("steps") or []:
        row = {"step": s.get("step"), "status": s.get("status"),
               "wall_seconds": s.get("wall_seconds")}
        if isinstance(s.get("budget"), dict):
            row["budget"] = s["budget"]
        if isinstance(s.get("generation_metrics"), dict):
            row["generation_metrics"] = s["generation_metrics"]
        if isinstance(s.get("slots"), int):
            row["slots"] = s["slots"]
        if s.get("step") == "reanalyse" and isinstance(s.get("result"), dict):
            row["reanalyse_result"] = s["result"]
        out.append(row)
    return out


WORKERS = {"scale": _worker_scale}


# ------------------------------------------------------------------------ parent

def run_step(scale: int, mode: str, counters_path: Path) -> dict:
    cmd = [sys.executable, "-u", str(HERE), "--worker", "scale",
           str(scale), mode]
    env = _env()
    env["R46_COUNTERS"] = str(counters_path)
    timeout = SCALE_TIMEOUTS[scale]
    t0 = time.monotonic()
    try:
        proc = subprocess.run(cmd, env=env, cwd=str(REPO), capture_output=True,
                              text=True, timeout=timeout)
        wall = round(time.monotonic() - t0, 3)
        payload = None
        for line in (proc.stdout or "").splitlines():
            line = line.strip()
            if line.startswith('{"r46":'):
                try:
                    payload = json.loads(line)["r46"]
                except ValueError:
                    payload = None
        return {"status": "ok" if proc.returncode == 0 and payload is not None
                else "failed", "exit_code": proc.returncode,
                "wall_seconds": wall, "timeout_seconds": timeout,
                "result": payload, "stderr_tail": (proc.stderr or "")[-800:]}
    except subprocess.TimeoutExpired:
        return {"status": "timeout",
                "wall_seconds": round(time.monotonic() - t0, 3),
                "timeout_seconds": timeout, "result": None}


def _read_counters(path: Path) -> dict:
    if path.is_file():
        try:
            return json.loads(path.read_text(encoding="utf-8"))
        except ValueError:
            return {}
    return {}


def _inspect_midi(midi_path: Path) -> dict:
    """Relecture du fichier MIDI généré : pistes, canaux, program_change."""
    try:
        import mido
    except ImportError as exc:
        return {"statut": f"mido_absent: {exc}"}
    if not midi_path.is_file():
        return {"statut": "fichier_absent", "chemin": str(midi_path)}
    mf = mido.MidiFile(str(midi_path))
    program_changes = 0
    note_on = 0
    channels: set[int] = set()
    pc_per_track = []
    for track in mf.tracks:
        pc = 0
        for msg in track:
            if msg.type == "program_change":
                pc += 1
                program_changes += 1
                channels.add(int(msg.channel))
            elif msg.type == "note_on" and msg.velocity > 0:
                note_on += 1
                channels.add(int(msg.channel))
        pc_per_track.append(pc)
    data = midi_path.read_bytes()
    return {"statut": "ok", "fichier": midi_path.name, "octets": len(data),
            "sha256": hashlib.sha256(data).hexdigest(),
            "type": mf.type, "ticks_per_beat": mf.ticks_per_beat,
            "nb_pistes": len(mf.tracks),
            "program_change_total": program_changes,
            "program_change_par_piste": pc_per_track,
            "note_on": note_on,
            "canaux": sorted(channels)}


def _step_by(steps: list[dict], name: str) -> dict:
    return next((s for s in steps if s.get("step") == name), {})


def _machine_info() -> dict:
    info = {"platform": platform.platform(),
            "python": platform.python_version(),
            "cpus": os.cpu_count(),
            "loadavg_1_5_15": [round(v, 2) for v in os.getloadavg()]}
    try:
        for line in Path("/proc/meminfo").read_text().splitlines():
            if line.startswith("MemTotal:"):
                info["ram_total_kib"] = int(line.split()[1])
                break
    except OSError:
        pass
    try:
        import numpy
        info["numpy"] = str(numpy.__version__)
    except Exception:
        info["numpy"] = None
    return info


def _current_budgets() -> dict:
    """Constantes de budget actuelles, relues dans le code du moteur."""
    text = (ANALYSIS / "anamu" / "composition_product.py").read_text(
        encoding="utf-8")
    budgets = {}
    for key in ("SYMBOLIC_MAX_SLOTS",):
        for line in text.splitlines():
            if line.startswith(f"{key} ="):
                budgets[key] = int(line.split("=", 1)[1].strip())
    for line in text.splitlines():
        if line.startswith("SYMBOLIC_BUDGET_SECONDS ="):
            budgets["SYMBOLIC_BUDGET_SECONDS brutes"] = line.split("=", 1)[1].strip()
    return budgets


def _propose_band(scales_data: list[dict], lo: int, hi: int) -> dict:
    """Proposition chiffrée d'un palier à partir des murs symboliques mesurés.

    Formule publiée : budget proposé = mur symbolique mesuré à l'échelle
    haute du palier (ou à la plus grande échelle ≤ hi effectivement
    terminée) × 1,5 (marge machine), arrondi au 0,5 s supérieur.
    Si aucune échelle du palier n'a terminé, le palier est refusé.
    """
    in_band = [d for d in scales_data
               if lo <= d["creneaux_cible"] <= hi and d["statut"] == "termine"]
    if not in_band:
        return {"palier": f"{lo}-{hi}", "statut": "refuse_non_prouve",
                "budget_propose_secondes": None,
                "detail": "aucune échelle du palier terminée dans les timeouts"}
    top = max(in_band, key=lambda d: d["creneaux_cible"])
    wall = top["etapes"].get("symbolic", {}).get("wall_seconds")
    if wall is None:
        return {"palier": f"{lo}-{hi}", "statut": "refuse_non_prouve",
                "budget_propose_secondes": None,
                "detail": f"échelle {top['creneaux_cible']} terminée sans mur symbolique publié"}
    proposed = math.ceil(float(wall) * 1.5 * 2) / 2
    return {"palier": f"{lo}-{hi}", "statut": "propose_sur_mesures",
            "echelle_mesuree_la_plus_haute": top["creneaux_cible"],
            "mur_symbolique_mesure_secondes": wall,
            "formule": "ceil(mur_mesure × 1,5 × 2) / 2",
            "budget_propose_secondes": proposed,
            "detail": ("mur symbolique de l'étape compose « symbolic » "
                       "(génération + exports) au worker de cette échelle")}


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--keep", action="store_true",
                    help="conserver les dossiers de run sous $TMPDIR/r46-*")
    ap.add_argument("--worker", nargs="+")
    ap.add_argument("--scales", default="12,32,48,64,96,120",
                    help="échelles creneaux, liste séparée par virgules")
    args = ap.parse_args()
    if args.worker:
        _emit(WORKERS[args.worker[0]](args.worker[1:]))
        return 0

    scales = [int(s) for s in args.scales.split(",") if s.strip()]
    started = time.monotonic()
    TMP.mkdir(parents=True, exist_ok=True)
    budgets_avant = _current_budgets()
    machine = _machine_info()
    results: list[dict] = []

    for scale in scales:
        mode = "reference" if scale in REFERENCE_SCALES else "probe"
        counters_path = TMP / f"counters-{scale}.json"
        counters_path.unlink(missing_ok=True)
        out_dir = TMP / f"scale-{scale}-{mode}"
        shutil.rmtree(out_dir, ignore_errors=True)
        step = run_step(scale, mode, counters_path)
        compteurs = _read_counters(counters_path)
        result = step.get("result") or {}
        if result.get("compteurs"):
            compteurs = result["compteurs"]
        entry: dict = {
            "creneaux_cible": scale, "mode": mode,
            "statut_worker": step["status"],
            "timeout_explicite_secondes": step["timeout_seconds"],
            "wall_secondes_worker": step["wall_seconds"],
            "compteurs": compteurs,
            "stderr_tail": step.get("stderr_tail"),
        }
        if mode == "probe":
            entry["budget_force_sonde"] = {
                "symbolic_budget_seconds": PROBE_SYMBOLIC_BUDGET_SECONDS,
                "audio_budget_seconds": PROBE_AUDIO_BUDGET_SECONDS,
                "note": ("override explicite de sonde pour mesurer au-delà du "
                         "refus produit actuel >32 créneaux ; jamais un budget proposé")}
        if step["status"] == "timeout":
            entry["statut"] = "refuse_timeout_nomme"
            entry["detail"] = (f"worker tué au timeout explicite de "
                               f"{step['timeout_seconds']:g} s ; compteurs "
                               f"flushés publiés tels quels, aucun résultat promu")
        elif step["status"] != "ok":
            entry["statut"] = "echec_worker"
            entry["detail"] = f"exit_code={step.get('exit_code')}"
        else:
            # Relecture indépendante du run-report publié par le worker.
            rp = Path(str(result.get("out_dir") or "")) / "run-report.json"
            run_report = {}
            if rp.is_file():
                run_report = json.loads(rp.read_text(encoding="utf-8"))
            steps = _slim_steps(run_report) if run_report else result.get("steps") or []
            sym = _step_by(steps, "symbolic")
            plan_step = _step_by(steps, "plan")
            gen_metrics = sym.get("generation_metrics") or {}
            entry["statut_run"] = result.get("status")
            entry["erreur_run"] = result.get("error")
            entry["creneaux_plan_reels"] = plan_step.get("slots")
            entry["etapes"] = {s.get("step"): {
                "status": s.get("status"), "wall_seconds": s.get("wall_seconds"),
                "budget": s.get("budget")} for s in steps}
            entry["generation_metrics"] = gen_metrics
            entry["midi"] = _inspect_midi(Path(str(result.get("out_dir") or ""))
                                          / "composition.mid")
            realisation_path = (Path(str(result.get("out_dir") or ""))
                                / "realisation.json")
            if realisation_path.is_file():
                try:
                    realisation = json.loads(
                        realisation_path.read_text(encoding="utf-8"))
                    entry["evenements_exportes"] = len(
                        realisation.get("events") or [])
                except ValueError:
                    entry["evenements_exportes"] = None
            else:
                entry["evenements_exportes"] = None
            entry["statut"] = ("termine" if result.get("status") == "proposed"
                               or sym.get("status") == "ok" else "termine_statut_non_propose")
            entry["detail"] = (f"statut run={result.get('status')} ; "
                               f"symbolic={sym.get('status')} slots_reels="
                               f"{plan_step.get('slots')}")
        results.append(entry)
        print(json.dumps({"echelle": scale, "statut": entry["statut"],
                          "wall_worker": step["wall_seconds"]},
                         ensure_ascii=False), flush=True)
        if not args.keep:
            shutil.rmtree(out_dir, ignore_errors=True)

    budgets_apres = _current_budgets()
    band33_64 = _propose_band(results, 33, 64)
    band65_120 = _propose_band(results, 65, 120)
    terminees = [d["creneaux_cible"] for d in results if d["statut"] == "termine"]
    palier_maximal_prouve = max(terminees) if terminees else None

    synthese = {
        "task": "r46-benchmark-echelle-longueur",
        "machine": machine,
        "enveloppe": ("un sous-processus worker à la fois, séquentiel ; "
                      "threads numpy/OpenMP bornés à 1 dans l'environnement "
                      "du worker ; réanalyse bornée chantier 42/43 "
                      "(RAM em<=50 %, CPU <=50 %, ≤60 s) en interne de "
                      "compose ; aucun scan récursif ; sorties sous "
                      f"{TMP} purgées sauf --keep"),
        "chemin": ("Intent structuré sans réseau (no_llm) -> plan "
                   "(duration.bars=N, bars_per_chord=1) -> symbolique -> "
                   "critique -> exports MIDI/MusicXML -> réanalyse bornée "
                   "-> audio numpy explicite (--audio-engine numpy, repli mesuré) ; seed 42"),
        "budgets_moteur_avant": budgets_avant,
        "budgets_moteur_apres": budgets_apres,
        "budgets_inchanges": budgets_avant == budgets_apres == {
            "SYMBOLIC_MAX_SLOTS": 32,
            "SYMBOLIC_BUDGET_SECONDS brutes": "{(0, 16): 2.0, (17, 32): 5.0}"},
        "timeouts_par_echelle": {str(k): v for k, v in SCALE_TIMEOUTS.items()},
        "echelles": results,
        "proposition_paliers": {
            "33-64": band33_64, "65-120": band65_120,
            "palier_maximal_prouve_creneaux": palier_maximal_prouve,
            "note": ("proposition calculée (mur symbolique mesuré × 1,5, "
                     "arrondi au 0,5 s supérieur) pour une tâche ultérieure ; "
                     "aucun budget du moteur n'est modifié ici. Au-delà du "
                     "palier maximal prouvé, l'écart à 60-120 créneaux est "
                     "déclaré non livré.")},
        "wall_total_secondes": round(time.monotonic() - started, 3),
    }

    OUTDIR.mkdir(parents=True, exist_ok=True)
    (OUTDIR / "r46-benchmark-echelle.json").write_text(
        json.dumps(synthese, ensure_ascii=False, indent=2), encoding="utf-8")
    md = _render_md(synthese)
    (OUTDIR / "r46-benchmark-echelle.md").write_text(md, encoding="utf-8")
    print(json.dumps({"synthese": str(OUTDIR / "r46-benchmark-echelle.md"),
                      "palier_maximal_prouve": palier_maximal_prouve,
                      "budgets_inchanges": synthese["budgets_inchanges"]},
                     ensure_ascii=False))
    return 0


def _fmt(v) -> str:
    return "—" if v is None else str(v)


def _render_md(s: dict) -> str:
    lines = [
        "# R46 — Benchmark d'échelle borné : reproduction 12/32 et sondes 48/64/96/120",
        "",
        "Rejoué par `analysis/validation/r46_benchmark_scale.py` : chemin "
        "produit structuré sans réseau (`compose()` : Intent -> plan -> "
        "symbolique -> critique -> exports -> réanalyse bornée enveloppe "
        "42/43 -> audio numpy actuel), seed 42, `duration.bars=N`, "
        "`bars_per_chord=1`. Un sous-processus worker à la fois, timeout "
        "explicite par échelle consigné ci-dessous, sorties lourdes sous "
        "`$TMPDIR/r46-benchmark-echelle` purgées après mesure. Aucune "
        "modification du moteur ni d'aucun budget existant.",
        "",
        f"Machine/enveloppe : {s['machine']} ; {s['enveloppe']}.",
        "",
        "## Temps par étape, compteurs et événements par échelle",
        "",
        "| Créneaux cible | Mode | Statut | Timeout worker | Intent | Traits | Plan | Symbolic | Facade | Réanalyse | Critique | Audio | Review | harmonize_soprano (appels, s cumulées) | voicings_for | check_voice_leading | check_foreign_resolutions | classify_foreign_tones | Événements exportés |",
        "|---:|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|",
    ]
    for d in s["echelles"]:
        e = d.get("etapes") or {}
        c = d.get("compteurs") or {}

        def wall(name: str) -> str:
            st = (e.get(name) or {}).get("status")
            w = (e.get(name) or {}).get("wall_seconds")
            return f"{_fmt(w)} ({_fmt(st)})" if w is not None else f"— ({_fmt(st)})"

        lines.append(
            f"| {d['creneaux_cible']} | {d['mode']} | {d['statut']} "
            f"(run={_fmt(d.get('statut_run'))}, créneaux plan réels="
            f"{_fmt(d.get('creneaux_plan_reels'))}) "
            f"| {d['timeout_explicite_secondes']:g} s "
            f"| {wall('intent')} | {wall('traits')} | {wall('plan')} "
            f"| {wall('symbolic')} | {wall('facade')} | {wall('reanalyse')} "
            f"| {wall('critique')} | {wall('audio')} | {wall('review')} "
            f"| {_fmt(c.get('harmonize_soprano'))} "
            f"({_fmt(c.get('harmonize_secondes_cumulees'))} s) "
            f"| {_fmt(c.get('voicings_for'))} | {_fmt(c.get('check_voice_leading'))} "
            f"| {_fmt(c.get('check_foreign_resolutions'))} "
            f"| {_fmt(c.get('classify_foreign_tones'))} "
            f"| {_fmt(d.get('evenements_exportes'))} |")
        if d["mode"] == "probe":
            bf = d.get("budget_force_sonde") or {}
            lines.append(
                f"| | | sonde : budget symbolique forcé explicite "
                f"{_fmt(bf.get('symbolic_budget_seconds'))} s, audio "
                f"{_fmt(bf.get('audio_budget_seconds'))} s (mesure seule) | | | | | | | | | | | | | | | | |")
        if d.get("detail"):
            lines.append(f"| | | {d['detail']} | | | | | | | | | | | | | | | | |")
    lines += [
        "",
        "Compteurs lus dans le worker (flush continu sous "
        "`$TMPDIR/r46-benchmark-echelle/counters-<échelle>.json`, valables "
        "même en cas de timeout tué) et recoupés avec les "
        "`generation_metrics` publiés par l'étape symbolic ; les murs par "
        "étape sont ceux du `run-report.json` publié par chaque run, relu "
        "par le parent après retour du worker.",
        "",
        "## Constat MIDI (relecture du fichier généré par échelle)",
        "",
        "| Créneaux | Fichier | Octets | Pistes | Canaux (note_on/program_change) | note_on | program_change | program_change par piste |",
        "|---:|---|---:|---:|---|---:|---:|---|",
    ]
    for d in s["echelles"]:
        m = d.get("midi") or {}
        if m.get("statut") != "ok":
            lines.append(f"| {d['creneaux_cible']} | {_fmt(m.get('statut'))} "
                         f"| — | — | — | — | — | — |")
        else:
            lines.append(
                f"| {d['creneaux_cible']} | `{_fmt(m.get('fichier'))}` "
                f"(type {_fmt(m.get('type'))}) "
                f"| {m.get('octets')} | {m.get('nb_pistes')} | {m.get('canaux')} "
                f"| {m.get('note_on')} | **{m.get('program_change_total')}** "
                f"| {m.get('program_change_par_piste')} |")
    n_pc = [ (d.get("midi") or {}).get("program_change_total")
             for d in s["echelles"] if (d.get("midi") or {}).get("statut") == "ok"]
    lines += [
        "",
        f"**0 `program_change` sur le chemin actuel** — attendu "
        f"{'confirmé' if n_pc and all(v == 0 for v in n_pc) else 'NON confirmé'} "
        f"sur les {len(n_pc)} MIDI relus (valeurs : {n_pc}) : aucun canal "
        "ni programme n'est émis par l'export MIDI ; l'instrumentation "
        "reste déclarative (Intent/parts), jamais déduite d'un programme. "
        "Le rendu Timidity/SoundFont GM reste donc hors de ce chemin "
        "(le son livré ici est l'audio numpy actuel de `compose()`).",
        "",
        "## Proposition de paliers budget (à partir des mesures, aucun budget modifié ici)",
        "",
        f"Budgets moteur avant/après ce run : `{s['budgets_moteur_avant']}` "
        f"→ `{s['budgets_moteur_apres']}` ; inchangés "
        f"({s['budgets_inchanges']} ; paliers historiques ≤16 : 2,0 s et "
        "17-32 : 5,0 s intacts). Formule de proposition publiée : budget = "
        "mur symbolique mesuré à la plus grande échelle terminée du palier "
        "× 1,5, arrondi au 0,5 s supérieur, sur la machine ci-dessus.",
        "",
    ]
    for band in ("33-64", "65-120"):
        p = s["proposition_paliers"][band]
        lines.append(
            f"- Palier {band} : **{p['statut']}**"
            + (f", budget proposé **{p.get('budget_propose_secondes')} s** "
               f"(mesuré {_fmt(p.get('mur_symbolique_mesure_secondes'))} s à "
               f"{_fmt(p.get('echelle_mesuree_la_plus_haute'))} créneaux)"
               if p.get("budget_propose_secondes") is not None else "")
            + f" — {p.get('detail')}")
    lines += [
        f"- Palier maximal prouvé : **{_fmt(s['proposition_paliers']['palier_maximal_prouve_creneaux'])} créneaux**. "
        "Au-delà, l'écart à 60-120 créneaux est déclaré non livré tant "
        "qu'une échelle refusée/timeoutée ci-dessus n'a pas de mesure "
        "terminée ; aucune échelle ne tient par extrapolation.",
        "",
        "## Limites",
        "",
        "- Les sondes >32 créneaux mesurent avec un budget forcé explicite "
        "consigné par échelle : le refus produit actuel "
        "(`refused_over_symbolic_limit`) reste la règle hors sonde et "
        "n'est pas modifié par cette tâche.",
        "- Réanalyse (chantier 42/43, ≤60 s/enveloppe 50 %) et audio "
        "(numpy actuel, plafond produit 20 s sur les échelles de référence) "
        "sont chronométrés par étape dans le tableau, hors budget "
        "symbolique ; le rendu Timidity/SoundFont GM n'est pas exercé "
        "(0 program_change relu ci-dessus).",
        f"- Wall total du rejeu : {s['wall_total_secondes']} s ; timeouts "
        f"consignés : {s['timeouts_par_echelle']} ; données machine-"
        "relisibles dans `r46-benchmark-echelle.json`.",
        "",
    ]
    return "\n".join(lines)


if __name__ == "__main__":
    raise SystemExit(main())
