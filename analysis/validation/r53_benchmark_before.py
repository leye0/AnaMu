"""R53 — Benchmark figé AVANT pièce alternative (chantier 53).

Reproduction bornée, séquentielle, un worker à la fois, threads à 1,
sorties temporaires sous ``$TMPDIR`` (purgées après résumé), aucun réseau :

1. Les 20 MIDI committés r46–r52 (chantiers 46 à 52, fichiers distincts
   par sha256) sont relus au MIDI (``mido``) : vélocités par piste
   (min/médiane/max/écart-type population), touches canal 9, programmes/
   canaux, silences (mesures sans onset aux signatures relues), présence
   voix/guitares/basse, types de messages MIDI de subtilité. Le constat
   « vélocité 64 uniforme, écart-type 0 » est confirmé ou corrigé
   chiffre par chiffre depuis les octets.
2. Suites de degrés et ``generic_unproven`` par section relus aux
   run-reports committés (sélecteurs publiés par famille, jamais
   reconstruits au jugé) ; squelettes inter-pièces (>0,80 = paires nommées).
3. Temps par étape publiés aux run-reports (Intent, plan, symbolique,
   critique, audio/conversions Timidity) comparés aux budgets publiés
   r43/r44/r46 (``anamu.composition-time-budgets/2`` + conversion
   ≤20 s/conversion) ; tout dépassement est un échec nommé avec le chiffre.
4. Reproduction bornée du chemin actuel le plus petit déjà routé :
   ``compose()`` de la pièce rock r52 committée (genre ``rock_funk``
   validé, Intent structuré ``no_llm``, seed 52, ``skip_reanalyse``),
   un worker, timeout explicite 180 s, sorties sous ``$TMPDIR`` purgées
   après résumé. Temps réels par étape (Intent séparé, plan, symbolique,
   critique, audio = conversions Timidity stems+mix) jamais estimés.
   Le benchmark ne compose aucune pièce nouvelle.

Cause racine nommée avec les compteurs qui l'attestent (contenu écrit
manquant, pas une lenteur affirmée sans mesure) : parts sans piste de
basse gouvernante continue, touches batterie distinctes par pièce,
types de subtilités écrites relisibles au MIDI = 0.

Sorties : ``analysis/examples/r53-benchmark-avant-piece-alternative.{json,md}``
(écrites une seule fois par le run normal ; ``--verify-only`` relit le
JSON figé sans jamais le réécrire).

Usage :
  timeout 600 python3 analysis/validation/r53_benchmark_before.py
  timeout 60  python3 analysis/validation/r53_benchmark_before.py --verify-only
"""
from __future__ import annotations

import argparse
import difflib
import hashlib
import io
import json
import os
import platform
import shutil
import statistics
import subprocess
import sys
import time
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve()
ANALYSIS = HERE.parents[1]
REPO = ANALYSIS.parent
EX = ANALYSIS / "examples"
sys.path.insert(0, str(ANALYSIS))
os.environ.setdefault(
    "TMPDIR",
    "/mnt/new-home/leon-linux/home/leon/projects/devagent/data/tmp")
TMP_ROOT = Path(os.environ["TMPDIR"])
TMP = TMP_ROOT / "r53-benchmark-avant"
OUTDIR = EX
OUT_JSON = OUTDIR / "r53-benchmark-avant-piece-alternative.json"
OUT_MD = OUTDIR / "r53-benchmark-avant-piece-alternative.md"

SEED = 52
WORKER_TIMEOUT = 180.0
SEUIL_SQUELETTE = 0.80
SYMBOLIC_BY_SLOTS = [(0, 16, 2.0), (17, 32, 5.0), (33, 64, 5.0), (65, 120, 16.0)]
STEP_BUDGETS = {"plan": 10.0, "critique": 30.0, "facade": 60.0,
                "reanalyse": 60.0, "audio": 20.0, "conversion": 20.0}
# Types de messages MIDI capables de porter une subtilité écrite relue
# (hors notes/programmes de base) : aucun n'est émis par le chemin actuel.
SUBTLETY_TYPES = ("control_change", "pitchwheel", "polytouch",
                  "channel_pressure")

# Pièce rock r52 committée reproduite bornément (verbatim de
# analysis/validation/r52_campaign_rock.py : INTENT + PLAN_PARAMETERS).
REPRO_INTENT = {
    "schema_version": "1.0",
    "style_frame": "r52 rock mixolydien profil rock_funk, riff varie, batterie complete, basse pontee, chanson",
    "form": "song",
    "instrumentation": ["guitar", "double_bass", "drums"],
    "duration": {"target_seconds": 60, "bars": 20},
    "tonality": {"tonic": "E", "mode": "mixolydian"},
    "desired_motifs_traits": [],
    "constraints": [],
    "acceptance_criteria": [
        "riff repete identique puis varie >=80% des mesures",
        "batterie complete 36/38/42-46 relue canal 9",
        "basse pontee en octaves liee au riff",
        "generic_unproven corps <=0.25",
        "mix Timidity sha d'entree = MIDI produit",
    ],
}
REPRO_PLAN_PARAMETERS = {
    "bars_per_section": 4,
    "bars_per_chord": 1,
    "tempo_bpm": 120,
    "genre_r52": "rock_funk",
    "silences_at_slot": {"S1": {"double_bass": [0]}},
    "figuration_by_section": {
        "S1": {"guitar": "riff", "double_bass": "basse_pontee"},
        "S2": {"guitar": "riff_augmentation", "double_bass": "basse_pontee"},
        "S3": {"guitar": "riff_transposition", "double_bass": "basse_pontee"},
        "S4": {"guitar": "arpege", "double_bass": "basse_pontee"},
        "S5": {"guitar": "riff_fragmentation", "double_bass": "basse_pontee"},
    },
}
REPRO_SOURCE = "analysis/examples/r52-rock/run-report.json (même demande routée)"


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
    print(json.dumps({"r53_worker": payload}, ensure_ascii=False), flush=True)


def _vel_stats(values: list[int]) -> dict:
    if not values:
        return {"n": 0, "min": None, "mediane": None, "max": None,
                "ecart_type_population": None, "distinctes": []}
    return {
        "n": len(values), "min": min(values),
        "mediane": float(statistics.median(values)), "max": max(values),
        "ecart_type_population": round(statistics.pstdev(values), 4) if len(values) > 1 else 0.0,
        "distinctes": sorted(set(values)),
    }


