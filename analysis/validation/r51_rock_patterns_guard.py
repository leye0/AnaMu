"""Garde-fou r51 — patterns rock nommes (riff, batterie complete, basse pontee, chanson).

Script borne rejouable en commande unique (pas de suite pytest, cf. AGENTS.md) :

    timeout 300 python3 analysis/validation/r51_rock_patterns_guard.py --countercase

Chemin reel : Intent (form=song) -> plan -> generate_realisation -> export MIDI
relu type 1. Cas :

1. ``structure_chanson`` — gabarit song nomme au plan, positions
   intro/couplet/refrain/bridge/refrain retrouvee aux section_id publies,
   jamais promu section detectee.
2. ``riff_occurrences`` — riff present dans >=80% des mesures concernees
   (sections a patron riff declare pour la guitare) ; occurrences publiees
   aux positions exactes (section, creneau, start, onsets, hauteurs,
   degres) ; cellule riff identique (degres) et variations nommees
   (transposition / augmentation / fragmentation) presentes et distinctes.
3. ``batterie_complete_canal9`` — patrons rock_intro/couplet/refrain/bridge
   distincts contenant kick 36 + snare 38 + hi-hat 42/46, relus sur le
   canal 9 de l'export type 1 (touches nominales GM1).
4. ``basse_pontee_liee`` — basse pontee en octaves (pas de nappe tenue),
   hauteurs et onsets publies, racine = racine du riff par creneau et
   onsets identiques au riff a 8 croches.
5. ``contre_cas_une_seule_touche`` (--countercase) — un patron batterie
   reduit a une seule touche reperee (38 seul) doit produire le rouge
   nomme ``r51_batterie_une_seule_touche`` : jamais un groove promu.

Sortie JSON par cas + resume ; code 0 ssi tous les cas PASS (et, avec
--countercase, contre-cas detecte nommeement).
Temporaires sous $TMPDIR (defaut .../data/tmp), nettoyes.
"""

from __future__ import annotations

import io
import json
import os
import shutil
import sys
import time
from fractions import Fraction
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
ANALYSIS = REPO / "analysis"
if str(ANALYSIS) not in sys.path:
    sys.path.insert(0, str(ANALYSIS))
os.environ.setdefault("TMPDIR", "/mnt/new-home/leon-linux/home/leon/projects/devagent/data/tmp")

import anamu.application  # noqa: E402,F401

import mido  # noqa: E402

from anamu.composition_generation import RIFF_CELLS, generate_realisation  # noqa: E402
from anamu.composition_intent import build_structured_intent  # noqa: E402
from anamu.composition_plan import build_composition_plan  # noqa: E402

RESULTS: list[dict] = []
SINGLE_TOUCH_RED = "r51_batterie_une_seule_touche"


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


def _build():
    fig = {
        "S1": {"guitar": "riff", "double_bass": "basse_pontee", "drums": "rock_intro"},
        "S2": {"guitar": "riff", "double_bass": "basse_pontee", "drums": "rock_couplet"},
        "S3": {"guitar": "riff_transposition", "double_bass": "basse_pontee", "drums": "rock_refrain"},
        "S4": {"guitar": "riff_fragmentation", "double_bass": "basse_pontee", "drums": "rock_bridge"},
        "S5": {"guitar": "riff_augmentation", "double_bass": "basse_pontee", "drums": "rock_refrain"},
    }
    intent = build_structured_intent(
        style_frame="rock, structure chanson intro couplet refrain bridge",
        form="song",
        instrumentation=["guitar", "double_bass", "drums"],
        duration={"target_seconds": 60}, tonality={"tonic": "A", "mode": "minor"},
        desired_motifs_traits=[], constraints=[],
        acceptance_criteria=["patterns rock r51 relus aux positions publiees"])
    plan = build_composition_plan(
        intent, None,
        {"bars_per_section": 4, "bars_per_chord": 1, "figuration_by_section": fig})
    real = generate_realisation(plan, seed=51)
    return plan, real


def _drum_errors(patterns_by_section: dict) -> list[str]:
    """Erreurs nommees d'un jeu de patrons batterie publies (touches par section)."""
    errors: list[str] = []
    if not patterns_by_section:
        return [SINGLE_TOUCH_RED + ":aucun_patron_publie"]
    for sid, entry in sorted(patterns_by_section.items()):
        if not isinstance(entry, dict):
            errors.append(f"{SINGLE_TOUCH_RED}:{sid}:entree_illisible")
            continue
        touches = {int(t) for t in entry.get("touches_gm1") or []}
        hits_touches = {int(h.get("touch")) for h in entry.get("hits") or []
                        if isinstance(h, dict) and isinstance(h.get("touch"), int)}
        touches |= hits_touches
        if len(touches) < 3 or not ({36, 38} <= touches) or touches.isdisjoint({42, 46}):
            errors.append(
                f"{SINGLE_TOUCH_RED}:{sid}:touches={sorted(touches)} "
                f"(kick36+snare38+hihat42/46 requis, une seule touche reperee = echec)")
    return errors


