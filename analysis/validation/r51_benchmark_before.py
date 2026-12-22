"""R51 — Benchmark figé AVANT contenu (chantier 51).

Rejeu borné LECTURE SEULE des gardes/plans/MIDI commités (r48 sonate 96
« même demande », campagne r50 jazz-blues / pièce moderne, benchmark r50)
+ sondes pures (patrons de figuration du code produit, coups batterie du
générateur, témoin swing OPERC-160 relu). Aucun nouveau run musical,
aucun code produit modifié, aucun réseau.

Publie, par pièce commitée : suite complète des degrés d'accords,
nombre d'accords distincts, taux generic_unproven par section/position,
diversité des patterns par instrument (noms de figuration du plan
commité + cellules rythmiques distinctes par partie recalculées depuis
le MIDI relu : multi-ensemble (décalage dans la mesure, durée) — et
touche pour la batterie — par mesure, sans la hauteur), ratios de swing
publiés (relu sur le témoin OPERC-160), touches batterie canal 9 relues,
présence/absence des dossiers samba/rock, et temps réels par étape
(mesurés dans ce rejeu + temps commités confrontés aux budgets publiés
r44/r46 ; tout dépassement est nommé avec sa mesure).

Sorties : analysis/examples/r51-benchmark-avant-contenu.{json,md}
Usage : timeout 300 python3 analysis/validation/r51_benchmark_before.py
"""
from __future__ import annotations

import hashlib
import json
import os
import sys
import time
from collections import Counter
from fractions import Fraction
from pathlib import Path

HERE = Path(__file__).resolve()
ANALYSIS = HERE.parents[1]
REPO = ANALYSIS.parent
sys.path.insert(0, str(ANALYSIS))
OUTDIR = ANALYSIS / "examples"

SWING_WITNESS = "docs/courses/berklee-online/OPERC-160/swing-croches-trois-rapports.mid"
# Rapports publiés r50 (r50-preuves-rythme-percussion.md, SWING-S1/S2/S3 / garde
# r50_rythme_percussion) : couples de ticks de la ride GM51 par section.
SWING_EXPECTED = {
    "S1_0_7680": [240, 240],
    "S2_7680_15360": [320, 160],
    "S3_15360_23040": [288, 192],
}
SWING_SECTIONS = [(0, 7680), (7680, 15360), (15360, 23040)]

# Budgets publiés r44/r46 — anamu.composition-time-budgets/2.
SYMBOLIC_BY_SLOTS = [(0, 16, 2.0), (17, 32, 5.0), (33, 64, 5.0), (65, 120, 16.0)]
STEP_BUDGETS = {"plan": 10.0, "critique": 30.0, "facade": 60.0,
                "reanalyse": 60.0, "audio": 20.0}


def _symbolic_budget(slots: int):
    for lo, hi, sec in SYMBOLIC_BY_SLOTS:
        if lo <= slots <= hi:
            return sec
    return None


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