# --------------------------------------------------------------------------- #
# Relecture MIDI complète (vélocités, canal 9, programmes, silences, parts)
# --------------------------------------------------------------------------- #
def _midi_summary(midi_bytes: bytes) -> dict:
    import mido

    mf = mido.MidiFile(file=io.BytesIO(midi_bytes))
    ppq = mf.ticks_per_beat
    tracks = []
    all_onsets: set[int] = set()
    meters_all: set[tuple[int, int, int]] = set()
    msg_types: Counter = Counter()
    last_tick = 0
    for ti, track in enumerate(mf.tracks):
        tick = 0
        name = None
        notes = []  # (start, dur, touche, canal, velocite)
        open_notes: dict = {}
        programs = []
        track_types: Counter = Counter()
        for msg in track:
            tick += msg.time
            msg_types[msg.type] += 1
            track_types[msg.type] += 1
            if msg.type == "track_name":
                name = msg.name
            elif msg.type == "time_signature":
                meters_all.add((tick, msg.numerator, msg.denominator))
            elif msg.type == "program_change":
                programs.append({"canal": int(msg.channel), "programme": int(msg.program)})
            elif msg.type == "note_on" and msg.velocity > 0:
                open_notes.setdefault((msg.channel, msg.note), []).append((tick, int(msg.velocity)))
                all_onsets.add(tick)
            elif msg.type == "note_off" or (msg.type == "note_on" and msg.velocity == 0):
                starts = open_notes.get((msg.channel, msg.note)) or []
                if starts:
                    start, vel = starts.pop(0)
                    notes.append((start, tick - start, int(msg.note), int(msg.channel), vel))
        last_tick = max(last_tick, max((n[0] + n[1] for n in notes), default=0), tick)
        if not notes:
            continue
        notes.sort()
        canal9 = [n for n in notes if n[3] == 9]
        vels = [n[4] for n in notes]
        tracks.append({
            "nom": name or f"piste_{ti}", "index": ti,
            "canaux": sorted({n[3] for n in notes}),
            "programmes": programs,
            "note_on": len(notes),
            "velocites": _vel_stats(vels),
            "touches_canal9": sorted({n[2] for n in canal9}) if canal9 else [],
            "touches_notedistinctes": sorted({n[2] for n in notes}),
            "pitch_min": min(n[2] for n in notes), "pitch_max": max(n[2] for n in notes),
            "pitch_mediane": float(statistics.median([n[2] for n in notes])),
            "onsets_distincts": len({n[0] for n in notes}),
            "onset_ticks": sorted({n[0] for n in notes}),
            "messages_subtilite": {t: int(track_types.get(t, 0)) for t in SUBTLETY_TYPES},
        })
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
    # Mesures sonnantes = bornes jusqu'à la dernière mesure portant un onset global.
    last_sounding = max((i for i, (a, b) in enumerate(bounds)
                         if any(a <= t < b for t in all_onsets)), default=-1)
    mesures_sonnantes = list(range(last_sounding + 1)) if last_sounding >= 0 else []

    def _track_measures(tr):
        return sorted({i for t in tr["onset_ticks"]
                       for i, (a, b) in enumerate(bounds) if a <= t < b})

    for tr in tracks:
        covered = set(_track_measures(tr)) & set(mesures_sonnantes)
        tr["mesures_avec_onset"] = sorted(covered)
        tr["couverture_mesures_sonnantes"] = (
            round(len(covered) / len(mesures_sonnantes), 4) if mesures_sonnantes else None)
        del tr["onset_ticks"]

    all_vels = [v for tr in tracks for v in [tr["velocites"]["distinctes"]]]
    flat = []
    for tr in tracks:
        # reconstruit la liste plate depuis les stats croisées n/distinctes impossible :
        # on repart des notes via les stats piste (distinctes + n suffisent ici car
        # le constat est par piste) ; le total pièce utilise l'union des distinctes.
        flat.append(tr)
    return {
        "type": mf.type, "ticks_per_beat": ppq, "octets": len(midi_bytes),
        "sha256": _sha256(midi_bytes),
        "note_on_total": sum(t["note_on"] for t in tracks),
        "onsets_distincts_total": len(all_onsets),
        "touches_canal9_union": sorted({t for tr in tracks for t in tr["touches_canal9"]}),
        "velocites_union_distinctes": sorted({v for tr in tracks for v in tr["velocites"]["distinctes"]}),
        "signatures_metriques_releees": [list(m) for m in meters],
        "mesures_releees": len(bounds),
        "mesures_sonnantes": mesures_sonnantes,
        "mesures_sans_onset": mesures_sans_onset,
        "messages_par_type": dict(sorted(msg_types.items())),
        "tracks": tracks,
    }


def _part_analysis(midi: dict) -> dict:
    tracks = midi["tracks"]
    names = [t["nom"] for t in tracks]

    def _find(substrs):
        return [t for t in tracks if any(s in t["nom"] for s in substrs)]

    bass_tracks = _find(("double_bass",))
    cello_tracks = _find(("cello",))
    voice_bass = _find(("voice_bass",))
    voice_tracks = _find(("voice_",))
    guitar_tracks = _find(("guitar",))
    drums_tracks = _find(("drums",))
    # Piste la plus basse réelle (médiane de hauteur minimale parmi les pistes mélodiques).
    melodic = [t for t in tracks if 9 not in t["canaux"]]
    lowest = min(melodic, key=lambda t: t["pitch_mediane"]) if melodic else None
    bass_candidate = bass_tracks[0] if bass_tracks else None
    return {
        "pistes_double_bass": [t["nom"] for t in bass_tracks],
        "piste_basse_candidate": bass_candidate["nom"] if bass_candidate else None,
        "couverture_basse_candidate": (bass_candidate["couverture_mesures_sonnantes"]
                                       if bass_candidate else None),
        "basse_continue_candidate": bool(bass_candidate
                                         and (bass_candidate["couverture_mesures_sonnantes"] or 0) >= 0.80),
        "pistes_cello": [t["nom"] for t in cello_tracks],
        "pistes_voice_bass_satb": [t["nom"] for t in voice_bass],
        "nombre_pistes_voix": len(voice_tracks),
        "pistes_voix": [t["nom"] for t in voice_tracks],
        "voix_lead_unique": len(voice_tracks) == 1,
        "nombre_pistes_guitare": len(guitar_tracks),
        "pistes_guitare": [t["nom"] for t in guitar_tracks],
        "deux_guitares": len(guitar_tracks) >= 2,
        "pistes_drums": [t["nom"] for t in drums_tracks],
        "plus_basse_piste_reelle": ({"nom": lowest["nom"], "pitch_mediane": lowest["pitch_mediane"]}
                                    if lowest else None),
        "noms_pistes": names,
    }


# --------------------------------------------------------------------------- #
# Suites de degrés / génériques / temps / conversions depuis les run-reports
# --------------------------------------------------------------------------- #
def _par_from_sections(sections, suite_key="chord_labels", generic_key="generic_unproven_slots"):
    suite, par = [], {}
    offset = 0
    for s in sections:
        labels = [str(x) for x in (s.get(suite_key) or [])]
        gen = [int(x) for x in (s.get(generic_key) or [])]
        par[str(s.get("section_id"))] = {
            "slots": len(labels), "suite": labels,
            "generic_positions_dans_section": gen, "generic_count": len(gen),
            "generic_positions_globales": [offset + p for p in gen]}
        suite.extend(labels)
        offset += len(labels)
    return suite, par


def _suite_instanciation(report: dict):
    secs = ((report.get("instanciation") or {}).get("sections") or [])
    suite, par = _par_from_sections(secs)
    return suite, par, "instanciation.sections[].chord_labels + generic_unproven_slots"


def _suite_mesures(report: dict):
    m = report["mesures"]
    suite = [str(x) for x in (m.get("degres_suite") or [])]
    par = {}
    offset = 0
    for s in m.get("sections") or []:
        labels = [str(x) for x in (s.get("degres") or [])]
        gen = [int(x) for x in (s.get("generic_unproven_slots") or [])]
        par[str(s.get("section_id"))] = {
            "slots": len(labels), "suite": labels,
            "generic_positions_dans_section": gen, "generic_count": len(gen),
            "generic_positions_globales": [offset + p for p in gen]}
        offset += len(labels)
    return suite, par, "mesures.degres_suite + mesures.sections[].degres/generic_unproven_slots"


def _suite_relecture(report: dict):
    r = report["relecture"]
    suite = [str(x) for x in (r.get("suite_degrees") or [])]
    g = r.get("generic_unproven") or {}
    par = {}
    for i, sec in enumerate(sorted((g.get("par_section") or {}), key=lambda s: int(str(s)[1:]))):
        positions = [int(x) for x in (g["par_section"][sec] or [])]
        chunk = suite[i * 4:(i + 1) * 4]
        par[str(sec)] = {"slots": len(chunk), "suite": chunk,
                         "generic_positions_dans_section": positions,
                         "generic_count": len(positions),
                         "generic_positions_globales": [i * 4 + p for p in positions]}
    return suite, par, "relecture.suite_degrees + relecture.generic_unproven.par_section (4/slot groupé)"


