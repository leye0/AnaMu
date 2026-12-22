"""R52 — Pièces moderne, film et voix de bout en bout.

Commande unique bornée (patron r51_campaign_moderne_classique) : séquentiel,
un run lourd à la fois, timeouts explicites, sorties sous $TMPDIR puis
copies uniques commitées dans ``analysis/examples/r52-moderne-film-voix/``.
``compose()`` sans vocabulary explicite, Intent structuré ``no_llm=True``
(aucun réseau), seed 52, backend audio ``midi`` (Timidity réel), routage
``genre_r52=moderne_film_voix`` (reconnaissance validée r52).

Trois spécialisations §7, chacune par son mécanisme propre, sans recyclage :

- moderne : forme chanson instanciée (``genre_body_template``
  moderne_chanson : intro/couplet/refrain/bridge/refrain), solo écrit
  flûte nommé >= 4 mesures (autres parties en silence vérifié au plan et
  au MIDI), métriques changeantes relues aux ticks de changement,
  objectifs mélodiques explicites par section ;
- film (OCOMP-490/491, OCOMP-507) : points de spotting/synchro nommés
  (section+position+pupitre publiés ; ticks et positions retrouvés au
  MIDI par onset du pupitre nommé au tick exact), mockup par pupitre à
  programmes GM distincts relu au MIDI ;
- voix (OCWPR-334, OVOIC-300) : tessitures SATB publiées relues au MIDI
  (``VOICE_RANGES`` d'anamu.harmony.voices), respirations = silences
  datés vérifiés par absence, relais entre voix relus par section
  (voix actives/tacites vérifiées au MIDI).

Chaque pièce : plan relu (``generic_unproven`` corps hors queue citée
<= 0.25), MIDI type 1 relu indépendamment (mido), mix Timidity
sha-vérifié (sha256 d'entrée == MIDI committé), stems hashés au
run-report, temps par étape vs budgets publiés. Sous les seuils propres,
tentative non promue nommée par spécialisation — jamais promue par
analogie.

Usage :
  timeout 900 python3 analysis/validation/r52_campaign_moderne_film_voix.py
  timeout 900 python3 analysis/validation/r52_campaign_moderne_film_voix.py --verify-only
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
TMP = TMP_ROOT / "r52-campagne-moderne-film-voix"
OUT_ROOT = ANALYSIS / "examples" / "r52-moderne-film-voix"

SEED = 52
TIMEOUT_SECONDS = 300.0
CONVERSION_BUDGET_SECONDS = 20.0
SEUIL_GENERIQUE = 0.25

# Tessitures SATB publiées (source unique : anamu.harmony.voices VOICE_RANGES).
VOICE_RANGES = {
    "voice_soprano_1": (60, 79),
    "voice_alto_1": (55, 69),
    "voice_tenor_1": (48, 62),
    "voice_bass_1": (40, 57),
}


def _obj(contour, motif, attaque, resolution):
    return {"contour": contour, "motif_cible": motif,
            "geste_attaque": attaque, "geste_resolution": resolution}


# Points de synchro film : (nom, section_id, position, pupitre track).
FILM_SYNC = [
    ("entree_cue", "S1", 0, "violin_1"),
    ("entree_pupitre_grave", "S1", 0, "cello_1"),
    ("poursuite", "S2", 2, "violin_1"),
    ("revelation", "S3", 0, "violin_1"),
    ("revelation_piano", "S3", 4, "piano_1"),
    ("sortie", "S4", 0, "violin_1"),
    ("cloture", "S4", 7, "piano_1"),
]

# Respirations voix : (section_id, partie, position) — silences datés.
VOIX_RESPIRATIONS = [
    ("S1", "voice_soprano", 4),
    ("S2", "voice_alto", 5),
    ("S2", "voice_tenor", 6),
    ("S3", "voice_bass", 3),
]

# Relais voix par section : voix actives (>0 note MIDI) et tacites (0 note)
# sur tout le span de la section. S1 : alto tacet (soprano respire en pos 4) ;
# S2 : soprano tacet, alto/tenor respirent ; S3 : tenor tacet, bass respire ;
# S4 : quatuor complet.
VOIX_RELAIS = {
    "S1": {"actives": ["voice_soprano_1", "voice_tenor_1", "voice_bass_1"],
           "tacites": ["voice_alto_1"]},
    "S2": {"actives": ["voice_alto_1", "voice_tenor_1", "voice_bass_1"],
           "tacites": ["voice_soprano_1"]},
    "S3": {"actives": ["voice_soprano_1", "voice_alto_1", "voice_bass_1"],
           "tacites": ["voice_tenor_1"]},
    "S4": {"actives": ["voice_soprano_1", "voice_alto_1", "voice_tenor_1", "voice_bass_1"],
           "tacites": []},
}


def _pieces() -> dict[str, dict[str, Any]]:
    moderne_intent = {
        "schema_version": "1.0",
        "style_frame": "piece moderne r52 forme chanson solo flute signatures changeantes",
        "form": "song",
        "instrumentation": ["flute", "piano", "guitar", "drums"],
        "duration": {"target_seconds": 120, "bars": 40},
        "tonality": {"tonic": "C", "mode": "major"},
        "desired_motifs_traits": ["cadence_authentique"],
        "constraints": [],
        "acceptance_criteria": ["forme chanson, solo et signatures relus par section"],
    }
    moderne_params = {
        "bars_per_section": 8, "bars_per_chord": 1,
        "genre_r52": "moderne",
        "meter_at_slot": {"S2": {"4": {"numerator": 3, "denominator": 4}}},
        "melodic_objectives": {
            "S1": _obj("conjoint", "motif_intro_r52", "attaque_anacrouse", "resolution_dominante"),
            "S2": _obj("repetitif", "motif_couplet_r52", "attaque_temps_fort", "evitement_resolution"),
            "S3": _obj("arc", "motif_refrain_r52", "attaque_temps_fort", "resolution_tonique"),
            "S4": _obj("ascendant", "motif_solo_flute_r52", "attaque_contretemps", "resolution_tonique"),
            "S5": _obj("descendant", "motif_refrain_final_r52", "attaque_temps_fort", "resolution_tonique"),
        },
        "figuration_by_section": {
            "S1": {"flute": "arpege", "piano": "plaque", "guitar": "pulsation", "drums": "charleston"},
            "S2": {"flute": "passage", "piano": "plaque", "guitar": "arpege", "drums": "backbeat"},
            "S3": {"flute": "arpege", "piano": "plaque", "guitar": "pulsation",
                   "drums": "backbeat_charleston"},
            "S4": {"flute": "arpege", "piano": "silence", "guitar": "silence", "drums": "silence"},
            "S5": {"flute": "arpege", "piano": "plaque", "guitar": "pulsation", "drums": "charleston"},
        },
        "genre_body_template": {
            "kind": "moderne_chanson",
            "sections": [
                {"section": "S1", "nom": "intro"},
                {"section": "S2", "nom": "couplet"},
                {"section": "S3", "nom": "refrain",
                 "themes": [{"nom": "refrain", "start": 0, "end": 8, "region": "tonique"}]},
                {"section": "S4", "nom": "bridge",
                 "solo": {"partie": "flute", "start": 0, "end": 8, "mode": "silence_autres"}},
                {"section": "S5", "nom": "refrain"},
            ],
        },
    }
    film_intent = {
        "schema_version": "1.0",
        "style_frame": "piece film r52 spotting synchro cue pupitres distincts",
        "form": "through_composed",
        "instrumentation": ["violin", "cello", "piano"],
        "duration": {"target_seconds": 96, "bars": 32},
        "tonality": {"tonic": "D", "mode": "minor"},
        "desired_motifs_traits": ["cadence_authentique"],
        "constraints": [],
        "acceptance_criteria": ["spotting synchro et programmes distincts relus"],
    }
    # Mockup par pupitre : 3 pupitres à programmes distincts violin=40,
    # cello=42, piano=0. Le pupitre viola (allocation alto) est retiré :
    # l'allocation primaire du moteur (viola->alto) entre en conflit avec
    # piano (alto+tenor) quand l'Intent trie l'instrumentation — refus
    # nommé à la sonde, jamais contourné. Restent 3 pupitres distincts.
    film_params = {
        "bars_per_section": 8, "bars_per_chord": 1,
        "genre_r52": "moderne_film_voix",
        "melodic_objectives": {
            "S1": _obj("ondulant", "motif_cue_entree_r52", "attaque_anacrouse", "resolution_dominante"),
            "S2": _obj("sautant", "motif_poursuite_r52", "attaque_contretemps", "evitement_resolution"),
            "S3": _obj("arc", "motif_revelation_r52", "attaque_temps_fort", "resolution_tonique"),
            "S4": _obj("descendant", "motif_sortie_r52", "attaque_temps_fort", "resolution_tonique"),
        },
        "figuration_by_section": {
            "S1": {"violin": "arpege", "cello": "arpege", "piano": "plaque"},
            "S2": {"violin": "passage", "cello": "arpege", "piano": "pulsation"},
            "S3": {"violin": "arpege", "cello": "basse_pontee", "piano": "plaque"},
            "S4": {"violin": "arpege", "cello": "arpege", "piano": "arpege"},
        },
    }
    voix_intent = {
        "schema_version": "1.0",
        "style_frame": "piece voix r52 SATB tessiture respiration relais",
        "form": "through_composed",
        "instrumentation": ["voice_soprano", "voice_alto", "voice_tenor", "voice_bass"],
        "duration": {"target_seconds": 96, "bars": 32},
        "tonality": {"tonic": "C", "mode": "major"},
        "desired_motifs_traits": ["cadence_authentique"],
        "constraints": [],
        "acceptance_criteria": ["tessitures, respirations et relais relus"],
    }
    voix_params = {
        "bars_per_section": 8, "bars_per_chord": 1,
        "genre_r52": "moderne_film_voix",
        "silences_at_slot": {
            "S1": {"voice_soprano": [4]},
            "S2": {"voice_alto": [5], "voice_tenor": [6]},
            "S3": {"voice_bass": [3]},
        },
        "melodic_objectives": {
            "S1": _obj("conjoint", "motif_soprano_entree_r52", "attaque_temps_fort", "resolution_tonique"),
            "S2": _obj("arc", "motif_alto_relais_r52", "attaque_temps_fort", "resolution_dominante"),
            "S3": _obj("ondulant", "motif_soprano_retour_r52", "attaque_anacrouse", "resolution_tonique"),
            "S4": _obj("repetitif", "motif_quatuor_final_r52", "attaque_temps_fort", "resolution_tonique"),
        },
        "figuration_by_section": {
            "S1": {"voice_soprano": "none", "voice_alto": "silence",
                   "voice_tenor": "none", "voice_bass": "none"},
            "S2": {"voice_soprano": "silence", "voice_alto": "none",
                   "voice_tenor": "none", "voice_bass": "none"},
            "S3": {"voice_soprano": "none", "voice_alto": "none",
                   "voice_tenor": "silence", "voice_bass": "none"},
            "S4": {"voice_soprano": "none", "voice_alto": "none",
                   "voice_tenor": "none", "voice_bass": "none"},
        },
    }
    film_spec = {
        "sync_points": [{"nom": n, "section_id": s, "position": p, "pupitre": t}
                        for n, s, p, t in FILM_SYNC],
        "references_cours": ["OCOMP-490", "OCOMP-491", "OCOMP-507"],
        "note_mockup": ("pupitre viola non instancié : allocation primaire "
                        "viola->alto en conflit nommé avec piano (alto+tenor) "
                        "après tri de l'Intent ; 3 pupitres à programmes "
                        "distincts violin=40, cello=42, piano=0"),
    }
    voix_spec = {
        "tessitures_publiees": {k: list(v) for k, v in VOICE_RANGES.items()},
        "tessiture_source": "anamu.harmony.voices.VOICE_RANGES (soprano 60-79, alto 55-69, tenor 48-62, bass 40-57)",
        "respirations": [{"section_id": s, "partie": p, "position": pos}
                         for s, p, pos in VOIX_RESPIRATIONS],
        "relais_par_section": VOIX_RELAIS,
        "references_cours": ["OCWPR-334", "OVOIC-300"],
    }
    moderne_spec = {
        "forme_chanson": ["intro", "couplet", "refrain", "bridge", "refrain"],
        "solo": {"partie": "flute", "section_id": "S4", "start": 0, "end": 8,
                 "mode": "silence_autres", "mesures_min": 4},
        "metriques": [{"section_id": "S2", "position": 4, "numerator": 3, "denominator": 4}],
    }
    return {
        "moderne": {
            "dest": "moderne", "midi_name": "moderne.mid", "wav_name": "moderne-mix.wav",
            "intent": moderne_intent, "parameters": moderne_params,
            "expected_programs": {"flute_1": 73, "piano_1": 0, "guitar_1": 24},
            "drum_part": "drums_1", "expected_slots": 40, "r52_spec": moderne_spec,
            "programs_distinct": True,
        },
        "film": {
            "dest": "film", "midi_name": "film.mid", "wav_name": "film-mix.wav",
            "intent": film_intent, "parameters": film_params,
            "expected_programs": {"violin_1": 40, "cello_1": 42, "piano_1": 0},
            "drum_part": None, "expected_slots": 32, "r52_spec": film_spec,
            "programs_distinct": True,
        },
        "voix": {
            "dest": "voix", "midi_name": "voix.mid", "wav_name": "voix-mix.wav",
            "intent": voix_intent, "parameters": voix_params,
            "expected_programs": {"voice_soprano_1": 52, "voice_alto_1": 52,
                                  "voice_tenor_1": 52, "voice_bass_1": 52},
            "drum_part": None, "expected_slots": 32, "r52_spec": voix_spec,
            "programs_distinct": False,
        },
    }


# --------------------------------------------------------------------------
# Utilitaires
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


def _slot_span_ticks(slot: dict, ppq: int) -> tuple[int, int]:
    t0 = int(_frac(slot["start"]) * ppq)
    t1 = int((_frac(slot["start"]) + _frac(slot["duration"])) * ppq)
    return t0, t1


def _section_span_ticks(by_sec: dict, section_id: str, ppq: int) -> tuple[int, int]:
    secs = by_sec.get(section_id) or []
    if not secs:
        return (0, 0)
    return _slot_span_ticks(secs[0], ppq)[0], _slot_span_ticks(secs[-1], ppq)[1]


def _tail_len(section: dict, final_cadence: str) -> int:
    blk_tail = (section.get("genre_template") or {}).get("tail_len")
    if isinstance(blk_tail, int):
        return blk_tail
    from anamu.composition_plan import _vocabulary_head_tail_len
    count = len(section.get("chord_labels") or [])
    _head, tail = _vocabulary_head_tail_len(
        count, str(section.get("closing") or "final"), final_cadence)
    return tail


def _final_cadence(plan: dict) -> str:
    for d in plan.get("decisions") or []:
        if d.get("kind") == "cadence_finale_evaluee":
            return str(d.get("expected_cadence") or "authentic")
    return "authentic"


def generic_rates(plan: dict) -> dict:
    """Taux generic_unproven par section et corps entier hors queue citée."""
    fc = _final_cadence(plan)
    per_section = []
    total_body = total_gen_body = total_slots = total_gen = 0
    for section in plan.get("sections") or []:
        n = len(section.get("chord_labels") or [])
        gen = sorted(int(x) for x in (section.get("generic_unproven_slots") or []))
        tail = _tail_len(section, fc)
        body_gen = [g for g in gen if g < n - tail]
        per_section.append({
            "section_id": section.get("section_id"), "nom": section.get("nom_gabarit"),
            "slots": n, "generic": len(gen), "generic_positions": gen,
            "tail_len": tail, "tail_labels": (section.get("chord_labels") or [])[n - tail:] if tail else [],
            "body_slots_hors_queue": max(0, n - tail),
            "generic_body_hors_queue": len(body_gen),
            "generic_body_positions": body_gen,
        })
        total_slots += n; total_gen += len(gen)
        total_body += max(0, n - tail); total_gen_body += len(body_gen)
    return {"per_section": per_section, "slots": total_slots, "generic": total_gen,
            "body_slots_hors_queue": total_body,
            "generic_body_hors_queue": total_gen_body,
            "generic_share_hors_queue": (round(total_gen_body / total_body, 4)
                                         if total_body else None)}


def _plan_checks(pid: str, spec: dict, plan: dict) -> list[str]:
    errors: list[str] = []
    if not plan.get("executable"):
        errors.append(f"PLAN_NON_EXECUTABLE: statut={plan.get('status')!r}")
    if plan.get("conflicts"):
        errors.append(f"PLAN_CONFLITS: {[str(c)[:160] for c in plan['conflicts'][:3]]}")
    traj = plan.get("harmonic_trajectory") or {}
    genre = traj.get("genre_r52") or {}
    if genre.get("genre") != "moderne_film_voix" or not genre.get("profil_reconnu"):
        errors.append(f"GENRE_R52_NON_ROUTE: {genre.get('genre')!r}")
    if genre.get("concept_id") != "style.profil_moderne_film_voix":
        errors.append(f"GENRE_R52_CONCEPT: {genre.get('concept_id')!r}")
    routes = [d for d in plan.get("decisions") or [] if d.get("kind") == "genre_r52_route"]
    if not routes:
        errors.append("GENRE_R52_DECISION_ABSENTE: aucune décision genre_r52_route")
    rates = generic_rates(plan)
    if rates["generic_share_hors_queue"] is None or rates["generic_share_hors_queue"] > SEUIL_GENERIQUE:
        errors.append(f"TAUX_GENERIQUE: {rates['generic_body_hors_queue']}/"
                      f"{rates['body_slots_hors_queue']} > seuil {SEUIL_GENERIQUE}")
    for section in plan.get("sections") or []:
        sid = section.get("section_id")
        if (section.get("objectif_melodique") or {}).get("statut") != "gouverne":
            errors.append(f"OBJECTIF_NON_GOUVERNE: section {sid} "
                          f"{(section.get('objectif_melodique') or {}).get('statut')!r}")
        rot = section.get("harmony_rotation") or {}
        if rot.get("statut") != "prouvee" or not rot.get("nom"):
            errors.append(f"HARMONY_ROTATION_NON_PROUVEE: section {sid} {rot}")
    rspec = spec.get("r52_spec") or {}
    if pid == "moderne":
        noms = [(s.get("genre_template") or {}).get("nom") or s.get("nom_gabarit")
                for s in plan.get("sections") or []]
        if noms != rspec.get("forme_chanson"):
            errors.append(f"FORME_CHANSON_NOMS: {noms} != {rspec.get('forme_chanson')}")
        solos = [s for s in plan.get("sections") or []
                 if (s.get("genre_template") or {}).get("solo_ecrit")]
        if len(solos) != 1:
            errors.append(f"SOLO_ECRIT_NOMBRE: {len(solos)} != 1")
        else:
            solo = solos[0]["genre_template"]["solo_ecrit"]
            if (solo.get("partie") != "flute" or solo.get("mode") != "silence_autres"
                    or int(solo.get("mesures") or 0) < 4
                    or str(solos[0].get("section_id")) != "S4"):
                errors.append(f"SOLO_ECRIT_DEF: {solo}")
            pats = ((solos[0].get("figuration") or {}).get("patterns_by_part") or {})
            for autre in solo.get("autres_parties") or []:
                pres = pats.get(autre) or {}
                if (pres.get("pattern") if isinstance(pres, dict) else pres) != "silence":
                    errors.append(f"SOLO_AUTRE_NON_SILENCIEUX: {autre}")
        # métrique changeante publiée au plan
        found = False
        for s in plan.get("sections") or []:
            for pos_key, m in (s.get("meter_at_slot") or {}).items():
                if (str(s.get("section_id")), int(pos_key)) == ("S2", 4) \
                        and int(m.get("numerator") or 0) == 3 and int(m.get("denominator") or 0) == 4:
                    found = True
        if not found:
            errors.append("METRIQUE_PLAN_ABSENTE: S2 pos4 3/4 non publiés au plan")
    elif pid == "film":
        if not rspec.get("sync_points"):
            errors.append("FILM_SYNC_ABSENTS: aucun point nommé publié")
    elif pid == "voix":
        published = []
        for s in plan.get("sections") or []:
            for sil in s.get("silences_dates") or []:
                published.append((str(sil.get("section_id")), str(sil.get("part")),
                                  int(sil.get("position") or 0)))
        want = [(r["section_id"], r["partie"], r["position"])
                for r in rspec.get("respirations") or []]
        if sorted(published) != sorted(want):
            errors.append(f"RESPIRATIONS_PLAN: {sorted(published)} != {sorted(want)}")
        tacet = {}
        for s in plan.get("sections") or []:
            pats = ((s.get("figuration") or {}).get("patterns_by_part") or {})
            tacet[str(s.get("section_id"))] = {
                part: (pres.get("pattern") if isinstance(pres, dict) else pres)
                for part, pres in pats.items()}
        for section_id, exp in (rspec.get("relais_par_section") or {}).items():
            for tr in exp.get("tacites") or []:
                key = tr.rsplit("_1", 1)[0]
                # Tacet de section = figuration silence publiée au plan
                # (vérifié par absence au MIDI) ; le rôle écrit `tacet`
                # du moteur ne nomme que les silences datés (respirations),
                # mécanisme distinct — ne pas les confondre.
                if tacet.get(section_id, {}).get(key) != "silence":
                    errors.append(f"RELAI_TACET_PLAN: {section_id} {key} pattern="
                                  f"{tacet.get(section_id, {}).get(key)!r} != silence")
    return errors


def _midi_checks(pid: str, spec: dict, plan: dict, slots: list[dict], midi_path: Path) -> dict:
    errors: list[str] = []
    info = _read_midi(midi_path)
    if info["type"] != 1:
        errors.append(f"MIDI_TYPE: type {info['type']} != 1")
    by_name = {t["nom"]: t for t in info["pistes"] if t["nom"]}
    seen_programs = {}
    for part, want in spec["expected_programs"].items():
        t = by_name.get(part)
        if t is None:
            errors.append(f"PROGRAMME: piste {part!r} absente")
            continue
        progs = [(p["programme"], p["canal"]) for p in t["programmes"]]
        if not progs or progs[0][0] != want or progs[0][1] == 9 or 9 in (t["canaux"] or []):
            errors.append(f"PROGRAMME: {part} programmes={progs} attendu {want} hors canal 9")
        if not (t.get("note_on") or 0):
            errors.append(f"PARTIE_SANS_NOTE: {part}")
        seen_programs[part] = progs[0][0] if progs else None
    if spec.get("programs_distinct"):
        vals = [v for v in seen_programs.values() if v is not None]
        if len(set(vals)) != len(vals):
            errors.append(f"PROGRAMMES_NON_DISTINCTS: {seen_programs}")
    if spec["drum_part"]:
        drum = by_name.get(spec["drum_part"]) or {}
        if (drum.get("programmes") or drum.get("canaux") != [9]
                or not (drum.get("note_on") or 0)
                or not set(drum.get("touches") or []) <= {35, 36, 38, 42, 44, 46, 49, 51}):
            errors.append(f"BATTERIE: {drum.get('programmes')} canaux={drum.get('canaux')} "
                          f"touches={drum.get('touches')}")
    tracks, ppq, meters = _notes_by_track(midi_path)
    by_sec = _slots_by_section(slots)
    detail: dict[str, Any] = {"meters_midi": sorted(meters), "ppq": ppq}
    rspec = spec.get("r52_spec") or {}
    if pid == "moderne":
        for section in plan.get("sections") or []:
            solo = (section.get("genre_template") or {}).get("solo_ecrit")
            if not solo:
                continue
            sec_slots = by_sec.get(str(section.get("section_id")), [])
            start_q = _frac(sec_slots[int(solo["start"])]["start"])
            last = sec_slots[int(solo["end"]) - 1]
            end_q = _frac(last["start"]) + _frac(last["duration"])
            t0, t1 = int(start_q * ppq), int(end_q * ppq)
            counts = {n: sum(1 for nd in notes if nd["start_tick"] < t1 and nd["end_tick"] > t0)
                      for n, notes in tracks.items()}
            solo_track = f"{solo['partie']}_1"
            detail["solo_counts"] = counts
            detail["solo_span_ticks"] = [t0, t1]
            detail["solo_mesures"] = solo.get("mesures")
            # span en mesures : positions de slots * bars_per_chord (1 ici)
            if int(solo.get("mesures") or 0) < 4:
                errors.append(f"SOLO_COURT: {solo.get('mesures')} mesure(s) < 4")
            if counts.get(solo_track, 0) <= 0:
                errors.append(f"SOLO_ABSENT_MIDI: {solo_track} sans note sur le span")
            for tname, cnt in counts.items():
                if tname != solo_track and cnt > 0 and not tname.startswith("track@"):
                    errors.append(f"SOLO_NON_SEUL_MIDI: {tname} {cnt} note(s) sur le span")
        for section in plan.get("sections") or []:
            sec_slots = by_sec.get(str(section.get("section_id")), [])
            for pos_key, meter in (section.get("meter_at_slot") or {}).items():
                tick = int(_frac(sec_slots[int(pos_key)]["start"]) * ppq)
                want = (tick, int(meter["numerator"]), int(meter["denominator"]))
                if want not in meters:
                    errors.append(f"METRIQUE_INTRA_ABSENTE_MIDI: {want}")
        sigs = [(s["tick"], s["numerator"], s["denominator"])
                for s in info["signatures_piste0"]]
        if len({(n, d) for _, n, d in sigs}) < 2:
            errors.append(f"METRIQUES_NON_CHANGEANTES: signatures {sigs}")
        detail["signatures_piste0"] = sigs
        detail["forme_chanson"] = [
            (s.get("genre_template") or {}).get("nom") or s.get("nom_gabarit")
            for s in plan.get("sections") or []]
    elif pid == "film":
        sync_out = []
        for pt in rspec.get("sync_points") or []:
            sec_slots = by_sec.get(str(pt["section_id"]), [])
            slot = sec_slots[int(pt["position"])]
            tick = int(_frac(slot["start"]) * ppq)
            pupitre = str(pt["pupitre"])
            onsets_pupitre = [nd["start_tick"] for nd in tracks.get(pupitre) or []]
            onsets_all = [nd["start_tick"] for notes in tracks.values() for nd in notes]
            found = tick in onsets_pupitre
            found_any = tick in onsets_all
            sync_out.append({"nom": pt["nom"], "section_id": pt["section_id"],
                             "position": int(pt["position"]), "pupitre": pupitre,
                             "slot_id": slot.get("slot_id"),
                             "tick": tick, "quartiers": str(_frac(slot["start"])),
                             "onset_pupitre_present": found,
                             "onset_any_present": found_any})
            if not found:
                errors.append(f"SYNC_PUPITRE_ABSENT_MIDI: {pt['nom']} tick={tick} "
                              f"pupitre={pupitre} onset={found_any}")
        detail["sync_points"] = sync_out
        detail["signatures_piste0"] = [(s["tick"], s["numerator"], s["denominator"])
                                        for s in info["signatures_piste0"]]
    elif pid == "voix":
        # Tessitures : chaque voix dans ses bornes publiées.
        tess = {}
        for track_name, notes in tracks.items():
            if track_name.startswith("track@"):
                continue
            if not notes:
                tess[track_name] = {"n": 0, "min": None, "max": None, "dans_bornes": False}
                continue
            pitches = [nd["pitch"] for nd in notes]
            bounds = VOICE_RANGES.get(track_name)
            ok = bounds is not None and min(pitches) >= bounds[0] and max(pitches) <= bounds[1]
            tess[track_name] = {"n": len(notes), "min": min(pitches), "max": max(pitches),
                                "bornes": list(bounds) if bounds else None,
                                "dans_bornes": bool(ok)}
            if track_name in VOICE_RANGES and not ok:
                errors.append(f"TESSITURE_HORS_BORNES: {track_name} "
                              f"[{min(pitches)},{max(pitches)}] hors {bounds}")
        detail["tessitures"] = tess
        # Respirations datées : silence vérifié par absence à la position.
        resp_out = []
        for r in rspec.get("respirations") or []:
            sec_slots = by_sec.get(str(r["section_id"]), [])
            slot = sec_slots[int(r["position"])]
            t0, t1 = _slot_span_ticks(slot, ppq)
            track_name = f"{r['partie']}_1"
            cnt = sum(1 for nd in tracks.get(track_name) or []
                      if nd["start_tick"] < t1 and nd["end_tick"] > t0)
            resp_out.append({"section_id": r["section_id"], "partie": r["partie"],
                             "position": int(r["position"]), "slot_id": slot.get("slot_id"),
                             "span_ticks": [t0, t1], "notes_dans_span": cnt,
                             "silence_verifie": cnt == 0})
            if cnt != 0:
                errors.append(f"RESPIRATION_NON_SILENCIEUSE: {r} {cnt} note(s)")
        detail["respirations"] = resp_out
        # Relais par section.
        relais_out = {}
        for section_id, exp in (rspec.get("relais_par_section") or {}).items():
            t0, t1 = _section_span_ticks(by_sec, section_id, ppq)
            counts = {n: sum(1 for nd in notes if nd["start_tick"] < t1 and nd["end_tick"] > t0)
                      for n, notes in tracks.items()}
            relais_out[section_id] = {"span_ticks": [t0, t1], "counts": counts,
                                      "actives_attendues": exp.get("actives") or [],
                                      "tacites_attendues": exp.get("tacites") or []}
            for tr in exp.get("actives") or []:
                if counts.get(tr, 0) <= 0:
                    errors.append(f"RELAI_VOIX_INACTIVE: {section_id} {tr} sans note")
            for tr in exp.get("tacites") or []:
                if counts.get(tr, 0) != 0:
                    errors.append(f"RELAI_VOIX_TACITE_NON_SILENCIEUSE: {section_id} {tr} "
                                  f"{counts.get(tr, 0)} note(s)")
        detail["relais_par_section"] = relais_out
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
def _worker(piece_id: str) -> dict:
    from anamu.composition_product import compose
    spec = _pieces()[piece_id]
    out_dir = TMP / spec["dest"]
    intent = dict(spec["intent"])
    intent.setdefault("schema_version", "1.0")
    report = compose(intent_data=intent, no_llm=True, seed=SEED,
                     out_dir=out_dir, plan_parameters=dict(spec["parameters"]),
                     skip_reanalyse=True, audio_engine="midi")
    return {"piece": piece_id, "status": report.get("status"),
            "error": report.get("error"), "out_dir": str(out_dir)}


def _run_worker(piece_id: str, spec: dict) -> dict:
    out_dir = TMP / spec["dest"]
    shutil.rmtree(out_dir, ignore_errors=True)
    t0 = time.monotonic()
    try:
        proc = subprocess.run(
            [sys.executable, "-u", str(HERE), "--worker", "--piece", piece_id],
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
                "midi_present": (out_dir / "composition.mid").is_file()}
    except subprocess.TimeoutExpired:
        return {"exit_code": None, "worker_ok": False,
                "wall_seconds": round(time.monotonic() - t0, 3),
                "stderr_tail": "timeout", "report": {}, "plan": {},
                "realisation": {}, "rendu": {},
                "midi_present": (out_dir / "composition.mid").is_file()}


# --------------------------------------------------------------------------
# Contre-cas bornés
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
                "refus_palier_nommes": "refused_over_symbolic_limit" in str(exc)
                or "refus" in str(exc).lower()}
    return {"status": "refused_over_symbolic_limit" if refused else "not_refused",
            "motif": (f"symbolic_refused_over_limit: plan de {slots} créneaux > "
                      f"{SYMBOLIC_MAX_SLOTS} créneaux budgétés"),
            "slots": slots, "max_slots": SYMBOLIC_MAX_SLOTS,
            "refus_palier_nommes": bool(refused)}


def _countercase_genre_pop() -> dict:
    from anamu.composition_intent import build_structured_intent
    from anamu.composition_plan import PlanRejected, build_composition_plan
    intent = build_structured_intent(
        style_frame="r52 contre-cas genre sans profil valide",
        form="song", instrumentation=["flute", "piano"],
        duration={"target_seconds": 60, "bars": 16},
        tonality={"tonic": "C", "mode": "major"},
        desired_motifs_traits=["cadence_authentique"], constraints=[],
        acceptance_criteria=["refus nommé si genre non identifiable"])
    try:
        build_composition_plan(intent, None,
                               {"bars_per_section": 4, "genre_r52": "pop"})
        return {"refuse": False, "motif": None}
    except PlanRejected as exc:
        return {"refuse": "style non identifiable" in str(exc),
                "motif": str(exc)[:300]}
    except Exception as exc:
        return {"refuse": False, "motif": f"{type(exc).__name__}: {exc}"}


# --------------------------------------------------------------------------
# Publication / vérification des artefacts commités
# --------------------------------------------------------------------------
def _section_reread(plan: dict, slots: list[dict]) -> list[dict]:
    rates = {r["section_id"]: r for r in generic_rates(plan)["per_section"]}
    by_sec = _slots_by_section(slots)
    out = []
    for section in plan.get("sections") or []:
        sid = section.get("section_id")
        labels = [str(x) for x in section.get("chord_labels") or []]
        obtained = [str(s.get("chord_label")) for s in by_sec.get(str(sid), [])]
        fig = (section.get("figuration") or {}).get("patterns_by_part") or {}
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
            "objectif_melodique": section.get("objectif_melodique"),
            "harmony_rotation": section.get("harmony_rotation"),
            "meter_at_slot": section.get("meter_at_slot"),
            "silences_dates": section.get("silences_dates") or [],
            "roles_ecrits": section.get("roles_ecrits") or {},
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
        "drum_patterns": metrics.get("drum_patterns"),
        "suite_degres": labels,
        "accords_distincts": sorted(set(labels)),
        "nb_accords_distincts": len(set(labels)),
        "patterns_distincts_figuration": sorted(patterns),
        "nb_patterns_distincts": len(patterns),
    }


def _md_cell(value: Any) -> str:
    return str(value).replace("|", "\\|").replace("\n", " ")


def _synthese_md(s: dict) -> str:
    lines = [
        "# R52 — Pièces moderne, film et voix de bout en bout",
        "",
        "Commande unique bornée `timeout 900 python3 "
        "analysis/validation/r52_campaign_moderne_film_voix.py` (workers "
        "séquentiels, timeouts explicites, sorties sous `$TMPDIR` purgées "
        "après copies uniques commitées) : `compose()` sans vocabulary "
        "explicite, Intent structuré `no_llm=True` (aucun réseau), seed 52, "
        "backend audio `midi` (Timidity réel), routage "
        "`genre_r52=moderne_film_voix` (reconnaissance validée r52). "
        "Relecture : `timeout 900 python3 analysis/validation/"
        "r52_campaign_moderne_film_voix.py --verify-only`.",
        "",
        "**Aucune promotion par analogie.** Une pièce n'est `promue` que si "
        "plan (seuil `generic_unproven <= 25 %` du corps entier hors queue "
        "de cadence citée), MIDI type 1 relu à ses signatures/points nommés "
        "et mix Timidity sha-vérifié tiennent ensemble ; sinon tentative "
        "non promue nommée par spécialisation au run-report.",
        "",
    ]
    for pid, p in (s.get("pieces") or {}).items():
        lines.append(f"## `{pid}` — {'promue' if p.get('promue') else 'tentative NON promue'}")
        lines.append("")
        if p.get("ecarts_nommes"):
            lines.append(f"- Écarts nommés : `{p['ecarts_nommes']}`")
        if p.get("run_status") != "proposed":
            lines.append(f"- Run non proposé (`{p.get('run_status')}`, erreur "
                         f"`{p.get('run_error')}`) : aucun artefact promu.")
            lines.append("")
            continue
        m = p.get("metrics") or {}
        g = p.get("generic_unproven") or {}
        lines += [
            f"- Statut run `{p.get('run_status')}`, wall {p.get('wall_seconds')} s ; "
            f"slots {m.get('slots')}, événements {m.get('total_events')} "
            f"(squelette {m.get('skeleton_events')}, figurés {m.get('figured_events')}), "
            f"par partie `{_md_cell(m.get('events_by_part'))}`, onsets distincts "
            f"{m.get('distinct_onsets')}.",
            f"- Suite de degrés : `{m.get('suite_degres')}` ; accords distincts "
            f"({m.get('nb_accords_distincts')}) : `{m.get('accords_distincts')}`.",
            f"- Diversité : patterns de figuration distincts "
            f"({m.get('nb_patterns_distincts')}) `{m.get('patterns_distincts_figuration')}` ; "
            f"patterns d'événements `{_md_cell(m.get('events_by_pattern'))}` ; "
            f"batterie `{_md_cell(m.get('drum_patterns'))}`.",
            f"- Generic_unproven corps hors queue citée : "
            f"**{g.get('generic_body_hors_queue')}/{g.get('body_slots_hors_queue')} "
            f"({g.get('generic_share_hors_queue')})** (seuil ≤ 0.25) ; brut "
            f"{g.get('generic')}/{g.get('slots')} ; par section "
            f"`{_md_cell({r['section_id']: [r['generic_body_positions'], '/', r['body_slots_hors_queue']] for r in g.get('per_section') or []})}`.",
            f"- Temps par étape vs budgets publiés : `{_md_cell(p.get('timings'))}` ; "
            f"dépasseurs nommés : `{p.get('depasseurs_budget_nommes')}`.",
            f"- MIDI relu : type {(p.get('midi_relu') or {}).get('type')}, "
            f"{(p.get('midi_relu') or {}).get('nb_pistes')} pistes, sha256 "
            f"`{(p.get('midi_relu') or {}).get('sha256')}`, signatures piste 0 "
            f"`{p.get('signatures_midi_piste0')}`, détail signatures/solo/synchro/"
            f"tessitures/relais `{_md_cell(p.get('midi_detail'))[:1200]}`.",
            f"- Rendu Timidity : backend `{(p.get('rendu') or {}).get('backend')}`, "
            f"moteur `{(p.get('rendu') or {}).get('moteur')}`, SoundFont sha256 "
            f"`{((p.get('rendu') or {}).get('soundfont') or {}).get('sha256')}` ; "
            f"mix sha256 d'entrée `{(p.get('rendu') or {}).get('mix_sha256_entree_midi')}` "
            f"== MIDI publié ; WAV mix sha256 `{(p.get('rendu') or {}).get('mix_sha256_sortie')}` ; "
            f"stems hashés au run-report : "
            f"`{[(x.get('nom_piste'), x.get('statut')) for x in (p.get('rendu') or {}).get('pistes') or []]}`.",
            "",
            "| Section | Gabarit | Créneaux | Degrés distincts | Génériques (corps) | Cadence | Figuration |",
            "|---|---|---:|---|---|---|---|",
        ]
        for sec in p.get("relecture_sections") or []:
            gr = sec.get("generic_rate") or {}
            lines.append(
                f"| {sec.get('section_id')} | `{sec.get('nom_gabarit')}` | "
                f"{len(sec.get('chord_labels') or [])} | `{sec.get('degres_distincts')}` | "
                f"`{gr.get('generic_body_positions')}` /{gr.get('body_slots_hors_queue')} | "
                f"`{sec.get('evaluation_cadence_at_final')}` | "
                f"`{_md_cell(sec.get('figuration_patterns_by_part'))}` |")
        lines.append("")
    cc = s.get("contre_cas") or {}
    m_cc = cc.get("moteur_absent") or {}
    pal = cc.get("palier_depasse") or {}
    pop = cc.get("genre_pop_refuse") or {}
    lines += [
        "## Contre-cas (aucun repli promu)", "",
        f"- Moteur MIDI absent (PATH vide) : statut `{m_cc.get('status')}`, motif "
        f"`{m_cc.get('motif')}`, aucun WAV = {m_cc.get('aucun_wav')}.",
        f"- Palier dépassé : `{_md_cell(pal)[:400]}`.",
        f"- Genre sans profil valide (`pop`) : refusé = {pop.get('refuse')}, "
        f"motif `{_md_cell(pop.get('motif'))[:300]}`.",
        "", "## Contrôles", "",
    ]
    for ch in s.get("checks") or []:
        lines.append(f"- {'OK' if ch['ok'] else 'ÉCHEC'} `{ch['check']}` "
                     f"{_md_cell(ch['detail'])[:300]}")
    lines += [
        "", "## Limites restantes nommées", "",
        "- Formes et rôles déclarés aux plans, jamais détectés dans une œuvre ; "
        "le profil routé `moderne_film_voix` est déclaré borné (voix chantée/film "
        "sans preuve mesurable au profil, cf. décision du plan) : les mécanismes "
        "propres (solo écrit, synchro nommée, tessitures/respirations/relais) "
        "sont relus au MIDI, pas le « style » promu par analogie.",
        "- Mockup film : pupitre viola non instancié (conflit d'allocation "
        "primaire nommé au run) ; aucun WAV de synthèse numpy présenté comme "
        "conversion MIDI : backend imposé `midi-reel`, sha256 d'entrée du mix "
        "= MIDI committé.",
        "- Stems régénérables : seuls leurs hashes/statuts au run sont publiés "
        "au run-report ; les fichiers committés sont plans, MIDI et mix.",
        "",
        f"Conclusion : `{'PASS' if s.get('ok') else 'FAIL'} "
        f"(échecs nommés : {s.get('failures')})`. JSON machine : `run-report.json`.",
        "",
    ]
    return "\n".join(lines)


def _verify_only() -> int:
    specs = _pieces()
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
    for pid, prec in (published.get("pieces") or {}).items():
        spec = dict(specs[pid])
        # La spec r52 publiée prime pour la relecture (sync/tessitures/dates).
        if prec.get("r52_spec"):
            spec["r52_spec"] = prec["r52_spec"]
        plan = prec["plan"]
        slots = prec["slots"]
        prec_rep = (report.get("pieces") or {}).get(pid) or {}
        plan_errors = _plan_checks(pid, spec, plan)
        check(f"{pid}_plan_r52", not plan_errors, f"errors={plan_errors[:4]}")
        rates = generic_rates(plan)
        stored = prec_rep.get("generic_unproven") or {}
        check(f"{pid}_generic_recalcule",
              stored.get("generic_body_hors_queue") == rates["generic_body_hors_queue"]
              and stored.get("body_slots_hors_queue") == rates["body_slots_hors_queue"],
              f"stocke={stored} recalcule={rates['generic_body_hors_queue']}/{rates['body_slots_hors_queue']}")
        below = (rates["generic_share_hors_queue"] is None
                 or rates["generic_share_hors_queue"] > SEUIL_GENERIQUE)
        if below or prec_rep.get("promue") is False:
            check(f"{pid}_tentative_non_promue_nommee",
                  prec_rep.get("promue") is False and bool(prec_rep.get("ecarts_nommes")),
                  f"promue={prec_rep.get('promue')} ecarts={prec_rep.get('ecarts_nommes')}")
        midi_path = OUT_ROOT / spec["midi_name"]
        wav_path = OUT_ROOT / spec["wav_name"]
        check(f"{pid}_artefacts_presents", midi_path.is_file() and wav_path.is_file(),
              f"midi={midi_path.name}:{midi_path.is_file()} wav={wav_path.name}:{wav_path.is_file()}")
        if not (midi_path.is_file() and wav_path.is_file()):
            continue
        midi_sha = _sha256_file(midi_path)
        wav_sha = _sha256_file(wav_path)
        rendu = prec_rep.get("rendu") or {}
        check(f"{pid}_sha_midi_mix_stems",
              midi_sha == rendu.get("mix_sha256_entree_midi") == (prec_rep.get("midi_relu") or {}).get("sha256")
              and wav_sha == rendu.get("mix_sha256_sortie")
              and bool(rendu.get("pistes"))
              and all(p.get("statut") == "converti" and p.get("sha256") for p in rendu.get("pistes") or []),
              f"midi={midi_sha} entree_mix={rendu.get('mix_sha256_entree_midi')} "
              f"wav={wav_sha} mix_stocke={rendu.get('mix_sha256_sortie')}")
        midi_res = _midi_checks(pid, spec, plan, slots, midi_path)
        check(f"{pid}_midi_type1_relecture", not midi_res["errors"],
              f"errors={midi_res['errors'][:4]} detail={str(midi_res['detail'])[:300]}")
        sections = _section_reread(plan, slots)
        check(f"{pid}_relecture_sections",
              all(s["slots_match_plan"] for s in sections),
              f"match={[s['slots_match_plan'] for s in sections]}")
        if prec_rep.get("promue"):
            check(f"{pid}_promotion_honnete",
                  not plan_errors and not midi_res["errors"] and not below
                  and prec_rep.get("run_status") == "proposed",
                  f"plan={plan_errors[:2]} midi={midi_res['errors'][:2]} generic_below={below}")
    print(json.dumps({"ok": not failures, "failures": failures, "checks": checks},
                     ensure_ascii=False))
    return 0 if not failures else 1


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--keep", action="store_true",
                    help="conserver les sorties sous $TMPDIR/r52-campagne-moderne-film-voix")
    ap.add_argument("--verify-only", action="store_true",
                    help="relire les artefacts commités sans régénérer")
    ap.add_argument("--worker", action="store_true")
    ap.add_argument("--piece", default="moderne")
    args = ap.parse_args()
    if args.worker:
        print(json.dumps({"r52camp": _worker(args.piece)}, ensure_ascii=False), flush=True)
        return 0
    if args.verify_only:
        return _verify_only()

    from anamu.composition_product import (
        SYMBOLIC_BUDGET_SECONDS, SYMBOLIC_MAX_SLOTS, TIME_BUDGETS_VERSION,
        _symbolic_budget, _time_budgets_public)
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

    pieces_out: dict[str, Any] = {}
    published_plans: dict[str, Any] = {}
    specs = _pieces()
    for pid in ("moderne", "film", "voix"):
        spec = specs[pid]
        result = _run_worker(pid, spec)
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
        check(f"{pid}_proposed_dans_budgets", bool(proposed_ok),
              f"status={report.get('status')} sym={sym.get('status')} "
              f"budget={sym.get('budget')} critique={crit.get('status')} "
              f"audio={aud.get('status')} err={report.get('error')} "
              f"stderr={(result.get('stderr_tail') or '')[-300:]}")

        intent_pub = dict(spec["intent"])
        intent_pub.setdefault("schema_version", "1.0")
        piece: dict[str, Any] = {
            "piece": pid, "specialisation": pid,
            "intent": intent_pub, "plan_parameters": spec["parameters"],
            "r52_spec": spec["r52_spec"],
            "seed": SEED, "wall_seconds": result.get("wall_seconds"),
            "run_status": report.get("status"), "run_error": report.get("error"),
            "timings": _timings(report), "promue": False, "ecarts_nommes": [],
        }
        pieces_out[pid] = piece
        if not proposed_ok:
            piece["ecarts_nommes"].append(
                f"{pid} : run non proposé dans les budgets (statut={report.get('status')!r}, "
                f"erreur={report.get('error')!r}) : tentative non promue, aucun artefact promu")
            continue

        slots = realisation.get("slots") or []
        plan_errors = _plan_checks(pid, spec, plan)
        rates = generic_rates(plan)
        sections = _section_reread(plan, slots)
        midi_res = _midi_checks(pid, spec, plan, slots, src / "composition.mid")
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
            ecarts.append(f"{pid} : plan non conforme : {plan_errors[:4]}")
        if midi_res["errors"]:
            ecarts.append(f"{pid} : MIDI non conforme à la relecture : {midi_res['errors'][:4]}")
        if below:
            ecarts.append(
                f"{pid} : generic_unproven corps {rates['generic_body_hors_queue']}/"
                f"{rates['body_slots_hors_queue']} ({rates['generic_share_hors_queue']}) "
                f"> seuil {SEUIL_GENERIQUE} : tentative non promue ({pid})")
        if not timidity_ok:
            ecarts.append(
                f"{pid} : rendu Timidity non vérifié (backend={rendu.get('backend')!r} "
                f"moteur={rendu.get('moteur')!r} sha_entree={mix_row.get('sha256_entree_midi')})")
        if not all(s["slots_match_plan"] for s in sections):
            ecarts.append(f"{pid} : relecture sections : slots != plan sur au moins une section")

        piece.update({
            "generic_unproven": rates,
            "midi_relu": midi_res["midi"],
            "midi_detail": midi_res["detail"],
            "signatures_midi_piste0": midi_res["detail"].get("signatures_piste0"),
            "metrics": _piece_metrics(plan, realisation, sections),
            "relecture_sections": sections,
            "plan_errors_r52": plan_errors,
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
        # Copies uniques commitées (MIDI + mix de chaque pièce).
        published: dict[str, Any] = {}
        for src_name, dst_name in (("composition.mid", spec["midi_name"]),
                                   ("stems/mix.wav", spec["wav_name"])):
            p = src / src_name
            target = OUT_ROOT / dst_name
            if p.is_file():
                shutil.copyfile(p, target)
                published[dst_name] = {"sha256": _sha256_file(target),
                                       "octets": target.stat().st_size}
            else:
                published[dst_name] = None
                ecarts.append(f"{pid} : artefact absent au run : {src_name}")
        piece["artefacts_publies"] = published
        piece["promue"] = not ecarts
        piece["ecarts_nommes"] = ecarts
        check(f"{pid}_wav_commite_est_conversion_midi",
              published.get(spec["midi_name"], {}).get("sha256") == midi_res["midi"]["sha256"]
              and published.get(spec["wav_name"]) is not None
              and mix_row.get("sha256") == (published.get(spec["wav_name"]) or {}).get("sha256"),
              f"midi={published.get(spec['midi_name'])} wav={published.get(spec['wav_name'])}")
        published_plans[pid] = {"intent": intent_pub,
                                "plan_parameters": spec["parameters"],
                                "r52_spec": spec["r52_spec"],
                                "plan": plan, "slots": slots}

    any_midi = TMP / "moderne" / "composition.mid"
    moteur = _countercase_engine_absent(any_midi) if any_midi.is_file() else {
        "status": "non_execute_sans_midi", "motif": None, "aucun_wav": True}
    check("contre_moteur_absent_refus_nomme",
          moteur.get("status") == "echec"
          and str(moteur.get("motif") or "").startswith("moteur_midi_absent:")
          and moteur.get("aucun_wav") is True,
          f"{moteur.get('status')} motif={moteur.get('motif')} aucun_wav={moteur.get('aucun_wav')}")
    palier = _countercase_palier()
    check("contre_palier_depasse_refus_nomme", palier.get("refus_palier_nommes") is True,
          json.dumps(palier, ensure_ascii=False)[:400])
    pop = _countercase_genre_pop()
    check("contre_genre_pop_refus_nomme", pop.get("refuse") is True,
          f"refuse={pop.get('refuse')} motif={pop.get('motif')}")

    synthese: dict[str, Any] = {
        "task": "r52-piece-moderne-film-voix",
        "machine": {"platform": platform.platform(),
                    "python": platform.python_version(), "cpus": os.cpu_count()},
        "commande": "timeout 900 python3 analysis/validation/r52_campaign_moderne_film_voix.py",
        "verification": "timeout 900 python3 analysis/validation/"
                        "r52_campaign_moderne_film_voix.py --verify-only",
        "enveloppe": "workers séquentiels (un run lourd à la fois), threads bornés à 1, "
                     "timeout explicite 300 s par génération, 180 s contre-cas moteur, "
                     "sorties sous $TMPDIR puis copies uniques commitées, seed 52, "
                     "no_llm=True (aucun réseau), backend audio midi (Timidity réel)",
        "budgets_publies": {"version": TIME_BUDGETS_VERSION,
                            "max_slots_prouve": SYMBOLIC_MAX_SLOTS,
                            "paliers": {f"{lo}-{hi}": s for (lo, hi), s in
                                        sorted(SYMBOLIC_BUDGET_SECONDS.items())},
                            "conversion_par_conversion_seconds": CONVERSION_BUDGET_SECONDS,
                            "seuil_generic_unproven_corps": SEUIL_GENERIQUE,
                            "llm": "aucun réseau (no_llm=True, Intent structuré)"},
        "pieces": pieces_out,
        "contre_cas": {"moteur_absent": moteur, "palier_depasse": palier,
                       "genre_pop_refuse": pop},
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
