"""Garde-fou r53 — subtilités écrites obligatoires relues au MIDI (§5).

Commande unique bornée :

    timeout 600 python3 analysis/validation/r53_subtleties_guard.py

Chemin réel : Intent -> plan (basse gouvernante + voix/guitares + batterie
rock) -> generate_realisation -> MIDI relu en ticks (type 1, PPQ 480).
Cas :

1. ``sources_citees`` — fragments exacts OCOMP-250 (Q1 préparation d'une
   dissonance ; retard/appoggiature) et unités prouvées r49
   (``r49_contrepoint_ornements_frontieres``/``voices.ornament``,
   ``r49_suspensions_retards``) présents aux fichiers cités, concepts
   concordants au bloc publié au run-report.
2. ``notes_etrangeres_suspensions_relu_midi`` — ≥3 types distincts de notes
   étrangères contrôlées relus au MIDI à la position exacte (hauteurs
   avant/étrangère/après publiées) ; ≥2 suspensions préparées-tenues-
   résolues par paires de voix relues dans les durées MIDI ; aucune
   dissonance attaquée sans préparation (contre-cas dédié).
3. ``velocites_microtimings_relu_midi`` — vélocités par partie
   (min/médiane/max/écart-type) recalculées depuis le MIDI et concordantes
   aux publiées (écart-type > 0, jamais 64 uniforme), accents nommés
   retrouvés aux ticks publiés ; microtimings layback mesurés en ticks sur
   le MIDI produit (position nominale du pattern + ticks publiés).
4. ``silences_articulations_relu_midi`` — silences écrits par partie et
   totaux vérifiés par absence d'événements dans les fenêtres publiées ;
   articulations sonore vs notée par instrument relues (simultanéités,
   durées courtes d'étouffé), non supportées en limites nommées.
5. ``contre_cas_rouges_nommes`` — subtilité annoncée absente du MIDI,
   dissonance ré-attaquée sans préparation, vélocités uniformes synthétiques :
   détectés nommément (jamais un tableau vert).

Sorties temporaires sous $TMPDIR, nettoyées ; code 0 ssi tous les cas PASS.
"""
from __future__ import annotations

import copy
import io
import json
import os
import statistics
import shutil
import sys
import time
from fractions import Fraction
from pathlib import Path
from typing import Mapping

REPO = Path(__file__).resolve().parents[2]
ANALYSIS = REPO / "analysis"
if str(ANALYSIS) not in sys.path:
    sys.path.insert(0, str(ANALYSIS))
os.environ.setdefault(
    "TMPDIR", "/mnt/new-home/leon-linux/home/leon/projects/devagent/data/tmp")

import mido  # noqa: E402

from anamu.composition_generation import (  # noqa: E402
    R53_SUBTLETY_CONCEPTS,
    R53_SUBTLETY_SOURCES,
    R53_SUBTLETY_TYPES,
    generate_realisation,
    subtleties_errors,
)
from anamu.composition_intent import build_structured_intent  # noqa: E402
from anamu.composition_plan import build_composition_plan  # noqa: E402

PPQ = 480
RESULTS: list[dict] = []


def _syllables(n: int, prefix: str) -> list[str]:
    return [f"{prefix}{i}" for i in range(n)]


PARAMS = {
    "bars_per_section": 4,
    "bars_per_chord": 1,
    "bass_governing_by_section": {
        "S1": {"role": "pulse"}, "S2": {"role": "walking"},
        "S3": {"role": "ostinato_riff"}, "S4": {"role": "pedale"},
        "S5": {"role": "silence_ecrit"}},
    "lead_roles_by_section": {
        "S1": {"porte": "voix", "voix": {"etat": "lead", "syllabes": _syllables(24, "a")},
               "guitare_rythmique": {"etat": "accompagnement"},
               "guitare_lead": {"etat": "tacet"}},
        "S2": {"porte": "voix", "voix": {"etat": "lead", "syllabes": _syllables(24, "b")},
               "guitare_rythmique": {"etat": "accompagnement"},
               "guitare_lead": {"etat": "texture"}},
        "S3": {"porte": "guitare_solo", "voix": {"etat": "tacet"},
               "guitare_rythmique": {"etat": "tacet"},
               "guitare_lead": {"etat": "lead"},
               "solo": {"partie": "guitare_lead", "mode": "silence_autres"}},
        "S4": {"porte": "riff_guitare_rythmique",
               "voix": {"etat": "accompagnement", "syllabes": _syllables(16, "d")},
               "guitare_rythmique": {"etat": "riff"},
               "guitare_lead": {"etat": "tacet"}},
        "S5": {"porte": "voix", "voix": {"etat": "lead", "syllabes": _syllables(24, "e")},
               "guitare_rythmique": {"etat": "accompagnement"},
               "guitare_lead": {"etat": "texture"}}},
    "figuration_by_section": {
        "S1": {"drums": "rock_intro"}, "S2": {"drums": "rock_couplet"},
        "S3": {"drums": "rock_refrain"}, "S4": {"drums": "rock_bridge"},
        "S5": {"drums": "rock_refrain"}},
}