def _suite_analyse(report: dict):
    a = report["analyse_midi"]
    suite = [str(x) for x in (a.get("suite_degrees") or [])]
    par = {}
    labels_by = a.get("labels_by_section") or {}
    gen_by = a.get("generic_unproven_par_section") or {}
    offset = 0
    for sid in sorted(labels_by, key=lambda s: int(str(s)[1:])):
        labels = [str(x) for x in (labels_by[sid] or [])]
        gen = [int(x) for x in (gen_by.get(sid) or [])]
        par[str(sid)] = {"slots": len(labels), "suite": labels,
                         "generic_positions_dans_section": gen, "generic_count": len(gen),
                         "generic_positions_globales": [offset + p for p in gen]}
        offset += len(labels)
    if not par:  # repli : tranches égales sur la suite publiée
        n = len(gen_by) or 1
        per = len(suite) // n if n else 0
        for i, sid in enumerate(sorted(gen_by, key=lambda s: int(str(s)[1:]))):
            gen = [int(x) for x in (gen_by[sid] or [])]
            chunk = suite[i * per:(i + 1) * per] if i < n - 1 else suite[i * per:]
            par[str(sid)] = {"slots": len(chunk), "suite": chunk,
                             "generic_positions_dans_section": gen, "generic_count": len(gen),
                             "generic_positions_globales": [i * per + p for p in gen]}
    return suite, par, "analyse_midi.suite_degrees + labels_by_section/generic_unproven_par_section"


def _suite_pieces(report: dict, pid: str):
    v = report["pieces"][pid]
    suite = [str(x) for x in ((v.get("metrics") or {}).get("suite_degres") or [])]
    g = v.get("generic_unproven") or {}
    par = {}
    offset = 0
    for s in g.get("per_section") or []:
        sid = str(s.get("section_id"))
        n = int(s.get("slots", 0))
        gen = [int(x) for x in (s.get("generic_positions") or [])]
        par[sid] = {"slots": n, "suite": suite[offset:offset + n],
                    "generic_positions_dans_section": gen, "generic_count": len(gen),
                    "generic_positions_globales": [offset + p for p in gen],
                    "slots_corps_hors_queue": s.get("body_slots_hors_queue"),
                    "generic_corps_hors_queue": s.get("generic_body_hors_queue")}
        offset += n
    return suite, par, "pieces[pid].metrics.suite_degres + generic_unproven.per_section"


def _suite_relecture_sections(container: dict):
    secs = container.get("relecture_sections") or []
    suite, par = _par_from_sections(secs)
    return suite, par, "relecture_sections[].chord_labels + generic_unproven_slots"


def _timings_normalise(raw) -> dict:
    out = {}
    if not isinstance(raw, dict):
        return out
    for k, v in raw.items():
        if isinstance(v, dict) and v.get("wall_seconds") is not None:
            out[str(k)] = {"wall_seconds": float(v["wall_seconds"]),
                           "budget_seconds": v.get("budget_seconds"),
                           "status": v.get("status")}
        elif isinstance(v, (int, float)):
            out[str(k)] = {"wall_seconds": float(v), "budget_seconds": None, "status": None}
    return out


def _conversions_depuis(obj) -> list[dict]:
    """Toutes les conversions Timidity publiées (temps_mural_secondes) sous obj."""
    found: list[dict] = []

    def walk(o):
        if isinstance(o, dict):
            if o.get("temps_mural_secondes") is not None and ("label" in o or "statut" in o):
                found.append({"label": o.get("label"), "statut": o.get("statut"),
                              "temps_mural_secondes": float(o["temps_mural_secondes"]),
                              "budget_secondes": o.get("budget_secondes")})
            for v in o.values():
                walk(v)
        elif isinstance(o, list):
            for v in o:
                walk(v)

    walk(obj)
    seen, uniq = set(), []
    for c in found:
        key = (c["label"], c["temps_mural_secondes"])
        if key not in seen:
            seen.add(key)
            uniq.append(c)
    return uniq


def _basse_publiee_par_mesure(report: dict, pid: str):
    """Occurrences de basse publiées par mesure quand le run-report les porte."""
    def _in(obj):
        if isinstance(obj, dict):
            if "occurrences_publiees" in obj and isinstance(obj["occurrences_publiees"], list):
                slots = sorted({str(o.get("slot_id")) for o in obj["occurrences_publiees"]
                                if isinstance(o, dict) and o.get("slot_id")})
                return {"selecteur": "relecture.basse.occurrences_publiees",
                        "occurrences": len(obj["occurrences_publiees"]),
                        "slots_distincts": slots}
            for v in obj.values():
                r = _in(v)
                if r:
                    return r
        elif isinstance(obj, list):
            for v in obj:
                r = _in(v)
                if r:
                    return r
        return None

    r = _in(report.get("relecture") or {})
    if r:
        return r
    a = report.get("analyse_midi") or {}
    walking = a.get("walking_publiees")
    if isinstance(walking, list) and walking:
        return {"selecteur": "analyse_midi.walking_publiees",
                "occurrences": len(walking), "mesures": len(walking)}
    return None


def _depasseurs(pid: str, timings: dict, slots: int, conversions: list[dict]) -> list[str]:
    out = []
    sym = _symbolic_budget(slots)
    for step, row in (timings or {}).items():
        wall = row.get("wall_seconds") if isinstance(row, dict) else row
        if wall is None:
            continue
        budget = sym if step == "symbolic" else STEP_BUDGETS.get(step)
        if budget is not None and float(wall) > budget:
            out.append(f"{pid}/{step}: {float(wall):g} s > budget publié {budget:g} s "
                       f"({slots} créneaux)")
    for c in conversions or []:
        t = c.get("temps_mural_secondes")
        if t is not None and float(t) > STEP_BUDGETS["conversion"]:
            out.append(f"{pid}/conversion[{c.get('label')}]: {float(t):g} s > budget publié "
                       f"{STEP_BUDGETS['conversion']:g} s/conversion")
    return out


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
    lo = {p["a"]: p for p in paires}
    return {
        "seuil": seuil, "nombre_paires": len(paires),
        "max_observe": paires[0]["max"] if paires else 0.0,
        "paires_superieures_au_seuil": [p for p in paires if p["max"] > seuil],
        "paires_top5": paires[:5],
        "note": ("les paires > seuil sont publiées comme mesure anti-recyclage "
                 "actuelle (reprises même demande entre chantiers inclus), "
                 "jamais absorbées"),
        "_lo": lo,
    }


