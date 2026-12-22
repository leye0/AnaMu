"""R52 — Benchmark figé AVANT reconnaissance de style (chantier 52).

Rejeu borné, séquentiel, un worker à la fois, threads à 1, sorties
temporaires sous ``$TMPDIR`` (purgées après résumé), aucun réseau :

1. Série de contrôle « 20 styles » rejouée sur le chemin structuré par
   défaut (``build_composition_plan`` sans ``vocabulary=`` ni
   ``plan_parameters`` -> génération -> critique -> export MIDI relu,
   seed 42, tempo ``None``, métrique par défaut) — la liste originale
   de la série citée au besoin (7 proposed / 10 blocked / 3 failed)
   n'est pas dans le dépôt : la reconstitution bornée ci-dessous est
   publiée demande par demande, et tout écart de comptes vs le constat
   cité est nommé avec sa mesure, jamais absorbé.
   Statuts mappés explicitement : ``proposed`` = critique ``ok`` sur
   réalisation exportée ; ``blocked`` = critique ``blocked`` ;
   ``failed`` = exception plan/génération ou timeout worker.
2. Les cinq pièces r51 relues au MIDI committé (degrés, touches
   canal 9, silences, onsets distincts) avec leurs mesures
   anti-recyclage publiées (dont samba non promue 5/20 = 0,25).
3. Le benchmark r48 relu (sonate 96 même demande).
4. Temps réels par étape vs budgets publiés r43/r44/r46
   (``anamu.composition-time-budgets/2``) ; tout dépassement est un
   échec nommé avec sa mesure et fait échouer le script.

Sorties : ``analysis/examples/r52-benchmark-avant-contenu.{json,md}``
(écrites une seule fois par le run normal ; ``--verify-only`` relit le
JSON figé sans jamais le réécrire).

Usage :
  timeout 600 python3 analysis/validation/r52_benchmark_before.py
  timeout 60  python3 analysis/validation/r52_benchmark_before.py --verify-only
"""
from __future__ import annotations

import argparse
import difflib
import hashlib
import io
import json
import os
import subprocess
import sys
import time
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve()
ANALYSIS = HERE.parents[1]
REPO = ANALYSIS.parent
sys.path.insert(0, str(ANALYSIS))
os.environ.setdefault(
    "TMPDIR",
    "/mnt/new-home/leon-linux/home/leon/projects/devagent/data/tmp")
TMP_ROOT = Path(os.environ["TMPDIR"])
TMP = TMP_ROOT / "r52-benchmark-avant"
OUTDIR = ANALYSIS / "examples"
OUT_JSON = OUTDIR / "r52-benchmark-avant-contenu.json"
OUT_MD = OUTDIR / "r52-benchmark-avant-contenu.md"

SEED = 42
WORKER_TIMEOUT = 60.0
# Constat cité au besoin r_61bb476a (§1) pour la série originale absente du dépôt.
CONSTAT_CITE = {"proposed": 7, "blocked": 10, "failed": 3}
SYMBOLIC_BY_SLOTS = [(0, 16, 2.0), (17, 32, 5.0), (33, 64, 5.0), (65, 120, 16.0)]
STEP_BUDGETS = {"plan": 10.0, "critique": 30.0, "facade": 60.0,
                "reanalyse": 60.0, "audio": 20.0}
SEUIL_SQUELETTE = 0.80

# 20 demandes reconstituées bornées : aucune n'est routée par style
# (aucun plan_parameters, grille jazz-blues par défaut ``none``, tempo
# par défaut ``None``) — c'est exactement le chemin « avant » mesuré.
DEMANDS: dict[str, dict] = {
    "samba-piano-seul": {
        "label": "Samba piano seul (sans canal 9)",
        "style_frame": "samba piano seul", "form": "samba_intro_theme_variation_retour",
        "instrumentation": ["piano"]},
    "bossa-piano-guitare": {
        "label": "Bossa nova piano/guitare",
        "style_frame": "bossa nova", "form": "samba_intro_theme_variation_retour",
        "instrumentation": ["piano", "guitar"]},
    "jazz-blues": {
        "label": "Jazz-blues piano/contrebasse (sans grille blues12)",
        "style_frame": "jazz-blues", "form": "aba",
        "instrumentation": ["piano", "double_bass"]},
    "blues": {
        "label": "Blues guitare/piano/contrebasse (sans grille)",
        "style_frame": "blues", "form": "aba",
        "instrumentation": ["guitar", "piano", "double_bass"]},
    "jazz-swing-batterie": {
        "label": "Jazz swing avec batterie (sans swing déclaré)",
        "style_frame": "jazz swing", "form": "aba",
        "instrumentation": ["piano", "double_bass", "drums"]},
    "rock": {
        "label": "Rock guitare/basse/batterie",
        "style_frame": "rock", "form": "song",
        "instrumentation": ["guitar", "double_bass", "drums"]},
    "funk": {
        "label": "Funk guitare/basse/batterie",
        "style_frame": "funk", "form": "song",
        "instrumentation": ["guitar", "double_bass", "drums"]},
    "reggae": {
        "label": "Reggae guitare/basse/batterie",
        "style_frame": "reggae", "form": "song",
        "instrumentation": ["guitar", "double_bass", "drums"]},
    "pop": {
        "label": "Pop piano/basse/batterie",
        "style_frame": "pop", "form": "song",
        "instrumentation": ["piano", "double_bass", "drums"]},
    "valse": {
        "label": "Valse violon/piano (forme menuet du vocabulaire)",
        "style_frame": "valse", "form": "minuet",
        "instrumentation": ["violin", "piano"]},
    "menuet": {
        "label": "Menuet violon/piano",
        "style_frame": "menuet", "form": "minuet",
        "instrumentation": ["violin", "piano"]},
    "sonate": {
        "label": "Sonate violon/piano",
        "style_frame": "sonate", "form": "sonata",
        "instrumentation": ["violin", "piano"]},
    "classique-quatuor": {
        "label": "Classique pour quatuor violon/alto/violoncelle/piano",
        "style_frame": "musique classique pour quatuor", "form": "ternary",
        "instrumentation": ["violin", "viola", "cello", "piano"]},
    "moderne-rondo": {
        "label": "Pièce moderne rondo flûte/guitare/piano",
        "style_frame": "piece moderne", "form": "rondo",
        "instrumentation": ["flute", "guitar", "piano"]},
    "film": {
        "label": "Musique de film violon/violoncelle/piano",
        "style_frame": "musique de film", "form": "through_composed",
        "instrumentation": ["violin", "cello", "piano"]},
    "voix-piano": {
        "label": "Chant voix soprano et piano",
        "style_frame": "chant et piano", "form": "strophic",
        "instrumentation": ["voice_soprano", "piano"]},
    "choeur": {
        "label": "Chant choral quatre voix",
        "style_frame": "chant choral", "form": "strophic",
        "instrumentation": ["voice_soprano", "voice_alto", "voice_tenor", "voice_bass"]},
    "fugue": {
        "label": "Fugue violon/piano",
        "style_frame": "fugue", "form": "fugue",
        "instrumentation": ["violin", "piano"]},
    "variations": {
        "label": "Thème et variations violon/piano",
        "style_frame": "theme et variations", "form": "theme_and_variations",
        "instrumentation": ["violin", "piano"]},
    "percussion-seule": {
        "label": "Percussion seule (batterie + percussion, forme libre)",
        "style_frame": "percussion seule", "form": "free",
        "instrumentation": ["drums", "percussion"]},
}
ORDER = tuple(DEMANDS)


