"""Transformer : lecture.json compact (4 Mio, refs $obj/$list) -> éléments
culturels résolus, bornés et sourcés cours, lisibles par un LLM aval.

Aucun calcul musical nouveau, aucun LLM appelé : on décompacte
(``compact_report.expand_value``), on ne conserve que les faits déjà
établis par le moteur, nommés dans le vocabulaire des cours
(``concepts.json`` : chaque élément cite concept + path/heading de cours),
avec spans en mm:ss et en ticks. Les alternatives concurrentes et les
limites sont portées telles quelles ; les concepts sans détecteur en
scope lecture sont listés comme trous nommés, jamais remplis.
"""
import json
from pathlib import Path

from anamu.midi_programs import GM_PERCUSSION_KEYS

from .compact_report import expand_value
from .knowledge import MODULE_ROOT
from .sonority_readings import PC_NAMES

REPO = MODULE_ROOT.parent.parent
CONCEPTS_PATH = MODULE_ROOT / "knowledge/concepts.json"

PERC_INV = {v: k.replace("_", " ") for k, v in GM_PERCUSSION_KEYS.items()}
GM_PROGRAM_NAMES = {
    0: "Acoustic Grand Piano", 1: "Bright Acoustic Piano",
    6: "Harpsichord", 16: "Drawbar Organ", 24: "Acoustic Guitar (nylon)", 25: "Acoustic Guitar (steel)",
    26: "Electric Guitar (jazz)", 27: "Electric Guitar (clean)", 28: "Electric Guitar (muted)",
    29: "Overdriven Guitar", 30: "Distortion Guitar", 32: "Acoustic Bass",
    33: "Electric Bass (finger)", 34: "Electric Bass (pick)", 35: "Fretless Bass",
    38: "Synth Bass 1", 40: "Violin", 41: "Viola", 42: "Cello", 43: "Contrabass",
    44: "Tremolo Strings", 45: "Pizzicato Strings", 46: "Orchestral Harp",
    48: "String Ensemble 1", 49: "String Ensemble 2", 50: "SynthString 1",
    51: "SynthString 2", 52: "Choir Aahs", 53: "Voice Oohs", 56: "Trumpet", 57: "Trombone",
    58: "Tuba", 59: "Muted Trumpet", 60: "French Horn", 62: "Synth Brass 1", 64: "Soprano Sax",
    65: "Alto Sax", 66: "Tenor Sax", 67: "Baritone Sax", 68: "Oboe",
    69: "English Horn", 70: "Bassoon", 71: "Clarinet", 72: "Piccolo",
    73: "Flute", 74: "Recorder", 75: "Pan Flute", 76: "Blown Bottle",
    77: "Shakuhachi", 78: "Whistle", 79: "Ocarina", 80: "Lead 1 (square)", 81: "Lead 2 (sawtooth)",
    82: "Lead 3 (calliope)", 88: "Pad 1 (new age)", 89: "Pad 2 (warm)",
    90: "Pad 3 (polysynth)", 94: "FX 1 (rain)", 95: "FX 2 (soundtrack)",
    96: "FX 3 (crystal)", 118: "Synth Drum", 119: "Synth Tom",
    122: "FX 7 (echoes)", 123: "FX 8 (sci-fi)",
}

# Bloc lecture -> concept(s) de concepts.json dont le vocabulaire nomme les faits.
BLOCK_CONCEPTS = {
    "identification": ["rhythm.notated_grid", "notation.key_events"],
    "structure": ["form.independent_returns", "motif.exact_recurrence",
                  "orchestration.layer_inventory_transition",
                  "orchestration.active_texture_density"],
    "melodie": ["motif.autonomous_families", "pitch.support_attacks",
                "orchestration.register"],
    "harmonie": ["harmony.sonority", "harmony.lowest_pitch", "harmony.modal_bass_center",
                 "form.harmonic_reduction_metric", "harmony.root_motion_chain"],
    "rythme_groove": ["rhythm.subdivision_alternatives", "rhythm.interlayer_timing",
                      "percussion.attack_layout", "style.backbeat_rock",
                      "rhythm.metric_hierarchy"],
    "orchestration_gm": ["notation.key_events", "sound.velocity", "sound.sustain"],
    "dynamique": ["orchestration.active_texture_density"],
    "paroles": ["vocal.text_alignment"],
}