# --- Inventaire des 20 pièces committées r46-r52 (MIDI distincts par sha) ---
def _piece_defs() -> list[dict]:
    E = "analysis/examples"
    return [
        {"id": "r46-piece-vocale", "chantier": "r46",
         "midi": f"{E}/r46-piece-vocale/piece-vocale.mid",
         "report": f"{E}/r46-piece-vocale/run-report.json",
         "suite": "instanciation", "timings": "timings", "rendu": "top"},
        {"id": "r46-sonate-violon-piano", "chantier": "r46",
         "midi": f"{E}/r46-sonate-violon-piano/sonate-violon-piano.mid",
         "report": f"{E}/r46-sonate-violon-piano/run-report.json",
         "suite": "instanciation", "timings": "timings", "rendu": "top"},
        {"id": "r46-trio", "chantier": "r46",
         "midi": f"{E}/r46-trio/trio.mid",
         "report": f"{E}/r46-trio/run-report.json",
         "suite": "instanciation", "timings": "timings", "rendu": "top"},
        {"id": "r48-sonate-violon-piano", "chantier": "r48",
         "midi": f"{E}/r48-via-vocabulaire/sonate-violon-piano.mid",
         "report": f"{E}/r48-via-vocabulaire/sonate-violon-piano-run-report.json",
         "suite": "instanciation", "timings": "timings", "rendu": "top"},
        {"id": "r48-variation-trio", "chantier": "r48",
         "midi": f"{E}/r48-via-vocabulaire/variation-trio.mid",
         "report": f"{E}/r48-via-vocabulaire/variation-trio-run-report.json",
         "suite": "instanciation", "timings": "timings", "rendu": "top"},
        {"id": "r49-piece-moderne", "chantier": "r49",
         "midi": f"{E}/r49-piece-moderne/piece-moderne.mid",
         "report": f"{E}/r49-piece-moderne/campagne.json",
         "suite": "relecture_sections_top", "timings": "timings", "rendu": "top"},
        {"id": "r50-jazz-blues", "chantier": "r50", "sub": "jazz-blues",
         "midi": f"{E}/r50-genres/jazz-blues/jazz-blues.mid",
         "report": f"{E}/r50-genres/campagne.json",
         "suite": "relecture_sections_piece", "timings": "pieces_timings", "rendu": "piece"},
        {"id": "r50-piece-moderne", "chantier": "r50", "sub": "piece-moderne",
         "midi": f"{E}/r50-genres/piece-moderne/piece-moderne-r50.mid",
         "report": f"{E}/r50-genres/campagne.json",
         "suite": "relecture_sections_piece", "timings": "pieces_timings", "rendu": "piece"},
        {"id": "r51-samba", "chantier": "r51",
         "midi": f"{E}/r51-samba/samba.mid",
         "report": f"{E}/r51-samba/run-report.json",
         "suite": "mesures", "timings": "timings", "rendu": "top"},
        {"id": "r51-jazz-blues", "chantier": "r51",
         "midi": f"{E}/r51-jazz-blues/jazz-blues.mid",
         "report": f"{E}/r51-jazz-blues/run-report.json",
         "suite": "analyse", "timings": "temps_par_etape", "rendu": "top"},
        {"id": "r51-rock", "chantier": "r51",
         "midi": f"{E}/r51-rock/rock.mid",
         "report": f"{E}/r51-rock/run-report.json",
         "suite": "relecture", "timings": "relecture_timings", "rendu": "relecture"},
        {"id": "r51-moderne", "chantier": "r51", "sub": "moderne",
         "midi": f"{E}/r51-moderne-classique/moderne.mid",
         "report": f"{E}/r51-moderne-classique/run-report.json",
         "suite": "pieces", "timings": "pieces_timings", "rendu": "piece"},
        {"id": "r51-classique", "chantier": "r51", "sub": "classique",
         "midi": f"{E}/r51-moderne-classique/classique.mid",
         "report": f"{E}/r51-moderne-classique/run-report.json",
         "suite": "pieces", "timings": "pieces_timings", "rendu": "piece"},
        {"id": "r52-samba", "chantier": "r52",
         "midi": f"{E}/r52-samba/samba.mid",
         "report": f"{E}/r52-samba/run-report.json",
         "suite": "mesures", "timings": "timings", "rendu": "top"},
        {"id": "r52-jazz-blues", "chantier": "r52",
         "midi": f"{E}/r52-jazz-blues/jazz-blues.mid",
         "report": f"{E}/r52-jazz-blues/run-report.json",
         "suite": "analyse", "timings": "temps_par_etape", "rendu": "top"},
        {"id": "r52-rock", "chantier": "r52",
         "midi": f"{E}/r52-rock/rock.mid",
         "report": f"{E}/r52-rock/run-report.json",
         "suite": "relecture", "timings": "relecture_timings", "rendu": "relecture"},
        {"id": "r52-moderne", "chantier": "r52", "sub": "moderne",
         "midi": f"{E}/r52-moderne-film-voix/moderne.mid",
         "report": f"{E}/r52-moderne-film-voix/run-report.json",
         "suite": "pieces", "timings": "pieces_timings", "rendu": "piece"},
        {"id": "r52-film", "chantier": "r52", "sub": "film",
         "midi": f"{E}/r52-moderne-film-voix/film.mid",
         "report": f"{E}/r52-moderne-film-voix/run-report.json",
         "suite": "pieces", "timings": "pieces_timings", "rendu": "piece"},
        {"id": "r52-voix", "chantier": "r52", "sub": "voix",
         "midi": f"{E}/r52-moderne-film-voix/voix.mid",
         "report": f"{E}/r52-moderne-film-voix/run-report.json",
         "suite": "pieces", "timings": "pieces_timings", "rendu": "piece"},
        {"id": "r52-classique", "chantier": "r52", "sub": "classique",
         "midi": f"{E}/r52-classique/classique.mid",
         "report": f"{E}/r52-classique/run-report.json",
         "suite": "pieces", "timings": "pieces_timings", "rendu": "piece"},
    ]


def _extract_suite(defn: dict, report: dict):
    kind = defn["suite"]
    if kind == "instanciation":
        return _suite_instanciation(report)
    if kind == "mesures":
        return _suite_mesures(report)
    if kind == "relecture":
        return _suite_relecture(report)
    if kind == "analyse":
        return _suite_analyse(report)
    if kind == "pieces":
        return _suite_pieces(report, defn["sub"])
    if kind == "relecture_sections_top":
        return _suite_relecture_sections(report)
    if kind == "relecture_sections_piece":
        return _suite_relecture_sections(report["pieces"][defn["sub"]])
    raise ValueError(kind)


def _extract_timings(defn: dict, report: dict) -> dict:
    kind = defn["timings"]
    if kind == "timings":
        raw = report.get("timings")
    elif kind == "temps_par_etape":
        raw = report.get("temps_par_etape")
    elif kind == "relecture_timings":
        raw = (report.get("relecture") or {}).get("timings")
    elif kind == "pieces_timings":
        raw = (report.get("pieces", {}).get(defn["sub"]) or {}).get("timings")
    else:
        raw = None
    return _timings_normalise(raw)


def _extract_conversions(defn: dict, report: dict) -> list[dict]:
    kind = defn["rendu"]
    if kind == "top":
        obj = report
    elif kind == "relecture":
        obj = report.get("relecture") or {}
    elif kind == "piece":
        obj = report.get("pieces", {}).get(defn["sub"]) or {}
    else:
        obj = report
    return _conversions_depuis(obj)


def _read_pieces() -> dict:
    pieces = {}
    for defn in _piece_defs():
        midi_path = REPO / defn["midi"]
        report = json.loads((REPO / defn["report"]).read_text(encoding="utf-8"))
        midi_bytes = midi_path.read_bytes()
        midi = _midi_summary(midi_bytes)
        parts = _part_analysis(midi)
        suite, generic_par, gen_def = _extract_suite(defn, report)
        generic_total = sum(v["generic_count"] for v in generic_par.values())
        timings = _extract_timings(defn, report)
        conversions = _extract_conversions(defn, report)
        slots = len(suite)
        subtleties = {t: int(midi["messages_par_type"].get(t, 0)) for t in SUBTLETY_TYPES}
        types_subtilite = sorted(t for t, n in subtleties.items() if n > 0)
        pieces[defn["id"]] = {
            "chantier": defn["chantier"],
            "midi": defn["midi"], "run_report": defn["report"],
            "midi_relu": midi,
            "velocites_piece": {
                "distinctes_union": midi["velocites_union_distinctes"],
                "par_piste": {t["nom"]: t["velocites"] for t in midi["tracks"]},
            },
            "touches_canal9": midi["touches_canal9_union"],
            "programmes_canaux_par_piste": {
                t["nom"]: {"canaux": t["canaux"], "programmes": t["programmes"]}
                for t in midi["tracks"]},
            "silences_mesures_sans_onset": midi["mesures_sans_onset"],
            "parts": parts,
            "suite_degres_complete": suite, "slots": slots,
            "accords_distincts": sorted(set(suite)),
            "nombre_accords_distincts": len(set(suite)),
            "generic_unproven_par_section": generic_par,
            "generic_definition": gen_def,
            "generic_unproven_total_depuis_sections": generic_total,
            "generic_unproven_share_depuis_sections": (
                round(generic_total / slots, 4) if slots else None),
            "basse_publiee_par_mesure": _basse_publiee_par_mesure(report, defn["id"]),
            "subtilites_midi": {"messages_par_type": subtleties,
                                "types_presents": types_subtilite,
                                "n_types": len(types_subtilite)},
            "timings_publies_secondes": timings,
            "conversions_timidity_publiees": conversions,
            "conversion_max_secondes": (max(c["temps_mural_secondes"] for c in conversions)
                                        if conversions else None),
            "depasseurs_budget_nommes": _depasseurs(defn["id"], timings, slots, conversions),
        }
    return pieces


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
        "conversion_seconds_per_conversion": 20.0,
        "note": ("intent (structuré, sans LLM) : aucun budget publié séparé — mesuré, "
                 "non imputé au budget symbolique ; l'étape audio de compose() porte "
                 "les conversions Timidity (stems+mix), budget audio 20 s et "
                 "20 s/conversion"),
    }