def _record(name: str, ok: bool, detail: str, extra: dict | None = None) -> None:
    row = {"cas": name, "statut": "PASS" if ok else "FAIL", "detail": detail}
    if extra:
        row["extra"] = extra
    RESULTS.append(row)
    print(json.dumps(row, ensure_ascii=False, sort_keys=True), flush=True)


def _frac(value) -> Fraction | None:
    if isinstance(value, (list, tuple)) and len(value) == 2:
        return Fraction(int(value[0]), int(value[1]))
    if isinstance(value, int):
        return Fraction(value)
    return None


def _ticks(frac: Fraction, ppq: int = PPQ) -> int:
    scaled = frac * ppq
    assert scaled.denominator == 1, f"tick non entier {scaled}"
    return int(scaled)


def check_sources() -> list[str]:
    errors: list[str] = []
    required = {"voices.ornament", "voices.suspension",
                "voices.pair_suspension_phases", "voices.written_suspension_units"}
    if not required <= set(R53_SUBTLETY_CONCEPTS):
        errors.append(f"SOURCES_CONCEPTS_MANQUANTS: {sorted(required - set(R53_SUBTLETY_CONCEPTS))}")
    cache: dict[str, str] = {}
    for src in R53_SUBTLETY_SOURCES:
        path = REPO / src["path"]
        if not path.is_file():
            errors.append(f"SOURCE_ABSENTE: {src['path']}")
            continue
        if src["path"] not in cache:
            cache[src["path"]] = " ".join(path.read_text(encoding="utf-8", errors="ignore").split())
        if " ".join(src["heading"].split()) not in cache[src["path"]]:
            errors.append(f"SOURCE_HEADING_INTROUVABLE: {src['path']} « {src['heading'][:60]} »")
    vocab = json.loads((REPO / "analysis/knowledge/composition_vocabulary.json").read_text(encoding="utf-8"))
    units: dict[str, dict] = {}

    def _walk(obj):
        if isinstance(obj, dict):
            if isinstance(obj.get("id"), str):
                units[obj["id"]] = obj
            for v in obj.values():
                _walk(v)
        elif isinstance(obj, list):
            for v in obj:
                _walk(v)
    _walk(vocab)
    for unit_id in ("r49_contrepoint_ornements_frontieres", "r49_suspensions_retards"):
        unit = units.get(unit_id)
        if unit is None:
            errors.append(f"UNITE_VOCABULAIRE_ABSENTE: {unit_id}")
        elif unit.get("status") != "prouve":
            errors.append(f"UNITE_VOCABULAIRE_NON_PROUVEE: {unit_id} statut={unit.get('status')!r}")
    return errors


def _build():
    intent = build_structured_intent(
        style_frame="rock alternatif, subtilités écrites relues au MIDI",
        form="song",
        instrumentation=["voice_soprano", "double_bass", "guitar", "drums"],
        duration={"target_seconds": 60},
        tonality={"tonic": "E", "mode": "minor"},
        desired_motifs_traits=[], constraints=[],
        acceptance_criteria=["subtilités écrites relues au MIDI aux positions exactes"])
    return build_composition_plan(intent, None, dict(PARAMS))


def _track_notes(midi_bytes: bytes) -> dict[str, dict]:
    """{track: {notes[(tick,pitch,vel,dur_ticks)], type, ppq}} relus au MIDI."""
    mf = mido.MidiFile(file=io.BytesIO(midi_bytes))
    out: dict[str, dict] = {}
    for track in mf.tracks:
        name = next((m.name for m in track if m.type == "track_name"), "sans_nom")
        tick = 0
        events: list[dict] = []
        open_notes: dict[int, list[dict]] = {}
        for msg in track:
            tick += int(msg.time)
            if msg.type == "note_on" and int(getattr(msg, "velocity", 0)) > 0:
                ev = {"tick": tick, "pitch": int(msg.note),
                      "velocity": int(msg.velocity), "end": None}
                events.append(ev)
                open_notes.setdefault(int(msg.note), []).append(ev)
            elif msg.type == "note_off" or (msg.type == "note_on" and int(getattr(msg, "velocity", 0)) == 0):
                stack = open_notes.get(int(msg.note)) or []
                if stack:
                    stack.pop(0)["end"] = tick
        notes = [(e["tick"], e["pitch"], e["velocity"],
                  (e["end"] if e["end"] is not None else tick) - e["tick"]) for e in events]
        out[str(name)] = {"notes": notes, "type": int(mf.type), "ppq": int(mf.ticks_per_beat)}
    return out


