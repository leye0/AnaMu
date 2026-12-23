"""Plan all curated knowledge, run bounded observations, and expose omissions."""
from __future__ import annotations

from collections import Counter
import json
import sys
from pathlib import Path

from . import __version__
from .detectors import DETECTORS, run_detectors, concept_requested
from .knowledge import MODULE_ROOT, REPO_ROOT, compile_knowledge, sha256
from .midi_io import read_midi


def analyse(path: Path, profile="unknown", repo: Path = REPO_ROOT, extra_inputs=None, performance_setup=None, audio_spec=None, audio_reference=None, spectral_setup=None, harmonic_intent=None, profile_detectors=False, light_scan=False, progress=False, profile_detector_sizes=False, analysis_scope='complete'):
    if analysis_scope not in ('complete', 'reading'):
        raise ValueError('Unknown analysis scope: ' + str(analysis_scope))
    if analysis_scope == 'reading' and (any((extra_inputs or {}).values()) or any(
            value is not None for value in (performance_setup, audio_spec, audio_reference, spectral_setup, harmonic_intent))):
        raise ValueError('Additional modalities and declared evaluation requests require complete analysis')
    repo = repo.resolve()
    knowledge = compile_knowledge(repo)
    for concept in knowledge["concepts"]:
        unknown = set(concept["detectors"]) - DETECTORS.keys()
        if unknown:
            raise ValueError(f"Unknown detector contract {concept['id']}: {sorted(unknown)}")
    if progress:
        print(f"[analyse] fichier : {path}", file=sys.stderr, flush=True)
        print("[analyse] étape : lecture MIDI et compilation des connaissances...", file=sys.stderr, flush=True)
    features = read_midi(path, profile)
    midi_reads = 1
    resolved = path.resolve()
    features["input_path"] = resolved.relative_to(repo).as_posix() if resolved.is_relative_to(repo) else resolved.name
    modalities = {"midi": {"state": "parsed", "sha256": features["sha256"]}}
    for modality in ["audio", "score", "lyrics", "context"]:
        supplied = (extra_inputs or {}).get(modality)
        if supplied:
            supplied = Path(supplied)
            if not supplied.is_file():
                raise ValueError("Additional input is not a file: " + str(supplied))
            modalities[modality] = {"state": "provided_not_interpreted", "sha256": sha256(supplied.read_bytes()),
                                    "adapter_status": "not_implemented"}
        else:
            modalities[modality] = {"state": "not_provided"}
    setup = None
    setup_sha256 = None
    if performance_setup is not None:
        raw = Path(performance_setup).read_bytes()
        setup = json.loads(raw)
        setup_sha256 = sha256(raw)
    score_notation = None
    supplied_score = (extra_inputs or {}).get("score")
    if supplied_score and Path(supplied_score).suffix.lower() in {".musicxml",".xml"}:
        from .notation_relations import analyze_score_notation
        score_notation = analyze_score_notation(Path(supplied_score), features if profile=="gm1" else None)
        modalities["score"] = {"state":"parsed","sha256":score_notation["score"]["sha256"],
                              "adapter_status":"restricted_linear_musicxml"}
    audio_signal = None
    supplied_audio = (extra_inputs or {}).get("audio")
    if (audio_spec is not None or audio_reference is not None) and not supplied_audio:
        raise ValueError("Audio specification or reference requires a primary audio input")
    if supplied_audio:
        from .audio_relations import analyze_audio
        spec = None
        if audio_spec is not None:
            spec_raw = Path(audio_spec).read_bytes()
            spec = json.loads(spec_raw)
        audio_signal = analyze_audio(supplied_audio,spec,audio_reference,features)
        audio_signal["spec_sha256"] = sha256(spec_raw) if audio_spec is not None else None
        modalities["audio"] = {"state":"parsed","sha256":audio_signal["audio"]["sha256"],
                              "adapter_status":"decoded_pcm_signal_observations"}
    spectral_voicing = None
    if spectral_setup is not None:
        from .spectral_voicing import analyze_spectral_voicing
        raw = Path(spectral_setup).read_bytes()
        spectral_voicing = analyze_spectral_voicing(features,json.loads(raw))
        spectral_voicing["setup_sha256"] = sha256(raw)
    detector_profile = {} if profile_detectors or profile_detector_sizes else None
    if progress:
        print("[analyse] étape : détecteurs...", file=sys.stderr, flush=True)
    observations, execution = run_detectors(features, setup, score_notation, audio_signal, spectral_voicing, profile=detector_profile, progress=progress, profile_sizes=profile_detector_sizes, analysis_scope=analysis_scope)
    intent_report=None
    if harmonic_intent is not None:
        from .harmonic_intent import evaluate_harmonic_intent
        raw=Path(harmonic_intent).read_bytes()
        intent_spec=json.loads(raw)
        # The intent span bound follows the spec's own coordinate system:
        # a score_ticks spec is scoped against the score end tick when a
        # score was supplied, never against the MIDI end tick. (The two
        # systems are not converted; an unpaired score end simply bounds
        # the written spans.)
        intent_end=features["end_tick"]
        if intent_spec.get("coordinate_system")=="score_ticks" and score_notation:
            intent_end=score_notation["score"]["end_tick"]
        intent_report=evaluate_harmonic_intent(observations,execution,intent_spec,intent_end,profile)
        intent_report["spec_sha256"]=sha256(raw)
    from .harmonic_overview import harmonic_overview, summarize_overview
    overviews=[harmonic_overview(observations,features["end_tick"],features["ticks_per_quarter"])]
    if score_notation:
        score=score_notation["score"]
        overviews.append(harmonic_overview(observations,score["end_tick"],score["ticks_per_quarter"],"score_ticks"))
    from .musical_reading import musical_reading
    reading = musical_reading(features, observations, execution, knowledge, overviews)
    execution_scope = {'name': analysis_scope,
        'deferred_detectors': [row['id'] for row in execution if row['status'] == 'not_requested'],
        'partial_detector_requests': {row['id']: row['requested_concepts'] for row in execution if 'requested_concepts' in row},
        'meaning': 'not requested is not absence; complete analysis remains available'}
    reading['execution_scope'] = execution_scope
    by_detector = {d["id"]: d for d in execution}
    from .scan import SCAN_VERSION, project_observations
    if light_scan:
        scan_traits, scan_stats = project_observations(observations, features)
    counts = Counter(c for observation in observations for c in observation.get("concept_ids", []))
    known_ids = {c["id"] for c in knowledge["concepts"]}
    if not set(counts) <= known_ids:
        raise ValueError("Observation not bound to a curated concept")
    plan = []
    for concept in knowledge["concepts"]:
        missing = [name for name in concept["requires"] if modalities[name]["state"] != "parsed"]
        if not concept["detectors"]:
            state = "documented_not_implemented"
        elif not concept_requested(concept, analysis_scope):
            state = 'not_requested_by_analysis_scope'
        elif missing:
            state = "blocked_missing_interpreted_inputs"
        elif concept["id"] == "notation.exact_score_midi_alignment" and profile != "gm1":
            state = "blocked_detector_contract"
        elif any(by_detector[d]["status"] == "blocked" for d in concept["detectors"]):
            state = "blocked_detector_contract"
        elif counts[concept["id"]]:
            state = "limited_observations_available"
        else:
            state = "mechanism_ran_no_matching_observation"
        plan.append({"concept_id": concept["id"], "name": concept["name"], "state": state,
            "missing_interpreted_inputs": missing, "provided_but_not_interpreted": [n for n in missing if modalities[n]["state"] == "provided_not_interpreted"],
            "observation_count": counts[concept["id"]], "prerequisites": concept["prerequisites"],
            "definition": concept["definition"], "question": concept["question"],
            "source_refs": concept["sources"], "limits": concept["limits"],
            "meaning": "Observations do not certify complete musical analysis or complete coverage of this concept"})
    by_concept = {p["concept_id"]: p for p in plan}
    courses = []
    for course in knowledge["courses"]:
        courses.append({"source_document_id": course["id"], "course_id": course["course_id"], "path": course["path"],
            "source_fragment_count": course["fragment_count"], "semantic_integration": course["semantic_integration"],
            "linked_concepts": [{"id": c, "state": by_concept[c]["state"]} for c in course["concept_ids"]],
            "complete_course_analysis": False})
    report = {"schema_version": 1, "engine_version": __version__,
        'execution_scope': execution_scope,
        "implementation_sha256": {p.name: sha256(p.read_bytes()) for p in sorted((MODULE_ROOT / "anamu_analysis").glob("*.py"))},
        "knowledge_source_fingerprint": knowledge["source_fingerprint"],
        "coverage": knowledge["coverage"], "input_modalities": modalities,
        "features": features, "score_notation": score_notation, "audio_signal": audio_signal, "spectral_voicing": spectral_voicing, "performance_setup_sha256": setup_sha256, "observations": observations, "detector_execution": execution, "detector_profile": detector_profile,
        "concept_plan": plan, "course_audit": courses, "course_identity_groups": knowledge["course_identity_groups"],
        "choice_families": knowledge["choice_families"],
        "harmonic_intent": intent_report,
        "harmonic_overviews": overviews,
        "musical_reading": reading,
        "summary": {"note_attacks": len(features["notes"]), "observations": len(observations),
            "harmonic_overviews": [summarize_overview(r) for r in overviews],
            "composite_harmony_profiles": [o["observed"] for o in observations if o["kind"]=="composite_harmony_profile"],
            "harmonic_intent_status": intent_report["status_counts"] if intent_report else None,
            "literal_third_relations": [o["observed"] for o in observations if o["kind"]=="literal_third_relations"],
            "third_related_centers": [{"reference":o["observed"]["reference_center"],"destination":o["observed"]["destination_center"],"relation":o["observed"].get("third_related_centers"),"continuation":o["observed"]["continuation_evidence"],"span_ticks":o["span_ticks"],"coordinate_system":("score_ticks" if o["kind"]=="written_tonal_installation_comparison" else "midi_ticks")} for o in observations if o["kind"] in ("tonal_installation_comparison","written_tonal_installation_comparison")],
            "harmonic_phrase_hierarchies": [o["observed"] for o in observations if o["kind"]=="harmonic_phrase_hierarchy"],
            "harmonic_rhythm_profiles": [o["observed"] for o in observations if o["kind"]=="harmonic_rhythm_profile"],
            "observation_counts_by_detector": dict(sorted(Counter(o["detector"] for o in observations).items())),
            "written_harmonic_evidence": [o["observed"] for o in observations if o["kind"]=="written_harmonic_evidence"],
            "declared_harmony_symbols": [o["observed"] for o in observations if o["kind"]=="declared_harmony_symbols"],
            "concept_states": dict(sorted(Counter(p["state"] for p in plan).items())),
            "course_documents_indexed": len(courses),
            "course_documents_fully_integrated": 0, "complete_piece_analysis": False},
        "limits": [
            "Every course document is indexed; only the explicitly curated initial concepts are reconciled.",
            "Unreconciled fragments are visible integration work; they are not silently treated as analysed knowledge.",
            "The first mechanisms report encoded facts and conditional structural candidates, not an academic analysis of the complete piece.",
            "Local six-four and tonal-continuation relations use key-down events and temporal context; no definitive key, cadence, voice identity, perceptual phrase or style is asserted.",
            "Linear uncompressed MusicXML is interpreted when supplied; exact unshifted score/MIDI attacks are compared only under explicit GM1. Audio can be decoded for signal measurements, with explicit windows and no implicit synchronization. Other score formats, lyrics and context are not interpreted by this command. Score-entries separately handles restricted voiced kern.",
            "No composition generator or external model is called.",
        ]}
    if light_scan:
        report["scan"] = {"scan_version": SCAN_VERSION, "midi_reads": midi_reads, "traits": scan_traits,
            "detector_execution": execution,
            "stats_by_detector": [scan_stats[k] for k in sorted(scan_stats, key=lambda v: str(v))],
            "totals": {"traits": len(scan_traits),
                       "light_bytes": sum(r["light_bytes"] for r in scan_stats.values()),
                       "heavy_candidate_count": sum(r["heavy_candidate_count"] for r in scan_stats.values()),
                       "heavy_observed_keys": sum(r["heavy_observed_keys"] for r in scan_stats.values())}}
    return report