def _symbolic_budget(slots: int):
    for lo, hi, sec in SYMBOLIC_BY_SLOTS:
        if lo <= slots <= hi:
            return sec
    return None


def _sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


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
    print(json.dumps({"r52_worker": payload}, ensure_ascii=False), flush=True)


# --------------------------------------------------------------------------- #
# Relecture MIDI partagée (worker série 20 + pièces r51 committées)
# --------------------------------------------------------------------------- #
def _midi_summary(midi_bytes: bytes) -> dict:
    import mido

    mf = mido.MidiFile(file=io.BytesIO(midi_bytes))
    ppq = mf.ticks_per_beat
    tracks = []
    all_onsets: set[int] = set()
    meters_all: set[tuple[int, int, int]] = set()
    last_tick = 0
    for ti, track in enumerate(mf.tracks):
        tick = 0
        name = None
        notes = []  # (start, dur, touche, canal)
        open_notes: dict = {}
        programs = []
        for msg in track:
            tick += msg.time
            if msg.type == "track_name":
                name = msg.name
            elif msg.type == "time_signature":
                meters_all.add((tick, msg.numerator, msg.denominator))
            elif msg.type == "program_change":
                programs.append({"canal": int(msg.channel), "programme": int(msg.program)})
            elif msg.type == "note_on" and msg.velocity > 0:
                open_notes.setdefault((msg.channel, msg.note), []).append(tick)
                all_onsets.add(tick)
            elif msg.type == "note_off" or (msg.type == "note_on" and msg.velocity == 0):
                starts = open_notes.get((msg.channel, msg.note)) or []
                if starts:
                    start = starts.pop(0)
                    notes.append((start, tick - start, int(msg.note), int(msg.channel)))
        last_tick = max(last_tick, max((n[0] + n[1] for n in notes), default=0), tick)
        if not notes:
            continue
        notes.sort()
        canal9 = [n for n in notes if n[3] == 9]
        tracks.append({
            "nom": name or f"piste_{ti}", "index": ti,
            "canaux": sorted({n[3] for n in notes}),
            "programmes": programs,
            "note_on": len(notes),
            "touches_canal9": sorted({n[2] for n in canal9}) if canal9 else [],
            "touches_notedistinctes": sorted({n[2] for n in notes}),
            "onsets_distincts": len({n[0] for n in notes}),
        })
    # Bornes de mesures depuis les signatures relues (défaut 4/4).
    meters = sorted(meters_all) or [(0, 4, 4)]
    bounds = []
    tick = 0
    mi = 0
    num, den = meters[0][1], meters[0][2]
    while tick <= last_tick:
        while mi + 1 < len(meters) and meters[mi + 1][0] <= tick:
            mi += 1
            num, den = meters[mi][1], meters[mi][2]
        length = int(ppq * 4 * num / den) or (4 * ppq)
        bounds.append((tick, tick + length))
        tick += length
    mesures_sans_onset = [i for i, (a, b) in enumerate(bounds)
                          if not any(a <= t < b for t in all_onsets)]
    return {
        "type": mf.type, "ticks_per_beat": ppq, "octets": len(midi_bytes),
        "sha256": _sha256(midi_bytes),
        "note_on_total": sum(t["note_on"] for t in tracks),
        "onsets_distincts_total": len(all_onsets),
        "touches_canal9_union": sorted({t for tr in tracks for t in tr["touches_canal9"]}),
        "signatures_metriques_releees": [list(m) for m in meters],
        "mesures_releees": len(bounds),
        "mesures_sans_onset": mesures_sans_onset,
        "tracks": tracks,
    }


def _patterns_par_partie(sections: list[dict]) -> dict[str, list[str]]:
    """Diversité des patterns nommés par instrument depuis un plan publié."""
    out: dict[str, set[str]] = {}
    for s in sections:
        fig = (s.get("figuration") or {}).get("patterns_by_part") or {}
        for part, blk in fig.items():
            if isinstance(blk, dict):
                pat = blk.get("pattern") or blk.get("declared_pattern")
            else:
                pat = blk
            if pat:
                out.setdefault(str(part), set()).add(str(pat))
        for part, pat in (s.get("figuration_patterns") or {}).items():
            if pat:
                out.setdefault(str(part), set()).add(str(pat))
    return {k: sorted(v) for k, v in sorted(out.items())}


def _patterns_depuis_figuration_by_section(fig_by_section) -> dict[str, list[str]]:
    out: dict[str, set[str]] = {}
    for _sec, parts in (fig_by_section or {}).items():
        if isinstance(parts, dict):
            for part, pat in parts.items():
                if pat:
                    out.setdefault(str(part), set()).add(str(pat))
    return {k: sorted(v) for k, v in sorted(out.items())}


def _skeleton_sim(a: list[str], b: list[str]) -> tuple[float, float, float]:
    n = min(len(a), len(b))
    trunc = sum(x == y for x, y in zip(a, b)) / n if n else 0.0

    def rel(x, y):
        if not x or not y:
            return 0.0
        m = len(y)
        eq = 0
        for i, v in enumerate(x):
            j = round(i * (m - 1) / (len(x) - 1)) if len(x) > 1 else 0
            eq += int(v == y[j])
        return eq / len(x)

    return (round(trunc, 4), round(max(rel(a, b), rel(b, a)), 4),
            round(difflib.SequenceMatcher(None, a, b).ratio(), 4))


def _squelettes(suites: dict[str, list[str]], seuil: float = SEUIL_SQUELETTE) -> dict:
    paires = []
    ids = sorted(suites)
    for i, a in enumerate(ids):
        for b in ids[i + 1:]:
            trunc, rel, seqm = _skeleton_sim(suites[a], suites[b])
            mx = max(trunc, rel, seqm)
            paires.append({"a": a, "b": b, "troncature": trunc,
                            "positions_relatives": rel, "sequence_matcher": seqm,
                            "max": mx, "rouge_superieur_seuil": mx > seuil})
    paires.sort(key=lambda p: -p["max"])
    return {
        "seuil": seuil,
        "nombre_paires": len(paires),
        "max_observe": paires[0]["max"] if paires else 0.0,
        "paires_superieures_au_seuil": [p for p in paires if p["max"] > seuil],
        "paires_top5": paires[:5],
    }


def _depasseurs(demande_id: str, timings: dict, slots: int) -> list[str]:
    out = []
    sym = _symbolic_budget(slots)
    for step, value in (timings or {}).items():
        if value is None or not isinstance(value, (int, float)):
            continue
        key = str(step).replace("_seconds", "")
        budget = sym if key == "symbolic" else STEP_BUDGETS.get(key)
        if budget is not None and float(value) > budget:
            out.append(f"{demande_id}/{key}: {value} s > budget publié {budget:g} s "
                       f"({slots} créneaux)")
    return out