def _mmss(seconds):
    if seconds is None:
        return "?"
    minutes, reste = divmod(round(seconds, 1), 60)
    return f"{int(minutes):02d}:{reste:04.1f}"


def _span(row):
    sec = row.get("span_seconds")
    tick = row.get("span_ticks")
    shown = f"{_mmss(sec[0])}–{_mmss(sec[1])}" if sec else "secondes inconnues"
    return f"{shown} (ticks {tick[0]}–{tick[1]})" if tick else shown


def _pattern_labels(pattern):
    """Pattern de cycle : liste d'options d'accord -> ['Sol majeur', ...] joints."""
    out = []
    for options in pattern or []:
        if isinstance(options, dict):
            options = [options]
        labels = [o.get("label_fr", "?") for o in options if isinstance(o, dict)]
        out.append(" ou ".join(labels) or "?")
    return out


def _concepts():
    raw = json.loads(CONCEPTS_PATH.read_bytes())
    return {c["id"]: c for c in raw["concepts"]}


def _cite(concept):
    sources = []
    for ref in concept.get("sources", [])[:2]:
        heading = ref.get("heading")
        sources.append(f"{ref['path']}" + (f" § {heading}" if heading else ""))
    return {"concept_id": concept["id"], "nom_fr": concept["name"],
            "question": concept["question"], "definition": concept["definition"],
            "sources_cours": sources, "limites": concept.get("limits", [])}


def _trous(concepts):
    """Concepts culturels des blocs sans détecteur en scope lecture."""
    trous = []
    for block, ids in BLOCK_CONCEPTS.items():
        for cid in ids:
            concept = concepts.get(cid)
            if concept and not concept["detectors"]:
                trous.append({"bloc": block, "concept_id": cid,
                              "nom_fr": concept["name"],
                              "requires": concept["requires"],
                              "statut": "documented_not_implemented",
                              "note": "aucun détecteur : à rendre comme limite, jamais comme observation MIDI"})
    return trous


# Rubriques du gabarit Gemini (new_chantiers §3.1) -> info minimale requise.
# Une rubrique est "couverte" quand le paquet minimal contient de quoi
# l'écrire sans inventer ; sinon elle est rendue comme limite nommée.
RUBRIC_MINIMUM = {
    "1_identification": ("durée, tempos écrits, métriques déclarées, horloge de tempo",
                         ["identification"]),
    "2_structure": ("passages datés + retours harmoniques datés + préparations datées + axes formels/récurrences",
                    ["structure", "cycles_harmoniques", "structure_findings.axes_formels_independants.observations"]),
    "3_melodie": ("lignes monophoniques (registre/ambitus/extrême aigu daté) + motifs datés",
                  ["lignes_monophoniques", "motifs_exemples"]),
    "4_harmonie": ("cycles nommés datés avec centres conditionnels et alternatives",
                   ["cycles_harmoniques"]),
    "5_rythme_groove": ("surfaces GM canal 9 + trait backbeat L1 + emplois charleston",
                        ["groove", "traits_l1"]),
    "6_orchestration": ("inventaire GM par piste/canal (programmes déclarés nommés)",
                        ["orchestration_gm_declaree"]),
    "7_dynamique_climax": ("densité d'attaques par passage daté + texture orchestrale bornée",
                           ["structure.passages_texture", "structure_findings.texture_orchestrale.observations"]),
    "8_paroles": ("nombre d'événements de paroles lus (0 = fait du fichier)",
                  ["identification.evenements_paroles_lus"]),
    "9_synthese": ("discours interprétatif déjà sourcé (paragraphes + alternatives)",
                   ["discours_interpretatif"]),
    "10_certitude_limites": ("limites du moteur + trous culturels nommés",
                             ["limites", "trous_culturels"]),
}


