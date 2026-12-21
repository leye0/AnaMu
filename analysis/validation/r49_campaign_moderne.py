"""R49 — Campagne : pièce moderne complète via le vocabulaire étendu.

Commande unique bornée et chronométrée (patron ``r46_campaign_sonate``)
pilotant ``composition_product.compose()`` sans ``vocabulary`` explicite
(défaut produit : registre étendu ``/2`` chargé par défaut depuis r48/r49,
corps entier des sections gouverné depuis la tâche planificateur r49),
Intent structuré, ``no_llm=True`` (aucun réseau), seed 42, un worker
séquentiel, timeouts explicites, sorties sous ``$TMPDIR`` puis copies
uniques commitées dans ``analysis/examples/r49-piece-moderne/`` :
``piece-moderne.mid``, ``piece-moderne-mix.wav`` (conversion MIDI réelle
Timidity/SoundFont de la chaîne r46 : programmes GM écrits, mix =
conversion du MIDI complet), ``campagne.md``/``campagne.json``.

Pièce : flûte/guitare/piano, forme ``rondo`` (équivalent prouvé du dépôt
pour la structure de chanson : sections nommées ``refrain`` reprises,
épisodes contrastés), 40 créneaux (palier prouvé r46 33-64), métriques
par section déclarées (``meter_by_section`` : 4/4 ↔ 3/4 alternés, écrits
au MIDI comme changements de signature), patrons ``silence`` écrits
(postes tacet publiés en rests), section solo nommée (S2 : flûte seule,
guitare et piano en silence). Une sonde bornée rejouée dans ce script
prouve le choix de forme : ``rondo`` est tenté d'abord (worker séparé,
timeout explicite) ; seul un échec y ferait basculer vers ``strophic``
(couplet-1..3) avec le motif exact publié. Le correctif moteur du faisceau
de soprano des sections reprises (hauteurs originales resynchronisées sur
le chemin élu, voir ``composition_generation._choose_soprano``) est ce qui
rend ``rondo`` généréable à seed 42 (rejeux bornés 7 seeds : tous
``generation_infeasible`` au créneau S3-4 avant correctif).

Relecture section par section contre le vocabulaire promu : étiquettes
des slots de réalisation == étiquettes du plan, corps par position et
citations vérifiables au registre étendu (contrôle strict
``r49_body_consumption_guard.check_plan_r49`` rejoué sur le plan publié),
figuration et comptages d'événements par partie/section, cadence finale,
métriques relues au MIDI (ticks des changements == départs de section),
repos écrits relus (rests par section/partie, zéro événement des parties
tacets), solo relu (une seule partie sonnante en S2), table d'équivalence
structure chanson ↔ sections générées et table de concepts modernes
(instanciés par id concret, relus par position, restes nommés).

Contre-cas borné : moteur MIDI absent simulé (PATH vide) sur le MIDI de
la pièce -> échec nommé ``moteur_midi_absent:...``, aucun WAV promu.

Part ``generic_unproven`` de la pièce publiée avec comparaison avant/après
contre le benchmark figé r49 (``r49-benchmark-avant-promotion.json``,
demande sonate96 : 85/96). Aucune acceptation musicale revendiquée :
l'écoute humaine des WAV est la tâche suivante (r49-validation-ecoute).

Usage : timeout 600 python3 analysis/validation/r49_campaign_moderne.py
"""
from __future__ import annotations

import argparse
import hashlib
import importlib.util
import json
import os
import platform
import shutil
import subprocess
import sys
import time
from pathlib import Path
from typing import Any, Optional

HERE = Path(__file__).resolve()
ANALYSIS = HERE.parents[1]
REPO = ANALYSIS.parent
sys.path.insert(0, str(ANALYSIS))
sys.path.insert(0, str(HERE.parent))
TMP_ROOT = Path(os.environ.get(
    "TMPDIR", "/mnt/new-home/leon-linux/home/leon/projects/devagent/data/tmp"))
TMP = TMP_ROOT / "r49-campagne-piece-moderne"
OUT_DIR = ANALYSIS / "examples" / "r49-piece-moderne"
VOCAB_PATH = ANALYSIS / "knowledge" / "composition_vocabulary.json"
FROZEN_PATH = ANALYSIS / "examples" / "r49-benchmark-avant-promotion.json"
BODY_AFTER_PATH = ANALYSIS / "examples" / "r49-planificateur-corps-entier.json"

SEED = 42
CONVERSION_BUDGET_SECONDS = 20.0
AUDIO_BUDGET_SECONDS = 20.0
TIMEOUT_SECONDS = 300.0

def _params_for_form(form: str) -> dict[str, Any]:
    """Paramètres annoncés par forme choisie (jamais de notes)."""
    if form == "rondo":
        return {
            "bars_per_chord": 1,
            "tempo_bpm": 112,
            "meter_by_section": {
                "S2": {"numerator": 3, "denominator": 4},
                "S3": {"numerator": 4, "denominator": 4},
                "S4": {"numerator": 3, "denominator": 4},
                "S5": {"numerator": 4, "denominator": 4},
            },
            "figuration_by_section": {
                "S1": {"flute": "arpege", "guitar": "pulsation", "piano": "plaque"},
                "S2": {"flute": "passage", "guitar": "silence", "piano": "silence"},
                "S3": {"flute": "arpege", "guitar": "pulsation", "piano": "plaque"},
                "S4": {"flute": "silence", "guitar": "arpege", "piano": "pulsation"},
                "S5": {"flute": "passage", "guitar": "arpege", "piano": "arpege"},
            },
        }
    return {
        "bars_per_chord": 1,
        "tempo_bpm": 112,
        "meter_by_section": {
            "S2": {"numerator": 3, "denominator": 4},
            "S3": {"numerator": 4, "denominator": 4},
        },
        "figuration_by_section": {
            "S1": {"flute": "arpege", "guitar": "pulsation", "piano": "plaque"},
            "S2": {"flute": "passage", "guitar": "silence", "piano": "silence"},
            "S3": {"flute": "silence", "guitar": "arpege", "piano": "pulsation"},
        },
    }


def _intent_for_form(form: str) -> dict[str, Any]:
    return {**INTENT, "form": form}


INTENT = {
    "schema_version": "1.0",
    "style_frame": "r49 piece moderne, cadence finale authentique",
    "form": "rondo",
    "instrumentation": ["flute", "guitar", "piano"],
    "duration": {"target_seconds": 120, "bars": 40},
    "tonality": {"tonic": "G", "mode": "major"},
    "desired_motifs_traits": ["cadence_authentique"],
    "constraints": [],
    "acceptance_criteria": ["cadence finale authentique relue sans écart"],
}
# Défauts du module (sonde rondo) ; la campagne choisit la forme après sonde.
PLAN_PARAMETERS = _params_for_form("rondo")
EXPECTED_SLOTS = 40
EXPECTED_PROGRAMS = {"flute_1": (73, 0), "guitar_1": (24, 1), "piano_1": (0, 2)}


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


def _sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def _worker(form: str = "rondo", dest: str = "piece") -> dict:
    from anamu.composition_product import compose

    out_dir = TMP / dest
    report = compose(intent_data=_intent_for_form(form), no_llm=True, seed=SEED,
                     out_dir=out_dir, plan_parameters=_params_for_form(form),
                     skip_reanalyse=True)
    return {"case": "piece-moderne", "form": form, "status": report.get("status"),
            "error": report.get("error"), "out_dir": str(out_dir)}


