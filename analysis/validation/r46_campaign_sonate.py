"""R46 — Campagne bornée de rejeu : sonate violon-piano, trio, pièce vocale.

Commande unique bornée et chronométrée (patron ``r44_*``/``r45_*``/
``r46_longueur_budgets``/``r47_replay_sections``) pilotant
``composition_product.compose()`` en chemin structuré (Intent validé champ
par champ, ``no_llm=True`` : aucun réseau ; tout temps LLM éventuel serait
publié séparément) :

1. sonate violon+piano (forme ``sonata``, 96 créneaux au palier prouvé
   65-120 créneaux de ``r46-longueur-plan-sonate-budgets``, trait
   ``modulation`` exigé, figuration déclarée par section) ;
2. trio violon/violoncelle/piano (forme ``ternary``, 36 créneaux) ;
3. pièce vocale à voix déclarées (``voice_*``, forme ``binary``,
   16 créneaux) ;
4. contre-cas bornés : moteur MIDI absent simulé (sous-processus à PATH
   vide sur le MIDI de la sonate) → échec nommé, aucun WAV promu ; plan
   de 123 créneaux > palier prouvé 120 → refus nommé ; instrument sans
   programme GM (partie déclarée explicite ``theremin``) → refus nommé
   au rapport MIDI, aucun WAV promu.

Chaque création réussie publie dans ``analysis/examples/r46-<piece>/`` :
plan sérialisé, ``composition.mid`` relu (programmes GM par piste),
``composition.musicxml``, stems WAV par partie, ``mix.wav`` converti du
MIDI complet, et ``run-report.json`` (copie unique du rapport du run,
temps par étape vs budgets publiés : symbolique par palier, plan ≤10 s,
critique ≤30 s, réanalyse ≤60 s séparée, audio ≤20 s — conversion MIDI
bornée à 20 s par conversion —, LLM séparé si applicable) avec comptes
de densité (créneaux, événements par partie, onsets distincts).

Chaque création publie en outre sa table d'instanciation section par
section (mécanisme de rejeu r47 relu contre les plans) : section →
unités du vocabulaire instanciées (citations ``concept_id`` +
``evidence_ref``) → relations horizontale/verticale relues (cadences,
partition de figuration, critique) → preuves → zones ``generic_unproven``
ou hypothèse nommées. Un concept annoncé non retrouvé à la relecture est
publié comme écart, jamais maquillé. Le garde-fou ``r47_plan_guard``
est rejoué sur chaque plan publié.

Un seul run lourd à la fois (worker séquentiel par création), enveloppe
RAM/CPU bornée (threads à 1), timeouts explicites par étape/conversion,
sorties bornées sous l'espace temporaire imposé (``$TMPDIR``) puis
copies uniques commitées dans le dépôt (aucun double), aucun scan
récursif hors des dossiers de run et des dossiers de publication nommés.
Synthèse ``analysis/examples/r46-campagne-sonate.md`` : succès complets,
échecs explicites et motifs, limites restantes nommées. La campagne
livre les artefacts et s'arrête : l'acceptation musicale est l'écoute
humaine de la tâche suivante.

Usage : python3 analysis/validation/r46_campaign_sonate.py [--keep]
"""
from __future__ import annotations

import argparse
import hashlib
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
TMP_ROOT = Path(os.environ.get(
    "TMPDIR", "/mnt/new-home/leon-linux/home/leon/projects/devagent/data/tmp"))
TMP = TMP_ROOT / "r46-campagne-sonate"
OUT_EXAMPLES = ANALYSIS / "examples"
VOCAB_PATH = ANALYSIS / "knowledge" / "composition_vocabulary.json"

SEED = 42
#: Budgets publiés (composition_product / rendering) — jamais inventés ici.
CONVERSION_BUDGET_SECONDS = 20.0  # rendering.CONVERSION_TIMEOUT_SECONDS, par conversion
AUDIO_BUDGET_SECONDS = 20.0       # composition_product.AUDIO_BUDGET_SECONDS
REANALYSE_BUDGET_SECONDS = 60.0   # composition_product.MAX_WALL_SECONDS (chantier 43)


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


def _intent(form: str, bars: int, instrumentation: list[str],
            traits: list[str], tonic: str = "G", mode: str = "major") -> dict:
    return {
        "schema_version": "1.0",
        "style_frame": "campagne r46, cadence finale authentique",
        "form": form, "instrumentation": instrumentation,
        "duration": {"target_seconds": 240, "bars": bars},
        "tonality": {"tonic": tonic, "mode": mode},
        "desired_motifs_traits": traits, "constraints": [],
        "acceptance_criteria": ["cadence finale authentique relue sans écart"],
    }