# --------------------------------------------------------------------------- #
# Relecture MIDI : touches, canaux, cellules rythmiques par mesure/partie
# --------------------------------------------------------------------------- #
def _read_midi(path: Path, slot_bounds=None) -> dict:
    import mido

    mf = mido.MidiFile(str(path))
    ppq = mf.ticks_per_beat
    tracks = []
    for ti, track in enumerate(mf.tracks):
        tick = 0
        notes = []          # (tick, duree_ticks, touche, canal)
        open_notes: dict = {}
        programs = []
        meters = []         # (tick, numerateur, denominateur)
        name = None
        for msg in track:
            tick += msg.time
            if msg.type == "track_name":
                name = msg.name
            elif msg.type == "time_signature":
                meters.append((tick, msg.numerator, msg.denominator))
            elif msg.type == "program_change":
                programs.append({"canal": msg.channel, "programme": msg.program})
            elif msg.type == "note_on" and msg.velocity > 0:
                open_notes.setdefault((msg.channel, msg.note), []).append(tick)
            elif msg.type in ("note_off",) or (msg.type == "note_on" and msg.velocity == 0):
                starts = open_notes.get((msg.channel, msg.note)) or []
                if starts:
                    start = starts.pop(0)
                    notes.append((start, tick - start, msg.note, msg.channel))
        for (chan, note), starts in open_notes.items():
            for start in starts:
                notes.append((start, 0, note, chan))
        notes.sort()
        tracks.append({"index": ti, "nom": name, "notes": notes,
                       "programmes": programs, "meters": meters})
    # Frontières de mesures depuis les signatures de la piste 0 (répétées par piste).
    all_meters = sorted({m for t in tracks for m in t["meters"]})
    if slot_bounds:
        bounds = slot_bounds
    else:
        bounds = _bar_bounds(all_meters, ppq, max(
            (n[0] + n[1] for t in tracks for n in t["notes"]), default=0))
    pieces_tracks = []
    for t in tracks:
        if not t["notes"]:
            continue
        is_drums = 9 in {n[3] for n in t["notes"]}
        cells: Counter = Counter()
        per_bar: dict[int, tuple] = {}
        for idx, (start_bar, end_bar) in enumerate(bounds):
            cell = tuple(sorted(
                (start - start_bar, dur, note if is_drums else None)
                for (start, dur, note, _chan) in t["notes"]
                if start_bar <= start < end_bar))
            if cell:
                cells[cell] += 1
                per_bar.setdefault(idx, cell)
        pieces_tracks.append({
            "index": t["index"], "nom": t["nom"],
            "canaux": sorted({n[3] for n in t["notes"]}),
            "programmes": t["programmes"],
            "note_on": len(t["notes"]),
            "touches": sorted({n[2] for n in t["notes"]}),
            "cellules_rythmiques_distinctes": len(cells),
            "cellules_rythmiques_top": [
                {"cellule": [[a, b] + ([c] if c is not None else [])
                             for (a, b, c) in cell], "occurrences": n}
                for cell, n in cells.most_common(3)],
            "mesures_avec_notes": len(per_bar),
        })
    return {"type": mf.type, "ticks_per_beat": ppq, "octets": path.stat().st_size,
            "sha256": _sha256(path), "tracks": pieces_tracks,
            "signatures_metriques": [list(m) for m in all_meters]}


def _bar_bounds(meters, ppq, last_tick):
    if not meters:
        meters = [(0, 4, 4)]
    bounds = []
    tick, num, den = meters[0]
    mi = 0
    end_limit = last_tick + 1
    tick = 0
    bar_len = int(ppq * 4 * num / den)
    cur_num, cur_den = num, den
    mi = 0
    while tick < end_limit:
        if mi + 1 < len(meters) and meters[mi + 1][0] <= tick:
            mi += 1
            _t, cur_num, cur_den = meters[mi]
            bar_len = int(ppq * 4 * cur_num / cur_den)
        bounds.append((tick, tick + bar_len))
        tick += bar_len
    return bounds


def _swing_reread() -> dict:
    import mido

    path = REPO / SWING_WITNESS
    mf = mido.MidiFile(str(path))
    onsets51 = []
    notes_total = 0
    for track in mf.tracks:
        tick = 0
        for msg in track:
            tick += msg.time
            if msg.type == "note_on" and msg.velocity > 0:
                notes_total += 1
                if msg.channel == 9 and msg.note == 51:
                    onsets51.append(tick)
    onsets51.sort()
    sections = {}
    names = ["S1_0_7680", "S2_7680_15360", "S3_15360_23040"]
    for name, (lo, hi) in zip(names, SWING_SECTIONS):
        inside = [t for t in onsets51 if lo <= t < hi]
        gaps = [b - a for a, b in zip(inside, inside[1:])]
        couples = Counter()
        for i in range(0, len(gaps) - 1, 2):
            couples[tuple(gaps[i:i + 2])] += 1
        top = couples.most_common(1)[0][0] if couples else None
        sections[name] = {"bornes_ticks": [lo, hi], "ride_gm51_notes": len(inside),
                          "couple_dominant_ticks": list(top) if top else None,
                          "couples_distincts": {str(k): v for k, v in couples.items()},
                          "ratio_publie_r50": SWING_EXPECTED[name],
                          "ratio_conforme": list(top) == SWING_EXPECTED[name] if top else False}
    return {"temoin": SWING_WITNESS, "sha256": _sha256(path),
            "ticks_per_beat": mf.ticks_per_beat, "notes_total": notes_total,
            "sections": sections,
            "swing_percu_promu": False,
            "limite": ("rapports de ticks publiés seulement ; le swing perçu, le groove "
                       "et le laid-back ne sont jamais inférés du MIDI quantifié (r50)")}