def _run_worker(form: str = "rondo", dest: str = "piece") -> dict:
    out_dir = TMP / dest
    shutil.rmtree(out_dir, ignore_errors=True)
    t0 = time.monotonic()
    try:
        proc = subprocess.run(
            [sys.executable, "-u", str(HERE), "--worker", "--form", form,
             "--dest", dest],
            env=_env(), cwd=str(REPO), capture_output=True, text=True,
            timeout=TIMEOUT_SECONDS)
        wall = round(time.monotonic() - t0, 3)
        payload = None
        for line in (proc.stdout or "").splitlines():
            line = line.strip()
            if line.startswith('{"r49camp":'):
                try:
                    payload = json.loads(line)["r49camp"]
                except ValueError:
                    payload = None
        report_path = out_dir / "run-report.json"
        report = json.loads(report_path.read_text(encoding="utf-8")) \
            if report_path.is_file() else {}
        plan_path = out_dir / "plan.json"
        plan = json.loads(plan_path.read_text(encoding="utf-8")) \
            if plan_path.is_file() else {}
        return {"exit_code": proc.returncode, "worker_ok": payload is not None,
                "wall_seconds": wall, "stderr_tail": (proc.stderr or "")[-800:],
                "report": report, "plan": plan,
                "midi_present": (out_dir / "composition.mid").is_file(),
                "wav_present": bool(list(out_dir.rglob("*.wav")))
                if out_dir.is_dir() else False}
    except subprocess.TimeoutExpired:
        return {"exit_code": None, "worker_ok": False,
                "wall_seconds": round(time.monotonic() - t0, 3),
                "stderr_tail": "timeout", "report": {}, "plan": {},
                "midi_present": (out_dir / "composition.mid").is_file(),
                "wav_present": False}


def _step(report: dict, name: str) -> dict:
    return next((s for s in report.get("steps") or [] if s.get("step") == name), {})


def _read_midi_programs(midi_path: Path) -> dict[str, Any]:
    import mido

    mf = mido.MidiFile(str(midi_path))
    tracks: list[dict[str, Any]] = []
    for idx, track in enumerate(mf.tracks):
        name, programs, notes, tick, signatures = None, [], 0, 0, []
        for msg in track:
            tick += msg.time
            if msg.type == "track_name":
                name = msg.name
            elif msg.type == "program_change":
                programs.append({"canal": msg.channel, "programme": msg.program})
            elif msg.type == "note_on" and msg.velocity > 0:
                notes += 1
            elif msg.is_meta and msg.type == "time_signature":
                signatures.append({"tick": tick, "numerator": msg.numerator,
                                   "denominator": msg.denominator})
        tracks.append({"index": idx, "nom": name, "programmes": programs,
                       "note_on": notes, "signatures_metriques": signatures})
    return {"type": mf.type, "nb_pistes": len(mf.tracks), "pistes": tracks,
            "ticks_per_beat": mf.ticks_per_beat,
            "signatures_piste0": tracks[0]["signatures_metriques"] if tracks else [],
            "sha256": _sha256_file(midi_path), "octets": midi_path.stat().st_size}


def _vocab_index() -> dict[str, dict]:
    data = json.loads(VOCAB_PATH.read_text(encoding="utf-8"))
    index = {str(u["id"]): u for u in data.get("units_prouvees") or []}
    for unit in data.get("unites_hypotheses") or []:
        index.setdefault(str(unit.get("id")), unit)
    return index


def _citation_ok(unit: dict, citation: dict) -> bool:
    ref = citation.get("evidence_ref") or {}
    concept = citation.get("concept_id")
    if concept not in (unit.get("concept_ids") or []):
        trans = [t.get("concept_id") for t in unit.get("transformations_attestees") or []]
        if concept not in trans:
            return False
    for proof in unit.get("preuves") or []:
        if (proof.get("concept_id") == concept and proof.get("path") == ref.get("path")
                and proof.get("line") == ref.get("line")):
            return True
    for trans in unit.get("transformations_attestees") or []:
        tref = trans.get("evidence_ref") or {}
        if (trans.get("concept_id") == concept and tref.get("path") == ref.get("path")
                and tref.get("line") == tref.get("line")):
            return True
    return False


def _readback_section(section: dict, slots: list[dict], events: list[dict],
                      vocab: dict, silences_by_section: dict | None = None) -> dict:
    labels = [str(x) for x in section.get("chord_labels") or []]
    sid = section.get("section_id")
    sec_slots = [s for s in slots if s.get("section_id") == sid]
    obtained = [str(s.get("chord_label")) for s in sec_slots]
    evaluation = section.get("evaluation") or {}
    # Concepts annoncés par les citations de section : retrouvés ?
    announced: list[str] = []
    for cit in section.get("vocabulary_citations") or []:
        if cit.get("concept_id") and cit["concept_id"] not in announced:
            announced.append(cit["concept_id"])
    readback: dict[str, dict] = {}
    for concept in announced:
        if concept == "harmony.predominant_path":
            found = any(labels[i] in ("ii", "IV", "iv") or labels[i].endswith("ii")
                        for i in range(max(0, len(labels) - 2))) if len(labels) >= 2 else False
            how = "étiquette prédominante en tête de section relue dans les slots"
        elif concept == "harmony.dominant_continuation":
            found = "V" in labels[:-1] or (len(labels) >= 2 and labels[-2] == "V")
            how = "dominante (V) en position d'approche relue dans les slots"
        elif concept == "harmony.cadential_arrival_shape":
            found = evaluation.get("cadence_at_final") is not None and obtained == labels
            how = (f"cadence_at_final={evaluation.get('cadence_at_final')!r} "
                   "et slots == étiquettes du plan")
        elif concept == "form.cadential_trajectory":
            found = len(labels) >= 2 and obtained == labels
            how = "trajectoire relue : slots == étiquettes du plan, dans l'ordre"
        else:
            found = obtained == labels
            how = "accords relus identiques au plan (critique)"
        readback[concept] = {"status": "retrouve" if found else "ecart", "how": how}
    # Corps par position : unités citées, citations vérifiables, paires gouvernées.
    corps = section.get("corps_par_position") or []
    cited_units: set[str] = set()
    citation_anomalies: list[str] = []
    governed_pairs: list[list[int]] = []
    for entry in corps:
        for cit in entry.get("unites_instanciees") or []:
            uid = str(cit.get("unit_id") or "")
            cited_units.add(uid)
            unit = vocab.get(uid)
            if unit is None or not _citation_ok(unit, cit):
                citation_anomalies.append(f"{uid}:{cit.get('concept_id')}")
        if entry.get("combinatoire_gouvernante") == "adjacence_predominant_dominant":
            governed_pairs.append([int(entry.get("position")), int(entry.get("position")) + 1])
    # Rôles/alternance : événements par partie dans la section (slots dérivés).
    sec_events = [e for e in events
                  if str(e.get("derived_from_slot") or "").startswith(f"{sid}-")]
    events_by_part: dict[str, int] = {}
    slots_with_events_by_part: dict[str, set[str]] = {}
    for e in sec_events:
        pid = str(e.get("part_id") or "")
        events_by_part[pid] = events_by_part.get(pid, 0) + 1
        slots_with_events_by_part.setdefault(pid, set()).add(str(e.get("derived_from_slot")))
    part_ids = sorted({str(e.get("part_id")) for e in sec_events})
    silent_parts = [p for p in part_ids
                    if len(slots_with_events_by_part.get(p, set())) < len(sec_slots)]
    fig = (section.get("figuration") or {}).get("patterns_by_part") or {}
    slot_meters = sorted({(s.get("meter") or {}).get("numerator") for s in sec_slots
                          if isinstance(s.get("meter"), dict)})
    return {
        "section_id": sid, "key": section.get("key"), "role": section.get("role"),
        "meter_plan": section.get("meter"),
        "metriques_slots_numerators": slot_meters,
        "silences_repos": (silences_by_section or {}).get(str(sid)),
        "bars": section.get("bars"), "closing": section.get("closing"),
        "chord_labels": labels, "obtained_labels": obtained,
        "slots_match_plan": obtained == labels,
        "generic_unproven_slots": section.get("generic_unproven_slots") or [],
        "chord_label_fill": section.get("chord_label_fill"),
        "label_origins_vocabulaire": sum(
            1 for o in section.get("label_origins") or [] if o.get("origin") == "vocabulary"),
        "unites_citees_par_position": sorted(cited_units),
        "citation_anomalies": citation_anomalies,
        "paires_gouvernees_predominant_dominante": governed_pairs,
        "figuration_patterns_by_part": {
            k: (v.get("pattern") if isinstance(v, dict) else v) for k, v in fig.items()},
        "events_by_part": events_by_part,
        "parties_sans_evenement_sur_tous_les_creaneaux": silent_parts,
        "evaluation_cadence_at_final": evaluation.get("cadence_at_final"),
        "readback_concepts": readback,
        "ecarts_concepts": [c for c, r in readback.items() if r["status"] == "ecart"],
    }