#: Configs des trois créations nominales. La figuration est déclarée par
#: section (section_id S1..Sn) et résolue en unités prouvées r47 par le
#: planificateur ; tout patron sans preuve serait refusé nommément.
CREATIONS: dict[str, dict[str, Any]] = {
    "sonate": {
        "label": "Sonate violon-piano",
        "dir": "r46-sonate-violon-piano",
        "prefix": "sonate-violon-piano",
        "intent": _intent("sonata", 96, ["violin", "piano"],
                          ["modulation", "cadence_authentique"]),
        "plan_parameters": {
            "bars_per_chord": 1,
            "figuration_by_section": {
                "S1": {"violin": "arpege", "piano": "plaque"},
                "S2": {"violin": "passage", "piano": "pulsation"},
                "S3": {"violin": "arpege", "piano": "arpege"},
            },
        },
        "parts_data": None,
        "expected_slots": 96,
        "expected_programs": {"violin_1": 40, "piano_1": 0},
    },
    "trio": {
        "label": "Trio violon/violoncelle/piano",
        "dir": "r46-trio",
        "prefix": "trio",
        "intent": _intent("ternary", 36, ["violin", "cello", "piano"],
                          ["cadence_authentique"], tonic="C"),
        "plan_parameters": {
            "bars_per_chord": 1,
            "figuration_by_section": {
                "S1": {"violin": "none", "cello": "none", "piano": "plaque"},
                "S2": {"violin": "passage", "cello": "none", "piano": "pulsation"},
                "S3": {"violin": "arpege", "cello": "none", "piano": "arpege"},
            },
        },
        "parts_data": None,
        "expected_slots": 36,
        "expected_programs": {"violin_1": 40, "cello_1": 42, "piano_1": 0},
    },
    "vocale": {
        "label": "Pièce vocale (voix déclarées)",
        "dir": "r46-piece-vocale",
        "prefix": "piece-vocale",
        "intent": _intent("binary", 16,
                          ["voice_soprano", "voice_alto", "voice_tenor", "voice_bass"],
                          ["cadence_authentique"], tonic="C"),
        "plan_parameters": {"bars_per_chord": 1},
        "parts_data": None,
        "expected_slots": 16,
        "expected_programs": {"voice_soprano_1": 52, "voice_alto_1": 52,
                              "voice_tenor_1": 52, "voice_bass_1": 52},
    },
}


def _worker(case: str) -> dict:
    from anamu.composition_product import compose

    out_dir = TMP / case
    if case in CREATIONS:
        cfg = CREATIONS[case]
        report = compose(intent_data=cfg["intent"], no_llm=True, seed=SEED,
                         out_dir=out_dir, parts_data=cfg["parts_data"],
                         plan_parameters=cfg["plan_parameters"],
                         skip_reanalyse=True)
    elif case == "depasse_palier":
        intent = _intent("sonata", 123, ["violin", "piano"],
                         ["modulation", "cadence_authentique"])
        report = compose(intent_data=intent, no_llm=True, seed=SEED,
                         out_dir=out_dir,
                         plan_parameters={"bars_per_chord": 1},
                         skip_reanalyse=True)
    elif case == "sans_programme_gm":
        parts = {"parts": [{"part_id": "x1", "instrument_key": "theremin",
                            "voices": ["soprano", "alto", "tenor", "bass"]}]}
        intent = _intent("binary", 12, ["violin", "piano"],
                         ["cadence_authentique"], tonic="C")
        report = compose(intent_data=intent, no_llm=True, seed=SEED,
                         out_dir=out_dir, parts_data=parts,
                         plan_parameters={"bars_per_chord": 1},
                         skip_reanalyse=True)
    else:
        raise SystemExit(f"cas inconnu: {case}")
    return {"case": case, "status": report.get("status"),
            "error": report.get("error"), "out_dir": str(out_dir)}


TIMEOUTS = {"sonate": 600.0, "trio": 300.0, "vocale": 300.0,
            "depasse_palier": 180.0, "sans_programme_gm": 300.0}


def _run_case(case: str) -> dict:
    out_dir = TMP / case
    shutil.rmtree(out_dir, ignore_errors=True)
    t0 = time.monotonic()
    try:
        proc = subprocess.run(
            [sys.executable, "-u", str(HERE), "--worker", case],
            env=_env(), cwd=str(REPO), capture_output=True, text=True,
            timeout=TIMEOUTS[case])
        wall = round(time.monotonic() - t0, 3)
        payload = None
        for line in (proc.stdout or "").splitlines():
            line = line.strip()
            if line.startswith('{"r46camp":'):
                try:
                    payload = json.loads(line)["r46camp"]
                except ValueError:
                    payload = None
        report_path = out_dir / "run-report.json"
        report = json.loads(report_path.read_text(encoding="utf-8")) \
            if report_path.is_file() else {}
        plan_path = out_dir / "plan.json"
        plan = json.loads(plan_path.read_text(encoding="utf-8")) \
            if plan_path.is_file() else {}
        return {"case": case, "exit_code": proc.returncode,
                "worker_ok": payload is not None, "wall_seconds": wall,
                "timeout_seconds": TIMEOUTS[case],
                "stderr_tail": (proc.stderr or "")[-800:],
                "report": report, "plan": plan,
                "midi_present": (out_dir / "composition.mid").is_file(),
                "wav_present": bool(list(out_dir.rglob("*.wav")))
                if out_dir.is_dir() else False}
    except subprocess.TimeoutExpired:
        return {"case": case, "exit_code": None, "worker_ok": False,
                "wall_seconds": round(time.monotonic() - t0, 3),
                "timeout_seconds": TIMEOUTS[case], "report": {}, "plan": {},
                "midi_present": (out_dir / "composition.mid").is_file(),
                "wav_present": bool(list(out_dir.rglob("*.wav")))
                if out_dir.is_dir() else False}


def _step(report: dict, name: str) -> dict:
    return next((s for s in report.get("steps") or [] if s.get("step") == name), {})