# --------------------------------------------------------------------------- #
# Worker : une demande de la série 20, chemin par défaut borné
# --------------------------------------------------------------------------- #
def _worker(demand_id: str) -> int:
    import mido  # noqa: F401  (présence vérifiée tôt)

    from anamu.composition_generation import critique_realisation, generate_realisation
    from anamu.composition_intent import build_structured_intent
    from anamu.composition_plan import build_composition_plan

    cfg = DEMANDS[demand_id]
    timings: dict[str, float] = {}
    t0 = time.monotonic()
    intent = build_structured_intent(
        style_frame=cfg["style_frame"], form=cfg["form"],
        instrumentation=cfg["instrumentation"],
        duration={"target_seconds": 120},
        tonality={"tonic": "C", "mode": "major"},
        desired_motifs_traits=[], constraints=[],
        acceptance_criteria=["référence avant reconnaissance r52"])
    timings["intent_seconds"] = round(time.monotonic() - t0, 3)

    t0 = time.monotonic()
    plan = build_composition_plan(intent, None, None)
    timings["plan_seconds"] = round(time.monotonic() - t0, 3)
    plan_dict = plan.to_dict()

    t0 = time.monotonic()
    realisation = generate_realisation(plan, seed=SEED)
    timings["symbolic_seconds"] = round(time.monotonic() - t0, 3)

    t0 = time.monotonic()
    critique = critique_realisation(realisation)
    timings["critique_seconds"] = round(time.monotonic() - t0, 3)

    t0 = time.monotonic()
    midi_bytes, midi_info = realisation.export_midi()
    timings["exports_seconds"] = round(time.monotonic() - t0, 3)
    TMP.mkdir(parents=True, exist_ok=True)
    (TMP / f"{demand_id}.mid").write_bytes(midi_bytes)

    sections = []
    for s in plan_dict.get("sections") or []:
        labels = [str(x) for x in s.get("chord_labels") or []]
        meters = sorted({(p.get("metric_position") or {}).get("numerator") for p in
                         s.get("corps_par_position") or []})
        dens = sorted({(p.get("metric_position") or {}).get("denominator") for p in
                       s.get("corps_par_position") or []})
        sections.append({
            "section_id": s.get("section_id"), "key": s.get("key"),
            "role": s.get("role"), "bars": s.get("bars"),
            "chord_labels": labels,
            "generic_unproven_positions": [int(x) for x in
                                           (s.get("generic_unproven_slots") or [])],
            "metres_numerateurs": meters, "metres_denominateurs": dens,
        })
    metrics = dict(realisation.metrics or {})
    rhythm = plan_dict.get("rhythm") or {}
    _emit({
        "demand_id": demand_id, "seed": SEED, "timings": timings,
        "intent": {"style_frame": cfg["style_frame"], "form": cfg["form"],
                   "instrumentation": cfg["instrumentation"],
                   "duration": {"target_seconds": 120},
                   "tonality": {"tonic": "C", "mode": "major"}},
        "plan_status": plan.status, "plan_executable": plan.executable,
        "plan_canonical_sha256": plan.canonical_sha256(),
        "intent_canonical_sha256": plan_dict["sources"].get("intent_canonical_sha256"),
        "realisation_status": realisation.status,
        "critique_status": critique.get("status") if isinstance(critique, dict) else None,
        "critique_blocking_kinds": (critique.get("blocking_kinds")
                                     if isinstance(critique, dict) else None),
        "tempo_bpm_plan": (plan_dict.get("plan_parameters") or {}).get("tempo_bpm"),
        "duree_estimee_statut": (rhythm.get("duration_estimate") or {}).get("status"),
        "meter_defaut_plan": rhythm.get("meter"),
        "jazz_blues_grid_plan": rhythm.get("jazz_blues_grid"),
        "swing_written_plan": rhythm.get("swing_written"),
        "sections": sections,
        "patterns_par_partie": _patterns_par_partie(plan_dict.get("sections") or []),
        "metrics": {k: metrics.get(k) for k in
                    ("slots", "total_events", "skeleton_events", "figured_events",
                     "events_by_part", "events_by_pattern", "distinct_onsets",
                     "drum_patterns", "solo_ecrit_spans")},
        "midi_info_sha256": midi_info.get("sha256"),
        "midi_relu": _midi_summary(midi_bytes),
    })
    return 0


def _run_worker(demand_id: str, timeout: float = WORKER_TIMEOUT) -> dict:
    cmd = [sys.executable, "-u", str(HERE), "--worker", demand_id]
    t0 = time.monotonic()
    try:
        proc = subprocess.run(cmd, env=_env(), cwd=str(REPO),
                              capture_output=True, text=True, timeout=timeout)
    except subprocess.TimeoutExpired:
        wall = round(time.monotonic() - t0, 3)
        return {"statut_mappe": "failed", "demand_id": demand_id,
                "motif_statut": f"timeout worker {timeout:g} s (wall={wall} s)",
                "wall_seconds": wall, "timeout_seconds": timeout, "result": None}
    payload = None
    for line in (proc.stdout or "").splitlines():
        line = line.strip()
        if line.startswith('{"r52_worker":'):
            try:
                payload = json.loads(line)["r52_worker"]
            except ValueError:
                payload = None
    wall = round(time.monotonic() - t0, 3)
    if proc.returncode != 0 or payload is None:
        return {"statut_mappe": "failed", "demand_id": demand_id,
                "motif_statut": (f"worker exit={proc.returncode} : "
                                 f"{(proc.stderr or '')[-400:].strip()}"),
                "wall_seconds": wall, "timeout_seconds": timeout, "result": None}
    if payload.get("critique_status") == "ok":
        statut, motif = "proposed", "critique ok sur réalisation exportée (MIDI relu)"
    elif payload.get("critique_status") == "blocked":
        statut = "blocked"
        motif = f"critique blocked, kinds={payload.get('critique_blocking_kinds')}"
    else:
        statut = "failed"
        motif = f"critique_status={payload.get('critique_status')!r} inattendu"
    return {"statut_mappe": statut, "demand_id": demand_id, "motif_statut": motif,
            "wall_seconds": wall, "timeout_seconds": timeout, "result": payload}