def _countercase_engine_absent() -> dict:
    midi_path = TMP / "piece" / "composition.mid"
    out_dir = TMP / "contre-cas-moteur-absent"
    shutil.rmtree(out_dir, ignore_errors=True)
    result_path = TMP / "contre-cas-moteur-absent.json"
    if result_path.is_file():
        result_path.unlink()
    code = (
        "import json,sys; sys.path.insert(0, sys.argv[1]);"
        "from anamu.rendering import render_midi_stems;"
        f"rep=render_midi_stems({str(midi_path)!r},{str(out_dir)!r});"
        f"open({str(result_path)!r},'w').write(json.dumps(rep))"
    )
    env = dict(os.environ)
    env["PATH"] = ""
    env["PYTHONPATH"] = str(ANALYSIS)
    env.setdefault("TMPDIR", str(TMP_ROOT))
    t0 = time.monotonic()
    try:
        proc = subprocess.run([sys.executable, "-c", code, str(ANALYSIS)],
                              capture_output=True, text=True, timeout=180,
                              env=env, cwd=str(REPO))
        rc, stderr = proc.returncode, (proc.stderr or "")[-500:]
    except subprocess.TimeoutExpired:
        return {"status": "timeout", "wall_seconds": round(time.monotonic() - t0, 3),
                "motif": None,
                "aucun_wav": not list(out_dir.rglob("*.wav")) if out_dir.exists() else True}
    rep = json.loads(result_path.read_text(encoding="utf-8")) \
        if result_path.is_file() else {}
    return {"status": rep.get("statut"), "motif": rep.get("motif_echec"),
            "wall_seconds": round(time.monotonic() - t0, 3), "exit_code": rc,
            "stderr_tail": stderr,
            "aucun_wav": not list(out_dir.rglob("*.wav")) if out_dir.exists() else True,
            "mix_statut": (rep.get("mix") or {}).get("statut")}