def _read_midi_programs(midi_path: Path) -> dict[str, Any]:
    """Relecture indépendante du MIDI publié : programmes/canal par piste."""
    import mido

    mf = mido.MidiFile(str(midi_path))
    tracks: list[dict[str, Any]] = []
    for idx, track in enumerate(mf.tracks):
        name, programs, notes = None, [], 0
        for msg in track:
            if msg.type == "track_name":
                name = msg.name
            elif msg.type == "program_change":
                programs.append({"canal": msg.channel, "programme": msg.program})
            elif msg.type == "note_on" and msg.velocity > 0:
                notes += 1
        tracks.append({"index": idx, "nom": name, "programmes": programs,
                       "note_on": notes})
    return {"type": mf.type, "nb_pistes": len(mf.tracks),
            "pistes": tracks,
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
        # Les citations du plan portent aussi des concepts de transformations.
        trans_concepts = [t.get("concept_id") for t in
                          unit.get("transformations_attestees") or []]
        if concept not in trans_concepts:
            return False
    for proof in unit.get("preuves") or []:
        if (proof.get("concept_id") == concept and proof.get("path") == ref.get("path")
                and proof.get("line") == ref.get("line")):
            return True
    for trans in unit.get("transformations_attestees") or []:
        tref = trans.get("evidence_ref") or {}
        if (trans.get("concept_id") == concept and tref.get("path") == ref.get("path")
                and tref.get("line") == ref.get("line")):
            return True
    return False


#: Concepts du vocabulaire r47 dont la relecture par la critique/slots est
#: attendue (même mécanisme que r47_replay_sections._readback_section).
def _readback_section(section: dict, slots: list[dict]) -> dict:
    labels = [str(x) for x in section.get("chord_labels") or []]
    sec_slots = [s for s in slots if s.get("section_id") == section.get("section_id")]
    obtained = [str(s.get("chord_label")) for s in sec_slots]
    evaluation = section.get("evaluation") or {}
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
            if evaluation.get("cadence_at_final"):
                how += f", cadence relue {evaluation.get('cadence_at_final')!r}"
        else:
            found = obtained == labels
            how = "accords relus identiques au plan (critique)"
        readback[concept] = {"status": "retrouve" if found else "ecart", "how": how}
    # Zones : unités annoncées par section (vocabulary_unit_details) non
    # relues par la critique sur les slots = écart nommé, jamais maquillé.
    unit_details = section.get("vocabulary_unit_details") or []
    unit_readback: dict[str, dict] = {}
    for entry in unit_details:
        uid = str(entry.get("unit_id") or "")
        if not uid:
            continue
        unit_readback[uid] = {
            "status": "annonce_sans_relecture_critique",
            "niveau": entry.get("niveau"),
            "citations": len(entry.get("citations") or []),
            "concepts": sorted({str(c.get("concept_id")) for c in
                                 entry.get("citations") or [] if c.get("concept_id")}),
        }
    hypothese_units = sorted({str(e.get("unit_id")) for e in unit_details
                              if str(e.get("status") or "") not in ("prouve", "", "None")})
    return {
        "section_id": section.get("section_id"), "key": section.get("key"),
        "role": section.get("role"), "bars": section.get("bars"),
        "closing": section.get("closing"),
        "chord_labels": labels, "obtained_labels": obtained,
        "slots_match_plan": obtained == labels,
        "vocabulary_units": section.get("vocabulary_units") or [],
        "vocabulary_unit_details": unit_readback,
        "generic_unproven_slots": section.get("generic_unproven_slots") or [],
        "chord_label_fill": section.get("chord_label_fill"),
        "label_origins": section.get("label_origins") or [],
        "figuration": section.get("figuration") or {},
        "evaluation_cadence_at_final": evaluation.get("cadence_at_final"),
        "evaluation_cadences": evaluation.get("cadences") or [],
        "evaluation_evaluator": evaluation.get("evaluator"),
        "readback": readback,
        "ecarts": [c for c, r in readback.items() if r["status"] == "ecart"],
        "hypothese_units": hypothese_units,
    }


def _timings_summary(report: dict) -> dict[str, Any]:
    rows: dict[str, Any] = {}
    for s in report.get("steps") or []:
        budget = s.get("budget") or {}
        rows[str(s.get("step"))] = {
            "status": s.get("status"), "wall_seconds": s.get("wall_seconds"),
            "budget_seconds": budget.get("budget_seconds"),
            "budget_status": budget.get("budget_status"),
            "within_budget": budget.get("within_budget"),
        }
    return rows


def _publish_creation(case: str, result: dict, cfg: dict) -> dict:
    """Copie unique des artefacts du run TMP vers examples/r46-<piece>/."""
    from anamu.composition_product import _symbolic_budget

    src = TMP / case
    dest = OUT_EXAMPLES / cfg["dir"]
    shutil.rmtree(dest, ignore_errors=True)
    dest.mkdir(parents=True, exist_ok=True)
    prefix = cfg["prefix"]

    def copy_one(src_name: str, dst_name: str) -> Optional[dict]:
        p = src / src_name
        if not p.is_file():
            return None
        target = dest / dst_name
        shutil.copyfile(p, target)
        return {"fichier": dst_name, "sha256": _sha256_file(target),
                "octets": target.stat().st_size}

    midi_info = _read_midi_programs(src / "composition.mid")
    rendu = json.loads((src / "rapport-rendu.json").read_text(encoding="utf-8")) \
        if (src / "rapport-rendu.json").is_file() else {}
    plan = result.get("plan") or {}
    report = result.get("report") or {}
    realisation = json.loads((src / "realisation.json").read_text(encoding="utf-8")) \
        if (src / "realisation.json").is_file() else {}
    slots = realisation.get("slots") or []
    metrics = realisation.get("metrics") or {}
    sections_table = [_readback_section(s, slots) for s in plan.get("sections") or []]
    ecarts = [f"{s['section_id']}:{c}" for s in sections_table for c in s["ecarts"]]
    chain = ((plan.get("harmonic_trajectory") or {}).get("dominant_chain") or {})
    vocab = _vocab_index()
    vocab_anomalies: list[str] = []
    for sec in plan.get("sections") or []:
        for entry in sec.get("vocabulary_unit_details") or []:
            unit = vocab.get(str(entry.get("unit_id")))
            if unit is None:
                vocab_anomalies.append(f"{sec.get('section_id')}:unite_inconnue={entry.get('unit_id')}")
                continue
            for cit in entry.get("citations") or []:
                if not _citation_ok(unit, cit):
                    vocab_anomalies.append(
                        f"{sec.get('section_id')}:{entry.get('unit_id')}:{cit.get('concept_id')}")
        for cit in sec.get("vocabulary_citations") or []:
            unit = vocab.get(str(cit.get("unit_id")))
            if unit is None or not _citation_ok(unit, cit):
                vocab_anomalies.append(
                    f"{sec.get('section_id')}:citation={cit.get('unit_id')}:{cit.get('concept_id')}")

    published: dict[str, Any] = {}
    published["plan"] = copy_one("plan.json", f"{prefix}-plan.json")
    published["midi"] = copy_one("composition.mid", f"{prefix}.mid")
    published["musicxml"] = copy_one("composition.musicxml", f"{prefix}.musicxml")
    stems_info: dict[str, Any] = {}
    for row in rendu.get("pistes") or []:
        pid = str(row.get("part_id") or row.get("nom_piste") or "")
        wav_name = str(row.get("fichier") or "")
        if row.get("statut") != "converti" or not wav_name:
            continue
        src_wav = Path(wav_name)
        if not src_wav.is_file():
            src_wav = src / "stems" / f"{pid}.wav"
        suffix = "_violin" if pid.startswith("violin") else \
            "_piano" if pid.startswith("piano") else f"_{pid}"
        src_rel = f"stems/{pid}.wav"
        if src_wav.is_file() and src_wav.is_relative_to(src):
            src_rel = str(src_wav.relative_to(src))
        entry = copy_one(src_rel, f"{prefix}{suffix}.wav")
        stems_info[pid] = entry
    mix_row = rendu.get("mix") or {}
    published["mix"] = copy_one("stems/mix.wav", f"{prefix}-mix.wav")

    run_report = {
        "task": "r46-campagne-sonate-trio-vocal",
        "case": case, "label": cfg["label"], "seed": SEED,
        "generated_by": "analysis/validation/r46_campaign_sonate.py",
        "status_claimed": "proposed — aucune acceptation musicale revendiquée (écoute humaine = tâche suivante)",
        "commande": f"python3 analysis/validation/r46_campaign_sonate.py (worker {case}, timeout {TIMEOUTS[case]:g} s)",
        "run_status": report.get("status"), "run_error": report.get("error"),
        "wall_seconds": result.get("wall_seconds"),
        "timings": _timings_summary(report),
        "time_budgets_publies": report.get("time_budgets") or {},
        "budgets": {
            "symbolic_seconds_palier": _symbolic_budget(cfg["expected_slots"]),
            "plan_seconds": 10.0, "critique_seconds": 30.0,
            "reanalyse_seconds_separee": REANALYSE_BUDGET_SECONDS,
            "audio_seconds": AUDIO_BUDGET_SECONDS,
            "conversion_midi_par_conversion_seconds": CONVERSION_BUDGET_SECONDS,
            "llm_separe": "no_llm=True (Intent structuré) : aucun appel réseau ; "
                          "timeout LLM publié 30 s/120 s hors symbolique si configuré",
        },
        "slots": cfg["expected_slots"],
        "metrics": {k: metrics.get(k) for k in
                    ("slots", "total_events", "skeleton_events", "figured_events",
                     "events_by_part", "events_by_pattern", "distinct_onsets",
                     "figuration_patterns_by_section", "duration_partition")},
        "midi_relu": midi_info,
        "rendu": {
            "statut": rendu.get("statut"), "moteur": rendu.get("moteur"),
            "moteur_detail": rendu.get("moteur_detail"),
            "soundfont": rendu.get("soundfont"),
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
        "modulation": chain,
        "critique_status": _step(report, "critique").get("status"),
        "reanalyse_status": _step(report, "reanalyse").get("status"),
        "instanciation": {
            "sections": sections_table,
            "ecarts": ecarts,
            "vocabulary_anomalies": vocab_anomalies,
            "motifs": plan.get("motifs_and_transformations") or [],
            "limits_plan": plan.get("limits") or [],
        },
        "artefacts_publies": published,
        "stems_publies": stems_info,
    }
    (dest / "run-report.json").write_text(
        json.dumps(run_report, ensure_ascii=False, indent=2), encoding="utf-8")
    return run_report


def _countercase_engine_absent(sonate_result: dict) -> dict:
    """Moteur absent simulé : render_midi_stems sous PATH vide (sous-processus)."""
    midi_path = TMP / "sonate" / "composition.mid"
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
                "motif": None, "aucun_wav": not list(out_dir.rglob("*.wav"))
                if out_dir.exists() else True}
    rep = json.loads(result_path.read_text(encoding="utf-8")) \
        if result_path.is_file() else {}
    return {"status": rep.get("statut"), "motif": rep.get("motif_echec"),
            "wall_seconds": round(time.monotonic() - t0, 3),
            "exit_code": rc, "stderr_tail": stderr,
            "aucun_wav": not list(out_dir.rglob("*.wav")) if out_dir.exists() else True,
            "mix_statut": (rep.get("mix") or {}).get("statut")}


def _plan_guard_on_published(plan_path: Path) -> dict:
    try:
        proc = subprocess.run(
            [sys.executable, "-u", str(ANALYSIS / "validation" / "r47_plan_guard.py"),
             "--plan", str(plan_path)],
            env=_env(), cwd=str(REPO), capture_output=True, text=True, timeout=180)
        return {"exit_code": proc.returncode,
                "stdout_tail": (proc.stdout or "")[-1200:],
                "stderr_tail": (proc.stderr or "")[-400:],
                "ok": proc.returncode == 0}
    except subprocess.TimeoutExpired:
        return {"exit_code": None, "ok": False, "stdout_tail": "timeout 180 s",
                "stderr_tail": ""}


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--keep", action="store_true",
                    help="conserver les sorties sous $TMPDIR/r46-campagne-sonate")
    ap.add_argument("--worker", nargs="+")
    args = ap.parse_args()
    if args.worker:
        print(json.dumps({"r46camp": _worker(args.worker[0])}, ensure_ascii=False),
              flush=True)
        return 0

    from anamu.composition_product import (
        SYMBOLIC_BUDGET_SECONDS, SYMBOLIC_MAX_SLOTS, TIME_BUDGETS_VERSION,
        _symbolic_budget, _time_budgets_public)

    TMP.mkdir(parents=True, exist_ok=True)
    failures: list[str] = []
    checks: list[dict] = []

    def check(name: str, ok: bool, detail: str = "") -> None:
        checks.append({"check": name, "ok": bool(ok), "detail": detail})
        if not ok:
            failures.append(f"{name}: {detail}")

    check("budgets_publies_v2", TIME_BUDGETS_VERSION == "anamu.composition-time-budgets/2"
          and SYMBOLIC_MAX_SLOTS == 120
          and _symbolic_budget(96) == 16.0 and _symbolic_budget(36) == 5.0
          and _symbolic_budget(16) == 2.0 and _symbolic_budget(123) is None,
          json.dumps(_time_budgets_public(96).get("symbolic"), ensure_ascii=False)[:300])

    results: dict[str, dict] = {}
    reports: dict[str, Any] = {}
    for case in ("sonate", "trio", "vocale"):
        cfg = CREATIONS[case]
        results[case] = _run_case(case)
        report = results[case].get("report") or {}
        sym = _step(report, "symbolic")
        aud = _step(report, "audio")
        crit = _step(report, "critique")
        ok = (results[case].get("worker_ok")
              and report.get("status") == "proposed"
              and sym.get("status") == "ok"
              and (sym.get("budget") or {}).get("within_budget") is True
              and sym.get("slots") == cfg["expected_slots"]
              and crit.get("status") == "ok"
              and aud.get("status") == "ok"
              and results[case].get("midi_present") is True)
        check(f"{case}_proposed_dans_budgets", bool(ok),
              f"status={report.get('status')} sym={sym.get('status')} "
              f"budget={sym.get('budget')} critique={crit.get('status')} "
              f"audio={aud.get('status')} err={report.get('error')}")
        if ok:
            try:
                reports[case] = _publish_creation(case, results[case], cfg)
            except Exception as exc:
                check(f"{case}_publication", False, f"{type(exc).__name__}: {exc}")
                continue
            rr = reports[case]
            programs = {t["nom"]: (t["programmes"][0]["programme"] if t["programmes"] else None)
                        for t in rr["midi_relu"]["pistes"]}
            check(f"{case}_programmes_gm_relus", programs == cfg["expected_programs"],
                  f"{programs} vs {cfg['expected_programs']}")
            check(f"{case}_mix_conversion_entree_identique",
                  rr["rendu"]["mix_sha256_entree_midi"] == rr["midi_relu"]["sha256"]
                  == rr["rendu"]["midi_entree_sha256"],
                  f"mix_entree={rr['rendu']['mix_sha256_entree_midi']} "
                  f"midi={rr['midi_relu']['sha256']}")
            check(f"{case}_conversions_dans_budget",
                  all(c.get("statut") == "converti"
                      and (c.get("temps_mural_secondes") or 1e9) <= CONVERSION_BUDGET_SECONDS
                      for c in rr["rendu"]["conversions"]),
                  json.dumps(rr["rendu"]["conversions"], ensure_ascii=False)[:300])
            check(f"{case}_densite_publiee",
                  (rr["metrics"].get("slots") == cfg["expected_slots"])
                  and bool(rr["metrics"].get("events_by_part"))
                  and (rr["metrics"].get("distinct_onsets") or 0) > 0
                  and (rr["metrics"].get("duration_partition") or {}).get("ok") is True,
                  json.dumps({k: rr["metrics"].get(k) for k in
                              ("slots", "total_events", "events_by_part", "distinct_onsets")},
                             ensure_ascii=False)[:300])
            inst = rr["instanciation"]
            check(f"{case}_instanciation_relue",
                  inst["ecarts"] == [] and inst["vocabulary_anomalies"] == []
                  and all(s["slots_match_plan"] for s in inst["sections"])
                  and all(s["vocabulary_unit_details"] for s in inst["sections"]),
                  f"ecarts={inst['ecarts']} anomalies={inst['vocabulary_anomalies'][:4]}")
        else:
            check(f"{case}_publication", False, "création non proposée : rien n'est promu")

    # Garde-fou r47 sur les plans publiés.
    guard: dict[str, Any] = {}
    for case, cfg in CREATIONS.items():
        dest_plan = OUT_EXAMPLES / cfg["dir"] / f"{cfg['prefix']}-plan.json"
        if dest_plan.is_file():
            guard[case] = _plan_guard_on_published(dest_plan)
            check(f"{case}_garde_fou_r47_plan", bool(guard[case].get("ok")),
                  f"exit={guard[case].get('exit_code')} "
                  f"{str(guard[case].get('stdout_tail'))[:200]}")

    # Contre-cas bornés.
    moteur = _countercase_engine_absent(results.get("sonate") or {})
    check("contre_moteur_absent_refus_nomme",
          moteur.get("status") == "echec"
          and str(moteur.get("motif") or "").startswith("moteur_midi_absent:")
          and moteur.get("aucun_wav") is True,
          f"{moteur.get('status')} motif={moteur.get('motif')} aucun_wav={moteur.get('aucun_wav')}")
    palier = _run_case("depasse_palier")
    prep = palier.get("report") or {}
    check("contre_palier_depasse_refus_nomme",
          prep.get("status") == "failed"
          and "symbolic_refused_over_limit" in str(prep.get("error"))
          and palier.get("midi_present") is False
          and palier.get("wav_present") is False,
          f"status={prep.get('status')} error={str(prep.get('error'))[:200]} "
          f"midi={palier.get('midi_present')} wav={palier.get('wav_present')}")
    nogm = _run_case("sans_programme_gm")
    nrep = nogm.get("report") or {}
    naudio = _step(nrep, "audio")
    pertes = (((_step(nrep, "symbolic").get("midi") or {}).get("report") or {}).get("pertes") or [])
    gm_refus = any("sans programme" in str(p.get("raison") or "") for p in pertes)
    check("contre_sans_programme_gm_refus_nomme",
          nrep.get("status") == "failed" and naudio.get("status") == "failed"
          and gm_refus and nogm.get("wav_present") is False,
          f"status={nrep.get('status')} audio={naudio.get('status')} "
          f"gm_refus={gm_refus} wav={nogm.get('wav_present')} detail={str(naudio.get('detail'))[:160]}")

    synthese = {
        "task": "r46-campagne-sonate-trio-vocal",
        "machine": {"platform": platform.platform(),
                    "python": platform.python_version(), "cpus": os.cpu_count()},
        "commande": "python3 analysis/validation/r46_campaign_sonate.py",
        "enveloppe": "un worker séquentiel à la fois, threads bornés à 1, "
                     "timeouts explicites par cas/conversion, sorties sous $TMPDIR",
        "budgets_publies": {"version": TIME_BUDGETS_VERSION,
                            "max_slots_prouve": SYMBOLIC_MAX_SLOTS,
                            "paliers": {f"{lo}-{hi}": s for (lo, hi), s in
                                        sorted(SYMBOLIC_BUDGET_SECONDS.items())},
                            "plan_seconds": 10.0, "critique_seconds": 30.0,
                            "reanalyse_seconds_separee": REANALYSE_BUDGET_SECONDS,
                            "audio_seconds": AUDIO_BUDGET_SECONDS,
                            "conversion_par_conversion_seconds": CONVERSION_BUDGET_SECONDS,
                            "llm": "aucun réseau (no_llm=True, Intent structuré) ; "
                                   "si LLM configuré : timeout 30 s/120 s publié séparément"},
        "creations": {case: ({"run_status": reports[case]["run_status"],
                              "wall_seconds": reports[case]["wall_seconds"],
                              "slots": reports[case]["slots"],
                              "metrics": reports[case]["metrics"],
                              "timings": reports[case]["timings"],
                              "midi_relu": reports[case]["midi_relu"],
                              "rendu_moteur": reports[case]["rendu"]["moteur"],
                              "rendu_soundfont": reports[case]["rendu"]["soundfont"],
                              "conversions": reports[case]["rendu"]["conversions"],
                              "modulation": reports[case]["modulation"],
                              "critique_status": reports[case]["critique_status"],
                              "instanciation_ecarts": reports[case]["instanciation"]["ecarts"],
                              "instanciation_sections": [
                                  {"section_id": s["section_id"], "key": s["key"],
                                   "role": s["role"], "slots": len(s["chord_labels"]),
                                   "chord_label_fill": s["chord_label_fill"],
                                   "generic_unproven_slots": len(s["generic_unproven_slots"]),
                                   "vocabulary_units_details": list(s["vocabulary_unit_details"].keys()),
                                   "figuration_patterns": (s["figuration"].get("patterns_by_part") or {}),
                                   "cadence_at_final": s["evaluation_cadence_at_final"],
                                   "ecarts": s["ecarts"]}
                                  for s in reports[case]["instanciation"]["sections"]],
                              "artefacts": reports[case]["artefacts_publies"],
                              "stems": reports[case]["stems_publies"]}
                             if case in reports else
                             {"run_status": (results[case].get("report") or {}).get("status"),
                              "error": (results[case].get("report") or {}).get("error"),
                              "publie": False}) for case in CREATIONS},
        "contre_cas": {
            "moteur_absent_simule": moteur,
            "plan_123_creaneaux": {"run_status": prep.get("status"),
                                   "error": prep.get("error"),
                                   "midi_present": palier.get("midi_present"),
                                   "wav_present": palier.get("wav_present"),
                                   "wall_seconds": palier.get("wall_seconds")},
            "sans_programme_gm": {"run_status": nrep.get("status"),
                                  "audio_status": naudio.get("status"),
                                  "audio_detail": naudio.get("detail"),
                                  "gm_refus_dans_pertes_midi": gm_refus,
                                  "wav_present": nogm.get("wav_present")},
        },
        "garde_fous_r47_plan": guard,
        "checks": checks, "ok": not failures, "failures": failures,
    }
    OUT_EXAMPLES.mkdir(parents=True, exist_ok=True)
    (OUT_EXAMPLES / "r46-campagne-sonate.json").write_text(
        json.dumps(synthese, ensure_ascii=False, indent=2), encoding="utf-8")
    (OUT_EXAMPLES / "r46-campagne-sonate.md").write_text(
        _synthese_md(synthese, failures), encoding="utf-8")
    if not args.keep:
        shutil.rmtree(TMP, ignore_errors=True)
    print(json.dumps({"ok": not failures, "failures": failures,
                      "synthese": str(OUT_EXAMPLES / "r46-campagne-sonate.md")},
                     ensure_ascii=False))
    return 0 if not failures else 1


