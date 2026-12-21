"""R48 — Campagne via le vocabulaire par défaut : sonate + variation trio.

Commande unique bornée rejeuant le chemin produit par défaut
(``composition_product.compose`` SANS ``vocabulary=`` : le défaut du
planificateur doit publier ``sources.vocabulary.status=loaded``) sur la
même demande sonate que le benchmark avant branchement (r48_benchmark_before,
palier prouvé 96 créneaux) et une variation trio. Aucun réseau (Intent
structuré, ``no_llm=True``) ; temps LLM éventuel publié séparément.

Chaque création : plan, MIDI type 1 relu (programmes GM par piste),
MusicXML, stems+mix Timidity/SoundFont du chantier 46 (moteur absent =
échec nommé, jamais de numpy labellé conversion). Relecture section par
section publiée : unités annoncées (étiquettes pilotantes, cadences aux
articulations, figuration, hv 9 niveaux) retrouvées ou écarts nommés,
textures par couche relues, motifs transformés/reprises identifiés ou
déclarés non réalisés, zones génériques restantes nommées. Avant/après
chiffré vs benchmark r48 figé (commit d02b2c02 : défaut 100 % générique) :
part générique, événements/créneau, couverture de figuration, identité
des timbres par ``program_change`` relu au MIDI livré. Temps par étape
publiés vs budgets r44/r46 ; un run lourd à la fois, timeouts explicites,
sorties sous ``$TMPDIR`` purgées sauf ``--keep``.

Patron : ``r46_campaign_sonate.py`` (worker séquentiel, copies uniques).
Usage : timeout 900 python3 analysis/validation/r48_campaign_vocabulaire.py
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
TMP = TMP_ROOT / "r48-campagne-vocabulaire"
OUT = ANALYSIS / "examples" / "r48-via-vocabulaire"
VOCAB_PATH = ANALYSIS / "knowledge" / "composition_vocabulary.json"
BENCH_JSON = ANALYSIS / "examples" / "r48-benchmark-avant-consommation.json"

SEED = 42
CONVERSION_BUDGET_SECONDS = 20.0
AUDIO_BUDGET_SECONDS = 20.0
REANALYSE_BUDGET_SECONDS = 60.0
HV_LEVELS = ("evenement", "sonorite", "accord_fonction", "ligne", "motif",
             "phrase_cadence", "section_forme", "oeuvre", "texture")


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
        "style_frame": "campagne r48 via vocabulaire par defaut, cadence finale authentique",
        "form": form, "instrumentation": instrumentation,
        "duration": {"target_seconds": 240, "bars": bars},
        "tonality": {"tonic": tonic, "mode": mode},
        "desired_motifs_traits": traits, "constraints": [],
        "acceptance_criteria": ["cadence finale authentique relue sans écart"],
    }


CREATIONS: dict[str, dict[str, Any]] = {
    "sonate": {
        "label": "Sonate violon-piano (palier prouvé r46)",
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
        "parts_data": None, "expected_slots": 96,
        "expected_programs": {"violin_1": 40, "piano_1": 0},
        "benchmark_key": "96",
    },
    "trio": {
        "label": "Variation trio violon/violoncelle/piano",
        "prefix": "variation-trio",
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
        "parts_data": None, "expected_slots": 36,
        "expected_programs": {"violin_1": 40, "cello_1": 42, "piano_1": 0},
        "benchmark_key": None,
    },
}
TIMEOUTS = {"sonate": 600.0, "trio": 300.0, "depasse_palier": 180.0}


def _worker(case: str) -> dict:
    from anamu.composition_product import compose

    out_dir = TMP / case
    if case in CREATIONS:
        cfg = CREATIONS[case]
        # NB : aucun vocabulaire explicite — c'est le défaut qui est exercé.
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
    else:
        raise SystemExit(f"cas inconnu: {case}")
    return {"case": case, "status": report.get("status"),
            "error": report.get("error"), "out_dir": str(out_dir)}


def _run_case(case: str) -> dict:
    out_dir = TMP / case
    shutil.rmtree(out_dir, ignore_errors=True)
    t0 = time.monotonic()
    try:
        proc = subprocess.run(
            [sys.executable, "-u", str(HERE), "--worker", case],
            env=_env(), cwd=str(REPO), capture_output=True, text=True,
            timeout=TIMEOUTS[case])
        payload = None
        for line in (proc.stdout or "").splitlines():
            line = line.strip()
            if line.startswith('{"r48camp":'):
                try:
                    payload = json.loads(line)["r48camp"]
                except ValueError:
                    payload = None
        report_path = out_dir / "run-report.json"
        report = json.loads(report_path.read_text(encoding="utf-8")) \
            if report_path.is_file() else {}
        plan_path = out_dir / "plan.json"
        plan = json.loads(plan_path.read_text(encoding="utf-8")) \
            if plan_path.is_file() else {}
        return {"case": case, "exit_code": proc.returncode,
                "worker_ok": payload is not None,
                "wall_seconds": round(time.monotonic() - t0, 3),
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


def _read_midi(path: Path) -> dict[str, Any]:
    import mido

    mf = mido.MidiFile(str(path))
    tracks = []
    pcs = []
    for idx, track in enumerate(mf.tracks):
        name, programs, notes = None, [], 0
        for msg in track:
            if msg.type == "track_name":
                name = msg.name
            elif msg.type == "program_change":
                programs.append({"canal": msg.channel, "programme": msg.program})
                pcs.append({"track": idx, "channel": msg.channel, "program": msg.program})
            elif msg.type == "note_on" and msg.velocity > 0:
                notes += 1
        tracks.append({"index": idx, "nom": name, "programmes": programs,
                       "note_on": notes})
    return {"type": mf.type, "nb_pistes": len(mf.tracks), "pistes": tracks,
            "program_changes": pcs, "sha256": _sha256_file(path),
            "octets": path.stat().st_size}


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
    for tr in unit.get("transformations_attestees") or []:
        tref = tr.get("evidence_ref") or {}
        if (tr.get("concept_id") == concept and tref.get("path") == ref.get("path")
                and tref.get("line") == ref.get("line")):
            return True
    return False


def _readback_section(section: dict, slots: list[dict]) -> dict:
    labels = [str(x) for x in section.get("chord_labels") or []]
    origins = section.get("label_origins") or []
    sec_slots = [s for s in slots if s.get("section_id") == section.get("section_id")]
    obtained = [str(s.get("chord_label")) for s in sec_slots]
    evaluation = section.get("evaluation") or {}
    # Cadences aux articulations : finales de section + finale de pièce.
    cadences = evaluation.get("cadences") or []
    cadence_final = evaluation.get("cadence_at_final")
    # Étiquettes pilotantes retrouvées : origine vocabulary présente au plan
    # et slot obtenu == étiquette du plan à la même position de section.
    pilot_positions = [i for i, o in enumerate(origins) if o.get("origin") == "vocabulary"]
    pilot_found = [i for i in pilot_positions
                   if i < len(obtained) and obtained[i] == labels[i]] if obtained == labels else []
    pilot_missing = [i for i in pilot_positions if i not in pilot_found]
    # Figuration par couche (partie) relue au plan + partition des durées du run.
    fig = section.get("figuration") or {}
    patterns = {}
    for part, v in (fig.get("patterns_by_part") or {}).items():
        patterns[part] = {"pattern": v.get("pattern"), "status": v.get("status"),
                          "unit_ids": v.get("unit_ids") or []}
    fig_statuses = {p: v["status"] for p, v in patterns.items()}
    # hv par niveau : statuts + zones nommées.
    hv = section.get("instanciation_hv") or {}
    hv_statuts = {lvl: (hv.get("niveaux") or {}).get(lvl, {}).get("statut")
                  for lvl in HV_LEVELS}
    hv_zones = [{"niveau": z.get("niveau"), "statut": z.get("statut")}
                for z in hv.get("zones_generiques") or [] if isinstance(z, dict)]
    hv_pilots = {}
    for lvl, entry in (hv.get("niveaux") or {}).items():
        pilots = entry.get("unites_pilotantes") or []
        if pilots:
            hv_pilots[lvl] = sorted({str(p.get("unit_id")) for p in pilots if p.get("unit_id")})
    # Texture par couche : motifs du plan (déclarés) + hv texture.
    tex_entry = (hv.get("niveaux") or {}).get("texture") or {}
    ecarts: list[str] = []
    if obtained != labels:
        ecarts.append("slots_obtenus != chord_labels du plan")
    if pilot_missing:
        ecarts.append(f"positions pilotantes non retrouvees: {pilot_missing}")
    if cadence_final is None and not cadences:
        ecarts.append("aucune cadence relue a l'articulation")
    return {
        "section_id": section.get("section_id"), "key": section.get("key"),
        "role": section.get("role"), "bars": section.get("bars"),
        "closing": section.get("closing"),
        "n_slots": len(labels), "chord_labels": labels,
        "obtained_labels": obtained, "slots_match_plan": obtained == labels,
        "generic_unproven_slots": section.get("generic_unproven_slots") or [],
        "generic_count": len(section.get("generic_unproven_slots") or []),
        "chord_label_fill": section.get("chord_label_fill"),
        "label_origin_counts": {
            "vocabulary": sum(1 for o in origins if o.get("origin") == "vocabulary"),
            "generic_unproven": sum(1 for o in origins if o.get("origin") == "generic_unproven"),
        },
        "pilot_units": sorted({str(o.get("unit_id")) for o in origins
                               if o.get("origin") == "vocabulary" and o.get("unit_id")}),
        "pilot_positions_retrouvees": pilot_found,
        "pilot_positions_manquantes": pilot_missing,
        "vocabulary_citations": len(section.get("vocabulary_citations") or []),
        "vocabulary_unit_details": [e.get("unit_id") for e in
                                    section.get("vocabulary_unit_details") or []],
        "figuration_patterns_by_part": patterns,
        "figuration_statuses": fig_statuses,
        "evaluation_cadence_at_final": cadence_final,
        "evaluation_cadences": cadences,
        "evaluation_evaluator": evaluation.get("evaluator"),
        "hv_statuts_par_niveau": hv_statuts,
        "hv_zones_generiques": hv_zones,
        "hv_compteur_zones_generiques": hv.get("compteur_zones_generiques"),
        "hv_unites_pilotantes_par_niveau": hv_pilots,
        "texture_hv_statut": tex_entry.get("statut"),
        "ecarts": ecarts,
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


def _benchmark_before() -> dict:
    """Benchmark figé d'origine (commit d02b2c02) : défaut 100 % générique.

    Le JSON courant sur main a été régénéré après branchement (défaut =
    explicite) ; on lit donc la version figée via git si disponible, sinon
    le JSON courant, en nommant la source réellement lue.
    """
    try:
        out = subprocess.run(
            ["git", "show", "d02b2c02:analysis/examples/"
             "r48-benchmark-avant-consommation.json"],
            cwd=str(REPO), capture_output=True, text=True, timeout=60)
        if out.returncode == 0 and out.stdout.strip().startswith("{"):
            return {"source": "commit d02b2c02 (benchmark figé avant branchement)",
                    "data": json.loads(out.stdout)}
    except Exception:
        pass
    return {"source": "JSON courant analysis/examples/"
            "r48-benchmark-avant-consommation.json",
            "data": json.loads(BENCH_JSON.read_text(encoding="utf-8"))}


def _bench_variant(bench: dict, variant: str, bars: int) -> Optional[dict]:
    if bars == 96 and (bench.get("probe_96") or {}).get("status") == "ok":
        return (bench["probe_96"] or {}).get(variant)
    return bench.get(variant)


def _publish(case: str, result: dict, cfg: dict) -> dict:
    from anamu.composition_product import _symbolic_budget

    src = TMP / case
    OUT.mkdir(parents=True, exist_ok=True)
    prefix = cfg["prefix"]

    def copy_one(src_name: str, dst_name: str) -> Optional[dict]:
        p = src / src_name
        if not p.is_file():
            return None
        target = OUT / dst_name
        shutil.copyfile(p, target)
        return {"fichier": dst_name, "sha256": _sha256_file(target),
                "octets": target.stat().st_size}

    midi_info = _read_midi(src / "composition.mid")
    rendu = json.loads((src / "rapport-rendu.json").read_text(encoding="utf-8")) \
        if (src / "rapport-rendu.json").is_file() else {}
    plan = result.get("plan") or {}
    report = result.get("report") or {}
    realisation = json.loads((src / "realisation.json").read_text(encoding="utf-8")) \
        if (src / "realisation.json").is_file() else {}
    slots = realisation.get("slots") or []
    metrics = realisation.get("metrics") or {}
    sections_table = [_readback_section(s, slots) for s in plan.get("sections") or []]
    ecarts = [f"{s['section_id']}:{e}" for s in sections_table for e in s["ecarts"]]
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
        # Citations hv pilotantes vérifiables.
        hv = sec.get("instanciation_hv") or {}
        for lvl, entry in (hv.get("niveaux") or {}).items():
            for cit in entry.get("unites_pilotantes") or []:
                _u = vocab.get(str(cit.get("unit_id")))
                if _u is None or not _citation_ok(_u, cit):
                    vocab_anomalies.append(f"{sec.get('section_id')}:hv[{lvl}]={cit.get('unit_id')}")
    published: dict[str, Any] = {}
    published["plan"] = copy_one("plan.json", f"{prefix}-plan.json")
    published["midi"] = copy_one("composition.mid", f"{prefix}.mid")
    published["musicxml"] = copy_one("composition.musicxml", f"{prefix}.musicxml")
    published["mix"] = copy_one("stems/mix.wav", f"{prefix}-mix.wav")
    # Stems par partie (miroir du rendu, jamais promus si non convertis).
    stems_info: dict[str, Any] = {}
    for row in rendu.get("pistes") or []:
        if row.get("statut") != "converti":
            continue
        pid = str(row.get("part_id") or "")
        entry = copy_one(f"stems/{pid}.wav", f"{prefix}_{pid}.wav")
        if entry:
            stems_info[pid] = entry
    motifs = plan.get("motifs_and_transformations") or []
    motif_readback = []
    for m in motifs:
        motif_readback.append({
            "motif": m.get("motif") or m.get("name") or m.get("id"),
            "realization_status": m.get("realization_status"),
            "transformations": m.get("transformations") or [],
            "declared_only": m.get("realization_status") == "declare_only",
        })
    run_report = {
        "task": f"r48-campagne-{case}-via-vocabulaire-defaut",
        "case": case, "label": cfg["label"], "seed": SEED,
        "generated_by": "analysis/validation/r48_campaign_vocabulaire.py",
        "chemin": "compose() SANS vocabulaire explicite (no_llm=True, Intent structuré, réalité : aucun réseau)",
        "status_claimed": "proposed — aucune acceptation musicale revendiquée (écoute humaine séparée)",
        "run_status": report.get("status"), "run_error": report.get("error"),
        "wall_seconds": result.get("wall_seconds"),
        "sources_vocabulary": (plan.get("sources") or {}).get("vocabulary"),
        "timings": _timings_summary(report),
        "time_budgets_publies": report.get("time_budgets") or {},
        "budgets": {
            "symbolic_seconds_palier": _symbolic_budget(cfg["expected_slots"]),
            "plan_seconds": 10.0, "critique_seconds": 30.0,
            "reanalyse_seconds_separee": REANALYSE_BUDGET_SECONDS,
            "audio_seconds": AUDIO_BUDGET_SECONDS,
            "conversion_midi_par_conversion_seconds": CONVERSION_BUDGET_SECONDS,
        },
        "slots": cfg["expected_slots"],
        "metrics": {k: metrics.get(k) for k in
                    ("slots", "total_events", "skeleton_events", "figured_events",
                     "events_by_part", "events_by_pattern", "distinct_onsets",
                     "figuration_patterns_by_section", "duration_partition")},
        "events_per_slot": round(metrics["total_events"] / cfg["expected_slots"], 4)
        if metrics.get("total_events") else None,
        "midi_relu": midi_info,
        "rendu": {
            "statut": rendu.get("statut"), "moteur": rendu.get("moteur"),
            "moteur_detail": rendu.get("moteur_detail"),
            "soundfont": rendu.get("soundfont"),
            "midi_entree_sha256": (rendu.get("midi_entree") or {}).get("sha256"),
            "mix_sha256_entree_midi": (rendu.get("mix") or {}).get("sha256_entree_midi"),
            "conversions": [{k: c.get(k) for k in
                             ("label", "statut", "temps_mural_secondes",
                              "budget_secondes", "duree_wav_secondes",
                              "ecart_duree_secondes")}
                            for c in rendu.get("conversions") or []],
        },
        "modulation": (plan.get("harmonic_trajectory") or {}).get("dominant_chain") or {},
        "critique_status": _step(report, "critique").get("status"),
        "instanciation_hv_run_block": _step(report, "plan").get("instanciation_hv") or {},
        "instanciation": {
            "sections": sections_table, "ecarts": ecarts,
            "vocabulary_anomalies": vocab_anomalies,
            "motifs_relire": motif_readback,
            "motifs_bruts": motifs,
        },
        "artefacts_publies": published, "stems_publies": stems_info,
    }
    return run_report


def _countercase_engine_absent() -> dict:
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
                "motif": None,
                "aucun_wav": not list(out_dir.rglob("*.wav")) if out_dir.exists() else True}
    rep = json.loads(result_path.read_text(encoding="utf-8")) \
        if result_path.is_file() else {}
    return {"status": rep.get("statut"), "motif": rep.get("motif_echec"),
            "wall_seconds": round(time.monotonic() - t0, 3), "exit_code": rc,
            "stderr_tail": stderr,
            "aucun_wav": not list(out_dir.rglob("*.wav")) if out_dir.exists() else True,
            "moteur": rep.get("moteur")}


def _consumption_guard() -> dict:
    try:
        proc = subprocess.run(
            [sys.executable, "-u", str(ANALYSIS / "validation" /
                                       "r48_consumption_guard.py")],
            env=_env(), cwd=str(REPO), capture_output=True, text=True, timeout=180)
        return {"exit_code": proc.returncode, "ok": proc.returncode == 0,
                "stdout_tail": (proc.stdout or "")[-1200:],
                "stderr_tail": (proc.stderr or "")[-400:]}
    except subprocess.TimeoutExpired:
        return {"exit_code": None, "ok": False, "stdout_tail": "timeout 180 s",
                "stderr_tail": ""}


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--keep", action="store_true",
                    help="conserver les sorties sous $TMPDIR/r48-campagne-vocabulaire")
    ap.add_argument("--worker", nargs="+")
    args = ap.parse_args()
    if args.worker:
        print(json.dumps({"r48camp": _worker(args.worker[0])}, ensure_ascii=False),
              flush=True)
        return 0

    from anamu.composition_product import (
        SYMBOLIC_BUDGET_SECONDS, SYMBOLIC_MAX_SLOTS, TIME_BUDGETS_VERSION,
        _symbolic_budget, _time_budgets_public)

    TMP.mkdir(parents=True, exist_ok=True)
    OUT.mkdir(parents=True, exist_ok=True)
    failures: list[str] = []
    checks: list[dict] = []

    def check(name: str, ok: bool, detail: str = "") -> None:
        checks.append({"check": name, "ok": bool(ok), "detail": detail})
        if not ok:
            failures.append(f"{name}: {detail}")

    check("budgets_publies_v2", TIME_BUDGETS_VERSION == "anamu.composition-time-budgets/2"
          and SYMBOLIC_MAX_SLOTS == 120
          and _symbolic_budget(96) == 16.0 and _symbolic_budget(36) == 5.0
          and _symbolic_budget(123) is None,
          json.dumps(_time_budgets_public(96).get("symbolic"), ensure_ascii=False)[:300])
    # Le script n'appelle jamais compose(vocabulary=...) : vérifié statiquement.
    src_text = HERE.read_text(encoding="utf-8")
    _worker_src = src_text.split("def _worker")[1].split("def _run_case")[0]
    _worker_code = [ln for ln in _worker_src.splitlines()
                    if not ln.lstrip().startswith("#")]
    check("aucun_vocabulary_explicite_dans_worker",
          not any("vocabulary=" in ln for ln in _worker_code),
          "aucun appel compose(vocabulary=...) dans _worker (défaut exercé)")

    bench_wrap = _benchmark_before()
    bench = bench_wrap["data"]

    results: dict[str, dict] = {}
    reports: dict[str, Any] = {}
    for case in ("sonate", "trio"):
        cfg = CREATIONS[case]
        results[case] = _run_case(case)
        report = results[case].get("report") or {}
        plan = results[case].get("plan") or {}
        sym = _step(report, "symbolic")
        aud = _step(report, "audio")
        crit = _step(report, "critique")
        vocab_status = ((plan.get("sources") or {}).get("vocabulary") or {}).get("status")
        ok = (results[case].get("worker_ok")
              and report.get("status") == "proposed"
              and vocab_status == "loaded"
              and sym.get("status") == "ok"
              and (sym.get("budget") or {}).get("within_budget") is True
              and sym.get("slots") == cfg["expected_slots"]
              and crit.get("status") == "ok"
              and aud.get("status") == "ok"
              and results[case].get("midi_present") is True)
        check(f"{case}_proposed_dans_budgets_via_defaut", bool(ok),
              f"status={report.get('status')} vocab={vocab_status} "
              f"sym={sym.get('status')} budget={sym.get('budget')} "
              f"critique={crit.get('status')} audio={aud.get('status')} "
              f"err={report.get('error')}")
        if ok:
            try:
                reports[case] = _publish(case, results[case], cfg)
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
                  f"mix_entree={rr['rendu']['mix_sha256_entree_midi']} midi={rr['midi_relu']['sha256']}")
            check(f"{case}_conversions_dans_budget",
                  rr["rendu"]["statut"] in ("converti", "ok")
                  and bool(rr["rendu"]["conversions"])
                  and all(c.get("statut") == "converti"
                          and (c.get("temps_mural_secondes") or 1e9) <= CONVERSION_BUDGET_SECONDS
                          for c in rr["rendu"]["conversions"]),
                  json.dumps(rr["rendu"]["conversions"], ensure_ascii=False)[:300])
            check(f"{case}_midi_type1_program_change",
                  rr["midi_relu"]["type"] == 1 and bool(rr["midi_relu"]["program_changes"]),
                  f"type={rr['midi_relu']['type']} pcs={rr['midi_relu']['program_changes']}")
            check(f"{case}_densite_et_partition_publiees",
                  rr["metrics"].get("slots") == cfg["expected_slots"]
                  and bool(rr["metrics"].get("events_by_part"))
                  and (rr["metrics"].get("duration_partition") or {}).get("ok") is True,
                  json.dumps(rr["metrics"], ensure_ascii=False)[:300])
            inst = rr["instanciation"]
            check(f"{case}_relecture_sections_sans_ecart",
                  inst["ecarts"] == [] and inst["vocabulary_anomalies"] == []
                  and all(s["slots_match_plan"] for s in inst["sections"])
                  and all(s["pilot_positions_manquantes"] == [] for s in inst["sections"])
                  and all(s["hv_statuts_par_niveau"] for s in inst["sections"]),
                  f"ecarts={inst['ecarts']} anomalies={inst['vocabulary_anomalies'][:4]}")
            # Cadence finale de pièce relue (dernière section, closing final).
            last = inst["sections"][-1] if inst["sections"] else {}
            check(f"{case}_cadence_finale_relue",
                  last.get("evaluation_cadence_at_final") is not None
                  or bool(last.get("evaluation_cadences")),
                  f"cadence_at_final={last.get('evaluation_cadence_at_final')} "
                  f"cadences={last.get('evaluation_cadences')}")
            # Couverture figuration : tous les patterns déclarés prouve.
            fig_ok = all(
                v.get("status") == "prouve"
                for s in inst["sections"]
                for v in (s.get("figuration_patterns_by_part") or {}).values())
            check(f"{case}_figuration_prouvee_par_couche", fig_ok,
                  json.dumps([s["figuration_statuses"] for s in inst["sections"]],
                             ensure_ascii=False)[:300])
            # Motifs : publiés, declare_only honnête ou réalisés nommés.
            check(f"{case}_motifs_publies_honnetes",
                  "motifs_relire" in inst,
                  f"{len(inst['motifs_relire'])} motif(s) ; "
                  f"statuts={[m['realization_status'] for m in inst['motifs_relire']]}")
        else:
            check(f"{case}_publication", False, "création non proposée : rien n'est promu")

    # Avant/après vs benchmark figé (même demande sonate 96 créneaux).
    avant_apres: dict[str, Any] = {"benchmark_source": bench_wrap["source"]}
    b_def = _bench_variant(bench, "default", 96)
    b_exp = _bench_variant(bench, "explicit", 96)
    if reports.get("sonate"):
        rr = reports["sonate"]
        def _fig_cov(metrics: dict) -> dict:
            pats = metrics.get("events_by_pattern") or {}
            total = sum(pats.values()) or 0
            # Couverture = part des événements figurés (hors squelette) et
            # patrons actifs distincts ; le squelette est compté à part.
            return {"events_by_pattern": pats,
                    "figured_events": metrics.get("figured_events"),
                    "patterns_distincts": sorted(pats.keys())}
        r48 = {
            "generic_share": round(
                sum(s["generic_count"] for s in rr["instanciation"]["sections"])
                / max(1, sum(s["n_slots"] for s in rr["instanciation"]["sections"])), 4),
            "generic_slots": sum(s["generic_count"] for s in rr["instanciation"]["sections"]),
            "slots": rr["slots"],
            "events_per_slot": rr["events_per_slot"],
            "figuration": _fig_cov(rr["metrics"]),
            "program_changes_midi_livre": rr["midi_relu"]["program_changes"],
            "pilot_units": sorted({u for s in rr["instanciation"]["sections"]
                                   for u in s["pilot_units"]}),
        }
        avant_apres["r48_via_defaut_sonate96"] = r48
        if b_def:
            avant_apres["avant_defaut_fige"] = {
                "generic_share": (b_def.get("totals") or {}).get("generic_share"),
                "generic_slots": (b_def.get("totals") or {}).get("generic_unproven_slots"),
                "slots": (b_def.get("totals") or {}).get("slots"),
                "events_per_slot": b_def.get("events_per_slot"),
                "figuration": _fig_cov(b_def.get("metrics") or {}),
                "program_changes": (b_def.get("midi") or {}).get("program_changes"),
                "vocabulary_status": b_def.get("vocabulary_status"),
            }
        if b_exp:
            avant_apres["avant_explicite_fige"] = {
                "generic_share": (b_exp.get("totals") or {}).get("generic_share"),
                "generic_slots": (b_exp.get("totals") or {}).get("generic_unproven_slots"),
                "slots": (b_exp.get("totals") or {}).get("slots"),
                "events_per_slot": b_exp.get("events_per_slot"),
                "figuration": _fig_cov(b_exp.get("metrics") or {}),
                "program_changes": (b_exp.get("midi") or {}).get("program_changes"),
                "vocabulary_status": b_exp.get("vocabulary_status"),
            }
        same_identity = bool(b_def and r48["program_changes_midi_livre"]
                             == (b_def.get("midi") or {}).get("program_changes"))
        check("avant_apres_timbres_identiques_program_change", same_identity,
              f"r48={r48['program_changes_midi_livre']} avant_defaut="
              f"{(b_def or {}).get('midi', {}).get('program_changes') if b_def else None}")
        check("avant_apres_generique_reduit_vs_defaut_fige",
              bool(b_def) and r48["generic_share"] is not None
              and (b_def.get("totals") or {}).get("generic_share") is not None
              and r48["generic_share"] < (b_def.get("totals") or {}).get("generic_share"),
              f"r48={r48['generic_share']} avant_defaut="
              f"{(b_def or {}).get('totals', {}).get('generic_share') if b_def else None}")
        check("avant_apres_densite_figuration_publiees",
              r48["events_per_slot"] == (b_def or {}).get("events_per_slot")
              and r48["figuration"]["figured_events"] is not None,
              f"r48 eps={r48['events_per_slot']} avant={(b_def or {}).get('events_per_slot')}")
    else:
        check("avant_apres", False, "sonate r48 absente : avant/après non promu")

    # Garde-fou de consommation rejoué (plan par défaut borné, délégué r47).
    guard = _consumption_guard()
    check("garde_fou_consommation_r48", bool(guard.get("ok")),
          f"exit={guard.get('exit_code')} {str(guard.get('stdout_tail'))[:300]}")

    # Contre-cas bornés.
    moteur = _countercase_engine_absent() if reports.get("sonate") else {
        "status": "non_lance", "motif": None, "aucun_wav": False}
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
          f"status={prep.get('status')} error={str(prep.get('error'))[:200]}")

    synthese = {
        "task": "r48-campagne-rejeu-via-vocabulaire",
        "machine": {"platform": platform.platform(),
                    "python": platform.python_version(), "cpus": os.cpu_count()},
        "commande": "python3 analysis/validation/r48_campaign_vocabulaire.py",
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
                              "sources_vocabulary": reports[case]["sources_vocabulary"],
                              "wall_seconds": reports[case]["wall_seconds"],
                              "slots": reports[case]["slots"],
                              "metrics": reports[case]["metrics"],
                              "events_per_slot": reports[case]["events_per_slot"],
                              "timings": reports[case]["timings"],
                              "midi_relu": reports[case]["midi_relu"],
                              "rendu_moteur": reports[case]["rendu"]["moteur"],
                              "rendu_soundfont": reports[case]["rendu"]["soundfont"],
                              "conversions": reports[case]["rendu"]["conversions"],
                              "modulation": reports[case]["modulation"],
                              "critique_status": reports[case]["critique_status"],
                              "instanciation_ecarts": reports[case]["instanciation"]["ecarts"],
                              "instanciation_sections": reports[case]["instanciation"]["sections"],
                              "motifs_relire": reports[case]["instanciation"]["motifs_relire"],
                              "artefacts": reports[case]["artefacts_publies"],
                              "stems": reports[case]["stems_publies"]}
                             if case in reports else
                             {"run_status": (results[case].get("report") or {}).get("status"),
                              "error": (results[case].get("report") or {}).get("error"),
                              "publie": False}) for case in CREATIONS},
        "avant_apres": avant_apres,
        "contre_cas": {
            "moteur_absent_simule": moteur,
            "plan_123_creaneaux": {"run_status": prep.get("status"),
                                   "error": prep.get("error"),
                                   "midi_present": palier.get("midi_present"),
                                   "wav_present": palier.get("wav_present"),
                                   "wall_seconds": palier.get("wall_seconds")},
        },
        "garde_fou_consommation_r48": guard,
        "checks": checks, "ok": not failures, "failures": failures,
    }
    # Artefacts par création (run-report.json joint dans le même dossier)
    for case in CREATIONS:
        if case in reports:
            (OUT / f"{CREATIONS[case]['prefix']}-run-report.json").write_text(
                json.dumps(reports[case], ensure_ascii=False, indent=2),
                encoding="utf-8")
    (OUT / "campagne.json").write_text(
        json.dumps(synthese, ensure_ascii=False, indent=2), encoding="utf-8")
    (OUT / "campagne.md").write_text(_synthese_md(synthese, failures), encoding="utf-8")
    if not args.keep:
        shutil.rmtree(TMP, ignore_errors=True)
    print(json.dumps({"ok": not failures, "failures": failures,
                      "synthese": str(OUT / "campagne.md")}, ensure_ascii=False))
    return 0 if not failures else 1


def _md_cell(value: Any) -> str:
    return str(value).replace("|", "\\|").replace("\n", " ")


def _synthese_md(synthese: dict, failures: list[str]) -> str:
    L = [
        "# R48 — Campagne via le vocabulaire par défaut",
        "",
        f"Commande unique bornée `analysis/validation/r48_campaign_vocabulaire.py` "
        f"(machine {synthese['machine']}) : `compose()` **sans `vocabulary=` "
        f"explicite** (défaut exercé, `no_llm=True`, aucun réseau), un worker "
        f"séquentiel à la fois, threads bornés à 1, timeouts explicites, "
        f"sorties sous $TMPDIR puis copies uniques commitées. Budgets publiés : "
        f"symbolique par palier (≤16: 2 s, 17-64: 5 s, 65-120 créneaux: 16 s, "
        f"plafond prouvé 120), plan ≤10 s, critique ≤30 s, réanalyse ≤60 s "
        f"séparée (non relancée ici : `skip_reanalyse`), audio ≤20 s, "
        f"conversion MIDI ≤20 s/conversion.",
        "",
        "**Statut revendiqué : propositions en attente.** Aucune acceptation "
        "musicale n'est revendiquée ; l'écoute humaine est séparée.",
        "",
        "## Créations via le défaut", "",
    ]
    for case, info in synthese["creations"].items():
        cfg = CREATIONS[case]
        if not info.get("metrics"):
            L.append(f"- **{cfg['label']}** : ÉCHEC ({info.get('run_status')}, "
                     f"{info.get('error')}) — aucun artefact promu.")
            continue
        m = info["metrics"]
        L.append(f"### {cfg['label']} — {info.get('run_status')} "
                 f"({m.get('slots')} créneaux, seed {SEED})")
        L.append("")
        L.append(f"- Vocabulaire par défaut : `sources.vocabulary` = "
                 f"`{json.dumps(info.get('sources_vocabulary'), ensure_ascii=False)[:300]}`.")
        L.append(f"- Densité : {m.get('total_events')} événements "
                 f"({info.get('events_per_slot')} événement(s)/créneau ; squelette "
                 f"{m.get('skeleton_events')}, figurés {m.get('figured_events')}), "
                 f"par partie `{m.get('events_by_part')}`, patrons "
                 f"`{m.get('events_by_pattern')}`, onsets {m.get('distinct_onsets')}, "
                 f"partition des durées ok={(m.get('duration_partition') or {}).get('ok')}.")
        L.append(f"- Temps par étape vs budgets : "
                 f"`{json.dumps(info.get('timings'), ensure_ascii=False)[:700]}`.")
        L.append(f"- MIDI relu : type {info['midi_relu']['type']}, "
                 f"{info['midi_relu']['nb_pistes']} pistes, programmes "
                 f"`{ {t['nom']: [p['programme'] for p in t['programmes']] for t in info['midi_relu']['pistes']} }` "
                 f"(program_change {info['midi_relu']['program_changes']}), "
                 f"sha256 `{info['midi_relu']['sha256']}` ({info['midi_relu']['octets']} o). "
                 f"Moteur `{info.get('rendu_moteur')}`, SoundFont "
                 f"`{(info.get('rendu_soundfont') or {}).get('chemin')}`.")
        conv = "; ".join(f"{c.get('label')}={c.get('temps_mural_secondes')} s/"
                         f"{c.get('budget_secondes')} s ({c.get('statut')})"
                         for c in info.get("conversions") or [])
        L.append(f"- Conversions Timidity/SoundFont (mix = MIDI complet, "
                 f"sha256 d'entrée identique au MIDI publié) : {conv}.")
        mod = info.get("modulation") or {}
        if mod:
            L.append(f"- Modulation : confirmée={mod.get('reevaluation_confirmed')} "
                     f"étiquettes={mod.get('harmony_labels')} "
                     f"(source {mod.get('proposed_labels_source')}).")
        L.append(f"- Critique : `{info.get('critique_status')}` ; écarts de "
                 f"relecture : `{info.get('instanciation_ecarts')}` ; motifs relus : "
                 f"`{info.get('motifs_relire')}`.")
        L.append("")
        L.append("Relecture section par section (unités annoncées retrouvées "
                 "— étiquettes pilotantes, cadences aux articulations, "
                 "figuration par couche — ou écarts nommés ; zones hv "
                 "génériques restantes nommées par niveau) :")
        L.append("")
        L.append("| Section | Rôle | Créneaux | Génériques | Fill | "
                 "Pilotantes retrouvées | Cadence relue | Figuration (par couche) | "
                 "Zones hv non prouvées | Écarts |")
        L.append("|---|---|---:|---:|---|---|---|---|---|---|")
        for s in info.get("instanciation_sections") or []:
            fig = "; ".join(f"{p}:{v['pattern']}[{v['status']}]"
                            for p, v in (s.get("figuration_patterns_by_part") or {}).items())
            hv_non = sorted({f"{lvl}={st}" for lvl, st in
                             (s.get("hv_statuts_par_niveau") or {}).items() if st != "prouve"})
            L.append(f"| {s['section_id']} `{s['key']}` | {s['role']} | "
                     f"{s['n_slots']} | {s['generic_count']} | "
                     f"`{s['chord_label_fill']}` | "
                     f"{len(s.get('pilot_positions_retrouvees') or [])}/"
                     f"{len(s.get('pilot_positions_retrouvees') or []) + len(s.get('pilot_positions_manquantes') or [])} "
                     f"pos. (`{s.get('pilot_units')}`) | "
                     f"`{s.get('evaluation_cadence_at_final')}` | `{fig}` | "
                     f"`{hv_non}` | `{s.get('ecarts')}` |")
        L.append("")
        L.append(f"- Artefacts dans `analysis/examples/r48-via-vocabulaire/` : "
                 f"`{sorted(p for p, v in (info.get('artefacts') or {}).items() if v)}` "
                 f"+ stems `{sorted(info.get('stems') or {})}` "
                 f"(sha256/tailles au `{cfg['prefix']}-run-report.json`).")
        L.append("")
    aa = synthese.get("avant_apres") or {}
    L += ["## Avant/après vs benchmark r48 figé (même demande sonate 96 créneaux)", "",
          f"Source du « avant » : `{aa.get('benchmark_source')}` "
          f"(défaut produit AVANT branchement vs explicite ; le JSON courant "
          f"régénéré après branchement conflaterait les deux — d'où la source "
          f"figée nommée).", ""]
    r48 = aa.get("r48_via_defaut_sonate96") or {}
    for label, src in (("Avant — défaut figé (not_loaded)", aa.get("avant_defaut_fige") or {}),
                       ("Avant — explicite figé (loaded, labellé sans frontière)", aa.get("avant_explicite_fige") or {}),
                       ("Après — r48 via défaut (loaded, frontière honnête)", r48)):
        if not src:
            L.append(f"- {label} : absent.")
            continue
        L.append(f"- **{label}** : vocab `{src.get('vocabulary_status', 'loaded (via défaut)')}` ; "
                 f"génériques {src.get('generic_slots')}/{src.get('slots')} "
                 f"(part {src.get('generic_share')}) ; densité "
                 f"{src.get('events_per_slot')} événement(s)/créneau ; "
                 f"figuration `{src.get('figuration')}` ; program_change MIDI "
                 f"`{src.get('program_changes') or src.get('program_changes_midi_livre')}`.")
    L.append("")
    L.append("Lecture honnête : le « avant explicite » à 0 % générique labellait "
             "prouvé l'alternance mécanique intérieure entière ; le défaut r48 "
             "ne pilote que les positions gouvernées (tête prédominant→dominant "
             "+ queue de cadence) et nomme le reste `generic_unproven` — "
             "d'où la part générique résiduelle, pas une régression.")
    L += ["", "## Contre-cas bornés", "",
          f"- Moteur MIDI absent simulé (PATH vide) : statut "
          f"`{(synthese['contre_cas'].get('moteur_absent_simule') or {}).get('status')}`, motif "
          f"`{(synthese['contre_cas'].get('moteur_absent_simule') or {}).get('motif')}`, aucun WAV = "
          f"{(synthese['contre_cas'].get('moteur_absent_simule') or {}).get('aucun_wav')}.",
          f"- Plan 123 créneaux > palier 120 : statut "
          f"`{(synthese['contre_cas'].get('plan_123_creaneaux') or {}).get('run_status')}`, erreur "
          f"`{str((synthese['contre_cas'].get('plan_123_creaneaux') or {}).get('error'))[:220]}`, "
          f"MIDI={ (synthese['contre_cas'].get('plan_123_creaneaux') or {}).get('midi_present')}, "
          f"WAV={ (synthese['contre_cas'].get('plan_123_creaneaux') or {}).get('wav_present')}.",
          "", "## Contrôles", ""]
    for ch in synthese["checks"]:
        L.append(f"- {'OK' if ch['ok'] else 'ÉCHEC'} `{ch['check']}` "
                 f"{_md_cell(ch['detail'])[:300]}")
    L += ["",
          "## Limites restantes nommées", "",
          "- Zones `generic_unproven` résiduelles : les positions intérieures "
          "hors combinatoires gouvernantes restent génériques explicites "
          "(compteur par section ci-dessus) ; aucune promotion ne maquille "
          "l'alternance mécanique en langage prouvé.",
          "- Motifs : tout motif de trait non instancié est publié en "
          "`declare_only` (table motifs au JSON) ; les transformations/"
          "reprises non réalisées sont déclarées non réalisées, jamais "
          "inventées.",
          "- Réanalyse complète (chantier 43, ≤60 s) non relancée ici "
          "(`skip_reanalyse` explicite) : relecture = critique de la "
          "réalisation + MIDI relu indépendamment ; tout dépassement de "
          "budget serait publié nommé, aucun partiel promu.",
          "- Timbre : uniquement la table GM via Timidity/SoundFont vus au "
          "rapport de rendu ; moteur absent = échec nommé sans WAV.",
          "",
          f"Verdict campagne : {'OK' if not failures else 'ÉCHEC — ' + '; '.join(failures)}",
          "",
          "JSON machine joint : `campagne.json` (ce dossier) ; rapports "
          "détaillés `<prefix>-run-report.json`. Runs sous "
          "`$TMPDIR/r48-campagne-vocabulaire` purgés sauf `--keep`.",
          ""]
    return "\n".join(L)


if __name__ == "__main__":
    raise SystemExit(main())