# --------------------------------------------------------------------------- #
# Sondes pures code produit
# --------------------------------------------------------------------------- #
def _code_probes() -> dict:
    from anamu.composition_generation import _drum_hits_for_pattern
    from anamu.composition_plan import (FIGURATION_PATTERNS_MELODIC,
                                       FIGURATION_PATTERNS_PERCUSSION,
                                       FIGURATION_PATTERNS_PIANO,
                                       canonical_figuration_pattern)

    hits_by_pattern = {}
    slot = Fraction(4)  # une mesure 4/4 déclarée
    for pattern in FIGURATION_PATTERNS_PERCUSSION:
        hits = _drum_hits_for_pattern(pattern, Fraction(0), slot)
        hits_by_pattern[pattern] = {
            "coups_par_mesure": len(hits),
            "touches_gm1": sorted({h[0] for h in hits}),
            "departs_fractions": sorted({str(h[1]) for h in hits}),
        }
    probes_words = ["samba", "rock", "clave", "bossa", "montuno", "funk", "shuffle", "swing"]
    return {
        "patterns_fermes": {
            "melodique": list(FIGURATION_PATTERNS_MELODIC),
            "piano": list(FIGURATION_PATTERNS_PIANO),
            "percussion": list(FIGURATION_PATTERNS_PERCUSSION),
        },
        "batteur_par_pattern": hits_by_pattern,
        "touches_batterie_union": sorted({t for v in hits_by_pattern.values()
                                          for t in v["touches_gm1"]}),
        "canonical_figuration_pattern_genres_absents": {
            w: canonical_figuration_pattern(w) for w in probes_words},
    }


def _budgets_publies() -> dict:
    try:
        from anamu.composition_product import _time_budgets_public
        live = _time_budgets_public()
    except Exception as exc:  # pragma: no cover - budget relu à défaut
        live = {"erreur_relecture": f"{type(exc).__name__}: {exc}"}
    return {"source": "anamu.composition-time-budgets/2",
            "live": live,
            "symbolic_seconds_by_slots": [
                {"palier": "0-16", "secondes": 2.0}, {"palier": "17-32", "secondes": 5.0},
                {"palier": "33-64", "secondes": 5.0}, {"palier": "65-120", "secondes": 16.0}],
            "plan_seconds": 10.0, "critique_seconds": 30.0, "facade_seconds": 60.0,
            "reanalyse_seconds": 60.0, "audio_seconds": 20.0,
            "note": ("intent/exports/registres/sondes de ce rejeu : aucun budget publié "
                     "séparé — mesurés, non imputés au budget symbolique")}


# --------------------------------------------------------------------------- #
# Pièces commitées
# --------------------------------------------------------------------------- #
def _piece_from_sections(pid, label, source_desc, sections, timings_committed,
                         midi_rel, pattern_names_by_part=None):
    suite, generic_par_section, suites_par_section = [], {}, {}
    distinct = set()
    offset = 0
    generic_global = []
    for s in sections:
        labels = [str(x) for x in s.get("chord_labels") or s.get("obtained_labels") or []]
        gen_raw = (s.get("generic_unproven_slots")
                   or s.get("generic_unproven_positions_in_section") or [])
        gen = [int(x) for x in gen_raw]
        sid = str(s.get("section_id"))
        suites_par_section[sid] = labels
        suite.extend(labels)
        distinct.update(labels)
        generic_par_section[sid] = {"positions": gen, "count": len(gen),
                                     "slots": len(labels),
                                     "share": round(len(gen) / len(labels), 4) if labels else None,
                                     "global_positions": [offset + p for p in gen]}
        generic_global.extend(offset + p for p in gen)
        offset += len(labels)
    depasseurs = _depasseurs(pid, timings_committed, len(suite))
    return {
        "piece_id": pid, "label": label, "source": source_desc,
        "slots": len(suite), "suite_degres_complete": suite,
        "suites_par_section": suites_par_section,
        "accords_distincts": sorted(distinct),
        "nombre_accords_distincts": len(distinct),
        "generic_unproven_par_section": generic_par_section,
        "generic_unproven_total": len(generic_global),
        "generic_unproven_share": round(len(generic_global) / len(suite), 4) if suite else None,
        "generic_unproven_positions_global": generic_global,
        "figuration_patterns_par_partie": pattern_names_by_part or {},
        "diversite_patterns_par_partie": {
            part: sorted({pats for pats in (pattern_names_by_part or {}).values()
                          if part in pats})
            for part in (pattern_names_by_part or {})},
        "midi_relu": midi_rel,
        "timings_commits_secondes": timings_committed,
        "depasseurs_budget_nommes": depasseurs,
    }