def _md_cell(value: Any) -> str:
    return str(value).replace("|", "\\|").replace("\n", " ")


def _synthese_md(synthese: dict, failures: list[str]) -> str:
    lines = [
        "# R46 — Campagne bornée : sonate violon-piano, trio, pièce vocale",
        "",
        f"Commande unique bornée `analysis/validation/r46_campaign_sonate.py` "
        f"(machine {synthese['machine']}) : chemin structuré sans réseau "
        f"(Intent validé champ par champ, `no_llm=True`), un worker séquentiel "
        f"à la fois, threads bornés à 1, timeouts explicites, sorties sous "
        f"$TMPDIR puis copies uniques commitées. Budgets publiés : symbolique "
        f"par palier (≤16: 2 s, 17-32: 5 s, 33-64: 5 s, 65-120 créneaux: 16 s, "
        f"plafond prouvé 120 créneaux), plan ≤10 s, "
        f"critique ≤30 s, réanalyse ≤60 s séparée (non relancée ici : "
        f"`skip_reanalyse` explicite, critique sur la réalisation), audio "
        f"≤20 s, conversion MIDI ≤20 s par conversion, LLM séparé (aucun "
        f"réseau dans ce rejeu).",
        "",
        "**Statut revendiqué : propositions en attente.** Aucune acceptation "
        "musicale n'est revendiquée par la campagne ; l'écoute humaine est la "
        "tâche suivante.",
        "",
        "## Créations rejouées", "",
    ]
    for case, info in synthese["creations"].items():
        cfg = CREATIONS[case]
        if not info.get("metrics"):
            lines.append(f"- **{cfg['label']}** : ÉCHEC de rejeu "
                         f"({info.get('run_status')}, {info.get('error')}) — "
                         f"aucun artefact promu.")
            continue
        m = info["metrics"]
        lines.append(f"### {cfg['label']} — {info.get('run_status')} "
                     f"({m.get('slots')} créneaux, seed {SEED})")
        lines.append("")
        lines.append(f"- Densité publiée : {m.get('total_events')} événements "
                     f"(squelette {m.get('skeleton_events')}, figurés "
                     f"{m.get('figured_events')}), par partie "
                     f"`{m.get('events_by_part')}`, onsets distincts "
                     f"{m.get('distinct_onsets')}, partition des durées "
                     f"ok={ (m.get('duration_partition') or {}).get('ok') } ; "
                     f"figuration par section `{m.get('figuration_patterns_by_section')}`.")
        lines.append(f"- Temps par étape vs budgets : "
                     f"`{json.dumps(info.get('timings'), ensure_ascii=False)[:600]}`.")
        lines.append(f"- MIDI relu : type {info['midi_relu']['type']}, "
                     f"{info['midi_relu']['nb_pistes']} pistes, programmes "
                     f"`{ {t['nom']: [p['programme'] for p in t['programmes']] for t in info['midi_relu']['pistes']} }`, "
                     f"sha256 `{info['midi_relu']['sha256']}` "
                     f"({info['midi_relu']['octets']} o). Moteur "
                     f"`{info.get('rendu_moteur')}`, SoundFont "
                     f"`{(info.get('rendu_soundfont') or {}).get('chemin')}` "
                     f"(sha256 `{(info.get('rendu_soundfont') or {}).get('sha256')}`, "
                     f"{(info.get('rendu_soundfont') or {}).get('taille_octets')} o, "
                     f"licence {(info.get('rendu_soundfont') or {}).get('licence')}).")
        conv = "; ".join(f"{c.get('label')}={c.get('temps_mural_secondes')} s/"
                         f"{c.get('budget_secondes')} s ({c.get('statut')})"
                         for c in info.get("conversions") or [])
        lines.append(f"- Conversions MIDI (mix = conversion du MIDI complet, "
                     f"sha256 d'entrée identique au MIDI publié) : {conv}.")
        mod = info.get("modulation") or {}
        if mod:
            lines.append(f"- Modulation : chaîne réévaluée "
                         f"confirmée={mod.get('reevaluation_confirmed')} "
                         f"étiquettes={mod.get('harmony_labels')} "
                         f"(source {mod.get('proposed_labels_source')}).")
        lines.append(f"- Critique : `{info.get('critique_status')}` ; "
                     f"écarts d'instanciation : `{info.get('instanciation_ecarts')}`.")
        lines.append("")
        lines.append("Table d'instanciation section par section "
                     "(unités r47 citées au plan, relues contre la "
                     "réalisation ; `generic_unproven` nommé, jamais "
                     "présenté comme langage prouvé) :")
        lines.append("")
        lines.append("| Section | Rôle | Créneaux | Remplissage | "
                     "Unités r47 annoncées | Zones génériques | "
                     "Cadence relue | Écarts |")
        lines.append("|---|---|---:|---|---|---:|---|---|")
        for s in info.get("instanciation_sections") or []:
            lines.append(f"| {s['section_id']} `{s['key']}` | {s['role']} | "
                         f"{s['slots']} | `{s['chord_label_fill']}` | "
                         f"`{s['vocabulary_units_details']}` | "
                         f"{s['generic_unproven_slots']} emplacement(s) | "
                         f"`{s['cadence_at_final']}` | `{s['ecarts']}` |")
        lines.append("")
        lines.append(f"- Artefacts publiés dans `analysis/examples/{cfg['dir']}/` : "
                     f"`{sorted(p for p in (info.get('artefacts') or {}) if (info.get('artefacts') or {}).get(p))}` "
                     f"+ stems `{sorted(info.get('stems') or {})}` "
                     f"(sha256/tailles dans `run-report.json` du dossier).")
        lines.append("")
    cc = synthese["contre_cas"]
    lines += ["## Contre-cas bornés (refus explicites, aucun WAV de référence promu)", "",
              f"- Moteur MIDI absent simulé (PATH vide) : statut "
              f"`{cc['moteur_absent_simule'].get('status')}`, motif "
              f"`{cc['moteur_absent_simule'].get('motif')}`, aucun WAV = "
              f"{cc['moteur_absent_simule'].get('aucun_wav')}.",
              f"- Plan de 123 créneaux > palier prouvé 120 : statut "
              f"`{cc['plan_123_creaneaux'].get('run_status')}`, erreur "
              f"`{str(cc['plan_123_creaneaux'].get('error'))[:220]}`, "
              f"MIDI présent={cc['plan_123_creaneaux'].get('midi_present')}, "
              f"WAV présent={cc['plan_123_creaneaux'].get('wav_present')}.",
              f"- Instrument sans programme GM (partie explicite `theremin`) : "
              f"statut `{cc['sans_programme_gm'].get('run_status')}`, audio "
              f"`{cc['sans_programme_gm'].get('audio_status')}` "
              f"({str(cc['sans_programme_gm'].get('audio_detail'))[:180]}), "
              f"refus GM dans les pertes MIDI = "
              f"{cc['sans_programme_gm'].get('gm_refus_dans_pertes_midi')}, "
              f"WAV présent={cc['sans_programme_gm'].get('wav_present')}.",
              "", "## Contrôles", ""]
    for ch in synthese["checks"]:
        lines.append(f"- {'OK' if ch['ok'] else 'ÉCHEC'} `{ch['check']}` "
                     f"{_md_cell(ch['detail'])[:300]}")
    lines += ["",
              "## Limites restantes nommées", "",
              "- Palier réellement prouvé : 120 créneaux (budgets r46) ; la sonate "
              "de la campagne est à 96 créneaux, dans le palier 65-120 "
              "≤16 s — tout plan >120 créneaux est refusé nommément "
              "(contre-cas ci-dessus). Longueur au-delà non prouvée.",
              "- Idiomatisme non prouvé au-delà de la figuration contrôlée : la "
              "figuration par section (arpège/passage pour les lignes "
              "mélodiques, plaqué/pulsation/arpège pour le piano) est résolue "
              "en unités prouvées r47 et sa partition de durées est relue "
              "exacte ; elle ne prouve ni un doigté, ni une écriture "
              "instrumentale idiomatique réelle.",
              "- Timbre GM : la conversion utilise le moteur MIDI réel local "
              "(Timidity + SoundFont GM système, licence MIT citée au "
              "rapport de rendu) ; programmes GM 40/42/0/52 relus dans le "
              "MIDI publié. Aucun timbre au-delà de la table GM unique "
              "n'est revendiqué, et un moteur absent est un échec nommé "
              "sans WAV de référence (contre-cas ci-dessus).",
              "- Réanalyse complète non relancée dans cette campagne "
              "(chantier 43 séparé, ≤60 s) : la relecture est la critique "
              "de la réalisation et la relecture indépendante du MIDI ; "
              "la façade AnaMuClient est sautée faute de traits de "
              "réanalyse, ce qui est publié au run-report.",
              "- Zones `generic_unproven` : le remplissage intérieur des "
              "sections dont le plan ne charge pas le vocabulaire pour les "
              "étiquettes d'accords est libellé générique explicite "
              "(table ci-dessus) ; les unités r47 annoncées par section "
              "sont citées avec preuves mais relues seulement au niveau "
              "accords/cadences/partition — tout écart est nommé, jamais "
              "maquillé en langage prouvé.",
              "- Aucun partiel promu comme succès : toute création non "
              "`proposed` ou hors budget publie son échec nommé au JSON "
              "joint sans artefact promu dans le dépôt.",
              "",
              f"Verdict campagne : {'OK' if not failures else 'ÉCHEC — ' + '; '.join(failures)}",
              "",
              "JSON machine joint : `r46-campagne-sonate.json`. Artefacts "
              "lourds des runs sous `$TMPDIR/r46-campagne-sonate` (purgés "
              "sauf `--keep`) ; copies uniques commitées sous "
              "`analysis/examples/r46-sonate-violon-piano/`, "
              "`analysis/examples/r46-trio/`, `analysis/examples/r46-piece-vocale/`.",
              ""]
    return "\n".join(lines)


if __name__ == "__main__":
    raise SystemExit(main())