def _tracks_by_name(midi_bytes: bytes):
    mf = mido.MidiFile(file=io.BytesIO(midi_bytes))
    out = {}
    for track in mf.tracks:
        name = next((m.name for m in track if m.type == "track_name"), None)
        notes = [(int(m.note), int(m.channel)) for m in track
                 if m.type == "note_on" and int(getattr(m, "velocity", 0)) > 0]
        out[str(name)] = notes
    return mf, out


def main() -> int:
    started = time.monotonic()
    countercase = "--countercase" in sys.argv
    base = Path(os.environ["TMPDIR"]) / "r51-rock-patterns-garde-fou"
    shutil.rmtree(base, ignore_errors=True)
    base.mkdir(parents=True, exist_ok=True)
    try:
        plan, real = _build()
        sections = [dict(s) for s in plan.sections]
        keys = [str(s.get("key")) for s in sections]
        _gabarit = {}
        for decision in plan.decisions:
            if isinstance(decision, dict) and decision.get("kind") == "gabarit_annonce":
                _gabarit = decision.get("gabarit") or {}
                break
        expected_keys = ["intro", "couplet", "refrain", "bridge", "refrain"]
        ok_structure = (
            real.status == "proposed" and keys == expected_keys
            and [str(s.get("section_id")) for s in sections] == ["S1", "S2", "S3", "S4", "S5"]
            and _gabarit.get("gabarit") == "song"
            and _gabarit.get("forme_chanson_prouvee_r51") is True
            and _gabarit.get("jamais_promu_section_detectee") is True
            and _gabarit.get("positions_sections") == expected_keys)
        _record("structure_chanson", ok_structure,
                (f"cles={keys} section_ids={[s.get('section_id') for s in sections]} "
                 f"bars={[s.get('bars') for s in sections]} gabarit={ {k: _gabarit.get(k) for k in ('gabarit', 'forme_chanson_prouvee_r51', 'jamais_promu_section_detectee', 'unite_r51')} } "
                 f"statut={real.status} conflits={len(real.conflicts)}"),
                {"conflits": [str(c)[:200] for c in real.conflicts[:5]]})

        rock = (real.metrics.get("rock_patterns") or {})
        occurrences = [o for o in rock.get("occurrences") or [] if isinstance(o, dict)]
        guitar_occ = [o for o in occurrences if o.get("instrument_key") == "guitar"
                      and o.get("kind") == "riff"]
        riff_sections = {"S1", "S2", "S3", "S4", "S5"}
        slots = [dict(s) for s in real.slots]
        concerned_slots = {str(s.get("slot_id")) for s in slots
                           if str(s.get("section_id")) in riff_sections}
        covered_slots = {str(o.get("slot_id")) for o in guitar_occ}
        ratio = (len(concerned_slots & covered_slots) / len(concerned_slots)
                 if concerned_slots else 0.0)
        base_occ = [o for o in guitar_occ if o.get("pattern") == "riff"]
        base_cells = {tuple(o.get("cell_degrees") or []) for o in base_occ}
        patterns_present = sorted({str(o.get("pattern")) for o in guitar_occ})
        positions_ok = all(
            isinstance(o.get("section_id"), str) and isinstance(o.get("slot_id"), str)
            and _frac(o.get("start")) is not None
            and len(o.get("onsets") or []) == len(o.get("pitches") or [])
            and all(_frac(on) is not None for on in o.get("onsets") or [])
            and (o.get("onsets") or [None])[0] == [o["start"][0], o["start"][1]]
            for o in guitar_occ)
        ok_riff = (
            real.status == "proposed" and ratio >= 0.80 and bool(base_occ)
            and base_cells == {tuple(RIFF_CELLS["riff"])}
            and {"riff", "riff_transposition", "riff_augmentation",
                 "riff_fragmentation"} <= set(patterns_present)
            and positions_ok)
        _record("riff_occurrences", ok_riff,
                (f"mesures_concernees={len(concerned_slots)} couvertes={len(concerned_slots & covered_slots)} "
                 f"ratio={ratio:.3f} patrons={patterns_present} cellules_riff={sorted(map(list, base_cells))} "
                 f"occurrences_guitare={len(guitar_occ)} positions_exactes={positions_ok} statut={real.status}"),
                {"occurrences_declared": len(occurrences)})

        drum_published = ((real.metrics.get("drum_patterns") or {}).get("drums_1") or {})
        patterns_by_section = drum_published.get("patterns_by_section") or {}
        drum_errors = _drum_errors(patterns_by_section)
        pattern_names = sorted({str(v.get("pattern")) for v in patterns_by_section.values()
                                if isinstance(v, dict)})
        hit_signatures = {
            tuple(sorted((int(h.get("touch")), tuple(h.get("start") or []))
                         for h in (v.get("hits") or []) if isinstance(h, dict)))
            for v in patterns_by_section.values() if isinstance(v, dict)}
        midi_bytes, _exp = real.export_midi()
        mf, tracks = _tracks_by_name(midi_bytes)
        drum_notes = tracks.get("drums_1") or []
        drum_touches = sorted({n for n, _c in drum_notes})
        drum_channels = sorted({c for _n, c in drum_notes})
        ok_drums = (
            not drum_errors and mf.type == 1 and drum_channels == [9]
            and {36, 38} <= set(drum_touches) and 42 in drum_touches and 46 in drum_touches
            and drum_published.get("canal") == 9
            and len(pattern_names) >= 3 and len(hit_signatures) >= 3
            and {"rock_intro", "rock_couplet", "rock_refrain", "rock_bridge"} <= set(pattern_names))
        _record("batterie_complete_canal9", ok_drums,
                (f"type={mf.type} canaux={drum_channels} touches_relues={drum_touches} "
                 f"patrons={pattern_names} signatures_distinctes={len(hit_signatures)} "
                 f"touches_publiees={drum_published.get('touches_gm1')} erreurs={drum_errors}"),
                {})

        bass_occ = [o for o in occurrences if o.get("kind") == "basse_pontee"]
        riff_by_slot: dict[str, list[dict]] = {}
        for o in guitar_occ:
            riff_by_slot.setdefault(str(o.get("slot_id")), []).append(o)
        bass_ok = bool(bass_occ)
        linked_detail = ""
        for o in bass_occ:
            pitches = [int(p) for p in o.get("pitches") or []]
            root = int(o.get("root_pitch") or 0)
            if pitches != [root, root + 12] * 4 and not (
                    pitches == [root, root - 12] * 4):
                bass_ok = False
                linked_detail += f" hauteurs_non_octaves:{o.get('slot_id')}={pitches}/{root};"
                continue
            slot_riffs = riff_by_slot.get(str(o.get("slot_id"))) or []
            if not slot_riffs or any(int(r.get("root_pc") or -1) != int(o.get("root_pc") or -2)
                                     for r in slot_riffs):
                bass_ok = False
                linked_detail += f" racine_divergente:{o.get('slot_id')};"
                continue
            eight_riffs = [r for r in slot_riffs if len(r.get("onsets") or []) == 8]
            if eight_riffs and any(list(r.get("onsets") or []) != list(o.get("onsets") or [])
                                   for r in eight_riffs):
                bass_ok = False
                linked_detail += f" onsets_divergents:{o.get('slot_id')};"
        _record("basse_pontee_liee", bass_ok and real.status == "proposed",
                (f"occurrences_basse={len(bass_occ)} octaves_racine_onsets_lies_au_riff={bass_ok} "
                 f"present={rock.get('basse_pontee_present')} {linked_detail}"),
                {})

        if countercase:
            fake = {"SX": {"pattern": "rock_couplet", "touches_gm1": [38],
                           "hits": [{"touch": 38, "start": [0, 1]}] * 8}}
            fake_errors = _drum_errors(fake)
            detected = any(SINGLE_TOUCH_RED in e for e in fake_errors)
            _record("contre_cas_une_seule_touche", detected,
                    (f"patron injecte a une seule touche (38 seul) -> {fake_errors} ; "
                     f"rouge nomme {SINGLE_TOUCH_RED} exige, jamais un groove promu"),
                    {})
            fake2 = {"SY": {"pattern": "rock_couplet", "touches_gm1": [42],
                            "hits": [{"touch": 42, "start": [0, 1]}] * 8}}
            detected2 = any(SINGLE_TOUCH_RED in e for e in _drum_errors(fake2))
            _record("contre_cas_charleston_seul", detected2,
                    f"charleston ferme 42 seul -> {_drum_errors(fake2)}", {})
    except Exception as exc:
        import traceback
        _record("garde_fou_exception", False,
                f"{type(exc).__name__}: {exc}\n{traceback.format_exc(limit=3)}")
    finally:
        shutil.rmtree(base, ignore_errors=True)

    wall = round(time.monotonic() - started, 3)
    passed = sum(1 for r in RESULTS if r["statut"] == "PASS")
    resume = {"garde_fou": "r51_rock_patterns_guard", "cas_total": len(RESULTS),
              "cas_passes": passed,
              "statut_global": "PASS" if passed == len(RESULTS) and RESULTS else "FAIL",
              "duree_secondes": wall}
    print(json.dumps(resume, ensure_ascii=False, sort_keys=True), flush=True)
    return 0 if resume["statut_global"] == "PASS" else 1


if __name__ == "__main__":
    raise SystemExit(main())