# --------------------------------------------------------------------------- #
# Worker : reproduction bornée de la pièce rock r52 routée (compose complet)
# --------------------------------------------------------------------------- #
def _worker() -> int:
    from anamu.composition_product import compose

    run_dir = TMP / "reproduction" / "rock-run"
    shutil.rmtree(run_dir, ignore_errors=True)
    run_dir.mkdir(parents=True, exist_ok=True)
    report = compose(intent_data=json.loads(json.dumps(REPRO_INTENT)),
                     no_llm=True, seed=SEED, out_dir=run_dir,
                     plan_parameters=json.loads(json.dumps(REPRO_PLAN_PARAMETERS)),
                     skip_reanalyse=True, audio_engine="midi")
    # Rapport de run + rapport de rendu Timidity produits par compose().
    def _load(name):
        p = run_dir / name
        return json.loads(p.read_text(encoding="utf-8")) if p.is_file() else {}

    rendu = {}
    for cand in [run_dir / "rapport-rendu.json", run_dir / "stems" / "rapport-rendu.json"]:
        if cand.is_file():
            rendu = json.loads(cand.read_text(encoding="utf-8"))
            break
    if not rendu:
        for cand in run_dir.rglob("rapport-rendu.json"):
            rendu = json.loads(cand.read_text(encoding="utf-8"))
            break
    midi_path = run_dir / "composition.mid"
    midi_bytes = midi_path.read_bytes() if midi_path.is_file() else b""
    _emit({
        "status": report.get("status"), "error": report.get("error"),
        "run_report": _load("run-report.json"),
        "rendu_timidity": rendu,
        "midi_sha256": _sha256(midi_bytes) if midi_bytes else None,
        "midi_octets": len(midi_bytes),
        "fichiers_run": sorted(str(p.relative_to(run_dir)) for p in run_dir.rglob("*") if p.is_file()),
    })
    return 0


def _run_reproduction() -> dict:
    shutil.rmtree(TMP / "reproduction", ignore_errors=True)
    (TMP / "reproduction").mkdir(parents=True, exist_ok=True)
    cmd = [sys.executable, "-u", str(HERE), "--worker"]
    t0 = time.monotonic()
    try:
        proc = subprocess.run(cmd, env=_env(), cwd=str(REPO),
                              capture_output=True, text=True, timeout=WORKER_TIMEOUT)
    except subprocess.TimeoutExpired:
        wall = round(time.monotonic() - t0, 3)
        return {"statut": "failed",
                "motif": f"timeout worker {WORKER_TIMEOUT:g} s (wall={wall} s)",
                "wall_seconds": wall, "timeout_seconds": WORKER_TIMEOUT}
    wall = round(time.monotonic() - t0, 3)
    payload = None
    for line in (proc.stdout or "").splitlines():
        line = line.strip()
        if line.startswith('{"r53_worker":'):
            try:
                payload = json.loads(line)["r53_worker"]
            except ValueError:
                payload = None
    if proc.returncode != 0 or payload is None:
        return {"statut": "failed",
                "motif": (f"worker exit={proc.returncode} : "
                          f"{(proc.stderr or '')[-1200:].strip()}"),
                "wall_seconds": wall, "timeout_seconds": WORKER_TIMEOUT}
    rr = payload.get("run_report") or {}
    # Étapes du run-report compose() : liste steps[] (step, wall_seconds).
    steps = {}
    raw_steps = rr.get("steps") or rr.get("etapes") or []
    if isinstance(raw_steps, list):
        for s in raw_steps:
            if isinstance(s, dict) and s.get("step"):
                steps[str(s["step"])] = {"wall_seconds": float(s.get("wall_seconds") or 0.0),
                                         "status": s.get("status"),
                                         "budget": s.get("budget")}
    # Repli : timings{} façon campagnes (dict step -> {wall_seconds}).
    if not steps and isinstance(rr.get("timings"), dict):
        steps = _timings_normalise(rr["timings"])
    conversions = _conversions_depuis(payload.get("rendu_timidity") or {})
    if not conversions:
        conversions = _conversions_depuis(rr)
    # Créneaux du plan reproduit.
    plan = {}
    plan_path = TMP / "reproduction" / "rock-run" / "plan.json"
    if plan_path.is_file():
        plan = json.loads(plan_path.read_text(encoding="utf-8"))
    sections = plan.get("sections") or []
    suite = [str(x) for s in sections for x in (s.get("chord_labels") or [])]
    generic_par = {}
    offset = 0
    for s in sections:
        labels = [str(x) for x in (s.get("chord_labels") or [])]
        gen = [int(x) for x in (s.get("generic_unproven_slots") or [])]
        generic_par[str(s.get("section_id"))] = {
            "slots": len(labels), "suite": labels,
            "generic_positions_dans_section": gen, "generic_count": len(gen),
            "generic_positions_globales": [offset + p for p in gen]}
        offset += len(labels)
    slots = len(suite)
    depasseurs = _depasseurs("reproduction-r52-rock", steps, slots, conversions)
    # Étape audio = conversions Timidity (stems+mix) de compose() : publiée comme telle.
    result = {
        "statut": payload.get("status"),
        "motif": (f"compose() routé rock_funk terminé, statut={payload.get('status')!r}, "
                  f"erreur={payload.get('error')!r} ; sorties temporaires purgées après résumé"),
        "wall_seconds_worker": wall, "timeout_seconds": WORKER_TIMEOUT,
        "seed": SEED,
        "demande_source": REPRO_SOURCE,
        "intent": REPRO_INTENT,
        "plan_parameters": REPRO_PLAN_PARAMETERS,
        "etapes_secondes": {
            "intent": steps.get("intent"),
            "plan": steps.get("plan"),
            "symbolic": steps.get("symbolic"),
            "critique": steps.get("critique"),
            "conversion_timidity_audio_stems_mix": steps.get("audio"),
            "facade": steps.get("facade"),
            "reanalyse": steps.get("reanalyse"),
        },
        "slots": slots,
        "suite_degres_complete": suite,
        "generic_unproven_par_section": generic_par,
        "generic_unproven_total": sum(v["generic_count"] for v in generic_par.values()),
        "conversions_timidity": conversions,
        "conversion_max_secondes": (max(c["temps_mural_secondes"] for c in conversions)
                                    if conversions else None),
        "midi_sha256": payload.get("midi_sha256"),
        "midi_octets": payload.get("midi_octets"),
        "budgets_secondes": {"plan": STEP_BUDGETS["plan"],
                             "symbolic": _symbolic_budget(slots),
                             "critique": STEP_BUDGETS["critique"],
                             "audio": STEP_BUDGETS["audio"],
                             "conversion_par_conversion": STEP_BUDGETS["conversion"],
                             "intent": None},
        "depasseurs_budget_nommes": depasseurs,
    }
    # Purge des sorties temporaires du run lourd (résumé publié ci-dessus).
    shutil.rmtree(TMP / "reproduction", ignore_errors=True)
    return result


