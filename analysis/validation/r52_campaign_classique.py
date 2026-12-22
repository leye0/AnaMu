"""R52 — Sonate classique/Mozart à matière gouvernée, de bout en bout.

Commande unique bornée (patron r51_campaign_moderne_classique) : séquentiel,
un run lourd à la fois, timeouts explicites, threads à 1, sorties sous
``$TMPDIR`` puis copies uniques commitées dans
``analysis/examples/r52-classique/``. ``compose()`` sans vocabulary explicite,
Intent structuré ``no_llm=True`` (aucun réseau), seed 42, backend audio
``midi`` (Timidity réel).

Une seule pièce, routée par reconnaissance validée r52
(``genre_r52=classique_personnel``, profil ``style.profil_classique_opera``
borné n=1 — aucun détecteur ne prouve un style classique, décision nommée
``profil_borne_style_stylistique_sans_preuve``) : sonate piano-violon en
forme sonate complète (exposition thèmes en régions tonales distinctes,
développement motivique par transformations citées par position avec
modulation traitée, réexposition thème 1 retrouvé), thèmes construits
depuis les unités prouvées motif/cellule/phrase/région citées par position,
harmonie par rotations nommées depuis les unités prouvées (plus de cycle
I–ii bouclé par défaut), objectifs mélodiques explicites gouvernant le
faisceau (contours arc/ascendant/arc), rôles écrits par section, figuration
idiomatique déclarée (ligne violon continue subdivisée arpege/passage,
piano avec articulations plaque/pulsation/arpege par section).

Relecture : plan r51 + contrôles r52 (profil routé, rotations prouvées,
objectifs gouvernés, rôles écrits, absence de corps bouclé I–ii), MIDI
type 1 relu indépendamment (mido : programmes, régions/cadences aux
articulations, reprise du thème 1 au violon, subdivision violon par
créneau), ``generic_unproven`` corps entier hors queue citée ≤ 25 %
publié par section, mix Timidity sha-vérifié (sha256 d'entrée == MIDI
committé), stems hashés au run-report, temps par étape vs budgets
publiés. Si un seuil n'est pas atteint, la pièce est publiée en tentative
non promue avec écart nommé — jamais présentée comme la genre. Menuet,
thème-variations et nocturne ne sont pas promus nommément : aucun gabarit
r52 ne les porte (seule la sonate ``sonate_classique`` est instanciée).

Usage :
  timeout 900 python3 analysis/validation/r52_campaign_classique.py
  timeout 900 python3 analysis/validation/r52_campaign_classique.py --verify-only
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
from fractions import Fraction
from pathlib import Path
from typing import Any

HERE = Path(__file__).resolve()
ANALYSIS = HERE.parents[1]
REPO = ANALYSIS.parent
sys.path.insert(0, str(ANALYSIS))
sys.path.insert(0, str(HERE.parent))
TMP_ROOT = Path(os.environ.get(
    "TMPDIR", "/mnt/new-home/leon-linux/home/leon/projects/devagent/data/tmp"))
TMP = TMP_ROOT / "r52-campagne-classique"
OUT_ROOT = ANALYSIS / "examples" / "r52-classique"

SEED = 42
TIMEOUT_SECONDS = 300.0
CONVERSION_BUDGET_SECONDS = 20.0
SEUIL_GENERIQUE = 0.25
# Reprise du thème 1 au MIDI : fraction des notes violon du span de reprise
# égales (position pour position) à celles du thème 1 d'exposition. Le
# générateur ne rejoue pas un thème à l'octave près sur les deux premiers
# créneaux (faisceau gouverné par l'objectif de section) : seuil borné,
# mesuré, jamais une identité revendiquée au-delà de la mesure publiée.
SEUIL_REPRISE_THÈME1 = 0.5


def _load_guard():
    spec = importlib.util.spec_from_file_location(
        "r51_body_genres_guard", ANALYSIS / "validation" / "r51_body_genres_guard.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _spec(guard) -> dict[str, Any]:
    """Demande sonate du garde-fou r51, enrichie r52 (jamais de notes)."""
    intent = dict(guard.DEMANDS["sonate"]["intent"])
    intent["schema_version"] = "1.0"
    intent["desired_motifs_traits"] = ["cadence_authentique", "modulation"]
    intent["constraints"] = []
    parameters = json.loads(json.dumps(guard.DEMANDS["sonate"]["parameters"]))
    parameters["genre_r52"] = "classique_personnel"
    parameters["melodic_objectives"] = {
        "S1": {"contour": "arc",
               "motif_cible": "theme_1_arc_tonique",
               "geste_attaque": "attaque_temps_fort",
               "geste_resolution": "resolution_tonique"},
        "S2": {"contour": "ascendant",
               "motif_cible": "motif_developpement_fragmentation",
               "geste_attaque": "attaque_anacrouse",
               "geste_resolution": "evitement_resolution"},
        "S3": {"contour": "arc",
               "motif_cible": "theme_1_arc_tonique",
               "geste_attaque": "attaque_temps_fort",
               "geste_resolution": "resolution_tonique"},
    }
    return {
        "demand_id": "sonate", "dest": "classique",
        "midi_name": "classique.mid", "wav_name": "classique-mix.wav",
        "xml_name": "classique.musicxml",
        "intent": intent, "parameters": parameters,
        "expected_programs": {"violin_1": 40, "piano_1": 0},
        "expected_slots": 48,
    }


def _plan_r52_extra(plan: dict) -> list[str]:
    """Contrôles r52 au plan : profil routé, rotations, objectifs, rôles,
    modulation aux articulations, aucun corps bouclé I–ii."""
    errors: list[str] = []
    if not isinstance(plan, dict):
        return ["R52_PLAN_NON_OBJET"]
    traj = plan.get("harmonic_trajectory") or {}
    route = traj.get("genre_r52") or {}
    if route.get("genre") != "classique_personnel" or route.get("profil_reconnu") is not True \
            or route.get("concept_id") != "style.profil_classique_opera":
        errors.append(f"R52_ROUTE_ABSENTE: bloc genre_r52={route.get('genre')!r} "
                      f"profil_reconnu={route.get('profil_reconnu')!r} "
                      f"concept={route.get('concept_id')!r} (routage par reconnaissance "
                      "validée requis, classement d'abord)")
    rotations = {"prolongation_tonique", "descente_tierces", "retour_sous_mediante",
                 "ouverture_sous_mediante", "predominant_dominant_preterminal"}
    all_labels: list[str] = []
    for section in plan.get("sections") or []:
        sid = section.get("section_id")
        labels = [str(x) for x in section.get("chord_labels") or []]
        all_labels += labels
        rot = section.get("harmony_rotation") or {}
        if rot.get("statut") != "prouvee" or rot.get("nom") not in rotations:
            errors.append(f"R52_ROTATION_NON_PROUVEE: section {sid} rotation={rot!r} "
                          "(harmonie depuis unités prouvées, rotation nommée requise)")
        obj = section.get("objectif_melodique") or {}
        if obj.get("statut") != "gouverne":
            errors.append(f"R52_OBJECTIF_NON_GOUVERNE: section {sid} objectif={obj!r} "
                          "(objectif mélodique explicite requis, jamais générique silencieux)")
        roles = section.get("roles_ecrits") or {}
        if not {"violin", "piano"} <= set(roles):
            errors.append(f"R52_ROLES_ECRITS_ABSENTS: section {sid} rôles={sorted(roles)} "
                          "(rôles écrits violon/piano par section requis)")
        if labels and set(labels) <= {"I", "ii"}:
            errors.append(f"R52_CORPS_BOUCLE_I_II: section {sid} degrés {labels} "
                          "(corps en I–ii bouclé interdit)")
    if len(set(all_labels)) < 4:
        errors.append(f"R52_DEGRES_TROP_PAUVRES: {sorted(set(all_labels))} "
                      "(au moins 4 degrés distincts sur le corps entier)")
    # Modulation aux articulations : chaîne appliquée au développement
    # (dominante secondaire publiée) ou décision modulation au journal.
    dev = next((s for s in plan.get("sections") or []
                if s.get("section_id") == "S2"), {})
    dev_labels = [str(x) for x in dev.get("chord_labels") or []]
    has_secondary = any("/" in lbl for lbl in dev_labels)
    has_decision = any(d.get("kind") == "modulation" for d in plan.get("decisions") or [])
    if not (has_secondary or has_decision):
        errors.append(f"R52_MODULATION_ABSENTE: développement degrés={dev_labels} "
                      "sans dominante secondaire ni décision modulation "
                      "(modulation aux articulations requise)")
    return errors


# --------------------------------------------------------------------------
# Utilitaires (patron r51)
# --------------------------------------------------------------------------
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


def _frac(pair) -> Fraction:
    return Fraction(int(pair[0]), int(pair[1]))


def _read_midi(path: Path) -> dict[str, Any]:
    import mido
    mf = mido.MidiFile(str(path))
    tracks = []
    for idx, track in enumerate(mf.tracks):
        name, programs, notes, tick, sigs = None, [], 0, 0, []
        touches, channels = set(), set()
        for msg in track:
            tick += msg.time
            if msg.type == "track_name":
                name = msg.name
            elif msg.type == "program_change":
                programs.append({"canal": msg.channel, "programme": msg.program})
                channels.add(int(msg.channel))
            elif msg.type == "note_on" and msg.velocity > 0:
                notes += 1
                touches.add(int(msg.note))
                channels.add(int(msg.channel))
            elif msg.is_meta and msg.type == "time_signature":
                sigs.append({"tick": tick, "numerator": msg.numerator,
                             "denominator": msg.denominator})
        tracks.append({"index": idx, "nom": name, "programmes": programs,
                       "note_on": notes, "touches": sorted(touches),
                       "canaux": sorted(channels),
                       "signatures_metriques": sigs})
    return {"type": mf.type, "nb_pistes": len(mf.tracks), "pistes": tracks,
            "ticks_per_beat": mf.ticks_per_beat,
            "signatures_piste0": tracks[0]["signatures_metriques"] if tracks else [],
            "sha256": _sha256_file(path), "octets": path.stat().st_size}


def _notes_by_track(path: Path) -> tuple[dict[str, list[dict]], int, set]:
    import mido
    mf = mido.MidiFile(str(path))
    ppq = mf.ticks_per_beat
    tracks: dict[str, list[dict]] = {}
    meters = set()
    for track in mf.tracks:
        tick = 0
        name = None
        open_notes: dict[tuple[int, int], int] = {}
        notes: list[dict] = []
        for msg in track:
            tick += msg.time
            if msg.type == "track_name":
                name = msg.name
            elif msg.type == "time_signature":
                meters.add((tick, msg.numerator, msg.denominator))
            elif msg.type == "note_on" and msg.velocity > 0:
                open_notes[(msg.channel, msg.note)] = tick
            elif msg.type == "note_off" or (msg.type == "note_on" and msg.velocity == 0):
                start = open_notes.pop((msg.channel, getattr(msg, "note", -1)), None)
                if start is not None:
                    notes.append({"start_tick": start, "end_tick": tick,
                                  "pitch": msg.note, "channel": msg.channel})
        tracks[name or f"track@{len(tracks)}"] = notes
    return tracks, ppq, meters


def _slots_by_section(slots: list[dict]) -> dict[str, list[dict]]:
    out: dict[str, list[dict]] = {}
    for slot in slots:
        out.setdefault(str(slot.get("section_id")), []).append(slot)
    return out


def _midi_checks(spec: dict, plan: dict, slots: list[dict], midi_path: Path) -> dict:
    """Relecture MIDI indépendante : programmes, régions/cadences,
    reprise thème 1 au violon, ligne violon subdivisée, piano articulé."""
    errors: list[str] = []
    info = _read_midi(midi_path)
    if info["type"] != 1:
        errors.append(f"MIDI_TYPE: type {info['type']} != 1")
    by_name = {t["nom"]: t for t in info["pistes"] if t["nom"]}
    for part, want in spec["expected_programs"].items():
        t = by_name.get(part)
        if t is None:
            errors.append(f"PROGRAMME: piste {part!r} absente")
            continue
        progs = [(p["programme"], p["canal"]) for p in t["programmes"]]
        if not progs or progs[0][0] != want or progs[0][1] == 9 or 9 in (t["canaux"] or []):
            errors.append(f"PROGRAMME: {part} programmes={progs} attendu {want} hors canal 9")
    tracks, ppq, meters = _notes_by_track(midi_path)
    by_sec = _slots_by_section(slots)
    detail: dict[str, Any] = {"meters_midi": sorted(meters)}

    def pcs_at(section_id: str, pos: int):
        s = by_sec[section_id][pos]
        t0 = int(_frac(s["start"]) * ppq)
        t1 = int((_frac(s["start"]) + _frac(s["duration"])) * ppq)
        pcs = {nd["pitch"] % 12 for notes in tracks.values() for nd in notes
               if nd["start_tick"] < t1 and nd["end_tick"] > t0 and nd["channel"] != 9}
        return pcs, s

    def pitches_in(track_name: str, section_id: str, lo: int, hi: int) -> list[int]:
        sec_slots = by_sec.get(section_id) or []
        if not sec_slots or hi > len(sec_slots):
            return []
        t0 = int(_frac(sec_slots[lo]["start"]) * ppq)
        last = sec_slots[hi - 1]
        t1 = int((_frac(last["start"]) + _frac(last["duration"])) * ppq)
        seq = [nd for nd in (tracks.get(track_name) or [])
               if nd["start_tick"] < t1 and nd["end_tick"] > t0]
        seq.sort(key=lambda nd: (nd["start_tick"], nd["pitch"]))
        return [int(nd["pitch"]) for nd in seq]

    # Exposition : arrivée dominante au dernier créneau du thème 2.
    expo = plan["sections"][0]
    theme2_end = int(expo["genre_template"]["themes"][-1]["end"]) - 1
    pcs, slot = pcs_at("S1", theme2_end)
    detail["exposition_fin"] = {"pos": theme2_end, "label": slot.get("chord_label"),
                                "pcs_midi": sorted(pcs), "root_pc": slot.get("root_pc")}
    if not pcs or not pcs.issubset({int(p) % 12 for p in slot.get("pcs") or []}):
        errors.append(f"EXPOSITION_DOMINANTE_MIDI: pcs {sorted(pcs)} hors signature")
    if int(slot.get("root_pc") or -1) not in pcs:
        errors.append("EXPOSITION_SANS_RACINE_MIDI: racine dominante absente")
    if slot.get("chord_label") != "V":
        errors.append(f"EXPOSITION_ETIQUETTE: {slot.get('chord_label')!r} != 'V'")
    # Finale : tonique + cadence authentique publiée au plan.
    final_slots = by_sec.get("S3", [])
    pcs_f, slot_f = pcs_at("S3", len(final_slots) - 1)
    detail["finale"] = {"label": slot_f.get("chord_label"), "pcs_midi": sorted(pcs_f)}
    if not pcs_f or not pcs_f.issubset({int(p) % 12 for p in slot_f.get("pcs") or []}):
        errors.append(f"FINALE_TONIQUE_MIDI: pcs {sorted(pcs_f)} hors signature finale")
    if slot_f.get("chord_label") != "I":
        errors.append(f"FINALE_ETIQUETTE: {slot_f.get('chord_label')!r} != 'I'")
    # Reprise du thème 1 : séquences violon thème1 (S1[0:8]) vs reprise (S3[0:8]).
    theme1 = pitches_in("violin_1", "S1", 0, 8)
    reprise = pitches_in("violin_1", "S3", 0, 8)
    n_cmp = min(len(theme1), len(reprise))
    eq = (sum(1 for a, b in zip(theme1, reprise) if a == b) / n_cmp) if n_cmp else 0.0
    detail["theme1_violin"] = theme1
    detail["reprise_violin"] = reprise
    detail["reprise_fraction_egale"] = round(eq, 4)
    detail["reprise_notes_comparees"] = n_cmp
    if not theme1 or not reprise:
        errors.append("REPRISE_THÈME1_ABSENTE_MIDI: séquence violon vide (thème 1 ou reprise)")
    elif eq < SEUIL_REPRISE_THÈME1:
        errors.append(f"REPRISE_THÈME1_FAIBLE_MIDI: fraction égale {eq:.3f} < seuil "
                      f"{SEUIL_REPRISE_THÈME1} (thème 1 non retrouvé à la réexposition)")
    # Ligne violon continue subdivisée : chaque créneau sonne au violon.
    counts_v: dict[str, list[int]] = {}
    counts_p: dict[str, list[int]] = {}
    for sid in ("S1", "S2", "S3"):
        sec_slots = by_sec.get(sid) or []
        cv, cp = [], []
        for s in sec_slots:
            t0 = int(_frac(s["start"]) * ppq)
            t1 = int((_frac(s["start"]) + _frac(s["duration"])) * ppq)
            cv.append(sum(1 for nd in (tracks.get("violin_1") or [])
                          if nd["start_tick"] < t1 and nd["end_tick"] > t0))
            cp.append(sum(1 for nd in (tracks.get("piano_1") or [])
                          if nd["start_tick"] < t1 and nd["end_tick"] > t0))
        counts_v[sid] = cv
        counts_p[sid] = cp
    detail["violin_notes_par_creneau"] = counts_v
    detail["piano_notes_par_creneau"] = counts_p
    for sid, cv in counts_v.items():
        if not cv or min(cv) < 2:
            errors.append(f"VIOLON_NON_SUBDIVISE_MIDI: section {sid} minimum "
                          f"{min(cv) if cv else 0} note(s)/créneau < 2 "
                          "(ligne violon continue subdivisée requise)")
    for sid, cp in counts_p.items():
        if not cp or min(cp) < 1:
            errors.append(f"PIANO_MUET_MIDI: section {sid} minimum "
                          f"{min(cp) if cp else 0} note(s)/créneau "
                          "(articulations piano déclarées requises)")
    detail["signatures_piste0"] = [(s["tick"], s["numerator"], s["denominator"])
                                   for s in info["signatures_piste0"]]
    return {"errors": errors, "midi": info, "detail": detail}


def _step(report: dict, name: str) -> dict:
    return next((s for s in report.get("steps") or [] if s.get("step") == name), {})


def _timings(report: dict) -> dict:
    return {str(s.get("step")): {
        "status": s.get("status"), "wall_seconds": s.get("wall_seconds"),
        "budget_seconds": (s.get("budget") or {}).get("budget_seconds"),
        "within_budget": (s.get("budget") or {}).get("within_budget")}
        for s in report.get("steps") or []}


# --------------------------------------------------------------------------
# Worker (un run lourd à la fois, sous-processus borné)
# --------------------------------------------------------------------------
def _worker() -> dict:
    from anamu.composition_product import compose
    guard = _load_guard()
    spec = _spec(guard)
    out_dir = TMP / spec["dest"]
    report = compose(intent_data=dict(spec["intent"]), no_llm=True, seed=SEED,
                     out_dir=out_dir, plan_parameters=dict(spec["parameters"]),
                     skip_reanalyse=True, audio_engine="midi")
    return {"piece": "classique", "status": report.get("status"),
            "error": report.get("error"), "out_dir": str(out_dir)}


def _run_worker(spec: dict) -> dict:
    out_dir = TMP / spec["dest"]
    shutil.rmtree(out_dir, ignore_errors=True)
    t0 = time.monotonic()
    try:
        proc = subprocess.run(
            [sys.executable, "-u", str(HERE), "--worker"],
            env=_env(), cwd=str(REPO), capture_output=True, text=True,
            timeout=TIMEOUT_SECONDS)
        wall = round(time.monotonic() - t0, 3)
        payload = None
        for line in (proc.stdout or "").splitlines():
            line = line.strip()
            if line.startswith('{"r52camp":'):
                try:
                    payload = json.loads(line)["r52camp"]
                except ValueError:
                    payload = None

        def load(name):
            p = out_dir / name
            return json.loads(p.read_text(encoding="utf-8")) if p.is_file() else {}

        return {"exit_code": proc.returncode, "worker_ok": payload is not None,
                "wall_seconds": wall, "stderr_tail": (proc.stderr or "")[-800:],
                "report": load("run-report.json"), "plan": load("plan.json"),
                "realisation": load("realisation.json"),
                "rendu": load("rapport-rendu.json"),
                "midi_present": (out_dir / "composition.mid").is_file(),
                "xml_present": (out_dir / "composition.musicxml").is_file()}
    except subprocess.TimeoutExpired:
        return {"exit_code": None, "worker_ok": False,
                "wall_seconds": round(time.monotonic() - t0, 3),
                "stderr_tail": "timeout", "report": {}, "plan": {},
                "realisation": {}, "rendu": {},
                "midi_present": (out_dir / "composition.mid").is_file(),
                "xml_present": (out_dir / "composition.musicxml").is_file()}


# --------------------------------------------------------------------------
# Contre-cas bornés (mêmes nommages que r50/r51 + refus de genre r52)
# --------------------------------------------------------------------------
def _countercase_engine_absent(midi_path: Path) -> dict:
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
    rep = json.loads(result_path.read_text(encoding="utf-8")) if result_path.is_file() else {}
    return {"status": rep.get("statut"), "motif": rep.get("motif_echec"),
            "wall_seconds": round(time.monotonic() - t0, 3), "exit_code": rc,
            "stderr_tail": stderr,
            "aucun_wav": not list(out_dir.rglob("*.wav")) if out_dir.exists() else True}


def _countercase_palier() -> dict:
    from anamu.composition_intent import build_structured_intent
    from anamu.composition_plan import build_composition_plan
    from anamu.composition_product import SYMBOLIC_MAX_SLOTS, _symbolic_budget
    intent = build_structured_intent(
        style_frame="sonde palier depasse, cadence finale authentique",
        form="sonata", instrumentation=["violin", "piano"],
        duration={"target_seconds": 240, "bars": 128},
        tonality={"tonic": "G", "mode": "major"},
        desired_motifs_traits=["cadence_authentique"], constraints=[],
        acceptance_criteria=["cadence finale authentique relue sans écart"])
    try:
        plan = build_composition_plan(
            intent, None, {"bars_per_section": 48, "bars_per_chord": 1}).to_dict()
        slots = sum(len(s.get("chord_labels") or []) for s in plan.get("sections") or [])
        refused = slots > SYMBOLIC_MAX_SLOTS and _symbolic_budget(slots) is None
    except Exception as exc:
        return {"status": "refused_plan", "motif": f"{type(exc).__name__}: {exc}",
                "slots": None, "max_slots": SYMBOLIC_MAX_SLOTS,
                "refus_nommes": "refused_over_symbolic_limit" in str(exc)
                or "refus" in str(exc).lower()}
    return {"status": "refused_over_symbolic_limit" if refused else "not_refused",
            "motif": (f"symbolic_refused_over_limit: plan de {slots} créneaux > "
                      f"{SYMBOLIC_MAX_SLOTS} créneaux budgétés"),
            "slots": slots, "max_slots": SYMBOLIC_MAX_SLOTS,
            "refus_nommes": bool(refused)}


def _countercase_genre_inconnu(guard) -> dict:
    """Genre sans profil validé : refus nommé « style non identifiable »."""
    from anamu.composition_intent import build_structured_intent
    from anamu.composition_plan import build_composition_plan
    parameters = json.loads(json.dumps(guard.DEMANDS["sonate"]["parameters"]))
    parameters["genre_r52"] = "pop"
    try:
        build_composition_plan(
            build_structured_intent(**guard.DEMANDS["sonate"]["intent"]),
            None, parameters)
        return {"refuse": False, "motif": None}
    except Exception as exc:
        return {"refuse": "style non identifiable" in str(exc),
                "motif": f"{type(exc).__name__}: {exc}"[:300]}


# --------------------------------------------------------------------------
# Publication / vérification des artefacts commités
# --------------------------------------------------------------------------
def _section_reread(plan: dict, slots: list[dict], guard) -> list[dict]:
    rates = {r["section_id"]: r for r in guard.generic_rates(plan)["per_section"]}
    by_sec = _slots_by_section(slots)
    out = []
    for section in plan.get("sections") or []:
        sid = section.get("section_id")
        labels = [str(x) for x in section.get("chord_labels") or []]
        obtained = [str(s.get("chord_label")) for s in by_sec.get(str(sid), [])]
        fig = (section.get("figuration") or {}).get("patterns_by_part") or {}
        dev_cites = []
        if sid == "S2":
            for entry in section.get("corps_par_position") or []:
                dev_cites.append({
                    "position": entry.get("position"),
                    "motif_transformation": "motif_transformation_ordonnee" in
                    {str(u.get("unit_id")) for u in entry.get("unites_instanciees") or []},
                })
        out.append({
            "section_id": sid, "nom_gabarit": section.get("nom_gabarit"),
            "cle": section.get("key"),
            "chord_labels": labels, "obtained_labels": obtained,
            "slots_match_plan": obtained == labels,
            "degres_distincts": sorted(set(labels)),
            "generic_unproven_slots": section.get("generic_unproven_slots") or [],
            "generic_rate": rates.get(sid),
            "figuration_patterns_by_part": {
                k: (v.get("pattern") if isinstance(v, dict) else v) for k, v in fig.items()},
            "evaluation_cadence_at_final": (section.get("evaluation") or {}).get("cadence_at_final"),
            "genre_template": section.get("genre_template"),
            "harmony_rotation": section.get("harmony_rotation"),
            "objectif_melodique": section.get("objectif_melodique"),
            "roles_ecrits": section.get("roles_ecrits"),
            "developpement_transformations_par_position": dev_cites or None,
        })
    return out


def _piece_metrics(plan: dict, realisation: dict, sections: list[dict]) -> dict:
    metrics = realisation.get("metrics") or {}
    labels = [l for s in sections for l in s["chord_labels"]]
    patterns = {p for s in sections for p in s["figuration_patterns_by_part"].values() if p}
    return {
        "slots": metrics.get("slots"), "total_events": metrics.get("total_events"),
        "skeleton_events": metrics.get("skeleton_events"),
        "figured_events": metrics.get("figured_events"),
        "events_by_part": metrics.get("events_by_part"),
        "events_by_pattern": metrics.get("events_by_pattern"),
        "distinct_onsets": metrics.get("distinct_onsets"),
        "suite_degres": labels,
        "accords_distincts": sorted(set(labels)),
        "nb_accords_distincts": len(set(labels)),
        "patterns_distincts_figuration": sorted(patterns),
        "nb_patterns_distincts": len(patterns),
    }


def _md_cell(value: Any) -> str:
    return str(value).replace("|", "\\|").replace("\n", " ")


def _synthese_md(s: dict) -> str:
    p = (s.get("pieces") or {}).get("classique") or {}
    lines = [
        "# R52 — Sonate classique/Mozart à matière gouvernée",
        "",
        "Commande unique bornée `timeout 900 python3 "
        "analysis/validation/r52_campaign_classique.py` (worker séquentiel, "
        "timeout explicite 300 s, threads à 1, sorties sous `$TMPDIR` purgées "
        "après copies uniques commitées) : `compose()` sans vocabulary "
        "explicite, Intent structuré `no_llm=True` (aucun réseau), seed 42, "
        "backend audio `midi` (Timidity réel). Relecture : "
        "`timeout 900 python3 analysis/validation/r52_campaign_classique.py --verify-only`.",
        "",
        "**Aucune acceptation musicale revendiquée.** La pièce n'est `promue` "
        "que si plan r51+r52, MIDI type 1 aux signatures (régions/cadences, "
        "reprise du thème 1, subdivision violon), mix Timidity sha-vérifié et "
        "seuil `generic_unproven <= 25 %` du corps entier (hors queue de "
        "cadence citée) tiennent ensemble ; sinon elle est publiée en "
        "tentative non promue avec écart nommé au run-report. Routage par "
        "reconnaissance validée d'abord (`genre_r52=classique_personnel`, "
        "profil borné n=1 `style.profil_classique_opera` : absence de canal 9 "
        "+ pulse mesurés seuls, aucun détecteur ne prouve un style "
        "classique) ; tout genre sans profil validé est refusé nommément "
        "« style non identifiable » (contre-cas pop ci-dessous).",
        "",
        f"## classique — {'promue' if p.get('promue') else 'tentative NON promue'}",
        "",
    ]
    if p.get("ecarts_nommes"):
        lines.append(f"- Écarts nommés : `{p['ecarts_nommes']}`")
    if p.get("run_status") != "proposed":
        lines.append(f"- Run non proposé (`{p.get('run_status')}`, erreur "
                     f"`{p.get('run_error')}`) : aucun artefact promu.")
    else:
        m = p.get("metrics") or {}
        g = p.get("generic_unproven") or {}
        det = p.get("midi_detail") or {}
        lines += [
            f"- Statut run `{p.get('run_status')}`, wall {p.get('wall_seconds')} s ; "
            f"slots {m.get('slots')}, événements {m.get('total_events')} "
            f"(squelette {m.get('skeleton_events')}, figurés {m.get('figured_events')}), "
            f"par partie `{_md_cell(m.get('events_by_part'))}`, onsets distincts "
            f"{m.get('distinct_onsets')}.",
            f"- Suite de degrés : `{m.get('suite_degres')}` ; accords distincts "
            f"({m.get('nb_accords_distincts')}) : `{m.get('accords_distincts')}` "
            "(aucun corps bouclé I–ii : chaque section porte ses degrés propres).",
            f"- Generic_unproven corps hors queue citée : "
            f"**{g.get('generic_body_hors_queue')}/{g.get('body_slots_hors_queue')} "
            f"({g.get('generic_share_hors_queue')})** (seuil ≤ 0.25) ; brut "
            f"{g.get('generic')}/{g.get('slots')} ; par section "
            f"`{_md_cell({r['section_id']: [r['generic_body_positions'], '/', r['body_slots_hors_queue']] for r in g.get('per_section') or []})}` "
            "(le créneau générique du développement est la dominante secondaire "
            "de modulation, compté, jamais relabelé).",
            f"- Reprise thème 1 au MIDI (violon) : fraction des notes égales "
            f"position pour position = **{det.get('reprise_fraction_egale')}** sur "
            f"{det.get('reprise_notes_comparees')} notes comparées (seuil publié "
            f"{SEUIL_REPRISE_THÈME1}) ; séquences thème1 `{det.get('theme1_violin')}` "
            f"vs reprise `{det.get('reprise_violin')}`.",
            f"- Temps par étape vs budgets publiés : `{_md_cell(p.get('timings'))}` ; "
            f"dépasseurs nommés : `{p.get('depasseurs_budget_nommes')}`.",
            f"- MIDI relu : type {(p.get('midi_relu') or {}).get('type')}, "
            f"{(p.get('midi_relu') or {}).get('nb_pistes')} pistes, sha256 "
            f"`{(p.get('midi_relu') or {}).get('sha256')}`, signatures piste 0 "
            f"`{p.get('signatures_midi_piste0')}`, détail régions/cadences/"
            f"subdivision `{_md_cell(det)[:700]}`.",
            f"- Rendu Timidity : backend `{(p.get('rendu') or {}).get('backend')}`, "
            f"moteur `{(p.get('rendu') or {}).get('moteur')}`, SoundFont sha256 "
            f"`{((p.get('rendu') or {}).get('soundfont') or {}).get('sha256')}` ; "
            f"mix sha256 d'entrée `{(p.get('rendu') or {}).get('mix_sha256_entree_midi')}` "
            f"== MIDI publié ; WAV mix sha256 `{(p.get('rendu') or {}).get('mix_sha256_sortie')}` ; "
            f"stems hashés au run-report : "
            f"`{[(x.get('nom_piste'), x.get('statut')) for x in (p.get('rendu') or {}).get('pistes') or []]}`.",
            "",
            "| Section | Gabarit | Créneaux | Degrés distincts | Génériques (corps) | Cadence | Rotation | Objectif (contour/motif) | Figuration |",
            "|---|---|---:|---|---|---|---|---|---|",
        ]
        for sec in p.get("relecture_sections") or []:
            gr = sec.get("generic_rate") or {}
            rot = sec.get("harmony_rotation") or {}
            obj = sec.get("objectif_melodique") or {}
            lines.append(
                f"| {sec.get('section_id')} | `{sec.get('nom_gabarit')}` | "
                f"{len(sec.get('chord_labels') or [])} | `{sec.get('degres_distincts')}` | "
                f"`{gr.get('generic_body_positions')}` /{gr.get('body_slots_hors_queue')} | "
                f"`{sec.get('evaluation_cadence_at_final')}` | "
                f"`{rot.get('nom')} ({rot.get('statut')})` | "
                f"`{obj.get('contour')}/{obj.get('motif_cible')} ({obj.get('statut')})` | "
                f"`{_md_cell(sec.get('figuration_patterns_by_part'))}` |")
        lines += [
            "",
            f"- Transformations du développement citées par position "
            f"(unité motif/transformation) : "
            f"`{[(x.get('position'), x.get('motif_transformation')) for x in (((p.get('relecture_sections') or [{}])[1] if len(p.get('relecture_sections') or []) > 1 else {}).get('developpement_transformations_par_position') or [])]}` ; "
            f"rôles écrits par section : "
            f"`{_md_cell({s2['section_id']: {k: v.get('role_ecrit') for k, v in (s2.get('roles_ecrits') or {}).items()} for s2 in p.get('relecture_sections') or []})}`.",
            "",
        ]
    cc = s.get("contre_cas") or {}
    m_cc = cc.get("moteur_absent") or {}
    pal = cc.get("palier_depasse") or {}
    pop = cc.get("genre_sans_profil") or {}
    lines += [
        "## Contre-cas (aucun repli promu)", "",
        f"- Genre sans profil validé (`genre_r52='pop'`) : refusé = "
        f"{pop.get('refuse')}, motif `{_md_cell(pop.get('motif'))[:250]}`.",
        f"- Moteur MIDI absent (PATH vide) : statut `{m_cc.get('status')}`, motif "
        f"`{m_cc.get('motif')}`, aucun WAV = {m_cc.get('aucun_wav')}.",
        f"- Palier dépassé : `{_md_cell(pal)[:400]}`.",
        "", "## Contrôles", "",
    ]
    for ch in s.get("checks") or []:
        lines.append(f"- {'OK' if ch['ok'] else 'ÉCHEC'} `{ch['check']}` "
                     f"{_md_cell(ch['detail'])[:300]}")
    lines += [
        "", "## Limites restantes nommées", "",
        "- Formes déclarées aux plans (`genre_body_template`), jamais détectées "
        "dans une œuvre ; aucun WAV de synthèse numpy présenté comme conversion "
        "MIDI : backend imposé `midi-reel`, sha256 d'entrée du mix = MIDI committé.",
        "- Profil classique borné n=1 : le routage est une reconnaissance "
        "validée mesurée (absence canal 9 + pulse), pas une preuve de style "
        "classique (décision `profil_borne_style_stylistique_sans_preuve`).",
        "- Reprise du thème 1 mesurée au MIDI (fraction de notes violon égales "
        "position pour position, seuil publié) : le générateur ne rejoue pas "
        "les deux premiers créneaux à l'identique d'octave — aucune identité "
        "d'octave revendiquée au-delà de la mesure publiée.",
        "- Menuet, thème-variations et nocturne non promus nommément : seul le "
        "gabarit sonate est instancié sous gouvernance r52.",
        "- Stems régénérables : seuls leurs hashes/statuts au run sont publiés "
        "au run-report ; les fichiers committés sont plan, MIDI, MusicXML et mix.",
        "",
        f"Conclusion : `{'PASS' if s.get('ok') else 'FAIL'} "
        f"(échecs nommés : {s.get('failures')})`. JSON machine : `run-report.json`.",
        "",
    ]
    return "\n".join(lines)


def _verify_only() -> int:
    guard = _load_guard()
    from anamu.composition_vocabulary import load_vocabulary
    vocab = load_vocabulary()
    spec = _spec(guard)
    checks: list[dict] = []
    failures: list[str] = []

    def check(name: str, ok: bool, detail: str = "") -> None:
        checks.append({"check": name, "ok": bool(ok), "detail": detail})
        if not ok:
            failures.append(f"{name}: {detail}")

    plan_path = OUT_ROOT / "plan.json"
    report_path = OUT_ROOT / "run-report.json"
    if not plan_path.is_file() or not report_path.is_file():
        print(json.dumps({"ok": False, "failures": [
            f"artefacts absents: {plan_path.is_file()} {report_path.is_file()}"]},
            ensure_ascii=False))
        return 1
    published = json.loads(plan_path.read_text(encoding="utf-8"))
    report = json.loads(report_path.read_text(encoding="utf-8"))
    prec = (published.get("pieces") or {}).get("classique") or {}
    prec_rep = (report.get("pieces") or {}).get("classique") or {}
    plan, slots = prec.get("plan") or {}, prec.get("slots") or []
    plan_errors = guard.check_plan_r51(plan, vocab, "sonate") + _plan_r52_extra(plan)
    check("plan_r51_r52", not plan_errors, f"errors={plan_errors[:4]}")
    rates = guard.generic_rates(plan)
    stored = prec_rep.get("generic_unproven") or {}
    check("generic_recalcule",
          stored.get("generic_body_hors_queue") == rates["generic_body_hors_queue"]
          and stored.get("body_slots_hors_queue") == rates["body_slots_hors_queue"],
          f"stocke={stored.get('generic_body_hors_queue')}/{stored.get('body_slots_hors_queue')} "
          f"recalcule={rates['generic_body_hors_queue']}/{rates['body_slots_hors_queue']} "
          f"part={rates['generic_share_hors_queue']}")
    below = (rates["generic_share_hors_queue"] is None
             or rates["generic_share_hors_queue"] > SEUIL_GENERIQUE)
    if below:
        check("tentative_non_promue_nommee",
              prec_rep.get("promue") is False and bool(prec_rep.get("ecarts_nommes")),
              f"promue={prec_rep.get('promue')} ecarts={prec_rep.get('ecarts_nommes')}")
    midi_path = OUT_ROOT / spec["midi_name"]
    wav_path = OUT_ROOT / spec["wav_name"]
    xml_path = OUT_ROOT / spec["xml_name"]
    check("artefacts_presents",
          midi_path.is_file() and wav_path.is_file() and xml_path.is_file(),
          f"midi={midi_path.is_file()} wav={wav_path.is_file()} xml={xml_path.is_file()}")
    if not (midi_path.is_file() and wav_path.is_file() and xml_path.is_file()):
        print(json.dumps({"ok": False, "failures": failures, "checks": checks},
                         ensure_ascii=False))
        return 1
    midi_sha = _sha256_file(midi_path)
    wav_sha = _sha256_file(wav_path)
    xml_sha = _sha256_file(xml_path)
    artefacts = prec_rep.get("artefacts_publies") or {}
    try:
        import xml.etree.ElementTree as ET
        root = ET.parse(str(xml_path)).getroot()
        xml_ok = root.tag.endswith("score-partwise") and len(root.findall(".//measure")) > 0
    except Exception as exc:
        xml_ok = False
        check("musicxml_parse", False, f"{type(exc).__name__}: {exc}")
    check("musicxml_publie", xml_ok
          and (artefacts.get(spec["xml_name"]) or {}).get("sha256") == xml_sha,
          f"xml_sha={xml_sha} publie={(artefacts.get(spec['xml_name']) or {}).get('sha256')}")
    rendu = prec_rep.get("rendu") or {}
    check("sha_midi_mix_stems",
          midi_sha == rendu.get("mix_sha256_entree_midi") == (prec_rep.get("midi_relu") or {}).get("sha256")
          and wav_sha == rendu.get("mix_sha256_sortie")
          and bool(rendu.get("pistes"))
          and all(p.get("statut") == "converti" and p.get("sha256") for p in rendu.get("pistes") or []),
          f"midi={midi_sha} entree_mix={rendu.get('mix_sha256_entree_midi')} "
          f"wav={wav_sha} mix_stocke={rendu.get('mix_sha256_sortie')}")
    midi_res = _midi_checks(spec, plan, slots, midi_path)
    check("midi_type1_regions_reprise_subdivision", not midi_res["errors"],
          f"errors={midi_res['errors'][:4]} detail={str(midi_res['detail'])[:300]}")
    sections = _section_reread(plan, slots, guard)
    check("relecture_sections",
          all(s["slots_match_plan"] for s in sections),
          f"match={[s['slots_match_plan'] for s in sections]}")
    if prec_rep.get("promue"):
        check("promotion_honnete",
              not plan_errors and not midi_res["errors"] and not below
              and prec_rep.get("run_status") == "proposed",
              f"plan={plan_errors[:2]} midi={midi_res['errors'][:2]} generic_below={below}")
    print(json.dumps({"ok": not failures, "failures": failures, "checks": checks},
                     ensure_ascii=False))
    return 0 if not failures else 1


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--keep", action="store_true",
                    help="conserver les sorties sous $TMPDIR/r52-campagne-classique")
    ap.add_argument("--verify-only", action="store_true",
                    help="relire les artefacts commités sans régénérer")
    ap.add_argument("--worker", action="store_true")
    args = ap.parse_args()
    if args.worker:
        print(json.dumps({"r52camp": _worker()}, ensure_ascii=False), flush=True)
        return 0
    if args.verify_only:
        return _verify_only()

    guard = _load_guard()
    from anamu.composition_vocabulary import load_vocabulary
    from anamu.composition_product import (
        SYMBOLIC_BUDGET_SECONDS, SYMBOLIC_MAX_SLOTS, TIME_BUDGETS_VERSION,
        _symbolic_budget, _time_budgets_public)
    vocab = load_vocabulary()
    spec = _spec(guard)
    TMP.mkdir(parents=True, exist_ok=True)
    OUT_ROOT.mkdir(parents=True, exist_ok=True)
    failures: list[str] = []
    checks: list[dict] = []

    def check(name: str, ok: bool, detail: str = "") -> None:
        checks.append({"check": name, "ok": bool(ok), "detail": detail})
        if not ok:
            failures.append(f"{name}: {detail}")

    check("budgets_publies_v2", TIME_BUDGETS_VERSION == "anamu.composition-time-budgets/2"
          and SYMBOLIC_MAX_SLOTS == 120 and _symbolic_budget(48) == 5.0,
          json.dumps(_time_budgets_public(48).get("symbolic"), ensure_ascii=False)[:300])

    result = _run_worker(spec)
    report, plan = result.get("report") or {}, result.get("plan") or {}
    realisation = result.get("realisation") or {}
    rendu = result.get("rendu") or {}
    src = TMP / spec["dest"]
    sym, crit, aud = _step(report, "symbolic"), _step(report, "critique"), _step(report, "audio")
    proposed_ok = (result.get("worker_ok") and report.get("status") == "proposed"
                   and sym.get("status") == "ok"
                   and (sym.get("budget") or {}).get("within_budget") is True
                   and sym.get("slots") == spec["expected_slots"]
                   and crit.get("status") == "ok" and aud.get("status") == "ok"
                   and result.get("midi_present") is True)
    check("proposed_dans_budgets", bool(proposed_ok),
          f"status={report.get('status')} sym={sym.get('status')} "
          f"budget={sym.get('budget')} critique={crit.get('status')} "
          f"audio={aud.get('status')} err={report.get('error')} "
          f"stderr={(result.get('stderr_tail') or '')[-300:]}")

    piece: dict[str, Any] = {
        "piece": "classique", "demand_id": spec["demand_id"],
        "intent": spec["intent"], "plan_parameters": spec["parameters"],
        "seed": SEED, "wall_seconds": result.get("wall_seconds"),
        "run_status": report.get("status"), "run_error": report.get("error"),
        "timings": _timings(report), "promue": False, "ecarts_nommes": [],
    }
    pieces_out: dict[str, Any] = {"classique": piece}
    published_plans: dict[str, Any] = {}
    if not proposed_ok:
        piece["ecarts_nommes"].append(
            f"run non proposé dans les budgets (statut={report.get('status')!r}, "
            f"erreur={report.get('error')!r}) : tentative non promue, aucun artefact promu")
    else:
        slots = realisation.get("slots") or []
        plan_errors = guard.check_plan_r51(plan, vocab, "sonate") + _plan_r52_extra(plan)
        rates = guard.generic_rates(plan)
        sections = _section_reread(plan, slots, guard)
        midi_res = _midi_checks(spec, plan, slots, src / "composition.mid")
        mix_row = rendu.get("mix") or {}
        backend_ok = (rendu.get("backend") == "midi-reel"
                      and str(rendu.get("moteur") or "").startswith("midi-reel")
                      and aud.get("backend") == "midi-reel"
                      and aud.get("audio_engine") == "midi")
        timidity_ok = (backend_ok
                       and mix_row.get("sha256_entree_midi") == midi_res["midi"]["sha256"]
                       and bool(rendu.get("pistes"))
                       and all(p.get("statut") == "converti" for p in rendu.get("pistes") or [])
                       and all(c.get("statut") == "converti"
                               and (c.get("temps_mural_secondes") or 1e9) <= CONVERSION_BUDGET_SECONDS
                               for c in rendu.get("conversions") or []))
        below = (rates["generic_share_hors_queue"] is None
                 or rates["generic_share_hors_queue"] > SEUIL_GENERIQUE)
        ecarts: list[str] = []
        if plan_errors:
            ecarts.append(f"plan r51/r52 non conforme : {plan_errors[:4]}")
        if midi_res["errors"]:
            ecarts.append(f"MIDI non conforme aux signatures : {midi_res['errors'][:4]}")
        if below:
            ecarts.append(
                f"generic_unproven corps {rates['generic_body_hors_queue']}/"
                f"{rates['body_slots_hors_queue']} ({rates['generic_share_hors_queue']}) "
                f"> seuil {SEUIL_GENERIQUE} : tentative non promue")
        if not timidity_ok:
            ecarts.append(
                f"rendu Timidity non vérifié (backend={rendu.get('backend')!r} "
                f"moteur={rendu.get('moteur')!r} sha_entree={mix_row.get('sha256_entree_midi')})")
        if not all(s["slots_match_plan"] for s in sections):
            ecarts.append("relecture sections : slots != plan sur au moins une section")

        piece.update({
            "generic_unproven": rates,
            "midi_relu": midi_res["midi"],
            "midi_detail": midi_res["detail"],
            "signatures_midi_piste0": midi_res["detail"].get("signatures_piste0"),
            "metrics": _piece_metrics(plan, realisation, sections),
            "relecture_sections": sections,
            "plan_errors_r51": plan_errors,
            "midi_errors": midi_res["errors"],
            "rendu": {
                "statut": rendu.get("statut"), "backend": rendu.get("backend"),
                "moteur": rendu.get("moteur"),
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
            "depasseurs_budget_nommes": [
                f"{n}: {v['wall_seconds']}s > budget {v['budget_seconds']}s"
                for n, v in piece["timings"].items() if v.get("within_budget") is False],
            "promue": not ecarts,
            "ecarts_nommes": ecarts,
        })
        published: dict[str, Any] = {}
        for src_name, dst_name in (("composition.mid", spec["midi_name"]),
                                   ("composition.musicxml", spec["xml_name"]),
                                   ("stems/mix.wav", spec["wav_name"])):
            p = src / src_name
            target = OUT_ROOT / dst_name
            if p.is_file():
                shutil.copyfile(p, target)
                published[dst_name] = {"sha256": _sha256_file(target),
                                       "octets": target.stat().st_size}
            else:
                published[dst_name] = None
                ecarts.append(f"artefact absent au run : {src_name}")
        piece["artefacts_publies"] = published
        piece["promue"] = not ecarts
        piece["ecarts_nommes"] = ecarts
        check("wav_commite_est_conversion_midi",
              published.get(spec["midi_name"], {}).get("sha256") == midi_res["midi"]["sha256"]
              and published.get(spec["wav_name"]) is not None
              and mix_row.get("sha256") == (published.get(spec["wav_name"]) or {}).get("sha256")
              and published.get(spec["xml_name"]) is not None,
              f"midi={published.get(spec['midi_name'])} wav={published.get(spec['wav_name'])} "
              f"xml={published.get(spec['xml_name'])}")
        published_plans["classique"] = {"intent": spec["intent"],
                                        "plan_parameters": spec["parameters"],
                                        "plan": plan, "slots": slots}

    any_midi = TMP / "classique" / "composition.mid"
    moteur = _countercase_engine_absent(any_midi) if any_midi.is_file() else {
        "status": "non_execute_sans_midi", "motif": None, "aucun_wav": True}
    check("contre_moteur_absent_refus_nomme",
          moteur.get("status") == "echec"
          and str(moteur.get("motif") or "").startswith("moteur_midi_absent:")
          and moteur.get("aucun_wav") is True,
          f"{moteur.get('status')} motif={moteur.get('motif')} aucun_wav={moteur.get('aucun_wav')}")
    palier = _countercase_palier()
    check("contre_palier_depasse_refus_nomme", palier.get("refus_nommes") is True,
          json.dumps(palier, ensure_ascii=False)[:400])
    pop = _countercase_genre_inconnu(guard)
    check("contre_genre_sans_profil_refus_nomme", pop.get("refuse") is True,
          json.dumps(pop, ensure_ascii=False)[:300])

    synthese: dict[str, Any] = {
        "task": "r52-piece-classique-matiere",
        "machine": {"platform": platform.platform(),
                    "python": platform.python_version(), "cpus": os.cpu_count()},
        "commande": "timeout 900 python3 analysis/validation/r52_campaign_classique.py",
        "verification": "timeout 900 python3 analysis/validation/"
                        "r52_campaign_classique.py --verify-only",
        "enveloppe": "worker séquentiel (un run lourd à la fois), threads bornés à 1, "
                     "timeout explicite 300 s par génération, 180 s contre-cas moteur, "
                     "sorties sous $TMPDIR puis copies uniques commitées, seed 42, "
                     "no_llm=True (aucun réseau), backend audio midi (Timidity réel)",
        "budgets_publies": {"version": TIME_BUDGETS_VERSION,
                            "max_slots_prouve": SYMBOLIC_MAX_SLOTS,
                            "paliers": {f"{lo}-{hi}": s for (lo, hi), s in
                                        sorted(SYMBOLIC_BUDGET_SECONDS.items())},
                            "conversion_par_conversion_seconds": CONVERSION_BUDGET_SECONDS,
                            "seuil_generic_unproven_corps": SEUIL_GENERIQUE,
                            "seuil_reprise_theme1_violin": SEUIL_REPRISE_THÈME1,
                            "llm": "aucun réseau (no_llm=True, Intent structuré)"},
        "pieces": pieces_out,
        "contre_cas": {"moteur_absent": moteur, "palier_depasse": palier,
                       "genre_sans_profil": pop},
        "checks": checks,
        "ok": not failures,
        "failures": failures,
    }
    (OUT_ROOT / "plan.json").write_text(
        json.dumps({"task": synthese["task"], "seed": SEED, "pieces": published_plans},
                   ensure_ascii=False, indent=2), encoding="utf-8")
    (OUT_ROOT / "run-report.json").write_text(
        json.dumps(synthese, ensure_ascii=False, indent=2), encoding="utf-8")
    (OUT_ROOT / "campagne.md").write_text(_synthese_md(synthese), encoding="utf-8")
    if not args.keep:
        shutil.rmtree(TMP, ignore_errors=True)
    print(json.dumps({"ok": not failures, "failures": failures,
                      "synthese": str(OUT_ROOT / "campagne.md")}, ensure_ascii=False))
    return 0 if not failures else 1


if __name__ == "__main__":
    raise SystemExit(main())
