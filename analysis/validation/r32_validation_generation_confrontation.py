"""R32 — Validation génération par réanalyse et confrontation Intent↔traits.

Pour chaque run de démonstration produit par ``anamu-compose`` (chantier 41) :
reanalyse indépendante sérialisée sous enveloppe bornée (outil 1,
``analyse-piece --evidence traits``, RAM/CPU ≤ 50 % en pic mesuré, ≤ 60 s,
rapport par défaut ≤ 25 Mio, représentation compacte), table
Intent→traits classée obtenu/partiel/absent/contradictoire avec preuves
localisées (ticks/slots), et statut de révision humaine séparé — jamais
promu en acceptation sonore. Les écarts alimentent le backlog du chantier ;
aucun taux de réussite n'est inventé.

La confrontation ne réutilise pas la critique du produit comme preuve : elle
relit indépendamment le MIDI généré (notes par tick), le rapport de
réanalyse borné (traits par défaut, expand à la demande seulement via le
lecteur compact pour les traits nécessaires à un écart), le plan et la
réalisation symbolique. Le défaut de la critique produit — ``traits_report``
jamais transmis à ``critique_realisation`` pendant le run — est consigné
comme écart du chantier, pas contourné en silence.

Sorties :
- $TMPDIR/r32-confrontation-generation/<run>/... (runs temporaires, purgés
  après mesure sauf --keep ; seuls les résumés de confrontation sont déposés)
- analysis/examples/composition-runs/confrontation-generation/
  confrontation.json + confrontation.md (+ copies des Intent/plan/critique
  des runs de démonstration et empreintes sha256 des MIDI/WAV, preuves
  datées du chantier ; les WAV eux-mêmes restent le paquet du run)

Usage : python3 analysis/validation/r32_validation_generation_confrontation.py [--keep]
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import shutil
import subprocess
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve()
ANALYSIS = HERE.parents[1]
REPO = ANALYSIS.parent
sys.path.insert(0, str(ANALYSIS))

from anamu_analysis.compact_report import read_report_value  # noqa: E402
from anamu_analysis.run_workspace import measure_runs  # noqa: E402

TMP_ROOT = Path(os.environ.get("TMPDIR") or "/mnt/new-home/leon-linux/home/leon/projects/devagent/data/tmp")
TMP = TMP_ROOT / "r32-confrontation-generation"
OUTDIR = ANALYSIS / "examples" / "composition-runs" / "confrontation-generation"
SIZE_CEILING = 26_214_400  # 25 Mio, chantier 43
TIME_CEILING = 60.0

# Intents de démonstration (sans LLM, déterministes) — deux contrastes :
# C majeur binaire avec cadence authentique + reprise demandée ; F dorien
# libre avec cadence plagale. Les verrous portent la durée complète
# (valeur verrouillée = valeur du champ, validée par le noyau Intent).
RECIPES = [
    {
        "id": "run-a",
        "seed": 42,
        "intent": {
            "schema_version": "1.0", "style_frame": "classique", "form": "binary",
            "instrumentation": ["flute", "viola", "cello"],
            "duration": {"target_seconds": 120, "tolerance_seconds": 60, "bars": 8},
            "tonality": {"tonic": "C", "mode": "major"},
            "desired_motifs_traits": ["cadence_authentique", "reprise_du_theme"],
            "constraints": ["cadence authentique exigee"],
            "lockings": {"duration": {"target_seconds": 120, "tolerance_seconds": 60, "bars": 8}},
            "acceptance_criteria": ["cadence finale authentique",
                                    "forme binaire A-B avec reprise du theme"],
        },
    },
    {
        "id": "run-b",
        "seed": 3,
        "intent": {
            "schema_version": "1.0", "style_frame": "modal", "form": "free",
            "instrumentation": ["voice_soprano", "voice_alto", "voice_tenor", "voice_bass"],
            "duration": {"target_seconds": 120, "tolerance_seconds": 60, "bars": 4},
            "tonality": {"tonic": "F", "mode": "dorian"},
            "desired_motifs_traits": ["cadence_plagale"],
            "constraints": ["cadence plagale exigee"],
            "lockings": {"duration": {"target_seconds": 120, "tolerance_seconds": 60, "bars": 4}},
            "acceptance_criteria": ["cadence finale plagale", "tonalite F dorien respectee"],
        },
    },
]

# Mots-clés de kinds de traits attendus dans le rapport de réanalyse traits
# seuls, par trait Intent souhaité. Aucun kind n'est assimilé au vocabulaire
# Intent : l'absence du kind est un fait de l'outil 1, consigné tel quel.
TRAIT_KIND_HINTS = {
    "cadence_authentique": ("cadence", "harmonic"),
    "cadence_plagale": ("cadence", "harmonic"),
    "reprise_du_theme": ("recurrence", "reprise", "motif"),
    "contrepoint": ("counterpoint", "voice"),
    "imitation": ("imitation", "recurrence"),
    "modulation": ("modulat",),
    "point_de_pedale": ("pedal", "pedale"),
    "sequence": ("sequence",),
    "variation_thematique": ("variation", "recurrence"),
}


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    h.update(path.read_bytes())
    return h.hexdigest()


def env_bounded() -> dict:
    env = dict(os.environ)
    env.setdefault("TMPDIR", str(TMP_ROOT))
    env["PYTHONPATH"] = str(ANALYSIS) + (os.pathsep + env["PYTHONPATH"] if env.get("PYTHONPATH") else "")
    env.pop("ANAMU_HEAVY_MAX_CONCURRENT", None)
    for var in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS", "NUMEXPR_NUM_THREADS"):
        env[var] = "1"
    return env


def run_compose(recipe: dict, out_dir: Path) -> dict:
    """Run produit séquentiel (un à la fois) ; jamais relancé en parallèle."""
    intent_path = TMP / "recipes" / f"{recipe['id']}-intent.json"
    started = time.time()
    proc = subprocess.run(
        [sys.executable, "-m", "anamu.composition_product", "--no-llm",
         "--intent", str(intent_path), "--seed", str(recipe["seed"]),
         "--out", str(out_dir)],
        cwd=str(REPO), env=env_bounded(), capture_output=True, text=True, timeout=300,
    )
    wall = round(time.time() - started, 3)
    report = {}
    rp = out_dir / "run-report.json"
    if rp.is_file():
        report = json.loads(rp.read_text(encoding="utf-8"))
    return {"exit_code": proc.returncode, "wall_seconds": wall,
            "stdout_tail": proc.stdout[-600:], "stderr_tail": proc.stderr[-1200:],
            "run_report_status": report.get("status"),
            "steps": {s.get("step"): s.get("status") for s in report.get("steps") or []}}


def reanalyse_independante(midi: Path, out_dir: Path) -> dict:
    """Réanalyse outil 1 indépendante : traits seuls, sous enveloppe ≤50 %."""
    out_dir.mkdir(parents=True, exist_ok=True)
    started = time.time()
    cmd = [sys.executable, "-m", "anamu_analysis", "analyse-piece", str(midi.resolve()),
           "--evidence", "traits", "--format", "json", "--profile-detectors",
           "--out", str(out_dir.resolve()),
           "--resource-caps-mode", "auto",
           "--resource-ram-fraction", "0.5", "--resource-cpu-fraction", "0.5",
           "--resource-time-ceiling-seconds", "60",
           "--resource-size-ceiling-bytes", str(SIZE_CEILING)]
    proc = subprocess.run(cmd, env=env_bounded(), cwd=str(REPO),
                          capture_output=True, text=True, timeout=180)
    wall = round(time.time() - started, 3)
    caps_path = out_dir / "resource-caps.json"
    caps = json.loads(caps_path.read_text(encoding="utf-8")) if caps_path.is_file() else {}
    caps_block = caps.get("caps") if isinstance(caps.get("caps"), dict) else {}
    metrics_path = caps.get("metrics_path") or ""
    metrics_file = {}
    if metrics_path and Path(metrics_path).is_file():
        try:
            metrics_file = json.loads(Path(metrics_path).read_text(encoding="utf-8"))
        except (OSError, ValueError):
            metrics_file = {}
    src = metrics_file or caps
    ram_total = src.get("ram_total_bytes") or caps_block.get("ram_total_bytes")
    cpu_total = src.get("cpu_total_cores") or caps_block.get("cpu_total_cores")
    peak_ram = src.get("peak_ram_bytes")
    peak_cpu = src.get("peak_interval_cpu_cores")
    traits_path = out_dir / "traits.json"
    report_bytes = traits_path.stat().st_size if traits_path.is_file() else None
    def _pct(value, total):
        return round(100.0 * float(value) / float(total), 4) if value is not None and total else None

    # Le fichier métriques publié peut porter les pourcentages directs ; sinon
    # ils sont dérivés des pics bruts (jamais inventés au-delà du calcul).
    ram_pct = src.get("peak_ram_percent_total")
    if ram_pct is None:
        ram_pct = _pct(peak_ram, ram_total)
    cpu_pct = src.get("peak_interval_cpu_percent_capacity")
    if cpu_pct is None:
        cpu_pct = _pct(peak_cpu, cpu_total)
    metrics = {
        "status": src.get("status") or caps.get("status"),
        "mechanism": src.get("mechanism") or caps.get("mechanism"),
        "wall_seconds_caps": src.get("wall_seconds") or caps.get("wall_seconds"),
        "wall_seconds_caller": wall,
        "peak_ram_bytes": peak_ram, "ram_total_bytes": ram_total,
        "peak_ram_percent_total": ram_pct,
        "peak_interval_cpu_cores": peak_cpu, "cpu_total_cores": cpu_total,
        "peak_interval_cpu_percent_capacity": cpu_pct,
        "mean_cpu_cores": src.get("mean_cpu_cores") or caps.get("mean_cpu_cores"),
        "report_bytes": report_bytes,
        "within_time_ceiling": bool(wall <= TIME_CEILING and (src.get("wall_seconds") or wall) <= TIME_CEILING),
        "within_size_ceiling": bool(report_bytes is not None and report_bytes <= SIZE_CEILING),
        "within_ram_cpu_ceiling": bool(
            ram_pct is not None and float(ram_pct) <= 50.0
            and cpu_pct is not None and float(cpu_pct) <= 50.0),
    }
    return {"exit_code": proc.returncode, "command": " ".join(cmd),
            "stderr_tail": proc.stderr[-1200:], "metrics": metrics,
            "ok": bool(proc.returncode == 0 and traits_path.is_file()
                       and metrics["within_time_ceiling"] and metrics["within_size_ceiling"]
                       and metrics["within_ram_cpu_ceiling"])}


def midi_notes(midi: Path) -> dict:
    import mido

    mf = mido.MidiFile(str(midi))
    ppq = mf.ticks_per_beat
    notes = []
    end_tick = 0
    for track in mf.tracks:
        tick = 0
        for msg in track:
            tick += int(getattr(msg, "time", 0) or 0)
            if msg.type == "note_on" and msg.velocity > 0:
                notes.append({"tick": tick, "pitch": msg.note})
        end_tick = max(end_tick, tick)
    notes.sort(key=lambda n: (n["tick"], n["pitch"]))
    return {"ticks_per_quarter": ppq, "end_tick": end_tick, "notes": notes,
            "sha256": sha256(midi), "bytes": midi.stat().st_size}


def slot_pitches(realisation: dict) -> dict:
    """Hauteurs relues depuis la réalisation (par slot et par voix)."""
    events = []

    def find(o):
        if isinstance(o, dict):
            if "events" in o and isinstance(o["events"], list):
                return o["events"]
            for v in o.values():
                r = find(v)
                if r is not None:
                    return r
        elif isinstance(o, list):
            for v in o:
                r = find(v)
                if r is not None:
                    return r
        return None

    events = find(realisation) or []
    by_slot = {}
    soprano_by_section = {}
    slots = {s.get("slot_id"): s for s in realisation.get("slots") or []}
    for e in events:
        sid = e.get("derived_from_slot")
        by_slot.setdefault(sid, []).append(e)
        if e.get("voice") == "soprano" and sid in slots:
            soprano_by_section.setdefault(str(slots[sid].get("section_id")), []).append(int(e.get("pitch", -1)))
    return {"events": events, "by_slot": by_slot, "soprano_by_section": soprano_by_section}


def classify(run_dir: Path, intent: dict, plan: dict, realisation: dict,
             critique: dict, reanalyse_report: dict | None, notes_info: dict) -> list[dict]:
    """Table Intent→traits : chaque critère classé avec preuves localisées."""
    rows: list[dict] = []

    def row(criterion, cls, evidence, detail):
        rows.append({"criterion": criterion, "classification": cls,
                     "evidence": evidence, "detail": detail})

    slots = list(realisation.get("slots") or [])
    labels = [str(s.get("chord_label")) for s in slots]
    by_slot = slot_pitches(realisation)
    obtained = critique.get("obtained_chords") or []
    expected = critique.get("expected_chords") or []
    roles = ((plan.get("harmonic_trajectory") or {}).get("roles") or {})
    traits = (reanalyse_report or {}).get("traits") or []
    kinds = sorted({str(t.get("kind")) for t in traits if isinstance(t, dict) and t.get("kind")})
    summary = (reanalyse_report or {}).get("summary") or {}

    # 1. Cadence finale demandée (contrainte stricte / trait désiré).
    wanted_cadence = None
    for c in intent.get("constraints") or []:
        if "authentique" in str(c):
            wanted_cadence = "authentic"
        elif "plagal" in str(c):
            wanted_cadence = "plagal"
    if wanted_cadence is None:
        for t in intent.get("desired_motifs_traits") or []:
            if t == "cadence_authentique":
                wanted_cadence = "authentic"
            elif t == "cadence_plagale":
                wanted_cadence = "plagal"
    final_eval = None
    for section in reversed(plan.get("sections") or []):
        ev = section.get("evaluation") or {}
        if ev.get("cadence_at_final"):
            final_eval = ev.get("cadence_at_final")
            break
    if wanted_cadence:
        want_pair = None
        if wanted_cadence == "authentic":
            want_pair = (roles.get("dominant"), roles.get("tonic"))
        elif wanted_cadence == "plagal":
            want_pair = (roles.get("plagal_predominant") or "IV", roles.get("tonic"))
        crit_name = f"cadence finale {wanted_cadence} (Intent.constraints/desired_motifs_traits)"
        if final_eval == wanted_cadence and want_pair and tuple(labels[-2:]) == tuple(want_pair):
            last_slots = slots[-2:]
            ev_str = "; ".join(
                f"{s.get('slot_id')}@{s.get('start')}={s.get('chord_label')}"
                f" pitches={[e.get('pitch') for e in by_slot['by_slot'].get(s.get('slot_id'), [])]}"
                for s in last_slots)
            midi_ticks = [n for n in notes_info["notes"]
                          if notes_info["end_tick"] - 3840 <= n["tick"] < notes_info["end_tick"]]
            # fin utile : derniers ticks MIDI = dernière fenêtre d'accord (2 mesures = 3840 ticks à 4/4... borné à titre de localisation)
            row(crit_name, "obtenu",
                {"plan_evaluation_cadence_at_final": final_eval,
                 "labels_final_pair": list(labels[-2:]),
                 "slots": ev_str,
                 "midi_notes_last_window_sample": midi_ticks[:8],
                 "midi_end_tick": notes_info["end_tick"],
                 "ticks_per_quarter": notes_info["ticks_per_quarter"],
                 "critique_obtained_chords_final_pair": obtained[-2:] if len(obtained) >= 2 else obtained,
                 "critique_expected_chords_final_pair": expected[-2:] if len(expected) >= 2 else expected,
                 "reanalyse_traits_kinds": kinds},
                "Paire finale conforme au plan et à la relecture des accords ; "
                "les kinds de traits de réanalyse sont joints sans assimilation de vocabulaire")
        elif final_eval and final_eval != wanted_cadence:
            row(crit_name, "contradictoire",
                {"plan_evaluation_cadence_at_final": final_eval, "labels": labels},
                f"cadence évaluée {final_eval} ≠ demandée {wanted_cadence}")
        else:
            row(crit_name, "absent",
                {"plan_evaluation_cadence_at_final": final_eval, "labels": labels},
                "aucune preuve de la cadence demandée dans le plan/la relecture")

    # 2. Tonalité.
    tonality = intent.get("tonality") or {}
    tonic_pc_named = {"C": 0, "C#": 1, "D": 2, "D#": 3, "E": 4, "F": 5, "F#": 6,
                      "G": 7, "G#": 8, "A": 9, "A#": 10, "B": 11}.get(str(tonality.get("tonic") or "").upper())
    final_root = obtained[-1].get("root_pc") if obtained else None
    if tonic_pc_named is not None and final_root == tonic_pc_named:
        row(f"tonalité {tonality.get('tonic')} {tonality.get('mode')}", "obtenu",
            {"final_root_pc": final_root, "tonic_pc": tonic_pc_named,
             "final_slot": slots[-1].get("slot_id") if slots else None,
             "final_label": labels[-1] if labels else None,
             "final_pitches": [e.get("pitch") for e in by_slot["by_slot"].get(slots[-1].get("slot_id"), [])] if slots else []},
            "Racine finale relue = tonique de l'Intent")
    elif tonic_pc_named is not None and final_root is not None:
        row(f"tonalité {tonality.get('tonic')} {tonality.get('mode')}", "contradictoire",
            {"final_root_pc": final_root, "tonic_pc": tonic_pc_named},
            "Racine finale relue ≠ tonique de l'Intent")
    else:
        row(f"tonalité {tonality.get('tonic')} {tonality.get('mode')}", "absent", {},
            "relecture des accords indisponible")

    # 3. Durée verrouillée (mesures).
    locked_bars = ((intent.get("lockings") or {}).get("duration") or {}).get("bars")
    total_bars = critique.get("total_bars")
    if locked_bars is not None:
        try:
            ok = int(float(total_bars)) == int(locked_bars) and float(total_bars) == float(locked_bars)
        except (TypeError, ValueError):
            ok = False
        row("duration.bars verrouillé", "obtenu" if ok else "contradictoire",
            {"locked_bars": locked_bars, "realised_total_bars": total_bars,
             "midi_end_tick": notes_info["end_tick"], "ticks_per_quarter": notes_info["ticks_per_quarter"]},
            "Mesures réalisées (critique relue) vs verrou Intent")

    # 4. Forme (sections du plan).
    form = intent.get("form")
    sections = plan.get("sections") or []
    keys = [s.get("key") for s in sections]
    expected_keys = {"binary": ["A", "B"], "free": ["A"], "aba": ["A", "B", "A"],
                     "ternary": ["A", "B", "A"], "rondo": None}.get(str(form))
    if expected_keys and len(keys) == len(expected_keys):
        row(f"forme {form}", "obtenu" if list(keys) == expected_keys else "partiel",
            {"section_keys": keys, "section_ids": [s.get("section_id") for s in sections],
             "bars_per_section": [s.get("bars") for s in sections]},
            "Sections du plan relues")
    elif sections:
        row(f"forme {form}", "partiel", {"section_keys": keys},
            "sections présentes mais structure différente de l'attendu déclaré")

    # 5. Chaque trait désiré : recherche dans les kinds de réanalyse.
    for trait in intent.get("desired_motifs_traits") or []:
        hint = TRAIT_KIND_HINTS.get(str(trait), ())
        hits = [k for k in kinds if any(h in k for h in hint)]
        matches = [t for t in traits if isinstance(t, dict) and t.get("kind") in hits]
        if trait == "reprise_du_theme":
            # preuve ciblée : hauteurs soprano par section (reprise) + kinds recurrence
            sopr = by_slot["soprano_by_section"]
            detail_sopr = {k: v for k, v in sopr.items()}
            if hits:
                row(f"trait désiré {trait}", "partiel",
                    {"reanalyse_kind_hits": hits, "soprano_pitches_by_section": detail_sopr,
                     "trait_ids": [t.get("trait_id") for t in matches[:4]]},
                    "kind de récurrence présent en réanalyse, mais la reprise mélodique "
                    "est vérifiée à part (hauteurs ci-jointes), jamais assimilée au kind")
            else:
                row(f"trait désiré {trait}", "absent",
                    {"reanalyse_kind_hits": [], "soprano_pitches_by_section": detail_sopr,
                     "reanalyse_traits_by_kind": summary.get("traits_by_kind")},
                    "aucun kind de récurrence/reprise dans la réanalyse traits seuls")
        elif hits:
            row(f"trait désiré {trait}", "partiel",
                {"reanalyse_kind_hits": hits, "trait_ids": [t.get("trait_id") for t in matches[:4]]},
                "kind(s) voisin(s) présent(s) en réanalyse ; vocabulaire détecteur non "
                "assimilé au vocabulaire Intent — obtenu au sens strict non revendiqué")
        else:
            row(f"trait désiré {trait}", "absent",
                {"reanalyse_kind_hits": [], "reanalyse_traits_by_kind": summary.get("traits_by_kind")},
                "aucun kind correspondant dans la réanalyse traits seuls (fait outil 1)")

    # 6. Critère libre d'acceptation non couvert ci-dessus.
    covered = " ".join(str(r["criterion"]) for r in rows).lower()
    for crit in intent.get("acceptance_criteria") or []:
        if str(crit).lower() not in covered and "cadence" not in str(crit).lower() \
                and "tonalit" not in str(crit).lower():
            row(f"critère d'acceptation « {crit} »", "partiel",
                {"critique_status": critique.get("status"), "blocking_kinds": critique.get("blocking_kinds")},
                "critère textuel sans évaluateur dédié dans cette confrontation : "
                "renvoyé à la relecture humaine, jamais déclaré obtenu par le texte seul")
    return rows


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--keep", action="store_true",
                        help="Conserver les rapports complets sous $TMPDIR (défaut : purge après lecture)")
    args = parser.parse_args()

    (TMP / "recipes").mkdir(parents=True, exist_ok=True)
    OUTDIR.mkdir(parents=True, exist_ok=True)
    quota_before = measure_runs()

    # Réutiliser un run produit existant sous $TMPDIR quand il est complet
    # (même recette) ; sinon le (re)produire, séquentiellement.
    runs_out = []
    problems: list[str] = []
    for recipe in RECIPES:
        intent_path = TMP / "recipes" / f"{recipe['id']}-intent.json"
        intent_path.write_text(json.dumps(recipe["intent"], ensure_ascii=False, indent=2) + "\n",
                               encoding="utf-8")
        run_dir = TMP / recipe["id"]
        # Purge d'un run antérieur incomplet/malformé uniquement (même dossier).
        needed = run_dir / "composition.mid"
        compose_info = None
        if not needed.is_file():
            if run_dir.exists():
                shutil.rmtree(run_dir)
            compose_info = run_compose(recipe, run_dir)
        else:
            compose_info = {"reused_existing_run": True, "exit_code": 0}
        if not needed.is_file():
            problems.append(f"{recipe['id']}: composition.mid absent après compose "
                            f"({compose_info})")
            runs_out.append({"id": recipe["id"], "compose": compose_info, "error": "midi absent"})
            continue

        intent = json.loads(intent_path.read_text(encoding="utf-8"))
        plan = json.loads((run_dir / "plan.json").read_text(encoding="utf-8")) if (run_dir / "plan.json").is_file() else {}
        realisation = json.loads((run_dir / "realisation.json").read_text(encoding="utf-8")) if (run_dir / "realisation.json").is_file() else {}
        critique = json.loads((run_dir / "critique.json").read_text(encoding="utf-8")) if (run_dir / "critique.json").is_file() else {}
        run_report = json.loads((run_dir / "run-report.json").read_text(encoding="utf-8")) if (run_dir / "run-report.json").is_file() else {}
        fiche = json.loads((run_dir / "fiche-revision.json").read_text(encoding="utf-8")) if (run_dir / "fiche-revision.json").is_file() else {}
        facade = json.loads((run_dir / "facade.json").read_text(encoding="utf-8")) if (run_dir / "facade.json").is_file() else {}
        notes_info = midi_notes(run_dir / "composition.mid")

        # Réanalyse indépendante sérialisée (jamais en parallèle du compose).
        re_dir = TMP / f"reanalyse-{recipe['id']}"
        if not (re_dir / "traits.json").is_file():
            if re_dir.exists():
                shutil.rmtree(re_dir)
            re_info = reanalyse_independante(run_dir / "composition.mid", re_dir)
        else:
            re_info = {"reused_existing_reanalyse": True, "exit_code": 0, "metrics": {}}
        re_report = None
        if (re_dir / "traits.json").is_file():
            re_report = read_report_value(re_dir / "traits.json")
            if not isinstance(re_report, dict):
                re_report = None
        if re_info.get("metrics"):
            m = re_info["metrics"]
            if m.get("peak_ram_percent_total") is not None and m["peak_ram_percent_total"] > 50.0:
                problems.append(f"{recipe['id']}: pic RAM {m['peak_ram_percent_total']}% > 50%")
            if m.get("peak_interval_cpu_percent_capacity") is not None and m["peak_interval_cpu_percent_capacity"] > 50.0:
                problems.append(f"{recipe['id']}: pic CPU {m['peak_interval_cpu_percent_capacity']}% > 50%")
            if m.get("report_bytes") and m["report_bytes"] > SIZE_CEILING:
                problems.append(f"{recipe['id']}: rapport {m['report_bytes']} o > 25 Mio")
            if m.get("wall_seconds_caller") and m["wall_seconds_caller"] > TIME_CEILING:
                problems.append(f"{recipe['id']}: mur {m['wall_seconds_caller']} s > 60 s")

        rows = classify(run_dir, intent, plan, realisation, critique, re_report, notes_info)

        # Preuves datées copiées (sans WAV : empreintes gardées, paquet du run inchangé).
        dest = OUTDIR / recipe["id"]
        dest.mkdir(parents=True, exist_ok=True)
        copied = {}
        for name in ("intent.json", "plan.json", "critique.json", "facade.json",
                     "run-report.json", "fiche-revision.json", "fiche-revision.md",
                     "composition.mid", "composition.musicxml", "realisation.json"):
            src = run_dir / name
            if src.is_file():
                shutil.copy2(src, dest / name)
                copied[name] = {"bytes": src.stat().st_size, "sha256": sha256(src)}
        # Réanalyse : résumé relisable (kinds + métriques) plutôt que le rapport entier compact.
        re_summary = {
            "summary": (re_report or {}).get("summary"),
            "evidence_level": (re_report or {}).get("evidence_level"),
            "traits_by_kind": ((re_report or {}).get("summary") or {}).get("traits_by_kind"),
            "limits": (re_report or {}).get("limits"),
            "metrics": re_info.get("metrics"),
            "trait_ids_by_kind": {},
        }
        for t in (re_report or {}).get("traits") or []:
            if isinstance(t, dict) and t.get("kind"):
                re_summary["trait_ids_by_kind"].setdefault(str(t["kind"]), []).append(t.get("trait_id"))
        (dest / "reanalyse-resume.json").write_text(
            json.dumps(re_summary, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

        mix = next((p for p in fiche.get("pieces") or [] if p.get("role") == "mix"), {})
        stems = [p for p in fiche.get("pieces") or [] if p.get("role") == "stem"]
        wav_info = {}
        for wav_name in sorted(p.name for p in run_dir.glob("*.wav")):
            wav_info[wav_name] = {"bytes": (run_dir / wav_name).stat().st_size,
                                  "sha256": sha256(run_dir / wav_name)}
        distinct = fiche.get("statut") == "en_attente" and not fiche.get("verdicts") \
            and run_report.get("status") == "proposed"
        runs_out.append({
            "id": recipe["id"], "seed": recipe["seed"],
            "compose": compose_info,
            "produit_steps": {s.get("step"): s.get("status") for s in run_report.get("steps") or []},
            "produit_facade": facade,
            "produit_critique_status": critique.get("status"),
            "produit_critique_trait_kinds": critique.get("trait_kinds"),
            "reanalyse_independante": re_info,
            "midi": {"sha256": notes_info["sha256"], "bytes": notes_info["bytes"],
                     "end_tick": notes_info["end_tick"], "ticks_per_quarter": notes_info["ticks_per_quarter"],
                     "note_count": len(notes_info["notes"]),
                     "first_notes": notes_info["notes"][:8]},
            "confrontation_intent_traits": rows,
            "audio": {"mix_mesures": mix.get("mesures"), "nb_stems": len(stems),
                      "stems": [p.get("track_id") for p in stems], "wav_sha256": wav_info},
            "revision_humaine": {
                "statut_fiche": fiche.get("statut"), "verdicts": fiche.get("verdicts"),
                "distinct_de_la_conformite_symbolique": bool(distinct),
                "note": "fiche en_attente, verdicts vides : conformité symbolique ≠ rendu accepté à l'écoute ; "
                        "seul un humain distinct du préparateur peut signer (SIGNATURE.md du run)",
            },
            "preuves_datees_copiees": copied,
            "run_dir_temporaire": str(run_dir),
        })

    quota_after = measure_runs()
    commit = subprocess.run(["git", "rev-parse", "HEAD"], cwd=REPO,
                            capture_output=True, text=True, timeout=30).stdout.strip()
    all_rows = [r for run in runs_out for r in run.get("confrontation_intent_traits") or []]
    counts: dict[str, int] = {}
    for r in all_rows:
        counts[r["classification"]] = counts.get(r["classification"], 0) + 1
    ecarts = [r for r in all_rows if r["classification"] != "obtenu"]
    report = {
        "schema": "anamu.confrontation-generation/1",
        "task": "r32-validation-generation-confrontation",
        "commit_base": commit,
        "generated_at": time.strftime("%Y-%m-%dT%H:%M:%S", time.localtime()),
        "plafonds": {"rapport_par_defaut_bytes": SIZE_CEILING, "temps_mural_secondes": TIME_CEILING,
                     "ram_fraction_max": 0.5, "cpu_fraction_max": 0.5},
        "serialisation": "un run lourd à la fois (compose séquentiel puis réanalyse séquentielle, "
                         "jamais --allow-parallel-heavy, jamais de relance parallèle)",
        "quota_temporaires_avant": quota_before,
        "quota_temporaires_apres": {k: quota_after.get(k) for k in
                                    ("total_bytes", "evictable_bytes", "quota_bytes", "within_quota")
                                    if k in quota_after},
        "runs": runs_out,
        "synthese_classification": counts,
        "ecarts_backlog_chantier": [
            {"run": run["id"], "criterion": r["criterion"], "classification": r["classification"],
             "detail": r["detail"]} for run in runs_out for r in run.get("confrontation_intent_traits") or []
            if r["classification"] != "obtenu"],
        "note_ecarts_connus": [
            "Critique produit : composition_product appelle critique_realisation(realisation, None) — "
            "le rapport de réanalyse bornée n'est jamais transmis, donc critique.trait_kinds=[] alors "
            "que reanalyse/traits.json existe ; la confrontation ci-dessus relit le rapport produit "
            "indépendamment plutôt que de promouvoir la critique.",
            "Façade harmonic intent : statut blocked conservé (« requires 1–64 constraints ») sur les "
            "deux runs ; jamais promu en succès.",
            "Traits désirés reprise_du_theme/cadence_* : la réanalyse traits seuls ne publie pas de "
            "kinds harmoniques/de cadence sur ces pièces générées (kinds rythmiques/inventaire "
            "seulement) ; classés absent/partiel factuellement, sans assimilation de vocabulaire.",
        ],
        "verdict_humain_distinct": "Chaque run reste en_attente (verdicts vides) : la conformité "
                                   "symbolique constatée ne vaut jamais acceptation du rendu à l'écoute.",
        "problemes_enveloppe": problems,
        "taux_reussite": "aucun taux inventé : seuls les comptes par classe ci-dessus sont publiés",
    }
    out_path = OUTDIR / "confrontation.json"
    out_path.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    lines = [
        "# R32 — Confrontation génération (Intent ↔ traits réanalysés)",
        "",
        f"- Commit de base : `{commit}` ; généré le {report['generated_at']}.",
        f"- Classification (tous runs) : {json.dumps(counts, ensure_ascii=False)} — aucun taux de réussite inventé.",
        "- Révision humaine distincte : chaque run reste `en_attente` (verdicts vides) ; "
        "conformité symbolique ≠ rendu accepté à l'écoute.",
        f"- Temporaires après runs : {json.dumps(report['quota_temporaires_apres'], ensure_ascii=False)}",
        f"- Problèmes d'enveloppe : {problems or 'aucun'}",
        "",
    ]
    for run in runs_out:
        lines.append(f"## {run['id']} (seed {run.get('seed')})")
        m = (run.get("reanalyse_independante") or {}).get("metrics") or {}
        lines.append(f"- Compose : {run.get('compose', {}).get('run_report_status') or run.get('compose')} ; "
                     f"étapes : {json.dumps(run.get('produit_steps'), ensure_ascii=False)}")
        lines.append(f"- Réanalyse indépendante (traits seuls, bornée) : exit={run.get('reanalyse_independante', {}).get('exit_code')}, "
                     f"mur={m.get('wall_seconds_caller')} s, rapport={m.get('report_bytes')} o, "
                     f"RAM pic={m.get('peak_ram_percent_total')} %, CPU pic={m.get('peak_interval_cpu_percent_capacity')} %")
        lines.append(f"- MIDI : {run.get('midi', {}).get('bytes')} o, {run.get('midi', {}).get('note_count')} notes, "
                     f"sha256 `{run.get('midi', {}).get('sha256')}`")
        lines.append(f"- Audio : mix pic={((run.get('audio') or {}).get('mix_mesures') or {}).get('pic')}, "
                     f"rms={((run.get('audio') or {}).get('mix_mesures') or {}).get('rms')}, "
                     f"clipping={(run.get('audio') or {}).get('mix_mesures', {}).get('premier_depassement') is None} ; "
                     f"stems={((run.get('audio') or {}).get('nb_stems'))}")
        lines.append(f"- Révision humaine : statut={((run.get('revision_humaine') or {}).get('statut_fiche'))}, "
                     f"verdicts={((run.get('revision_humaine') or {}).get('verdicts'))} (distinct de la conformité symbolique)")
        lines.append("")
        lines.append("| Critère Intent | Classe | Preuves localisées (extrait) |")
        lines.append("|---|---|---|")
        for r in run.get("confrontation_intent_traits") or []:
            ev = json.dumps(r.get("evidence"), ensure_ascii=False)
            lines.append(f"| {r['criterion']} | **{r['classification']}** | {ev[:400]} |")
        lines.append("")
    lines += ["## Écarts → backlog du chantier", ""]
    for e in report["ecarts_backlog_chantier"]:
        lines.append(f"- [{e['run']}] {e['criterion']} — **{e['classification']}** : {e['detail']}")
    lines += ["", "## Limites", ""]
    for n in report["note_ecarts_connus"]:
        lines.append(f"- {n}")
    lines.append("- Petites pièces de démonstration déterministes sans LLM : "
                 "ne prouvent ni la généralisation ni la qualité sonore à l'écoute.")
    (OUTDIR / "confrontation.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(json.dumps({"verdict": "confrontation_ecrite", "classification": counts,
                      "problemes_enveloppe": problems,
                      "confrontation_json": str(out_path),
                      "quota_apres": report["quota_temporaires_apres"]}, ensure_ascii=False, indent=2))

    if not args.keep:
        total_before = sum(p.stat().st_size for p in TMP.rglob("*") if p.is_file()) if TMP.exists() else 0
        print(json.dumps({"tmp_r32_confrontation_generation_bytes_avant_purge": total_before}, ensure_ascii=False), flush=True)
        shutil.rmtree(TMP, ignore_errors=True)
    return 1 if problems else 0


if __name__ == "__main__":
    raise SystemExit(main())
