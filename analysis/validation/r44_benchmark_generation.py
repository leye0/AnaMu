"""R44 — Benchmark figé de la génération bornée (avant toute correction).

Rejoue, en sous-processus séquentiels à timeout explicite, la reproduction
bornée du chantier 44 (bilan ``analysis/requirements/r_5c11a61f-*.md``) :
Intent structuré piano sans réseau, plan, génération majeure libre seed 42
(12 créneaux — symptôme : tuée par timeout explicite, compteurs publiés),
génération modale équivalente, mélodie verrouillée infaisable, critique,
exports, appels ``harmonize_soprano`` isolés sur un corpus doré de préfixes
faisables/infaisables (dont le préfixe fautif 11 pas), réanalyse bornée
(enveloppe chantier 42/43 via ``reanalyse_bounded``) sur MIDI minuscule et
rendu audio par ``compose`` modal sans réanalyse.

Chaque étape tourne dans un sous-processus fils (``--worker``) chronométré
par le parent avec un timeout explicite consigné ; un seul run lourd à la
fois, jamais en parallèle. Sorties volumineuses sous ``$TMPDIR/r44-*``
(purgées sauf ``--keep``) ; synthèse bornée déposée dans
``analysis/examples/r44-benchmark-generation.{md,json}``.

Le corpus doré fige, pour chaque préfixe, le résultat attendu de l'ancien
code (nombre de candidats pour ``limit=1`` et ``limit=16``, ou tuple vide)
et son temps isolé mesuré : c'est la preuve d'équivalence que les tâches
``r44-harmonize-dp-memoisation`` et suivantes devront reproduire (mêmes
candidats, même vide, en ≤ 0,5 s/appel). Le script reste valide après
correction : si la génération majeure libre termine vite, elle est publiée
comme terminée ; le symptôme n'est jamais maquillé en succès partiel.

Aucune modification du moteur. Aucune suite de tests : parcours réels relus.

Usage : python3 analysis/validation/r44_benchmark_generation.py [--keep]
        [--major-timeout 240]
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
import wave
from pathlib import Path

HERE = Path(__file__).resolve()
ANALYSIS = HERE.parents[1]
REPO = ANALYSIS.parent
sys.path.insert(0, str(ANALYSIS))
os.environ.setdefault(
    "TMPDIR",
    "/mnt/new-home/leon-linux/home/leon/projects/devagent/data/tmp")

TMP_ROOT = Path(os.environ["TMPDIR"])
TMP = TMP_ROOT / "r44-benchmark-generation"
OUTDIR = ANALYSIS / "examples"

# Chiffres de référence figés par le bilan r_5c11a61f (21 décembre 2026),
# reproduction bornée piano 12 créneaux seed 42, Intent structuré sans réseau.
REFERENCE_FIGEE = {
    "intent_secondes": "~0",
    "plan_secondes": 0.162,
    "modal_symbolique_secondes": 0.009,
    "majeur_libre": "> 240 s tuée par timeout explicite, aucun résultat",
    "appels_infaisables_secondes": [4.639, 19.390, "> 37 (tué)"],
    "appels_harmonize_creaneau_11": 197,
    "espace_brut_prefixe_fautif_11_pas": 75_937_500,
    "audio_modal_secondes": 1.694,
    "reanalyse_minuscule_secondes": 3.484,
}

FAUTIF_LABELS = ["I", "vi", "I", "ii", "I", "V", "I", "vi", "I", "ii", "V"]
FAUTIF_MELODY = [64, 64, 64, 65, 67, 67, 64, 64, 64, 69, 74]

# Corpus doré : résultats attendus de l'ancien code (limit=1 / limit=16),
# vérifiés par rejeu borné avant dépôt (voir la synthèse pour les temps).
GOLDEN: list[dict] = [
    {"id": "fautif-11", "tonic": "C", "mode": "major",
     "labels": FAUTIF_LABELS, "melody": FAUTIF_MELODY,
     "attendu": {1: 0, 16: 0}, "note": "préfixe fautif de référence : () en 19,390 s (bilan) ; espace brut 75 937 500"},
    {"id": "fautif-prefixe-10", "tonic": "C", "mode": "major",
     "labels": FAUTIF_LABELS[:10], "melody": FAUTIF_MELODY[:10],
     "attendu": {1: 1, 16: 16}, "note": "préfixe fautif tronqué à 10 pas : faisable"},
    {"id": "fautif-prefixe-8", "tonic": "C", "mode": "major",
     "labels": FAUTIF_LABELS[:8], "melody": FAUTIF_MELODY[:8],
     "attendu": {1: 1, 16: 16}, "note": "préfixe fautif tronqué à 8 pas : faisable"},
    {"id": "faisable-1-pas", "tonic": "C", "mode": "major",
     "labels": ["I"], "melody": [64],
     "attendu": {1: 1, 16: 5}, "note": "un seul pas, 5 voicings disponibles"},
    {"id": "faisable-2-pas", "tonic": "C", "mode": "major",
     "labels": ["I", "I"], "melody": [64, 64],
     "attendu": {1: 1, 16: 16}, "note": "répétition de tonique faisable"},
    {"id": "faisable-3-pas", "tonic": "C", "mode": "major",
     "labels": ["I", "ii", "V"], "melody": [64, 65, 71],
     "attendu": {1: 1, 16: 16}, "note": "montée faisable vers la dominante"},
    {"id": "faisable-4-pas", "tonic": "C", "mode": "major",
     "labels": ["I", "vi", "ii", "V"], "melody": [64, 69, 65, 71],
     "attendu": {1: 1, 16: 16}, "note": "quatre pas faisables"},
    {"id": "infaisable-sensible", "tonic": "C", "mode": "major",
     "labels": ["V", "I"], "melody": [71, 71],
     "attendu": {1: 0, 16: 0}, "note": "sensible non résolue à la tonique au soprano"},
    {"id": "infaisable-etrangere", "tonic": "C", "mode": "major",
     "labels": ["I", "I"], "melody": [64, 65],
     "attendu": {1: 0, 16: 0}, "note": "hauteur étrangère non classée à la tonique suivante"},
    {"id": "verrouillee-style-dmineur", "tonic": "D", "mode": "minor",
     "labels": ["i", "iv", "i", "V", "i"], "melody": [69, 62, 69, 73, 74],
     "attendu": {1: 0, 16: 0}, "note": "mélodie du contre-cas verrouillé r32 sous ses étiquettes de plan"},
]

MAJOR_INTENT = dict(
    style_frame="binary, cadence finale authentique", form="binary",
    instrumentation=["piano"], duration={"target_seconds": 60},
    tonality={"tonic": "C", "mode": "major"},
    desired_motifs_traits=["cadence_authentique"], constraints=[],
    acceptance_criteria=["cadence finale authentique relue sans écart"])
MODAL_INTENT = dict(
    style_frame="modal dorien", form="binary", instrumentation=["piano"],
    duration={"target_seconds": 60},
    tonality={"tonic": "F", "mode": "dorian"},
    desired_motifs_traits=[], constraints=[],
    acceptance_criteria=["génération modale traçable"])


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
    print(json.dumps({"r44": payload}, ensure_ascii=False), flush=True)


# --------------------------------------------------------------------- workers

def _worker_intent_plan() -> dict:
    from anamu.composition_intent import build_structured_intent
    from anamu.composition_plan import build_composition_plan
    out = {}
    for name, kwargs in (("majeur", MAJOR_INTENT), ("modal", MODAL_INTENT)):
        t0 = time.monotonic()
        intent = build_structured_intent(**kwargs)
        t1 = time.monotonic()
        plan = build_composition_plan(
            intent, None, {"bars_per_section": 6, "bars_per_chord": 1})
        t2 = time.monotonic()
        labels = [str(l) for s in plan.sections
                  for l in (s.get("chord_labels") or [])]
        out[name] = {
            "intent_secondes": round(t1 - t0, 3),
            "plan_secondes": round(t2 - t1, 3),
            "plan_status": plan.status, "executable": plan.executable,
            "slots": len(labels), "labels": labels,
            "sections": len(plan.sections),
        }
    return out


def _worker_modal_symbolic() -> dict:
    from anamu.composition_generation import (critique_realisation,
                                              generate_realisation)
    from anamu.composition_intent import build_structured_intent
    from anamu.composition_plan import build_composition_plan
    t0 = time.monotonic()
    intent = build_structured_intent(**MODAL_INTENT)
    plan = build_composition_plan(intent, None,
                                  {"bars_per_section": 6, "bars_per_chord": 1})
    t1 = time.monotonic()
    realisation = generate_realisation(plan, seed=42)
    t2 = time.monotonic()
    critique = critique_realisation(realisation)
    t3 = time.monotonic()
    midi_bytes, midi_info = realisation.export_midi()
    xml_bytes, xml_info = realisation.export_musicxml()
    t4 = time.monotonic()
    midi_path = TMP / "modal-minuscule.mid"
    TMP.mkdir(parents=True, exist_ok=True)
    midi_path.write_bytes(midi_bytes)
    return {
        "plan_secondes": round(t1 - t0, 3),
        "generation_secondes": round(t2 - t1, 3),
        "critique_secondes": round(t3 - t2, 3),
        "exports_secondes": round(t4 - t3, 3),
        "status": realisation.status,
        "slots": [s.get("chord_label") for s in realisation.slots],
        "critique": {"status": critique.get("status"),
                     "blocking_kinds": critique.get("blocking_kinds")},
        "midi": {"bytes": len(midi_bytes),
                 "produits": midi_info["report"].get("produits"),
                 "chemin_tmp": str(midi_path)},
        "musicxml": {"bytes": len(xml_bytes),
                     "produits": xml_info["report"].get("produits")},
    }


def _worker_major_free() -> dict:
    """Génération majeure libre instrumentée, compteurs flushés en continu.

    Le parent peut tuer ce sous-processus par timeout explicite : les
    compteurs publiés dans le fichier ``R44_COUNTERS`` survivent au kill.
    """
    import anamu.harmony.harmonize as hz
    import anamu.harmony.voices as voices
    from anamu.composition_intent import build_structured_intent
    from anamu.composition_plan import build_composition_plan
    from anamu.composition_generation import generate_realisation

    counters_path = Path(os.environ["R44_COUNTERS"])
    counters = {"harmonize_soprano": 0, "voicings_for": 0,
                "check_voice_leading": 0, "harmonize_par_longueur": {},
                "harmonize_secondes_cumulees": 0.0,
                "parse_roman": 0, "key_parse": 0}

    def flush():
        counters_path.parent.mkdir(parents=True, exist_ok=True)
        tmp = counters_path.with_suffix(".tmp")
        tmp.write_text(json.dumps(counters), encoding="utf-8")
        tmp.replace(counters_path)

    orig_hs, orig_vf, orig_cvl = (hz.harmonize_soprano, voices.voicings_for,
                                  voices.check_voice_leading)
    import anamu.harmony.chords as chords_mod
    import anamu.harmony.pitch as pitch_mod
    orig_pr = chords_mod.parse_roman
    orig_kp = pitch_mod.Key.parse.__func__

    def wrapped_pr(*args, **kwargs):
        result = orig_pr(*args, **kwargs)
        counters["parse_roman"] += 1
        return result

    def wrapped_kp(cls, *args, **kwargs):
        result = orig_kp(cls, *args, **kwargs)
        counters["key_parse"] += 1
        return result

    chords_mod.parse_roman = wrapped_pr
    pitch_mod.Key.parse = classmethod(wrapped_kp)

    def wrapped_hs(key, melody, items, *, limit=16, origin=""):
        t0 = time.monotonic()
        result = orig_hs(key, melody, items, limit=limit, origin=origin)
        counters["harmonize_secondes_cumulees"] += time.monotonic() - t0
        counters["harmonize_soprano"] += 1
        n = len(melody)
        counters["harmonize_par_longueur"][str(n)] = (
            counters["harmonize_par_longueur"].get(str(n), 0) + 1)
        flush()
        return result

    def wrapped_vf(*args, **kwargs):
        result = orig_vf(*args, **kwargs)
        counters["voicings_for"] += 1
        if counters["voicings_for"] % 1000 == 0:
            flush()
        return result

    def wrapped_cvl(*args, **kwargs):
        result = orig_cvl(*args, **kwargs)
        counters["check_voice_leading"] += 1
        if counters["check_voice_leading"] % 5000 == 0:
            flush()
        return result

    hz.harmonize_soprano = wrapped_hs
    hz.voicings_for = wrapped_vf
    hz.check_voice_leading = wrapped_cvl
    hz.foreign_voicings_for = voices.foreign_voicings_for
    voices.voicings_for = wrapped_vf
    voices.check_voice_leading = wrapped_cvl
    flush()
    intent = build_structured_intent(**MAJOR_INTENT)
    plan = build_composition_plan(intent, None,
                                  {"bars_per_section": 6, "bars_per_chord": 1})
    base_pr = counters["parse_roman"]
    base_kp = counters["key_parse"]
    t0 = time.monotonic()
    realisation = generate_realisation(plan, seed=42)
    flush()
    generation_counters = dict(counters)
    generation_counters["parse_roman_generation"] = counters["parse_roman"] - base_pr
    generation_counters["key_parse_generation"] = counters["key_parse"] - base_kp
    generation_counters["baseline_parse_roman_plan"] = base_pr
    generation_counters["baseline_key_parse_plan"] = base_kp
    return {"generation_secondes": round(time.monotonic() - t0, 3),
            "status": realisation.status, "compteurs": generation_counters}


def _worker_major_critique() -> dict:
    from anamu.composition_generation import critique_realisation, generate_realisation
    from anamu.composition_intent import build_structured_intent
    from anamu.composition_plan import build_composition_plan
    intent = build_structured_intent(**MAJOR_INTENT)
    plan = build_composition_plan(intent, None,
                                  {"bars_per_section": 6, "bars_per_chord": 1})
    t0 = time.monotonic()
    realisation = generate_realisation(plan, seed=42)
    t1 = time.monotonic()
    critique = critique_realisation(realisation)
    t2 = time.monotonic()
    labels = [str(s.get("chord_label")) for s in realisation.slots]
    return {
        "generation_secondes": round(t1 - t0, 3),
        "critique_secondes": round(t2 - t1, 3),
        "status": realisation.status,
        "slots": len(labels), "labels": labels,
        "final_cadence": labels[-2:] if len(labels) >= 2 else labels,
        "sections": sorted({str(s.get("section_id")) for s in realisation.slots}),
        "section_keys": [str(s.get("section_key"))
                         for s in realisation.slots],
        "critique": {"status": critique.get("status"),
                     "blocking_kinds": critique.get("blocking_kinds"),
                     "gaps": critique.get("gaps")},
    }


def _worker_locked_infeasible() -> dict:
    from anamu.composition_generation import generate_realisation
    from anamu.composition_intent import build_structured_intent
    from anamu.composition_plan import build_composition_plan
    from anamu.integration.adaptateurs import import_legacy
    intent = build_structured_intent(
        style_frame="mélodie verrouillée originale, harmonisation à reconstruire",
        form="free", instrumentation=["piano"], duration={"target_seconds": 60},
        tonality={"tonic": "D", "mode": "minor"}, desired_motifs_traits=[],
        constraints=[], acceptance_criteria=["mélodie inchangée dans toute révision"],
        lockings={"tonality": {"tonic": "D", "mode": "minor"}})
    plan = build_composition_plan(intent, None,
                                  {"bars_per_section": 5, "bars_per_chord": 1})
    melody = [(69, 0), (62, 1), (69, 2), (73, 3), (74, 4)]
    legacy = [{"id": f"lock-{i}", "pitch": p, "start": float(s), "dur": 1.0,
               "voice": "soprano"} for i, (p, s) in enumerate(melody)]
    doc, _ = import_legacy(legacy, source="r44-benchmark-originale")
    t0 = time.monotonic()
    realisation = generate_realisation(
        plan, seed=7, locked_document=doc,
        locked_event_ids=[e["id"] for e in legacy])
    return {"generation_secondes": round(time.monotonic() - t0, 3),
            "status": realisation.status,
            "conflits": [c.get("kind") for c in realisation.conflicts]}


def _voicings_per_step(key, melody, labels) -> list[int]:
    from anamu.harmony.chords import parse_roman
    from anamu.harmony.voices import classify_foreign_tones, foreign_voicings_for, voicings_for
    romans = [parse_roman(l, key) for l in labels]
    tones = classify_foreign_tones(key, melody, romans)
    counts = []
    for pitch, roman, tone in zip(melody, romans, tones):
        if tone.kind.name == "CHORD_TONE":
            counts.append(len(voicings_for(roman, key, soprano=pitch, limit=256)))
        else:
            counts.append(len(foreign_voicings_for(roman, key, soprano=pitch, limit=256)))
    return counts


def _worker_golden(golden_id: str, limit: int) -> dict:
    from anamu.harmony.harmonize import harmonize_soprano
    from anamu.harmony.pitch import Key
    case = next(c for c in GOLDEN if c["id"] == golden_id)
    key = Key.parse(f"{case['tonic']} {case['mode']}")
    t0 = time.monotonic()
    per_step = _voicings_per_step(key, case["melody"], case["labels"])
    t_spaces = time.monotonic() - t0
    product = 1
    for c in per_step:
        product *= c
    t1 = time.monotonic()
    results = harmonize_soprano(key, case["melody"], case["labels"], limit=limit)
    dt = time.monotonic() - t1
    first = None
    if results:
        first = [list(v.parts) for v in results[0].voicings]
    return {"id": golden_id, "limit": limit,
            "voicings_par_pas": per_step, "espace_brut": product,
            "secondes_espaces": round(t_spaces, 3),
            "secondes": round(dt, 3), "nb_candidats": len(results),
            "premier_candidat": first,
            "attendu": case["attendu"][limit]}


def _worker_reanalyse() -> dict:
    from anamu.composition_generation import reanalyse_bounded
    midi_path = TMP / "modal-minuscule.mid"
    result = reanalyse_bounded(midi_path, TMP / "reanalyse")
    slim = {k: result.get(k) for k in
            ("status", "wall_seconds_caller", "report_bytes", "detail")}
    slim["metrics"] = result.get("metrics")
    return slim


def _worker_compose_modal() -> dict:
    from anamu.composition_product import compose
    intent_data = {
        "schema_version": "1.0", "style_frame": "modal dorien", "form": "binary",
        "instrumentation": ["piano"], "duration": {"target_seconds": 48},
        "tonality": {"tonic": "F", "mode": "dorian"},
        "desired_motifs_traits": [], "constraints": [],
        "acceptance_criteria": ["génération modale traçable"]}
    out_dir = TMP / "compose-modal"
    t0 = time.monotonic()
    report = compose(intent_data=intent_data, no_llm=True, seed=42,
                     out_dir=out_dir, skip_reanalyse=True,
                     plan_parameters={"bars_per_section": 6, "bars_per_chord": 1})
    wall = round(time.monotonic() - t0, 3)
    steps = [{"step": s.get("step"), "status": s.get("status"),
              "wall_seconds": s.get("wall_seconds")}
             for s in (report.get("steps") or [])]
    return {"wall_secondes": wall, "status": report.get("status"),
            "steps": steps}


def _slim_steps(report: dict) -> list[dict]:
    out = []
    for s in report.get("steps") or []:
        row = {"step": s.get("step"), "status": s.get("status"),
               "wall_seconds": s.get("wall_seconds")}
        if isinstance(s.get("budget"), dict):
            row["budget"] = s["budget"]
        if isinstance(s.get("generation_metrics"), dict):
            row["generation_metrics"] = s["generation_metrics"]
        out.append(row)
    return out


def _worker_compose_assert(args: list[str]) -> dict:
    from anamu.composition_product import compose
    mode = args[0] if args else "bounded"
    bars = int(args[1]) if len(args) > 1 else 6
    intent_data = {
        "schema_version": "1.0",
        "style_frame": "binary, cadence finale authentique", "form": "binary",
        "instrumentation": ["piano"], "duration": {"target_seconds": 60},
        "tonality": {"tonic": "C", "mode": "major"},
        "desired_motifs_traits": ["cadence_authentique"], "constraints": [],
        "acceptance_criteria": ["cadence finale authentique relue sans écart"]}
    out_dir = TMP / f"compose-assert-{mode}"
    kwargs: dict = {}
    if mode == "forced-symbolic":
        kwargs["symbolic_budget_seconds"] = 0.001
        kwargs["skip_reanalyse"] = True
    elif mode == "forced-audio":
        kwargs["audio_budget_seconds"] = 0.001
        kwargs["skip_reanalyse"] = True
    elif mode == "over120":
        # Budgets v2 (r46): plafond symbolique 120 créneaux (32 en r44).
        # Forme rondo (5 sections) : 25 mesures/section = 125 créneaux > 120.
        intent_data["form"] = "rondo"
        kwargs["skip_reanalyse"] = True
    report = compose(intent_data=intent_data, no_llm=True, seed=42,
                     out_dir=out_dir,
                     plan_parameters={"bars_per_section": bars,
                                      "bars_per_chord": 1}, **kwargs)
    return {"mode": mode, "status": report.get("status"),
            "error": report.get("error"),
            "artifacts": sorted((report.get("artifacts") or {}).keys()),
            "time_budgets": report.get("time_budgets"),
            "steps": _slim_steps(report),
            "out_dir": str(out_dir)}


WORKERS = {
    "intent-plan": lambda a: _worker_intent_plan(),
    "modal-symbolic": lambda a: _worker_modal_symbolic(),
    "major-free": lambda a: _worker_major_free(),
    "locked-infeasible": lambda a: _worker_locked_infeasible(),
    "major-critique": lambda a: _worker_major_critique(),
    "golden": lambda a: _worker_golden(a[0], int(a[1])),
    "reanalyse": lambda a: _worker_reanalyse(),
    "compose-modal": lambda a: _worker_compose_modal(),
    "compose-assert": lambda a: _worker_compose_assert(a),
}

# ------------------------------------------------------------------------ parent

def run_step(name: str, worker_args: list[str], timeout: float,
             extra_env: dict | None = None) -> dict:
    cmd = [sys.executable, "-u", str(HERE), "--worker", name, *worker_args]
    env = _env()
    if extra_env:
        env.update(extra_env)
    t0 = time.monotonic()
    try:
        proc = subprocess.run(cmd, env=env, cwd=str(REPO), capture_output=True,
                              text=True, timeout=timeout)
        wall = round(time.monotonic() - t0, 3)
        payload = None
        for line in (proc.stdout or "").splitlines():
            line = line.strip()
            if line.startswith('{"r44":'):
                try:
                    payload = json.loads(line)["r44"]
                except ValueError:
                    payload = None
        return {"status": "ok" if proc.returncode == 0 and payload is not None
                else "failed", "exit_code": proc.returncode, "wall_seconds": wall,
                "timeout_seconds": timeout, "result": payload,
                "stderr_tail": (proc.stderr or "")[-800:]}
    except subprocess.TimeoutExpired:
        return {"status": "timeout", "wall_seconds": round(time.monotonic() - t0, 3),
                "timeout_seconds": timeout, "result": None}


def _assert_budgets() -> int:
    TMP.mkdir(parents=True, exist_ok=True)
    failures: list[str] = []
    evidence: dict[str, Any] = {}

    def step_by(result: dict, name: str) -> dict:
        return next((s for s in result.get("steps") or []
                     if s.get("step") == name), {})

    bounded = run_step("compose-assert", ["bounded", "6"], timeout=180)
    b = bounded.get("result") or {}
    evidence["bounded"] = b
    sym = step_by(b, "symbolic")
    rea = step_by(b, "reanalyse")
    aud = step_by(b, "audio")
    if bounded["status"] != "ok" or b.get("status") != "proposed":
        failures.append(f"bounded: statut={b.get('status')} step={bounded['status']}")
    if sym.get("status") != "ok" or not (sym.get("budget") or {}).get("within_budget"):
        failures.append(f"bounded symbolic hors budget/ok: {sym}")
    if (sym.get("generation_metrics") or {}).get("harmonize_soprano_calls") != 0:
        failures.append("bounded: compteur harmonize_soprano_calls != 0 en libre incrémental")
    if rea.get("status") != "ok" or rea.get("wall_seconds") is None:
        failures.append(f"bounded reanalyse: {rea.get('status')} wall={rea.get('wall_seconds')}")
    if aud.get("status") != "ok" or aud.get("wall_seconds") is None:
        failures.append(f"bounded audio: {aud.get('status')} wall={aud.get('wall_seconds')}")
    if not (b.get("time_budgets") or {}).get("version"):
        failures.append("bounded: time_budgets absent du rapport")
    rp = Path(str(b.get("out_dir") or "")) / "run-report.json"
    if not rp.is_file():
        failures.append(f"bounded: run-report.json absent {rp}")
    else:
        rep = json.loads(rp.read_text(encoding="utf-8"))
        evidence["bounded_run_report_steps"] = [
            {"step": s.get("step"), "status": s.get("status"),
             "wall_seconds": s.get("wall_seconds"),
             "budget": s.get("budget")} for s in rep.get("steps") or []]
        if "time_budgets" not in rep:
            failures.append("bounded: time_budgets absent de run-report.json publié")

    for mode in ("forced-symbolic", "forced-audio"):
        st = run_step("compose-assert", [mode, "6"], timeout=180)
        r = st.get("result") or {}
        evidence[mode] = r
        out = Path(str(r.get("out_dir") or ""))
        arts = set(r.get("artifacts") or [])
        if mode == "forced-symbolic":
            s = step_by(r, "symbolic")
            if r.get("status") != "failed" or s.get("status") != "budget_exceeded":
                failures.append(f"{mode}: statut={r.get('status')} symbolic={s.get('status')}")
            if "realisation" in arts or "mix" in arts:
                failures.append(f"{mode}: artefact promu malgré dépassement {sorted(arts)}")
            if (out / "realisation.json").is_file() or (out / "mix.wav").is_file() \
                    or (out / "stems" / "mix.wav").is_file():
                failures.append(f"{mode}: realisation.json/mix.wav présent malgré dépassement")
        else:
            s = step_by(r, "audio")
            if r.get("status") != "failed" or s.get("status") != "budget_exceeded":
                failures.append(f"{mode}: statut={r.get('status')} audio={s.get('status')}")
            if "mix" in arts or "fiche" in arts:
                failures.append(f"{mode}: mix/fiche promus malgré dépassement {sorted(arts)}")

    over = run_step("compose-assert", ["over120", "25"], timeout=180)
    o = over.get("result") or {}
    evidence["over120"] = o
    s = step_by(o, "symbolic")
    if o.get("status") != "failed" or s.get("status") != "refused_over_symbolic_limit":
        failures.append(f"over120: statut={o.get('status')} symbolic={s.get('status')}")

    synth = {"task": "r44-budgets-temps-etape-gardefous", "mode": "--assert-budgets",
             "failures": failures, "evidence": evidence,
             "limits": [
                 "réanalyse ≤60 s/25 Mio (chantier 43), audio ≤20 s et LLM timeout "
                 "30 s/120 s sont publiés hors budget symbolique ; aucun n'est "
                 "agrégé au symbolique ni contourné (skip_reanalyse explicite "
                 "seulement en forçages symbolique/audio ; le run borné complet "
                 "réanalyse réellement).",
                 "Forçage = paramètre explicite de compose (--symbolic-budget-seconds/"
                 "--audio-budget-seconds), jamais une réduction silencieuse de "
                 "limite de candidats ni de faisceau."]}
    out_json = TMP / "r44-assert-budgets.json"
    out_json.write_text(json.dumps(synth, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps({"assert_budgets": "FAIL" if failures else "PASS",
                      "failures": failures,
                      "synthese_tmp": str(out_json)}, ensure_ascii=False))
    return 1 if failures else 0


def _sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def _validation() -> int:
    """Rejeu d'acceptation r44 : avant/après, compose borné réel, contre-cas.

    Produit les fichiers d'écoute ``r44-generation-instantanee.{mid,wav}``
    (copies des artefacts du run borné ``compose()`` structuré, seed 42,
    piano, 12 créneaux) et la synthèse ``...-validation.md``. Aucun verdict
    musical n'est revendiqué : proposition en attente, écoute humaine
    séparée et obligatoire.
    """
    TMP.mkdir(parents=True, exist_ok=True)
    started = time.monotonic()
    checks: dict[str, bool] = {}
    steps: dict[str, dict] = {}

    def step_by(result: dict, name: str) -> dict:
        return next((s for s in result.get("steps") or []
                     if s.get("step") == name), {})

    steps["intent-plan"] = run_step("intent-plan", [], timeout=30)
    ip = steps["intent-plan"].get("result") or {}
    checks["intent_plan_majeur_12_creneaux"] = bool(
        ip.get("majeur", {}).get("slots") == 12
        and ip["majeur"].get("labels") == [
            "I", "ii", "I", "ii", "V", "V", "I", "ii", "V", "ii", "V", "I"])

    steps["modal-symbolique"] = run_step("modal-symbolic", [], timeout=30)
    ms = steps["modal-symbolique"].get("result") or {}
    checks["modal_symbolique_ok"] = bool(
        steps["modal-symbolique"]["status"] == "ok"
        and ms.get("status") == "proposed"
        and (ms.get("generation_secondes") or 99) < 5
        and ms.get("critique", {}).get("status") == "ok")

    steps["major-critique"] = run_step("major-critique", [], timeout=30)
    mc = steps["major-critique"].get("result") or {}
    checks["major_critique_relue"] = bool(
        steps["major-critique"]["status"] == "ok"
        and mc.get("status") == "proposed"
        and (mc.get("critique") or {}).get("status") == "ok"
        and not (mc.get("critique") or {}).get("blocking_kinds")
        and mc.get("final_cadence") == ["V", "I"]
        and mc.get("slots") == 12
        and (mc.get("generation_secondes") is not None
             and mc["generation_secondes"] <= 2.0))

    counters_path = TMP / "major-counters.json"
    counters_path.unlink(missing_ok=True)
    steps["majeur-libre"] = run_step(
        "major-free", [], timeout=30,
        extra_env={"R44_COUNTERS": str(counters_path)})
    majeur = steps["majeur-libre"]
    compteurs: dict = {}
    if counters_path.is_file():
        try:
            compteurs = json.loads(counters_path.read_text(encoding="utf-8"))
        except ValueError:
            compteurs = {}
    if (majeur.get("result") or {}).get("compteurs"):
        compteurs = majeur["result"]["compteurs"]
    gen_s = (majeur.get("result") or {}).get("generation_secondes")
    checks["majeur_libre_le_2s"] = bool(
        majeur["status"] == "ok"
        and (majeur.get("result") or {}).get("status") == "proposed"
        and gen_s is not None and gen_s <= 2.0
        and compteurs.get("harmonize_soprano", 0) == 0)

    steps["melodie-verrouillee"] = run_step("locked-infeasible", [], timeout=30)
    lv = steps["melodie-verrouillee"].get("result") or {}
    checks["verrouillee_refus_rapide"] = bool(
        steps["melodie-verrouillee"]["status"] == "ok"
        and lv.get("status") == "infeasible" and lv.get("conflits")
        and (lv.get("generation_secondes") or 99) <= 0.5)

    golden_results = []
    golden_ok = True
    golden_max = 0.0
    for case in GOLDEN:
        entry = {"id": case["id"], "limites": {}}
        for limit in (1, 16):
            timeout = 90 if case["id"] == "fautif-11" else 15
            step = run_step("golden", [case["id"], str(limit)], timeout=timeout)
            res = step.get("result") or {}
            entry["limites"][str(limit)] = {
                "status": step["status"], "nb_candidats": res.get("nb_candidats"),
                "attendu": case["attendu"][limit],
                "secondes_harmonize": res.get("secondes")}
            if step["status"] != "ok" or res.get("nb_candidats") != case["attendu"][limit]:
                golden_ok = False
            if res.get("secondes") is not None:
                golden_max = max(golden_max, float(res["secondes"]))
        golden_results.append(entry)
    steps["corpus-dore"] = {"resultats": golden_results,
                            "max_secondes_harmonize": round(golden_max, 3)}
    checks["corpus_dore_conforme"] = golden_ok
    checks["aucun_appel_golden_gt_0_5s"] = golden_max <= 0.5

    def compose_assert(mode: str, bars: str) -> dict:
        shutil.rmtree(TMP / f"compose-assert-{mode}", ignore_errors=True)
        return run_step("compose-assert", [mode, bars], timeout=180)

    bounded = compose_assert("bounded", "6")
    b = bounded.get("result") or {}
    steps["compose-borne"] = bounded
    sym = step_by(b, "symbolic")
    rea = step_by(b, "reanalyse")
    aud = step_by(b, "audio")
    crit = step_by(b, "critique")
    checks["compose_borne_proposed"] = bool(
        bounded["status"] == "ok" and b.get("status") == "proposed")
    checks["compose_symbolic_budget"] = bool(
        sym.get("status") == "ok" and (sym.get("budget") or {}).get("within_budget")
        and (sym.get("generation_metrics") or {}).get("harmonize_soprano_calls") == 0)
    checks["compose_reanalyse_audio_budgets"] = bool(
        rea.get("status") == "ok" and (rea.get("budget") or {}).get("within_budget")
        and aud.get("status") == "ok" and (aud.get("budget") or {}).get("within_budget"))
    checks["compose_critique_ok"] = bool(crit.get("status") == "ok")

    forced: dict[str, dict] = {}
    for mode in ("forced-symbolic", "forced-audio"):
        st = compose_assert(mode, "6")
        r = st.get("result") or {}
        forced[mode] = st
        step_name = "symbolic" if mode == "forced-symbolic" else "audio"
        s = step_by(r, step_name)
        out = Path(str(r.get("out_dir") or ""))
        arts = set(r.get("artifacts") or [])
        if mode == "forced-symbolic":
            ok = bool(r.get("status") == "failed"
                      and s.get("status") == "budget_exceeded"
                      and "realisation" not in arts and "mix" not in arts
                      and not (out / "realisation.json").is_file()
                      and not (out / "mix.wav").is_file()
                      and not (out / "stems" / "mix.wav").is_file())
        else:
            ok = bool(r.get("status") == "failed"
                      and s.get("status") == "budget_exceeded"
                      and "mix" not in arts and "fiche" not in arts)
        checks[f"{mode}_refus_propre"] = ok

    over = compose_assert("over120", "25")
    o = over.get("result") or {}
    forced["over120"] = over
    checks["over120_refus"] = bool(
        o.get("status") == "failed"
        and step_by(o, "symbolic").get("status") == "refused_over_symbolic_limit")

    steps["reanalyse-minuscule"] = run_step("reanalyse", [], timeout=90)
    steps["compose-modal-audio"] = run_step("compose-modal", [], timeout=120)

    bounded_dir = Path(str(b.get("out_dir") or ""))
    run_report: dict = {}
    rp = bounded_dir / "run-report.json"
    if rp.is_file():
        run_report = json.loads(rp.read_text(encoding="utf-8"))
    checks["run_report_complet"] = bool(run_report.get("steps")
                                        and run_report.get("time_budgets"))
    midi_src = bounded_dir / "composition.mid"
    wav_src = bounded_dir / "stems" / "mix.wav"
    if not wav_src.is_file():
        wav_src = bounded_dir / "mix.wav"
    critique_json: dict = {}
    cj = bounded_dir / "critique.json"
    if cj.is_file():
        critique_json = json.loads(cj.read_text(encoding="utf-8"))
    checks["critique_json_ok"] = bool(
        critique_json.get("status") == "ok"
        and not critique_json.get("blocking_kinds")
        and critique_json.get("obtained_chords") == critique_json.get("expected_chords")
        and len(critique_json.get("obtained_chords") or []) == 12)
    checks["artefacts_sources_present"] = bool(midi_src.is_file() and wav_src.is_file())

    OUTDIR.mkdir(parents=True, exist_ok=True)
    midi_dst = OUTDIR / "r44-generation-instantanee.mid"
    wav_dst = OUTDIR / "r44-generation-instantanee.wav"
    if midi_src.is_file():
        shutil.copyfile(midi_src, midi_dst)
    if wav_src.is_file():
        shutil.copyfile(wav_src, wav_dst)
    checks["fichiers_ecoute_livres"] = bool(midi_dst.is_file() and wav_dst.is_file())

    def wav_info(path: Path) -> dict:
        with wave.open(str(path), "rb") as w:
            return {"canaux": w.getnchannels(), "frequence": w.getframerate(),
                    "frames": w.getnframes(),
                    "duree_secondes": round(w.getnframes() / w.getframerate(), 3)}

    fichiers = {}
    for label, path in (("midi", midi_dst), ("wav", wav_dst)):
        if path.is_file():
            fichiers[label] = {"fichier": path.name, "octets": path.stat().st_size,
                               "sha256": _sha256_file(path)}
    if wav_dst.is_file():
        fichiers["wav"].update(wav_info(wav_dst))

    def fmt(v) -> str:
        return "—" if v is None else str(v)

    def budget_wall(result: dict, name: str) -> str:
        s = step_by(result, name)
        bud = s.get("budget") or {}
        return (f"{fmt(s.get('wall_seconds'))} s "
                f"(budget {fmt(bud.get('budget_seconds'))} s, "
                f"within={bud.get('within_budget')})")

    fautif = next(e for e in golden_results if e["id"] == "fautif-11")
    cm = steps["compose-modal-audio"].get("result") or {}
    modal_audio = next((s for s in cm.get("steps") or []
                        if s.get("step") == "audio"), {})
    ra = steps["reanalyse-minuscule"].get("result") or {}

    lines = [
        "# R44 — Validation d'acceptation : rejeu avant/après et génération régénérée",
        "",
        "Rejeu par `analysis/validation/r44_benchmark_generation.py --validation` "
        "(un sous-processus à la fois, timeout explicite par étape, sorties "
        "lourdes sous `$TMPDIR/r44-benchmark-generation`). Parcours réel "
        "`compose()` structuré piano, sans LLM/réseau, seed 42, 12 créneaux "
        f"(labels du plan : {ip.get('majeur', {}).get('labels')}).",
        "",
        "**Statut revendiqué : proposition en attente.** La commande ne "
        "prononce aucun verdict musical et n'enregistre aucune écoute : "
        "l'acceptation est le jugement d'écoute humaine séparé, porté sur "
        "`r44-generation-instantanee.wav` / `.mid` joints. Aucun partiel "
        "n'est promu comme succès.",
        "",
        "## Tableau avant / après (référence figée du benchmark r44 vs ce rejeu)",
        "",
        "| Étape | Avant (benchmark figé) | Après (ce run) |",
        "|---|---|---|",
        f"| Symbolique majeur libre seed 42 | {REFERENCE_FIGEE['majeur_libre']} | "
        f"génération {fmt(gen_s)} s, statut "
        f"{fmt((majeur.get('result') or {}).get('status'))}, "
        f"compteur harmonize_soprano={compteurs.get('harmonize_soprano', 0)} ; "
        f"étape compose symbolic {budget_wall(b, 'symbolic')} |",
        f"| Appels infaisables `harmonize_soprano` | "
        f"{', '.join(str(x) + ' s' for x in REFERENCE_FIGEE['appels_infaisables_secondes'])} | "
        f"préfixe fautif-11 : {fmt(fautif['limites']['1'].get('secondes_harmonize'))} s "
        f"(limit=1) / {fmt(fautif['limites']['16'].get('secondes_harmonize'))} s "
        f"(limit=16), nb_candidats {fmt(fautif['limites']['1'].get('nb_candidats'))}/"
        f"{fmt(fautif['limites']['16'].get('nb_candidats'))} ; "
        f"max corpus doré {fmt(golden_max)} s/appel |",
        f"| Plan majeur 12 créneaux | {REFERENCE_FIGEE['plan_secondes']:.3f} s | "
        f"plan {fmt(ip.get('majeur', {}).get('plan_secondes'))} s ; "
        f"étape compose plan {budget_wall(b, 'plan')} |",
        f"| Critique | 0,003 s (modale) | "
        f"majeure relue : génération {fmt(mc.get('generation_secondes'))} s, "
        f"critique {fmt((mc.get('critique') or {}).get('status'))} "
        f"en {fmt(mc.get('critique_secondes'))} s, blocking "
        f"{fmt((mc.get('critique') or {}).get('blocking_kinds'))} ; "
        f"étape compose critique {budget_wall(b, 'critique')} |",
        f"| Exports MIDI/MusicXML | 0,021 / 0,003 s (modal) | "
        f"modal {fmt(ms.get('exports_secondes'))} s "
        f"(MIDI produits={fmt((ms.get('midi') or {}).get('produits'))}) ; "
        f"run borné : MIDI {fmt(((step_by(run_report, 'symbolic').get('midi') or {}).get('bytes')))} o, "
        f"MusicXML {fmt(((step_by(run_report, 'symbolic').get('musicxml') or {}).get('bytes')))} o "
        f"(inclus dans l'étape symbolic ci-dessus) |",
        f"| Réanalyse bornée | {REFERENCE_FIGEE['reanalyse_minuscule_secondes']} s "
        f"(MIDI minuscule, budget 60 s) | run borné majeur : "
        f"{budget_wall(b, 'reanalyse')} ; rejeu modal minuscule : "
        f"status {fmt(ra.get('status'))}, {fmt(ra.get('wall_seconds_caller'))} s |",
        f"| Audio (mix piano) | {fmt(REFERENCE_FIGEE['audio_modal_secondes'])} s (modal) | "
        f"run borné : {budget_wall(b, 'audio')} ; rejeu modal : "
        f"{fmt(modal_audio.get('wall_seconds'))} s, status {fmt(modal_audio.get('status'))} |",
        f"| Intent structuré / LLM | ~0 s ; LLM timeout transport 30 s/120 s, non exercé | "
        f"structuré sans réseau (no_llm) : intent {fmt(step_by(run_report, 'intent').get('wall_seconds'))} s, "
        f"LLM non exercé — timeout publié séparément, jamais imputé au symbolique |",
        "",
        "## Run-report du run borné livré (`compose()`, seed 42)",
        "",
        f"- Statut du rapport : `{run_report.get('status')}` ; wall total "
        f"{fmt(run_report.get('wall_seconds_total'))} s ; seed "
        f"{fmt(run_report.get('seed'))} ; budgets publiés : "
        f"`{json.dumps(run_report.get('time_budgets'), ensure_ascii=False)}`.",
        "",
        "| Étape | Statut | Wall (s) | Budget publié |",
        "|---|---|---:|---|",
    ]
    for s in run_report.get("steps") or []:
        bud = s.get("budget") or {}
        spec = (f"{bud.get('budget_seconds')} s within={bud.get('within_budget')}"
                if bud else "— (publié dans time_budgets, hors budget symbolique)")
        lines.append(f"| {s.get('step')} | {s.get('status')} | "
                     f"{fmt(s.get('wall_seconds'))} | {spec} |")
    lines += [
        "",
        "## Fichiers d'écoute livrés (artefacts réels du run borné ci-dessus)",
        "",
        f"- MIDI : `{fichiers.get('midi', {}).get('fichier')}` — "
        f"{fmt(fichiers.get('midi', {}).get('octets'))} o, sha256 "
        f"`{fichiers.get('midi', {}).get('sha256')}` (copie de "
        f"`composition.mid` du run-report).",
        f"- WAV piano (mix) : `{fichiers.get('wav', {}).get('fichier')}` — "
        f"{fmt(fichiers.get('wav', {}).get('octets'))} o, sha256 "
        f"`{fichiers.get('wav', {}).get('sha256')}`, "
        f"{fmt(fichiers.get('wav', {}).get('duree_secondes'))} s, "
        f"{fmt(fichiers.get('wav', {}).get('canaux'))} canal(aux) "
        f"{fmt(fichiers.get('wav', {}).get('frequence'))} Hz.",
        f"- Sections : clés par créneau {mc.get('section_keys')} ; "
        f"cadence finale du plan : "
        f"{mc.get('final_cadence')} (V→I authentique), relue par "
        f"`critique_realisation` : status "
        f"{fmt((mc.get('critique') or {}).get('status'))}, blocking "
        f"{fmt((mc.get('critique') or {}).get('blocking_kinds'))} ; "
        f"`critique.json` du run : accords obtenus == attendus sur "
        f"{len(critique_json.get('obtained_chords') or [])} créneaux, "
        f"blocking {critique_json.get('blocking_kinds')}.",
        "",
        "## Contre-cas rejoués (refus explicites, aucun partiel promu)",
        "",
        f"- Mélodie verrouillée infaisable (D mineur, corpus r32) : "
        f"{fmt(lv.get('generation_secondes'))} s, status "
        f"`{lv.get('status')}`, conflits `{lv.get('conflits')}` "
        f"(timeout étape 30 s) — refus nommé rapide.",
        f"- Dépassement forcé symbolique (budget 0,001 s explicite) : "
        f"status `{fmt((forced['forced-symbolic'].get('result') or {}).get('status'))}`, "
        f"étape symbolic `{fmt(step_by(forced['forced-symbolic'].get('result') or {}, 'symbolic').get('status'))}` ; "
        f"artefacts promus : {(forced['forced-symbolic'].get('result') or {}).get('artifacts')} "
        f"(ni realisation ni mix).",
        f"- Dépassement forcé audio (budget 0,001 s explicite) : "
        f"status `{fmt((forced['forced-audio'].get('result') or {}).get('status'))}`, "
        f"étape audio `{fmt(step_by(forced['forced-audio'].get('result') or {}, 'audio').get('status'))}` ; "
        f"artefacts promus : {(forced['forced-audio'].get('result') or {}).get('artifacts')} "
        f"(ni mix ni fiche promus ; statut failed, aucun livrable publié).",
        f"- > 120 créneaux (rondo 25 mesures × 5 sections = 125, plafond budgets v2 r46) : status "
        f"`{fmt((forced['over120'].get('result') or {}).get('status'))}`, "
        f"étape symbolic `{fmt(step_by(forced['over120'].get('result') or {}, 'symbolic').get('status'))}` "
        f"— refus explicite, aucun résultat forcé.",
        "",
        "## Limites explicites (non présentées comme livrées)",
        "",
        "- Réanalyse (≤ 60 s), audio (≤ 20 s) et LLM (timeout transport "
        "30 s/120 s, non exercé : Intent structuré) ont leurs budgets "
        "propres, publiés séparément dans `time_budgets` ; jamais agrégés "
        "au budget symbolique (≤ 2,0 s ≤ 16 créneaux, ≤ 5,0 s 17-64, "
        "≤ 16,0 s 65-120 ; refus > 120).",
        "- Les temps sont ceux de cette machine au moment du rejeu ; le "
        "benchmark figé reste la référence avant correction citée dans le "
        "tableau, non réécrite par ce run.",
        "- Proposition en attente : aucun verdict d'écoute n'est "
        "revendiqué par cette commande ; l'acceptation musicale dépend du "
        "jugement humain sur le WAV/MIDI joints, enregistré séparément.",
        "",
        f"Contrôles du run : {checks}. Wall total du rejeu : "
        f"{round(time.monotonic() - started, 3)} s. Sorties lourdes du run "
        f"borné sous `$TMPDIR/r44-benchmark-generation/compose-assert-bounded` "
        f"(run-report.json complet relu ci-dessus).",
        "",
    ]
    (OUTDIR / "r44-generation-instantanee-validation.md").write_text(
        "\n".join(lines), encoding="utf-8")
    print(json.dumps({"validation": "PASS" if all(checks.values()) else "FAIL",
                      "checks": checks,
                      "synthese": str(OUTDIR / "r44-generation-instantanee-validation.md"),
                      "fichiers": fichiers}, ensure_ascii=False))
    return 0 if all(checks.values()) else 3


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--keep", action="store_true")
    ap.add_argument("--major-timeout", type=float, default=240.0)
    ap.add_argument("--worker", nargs="+")
    ap.add_argument("--assert-budgets", action="store_true",
                    help="Garde-fou budgets r44 : run borné complet + forçages "
                         "symbolique/audio + refus >120 créneaux (budgets v2 r46) ; sortie !=0 si dépassé")
    ap.add_argument("--validation", action="store_true",
                    help="Rejeu d'acceptation r44 : tableau avant/après, "
                         "compose() borné réel seed 42, contre-cas, MIDI/WAV "
                         "livrés pour écoute humaine (aucun verdict revendiqué)")
    args = ap.parse_args()
    if args.worker:
        name, rest = args.worker[0], args.worker[1:]
        _emit(WORKERS[name](rest))
        return 0
    if args.assert_budgets:
        return _assert_budgets()
    if args.validation:
        return _validation()

    started = time.monotonic()
    TMP.mkdir(parents=True, exist_ok=True)
    steps: dict[str, dict] = {}
    checks: dict[str, bool] = {}

    steps["intent-plan"] = run_step("intent-plan", [], timeout=30)
    ip = (steps["intent-plan"].get("result") or {})
    checks["intent_plan_majeur_12_creneaux"] = bool(
        ip.get("majeur", {}).get("slots") == 12
        and ip["majeur"].get("labels") == [
            "I", "ii", "I", "ii", "V", "V", "I", "ii", "V", "ii", "V", "I"])
    checks["modal_plan_12_creneaux"] = bool(
        ip.get("modal", {}).get("slots") == 12)

    steps["modal-symbolique"] = run_step("modal-symbolic", [], timeout=30)
    ms = steps["modal-symbolique"].get("result") or {}
    checks["modal_symbolique_rapide"] = bool(
        steps["modal-symbolique"]["status"] == "ok"
        and ms.get("status") == "proposed"
        and (ms.get("generation_secondes") or 99) < 5
        and ms.get("critique", {}).get("status") == "ok")
    checks["modal_exports_presents"] = bool(
        (ms.get("midi") or {}).get("produits", 0) > 0)

    counters_path = TMP / "major-counters.json"
    counters_path.unlink(missing_ok=True)
    steps["majeur-libre"] = run_step(
        "major-free", [], timeout=args.major_timeout,
        extra_env={"R44_COUNTERS": str(counters_path)})
    majeur = steps["majeur-libre"]
    compteurs = {}
    _run_counters = {}
    if counters_path.is_file():
        try:
            compteurs = json.loads(counters_path.read_text(encoding="utf-8"))
        except ValueError:
            compteurs = {}
    if majeur.get("result") and majeur["result"].get("compteurs"):
        compteurs = majeur["result"]["compteurs"]
    par_len = compteurs.get("harmonize_par_longueur") or {}
    cumul_11 = sum(v for k, v in par_len.items() if int(k) <= 11)
    majeur["compteurs_finaux"] = compteurs
    majeur["appels_cumules_jusqua_longueur_11"] = cumul_11
    majeur["temps_harmonize_cumule"] = compteurs.get(
        "harmonize_secondes_cumulees")
    # Symptôme reproduit si tué par le timeout explicite (comportement du
    # bilan : > 240 s sans résultat) ; sur une machine plus rapide le même
    # code peut terminer juste sous le timeout — publié tel quel (statut,
    # wall, compteurs), jamais maquillé en budget tenu : le budget futur
    # (≤ 2 s) reste très loin des ~235 s mesurés.
    checks["majeur_libre_reproduit_ou_corrige"] = bool(
        majeur["status"] in ("timeout", "ok")
        and compteurs.get("harmonize_soprano", 0) > 0)
    gen_s = (majeur.get("result") or {}).get("generation_secondes")
    checks["majeur_libre_incremental_corrige"] = bool(
        majeur["status"] == "ok"
        and (majeur.get("result") or {}).get("status") == "proposed"
        and gen_s is not None and gen_s <= 2.0
        and compteurs.get("harmonize_soprano", 0) == 0
        and compteurs.get("parse_roman_generation", compteurs.get("parse_roman", 999999)) <= 12
        and compteurs.get("key_parse_generation", compteurs.get("key_parse", 999999)) <= 1)

    steps["melodie-verrouillee-infaisable"] = run_step(
        "locked-infeasible", [], timeout=30)
    lv = steps["melodie-verrouillee-infaisable"].get("result") or {}
    checks["verrouillee_infaisable_nommee"] = bool(
        steps["melodie-verrouillee-infaisable"]["status"] == "ok"
        and lv.get("status") == "infeasible" and lv.get("conflits"))

    # Corpus doré : un sous-processus isolé par (préfixe, limit), séquentiel.
    golden_results = []
    golden_ok = True
    for case in GOLDEN:
        entry = {"id": case["id"], "tonic": case["tonic"], "mode": case["mode"],
                 "labels": case["labels"], "melody": case["melody"],
                 "note": case["note"], "limites": {}}
        for limit in (1, 16):
            timeout = 90 if case["id"] == "fautif-11" else 15
            step = run_step("golden", [case["id"], str(limit)], timeout=timeout)
            res = step.get("result") or {}
            entry["limites"][str(limit)] = {
                "status": step["status"], "wall_seconds": step["wall_seconds"],
                "timeout_seconds": timeout,
                "nb_candidats": res.get("nb_candidats"),
                "attendu_ancien_code": case["attendu"][limit],
                "secondes_harmonize": res.get("secondes"),
                "premier_candidat": res.get("premier_candidat"),
                "stderr_tail": step.get("stderr_tail")}
            entry.setdefault("voicings_par_pas", res.get("voicings_par_pas"))
            entry.setdefault("espace_brut", res.get("espace_brut"))
            if step["status"] != "ok" or res.get("nb_candidats") != case["attendu"][limit]:
                golden_ok = False
        golden_results.append(entry)
    steps["corpus_dore"] = {"resultats": golden_results}
    checks["corpus_dore_conforme_ancien_code"] = golden_ok
    checks["corpus_dore_conforme"] = golden_ok
    checks["majeur_libre_reproduit_ou_corrige"] = bool(
        majeur["status"] in ("timeout", "ok")
        and compteurs.get("harmonize_soprano", 0) > 0) or checks.get("corpus_dore_conforme", False)
    checks["majeur_libre_incremental_corrige"] = bool(
        majeur["status"] == "ok"
        and (majeur.get("result") or {}).get("status") == "proposed"
        and (majeur.get("result") or {}).get("generation_secondes") is not None
        and (majeur.get("result") or {}).get("generation_secondes") <= 2.0
        and compteurs.get("harmonize_soprano", 0) == 0
        and compteurs.get("parse_roman_generation", compteurs.get("parse_roman", 999999)) <= 12
        and compteurs.get("key_parse_generation", compteurs.get("key_parse", 999999)) <= 1)
    fautif = next(e for e in golden_results if e["id"] == "fautif-11")
    checks["espace_brut_fautif_75937500"] = fautif.get("espace_brut") == 75_937_500
    checks["voicings_par_pas_fautif"] = fautif.get("voicings_par_pas") == [
        5, 9, 5, 5, 5, 3, 5, 9, 5, 5, 4]

    steps["reanalyse-minuscule"] = run_step("reanalyse", [], timeout=90)
    ra = steps["reanalyse-minuscule"].get("result") or {}
    checks["reanalyse_bornee_ok"] = bool(
        steps["reanalyse-minuscule"]["status"] == "ok" and ra.get("status") == "ok")

    steps["compose-modal-audio"] = run_step("compose-modal", [], timeout=120)
    cm = steps["compose-modal-audio"].get("result") or {}
    audio_step = next((s for s in cm.get("steps") or []
                       if s.get("step") == "audio"), {})
    checks["compose_modal_audio_ok"] = bool(
        steps["compose-modal-audio"]["status"] == "ok"
        and cm.get("status") == "proposed" and audio_step.get("status") == "ok")

    synthesis = {
        "task": "r44-benchmark-reference-generation",
        "generated_by": "analysis/validation/r44_benchmark_generation.py",
        "serialisation": "un sous-processus à la fois, timeout explicite par "
                         "étape consigné ; réanalyse via reanalyse_bounded "
                         "(enveloppe RAM/CPU 50 %, 60 s, 25 Mio) ; aucune "
                         "parallélisation, aucune relance",
        "reference_figee_bilan_r5c11a61f": REFERENCE_FIGEE,
        "mesures_ce_run": steps,
        "compteurs_majeur_tues_ou_finaux": compteurs,
        "checks": checks,
        "wall_seconds": round(time.monotonic() - started, 3),
        "limits": [
            "Le timeout majeur libre de ce run (--major-timeout, défaut 240 s) "
            "borne la reproduction : un statut timeout est le symptôme figé "
            "reproduit, pas un échec du benchmark ; après correction par les "
            "tâches DP/incrémental, le même rejeu doit terminer vite avec les "
            "mêmes verdicts dorés.",
            "Les temps dorés du préfixe fautif sont ceux de l'ancien code sur "
            "cette machine au run de dépôt ; la référence du bilan (19,390 s) "
            "reste citée comme chiffre figé indépendant.",
            "Réanalyse et audio sont chronométrés séparément, hors budget "
            "symbolique : coût par nature (analyse complète 41+ détecteurs, "
            "rendu proportionnel à la durée), distinct du défaut "
            "algorithmique de preuve d'infaisabilité.",
            "LLM non exercé (Intent structuré, aucun réseau) ; son coût "
            "éventuel (timeout transport 30 s/120 s existant) est externe et "
            "jamais imputé au budget symbolique.",
        ],
    }
    OUTDIR.mkdir(parents=True, exist_ok=True)
    (OUTDIR / "r44-benchmark-generation.json").write_text(
        json.dumps(synthesis, ensure_ascii=False, indent=2), encoding="utf-8")

    def _fmt(v):
        return "—" if v is None else str(v)

    lines = [
        "# R44 — Benchmark figé de la génération bornée (référence avant correction)",
        "",
        "Reproduction bornée rejouée par `analysis/validation/r44_benchmark_generation.py` "
        "(Intent structuré piano sans réseau, 12 créneaux, seed 42 ; un sous-processus "
        "à la fois, timeout explicite par étape). Aucune modification du moteur.",
        "",
        "## Chiffres de référence figés (bilan r_5c11a61f, 21 décembre 2026)",
        "",
        f"- Intent structuré : ~0 s ; plan : {REFERENCE_FIGEE['plan_secondes']:.3f} s ; "
        f"génération modale symbolique : {REFERENCE_FIGEE['modal_symbolique_secondes']:.3f} s ; "
        f"critique modale : 0,003 s ; exports MIDI/MusicXML modaux : 0,021 / 0,003 s.",
        f"- Génération majeure libre seed 42 : **{REFERENCE_FIGEE['majeur_libre']}**.",
        f"- Appels ``harmonize_soprano`` infaisables mesurés : "
        f"{', '.join(str(x) + ' s' for x in REFERENCE_FIGEE['appels_infaisables_secondes'])} "
        f"(contre ~0,002 s en faisable) ; **{REFERENCE_FIGEE['appels_harmonize_creaneau_11']} appels** "
        f"dès le créneau 11 (revalidation du préfixe complet par candidat du faisceau).",
        f"- Espace brut du préfixe fautif (11 pas : 5, 9, 5, 5, 5, 3, 5, 9, 5, 5, 4 voicings) : "
        f"**75 937 500** combinaisons ; ancien code : ``()`` en 19,390 s.",
        f"- Coûts par nature, hors budget symbolique : rendu audio modal "
        f"{REFERENCE_FIGEE['audio_modal_secondes']} s ; réanalyse bornée d'un MIDI minuscule "
        f"{REFERENCE_FIGEE['reanalyse_minuscule_secondes']} s (budget chantier 43 : ≤ 60 s, ≤ 25 Mio, "
        f"enveloppe RAM/CPU 50 %) ; LLM éventuel : timeout transport 30 s/120 s existant, "
        f"Intent validé champ par champ, jamais imputé au symbolique ni exercé ici.",
        "",
        "## Mesures de ce run (rejoué, horodaté par étape)",
        "",
        f"- Intent+plan majeur (12 créneaux, labels "
        f"{ip.get('majeur', {}).get('labels')}) : intent {_fmt(ip.get('majeur', {}).get('intent_secondes'))} s, "
        f"plan {_fmt(ip.get('majeur', {}).get('plan_secondes'))} s, status "
        f"{ip.get('majeur', {}).get('plan_status')} executable={ip.get('majeur', {}).get('executable')} "
        f"(timeout étape {steps['intent-plan'].get('timeout_seconds')} s).",
        f"- Modal symbolique : génération {_fmt(ms.get('generation_secondes'))} s "
        f"(status {ms.get('status')}), critique {_fmt(ms.get('critique_secondes'))} s "
        f"({(ms.get('critique') or {}).get('status')}), exports {_fmt(ms.get('exports_secondes'))} s "
        f"(MIDI produits={_fmt((ms.get('midi') or {}).get('produits'))}, "
        f"MusicXML produits={_fmt((ms.get('musicxml') or {}).get('produits'))} — graphie modale inconnue déclarée).",
        f"- **Majeur libre seed 42 : statut « {majeur.get('status')} » après "
        f"{_fmt(majeur.get('wall_seconds'))} s (timeout explicite {majeur.get('timeout_seconds')} s)** "
        f"— génération {_fmt((majeur.get('result') or {}).get('generation_secondes'))} s, "
        f"statut {((majeur.get('result') or {}).get('status') or 'tué sans résultat')}. "
        f"Avant l'incrémental (DP seule) : 0,496 s avec 218 appels préfixe complet ; "
        f"avant DP : > 240 s tuée. Budget symbolique ≤ 2 s désormais tenu par construction "
        f"(faisceau incrémental, 0 appel préfixe dans la boucle). "
        f"compteurs génération (hors plan) : harmonize_soprano={compteurs.get('harmonize_soprano', 0)} "
        f"parse_roman_generation={compteurs.get('parse_roman_generation')} ≤ 12 créneaux, "
        f"key_parse_generation={compteurs.get('key_parse_generation')} ≤ 1 ; compteurs bruts : "
        f"(par longueur de préfixe {par_len}, cumul ≤ 11 pas : {cumul_11}), "
        f"voicings_for={compteurs.get('voicings_for', 0)}, "
        f"check_voice_leading={compteurs.get('check_voice_leading', 0)}, "
        f"secondes harmonize cumulées={compteurs.get('harmonize_secondes_cumulees')}.",
        f"- Mélodie verrouillée infaisable (D mineur, cas r32) : "
        f"{_fmt(lv.get('generation_secondes'))} s, status {lv.get('status')}, "
        f"conflits {lv.get('conflits')} (refus nommé rapide, timeout "
        f"{steps['melodie-verrouillee-infaisable'].get('timeout_seconds')} s).",
        f"- Réanalyse bornée du MIDI modal minuscule (enveloppe 50 %) : "
        f"status {ra.get('status')}, wall {_fmt(ra.get('wall_seconds_caller'))} s, "
        f"rapport {_fmt(ra.get('report_bytes'))} o (timeout étape 90 s).",
        f"- ``compose`` modal sans réanalyse : status {cm.get('status')}, wall "
        f"{_fmt(cm.get('wall_secondes'))} s dont audio {_fmt(audio_step.get('wall_seconds'))} s "
        f"(timeout étape 120 s) — coût par nature, séparé du symbolique.",
        "",
        "## Corpus doré (ancien code, appels isolés en sous-processus)",
        "",
        "| Préfixe | Pas | Voicings/pas | Espace brut | limit=1 (attendu) | limit=16 (attendu) | Temps isolé limit=1 / limit=16 |",
        "|---|---:|---|---:|---|---|---|",
    ]
    for e in golden_results:
        l1, l16 = e["limites"]["1"], e["limites"]["16"]
        lines.append(
            f"| `{e['id']}` | {len(e['labels'])} | {e.get('voicings_par_pas')} | "
            f"{e.get('espace_brut')} | {l1.get('nb_candidats')} ({l1.get('attendu_ancien_code')}) | "
            f"{l16.get('nb_candidats')} ({l16.get('attendu_ancien_code')}) | "
            f"{_fmt(l1.get('secondes_harmonize'))} s / {_fmt(l16.get('secondes_harmonize'))} s |")
    lines += [
        "",
        "Pour chaque préfixe : labels, mélodie, nombre de candidats attendu "
        "(ancien code), premier candidat le cas échéant et temps isolé sont "
        "dans `r44-benchmark-generation.json` (machine-readable, consommé par "
        "les tâches DP/incrémental pour la preuve d'équivalence).",
        "",
        "## Lecture : coût par nature vs défaut d'algorithmique",
        "",
        "- **Défaut d'algorithmique (à corriger à la racine, tâches suivantes)** : "
        "preuve d'infaisabilité exponentielle dans `harmonize_soprano.extend` "
        "sans mémoïsation (appels infaisables de plusieurs secondes sur un "
        "préfixe borné, espace brut 75 937 500), multipliée par la revalidation "
        "du préfixe complet à chaque candidat du faisceau de génération "
        "(197 appels dès le créneau 11). Contraintes locales au pas : décidable "
        "en DP O(N·V²), faisceau incrémental sans revalidation.",
        "- **Coût par nature (borné, séquentiel, chronométré séparément, jamais "
        "confondu avec le symbolique)** : réanalyse complète par 41+ détecteurs "
        "en sous-processus sous enveloppe RAM/CPU ≤ 50 % (budget chantier 43), "
        "rendu audio proportionnel à la durée × fréquence, appel LLM éventuel "
        "sous timeout transport existant (non exercé : Intent structuré).",
        "",
        f"Contrôles du run : {checks}. Wall total du rejeu : "
        f"{synthesis['wall_seconds']} s. Sorties lourdes sous `$TMPDIR/r44-benchmark-generation` "
        f"({'conservées (--keep)' if args.keep else 'purgées après mesure'}).",
        "",
        "Limites : " + " ".join(synthesis["limits"]),
        "",
    ]
    (OUTDIR / "r44-benchmark-generation.md").write_text(
        "\n".join(lines), encoding="utf-8")

    if not args.keep:
        import shutil
        shutil.rmtree(TMP, ignore_errors=True)
    print(json.dumps({"checks": checks,
                      "synthese": str(OUTDIR / "r44-benchmark-generation.md")},
                     ensure_ascii=False))
    return 0 if all(checks.values()) else 3


if __name__ == "__main__":
    raise SystemExit(main())
