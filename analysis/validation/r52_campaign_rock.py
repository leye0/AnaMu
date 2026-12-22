"""R52 — Pièce rock/funk reconnue (profil validé d'abord, Timidity sha-vérifié).

Commande unique bornée et chronométrée (patron ``r51_campaign_rock``) :
``compose()`` routé par le paramètre ``genre_r52`` validé (profil
``rock_funk`` / concept ``style.profil_rock_funk`` / unité prouvée
``r52_backbeat_kit_rock_mesure`` — ``r52_engine_probe``) ; aucun autre nom de
genre n'est routable (« style non identifiable »). Intent structuré
``no_llm=True`` (aucun réseau), seed 52, un run lourd séquentiel à la fois,
timeouts explicites par étape, sorties sous ``$TMPDIR`` puis copies uniques
committées dans ``analysis/examples/r52-rock/``.

Pièce : riff cellule répétée à l'identique (S1) puis variée nommément
(augmentation S2, transposition S3, fragmentation S5) aux positions exactes
publiées, couvrant 16/20 mesures (≥80 % — S4 bridge = arpège guitare
idiomatique CM-225, durée relue au MIDI) ; batterie complète du profil routé
(rock_intro/couplet/refrain/bridge, 36/38/42/46, canal 9 — les patrons sont
fournis par le profil, aucune figuration drums explicite) ; basse pontée
ostinato/octaves liée au riff (racine commune par mesure, onsets publiés,
alignement mesuré) ; gabarit chanson déclaré S1..S5
(intro/couplet/refrain/bridge/refrain), silence daté d'introduction (basse,
S1 position 0). Sources nommées au plan : MLAN-335, MHIS-322, MLAN-233,
CM-225 ; corpus pop rock = témoins de formes en lecture seule (étude de
style r52, jamais recopiés).

Mode mixolydien (E) : évaluation modale ``tonal.modal`` (même chemin produit
que r51 pour riff+basse en octaves).

Promu seulement si les seuils relus dans le MIDI committé type 1 tiennent :
riff ≥80 % mesures aux positions publiées avec variantes nommées retrouvées,
batterie 36/38/42-46 distinctes canal 9, basse liée publiée, idiomatisme
guitare arpège relu avec durées, ``generic_unproven`` corps ≤0,25, et mix
Timidity sha256 d'entrée = MIDI committé. Sinon tentative NON promue à écart
nommé au run-report — jamais un backbeat renommé promu rock (contre-cas
``r52_batterie_une_seule_touche`` rejoué ci-dessous).

Modes :
- (défaut) génération complète bornée puis publication des copies uniques ;
- ``--verify-only`` : relecture bornée des artefacts committés (aucun run
  lourd), code 0 ssi tous les contrôles passent et les seuils sont atteints
  (ou, en échec de seuil nommé au run-report, la tentative reste non promue).
"""
from __future__ import annotations

import argparse
import hashlib
import io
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
TMP = TMP_ROOT / "r52-campagne-rock"
OUT_ROOT = ANALYSIS / "examples" / "r52-rock"
OUT_MIDI = OUT_ROOT / "rock.mid"
OUT_WAV = OUT_ROOT / "rock-mix.wav"
OUT_XML = OUT_ROOT / "rock.musicxml"
OUT_PLAN = OUT_ROOT / "plan.json"
OUT_REPORT = OUT_ROOT / "run-report.json"
OUT_MD = OUT_ROOT / "campagne.md"

SEED = 52
TIMEOUT_SECONDS = 300.0
CONVERSION_BUDGET_SECONDS = 20.0
AUDIO_BUDGET_SECONDS = 20.0
SINGLE_TOUCH_RED = "r52_batterie_une_seule_touche"

