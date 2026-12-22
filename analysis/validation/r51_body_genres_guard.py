"""R51 — Garde-fou corps entier moderne/classique (chantier 51).

Relecture indépendante par position du plan publié (``genre_template`` par
section, ``corps_par_position`` enrichi, décisions ``genre_template_section``
+ ``genre_body_template_piece``) et du MIDI réellement généré :

- moderne : forme chanson déclarée instanciée par position
  (intro/couplet/refrain/bridge/refrain sur les sections de l'Intent),
  solo écrit nommé flûte seule >= 4 mesures (autres parties en silence
  vérifié au MIDI), métriques changeantes fonctionnelles relues aux
  signatures de temps du MIDI et aux positions du plan ;
- classique : sonate complète nommée (exposition thèmes en régions tonales
  distinctes, développement motivique, réexposition reprise en tonique),
  thèmes citant par position les unités prouvées motif/phrase/cadence/
  région, cadences et régions relues aux signatures (étiquettes de fin de
  thème/section + classes de hauteurs MIDI du dernier créneau) ;
- ``generic_unproven`` publié par section et <= 25 % du corps entier hors
  queue de cadence citée, pour chaque pièce visée ; tout repli générique
  compte dans le taux, jamais relabelé ; samba/rock sans preuve r50 :
  patrons hors vocabulaire fermé refusés nommément.

Délègue sans l'affaiblir le contrôle r50 (``check_plan_r50`` : retours
congruents, métriques intra-section, silences datés, rôles, gabarit jamais
promu, batterie canal 9).

Usage :
  timeout 300 python3 analysis/validation/r51_body_genres_guard.py
  timeout 300 python3 analysis/validation/r51_body_genres_guard.py --countercase

Aucun réseau, aucun LLM (Intent structuré) ; génération bornée séquentielle
des deux demandes du garde (pas de pièces finales promues : chantier
r51-piece-moderne-classique). Le mode par défaut (ré)écrit
``analysis/examples/r51-corps-moderne-classique.md`` avec les mesures.
"""
from __future__ import annotations

import argparse
import copy
import hashlib
import io
import json
import os
import sys
import time
from fractions import Fraction
from pathlib import Path

HERE = Path(__file__).resolve()
ANALYSIS = HERE.parents[1]
REPO = ANALYSIS.parent
sys.path.insert(0, str(ANALYSIS))
sys.path.insert(0, str(HERE.parent))
os.environ.setdefault(
    "TMPDIR",
    "/mnt/new-home/leon-linux/home/leon/projects/devagent/data/tmp")

from anamu.composition_plan import canonical_figuration_pattern  # noqa: E402
from anamu.composition_vocabulary import load_vocabulary  # noqa: E402
import r50_body_consumption_guard  # noqa: E402

SEUIL_GENERIQUE = 0.25
MODERNE_NOMS = ["intro", "couplet", "refrain", "bridge", "refrain"]
SONATE_NOMS = ["exposition", "developpement", "reexposition"]