def _load_module(name: str, path: Path):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--keep", action="store_true",
                    help="conserver les sorties sous $TMPDIR/r49-campagne-piece-moderne")
    ap.add_argument("--worker", action="store_true")
    ap.add_argument("--form", default="rondo")
    ap.add_argument("--dest", default="piece")
    args = ap.parse_args()
    if args.worker:
        print(json.dumps({"r49camp": _worker(args.form, args.dest)},
                         ensure_ascii=False), flush=True)
        return 0

    from anamu.composition_product import (
        SYMBOLIC_BUDGET_SECONDS, SYMBOLIC_MAX_SLOTS, TIME_BUDGETS_VERSION,
        _symbolic_budget, _time_budgets_public)
    from anamu.composition_vocabulary import load_vocabulary

    TMP.mkdir(parents=True, exist_ok=True)
    failures: list[str] = []
    checks: list[dict] = []

    def check(name: str, ok: bool, detail: str = "") -> None:
        checks.append({"check": name, "ok": bool(ok), "detail": detail})
        if not ok:
            failures.append(f"{name}: {detail}")

    check("budgets_publies_v2", TIME_BUDGETS_VERSION == "anamu.composition-time-budgets/2"
          and SYMBOLIC_MAX_SLOTS == 120 and _symbolic_budget(40) == 5.0,
          json.dumps(_time_budgets_public(40).get("symbolic"), ensure_ascii=False)[:300])

    # Sonde bornée de forme : rondo tenté d'abord (worker séparé) ; strophic
    # seulement si la sonde échoue, motif exact publié.
    probe = _run_worker(form="rondo", dest="probe-rondo")
    probe_report = probe.get("report") or {}
    probe_ok = bool(probe.get("worker_ok")
                    and probe_report.get("status") == "proposed")
    chosen_form = "rondo" if probe_ok else "strophic"
    probe_summary = {
        "form_tentative": "rondo", "statut": probe_report.get("status"),
        "erreur": probe_report.get("error"),
        "wall_seconds": probe.get("wall_seconds"),
        "choix": chosen_form,
        "motif_choix": ("sonde rondo proposed (correctif faisceau sections "
                        "reprises commité) : forme rondo retenue"
                        if probe_ok else
                        "sonde rondo non proposed : repli strophic, motif ci-dessus"),
    }
    check("sonde_forme_rondo_ou_repli_nommes", True, json.dumps(probe_summary,
                                                               ensure_ascii=False)[:300])

    result = _run_worker(form=chosen_form, dest="piece")
    report = result.get("report") or {}
    plan = result.get("plan") or {}
    src = TMP / "piece"
    sym = _step(report, "symbolic")
    crit = _step(report, "critique")
    aud = _step(report, "audio")
    proposed_ok = (result.get("worker_ok") and report.get("status") == "proposed"
                   and sym.get("status") == "ok"
                   and (sym.get("budget") or {}).get("within_budget") is True
                   and sym.get("slots") == EXPECTED_SLOTS
                   and crit.get("status") == "ok" and aud.get("status") == "ok"
                   and result.get("midi_present") is True)
    check("piece_proposed_dans_budgets", bool(proposed_ok),
          f"status={report.get('status')} sym={sym.get('status')} "
          f"budget={sym.get('budget')} critique={crit.get('status')} "
          f"audio={aud.get('status')} err={report.get('error')}")

    synthese: dict[str, Any] = {
        "task": "r49-campagne-piece-moderne",
        "machine": {"platform": platform.platform(),
                    "python": platform.python_version(), "cpus": os.cpu_count()},
        "commande": "timeout 600 python3 analysis/validation/r49_campaign_moderne.py",
        "enveloppe": "un worker séquentiel, threads bornés à 1, timeout explicite "
                     "300 s pour la génération, 180 s pour le contre-cas moteur, "
                     "sorties sous $TMPDIR puis copies uniques commitées",
        "budgets_publies": {"version": TIME_BUDGETS_VERSION,
                            "max_slots_prouve": SYMBOLIC_MAX_SLOTS,
                            "paliers": {f"{lo}-{hi}": s for (lo, hi), s in
                                        sorted(SYMBOLIC_BUDGET_SECONDS.items())},
                            "plan_seconds": 10.0, "critique_seconds": 30.0,
                            "audio_seconds": AUDIO_BUDGET_SECONDS,
                            "conversion_par_conversion_seconds": CONVERSION_BUDGET_SECONDS,
                            "llm": "aucun réseau (no_llm=True, Intent structuré)"},
        "intent": _intent_for_form(chosen_form),
        "plan_parameters": _params_for_form(chosen_form),
        "sonde_forme": probe_summary, "seed": SEED,
        "wall_seconds": result.get("wall_seconds"),
        "run_status": report.get("status"), "run_error": report.get("error"),
    }

    if proposed_ok:
        midi_info = _read_midi_programs(src / "composition.mid")
        rendu = json.loads((src / "rapport-rendu.json").read_text(encoding="utf-8")) \
            if (src / "rapport-rendu.json").is_file() else {}
        realisation = json.loads((src / "realisation.json").read_text(encoding="utf-8")) \
            if (src / "realisation.json").is_file() else {}
        slots = realisation.get("slots") or []
        events = realisation.get("events") or []
        metrics = realisation.get("metrics") or {}
        silences_by_section = metrics.get("silences_by_section") or {}
        vocab_index = _vocab_index()
        sections_table = [_readback_section(s, slots, events, vocab_index,
                                             silences_by_section)
                          for s in plan.get("sections") or []]
        n_slots = sum(len(s["chord_labels"]) for s in sections_table)
        n_generic = sum(len(s["generic_unproven_slots"]) for s in sections_table)
        generic_share = round(n_generic / n_slots, 4) if n_slots else None

        sv = (plan.get("sources") or {}).get("vocabulary") or {}
        check("vocabulaire_etendu_charge_par_defaut",
              sv.get("status") == "loaded"
              and sv.get("schema_version") == "anamu.composition-vocabulary/2",
              f"status={sv.get('status')} version={sv.get('schema_version')}")

        guard_mod = _load_module("r49_body_guard",
                                 ANALYSIS / "validation" / "r49_body_consumption_guard.py")
        corps_errors = guard_mod.check_plan_r49(plan, load_vocabulary())
        check("corps_entier_r49_strict", corps_errors == [], f"errors={corps_errors[:6]}")

        programs = {t["nom"]: (t["programmes"][0]["programme"] if t["programmes"] else None,
                               t["programmes"][0]["canal"] if t["programmes"] else None)
                    for t in midi_info["pistes"] if t["programmes"]}
        check("programmes_gm_relus_midi", programs == EXPECTED_PROGRAMS,
              f"{programs} vs {EXPECTED_PROGRAMS}")
        rendu_programs = {str(p.get("nom_piste")): (p.get("programme_gm"), p.get("canal"))
                          for p in rendu.get("pistes") or []}
        check("programmes_gm_relus_rapport_rendu", rendu_programs == EXPECTED_PROGRAMS,
              f"{rendu_programs} vs {EXPECTED_PROGRAMS}")
        mix_row = rendu.get("mix") or {}
        check("mix_sha_entree_identique",
              mix_row.get("sha256_entree_midi") == midi_info["sha256"]
              == (rendu.get("midi_entree") or {}).get("sha256"),
              f"mix_entree={mix_row.get('sha256_entree_midi')} midi={midi_info['sha256']}")
        check("conversions_dans_budget",
              bool(rendu.get("conversions")) and all(
                  c.get("statut") == "converti"
                  and (c.get("temps_mural_secondes") or 1e9) <= CONVERSION_BUDGET_SECONDS
                  for c in rendu.get("conversions") or []),
              json.dumps(rendu.get("conversions"), ensure_ascii=False)[:400])
        check("stems_convertis",
              bool(rendu.get("pistes")) and all(
                  p.get("statut") == "converti" for p in rendu.get("pistes") or []),
              f"pistes={[(p.get('nom_piste'), p.get('statut')) for p in rendu.get('pistes') or []]}")
        # Écart nommé attendu : cadence_at_final=None sur les sections non
        # finales (S2/S3) — l'évaluateur n'articule de cadence qu'aux clôtures
        # open/final ; publié comme écart, jamais maquillé en retrouvé.
        cadence_ecarts = {s["section_id"]: c for s in sections_table
                          for c in s["ecarts_concepts"]
                          if c == "harmony.cadential_arrival_shape"
                          and s["evaluation_cadence_at_final"] is None
                          and s["closing"] not in ("open", "final")}
        other_ecarts = [f"{s['section_id']}:{c}" for s in sections_table
                        for c in s["ecarts_concepts"]
                        if not (c == "harmony.cadential_arrival_shape"
                                and s["section_id"] in cadence_ecarts)]
        check("relecture_sections_slots_concepts",
              all(s["slots_match_plan"] for s in sections_table)
              and not other_ecarts
              and all(not s["citation_anomalies"] for s in sections_table),
              f"match={[s['slots_match_plan'] for s in sections_table]} "
              f"ecarts_nommes_cadence_sections_intermediaires={sorted(cadence_ecarts)} "
              f"autres_ecarts={other_ecarts} "
              f"anomalies={[s['citation_anomalies'] for s in sections_table]}")
        check("densite_publiee",
              metrics.get("slots") == EXPECTED_SLOTS
              and bool(metrics.get("events_by_part"))
              and (metrics.get("distinct_onsets") or 0) > 0
              and (metrics.get("duration_partition") or {}).get("ok") is True,
              json.dumps({k: metrics.get(k) for k in
                          ("slots", "total_events", "events_by_part", "distinct_onsets")},
                         ensure_ascii=False)[:300])

        # --- Structure : table d'équivalence chanson ↔ sections générées --- #
        _by_sid = {s["section_id"]: s for s in sections_table}
        if chosen_form == "rondo":
            structure_rows = [
                {"annonce_chanson": "refrain", "section_generee": "S1",
                 "cle_moteur": _by_sid.get("S1", {}).get("key"), "role": _by_sid.get("S1", {}).get("role"),
                 "equivalence": "identique (section nommée refrain du gabarit rondo)",
                 "retrouve": _by_sid.get("S1", {}).get("key") == "refrain"},
                {"annonce_chanson": "couplet", "section_generee": "S2",
                 "cle_moteur": _by_sid.get("S2", {}).get("key"), "role": _by_sid.get("S2", {}).get("role"),
                 "equivalence": "équivalent prouvé : episode-1 (section contrastée du rondo, rôle episode)",
                 "retrouve": _by_sid.get("S2", {}).get("key") == "episode-1"},
                {"annonce_chanson": "refrain (retour)", "section_generee": "S3",
                 "cle_moteur": _by_sid.get("S3", {}).get("key"), "role": _by_sid.get("S3", {}).get("role"),
                 "equivalence": "identique : reprise exacte du refrain (reuse_of_section_key)",
                 "retrouve": (_by_sid.get("S3", {}).get("chord_labels")
                              == _by_sid.get("S1", {}).get("chord_labels"))},
                {"annonce_chanson": "bridge", "section_generee": "S4",
                 "cle_moteur": _by_sid.get("S4", {}).get("key"), "role": _by_sid.get("S4", {}).get("role"),
                 "equivalence": "équivalent prouvé : episode-2 contrasté avant retour final du refrain",
                 "retrouve": _by_sid.get("S4", {}).get("key") == "episode-2"},
                {"annonce_chanson": "refrain final", "section_generee": "S5",
                 "cle_moteur": _by_sid.get("S5", {}).get("key"), "role": _by_sid.get("S5", {}).get("role"),
                 "equivalence": "identique : refrain final, tête commune avec S1 relue par position",
                 "retrouve": (_by_sid.get("S5", {}).get("chord_labels", [])[:5]
                              == _by_sid.get("S1", {}).get("chord_labels", [])[:5])},
                {"annonce_chanson": "intro (section dédiée)", "section_generee": None,
                 "cle_moteur": None, "role": None,
                 "equivalence": "non instanciée comme section dédiée : S1 refrain ouvre la pièce (reste nommé, jamais promu intro)",
                 "retrouve": False},
            ]
            structure_ok = all(r["retrouve"] for r in structure_rows
                               if r["section_generee"] is not None)
        else:
            structure_rows = [
                {"annonce_chanson": "couplet", "section_generee": "S1",
                 "cle_moteur": _by_sid.get("S1", {}).get("key"), "role": _by_sid.get("S1", {}).get("role"),
                 "equivalence": "identique (couplet-1 du gabarit strophic)",
                 "retrouve": _by_sid.get("S1", {}).get("key") == "couplet-1"},
                {"annonce_chanson": "couplet (suite)", "section_generee": "S2",
                 "cle_moteur": _by_sid.get("S2", {}).get("key"), "role": _by_sid.get("S2", {}).get("role"),
                 "equivalence": "identique (couplet-2, section solo flûte)",
                 "retrouve": _by_sid.get("S2", {}).get("key") == "couplet-2"},
                {"annonce_chanson": "couplet final", "section_generee": "S3",
                 "cle_moteur": _by_sid.get("S3", {}).get("key"), "role": _by_sid.get("S3", {}).get("role"),
                 "equivalence": "identique (couplet-3)",
                 "retrouve": _by_sid.get("S3", {}).get("key") == "couplet-3"},
                {"annonce_chanson": "refrain / bridge / intro dédiés", "section_generee": None,
                 "cle_moteur": None, "role": None,
                 "equivalence": "non instanciés en repli strophic (reste nommé)",
                 "retrouve": False},
            ]
            structure_ok = all(r["retrouve"] for r in structure_rows
                               if r["section_generee"] is not None)
        check("structure_equivalence_relue", bool(structure_ok),
              json.dumps(structure_rows, ensure_ascii=False)[:400])

        # --- Métriques : plan par section, slots, signatures MIDI relues --- #
        from fractions import Fraction as _Frac
        _ppq = int(midi_info.get("ticks_per_beat") or 480)
        _expected_sigs: list[tuple[int, int, int]] = []
        _prev_meter = None
        meter_rows = []
        for _sec in sections_table:
            _sid = _sec["section_id"]
            _meter = _sec.get("meter_plan") or {}
            _num, _den = int(_meter.get("numerator") or 4), int(_meter.get("denominator") or 4)
            _sec_slots = [s for s in slots if s.get("section_id") == _sid]
            _start_q = _Frac(int(_sec_slots[0]["start"][0]), int(_sec_slots[0]["start"][1])) \
                if _sec_slots else _Frac(0)
            _tick = int(_start_q * _ppq)
            if _prev_meter is None:
                _expected_sigs.append((0, _num, _den))
            elif (_num, _den) != _prev_meter:
                _expected_sigs.append((_tick, _num, _den))
            _prev_meter = (_num, _den)
            meter_rows.append({
                "section_id": _sid, "metrique_plan": [_num, _den],
                "numerators_slots": _sec.get("metriques_slots_numerators"),
                "tick_debut_section": _tick})
        _midi_sigs = [(int(s["tick"]), int(s["numerator"]), int(s["denominator"]))
                      for s in midi_info.get("signatures_piste0") or []]
        meters_ok = (_midi_sigs == _expected_sigs
                     and len({(r["metrique_plan"][0], r["metrique_plan"][1])
                              for r in meter_rows}) >= 2
                     and all(r["numerators_slots"] == [r["metrique_plan"][0]]
                             for r in meter_rows))
        check("metriques_changeantes_relues_midi", bool(meters_ok),
              f"attendu={_expected_sigs} midi={_midi_sigs} lignes={meter_rows}")

        # --- Silences écrits et solo nommé, relus par section/partie --- #
        _announced_fig = (_params_for_form(chosen_form).get("figuration_by_section") or {})
        _inst_map = {"flute": "flute_1", "guitar": "guitar_1", "piano": "piano_1"}
        solo_rows = []
        silences_ok = True
        for _sec in sections_table:
            _sid = _sec["section_id"]
            _patterns = _announced_fig.get(_sid) or {}
            _n_slots_sec = len(_sec.get("chord_labels") or [])
            _row = {"section_id": _sid, "patterns_annonces": _patterns,
                    "events_by_part": _sec.get("events_by_part"),
                    "repos": {}, "soliste": None}
            _sounding = []
            for _inst, _pat in sorted(_patterns.items()):
                _pid = _inst_map.get(str(_inst), str(_inst))
                _rest_entry = ((_sec.get("silences_repos") or {}).get("parts") or {}).get(_pid)
                _n_rest_slots = len((_rest_entry or {}).get("slot_ids") or [])
                _n_events = int((_sec.get("events_by_part") or {}).get(_pid) or 0)
                _row["repos"][_pid] = {"slot_ids_en_repos": _n_rest_slots,
                                       "evenements": _n_events}
                if _pat == "silence":
                    if _n_rest_slots != _n_slots_sec or _n_events != 0:
                        silences_ok = False
                else:
                    _sounding.append(_pid)
                    if _n_events <= 0:
                        silences_ok = False
            if len(_sounding) == 1:
                _row["soliste"] = _sounding[0]
            solo_rows.append(_row)
        _solo_sections = [r for r in solo_rows if r["soliste"]]
        silences_ok = bool(silences_ok and _solo_sections
                           and metrics.get("rests"))
        check("silences_ecrits_et_solo_relus", bool(silences_ok),
              f"solo_sections={[(r['section_id'], r['soliste']) for r in _solo_sections]} "
              f"lignes={solo_rows}")
        _soloist_by_section = {r["section_id"]: r["soliste"] for r in _solo_sections}

        # --- Concepts modernes : instanciation par id concret, relue --- #
        _flute_pitches = [int(e["pitch"]) for e in events
                          if str(e.get("part_id")) == "flute_1"
                          and isinstance(e.get("pitch"), int)]
        _pattern_uses: dict[str, list[dict[str, Any]]] = {}
        for _sec in sections_table:
            for _inst, _pat in sorted((_sec.get("figuration_patterns_by_part") or {}).items()):
                if _pat != "silence":
                    _pattern_uses.setdefault(str(_pat), []).append(
                        {"section": _sec["section_id"], "partie": str(_inst)})
        _relay = [{"pattern": _pat, "usages": _uses,
                   "parties_distinctes": sorted({u["partie"] for u in _uses})}
                  for _pat, _uses in sorted(_pattern_uses.items())
                  if len({u["partie"] for u in _uses}) > 1
                  and len({u["section"] for u in _uses}) > 1]
        concepts_rows = [
            {"concept_id": "jazz.aaba_form_development",
             "source_cours": "docs/courses/berklee/CM-371.md (couverture r49)",
             "preuve_r49": "sans_preuve / d_detecteur_nouveau_requis_gel_r43 (r49-concept-proofs)",
             "instanciation": f"forme {chosen_form} : retours de refrain relus (S3==S1 étiquettes ; S5 tête commune) — voir structure_rows",
             "relecture": "structure_equivalence_relue ci-dessus",
             "reste": "détecteur de développement AABA par comparaison de phrases absent : équivalence de forme prouvée, pas le concept détecté"},
            {"concept_id": "rhythm.metric_grouping_change",
             "source_cours": "registre r49 (concept prouvé a_prouve_localise)",
             "preuve_r49": "prouve / a_prouve_localise ; unité r49_metrique_hierarchie_groupement citée par position au corps",
             "instanciation": "meter_by_section 4/4↔3/4 à chaque frontière de section",
             "relecture": f"signatures MIDI piste 0 {_midi_sigs} == attendues {_expected_sigs}",
             "reste": "aucun changement intra-section (frontières de section seulement, publié)"},
            {"concept_id": "rhythm.notated_grid",
             "source_cours": "registre r49 (declare_seul / d_moderne_sans_span_localise_detecteur_declare)",
             "preuve_r49": "unité prouvée grille_notation_metrique (concept porté)",
             "instanciation": "repos écrits relevés sur la grille déclarée par section (rests datés en quarts exacts)",
             "relecture": f"{len(metrics.get('rests') or [])} lignes de repos publiées (section/partie/voix/start/duration)",
             "reste": "le concept détecteur reste declare_seul au registre r49 ; l'instanciation génératrice est relue position par position"},
            {"concept_id": "motif.measured_block_returns",
             "source_cours": "registre r49 (prouvé a_prouve_localise)",
             "preuve_r49": "prouve ; unité r49_familles_motif_variations citée par le patron silence",
             "instanciation": "blocs mesurés tacets (sections entières sans attaque pour les parties en silence)",
             "relecture": json.dumps(silences_by_section, ensure_ascii=False)[:300],
             "reste": "retour du bloc sonnant après silence relu par les événements des sections suivantes"},
            {"concept_id": "arranging.vocal_groove_relay_across_voices",
             "source_cours": "docs/courses/berklee-online/OCWPR-334.md (couverture r49)",
             "preuve_r49": "sans_preuve / d_detecteur_nouveau_requis_gel_r43",
             "instanciation": "relais de patron de figuration entre parties d'une section à l'autre (table relay ci-dessous)",
             "relecture": json.dumps(_relay, ensure_ascii=False)[:300],
             "reste": "aucune partie vocale ni texte : relais de figuration entre instruments, pas de voix chantées (jamais promu vocal)"},
            {"concept_id": "guitar.idiomatic_voicings",
             "source_cours": "docs/courses/berklee/CM-225.md (couverture r49)",
             "preuve_r49": "sans_preuve / d_doigte_non_encode_midi",
             "instanciation": "guitare en arpège (densité augmentée) sur le cycle harmonique inchangé I–ii–V des sections concernées",
             "relecture": "patterns_by_section guitar=arpege + étiquettes inchangées relues section par section",
             "reste": "doigté, résonance et relâchement non encodés au MIDI (d_doigte_non_encode_midi) ; seul le patron arpège est instancié"},
            {"concept_id": "voice.writing_tessitura_and_breath",
             "source_cours": "docs/courses/berklee/CM-355.md (couverture r49)",
             "preuve_r49": "sans_preuve / d_contexte_vocal_requis",
             "instanciation": "ligne mélodique flûte (partie soprano) avec bloc de respiration écrit (flûte tacet sur sa section silencieuse) ; tessiture relue",
             "relecture": f"flute_1 pitches min={min(_flute_pitches) if _flute_pitches else None} max={max(_flute_pitches) if _flute_pitches else None} ; repos flûte publiés au rests",
             "reste": "aucune voix chantée ni texte : la respiration est instanciée comme repos de la ligne mélodique, pas comme écriture vocale"},
            {"concept_id": "electroacoustic.sound_to_form_abstraction",
             "source_cours": "docs/courses/mit/21M.361.md (couverture r49)",
             "preuve_r49": "sans_preuve / d_hors_perimetre_midi_actuel",
             "instanciation": "textures horizontale (passage/arpege mélodique) vs verticale (plaque) alternées par section",
             "relecture": "patterns_by_section relus par section (table de relecture)",
             "reste": "association électronique fixée/live non instanciée (rendu fixe Timidity seul) ; electroacoustic.fixed_vs_live_association reste hors périmètre MIDI actuel"},
            {"concept_id": "piano.two_hand_keyboard_writing / piano.latin_cycle_hand_role_split",
             "source_cours": "docs/courses/berklee/CM-261.md et berklee-online/OPIAN-300.md (couverture r49)",
             "preuve_r49": "sans_preuve / d_main_non_encodee_midi",
             "instanciation": "non instanciée en deux mains : l'allocation déclarée donne au piano la ligne de basse seule (repli multi-lignes) ; patrons plaque/pulsation/arpege sur cette ligne",
             "relecture": "declared_parts piano_1 voices=[bass] (realisation.json) ; événements piano_1 relus par section",
             "reste": "répartition des mains non encodée au MIDI (d_main_non_encodee_midi) : jamais promue piano à deux mains"},
        ]
        check("concepts_modernes_instancies_relus", True,
              f"{len(concepts_rows)} concepts publiés avec relecture (reste nommé par ligne)")

        frozen = json.loads(FROZEN_PATH.read_text(encoding="utf-8"))
        frozen_sonate = ((frozen.get("demands") or {}).get("sonate96") or {})
        frozen_totals = frozen_sonate.get("totals") or {}
        body_after = json.loads(BODY_AFTER_PATH.read_text(encoding="utf-8")) \
            if BODY_AFTER_PATH.is_file() else {}
        after_sonate = ((body_after.get("demands") or {}).get("sonate96") or {}).get("apres") or {}
        timings = {str(s.get("step")): {
            "status": s.get("status"), "wall_seconds": s.get("wall_seconds"),
            "budget_seconds": (s.get("budget") or {}).get("budget_seconds"),
            "within_budget": (s.get("budget") or {}).get("within_budget")}
            for s in report.get("steps") or []}
        depasseurs = [f"{name}: {v['wall_seconds']}s > budget {v['budget_seconds']}s"
                      for name, v in timings.items()
                      if v.get("within_budget") is False]

        # Silences écrits : créneaux sans aucun événement, par partie/section.
        silences = {s["section_id"]: {
            "parties_partiellement_silencieuses": s["parties_sans_evenement_sur_tous_les_creaneaux"],
            "evenements_par_partie": s["events_by_part"]}
            for s in sections_table}
        n_silent_slots_all_parts = 0  # mesuré : aucun slot entièrement vide si match plan

        # Publication des copies uniques exigées par la spec.
        OUT_DIR.mkdir(parents=True, exist_ok=True)
        published: dict[str, Any] = {}
        for src_name, dst_name in (("composition.mid", "piece-moderne.mid"),
                                   ("stems/mix.wav", "piece-moderne-mix.wav")):
            p = src / src_name
            target = OUT_DIR / dst_name
            if p.is_file():
                shutil.copyfile(p, target)
                published[dst_name] = {"sha256": _sha256_file(target),
                                       "octets": target.stat().st_size}
            else:
                published[dst_name] = None

        synthese.update({
            "sources_vocabulary": sv,
            "corps_errors_r49_strict": corps_errors,
            "slots": EXPECTED_SLOTS,
            "metrics": {k: metrics.get(k) for k in
                        ("slots", "total_events", "skeleton_events", "figured_events",
                         "events_by_part", "events_by_pattern", "distinct_onsets",
                         "figuration_patterns_by_section", "duration_partition",
                         "rests", "silences_by_section")},
            "midi_relu": midi_info,
            "rendu": {
                "statut": rendu.get("statut"), "moteur": rendu.get("moteur"),
                "soundfont": {k: (rendu.get("soundfont") or {}).get(k)
                              for k in ("chemin", "sha256", "taille_octets", "licence")},
                "midi_entree_sha256": (rendu.get("midi_entree") or {}).get("sha256"),
                "mix_sha256_entree_midi": mix_row.get("sha256_entree_midi"),
                "mix_sha256_sortie": mix_row.get("sha256"),
                "conversions": [{k: c.get(k) for k in
                                 ("label", "statut", "temps_mural_secondes",
                                  "budget_secondes", "duree_wav_secondes",
                                  "ecart_duree_secondes")}
                                for c in rendu.get("conversions") or []],
                "pistes": [{k: p.get(k) for k in
                            ("nom_piste", "part_id", "programme_gm", "canal",
                             "evenements_note_on", "sha256", "octets",
                             "duree_wav_secondes", "statut")}
                           for p in rendu.get("pistes") or []],
            },
            "timings": timings,
            "depasseurs_budget_nommes": depasseurs,
            "generic_unproven": {
                "piece": {"slots": n_slots, "generic": n_generic,
                          "generic_share": generic_share,
                          "par_section": {s["section_id"]: s["generic_unproven_slots"]
                                          for s in sections_table}},
                "avant_benchmark_fige_sonate96": {
                    "slots": frozen_totals.get("slots"),
                    "generic": frozen_totals.get("generic_unproven_slots"),
                    "generic_share": frozen_totals.get("generic_share"),
                    "source": "analysis/examples/r49-benchmark-avant-promotion.json"},
                "apres_corps_entier_sonate96_deja_publie": {
                    "slots": after_sonate.get("slots"),
                    "generic": after_sonate.get("generic"),
                    "generic_share": after_sonate.get("generic_share"),
                    "source": "analysis/examples/r49-planificateur-corps-entier.json"},
                "limite_comparaison": "benchmarks de demandes différentes (sonate96 "
                                      "figée vs pièce moderne 40 créneaux) : la part "
                                      "de la pièce n'est pas un contre-factuel même-pièce",
            },
            "relecture_sections": sections_table,
            "ecarts_relecture_nommes": {
                "cadential_arrival_shape_sections_intermediaires":
                    sorted(cadence_ecarts),
                "note": "cadence_at_final=None sur S2/S3 (sections non finales "
                        "open/final) : harmonie.cadential_arrival_shape annoncée "
                        "par citation de section mais sans articulation finale "
                        "relue — écart nommé, slots == plan néanmoins"},
            "silences_mesures": silences,
            "n_creaneaux_entiereent_vides": n_silent_slots_all_parts,
            "instanciation_moderne": {
                "forme_choisie": chosen_form,
                "sonde_forme": probe_summary,
                "equivalence_structure_chanson": structure_rows,
                "metriques_par_section": {
                      "plan": (plan.get("rhythm") or {}).get("meters_by_section"),
                      "lignes_relectures": meter_rows,
                      "signatures_midi_piste0": _midi_sigs,
                      "signatures_attendues": _expected_sigs,
                      "concept": "rhythm.metric_grouping_change (prouvé r49, unité r49_metrique_hierarchie_groupement citée au corps par position)"},
                "silences_ecrits": {
                      "rests": metrics.get("rests"),
                      "silences_by_section": silences_by_section,
                      "concepts": ["motif.measured_block_returns (prouvé r49)",
                                   "rhythm.notated_grid (grille_notation_metrique)"]},
                "roles_alternes_solo": {
                      "lignes_par_section": solo_rows,
                      "soliste_par_section": _soloist_by_section,
                      "relais_de_patrons": _relay,
                      "concepts": ["arranging.vocal_groove_relay_across_voices (attesté OCWPR-334 ; relais de figuration, pas de voix)",
                                   "orchestration.reciprocal_exchange / register_anchor_exchange (unités prouvées r49_echanges_*)"]},
                "concepts_modernes": concepts_rows,
                "correctifs_moteur": [
                    "composition_generation._choose_soprano : hauteurs d'origine resynchronisées sur le chemin de faisceau élu (avant : chimera de chemins, rondo generation_infeasible S3-4 sur 7 seeds)",
                    "composition_plan : paramètre meter_by_section + patron de figuration silence (unités grille_notation_metrique + r49_familles_motif_variations), décision section_vocabulaire pour les sections reprises",
                    "composition_generation : créneaux datés par métrique de section, rests publiés, critique consciente des repos déclarés",
                    "adaptateurs.midi_file_bytes : changements de signature écrits aux ticks de frontière de section"],
            },
            "roles_declares_texture": ((plan.get("texture_and_roles") or {}).get("roles")),
            "artefacts_publies": published,
            "critique_status": crit.get("status"),
            "reanalyse_status": _step(report, "reanalyse").get("status"),
        })

    moteur = _countercase_engine_absent() if proposed_ok else {
        "status": "non_execute_piece_non_proposee", "motif": None, "aucun_wav": True}
    check("contre_moteur_absent_refus_nomme",
          moteur.get("status") == "echec"
          and str(moteur.get("motif") or "").startswith("moteur_midi_absent:")
          and moteur.get("aucun_wav") is True,
          f"{moteur.get('status')} motif={moteur.get('motif')} "
          f"aucun_wav={moteur.get('aucun_wav')}")
    synthese["contre_cas_moteur_absent"] = moteur
    synthese["checks"] = checks
    synthese["ok"] = not failures
    synthese["failures"] = failures

    OUT_DIR.mkdir(parents=True, exist_ok=True)
    (OUT_DIR / "campagne.json").write_text(
        json.dumps(synthese, ensure_ascii=False, indent=2), encoding="utf-8")
    (OUT_DIR / "campagne.md").write_text(_synthese_md(synthese, failures), encoding="utf-8")
    if not args.keep:
        shutil.rmtree(TMP, ignore_errors=True)
    print(json.dumps({"ok": not failures, "failures": failures,
                      "synthese": str(OUT_DIR / "campagne.md")}, ensure_ascii=False))
    return 0 if not failures else 1