INTENT = {
    "schema_version": "1.0",
    "style_frame": "r52 rock mixolydien profil rock_funk, riff varie, batterie complete, basse pontee, chanson",
    "form": "song",
    "instrumentation": ["guitar", "double_bass", "drums"],
    "duration": {"target_seconds": 60, "bars": 20},
    "tonality": {"tonic": "E", "mode": "mixolydian"},
    "desired_motifs_traits": [],
    "constraints": [],
    "acceptance_criteria": [
        "riff repete identique puis varie (transposition/augmentation/fragmentation) >=80% des mesures aux positions publiees",
        "batterie complete 36/38/42-46 relue canal 9 dans le MIDI type 1, patrons du profil rock_funk route",
        "basse pontee en octaves liee au riff (racine commune, hauteurs/onsets publies, alignement mesure)",
        "guitare idiomatique CM-225 nommee relue avec durees (arpege S4) ; structure chanson nommee au plan relue par section",
        "generic_unproven corps <=0.25 sinon tentative non promue nommee",
        "mix Timidity sha d'entree = MIDI committé, MusicXML exporte copie, densites par section publiees",
    ],
}
PLAN_PARAMETERS = {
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
EXPECTED_DRUM_PATTERN = {"S1": "rock_intro", "S2": "rock_couplet",
                         "S3": "rock_refrain", "S4": "rock_bridge",
                         "S5": "rock_refrain"}
EXPECTED_PROGRAMS = {"guitar_1": 24, "double_bass_1": 43}
EXPECTED_KEYS = ["intro", "couplet", "refrain", "bridge", "refrain"]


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


def _frac(value) -> Fraction | None:
    if isinstance(value, (list, tuple)) and len(value) == 2:
        return Fraction(int(value[0]), int(value[1]))
    if isinstance(value, int):
        return Fraction(value)
    return None


def _worker() -> dict:
    from anamu.composition_product import compose

    out_dir = TMP / "rock"
    report = compose(intent_data=dict(INTENT), no_llm=True, seed=SEED,
                     out_dir=out_dir,
                     plan_parameters=json.loads(json.dumps(PLAN_PARAMETERS)),
                     skip_reanalyse=True, audio_engine="midi")
    return {"status": report.get("status"), "error": report.get("error"),
            "out_dir": str(out_dir)}


def _run_worker() -> dict:
    shutil.rmtree(TMP, ignore_errors=True)
    TMP.mkdir(parents=True, exist_ok=True)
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
        src = TMP / "rock"
        def _load(name):
            p = src / name
            return json.loads(p.read_text(encoding="utf-8")) if p.is_file() else {}
        return {"exit_code": proc.returncode, "worker_ok": payload is not None,
                "wall_seconds": wall, "stderr_tail": (proc.stderr or "")[-800:],
                "payload": payload or {},
                "report": _load("run-report.json"), "plan": _load("plan.json"),
                "realisation": _load("realisation.json"),
                "rendu": _load("rapport-rendu.json"),
                "midi_present": (src / "composition.mid").is_file(),
                "wav_present": (src / "stems" / "mix.wav").is_file()}
    except subprocess.TimeoutExpired:
        return {"exit_code": None, "worker_ok": False,
                "wall_seconds": round(time.monotonic() - t0, 3),
                "stderr_tail": "timeout worker 300s", "payload": {},
                "report": {}, "plan": {}, "realisation": {}, "rendu": {},
                "midi_present": False, "wav_present": False}


def _read_midi(path: Path) -> dict[str, Any]:
    import mido

    mf = mido.MidiFile(str(path))
    tracks = []
    for idx, track in enumerate(mf.tracks):
        name, programs, notes, tick = None, [], 0, 0
        touches: set[int] = set()
        channels: set[int] = set()
        note_events = []
        on_stack: dict[tuple[int, int], list[int]] = {}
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
                on_stack.setdefault((int(msg.channel), int(msg.note)), []).append(tick)
            elif msg.type in ("note_off", "note_on") and msg.type == "note_off" \
                    or (msg.type == "note_on" and msg.velocity == 0):
                stack = on_stack.get((int(msg.channel), int(msg.note))) or []
                if stack:
                    start = stack.pop(0)
                    note_events.append({"pitch": int(msg.note), "tick": start,
                                        "duree_ticks": int(tick - start),
                                        "canal": int(msg.channel)})
        tracks.append({"index": idx, "nom": name, "programmes": programs,
                       "note_on": notes, "touches": sorted(touches),
                       "canaux": sorted(channels), "notes": note_events})
    return {"type": mf.type, "nb_pistes": len(mf.tracks), "pistes": tracks,
            "ticks_per_beat": mf.ticks_per_beat,
            "sha256": _sha256_file(path), "octets": path.stat().st_size}


def _read_musicxml(path: Path) -> dict[str, Any]:
    """Mesure honnête de l'export MusicXML moteur (contenu relu, jamais supposé)."""
    import xml.etree.ElementTree as ET

    info: dict[str, Any] = {"present": path.is_file(),
                            "sha256": _sha256_file(path) if path.is_file() else None,
                            "octets": path.stat().st_size if path.is_file() else 0}
    if not path.is_file():
        return info
    try:
        root = ET.parse(path).getroot()
        info["racine"] = root.tag
        info["parties"] = len(root.findall(".//score-part"))
        info["mesures"] = len(root.findall(".//measure"))
        info["notes"] = len(root.findall(".//note"))
        info["parse_ok"] = root.tag.endswith("score-partwise")
    except ET.ParseError as exc:
        info["parse_ok"] = False
        info["erreur_parse"] = str(exc)[:200]
    return info


def _step(report: dict, name: str) -> dict:
    return next((s for s in report.get("steps") or [] if s.get("step") == name), {})


def _timings(report: dict) -> dict:
    return {str(s.get("step")): {
        "status": s.get("status"), "wall_seconds": s.get("wall_seconds"),
        "budget_seconds": (s.get("budget") or {}).get("budget_seconds"),
        "within_budget": (s.get("budget") or {}).get("within_budget")}
        for s in report.get("steps") or []}


def _depasseurs(timings: dict) -> list[str]:
    return [f"{name}: {v['wall_seconds']}s > budget {v['budget_seconds']}s"
            for name, v in timings.items() if v.get("within_budget") is False]


def _density_by_section(plan: dict, midi_info: dict, ppq: int,
                        ticks_per_slot: int = 1920) -> dict:
    """Notes par section : bornes plan (bar_in_section) converties en ticks.

    Le plan publié ne porte pas de ``slots[].start`` : les quarts sont
    reconstruits par cumul des durées de créneaux en tête de plan
    (``metric_position`` : numérateur/dénominateur par créneau, 4/4 ici donc
    4 quartes par mesure). Les bornes sont relues au MIDI en ticks (PPQ).
    """
    slots: list[dict] = []
    cursor = Fraction(0)
    for sec in plan.get("sections") or []:
        sid = sec.get("section_id")
        for idx, entry in enumerate(sec.get("corps_par_position") or []):
            start = cursor
            mp = entry.get("metric_position") or {}
            num = int(mp.get("numerator") or 4)
            cursor += Fraction(num)
            slots.append({"section_id": sid, "start_tick": int(start * ppq),
                          "index_in_section": idx})
    sections = [s.get("section_id") for s in plan.get("sections") or []]
    bars_by_section = {str(s.get("section_id")): int(s.get("bars") or 0)
                       for s in plan.get("sections") or []}
    bounds: dict[str, tuple[int, int]] = {}
    for i, sid in enumerate(sections):
        sec_slots = [s for s in slots if s["section_id"] == sid]
        if not sec_slots:
            continue
        lo = min(s["start_tick"] for s in sec_slots)
        # Fin de section = lo + bars*mesure (4 quartes en 4/4) : borne plan,
        # pas max_tick+mesure. Mesure = écart de départs de créneaux adjacents.
        step = ticks_per_slot
        if len(sec_slots) >= 2:
            step = sec_slots[1]["start_tick"] - sec_slots[0]["start_tick"] or step
        hi = lo + bars_by_section.get(str(sid), len(sec_slots)) * step
        bounds[str(sid)] = (lo, hi)
    out: dict[str, Any] = {}
    for sid, (lo, hi) in bounds.items():
        per_part: dict[str, int] = {}
        for t in midi_info.get("pistes") or []:
            nm = t.get("nom") or f"piste_{t.get('index')}"
            per_part[nm] = sum(1 for n in t.get("notes") or [] if lo <= n["tick"] < hi)
        total = sum(per_part.values())
        span_quarters = Fraction(hi - lo, ppq)
        mesures = float(span_quarters / 4)
        out[sid] = {"bornes_ticks": [lo, hi],
                    "duree_quartes": [span_quarters.numerator, span_quarters.denominator],
                    "note_on_total": total,
                    "note_on_par_partie": per_part,
                    "densite_note_on_par_mesure": round(total / max(1.0, mesures), 4)}
    return out


def _aggregate(plan: dict, realisation: dict, midi_info: dict,
               rendu: dict, report: dict, xml_info: dict | None = None) -> dict:
    """Relecture commune génération et --verify-only (mêmes seuils)."""
    metrics = realisation.get("metrics") or {}
    rock = metrics.get("rock_patterns") or {}
    occurrences = [o for o in rock.get("occurrences") or [] if isinstance(o, dict)]
    guitar_occ = [o for o in occurrences if o.get("instrument_key") == "guitar"
                  and o.get("kind") == "riff"]
    slots = realisation.get("slots") or []
    covered = {str(o.get("slot_id")) for o in guitar_occ}
    concerned = {str(s.get("slot_id")) for s in slots}
    ratio = len(covered & concerned) / len(concerned) if concerned else 0.0

    from anamu.composition_generation import RIFF_CELLS
    base_cells = {tuple(o.get("cell_degrees") or []) for o in guitar_occ
                  if o.get("pattern") == "riff"}
    patterns_present = sorted({str(o.get("pattern")) for o in guitar_occ})
    positions_ok = all(
        isinstance(o.get("section_id"), str) and isinstance(o.get("slot_id"), str)
        and _frac(o.get("start")) is not None
        and len(o.get("onsets") or []) == len(o.get("pitches") or [])
        and all(_frac(on) is not None for on in o.get("onsets") or [])
        and (o.get("onsets") or [None])[0] == [o["start"][0], o["start"][1]]
        for o in guitar_occ)

    bass_occ = [o for o in occurrences if o.get("kind") == "basse_pontee"]
    sections_plan = plan.get("sections") or []
    riff_by_slot: dict[str, list[dict]] = {}
    for o in guitar_occ:
        riff_by_slot.setdefault(str(o.get("slot_id")), []).append(o)
    # Silence daté d'introduction (basse S1 position 0) : aucune occurrence
    # basse en S1-1 par construction ; toutes les autres occurrences basses
    # doivent avoir un riff lié dans la même mesure : racine commune, et
    # alignement d'onsets MESURÉ (égalité exacte seulement pour les patrons
    # à 8 onsets ; inclusion/alignement partiel publiés pour les variantes
    # à subdivision différente — jamais une égalité inventée).
    bass_ok = bool(bass_occ)
    bass_detail = ""
    bass_align: dict[str, Any] = {}
    for o in bass_occ:
        pitches = [int(p) for p in o.get("pitches") or []]
        root = int(o.get("root_pitch") or 0)
        if pitches != [root, root + 12] * 4 and pitches != [root, root - 12] * 4:
            bass_ok = False
            bass_detail += f" hauteurs_non_octaves:{o.get('slot_id')}={pitches}/{root};"
            continue
        slot_riffs = riff_by_slot.get(str(o.get("slot_id"))) or []
        if not slot_riffs:
            # S4 bridge : la guitare y joue l'arpège (pas de riff) ; le lien
            # publié est la racine commune basse <-> accord du créneau que
            # l'arpège déploie (racine relue via chord_pcs sur le plan).
            _sid_of_slot = str(o.get("slot_id")).rsplit("-", 1)[0]
            _sec_of_slot = next((s for s in sections_plan
                                 if str(s.get("section_id")) == _sid_of_slot), None)
            _idx_of_slot = int(str(o.get("slot_id")).rsplit("-", 1)[-1]) - 1
            _labels = (_sec_of_slot or {}).get("chord_labels") or []
            _root_ok = False
            if 0 <= _idx_of_slot < len(_labels):
                try:
                    from types import SimpleNamespace as _SNS
                    from anamu.composition_generation import chord_pcs as _chord_pcs
                    _pcs_rt, _root_rt, _q_rt, _e_rt = _chord_pcs(
                        _SNS(key_block=plan.get("key") or {}), str(_labels[_idx_of_slot]))
                    _root_ok = int(o.get("root_pc") or -2) == int(_root_rt)
                except Exception:
                    _root_ok = False
            bass_align[str(o.get("slot_id"))] = {
                "riff_patrons": [], "lien": "racine_commune_accord_arpege_S4",
                "racine_commune_accord": _root_ok,
                "onsets_riff_total": 0, "onsets_riff_alignes_sur_basse": 0,
                "egalite_exacte_8_onsets": False, "premier_onset_commun": False}
            if not _root_ok:
                bass_ok = False
                bass_detail += f" racine_accord_divergente:{o.get('slot_id')}({ _labels[_idx_of_slot] if 0 <= _idx_of_slot < len(_labels) else '?'});"
            continue
        if any(int(r.get("root_pc") or -1) != int(o.get("root_pc") or -2)
               for r in slot_riffs):
            bass_ok = False
            bass_detail += f" racine_divergente:{o.get('slot_id')};"
            continue
        bass_onsets = {tuple(x) for x in (o.get("onsets") or [])}
        eight = [r for r in slot_riffs if len(r.get("onsets") or []) == 8]
        aligned = sum(1 for r in slot_riffs for on in (r.get("onsets") or [])
                      if tuple(on) in bass_onsets)
        total_riff_onsets = sum(len(r.get("onsets") or []) for r in slot_riffs)
        bass_align[str(o.get("slot_id"))] = {
            "riff_patrons": sorted({str(r.get("pattern")) for r in slot_riffs}),
            "onsets_riff_alignes_sur_basse": aligned,
            "onsets_riff_total": total_riff_onsets,
            "egalite_exacte_8_onsets": bool(eight) and all(
                list(r.get("onsets") or []) == list(o.get("onsets") or []) for r in eight),
            "premier_onset_commun": aligned > 0}
        if eight and any(list(r.get("onsets") or []) != list(o.get("onsets") or [])
                         for r in eight):
            bass_ok = False
            bass_detail += f" onsets_divergents_8:{o.get('slot_id')};"

    drum_pub = ((metrics.get("drum_patterns") or {}).get("drums_1") or {})
    patterns_by_section = drum_pub.get("patterns_by_section") or {}
    drum_errors = []
    for sid, entry in sorted(patterns_by_section.items()):
        touches = {int(t) for t in (entry.get("touches_gm1") or []) if isinstance(entry, dict)}
        if len(touches) < 3 or not ({36, 38} <= touches) or touches.isdisjoint({42, 46}):
            drum_errors.append(f"{SINGLE_TOUCH_RED}:{sid}:touches={sorted(touches)}")
    pattern_names = sorted({str(v.get("pattern")) for v in patterns_by_section.values()
                            if isinstance(v, dict)})
    hit_sigs = {tuple(sorted((int(h.get("touch")), tuple(h.get("start") or []))
                             for h in (v.get("hits") or []) if isinstance(h, dict)))
                for v in patterns_by_section.values() if isinstance(v, dict)}

    by_name = {t["nom"]: t for t in midi_info.get("pistes") or [] if t.get("nom")}
    drum_track = by_name.get("drums_1") or {}
    drum_touches_midi = sorted(drum_track.get("touches") or [])
    drum_channels = sorted(drum_track.get("canaux") or [])

    prog_errors = []
    for part, want in EXPECTED_PROGRAMS.items():
        t = by_name.get(part)
        if t is None:
            prog_errors.append(f"{part}: piste absente")
            continue
        progs = [(p["programme"], p["canal"]) for p in t.get("programmes") or []]
        if not progs or progs[0][0] != want or progs[0][1] == 9 or 9 in (t.get("canaux") or []):
            prog_errors.append(f"{part}: programmes={progs} attendu {want} hors canal 9")

    sections_plan = plan.get("sections") or []
    keys = [str(s.get("key")) for s in sections_plan]
    gabarit = {}
    for d in plan.get("decisions") or []:
        if isinstance(d, dict) and d.get("kind") == "gabarit_annonce":
            gabarit = d.get("gabarit") or {}
            break
    slots_par_section = {}
    for s in slots:
        slots_par_section[str(s.get("section_id"))] = slots_par_section.get(str(s.get("section_id")), 0) + 1

    suite: list[str] = []
    distinct: list[str] = []
    generic_par_section: dict[str, list] = {}
    for sec in sections_plan:
        sid = str(sec.get("section_id"))
        labels = [str(x) for x in (sec.get("chord_labels") or [])]
        suite += labels
        for lab in labels:
            if lab not in distinct:
                distinct.append(lab)
        generic_par_section[sid] = list(sec.get("generic_unproven_slots") or [])
    n_slots = len(slots)
    n_generic = sum(len(v) for v in generic_par_section.values())

    silences = {str(s.get("section_id")): list(s.get("silences_dates") or [])
                for s in sections_plan}
    rests = metrics.get("rests") or []

    # Diversité : patterns de figuration par instrument (plan) + cellules MIDI.
    fig_diversity: dict[str, list[str]] = {}
    for sec in sections_plan:
        fig = ((sec.get("figuration") or {}).get("patterns_by_part") or {})
        for inst, pres in fig.items():
            nm = pres.get("pattern") if isinstance(pres, dict) else pres
            fig_diversity.setdefault(str(inst), [])
            if nm and str(nm) not in fig_diversity[str(inst)]:
                fig_diversity[str(inst)].append(str(nm))
    for k in fig_diversity:
        fig_diversity[k] = sorted(fig_diversity[k])

    generic_share = round(n_generic / n_slots, 4) if n_slots else None

    # --- r52 : routage par profil validé relu au plan publié -----------------
    traj = plan.get("harmonic_trajectory") or {}
    genre_blk = traj.get("genre_r52") or {}
    genre_pat_ok = all(
        (s.get("genre_r52") or {}).get("percussion_pattern")
        == EXPECTED_DRUM_PATTERN.get(str(s.get("section_id")))
        for s in sections_plan)
    # --- r52 : guitare idiomatique CM-225 relue au MIDI (durées comprises) ---
    # Bornes de sections en ticks reconstruites comme les densités (4/4 ici).
    ppq = int(midi_info.get("ticks_per_beat") or 480)
    sec_bounds: dict[str, tuple[int, int]] = {}
    _cursor = Fraction(0)
    for sec in sections_plan:
        sid = str(sec.get("section_id"))
        lo = int(_cursor * ppq)
        for entry in sec.get("corps_par_position") or []:
            mp = entry.get("metric_position") or {}
            # quarts par mesure = numérateur * (4/dénominateur) (4/4 -> 4)
            _cursor += Fraction(int(mp.get("numerator") or 4) * 4,
                                 int(mp.get("denominator") or 4))
        sec_bounds[sid] = (lo, int(_cursor * ppq))
    guitar_track = by_name.get("guitar_1") or {}
    guitar_notes = guitar_track.get("notes") or []

    def _sec_notes(sec_id: str) -> list[dict]:
        lo, hi = sec_bounds.get(sec_id, (0, 0))
        return [n for n in guitar_notes if lo <= n["tick"] < hi]

    def _dur_hist(notes: list[dict]) -> dict[str, int]:
        hist: dict[str, int] = {}
        for n in notes:
            k = str(n.get("duree_ticks"))
            hist[k] = hist.get(k, 0) + 1
        return hist

    arpege_notes = _sec_notes("S4")
    fig_guitar_s4 = (((by_id_fig := {str(s.get("section_id")): s for s in sections_plan})
                      .get("S4") or {}).get("figuration") or {}).get("patterns_by_part") or {}
    guitar_pat_s4 = (fig_guitar_s4.get("guitar") or {}).get("pattern")
    # pcs d'accords S4 depuis le plan publié (chord_pcs sur key_block relu)
    arpege_pcs_ok = False
    arpege_slots_detail: list[dict] = []
    try:
        from types import SimpleNamespace
        from anamu.composition_generation import chord_pcs
        fake_plan = SimpleNamespace(key_block=plan.get("key") or {})
        sec_s4 = by_id_fig.get("S4") or {}
        lo4, _hi4 = sec_bounds.get("S4", (0, 0))
        for idx, lab in enumerate(sec_s4.get("chord_labels") or []):
            pcs, _root_pc, _qual, _ev = chord_pcs(fake_plan, str(lab))
            slo, shi = lo4 + idx * 4 * ppq, lo4 + (idx + 1) * 4 * ppq
            slot_pcs = sorted({int(n["pitch"]) % 12 for n in guitar_notes
                               if slo <= n["tick"] < shi})
            arpege_slots_detail.append({"slot": idx, "etiquette": str(lab),
                                        "pcs_attendus": sorted(int(x) for x in pcs),
                                        "pcs_guitare_relues": slot_pcs,
                                        "sous_ensemble": set(slot_pcs) <= set(int(x) for x in pcs)})
        arpege_pcs_ok = bool(arpege_slots_detail) and all(
            d["sous_ensemble"] for d in arpege_slots_detail)
    except Exception as exc:  # jamais promu sur exception silencieuse
        arpege_slots_detail.append({"erreur": str(exc)[:200]})
    # Riff racine/quinte en octaves : groupes simultanés même classe de hauteur
    from collections import Counter as _Counter
    riff_sec_ids = ["S1", "S2", "S3", "S5"]
    octave_groups = 0
    riff_guitar_notes: list[dict] = []
    for sid in riff_sec_ids:
        riff_guitar_notes += _sec_notes(sid)
    by_tick: dict[int, list[dict]] = {}
    for n in riff_guitar_notes:
        by_tick.setdefault(int(n["tick"]), []).append(n)
    for _t, grp in by_tick.items():
        pcs_grp = _Counter(int(n["pitch"]) % 12 for n in grp)
        if any(c >= 2 for c in pcs_grp.values()):
            octave_groups += 1
    guitare_idiomatique = {
        "sources": ["CM-225 (voicings/arpèges idiomatiques, MIDI_PROXY)",
                    "MLAN-335", "MHIS-322", "MLAN-233"],
        "arpege_S4": {"patron_plan": guitar_pat_s4,
                     "notes_relues": len(arpege_notes),
                     "durees_ticks": _dur_hist(arpege_notes),
                     "duree_unique_noire_480": bool(arpege_notes) and all(
                         n.get("duree_ticks") == 480 for n in arpege_notes),
                     "pcs_par_slot": arpege_slots_detail,
                     "pcs_sous_ensembles_accords": arpege_pcs_ok},
        "riff_racine_quinte_octaves": {
            "notes_relues_sections_riff": len(riff_guitar_notes),
            "durees_ticks": _dur_hist(riff_guitar_notes),
            "groupes_simultanes_meme_pc": octave_groups,
            "nom_honnete": "cellule racine/quinte doublée en octaves par 3 voix "
                           "(tons du power chord en proxy MIDI mono/octaves) ; "
                           "accord simultané racine+quinte NON présent au MIDI relu",
            "etouffement": "geste non encodé : CM-225 borne explicitement que "
                           "l'exemple MIDI ne prouve ni étouffement ni résonance ; "
                           "seules les durées courtes relues sont publiées"},
    }

    mix_row = rendu.get("mix") or {}
    timings = _timings(report)
    gates = {
        "structure_chanson_song": (keys == EXPECTED_KEYS
                                   and gabarit.get("gabarit") == "song"
                                   and gabarit.get("jamais_promu_section_detectee") is True),
        "genre_r52_route_rock_funk": (genre_blk.get("genre") == "rock_funk"
                                      and genre_blk.get("concept_id") == "style.profil_rock_funk"
                                      and genre_blk.get("unite_prouvee") == "r52_backbeat_kit_rock_mesure"
                                      and genre_pat_ok),
        "generic_corps_le_025": (generic_share is not None and generic_share <= 0.25),
        "guitare_arpege_cm225_relu": (guitar_pat_s4 == "arpege"
                                      and guitare_idiomatique["arpege_S4"]["notes_relues"] > 0
                                      and guitare_idiomatique["arpege_S4"]["duree_unique_noire_480"]
                                      and arpege_pcs_ok),
        "guitare_riff_octaves_relu": (len(riff_guitar_notes) > 0 and octave_groups > 0),
        "musicxml_export_parse": bool((xml_info or {}).get("parse_ok")),
        "riff_positions_exactes": positions_ok,
        "riff_cellule_base": base_cells == {tuple(RIFF_CELLS["riff"])},
        "riff_variations_nommes": {"riff", "riff_transposition", "riff_augmentation",
                                   "riff_fragmentation"} <= set(patterns_present),
        "batterie_publiee_complete": not drum_errors and drum_pub.get("canal") == 9
        and {"rock_intro", "rock_couplet", "rock_refrain", "rock_bridge"} <= set(pattern_names)
        and len(hit_sigs) >= 3,
        "batterie_midi_canal9": (midi_info.get("type") == 1 and drum_channels == [9]
                                 and {36, 38} <= set(drum_touches_midi)
                                 and 42 in drum_touches_midi and 46 in drum_touches_midi
                                 and not drum_track.get("programmes")),
        "basse_pontee_liee": bass_ok,
        "programmes_gm": not prog_errors,
        "silence_intro_date": bool(silences.get("S1")) and any(
            r.get("section_id") == "S1" and r.get("instrument_key") == "double_bass"
            for r in rests),
        "midi_type1": midi_info.get("type") == 1,
        "mix_sha_entree_egale_midi": (mix_row.get("sha256_entree_midi")
                                      == midi_info.get("sha256")
                                      == (rendu.get("midi_entree") or {}).get("sha256")),
        "backend_midi_reel": (rendu.get("backend") == "midi-reel"
                              and str(rendu.get("moteur") or "").startswith("midi-reel")),
    }
    seuils = {
        "riff_ratio_couvert": {"valeur": round(ratio, 4), "seuil": 0.80,
                               "atteint": ratio >= 0.80,
                               "mesures_concernees": len(concerned),
                               "mesures_couvertes": len(covered & concerned)},
        "batterie_touches_midi": drum_touches_midi,
        "batterie_touches_requises": [36, 38, 42, 46],
        "basse_occurrences": len(bass_occ),
        "generic_corps": {"valeur": generic_share, "seuil": 0.25,
                          "atteint": generic_share is not None and generic_share <= 0.25,
                          "generique": n_generic, "slots": n_slots},
        "guitare_arpege_S4_durees": guitare_idiomatique["arpege_S4"]["durees_ticks"],
    }

    return {
        "cles_sections": keys,
        "gabarit": {k: gabarit.get(k) for k in
                    ("gabarit", "forme_chanson_prouvee_r51",
                     "jamais_promu_section_detectee", "unite_r51", "positions_sections")},
        "suite_degrees": suite,
        "accords_distincts": distinct,
        "accords_distincts_n": len(distinct),
        "generic_unproven": {"slots": n_slots, "generic": n_generic,
                             "generic_share": round(n_generic / n_slots, 4) if n_slots else None,
                             "par_section": generic_par_section},
        "riff": {"occurrences_guitare": len(guitar_occ),
                 "patrons": patterns_present,
                 "cellule_base": [list(c) for c in sorted(base_cells)],
                 "positions_exactes": positions_ok,
                 "ratio_mesures_couvertes": round(ratio, 4),
                 "occurrences_publiees": [
                     {"slot_id": o.get("slot_id"), "section_id": o.get("section_id"),
                      "pattern": o.get("pattern"), "start": o.get("start"),
                      "onsets": o.get("onsets"), "pitches": o.get("pitches"),
                      "cell_degrees": o.get("cell_degrees"),
                      "root_pc": o.get("root_pc")}
                     for o in guitar_occ]},
        "batterie": {"patrons_publies": pattern_names,
                     "signatures_hits_distinctes": len(hit_sigs),
                     "erreurs_publiees": drum_errors,
                     "touches_publiees": drum_pub.get("touches_gm1"),
                     "canal_publie": drum_pub.get("canal"),
                     "touches_relues_midi": drum_touches_midi,
                     "canaux_relus_midi": drum_channels,
                     "programmes_melodiques_midi": drum_track.get("programmes")},
        "basse": {"occurrences": len(bass_occ), "liee_au_riff": bass_ok,
                  "detail_ecarts": bass_detail[:600],
                  "present_publie": rock.get("basse_pontee_present"),
                  "occurrences_publiees": [
                      {"slot_id": o.get("slot_id"), "section_id": o.get("section_id"),
                       "start": o.get("start"), "onsets": o.get("onsets"),
                       "pitches": o.get("pitches"), "root_pitch": o.get("root_pitch"),
                       "root_pc": o.get("root_pc")}
                      for o in bass_occ]},
        "silences_dates_par_section": silences,
        "genre_r52_route": {"genre": genre_blk.get("genre"),
                            "concept_id": genre_blk.get("concept_id"),
                            "unite_prouvee": genre_blk.get("unite_prouvee"),
                            "concept_statut": genre_blk.get("concept_statut"),
                            "profil_reconnu": genre_blk.get("profil_reconnu"),
                            "percussion_par_section": genre_blk.get("percussion_par_section"),
                            "generic_unproven_total": genre_blk.get("generic_unproven_total"),
                            "generic_fallback_slots": genre_blk.get("generic_fallback_slots")},
        "guitare_idiomatique": guitare_idiomatique,
        "basse_alignement_onsets": bass_align,
        "musicxml_relu": xml_info or {},
        "rests_relus": {"n": len(rests),
                        "exemples": rests[:3]},
        "diversite_figuration": fig_diversity,
        "programmes_erreurs": prog_errors,
        "midi_relu": {k: midi_info.get(k) for k in
                      ("type", "nb_pistes", "ticks_per_beat", "sha256", "octets")},
        "midi_pistes_sans_notes": [{kk: t.get(kk) for kk in
                                     ("nom", "programmes", "note_on", "touches", "canaux")}
                                    for t in midi_info.get("pistes") or []],
        "rendu": {"statut": rendu.get("statut"), "backend": rendu.get("backend"),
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
                             for p in rendu.get("pistes") or []]},
        "timings": timings,
        "depasseurs_budget_nommes": _depasseurs(timings),
        "seuils": seuils,
        "gates": gates,
        "slots_par_section": slots_par_section,
    }