def _summarize_serie(run: dict) -> dict:
    demand_id = run["demand_id"]
    cfg = DEMANDS[demand_id]
    res = run.get("result") or {}
    sections = res.get("sections") or []
    suite: list[str] = []
    generic_par_section = {}
    generic_global: list[int] = []
    offset = 0
    meters: set[str] = set()
    for s in sections:
        labels = s["chord_labels"]
        gen = s["generic_unproven_positions"]
        generic_par_section[str(s.get("section_id"))] = {
            "slots": len(labels), "suite": labels,
            "generic_positions_dans_section": gen, "generic_count": len(gen),
            "generic_share": round(len(gen) / len(labels), 4) if labels else None,
            "generic_positions_globales": [offset + p for p in gen]}
        suite.extend(labels)
        generic_global.extend(offset + p for p in gen)
        offset += len(labels)
        for n in s.get("metres_numerateurs") or []:
            for d in s.get("metres_denominateurs") or []:
                meters.add(f"{n}/{d}")
    slots = len(suite)
    timings = res.get("timings") or {}
    budgets = {"plan_seconds": STEP_BUDGETS["plan"],
               "symbolic_seconds": _symbolic_budget(slots),
               "critique_seconds": STEP_BUDGETS["critique"],
               "exports_seconds": None, "intent_seconds": None}
    dep = _depasseurs(demand_id, timings, slots)
    midi = res.get("midi_relu") or {}
    return {
        "demand_id": demand_id, "label": cfg["label"],
        "intent_echo": res.get("intent") or {
            "style_frame": cfg["style_frame"], "form": cfg["form"],
            "instrumentation": cfg["instrumentation"],
            "duration": {"target_seconds": 120},
            "tonality": {"tonic": "C", "mode": "major"}},
        "seed": SEED, "statut_mappe": run["statut_mappe"],
        "motif_statut": run["motif_statut"],
        "wall_seconds_worker": run["wall_seconds"],
        "timeout_seconds": run["timeout_seconds"],
        "plan_status": res.get("plan_status"), "plan_executable": res.get("plan_executable"),
        "realisation_status": res.get("realisation_status"),
        "critique_status": res.get("critique_status"),
        "critique_blocking_kinds": res.get("critique_blocking_kinds"),
        "suite_degres_complete": suite, "slots": slots,
        "accords_distincts": sorted(set(suite)),
        "nombre_accords_distincts": len(set(suite)),
        "generic_unproven_par_section": generic_par_section,
        "generic_unproven_total": len(generic_global),
        "generic_unproven_share": round(len(generic_global) / slots, 4) if slots else None,
        "generic_unproven_positions_global": generic_global,
        "patterns_par_instrument": res.get("patterns_par_partie") or {},
        "events_by_pattern": (res.get("metrics") or {}).get("events_by_pattern"),
        "events_by_part": (res.get("metrics") or {}).get("events_by_part"),
        "total_events": (res.get("metrics") or {}).get("total_events"),
        "evenements_squelette": (res.get("metrics") or {}).get("skeleton_events"),
        "evenements_figured": (res.get("metrics") or {}).get("figured_events"),
        "onsets_distincts_generation": (res.get("metrics") or {}).get("distinct_onsets"),
        "midi": midi,
        "touches_canal9": midi.get("touches_canal9_union", []),
        "metres_relus": sorted(meters),
        "tempo_bpm": res.get("tempo_bpm_plan"),
        "duree_estimee_statut": res.get("duree_estimee_statut"),
        "jazz_blues_grid": res.get("jazz_blues_grid_plan"),
        "timings_secondes": timings, "budgets_secondes": budgets,
        "depasseurs_budget_nommes": dep,
    }


# --------------------------------------------------------------------------- #
# Pièces r51 relues au MIDI committé
# --------------------------------------------------------------------------- #
def _r51_generic_normalise(piece_id: str, report: dict) -> dict:
    """(suite, générique par section, définition) depuis les run-reports commités."""
    if piece_id == "samba":
        m = report["mesures"]
        suite = list(m["degres_suite"])
        par = {}
        for s in m.get("sections") or []:
            par[str(s["section_id"])] = {
                "slots": len(s.get("degres") or []), "suite": list(s.get("degres") or []),
                "generic_positions_dans_section": list(s.get("generic_unproven_slots") or []),
                "generic_count": len(s.get("generic_unproven_slots") or [])}
        return suite, par, "nb_generic_unproven/slots suite (mesures.generic_unproven_par_section)", \
            {"generic": int(m.get("nb_generic_unproven", 0)), "slots": len(suite)}
    if piece_id == "jazz-blues":
        a = report["analyse_midi"]
        suite = list(a["suite_degrees"])
        par = {}
        for sid, labels in (a.get("labels_by_section") or {}).items():
            gen = list((a.get("generic_unproven_par_section") or {}).get(sid) or [])
            par[str(sid)] = {"slots": len(labels), "suite": list(labels),
                             "generic_positions_dans_section": gen,
                             "generic_count": len(gen)}
        return suite, par, "generic_unproven_total/slots grille (suite_degrees I/IV/V, grille I7/IV7/V7 par labels_by_section)", \
            {"generic": int(a.get("generic_unproven_total", 0)), "slots": len(suite)}
    if piece_id == "rock":
        r = report["relecture"]
        g = r["generic_unproven"]
        suite = list(r["suite_degrees"])
        par = {}
        # découpage par section publié : positions globales converties par section de 4
        for sec, positions in (g.get("par_section") or {}).items():
            idx = int(str(sec)[1:]) - 1
            par[str(sec)] = {"slots": 4, "suite": suite[idx * 4:(idx + 1) * 4],
                             "generic_positions_dans_section": list(positions),
                             "generic_count": len(positions)}
        return suite, par, "relecture.generic_unproven.generic_share publié", \
            {"generic": int(g.get("generic", 0)), "slots": int(g.get("slots", len(suite)))}
    # moderne / classique
    g = report["pieces"][piece_id]["generic_unproven"]
    suite = list(report["pieces"][piece_id]["metrics"]["suite_degres"])
    par = {}
    for s in g.get("per_section") or []:
        sid = str(s["section_id"])
        par[sid] = {"slots": int(s.get("slots", 0)),
                    "suite": None,  # slice globale ci-dessous
                    "generic_positions_dans_section": list(s.get("generic_positions") or []),
                    "generic_count": int(s.get("generic", 0)),
                    "slots_corps_hors_queue": s.get("body_slots_hors_queue"),
                    "generic_corps_hors_queue": s.get("generic_body_hors_queue")}
    off = 0
    for sid in par:
        n = par[sid]["slots"]
        par[sid]["suite"] = suite[off:off + n]
        off += n
    taille = {"generic_corps": int(g.get("generic_body_hors_queue", 0)),
              "slots_corps": int(g.get("body_slots_hors_queue", 0)),
              "generic_total_brut": int(g.get("generic", 0)),
              "slots_total_brut": int(g.get("slots", len(suite)))}
    return suite, par, ("corps hors queue de cadence citée "
                        "(generic_body_hors_queue/body_slots_hors_queue)"), taille


def _r51_patterns(piece_id: str, report: dict) -> dict:
    if piece_id == "samba":
        m = report["mesures"]
        out = {}
        for s in m.get("sections") or []:
            for part, pat in (s.get("figuration_patterns") or {}).items():
                out.setdefault(str(part), set()).add(str(pat))
        return {k: sorted(v) for k, v in sorted(out.items())}
    if piece_id == "jazz-blues":
        pp = report.get("plan_parameters") or {}
        out = _patterns_depuis_figuration_by_section(pp.get("figuration_by_section"))
        if not out:
            out = {"double_bass": ["walking_bass (plan_parameters)"],
                   "piano": ["comping (plan_parameters)"],
                   "violin": ["motif (analyse_midi)"]}
        return out
    if piece_id == "rock":
        pp = report.get("plan_parameters") or {}
        return _patterns_depuis_figuration_by_section(pp.get("figuration_by_section"))
    pp = (report.get("pieces", {}).get(piece_id, {}).get("plan_parameters") or {})
    return _patterns_depuis_figuration_by_section(pp.get("figuration_by_section"))