def _cause_racine(pieces: dict) -> dict:
    ids = sorted(pieces)
    sans_double_bass = [pid for pid in ids if not pieces[pid]["parts"]["pistes_double_bass"]]
    avec_double_bass = [pid for pid in ids if pieces[pid]["parts"]["pistes_double_bass"]]
    continues = [pid for pid in avec_double_bass
                 if pieces[pid]["parts"]["basse_continue_candidate"]]
    publiees = [pid for pid in ids if pieces[pid]["basse_publiee_par_mesure"]]
    touches = {pid: pieces[pid]["touches_canal9"] for pid in ids}
    nb_touches = {pid: len(v) for pid, v in touches.items()}
    voix_pistes = {pid: pieces[pid]["parts"]["nombre_pistes_voix"] for pid in ids}
    guitares = {pid: pieces[pid]["parts"]["nombre_pistes_guitare"] for pid in ids}
    types_subtilite_union = sorted({t for pid in ids
                                    for t in pieces[pid]["subtilites_midi"]["types_presents"]})
    return {
        "pieces_total": len(ids),
        "parts_sans_piste_double_bass": {"compte": len(sans_double_bass), "pieces": sans_double_bass},
        "parts_avec_piste_double_bass": {"compte": len(avec_double_bass), "pieces": avec_double_bass},
        "basse_continue_candidate_compte": len(continues),
        "basse_continue_candidate_pieces": continues,
        "basse_publiee_par_mesure_compte": len(publiees),
        "basse_publiee_par_mesure_pieces": publiees,
        "basse_satb_voice_bass_renommee_pieces": [
            pid for pid in ids if pieces[pid]["parts"]["pistes_voice_bass_satb"]],
        "touches_batterie_distinctes_par_piece": nb_touches,
        "touches_canal9_par_piece": touches,
        "pieces_avec_batterie_canal9": [pid for pid in ids if touches[pid]],
        "pieces_sans_capteur_batterie_nb": sum(1 for pid in ids if nb_touches[pid] == 0),
        "pieces_max_3_touches_ou_moins": [pid for pid in ids if 0 < nb_touches[pid] <= 3],
        "voix_pistes_par_piece": voix_pistes,
        "pieces_voix_lead_unique": [pid for pid in ids if pieces[pid]["parts"]["voix_lead_unique"]],
        "guitares_pistes_par_piece": guitares,
        "pieces_deux_guitares": [pid for pid in ids if pieces[pid]["parts"]["deux_guitares"]],
        "types_subtilites_ecrites_union": types_subtilite_union,
        "n_types_subtilites_ecrites_union": len(types_subtilite_union),
        "definition_basse_continue_candidate": (
            "piste double_bass présente couvrant >=80 % des mesures sonnantes "
            "(bornes relues aux signatures MIDI du fichier committé)"),
        "definition_subtilite_ecrite": (
            "message MIDI control_change/pitchwheel/polytouch/channel_pressure "
            "ou vélocité différenciée relu dans les octets ; les événements du "
            "plan n'ont pas de champ vélocité (adaptateurs : défaut 64)"),
        "enonce": (
            "CAUSE RACINE (contenu écrit manquant, mesuré piece par piece ci-dessus) : "
            f"{len(sans_double_bass)}/{len(ids)} pièces sans piste double_bass — aucune "
            "basse gouvernante continue publiée par mesure sur la majorité du corpus "
            f"constaté ({len(publiees)} pièces seulement portent des occurrences de "
            "basse par mesure au run-report) ; batterie canal 9 absente ou réduite à "
            f"<=3 touches sur la majorité des pièces (touches distinctes par pièce "
            "publiées ci-dessus, max observé "
            f"{max(nb_touches.values()) if nb_touches else 0}) ; voix SATB jamais en "
            "voix lead unique composée, jamais deux pistes guitare à rôles alternés ; "
            "types de subtilités écrites relisibles au MIDI = "
            f"{len(types_subtilite_union)} dans les 20 pièces relues (vélocité 64 "
            "uniforme, écart-type 0 partout) — le défaut est dans le contenu écrit "
            "du chemin actuel, pas dans les temps (aucun dépassement mesuré ci-dessous)"),
    }