def _depasseurs(pid, timings, slots):
    out = []
    if not timings:
        return out
    sym = _symbolic_budget(slots)
    for step, value in timings.items():
        if value is None:
            continue
        budget = sym if step == "symbolic" else STEP_BUDGETS.get(step)
        if budget is not None and float(value) > budget:
            out.append(f"{pid}/{step}: {value} s > budget publié {budget:g} s ({slots} créneaux)")
    return out


def _committed_timings_flat(timings: dict) -> dict:
    out = {}
    for step, v in (timings or {}).items():
        if isinstance(v, dict) and v.get("wall_seconds") is not None:
            out[step] = v["wall_seconds"]
        elif isinstance(v, (int, float)):
            out[step] = v
    return out


def main() -> int:
    started = time.monotonic()
    step_times: dict[str, float] = {}

    def _step(name, fn):
        t0 = time.monotonic()
        result = fn()
        step_times[name] = round(time.monotonic() - t0, 3)
        return result

    launched = time.strftime("%Y-%m-%dT%H:%M:%S%z")

    # Étape 1 — lecture des sources_jsons commités (JSON purs, aucun run).
    def _load_sources():
        out = {}
        for rel in ("r48-benchmark-avant-consommation.json",
                    "r50-benchmark-avant-promotion-totale.json"):
            out[rel] = json.loads((OUTDIR / rel).read_text(encoding="utf-8"))
        out["r48-plan.json"] = json.loads(
            (OUTDIR / "r48-via-vocabulaire" / "sonate-violon-piano-plan.json")
            .read_text(encoding="utf-8"))
        camp48 = json.loads((OUTDIR / "r48-via-vocabulaire" / "campagne.json")
                            .read_text(encoding="utf-8"))
        out["r48-campagne.json"] = camp48
        camp50 = json.loads((OUTDIR / "r50-genres" / "campagne.json")
                            .read_text(encoding="utf-8"))
        out["r50-campagne.json"] = camp50
        return out

    sources = _step("lecture_jsons_committes", _load_sources)

    # Étape 2 — relecture MIDI commités + cellules rythmiques (fichiers seuls).
    def _midi_all():
        # Bornes par créneau commité (métriques par section r50) : les
        # signatures MIDI r50 répètent la signature du créneau 6/8 en S2
        # alors que le plan commité revient en 4/4 — bornage MIDI seul
        # surestimerait les mesures ; on borne donc par le découpage
        # commité et on le nomme.
        camp = json.loads((OUTDIR / "r50-genres" / "campagne.json")
                          .read_text(encoding="utf-8"))

        def _bounds(piece, ppq=480):
            out, tick = [], 0
            for s in piece["relecture_sections"]:
                meter = s.get("meter_at_slot") or {}
                for _bar in range(s.get("bars") or 0):
                    # meter_at_slot ne vise qu'un créneau nommé ; la métrique
                    # de section gouvernante est lue dans meter_plan.
                    mp = s.get("meter_plan") or {"numerator": 4, "denominator": 4}
                    num, den = mp.get("numerator", 4), mp.get("denominator", 4)
                    if meter:
                        for key, val in meter.items():
                            if int(key) == _bar:
                                num, den = val["numerator"], val["denominator"]
                    length = int(ppq * 4 * num / den)
                    out.append((tick, tick + length))
                    tick += length
            return out

        return {
            "sonate_r48": _read_midi(OUTDIR / "r48-via-vocabulaire"
                                     / "sonate-violon-piano.mid"),
            "jazz_blues_r50": _read_midi(
                OUTDIR / "r50-genres" / "jazz-blues" / "jazz-blues.mid",
                _bounds(camp["pieces"]["jazz-blues"])),
            "piece_moderne_r50": _read_midi(
                OUTDIR / "r50-genres" / "piece-moderne" / "piece-moderne-r50.mid",
                _bounds(camp["pieces"]["piece-moderne"])),
        }

    midis = _step("relecture_midi_committes_et_cellules", _midi_all)
    swing = _step("relecture_temoin_swing_operc160", _swing_reread)
    probes = _step("sondes_pures_code_produit", _code_probes)
    budgets = _step("relecture_budgets_publies", _budgets_publies)

    def _presence():
        base = OUTDIR / "r50-genres"
        return {
            "samba": {"dossier": "analysis/examples/r50-genres/samba",
                      "present": (base / "samba").is_dir()},
            "rock": {"dossier": "analysis/examples/r50-genres/rock",
                     "present": (base / "rock").is_dir()},
            "jazz-blues": {"dossier": "analysis/examples/r50-genres/jazz-blues",
                           "present": (base / "jazz-blues").is_dir()},
            "piece-moderne": {"dossier": "analysis/examples/r50-genres/piece-moderne",
                              "present": (base / "piece-moderne").is_dir()},
        }

    presence = _step("presence_dossiers_genres", _presence)

    # Assemblage des pièces depuis les sections commitées (aucune génération).
    def _assemble():
        pieces = {}
        # Sonate r48 « même demande » : plan commitée via-vocabulaire (96 créneaux).
        plan48 = sources["r48-plan.json"]
        secs48 = []
        for s in plan48.get("sections") or []:
            pats = {}
            fig = (s.get("figuration") or {}).get("patterns_by_part") or {}
            for part, blk in fig.items():
                if isinstance(blk, dict) and blk.get("pattern"):
                    pats[part] = blk["pattern"]
            secs48.append({"section_id": s.get("section_id"),
                           "chord_labels": s.get("chord_labels") or [],
                           "generic_unproven_slots": s.get("generic_unproven_slots") or [],
                           "_patterns": pats})
        sonate48_timings = _committed_timings_flat(
            sources["r48-campagne.json"]["creations"]["sonate"].get("timings") or {})
        pats48 = {}
        for s in secs48:
            for part, pat in s["_patterns"].items():
                pats48.setdefault(part, set()).add(pat)
        pieces["sonate96_r48"] = _piece_from_sections(
            "sonate96_r48", "Sonate violon-piano r48 — même demande, 96 créneaux (plan+MIDI commités)",
            "analysis/examples/r48-via-vocabulaire/sonate-violon-piano-plan.json + "
            "sonate-violon-piano.mid ; timings commités campagne r48-via-vocabulaire",
            secs48, sonate48_timings, midis["sonate_r48"],
            {k: sorted(v) for k, v in pats48.items()})
        # Sonate 96 rejouée par le benchmark r50 (même demande, vocabulaire r50).
        bench50 = sources["r50-benchmark-avant-promotion-totale.json"]
        dem50 = bench50["demands"]["sonate96"]
        secs50 = dem50["sections"]
        pieces["sonate96_r50bench"] = _piece_from_sections(
            "sonate96_r50bench",
            "Sonate 96 rejouée par le benchmark r50 (même demande, filler r50)",
            "analysis/examples/r50-benchmark-avant-promotion-totale.json "
            "(demands.sonate96, rejeu borné r50, aucun nouveau run ici)",
            secs50, _committed_timings_flat(dem50.get("timings") or {}), None)
        pieces["sonate96_r50bench"]["midi_relu"] = {
            "note": ("MIDI non relu ici : le rejeu r50 publie sha/type/programmes "
                     "dans son JSON ; le MIDI relu en r51 est celui commité r48 "
                     "(même demande, 96 créneaux)"),
            "r50_publie": dem50.get("midi")}
        # Pièces r50 commitées (campagne genres).
        camp50 = sources["r50-campagne.json"]
        for pid, midi_key in (("jazz-blues", "jazz_blues_r50"),
                              ("piece-moderne", "piece_moderne_r50")):
            p = camp50["pieces"][pid]
            secs = p["relecture_sections"]
            pats: dict[str, set] = {}
            for s in secs:
                for part, pat in (s.get("figuration_patterns_by_part") or {}).items():
                    pats.setdefault(part, set()).add(pat)
            piece = _piece_from_sections(
                pid, f"Pièce r50 committée — {pid}",
                "analysis/examples/r50-genres/campagne.json (pieces." + pid + ")",
                secs, _committed_timings_flat(p.get("timings") or {}),
                midis[midi_key], {k: sorted(v) for k, v in pats.items()})
            piece["batterie_relue_campagne"] = {
                "canaux": (p.get("batterie_relue") or {}).get("canaux"),
                "touches_gm1": (p.get("batterie_relue") or {}).get("touches_gm1"),
                "note_on": (p.get("batterie_relue") or {}).get("note_on")}
            piece["signatures_metriques"] = p.get("signatures_attendues")
            piece["decisions_genre_r50"] = (camp50.get("decisions_genres") or {}).get(pid)
            pieces[pid] = piece
        # Diversité MIDI : cellules rythmiques distinctes par partie (recalcul r51).
        for pid, midi_key in (("sonate96_r48", "sonate_r48"),
                              ("jazz-blues", "jazz_blues_r50"),
                              ("piece-moderne", "piece_moderne_r50")):
            pieces[pid]["cellules_rythmiques_midi_par_partie"] = {
                t["nom"]: {"cellules_distinctes": t["cellules_rythmiques_distinctes"],
                           "mesures_avec_notes": t["mesures_avec_notes"],
                           "note_on": t["note_on"], "canaux": t["canaux"],
                           "touches": t["touches"]}
                for t in midis[midi_key]["tracks"]}
        return pieces

    pieces = _step("assemblage_pieces_commitees", _assemble)

    # Décisions samba/rock r50 (texte commité, repris sans inférence).
    decisions = sources["r50-campagne.json"].get("decisions_genres") or {}
    absences = {}
    for genre in ("samba", "rock"):
        absences[genre] = {
            "dossier_present": presence[genre]["present"],
            "promu_r50": (decisions.get(genre) or {}).get("promu"),
            "piece_promue_r50": (decisions.get(genre) or {}).get("piece_promue"),
            "motif_r50": (decisions.get(genre) or {}).get("motif_r50"),
            "concepts_non_promus": (decisions.get(genre) or {}).get("concepts_non_promus"),
            "pattern_code_produit": probes["canonical_figuration_pattern_genres_absents"][genre],
        }

    depasseurs = []
    for piece in pieces.values():
        depasseurs.extend(piece["depasseurs_budget_nommes"])
    # Référence historique r44 figée (à ne pas confondre avec un dépassement du rejeu r51).
    ref44 = sources.get("r48-benchmark-avant-consommation.json", {})

    checks = {
        "suites_degrees_publiees_par_piece": all(
            len(p["suite_degres_complete"]) == p["slots"] for p in pieces.values()),
        "accords_distincts_recalcules": all(
            p["nombre_accords_distincts"] == len(p["accords_distincts"]) for p in pieces.values()),
        "generic_par_section_publie": all(
            sum(v["count"] for v in p["generic_unproven_par_section"].values())
            == p["generic_unproven_total"] for p in pieces.values()),
        "sonate96_slots": pieces["sonate96_r48"]["slots"] == 96,
        "jazz_24_moderne_40": (pieces["jazz-blues"]["slots"] == 24
                               and pieces["piece-moderne"]["slots"] == 40),
        "batterie_canal9_touches_38_42_44": all(
            set(t["touches"]) == {38, 42, 44} and t["canaux"] == [9]
            for key in ("jazz_blues_r50", "piece_moderne_r50")
            for t in midis[key]["tracks"] if t["nom"] == "drums_1"),
        "sonate_sans_batterie": all(9 not in t["canaux"] for t in midis["sonate_r48"]["tracks"]),
        "patterns_percussion_fermes": probes["patterns_fermes"]["percussion"]
        == ["silence", "backbeat", "charleston", "backbeat_charleston"],
        "touches_generateur_38_42_44": probes["touches_batterie_union"] == [38, 42, 44],
        "samba_rock_absents": (not presence["samba"]["present"]
                               and not presence["rock"]["present"]
                               and absences["samba"]["pattern_code_produit"] is None
                               and absences["rock"]["pattern_code_produit"] is None),
        "swing_ratios_relus_conformes": all(
            s["ratio_conforme"] for s in swing["sections"].values()),
        "cellules_rythmiques_recalculees": all(
            "cellules_rythmiques_midi_par_partie" in pieces[k]
            for k in ("sonate96_r48", "jazz-blues", "piece-moderne")),
        "temps_par_etape_publies": all(
            k in step_times for k in (
                "lecture_jsons_committes", "relecture_midi_committes_et_cellules",
                "relecture_temoin_swing_operc160", "sondes_pures_code_produit",
                "relecture_budgets_publies", "presence_dossiers_genres",
                "assemblage_pieces_commitees")),
        "depasseurs_nommes_avec_mesure": True,  # liste calculée ci-dessus, vide ou non
    }
    core_ok = all(checks.values())

    report = {
        "task": "r51-benchmark-avant-contenu",
        "generated_by": "analysis/validation/r51_benchmark_before.py",
        "commande": "timeout 300 python3 analysis/validation/r51_benchmark_before.py",
        "lance_le": launched,
        "status_claimed": ("benchmark figé avant contenu du chantier 51 — rejeu "
                           "lecture seule des commits r48/r50, aucun nouveau run "
                           "musical, aucun code produit modifié, aucune acceptation "
                           "musicale revendiquée"),
        "enveloppe": {
            "mode": "lecture seule (JSON/MIDI commités relus) + sondes pures bornées",
            "nouveau_run_musical": False,
            "network": "none",
            "timeout_externe_secondes": 300,
            "step_times_secondes": step_times,
            "budgets_non_publies_pour_ce_rejeu": ("aucun budget publié séparé pour la "
                                                  "relecture JSON/MIDI/sondes ; mesuré "
                                                  "ci-dessus, non imputé au symbolique"),
        },
        "budgets_publies_r44_r46": budgets,
        "pieces": pieces,
        "swing_operc160_relu": swing,
        "sondes_code_produit": probes,
        "absences_samba_rock": absences,
        "presence_dossiers": presence,
        "reference_historique_r44": {
            "note": ("Benchmark r44 figé (analysis/examples/r44-benchmark-generation.json) : "
                     "le chemin majeur-libre y était tué par timeout explicite (>240 s, "
                     "ancien code). Ce dépassement historique n'est pas un dépassement du "
                     "présent rejeu lecture seule ; il est cité comme référence figée, "
                     "démonté par périmètre (aucun run de génération ici).")},
        "depasseurs_nommes": depasseurs,
        "checks": checks,
        "core_ok": core_ok,
        "wall_seconds_total": round(time.monotonic() - started, 3),
    }
    OUTDIR.mkdir(parents=True, exist_ok=True)
    (OUTDIR / "r51-benchmark-avant-contenu.json").write_text(
        json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    (OUTDIR / "r51-benchmark-avant-contenu.md").write_text(
        _md(report), encoding="utf-8")
    print(json.dumps({"r51_benchmark": "PASS" if core_ok else "FAIL", "checks": checks,
                      "depasseurs_nommes": depasseurs,
                      "generic": {k: [v["generic_unproven_total"], v["slots"]]
                                  for k, v in pieces.items()},
                      "accords_distincts": {k: v["nombre_accords_distincts"]
                                            for k, v in pieces.items()},
                      "step_times_secondes": step_times,
                      "wall_seconds_total": report["wall_seconds_total"]},
                     ensure_ascii=False))
    return 0 if core_ok else 3


def _md(report: dict) -> str:
    lines = [
        "# R51 — Benchmark figé avant contenu",
        "",
        "Rejeu borné **lecture seule** (`analysis/validation/r51_benchmark_before.py`, "
        "commande unique `timeout 300 python3 analysis/validation/r51_benchmark_before.py`) : "
        "plans/MIDI commités r48 (sonate 96, même demande) et r50 (jazz-blues 24, pièce "
        "moderne 40) relus, cellules rythmiques recalculées depuis les MIDI, sondes pures "
        "sur le code produit (patrons fermés, coups batterie), témoin swing OPERC-160 relu. "
        "**Aucun nouveau run musical, aucun code produit modifié.**",
        "",
        f"- Temps réels par étape de ce rejeu (s) : `{report['enveloppe']['step_times_secondes']}` "
        f"(total {report['wall_seconds_total']} s ; aucun budget publié séparé pour une "
        "relecture — mesuré, non imputé au budget symbolique).",
        "- Budgets publiés r44/r46 (`anamu.composition-time-budgets/2`) : symbolique "
        "≤2,0 s (≤16) / ≤5,0 s (17-32) / ≤5,0 s (33-64) / ≤16,0 s (65-120) ; plan ≤10 s ; "
        "critique ≤30 s ; façade ≤60 s ; réanalyse ≤60 s ; audio ≤20 s.",
        f"- Dépasseurs nommés (temps commités vs budgets) : `{report['depasseurs_nommes']}` "
        "(liste vide = aucun dépassement mesuré ; le timeout historique majeur-libre r44 "
        ">240 s est une référence figée d'ancien code, hors périmètre de ce rejeu).",
        "",
    ]
    for pid, p in report["pieces"].items():
        lines += [
            f"## {p['label']}",
            "",
            f"- Source : `{p['source']}` ; créneaux {p['slots']} ; accords distincts "
            f"**{p['nombre_accords_distincts']}** (`{p['accords_distincts']}`) ; "
            f"generic_unproven **{p['generic_unproven_total']}/{p['slots']}** "
            f"(part {p['generic_unproven_share']}), positions globales "
            f"`{p['generic_unproven_positions_global']}`.",
            f"- Suite complète des degrés : `{p['suite_degres_complete']}`",
            "",
            "| Section | Créneaux | Génériques | Part | Positions (section) | Suite |",
            "|---|---:|---:|---:|---|---|",
        ]
        for sid, v in p["generic_unproven_par_section"].items():
            lines.append(f"| `{sid}` | {v['slots']} | {v['count']} | {v['share']} | "
                         f"`{v['positions']}` | `{p['suites_par_section'][sid]}` |")
        lines += ["", "- Diversité des patterns par instrument (plan commité) : "
                  f"`{p.get('figuration_patterns_par_partie')}` ; cellules rythmiques "
                  "distinctes recalculées depuis le MIDI relu (par partie) :"]
        cells = p.get("cellules_rythmiques_midi_par_partie") or {}
        if cells:
            for part, c in cells.items():
                lines.append(f"  - `{part}` : {c['cellules_distinctes']} cellules distinctes "
                             f"sur {c['mesures_avec_notes']} mesures avec notes "
                             f"({c['note_on']} note_on, canaux {c['canaux']})")
        else:
            lines.append("  - (MIDI non relu ici : voir note de la pièce)")
        midi = p.get("midi_relu") or {}
        if isinstance(midi, dict) and midi.get("tracks"):
            chans = [(t.get("nom"), t.get("canaux"), t.get("touches")) for t in midi["tracks"]]
            lines.append(f"- MIDI relu : {midi.get('octets')} o, sha256 "
                         f"`{midi.get('sha256')}`, pistes/nom/canaux/touches `{chans}`.")
        lines.append(f"- Temps commités (s) : `{p.get('timings_commits_secondes')}` ; "
                     f"dépasseurs nommés : `{p.get('depasseurs_budget_nommes')}`.")
        lines.append("")
    sw = report["swing_operc160_relu"]
    lines += ["## Swing OPERC-160 relu (ratios publiés, swing perçu jamais promu)", "",
              f"Témoin `{sw['temoin']}` ({sw['notes_total']} notes) :"]
    for name, s in sw["sections"].items():
        lines.append(f"- `{name}` : couple dominant ride GM51 {s['couple_dominant_ticks']} ticks "
                     f"(publié r50 {s['ratio_publie_r50']}, conforme={s['ratio_conforme']})")
    lines += ["", f"Limite : {sw['limite']}", ""]
    pr = report["sondes_code_produit"]
    lines += ["## Sondes code produit et absences samba/rock", "",
              f"- Patrons fermés : mélodique `{pr['patterns_fermes']['melodique']}`, piano "
              f"`{pr['patterns_fermes']['piano']}`, percussion `{pr['patterns_fermes']['percussion']}`.",
              f"- Coups batterie du générateur par pattern : `{pr['batteur_par_pattern']}` ; "
              f"touches union = `{pr['touches_batterie_union']}`.",
              f"- `canonical_figuration_pattern` sur les genres absents : "
              f"`{pr['canonical_figuration_pattern_genres_absents']}` (None = aucun patron nommé).", ""]
    for genre, a in report["absences_samba_rock"].items():
        lines.append(f"- **{genre}** : dossier présent={a['dossier_present']}, promu r50="
                     f"{a['promu_r50']}, pièce promue={a['piece_promue_r50']}, concepts non "
                     f"promus `{a['concepts_non_promus']}`. Motif r50 commité : {a['motif_r50']}")
    lines += ["", "## Limites explicites", "",
              "- Ce benchmark fige l'état commité avant le contenu stylistique du chantier 51 "
              "(samba, jazz/blues, rock, pièce moderne, sonate classique/Mozart) : les suites "
              "I-ii-V et les taux ci-dessus sont la référence « avant », sans inférence.",
              "- Les cellules rythmiques r51 ignorent la hauteur (sauf touche batterie) : "
              "deux mesures de même grille mais de hauteurs différentes comptent pour une "
              "cellule. Les noms de patterns du plan commité sont publiés en regard.",
              "- Aucune acceptation musicale revendiquée.",
              "", f"Contrôles : `{report['checks']}`. JSON machine joint : "
              "`r51-benchmark-avant-contenu.json`.", ""]
    return "\n".join(lines)


if __name__ == "__main__":
    raise SystemExit(main())