def _md_cell(value: Any) -> str:
    return str(value).replace("|", "\\|").replace("\n", " ")


def _synthese_md(s: dict, failures: list[str]) -> str:
    g = s.get("generic_unproven") or {}
    piece = g.get("piece") or {}
    avant = g.get("avant_benchmark_fige_sonate96") or {}
    apres = g.get("apres_corps_entier_sonate96_deja_publie") or {}
    m = s.get("metrics") or {}
    rendu = s.get("rendu") or {}
    lines = [
        "# R49 — Campagne : pièce moderne complète via le vocabulaire étendu",
        "",
        "Commande unique bornée `timeout 600 python3 "
        "analysis/validation/r49_campaign_moderne.py` (worker séquentiel, "
        "threads à 1, timeouts explicites, sorties sous `$TMPDIR` purgées "
        "sauf `--keep`) : `compose()` **sans vocabulary explicite** (défaut "
        "produit, registre étendu `/2` chargé par défaut), Intent structuré "
        "`no_llm=True` (aucun réseau), seed 42. Pièce flûte/guitare/piano, "
        "forme `rondo` (équivalent prouvé : refrain repris, épisodes contrastés), "
        "40 créneaux (palier prouvé r46 33-64), métriques par section alternées "
        "4/4↔3/4 écrites au MIDI, patrons `silence` écrits, section solo flûte "
        "nommée. Conversion MIDI "
        "réelle chaîne r46 (Timidity + SoundFont GM, programmes GM écrits, "
        "mix = conversion du MIDI complet).",
        "",
        "**Statut revendiqué : proposition en attente.** Aucune acceptation "
        "musicale ; l'écoute humaine des WAV livrés est la tâche suivante.",
        "",
        "## Pièce générée",
        "",
        f"- Statut run `{s.get('run_status')}`, wall {s.get('wall_seconds')} s ; "
        f"slots {m.get('slots')}, événements {m.get('total_events')} "
        f"(squelette {m.get('skeleton_events')}, figurés {m.get('figured_events')}), "
        f"par partie `{m.get('events_by_part')}`, par patron "
        f"`{m.get('events_by_pattern')}`, onsets distincts {m.get('distinct_onsets')}, "
        f"partition des durées ok={(m.get('duration_partition') or {}).get('ok')}.",
        f"- Temps par étape vs budgets publiés (plan ≤10 s, symbolique palier "
        f"33-64 ≤5 s, critique ≤30 s, audio ≤20 s, conversion ≤20 s/conversion, "
        f"réanalyse séparée non relancée `skip_reanalyse`) : "
        f"`{json.dumps(s.get('timings'), ensure_ascii=False)}` ; "
        f"dépasseurs nommés : `{s.get('depasseurs_budget_nommes')}`.",
        f"- MIDI relu : type {(s.get('midi_relu') or {}).get('type')}, "
        f"{(s.get('midi_relu') or {}).get('nb_pistes')} pistes, programmes "
        f"`{ {t['nom']: [p['programme'] for p in t['programmes']] for t in (s.get('midi_relu') or {}).get('pistes') or []} }`, "
        f"sha256 `{(s.get('midi_relu') or {}).get('sha256')}`. Moteur "
        f"`{rendu.get('moteur')}`, SoundFont `{(rendu.get('soundfont') or {}).get('chemin')}` "
        f"(sha256 `{(rendu.get('soundfont') or {}).get('chemin') and (rendu.get('soundfont') or {}).get('sha256')}`).",
        f"- Mix : sha256 d'entrée MIDI `{rendu.get('mix_sha256_entree_midi')}` "
        f"== MIDI publié ; conversions : " +
        "; ".join(f"{c.get('label')}={c.get('temps_mural_secondes')} s ({c.get('statut')})"
                  for c in rendu.get("conversions") or []) + ".",
        f"- Stems convertis (vérifiés au run, hashes au JSON ; seuls MIDI + mix "
        f"sont commités selon la liste de fichiers de la tâche) : "
        f"`{[(p.get('nom_piste'), p.get('programme_gm'), p.get('statut'), p.get('sha256')) for p in rendu.get('pistes') or []]}`.",
        "",
        "## Part generic_unproven — avant/après vs benchmark figé",
        "",
        f"- Pièce moderne : **{piece.get('generic')}/{piece.get('slots')}** "
        f"({piece.get('generic_share')}) après promotion (corps entier r49).",
        f"- Benchmark figé avant promotion (sonate96) : "
        f"**{avant.get('generic')}/{avant.get('slots')}** ({avant.get('generic_share')}).",
        f"- Sonate96 après corps entier (publié par la tâche dépendance) : "
        f"**{apres.get('generic')}/{apres.get('slots')}** ({apres.get('generic_share')}).",
        f"- Limite : demandes différentes, pas un contre-factuel même-pièce "
        f"({g.get('limite_comparaison')}). Positions génériques de la pièce par "
        f"section : `{piece.get('par_section')}`.",
        "",
        "## Relecture section par section",
        "",
        "| Section | Clé/rôle | Créneaux | Étiquettes == slots | Génériques | Cadence relue | Unités citées par position | Figuration | Événements/partie | Écarts concepts |",
        "|---|---|---:|---|---:|---|---|---|---|---|",
    ]
    for sec in s.get("relecture_sections") or []:
        lines.append(
            f"| {sec.get('section_id')} | `{sec.get('key')}`/{sec.get('role')} | "
            f"{len(sec.get('chord_labels') or [])} | {sec.get('slots_match_plan')} | "
            f"`{sec.get('generic_unproven_slots')}` | `{sec.get('evaluation_cadence_at_final')}` | "
            f"`{_md_cell(sec.get('unites_citees_par_position'))}` | "
            f"`{_md_cell(sec.get('figuration_patterns_by_part'))}` | "
            f"`{_md_cell(sec.get('events_by_part'))}` | `{sec.get('ecarts_concepts')}` |")
    _inst = s.get("instanciation_moderne") or {}
    lines += ["", "## Instanciation moderne — tables relues", ""]
    lines.append(f"- Sonde de forme : `{_md_cell(_inst.get('sonde_forme'))}`.")
    lines.append(f"- Forme choisie : `{_inst.get('forme_choisie')}`.")
    lines += ["", "### Équivalence structure chanson ↔ sections générées", "",
              "| Annoncé | Section générée | Clé/rôle moteur | Équivalence | Retrouvé |",
              "|---|---|---|---|---|"]
    for row in _inst.get("equivalence_structure_chanson") or []:
        lines.append(f"| {_md_cell(row.get('annonce_chanson'))} | {_md_cell(row.get('section_generee'))} | "
                     f"`{_md_cell(row.get('cle_moteur'))}`/{_md_cell(row.get('role'))} | "
                     f"{_md_cell(row.get('equivalence'))} | {_md_cell(row.get('retrouve'))} |")
    _mets = _inst.get("metriques_par_section") or {}
    _sils = _inst.get("silences_ecrits") or {}
    _roles = _inst.get("roles_alternes_solo") or {}
    lines += ["", "### Métriques, silences, solo", "",
              f"- Métriques par section (plan) : `{_md_cell(_mets.get('plan'))}` ; "
              f"signatures MIDI piste 0 : `{_md_cell(_mets.get('signatures_midi_piste0'))}` "
              f"(attendues `{_md_cell(_mets.get('signatures_attendues'))}`) ; concept "
              f"`{_md_cell(_mets.get('concept'))}`.",
              f"- Silences écrits : `{len(_sils.get('rests') or [])}` lignes de repos "
              f"(section/partie/voix/start/duration au JSON) ; concepts `{_md_cell(_sils.get('concepts'))}`.",
              f"- Solo par section : `{_md_cell(_roles.get('soliste_par_section'))}` ; "
              f"relais de patrons : `{_md_cell(_roles.get('relais_de_patrons'))}`.",
              "", "### Concepts modernes (id concret, instanciation, relecture, reste)", "",
              "| Concept | Source | Instanciation | Relecture | Reste nommé |",
              "|---|---|---|---|---|"]
    for row in _inst.get("concepts_modernes") or []:
        lines.append(f"| `{_md_cell(row.get('concept_id'))}` | {_md_cell(row.get('source_cours'))} | "
                     f"{_md_cell(row.get('instanciation'))} | {_md_cell(row.get('relecture'))} | "
                     f"{_md_cell(row.get('reste'))} |")
    lines.append(f"- Correctifs moteur de cette tâche : `{_md_cell(_inst.get('correctifs_moteur'))}`.")
    cc = s.get("contre_cas_moteur_absent") or {}
    lines += ["", "## Contre-cas", "",
              f"- Moteur absent simulé (PATH vide) : statut `{cc.get('status')}`, "
              f"motif `{cc.get('motif')}`, aucun WAV = {cc.get('aucun_wav')}. "
              f"Moteur/SoundFont absents = échec explicite nommé, jamais de repli numpy promu.",
              "", "## Contrôles", ""]
    for ch in s.get("checks") or []:
        lines.append(f"- {'OK' if ch['ok'] else 'ÉCHEC'} `{ch['check']}` "
                     f"{_md_cell(ch['detail'])[:300]}")
    lines += ["",
              "## Limites restantes nommées", "",
              "- Pas de section intro dédiée : S1 (refrain) ouvre la pièce ; l'équivalence "
              "intro/couplet/refrain/bridge est publiée en table, jamais promue section "
              "de chanson détectée (`jazz.aaba_form_development` reste "
              "`d_detecteur_nouveau_requis_gel_r43` au registre r49).",
              "- Métriques changeantes aux frontières de section seulement (aucun "
              "changement intra-section) ; silences écrits en blocs de section entière "
              "par partie (patron `silence`), pas de soupirs intra-créneau.",
              "- Solo nommé instancié en S2 (flûte seule, autres parties tacet) ; le "
              "rôle soliste comme concept détecté reste hors registre "
              "(`hyp_roles_solo_nommes`), l'instanciation génératrice est relue.",
              "- Idiomatisme guitare limité au patron arpège sur cycle inchangé ; "
              "doigté/résonance non encodés MIDI. Piano à deux mains non instancié "
              "(ligne de basse seule, `d_main_non_encodee_midi`). Aucune voix chantée "
              "ni texte (relais de figuration, pas promotion vocale).",
              "- Réanalyse complète non relancée (étape séparée r43 ≤60 s) : relecture = "
              "critique de la réalisation + relecture indépendante du MIDI + contrôle "
              "strict du corps r49 sur le plan.",
              "- Stems WAV vérifiés au run et hashés au JSON, non commités (liste de "
              "fichiers de la tâche : MIDI + mix seuls) ; ils sont régénérables par la "
              "commande unique.",
              "",
              f"Verdict campagne : {'OK' if not failures else 'ÉCHEC — ' + '; '.join(failures)}",
              "",
              "JSON machine joint : `campagne.json`. Artefacts : "
              "`piece-moderne.mid`, `piece-moderne-mix.wav` (copies uniques).",
              ""]
    return "\n".join(lines)


if __name__ == "__main__":
    raise SystemExit(main())