def _promotion(agg: dict, run_status: str, sym_ok: bool) -> tuple[bool, list[str]]:
    motifs: list[str] = []
    if run_status != "proposed":
        motifs.append(f"statut_run={run_status} (attendu proposed)")
    if not sym_ok:
        motifs.append("etape_symbolic_non_ok_dans_budget")
    if not agg["seuils"]["riff_ratio_couvert"]["atteint"]:
        motifs.append(f"riff_ratio={agg['seuils']['riff_ratio_couvert']['valeur']} < 0.80")
    if not agg["seuils"]["generic_corps"]["atteint"]:
        motifs.append(f"generic_corps={agg['seuils']['generic_corps']['valeur']} > 0.25")
    for gate, ok in agg["gates"].items():
        if not ok:
            motifs.append(f"gate_{gate}=False")
    return (not motifs), motifs


def _md_cell(v: Any) -> str:
    return str(v).replace("|", "\\|").replace("\n", " ")


def _render_md(run_report: dict) -> str:
    agg = run_report.get("relecture") or {}
    promu = run_report.get("promotion", {}).get("promu")
    motifs = run_report.get("promotion", {}).get("motifs_non_promotion") or []
    L = [
        "# R52 — Pièce rock/funk reconnue (riff varié, batterie complète, basse pontée, chanson, arpège guitare)",
        "",
        "Commande unique bornée `timeout 600 python3 analysis/validation/r52_campaign_rock.py` : "
        "`compose()` **routé par le profil validé** `genre_r52=rock_funk` (concept `style.profil_rock_funk`, unité `r52_backbeat_kit_rock_mesure` ; patrons batterie fournis par le profil, aucune figuration drums explicite), Intent structuré "
        "`no_llm=True` (aucun réseau), seed 52, un run lourd séquentiel, timeouts explicites "
        "(300 s génération), sorties sous `$TMPDIR` purgées après copies uniques commitées. "
        "Sources nommées au plan : MLAN-335, MHIS-322, MLAN-233, CM-225 ; corpus pop rock = témoins de formes en lecture seule (étude r52), jamais recopiés. ",
        "",
        f"**Promotion : {'PROMUE aux seuils relus' if promu else 'TENTATIVE NON PROMUE'}** "
        f"(motifs nommés : `{motifs}`). En dessous des seuils, la pièce est publiée en "
        "tentative non promue avec écart nommé — jamais un backbeat renommé promu rock.",
        "",
        "## Pièce",
        "",
        f"- Statut run `{run_report.get('run_status')}`, wall worker "
        f"`{run_report.get('wall_seconds')} s`, commande "
        f"`{_md_cell(run_report.get('commande'))}`.",
        f"- Structure chanson (gabarit `song` déclaré, jamais détecté) : clés "
        f"`{agg.get('cles_sections')}`, gabarit `{_md_cell(agg.get('gabarit'))[:300]}`.",
        f"- Suite complète des degrés : `{agg.get('suite_degrees')}` ; accords distincts "
        f"**{agg.get('accords_distincts_n')}** `{agg.get('accords_distincts')}`.",
        f"- Generic_unproven : **{(agg.get('generic_unproven') or {}).get('generic')}/"
        f"{(agg.get('generic_unproven') or {}).get('slots')}** "
        f"({(agg.get('generic_unproven') or {}).get('generic_share')}) ; par section "
        f"`{(agg.get('generic_unproven') or {}).get('par_section')}`.",
        f"- Diversité figuration par instrument : `{_md_cell(agg.get('diversite_figuration'))}`.",
        f"- Silences datés par section : `{_md_cell(agg.get('silences_dates_par_section'))[:400]}` ; "
        f"rests relus : `{(agg.get('rests_relus') or {}).get('n')}`.",
        f"- Densités par section (note_on MIDI relu / mesure) : "
        f"`{_md_cell(run_report.get('densites_par_section'))[:900]}`.",
        f"- Routage genre_r52 relu : `{_md_cell(agg.get('genre_r52_route'))[:500]}`.",
        f"- Guitare idiomatique CM-225 relue (durées MIDI) : "
        f"`{_md_cell(agg.get('guitare_idiomatique'))[:900]}`.",
        f"- MusicXML export moteur relu : `{_md_cell(agg.get('musicxml_relu'))[:300]}`.",
        f"- Basse : alignement d'onsets mesuré par mesure : "
        f"`{_md_cell(agg.get('basse_alignement_onsets'))[:600]}`.",
        f"- Temps par étape vs budgets publiés : `{_md_cell(agg.get('timings'))}` ; "
        f"dépasseurs nommés : `{agg.get('depasseurs_budget_nommes')}`.",
        "",
        "## Seuils relus dans le MIDI committé (type 1)",
        "",
        f"- Riff : `{_md_cell(agg.get('riff'))}` ; ratio mesures couvertes vs seuil 0.80 : "
        f"`{(agg.get('seuils') or {}).get('riff_ratio_couvert')}`.",
        f"- Batterie (canal 9) : `{_md_cell(agg.get('batterie'))[:600]}`.",
        f"- Basse pontée : `{_md_cell(agg.get('basse'))[:400]}`.",
        f"- MIDI relu : `{_md_cell(agg.get('midi_relu'))}` ; pistes "
        f"`{_md_cell(agg.get('midi_pistes_sans_notes'))[:600]}`.",
        f"- Gates : `{_md_cell(agg.get('gates'))}`.",
        "",
        "## Rendu Timidity (sha-vérifié)",
        "",
        f"- Backend `{ (agg.get('rendu') or {}).get('backend') }`, moteur "
        f"`{(agg.get('rendu') or {}).get('moteur')}` ; mix sha256 d'entrée "
        f"`{(agg.get('rendu') or {}).get('mix_sha256_entree_midi')}` == MIDI committé "
        f"`{(agg.get('midi_relu') or {}).get('sha256')}` (gate "
        f"`mix_sha_entree_egale_midi` = {(agg.get('gates') or {}).get('mix_sha_entree_egale_midi')}).",
        f"- Conversions : `{_md_cell((agg.get('rendu') or {}).get('conversions'))[:500]}`.",
        f"- Stems hashés au run-report (régénérables, non committés) : "
        f"`{[(p.get('nom_piste'), p.get('sha256'), p.get('statut')) for p in (agg.get('rendu') or {}).get('pistes') or []]}`.",
        "",
        "## Contre-cas",
        "",
        f"- `{_md_cell(run_report.get('contre_cas'))[:600]}` — un patron à une seule touche "
        "produit le rouge nommé, jamais un groove promu.",
        "",
        "## Contrôles",
        "",
    ]
    for ch in run_report.get("checks") or []:
        L.append(f"- {'OK' if ch.get('ok') else 'ÉCHEC'} `{ch.get('check')}` "
                 f"{_md_cell(ch.get('detail'))[:400]}")
    L += ["",
          "## Limites",
          "",
          "- Le riff, la batterie et la basse sont des patrons composés nommés (r51/r52), pas une "
          "transcription d'œuvre rock ; bends/pauses/accentuation perçue (MLAN-233) "
          "ne sont pas encodés par ces patrons et ne sont jamais promus.",
          "- **Funk : non validé séparément.** Le profil r52 est unique (`rock_funk` combiné, "
          "témoins rock/funk de l'étude r52) ; aucune pièce ni étiquette « funk pur » n'est "
          "promue ici — la pièce est publiée comme rock routé par ce profil.",
          "- **Guitare, limites nommées :** l'arpège S4 est relu au MIDI avec durées (noires "
          "480 ticks) et classes d'accords par mesure. En revanche un accord simultané "
          "racine+quinte (« power chord » plaqué) n'est PAS présent au MIDI relu (la cellule "
          "riff est racine/quinte doublée en octaves par trois voix) et l'étouffement "
          "gestuel n'est pas encodé — CM-225 borne lui-même que son exemple MIDI ne prouve "
          "ni étouffement ni résonance. Ni l'un ni l'autre n'est promu.",
          "- MusicXML : copie de l'export moteur `composition.musicxml` tel quel, contenu "
          "mesuré au run-report (racine/parties/mesures/notes relus) — jamais présenté comme "
          "partition complète de la pièce si le comptage relu dit le contraire.",
          "- Corpus pop rock : témoins de formes en lecture seule (étude de style r52) ; "
          "aucune mesure imitée ni recyclée dans cette pièce originale.",
          "- Mode mixolydien (E) : évaluation modale `tonal.modal` (pas de relecture SATB "
          "harmony.major_minor) — chemin produit réel pour un riff+basse en octaves ; en "
          "majeur/mineur la même demande est bloquée par la critique `skeleton_voice_leading_mismatch` "
          "(parallèles d'octaves riff/basse), sondes bornées avant cette campagne.",
          "- Le numéro GM nomme la touche batterie, jamais un geste de pied ou de main.",
          "- Aucun WAV de synthèse numpy présenté comme conversion MIDI : backend imposé "
          "`midi` (Timidity réel), sha256 d'entrée du mix publié.",
          "",
          f"Conclusion : promotion=`{promu}`, échecs nommés "
          f"`{run_report.get('failures')}`. JSON machine joint : `run-report.json`.",
          ""]
    return "\n".join(L)