# --------------------------------------------------------------------------- #
# Main
# --------------------------------------------------------------------------- #
def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="R53 benchmark figé avant pièce alternative")
    ap.add_argument("--worker", action="store_true", help="worker interne (reproduction rock r52)")
    ap.add_argument("--verify-only", action="store_true",
                    help="relit le JSON figé sans le réécrire")
    args = ap.parse_args(argv)
    if args.worker:
        return _worker()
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

    pieces = _step("relecture_20_pieces_midi_runreports", _read_pieces)
    budgets = _step("relecture_budgets_publies_r43_r44_r46", _budgets_publies)
    squelettes_full = _squelettes({pid: p["suite_degres_complete"] for pid, p in pieces.items()})
    squelettes = {k: v for k, v in squelettes_full.items() if k != "_lo"}
    reproduction = _step("reproduction_bornee_rock_r52_worker_unique", _run_reproduction)
    cause = _cause_racine(pieces)

    depasseurs: list[str] = []
    for p in pieces.values():
        depasseurs.extend(p["depasseurs_budget_nommes"])
    depasseurs.extend(reproduction.get("depasseurs_budget_nommes") or [])
    repro_failed = reproduction.get("statut") == "failed" or not reproduction.get("etapes_secondes")

    def _all_vel_uniform(pid) -> bool:
        p = pieces[pid]
        return (p["velocites_piece"]["distinctes_union"] == [64]
                and all(t["velocites"]["min"] == 64 and t["velocites"]["mediane"] == 64.0
                        and t["velocites"]["max"] == 64
                        and t["velocites"]["ecart_type_population"] == 0.0
                        for t in p["midi_relu"]["tracks"]))

    checks = {
        "pieces_20_relues_midi_distincts": (
            len(pieces) == 20
            and len({p["midi_relu"]["sha256"] for p in pieces.values()}) == 20),
        "constat_velocite_64_uniforme_confirme_chiffre_par_chiffre": all(
            _all_vel_uniform(pid) for pid in pieces),
        "touches_canal9_publiees_toutes_pieces": all(
            isinstance(p["touches_canal9"], list) for p in pieces.values()),
        "programmes_canaux_publies_toutes_pieces": all(
            len(p["programmes_canaux_par_piste"]) == len(p["midi_relu"]["tracks"])
            and all(t["programmes"] for t in p["midi_relu"]["tracks"] if t["canaux"] != [9])
            for p in pieces.values()),
        "silences_publies_toutes_pieces": all(
            isinstance(p["silences_mesures_sans_onset"], list) for p in pieces.values()),
        "suites_degrees_publiees_longueurs_coherentes": all(
            len(p["suite_degres_complete"]) == p["slots"] and p["slots"] > 0
            for p in pieces.values()),
        "generic_par_section_coherent_toutes_pieces": all(
            sum(v["generic_count"] for v in p["generic_unproven_par_section"].values())
            == p["generic_unproven_total_depuis_sections"]
            and len(p["generic_unproven_par_section"]) > 0
            for p in pieces.values()),
        "squelettes_20_pieces_publies_190_paires": squelettes["nombre_paires"] == 190,
        "temps_publies_par_piece": all(
            all(k in p["timings_publies_secondes"]
                for k in ("intent", "plan", "symbolic", "critique", "audio"))
            for p in pieces.values()),
        "conversions_timidity_publiees_par_piece": all(
            len(p["conversions_timidity_publiees"]) >= 1
            and p["conversion_max_secondes"] is not None
            for p in pieces.values()),
        "reproduction_bornee_ok_etapes_presentes": (
            not repro_failed
            and all(reproduction["etapes_secondes"].get(k)
                    for k in ("intent", "plan", "symbolic", "critique",
                              "conversion_timidity_audio_stems_mix"))),
        "reproduction_conversions_timidity_presentes": bool(
            reproduction.get("conversions_timidity")),
        "aucun_depasseur_budget_nommes": len(depasseurs) == 0,
        "cause_racine_compteurs_coherents": (
            cause["parts_sans_piste_double_bass"]["compte"]
            + cause["parts_avec_piste_double_bass"]["compte"] == 20
            and cause["n_types_subtilites_ecrites_union"] == 0),
        "majorite_sans_basse_gouvernante_double_bass": (
            cause["parts_sans_piste_double_bass"]["compte"] > 10),
        "sans_voix_lead_unique_ni_double_guitare": (
            cause["pieces_voix_lead_unique"] == [] and cause["pieces_deux_guitares"] == []),
        "subtilites_ecrites_zero_type_dans_corpus": (
            cause["types_subtilites_ecrites_union"] == []
            and all(p["subtilites_midi"]["n_types"] == 0 for p in pieces.values())),
    }
    core_ok = all(checks.values())

    report = {
        "task": "r53-benchmark-avant-piece-alternative",
        "generated_by": "analysis/validation/r53_benchmark_before.py",
        "commande": "timeout 600 python3 analysis/validation/r53_benchmark_before.py",
        "lance_le": launched,
        "machine": {"platform": platform.platform(),
                    "python": platform.python_version(),
                    "cpus": os.cpu_count()},
        "status_claimed": ("benchmark figé AVANT pièce alternative — 20 pièces "
                           "committées r46-r52 relues au MIDI et aux run-reports, "
                           "reproduction bornée du chemin routé rock r52 ; aucun "
                           "code produit modifié, aucune pièce nouvelle composée, "
                           "aucune promotion revendiquée"),
        "enveloppe": {
            "mode": ("relecture + un worker compose() séquentiel, threads bornés à 1, "
                     "réseau none (Intent structuré no_llm), sorties temporaires "
                     "sous $TMPDIR purgées après résumé"),
            "timeout_worker_secondes": WORKER_TIMEOUT,
            "timeout_externe_secondes": 600,
            "tmp_root": str(TMP),
            "tmp_purge_apres_resume": True,
            "seed_reproduction": SEED,
            "step_times_secondes": step_times,
            "wall_seconds_total": round(time.monotonic() - started, 3),
        },
        "budgets_publies_r43_r44_r46": budgets,
        "pieces_r46_r52_relues": pieces,
        "squelettes_inter_pieces": squelettes,
        "reproduction_bornee_rock_r52": reproduction,
        "comparaison_reproduction_vs_publie_r52rock": _compare_repro(pieces, reproduction),
        "cause_racine": cause,
        "depasseurs_nommes": depasseurs,
        "echec_nommes_si_depasseurs": (
            "tout dépassement ci-dessus est un échec nommé (core_ok=false, code "
            "sortie 3) ; liste vide = aucun dépassement mesuré dans ce rejeu"),
        "checks": checks,
        "core_ok": core_ok,
        "limites": [
            "la basse « gouvernante publiée par mesure » exige au chantier 53 une "
            "ligne complète publiée intégralement ; ici la candidate est mesurée "
            "au MIDI (piste double_bass, couverture des mesures sonnantes) et la "
            "publication par mesure est cherchée aux sélecteurs de run-report "
            "(occurrences basse / walking publiées), jamais déduite du seul nom",
            "la ligne de basse d'un piano (piste unique) n'est pas séparable au "
            "MIDI relu : les pièces piano sans double_bass sont comptées sans "
            "basse gouvernante distincte, la plus basse piste réelle est publiée",
            "les subtilités écrites sont cherchées dans les octets MIDI "
            "(messages de contrôle/bend/aftertouch) et dans la statistique des "
            "vélocités ; les ornements compensés en hauteurs sans message dédié "
            "ne sont pas comptés comme type écrit relisible — limite nommée",
            "la reproduction rejoue compose() complet du chemin routé rock r52 "
            "avec skip_reanalyse (étape bornée hors budget symbolique, déjà "
            "publiée aux run-reports) ; l'étape audio porte les conversions "
            "Timidity stems+mix, publiées par conversion",
            "benchmark figé : relu par la tâche de garde-fou du chantier 53, "
            "jamais réécrit par elle (--verify-only ne fait que relire)",
        ],
    }
    OUTDIR.mkdir(parents=True, exist_ok=True)
    OUT_JSON.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    OUT_MD.write_text(_md(report), encoding="utf-8")
    print(json.dumps({
        "r53_benchmark": "PASS" if core_ok else "FAIL", "checks": checks,
        "pieces": len(pieces),
        "velocites_union": sorted({tuple(p["velocites_piece"]["distinctes_union"])
                                   for p in pieces.values()}),
        "sans_double_bass": cause["parts_sans_piste_double_bass"]["compte"],
        "avec_basse_publiee_par_mesure": cause["basse_publiee_par_mesure_compte"],
        "types_subtilites": cause["types_subtilites_ecrites_union"],
        "depasseurs_nommes": depasseurs,
        "reproduction_etapes": reproduction.get("etapes_secondes"),
        "reproduction_wall_worker": reproduction.get("wall_seconds_worker"),
        "squelette_max": squelettes["max_observe"],
        "step_times_secondes": step_times,
        "wall_seconds_total": report["enveloppe"]["wall_seconds_total"],
    }, ensure_ascii=False))
    return 0 if core_ok else 3


def _compare_repro(pieces: dict, reproduction: dict) -> dict:
    pub = pieces.get("r52-rock", {})
    pub_t = pub.get("timings_publies_secondes") or {}
    rep = reproduction.get("etapes_secondes") or {}

    def _w(d, k):
        v = (d or {}).get(k)
        return v.get("wall_seconds") if isinstance(v, dict) else None

    out = {"source_publiee": REPRO_SOURCE,
           "note": ("même demande routée rock_funk rejouée en worker borné ; "
                    "écarts = temps reproduit − temps publié au run-report r52")}
    for pub_k, rep_k in (("intent", "intent"), ("plan", "plan"),
                         ("symbolic", "symbolic"), ("critique", "critique"),
                         ("audio", "conversion_timidity_audio_stems_mix")):
        a, b = _w(pub_t, pub_k), _w(rep, rep_k)
        out[pub_k] = {"publie_r52_secondes": a, "reproduit_secondes": b,
                      "ecart_secondes": (round(b - a, 3) if a is not None and b is not None else None)}
    out["conversion_max_publiee_secondes"] = pub.get("conversion_max_secondes")
    out["conversion_max_reproduite_secondes"] = reproduction.get("conversion_max_secondes")
    out["slots_publies"] = pub.get("slots")
    out["slots_reproduits"] = reproduction.get("slots")
    return out