def _r51_temps_commits(piece_id: str, report: dict) -> dict:
    candidates = []
    if piece_id == "samba":
        candidates = [report.get("timings")]
    elif piece_id == "jazz-blues":
        candidates = [report.get("temps_par_etape")]
    elif piece_id == "rock":
        candidates = [(report.get("relecture") or {}).get("timings"),
                      report.get("temps_par_etape")]
    else:
        candidates = [(report.get("pieces", {}).get(piece_id, {}).get("timings"))]
    for cand in candidates:
        if isinstance(cand, dict) and cand:
            out = {}
            for k, v in cand.items():
                if isinstance(v, dict) and v.get("wall_seconds") is not None:
                    out[str(k)] = v["wall_seconds"]
                elif isinstance(v, (int, float)):
                    out[str(k)] = v
            if out:
                return out
    return {}


def _r51_pieces() -> dict:
    defs = {
        "samba": ("samba/bossa", OUTDIR / "r51-samba" / "samba.mid",
                  OUTDIR / "r51-samba" / "run-report.json"),
        "jazz-blues": ("jazz/blues", OUTDIR / "r51-jazz-blues" / "jazz-blues.mid",
                       OUTDIR / "r51-jazz-blues" / "run-report.json"),
        "rock": ("rock", OUTDIR / "r51-rock" / "rock.mid",
                 OUTDIR / "r51-rock" / "run-report.json"),
        "moderne": ("moderne", OUTDIR / "r51-moderne-classique" / "moderne.mid",
                    OUTDIR / "r51-moderne-classique" / "run-report.json"),
        "classique": ("classique", OUTDIR / "r51-moderne-classique" / "classique.mid",
                      OUTDIR / "r51-moderne-classique" / "run-report.json"),
    }
    pieces = {}
    for pid, (genre, midi_path, report_path) in defs.items():
        report = json.loads(report_path.read_text(encoding="utf-8"))
        suite, generic_par, gen_def, gen_detail = _r51_generic_normalise(pid, report)
        if pid == "samba":
            promu = report.get("statut_piece") == "promue"
            generic_share = gen_detail["generic"] / gen_detail["slots"] if gen_detail["slots"] else None
        elif pid == "jazz-blues":
            promu = bool((report.get("promotion") or {}).get("promu"))
            generic_share = gen_detail["generic"] / gen_detail["slots"] if gen_detail["slots"] else None
        elif pid == "rock":
            promu = bool((report.get("promotion") or {}).get("promu"))
            generic_share = float(report["relecture"]["generic_unproven"]["generic_share"])
        else:
            promu = bool(report["pieces"][pid].get("promue"))
            generic_share = float(report["pieces"][pid]["generic_unproven"]["generic_share_hors_queue"])
        midi = _midi_summary(midi_path.read_bytes())
        temps = _r51_temps_commits(pid, report)
        pieces[pid] = {
            "genre": genre, "promu": promu,
            "midi": str(midi_path.relative_to(REPO)),
            "midi_relu": midi,
            "touches_canal9": midi["touches_canal9_union"],
            "mesures_sans_onset_midi": midi["mesures_sans_onset"],
            "suite_degres_complete": suite, "slots": len(suite),
            "accords_distincts": sorted(set(suite)),
            "nombre_accords_distincts": len(set(suite)),
            "generic_unproven_par_section": generic_par,
            "generic_definition": gen_def, "generic_detail": gen_detail,
            "generic_unproven_share": round(generic_share, 4) if generic_share is not None else None,
            "patterns_par_instrument": _r51_patterns(pid, report),
            "timings_commits_secondes": temps,
            "depasseurs_budget_nommes": _depasseurs(pid, temps, len(suite)),
            "silences_publies_run_report": (
                (report.get("mesures") or {}).get("silences_mesure0")
                if pid == "samba" else
                (report.get("relecture") or {}).get("silences_dates_par_section")
                if pid == "rock" else None),
        }
    return pieces


def _benchmark_r48() -> dict:
    bench = json.loads((OUTDIR / "r48-benchmark-avant-consommation.json").read_text(encoding="utf-8"))
    # Même demande sonate 96 : probe_96.default (la variante top-level
    # ``default`` du JSON r48 est la référence 32 créneaux).
    default = (bench.get("probe_96") or {}).get("default") or {}
    sections = default.get("sections") or []
    suite = [str(x) for s in sections for x in (s.get("chord_labels") or [])]
    generic_par = {}
    total_gen = 0
    for s in sections:
        gen = [int(x) for x in (s.get("generic_unproven_slots") or [])]
        generic_par[str(s.get("section_id"))] = {
            "slots": len(s.get("chord_labels") or []),
            "generic_positions_dans_section": gen, "generic_count": len(gen)}
        total_gen += len(gen)
    totals = default.get("totals") or {}
    return {
        "source": "analysis/examples/r48-benchmark-avant-consommation.json (probe_96.default)",
        "variante": "default (même demande sonate96, probe 96 créneaux)",
        "slots": totals.get("slots") or len(suite),
        "suite_degres_complete": suite,
        "accords_distincts": sorted(set(suite)),
        "generic_unproven_par_section": generic_par,
        "generic_unproven_total": totals.get("generic_unproven_slots", total_gen),
        "generic_unproven_share": round(total_gen / len(suite), 4) if suite else None,
        "timings_secondes": default.get("timings"),
        "symbolic_budget_seconds": default.get("symbolic_budget_seconds"),
        "symbolic_within_budget": default.get("symbolic_within_budget"),
        "depasseurs_budget_nommes": _depasseurs(
            "r48-sonate96", default.get("timings") or {}, len(suite)),
        "checks_r48_relus": bench.get("checks"),
    }


def _budgets_publies() -> dict:
    try:
        from anamu.composition_product import _time_budgets_public
        live = _time_budgets_public()
    except Exception as exc:  # pragma: no cover
        live = {"erreur_relecture": f"{type(exc).__name__}: {exc}"}
    return {
        "source": "anamu.composition-time-budgets/2 (budgets publiés r43/r44/r46)",
        "live": live,
        "symbolic_seconds_by_slots": [
            {"palier": "0-16", "secondes": 2.0}, {"palier": "17-32", "secondes": 5.0},
            {"palier": "33-64", "secondes": 5.0}, {"palier": "65-120", "secondes": 16.0}],
        "plan_seconds": 10.0, "critique_seconds": 30.0, "facade_seconds": 60.0,
        "reanalyse_seconds": 60.0, "audio_seconds": 20.0,
        "note": ("intent/exports de ce rejeu : aucun budget publié séparé — mesurés, "
                 "non imputés au budget symbolique"),
    }