def _countercase_single_touch() -> dict:
    fake = {"SX": {"pattern": "rock_couplet", "touches_gm1": [38],
                   "hits": [{"touch": 38, "start": [0, 1]}] * 8}}
    errors = []
    for sid, entry in fake.items():
        touches = {int(t) for t in entry.get("touches_gm1") or []}
        if len(touches) < 3 or not ({36, 38} <= touches) or touches.isdisjoint({42, 46}):
            errors.append(f"{SINGLE_TOUCH_RED}:{sid}:touches={sorted(touches)}")
    return {"patron_injecte_touches": [38], "erreurs_nommees": errors,
            "detecte": any(SINGLE_TOUCH_RED in e for e in errors)}


def _verify_only() -> int:
    checks: list[dict] = []
    failures: list[str] = []

    def check(name, ok, detail=""):
        checks.append({"check": name, "ok": bool(ok), "detail": str(detail)[:800]})
        if not ok:
            failures.append(f"{name}: {detail}")

    if not (OUT_PLAN.is_file() and OUT_MIDI.is_file() and OUT_WAV.is_file()
            and OUT_XML.is_file() and OUT_REPORT.is_file()):
        print(json.dumps({"task": "r52-piece-rock-funk", "mode": "verify-only",
                          "ok": False,
                          "failures": ["artefacts_manquants"]}, ensure_ascii=False))
        return 1
    plan = json.loads(OUT_PLAN.read_text(encoding="utf-8"))
    report = json.loads(OUT_REPORT.read_text(encoding="utf-8"))
    # realisation.json n'est pas committé : les métriques rock/batterie sont
    # relues depuis le run-report committé + le MIDI committé (source relue).
    midi_info = _read_midi(OUT_MIDI)
    check("midi_type1", midi_info.get("type") == 1,
          f"type={midi_info.get('type')} sha={midi_info.get('sha256')}")
    check("midi_sha_egale_run_report",
          midi_info.get("sha256") == (report.get("relecture", {}).get("midi_relu") or {}).get("sha256"),
          f"midi={midi_info.get('sha256')}")
    agg_relu = report.get("relecture") or {}
    check("mix_sha_egale_midi",
          (agg_relu.get("rendu") or {}).get("mix_sha256_entree_midi") == midi_info.get("sha256"),
          f"mix_entree={(agg_relu.get('rendu') or {}).get('mix_sha256_entree_midi')}")
    check("mix_wav_present_non_vide", OUT_WAV.stat().st_size > 1000,
          f"octets={OUT_WAV.stat().st_size} sha={_sha256_file(OUT_WAV)}")
    check("cles_song", agg_relu.get("cles_sections") == EXPECTED_KEYS,
          f"{agg_relu.get('cles_sections')}")
    batt = agg_relu.get("batterie") or {}
    check("batterie_touches_midi",
          {36, 38, 42, 46} <= set(batt.get("touches_relues_midi") or [])
          and batt.get("canaux_relus_midi") == [9],
          f"{batt}")
    ratio = ((agg_relu.get("seuils") or {}).get("riff_ratio_couvert") or {}).get("valeur")
    generic_val = ((agg_relu.get("seuils") or {}).get("generic_corps") or {}).get("valeur")
    gates = agg_relu.get("gates") or {}
    all_gates = all(gates.values()) if gates else False
    promu = ((report.get("promotion") or {}).get("promu") is True
             and ratio is not None and ratio >= 0.80
             and generic_val is not None and generic_val <= 0.25 and all_gates)
    check("genre_r52_route_rock_funk",
          (agg_relu.get("genre_r52_route") or {}).get("genre") == "rock_funk"
          and (agg_relu.get("genre_r52_route") or {}).get("concept_id") == "style.profil_rock_funk",
          f"{agg_relu.get('genre_r52_route')}")
    check("generic_corps_le_025_ou_non_promotion",
          (generic_val is not None and generic_val <= 0.25) or not promu,
          f"generic={generic_val} promu={promu}")
    guitare = agg_relu.get("guitare_idiomatique") or {}
    check("guitare_arpege_relu_durees",
          ((guitare.get("arpege_S4") or {}).get("duree_unique_noire_480") is True
           and (guitare.get("arpege_S4") or {}).get("notes_relues", 0) > 0),
          f"{guitare.get('arpege_S4')}")
    xml_info = _read_musicxml(OUT_XML)
    check("musicxml_present_parse_sha",
          xml_info.get("parse_ok") is True
          and xml_info.get("sha256") == (agg_relu.get("musicxml_relu") or {}).get("sha256"),
          f"{xml_info}")
    check("seuils_ou_non_promotion_nommee",
          bool(promu) or bool((report.get("promotion") or {}).get("motifs_non_promotion")),
          f"promu={promu} ratio={ratio} gates={gates} motifs="
          f"{(report.get('promotion') or {}).get('motifs_non_promotion')}")
    cc = report.get("contre_cas") or {}
    check("contre_cas_une_seule_touche",
          bool(cc.get("detecte")) and SINGLE_TOUCH_RED in json.dumps(cc, ensure_ascii=False),
          f"{cc}")
    dens = report.get("densites_par_section") or {}
    check("densites_par_section_publiees",
          set(dens.keys()) == {"S1", "S2", "S3", "S4", "S5"}
          and all("note_on_total" in v for v in dens.values()),
          f"sections={sorted(dens.keys())}")
    ok = not failures
    print(json.dumps({"task": "r52-piece-rock-funk", "mode": "verify-only", "ok": ok,
                      "promu": bool(promu), "ratio_riff": ratio,
                      "checks": checks, "failures": failures}, ensure_ascii=False))
    return 0 if ok else 1


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--keep", action="store_true",
                    help="conserver les sorties sous $TMPDIR/r52-campagne-rock")
    ap.add_argument("--worker", action="store_true")
    ap.add_argument("--verify-only", action="store_true",
                    help="relecture bornée des artefacts committés (aucun run lourd)")
    args = ap.parse_args()
    if args.worker:
        print(json.dumps({"r52camp": _worker()}, ensure_ascii=False), flush=True)
        return 0
    if args.verify_only:
        return _verify_only()

    from anamu.composition_product import (
        SYMBOLIC_BUDGET_SECONDS, SYMBOLIC_MAX_SLOTS, TIME_BUDGETS_VERSION)

    checks: list[dict] = []
    failures: list[str] = []

    def check(name, ok, detail=""):
        checks.append({"check": name, "ok": bool(ok), "detail": str(detail)[:800]})
        if not ok:
            failures.append(f"{name}: {detail}")

    result = _run_worker()
    report, plan = result.get("report") or {}, result.get("plan") or {}
    realisation, rendu = result.get("realisation") or {}, result.get("rendu") or {}
    src = TMP / "rock"
    sym = _step(report, "symbolic")
    crit = _step(report, "critique")
    aud = _step(report, "audio")
    sym_ok = (sym.get("status") == "ok"
              and (sym.get("budget") or {}).get("within_budget") is True)
    check("worker_ok", result.get("worker_ok") and result.get("exit_code") == 0,
          f"exit={result.get('exit_code')} wall={result.get('wall_seconds')} "
          f"stderr={(result.get('stderr_tail') or '')[-300:]}")
    check("sym_crit_audio_ok_dans_budgets",
          sym_ok and crit.get("status") == "ok" and aud.get("status") == "ok"
          and result.get("midi_present") and result.get("wav_present"),
          f"sym={sym.get('status')}/{sym.get('budget')} crit={crit.get('status')} "
          f"audio={aud.get('status')}/{aud.get('backend')} err={report.get('error')}")

    # Relecture du MIDI généré sous TMPDIR avant toute publication.
    midi_tmp = src / "composition.mid"
    if not midi_tmp.is_file():
        agg: dict = {}
        promu, motifs = False, ["midi_absent"]
        densites: dict = {}
        midi_info: dict = {}
    else:
        midi_info = _read_midi(midi_tmp)
        xml_tmp = src / "composition.musicxml"
        xml_info = _read_musicxml(xml_tmp) if xml_tmp.is_file() else {}
        agg = _aggregate(plan, realisation, midi_info, rendu, report, xml_info)
        promu, motifs = _promotion(agg, report.get("status") or "", sym_ok)
        ppq = int(midi_info.get("ticks_per_beat") or 480)
        densites = _density_by_section(plan, midi_info, ppq)
    cc = _countercase_single_touch()
    check("contre_cas_une_seule_touche", cc.get("detecte") is True, f"{cc}")

    # Publication des copies uniques exigées par la spec : plan, MIDI, mix,
    # run-report, campagne. Les stems restent régénérables (hashés seulement).
    OUT_ROOT.mkdir(parents=True, exist_ok=True)
    published: dict[str, Any] = {}
    if (src / "plan.json").is_file():
        shutil.copyfile(src / "plan.json", OUT_PLAN)
    if midi_tmp.is_file():
        shutil.copyfile(midi_tmp, OUT_MIDI)
        published[OUT_MIDI.name] = {"sha256": _sha256_file(OUT_MIDI),
                                   "octets": OUT_MIDI.stat().st_size}
    wav_tmp = src / "stems" / "mix.wav"
    if wav_tmp.is_file():
        shutil.copyfile(wav_tmp, OUT_WAV)
        published[OUT_WAV.name] = {"sha256": _sha256_file(OUT_WAV),
                                   "octets": OUT_WAV.stat().st_size}
    xml_tmp = src / "composition.musicxml"
    if xml_tmp.is_file():
        shutil.copyfile(xml_tmp, OUT_XML)
        published[OUT_XML.name] = {"sha256": _sha256_file(OUT_XML),
                                   "octets": OUT_XML.stat().st_size}
    published["plan.json"] = ({"sha256": _sha256_file(OUT_PLAN),
                               "octets": OUT_PLAN.stat().st_size}
                              if OUT_PLAN.is_file() else None)

    # Relecture finale sur les copies committées (pas seulement TMPDIR).
    if OUT_MIDI.is_file():
        midi_committed = _read_midi(OUT_MIDI)
        check("midi_commite_sha_egale_generation",
              midi_committed.get("sha256") == midi_info.get("sha256"),
              f"commite={midi_committed.get('sha256')} genere={midi_info.get('sha256')}")
        check("wav_mix_sha_egale_rendu",
              published.get(OUT_WAV.name, {}).get("sha256")
              == (agg.get("rendu") or {}).get("mix_sha256_sortie"),
              f"publie={published.get(OUT_WAV.name)} rendu={(agg.get('rendu') or {}).get('mix_sha256_sortie')}")
        check("musicxml_commite_sha_egal_generation",
              published.get(OUT_XML.name, {}).get("sha256")
              == (agg.get("musicxml_relu") or {}).get("sha256"),
              f"publie={published.get(OUT_XML.name)} relu={(agg.get('musicxml_relu') or {}).get('sha256')}")

    for gate, ok in (agg.get("gates") or {}).items():
        check(f"gate_{gate}", ok, f"promu={promu} motifs={motifs}")
    check("riff_seuil_80", agg.get("seuils", {}).get("riff_ratio_couvert", {}).get("atteint") is True
          if promu else True,
          f"{agg.get('seuils', {}).get('riff_ratio_couvert')} promu={promu}")
    check("conversions_dans_budget",
          bool((agg.get("rendu") or {}).get("conversions")) and all(
              c.get("statut") == "converti"
              and (c.get("temps_mural_secondes") or 1e9) <= CONVERSION_BUDGET_SECONDS
              for c in (agg.get("rendu") or {}).get("conversions") or []),
          f"{(agg.get('rendu') or {}).get('conversions')}")
    check("stems_convertis_hashes",
          bool((agg.get("rendu") or {}).get("pistes")) and all(
              p.get("statut") == "converti" and p.get("sha256")
              for p in (agg.get("rendu") or {}).get("pistes") or []),
          f"{[(p.get('nom_piste'), p.get('statut')) for p in (agg.get('rendu') or {}).get('pistes') or []]}")

    run_report = {
        "task": "r52-piece-rock-funk",
        "machine": {"platform": platform.platform(),
                    "python": platform.python_version(), "cpus": os.cpu_count()},
        "commande": "timeout 600 python3 analysis/validation/r52_campaign_rock.py",
        "enveloppe": "un run lourd séquentiel, threads bornés à 1, timeout explicite "
                     "300 s par génération, sorties sous $TMPDIR puis copies uniques "
                     "committées, seed 52, no_llm=True (aucun réseau), compose() routé "
                     "genre_r52=rock_funk (profil validé), backend audio midi (Timidity réel)",
        "budgets_publies": {"version": TIME_BUDGETS_VERSION,
                            "max_slots_prouve": SYMBOLIC_MAX_SLOTS,
                            "paliers": {f"{lo}-{hi}": s for (lo, hi), s in
                                        sorted(SYMBOLIC_BUDGET_SECONDS.items())},
                            "audio_seconds": AUDIO_BUDGET_SECONDS,
                            "conversion_par_conversion_seconds": CONVERSION_BUDGET_SECONDS,
                            "llm": "aucun réseau (no_llm=True, Intent structuré)"},
        "intent": INTENT, "plan_parameters": PLAN_PARAMETERS, "seed": SEED,
        "wall_seconds": result.get("wall_seconds"),
        "run_status": report.get("status"), "run_error": report.get("error"),
        "promotion": {"promu": promu, "motifs_non_promotion": motifs,
                      "regle": "promu ssi statut proposed + symbolic ok dans budget + "
                               "riff >=0.80 + generic_corps <=0.25 + toutes gates vraies ; sinon tentative "
                               "NON promue avec ecarts nommes, jamais backbeat renomme"},
        "relecture": agg,
        "densites_par_section": densites,
        "contre_cas": cc,
        "artefacts_publies": published,
        "checks": checks,
        "ok_gates": promu,
        "failures": failures,
    }
    OUT_REPORT.write_text(json.dumps(run_report, ensure_ascii=False, indent=2),
                          encoding="utf-8")
    published["run-report.json"] = {"sha256": _sha256_file(OUT_REPORT),
                                    "octets": OUT_REPORT.stat().st_size}
    OUT_MD.write_text(_render_md(run_report), encoding="utf-8")
    if not args.keep:
        shutil.rmtree(TMP, ignore_errors=True)
    print(json.dumps({"ok": not failures, "promu": promu, "motifs": motifs,
                      "failures": failures,
                      "synthese": str(OUT_MD)}, ensure_ascii=False))
    # En dessous des seuils : tentative nommée publiée mais échec explicite
    # du code (jamais présentée comme le genre) — sauf si tout passe.
    return 0 if (not failures and promu) else 1


if __name__ == "__main__":
    raise SystemExit(main())