MODERNE_INTENT = {
    "style_frame": "piece moderne r51 forme chanson solo flute",
    "form": "rondo",
    "instrumentation_tonic": None,
    "instrumentation": ["flute", "piano", "guitar", "drums"],
    "duration": {"target_seconds": 120, "bars": 40},
    "tonality": {"tonic": "C", "mode": "major"},
    "acceptance_criteria": ["forme chanson et solo relus par position"],
}
# build_structured_intent n'accepte pas instrumentation_tonic=None explicite
MODERNE_INTENT.pop("instrumentation_tonic", None)
MODERNE_PARAMETERS = {
    "bars_per_section": 8, "bars_per_chord": 1,
    "meter_at_slot": {"S2": {"4": {"numerator": 3, "denominator": 4}}},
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

SONATE_INTENT = {
    "style_frame": "sonate classique r51 violon piano Mozart",
    "form": "sonata",
    "instrumentation": ["violin", "piano"],
    "duration": {"target_seconds": 180, "bars": 48},
    "tonality": {"tonic": "G", "mode": "major"},
    "acceptance_criteria": ["forme sonate complete relue par position"],
}
SONATE_PARAMETERS = {
    "bars_per_section": 16, "bars_per_chord": 1,
    "figuration_by_section": {
        "S1": {"violin": "arpege", "piano": "plaque"},
        "S2": {"violin": "passage", "piano": "pulsation"},
        "S3": {"violin": "arpege", "piano": "arpege"},
    },
    "genre_body_template": {
        "kind": "sonate_classique",
        "sections": [
            {"section": "exposition", "nom": "exposition", "themes": [
                {"nom": "theme_1", "start": 0, "end": 8, "region": "tonique"},
                {"nom": "theme_2", "start": 8, "end": 16, "region": "dominante"}]},
            {"section": "developpement", "nom": "developpement", "themes": [
                {"nom": "motif_developpement", "start": 0, "end": 16,
                 "region": "developpement"}]},
            {"section": "reexposition", "nom": "reexposition", "themes": [
                {"nom": "theme_1_reprise", "start": 0, "end": 8, "region": "tonique"},
                {"nom": "theme_2_reprise", "start": 8, "end": 16, "region": "tonique"}]},
        ],
    },
}

DEMANDS = {
    "moderne": {"label": "Piece moderne — forme chanson, solo flute",
                "intent": MODERNE_INTENT, "parameters": MODERNE_PARAMETERS,
                "kind": "moderne_chanson", "noms": MODERNE_NOMS},
    "sonate": {"label": "Sonate classique — violon/piano, Mozart (forme sonate)",
               "intent": SONATE_INTENT, "parameters": SONATE_PARAMETERS,
               "kind": "sonate_classique", "noms": SONATE_NOMS},
}


def build_plan(demand_id: str):
    from anamu.composition_intent import build_structured_intent
    from anamu.composition_plan import build_composition_plan
    spec = DEMANDS[demand_id]
    intent = build_structured_intent(**spec["intent"])
    return build_composition_plan(intent, None, spec["parameters"])


def _tail_len(section: dict, final_cadence: str) -> int:
    # Queue publiée au bloc genre_template du plan (sections réutilisées :
    # leur enregistrement ne porte pas toujours ``closing``) ; repli calculé.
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


def check_plan_r51(plan: dict, vocab, demand_id: str) -> list[str]:
    errors = r50_body_consumption_guard.check_plan_r50(plan, vocab)
    spec = DEMANDS[demand_id]
    if not isinstance(plan, dict):
        return errors + ["R51_PLAN_NON_OBJET"]
    if not plan.get("executable"):
        errors.append("R51_PLAN_NON_EXECUTABLE: plan genre conflicted/non exécutable "
                      f"(statut={plan.get('status')!r})")
    decisions = plan.get("decisions") or []
    piece_decs = [d for d in decisions if d.get("kind") == "genre_body_template_piece"]
    if not piece_decs:
        errors.append("R51_GABARIT_ABSENT: aucune décision genre_body_template_piece")
    elif piece_decs[0].get("genre_kind") != spec["kind"]:
        errors.append(f"R51_GABARIT_KIND: {piece_decs[0].get('genre_kind')!r} != {spec['kind']!r}")
    # Patrons fermés partout (samba/rock injectés = refus nommé).
    for section in plan.get("sections") or []:
        patterns = ((section.get("figuration") or {}).get("patterns_by_part") or {})
        for part_key, pres in patterns.items():
            pat = pres.get("pattern") if isinstance(pres, dict) else pres
            if pat is not None and canonical_figuration_pattern(pat) is None:
                errors.append(f"R51_PATRON_SANS_PREUVE: section {section.get('section_id')} "
                              f"partie {part_key!r} patron {pat!r} hors vocabulaire fermé "
                              "(genre sans preuve, jamais promu par analogie)")
    noms = [s.get("nom_gabarit") for s in plan.get("sections") or []]
    if noms != spec["noms"]:
        errors.append(f"R51_NOMS_GABARIT: {noms} != {spec['noms']} (forme nommée par position)")
    # Taux publié et seuil, recalculés indépendamment.
    rates = generic_rates(plan)
    for row in rates["per_section"]:
        pass
    if rates["generic_share_hors_queue"] is None or rates["generic_share_hors_queue"] > SEUIL_GENERIQUE:
        errors.append(f"R51_TAUX_GENERIQUE: {rates['generic_body_hors_queue']}/"
                      f"{rates['body_slots_hors_queue']} (part "
                      f"{rates['generic_share_hors_queue']}) > seuil {SEUIL_GENERIQUE} "
                      "hors queue de cadence citée")
    from anamu.harmony.pitch import parse_tonic
    tonic_pc = parse_tonic(str((plan.get("intent") or {}).get("tonality", {}).get("tonic") or "C"))
    bpc = int(((plan.get("plan_parameters") or {}).get("effective") or {}).get("bars_per_chord") or 1)
    solo_found = 0
    for section in plan.get("sections") or []:
        sid = section.get("section_id")
        blk = section.get("genre_template") or {}
        corps = section.get("corps_par_position") or []
        hv_corps = ((section.get("instanciation_hv") or {}).get("corps_par_position") or [])
        if [e.get("position") for e in corps] != list(range(len(corps))):
            errors.append(f"R51_CORPS_POSITIONS: section {sid} positions non séquentielles")
        if len(hv_corps) != len(corps):
            errors.append(f"R51_CORPS_HV_DIVERGENT: section {sid} hv={len(hv_corps)} != corps={len(corps)}")
        for entry in corps:
            if entry.get("gabarit_nom") != section.get("nom_gabarit"):
                errors.append(f"R51_CORPS_NOM: section {sid} position {entry.get('position')} "
                              f"gabarit_nom={entry.get('gabarit_nom')!r}")
                break
        # Thèmes : spans, régions, citations par position.
        for theme in blk.get("themes") or []:
            start, end, region = int(theme["start"]), int(theme["end"]), theme["region"]
            want_pc = {"tonique": tonic_pc, "dominante": (tonic_pc + 7) % 12}.get(region)
            if want_pc is not None and theme.get("region_tonic_pc") != want_pc:
                errors.append(f"R51_REGION_PC: section {sid} thème {theme.get('nom')} "
                              f"region_tonic_pc={theme.get('region_tonic_pc')} != {want_pc}")
            for pos in range(start, end):
                if pos >= len(corps):
                    break
                centry = corps[pos]
                ctheme = centry.get("theme") or {}
                if ctheme.get("nom") != theme["nom"] or centry.get("region_tonale") != region:
                    errors.append(f"R51_THEME_POSITION: section {sid} position {pos} "
                                  f"theme={ctheme.get('nom')!r} region={centry.get('region_tonale')!r} "
                                  f"!= {theme['nom']!r}/{region!r}")
                    break
                units = {str(u.get("unit_id")) for u in centry.get("unites_instanciees") or []}
                if "motif_transformation_ordonnee" not in units:
                    errors.append(f"R51_THEME_SANS_MOTIF: section {sid} position {pos} "
                                  "unité motif/transformation non citée par position")
                    break
                if "phrase_hierarchie_harmonique" not in units:
                    errors.append(f"R51_THEME_SANS_PHRASE: section {sid} position {pos} "
                                  "unité phrase non citée par position")
                    break
            if start < len(corps):
                units0 = {str(u.get("unit_id")) for u in corps[start].get("unites_instanciees") or []}
                if "region_tonale_installation_pivot" not in units0:
                    errors.append(f"R51_REGION_SANS_PIVOT: section {sid} thème {theme['nom']} "
                                  "départ sans unité région/pivot citée")
            if end - 1 < len(corps):
                units_end = {str(u.get("unit_id")) for u in corps[end - 1].get("unites_instanciees") or []}
                if "cadence_schema_arrivee" not in units_end:
                    errors.append(f"R51_THEME_SANS_CADENCE: section {sid} thème {theme['nom']} "
                                  "fin sans unité cadence citée")
        if demand_id == "sonate":
            if sid == "S1":
                regs = [t.get("region") for t in blk.get("themes") or []]
                if regs[:2] != ["tonique", "dominante"]:
                    errors.append(f"R51_REGION_NON_DISTINCTE: exposition régions {regs[:2]} "
                                  "(tonique puis dominante distincte requises)")
                if blk.get("themes") and blk["themes"][-1].get("end_label") != "V":
                    errors.append("R51_EXPOSITION_SANS_ARRIVEE_DOMINANTE: dernier thème "
                                  f"exposition end_label={blk['themes'][-1].get('end_label')!r} != 'V'")
            if sid == "S3":
                regs = [t.get("region") for t in blk.get("themes") or []]
                if regs[:2] != ["tonique", "tonique"]:
                    errors.append(f"R51_REEXPOSITION_REGION: réexposition régions {regs[:2]} "
                                  "(reprise tonique requise)")
                for theme in blk.get("themes") or []:
                    for pos in range(int(theme["start"]), int(theme["end"])):
                        if pos >= len(corps):
                            break
                        units = {str(u.get("unit_id")) for u in corps[pos].get("unites_instanciees") or []}
                        if "motif_reprise_exacte" not in units:
                            errors.append(f"R51_THEME_SANS_REPRISE: réexposition position {pos} "
                                          "sans unité motif_reprise_exacte citée par position")
                            break
            if sid == "S1":
                eval_end = (section.get("evaluation") or {}).get("cadence_at_final")
                if eval_end not in ("half", "phrygian_half"):
                    errors.append(f"R51_EXPOSITION_CADENCE: cadence exposition relue "
                                  f"{eval_end!r} != demi-cadence sur dominante attendue")
        # Solo écrit (moderne).
        solo = blk.get("solo_ecrit")
        if solo:
            solo_found += 1
            mesures = int(solo.get("mesures") or 0)
            span = int(solo["end"]) - int(solo["start"])
            if mesures < 4 or span * bpc < 4:
                errors.append(f"R51_SOLO_COURT: section {sid} solo {mesures} mesure(s) "
                              "(>= 4 mesures requises)")
            patterns = ((section.get("figuration") or {}).get("patterns_by_part") or {})
            def _pat(pk):
                pres = patterns.get(pk)
                return pres.get("pattern") if isinstance(pres, dict) else pres
            if solo.get("mode") == "silence_autres":
                bad = [p for p in solo.get("autres_parties") or [] if _pat(p) != "silence"]
                if bad:
                    errors.append(f"R51_SOLO_SILENCE_NON_INSTANCIE: section {sid} parties "
                                  f"{bad} non silencieuses au plan (solo flûte seule requis)")
            elif solo.get("mode") == "accompagnement_nommes":
                bad = [p for p in solo.get("autres_parties") or []
                       if not _pat(p) or _pat(p) == "silence"]
                if bad:
                    errors.append(f"R51_SOLO_ACCOMPAGNEMENT_NON_NOMME: section {sid} parties "
                                  f"{bad} sans accompagnement nommé déclaré")
            for pos in range(int(solo["start"]), int(solo["end"])):
                if pos >= len(corps):
                    break
                centry = corps[pos]
                if not centry.get("solo_ecrit"):
                    errors.append(f"R51_SOLO_POSITION_ABSENTE: section {sid} position {pos} "
                                  "sans solo_ecrit au corps publié")
                    break
                units = {str(u.get("unit_id")) for u in centry.get("unites_instanciees") or []}
                if "r50_echanges_reciproques_alternance_prouvee" not in units:
                    errors.append(f"R51_SOLO_SANS_PREUVE: section {sid} position {pos} "
                                  "sans alternance prouvée r50 citée (solo écrit)")
                    break
    if demand_id == "moderne" and solo_found != 1:
        errors.append(f"R51_SOLO_ABSENT: {solo_found} solo écrit nommé (exactement 1 requis)")
    return errors


check_plan_r50_r51 = check_plan_r51


# --------------------------------------------------------------------------- #
# Relecture MIDI indépendante (mido, octets du produit)
# --------------------------------------------------------------------------- #
def _parse_midi(data: bytes) -> dict:
    import mido
    mf = mido.MidiFile(file=io.BytesIO(data))
    ppq = mf.ticks_per_beat
    tracks: dict[str, list[dict]] = {}
    meters: set[tuple[int, int, int]] = set()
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
            elif msg.type in ("note_off",) or (msg.type == "note_on" and msg.velocity == 0):
                start = open_notes.pop((msg.channel, getattr(msg, "note", -1)), None)
                if start is not None:
                    notes.append({"start_tick": start, "end_tick": tick,
                                  "pitch": msg.note, "channel": msg.channel})
        tracks[name or f"track@{len(tracks)}"] = notes
    return {"ppq": ppq, "tracks": tracks, "meters": sorted(meters),
            "sha256": hashlib.sha256(data).hexdigest(), "bytes": len(data)}


def _frac(pair) -> Fraction:
    return Fraction(int(pair[0]), int(pair[1]))


def check_midi_r51(plan_obj, realisation, midi_info: dict, demand_id: str) -> list[str]:
    errors: list[str] = []
    ppq = midi_info["ppq"]
    slots = list(realisation.slots)
    # Index position dans section pour chaque slot global.
    by_section: dict[str, list[dict]] = {}
    for slot in slots:
        by_section.setdefault(str(slot.get("section_id")), []).append(slot)
    plan = plan_obj.to_dict()
    if demand_id == "moderne":
        # Solo : flûte seule sur le span, silences des autres vérifiés au MIDI.
        for section in plan.get("sections") or []:
            solo = ((section.get("genre_template") or {}).get("solo_ecrit") or None)
            if not solo:
                continue
            sec_slots = by_section.get(str(section.get("section_id")), [])
            start_q = _frac(sec_slots[int(solo["start"])]["start"])
            last = sec_slots[int(solo["end"]) - 1]
            end_q = _frac(last["start"]) + _frac(last["duration"])
            t0, t1 = start_q * ppq, end_q * ppq
            counts = {}
            for tname, notes in midi_info["tracks"].items():
                counts[tname] = sum(1 for nd in notes
                                    if nd["start_tick"] < t1 and nd["end_tick"] > t0)
            solo_track = f"{solo['partie']}_1"
            if counts.get(solo_track, 0) <= 0:
                errors.append(f"R51_MIDI_SOLO_ABSENT: piste {solo_track!r} sans note sur "
                              "le span solo MIDI")
            for tname, cnt in counts.items():
                if tname != solo_track and cnt > 0 and not tname.startswith("track@"):
                    errors.append(f"R51_MIDI_SOLO_NON_SEUL: piste {tname!r} {cnt} note(s) "
                                  f"sur le span solo {solo_track!r} (silence vérifié requis)")
        # Métriques fonctionnelles : signatures MIDI aux changements du plan.
        meter_changes = (realisation.document.payload.get("meter") or {}).get("meter_changes") or []
        midi_meters = set(midi_info["meters"])
        for change in meter_changes:
            tick = int(_frac(change["start_quarters"]) * ppq)
            want = (tick, int(change["numerator"]), int(change["denominator"]))
            if want not in midi_meters:
                errors.append(f"R51_MIDI_METRIQUE_ABSENTE: signature {want} absente du MIDI "
                              f"(changements plan : {[(c.get('start_quarters'), c.get('numerator'), c.get('denominator')) for c in meter_changes]})")
        # Changement intra-section déclaré relu à la position.
        declared_intra = []
        for section in plan.get("sections") or []:
            sec_slots = by_section.get(str(section.get("section_id")), [])
            for pos_key, meter in (section.get("meter_at_slot") or {}).items():
                pos = int(pos_key)
                tick = int(_frac(sec_slots[pos]["start"]) * ppq)
                declared_intra.append((tick, int(meter["numerator"]), int(meter["denominator"])))
        for want in declared_intra:
            if want not in midi_meters:
                errors.append(f"R51_MIDI_METRIQUE_INTRA_ABSENTE: signature intra-section "
                              f"{want} absente du MIDI")
    if demand_id == "sonate":
        # Signatures de fin de thème : cordeau MIDI du dernier créneau du
        # thème 2 d'exposition (arrivée dominante) et créneau final (tonique).
        checks = []
        expo = plan["sections"][0]
        theme2_end = int(expo["genre_template"]["themes"][-1]["end"]) - 1
        checks.append(("R51_MIDI_EXPOSITION_DOMINANTE", "S1", theme2_end,
                       int((plan.get("harmonic_trajectory") or {}).get("roles", {}).get("dominant_root_pc") or -1)))
        # Racine dominante relue depuis le slot produit (pas depuis le plan).
        sec_slots = by_section.get("S1", [])
        slot_last = sec_slots[theme2_end]
        def _slot_pcs_in_midi(section_id, pos):
            s = by_section[section_id][pos]
            t0 = _frac(s["start"]) * ppq
            t1 = t0 + _frac(s["duration"]) * ppq
            pcs = set()
            for tname, notes in midi_info["tracks"].items():
                for nd in notes:
                    if nd["start_tick"] < t1 and nd["end_tick"] > t0 and nd["channel"] != 9:
                        pcs.add(nd["pitch"] % 12)
            return pcs, s
        pcs_theme2, slot_t2 = _slot_pcs_in_midi("S1", theme2_end)
        want_pcs = {int(p) % 12 for p in slot_t2.get("pcs") or []}
        if not pcs_theme2 or not pcs_theme2.issubset(want_pcs):
            errors.append(f"R51_MIDI_EXPOSITION_DOMINANTE: pcs MIDI {sorted(pcs_theme2)} "
                          f"hors signature du créneau {slot_t2.get('chord_label')!r} {sorted(want_pcs)}")
        if int(slot_t2.get("root_pc") or -1) not in pcs_theme2:
            errors.append("R51_MIDI_EXPOSITION_SANS_RACINE: racine dominante absente des pcs MIDI")
        final_slots = by_section.get("S3", [])
        pcs_final, slot_final = _slot_pcs_in_midi("S3", len(final_slots) - 1)
        want_final = {int(p) % 12 for p in slot_final.get("pcs") or []}
        if not pcs_final or not pcs_final.issubset(want_final):
            errors.append(f"R51_MIDI_FINALE_TONIQUE: pcs MIDI {sorted(pcs_final)} hors "
                          f"signature finale {slot_final.get('chord_label')!r} {sorted(want_final)}")
        if slot_final.get("chord_label") != "I":
            errors.append(f"R51_MIDI_FINALE_ETIQUETTE: étiquette finale "
                          f"{slot_final.get('chord_label')!r} != 'I'")
        cad = (plan["sections"][2].get("evaluation") or {}).get("cadence_at_final")
        if cad not in ("authentic", "perfect_authentic", "imperfect_authentic"):
            errors.append(f"R51_CADENCE_FINALE: cadence relue {cad!r} != authentique")
    return errors


def _countercases(modern_plan: dict, sonata_plan: dict, vocab) -> dict[str, list[str]]:
    out: dict[str, list[str]] = {}
    # 1. Solo retiré du bloc publié.
    bad = copy.deepcopy(modern_plan)
    for sec in bad["sections"]:
        if (sec.get("genre_template") or {}).get("solo_ecrit"):
            sec["genre_template"]["solo_ecrit"] = None
            for e in sec.get("corps_par_position") or []:
                e["solo_ecrit"] = None
    out["solo_retire"] = check_plan_r51(bad, vocab, "moderne")
    # 2. Silence des autres parties défait au plan (piano plaque sur le bridge).
    bad = copy.deepcopy(modern_plan)
    for sec in bad["sections"]:
        if (sec.get("genre_template") or {}).get("solo_ecrit"):
            sec["figuration"]["patterns_by_part"]["piano"]["pattern"] = "plaque"
    out["solo_silence_defait"] = check_plan_r51(bad, vocab, "moderne")
    # 3. Région du thème 2 d'exposition repeinte en tonique (renommage).
    bad = copy.deepcopy(sonata_plan)
    expo = bad["sections"][0]
    expo["genre_template"]["themes"][1]["region"] = "tonique"
    expo["genre_template"]["themes"][1]["region_tonic_pc"] = 7
    for e in expo.get("corps_par_position") or []:
        if int(e.get("position") or 0) >= 8:
            e["region_tonale"] = "tonique"
            if e.get("theme"):
                e["theme"]["region"] = "tonique"
    out["region_repeinte"] = check_plan_r51(bad, vocab, "sonate")
    # 4. Citations de reprise retirées de la réexposition.
    bad = copy.deepcopy(sonata_plan)
    reexp = bad["sections"][2]
    for e in reexp.get("corps_par_position") or []:
        e["unites_instanciees"] = [u for u in (e.get("unites_instanciees") or [])
                                   if u.get("unit_id") != "motif_reprise_exacte"]
    out["reprise_sans_citation"] = check_plan_r51(bad, vocab, "sonate")
    # 5. Patron samba injecté (genre sans preuve promu).
    bad = copy.deepcopy(modern_plan)
    bad["sections"][0]["figuration"]["patterns_by_part"]["drums"]["pattern"] = "samba"
    out["patron_samba"] = check_plan_r51(bad, vocab, "moderne")
    # 6. Générique repeint en retour prouvé sans dominante gouvernée (r50).
    # r52 : les rotations prouvées ont vidé generic_unproven_slots ; le
    # contre-cas repeint inconditionnellement la position 0 en « retour »
    # sans dominante gouvernée précédente — incongruence exigée par r50.
    bad = copy.deepcopy(modern_plan)
    sec = bad["sections"][0]
    i = 0
    sec["label_origins"][i] = {
        "origin": "vocabulary", "unit_id": "r49_continuation_retour_contextuels",
        "concept_id": "form.harmonic_return_context",
        "evidence_ref": {"path": "analysis/examples/contextual-continuation-execution.md",
                         "line": 3, "concept_id": "form.harmonic_return_context"},
        "combinatoire_gouvernante": "retour_dominante_tonique"}
    sec["generic_unproven_slots"] = [g for g in (sec.get("generic_unproven_slots") or []) if g != i]
    sec["corps_par_position"][i]["statut_etiquette"] = "prouve"
    sec["corps_par_position"][i]["combinatoire_gouvernante"] = "retour_dominante_tonique"
    sec["corps_par_position"][i]["motif_generique"] = None
    sec["instanciation_hv"]["corps_par_position"] = sec["corps_par_position"]
    hv = sec["instanciation_hv"]
    hv["compteur_corps_prouve"] = int(hv.get("compteur_corps_prouve") or 0) + 1
    hv["compteur_corps_generique"] = max(0, int(hv.get("compteur_corps_generique") or 0) - 1)
    out["generique_relabelise"] = check_plan_r51(bad, vocab, "moderne")
    return out


COUNTERCASE_REQUIREMENTS = {
    "solo_retire": "R51_SOLO_ABSENT",
    "solo_silence_defait": "R51_SOLO_SILENCE_NON_INSTANCIE",
    "region_repeinte": "R51_REGION_NON_DISTINCTE",
    "reprise_sans_citation": "R51_THEME_SANS_REPRISE",
    "patron_samba": "R51_PATRON_SANS_PREUVE",
    "generique_relabelise": "R50_RENOMMAGE_GENERIQUE",
}


def _publish_example(results: dict) -> None:
    lines = [
        "# R51 — Corps entier moderne et classique : forme chanson + solo écrit, sonate Mozart gouvernée par les unités prouvées",
        "",
        "Garde-fou borné `analysis/validation/r51_body_genres_guard.py` (mode par défaut) : deux demandes sur le code produit "
        "(`composition_plan` paramètre `genre_body_template`, `composition_generation`), plans relus par position, MIDI "
        "générés puis relus indépendamment (mido). Gabarits déclarés au plan, jamais détectés ; samba/rock sans preuve r50, "
        "jamais promus par analogie (patron hors vocabulaire fermé refusé). Pièces finales : tâche suivante r51-piece-moderne-classique.",
        "",
    ]
    for demand_id, res in results.items():
        r = res["rates"]
        lines += [
            f"## {res['label']}",
            "",
            f"- Plan exécutable, réalisation `{res['realisation_status']}`, MIDI {res['midi']['bytes']} o "
            f"(sha256 `{res['midi']['sha256']}`), signatures de temps MIDI `{res['midi']['meters']}`.",
            f"- Forme nommée par position : `{res['noms']}`.",
            f"- generic_unproven corps entier hors queue de cadence citée : "
            f"**{r['generic_body_hors_queue']}/{r['body_slots_hors_queue']} "
            f"({r['generic_share_hors_queue']})** (seuil ≤ {SEUIL_GENERIQUE}) ; "
            f"total brut {r['generic']}/{r['slots']}.",
            "",
            "| Section | Nom gabarit | Créneaux | Génériques | Queue citée | Génériques corps (hors queue) | Slots corps |",
            "|---|---:|---:|---:|---|---:|---:|",
        ]
        for row in r["per_section"]:
            lines.append(f"| `{row['section_id']}` | {row['nom']} | {row['slots']} | {row['generic']} "
                         f"`{row['generic_positions']}` | {row['tail_len']} `{row['tail_labels']}` | "
                         f"{row['generic_body_hors_queue']} `{row['generic_body_positions']}` | "
                         f"{row['body_slots_hors_queue']} |")
        lines += ["", f"- Détail genre : `{json.dumps(res['genre_detail'], ensure_ascii=False)}`", ""]
        if res.get("solo_midi"):
            lines += [f"- Solo MIDI : `{json.dumps(res['solo_midi'], ensure_ascii=False)}`", ""]
        if res.get("signatures"):
            lines += [f"- Signatures relues : `{json.dumps(res['signatures'], ensure_ascii=False)}`", ""]
    lines += [
        "## Limites",
        "",
        "- Formes déclarées au plan (paramètre `genre_body_template`), jamais détectées dans une œuvre ; "
        "samba/rock sans preuve (extension_r50 du vocabulaire) : aucun patron ni pièce promus.",
        "- Le taux hors queue exclut uniquement la queue de cadence citée par section (derniers créneaux "
        "gouvernés par `cadence_schema_arrivee`) ; tout le reste du corps compte, repli générique inclus.",
        "- Aucune acceptation musicale revendiquée : écoute et pièces finales relèvent de la tâche suivante.",
        "",
    ]
    out = ANALYSIS / "examples" / "r51-corps-moderne-classique.md"
    out.write_text("\n".join(lines), encoding="utf-8")


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--countercase", action="store_true")
    args = ap.parse_args()
    vocab = load_vocabulary()
    if args.countercase:
        modern = build_plan("moderne").to_dict()
        sonata = build_plan("sonate").to_dict()
        base_errors = check_plan_r51(modern, vocab, "moderne") + check_plan_r51(sonata, vocab, "sonate")
        if base_errors:
            print("ROUGE garde-fou r51_body (base avant contre-cas) :")
            for e in base_errors:
                print(" -", e)
            return 1
        failures = []
        for name, errs in _countercases(modern, sonata, vocab).items():
            required = COUNTERCASE_REQUIREMENTS.get(name)
            if errs and required and any(required in e for e in errs):
                print(f"ROUGE (attendu) contre-cas {name} : {required}")
            else:
                failures.append(name)
                print(f"VERT INATTENDU contre-cas {name} : requis {required!r}, obtenu {errs!r}")
        if failures:
            print(f"ROUGE garde-fou r51_body --countercase : contre-cas non détectés {failures}")
            return 1
        print("VERT garde-fou r51_body --countercase : tous les contre-cas détectés nommément.")
        return 0

    from anamu.composition_generation import generate_realisation
    results: dict[str, dict] = {}
    all_errors: list[str] = []
    started = time.monotonic()
    for demand_id in ("moderne", "sonate"):
        spec = DEMANDS[demand_id]
        plan_obj = build_plan(demand_id)
        plan = plan_obj.to_dict()
        errs = check_plan_r51(plan, vocab, demand_id)
        if errs:
            all_errors += [f"{demand_id}: {e}" for e in errs]
            continue
        realisation = generate_realisation(plan_obj, seed=7 if demand_id == "moderne" else 3)
        if realisation.status != "proposed":
            all_errors.append(f"{demand_id}: réalisation {realisation.status!r} "
                              f"conflits={[c.get('kind') for c in realisation.conflicts]}")
            continue
        data, _report = realisation.export_midi()
        midi_info = _parse_midi(data)
        merrs = check_midi_r51(plan_obj, realisation, midi_info, demand_id)
        # Métriques solo du générateur relues en regard.
        solo_spans = realisation.metrics.get("solo_ecrit_spans") or []
        for span in solo_spans:
            if span.get("mode") == "silence_autres" and not span.get("verified"):
                merrs.append(f"R51_GENERATION_SOLO_NON_VERIFIE: {span}")
        if merrs:
            all_errors += [f"{demand_id}: {e}" for e in merrs]
            continue
        genre_detail = []
        for section in plan.get("sections") or []:
            blk = section.get("genre_template") or {}
            genre_detail.append({
                "section_id": section.get("section_id"), "key": section.get("key"),
                "nom": blk.get("nom"),
                "themes": [{"nom": t.get("nom"), "start": t.get("start"), "end": t.get("end"),
                            "region": t.get("region"), "region_tonic_pc": t.get("region_tonic_pc"),
                            "end_label": t.get("end_label")} for t in blk.get("themes") or []],
                "solo_ecrit": blk.get("solo_ecrit"), "meter_changes": blk.get("meter_changes") or [],
                "evaluation_cadence": (section.get("evaluation") or {}).get("cadence_at_final"),
                "labels": section.get("chord_labels") or [],
            })
        results[demand_id] = {
            "label": spec["label"], "rates": generic_rates(plan),
            "noms": [s.get("nom_gabarit") for s in plan.get("sections") or []],
            "realisation_status": realisation.status,
            "midi": {"bytes": midi_info["bytes"], "sha256": midi_info["sha256"],
                     "meters": midi_info["meters"],
                     "tracks": {k: len(v) for k, v in midi_info["tracks"].items()}},
            "genre_detail": genre_detail,
            "solo_midi": solo_spans or None,
            "signatures": ({"meter_changes_plan": (realisation.document.payload.get("meter") or {}).get("meter_changes") or []}
                           if demand_id == "moderne" else
                           {"exposition_end_label": genre_detail[0]["themes"][-1]["end_label"],
                            "finale_cadence": genre_detail[2]["evaluation_cadence"]}),
        }
        print(f"{demand_id}: VERT plan+MIDI, génériques corps "
              f"{results[demand_id]['rates']['generic_body_hors_queue']}/"
              f"{results[demand_id]['rates']['body_slots_hors_queue']} "
              f"({results[demand_id]['rates']['generic_share_hors_queue']}), "
              f"MIDI {midi_info['bytes']} o, mesures={midi_info['meters']}")
    if all_errors:
        print("ROUGE garde-fou r51_body :")
        for e in all_errors:
            print(" -", e)
        return 1
    if len(results) != 2:
        print(f"ROUGE garde-fou r51_body : demandes traitées {sorted(results)} != 2")
        return 1
    _publish_example(results)
    print(f"VERT garde-fou r51_body : moderne+sonate relus plan+MIDI, "
          f"exemple publié analysis/examples/r51-corps-moderne-classique.md, "
          f"wall={time.monotonic() - started:.2f} s.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