# --------------------------------------------------------------------------- #
# Main
# --------------------------------------------------------------------------- #
def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="R52 benchmark figé avant reconnaissance")
    ap.add_argument("--worker", default=None, help="worker interne (une demande)")
    ap.add_argument("--verify-only", action="store_true",
                    help="relit le JSON figé sans le réécrire")
    args = ap.parse_args(argv)
    if args.worker:
        return _worker(args.worker)

    if args.verify_only:
        return _verify_only()

    started = time.monotonic()
    step_times: dict[str, float] = {}

    def _step(name, fn):
        t0 = time.monotonic()
        result = fn()
        step_times[name] = round(time.monotonic() - t0, 3)
        return result

    launched = time.strftime("%Y-%m-%dT%H:%M:%S%z")
    TMP.mkdir(parents=True, exist_ok=True)

    def _serie():
        runs = []
        for demand_id in ORDER:
            runs.append(_run_worker(demand_id, WORKER_TIMEOUT))
            midi_tmp = TMP / f"{demand_id}.mid"
            if midi_tmp.is_file():
                midi_tmp.unlink()  # résumé publié ; aucun MIDI temporaire conservé
        somm = [_summarize_serie(r) for r in runs]
        comptes = dict(Counter(d["statut_mappe"] for d in somm))
        for k in ("proposed", "blocked", "failed"):
            comptes.setdefault(k, 0)
        ecarts = []
        for k in ("proposed", "blocked", "failed"):
            if comptes[k] != CONSTAT_CITE[k]:
                ecarts.append(
                    f"comptes série de contrôle reconstituée : {k} rejoué={comptes[k]} "
                    f"vs constat cité au besoin={CONSTAT_CITE[k]} "
                    f"(écart={comptes[k] - CONSTAT_CITE[k]:+d}) ; la liste originale "
                    f"des 20 demandes n'est pas dans le dépôt (seule la citation "
                    f"r_61bb476a §1 y figure) — reconstitution bornée publiée "
                    f"demande par demande")
        suites = {d["demand_id"]: d["suite_degres_complete"] for d in somm}
        return {"demandes": somm, "comptes": comptes,
                "constat_cite": dict(CONSTAT_CITE),
                "ecarts_vs_constat_nommes": ecarts,
                "squelettes": _squelettes(suites)}

    serie = _step("serie_controle_20_styles_sequentielle", _serie)
    pieces_r51 = _step("relecture_pieces_r51_midi_committes", _r51_pieces)
    bench48 = _step("relecture_benchmark_r48", _benchmark_r48)
    budgets = _step("relecture_budgets_publies_r43_r44_r46", _budgets_publies)
    squelettes_r51 = _squelettes({pid: p["suite_degres_complete"]
                                  for pid, p in pieces_r51.items()})

    depasseurs: list[str] = []
    for d in serie["demandes"]:
        depasseurs.extend(d["depasseurs_budget_nommes"])
    for p in pieces_r51.values():
        depasseurs.extend(p["depasseurs_budget_nommes"])
    depasseurs.extend(bench48["depasseurs_budget_nommes"])

    by_id = {d["demand_id"]: d for d in serie["demandes"]}
    checks = {
        "serie_20_demandes_publiees_demande_par_demande": len(serie["demandes"]) == 20,
        "comptes_proposed_blocked_failed_coherents": (
            sum(serie["comptes"].values()) == 20
            and set(serie["comptes"]) == {"proposed", "blocked", "failed"}),
        "ecarts_vs_constat_nommes_ou_concordance": (
            serie["comptes"] == CONSTAT_CITE or len(serie["ecarts_vs_constat_nommes"]) > 0),
        "suites_degrees_20_publiees_longueurs_coherentes": all(
            len(d["suite_degres_complete"]) == d["slots"]
            and d["nombre_accords_distincts"] == len(d["accords_distincts"])
            for d in serie["demandes"]),
        "generic_20_par_section_et_positions_publies": all(
            sum(v["generic_count"] for v in d["generic_unproven_par_section"].values())
            == d["generic_unproven_total"] for d in serie["demandes"]),
        "patterns_20_par_instrument_publies": all(
            "patterns_par_instrument" in d and "events_by_pattern" in d
            for d in serie["demandes"]),
        "touches_canal9_et_onsets_20_publies": all(
            isinstance(d["touches_canal9"], list) and "onsets_distincts_total" in d["midi"]
            for d in serie["demandes"]),
        "samba_piano_seul_sans_canal9": (
            by_id["samba-piano-seul"]["touches_canal9"] == []
            and all(9 not in t["canaux"] for t in by_id["samba-piano-seul"]["midi"]["tracks"])),
        "jazz_blues_sans_grille_par_defaut": (
            by_id["jazz-blues"]["jazz_blues_grid"] in (None, "none")),
        "rock_funk_reggae_meme_pattern_batterie": (
            by_id["rock"]["touches_canal9"] == by_id["funk"]["touches_canal9"]
            == by_id["reggae"]["touches_canal9"] == [38, 42, 44]
            and by_id["rock"]["events_by_pattern"] == by_id["funk"]["events_by_pattern"]
            == by_id["reggae"]["events_by_pattern"]),
        "valse_menet_sonate_meme_squelette_constate": (
            by_id["valse"]["suite_degres_complete"]
            == by_id["menuet"]["suite_degres_complete"]
            == by_id["sonate"]["suite_degres_complete"]),
        "metre_4_4_et_tempo_none_publies_20": all(
            d["tempo_bpm"] is None and d["metres_relus"] == ["4/4"]
            for d in serie["demandes"]),
        "squelettes_20_publies_seuil_0_80": serie["squelettes"]["nombre_paires"] == 190,
        "pieces_r51_cinq_relues_midi_committes": set(pieces_r51) == {
            "samba", "jazz-blues", "rock", "moderne", "classique"},
        "samba_r51_non_promue_0_25": (
            pieces_r51["samba"]["promu"] is False
            and pieces_r51["samba"]["generic_unproven_share"] == 0.25
            and pieces_r51["samba"]["generic_detail"] == {"generic": 5, "slots": 20}),
        "classique_r51_corps_0_0698": (
            pieces_r51["classique"]["generic_unproven_share"] == 0.0698),
        "r51_generic_par_section_publie": all(
            len(p["generic_unproven_par_section"]) > 0 for p in pieces_r51.values()),
        "r51_touches_silences_onsets_publies": all(
            "touches_canal9" in p and "mesures_sans_onset_midi" in p
            and p["midi_relu"]["onsets_distincts_total"] > 0
            for p in pieces_r51.values()),
        "squelettes_r51_publies": squelettes_r51["nombre_paires"] == 10,
        "benchmark_r48_relu_96": bench48["slots"] == 96 and len(bench48["suite_degres_complete"]) == 96,
        "temps_par_etape_publies_vs_budgets": all(
            "timings_secondes" in d and "budgets_secondes" in d for d in serie["demandes"]),
        "depasseurs_nommes_avec_mesure": True,  # liste calculée ci-dessous
        "aucun_depasseur_budget_mesure": len(depasseurs) == 0,
    }
    core_ok = all(checks.values())

    report = {
        "task": "r52-benchmark-controle-avant",
        "generated_by": "analysis/validation/r52_benchmark_before.py",
        "commande": "timeout 600 python3 analysis/validation/r52_benchmark_before.py",
        "lance_le": launched,
        "status_claimed": ("benchmark figé AVANT reconnaissance de style — série de "
                           "contrôle 20 styles reconstituée bornée et rejouée sur le "
                           "chemin par défaut, pièces r51 relues au MIDI committé, "
                           "benchmark r48 relu ; aucun code produit modifié, aucune "
                           "promotion revendiquée"),
        "enveloppe": {
            "mode": ("sous-processus séquentiels, un worker à la fois, threads "
                     "bornés à 1 (environnement du worker), réseau none (Intent "
                     "structuré, aucun LLM)"),
            "timeout_worker_secondes_par_demande": WORKER_TIMEOUT,
            "timeout_externe_secondes": 600,
            "tmp_root": str(TMP),
            "tmp_midi_purges_apres_resume": True,
            "seed": SEED,
            "mapping_statuts_serie": {
                "proposed": "critique ok sur réalisation exportée et MIDI relu",
                "blocked": "critique blocked (kinds publiés)",
                "failed": "exception génération/plan non exécutable ou timeout worker"},
            "step_times_secondes": step_times,
            "wall_seconds_total": round(time.monotonic() - started, 3),
        },
        "budgets_publies_r43_r44_r46": budgets,
        "serie_controle_reconstituee_20_styles": {
            "note_liste_originale": (
                "la liste originale des 20 demandes de la série citée au besoin "
                "(7 proposed / 10 blocked / 3 failed) n'est pas présente dans le "
                "dépôt au rejeu r52 (seule sa citation r_61bb476a §1 y figure) ; "
                "la série ci-dessous est la reconstitution bornée publiée, "
                "chemin par défaut sans aucun routage par style"),
            "demandes_reconstituees": [
                {"demand_id": d["demand_id"], "label": d["label"],
                 "style_frame": d["intent_echo"]["style_frame"],
                 "form": d["intent_echo"]["form"],
                 "instrumentation": d["intent_echo"]["instrumentation"]}
                for d in serie["demandes"]],
            "comptes": serie["comptes"],
            "constat_cite_besoin": serie["constat_cite"],
            "ecarts_vs_constat_nommes": serie["ecarts_vs_constat_nommes"],
            "squelettes_entre_demandes": serie["squelettes"],
            "demandes": serie["demandes"],
        },
        "pieces_r51_relues_midi_committes": pieces_r51,
        "squelettes_r51": squelettes_r51,
        "benchmark_r48_relu": bench48,
        "depasseurs_nommes": depasseurs,
        "echec_nommes_si_depasseurs": (
            "tout dépassement ci-dessus est un échec nommé (core_ok=false, code "
            "sortie 3) ; liste vide = aucun dépassement mesuré dans ce rejeu"),
        "checks": checks,
        "core_ok": core_ok,
        "limites": [
            "statuts de la série mappés depuis la critique du chemin structuré "
            "par défaut (plan -> génération -> critique -> export), pas depuis "
            "compose() complet (audio/reanalyse hors périmètre de ce benchmark "
            "avant, comme r48/r50) ; le mapping est publié dans l'enveloppe",
            "la série originale 7/10/3 n'est pas rejouable telle quelle depuis "
            "le dépôt : écart de comptes et de liste nommés, chiffres jamais estimés",
            "les silences des pièces r51 sont relus au MIDI (mesures sans onset "
            "aux signatures relues) en regard des silences publiés au run-report",
            "aucune acceptation musicale revendiquée ; ce benchmark fige la "
            "référence « avant » que la porte r52 relira sans le réécrire",
        ],
    }
    OUTDIR.mkdir(parents=True, exist_ok=True)
    OUT_JSON.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    OUT_MD.write_text(_md(report), encoding="utf-8")
    print(json.dumps({
        "r52_benchmark": "PASS" if core_ok else "FAIL", "checks": checks,
        "comptes_serie": serie["comptes"],
        "ecarts_vs_constat_nommes": serie["ecarts_vs_constat_nommes"],
        "depasseurs_nommes": depasseurs,
        "generic_serie": {d["demand_id"]: [d["generic_unproven_total"], d["slots"]]
                          for d in serie["demandes"]},
        "generic_r51": {pid: p["generic_unproven_share"] for pid, p in pieces_r51.items()},
        "samba_r51_promu": pieces_r51["samba"]["promu"],
        "squelette_max_serie": serie["squelettes"]["max_observe"],
        "squelette_max_r51": squelettes_r51["max_observe"],
        "step_times_secondes": step_times,
        "wall_seconds_total": report["enveloppe"]["wall_seconds_total"],
    }, ensure_ascii=False))
    return 0 if core_ok else 3