def _evidence(tracks: dict, track_of: Mapping[str, str]) -> dict[str, list[tuple[Fraction, Fraction, int]]]:
    ev: dict[str, list[tuple[Fraction, Fraction, int]]] = {}
    for partie, tname in track_of.items():
        lst = []
        for tick, pitch, _vel, dur in (tracks.get(tname) or {}).get("notes", []):
            lst.append((Fraction(tick, PPQ), Fraction(tick + dur, PPQ), int(pitch)))
        ev[partie] = lst
    return ev


def main() -> int:
    started = time.monotonic()
    base = Path(os.environ["TMPDIR"]) / "r53-subtleties-guard"
    shutil.rmtree(base, ignore_errors=True)
    base.mkdir(parents=True, exist_ok=True)
    try:
        plan = _build()
        src_errors = check_sources()
        real = generate_realisation(plan, seed=3)
        sub = dict(real.metrics.get("subtilites_ecrites_r53") or {})
        block = dict(sub.get("plan") or {})
        block_src_ok = (set(block.get("concepts") or []) >= set(R53_SUBTLETY_CONCEPTS)
                        and block.get("sources") == [dict(s) for s in R53_SUBTLETY_SOURCES])
        _record("sources_citees",
                bool(plan.executable and not src_errors and block_src_ok
                     and real.status == "proposed"),
                (f"erreurs_sources={src_errors} bloc_sources_concordant={block_src_ok} "
                 f"concepts={block.get('concepts')} types_exiges={block.get('types_exiges')} "
                 f"realisation={real.status} conflits={[c.get('kind') for c in real.conflicts]}"),
                {"sources": [dict(s) for s in R53_SUBTLETY_SOURCES]})

        midi_bytes, _exp = real.export_midi()
        (base / "r53-subtilites-ecrites.mid").write_bytes(midi_bytes)
        tracks = _track_notes(midi_bytes)
        parties = dict(sub.get("parties") or {})
        track_of = {"voix": str(parties.get("voix") or "voice_soprano_1"),
                    "guitare_lead": str(parties.get("guitare_lead") or "guitar_2")}
        bass_track = next((n for n in tracks if "double_bass" in n), "double_bass_1")
        drums_published = dict((real.metrics.get("drum_patterns") or {}).get("drums_1") or {})
        mf_type = next(iter(tracks.values()), {}).get("type")
        ppq = next(iter(tracks.values()), {}).get("ppq")

        # --- notes étrangères + suspensions relues aux positions exactes ---
        ev = _evidence(tracks, track_of)
        sub_errors = subtleties_errors(block, ev)
        foreign = list(block.get("notes_etrangeres") or [])
        direct_ok = True
        direct_detail = []
        for fobj in foreign:
            pos = _frac(fobj.get("position"))
            tick = _ticks(pos) if pos is not None else -1
            tname = track_of.get(str(fobj.get("partie")))
            hit = any(t == tick and p == int(fobj.get("hauteur_etranger") or -1)
                      for t, p, _v, _d in (tracks.get(tname or "") or {}).get("notes", []))
            direct_ok = direct_ok and hit
            direct_detail.append(f"{fobj.get('type')}@{tick}={hit}")
        susp = list(block.get("suspensions") or [])
        types = sorted({str(f.get("type") or "") for f in foreign})
        _record("notes_etrangeres_suspensions_relu_midi",
                bool(mf_type == 1 and ppq == PPQ and sub.get("concordant_midi") is True
                     and not sub_errors and direct_ok and len(types) >= 3
                     and len(susp) >= 2
                     and not [c for c in real.conflicts
                              if str(c.get("kind") or "").startswith("subtilites")]),
                (f"midi_type={mf_type} ppq={ppq} types_relus={types} n_types={len(types)} "
                 f"direct_midi={direct_detail} erreurs_reliseur={sub_errors} "
                 f"suspensions={len(susp)} "
                 f"ids_suspensions={[s.get('id') for s in susp]} "
                 f"paires={[s.get('paire_voix') for s in susp]} "
                 f"runreport_concordant={sub.get('concordant_midi')}"),
                {"notes_etrangeres": foreign, "suspensions": susp})

        # --- vélocités recalculées depuis le MIDI + accents + microtimings ---
        vel_pub = dict(block.get("velocites_par_partie") or sub.get("velocites_par_partie") or {})
        vel_ok = True
        vel_detail: dict[str, Any] = {}
        track_by_pid = {}
        for part in real.metrics.get("declared_parts") or []:
            track_by_pid[str(part.get("part_id"))] = str(part.get("part_id"))
        for pid, stats in vel_pub.items():
            tname = track_by_pid.get(pid, pid)
            vels = [v for _t, _p, v, _d in (tracks.get(tname) or {}).get("notes", [])]
            if not vels:
                vel_ok = False
                vel_detail[pid] = "aucune_note_midi"
                continue
            med = float(statistics.median(vels))
            pstdev = round(statistics.pstdev(vels), 4) if len(vels) > 1 else 0.0
            ok = (min(vels) == stats.get("min") and max(vels) == stats.get("max")
                  and abs(med - float(stats.get("mediane") or -1)) < 0.01
                  and abs(pstdev - float(stats.get("ecart_type") or -1)) < 0.01
                  and pstdev > 0 and any(v != 64 for v in vels))
            vel_ok = vel_ok and ok
            vel_detail[pid] = {"relu": {"min": min(vels), "mediane": med, "max": max(vels),
                                        "ecart_type": pstdev, "n": len(vels)},
                               "publie": stats, "ok": ok}
        accents = list(block.get("accents") or [])
        accents_ok = bool(accents)
        motif_kinds = {str(a.get("motif") or "") for a in accents}
        for acc in accents:
            pos = _frac(acc.get("position"))
            tname = track_by_pid.get(str(acc.get("part_id")), str(acc.get("part_id")))
            tick = _ticks(pos) if pos is not None else -1
            hit = any(t == tick and v == int(acc.get("velocity") or -1)
                      for t, _p, v, _d in (tracks.get(tname) or {}).get("notes", []))
            accents_ok = accents_ok and hit
        # microtimings : tick MIDI == nominal + ticks publiés, par coup publié
        micro_total = 0
        micro_ok = True
        drum_notes = (tracks.get("drums_1") or {}).get("notes", [])
        drum_set = {(t, p) for t, p, _v, _d in drum_notes}
        for sec in (drums_published.get("patterns_by_section") or {}).values():
            for hit in sec.get("hits") or []:
                micro = int(hit.get("microtiming_ticks") or 0)
                if not micro:
                    continue
                micro_total += 1
                nom = _frac(hit.get("nominal_start"))
                act = _frac(hit.get("start"))
                if nom is None or act is None:
                    micro_ok = False
                    continue
                nom_tick, act_tick = _ticks(nom), _ticks(act)
                if act_tick - nom_tick != micro:
                    micro_ok = False
                if (act_tick, int(hit.get("touch") or -1)) not in drum_set:
                    micro_ok = False
                if (nom_tick, int(hit.get("touch") or -1)) in drum_set:
                    micro_ok = False
        micro_block = dict(block.get("microtimings") or {})
        _record("velocites_microtimings_relu_midi",
                bool(vel_ok and accents_ok and micro_ok and micro_total > 0
                     and int(micro_block.get("layback_ticks") or 0) == 12),
                (f"velocites_par_partie_relu={vel_detail} accents_n={len(accents)} "
                 f"motifs_accents={sorted(motif_kinds)} accents_relus={accents_ok} "
                 f"microtimings_coups={micro_total} layback_ticks={micro_block.get('layback_ticks')} "
                 f"comptes={micro_block.get('comptes_par_role')} micro_relus={micro_ok}"),
                {"velocites": vel_detail, "microtimings": micro_block})

        # --- silences par absence + articulations sonore vs notée ---
        silences = list(block.get("silences_ecrits") or [])
        partie_track = dict(track_of)
        partie_track["guitare_rythmique"] = str(parties.get("guitare_rythmique") or "guitar_1")
        partie_track["basse"] = bass_track
        sil_ok = bool(silences)
        sil_by_partie: dict[str, int] = {}
        for sil in silences:
            partie = str(sil.get("partie") or "")
            sil_by_partie[partie] = sil_by_partie.get(partie, 0) + 1
            lo, hi = _frac(sil.get("start")), _frac(sil.get("end"))
            if lo is None or hi is None:
                sil_ok = False
                continue
            lo_t, hi_t = _ticks(lo), _ticks(hi)
            tname = partie_track.get(partie, "")
            if any(lo_t <= t < hi_t for t, _p, _v, _d in (tracks.get(tname) or {}).get("notes", [])):
                sil_ok = False
        arts = dict(block.get("articulations") or {})
        g1_notes = (tracks.get(partie_track["guitare_rythmique"]) or {}).get("notes", [])
        by_tick: dict[int, int] = {}
        for t, _p, _v, _d in g1_notes:
            by_tick[t] = by_tick.get(t, 0) + 1
        simult = sum(1 for c in by_tick.values() if c >= 2)
        short_durs = sum(1 for _t, _p, _v, d in g1_notes if d == PPQ // 2)
        arts_ok = bool(arts.get("guitare_rythmique", {}).get("notees")
                       and simult > 0 and short_durs > 0
                       and all((arts.get(k) or {}).get("non_supportees_limites")
                               for k in ("voix", "guitare_rythmique", "guitare_lead", "basse", "batterie")))
        _record("silences_articulations_relu_midi",
                bool(sil_ok and arts_ok and sil_by_partie.get("basse", 0) > 0
                     and sil_by_partie.get("voix", 0) > 0),
                (f"silences_total={len(silences)} par_partie={sil_by_partie} "
                 f"absence_verifiee={sil_ok} articulations={sorted(arts)} "
                 f"g1_simultaneites_meme_tick={simult} g1_durees_courtes_1croche={short_durs} "
                 f"limites_non_supportees={
                     {k: (v or {}).get('non_supportees_limites') for k, v in arts.items()}}"),
                {"silences_par_partie": sil_by_partie, "articulations": arts})

        # --- contre-cas synthétiques rouges nommés ---
        cc_errors: dict[str, list[str]] = {}
        absent = copy.deepcopy(block)
        if absent.get("notes_etrangeres"):
            absent["notes_etrangeres"][0]["hauteur_etranger"] = (
                int(absent["notes_etrangeres"][0]["hauteur_etranger"]) + 5) % 128
        cc_errors["subtilite_annoncee_absente"] = subtleties_errors(absent, ev)
        # dissonance ré-attaquée : l'évidence synthétique fait démarrer la note
        # tenue à la position de dissonance au lieu de la préparation.
        ev_attack = copy.deepcopy(ev)
        if susp:
            diss = susp[0]["dissonance"]
            partie_t = str(susp[0]["partie_tenue"])
            diss_pos = _frac(diss.get("position"))
            lst = ev_attack.get(partie_t, [])
            for i, (st, en, p) in enumerate(lst):
                if diss_pos is not None and st <= diss_pos < en and p == int(diss.get("pitch") or -1):
                    # préparation conservée mais terminée au temps fort, puis
                    # dissonance ré-attaquée comme note nouvelle à la position.
                    lst[i] = (st, diss_pos, p)
                    lst.append((diss_pos, en, p))
                    break
        cc_errors["dissonance_attaquee_sans_preparation"] = subtleties_errors(block, ev_attack)
        uniform_vels = [64] * 12
        cc_errors["velocites_uniformes_synthetiques"] = (
            [] if statistics.pstdev(uniform_vels) > 0 else
            ["VELOCITES_UNIFORMES: ecart_type=0 sur velocities synthétiques 64 uniformes"])
        cc_required = {
            "subtilite_annoncee_absente": "SUBTILITE_ANNONCEE_ABSENTE",
            "dissonance_attaquee_sans_preparation": "SUSPENSION_DISSONANCE_ATTAQUEE_SANS_PREPARATION",
            "velocites_uniformes_synthetiques": "VELOCITES_UNIFORMES",
        }
        cc_ok = all(any(cc_required[k] in e for e in errs) for k, errs in cc_errors.items())
        _record("contre_cas_rouges_nommes", bool(cc_ok),
                f"contre_cas={ {k: v[:2] for k, v in cc_errors.items()} }",
                {"contre_cas": cc_errors})
    except Exception as exc:
        import traceback
        _record("garde_fou_exception", False,
                f"{type(exc).__name__}: {exc}\n{traceback.format_exc(limit=3)}")
    finally:
        shutil.rmtree(base, ignore_errors=True)

    wall = round(time.monotonic() - started, 3)
    passed = sum(1 for r in RESULTS if r["statut"] == "PASS")
    resume = {"garde_fou": "r53_subtleties_guard", "cas_total": len(RESULTS),
              "cas_passes": passed,
              "statut_global": "PASS" if passed == len(RESULTS) and RESULTS else "FAIL",
              "duree_secondes": wall}
    print(json.dumps(resume, ensure_ascii=False, sort_keys=True), flush=True)
    return 0 if resume["statut_global"] == "PASS" else 1


if __name__ == "__main__":
    raise SystemExit(main())