def _rubric_status(blocs, trous):
    def present(path):
        if path == "trous_culturels":
            return bool(trous)
        node = blocs
        for part in path.split("."):
            if not isinstance(node, dict) or part not in node:
                return False
            node = node[part]
        return node not in (None, "", [], {})
    status = {}
    for rubric, (minimum, paths) in RUBRIC_MINIMUM.items():
        ok = all(present(p) for p in paths)
        status[rubric] = {
            "info_minimale": minimum,
            "statut": "couverte" if ok else "limite_a_rendre",
            "sources_paquet": paths if ok else [],
        }
    return status


def _structure_findings(reading):
    """Projection bornée des findings structure/dynamique déjà calculée
    dans la lecture (``reading['structure_findings']``) ; vide sinon."""
    return reading.get("structure_findings") or {}


def cultural_elements(reading):
    """Éléments culturels bornés depuis une lecture déjà décompactée."""
    concepts = _concepts()
    pc = reading.get("piece_context") or {}
    arr = reading.get("arrangement") or {}
    groove = reading.get("groove") or {}

    cycles = []
    for fam in pc.get("harmonic_cycle_families") or []:
        pattern = _pattern_labels((fam.get("blocks") or [{}])[0].get("pattern"))
        centres = []
        raw_centres = fam.get("conditional_centers") or []
        if isinstance(raw_centres, dict):
            raw_centres = [raw_centres]
        for centre in raw_centres:
            deg = "–".join(" ou ".join(o.get("label", "?") for o in opts if isinstance(o, dict))
                           for opts in centre.get("degrees") or [])
            centres.append({"tonique_pc": centre.get("tonic_pc"),
                            "mode": centre.get("mode"), "degres": deg,
                            "base": centre.get("basis")})
        cycles.append({
            "source_piste_canal": fam.get("source"),
            "blocs": [_span(b) for b in fam.get("blocks") or []],
            "repetitions_par_bloc": [b.get("repetitions") for b in fam.get("blocks") or []],
            "pattern_accords": pattern,
            "centres_conditionnels": centres,
            "role_formel": fam.get("formal_role")})

    passages = []
    for row in (arr.get("texture_passages") or [])[:80]:
        passages.append({"span": _span(row),
                         "couches_actives": row.get("active_layers"),
                         "entrees": row.get("entered_layers"),
                         "sorties": row.get("exited_layers"),
                         "attaques_par_noire_ecrite": row.get("attacks_per_written_quarter"),
                         "signature": "/".join(str(x) for x in (row.get("signature") or []))})

    lignes = []
    for line in arr.get("monophonic_lines") or []:
        bass, high = line.get("pitch_range") or [None, None]
        lignes.append({
            "source": line.get("source_line"),
            "registre": [f"{PC_NAMES[bass % 12]}{bass // 12 - 1}" if bass is not None else "?",
                         f"{PC_NAMES[high % 12]}{high // 12 - 1}" if high is not None else "?"],
            "ambitus_demi_tons": line.get("ambitus_semitones"),
            "intervalles": line.get("interval_count"),
            "notes_repetees": line.get("repeated_note_intervals"),
            "mouvements_conjoints_1_2": line.get("step_intervals_1_2_semitones"),
            "sauts_larges": line.get("larger_intervals"),
            "extreme_aigu_a": [_mmss(o.get("seconds")) for o in line.get("highest_occurrences") or []]})

    inventaire = []
    for row in arr.get("inventory") or []:
        programs = row.get("programs_seen_zero_based") or []
        inventaire.append({
            "piste": row.get("track"), "canal_zero_based": row.get("channel_zero_based"),
            "programmes_gm_declarees": programs,
            "noms_gm1": [GM_PROGRAM_NAMES.get(p, f"programme {p} (sans nom dans la table)") for p in programs],
            "dates_attaque_distinctes": row.get("distinct_onset_count"),
            "plage_hauteur": row.get("pitch_range")})

    percussions = []
    whole = groove.get("whole_piece_region_index")
    regions = groove.get("regions") or []
    if whole is not None and 0 <= whole < len(regions):
        for surf in regions[whole].get("surfaces") or []:
            key = surf.get("raw_midi_key")
            percussions.append({
                "touche": key,
                "surface_nominale_gm1": PERC_INV.get(key, surf.get("gm_nominal_name") or "hors carte GM1 déclarée"),
                "source_piste_canal": surf.get("source"),
                "attaques": surf.get("note_attack_count"),
                "premiere_attaque": _mmss(surf.get("first_attack_seconds"))})

    blocs = {
        "identification": {
            "duree": _span(reading),
            "horloge_tempo": reading.get("clock_status"),
            "tempos_ecrits_bpm": sorted({round(60_000_000 / e["microseconds_per_quarter"], 2)
                                           for e in arr.get("tempo_events") or []
                                           if e.get("microseconds_per_quarter")}),
            "metriques_declarees": sorted({f"{m['numerator']}/{m['denominator']}"
                                            for m in arr.get("meter_events") or []}),
            "evenements_paroles_lus": arr.get("lyric_event_count"),
            "phrases_horodatees": arr.get("lyric_phrases") or []},
        "structure": {
            "passages_texture": passages,
            "preparations": [[_span(o) for o in p.get("occurrences") or []]
                             for p in (pc.get("section_context") or {}).get("preparations") or []],
            "regions_intermediaires": [_span(r) for r in
                                       (pc.get("section_context") or {}).get("intervening_regions") or []],
            "hypotheses_sections": [{"famille": h.get("family_index"),
                                     "roles_candidats": h.get("candidate_roles"),
                                     "statut_role": h.get("role_status")}
                                    for h in pc.get("recurring_section_hypotheses") or []]},
        "cycles_harmoniques": cycles,
        "lignes_monophoniques": lignes,
        "motifs_exemples": [{"reference": [f"{PC_NAMES[k % 12]}{k // 12 - 1}"
                                            for k in ex.get("reference_keys") or []],
                             "attaques": ex.get("attack_count"),
                             "source": ex.get("source_line"),
                             "occurrences_a": [_mmss(o.get("span_seconds", [None])[0])
                                                if o.get("span_seconds") else "?"
                                                for o in ex.get("occurrences") or []][:12]}
                            for ex in (arr.get("motifs") or {}).get("examples") or []],
        "groove": {
            "regions": len(regions),
            "comparaisons_preparation_retour": len(groove.get("prepared_return_comparisons") or []),
            "surfaces_nominales": percussions,
            "emplois_charleston": groove.get("nominal_hi_hat_attack_counts") or []},
        "orchestration_gm_declaree": inventaire,
        "structure_findings": _structure_findings(reading),
        "traits_l1": reading.get("l1_trait_results") or [],
        "inference_fonctionnelle": reading.get("functional_inference") or {},
        "discours_interpretatif": reading.get("musical_discourse") or {},
        "limites": reading.get("limits") or [],
        "portee_execution": reading.get("execution_scope") or {},
    }
    trous = _trous(concepts)
    return {
        "schema_version": "anamu.cultural-elements/1",
        "source_schema_version": reading.get("schema_version"),
        "input_sha256": reading.get("input_sha256"),
        "complete_piece_analysis": reading.get("complete_piece_analysis"),
        "verification_independante": reading.get("verification_independante"),
        "coordinate_system": reading.get("coordinate_system"),
        "blocs": blocs,
        "vocabulaire_cours": {block: [_cite(concepts[cid]) for cid in ids if cid in concepts]
                              for block, ids in BLOCK_CONCEPTS.items()},
        "trous_culturels": trous,
        "couverture_rubriques_gemini": _rubric_status(blocs, trous),
        "source_refs": reading.get("source_refs") or [],
    }


def transform_file(source: Path) -> dict:
    """Lit un lecture.json compact (ou déjà décompacté) et rend les éléments culturels."""
    envelope = json.loads(Path(source).read_text(encoding="utf-8"))
    reading = expand_value(envelope) if envelope.get("schema_version", "").startswith("anamu.compact-report") else envelope
    if isinstance(reading, dict) and "payload" in reading and reading.get("source_schema_version"):
        reading = reading["payload"]
    return cultural_elements(reading)