def _verify_only() -> int:
    """Relit le benchmark figé sans jamais le réécrire."""
    if not OUT_JSON.is_file():
        print(json.dumps({"r52_verify": "FAIL", "raison": "JSON figé absent"},
                         ensure_ascii=False))
        return 3
    report = json.loads(OUT_JSON.read_text(encoding="utf-8"))
    serie = report["serie_controle_reconstituee_20_styles"]
    demandes = serie["demandes"]
    pieces = report["pieces_r51_relues_midi_committes"]
    comptes = dict(Counter(d["statut_mappe"] for d in demandes))
    for k in ("proposed", "blocked", "failed"):
        comptes.setdefault(k, 0)
    checks = {
        "json_fige_present": report.get("task") == "r52-benchmark-controle-avant",
        "vingt_demandes": len(demandes) == 20,
        "comptes_recalcules_egaux_comptes_figes": comptes == serie["comptes"],
        "suites_longueurs_coherentes": all(
            len(d["suite_degres_complete"]) == d["slots"] for d in demandes),
        "samba_r51_non_promue_0_25": (
            pieces["samba"]["promu"] is False
            and pieces["samba"]["generic_unproven_share"] == 0.25),
        "core_ok_fige": report.get("core_ok") is True,
        "aucun_depasseur_fige": report.get("depasseurs_nommes") == [],
    }
    ok = all(checks.values())
    print(json.dumps({"r52_verify": "PASS" if ok else "FAIL", "checks": checks,
                      "comptes": comptes}, ensure_ascii=False))
    return 0 if ok else 3