STATE_FR = {
    "documented_not_implemented": "Documenté, mécanisme à construire",
    "blocked_missing_interpreted_inputs": "Entrées interprétées manquantes",
    "blocked_detector_contract": "Contrat d'observation non satisfait",
    "limited_observations_available": "Observations limitées disponibles",
    "mechanism_ran_no_matching_observation": "Mécanisme exécuté sans observation correspondante",
}


def markdown_report(report):
    coverage = report["coverage"]
    counts = Counter(candidate["pitch_set_template"] for observation in report["observations"]
                     for candidate in observation["candidate_interpretations"] if "pitch_set_template" in candidate)
    lines = ["# AnaMu — première lecture d'un morceau", "",
        f"Entrée : `{report['features']['input_path']}`. Profil déclaré : `{report['features']['profile_declared']}`.",
        f"Empreinte MIDI : `{report['features']['sha256']}`.", "",
        "## Périmètre effectivement mobilisé", "",
        f"{coverage['course_documents_indexed']} fiches indexées, {coverage['source_fragments']} fragments conservés, "
        f"{coverage['curated_concepts']} premiers concepts rapprochés. "
        f"{coverage['course_documents_with_curated_links']} fiches ont un lien curaté; aucune n'est entièrement intégrée.", "",
        f"{report['summary']['note_attacks']} attaques lues; {report['summary']['observations']} observations limitées. "
        "Ce rapport n'est pas une analyse complète du morceau.", "",
        "## Observations et interprétations candidates", "",
        "Les sonorités sont calculées sur les intervalles de touches actives. La pédale et la résonance ne sont pas rendues. "
        "Les comptes ci-dessous portent sur des fenêtres et lectures candidates, pas sur un nombre d'accords fonctionnels.", "",
        "| Famille de sonorité candidate | Lectures / fenêtres |", "|---|---:|"]
    lines += [f"| {name} | {n} |" for name, n in sorted(counts.items())]
    if not counts:
        lines.append("| Aucune lecture verticale produite dans le contrat courant | 0 |")
    lines += ["", "## Figures 6/4 en contexte", ""]
    for observation in report["observations"]:
        if observation["kind"] != "six_four_context":
            continue
        start, end = observation["observed"]["figure_span_ticks"]
        for candidate in observation["candidate_interpretations"]:
            description = candidate.get("explanation") or candidate.get("relation", "relation harmonique non libellée")
            lines.append(f"- Ticks {start}–{end}: {description} (lecture candidate).")
    lines += ["", "## Dominantes et continuations tonales candidates", ""]
    names = ("do", "do♯/ré♭", "ré", "ré♯/mi♭", "mi", "fa", "fa♯/sol♭", "sol", "sol♯/la♭", "la", "la♯/si♭", "si")
    labels = {"dominant_target_arrival_candidate": "arrivée compatible avec la cible",
              "local_tonicization_return_candidate": "appui local puis retour au centre de référence",
              "new_region_supported_candidate": "nouvelle région soutenue par une arrivée ultérieure",
              "local_target_or_new_region_unresolved": "appui local ou nouvelle région indécidables",
              "deceptive_motion_candidate": "mouvement déceptif compatible",
              "constant_structure_candidate": "déplacement parallèle de structure compatible",
              "expected_target_not_observed": "cible immédiate non observée"}
    for observation in report["observations"]:
        if observation["kind"] != "dominant_context":
            continue
        start, end = observation["observed"]["edge_span_ticks"]
        for candidate in observation["candidate_interpretations"]:
            target = names[candidate["expected_target_pc"]]
            home = candidate["reference_center_pc"]
            context = f"; référence provisoire : {names[home]}" if home is not None else ""
            lines.append(f"- Ticks {start}–{end}, cible {target}{context} : {labels[candidate['relation']]}.")
    lines += ["", "## Interprétations chromatiques concurrentes", ""]
    chromatic_labels = {"diminished_leading_tone_reading": "sensible diminuée",
        "common_tone_diminished_neighbor_candidate": "diminué de voisinage à note commune",
        "diminished_neighbor_collection_candidate": "diminué de voisinage (collection seule)",
        "german_sixth_preparation_candidate": "sixte allemande vers dominante",
        "enharmonic_dominant_seventh_reading": "septième de dominante enharmonique"}
    support_labels = {"target_and_tendency": "cible et sensible ascendante observées",
        "target_collection_only": "collection cible observée, mouvement non établi",
        "target_not_observed": "cible immédiate non observée",
        "exact_return_of_lines": "retour exact des lignes",
        "collection_level_return": "retour de collection seule, correspondance de lignes indisponible",
        "converging_lines_and_goal": "convergence chromatique et basse cible observées",
        "convergence_not_established": "convergence non établie",
        "target_collection_observed": "collection cible observée"}
    for observation in report["observations"]:
        if observation["kind"] != "chromatic_context":
            continue
        start, end = observation["observed"]["chord_span_ticks"]
        for candidate in observation["candidate_interpretations"]:
            target = candidate.get("target_pc", candidate.get("expected_target_pc", candidate.get("dominant_goal_pc")))
            destination = f" vers {names[target]}" if target is not None else ""
            lines.append(f"- Ticks {start}–{end} : {chromatic_labels[candidate['relation']]}{destination} ; {support_labels[candidate['support']]}.")
    lines += ["", "## Substitution, emprunt et pivot diatonique", ""]
    for observation in report["observations"]:
        if observation["kind"] != "tonal_context":
            continue
        start, end = observation["observed"]["chord_span_ticks"]
        for candidate in observation["candidate_interpretations"]:
            target = names[candidate["target_pc"]]
            relation = candidate["relation"]
            if relation == "tritone_substitution_candidate":
                ordinary = names[candidate["ordinary_dominant_root_pc"]]
                substitute = names[candidate["substitute_root_pc"]]
                support = "basse et notes-guides résolues" if candidate["support"] == "bass_and_guide_resolution" else "basse et cible compatibles"
                detail = f"substitution de {ordinary}7 par {substitute}7 vers {target}, {support}"
            elif relation == "parallel_minor_borrowing_candidate":
                degrees = ", ".join(str(role["degree"]) for role in candidate["borrowed_roles"])
                detail = f"emprunt candidat au mineur parallèle de {target}, degré(s) {degrees}"
            else:
                old = names[candidate["old_center_pc"]]
                old_roles = ", ".join(str(role["degree"]) for role in candidate["old_roles"])
                new_roles = ", ".join(str(role["degree"]) for role in candidate["new_roles"])
                detail = f"pivot candidat : degré(s) {old_roles} en {old}, {new_roles} en {target}"
            lines.append(f"- Ticks {start}–{end} : {detail}.")
    lines += ["", "## Conduite contrapuntique des lignes", ""]
    ornament_labels = {"prepared_held_suspension_candidate": "retard préparé tenu",
        "prepared_pitch_reattacked_candidate": "hauteur préparée mais réattaquée",
        "leap_approached_appoggiatura_candidate": "appoggiature approchée par saut",
        "stepwise_passing_dissonance_candidate": "dissonance de passage conjointe",
        "stepwise_neighbor_dissonance_candidate": "dissonance de broderie conjointe"}
    motion_labels = {"stationary": "immobile", "oblique": "oblique", "contrary": "contraire",
                     "parallel_exact": "parallèle exact", "similar": "similaire"}
    for observation in report["observations"]:
        kind = observation["kind"]
        observed = observation["observed"]
        if kind == "contrapuntal_ornament":
            start, end = observed["dissonance_span_ticks"]
            for candidate in observation["candidate_interpretations"]:
                label = ornament_labels[candidate["relation"]]
                approach, departure = candidate["upper_moves_semitones"]
                lines.append(f"- Ticks {start}–{end} : {label} candidat ; déplacements {approach:+d}, {departure:+d} demi-tons.")
        elif kind == "two_line_rhythm":
            rel = observed["rhythmic_relation"]
            start, end = rel["span_ticks"]
            halves = "deux moitiés égales" if rel["equal_halves"] else "durées inégales"
            lines.append(f"- Ticks {start}–{end} : deux attaques sur une même note grave, {halves}.")
        elif kind == "polyphonic_rhythmic_role":
            rel = observed["rhythmic_role"]
            start, end = rel["span_ticks"]
            shape = "subdivision égale" if rel["equal_subdivision"] else "subdivision non établie"
            carry = "; tenue traversant une frontière" if rel["carry_in"] or rel["carry_out"] else ""
            lines.append(f"- Ticks {start}–{end} : {rel['mobile_line']} sur {rel['anchor_line']}, {rel['attack_count']} attaque(s), {shape}{carry}.")
        elif kind == "octave_exchange_projection":
            rel = observed["projection"]
            start, end = rel["span_ticks"]
            lines.append(f"- Ticks {start}–{end} : projection à l'octave de {rel['upper_line']} sous {rel['lower_line']}, "
                         f"{len(rel['consonance_losses'])} tranche(s) perdent la consonance relative, "
                         f"{len(rel['consonance_gains'])} la gagnent ; échange non observé.")
        elif kind in ("pair_suspension_trajectory", "contrary_step_perfect_arrival"):
            rel = observed["trajectory"]
            start, end = rel["span_ticks"]
            intervals = " → ".join(str(n) for n in rel["registered_intervals"])
            if kind == "pair_suspension_trajectory":
                fourth = " ; perfection distincte candidate" if rel["perfection_candidate"] else " ; perfection distincte non établie"
                agent = "partenaire immobile" if rel["agent_stationary_at_resolution"] else "partenaire mobile"
                lines.append(f"- Ticks {start}–{end} : dissonance tenue, résolution {rel['resolution_direction']}, {agent} ; intervalles {intervals} demi-tons{fourth}.")
            else:
                lines.append(f"- Ticks {start}–{end} : arrivée parfaite par mouvement contraire, {intervals} demi-tons ; fonction cadentielle non établie.")
        elif kind == "source_line_articulation_boundary":
            rel = observed["articulation"]
            lines.append(f"- Tick {rel['tick']} : {len(rel['breaks'])} interruption(s) de touches, "
                         f"{len(rel['held_note_ids'])} ligne(s) tenue(s), "
                         f"{len(rel['attacked_note_ids'])} ligne(s) attaquée(s) ; articulation de phrase non établie.")
        elif kind == "aligned_note_against_note_run":
            rel = observed["profile"]
            start,end = rel["span_ticks"]
            lines.append(f"- Ticks {start}–{end} : {rel['coattack_count']} coattaques successives, "
                         f"{rel['equal_release_count']} fins synchrones, {rel['pair_consonant_count']} consonances relatives ; espèce non établie.")
        elif kind == "diatonic_collection_endpoint_evidence":
            modes = [c for c in observation["candidate_interpretations"] if c["terminal_support_note_ids"]]
            supported = ", ".join(f"{c['mode_rotation']} sur pc {c['center_pc']} ({len(c['terminal_support_note_ids'])} fin(s))"
                                  for c in modes) or "aucune rotation soutenue par une fin"
            lines.append(f"- Collections diatoniques : {observed['best_outside_attack_count']} attaque(s) au minimum hors collection ; "
                         f"{supported}. Mode historique non établi.")
        elif kind == "attack_sampled_polyphonic_envelope":
            rel = observed["profile"]
            lines.append(f"- Enveloppe polyphonique aux attaques : {len(rel['samples'])} positions, "
                         f"{rel['max_active_lines']} lignes actives au maximum ; "
                         f"{rel['transition_counts'].get('opposed_convergence',0)} convergence(s) opposée(s), "
                         f"{rel['transition_counts'].get('inventory_change',0)} changement(s) d'effectif échantillonné.")
        elif kind == "line_pair_motion":
            start = observed["evidence"][1]["span"][0]
            pairs = observed["pair_relations"]
            movements = Counter(motion_labels[p["motion"]] for p in pairs)
            summary = ", ".join(f"{n} {label}" for label, n in sorted(movements.items()))
            lines.append(f"- Transition au tick {start} : {summary}.")
            for p in pairs:
                if p["strict_order_reversal"] or p["similar_motion_repeated_perfect_class"]:
                    detail = "croisement strict" if p["strict_order_reversal"] else "classe parfaite répétée en mouvement similaire"
                    lines.append(f"  - {detail} : {', '.join(p['lines'])}, intervalles chromatiques {p['interval_classes']}.")
    lines += ["", "## Transformations mélodiques entre lignes", ""]
    for observation in report["observations"]:
        if observation["kind"] != "cross_line_melodic_transform":
            continue
        for candidate in observation["candidate_interpretations"]:
            a, b = candidate["source"], candidate["response"]
            kind = "transposition" if candidate["pitch_affine_sign"] == 1 else "inversion intervallique"
            num, den = candidate["time_scale"]
            overlap = candidate["span_overlap_ticks"]
            note_overlap = candidate["key_interval_overlap_ticks"]
            count = candidate["matched_attacks"]
            delay = candidate["delay_ticks"]
            lines.append(f"- {a['line']} ticks {a['span_ticks']} → {b['line']} ticks {b['span_ticks']} : "
                         f"{kind}, {count} attaques, rapport temporel {num}/{den}, délai {delay} ticks ; "
                         f"recouvrement des fenêtres {overlap}, touches actives simultanées {note_overlap} ticks.")
    lines += ["", "## Configurations d'arrivée cadentielle et articulation", ""]
    cadence_labels = {"perfect_authentic_criteria_compatible": "configuration compatible avec les critères de cadence authentique parfaite",
        "imperfect_authentic_criteria_compatible": "configuration compatible avec les critères de cadence authentique imparfaite",
        "major_key_deceptive_motion_compatible": "mouvement déceptif compatible en majeur"}
    for observation in report["observations"]:
        if observation["kind"] != "cadential_shape":
            continue
        for candidate in observation["candidate_interpretations"]:
            t = observation["observed"]["arrival_tick"]
            target = names[candidate["candidate_tonic_pc"]]
            pause = candidate["silence_before_next_pitched_activity_ticks"]
            after = "aucune activité de hauteur ultérieure" if pause is None else f"{pause} ticks avant l'activité suivante"
            lines.append(f"- Tick {t}, cible hypothétique {target} : {cadence_labels[candidate['relation']]} ; "
                         f"silence inter-sonorités {candidate['intersonority_silence_ticks']} ticks ; "
                         f"{after}. Fonction de clôture non établie.")
    lines += ["", "## Grille rythmique et relief des couches sources", ""]
    for observation in report["observations"]:
        if observation["kind"] != "rhythmic_grid_profile":
            continue
        row = observation["observed"]
        start, end = row["span_ticks"]
        layer = row["source_layer"]
        offsets = sorted({g["offset_ticks"] for a in row["attacks"] for g in a["nearest_grid_slots"]})
        label = f"piste {layer['track']}, canal {layer['channel']}"
        if layer["gm_percussion_key"] is not None:
            label += f", touche GM {layer['gm_percussion_key']}"
        groups = "; ".join("+".join(map(str, c["groups"])) + " (" + c["basis"] + ")" for c in row["grouping_candidates"])
        lines.append(f"- Ticks {start}–{end}, {row['signature'][0]}/{row['signature'][1]}, {label} : "
                     f"écarts à la grille de croches {offsets} ticks" + (f" ; groupement compatible {groups}." if groups else "."))
        for reading in row.get("metric_readings", []):
            if not (reading["conventional_for_signature"] or reading["accent_support"] or reading["held_displacement_candidates"]):
                continue
            grouping = "+".join(map(str, reading["groups"]))
            basis = reading["accent_support"] or "sans appui strict du relief"
            held = len(reading["held_displacement_candidates"])
            convention = "conventionnelle" if reading["conventional_for_signature"] else "alternative"
            lines.append(f"  - Lecture {grouping} ({convention}, {basis}) ; "
                         f"attaques entre appuis {reading['between_group_attacks']} ; "
                         f"{held} tenue(s) traversant un appui plus fort non réattaqué, sous cette lecture.")
        for profile in row.get("accent_grid_profiles", []):
            groups = [(r["groups"], r["basis"]) for r in profile["supported_groupings"]]
            lines.append(f"  - Grille de {profile['grid_ticks']} ticks : "
                         f"{profile['occupied_slots']}/{len(profile['velocity_slots'])} positions occupées, "
                         f"{len(profile['off_grid_note_ids'])} attaques hors grille exclues du relief ; "
                         f"lectures {groups or 'sans soutien différentiel observé'}.")
        pulse = row.get("pulse_levels")
        if pulse:
            exact = [(l["period_ticks"], l["phase_ticks"]) for l in pulse["levels"]
                     if l["complete_grid"] and l["all_attacks_on_grid"]]
            tier = [(l["period_ticks"], l["phase_ticks"]) for l in pulse["levels"]
                    if l["complete_grid"] and l["strict_velocity_tier"]]
            mixed = sorted({tuple(g["cell_durations_ticks"]) for g in pulse["grouping_readings"]
                            if not g["equal_group_durations"]})
            lines.append(f"  - Niveaux de pulsation (période, phase en ticks) : flux exacts {exact}, "
                         f"niveaux complets à relief strict {tier}, groupes inégaux {mixed}. "
                         "Aucune sélection de tactus.")
        subdivision = row.get("subdivision_profile")
        if subdivision:
            ratios = ", ".join(f"{p['ratio'][0]}:{p['ratio'][1]} ({p['count']})"
                               for p in subdivision["pair_ratio_counts"])
            exact = [p["divisions"] for p in subdivision["grid_candidates"]
                     if p["max_abs_residual_ticks"][0] == 0 and p["informative_exact_cells"]]
            full = [p["divisions"] for p in subdivision["grid_candidates"] if p["fully_occupied_cells"]]
            if ratios or exact or any(p["max_abs_residual_ticks"][0] for p in subdivision["grid_candidates"]):
                lines.append(f"  - Partages nominaux de noire : {ratios or 'aucune paire ancrée'} ; "
                             f"grilles exactes informatives {exact} ; cellules entièrement occupées {full}. "
                             "Aucune écriture de tuplet ni sensation de swing inférée.")
    lines += ["", "## Pulsation conditionnelle : phases et preuves entre couches", ""]
    for observation in report["observations"]:
        row = observation["observed"]
        if observation["kind"] == "contextual_pulse_grid":
            span = row["span_ticks"]
            for comparison in row["phase_comparisons"]:
                maxima = comparison["maximal_evidence_phases"]
                lines.append(f"- Ticks {span}, période {comparison['period_ticks']} : phases absolues "
                             f"non dominées par les preuves {maxima} ; aucune battue imposée.")
            for pair in row["complete_layer_pairs"]:
                a,b = (row["layers"][i]["source_layer"] for i in pair["layer_indices"])
                lines.append(f"  - Couches {a} / {b} : grilles complètes communes "
                             f"{pair['common_complete_lattices']}, relations possibles {pair['possible_relations']}.")
        elif observation["kind"] == "contextual_phase_change":
            lines.append(f"- Ticks {row['span_ticks']}, couche {row['source_layer']} : "
                         f"changements de phases absolues {row['changes']}.")
        elif observation["kind"] == "floating_pulse_run":
            phases = [p["local_phase_ticks"] for p in row["measure_phases"]]
            lines.append(f"- Ticks {row['span_ticks']}, période observée {row['period_ticks']}, "
                         f"phases relatives aux barres {phases} ; retour arithmétique après "
                         f"{row['phase_repeat_measures']} mesures, pas de projection au-delà du flux.")
    lines += ["", "## Subdivision stable et changements de lecture", ""]
    for observation in report["observations"]:
        if observation["kind"] != "stable_surface_pulse_readings":
            continue
        row = observation["observed"]
        lines.append(f"- Tick {row['boundary_tick']} : flux exact(s) conservé(s) "
                     f"{row['stable_exact_levels']}, relief régulier {row['before_tier_levels']} "
                     f"→ {row['after_tier_levels']}, cellules {row['before_group_durations']} "
                     f"→ {row['after_group_durations']} ticks. Pas de tactus imposé.")
    lines += ["", "## Regroupements à surface rythmique constante", ""]
    for observation in report["observations"]:
        if observation["kind"] != "metric_grouping_change":
            continue
        row = observation["observed"]
        a, b = row["before"], row["after"]
        lines.append(f"- Tick {row['boundary_tick']} : {row['change_type']}, "
                     f"signature {a['signature']} → {b['signature']}, grille {a['grid_ticks']} ticks, "
                     "dates et multiplicités d'attaque conservées.")
        if row.get("retained_groupings"):
            lines.append(f"  - Lectures conservées {row['retained_groupings']}.")
        for pair in row["reading_pairs"]:
            lines.append(f"  - {pair['before_groups']} → {pair['after_groups']} ; "
                         f"appuis communs {pair['common_group_starts']}, retirés {pair['lost_group_starts']}, "
                         f"nouveaux {pair['new_group_starts']} ; rapport de nombre de groupes {pair['group_count_ratio']}. "
                         "Lecture conditionnelle, pas d'hémiolie attestée.")
    lines += ["", "## Lectures métriques entre couches", ""]
    for observation in report["observations"]:
        if observation["kind"] != "metric_grouping_context":
            continue
        row = observation["observed"]
        lines.append(f"- Ticks {row['span_ticks']} : {row['relation']}, "
                     f"appuis communs candidats {row['common_supported_starts_ticks']}.")
        for pair in row["pairwise_relations"]:
            lines.append(f"  - Couches {pair['source_layers']} : {pair['possible_relations']} ; "
                         "relation d'appuis conditionnelle, non polymétrie établie.")
    lines += ["", "## Placement sur une grille conditionnelle et dispersion", ""]
    def show_tick_fraction(value):
        return "indéterminé" if value is None else (str(value[0]) if value[1] == 1 else f"{value[0]}/{value[1]}")
    for observation in report["observations"]:
        if observation["kind"] != "performance_timing_profile":
            continue
        row = observation["observed"]
        profile = row["profile"]
        layer = row["source_layer"]
        summary = profile["offset_summary"]
        lines.append(f"- Ticks {row['span_ticks']}, piste {layer['track']}, canal {layer['channel']} : "
                     f"{profile['attack_count']} attaques, médiane {show_tick_fraction(summary['median_ticks'])} ticks, "
                     f"dispersion médiane {show_tick_fraction(summary['median_absolute_deviation_ticks'])} ticks ; "
                     f"{len(profile['ambiguous'])} affectations ambiguës, "
                     f"{len(profile['same_key_slot_collisions'])} collisions potentielles non fusionnées.")
        for key in row["raw_key_profiles"]:
            p = key["profile"]
            lines.append(f"  - Touche brute {key['midi_key']} : {p['attack_count']} attaques, "
                         f"médiane {show_tick_fraction(p['offset_summary']['median_ticks'])} ticks.")
        for lag in row["raw_key_lags"]:
            lines.append(f"  - Touches brutes {lag['first_key']} → {lag['second_key']} : "
                         f"{lag['lag_summary']['count']} cases partagées non ambiguës ; "
                         f"médiane du décalage {show_tick_fraction(lag['lag_summary']['median_ticks'])} ticks, "
                         f"{len(lag['excluded_multiple_occupancy']) + len(lag['excluded_ambiguous_assignment'])} exclusions.")
    lines += ["", "## Repères projetés et timelines de deux mesures", ""]
    for observation in report["observations"]:
        row = observation["observed"]
        if observation["kind"] == "reference_layer_change":
            lines.append(f"- Couche {row['source_layer']} : changement au tick {row['boundary_tick']}, "
                         f"dates {row['before_relative_dates']} → {row['after_relative_dates']}, "
                         f"couches invariantes {row['invariant_other_layers']}.")
        elif observation["kind"] == "reference_layer_gap":
            lines.append(f"- Couche {row['source_layer']} absente sur {row['span_ticks']} ; "
                         f"{len(row['projected_unobserved_events'])} événements seulement projetés, "
                         f"{len(row['invariant_other_layers'])} autres couches invariantes ; "
                         f"retour du profil : {row['same_profile_at_next_measure']}.")
        elif observation["kind"] == "two_measure_timeline":
            lines.append(f"- Couche {row['source_layer']} : paire {row['attack_counts']}, "
                         f"dates {row['relative_dates_by_measure']}, débuts {row['pair_start_ticks']} ; "
                         f"phase candidate, sans attribution stylistique.")
    lines += ["", "## Espacement local, tenue et débit rythmique", ""]
    for observation in report["observations"]:
        row = observation["observed"]
        if observation["kind"] == "local_spacing_contrast":
            reference = row["reference"]
            lines.append(f"- Couche {row['source_layer']}, hauteurs {row['pitch_triple']}, "
                         f"repère {reference['target_tick']} : avant/après/tenue "
                         f"{reference['before_ticks']}/{reference['after_ticks']}/{reference['gate_ticks']} ticks, "
                         f"vélocité {reference['velocity']}.")
            for item in row["contrasts"]:
                o = item["occurrence"]
                lines.append(f"  - Tick {o['target_tick']} : {o['before_ticks']}/{o['after_ticks']}/{o['gate_ticks']} "
                             f"ticks, vélocité {o['velocity']} ; axes modifiés {item['changed_axes']}.")
        elif observation["kind"] == "agogic_context_contrast":
            ref = row["reference"]
            lines.append(f"- Couche {row['source_layer']}, groupes {row['pitch_groups']}, cible {ref['target_tick']} : "
                         f"intervalles avant/après {ref['before_us']}/{ref['after_us']} µs, "
                         f"touches déjà tenues {len(ref['source_held_note_ids'])}, "
                         f"classes actives {ref['active_pitch_classes']}.")
            for item in row["contrasts"]:
                o = item["occurrence"]
                lines.append(f"  - Tick {o['target_tick']} : axes {item['changed_axes']}, "
                             f"horloge interne {item['clock_boundary_in_either_context']}, "
                             f"inactivité de touche avant prochaine attaque {o['source_inactive_before_next_us']} µs ; "
                             f"accent perçu non établi.")
        elif observation["kind"] == "local_clock_placement_contrast":
            lines.append(f"- Mesures {row['reference_span_ticks']} → {row['current_span_ticks']} : "
                         f"écart de durée {row['duration_delta_us']} µs ; comparaison conditionnelle de groupes de hauteurs.")
            for layer in row["layers"]:
                lines.append(f"  - Couche {layer['source_layer']} : placement modifié {layer['placement_changed']}, "
                             f"horloge modifiée aux attaques {layer['clock_changed_at_attacks']}.")
        elif observation["kind"] == "declared_clock_trajectory":
            lines.append(f"- {row['span_ticks']} : {row['change_count']} changements de tempo successifs, "
                         f"{row['direction']}, sans déduction d'une courbe continue.")
        elif observation["kind"] == "multiscale_density_profile":
            lines.append(f"- Région {row['span_ticks']} : densité multi-échelle, sans déduction de battue ou de saillance.")
            for scale, curve in row["scales"].items():
                windows = curve["windows"]
                if not windows:
                    continue
                counts = [w["attack_count"] for w in windows]
                dates = [w["distinct_dates"] for w in windows]
                lines.append(f"  - {scale} : {len(windows)} fenêtres, attaques {min(counts)}–{max(counts)}, "
                             f"dates {min(dates)}–{max(dates)}, {len(curve['adjacent_changes'])} contrastes adjacents.")
        elif observation["kind"] == "attack_rate_contrast":
            lines.append(f"- Fenêtres {row['before_span_ticks']} et {row['after_span_ticks']} : "
                         f"rapport de durée {row['window_duration_ratio']}.")
            for layer in row["layers"]:
                lines.append(f"  - Couche {layer['source_layer']} : rapports de dates/noire "
                             f"{layer['dates_per_quarter_ratio']} et dates/seconde {layer['dates_per_second_ratio']} ; "
                             f"{layer['equal_elapsed_prefix_dates']} dates initiales coïncidentes en temps relatif.")
    lines += ["", "## Préparations et récurrences à l'échelle des mesures", ""]
    for observation in report["observations"]:
        row = observation["observed"]
        if observation["kind"] == "rhythmic_preparation_contrast":
            lines.append(f"- Continuations identiques sur {row.get('equal_continuation_measures',2)} mesures, précédées de profils différents :")
            for item in row["occurrences"]:
                p = item["preparation"]
                lines.append(f"  - Arrivée au tick {item['arrival_tick']} ; attaques par demi-mesure "
                             f"{p['half_attack_counts']} ; dates distinctes {p['half_distinct_dates']} ; "
                             f"inactivité des touches avant arrivée {p['key_inactive_before_arrival_ticks']} ticks.")
        elif observation["kind"] == "rhythmic_arrival_context":
            lines.append(f"- Arrivée candidate au tick {row['arrival_tick']} : {row['reasons']}, "
                         f"entrées de couches {row['entering_source_layers']}.")
            for candidate in row["pickup_candidates"]:
                lines.append(f"  - Levée candidate de la couche {candidate['source_layer']} : "
                             f"{candidate['lead_ticks']} ticks avant la frontière ; notation non établie.")
            for p in row["preparation_windows"]:
                lines.append(f"  - Fenêtre {p['span_ticks']} : {p['attack_count']} attaques, "
                             f"{p['distinct_dates']} dates, inactivité de touche {p['key_inactive_within_window_ticks']} ticks.")
        elif observation["kind"] == "rhythmic_transformed_preparation":
            lines.append(f"- Arrivées {row['arrival_ticks']} : géométrie de continuation préservée, "
                         f"hauteurs identiques {row['same_pitch_commands']}, "
                         f"transposition commune {row['uniform_pitched_transposition']}, "
                         f"vélocités identiques {row['same_velocity_geometry']}.")
        elif observation["kind"] == "hypermetric_dynamic_recurrence":
            lines.append(f"- Couche {row['source_layer']} : vecteur de vélocités {row['profile']} "
                         f"toutes les {row['period_measures']} mesures ; plus fort que les attaques comparables "
                         f"{row['strictly_stronger_than_comparable']}, sans inférence d'accent perçu.")
        elif observation["kind"] == "hypermetric_grouping_change":
            lines.append(f"- Couche {row['source_layer']} : intervalles entre retours de profil "
                         f"{row['successive_gaps_measures']} mesures ; changement répété "
                         f"{row['sustained_period_change']}, frontière de phrase non établie.")
        elif observation["kind"] == "hypermetric_section_contrast":
            lines.append(f"- Couche {row['source_layer']} : périodes {row['periods_measures']} et phases locales "
                         f"{row['section_relative_phases_measures']} de part et d'autre de mesures sans attaque "
                         f"{row['empty_attack_measure_indices']} ; continuité non établie.")
        elif observation["kind"] == "hypermetric_competing_groupings":
            lines.append(f"- Couches {row['first']['source_layer']} / {row['second']['source_layer']} : "
                         f"périodes {row['periods_measures']} mesures, phases {row['phase_offsets_measures']}, "
                         f"rencontres observées (indices zéro) {row['observed_meetings']}, "
                         f"retour commun théorique {row['phase_repeat_measures']} mesures.")
        elif observation["kind"] == "measure_period_recurrence":
            starts = [o["measure_span_ticks"][0] for o in row["occurrences"]]
            lines.append(f"- Couche {row['source_layer']} : profil de dates récurrent toutes les "
                         f"{row['period_measures']} mesures, débuts {starts} ; hypermètre non établi.")
    lines += ["", "## Placement relatif des couches", ""]
    for observation in report["observations"]:
        if observation["kind"] not in ("ordered_layer_lag", "layer_timing_change", "layer_timing_return"):
            continue
        row = observation["observed"]
        if observation["kind"] == "ordered_layer_lag":
            lines.append(f"- Ticks {row['span_ticks']} : couches {row['source_layers']}, "
                         f"écarts ordonnés {row['offset_ticks']} ticks (appariement conditionnel).")
        elif observation["kind"] == "layer_timing_change":
            shifts = [(s["source_layer"], s["offset_ticks"]) for s in row["layer_shifts"]]
            lines.append(f"- {row['reference_span_ticks']} vers {row['current_span_ticks']} : "
                         f"{row['relation']}, déplacements {shifts} ticks.")
        else:
            lines.append(f"- {row['current_span_ticks']} : retour des dates et multiplicités "
                         f"à {row['reference_span_ticks']}, sans inférence de résolution perçue.")
    lines += ["", "## Ostinatos et processus rythmiques", ""]
    for observation in report["observations"]:
        row = observation["observed"]
        kind = observation["kind"]
        if kind == "rhythmic_ostinato_run":
            lines.append(f"- {row['span_ticks']} : profil d'attaques répété {row['cycle_count']} fois "
                         f"sur {row['period_ticks']} ticks; identité motivique non déduite.")
        elif kind == "relative_rhythmic_process":
            process = row["process"]
            coincidences = [len(q["coincidences"]) for q in row["joint_cycles"]]
            reading = "rotations compatibles" if row["all_cycles_rotation_compatible"] else "rupture de compatibilité de rotation"
            lines.append(f"- {row['span_ticks']} : {reading} face à une couche fixe, "
                         f"paliers {process['hold_cycles']}, coïncidences {coincidences}, "
                         f"retour de la géométrie initiale {row['initial_joint_geometry_returned']}.")
        elif kind == "rhythmic_period_transition":
            lines.append(f"- {row['transition_tick']} : périodes observées {row['periods_ticks']} ticks, "
                         f"rapport {row['period_ratio_after_to_before']}; changement discret.")
        elif kind == "rhythmic_cycle_phase_motion":
            lines.append(f"- {row['span_ticks']} : {len(row['phase_trajectories'])} trajectoires de phase "
                         f"conditionnelles; cycles exclus {row['excluded_cycle_indices']}.")
    lines += ["", "## Relations entre flux et cycles", ""]
    for observation in report["observations"]:
        if observation["kind"] not in ("layer_pulse_relation", "cross_boundary_pulse"):
            continue
        row = observation["observed"]
        rel = row["relation"]
        start, end = row.get("current_span_ticks", row["span_ticks"])
        if rel["relation"] == "non_nested_pulse_candidate":
            ratio = ":".join(map(str, rel["count_ratio"]))
            phases = [rel[k]["phase_ticks"] for k in ("first_pulse", "second_pulse")]
            description = f"flux réguliers compatibles {ratio}, phases {phases}, coïncidences {rel['coincidences']} ticks locaux"
        elif rel["relation"] == "contextual_non_nested_pulse_candidate":
            ratio = ":".join(map(str, rel["count_ratio"]))
            missing = [rel[k]["missing_positions"] for k in ("first_fit", "second_fit")]
            residuals = [[m["residual_ticks"] for m in rel[k]["matches"]] for k in ("first_fit", "second_fit")]
            description = f"rapport antérieur compatible {ratio}, positions manquantes {missing}, écarts {residuals} ticks; tactus indépendant non établi"
        elif rel["relation"] == "union_preserving_reduction_candidate":
            description = f"union conservée, positions retirées {rel['removed_first']} / {rel['removed_second']}"
        elif rel["relation"] == "layer_distribution_change_candidate":
            description = (f"redistribution des couches : union conservée {rel['union_preserved']}, "
                           f"multiplicités conservées {rel['multiplicities_preserved']}, "
                           f"dates communes {rel['reference_shared_dates']} → {rel['current_shared_dates']}")
        elif rel["relation"] == "concurrent_cycle_candidate":
            ratio = ":".join(map(str, rel["period_ratio"]))
            description = (f"cycles concurrents de périodes {ratio}, retour des phases {rel['phase_repeat_ticks']} ticks, "
                           f"coïncidences observées {rel['observed_coincidences']}; barres autonomes non établies")
        else:
            ratio = ":".join(map(str, rel["bar_to_pulse_period_ratio"]))
            description = f"rapport des périodes barre/flux {ratio}, retour de phase {rel['phase_repeat_ticks']} ticks, coïncidences observées {rel['observed_boundary_coincidences']}"
        if "distribution_change" in rel:
            change = rel["distribution_change"]
            description += (f"; redistribution : {change['reference_attack_count']} → {change['current_attack_count']} attaques, "
                            f"union conservée {change['union_preserved']}, multiplicités conservées {change['multiplicities_preserved']}")
        lines.append(f"- Ticks {start}–{end} : {description}.")
    lines += ["", "## Horloges métriques et équivalences de durée", ""]
    def duration_ms(value):
        return "inconnue" if value is None else f"{value[0]/value[1]/1000:.3f} ms"
    for observation in report["observations"]:
        if observation["kind"] != "metric_clock_change":
            continue
        row = observation["observed"]
        old, new, rel = row["before"], row["after"], row["clock_relation"]
        lines.append(f"- Tick {row['tick']} : signature {old['signature']} → {new['signature']}, "
                     f"noire {old['tempo_quarter_us']/1000:g} → {new['tempo_quarter_us']/1000:g} ms, "
                     f"mesure nominale {duration_ms(rel['nominal_bar_duration_us_before'])} → {duration_ms(rel['nominal_bar_duration_us_after'])}.")
        if row.get("containing_measure_clock"):
            span = row["containing_measure_clock"]
            lines.append(f"  - Changement intra-mesure {span['span_ticks']} : durée intégrée {duration_ms(span['duration_us'])}.")
        if row.get("tempo_return"):
            ret = row["tempo_return"]
            lines.append(f"  - Retour à la noire initiale, {len(ret['transitions'])} transitions, "
                         f"écart cumulé {duration_ms(ret['net_departure_us'])} par rapport à l'horloge constante hypothétique.")
        for layer in row["layer_evidence"]:
            source = layer["source_layer"]
            a = sorted({tuple(v["duration_us"]) for v in layer["before_intervals"]})
            b = sorted({tuple(v["duration_us"]) for v in layer["after_intervals"]})
            lines.append(f"  - Piste {source['track']}, canal {source['channel']}, touche GM {source['gm_percussion_key']} : "
                         f"intervalles d'attaque {', '.join(map(duration_ms,a))} → {', '.join(map(duration_ms,b))}.")
    lines += ["", "## Retours et frontières formelles indépendantes", ""]
    for observation in report["observations"]:
        if observation["kind"] != "independent_formal_axes":
            continue
        row = observation["observed"]
        part = row["source_partition"]
        lines.append(f"- Piste {part['track']}, canal {part['channel']}, ticks {row['span_ticks']} :")
        for axis, runs in row["axes"].items():
            boundaries = [row["spans"][r["start_index"]]["span_ticks"][0] for r in runs[1:]]
            lines.append(f"  - Changements de {axis} : {boundaries} ticks.")
        for candidate in row["return_candidates"]:
            lines.append(f"  - Retour de collection au tick {candidate['collection_return_tick']}, retour du dessin d'attaques "
                         f"au tick {candidate['pattern_return_tick']} (écart de {candidate['delay_in_spans']} mesures).")
    lines += ["", "## Trajectoires de destinations cadentielles", ""]
    for observation in report["observations"]:
        if observation["kind"] != "cadential_trajectory":
            continue
        for c in observation["candidate_interpretations"]:
            a, b = c["reference"], c["changed"]
            later = c["later_return"]
            shift = c["common_voicing_shift_semitones"]
            lines.append(f"- Tick {a['arrival_tick']} ({names[a['target_pc']]} {a['modes']}) → "
                         f"{b['arrival_tick']} ({names[b['target_pc']]} {b['modes']})."
                         + (f" Retour au tick {later['arrival_tick']}." if later else "")
                         + (f" Transposition commune des deux sonorités : {shift:+d} demi-tons." if shift is not None else "")
                         + " Fonction formelle non établie.")
    lines += ["", "## Échanges réciproques de dessins entre couches", ""]
    for observation in report["observations"]:
        if observation["kind"] != "source_profile_exchange":
            continue
        for c in observation["candidate_interpretations"]:
            lines.append(f"- Échange de {c['matched_spans']} mesures entre {', '.join(c['exchanged_layers'])} ; "
                         f"couches actives inchangées : {', '.join(c['unchanged_active_layers']) or 'aucune relevée'}.")
            for pair in c["correspondences"]:
                a, b = pair["first"], pair["second"]
                dur = pair["key_durations_equal"]
                lines.append(f"  - {a['layer']} {a['span_ticks']} → {b['layer']} {b['span_ticks']} : "
                             f"{pair['attack_count']} attaques, vélocités égales : {pair['velocity_commands_equal']}, "
                             f"durées de touche égales : {dur if dur is not None else 'indéterminé'}.")
    lines += ["", "## Permutations d'appuis entre registres", ""]
    for observation in report["observations"]:
        if observation["kind"] != "register_anchor_exchange":
            continue
        for c in observation["candidate_interpretations"]:
            lines.append(f"- {c['first_span_ticks']} → {c['second_span_ticks']} : "
                         f"{c['matched_anchors']} appuis extrêmes à chaque passage.")
            for key, label in [("low_to_high","grave → aigu"),("high_to_low","aigu → grave")]:
                pair = c[key]
                lines.append(f"  - {label} : {pair['pitch_affine_offset']:+d} demi-tons ; "
                             f"hauteurs {pair['source']['midi_keys']} → {pair['response']['midi_keys']} ; "
                             f"durées de touche conservées : {pair['all_key_durations_scale']}.")
    lines += ["", "## Retours avec attaques intercalaires", ""]
    for observation in report["observations"]:
        if observation["kind"] != "anchor_preserving_figuration":
            continue
        for c in observation["candidate_interpretations"]:
            a,b = c["first"],c["second"]
            lines.append(f"- {a['span_ticks']} → {b['span_ticks']} : "
                         f"{len(a['anchor_note_ids'])} attaques d'appui communes sur la grille de {c['grid_unit_ticks']} ticks ; "
                         f"attaques intercalaires {len(a['interstitial_note_ids'])} → {len(b['interstitial_note_ids'])} ; "
                         f"vélocités des appuis égales : {c['anchor_velocities_equal']}, "
                         f"durées égales : {c['anchor_durations_equal']}.")
    lines += ["", "## Continuations contrastées après une même entrée", ""]
    for observation in report["observations"]:
        if observation["kind"] != "contrasting_incipit_continuations":
            continue
        for c in observation["candidate_interpretations"]:
            lines.append(f"- Entrée de référence au tick {c['reference_tick']} :")
            for comparison in c["comparisons"]:
                diff = comparison["first_difference"]
                suffix = (f" ; première différence, ticks relatifs {diff['reference_relative_tick']} / {diff['return_relative_tick']}"
                          if diff else f" ; aucune différence observée sur la fenêtre de {comparison['comparison_horizon_ticks']} ticks")
                lines.append(f"  - Retour au tick {comparison['return_tick']} : "
                             f"{comparison['matched_attacks']} attaques communes{suffix} ; "
                             f"vélocités égales : {comparison['matched_velocity_commands_equal']}, "
                             f"durées de touche égales : {comparison['matched_key_durations_equal']}.")
    lines += ["", "## Réorganisation et transposition de blocs", ""]
    for observation in report["observations"]:
        if observation["kind"] != "attack_block_order":
            continue
        for c in observation["candidate_interpretations"]:
            order = [i+1 for i in c["response_block_order"]]
            lines.append(f"- {c['reference']['span_ticks']} → {c['response']['span_ticks']} : "
                         f"ordre des blocs de référence {order}.")
            for i, b in enumerate(c["blocks"], 1):
                lines.append(f"  - Bloc {i} : {b['reference']['span_ticks']} → {b['response']['span_ticks']}, "
                             f"{b['shift_semitones']:+d} demi-tons, {b['attack_count']} attaques ; "
                             f"vélocités égales : {b['velocity_commands_equal']}, durées égales : {b['key_durations_equal']}.")
    lines += ["", "## Contrastes indépendants de profils et destinations", ""]
    for observation in report["observations"]:
        if observation["kind"] != "independent_profile_contrasts":
            continue
        for c in observation["candidate_interpretations"]:
            lines.append(f"- Quatre combinaisons observées ; mesures communes "
                         f"{[i+1 for i in c['common_span_indices']]} ; vélocités des cellules stables égales : "
                         f"{c['stable_velocities_equal']}, durées égales : {c['stable_key_durations_equal']}.")
            for i, axis in enumerate(c["axes"], 1):
                cells = [(v["measure_offset"]+1, v["track"], v["channel"]) for v in axis["coordinates"]]
                lines.append(f"  - Axe {i}, cellules (mesure relative, piste, canal) : {cells}.")
            for i, p in enumerate(c["passages"], 1):
                candidates = p["terminal_collection_candidates"]
                targets = "; ".join(f"{names[x['dominant_root_pc']]}7 → {names[x['target_pc']]} {x['target_modes']}"
                                    for x in candidates)
                lines.append(f"  - Réalisation {i}, ticks {p['span_ticks']} : {len(p['note_ids'])} attaques ; "
                             f"collections terminales compatibles : {targets or 'non établies'}.")
    lines += ["", "## Entrées déplacées sur un fond invariant", ""]
    for observation in report["observations"]:
        if observation["kind"] != "displaced_layer_entry":
            continue
        for c in observation["candidate_interpretations"]:
            lines.append(f"- Couche {c['displaced_layer']}, {c['displaced_attack_count']} attaques : "
                         f"déplacement de {c['onset_shift_ticks']:+d} ticks ; "
                         f"{c['background_attack_count']} attaques du fond identiques.")
            for occurrence in (c["first"], c["second"]):
                lines.append(f"  - Passage {occurrence['span_ticks']}, entrée au tick {occurrence['entry_tick']}.")
                for snapshot in occurrence["background_at_compared_offsets"]:
                    keys = ", ".join(names[pc] for pc in snapshot["pitch_classes"]) or "aucune touche active"
                    lines.append(f"    - Fond au tick {snapshot['tick']} : {keys}.")
    lines += ["", "## Réductions locales et retours harmoniques emboîtés", ""]
    for observation in report["observations"]:
        if observation["kind"] == "local_reduction":
            for c in observation["candidate_interpretations"]:
                lines.append(f"- Ticks {c['span_ticks']} : retour de collection ; retour exact des lignes : "
                             f"{c['exact_outer_voicing_return']} ; portée : {c['reduction_scope']}.")
                for line in c["line_relations"]:
                    lines.append(f"  - {line['line']} : {line['pitches']} ; {line['relation']}.")
                for other in c["middle_six_four_candidates"]:
                    lines.append(f"  - Lecture concurrente six-quatre : {other['relation']}.")
                for arrival in c["middle_to_following_dominant_arrivals"]:
                    lines.append(f"  - Arrivée de dominante compatible vers {names[arrival['expected_target_pc']]} : à conserver.")
        elif observation["kind"] == "nested_harmonic_return":
            for c in observation["candidate_interpretations"]:
                lines.append(f"- Ticks {c['span_ticks']} : retour compatible vers {names[c['target_pc']]} "
                             f"({c['target_mode']}) ; {len(c['prior_anchor_indices'])} appuis précédents, "
                             f"{len(c['contained_local_reductions'])} réductions locales incluses. Prolongation globale non établie.")
    lines += ["", "## Dominantes terminales et trajectoires supérieures", ""]
    for observation in report["observations"]:
        if observation["kind"] == "terminal_dominant_direction":
            for c in observation["candidate_interpretations"]:
                tail = c["upper_attack_trajectory"]
                description = (f"{tail['direction']} : {[n['midi_key'] for n in tail['events']]}, "
                               f"mouvements conjoints : {tail['all_nonzero_moves_stepwise']}") if tail else "indéterminée"
                lines.append(f"- Ticks {c['terminal_span_ticks']} : dominante compatible de "
                             f"{names[c['reference_target_pc']]} ({c['reference_mode']}) ; "
                             f"trajectoire des attaques extrêmes {description} ; "
                             f"inactivité de touches {c['key_inactivity_ticks']} ticks, "
                             f"dont {c['key_inactivity_to_measure_end_ticks']} jusqu'à la fin de mesure (si établi).")
        elif observation["kind"] == "contrasting_terminal_directions":
            for c in observation["candidate_interpretations"]:
                lines.append(f"- Mêmes touches terminales {c['first']['terminal_keys']} aux ticks "
                             f"{c['first']['terminal_span_ticks'][0]} et {c['second']['terminal_span_ticks'][0]}, "
                             f"directions opposées ; inactivité de fin de mesure identique : "
                             f"{c['same_terminal_key_inactivity_to_measure_end']}. Fonction cadentielle non établie.")
    lines += ["", "## Appuis graves persistants et sonorités supérieures", ""]
    for observation in report["observations"]:
        if observation["kind"] != "persistent_bass_support":
            continue
        for c in observation["candidate_interpretations"]:
            part = c["source_partition"]
            upper = [u["upper_pitch_classes"] for u in c["upper_sonorities"]]
            lines.append(f"- Ticks {c['span_ticks']} : touche grave {c['bass_midi_key']} "
                         f"(piste {part['track']}, canal {part['channel']}) ; "
                         f"{c['bass_event_count']} événements de touche ({c['support_type']}) ; "
                         f"collections supérieures {upper}. Fonction de pédale non établie.")
    for observation in report["observations"]:
        if observation["kind"] != "persistent_interior_support":
            continue
        for c in observation["candidate_interpretations"]:
            part = c["source_partition"]
            collections = [p["other_pitch_classes"] for p in c["phases"]]
            ranks = [p["register_role"] for p in c["phases"]]
            lines.append(f"- Ticks {c['span_ticks']} : touche intérieure {c['support_midi_key']} "
                         f"(piste {part['track']}, canal {part['channel']}) ; "
                         f"{c['support_event_count']} événements de touche ({c['support_type']}) ; "
                         f"rangs relatifs {ranks} ; collections des autres notes {collections}. "
                         f"Fonction de pédale non établie.")
    lines += ["", "## Combinaisons de fonctions de phrase", ""]
    for observation in report["observations"]:
        if observation["kind"] != "phrase_role_combination":
            continue
        for c in observation["candidate_interpretations"]:
            lines.append(f"- Ticks {c['span_ticks']} : {c['relation']}, {c['source_line']}, "
                         f"appui médian {c['midpoint_support']['keys']}, "
                         f"arrivée finale {names[c['reference_pc']]} ({c['reference_mode']}).")
            lines.append(f"  - Répétition initiale : {c['presentation_repetition'] is not None} ; "
                         f"retour de l'idée à mi-parcours : {c['second_half_restart'] is not None}.")
            if c["fragmentation"]:
                f = c["fragmentation"]
                lines.append(f"  - Fragment : {f['fragment_attack_count']} sur {f['basic_idea_attack_count']} attaques ; "
                             f"déplacement diatonique {f['fragment_sequence']['diatonic_shift']}, "
                             f"chromatique {f['fragment_sequence']['chromatic_shift']}.")
            lines.append("  - Fonction de phrase et demi-cadence médiane non établies.")
    lines += ["", "## Déplacements de cellules successives", ""]
    for observation in report["observations"]:
        if observation["kind"] != "adjacent_cell_sequence":
            continue
        for c in observation["candidate_interpretations"]:
            lines.append(f"- Ticks {c['span_ticks']}, {c['source_line']}, grille {c['comparison_grid_ticks']} ticks : "
                         f"{c['shift_basis']} {c['shifts']}, {c['displacement_kind']}, "
                         f"inversion de direction : {c['direction_reversal_observed']}.")
            for occ in c["occurrences"]:
                lines.append(f"  - {occ['span_ticks']} : {occ['anchor_keys']} ; "
                             f"{occ['attack_count']} attaques, {len(occ['interstitial_note_ids'])} intercalaires.")
            if c["scale_reference"]:
                ref = c["scale_reference"]
                lines.append(f"  - Gamme candidate {names[ref['tonic_pc']]} ({ref['mode']}) ; "
                             f"arrivées de référence {ref['supporting_arrival_ticks']}.")
            lines.append("  - Séquence harmonique et modulation non établies.")
    lines += ["", "## Couverture des entrées et chevauchements", ""]
    for observation in report["observations"]:
        if observation["kind"] != "reference_entry_coverage":
            continue
        for c in observation["candidate_interpretations"]:
            lines.append(f"- Référence {c['reference_line']} {c['reference_span_ticks']}, {c['reference_attacks']} attaques.")
            for i, entry in enumerate(c["entries"], 1):
                lines.append(f"  - Entrée {i} : {entry['line']} {entry['span_ticks']}, "
                             f"{entry['matched_attacks']}/{entry['reference_attacks']} attaques, "
                             f"transposition {entry['pitch_shift_semitones']:+d}, arrêt : {entry['stop_reason']}.")
            for overlap in c["delayed_cross_line_overlaps"]:
                lines.append(f"  - Entrées {[i+1 for i in overlap['entry_indices']]} : retard {overlap['delay_ticks']} ticks, "
                             f"recouvrement de portée {overlap['span_overlap_ticks']}, de touches {overlap['key_interval_overlap_ticks']}, "
                             f"deux entrées complètes : {overlap['both_complete']}.")
            lines.append("  - Identité du sujet et fonction de strette non établies.")
    lines += ["", "## Chaînes de fondamentales et déplacements parallèles", ""]
    for observation in report["observations"]:
        if observation["kind"] != "harmonic_chain":
            continue
        for c in observation["candidate_interpretations"]:
            roots = " → ".join(names[pc] for pc in c["root_pcs"])
            lines.append(f"- Ticks {c['span_ticks']} : {roots}, {c['relation']}, "
                         f"déplacements {c['shifts']} ({c['shift_basis']}).")
            for edge in c["edges"]:
                lines.append(f"  - {edge['from_tick']} → {edge['to_tick']} : "
                             f"{len(edge['dominant_arrival_candidates'])} arrivées de dominante compatibles ; "
                             f"déplacement commun des lignes {edge['uniform_line_shift_semitones']}.")
            lines.append("  - Fonction harmonique globale et modulation non établies.")
    lines += ["", "## Étendues candidates de l'ouverture imitative", ""]
    for observation in report["observations"]:
        if observation["kind"] != "opening_extent_alternatives":
            continue
        for c in observation["candidate_interpretations"]:
            lines.append(f"- Ouverture de {c['opening_window_attack_count']} attaques dans {c['reference_line']}.")
            for a in c["alternatives"]:
                lines.append(f"  - Modèle de {a['reference_attacks']} attaques : {a['complete_entry_count']} entrées complètes ; "
                             f"{len(a['delayed_overlaps'])} chevauchements.")
                for entry in a["entries"]:
                    lines.append(f"    - {entry['line']}, tick {entry['span_ticks'][0]}, "
                                 f"{entry['matched_attacks']}/{entry['reference_attacks']}, "
                                 f"transposition {entry['pitch_shift_semitones']:+d}.")
                lines.append(f"    - {len(a['continuations'])} continuations observées ; "
                             f"{len(a['recurring_accompaniments'])} paires récurrentes.")
                for pair in a["recurring_accompaniments"]:
                    lines.append(f"      - {pair['first']['line']} → {pair['second']['line']} : "
                                 f"{pair['relation']}, {pair['comparison']['matched_attacks']} attaques.")
            lines.append("  - Étendue du sujet et fonction de contre-sujet non établies.")
    lines += ["", "## Associations contrapuntiques récurrentes", ""]
    for observation in report["observations"]:
        if observation["kind"] != "entry_companion_associations":
            continue
        scope = observation["observed"]
        complete = scope["search_complete_under_contract"]
        entries = scope["complete_entry_count"]
        lines.append(f"- Référence de {scope['reference_attacks']} attaques : {entries if entries is not None else 'non dénombré'} entrées complètes, "
                     f"{scope['comparison_count']} comparaisons, recherche dans le périmètre {'achevée' if complete else 'bornée'} ; "
                     f"{len(observation['candidate_interpretations'])} association(s).")
        if not complete:
            lines.append(f"  - Limite : {scope.get('reason','inconnue')}.")
        for rel in observation["candidate_interpretations"]:
            first, second = rel["first"], rel["second"]
            covered = len(rel["companion_attack_indices_covered_by_fragments"])
            lines.append(f"  - {first['subject_line']}/{first['companion_line']} {first['subject_span_ticks']} → "
                         f"{second['subject_line']}/{second['companion_line']} {second['subject_span_ticks']} : "
                         f"{rel['classification']}, décalage relatif {rel['relative_shift_semitones']:+d} demi-tons, "
                         f"{covered}/{rel['matched_companion_attacks']} attaques accompagnatrices compatibles avec des fragments ; "
                         f"{len(rel['consonance_changes_on_common_coactive_time'])} changement(s) de consonance relative sur temps coactif commun.")
        lines.append("  - Fonction de contre-sujet et validité stylistique non établies.")
    if report.get("spectral_voicing"):
        sv=report["spectral_voicing"]
        lines += ["", "## Voicings sous profils spectraux déclarés", "",
            f"{sv['selected_attacks']} attaques dans le périmètre; {sv['excluded_pitched_attacks']} attaques pitchées exclues.",
            "Indices conditionnels, pas des mesures acoustiques des instruments ni des verdicts d'écoute."]
        for scenario in sv["scenarios"]:
            for scope in scenario["summaries"]:
                lines.append(f"- {scenario['id']} / {scope['id']}: moyenne de somme {scope['mean_between_note_sum_over_eligible_ticks']}; moyenne pondérée {scope['pair_weighted_mean_over_eligible_ticks']}; {scope['eligible_coactive_ticks']} ticks éligibles, {scope['blocked_ticks']} bloqués.")
            for scope in scenario.get('layer_exposure',{}).get('summaries',[]):
                lines.append(f"- {scenario['id']} / {scope['id']} : cible {scope['target']}, concurrent {scope['competitor']}; couverture {scope['covered_target_fraction']}; indice local {scope['local_competition_index']}; {scope['measured_target_ticks']} ticks mesurables, {scope['measured_coactive_ticks']} coactifs, {scope['blocked_target_ticks']} bloqués, {scope['unmeasurable_target_ticks']} non mesurables.")
            for scope in scenario.get('layer_exposure',{}).get('ensemble_summaries',[]):
                lines.append(f"- {scenario['id']} / {scope['id']} / {scope['ensemble_id']} : cible {scope['target']}, ensemble {scope['competitors']}; couverture {scope['covered_target_fraction']}; indice conjoint {scope['local_competition_index']}; {scope['measured_target_ticks']} ticks mesurables, {scope['blocked_target_ticks']} bloqués, {scope['unmeasurable_target_ticks']} non mesurables.")
                for margin in scope['removal_marginals']:
                    lines.append(f"  - retrait conditionnel {margin['removed_layer']} : baisse de couverture {margin['coverage_drop']}, baisse d'indice {margin['local_competition_drop']} (non additives).")
            phases=scenario.get('layer_exposure',{}).get('note_phases')
            if phases:
                for scope in phases['summaries']:
                    lines.append(f"- {scenario['id']} / {scope['id']} / {scope['ensemble_id']} : {scope['complete_notes']}/{scope['contained_notes']} notes complètement mesurées ; indices moyens par phase {scope['mean_competition_by_phase']} ; baisse/hausse/stabilité {scope['decrease_count']}/{scope['increase_count']}/{scope['unchanged_count']}.")
                for scope in phases['comparisons']:
                    lines.append(f"  - comparaison {scope['span_ids']} / {scope['ensemble_id']} : {scope['status']}, {scope.get('complete_pairs',0)} paires complètes ; écarts moyens par phase {scope.get('mean_second_minus_first_by_phase')}.")


    if report.get("audio_signal"):
        ar = report["audio_signal"]
        info = ar["audio"]
        lines += ["", "## Signal audio décodé", "",
            f"{info['duration_seconds']:.3f} s, {info['sample_rate']} Hz, {info['channels']} canal(aux).",
            f"{len(ar['windows'])} fenêtres explicites, {len(ar['transitions'])} transitions examinées, {len(ar['comparisons'])} comparaisons.",
            "Les coordonnées audio sont des indices d'échantillons, indépendants des ticks MIDI. Aucun masquage, sonie ou fonction perceptive établi."]
        for name,row in ar["transitions"].items():
            lines.append(f"- {name}: {row['direction']}, {row['status']}, durée {row['duration_seconds']} s.")
        for row in ar["paired_windows"]:
            lines.append(f"- Comparaison audio {row['id']}: rapport RMS candidat/référence {row['candidate_to_reference_rms_db']} dB; résidu/référence {row['residual_to_reference_rms_db']} dB. Le résidu n'est pas une piste isolée.")
        projection=ar["midi_clock_projection"]
        if projection:
            lines.append(f"- Projection MIDI/audio: {projection['status']}; {projection.get('projected_attack_count',0)} attaques dans le signal fourni. Décalage déclaré, non estimé.")
        for name,row in ar["windows"].items():
            rhythm=row.get("rhythm")
            if rhythm:
                lines.append(f"- Fenêtre rythmique {name} : {len(rhythm.get('recurrence',[]))} périodes déclarées, "
                             f"{len(rhythm.get('subdivision_relief',{}).get('hypotheses',[]))} profils d'accents confrontés.")
                for p in rhythm.get("recurrence",[]):
                    lines.append(f"  - Période {p['evaluated_seconds']:.3f} s : RMS {p['series']['rms']['correlation']}, flux {p['series']['positive_log_spectral_flux']['correlation']} (corrélations conditionnelles).")
                for h in rhythm.get("subdivision_relief",{}).get("hypotheses",[]):
                    lines.append(f"  - {h['id']} : relief accent / autres {h['accent_to_other_db']} dB, corrélation RMS {h['rms_pattern_correlation']}.")
                lines.append("  - Aucune battue ressentie ni métrique perceptive établie.")
            model=row.get("spectral_model")
            if model and model["status"]=="conditional_model":
                lines.append(f"- Modèle spectral {name}: {len(model['partial_data'])} pics sélectionnés, projections sur grilles et interactions conditionnelles; aucune conclusion d'écoute.")
        for row in ar.get("rhythm_sensitivity",[]):
            lines.append(f"- Sensibilité {row['id']} : {len(row['window_ids'])} variantes explicites.")
            for group in ("recurrence","accent_relief"):
                for metric,summary in row.get(group,{}).items():
                    lines.append(f"  - {group} / {metric} : maxima communs {summary['common_maximizers']} (uniquement si toutes les variantes sont mesurables).")
    if report.get("score_notation"):
        score_report = report["score_notation"]
        score = score_report["score"]
        lines += ["", "## Partition MusicXML et comparaison avec le MIDI", "",
            f"{len(score['measures'])} mesures, {len(score['parts'])} parties, {sum(n['attack'] for n in score['notes'])} attaques écrites.",
            f"{len(score_report['enharmonic_groups'])} groupes enharmoniques, {len(score_report['spelling_contexts'])} contextes harmoniques, {len(score_report['percussion_layouts'])} profils de percussion écrite.",
            "Les coordonnées de partition sont indépendantes des ticks du MIDI."]
        for group in score_report["enharmonic_groups"]:
            lines.append(f"- Touches {group['registered_multiset']} : {len(group['variants'])} graphies; occurrences et notes dans le JSON.")
        alignment = score_report["midi_alignment"]
        if alignment is not None:
            lines.append(f"- Attaques communes exactes : {alignment['matched_attack_events']} sur {alignment['score_mapped_attacks']} attaques écrites mappées et {alignment['midi_attacks']} MIDI.")
        else:
            lines.append("- Comparaison MIDI bloquée : profil GM1 non déclaré.")
    lines += ["", "## État de chaque connaissance rapprochée", "",
        "| Concept | État | Observations | Source / section |", "|---|---|---:|---|"]
    for concept in report["concept_plan"]:
        ref = concept["source_refs"][0]
        source = f"{ref['path']}:{ref['start_line']}"
        lines.append(f"| {concept['name']} | {STATE_FR[concept['state']]} | {concept['observation_count']} | `{source}` |")
    lines += ["", "## Couverture et inconnus", "",
        "Le JSON contient une ligne d'audit pour chaque cours, les références exactes des concepts, les observations "
        "et les événements qui les établissent. Une ligne sans concept rapproché est une lacune d'intégration explicite.", "",
        "La fonction harmonique, les cadences, les voix, la forme perceptive, les instruments réels et le texte chanté "
        "ne sont pas déduits automatiquement. Les entrées supplémentaires non prises en charge restent signalées comme non interprétées.", "",
        f"Empreinte des sources de connaissance : `{report['knowledge_source_fingerprint']}`.", ""]
    return "\n".join(lines)
