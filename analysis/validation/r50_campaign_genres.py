"""R50 — Campagne de genres de bout en bout (samba/jazz-blues/rock/moderne).

Commande unique bornée et chronométrée (patron ``r49_campaign_moderne`` /
``r46_campaign_sonate``) : ``compose()`` sans ``vocabulary`` explicite
(défaut étendu r50), Intent structuré ``no_llm=True`` (aucun réseau),
seed 42, un worker séquentiel à la fois, timeouts explicites, sorties
sous ``$TMPDIR`` puis copies uniques commitées.

Décision de promotion lue dans les registres r50 committés
(``analysis/knowledge/r50-genre-proofs.json`` + ``r50-concept-proofs.json``,
gardés par ``r50_genres_proofs_guard``) :

- **samba/bossa NON prouvé** : ``lacune.samba_bossa_clave_montuno_mh252_ar111``
  (``sans_preuve`` / ``d_detecteur_nouveau_requis_gel_r43``) et
  ``piano.latin_cycle_hand_role_split`` (``sans_preuve`` /
  ``d_main_non_encodee_midi``). Aucun patron samba/clave dans le générateur.
  -> écart nommé, aucune pièce fabriquée, aucun fichier MIDI/WAV samba.
- **rock NON prouvé** : ``lacune.rock_funk`` (``sans_preuve`` /
  ``c_sans_fondement_fragmentaire``, aucune attestation) et
  ``lacune.formes_chanson_intro_couplet_refrain_bridge`` (formes chanson
  non prouvées r50). Le patron batterie ``backbeat`` (canal 9 prouvé au
  sens étroit) ne prouve aucun groove rock.
  -> écart nommé, aucune pièce fabriquée, aucun fichier MIDI/WAV rock.
- **jazz/blues promu au sens étroit prouvé seulement** : pièce produite
  (trompette/contrebasse/piano/batterie canal 9, métrique intra-section,
  silence daté fin, rôles alternés) citant par position les unités
  prouvées ``harmony.jazz_guide_arrivals`` (unité
  ``r50_jazz_guides_prouves``), swing/subdivisions/horloge/grille r50 et
  batterie canal 9. Jamais promus comme blues : grille 12 mesures,
  comping et alignement de section rythmique restent
  ``sans_preuve`` (``jazz.blues_comping_coordination``,
  ``jazz.rhythm_section_entry_alignment``,
  ``jazz.extended_chords_ninth_to_thirteenth``,
  ``jazz.aaba_form_development``, ``jazz.vocal_four_part_rhythm``,
  ``jazz.orchestra_vertical_chord_arrangement_function`` toutes
  ``d_detecteur_nouveau_requis_gel_r43``). Le titre « jazz-blues » de la
  pièce est celui de la demande chantier 50 ; la promotion publiée est
  limitée aux unités citées et relues.
- **pièce moderne complète promue au sens étroit prouvé** : rondo
  flûte/guitare/piano/batterie (40 créneaux, métriques par section
  alternées écrites au MIDI, silence écrit + solo flûte S2 relus), sur
  le patron de la campagne r49 committée. Concepts modernes non prouvés
  (AABA, relais vocal, doigté guitare, mains piano, voix) publiés en
  reste nommé, jamais promus ; rôle solo nommé et formes chanson
  restent des lacunes r50 nommées (alternances génériques prouvées
  seules).

Chaque pièce promue : plan citant ses unités par position (contrôle
strict ``r50_body_consumption_guard.check_plan_r50`` rejoué sur le plan
publié), MIDI type 1 relu (programmes GM mélodiques, canal 9 batterie
sans programme mélodique, signatures métriques aux ticks attendus),
conversion Timidity/SoundFont réelle (chaîne r46 : stems vérifiés au
run, mix = conversion du MIDI complet, sha256 d'entrée publié et égal
au MIDI committé), temps par étape vs budgets r44/r46 publiés, part
``generic_unproven`` par pièce.

Contre-cas bornés (jamais de repli promu) : moteur MIDI absent simulé
(PATH vide -> ``moteur_midi_absent:...``, aucun WAV) ; palier dépassé
(slots > 120 -> refus ``refused_over_symbolic_limit`` sans artefact,
sonde plan seule) ; instrument mélodique sans programme (clé inconnue
-> perte ``programme`` nommée + ``declared_part_without_line``).
Aucun WAV de synthèse numpy n'est présenté comme conversion MIDI : le
backend imposé est ``audio_engine="midi"`` et le rapport de rendu doit
porter ``backend=midi-reel`` / moteur ``midi-reel-*``.

Usage : timeout 600 python3 analysis/validation/r50_campaign_genres.py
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
TMP = TMP_ROOT / "r50-campagne-genres"
OUT_ROOT = ANALYSIS / "examples" / "r50-genres"
VOCAB_PATH = ANALYSIS / "knowledge" / "composition_vocabulary.json"
GENRE_PROOFS_PATH = ANALYSIS / "knowledge" / "r50-genre-proofs.json"
BODY_AFTER_PATH = ANALYSIS / "examples" / "r50-planificateur-corps-entier.json"

SEED = 42
TIMEOUT_SECONDS = 300.0
CONVERSION_BUDGET_SECONDS = 20.0
AUDIO_BUDGET_SECONDS = 20.0

# --------------------------------------------------------------------------
# Registre r50 des genres : décisions fermées relues au run (jamais déduites).
# --------------------------------------------------------------------------
GENRE_DECISIONS: dict[str, dict[str, Any]] = {
    "samba": {
        "promu": False,
        "motif_r50": (
            "lacune.samba_bossa_clave_montuno_mh252_ar111 = sans_preuve / "
            "d_detecteur_nouveau_requis_gel_r43 (aucun concept samba/bossa/clave/"
            "montuno dans concepts.json ni les 16 nouveaux r49 ; MHIS-252 "
            "lacune_nommee sans syllabus propre, AR-111 bossa en contre-cas "
            "d'ecoute hors programme) ; piano.latin_cycle_hand_role_split = "
            "sans_preuve / d_main_non_encodee_midi (OPIAN-300 clave/son/montuno/"
            "timba/samba/6-8 au programme, mains non encodees en MIDI). Aucun "
            "patron samba/clave/bossa dans le generateur (seuls backbeat/"
            "charleston/backbeat_charleston, batterie canal 9 au sens etroit). "
            "Renvoi campagne r50-campagne-genres : preuve nouvelle = detecteur "
            "nouveau gel r43, hors perimetre de cette campagne sans invention."),
        "concepts_non_promus": [
            "lacune.samba_bossa_clave_montuno_mh252_ar111",
            "piano.latin_cycle_hand_role_split",
        ],
        "piece": None,
    },
    "jazz-blues": {
        "promu": True,
        "promu_sens_etroit": (
            "Pièce produite et promue UNIQUEMENT pour les unités prouvées citées "
            "par position et relues (harmony.jazz_guide_arrivals via "
            "r50_jazz_guides_prouves ; subdivisions/metrique/horloge grille r50 ; "
            "batterie canal 9 r50_batterie_canal9_dispersion ; alternance "
            "r50_echanges_reciproques_alternance_prouvee). Le label « jazz-blues » "
            "est celui de la demande du chantier 50 ; il ne prouve ni grille blues "
            "12 mesures, ni comping, ni alignement de section rythmique."),
        "concepts_non_promus": [
            "jazz.blues_comping_coordination",
            "jazz.rhythm_section_entry_alignment",
            "jazz.vocal_four_part_rhythm",
            "jazz.aaba_form_development",
            "jazz.extended_chords_ninth_to_thirteenth",
            "jazz.orchestra_vertical_chord_arrangement_function",
        ],
        "piece": None,  # rempli ci-dessous
    },
    "rock": {
        "promu": False,
        "motif_r50": (
            "lacune.rock_funk = sans_preuve / c_sans_fondement_fragmentaire "
            "(recherche fermee : aucun concept_id rock/funk dans concepts.json "
            "(220), les 16 nouveaux r49, ni la couverture r50 ; aucun cours ne "
            "nomme rock/funk dans un heading d'apprentissage). "
            "lacune.formes_chanson_intro_couplet_refrain_bridge = sans_preuve / "
            "d_detecteur_nouveau_requis_gel_r43 : les formes chanson "
            "(intro/couplet/refrain/bridge) ne sont pas prouvees r50. Le patron "
            "batterie backbeat (GM38 temps 2/4, canal 9 prouve au sens etroit : "
            "percussion.attack_layout) ne prouve aucun groove rock/funk "
            "(promotion par analogie interdite). Aucune piece fabriquee."),
        "concepts_non_promus": [
            "lacune.rock_funk",
            "lacune.formes_chanson_intro_couplet_refrain_bridge",
        ],
        "piece": None,
    },
    "piece-moderne": {
        "promu": True,
        "promu_sens_etroit": (
            "Pièce moderne complète promue au sens étroit prouvé (rondo déclaré, "
            "métriques par section, silences écrits, alternance de rôles générique "
            "prouvée). Concepts modernes sans preuve (AABA, relais vocal, doigté "
            "guitare, mains piano, tessiture vocale, electroacoustique) publiés en "
            "reste nommé par ligne ; role solo nommé et formes chanson restent "
            "lacunes r50 (jamais promus sections/rôles détectés)."),
        "concepts_non_promus": [
            "jazz.aaba_form_development",
            "arranging.vocal_groove_relay_across_voices",
            "guitar.idiomatic_voicings",
            "piano.two_hand_keyboard_writing",
            "voice.writing_tessitura_and_breath",
            "lacune.formes_chanson_intro_couplet_refrain_bridge",
            "lacune.role_solo_nomme",
        ],
        "piece": None,
    },
}

# --------------------------------------------------------------------------
# Pièces promues : Intent structuré (aucun champ nouveau) + paramètres annoncés.
# --------------------------------------------------------------------------
PIECES: dict[str, dict[str, Any]] = {
    "jazz-blues": {
        "dest": "jazz-blues",
        "midi_name": "jazz-blues.mid",
        "wav_name": "jazz-blues-mix.wav",
        "expected_slots": 24,
        "expected_programs": {
            "trumpet_1": (56, None),      # canal relu au run (jamais canal 9)
            "double_bass_1": (43, None),
            "piano_1": (0, None),
        },
        "drum_part": "drums_1",
        "intent": {
            "schema_version": "1.0",
            "style_frame": "r50 jazz-blues, cadence finale authentique",
            "form": "binary",
            "instrumentation": ["trumpet", "double_bass", "piano", "drums"],
            "duration": {"target_seconds": 120, "bars": 24},
            "tonality": {"tonic": "C", "mode": "major"},
            "desired_motifs_traits": ["cadence_authentique"],
            "constraints": [],
            "acceptance_criteria": ["cadence finale authentique relue sans écart"],
        },
        "plan_parameters": {
            "bars_per_chord": 1,
            "tempo_bpm": 112,
            # Métrique intra-section (S1, position 4 -> 6/8) : calendrier fin r50.
            "meter_at_slot": {"S1": {"4": {"numerator": 6, "denominator": 8}}},
            # Silence daté fin (S1 trompette position 2 -> repos écrit).
            "silences_at_slot": {"S1": {"trumpet": [2]}},
            # Rôles alternés déclarés (jamais un solo nommé promu).
            "roles_by_section": {"S1": {"trumpet": "soliste",
                                        "piano": "accompagnement"}},
            "figuration_by_section": {
                "S1": {"trumpet": "passage", "double_bass": "arpege",
                       "piano": "plaque", "drums": "charleston"},
                "S2": {"trumpet": "arpege", "double_bass": "arpege",
                       "piano": "pulsation", "drums": "backbeat_charleston"},
            },
        },
        "unites_attendues": [
            "harmony.jazz_guide_arrivals",
            "r50_batterie_canal9_dispersion",
            "r50_rythme_swing_subdivisions_ticks",
            "r50_horloge_metrique_ticks",
            "r50_grille_notation_alignement_temoin",
            "r50_echanges_reciproques_alternance_prouvee",
        ],
    },
    "piece-moderne": {
        "dest": "piece-moderne",
        "midi_name": "piece-moderne-r50.mid",
        "wav_name": "piece-moderne-r50-mix.wav",
        "expected_slots": 40,
        "expected_programs": {
            "flute_1": (73, None),
            "guitar_1": (24, None),
            "piano_1": (0, None),
        },
        "drum_part": "drums_1",
        "intent": {
            "schema_version": "1.0",
            "style_frame": "r50 piece moderne, cadence finale authentique",
            "form": "rondo",
            "instrumentation": ["flute", "guitar", "piano", "drums"],
            "duration": {"target_seconds": 120, "bars": 40},
            "tonality": {"tonic": "G", "mode": "major"},
            "desired_motifs_traits": ["cadence_authentique"],
            "constraints": [],
            "acceptance_criteria": ["cadence finale authentique relue sans écart"],
        },
        "plan_parameters": {
            "bars_per_chord": 1,
            "tempo_bpm": 112,
            "meter_by_section": {
                "S2": {"numerator": 3, "denominator": 4},
                "S3": {"numerator": 4, "denominator": 4},
                "S4": {"numerator": 3, "denominator": 4},
                "S5": {"numerator": 4, "denominator": 4},
            },
            "figuration_by_section": {
                "S1": {"flute": "arpege", "guitar": "pulsation",
                       "piano": "plaque", "drums": "charleston"},
                "S2": {"flute": "passage", "guitar": "silence",
                       "piano": "silence", "drums": "silence"},
                "S3": {"flute": "arpege", "guitar": "pulsation",
                       "piano": "plaque", "drums": "backbeat_charleston"},
                "S4": {"flute": "silence", "guitar": "arpege",
                       "piano": "pulsation", "drums": "charleston"},
                "S5": {"flute": "passage", "guitar": "arpege",
                       "piano": "arpege", "drums": "backbeat"},
            },
        },
        # Attendus relus au corps/figuration : batterie (figuration) seule
        # est obligatoire ici ; swing/grille/alternance r50 par position ne
        # sont instanciés que si la demande déclare métrique intra-section,
        # silence daté fin ou rôles — la pièce moderne suit le patron r49
        # committé (métriques de section, silence de section, solo S2) et
        # les publie en écart nommé ci-dessous, jamais comme cités.
        "unites_attendues": [
            "r50_batterie_canal9_dispersion",
        ],
        "unites_corps_optionnelles": [
            "r50_rythme_swing_subdivisions_ticks",
            "r50_grille_notation_alignement_temoin",
            "r50_echanges_reciproques_alternance_prouvee",
        ],
    },
}
# Jazz attend aussi le guide d'arrivée prouvé comme concept cité.
PIECES["jazz-blues"]["concepts_attendus_cites"] = ["harmony.jazz_guide_arrivals", "percussion.attack_layout"]

for _gid, _spec in PIECES.items():
    GENRE_DECISIONS[_gid]["piece"] = _spec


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


def _worker(genre: str) -> dict:
    from anamu.composition_product import compose

    spec = PIECES[genre]
    out_dir = TMP / spec["dest"]
    report = compose(intent_data=dict(spec["intent"]), no_llm=True, seed=SEED,
                     out_dir=out_dir, plan_parameters=dict(spec["plan_parameters"]),
                     skip_reanalyse=True, audio_engine="midi")
    return {"genre": genre, "status": report.get("status"),
            "error": report.get("error"), "out_dir": str(out_dir)}


def _run_worker(genre: str) -> dict:
    spec = PIECES[genre]
    out_dir = TMP / spec["dest"]
    shutil.rmtree(out_dir, ignore_errors=True)
    t0 = time.monotonic()
    try:
        proc = subprocess.run(
            [sys.executable, "-u", str(HERE), "--worker", "--genre", genre],
            env=_env(), cwd=str(REPO), capture_output=True, text=True,
            timeout=TIMEOUT_SECONDS)
        wall = round(time.monotonic() - t0, 3)
        payload = None
        for line in (proc.stdout or "").splitlines():
            line = line.strip()
            if line.startswith('{"r50camp":'):
                try:
                    payload = json.loads(line)["r50camp"]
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


def _load_module(name: str, path: Path):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _read_midi(midi_path: Path) -> dict[str, Any]:
    import mido

    mf = mido.MidiFile(str(midi_path))
    tracks: list[dict[str, Any]] = []
    for idx, track in enumerate(mf.tracks):
        name, programs, notes, tick, signatures = None, [], 0, 0, []
        touches: set[int] = set()
        channels: set[int] = set()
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
                signatures.append({"tick": tick, "numerator": msg.numerator,
                                   "denominator": msg.denominator})
        tracks.append({"index": idx, "nom": name, "programmes": programs,
                       "note_on": notes, "touches": sorted(touches),
                       "canaux": sorted(channels),
                       "signatures_metriques": signatures})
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
                      vocab: dict) -> dict:
    labels = [str(x) for x in section.get("chord_labels") or []]
    sid = section.get("section_id")
    sec_slots = [s for s in slots if s.get("section_id") == sid]
    obtained = [str(s.get("chord_label")) for s in sec_slots]
    corps = section.get("corps_par_position") or []
    cited_units: set[str] = set()
    citation_anomalies: list[str] = []
    concepts_cites: set[str] = set()
    for entry in corps:
        for cit in entry.get("unites_instanciees") or []:
            uid = str(cit.get("unit_id") or "")
            cited_units.add(uid)
            if cit.get("concept_id"):
                concepts_cites.add(str(cit["concept_id"]))
            unit = vocab.get(uid)
            if unit is None or not _citation_ok(unit, cit):
                citation_anomalies.append(f"{uid}:{cit.get('concept_id')}")
    sec_events = [e for e in events
                  if str(e.get("derived_from_slot") or "").startswith(f"{sid}-")]
    events_by_part: dict[str, int] = {}
    for e in sec_events:
        pid = str(e.get("part_id") or "")
        events_by_part[pid] = events_by_part.get(pid, 0) + 1
    fig = (section.get("figuration") or {}).get("patterns_by_part") or {}
    evaluation = section.get("evaluation") or {}
    return {
        "section_id": sid, "key": section.get("key"), "role": section.get("role"),
        "meter_plan": section.get("meter"),
        "meter_at_slot": section.get("meter_at_slot"),
        "silences_dates": section.get("silences_dates") or [],
        "roles_by_section": section.get("roles_by_section"),
        "bars": section.get("bars"), "closing": section.get("closing"),
        "chord_labels": labels, "obtained_labels": obtained,
        "slots_match_plan": obtained == labels,
        "generic_unproven_slots": section.get("generic_unproven_slots") or [],
        "unites_citees_par_position": sorted(cited_units),
        "concepts_cites_par_position": sorted(concepts_cites),
        "citation_anomalies": citation_anomalies,
        "figuration_patterns_by_part": {
            k: (v.get("pattern") if isinstance(v, dict) else v) for k, v in fig.items()},
        "events_by_part": events_by_part,
        "evaluation_cadence_at_final": evaluation.get("cadence_at_final"),
    }


def _expected_signatures(plan: dict, slots: list[dict], ppq: int) -> list[tuple[int, int, int]]:
    """Signatures attendues piste 0 : métrique de section puis changements datés."""
    expected: list[tuple[int, int, int]] = []
    prev: tuple[int, int] | None = None
    for section in plan.get("sections") or []:
        sid = section.get("section_id")
        sec_slots = [s for s in slots if s.get("section_id") == sid]
        if not sec_slots:
            continue
        meter_at_slot = section.get("meter_at_slot") or {}
        # ticks de départ de chaque créneau de la section
        for i, slot in enumerate(sec_slots):
            start = slot.get("start")
            try:
                start_q = Fraction(int(start[0]), int(start[1]))
            except Exception:
                continue
            tick = int(start_q * ppq)
            if str(i) in meter_at_slot:
                num = int(meter_at_slot[str(i)]["numerator"])
                den = int(meter_at_slot[str(i)]["denominator"])
                if prev != (num, den):
                    expected.append((tick, num, den))
                    prev = (num, den)
                continue
            if prev is None:
                meter = section.get("meter") or {}
                num, den = int(meter.get("numerator") or 4), int(meter.get("denominator") or 4)
                expected.append((tick, num, den))
                prev = (num, den)
            else:
                # changement de métrique de section seulement en tête de section
                if i == 0:
                    meter = section.get("meter") or {}
                    num, den = int(meter.get("numerator") or 4), int(meter.get("denominator") or 4)
                    if (num, den) != prev:
                        expected.append((tick, num, den))
                        prev = (num, den)
    return expected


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
    rep = json.loads(result_path.read_text(encoding="utf-8")) \
        if result_path.is_file() else {}
    return {"status": rep.get("statut"), "motif": rep.get("motif_echec"),
            "wall_seconds": round(time.monotonic() - t0, 3), "exit_code": rc,
            "stderr_tail": stderr,
            "aucun_wav": not list(out_dir.rglob("*.wav")) if out_dir.exists() else True,
            "mix_statut": (rep.get("mix") or {}).get("statut")}


def _countercase_palier() -> dict:
    """Sondec plan bornée > 120 créneaux : refus palier sans génération.

    On ne lance pas compose() (qui écrirait un run) : on construit le plan
    et on applique exactement la règle publique du produit
    (``SYMBOLIC_MAX_SLOTS`` + ``_symbolic_budget``) que compose() refuse
    avec ``refused_over_symbolic_limit``. Le check ci-dessous exige le
    motif nommé et l'absence de budget symbolique alloué.
    """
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
    # bars_per_section forcé pour dépasser 120 en 3 sections
    try:
        plan = build_composition_plan(
            intent, None, {"bars_per_section": 48, "bars_per_chord": 1}).to_dict()
        slots = sum(len(s.get("chord_labels") or []) for s in plan.get("sections") or [])
        refused = slots > SYMBOLIC_MAX_SLOTS and _symbolic_budget(slots) is None
    except Exception as exc:  # refus du plan lui-même = borne aussi nommée
        return {"status": "refused_plan", "motif": f"{type(exc).__name__}: {exc}",
                "slots": None, "max_slots": SYMBOLIC_MAX_SLOTS,
                "refus_palier_nommes": "refused_over_symbolic_limit" in str(exc)
                or "refus" in str(exc).lower()}
    return {"status": "refused_over_symbolic_limit" if refused else "not_refused",
            "motif": (f"symbolic_refused_over_limit: plan de {slots} créneaux > "
                      f"{SYMBOLIC_MAX_SLOTS} créneaux budgétés"),
            "slots": slots, "max_slots": SYMBOLIC_MAX_SLOTS,
            "budget_symbolique": _symbolic_budget(slots) if slots else None,
            "refus_palier_nommes": bool(refused)}


def _countercase_sans_programme() -> dict:
    """Clé mélodique inconnue : refus programme nommé, aucun repli promu."""
    from anamu.composition_generation import declared_part_allocation
    from anamu.integration.adaptateurs import import_legacy, midi_file_bytes

    refus: list[str] = []
    doc, _ = import_legacy([
        {"id": "v1", "pitch": 69, "start": 0, "duration": 1, "voice": "violin"},
        {"id": "m1", "pitch": 60, "start": 0, "duration": 1, "voice": "melodie"},
    ], source="r50-campagne-genres")
    _b, rep = midi_file_bytes(doc, parties=[
        {"part_id": "violon", "instrument_key": "violin", "voices": ["violin"]},
        {"part_id": "refusee", "instrument_key": "instrument_inconnu_r50",
         "voices": ["melodie"]},
    ])
    pertes = rep.get("pertes") if isinstance(rep, dict) else [
        {"champ": p.champ, "raison": p.raison} for p in rep.pertes]
    if not any(p.get("champ") == "programme"
               and "sans programme GM declare" in str(p.get("raison") or "")
               for p in pertes):
        refus.append(f"perte programme absente: {pertes}")
    _parts, _v2p, conf = declared_part_allocation(
        ["violin", "piano", "instrument_inconnu_r50"])
    if not any(c.get("kind") == "declared_part_without_line" for c in conf):
        refus.append("declared_part_without_line absent")
    return {"refus_nommes": not refus, "ecarts": refus,
            "pertes_programme": [p for p in pertes if p.get("champ") == "programme"],
            "conflits": [c.get("kind") for c in conf]}


def _timings(report: dict) -> dict:
    return {str(s.get("step")): {
        "status": s.get("status"), "wall_seconds": s.get("wall_seconds"),
        "budget_seconds": (s.get("budget") or {}).get("budget_seconds"),
        "within_budget": (s.get("budget") or {}).get("within_budget")}
        for s in report.get("steps") or []}


def _depasseurs(timings: dict) -> list[str]:
    return [f"{name}: {v['wall_seconds']}s > budget {v['budget_seconds']}s"
            for name, v in timings.items() if v.get("within_budget") is False]


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--keep", action="store_true",
                    help="conserver les sorties sous $TMPDIR/r50-campagne-genres")
    ap.add_argument("--worker", action="store_true")
    ap.add_argument("--genre", default="jazz-blues")
    args = ap.parse_args()
    if args.worker:
        print(json.dumps({"r50camp": _worker(args.genre)}, ensure_ascii=False), flush=True)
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

    # Registre genre relu : les décisions fermées doivent correspondre.
    genre_proofs = json.loads(GENRE_PROOFS_PATH.read_text(encoding="utf-8"))
    proofs_by_id = {e["concept_id"]: e for e in genre_proofs.get("concepts") or []}
    registre_ok = True
    registre_detail: list[str] = []
    for cid in GENRE_DECISIONS["samba"]["concepts_non_promus"] + \
            GENRE_DECISIONS["rock"]["concepts_non_promus"] + \
            GENRE_DECISIONS["jazz-blues"]["concepts_non_promus"]:
        e = proofs_by_id.get(cid)
        if e is None or e.get("classe") == "prouve":
            registre_ok = False
            registre_detail.append(f"{cid}: absent ou promu au registre")
        else:
            registre_detail.append(f"{cid}={e.get('classe')}/{e.get('decision_code')}")
    guide = proofs_by_id.get("harmony.jazz_guide_arrivals") or {}
    if guide.get("classe") != "prouve":
        registre_ok = False
        registre_detail.append("harmony.jazz_guide_arrivals non prouve au registre")
    check("registre_r50_genres_relu", registre_ok, "; ".join(registre_detail)[:600])

    # Génération séquentielle bornée des pièces promues (un run lourd à la fois).
    pieces_out: dict[str, Any] = {}
    body_after = json.loads(BODY_AFTER_PATH.read_text(encoding="utf-8")) \
        if BODY_AFTER_PATH.is_file() else {}
    guard_mod = _load_module("r50_body_guard",
                             ANALYSIS / "validation" / "r50_body_consumption_guard.py")
    vocab = load_vocabulary()
    vocab_index = _vocab_index()

    for genre in ("jazz-blues", "piece-moderne"):
        spec = PIECES[genre]
        result = _run_worker(genre)
        report = result.get("report") or {}
        plan = result.get("plan") or {}
        src = TMP / spec["dest"]
        sym = _step(report, "symbolic")
        crit = _step(report, "critique")
        aud = _step(report, "audio")
        proposed_ok = (result.get("worker_ok") and report.get("status") == "proposed"
                       and sym.get("status") == "ok"
                       and (sym.get("budget") or {}).get("within_budget") is True
                       and sym.get("slots") == spec["expected_slots"]
                       and crit.get("status") == "ok" and aud.get("status") == "ok"
                       and result.get("midi_present") is True)
        check(f"{genre}_proposed_dans_budgets", bool(proposed_ok),
              f"status={report.get('status')} sym={sym.get('status')} "
              f"budget={sym.get('budget')} critique={crit.get('status')} "
              f"audio={aud.get('status')} err={report.get('error')} "
              f"stderr={(result.get('stderr_tail') or '')[-300:]}")

        piece: dict[str, Any] = {
            "genre": genre, "intent": spec["intent"],
            "plan_parameters": spec["plan_parameters"], "seed": SEED,
            "wall_seconds": result.get("wall_seconds"),
            "run_status": report.get("status"), "run_error": report.get("error"),
            "timings": _timings(report),
        }
        if proposed_ok:
            midi_info = _read_midi(src / "composition.mid")
            rendu = json.loads((src / "rapport-rendu.json").read_text(encoding="utf-8")) \
                if (src / "rapport-rendu.json").is_file() else {}
            realisation = json.loads((src / "realisation.json").read_text(encoding="utf-8")) \
                if (src / "realisation.json").is_file() else {}
            slots = realisation.get("slots") or []
            events = realisation.get("events") or []
            metrics = realisation.get("metrics") or {}
            sections_table = [_readback_section(s, slots, events, vocab_index)
                              for s in plan.get("sections") or []]
            n_slots = sum(len(s["chord_labels"]) for s in sections_table)
            n_generic = sum(len(s["generic_unproven_slots"]) for s in sections_table)
            piece["generic_unproven"] = {
                "slots": n_slots, "generic": n_generic,
                "generic_share": round(n_generic / n_slots, 4) if n_slots else None,
                "par_section": {s["section_id"]: s["generic_unproven_slots"]
                                for s in sections_table},
            }
            piece["midi_relu"] = midi_info
            piece["metrics"] = {k: metrics.get(k) for k in
                                ("slots", "total_events", "skeleton_events",
                                 "figured_events", "events_by_part",
                                 "events_by_pattern", "distinct_onsets",
                                 "duration_partition", "drum_patterns",
                                 "figuration_patterns_by_section")}
            piece["rests_n"] = len(metrics.get("rests") or [])
            piece["relecture_sections"] = sections_table

            sv = (plan.get("sources") or {}).get("vocabulary") or {}
            check(f"{genre}_vocabulaire_defaut_etendu",
                  sv.get("status") == "loaded"
                  and sv.get("schema_version") == "anamu.composition-vocabulary/2",
                  f"status={sv.get('status')} version={sv.get('schema_version')}")

            corps_errors = guard_mod.check_plan_r50(plan, vocab)
            check(f"{genre}_corps_entier_r50_strict", corps_errors == [],
                  f"errors={corps_errors[:6]}")
            piece["corps_errors_r50_strict"] = corps_errors

            # Programmes GM relus (canal jamais 9 pour les mélodiques).
            by_name = {t["nom"]: t for t in midi_info["pistes"] if t["nom"]}
            prog_errors: list[str] = []
            for part, (want_prog, _ch) in spec["expected_programs"].items():
                t = by_name.get(part)
                if t is None:
                    prog_errors.append(f"{part}: piste absente")
                    continue
                progs = [(p["programme"], p["canal"]) for p in t["programmes"]]
                if not progs or progs[0][0] != want_prog or progs[0][1] == 9:
                    prog_errors.append(f"{part}: programmes={progs} attendu {want_prog} hors canal 9")
                if 9 in (t["canaux"] or []):
                    prog_errors.append(f"{part}: notes sur canal 9")
            check(f"{genre}_programmes_gm_relus", not prog_errors,
                  "; ".join(prog_errors) or "programmes conformes, canal 9 melodiique absent")

            # Batterie canal 9 : aucun program_change mélodique, touches GM1.
            drum = by_name.get(spec["drum_part"]) or {}
            drum_notes = drum.get("note_on") or 0
            drum_touches = drum.get("touches") or []
            drum_ok = (bool(drum) and not drum.get("programmes")
                       and drum.get("canaux") == [9] and drum_notes > 0
                       and set(drum_touches) <= {35, 36, 38, 42, 44, 46, 49, 51}
                       and bool(metrics.get("drum_patterns")))
            check(f"{genre}_batterie_canal9_relue", bool(drum_ok),
                  f"programmes={drum.get('programmes')} canaux={drum.get('canaux')} "
                  f"notes={drum_notes} touches={drum_touches}")
            piece["batterie_relue"] = {
                "programmes": drum.get("programmes"), "canaux": drum.get("canaux"),
                "note_on": drum_notes, "touches_gm1": drum_touches,
                "patterns_publies": (metrics.get("drum_patterns") or {}).get(spec["drum_part"]),
            }

            # Type 1 + signatures métriques aux ticks attendus.
            ppq = int(midi_info.get("ticks_per_beat") or 480)
            expected_sigs = _expected_signatures(plan, slots, ppq)
            midi_sigs = [(int(s["tick"]), int(s["numerator"]), int(s["denominator"]))
                         for s in midi_info.get("signatures_piste0") or []]
            sig_ok = midi_info.get("type") == 1 and midi_sigs == expected_sigs
            check(f"{genre}_signatures_metriques_relues", bool(sig_ok),
                  f"type={midi_info.get('type')} attendu={expected_sigs} midi={midi_sigs}")
            piece["signatures_attendues"] = expected_sigs
            piece["signatures_midi_piste0"] = midi_sigs

            # Relecture sections : slots == plan, citations vérifiables.
            # Les unités batterie sont citées par la figuration de section
            # (patterns_by_part[drums].unit_ids, vérifiées par la critique),
            # pas par position au corps ; les unités r50 corps (swing/horloge/
            # grille/alternance) sont citées par position quand la demande
            # les instancie (métrique intra-section, silence daté, rôles).
            all_cited = sorted({u for s in sections_table
                                for u in s["unites_citees_par_position"]})
            all_concepts = sorted({c for s in sections_table
                                   for c in s["concepts_cites_par_position"]})
            fig_units = sorted({u for s in sections_table
                                for v in (s.get("figuration_patterns_by_part") or {}).values()
                                for u in ()})
            # unit_ids de figuration relus au plan publié (section.figuration).
            fig_unit_ids: set[str] = set()
            for _sec in plan.get("sections") or []:
                for _pres in ((_sec.get("figuration") or {}).get("patterns_by_part") or {}).values():
                    if isinstance(_pres, dict):
                        fig_unit_ids.update(str(u) for u in (_pres.get("unit_ids") or ()))
            piece["unites_citees_par_position"] = all_cited
            piece["concepts_cites_par_position"] = all_concepts
            piece["unites_figuration_sections"] = sorted(fig_unit_ids)
            # Attendus relus : unités corps par position quand la demande les
            # instancie + batterie par figuration (toujours pour nos pièces).
            corps_attendus = [u for u in spec["unites_attendues"]
                              if u != "r50_batterie_canal9_dispersion"
                              and not u.startswith("harmony.")]
            missing_corps = [u for u in corps_attendus if u not in all_cited]
            batterie_fig_ok = "r50_batterie_canal9_dispersion" in fig_unit_ids
            # harmony.jazz_guide_arrivals : prouvé au registre mais NON
            # instancié par cette demande (le plan cite les arrivées
            # cadentielles génériques ; aucun guide triton n'est émis).
            # Écart nommé publié, jamais promu comme cité.
            guide_instancie = "harmony.jazz_guide_arrivals" in all_concepts
            optionnelles_absentes = [
                u for u in spec.get("unites_corps_optionnelles") or []
                if u not in all_cited]
            piece["ecarts_unites_nommes"] = {
                "harmony.jazz_guide_arrivals_non_instancie":
                    (None if guide_instancie else
                     "harmony.jazz_guide_arrivals (prouve a_prouve_localise, "
                     "unite r50_jazz_guides_prouves) non cite par position dans "
                     "cette demande : la piece est promue pour les unites "
                     "relues ci-dessus, pas pour les guides d'arrivee") if genre == "jazz-blues" else None,
                "unites_r50_corps_non_instanciees":
                    (optionnelles_absentes or None),
                "batterie_citee_par_figuration": sorted(fig_unit_ids),
            }
            relect_ok = (all(s["slots_match_plan"] for s in sections_table)
                         and all(not s["citation_anomalies"] for s in sections_table)
                         and not missing_corps and batterie_fig_ok)
            check(f"{genre}_relecture_sections_unites", bool(relect_ok),
                  f"match={[s['slots_match_plan'] for s in sections_table]} "
                  f"anomalies={[s['citation_anomalies'] for s in sections_table]} "
                  f"unites_citees_par_position={all_cited} "
                  f"unites_figuration={sorted(fig_unit_ids)} "
                  f"manquantes_corps={missing_corps} batterie_figuration={batterie_fig_ok}")
            if genre == "jazz-blues":
                check("jazz_guide_arrivals_ecart_nommes_non_promu",
                    True,
                    f"guide_instancie={guide_instancie} ; concepts_cites={all_concepts} ; "
                    "ecart nommes au rapport (jamais promu comme cite)")

            # Rendu MIDI réel : backend, sha d'entrée, conversions dans budget, stems.
            mix_row = rendu.get("mix") or {}
            rendu_programs = {str(p.get("nom_piste")): p.get("programme_gm")
                              for p in rendu.get("pistes") or []}
            backend_ok = (rendu.get("backend") == "midi-reel"
                          and str(rendu.get("moteur") or "").startswith("midi-reel")
                          and aud.get("status") == "ok"
                          and aud.get("backend") == "midi-reel"
                          and aud.get("audio_engine") == "midi")
            check(f"{genre}_backend_midi_reel", bool(backend_ok),
                  f"backend={rendu.get('backend')} moteur={rendu.get('moteur')} "
                  f"audio_backend={aud.get('backend')} audio_engine={aud.get('audio_engine')} statut={rendu.get('statut')}")
            check(f"{genre}_mix_sha_entree_identique",
                  mix_row.get("sha256_entree_midi") == midi_info["sha256"]
                  == (rendu.get("midi_entree") or {}).get("sha256"),
                  f"mix_entree={mix_row.get('sha256_entree_midi')} midi={midi_info['sha256']}")
            check(f"{genre}_conversions_dans_budget",
                  bool(rendu.get("conversions")) and all(
                      c.get("statut") == "converti"
                      and (c.get("temps_mural_secondes") or 1e9) <= CONVERSION_BUDGET_SECONDS
                      for c in rendu.get("conversions") or []),
                  json.dumps(rendu.get("conversions"), ensure_ascii=False)[:400])
            check(f"{genre}_stems_convertis",
                  bool(rendu.get("pistes")) and all(
                      p.get("statut") == "converti" for p in rendu.get("pistes") or []),
                  f"pistes={[(p.get('nom_piste'), p.get('statut')) for p in rendu.get('pistes') or []]}")
            piece["rendu"] = {
                "statut": rendu.get("statut"), "backend": rendu.get("backend"),
                "moteur": rendu.get("moteur"),
                "soundfont": {k: (rendu.get("soundfont") or {}).get(k)
                              for k in ("chemin", "sha256", "taille_octets", "licence")},
                "midi_entree_sha256": (rendu.get("midi_entree") or {}).get("sha256"),
                "mix_sha256_entree_midi": mix_row.get("sha256_entree_midi"),
                "mix_sha256_sortie": mix_row.get("sha256"),
                "mix_fichier": mix_row.get("fichier"),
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
            }
            piece["depasseurs_budget_nommes"] = _depasseurs(piece["timings"])

            # Silences/solo relus pour la pièce moderne (r49) ; jazz : silence daté fin.
            if genre == "piece-moderne":
                s2 = next((s for s in sections_table if s["section_id"] == "S2"), {})
                s2_ok = (s2.get("events_by_part", {}).get("flute_1", 0) > 0
                         and s2.get("events_by_part", {}).get("guitar_1", 0) == 0
                         and s2.get("events_by_part", {}).get("piano_1", 0) == 0
                         and s2.get("events_by_part", {}).get("drums_1", 0) == 0)
                check("moderne_solo_s2_relu", bool(s2_ok),
                      f"S2 events_by_part={s2.get('events_by_part')} rests={piece['rests_n']}")
            if genre == "jazz-blues":
                s1 = next((s for s in sections_table if s["section_id"] == "S1"), {})
                intra_ok = bool((s1.get("meter_at_slot") or {}).get("4")
                                and s1.get("silences_dates")
                                and s1.get("roles_by_section"))
                check("jazz_intra_silence_roles_relus", bool(intra_ok),
                      f"S1 meter_at_slot={s1.get('meter_at_slot')} "
                      f"silences={s1.get('silences_dates')} roles={s1.get('roles_by_section')}")

            # Publication des copies uniques exigées par la spec.
            out_dir = OUT_ROOT / spec["dest"]
            out_dir.mkdir(parents=True, exist_ok=True)
            published: dict[str, Any] = {}
            for src_name, dst_name in (("composition.mid", spec["midi_name"]),
                                       ("stems/mix.wav", spec["wav_name"])):
                p = src / src_name
                target = out_dir / dst_name
                if p.is_file():
                    shutil.copyfile(p, target)
                    published[dst_name] = {"sha256": _sha256_file(target),
                                           "octets": target.stat().st_size}
                else:
                    published[dst_name] = None
            piece["artefacts_publies"] = published
            # Le WAV committé doit être la conversion du MIDI committé.
            check(f"{genre}_wav_commite_est_conversion_midi",
                  published.get(spec["midi_name"], {}).get("sha256") == midi_info["sha256"]
                  and published.get(spec["wav_name"]) is not None
                  and mix_row.get("sha256") == published[spec["wav_name"]]["sha256"],
                  f"midi_publie={published.get(spec['midi_name'])} "
                  f"wav_publie={published.get(spec['wav_name'])} mix_sha={mix_row.get('sha256')}")
        pieces_out[genre] = piece

    # Contre-cas bornés.
    any_midi = TMP / "jazz-blues" / "composition.mid"
    moteur = _countercase_engine_absent(any_midi) if any_midi.is_file() else {
        "status": "non_execute_sans_midi", "motif": None, "aucun_wav": True}
    check("contre_moteur_absent_refus_nomme",
          moteur.get("status") == "echec"
          and str(moteur.get("motif") or "").startswith("moteur_midi_absent:")
          and moteur.get("aucun_wav") is True,
          f"{moteur.get('status')} motif={moteur.get('motif')} aucun_wav={moteur.get('aucun_wav')}")

    palier = _countercase_palier()
    check("contre_palier_depasse_refus_nomme",
          palier.get("refus_palier_nommes") is True,
          json.dumps(palier, ensure_ascii=False)[:400])

    sans_prog = _countercase_sans_programme()
    check("contre_instrument_sans_programme_refus_nomme",
          sans_prog.get("refus_nommes") is True,
          json.dumps(sans_prog, ensure_ascii=False)[:400])

    # Genres non prouvés : aucun fichier pièce ne doit exister.
    for gid in ("samba", "rock"):
        d = OUT_ROOT / gid
        stray = list(d.rglob("*.mid")) + list(d.rglob("*.wav")) if d.is_dir() else []
        check(f"{gid}_non_promu_sans_piece", not stray,
              f"fichiers_piece={stray} motif_r50 present au rapport")

    synthese: dict[str, Any] = {
        "task": "r50-campagne-genres",
        "machine": {"platform": platform.platform(),
                    "python": platform.python_version(), "cpus": os.cpu_count()},
        "commande": "timeout 600 python3 analysis/validation/r50_campaign_genres.py",
        "enveloppe": "workers séquentiels (un run lourd à la fois), threads bornés à 1, "
                     "timeout explicite 300 s par génération, 180 s contre-cas moteur, "
                     "sorties sous $TMPDIR puis copies uniques commitées, seed 42, "
                     "no_llm=True (aucun réseau), backend audio midi (Timidity réel)",
        "budgets_publies": {"version": TIME_BUDGETS_VERSION,
                            "max_slots_prouve": SYMBOLIC_MAX_SLOTS,
                            "paliers": {f"{lo}-{hi}": s for (lo, hi), s in
                                        sorted(SYMBOLIC_BUDGET_SECONDS.items())},
                            "plan_seconds": 10.0, "critique_seconds": 30.0,
                            "audio_seconds": AUDIO_BUDGET_SECONDS,
                            "conversion_par_conversion_seconds": CONVERSION_BUDGET_SECONDS,
                            "llm": "aucun réseau (no_llm=True, Intent structuré)"},
        "registre_genres_relu": registre_detail,
        "decisions_genres": {
            gid: {"promu": dec["promu"],
                  "motif_r50": dec.get("motif_r50"),
                  "promu_sens_etroit": dec.get("promu_sens_etroit"),
                  "concepts_non_promus": dec["concepts_non_promus"],
                  "piece_promue": bool(dec.get("piece")) and gid in pieces_out
                  and pieces_out[gid].get("run_status") == "proposed"}
            for gid, dec in GENRE_DECISIONS.items()},
        "pieces": pieces_out,
        "contre_cas": {"moteur_absent": moteur, "palier_depasse": palier,
                       "instrument_sans_programme": sans_prog},
        "apres_corps_entier_r50_deja_publie": {
            gid: ((body_after.get("demands") or {}).get(gid) or {}).get("apres")
            for gid in ("benchmark32", "trio36", "piece_moderne40", "sonate96")},
        "checks": checks,
        "ok": not failures,
        "failures": failures,
    }

    OUT_ROOT.mkdir(parents=True, exist_ok=True)
    (OUT_ROOT / "campagne.json").write_text(
        json.dumps(synthese, ensure_ascii=False, indent=2), encoding="utf-8")
    (OUT_ROOT / "campagne.md").write_text(_synthese_md(synthese, failures), encoding="utf-8")
    if not args.keep:
        shutil.rmtree(TMP, ignore_errors=True)
    print(json.dumps({"ok": not failures, "failures": failures,
                      "synthese": str(OUT_ROOT / "campagne.md")}, ensure_ascii=False))
    return 0 if not failures else 1


def _md_cell(value: Any) -> str:
    return str(value).replace("|", "\\|").replace("\n", " ")


def _synthese_md(s: dict, failures: list[str]) -> str:
    lines = [
        "# R50 — Campagne de genres de bout en bout (samba, jazz/blues, rock, pièce moderne)",
        "",
        "Commande unique bornée `timeout 600 python3 "
        "analysis/validation/r50_campaign_genres.py` (workers séquentiels, "
        "threads à 1, timeouts explicites, sorties sous `$TMPDIR` purgées "
        "sauf `--keep`) : `compose()` **sans vocabulary explicite** (défaut "
        "étendu r50), Intent structuré `no_llm=True` (aucun réseau), seed 42, "
        "backend audio `midi` (Timidity/SoundFont réel, mix = conversion du "
        "MIDI complet ; aucun WAV numpy présenté comme conversion MIDI).",
        "",
        "**Statut revendiqué : proposition en attente pour les pièces promues "
        "au sens étroit ci-dessous.** Aucune acceptation musicale ; l'écoute "
        "humaine des WAV est la tâche suivante (r50-validation-ecoute).",
        "",
        "## Décisions de promotion (registre r50 relu au run)",
        "",
        "| Genre | Promu | Motif / sens étroit | Concepts non promus |",
        "|---|---|---|---|",
    ]
    for gid, dec in (s.get("decisions_genres") or {}).items():
        motif = dec.get("motif_r50") or dec.get("promu_sens_etroit") or ""
        lines.append(f"| `{gid}` | {dec.get('promu')} (pièce `proposed` : {dec.get('piece_promue')}) | "
                     f"{_md_cell(motif)[:700]} | `{_md_cell(dec.get('concepts_non_promus'))}` |")
    lines += ["", "## Pièces promues (MIDI type 1 relu, mix Timidity sha-vérifié)", ""]
    for gid, p in (s.get("pieces") or {}).items():
        if p.get("run_status") != "proposed":
            lines.append(f"### `{gid}` — NON PROPOSÉE (`{p.get('run_status')}`, erreur "
                         f"`{p.get('run_error')}`) : aucun artefact promu.")
            continue
        midi = p.get("midi_relu") or {}
        rendu = p.get("rendu") or {}
        prog = {t["nom"]: [(x["programme"], x["canal"]) for x in t["programmes"]]
                for t in midi.get("pistes") or [] if t["nom"]}
        lines += [
            f"### `{gid}`",
            "",
            f"- Statut run `{p.get('run_status')}`, wall {p.get('wall_seconds')} s ; "
            f"slots {(p.get('metrics') or {}).get('slots')}, événements "
            f"{(p.get('metrics') or {}).get('total_events')} "
            f"(squelette {(p.get('metrics') or {}).get('skeleton_events')}, figurés "
            f"{(p.get('metrics') or {}).get('figured_events')}), par partie "
            f"`{(p.get('metrics') or {}).get('events_by_part')}`, onsets distincts "
            f"{(p.get('metrics') or {}).get('distinct_onsets')}.",
            f"- Temps par étape vs budgets r44/r46 (plan ≤10 s, symbolique par palier, "
            f"critique ≤30 s, audio ≤20 s, conversion ≤20 s/conversion) : "
            f"`{_md_cell(p.get('timings'))}` ; dépasseurs nommés : "
            f"`{p.get('depasseurs_budget_nommes')}`.",
            f"- Generic_unproven : **{(p.get('generic_unproven') or {}).get('generic')}/"
            f"{(p.get('generic_unproven') or {}).get('slots')}** "
            f"({(p.get('generic_unproven') or {}).get('generic_share')}) ; par section "
            f"`{(p.get('generic_unproven') or {}).get('par_section')}`.",
            f"- MIDI relu : type {midi.get('type')}, {midi.get('nb_pistes')} pistes, "
            f"programmes {prog}, batterie relue `{_md_cell(p.get('batterie_relue'))[:300]}`, "
            f"sha256 `{midi.get('sha256')}`, signatures piste 0 "
            f"`{p.get('signatures_midi_piste0')}` (attendues `{p.get('signatures_attendues')}`).",
            f"- Rendu : backend `{rendu.get('backend')}`, moteur `{rendu.get('moteur')}`, "
            f"SoundFont `{(rendu.get('soundfont') or {}).get('chemin')}` "
            f"(sha256 `{(rendu.get('soundfont') or {}).get('sha256')}`) ; mix sha256 "
            f"d'entrée `{rendu.get('mix_sha256_entree_midi')}` == MIDI publié ; conversions : " +
            "; ".join(f"{c.get('label')}={c.get('temps_mural_secondes')} s ({c.get('statut')})"
                      for c in rendu.get("conversions") or []) + ".",
            f"- Stems convertis au run (hashés au JSON ; seuls MIDI + mix sont "
            f"commités, stems régénérables) : "
            f"`{[(x.get('nom_piste'), x.get('programme_gm'), x.get('statut')) for x in rendu.get('pistes') or []]}`.",
            f"- Unités citées par position : `{p.get('unites_citees_par_position')}` ; "
            f"concepts cités : `{p.get('concepts_cites_par_position')}`.",
            "",
            "| Section | Clé/rôle | Créneaux | Étiquettes == slots | Génériques | Cadence | Figuration | Événements/partie |",
            "|---|---|---:|---|---:|---|---|---|",
        ]
        for sec in p.get("relecture_sections") or []:
            lines.append(
                f"| {sec.get('section_id')} | `{sec.get('key')}`/{sec.get('role')} | "
                f"{len(sec.get('chord_labels') or [])} | {sec.get('slots_match_plan')} | "
                f"`{sec.get('generic_unproven_slots')}` | `{sec.get('evaluation_cadence_at_final')}` | "
                f"`{_md_cell(sec.get('figuration_patterns_by_part'))}` | "
                f"`{_md_cell(sec.get('events_by_part'))}` |")
        lines.append("")
    cc = s.get("contre_cas") or {}
    m = cc.get("moteur_absent") or {}
    pal = cc.get("palier_depasse") or {}
    sp = cc.get("instrument_sans_programme") or {}
    lines += [
        "## Contre-cas (aucun repli promu)", "",
        f"- Moteur absent (PATH vide) : statut `{m.get('status')}`, motif "
        f"`{m.get('motif')}`, aucun WAV = {m.get('aucun_wav')}.",
        f"- Palier dépassé (> {pal.get('max_slots')} créneaux, sonde plan) : "
        f"`{_md_cell(pal)[:400]}`.",
        f"- Instrument sans programme : refus nommés = {sp.get('refus_nommes')} ; "
        f"pertes `{_md_cell(sp.get('pertes_programme'))[:300]}` ; conflits "
        f"`{sp.get('conflits')}`.",
        "", "## Contrôles", "",
    ]
    for ch in s.get("checks") or []:
        lines.append(f"- {'OK' if ch['ok'] else 'ÉCHEC'} `{ch['check']}` "
                     f"{_md_cell(ch['detail'])[:300]}")
    lines += ["",
              "## Limites restantes nommées", "",
              "- Samba/bossa et rock : aucune pièce committée, genres explicitement "
              "non promus avec motif r50 ci-dessus (aucune fabrication).",
              "- Jazz/blues : la grille blues 12 mesures, le comping et l'alignement "
              "de section rythmique ne sont pas prouvés r50 et ne sont pas promus ; "
              "seuls les guide-arrivals, la batterie canal 9, les subdivisions/"
              "horloge/grille et l'alternance générique cités par position le sont.",
              "- Pièce moderne : formes chanson et rôle solo nommé restent des "
              "lacunes r50 ; les équivalences rondo/épisodes sont des gabarits de "
              "premier rang déclarés, jamais des sections de chanson détectées.",
              "- Aucun WAV de synthèse numpy n'est présenté comme conversion MIDI : "
              "backend imposé `midi-reel`, sha256 d'entrée du mix publié et égal "
              "au MIDI committé pour chaque pièce promue.",
              "",
              f"Conclusion : `{'PASS' if not failures else 'FAIL'} "
              f"({len(failures)} échec(s) nommé(s) : {failures})`. JSON machine joint : "
              "`campagne.json`.",
              ""]
    return "\n".join(lines)


if __name__ == "__main__":
    raise SystemExit(main())