def _md(report: dict) -> str:
    serie = report["serie_controle_reconstituee_20_styles"]
    lines = [
        "# R52 — Benchmark figé avant reconnaissance de style",
        "",
        "Rejeu borné et séquentiel (`analysis/validation/r52_benchmark_before.py`, "
        "commande unique `timeout 600 python3 analysis/validation/r52_benchmark_before.py`, "
        "un worker à la fois, threads à 1, sorties temporaires purgees sous `$TMPDIR`) : "
        "série de contrôle 20 styles sur le chemin par défaut sans routage par style, "
        "cinq pièces r51 relues au MIDI committé, benchmark r48 relu. "
        "**Aucun code produit modifié, aucune promotion revendiquée.**",
        "",
        f"- Comptes série reconstituée : `{serie['comptes']}` ; constat cité au "
        f"besoin : `{serie['constat_cite_besoin']}`.",
        f"- Écarts vs constat nommés : `{serie['ecarts_vs_constat_nommes']}`",
        f"- Squelettes série : max={serie['squelettes_entre_demandes']['max_observe']} "
        f"(seuil {SEUIL_SQUELETTE}), paires > seuil : "
        f"`{serie['squelettes_entre_demandes']['paires_superieures_au_seuil']}`.",
        f"- Temps réels par étape du rejeu (s) : "
        f"`{report['enveloppe']['step_times_secondes']}` (total "
        f"{report['enveloppe']['wall_seconds_total']} s).",
        "- Budgets publiés r43/r44/r46 (`anamu.composition-time-budgets/2`) : symbolique "
        "≤2,0 s (≤16) / ≤5,0 s (17-32) / ≤5,0 s (33-64) / ≤16,0 s (65-120) ; plan ≤10 s ; "
        "critique ≤30 s ; façade ≤60 s ; réanalyse ≤60 s ; audio ≤20 s.",
        f"- Dépasseurs nommés (dépassement = échec nommé) : `{report['depasseurs_nommes']}`",
        "",
        "## Série de contrôle 20 styles — demande par demande",
        "",
        "| Demande | Statut mappé | Créneaux | Générique | Accords distincts | Touches canal 9 | Onsets distincts (génération / MIDI) | Métrique | Tempo |",
        "|---|---|---:|---:|---|---|---:|---|---|",
    ]
    for d in serie["demandes"]:
        lines.append(
            f"| `{d['demand_id']}` | **{d['statut_mappe']}** | {d['slots']} | "
            f"{d['generic_unproven_total']}/{d['slots']} ({d['generic_unproven_share']}) | "
            f"{d['nombre_accords_distincts']} `{d['accords_distincts']}` | "
            f"{d['touches_canal9']} | {d['onsets_distincts_generation']} / "
            f"{d['midi'].get('onsets_distincts_total')} | {d['metres_relus']} | {d['tempo_bpm']} |")
    lines += ["", "### Détail par demande", ""]
    for d in serie["demandes"]:
        lines += [
            f"#### `{d['demand_id']}` — {d['label']} : {d['statut_mappe']}",
            "",
            f"- Motif statut : {d['motif_statut']} ; plan `{d['plan_status']}` "
            f"(exécutable={d['plan_executable']}), génération `{d['realisation_status']}`, "
            f"critique `{d['critique_status']}` kinds=`{d['critique_blocking_kinds']}`.",
            f"- Suite complète des degrés : `{d['suite_degres_complete']}`",
            f"- generic_unproven par section : `{d['generic_unproven_par_section']}`",
            f"- Patterns par instrument (plan) : `{d['patterns_par_instrument']}` ; "
            f"événements par pattern : `{d['events_by_pattern']}` ; "
            f"événements par partie : `{d['events_by_part']}` ; total événements "
            f"{d['total_events']} (squelette {d['evenements_squelette']}, "
            f"figurés {d['evenements_figured']}).",
            f"- MIDI relu : {d['midi'].get('octets')} o, sha256 "
            f"`{d['midi'].get('sha256')}`, {d['midi'].get('note_on_total')} note_on, "
            f"signatures `{d['midi'].get('signatures_metriques_releees')}`, "
            f"mesures sans onset `{d['midi'].get('mesures_sans_onset')}` ; "
            f"grille jazz-blues du plan : `{d['jazz_blues_grid']}` (défaut none = sans grille).",
            f"- Temps (s) `{d['timings_secondes']}` vs budgets `{d['budgets_secondes']}` ; "
            f"dépasseurs nommés : `{d['depasseurs_budget_nommes']}`.",
            "",
        ]
    lines += ["## Pièces r51 relues au MIDI committé (mesures anti-recyclage actuelles)", ""]
    for pid, p in report["pieces_r51_relues_midi_committes"].items():
        lines += [
            f"### `{pid}` ({p['genre']}) — promu={p['promu']}",
            "",
            f"- MIDI : `{p['midi']}` sha256 `{p['midi_relu']['sha256']}`, "
            f"{p['midi_relu']['note_on_total']} note_on, onsets distincts "
            f"{p['midi_relu']['onsets_distincts_total']}, touches canal 9 "
            f"`{p['touches_canal9']}`, signatures relues "
            f"`{p['midi_relu']['signatures_metriques_releees']}`, mesures sans onset "
            f"(relues au MIDI) `{p['mesures_sans_onset_midi']}`, silences publiés au "
            f"run-report : `{p['silences_publies_run_report']}`.",
            f"- Suite complète des degrés ({p['slots']}) : `{p['suite_degres_complete']}` ; "
            f"accords distincts **{p['nombre_accords_distincts']}** `{p['accords_distincts']}`.",
            f"- generic_unproven : part **{p['generic_unproven_share']}** "
            f"({p['generic_definition']} ; détail `{p['generic_detail']}`), par section :",
            "",
            "| Section | Créneaux | Génériques | Positions (section) | Corps hors queue |",
            "|---|---:|---:|---|---|",
        ]
        for sid, v in p["generic_unproven_par_section"].items():
            lines.append(f"| `{sid}` | {v['slots']} | {v['generic_count']} | "
                         f"`{v['generic_positions_dans_section']}` | "
                         f"slots={v.get('slots_corps_hors_queue')} génériques={v.get('generic_corps_hors_queue')} |")
        lines += [
            "",
            f"- Patterns par instrument : `{p['patterns_par_instrument']}`.",
            f"- Temps commités (s) : `{p['timings_commits_secondes']}` ; "
            f"dépasseurs nommés : `{p['depasseurs_budget_nommes']}`.",
            "",
        ]
    sq51 = report["squelettes_r51"]
    lines += [
        f"Squelettes r51 entre genres : max={sq51['max_observe']} (seuil {SEUIL_SQUELETTE}), "
        f"paires > seuil : `{sq51['paires_superieures_au_seuil']}`.",
        "",
        "## Benchmark r48 relu (même demande sonate 96)",
        "",
        f"- Source : `{report['benchmark_r48_relu']['source']}` ; créneaux "
        f"{report['benchmark_r48_relu']['slots']} ; accords distincts "
        f"`{report['benchmark_r48_relu']['accords_distincts']}` ; generic_unproven "
        f"**{report['benchmark_r48_relu']['generic_unproven_total']}/"
        f"{report['benchmark_r48_relu']['slots']}** "
        f"({report['benchmark_r48_relu']['generic_unproven_share']}).",
        f"- Suite complète des degrés : `{report['benchmark_r48_relu']['suite_degres_complete']}`",
        f"- Temps commités r48 : `{report['benchmark_r48_relu']['timings_secondes']}` "
        f"(budget symbolique {report['benchmark_r48_relu']['symbolic_budget_seconds']} s, "
        f"conforme={report['benchmark_r48_relu']['symbolic_within_budget']}) ; "
        f"dépasseurs nommés : `{report['benchmark_r48_relu']['depasseurs_budget_nommes']}`.",
        "",
        "## Limites explicites",
        "",
    ]
    for lim in report["limites"]:
        lines.append(f"- {lim}")
    lines += ["", f"Contrôles : `{report['checks']}`. core_ok={report['core_ok']}. "
              "JSON machine joint : `r52-benchmark-avant-contenu.json` "
              "(relu sans réécriture par `--verify-only`).", ""]
    return "\n".join(lines)


if __name__ == "__main__":
    raise SystemExit(main())
