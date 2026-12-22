"""R52 — Piece samba/bossa de bout en bout (tentative nommee, jamais promue genre).

Commande unique bornee et chronometree : ``compose()`` route par le profil
valide ``genre_r52="samba_bossa"`` (reconnaissance d'abord, chantier 52),
Intent structure ``no_llm=True`` (aucun reseau), seed 7 (parite du
garde-fou ``r51_samba_patterns_guard``), un seul run lourd, sorties sous
``$TMPDIR`` puis copies uniques commitees sous
``analysis/examples/r52-samba/`` (plan, MIDI type 1, MusicXML, mix).

Mesures publiees et reluES au MIDI committe :
- forme ``samba_intro_theme_variation_retour`` relue au plan commis
  (``introduction/theme-a/variation-b/retour-a``), patterns associes par
  section relus dans la table d'instanciation du plan ;
- clave (cinq coups P-7, jamais « clave traditionnelle ») : cycles 3-2 / 2-3
  presents a +-1 tick (touche GM76, canal 9) dans >=80 % des cycles sonnants
  des sections visees (S1 3-2, S2 2-3, S4 3-2 ; S3 = PR-5 maracas) ;
- montuno dissocie : >=75 % des mesures piano sonnantes avec tenor/bass
  ostinato (hauteur unique repete) et alto varie (>=2 hauteurs), lignes
  separees (decisions mains non encodees, ``R51_DECISION_MAINS``) ;
- roles de percussion distincts par touche (<=>2 touches canal 9, grilles
  propres relues) : GM42 (charleston P-7), GM76 (cinq coups), GM70 (PR-5).
  Surdo/tamborim : lignes NON PROMUES nommees (touches non nommees dans les
  sources imposees, jamais rebaptisees depuis GM70/75/76/42) ;
- au moins une mesure de silence total par section, verifiee par absence
  d'evenements au MIDI relu (mesure 0 de chaque section, ``silences_at_slot``) ;
- suite de degres et accords distincts, ``generic_unproven`` par section,
  diversite de patterns (figuration par section + compteur d'evenements),
  temps par etape vs budgets publies (etapes du run-report compose()) ;
- mix Timidity reel : sha256 d'entree = MIDI committe, sha256 du mix commis,
  hashes de stems publies au run-report.

Decision de promotion : les seuils clave/montuno/silences sont mesures ci-dessus.
Quelle que soit leur atteinte, la piece reste une **tentative non promue** tant
que les lignes non promues imposees demeurent (surdo/tamborim touches non
nommees, teleco-teco sans ticks, clave traditionnelle interdite par P-7, forme
samba authentique non citee, pitches/ticks de montuno absents des sources) :
elle n'est jamais presentee comme « samba » authentique ni comme genre prouve.
Si en outre un seuil clave/montuno/silence/roles n'est pas atteint, l'ecart est
nomme dans ``ecarts_nommes`` du run-report et la verification echoue.

Usage :
    timeout 600 python3 analysis/validation/r52_campaign_samba.py
    timeout 600 python3 analysis/validation/r52_campaign_samba.py --verify-only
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
from fractions import Fraction
from pathlib import Path
from typing import Any

HERE = Path(__file__).resolve()
ANALYSIS = HERE.parents[1]
REPO = ANALYSIS.parent
sys.path.insert(0, str(ANALYSIS))
TMP_ROOT = Path(os.environ.get(
    "TMPDIR", "/mnt/new-home/leon-linux/home/leon/projects/devagent/data/tmp"))
TMP = TMP_ROOT / "r52-campagne-samba"
OUT_ROOT = ANALYSIS / "examples" / "r52-samba"

SEED = 7
TIMEOUT_SECONDS = 300.0
PPQ = 480
MEASURE_TICKS = 1920
BARS_PER_SECTION = 5
SECTIONS = ("S1", "S2", "S3", "S4")
MONTUNO = "montuno_mg_ostinato_md_variation"
FIGURATION = {
    "S1": {"piano": MONTUNO, "drums": "p7_3_2_gm42_superpose"},
    "S2": {"piano": MONTUNO, "drums": "p7_2_3_gm42_superpose"},
    "S3": {"piano": MONTUNO, "drums": "pr5_maracas_huit"},
    "S4": {"piano": MONTUNO, "drums": "p7_3_2_gm42_superpose"},
}
SILENCES = {s: {"piano": [0], "drums": [0]} for s in SECTIONS}
CLAVE_BY_SECTION = {
    "S1": [0, 720, 1440, 2400, 3120],
    "S2": [0, 960, 1920, 2640, 3360],
    "S4": [0, 720, 1440, 2400, 3120],
}
CLAVE_TOUCH = 76
SEUIL_CLAVE = 0.80
SEUIL_MONTUNO = 0.75
INTENT = {
    "schema_version": "1.0",
    "style_frame": "r52 tentative samba/bossa routee genre_r52, cadence finale authentique",
    "form": "samba_intro_theme_variation_retour",
    "instrumentation": ["piano", "drums"],
    "duration": {"target_seconds": 60},
    "tonality": {"tonic": "C", "mode": "major"},
    "desired_motifs_traits": ["cadence_authentique"],
    "constraints": [],
    "acceptance_criteria": ["cadence finale authentique relue sans écart"],
}
PLAN_PARAMETERS = {
    "bars_per_section": BARS_PER_SECTION,
    "bars_per_chord": 1,
    "tempo_bpm": 120,
    "genre_r52": "samba_bossa",
    "figuration_by_section": FIGURATION,
    "silences_at_slot": SILENCES,
    "roles_by_section": {
        sid: {"piano": "melodie_principale", "drums": "batterie"} for sid in SECTIONS
    },
    "melodic_objectives": {
        "S1": {"contour": "arc", "motif_cible": "motif_introduction",
               "geste_attaque": "attaque_contretemps",
               "geste_resolution": "resolution_dominante"},
        "S2": {"contour": "conjoint", "motif_cible": "motif_theme_a",
               "geste_attaque": "attaque_temps_fort",
               "geste_resolution": "resolution_tonique"},
        "S3": {"contour": "ondulant", "motif_cible": "motif_variation_b",
               "geste_attaque": "attaque_syncopée",
               "geste_resolution": "evitement_resolution"},
        "S4": {"contour": "repetitif", "motif_cible": "motif_theme_a",
               "geste_attaque": "attaque_temps_fort",
               "geste_resolution": "retour_motif"},
    },
}
SEUIL_GENERIQUE_CORPS = 0.25
PATTERN_SOURCES = {
    "p7_3_2_gm42_superpose": {
        "source_path": "docs/courses/berklee-online/OMPRD-386.md",
        "heading": "P-7 — cinq coups par deux mesures : 3+2 ou 2+3 ne nomme pas un genre",
        "ticks_publies": [0, 720, 1440, 2400, 3120],
        "touches_gm": [42, 76],
    },
    "p7_2_3_gm42_superpose": {
        "source_path": "docs/courses/berklee-online/OMPRD-386.md",
        "heading": "P-7 — cinq coups par deux mesures : 3+2 ou 2+3 ne nomme pas un genre",
        "ticks_publies": [0, 960, 1920, 2640, 3360],
        "touches_gm": [42, 76],
    },
    "pr5_maracas_huit": {
        "source_path": "docs/courses/berklee-online/OMPRD-386.md",
        "heading": "Témoin PR-5 — changer la percussion sans changer les attaques ni la dynamique numérique",
        "ticks_publies": [0, 240, 480, 720, 960, 1200, 1440, 1680],
        "touches_gm": [70],
    },
    MONTUNO: {
        "source_path": "docs/courses/berklee-online/OPIAN-300.md",
        "heading": "Q1 — Une main peut soutenir le cycle pendant que l’autre transforme la phrase",
        "ticks_publies": None,
        "touches_gm": [],
    },
}
NON_PROMU = (
    "surdo_tamborim_touches_non_nommees_sources_imposees",
    "teleco_teco_ticks_non_cites",
    "bossa_piano_positions_accords_non_cites",
    "clave_traditionnelle_authentifiee",
    "forme_samba_authentique",
    "montuno_pitches_ticks_sources_absents",
)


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


def _tick_of(start: Any) -> int:
    return int(Fraction(int(start[0]), int(start[1])) * PPQ)


def _worker() -> dict:
    from anamu.composition_product import compose

    out_dir = TMP / "samba"
    report = compose(intent_data=dict(INTENT), no_llm=True, seed=SEED,
                     out_dir=out_dir, plan_parameters=dict(PLAN_PARAMETERS),
                     skip_reanalyse=True, audio_engine="midi")
    return {"status": report.get("status"), "error": report.get("error"),
            "out_dir": str(out_dir)}


def _read_midi(midi_path: Path) -> dict[str, Any]:
    import mido

    mf = mido.MidiFile(str(midi_path))
    tracks: list[dict[str, Any]] = []
    drum_onsets76: list[int] = []
    all_onsets: list[int] = []
    for idx, track in enumerate(mf.tracks):
        name, programs, note_on, tick = None, [], 0, 0
        touches: set[int] = set()
        channels: set[int] = set()
        onsets_by_touch: dict[str, list[int]] = {}
        for msg in track:
            tick += int(msg.time)
            if msg.type == "track_name":
                name = msg.name
            elif msg.type == "program_change":
                programs.append({"canal": int(msg.channel), "programme": int(msg.program)})
                channels.add(int(msg.channel))
            elif msg.type == "note_on" and msg.velocity > 0:
                note_on += 1
                touches.add(int(msg.note))
                channels.add(int(msg.channel))
                onsets_by_touch.setdefault(str(int(msg.note)), []).append(tick)
                all_onsets.append(tick)
                if name and name.startswith("drums"):
                    if int(msg.note) == CLAVE_TOUCH:
                        drum_onsets76.append(tick)
        tracks.append({"index": idx, "nom": name, "programmes": programs,
                       "note_on": note_on, "touches": sorted(touches),
                       "canaux": sorted(channels),
                       "onsets_par_touche": onsets_by_touch})
    return {"type": mf.type, "nb_pistes": len(mf.tracks), "pistes": tracks,
            "ticks_per_beat": mf.ticks_per_beat,
            "onsets76": sorted(drum_onsets76), "onsets_tous": sorted(all_onsets),
            "sha256": _sha256_file(midi_path), "octets": midi_path.stat().st_size}


def _clave_cycles(onsets76: list[int], section_index: int,
                    expected_cycle: list[int]) -> tuple[int, int, list[dict]]:
    base = section_index * BARS_PER_SECTION * MEASURE_TICKS
    present = 0
    rows = []
    for cycle_start_meas in (1, 3):
        start = base + cycle_start_meas * MEASURE_TICKS
        ok = all(any(abs(o - (start + t)) <= 1 for o in onsets76) for t in expected_cycle)
        present += int(ok)
        rows.append({"cycle_depart_mesure_dans_section": cycle_start_meas,
                     "present_a_1_tick_pres": ok})
    return present, 2, rows


def _montuno(events: list[dict]) -> dict:
    meas_total = meas_ok = 0
    detail = []
    for si, sid in enumerate(SECTIONS):
        for meas in range(1, BARS_PER_SECTION):
            lo = (si * BARS_PER_SECTION + meas) * MEASURE_TICKS
            hi = lo + MEASURE_TICKS
            by_voice: dict[str, list[int]] = {}
            for e in events:
                if e.get("part_id") == "piano_1" and lo <= _tick_of(e["start"]) < hi:
                    by_voice.setdefault(str(e.get("voice")), []).append(int(e["pitch"]))
            ok = (bool(by_voice.get("tenor")) and len(set(by_voice["tenor"])) == 1
                  and bool(by_voice.get("bass")) and len(set(by_voice["bass"])) == 1
                  and len(set(by_voice.get("alto") or [])) >= 2
                  and bool(by_voice.get("soprano")))
            meas_total += 1
            meas_ok += int(ok)
            detail.append({"section": sid, "mesure_dans_section": meas, "ok": ok,
                           "hauteurs_par_ligne": {k: sorted(set(v)) for k, v in by_voice.items()}})
    ratio = meas_ok / meas_total if meas_total else 0.0
    return {"mesures_sonnantes": meas_total, "mesures_ok": meas_ok,
            "ratio": round(ratio, 4), "seuil": SEUIL_MONTUNO,
            "au_dessus_seuil": ratio >= SEUIL_MONTUNO, "detail": detail}


def _measure(midi_info: dict, plan: dict, events: list[dict]) -> dict:
    cyc_present = cyc_total = 0
    clave_detail: dict[str, Any] = {}
    for sid, expected in CLAVE_BY_SECTION.items():
        p, t, rows = _clave_cycles(midi_info["onsets76"], SECTIONS.index(sid), expected)
        cyc_present += p
        cyc_total += t
        clave_detail[sid] = {"cycle_ticks_ppq480": expected, "present": p,
                             "total": t, "detail": rows,
                             "pattern_plan": FIGURATION[sid]["drums"]}
    clave_ratio = cyc_present / cyc_total if cyc_total else 0.0
    # Relu par mesure sonnante : ticks relatifs publiés présents (±1 tick)
    # dans chaque mesure des sections clave (S1/S2/S4, mesures 1-4).
    clave_par_mesure = []
    mes_present = mes_total = 0
    for sid, expected in CLAVE_BY_SECTION.items():
        base_sec = SECTIONS.index(sid) * BARS_PER_SECTION * MEASURE_TICKS
        for meas in range(1, BARS_PER_SECTION):
            lo = base_sec + meas * MEASURE_TICKS
            cycle_base = ((meas - 1) % 2) * MEASURE_TICKS
            rel = [t - cycle_base for t in expected
                   if cycle_base <= t < cycle_base + MEASURE_TICKS]
            ok = all(any(abs(o - (lo + t)) <= 1 for o in midi_info["onsets76"]) for t in rel)
            mes_total += 1
            mes_present += int(ok)
            clave_par_mesure.append({"section": sid, "mesure_dans_section": meas,
                                     "ticks_relatifs_publies": rel, "present_a_1_tick_pres": ok})
    clave = {"cycles_present": cyc_present, "cycles_total": cyc_total,
             "ratio": round(clave_ratio, 4), "seuil": SEUIL_CLAVE,
             "au_dessus_seuil": clave_ratio >= SEUIL_CLAVE,
             "touche_gm": CLAVE_TOUCH, "tolérance_ticks": 1,
              "par_section": clave_detail,
              "par_mesure": clave_par_mesure,
              "mesures_presentes": mes_present, "mesures_total": mes_total,
              "ratio_mesures": round(mes_present / mes_total, 4) if mes_total else 0.0,
              "nom_publie": "cinq_coups_p7 (jamais clave traditionnelle authentifiee)"}
    montuno = _montuno(events)
    silences = {}
    for si, sid in enumerate(SECTIONS):
        lo = si * BARS_PER_SECTION * MEASURE_TICKS
        hi = lo + MEASURE_TICKS
        silences[sid] = {"mesure": 0, "sans_evenement":
                         not any(lo <= o < hi for o in midi_info["onsets_tous"])}
    drum_track = next((t for t in midi_info["pistes"]
                       if (t["nom"] or "").startswith("drums")), {})
    piano_track = next((t for t in midi_info["pistes"]
                        if (t["nom"] or "").startswith("piano")), {})
    touches = drum_track.get("touches") or []
    sections = []
    for s in plan.get("sections") or []:
        fig = ((s.get("figuration") or {}).get("patterns_by_part") or {})
        sections.append({
            "section_id": s.get("section_id"), "key": s.get("key"),
            "role": s.get("role"), "closing": s.get("closing"),
            "bars": s.get("bars"),
            "degres": s.get("chord_labels") or [],
            "generic_unproven_slots": s.get("generic_unproven_slots") or [],
            "figuration_patterns": {k: (v.get("pattern") if isinstance(v, dict) else v)
                                    for k, v in fig.items()},
            "figuration_statuts": {k: (v.get("status") if isinstance(v, dict) else None)
                                   for k, v in fig.items()},
            "genre_r52": s.get("genre_r52"),
            "roles_ecrits": {k: (v.get("role_ecrit") if isinstance(v, dict) else v)
                             for k, v in (s.get("roles_ecrits") or {}).items()},
            "objectif_melodique": s.get("objectif_melodique"),
        })
    degres = [d for s in sections for d in s["degres"]]
    patterns = sorted({p for s in sections for p in s["figuration_patterns"].values() if p})
    # Corps = pièce entière hors introduction (theme-a/variation-b/retour-a) ;
    # le total pièce est aussi publié. Seuil r52 : corps <= 0,25.
    corps_sections = [s for s in sections if s["key"] != "introduction"]
    corps_slots = sum(len(s["degres"]) for s in corps_sections)
    corps_generic = sum(len(s["generic_unproven_slots"]) for s in corps_sections)
    total_generic = sum(len(s["generic_unproven_slots"]) for s in sections)
    genre_bloc = ((plan.get("harmonic_trajectory") or {}).get("genre_r52") or {})
    return {
        "forme_keys_relues": [s["key"] for s in sections],
        "sections": sections,
        "degres_suite": degres,
        "accords_distincts": sorted(set(degres)),
        "nb_accords_distincts": len(set(degres)),
        "generic_unproven_par_section": {
            s["section_id"]: s["generic_unproven_slots"] for s in sections},
        "nb_generic_unproven": sum(len(v) for v in
                                   (s["generic_unproven_slots"] for s in sections)),
        "nb_slots": len(degres),
        "generic_unproven_corps": {
            "generic": corps_generic, "slots": corps_slots,
            "part": round(corps_generic / corps_slots, 4) if corps_slots else None,
            "seuil": SEUIL_GENERIQUE_CORPS,
            "au_dessus_seuil": bool(corps_slots) and (corps_generic / corps_slots) <= SEUIL_GENERIQUE_CORPS,
            "definition": "sections theme-a/variation-b/retour-a (introduction exclue)",
        },
        "generic_unproven_total_part": round(total_generic / len(degres), 4) if degres else None,
        "genre_r52_route": {
            k: genre_bloc.get(k) for k in ("genre", "profil_reconnu", "concept_id",
                                           "concept_statut", "unite_prouvee",
                                           "percussion_par_section")
            if k in genre_bloc},
        "pattern_sources_citees": PATTERN_SOURCES,
        "diversite_patterns_plan": patterns,
        "touches_batterie": touches,
        "roles_distincts": len(set(touches)) >= 2,
        "piano_programmes": piano_track.get("programmes"),
        "piano_canaux": piano_track.get("canaux"),
        "batterie_canaux": drum_track.get("canaux"),
        "batterie_programmes": drum_track.get("programmes"),
        "clave": clave, "montuno": montuno, "silences_mesure0": silences,
    }


def _timings(report: dict) -> dict:
    return {str(s.get("step")): {
        "status": s.get("status"), "wall_seconds": s.get("wall_seconds"),
        "budget_seconds": (s.get("budget") or {}).get("budget_seconds"),
        "within_budget": (s.get("budget") or {}).get("within_budget"),
        "slots": s.get("slots")} for s in report.get("steps") or []}


def _ecarts(mes: dict) -> list[str]:
    out: list[str] = []
    if not mes["clave"]["au_dessus_seuil"]:
        out.append(f"clave_cinq_coups_sous_seuil_{SEUIL_CLAVE}: "
                   f"{mes['clave']['cycles_present']}/{mes['clave']['cycles_total']}")
    if not mes["montuno"]["au_dessus_seuil"]:
        out.append(f"montuno_sous_seuil_{SEUIL_MONTUNO}: "
                   f"{mes['montuno']['mesures_ok']}/{mes['montuno']['mesures_sonnantes']}")
    if not all(v["sans_evenement"] for v in mes["silences_mesure0"].values()):
        out.append("silence_total_par_section_absent")
    if not mes["roles_distincts"]:
        out.append(f"roles_percussion_non_distincts: touches={mes['touches_batterie']}")
    corps = mes.get("generic_unproven_corps") or {}
    if not corps.get("au_dessus_seuil"):
        out.append(f"generic_unproven_corps_sous_seuil_{SEUIL_GENERIQUE_CORPS}: "
                   f"{corps.get('generic')}/{corps.get('slots')} part={corps.get('part')}")
    if mes["clave"].get("ratio_mesures", 0) < SEUIL_CLAVE:
        out.append(f"clave_par_mesure_sous_seuil_{SEUIL_CLAVE}: "
                   f"{mes['clave'].get('mesures_presentes')}/{mes['clave'].get('mesures_total')}")
    out.extend(f"ligne_non_promue:{n}" for n in NON_PROMU)
    return out


def _checks(midi_info: dict, mes: dict, rendu: dict, wav_sha: str | None,
            events: list[dict]) -> list[dict]:
    rows = []

    def check(name: str, ok: bool, detail: str = "") -> None:
        rows.append({"check": name, "ok": bool(ok), "detail": detail})

    check("midi_type1", midi_info["type"] == 1, f"type={midi_info['type']}")
    check("forme_nommee_relue",
          mes["forme_keys_relues"] == ["introduction", "theme-a", "variation-b", "retour-a"],
          f"keys={mes['forme_keys_relues']}")
    check("patterns_associes_par_section",
          all(mes["sections"][i]["figuration_patterns"].get("drums") == FIGURATION[sid]["drums"]
              and mes["sections"][i]["figuration_patterns"].get("piano") == MONTUNO
              for i, sid in enumerate(SECTIONS)) if len(mes["sections"]) == 4 else False,
          json.dumps([s["figuration_patterns"] for s in mes["sections"]], ensure_ascii=False))
    check("genre_r52_route_samba_bossa",
          (mes.get("genre_r52_route") or {}).get("genre") == "samba_bossa"
          and (mes.get("genre_r52_route") or {}).get("profil_reconnu") is True
          and all((s["genre_r52"] or {}).get("percussion_pattern") == FIGURATION[sid]["drums"]
                  for s, sid in zip(mes["sections"], SECTIONS)) if len(mes["sections"]) == 4 else False,
          f"route={mes.get('genre_r52_route')} par_section={[s['genre_r52'] for s in mes['sections']]}")
    check("objectifs_melodiques_gouvernes",
          all((s["objectif_melodique"] or {}).get("statut") == "gouverne" for s in mes["sections"]),
          json.dumps([s["objectif_melodique"] for s in mes["sections"]], ensure_ascii=False)[:300])
    check("roles_ecrits_par_section",
          all(s["roles_ecrits"].get("piano") in ("entree", "tacet", "solo")
              and s["roles_ecrits"].get("drums") in ("accompagnement", "tacet")
              for s in mes["sections"]),
          json.dumps([s["roles_ecrits"] for s in mes["sections"]], ensure_ascii=False))
    _corps = mes.get("generic_unproven_corps") or {}
    check("generic_unproven_corps_au_seuil", bool(_corps.get("au_dessus_seuil")),
          f"corps={_corps.get('generic')}/{_corps.get('slots')} part={_corps.get('part')} "
          f"total_part={mes.get('generic_unproven_total_part')}")
    _cit_problems = []
    for _slug, _src in PATTERN_SOURCES.items():
        _txt = (REPO / _src["source_path"]).read_text(encoding="utf-8", errors="ignore")
        if _src["heading"] not in _txt:
            _cit_problems.append(f"{_slug}: heading absent {_src['source_path']}")
    check("citations_patterns_exactes_sources", not _cit_problems,
          "; ".join(_cit_problems) or f"{len(PATTERN_SOURCES)} patrons cites chemin+heading")
    check("clave_au_seuil", bool(mes["clave"]["au_dessus_seuil"]),
          f"{mes['clave']['cycles_present']}/{mes['clave']['cycles_total']} ratio={mes['clave']['ratio']}")
    check("montuno_au_seuil", bool(mes["montuno"]["au_dessus_seuil"]),
          f"{mes['montuno']['mesures_ok']}/{mes['montuno']['mesures_sonnantes']} ratio={mes['montuno']['ratio']}")
    check("roles_percussion_distincts", bool(mes["roles_distincts"]) and {42, 70, 76} <= set(mes["touches_batterie"]),
          f"touches={mes['touches_batterie']}")
    check("silences_totaux_par_section",
          all(v["sans_evenement"] for v in mes["silences_mesure0"].values()),
          json.dumps(mes["silences_mesure0"], ensure_ascii=False))
    check("canal9_sans_programme_melodique",
          mes["batterie_programmes"] in ([], None) and mes["batterie_canaux"] == [9]
          and 9 not in (mes["piano_canaux"] or []),
          f"drums_prog={mes['batterie_programmes']} drums_canaux={mes['batterie_canaux']} piano_canaux={mes['piano_canaux']}")
    mix = rendu.get("mix") or {}
    check("mix_sha_entree_egale_midi",
          mix.get("sha256_entree_midi") == midi_info["sha256"]
          and (rendu.get("midi_entree") or {}).get("sha256") == midi_info["sha256"],
          f"mix_entree={mix.get('sha256_entree_midi')} midi={midi_info['sha256']}")
    check("backend_timidity_reel",
          rendu.get("backend") == "midi-reel" and "timidity" in str(rendu.get("moteur") or ""),
          f"backend={rendu.get('backend')} moteur={rendu.get('moteur')}")
    if wav_sha is not None:
        check("wav_committe_est_le_mix", mix.get("sha256") == wav_sha,
              f"mix_sha={mix.get('sha256')} wav_committe={wav_sha}")
    check("stems_hashes_publies",
          bool(rendu.get("pistes")) and all(
              p.get("sha256") and p.get("statut") == "converti" for p in rendu.get("pistes") or []),
          f"stems={[(p.get('nom_piste'), p.get('statut')) for p in rendu.get('pistes') or []]}")
    drum_events = {int(e["drum_touch"]) for e in events if e.get("drum_touch") is not None}
    check("touches_midi_egales_generation", drum_events == set(mes["touches_batterie"]),
          f"generation={sorted(drum_events)} midi={mes['touches_batterie']}")
    return rows


def _run_worker() -> dict:
    out_dir = TMP / "samba"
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
            if line.startswith('{"r52samba":'):
                try:
                    payload = json.loads(line)["r52samba"]
                except ValueError:
                    payload = None
        return {"exit_code": proc.returncode, "worker_ok": payload is not None,
                "wall_seconds": wall, "stderr_tail": (proc.stderr or "")[-800:],
                "payload": payload}
    except subprocess.TimeoutExpired:
        return {"exit_code": None, "worker_ok": False,
                "wall_seconds": round(time.monotonic() - t0, 3),
                "stderr_tail": "timeout", "payload": None}


def _campagne_md(mes: dict, report: dict, rendu: dict, checks: list[dict],
                 ecarts: list[str], midi_sha: str, wav_sha: str, xml_sha: str = "") -> str:
    lignes = [
        "# r52 — Tentative samba/bossa bout en bout (non promue)",
        "",
        "Pièce produite par `compose()` (routée `genre_r52=samba_bossa`, Intent structuré `no_llm`),",
        "forme déclarée `samba_intro_theme_variation_retour`, jamais présentée comme",
        "samba authentique ni comme genre prouvé : les lignes non promues imposées",
        "(surdo/tamborim, téléco-téco, clave traditionnelle, forme authentique,",
        "pitches/ticks de montuno) restent nommées ci-dessous et au run-report.",
        "",
        f"- MIDI type 1 relu : sha256 `{midi_sha}`",
        f"- MusicXML commis : sha256 `{xml_sha}`",
        f"- Routage r52 relu au plan : `genre_r52={json.dumps(mes.get('genre_r52_route'), ensure_ascii=False)}`",
        f"- Mix Timidity réel : sha256 sortie `{wav_sha}` (sha d'entrée = MIDI ci-dessus)",
        "- Clave = cinq coups P-7 (jamais « clave traditionnelle ») : "
        f"{mes['clave']['cycles_present']}/{mes['clave']['cycles_total']} cycles "
        f"à ±1 tick (ratio {mes['clave']['ratio']}, seuil {SEUIL_CLAVE})",
        f"- Montuno dissocié : {mes['montuno']['mesures_ok']}/"
        f"{mes['montuno']['mesures_sonnantes']} mesures piano (ratio "
        f"{mes['montuno']['ratio']}, seuil {SEUIL_MONTUNO})",
        f"- Rôles percussion distincts par touche canal 9 : {mes['touches_batterie']} "
        "(42 charleston P-7, 76 cinq coups, 70 maracas PR-5 ; surdo/tamborim non promus)",
        f"- Degrés (suite) : {' '.join(mes['degres_suite'])}",
        f"- Accords distincts ({mes['nb_accords_distincts']}) : "
        f"{', '.join(mes['accords_distincts'])}",
        f"- `generic_unproven` par section : {json.dumps(mes['generic_unproven_par_section'])} "
        f"(total {mes['nb_generic_unproven']}/{mes['nb_slots']}) ; corps "
        f"(hors introduction) {mes['generic_unproven_corps']['generic']}/"
        f"{mes['generic_unproven_corps']['slots']} = {mes['generic_unproven_corps']['part']} "
        f"(seuil ≤ {SEUIL_GENERIQUE_CORPS})",
        f"- Diversité de patterns (plan) : {', '.join(mes['diversite_patterns_plan'])}",
        "",
        "## Citations sources exactes par pattern (chemin + heading)",
        "",
    ]
    lignes += [f"- `{slug}` : `{src['source_path']}` — « {src['heading']} » "
               f"(ticks publiés {src['ticks_publies']}, touches GM {src['touches_gm']})"
               for slug, src in PATTERN_SOURCES.items()]
    lignes += [
        "",
        "## Écarts nommés (tentative non promue)",
        "",
    ]
    lignes += [f"- `{e}`" for e in ecarts]
    lignes += ["", "## Temps par étape vs budgets publiés", "",
               "| Étape | Statut | Wall (s) | Budget (s) | Dans budget |", "|---|---|---|---|---|"]
    timings = _timings(report)
    for name, v in timings.items():
        lignes.append(f"| {name} | {v['status']} | {v['wall_seconds']} | "
                      f"{v['budget_seconds']} | {v['within_budget']} |")
    lignes += ["", "## Vérifications", ""]
    lignes += [f"- {'PASS' if c['ok'] else 'FAIL'} `{c['check']}` : {c['detail']}" for c in checks]
    lignes += ["", "## Reproduction", "",
               "```", "timeout 600 python3 analysis/validation/r52_campaign_samba.py --verify-only", "```", ""]
    return "\n".join(lignes)


def main(argv: list[str]) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--worker", action="store_true")
    ap.add_argument("--verify-only", action="store_true")
    args = ap.parse_args(argv)
    if args.worker:
        print(json.dumps({"r52samba": _worker()}, ensure_ascii=False), flush=True)
        return 0

    if args.verify_only:
        return _verify_only()
    return _generate()


def _generate() -> int:
    TMP.mkdir(parents=True, exist_ok=True)
    result = _run_worker()
    src = TMP / "samba"
    if not result["worker_ok"] or result["exit_code"] != 0:
        print(json.dumps({"statut": "FAIL", "phase": "worker",
                          "stderr_tail": result.get("stderr_tail")}, ensure_ascii=False))
        return 1
    report = json.loads((src / "run-report.json").read_text(encoding="utf-8"))
    plan = json.loads((src / "plan.json").read_text(encoding="utf-8"))
    realisation = json.loads((src / "realisation.json").read_text(encoding="utf-8"))
    rendu = json.loads((src / "rapport-rendu.json").read_text(encoding="utf-8"))
    events = list(realisation.get("events") or [])
    metrics = realisation.get("metrics") or {}
    midi_info = _read_midi(src / "composition.mid")
    mes = _measure(midi_info, plan, events)
    mes["events_by_pattern"] = metrics.get("events_by_pattern")
    mes["drum_patterns"] = metrics.get("drum_patterns")
    wav_sha_src = _sha256_file(src / "stems" / "mix.wav")
    checks = _checks(midi_info, mes, rendu, wav_sha_src, events)
    ecarts = _ecarts(mes)
    seuils_ok = all(c["ok"] for c in checks)
    # Publication des copies uniques exigées.
    OUT_ROOT.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(src / "plan.json", OUT_ROOT / "plan.json")
    shutil.copyfile(src / "composition.mid", OUT_ROOT / "samba.mid")
    shutil.copyfile(src / "composition.musicxml", OUT_ROOT / "samba.musicxml")
    shutil.copyfile(src / "stems" / "mix.wav", OUT_ROOT / "samba-mix.wav")
    midi_sha = _sha256_file(OUT_ROOT / "samba.mid")
    wav_sha = _sha256_file(OUT_ROOT / "samba-mix.wav")
    xml_sha = _sha256_file(OUT_ROOT / "samba.musicxml")
    rendu_pub = {
        "statut": rendu.get("statut"), "backend": rendu.get("backend"),
        "moteur": rendu.get("moteur"),
        "soundfont": {k: (rendu.get("soundfont") or {}).get(k)
                      for k in ("chemin", "sha256", "taille_octets", "licence")},
        "midi_entree": rendu.get("midi_entree"),
        "mix": rendu.get("mix"),
        "conversions": rendu.get("conversions"),
        "pistes": rendu.get("pistes"),
    }
    run_report = {
        "tache": "r52-piece-samba-bossa",
        "statut_piece": "tentative_non_promue",
        "presentation": "jamais_presentee_comme_samba_authentique",
        "seed": SEED,
        "intent": INTENT, "plan_parameters": PLAN_PARAMETERS,
        "run_status_compose": report.get("status"),
        "timings": _timings(report),
        "depasseurs_budget_nommes": [
            f"{n}: {v['wall_seconds']}s > budget {v['budget_seconds']}s"
            for n, v in _timings(report).items() if v.get("within_budget") is False],
        "midi_relu": {k: midi_info[k] for k in ("type", "nb_pistes", "ticks_per_beat", "sha256", "octets")},
        "midi_pistes": [{k: t[k] for k in ("nom", "programmes", "note_on", "touches", "canaux")}
                        for t in midi_info["pistes"]],
        "mesures": mes,
        "events_generation": events,
        "ecarts_nommes": ecarts,
        "rendu_timidity": rendu_pub,
        "artefacts": {
            "samba.mid": {"sha256": midi_sha, "octets": (OUT_ROOT / "samba.mid").stat().st_size},
            "samba.musicxml": {"sha256": xml_sha, "octets": (OUT_ROOT / "samba.musicxml").stat().st_size},
            "samba-mix.wav": {"sha256": wav_sha, "octets": (OUT_ROOT / "samba-mix.wav").stat().st_size},
        },
        "worker_wall_seconds": result.get("wall_seconds"),
        "checks": checks,
        "checks_ok": bool(seuils_ok),
    }
    (OUT_ROOT / "run-report.json").write_text(
        json.dumps(run_report, indent=1, ensure_ascii=False, sort_keys=True) + "\n",
        encoding="utf-8")
    (OUT_ROOT / "campagne.md").write_text(
        _campagne_md(mes, report, rendu, checks, ecarts, midi_sha, wav_sha, xml_sha),
        encoding="utf-8")
    print(json.dumps({"statut_checks": "PASS" if seuils_ok else "FAIL",
                      "statut_piece": "tentative_non_promue",
                      "ecarts_nommes": ecarts,
                      "clave": mes["clave"]["ratio"], "montuno": mes["montuno"]["ratio"],
                      "midi_sha256": midi_sha, "mix_sha256": wav_sha, "musicxml_sha256": xml_sha,
                      "checks": checks}, ensure_ascii=False, sort_keys=True))
    return 0 if seuils_ok else 1


def _verify_only() -> int:
    failures: list[str] = []

    def need(cond: bool, name: str, detail: str = "") -> None:
        print(json.dumps({"check": name, "ok": bool(cond), "detail": detail},
                         ensure_ascii=False, sort_keys=True))
        if not cond:
            failures.append(name)

    try:
        plan = json.loads((OUT_ROOT / "plan.json").read_text(encoding="utf-8"))
        run_report = json.loads((OUT_ROOT / "run-report.json").read_text(encoding="utf-8"))
        midi_info = _read_midi(OUT_ROOT / "samba.mid")
        events = list(run_report.get("events_generation") or [])
        mes = _measure(midi_info, plan, events)
        rendu = run_report.get("rendu_timidity") or {}
        wav_sha = _sha256_file(OUT_ROOT / "samba-mix.wav")
        checks = _checks(midi_info, mes, rendu, wav_sha, events)
        for c in checks:
            need(c["ok"], c["check"], c["detail"])
        need(midi_info["sha256"] == (run_report.get("artefacts", {}).get("samba.mid") or {}).get("sha256"),
             "artefact_midi_sha_publie", midi_info["sha256"])
        need(wav_sha == (run_report.get("artefacts", {}).get("samba-mix.wav") or {}).get("sha256"),
             "artefact_mix_sha_publie", wav_sha)
        xml_path = OUT_ROOT / "samba.musicxml"
        xml_sha = _sha256_file(xml_path) if xml_path.exists() else ""
        need(bool(xml_sha) and xml_sha == (run_report.get("artefacts", {}).get("samba.musicxml") or {}).get("sha256")
             and "<score-partwise" in xml_path.read_text(encoding="utf-8", errors="ignore")[:4000],
             "artefact_musicxml_sha_et_contenu", xml_sha)
        need(run_report.get("statut_piece") == "tentative_non_promue"
             and run_report.get("presentation") == "jamais_presentee_comme_samba_authentique",
             "statut_tentative_non_promue", str(run_report.get("statut_piece")))
        need(all(any(e.startswith(f"ligne_non_promue:{n}") for e in run_report.get("ecarts_nommes") or [])
                 for n in NON_PROMU),
             "ecarts_non_promus_nommes", json.dumps(run_report.get("ecarts_nommes"), ensure_ascii=False)[:400])
        published = run_report.get("mesures") or {}
        need(published.get("clave", {}).get("cycles_present") == mes["clave"]["cycles_present"]
             and published.get("montuno", {}).get("mesures_ok") == mes["montuno"]["mesures_ok"],
             "mesures_recalculees_egales_publiees",
             f"clave_publiee={published.get('clave')} clave_recalculee={mes['clave']['cycles_present']}/{mes['clave']['cycles_total']}")
        campagne = (OUT_ROOT / "campagne.md").read_text(encoding="utf-8")
        need("tentative_non_promue" in json.dumps(run_report, ensure_ascii=False)
             and "jamais présentée comme" in campagne,
             "campagne_ne_presente_pas_le_genre", campagne.splitlines()[2][:120] if campagne else "")
    except Exception as exc:
        import traceback
        need(False, "exception_verify_only", f"{type(exc).__name__}: {exc}\n{traceback.format_exc(limit=3)}")
    print(json.dumps({"verify_only": "PASS" if not failures else "FAIL",
                      "failures": failures}, ensure_ascii=False))
    return 0 if not failures else 1


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