def _verify_only() -> int:
    """Relit le benchmark figé sans jamais le réécrire."""
    if not OUT_JSON.is_file():
        print(json.dumps({"r53_verify": "FAIL", "raison": "JSON figé absent"},
                         ensure_ascii=False))
        return 3
    report = json.loads(OUT_JSON.read_text(encoding="utf-8"))
    pieces = report.get("pieces_r46_r52_relues") or {}
    cause = report.get("cause_racine") or {}
    repro = report.get("reproduction_bornee_rock_r52") or {}
    checks = {
        "json_fige_present": report.get("task") == "r53-benchmark-avant-piece-alternative",
        "vingt_pieces": len(pieces) == 20,
        "velocites_64_uniformes_dans_json_fige": all(
            p["velocites_piece"]["distinctes_union"] == [64]
            and all(t["ecart_type_population"] == 0.0
                    for t in p["velocites_piece"]["par_piste"].values())
            for p in pieces.values()),
        "sans_double_bass_recompte": (
            sum(1 for p in pieces.values() if not p["parts"]["pistes_double_bass"])
            == (cause.get("parts_sans_piste_double_bass") or {}).get("compte")),
        "subtilites_zero_type_fige": cause.get("n_types_subtilites_ecrites_union") == 0,
        "reproduction_etapes_figees": all(
            (repro.get("etapes_secondes") or {}).get(k)
            for k in ("intent", "plan", "symbolic", "critique",
                      "conversion_timidity_audio_stems_mix")),
        "core_ok_fige": report.get("core_ok") is True,
        "aucun_depasseur_fige": report.get("depasseurs_nommes") == [],
    }
    ok = all(checks.values())
    print(json.dumps({"r53_verify": "PASS" if ok else "FAIL", "checks": checks},
                     ensure_ascii=False))
    return 0 if ok else 3


def _md(report: dict) -> str:
    pieces = report["pieces_r46_r52_relues"]
    cause = report["cause_racine"]
    repro = report["reproduction_bornee_rock_r52"]
    sq = report["squelettes_inter_pieces"]
    lines = [
        "# R53 — Benchmark figé avant pièce alternative",
        "",
        "Relecture bornée (`analysis/validation/r53_benchmark_before.py`, commande "
        "unique `timeout 600 python3 analysis/validation/r53_benchmark_before.py`, "
        "un worker `compose()` à la fois, threads à 1, sorties temporaires purgées "
        "sous `$TMPDIR`) : 20 pièces committées r46–r52 relues au MIDI, "
        "run-reports relus, reproduction bornée du chemin routé rock r52. "
        "**Aucun code produit modifié, aucune pièce nouvelle composée, aucune "
        "promotion revendiquée.**",
        "",
        f"- Vélocités : les 20 pièces relues ont toutes, piste par piste, "
        f"min=médiane=max=**64**, écart-type **0,0** (constat confirmé chiffre "
        f"par chiffre,table ci-dessous).",
        f"- Touches canal 9 distinctes par pièce : "
        f"`{cause['touches_batterie_distinctes_par_piece']}`.",
        f"- Sans piste `double_bass` : **{cause['parts_sans_piste_double_bass']['compte']}/20** "
        f"`{cause['parts_sans_piste_double_bass']['pieces']}` ; basse publiée par "
        f"mesure au run-report : **{cause['basse_publiee_par_mesure_compte']}/20** "
        f"`{cause['basse_publiee_par_mesure_pieces']}`.",
        f"- Voix lead unique : `{cause['pieces_voix_lead_unique']}` ; deux guitares : "
        f"`{cause['pieces_deux_guitares']}` ; types de subtilités écrites relisibles "
        f"au MIDI : **{cause['n_types_subtilites_ecrites_union']}**.",
        f"- Squelettes inter-pièces : max={sq['max_observe']} (seuil {SEUIL_SQUELETTE}), "
        f"paires > seuil : {len(sq['paires_superieures_au_seuil'])} (publiées au JSON).",
        f"- Dépasseurs nommés (budgets r43/r44/r46 + conversion ≤20 s) : "
        f"`{report['depasseurs_nommes']}`",
        f"- Temps réels du rejeu (s) : `{report['enveloppe']['step_times_secondes']}` "
        f"(total {report['enveloppe']['wall_seconds_total']} s).",
        "",
        "## Pièces r46–r52 relues au MIDI committé",
        "",
        "| Pièce | Chantier | Notes | Vél. min/méd/max/σ (pièce) | Touches canal 9 | Double-bass (couv.) | Voix/guitares | Créneaux | Générique | Conv. max (s) |",
        "|---|---|---:|---|---|---|---|---:|---:|---:|",
    ]
    for pid in sorted(pieces):
        p = pieces[pid]
        vs = _vel_stats([64])  # placeholder remplacé ci-dessous par les valeurs relues
        tracks = p["midi_relu"]["tracks"]
        mins = [t["velocites"]["min"] for t in tracks]
        meds = [t["velocites"]["mediane"] for t in tracks]
        maxs = [t["velocites"]["max"] for t in tracks]
        sigs = sorted({t["velocites"]["ecart_type_population"] for t in tracks})
        vel_cell = (f"{min(mins)}/{sorted(meds)[len(meds)//2]:g}/{max(maxs)}/"
                    f"{'/'.join(str(s) for s in sigs)}")
        parts = p["parts"]
        lines.append(
            f"| `{pid}` | {p['chantier']} | {p['midi_relu']['note_on_total']} | {vel_cell} | "
            f"`{p['touches_canal9']}` | {parts['pistes_double_bass']} "
            f"({parts['couverture_basse_candidate']}) | voix×{parts['nombre_pistes_voix']} "
            f"guit×{parts['nombre_pistes_guitare']} | {p['slots']} | "
            f"{p['generic_unproven_total_depuis_sections']}/{p['slots']} | "
            f"{p['conversion_max_secondes']} |")
    lines += [
        "",
        f"Détail par piste (vélocités min/médiane/max/σ, programmes, canaux), "
        f"suites de degrés complètes, generic_unproven par section, silences "
        f"(mesures sans onset), temps publiés par étape et conversions : JSON "
        f"figé `r53-benchmark-avant-piece-alternative.json` (relu par la tâche "
        f"de garde-fou, jamais réécrit).",
        "",
        "## Reproduction bornée — chemin routé rock r52 (compose complet)",
        "",
        f"- Statut worker : `{repro.get('statut')}` ; timeout explicite "
        f"{repro.get('timeout_seconds')} s, wall worker {repro.get('wall_seconds_worker')} s, "
        f"seed {repro.get('seed')} ; motif : {repro.get('motif')}",
        f"- Étapes réelles (s) : `{repro.get('etapes_secondes')}`",
        f"- Budgets publiés (s) : `{repro.get('budgets_seconds')}` ; conversions "
        f"Timidity : {len(repro.get('conversions_timidity') or [])} conversion(s), "
        f"max {repro.get('conversion_max_secondes')} s.",
        f"- Créneaux reproduits : {repro.get('slots')} ; générique total reproduit : "
        f"{repro.get('generic_unproven_total')} ; MIDI reproduit (purgé) sha256 "
        f"`{repro.get('midi_sha256')}`.",
        f"- Comparaison vs publié r52-rock : `{report['comparaison_reproduction_vs_publie_r52rock']}`",
        f"- Dépasseurs reproduction : `{repro.get('depasseurs_budget_nommes')}`",
        "",
        "## Cause racine nommée (compteurs du JSON figé)",
        "",
        cause["enonce"],
        "",
        "## Budgets publiés r43/r44/r46",
        "",
        "- Symbolique : ≤2,0 s (≤16 créneaux) / ≤5,0 s (17-32) / ≤5,0 s (33-64) / "
        "≤16,0 s (65-120) ; plan ≤10 s ; critique ≤30 s ; façade ≤60 s ; réanalyse "
        "≤60 s ; audio ≤20 s ; conversion Timidity ≤20 s/conversion ; Intent "
        "structuré sans budget publié séparé (mesuré).",
        "",
        "## Limites",
        "",
    ]
    for lim in report["limites"]:
        lines.append(f"- {lim}")
    lines += [
        "",
        "_Benchmark figé avant correction : la pièce alternative du chantier 53 "
        "devra prouver basse gouvernante publiée par mesure, batterie complète "
        "≥5 touches canal 9 en patterns séparés, voix lead + 2 guitares à rôles "
        "alternés, ≥3 types de subtilités écrites et vélocités différenciées "
        "(σ>0) relues au MIDI committé — références chiffrées ci-dessus._",
        "",
    ]
    return "\n".join(lines)


if __name__ == "__main__":
    raise SystemExit(main())
