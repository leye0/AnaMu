"""Small, generic observational mechanisms. No phrase/function inference.

Every mechanism has a narrow evidence contract in the concept registry.
"""
from __future__ import annotations

from collections import Counter, defaultdict
import hashlib
import json
import sys
import time
from fractions import Fraction

from .harmonic_geometry import six_four_evidence, augmented_triad_context
from .six_four_inventory import inventory as six_four_inventory, figure_key as six_four_figure_key
from .modal_bass_context import modal_bass_context, confront_bass_cadence, bass_free_modal_windows, modal_borrowing_candidates
from .tonal_relations import contextual_relations
from .sonority_readings import CHORD_TEMPLATES, sonority_readings, named_readings, observed_core_readings
from .chromatic_relations import diminished_relations, augmented_sixth_relations
from .tonal_context import tonal_context_relations, SCALES
from .predominant_relations import predominant_relations
from .dominant_paths import directed_dominant_paths
from .tonal_mode_relations import tonal_mode_relations, literal_third_relations
from .functional_units import functional_units
from .ush_segmentation import ush_candidate_partitions
from .harmonic_syntax import harmonic_syntax
from .contrapuntal_relations import grid_position, line_pairs, ornament_relations, two_line_rhythmic_relations
from .vertical_consonance import consonance_context
from .polyphonic_relations import rhythmic_roles, octave_exchange_runs
from .modal_counterpoint import modal_trajectories, line_articulations, pair_runs
from .ornament_episodes import scan_ornament_episodes, ornament_role_network
from .pair_motion import unison_path_relations
from .cp_profiles import note_against_note_runs, modal_endpoint_profile, attack_envelope_trajectory
from .melodic_relations import cross_line_transformations
from .motif_development import prefix_observations, cycle_observations
from .rhythmic_process import process_observations, split_unknown_percussion_rows
from .motif_free_cycles import free_motif_cycles, summarize_free_cycles
from .motif_alignment import alignment_observations, attach_context
from .motif_discovery import discover_families, midi_family_runs
from .motif_contour import discover_contour_families, summarize_contour_families, contour_variant_relations, summarize_contour_variants
from .motif_family_variants import bridge_families, summarize_bridges, has_bridge_evidence
from .motif_sparse_variants import discover_sparse_variants, summarize_sparse
from .motif_rewrites import family_rewrite_scan, explicit_rewrite_scan, summarize_rewrites
from .motif_segmented_rewrites import segmented_rewrites, summarize_segmented
from .motif_reduction import reduction_graphs, summarize_reduction
from .motif_reduction_alignment import attach_reduction_support
from .motif_transformation_graph import transformation_network, summarize_network
from .motif_direct_transpositions import direct_transpositions, summarize_transpositions
from .motif_metric_returns import metric_returns, summarize_metric_returns
from .exact_recurrence import source_partition_recurrences
from .score_motifs import score_motif_context
from .cadential_relations import cadential_arrivals
from .cadential_trajectory import trajectory_relations
from .rhythmic_observations import rhythmic_observations
from .subdivision_relations import subdivision_contexts
from .swing_relations import swing_contexts
from .backbeat_relations import backbeat_contexts, pulse_level_backbeats
from .grouping_transitions import accent_grid_profiles, metric_grouping_observations, metric_grouping_context
from .accent_evidence import accent_contexts
from .metric_displacement import displacement_observations, ornament_metric_context
from .pulse_levels import pulse_level_profile, stable_surface_observations
from .pulse_contextual import contextual_pulse_observations
from .interlayer_timing import interlayer_observations
from .layer_translation import translation_contexts
from .partial_layer_timing import partial_layer_contexts
from .performance_timing import performance_timing_observations
from .structural_rhythm import structural_rhythm_observations
from .temporal_expression import temporal_expression_observations
from .pulse_projection import projection_observations
from .pulse_observations import pulse_observations
from .tempo_observations import clock_observations
from .formal_observations import formal_observations
from .relay_observations import relay_observations
from .register_observations import register_observations
from .figuration_observations import figuration_observations
from .continuation_observations import continuation_observations
from .memory_relations import memory_observations
from .relational_memory import relational_memory
from .continuation_context import contextual_continuations
from .harmonic_memory import harmonic_memory
from .order_observations import order_observations
from .contrast_observations import contrast_observations
from .placement_observations import placement_observations
from .reduction_relations import local_reductions, harmonic_return_spans
from .harmonic_reduction import metric_reduction
from .harmonic_rhythm import harmonic_rhythm, summarize_harmonic_rhythm
from .harmonic_phrase_hierarchy import phrase_hierarchy, summarize_phrase_hierarchy, written_phrase_roles
from .register_continuity import register_continuity
from .written_harmony_evidence import written_harmonic_evidence, summarize_written_harmony, confront_declared_shells, summarize_declared_shell_confrontation, attach_neighbor_to_ornamental
from .harmony_symbols import symbol_contexts, summarize_symbols
from .jazz_idioms import jazz_idiom_context, summarize_jazz_idioms, midi_idiom_context, summarize_midi_idioms, midi_idiom_limits, confront_idiom_symbols_with_midi, summarize_symbol_midi_confrontation, symbol_midi_confrontation_limits
from .harmonic_hierarchy import hierarchy_context, summarize_hierarchies, confront_phrase_hierarchy, confront_tonal_region_hierarchy, attach_resolution_evidence
from .declared_resolution import declared_resolution_context, summarize_declared_resolutions
from .terminal_directions import terminal_dominant_contexts, contrasting_terminal_directions
from .bass_support_relations import persistent_bass_support, persistent_interior_support
from .phrase_relations import phrase_windows
from .cell_sequences import sequence_observations
from .motif_sequence_paths import sequence_context, summarize_sequences
from .motif_piecewise import piecewise_relations, summarize_piecewise
from .motif_order_extents import discover_order_extents, summarize_order_extents
from .motif_long_order import maximal_retrogrades, rhythmic_permutation_search, summarize_long_order
from .motif_boundary_context import boundary_spans, boundary_extent_context, summarize_boundary_extents
from .subject_relations import entry_coverage
from .imitative_answers import autonomous_imitations, summarize_imitations, attach_arrival_context
from .opening_relations import opening_extent_candidates
from .opening_model_extents import opening_model_extents, summarize_opening_models
from .counterpoint_associations import counterpoint_associations
from .score_entries import score_entry_context
from .score_counterpoint import score_counterpoint_context
from .harmonic_sequences import harmonic_sequence_candidates
from .collection_regions import collection_regions, midi_collection_windows
from .pitch_support import support_observations
from .jazz_voicings import jazz_observations, reallocation_observations
from .harmonic_paths import harmonic_paths, harmonic_anchors
from .arrival_bridge import bridge_arrival_anchors
from .tonal_region_paths import tonal_region_paths
from .ornamental_harmony import ornamental_harmony_context
from .diminished_paths import diminished_paths
from .melodic_harmony import melodic_harmony
from .melodic_ornament_context import attach_contrapuntal_roles
from .minor_context import minor_context
from .dominant_contrasts import dominant_contrasts
from .altered_dominant import altered_dominant_context
from .reharmonization import reharmonization
from .motif_harmonic_context import (compare_motif_harmony, summarize_motif_harmony,
    family_anchor_pairs, rewrite_anchor_pairs, entry_anchor_pairs, written_harmonic_inputs, frame_arrivals)
from .layered_harmony import layered_harmony, midi_composite_harmony, written_composite_harmony, summarize_composite_harmony
from .texture_relations import texture_observations
from .orchestral_material import reorchestration_observations
from .percussion_relations import percussion_observations, action_constraints, gate_evidence_available
from .posttonal_observations import (frame_descriptions, frame_relations, measure_relations,
                                     row_relations, row_recurrences)


def finding(detector, kind, concepts, observed, span=None, candidates=None, limits=None):
    return {"detector": detector, "detector_version": 1, "kind": kind,
        "claim_level": "conditional_structural_candidates" if candidates else "encoded_event_observation",
        "concept_ids": concepts, "span_ticks": span, "observed": observed,
        "candidate_interpretations": candidates or [], "not_established": limits or []}


def event_inventory(features):
    channels = sorted({n["channel"] for n in features["notes"]})
    return [finding("event_inventory", "midi_inventory", ["notation.key_events"], {
        "note_attacks": len(features["notes"]), "paired_releases": sum(n["release_tick"] is not None for n in features["notes"]),
        "tracks": len(features["tracks"]), "channels_zero_based": channels,
        "controls": len(features["controls"]), "text_and_lyric_events": len(features["text_events"]),
        "warnings": len(features["warnings"]), "evidence": "features.notes, tracks, controls and warnings"},
        [0, features["end_tick"]], limits=["musical voice count", "real instrument identity", "sounding note durations"])]


def sonority_candidates(features):
    if features["profile_declared"] != "gm1":
        return []
    boundaries = defaultdict(lambda: {"start": [], "end": []})
    for note in features["notes"]:
        if note["channel"] == 9 or note["release_tick"] is None or note["release_tick"] <= note["onset_tick"]:
            continue
        boundaries[note["onset_tick"]]["start"].append(note)
        boundaries[note["release_tick"]]["end"].append(note)
    active = {}
    ticks = sorted(boundaries)
    result = []
    for i, tick in enumerate(ticks[:-1]):
        # Half-open key intervals remove releases before observing the next span.
        for note in boundaries[tick]["end"]: active.pop(note["id"], None)
        for note in boundaries[tick]["start"]: active[note["id"]] = note
        if not active:
            continue
        pitches = sorted({n["midi_key"] for n in active.values()})
        pcs = sorted({pitch % 12 for pitch in pitches})
        candidates = sonority_readings(pitches)
        partitions = defaultdict(list)
        for note in active.values():
            partitions[(note["track"], note["channel"])].append(note)
        source_readings = []
        for (track, channel), notes in sorted(partitions.items()):
            keys = sorted({n["midi_key"] for n in notes})
            readings = named_readings(keys)
            source_readings.append({"track": track, "channel_zero_based": channel,
                "midi_keys": keys, "readings": readings,
                "core_candidates": observed_core_readings(keys) if not readings else [],
                "core_search_basis": "fully_observed_cores_only_when_no_exact_named_collection",
                "active_note_ids": sorted(n["id"] for n in notes)})
        concepts = ["harmony.sonority", "harmony.lowest_pitch"]
        if any(c["pitch_set_template"] == "augmented_triad" for c in candidates):
            concepts.append("harmony.augmented_symmetry")
        if any(c["pitch_set_template"] == "diminished_seventh" for c in candidates):
            concepts.append("harmony.diminished_symmetry")
        result.append(finding("sonority_candidates", "active_key_sonority", concepts,
            {"active_note_ids": sorted(active), "midi_keys": pitches, "pitch_classes": pcs,
             "lowest_active_key": pitches[0], "profile_assumption": "gm1; channel 9 excluded",
             "time_basis": "key-down intervals; not acoustical sounding intervals",
             "source_partition_readings": source_readings,
             "harmonic_core_candidates": observed_core_readings(pitches) if not candidates else [],
             "note_identity_basis": "FIFO convention; same-key occupancy does not depend on which duplicate is released"},
            [tick, ticks[i + 1]], candidates=candidates,
            limits=["spelling", "established tonic", "harmonic function", "cadential function", "bass voice assignment", "perceptual fusion"]))
    return result


def maximal_recurrence_context(features):
    result = []
    for report in source_partition_recurrences(features):
        groups = report.get("groups", [])
        span = [groups[0]["tick"], max(g["last_release_tick"] for g in groups)] if groups else [0, features["end_tick"]]
        has_pairs = bool(report.get("pairs"))
        result.append(finding("maximal_recurrence_context", "source_partition_maximal_recurrence" if has_pairs else "source_partition_recurrence_scope",
            ["motif.exact_recurrence"] if has_pairs else [], report, span,
            limits=["source track/channel, not inferred voice; no motif identity or function established",
                "exact relative attack dates, literal pitch or direct shift; gates separate",
                "maximal aligned pairs encode all subwindows; event overlap distinguished from acoustic overlap",
                "explicit pair and output budgets; blocked partitions are not negative results"]))
    return result


def exact_recurrence(features, window_size=3):
    groups = defaultdict(lambda: defaultdict(list))
    for note in features["notes"]:
        if note["key_duration_ticks"] is not None:
            groups[(note["track"], note["channel"])][note["onset_tick"]].append(note)
    result = []
    for (track, channel), by_tick in sorted(groups.items()):
        onsets = sorted(by_tick)
        modes = ["exact_keys_and_notated_rhythm"]
        if features["profile_declared"] == "gm1" and channel != 9:
            modes.append("constant_pitch_transposition_and_same_notated_rhythm")
        for mode in modes:
            patterns = defaultdict(list)
            for i in range(len(onsets) - window_size + 1):
                window = onsets[i:i + window_size]
                first_pitch = min(n["midi_key"] for n in by_tick[window[0]])
                shift = first_pitch if mode.startswith("constant") else 0
                signature = tuple((tick - window[0], tuple(sorted(
                    (n["midi_key"] - shift, n["key_duration_ticks"]) for n in by_tick[tick]))) for tick in window)
                patterns[signature].append({"start_tick": window[0], "last_attack_tick": window[-1],
                    "end_tick": max(n["release_tick"] for tick in window for n in by_tick[tick]),
                    "reference_key": first_pitch, "note_ids": [n["id"] for tick in window for n in by_tick[tick]]})
            for signature, occurrences in patterns.items():
                if len(occurrences) < 2:
                    continue
                # Exact matches already have their own record; transposition mode
                # only adds a claim when at least one nonzero shift occurs.
                if mode.startswith("constant") and len({o["reference_key"] for o in occurrences}) == 1:
                    continue
                result.append(finding("exact_recurrence", "source_partition_recurrence", ["motif.exact_recurrence"],
                    {"track": track, "channel_zero_based": channel, "mode": mode,
                     "window_attack_groups": window_size, "signature": signature, "occurrences": occurrences,
                     "overlapping_windows_allowed": True,
                     "excluded_parameters": ["velocity", "controllers", "timbre", "articulation", "phrase role"]},
                    [min(o["start_tick"] for o in occurrences), max(o["end_tick"] for o in occurrences)],
                    limits=["musical motif identity", "imitative voice assignment", "formal return", "perceived similarity"]))
    return result


def notated_timing(features):
    conflicts = []
    for name, rows, fields in [
        ("tempo", features["tempo_events"], ("microseconds_per_quarter",)),
        ("meter", features["time_signature_events"], ("numerator", "denominator")),
    ]:
        at_tick = defaultdict(set)
        for row in rows: at_tick[row["tick"]].add(tuple(row[k] for k in fields))
        conflicts.extend({"type": name, "tick": tick, "values": sorted(values)} for tick, values in at_tick.items() if len(values) > 1)
    return [finding("notated_timing", "declared_timing", ["rhythm.notated_grid"], {
        "ticks_per_quarter": features["ticks_per_quarter"], "tempo_events": features["tempo_events"],
        "time_signature_events": features["time_signature_events"], "simultaneous_conflicts": conflicts,
        "missing_time_signature_policy": "unknown; not a declaration of 4/4",
        "missing_tempo_policy": "SMF playback default 500000 us/quarter is a convention, not evidence of expressive intent"},
        [0, features["end_tick"]], limits=["perceived pulse", "accent grouping", "anacrusis", "hypermetric phrase boundaries"])]


def velocity_commands(features):
    by_channel = defaultdict(list)
    for note in features["notes"]: by_channel[(note["track"], note["channel"])].append(note["velocity"])
    return [finding("velocity_commands", "encoded_velocity_distribution", ["sound.velocity"], {
        "partitions": [{"track": t, "channel_zero_based": c, "counts": dict(sorted(Counter(values).items())),
                        "minimum": min(values), "maximum": max(values)} for (t, c), values in sorted(by_channel.items())]},
        [0, features["end_tick"]], limits=["acoustic loudness", "perceived accent", "performer effort", "dynamic marking"])]


def sustain_commands(features):
    return [finding("sustain_commands", "literal_sustain_commands", ["sound.sustain"], {
        "events": [e for e in features["controls"] if e["control"] in (64, 66, 67)],
        "duration_model": "key releases only; damper/sostenuto/soft pedal not rendered"},
        [0, features["end_tick"]], limits=["actual pedal gesture", "sounding duration", "acoustical decay", "mallet damping"])]


def contextual_six_four(features):
    # Use shared key-down spans and the existing explicit measure grid.
    segments = pitched_segments(features)
    if not any(six_four_figure_key(f) is not None for segment in segments for f in segment):
        return []
    grid = sorted({(*span["span_ticks"], *row["signature"])
                   for row in formal_observations(features, include_partial=True)
                   for span in row["spans"]})
    result = []
    for segment in segments:
        for row in six_four_inventory(segment, six_four_evidence, grid, features["ticks_per_quarter"]):
            evidence = row["evidence"]
            result.append(finding("contextual_six_four", "six_four_context", ["harmony.six_four_context"],
                {**{k:v for k,v in row.items() if k!="candidates"},
                 "line_contract": "one active key per track/channel; bass_source_line at first tranche only"},
                [evidence[0]["span_ticks"][0], evidence[-1]["span_ticks"][1]],
                candidates=row["candidates"], limits=["collection-only geometry is weaker than corresponding-line motion",
                    "contiguous same-class figures do not imply held notes",
                    "grid position is not perceived accent",
                    "notated spelling", "independent voice identity", "tonal center", "phrase closure",
                    "stylistic or perceptual confirmation"]))
    return result


def pitched_segments(features):
    # Use the same key-down observations as the vertical and 6/4 mechanisms.
    # Silence separates segments, not necessarily musical phrases.
    notes = {n["id"]: n for n in features["notes"]}
    segments = []
    for span in sonority_candidates(features):
        ticks = span["span_ticks"]
        if not segments or segments[-1][-1]["span"][1] != ticks[0]:
            segments.append([])
        ids = span["observed"]["active_note_ids"]
        lines = {}
        for uid in ids:
            n = notes[uid]
            line = f"track:{n['track']}:channel:{n['channel']}"
            if line in lines:
                lines = None
                break
            lines[line] = n["midi_key"]
        line_ids = {f"track:{notes[uid]['track']}:channel:{notes[uid]['channel']}": uid
                    for uid in ids} if lines is not None else None
        note_spans = {line: [notes[uid]["onset_tick"], notes[uid]["release_tick"]]
                      for line, uid in line_ids.items()} if line_ids is not None else None
        segments[-1].append({"keys": span["observed"]["midi_keys"], "lines": lines,
                             "span": ticks, "ids": ids, "line_note_ids": line_ids,
                             "line_note_spans": note_spans})
    return segments


def _register_continuity_finding(detector, concept, frames, ppq, coordinates, written_notes=()):
    if not frames:
        return []
    relation = register_continuity(frames, CHORD_TEMPLATES, written_notes)
    fields = ('register_transfers','voice_exchanges','redistributions','written_relay_candidates')
    counts = {k:len(relation[k]) for k in fields}
    if not any(counts.values()):
        return []
    return [finding(detector, "harmonic_register_continuity", [concept],
        {"coordinate_system":coordinates,"ticks_per_quarter":ppq,"frame_count":len(frames),
         "relation_counts":counts,"source_geometry_counts":relation['counts'],
         "horizon_frames":relation['horizon_frames']},
        [frames[0]['span'][0],frames[-1]['span'][1]], candidates=[relation],
        limits=["source line address is not structural voice identity",
                "literal octave motion and reciprocal exchange are distinct from invertible counterpoint",
                "written relay requires explicit rests; MIDI silence is not written rest",
                "harmonic collection compatibility, not unique prolongation or phrase function",
                "perceptual continuity and actual performer identity"])]


def _metric_reduction_finding(detector, concept, frames, attacks, grid, note_keys, ppq, coordinates, phrase_roles=(), extent=None):
    if not frames or not grid:
        return []
    row = metric_reduction(frames, attacks, grid, CHORD_TEMPLATES, note_keys=note_keys)
    # The full window inventory is the evidence; references in the relations
    # refer to those window indices rather than copying or synthesizing notes.
    observed = {k:row[k] for k in ('windows','coarsest_supported_partition',
                                   'return_horizon_windows','structural_rank')}
    observed.update(coordinate_system=coordinates,ticks_per_quarter=ppq)
    candidates = {k:row[k] for k in ('edges','projected_six_four_contexts',
                                     'collection_returns','registered_bass_contexts')}
    if row['return_network']['nodes']:
        candidates['return_network'] = row['return_network']
    if row['held_bass_six_four_projections']:
        candidates['held_bass_six_four_projections'] = row['held_bass_six_four_projections']
    irregular = row['irregular_reduction']
    observed['irregular_unresolved_runs'] = irregular['unresolved_runs']
    observed['irregular_search_limits'] = irregular['skipped']
    if irregular['contexts']:
        candidates['irregular_reduction'] = {k:irregular[k] for k in
            ('contexts','arrival_candidates','adjacent_core_comparisons')}
    supported = [i for i in row['coarsest_supported_partition']
                 if row['windows'][i]['support']!='unresolved']
    candidates['supported_window_indices'] = supported
    hierarchy = phrase_hierarchy(row, frames, phrase_roles, extent)
    result = [finding(detector, "metric_harmonic_reduction", [concept], observed,
        [min(g[0] for g in grid),max(g[1] for g in grid)],
        candidates=[candidates] if any(candidates.values()) else [],
        limits=["accumulated collection is not a simultaneous chord",
                "declared measure grid and binary subdivisions are search candidates",
                "no inferred voices, acoustic continuity, unique function or phrase hierarchy",
                "unresolved windows interrupt functional return search",
                "bass event intersection is not a proof of continuous holding"])]
    rhythm = harmonic_rhythm(frames,row,attacks,grid,CHORD_TEMPLATES,ppq)
    result.append(finding(detector,"harmonic_rhythm_profile",[concept,"harmony.formula_variants"],
        dict(summarize_harmonic_rhythm(rhythm),coordinate_system=coordinates,ticks_per_quarter=ppq),
        [min(g[0] for g in grid),max(g[1] for g in grid)],candidates=[rhythm],
        limits=["collection persistence and change, not certified function duration",
                "literal and projected policies are not independent evidence",
                "internal attacks do not establish harmonic changes",
                "bar geometry does not establish perceived metric accent"]))
    thirds=list(literal_third_relations(frames))
    if thirds:
        result.append(finding(detector,"literal_third_relations",["harmony.third_related_sonorities"],
            {"coordinate_system":coordinates,"ticks_per_quarter":ppq,
             "relation_counts":dict(Counter(t["collection_relation"] for t in thirds)),
             "inverted_pairs":sum(bool(t["left_triad"]["bass_interval"] or t["right_triad"]["bass_interval"]) for t in thirds),
             "examples":thirds[:3]},[min(g[0] for g in grid),max(g[1] for g in grid)],
            candidates=thirds,limits=["exact active triads; common classes are not held voices",
                "region change requires separate arrival evidence","no inferred enharmonic spelling"]))
    if hierarchy is not None:
        hierarchy_concept = ("form.written_harmonic_phrase_hierarchy" if coordinates=="score_ticks"
                             else "form.harmonic_phrase_hierarchy")
        result.append(finding(detector,"harmonic_phrase_hierarchy",[hierarchy_concept],
            dict(summarize_phrase_hierarchy(hierarchy),coordinate_system=coordinates,ticks_per_quarter=ppq),
            hierarchy["span_ticks"],candidates=[hierarchy],
            limits=["candidate partition, not certified phrase boundaries",
                    "overlapping literal and projected arrivals are not independent evidence",
                    "same opening/closing tonic compatibility is not global key",
                    "formal role model is bounded; no selected Schenkerian hierarchy"]))
    return result


def tonal_continuation(features):
    result = []
    segments = pitched_segments(features)
    for segment in segments:
        for relation in contextual_relations(segment):
            i = relation["edge_index"]
            indices = {i, i+1}
            prior = relation["reference_arrival_edge"]
            if prior is not None:
                indices.update((prior, prior+1))
            for later in relation.get("later_reference_or_target_arrivals", []):
                j = later["edge_index"]
                indices.update((j, j+1))
            evidence = [{"segment_frame_index": j, **segment[j]} for j in sorted(indices)]
            concepts = ["harmony.dominant_continuation"]
            if "later_reference_or_target_arrivals" in relation:
                concepts.extend(["harmony.tonicization", "harmony.modulation"])
            result.append(finding("tonal_continuation", "dominant_context", concepts,
                {"edge_span_ticks": [segment[i]["span"][0], segment[i+1]["span"][1]],
                 "evidence": evidence, "segment_span_ticks": [segment[0]["span"][0], segment[-1]["span"][1]],
                 "line_contract": "one active key per track/channel; source-line correspondence only"},
                [evidence[0]["span"][0], evidence[-1]["span"][1]], candidates=[relation],
                limits=["established key", "cadential or phrase function", "notated spelling",
                        "non-chord tone reduction", "perceptual confirmation"]))
        for relation in harmonic_sequence_candidates(segment):
            result.append(finding("tonal_continuation", "harmonic_chain", ["harmony.root_motion_chain"],
                relation, relation["span_ticks"], candidates=[relation],
                limits=["inversions and ambiguous roots", "harmonic function", "modulation",
                        "formal sequence", "actual voice identity", "acoustic continuity"]))
    if segments:
        result.extend(_register_continuity_finding("tonal_continuation",
            "form.harmonic_register_continuity", [f for seg in segments for f in seg],
            features["ticks_per_quarter"],"midi_ticks"))
        grid = sorted({tuple(s["span_ticks"])
                       for r in formal_observations(features, include_partial=True) for s in r["spans"]})
        notes = [n for n in features["notes"] if n["channel"]!=9
                 and n["release_tick"] is not None and n["release_tick"]>n["onset_tick"]]
        reduction_frames = [f for seg in segments for f in seg]
        roles = []
        if not any(w["kind"] in {"unmatched_attack", "unmatched_release", "overlapping_same_key"}
                   for w in features["warnings"]):
            lines, _ = monophonic_source_lines(features)
            roles = list(phrase_windows(reduction_frames, lines, features, SCALES))
        result.extend(_metric_reduction_finding("tonal_continuation",
            "form.harmonic_reduction_metric", reduction_frames,
            [(n["onset_tick"],n["midi_key"],n["id"]) for n in notes],grid,
            {n["id"]:n["midi_key"] for n in notes},features["ticks_per_quarter"],"midi_ticks",
            roles, [0,features["end_tick"]]))
    return result


def chromatic_context(features):
    result = []
    segments = pitched_segments(features)
    # Build the candidate phrase hierarchy once over the full piece frames,
    # reusing the exact tonal_continuation route; segments share its ticks.
    hierarchy = None
    if segments:
        try:
            all_frames = [f for seg in segments for f in seg]
            grid = sorted({tuple(s["span_ticks"])
                           for r in formal_observations(features, include_partial=True) for s in r["spans"]})
            notes = [n for n in features["notes"] if n["channel"]!=9
                     and n["release_tick"] is not None and n["release_tick"]>n["onset_tick"]]
            if grid and notes:
                reduction = metric_reduction(all_frames,
                     [(n["onset_tick"],n["midi_key"],n["id"]) for n in notes], grid,
                     CHORD_TEMPLATES, note_keys={n["id"]:n["midi_key"] for n in notes})
                roles = []
                if not any(w["kind"] in {"unmatched_attack", "unmatched_release", "overlapping_same_key"}
                           for w in features["warnings"]):
                    lines, _ = monophonic_source_lines(features)
                    roles = list(phrase_windows(all_frames, lines, features, SCALES))
                hierarchy = phrase_hierarchy(reduction, all_frames, roles,
                                             [0,features["end_tick"]])
        except Exception:
            hierarchy = None
    for segment in segments:
        for row in ornamental_harmony_context(segment, hierarchy):
            last = max([row["span_ticks"][1]] + [r["span_ticks"][1] for r in row["enclosing_returns"]])
            first = min([row["span_ticks"][0]] + [r["span_ticks"][0] for r in row["enclosing_returns"]])
            elaboration_limits=["linked evidence over the same events, not independent confirmation",
                        "exact collections only (diminished seventh, augmented triad, enharmonic Ger+6/V7), contiguous three-slice local context",
                        "one source-line event differs from pitch reattack; source lines are not inferred voices",
                        "local return and enclosing tonal return do not establish structural rank",
                        "exact neighbor motif is reported present or absent per family; it does not establish ornamental function",
                        "phrase containment annotates candidate partitions and nested returns only; no unique structural rank is deduced from containment alone",
                        "ornamental function, spelling and global key not established"]
            if row.get("neighbor_evidence_collection_level"):
                elaboration_limits.append(
                    "collection-level neighbor return: lines unavailable (unavailable_line); "
                    "no voice correspondence, stable line or voice identity established")
            result.append(finding("chromatic_context", "chromatic_elaboration_function_comparison",
                ["harmony.chromatic_elaboration_context"], row, [first,last], candidates=[row],
                limits=elaboration_limits))
        for row in augmented_triad_context(segment):
            result.append(finding("chromatic_context", "augmented_triad_context",
                ["harmony.augmented_symmetry", "harmony.augmented_triad_destinations"],
                row, row["span_ticks"], candidates=row["root_readings"],
                limits=["three symmetric pitch-class roots; spelling not established",
                        "exact major/minor destination collections, not inferred chord function",
                        "later collection after one distinct intervening collection is not direct resolution",
                        "source-line motion only on immediate distinct frames; no inferred voice identity"]))
        refs = {r["edge_index"]: r for r in contextual_relations(segment)}
        for i, current in enumerate(segment):
            previous = segment[i-1] if i else None
            following = segment[i+1] if i+1 < len(segment) else None
            later = segment[i+2] if i+2 < len(segment) else None
            ref = refs.get(i, {})
            families = [
                ("harmony.diminished_context", diminished_relations(previous, current, following)),
                ("harmony.enharmonic_sixth_context", augmented_sixth_relations(
                    current, following, later, ref.get("reference_center_pc"))),
            ]
            for concept, candidates in families:
                if not candidates:
                    continue
                indices = set(range(max(0, i-1), min(len(segment), i+3)))
                prior = ref.get("reference_arrival_edge")
                if prior is not None and concept == "harmony.enharmonic_sixth_context":
                    indices.update((prior, prior+1))
                evidence = [{"segment_frame_index": j, **segment[j]} for j in sorted(indices)]
                chromatic_limits=["notated enharmonic spelling", "established key", "phrase closure",
                             "non-chord-tone reduction", "independent voice identity"]
                if any(c.get("relation") == "diminished_neighbor_collection_candidate" for c in candidates):
                    chromatic_limits.append(
                        "collection-level neighbor return only: lines unavailable (unavailable_line); "
                        "no voice correspondence or stable line established")
                result.append(finding("chromatic_context", "chromatic_context", [concept],
                    {"chord_span_ticks": current["span"], "evidence": evidence,
                     "provisional_reference_pc": ref.get("reference_center_pc"),
                     "line_contract": "one active key per track/channel; source-line correspondence only"},
                    [evidence[0]["span"][0], evidence[-1]["span"][1]], candidates=candidates,
                    limits=chromatic_limits))
    return result


def tonal_context(features):
    result = []
    concepts = {"tritone_substitution_candidate": "harmony.tritone_substitution",
                "parallel_minor_borrowing_candidate": "harmony.modal_mixture",
                "diatonic_pivot_candidate": "harmony.diatonic_pivot"}
    for segment in pitched_segments(features):
        for relation in tonal_context_relations(segment):
            i = relation["frame_index"]
            evidence = [{"segment_frame_index": j, **segment[j]} for j in relation["evidence_indices"]]
            result.append(finding("tonal_context", "tonal_context", [concepts[relation["relation"]]],
                {"chord_span_ticks": segment[i]["span"], "evidence": evidence,
                 "line_contract": "one active key per track/channel; source-line correspondence only"},
                [evidence[0]["span"][0], evidence[-1]["span"][1]], candidates=[relation],
                limits=["established key", "notated spelling", "unique pivot interpretation",
                        "style", "phrase closure", "non-chord-tone reduction"]))
    # Extend the existing detector contract and reuse the same event frames.
    preparation_concepts = {"diatonic_predominant": "harmony.predominant_path",
                            "neapolitan": "harmony.neapolitan_preparation",
                            "italian_sixth": "harmony.augmented_sixth_variants",
                            "french_sixth": "harmony.augmented_sixth_variants"}
    for segment in pitched_segments(features):
        for relation in predominant_relations(segment):
            i = relation["frame_index"]
            evidence = [{"segment_frame_index": j, **segment[j]} for j in relation["evidence_indices"]]
            result.append(finding("tonal_context", "predominant_path", [preparation_concepts[relation["family"]]],
                {"chord_span_ticks": segment[i]["span"], "evidence": evidence,
                 "line_contract": "one active key per track/channel; source-line correspondence only"},
                [evidence[0]["span"][0], evidence[-1]["span"][1]], candidates=[relation],
                limits=["established key or mode", "notated spelling", "actual voice identity",
                        "phrase closure", "non-chord-tone reduction", "style"]))
    # The path relation may cross short, explicitly measured gaps. All
    # original frames (including release-only tails) remain evidence.
    path_concepts = {"dominant_chain": "harmony.extended_dominant_path",
                     "deceptive_arrival": "harmony.deceptive_mode_arrival",
                     "associated_ii": "harmony.associated_ii_preparation"}
    frames = [frame for segment in pitched_segments(features) for frame in segment]
    for relation in directed_dominant_paths(frames):
        evidence = [{"frame_index": j, **frames[j]} for j in relation["evidence_indices"]]
        result.append(finding("tonal_context", "active_key_dominant_path", [path_concepts[relation["family"]]],
            {"observation_basis": "active_key_spans", "evidence": evidence, "line_contract": "one active key per track/channel; source-line correspondence only"},
            [evidence[0]["span"][0], evidence[-1]["span"][1]], candidates=[relation],
            limits=["established key or mode", "notated spelling", "actual voice identity",
                    "phrase closure", "acoustic continuity", "non-chord-tone reduction"]))
    for row in tonal_region_paths(frames, features["ticks_per_quarter"]):
        concepts = ["harmony.tonal_installation_evidence", "harmony.modulation"]
        if row["boundary_evidence"]["dual_roles"]:
            concepts.append("harmony.diatonic_pivot")
        result.append(finding("tonal_context", "tonal_installation_comparison", concepts,
            row, row["span_ticks"], candidates=[row],
            limits=["unique seventh-to-tonic candidate arrivals; repeated dates counted once",
                    "runs separated by active-key gaps longer than one quarter or ambiguous arrivals",
                    "bounded transition window; exact common tertian roles and semitone class correspondences",
                    "common-chord or chromatic-link geometry does not certify a pivot",
                    "no formal boundary, juxtaposition verdict, installed key or modulation established"]))
    # Keep modal bass evidence separate from tonal arrivals and collection-only regions.
    notes = {n["id"]:n for n in features["notes"]}
    segments = pitched_segments(features)
    for row in modal_bass_context(segments, notes, features["ticks_per_quarter"]):
        result.append(finding("tonal_context", "modal_bass_context", ["harmony.modal_bass_center"],
            {k:v for k,v in row.items() if k!="candidates"}, row["span_ticks"],
            candidates=row["candidates"],
            limits=["unique lowest key in the same source partition; not an inferred bass voice",
                    "short explicit gaps at adjacent segment endpoints up to a quarter of a quarter note",
                    "at least four quarter notes of observed support and five distinct pitch classes",
                    "attack counts and clipped note ticks distinct; no acoustic sustain through gaps",
                    "compatible rotation is conditional on bass as center; same collection has other centers",
                    "per-source-line melody confrontation on the same counted frames: attacks and clipped ticks by degree interval from the conditional bass pitch class, outside notes per candidate and line, first/last pitch per line; a line with no counted note in the span is an explicit abstention",
                    "characteristic degrees are per-line outside-collection facts only (e.g. raised-sixth notes against the aeolian rotation on the conditional center): no melodic mode verdict and no line elects the modal center",
                    "no established modal center, function, cadence, historical mode or style"]))
    # Same recurring-bass span: keep the strict cadential shapes and the
    # adjacent dominant edges concurrent with the bass-conditioned rotations.
    # Temporal overlap (plus the single arrival frame starting at the span
    # end) and shared note identities link them; neither reading refutes
    # the other, and interior supports are not extended to. Each
    # parallel-exchange borrowing candidate in the span also carries its
    # cadential support in the span (verified confrontation only) or
    # stays a colour candidate without cadential support; a chord
    # explained by a harmonic/melodic variant of the centre is never a
    # borrowing candidate, and no centre, function or modulation is
    # established.
    for row in confront_bass_cadence(segments, notes, features["ticks_per_quarter"]):
        result.append(finding("tonal_context", "modal_bass_cadential_confrontation",
            ["harmony.modal_bass_center", "harmony.cadential_arrival_shape"],
            {k:v for k,v in row.items() if k not in ("modal_candidates", "cadential_candidates", "dominant_edge_candidates", "borrowing_candidates")},
            row["span_ticks"],
            candidates=[{"modal_candidates": row["modal_candidates"],
                         "cadential_candidates": row["cadential_candidates"],
                         "dominant_edge_candidates": row["dominant_edge_candidates"],
                         "borrowing_candidates": row["borrowing_candidates"]}],
            limits=["strict cadential shapes reuse cadential_arrivals unchanged; adjacent dominant edges reuse dominant_relation and are not cadence shapes",
                    "per-source-line melody confrontation of the modal span is carried through in observed unchanged; it elects no center either",
                    "an arrival frame starting exactly at the span end is at_span_end, not closure of the span; interior arrivals are not promoted",
                    "temporal overlap and common note identities only; no rule opposes modal and cadential readings",
                    "absence of a cadential candidate does not refute modal compatibility, and vice versa",
                    "parallel-exchange borrowing candidates are exact chords foreign to the bass-conditioned collection; a chord also exact under a harmonic/melodic variant of the same centre is excluded, never a borrowing",
                    "borrowings without cadential support in the span stay colour candidates; no function, installed centre or modulation is established from them"]))
    # Same span without the cadential join: the borrowing candidates alone,
    # so the colour reading stays available where no cadential candidate
    # is published. Candidate status only, as above.
    for row in modal_borrowing_candidates(segments, notes, features["ticks_per_quarter"]):
        result.append(finding("tonal_context", "modal_bass_borrowing_candidates",
            ["harmony.modal_bass_center", "harmony.modal_mixture"],
            {k:v for k,v in row.items() if k!="borrowing_candidates"}, row["span_ticks"],
            candidates=row["borrowing_candidates"],
            limits=["exact parallel-exchange chords at the bass centre, foreign to the bass-conditioned collection; harmonic/melodic variants of the same centre excluded",
                    "candidate colour only: no established modal centre, function or modulation; cadential support is read on the confrontation finding, not here",
                    "bass-conditioned rotations only; same collection has other centres"]))
    # Bass-free companion: the same collections on declared active-frame
    # windows with no recurring-bass condition at all. It runs concurrently
    # with the bass-conditioned readings above (same or overlapping spans
    # do not refute each other); equivalent centres are listed and none is
    # elected, and a window under five distinct pitch classes abstains.
    for row in bass_free_modal_windows(segments, notes, features["ticks_per_quarter"]):
        result.append(finding("tonal_context", "bass_free_modal_compatibility",
            ["harmony.modal_bass_center"],
            {k:v for k,v in row.items() if k not in ("candidates", "collection_evaluations")},
            row["span_ticks"], candidates=row["candidates"],
            limits=["no recurring-bass condition: window declared only by active/stable frames; no persistent bass, lowest pitch or pedal is required, assumed or reconstructed",
                    "center_and_modal_function=not_established",
                    "retained collections and their seven equivalent rotations are compatibility candidates only; no center or mode is elected",
                    "at least five distinct pitch classes required; fewer yields explicit abstention, never an elected center",
                    "unique attacks and clipped active-note ticks; short segment gaps are explicit ticks, with no acoustic sustain through them",
                    "seven modern diatonic rotations of one collection per retained collection, not historical modes, cadence, style or function"]))
    return result


def contrapuntal_context(features):
    from .posttonal_counterpoint import midi_posttonal
    posttonal=midi_posttonal(features)
    result = [finding('contrapuntal_context','posttonal_layer_context',
        ['voices.attack_sampled_envelope','voices.independence'] if posttonal['status']=='observed' else [],
        posttonal,[0,features['end_tick']],
        limits=['literal chromatic geometry and bounded affine transformations',
                'no diagnosis of micropolyphony, free performer timing or perceptual fusion'])]
    notes = {n['id']: n for n in features['notes']}
    for segment in pitched_segments(features):
        vertical=consonance_context(segment,notes)
        if vertical.get('pair_state_count',0) or vertical['status']!='observed':
            result.append(finding('contrapuntal_context','vertical_consonance_profiles',[],vertical,
                [segment[0]['span'][0],segment[-1]['span'][1]],
                limits=['chromatic key classes, not written quality','event pairs, not inferred voices',
                        'declared comparison profiles, not style or perceptual consonance']))
        for i, current in enumerate(segment):
            if i+1 < len(segment):
                following = segment[i+1]
                pairs = line_pairs(current, following)
                if pairs:
                    result.append(finding("contrapuntal_context", "line_pair_motion", ["voices.independence","voices.pair_motion_geometry"],
                        {"evidence": [current, following], "pair_relations": pairs},
                        [current["span"][0], following["span"][1]],
                        limits=["actual musical voice identity", "stylistic prohibition", "independence as perceived"]))
            if 0 < i < len(segment)-1:
                previous, following = segment[i-1], segment[i+1]
                metric = grid_position(current["span"][0], features["ticks_per_quarter"],
                                       features["time_signature_events"])
                for candidate in ornament_relations(previous, current, following, metric):
                    concept = ("voices.suspension" if candidate["relation"] in
                               {"prepared_held_suspension_candidate", "prepared_pitch_reattacked_candidate"}
                               else "voices.ornament")
                    result.append(finding("contrapuntal_context", "contrapuntal_ornament", [concept],
                        {"dissonance_span_ticks": current["span"], "evidence": [previous, current, following]},
                        [previous["span"][0], following["span"][1]], candidates=[candidate],
                        limits=["bass-relative chromatic convention only", "perceived accent",
                                "notated tie and spelling", "historical style", "harmonic reduction"]))
        for relation in two_line_rhythmic_relations(segment):
            evidence = [segment[j] for j in relation["frame_indices"]]
            result.append(finding("contrapuntal_context", "two_line_rhythm", ["voices.rhythmic_relation"],
                {"evidence": evidence, "rhythmic_relation": relation}, relation["span_ticks"],
                limits=["species conformity", "historical practice", "perceived meter"]))
        for relation in rhythmic_roles(segment):
            result.append(finding("contrapuntal_context", "polyphonic_rhythmic_role", ["voices.polyphonic_rhythmic_roles"],
                {"evidence": [segment[j] for j in relation["frame_indices"]], "rhythmic_role": relation},
                relation["span_ticks"], limits=["source line identity only", "pair-relative consonance, not whole texture",
                    "no cantus selection, species conformity or perceived meter"]))
        for relation in octave_exchange_runs(segment):
            item = finding("contrapuntal_context", "octave_exchange_projection", ["voices.octave_exchange"],
                {"evidence": [segment[f["frame_index"]] for f in relation["frames"]], "projection": relation},
                relation["span_ticks"], limits=["conditional projection, not observed inversion",
                    "chromatic pair-relative convention, no third-part evaluation", "strict original and exchanged register ordering",
                    "no historical correctness or intent"])
            item["claim_level"] = "conditional_model_observation"
            result.append(item)
        for pair, run in pair_runs(segment):
            for relation in unison_path_relations(run):
                result.append(finding("contrapuntal_context", "unison_order_trajectory", ["voices.unison_order_trajectory"],
                    dict(relation,lines=pair), relation["unison_span_ticks"],
                    limits=["contiguous explicit pair identities only", "chromatic unison, not perceptual fusion",
                            "no interpolation across silence or stylistic judgement"]))
        ornament_episodes = []
        for pair, run in pair_runs(segment):
            ornament_episodes.extend(scan_ornament_episodes(pair, run, notes,
                metric_at=lambda tick: grid_position(tick, features["ticks_per_quarter"], features["time_signature_events"])))
        if ornament_episodes:
            result.append(finding("contrapuntal_context", "pair_ornament_episodes", ["voices.ornament"],
                {"episodes": ornament_episodes, "role_network": ornament_role_network(ornament_episodes)},
                [segment[0]["span"][0], segment[-1]["span"][1]],
                limits=["pair-relative chromatic convention", "alternative patient roles are not exclusive",
                        "encoded meter is not perceived accent", "harmonic function and written spelling not established"]))
        for relation in modal_trajectories(segment):
            kind = relation["relation"]
            ids = ["voices.pair_suspension_phases"] if kind == "pair_suspension_trajectory" else ["voices.clausula_geometry"]
            if relation.get("perfection_candidate"):
                ids.append("voices.clausula_geometry")
            result.append(finding("contrapuntal_context", kind, ids,
                {"trajectory": relation}, relation["span_ticks"], candidates=[relation],
                limits=["pair-relative chromatic consonance", "actual voice identity",
                    "historical modal or tonal function", "metrical weight and notated ties",
                    "candidate perfection only at immediate following pair state"]))
        local = list(local_reductions(segment))
        for relation in local:
            result.append(finding("contrapuntal_context", "local_reduction", ["form.local_linear_reduction"],
                {"evidence": [segment[j] for j in relation["frame_indices"]]}, relation["span_ticks"],
                candidates=[relation], limits=["actual voice identity", "structural rank", "harmonic function",
                    "notated spelling", "hierarchical reduction or deletion of notes"]))
        for relation in harmonic_return_spans(segment, local):
            result.append(finding("contrapuntal_context", "nested_harmonic_return", ["form.harmonic_return_context"],
                relation, relation["span_ticks"], candidates=[relation],
                limits=["global tonic", "phrase boundaries", "unique prolongational reading", "structural hierarchy"]))
        for relation in persistent_bass_support(segment, notes):
            result.append(finding("contrapuntal_context", "persistent_bass_support", ["harmony.persistent_bass_support"],
                relation, relation["span_ticks"], candidates=[relation],
                limits=["actual bass voice", "pedal harmonic function", "tonal center",
                    "acoustic sustain", "structural hierarchy"]))
        for relation in persistent_interior_support(segment, notes):
            result.append(finding("contrapuntal_context", "persistent_interior_support", ["harmony.persistent_bass_support"],
                relation, relation["span_ticks"], candidates=[relation],
                limits=["actual inner voice", "pedal harmonic function", "tonal center",
                    "acoustic sustain or CC64 rendering", "structural hierarchy"]))
    source_lines, excluded = monophonic_source_lines(features)
    note_count = sum(len(ns) for ns in source_lines.values())
    if 2 <= len(source_lines) <= 32 and note_count <= 4096:
        for relation in note_against_note_runs(source_lines):
            result.append(finding("contrapuntal_context", relation["relation"], ["voices.aligned_note_against_note"],
                {"profile":relation, "excluded_source_lines":excluded}, relation["span_ticks"],
                limits=["aligned attacks, not necessarily equal sounding gates or continuous notes",
                    "no selected cantus firmus, species conformity, historical correctness or inferred voice identity",
                    "pair-relative chromatic convention, other parts not evaluated"]))
        modal = modal_endpoint_profile(source_lines)
        if modal:
            result.append(finding("contrapuntal_context", modal["relation"], ["voices.modal_endpoint_evidence"],
                {**{k:v for k,v in modal.items() if k!="candidates"}, "excluded_source_lines":excluded},
                modal["span_ticks"], candidates=modal["candidates"],
                limits=["modern diatonic rotations, not historical authentic/plagal modes",
                    "whole eligible-source-line collection, not local modulation or complete texture if lines excluded",
                    "key-release interruptions are not phrase boundaries or rests in notation",
                    "no historical finalis, spelling, ficta, or stylistic verdict"]))
        envelope = attack_envelope_trajectory(source_lines)
        if envelope:
            result.append(finding("contrapuntal_context", envelope["relation"], ["voices.attack_sampled_envelope"],
                {"profile":envelope, "excluded_source_lines":excluded}, envelope["span_ticks"],
                limits=["attack samples with held keys and intervening total silence, not continuous acoustic envelope",
                    "continuing source-line identity, not perceived voices or timbre",
                    "no common-clock prescription, micropolyphony or aleatory function inferred"]))
    elif len(source_lines) >= 2:
        result.append(finding("contrapuntal_context", "contrapuntal_profile_scope",
            ["voices.aligned_note_against_note","voices.modal_endpoint_evidence","voices.attack_sampled_envelope"],
            {"status":"blocked_profile_budget","eligible_line_count":len(source_lines),
             "eligible_note_count":note_count,"maximum_lines":32,"maximum_notes":4096,
             "excluded_source_lines":excluded}, [0,features["end_tick"]],
            limits=["search not executed; absence of evidence is not evidence of absence"]))
    for relation in line_articulations(source_lines):
        result.append(finding("contrapuntal_context", relation["relation"], ["voices.articulation_boundaries"],
            {"articulation": relation, "excluded_source_lines": excluded}, [relation["tick"], relation["tick"]],
            limits=["MIDI key-up gap not notated rest or perceived breath", "eligible monophonic source lines only",
                "no phrase boundary or cadence certified"]))
    return result


def monophonic_source_lines(features):
    grouped = defaultdict(list)
    for note in features["notes"]:
        if note["channel"] != 9:
            grouped[f"track:{note['track']}:channel:{note['channel']}"].append(note)
    lines, excluded = {}, []
    for line, notes in sorted(grouped.items()):
        notes.sort(key=lambda n: (n["onset_tick"], n["id"]))
        invalid = any(n["release_tick"] is None or n["release_tick"] <= n["onset_tick"] for n in notes)
        polyphonic = any(a["release_tick"] is not None and a["release_tick"] > b["onset_tick"]
                        for a, b in zip(notes, notes[1:]))
        if invalid or polyphonic:
            excluded.append({"line": line, "reason": "nonpositive, unpaired or overlapping key intervals"})
        else:
            lines[line] = notes
    return lines, excluded


def _greedy_melody_line(notes):
    """Nearest-pitch greedy monophonic line from one polyphonic channel.

    At each distinct onset, keep the starting note closest in pitch to the
    previously kept note (highest pitch wins the first onset). Releases are
    clipped to the next kept onset so the result satisfies the strict
    monophonic contract. Returns (line, coverage) where coverage is the
    fraction of valid notes kept (one per onset group).
    """
    valid=[n for n in notes if n["release_tick"] is not None and n["release_tick"]>n["onset_tick"]]
    if not valid:
        return [],0.0
    valid.sort(key=lambda n:(n["onset_tick"],n["id"]))
    groups=[]
    for n in valid:
        if groups and groups[-1][0]==n["onset_tick"]:
            groups[-1][1].append(n)
        else:
            groups.append((n["onset_tick"],[n]))
    line=[];last=None
    for _onset,group in groups:
        if last is None:
            chosen=max(group,key=lambda n:(n["midi_key"],n["id"]))
        else:
            chosen=min(group,key=lambda n:(abs(n["midi_key"]-last),-n["midi_key"],n["id"]))
        line.append(chosen);last=chosen["midi_key"]
    out=[]
    for i,n in enumerate(line):
        rel=n["release_tick"] if i+1==len(line) else min(n["release_tick"],line[i+1]["onset_tick"])
        if rel>n["onset_tick"]:
            out.append(dict(n,release_tick=rel))
    return out,len(out)/len(valid)


def motif_family_lines(features):
    """Strict monophonic lines plus greedy-recovered lines for excluded channels.

    Strict lines are untouched (other detectors keep their contract); a
    polyphonic channel contributes a recovered line only when greedy
    extraction keeps at least 45% of its valid notes, which excludes pad
    and accompaniment textures while recovering melodic channels whose
    notes merely overlap.
    """
    lines, excluded = monophonic_source_lines(features)
    grouped=defaultdict(list)
    for note in features["notes"]:
        if note["channel"]!=9:
            grouped[f"track:{note['track']}:channel:{note['channel']}"].append(note)
    for line_id,notes in sorted(grouped.items()):
        if line_id in lines:
            continue
        extracted,coverage=_greedy_melody_line(notes)
        if len(extracted)>=4 and coverage>=0.45:
            lines[line_id]=extracted
    excluded=[e for e in excluded if e["line"] not in lines]
    return lines,excluded


def relational_memory_context(features):
    lines, excluded = monophonic_source_lines(features)
    model = relational_memory(lines)
    limits = ["Exact affine chromatic pitch and rational attack-time transformations; no diatonic adjustment, ornamentation or retrograde.",
              "Monophonic track/channel partitions only, split at extended rests; constant-pitch contexts excluded.",
              "Historical continuation attacks must finish strictly before the query context begins; no future evidence used to choose a transform.",
              "Four nested comparison scopes on the same eligible queries; at most 128 witnesses, otherwise query explicitly blocked.",
              "Projected MIDI keys and integer relative ticks only; no gate, velocity, harmony or acoustic prediction.",
              "Candidate frequency is not a probability, and a right-censored continuation is not an error."]
    result = [finding("relational_memory_context","relational_memory_scope", [],
        {**{k:v for k,v in model.items() if k!="relations"},"excluded_source_lines":excluded},
        [0,features["end_tick"]],limits=limits)]
    for relation in model.get("relations",[]):
        if relation["queries"]:
            result.append(finding("relational_memory_context","affine_continuation_retrieval",
                ["memory.relational_continuation"],relation,[0,features["end_tick"]],limits=limits))
    pitched = [dict(n, line=f"track:{n['track']}:channel:{n['channel']}")
               for n in features["notes"] if n["channel"]!=9 and n["release_tick"] is not None
               and n["release_tick"]>n["onset_tick"]]
    context = contextual_continuations(model,pitched,features["end_tick"])
    contextual_limits = [
        "Retrospective conditional substitution at attack instants with all other written partitions fixed.",
        "Accompaniment after query is observed, not predicted; no candidate gate or acoustic duration.",
        "Historical context contrast uses bass-relative conventional consonance, not perceptual quality.",
        "Endpoint relations are sampled, not proof of adjacent contrapuntal motion, errors, or cadence.",
        "Polyphonic background blocks full line-pair correspondence but not pitch-set or target tendency observations.",
        "Absent accompaniment, different attack date, censored continuation and outside-file projection remain distinct.",
        "Budget: 4096 pitched notes and 50000 candidate/witness attack samples; no ranking or generation."]
    result.append(finding("relational_memory_context","contextual_continuation_scope", [],
        {k:v for k,v in context.items() if k!="relations"},[0,features["end_tick"]],limits=contextual_limits))
    for relation in context["relations"]:
        if relation["queries"]:
            result.append(finding("relational_memory_context","conditional_continuation_context",
                ["memory.contextual_continuation"],relation,[0,features["end_tick"]],limits=contextual_limits))
    for item in result:
        item["claim_level"]="conditional_model_observation"
    return result


def memory_context(features):
    lines, excluded = monophonic_source_lines(features)
    rows = list(memory_observations(features, lines))
    limits = ["Exact written layer/key attack groups and relative ticks; no transformed motif, acoustic stream or perceived expectation.",
              "Historical continuation's final attack must precede the query's first context attack; only attacks, not full sounding gates, are considered.",
              "Recent horizon is 16 quarters, not a psychophysical memory constant; longer history retains at most 128 exemplars per query.",
              "Counts and retrospective matches are not calibrated probabilities; no prediction selected from future evidence."]
    result = [finding("memory_context","within_work_memory_scope", [],
        {"included_source_lines":sorted(lines),"excluded_source_lines":excluded,
         "scopes":[{k:v for k,v in row.items() if k!="relations"} for row in rows]},
        [0,features["end_tick"]],limits=limits)]
    for row in rows:
        for model in row.get("relations",[]):
            if not model["queries"]:
                continue
            result.append(finding("memory_context","causal_continuation_retrieval",
                ["memory.within_work_continuation"],dict(model,scope=row["scope"],attack_groups=row["attack_groups"]),
                [0,features["end_tick"]],limits=limits))
    for relation in harmonic_memory(rows,pitched_segments(features)):
        result.append(finding("memory_context","memory_harmonic_destination",
            ["memory.harmonic_expectation_interaction"],relation,
            [relation["query_tick"],relation["query_tick"]],limits=limits+[
                "Seventh-chord root candidate only; next attack may follow intervening releases or silence.",
                "Historical destination is a witnessed sonority, not a prediction of sustained current notes.",
                "At most two witnesses per candidate; not all occurrence counts are harmonically classified.",
                "No established key, cadence, voice identity or learned human expectation."]))
    for item in result:
        item["claim_level"]="conditional_model_observation"
    return result


def cross_line_melodic(features):
    lines, excluded = monophonic_source_lines(features)
    result = [finding("cross_line_melodic", "melodic_search_scope", [], {
        "included_source_lines": sorted(lines), "excluded_source_lines": excluded,
        "search_contract": "different monophonic track/channel partitions; seed 4; split at silence longer than adjacent notes"},
        [0, features["end_tick"]], limits=["true voice separation", "completeness of theme identification"])]
    for relation in cross_line_transformations(lines):
        start = relation["source"]["span_ticks"][0]
        end = max(relation["source"]["span_ticks"][1], relation["response"]["span_ticks"][1])
        result.append(finding("cross_line_melodic", "cross_line_melodic_transform",
            ["motif.cross_line_transformation"], {"source": relation["source"], "response": relation["response"]},
            [start, end], candidates=[relation], limits=["theme or subject identity", "tonal answer with adjusted intervals",
                "formal function", "perceived similarity", "notated spelling", "acoustic overlap"]))
    return result


def cadential_context(features):
    segments = pitched_segments(features)
    frames = [frame for segment in segments for frame in segment]
    result = []
    arrivals = list(cadential_arrivals(frames))
    for relation in arrivals:
        i, j = relation["arrival_index"], relation["anchor_index"]
        evidence = [{"frame_index": k, **frames[k]} for k in relation["evidence_indices"]]
        result.append(finding("cadential_context", "cadential_shape", ["harmony.cadential_arrival_shape"],
            {"arrival_tick": frames[i]["span"][0], "anchor_span_ticks": frames[j]["span"],
             "evidence": evidence, "time_basis": "literal key activity; no gap filling"},
            [evidence[0]["span"][0], evidence[-1]["span"][1]], candidates=[relation],
            limits=["established tonic", "actual soprano identity", "phrase closure", "stylistic function",
                    "acoustic sustain", "harmonic reduction"]))
    for relation in sorted(trajectory_relations(frames, arrivals), key=lambda r: r["reference"]["arrival_tick"]):
        a, b = relation["reference"], relation["changed"]
        later = relation["later_return"]
        last = later or b
        span = [frames[a["anchor_index"]]["span"][0], frames[last["arrival_index"]]["span"][1]]
        result.append(finding("cadential_context", "cadential_trajectory", ["form.cadential_trajectory"],
            {"reference": a, "changed": b, "later_return": later}, span, candidates=[relation],
            limits=["global tonic", "phrase or section membership", "formal closure",
                    "transposition of intervening material", "acoustic continuity"]))
    notes = {n["id"]: n for n in features["notes"]}
    terminal = list(terminal_dominant_contexts(segments, notes, features["end_tick"],
                    features["time_signature_events"], features["ticks_per_quarter"]))
    for relation in terminal:
        result.append(finding("cadential_context", "terminal_dominant_direction", ["harmony.terminal_dominant_direction"],
            relation, relation["segment_span_ticks"], candidates=[relation],
            limits=["actual soprano identity", "half cadence", "global tonality", "phrase boundary", "acoustic silence"]))
    for relation in contrasting_terminal_directions(terminal):
        result.append(finding("cadential_context", "contrasting_terminal_directions", ["harmony.terminal_dominant_direction"],
            relation, relation["span_ticks"], candidates=[relation],
            limits=["half cadence", "thematic identity", "formal function", "identical accompaniment", "perceptual contrast"]))
    return result


def _backbeat_findings(features):
    """The same backbeat evidence for the full and literary-reading requests."""
    result = []
    for relation in backbeat_contexts(features):
        result.append(finding("rhythmic_context", relation["kind"], ["rhythm.interlayer_timing","rhythm.subdivision_alternatives"],
            relation, relation["span_ticks"],
            limits=["explicit complete 4/4 and GM1 snare commands; strict same-source velocity tier",
                "cyclic phase alternatives and ordered offsets are not inferred motion across a barline",
                "subdivision, kick, dynamics, clock and backbeat support are independent",
                "no perceptual meter, style, tension or expressive intention inferred"]))
    for relation in pulse_level_backbeats(features):
        result.append(finding("rhythmic_context", relation["kind"],
            ["rhythm.interlayer_timing", "rhythm.subdivision_alternatives"],
            relation, relation["span_ticks"],
            limits=["explicit GM1 snare sources and complete written 4/4 measures",
                "neighboring beat levels are hypotheses; no perceived meter or genre selected",
                "same-source exclusive positions or strict velocity tier, not loudness",
                "the source tempo and measure declarations are unchanged"]))
    return result


def rhythmic_context(features, *, reading_only=False):
    if reading_only:
        return _backbeat_findings(features)
    result = []
    rows = list(rhythmic_observations(features))
    for row in rows:
        row["accent_grid_profiles"] = list(accent_grid_profiles(row))
        row["pulse_levels"] = pulse_level_profile(row, features["ticks_per_quarter"])
        concepts = ["rhythm.grid_residual", "rhythm.competing_pulse_levels"]
        if row["accent_grid_profiles"]:
            concepts.append("rhythm.metric_grouping_change")
        if row.get("subdivision_profile") is not None:
            concepts.append("rhythm.subdivision_alternatives")
        if row["metric_readings"]:
            concepts.append("rhythm.metric_hierarchy")
        if row["grouping_candidates"]:
            concepts.append("rhythm.encoded_grouping")
        result.append(finding("rhythmic_context", "rhythmic_grid_profile", concepts, row,
            row["span_ticks"], candidates=row["grouping_candidates"],
            limits=["perceived beat or accent", "notated subdivision of off-grid notes",
                    "intended microtiming", "acoustic attacks", "phrase boundaries",
                    "conditional metric readings are not established accents; held key is not a notated tie"]))
    for relation in subdivision_contexts(features):
        result.append(finding("rhythmic_context", relation["kind"], ["rhythm.subdivision_alternatives"],
            relation, relation["span_ticks"],
            limits=["explicit complete parent cells, not inferred tactus",
                "half-tick compatibility is distinct from exact occupancy and not performance tolerance",
                "factor paths share a lattice, not necessarily written nested tuplets",
                "next boundary is observed separately; no invented attack or stylistic reading"]))
    for relation in swing_contexts(features):
        result.append(finding("rhythmic_context", relation["kind"], ["rhythm.subdivision_alternatives"],
            relation, relation["span_ticks"],
            limits=["conditional parent period and consecutive actual attacks; both parity readings retained",
                "near-parent deviation is an explicit candidate bound, not a timing or perceptual norm",
                "GM1 only for named kit sources; independent snare command tier and subdivision",
                "no stylistic or perceptual swing identification"]))
    displacement_profiles = list(displacement_observations(features))
    for profile in displacement_profiles:
        result.append(finding("rhythmic_context", profile["kind"], ["rhythm.metric_hierarchy"],
            profile, profile["span_ticks"],
            limits=["fine rational grid conditional on explicit complete measures",
                "weak attack alone is not a syncopation; half-open key intervals are not acoustic duration",
                "repeated candidate hierarchy stops at a new meter anchor or partial bar",
                "same-source attacks are not inferred voices; no perceived accent"]))
    if (features.get("profile_declared") == "gm1" and
            not any(w["kind"] in {"overlapping_same_key", "unmatched_attack", "unmatched_release"}
                    for w in features.get("warnings", []))):
        for relation in ornament_metric_context(pitched_segments(features), features, displacement_profiles):
            result.append(finding("rhythmic_context", relation["kind"], ["rhythm.metric_hierarchy"],
                relation, relation["span_ticks"], candidates=[relation["candidate"]],
                limits=["same contrapuntal candidates, not independent confirmation",
                    "dissonance onset, note attack and resolution dates are distinct",
                    "bass-relative chromatic convention; no unique harmonic function, tie or perceived accent"]))
    for relation in accent_contexts(rows, features["notes"]):
        result.append(finding("rhythmic_context", relation["kind"],
            ["rhythm.metric_hierarchy", "rhythm.metric_grouping_change", "rhythm.local_spacing_contrast"],
            relation, relation["span_ticks"],
            limits=["strict range evidence per source and hierarchical cut; no weighted vote or perceptual accent",
                "attack occupancy differs from multiplicity; missing attacks are not weak velocities",
                "gate ticks are not acoustic duration; percussion and unreliable release pairing excluded",
                "off-grid layers abstain; no ranking of instruments or structural phrase functions"]))
    for relation in contextual_pulse_observations(rows, features["ticks_per_quarter"]):
        result.append(finding("rhythmic_context", relation["kind"], ["rhythm.contextual_pulse_evidence"],
            relation, relation["span_ticks"], candidates=[relation],
            limits=["integer tick lattices conditional on complete declared metric windows",
                "maximal evidence means set inclusion on observed axes at the same period, not perceived preference",
                "source partitions do not establish independent performers; no inference across missing measures or of physical tempo"]))
    for relation in stable_surface_observations(row["pulse_levels"] for row in rows):
        result.append(finding("rhythmic_context", relation["kind"], ["rhythm.competing_pulse_levels"],
            relation, relation["span_ticks"], candidates=[relation],
            limits=["exact distinct attack dates in ticks, not preserved pitch, velocity or multiplicity",
                "coarse grid occupancy and equal group durations do not prove tactus",
                "physical duration equality requires the separate tempo clock"]))
    for relation in metric_grouping_observations(rows):
        result.append(finding("rhythmic_context", relation["kind"], ["rhythm.metric_grouping_change"],
            relation, relation["span_ticks"], candidates=relation["reading_pairs"],
            limits=["attack positions and strict observed velocity-tier support; missing slots are not weak accents",
                "same tick dates do not establish physical tempo equality", "binary/ternary exchange is not proof of a notated or perceived hemiola"]))
    for relation in metric_grouping_context(rows):
        result.append(finding("rhythmic_context", relation["kind"], ["rhythm.metric_grouping_change"],
            relation, relation["span_ticks"], candidates=relation["layers"],
            limits=["source-layer candidates are not established perceptual groupings",
                "nested readings may be different hierarchical levels; non-nested readings are not proof of polymeter",
                "off-grid and sparse velocity-tier-only profiles excluded from interlayer comparison"]))
    for relation in interlayer_observations(rows):
        result.append(finding("rhythmic_context", relation["kind"], ["rhythm.interlayer_timing"],
            relation, relation["span_ticks"], limits=["ordinal correspondence is conditional, not a matched gesture",
                "attack dates and multiplicities only; no pitch, velocity, gate or acoustic identity",
                "no perceived groove, intention or formal resolution inferred"]))
    result.extend(_backbeat_findings(features))
    for relation in translation_contexts(features):
        result.append(finding("rhythmic_context", relation["kind"], ["rhythm.interlayer_timing"],
            relation, relation["span_ticks"],
            limits=["complete explicit measure references; equal date multiplicity for full ordinal support",
                "translation classes preserve all conditional cross-layer lags, not actual gesture identity",
                "partial overlap alternatives are not full translations; single dates do not establish a shape",
                "tick geometry, physical clock and command attributes independent; no expressive intention inferred"]))
    for relation in partial_layer_contexts(features):
        result.append(finding("rhythmic_context", relation["kind"], ["rhythm.interlayer_timing"],
            relation, relation["span_ticks"],
            limits=["within complete measures; date-group matches are not individual chord-note pairings",
                "explicit lag bounds and monotone objectives retain possible and forced edges, not inferred gestures",
                "raw channel-9 partitions; pitched context conditional on GM1 and reliable key releases",
                "no performer, causal synchronization, acoustic timing or perceived groove inferred"]))
    for profile in performance_timing_observations(features):
        result.append(finding("rhythmic_context", "performance_timing_profile", ["rhythm.performance_timing_profile"],
            profile, profile["span_ticks"], limits=["conditional sixteenth-grid assignment, no intended notation",
                "raw key partition on channel 9, no instrument mapping or gesture inference",
                "shared slot is not necessarily simultaneous; ambiguous assignments excluded from statistics and pairing"]))
    for relation in structural_rhythm_observations(features):
        concept = "rhythm.preparation_contrast" if relation["kind"] in ("rhythmic_preparation_contrast","rhythmic_arrival_context","rhythmic_transformed_preparation") else "rhythm.measure_period_recurrence"
        result.append(finding("rhythmic_context", relation["kind"], [concept], relation,
            relation["span_ticks"], limits=["literal attack profiles, not established formal functions",
                "key inactivity is not acoustic silence", "measure recurrence is not perceived hypermeter"]))
    for relation in temporal_expression_observations(features):
        concept = {"local_spacing_contrast":"rhythm.local_spacing_contrast",
                   "agogic_context_contrast":"rhythm.local_spacing_contrast",
                   "attack_rate_contrast":"rhythm.attack_rate_contrast",
                   "multiscale_density_profile":"rhythm.attack_rate_contrast",
                   "local_clock_placement_contrast":"rhythm.interlayer_timing",
                   "declared_clock_trajectory":"rhythm.metric_clock_relation"}[relation["kind"]]
        result.append(finding("rhythmic_context", relation["kind"], [concept], relation,
            relation["span_ticks"], limits=["conditional correspondence of repeated local pitch groups or equal notated windows",
                "key gate and key inactivity are not acoustic duration or silence",
                "attack rate is not inferred tactus; perceptual accent, rubato intent and formal function not established"]))
    for relation in projection_observations(features):
        concept = "rhythm.two_measure_timeline" if relation["kind"] == "two_measure_timeline" else "rhythm.reference_projection"
        result.append(finding("rhythmic_context", relation["kind"], [concept], relation,
            relation["span_ticks"], limits=["projected events are explicitly unobserved; no inferred metronome or inner pulse",
                "phase alternatives are not established phrase boundaries", "no genre or cultural attribution from attack patterns"]))
    return result


def pulse_context(features):
    result = []
    for row in pulse_observations(features):
        concept = "rhythm.cross_boundary_cycle" if row["kind"] == "cross_boundary_pulse" else "rhythm.layer_pulse_relation"
        result.append(finding("pulse_context", row["kind"], [concept], row, row["span_ticks"],
            candidates=[row["relation"]], limits=["perceived meter", "instrumentalist identity",
                "intentional phase or reduction", "cultural or stylistic identification"]))
    return result


def motif_development_context(features):
    result = []
    rhythm_rows = list(rhythmic_observations(features))
    for relation in process_observations(split_unknown_percussion_rows(rhythm_rows,features), features["ticks_per_quarter"]):
        result.append(finding("motif_development_context", relation["kind"], ["motif.cyclic_process"],
            relation, relation["span_ticks"], candidates=[relation],
            limits=["literal rhythmic geometry in declared source layers; motif identity and formal function not inferred",
                    "declared measure windows, conditional phase correspondence; no continuous motion between attacks or intention inferred"]))
    for relation in cycle_observations(rhythm_rows):
        result.append(finding("motif_development_context", "cyclic_motif_process",
            ["motif.cyclic_process"], relation, relation["span_ticks"], candidates=[relation],
            limits=["cycle is a complete encoded measure, not an inferred ostinato boundary",
                    "attack timing only; not pitch, accent, continuous drift or perceived phase",
                    "rotation rule is conditional on the observed contiguous run"]))
    ambiguous = any(w["kind"] in {"unmatched_attack", "unmatched_release", "overlapping_same_key"}
                    for w in features["warnings"])
    if ambiguous:
        result.append(finding("motif_development_context", "motif_prefix_scope", [],
            {"status": "blocked_ambiguous_note_pairing"}, [0, features["end_tick"]]))
        return result
    lines, excluded = monophonic_source_lines(features)
    percussion=defaultdict(list)
    for note in features['notes']:
        if note['channel']==9:
            percussion[f"track:{note['track']}:channel:9:raw-key:{note['midi_key']}"].append(note)
    cycle_runs=list(lines.items())+[(line,sorted(ns,key=lambda n:(n['onset_tick'],n['id'])))
        for line,ns in percussion.items()
        if all(n.get('release_tick') is not None and n['release_tick']>n['onset_tick'] for n in ns)
        and len({n['onset_tick'] for n in ns})==len(ns)]
    free=free_motif_cycles(cycle_runs)
    result.append(finding('motif_development_context','free_motif_cycles',
        ['motif.cyclic_process'] if free.get('series') else [],
        dict(summarize_free_cycles(free),excluded_pitched_lines=excluded),
        [0,features['end_tick']],candidates=[free] if free.get('series') else [],
        limits=free.get('limits',['bounded search; blocked is not absence'])))
    result.append(finding("motif_development_context", "motif_prefix_scope", [],
        {"included_source_lines": sorted(lines), "excluded_source_lines": excluded,
         "search_contract": "complete measures in one meter region; within a source line; minimum three attacks"},
        [0, features["end_tick"]], limits=["measure is not an inferred motif boundary"]))
    formal_rows = list(formal_observations(features))
    for relation in prefix_observations(formal_rows, lines):
        candidate = relation["status"] == "candidate"
        result.append(finding("motif_development_context", "motif_prefix_variation" if candidate else "motif_prefix_scope",
            ["motif.prefix_variation"] if candidate else [], relation, relation["span_ticks"],
            candidates=[relation] if candidate else [],
            limits=["chromatic direct or inverted head only; no internal insertion alignment",
                    "harmonic or thematic function", "perceived identity", "notated spelling"]))
    frames = [frame for segment in pitched_segments(features) for frame in segment]
    starts = [frame["span"][0] for frame in frames]
    notes = {n["id"]: n for n in features["notes"]}
    for relation in alignment_observations(formal_rows, lines):
        candidate = relation["status"] == "candidate"
        if candidate:
            attach_context(relation, frames, notes, starts)
        result.append(finding("motif_development_context",
            "motif_internal_alignment" if candidate else "motif_alignment_scope",
            ["motif.internal_alignment"] if candidate else [], relation, relation["span_ticks"],
            candidates=[relation] if candidate else [],
            limits=["bounded nearby complete measures; not inferred motif boundaries",
                    "chromatic exact matched pitches; substitution is an alternative, not an edit history",
                    "key-down background; not harmonic function or perceived thematic identity"]))
    return result


def motif_metric_context(features, strict_observation=None):
    lines, excluded = monophonic_source_lines(features)
    strict = None
    if strict_observation is not None:
        candidates = strict_observation['candidate_interpretations']
        strict = candidates[0] if candidates else dict(strict_observation['observed'], families=[])
    report = metric_returns(formal_observations(features, include_partial=True), lines, strict)
    summary = summarize_metric_returns(report)
    summary.update(excluded_source_lines=excluded, strict_observation_id=strict_observation.get('id') if strict_observation else None)
    evidence = [report] if report.get('families') else []
    return [finding("motif_metric_context", "motif_measured_block_returns" if evidence else "motif_metric_return_scope",
        ["motif.measured_block_returns"] if evidence else [], summary, [0,features["end_tick"]],
        candidates=evidence, limits=["complete bars of the same written meter and source partition; no inferred section boundaries",
            "constant-pitch recitation and internal rests admissible; literal and direct-transposed returns distinguished",
            "key durations and boundary carry separate; not a chorus classifier or acoustic analysis",
            "strict-family correspondence optional, independently bounded search"])]


def motif_direct_transposition_context(features):
    lines, excluded = monophonic_source_lines(features)
    report = direct_transpositions(list(lines.items()))
    summary = summarize_transpositions(report)
    summary.update(excluded_source_lines=excluded, included_source_lines=sorted(lines))
    evidence = [report] if report.get('pairs') else []
    return [finding("motif_direct_transposition_context", "maximal_direct_pitch_transpositions" if evidence else "direct_transposition_scope",
        ["motif.direct_pitch_transposition"] if evidence else [], summary, [0,features["end_tick"]],
        candidates=evidence, limits=["explicit GM1 monophonic source lines, no inferred voice or diatonic spelling",
            "pitch-only and proportional onset relations independent; rests retained",
            "no motif boundaries, tonal function, approximate identity or perceptual identity",
            "bounded pair enumeration and evidence; blocked is not absence of transposition"])]


def motif_family_context(features, *, reading_only=False):
    lines, excluded = motif_family_lines(features)
    runs = midi_family_runs(lines)
    report = discover_families(runs)
    summary = {k:v for k,v in report.items() if k not in ('families','containment_edges')}
    summary.update(excluded_source_lines=excluded, included_source_lines=sorted(lines),
                   family_count=len(report['families']) if isinstance(report.get('families'),list) else None,
                   edge_count=len(report['containment_edges']) if isinstance(report.get('containment_edges'),list) else None)
    candidates = [report] if report.get('families') else []
    results = [finding("motif_family_context", "autonomous_motif_families" if candidates else "motif_family_scope",
        ["motif.autonomous_families"] if candidates else [], summary, [0,features["end_tick"]],
        candidates=candidates, limits=["strict monophonic lines plus greedy nearest-pitch recovered lines (coverage >= 0.45) from polyphonic channels; extended rests split search runs",
            "no inferred subject boundaries, formal function, causal descent or perceptual identity",
            "window, family, membership and edge budgets; blocked is not empty success"])]
    if reading_only:
        return results
    bridges = bridge_families(report, runs, max_family_pairs=20000)
    evidence = [bridges] if has_bridge_evidence(bridges) else []
    results.append(finding("motif_family_context", "motif_family_variation_bridges" if evidence else "motif_family_bridge_scope",
        ["motif.family_variation_bridges"] if evidence else [], summarize_bridges(bridges), [0,features["end_tick"]],
        candidates=evidence, limits=["strict membership unchanged; first-anchored densification and isolated head-gap variation only",
            "closed-family representatives; gates evaluated separately; no inferred causality or motif identity",
            "independent search budgets for the two stages, blocked stages explicitly identified"]))
    sparse = discover_sparse_variants(report, runs, max_checks=2600)
    evidence = [sparse] if sparse.get('relations') else []
    results.append(finding("motif_family_context", "motif_sparse_family_variants" if evidence else "motif_sparse_variant_scope",
        ["motif.sparse_family_variants"] if evidence else [], summarize_sparse(sparse), [0,features["end_tick"]],
        candidates=evidence, limits=["both outer attacks preserved under a single affine pitch/time map",
            "date-grid and ordinal path alternatives, bounded internal changes, gates evaluated separately",
            "closed-family reference; disjoint witness required; no causal edit history or perceptual identity"]))
    piecewise = piecewise_relations(runs)
    evidence = [piecewise] if piecewise.get('relations') else []
    results.append(finding("motif_family_context", "motif_piecewise_transformations" if evidence else "motif_piecewise_scope",
        ["motif.piecewise_transformations"] if evidence else [], summarize_piecewise(piecewise), [0,features["end_tick"]],
        candidates=evidence, limits=["maximal absolute interval matches, signed segments and independent temporal scales",
            "one-gap or one-interval segments are local evidence, not thematic units",
            "ordinal attack mapping, no inferred edits or thematic identity"]))
    contour = discover_contour_families(runs, axis=report.get('axis','midi_key'), max_groups=400)
    evidence = [contour] if contour.get('groups') else []
    results.append(finding("motif_family_context", "motif_contour_families" if evidence else "motif_contour_scope",
        ["motif.contour_families"] if evidence else [], summarize_contour_families(contour), [0,features["end_tick"]],
        candidates=evidence, limits=["signed contour shape and reduced gap proportions only; exact interval magnitudes are not required for grouping",
            "a group is emitted only when at least one other disjoint occurrence agrees on the signed endpoint interval",
            "contour recurrence is not thematic identity, phrase function or perceptual equivalence"]))
    variants = contour_variant_relations(runs, axis=report.get('axis','midi_key'))
    evidence = [variants] if variants.get('relations') else []
    results.append(finding("motif_family_context", "motif_contour_variants" if evidence else "motif_contour_variant_scope",
        ["motif.contour_families"] if evidence else [], summarize_contour_variants(variants), [0,features["end_tick"]],
        candidates=evidence, limits=["exact 5-attack interval seed required; at most 3 inserted attacks in total",
            "every retained anchor matches pitch under the seed affine map and lies exactly on the seed-scaled date grid",
            "zero-insertion pairs are excluded (exact families cover them); no thematic identity inferred"]))
    order_segments = list(pitched_segments(features))
    order_frames = [frame for segment in order_segments for frame in segment]
    order_arrivals = [segment[a['arrival_index']]['span'][0] for segment in order_segments for a in cadential_arrivals(segment)]
    # The shared MIDI sonority frames contain unique pitches. Reconstruct
    # multiplicities from event IDs for the per-note vertical context only.
    reduction_notes={n['id']:n for n in features['notes']}
    reduction_frames=[dict(f,keys=sorted(reduction_notes[u]['midi_key'] for u in f['ids'])) for f in order_frames]
    metric_at=lambda tick: grid_position(tick,features['ticks_per_quarter'],features['time_signature_events'])
    episodes=[ep for segment in order_segments for pair,run in pair_runs(segment)
              for ep in scan_ornament_episodes(pair,run,reduction_notes,metric_at=metric_at)]
    reduction=reduction_graphs(runs,frames=reduction_frames,metric_at=metric_at,
                               ornament_episodes=episodes if order_frames else None)
    evidence=[reduction] if reduction.get('graphs') else []
    results.append(finding("motif_family_context","motif_reduction_alternatives",
        ["motif.reduction_alternatives"] if evidence else [],summarize_reduction(reduction),
        [0,features["end_tick"]],candidates=evidence,
        limits=["competing retained-note paths within monophonic runs; encoded metric and actual gates",
                "local melodic geometry and exact attacked ornament episodes; no harmonic verdict"]))
    if 'motif_rewrite_references' in features:
        rewrites=explicit_rewrite_scan(features['motif_rewrite_references'],runs,frames=order_frames)
    else:
        rewrites=family_rewrite_scan(report,runs,frames=order_frames,
                                      max_references=features.get('motif_rewrite_max_references'),
                                      reference_slice=features.get('motif_rewrite_reference_slices',{}).get('midi_key'),
                                      max_checks=80000, max_maps=30000)
    attach_reduction_support(rewrites, reduction)
    evidence=[rewrites] if rewrites.get('relations') else []
    results.append(finding("motif_family_context","motif_combined_rewrites",
        ["motif.combined_rewrites"] if evidence else [],summarize_rewrites(rewrites),
        [0,features["end_tick"]],candidates=evidence,
        limits=["explicit reference or all eligible closed-family members under a scope budget",
                "independent date grid and conditional ordinal gap DAGs; no fixed edit-count ceiling",
                "supplied rational time scales, supported pitch-offset segments, no inferred edit history"]))
    if 'motif_rewrite_references' in features:
        segmented=explicit_rewrite_scan(features['motif_rewrite_references'],runs,frames=order_frames,scanner=segmented_rewrites)
    else:
        segmented=family_rewrite_scan(report,runs,frames=order_frames,scanner=segmented_rewrites,
            max_references=features.get('motif_rewrite_max_references'),
            reference_slice=features.get('motif_segmented_rewrite_reference_slices',
                features.get('motif_rewrite_reference_slices',{})).get('midi_key'),
            max_work=18000)
    attach_reduction_support(segmented, reduction)
    evidence=[segmented] if segmented.get('relations') else []
    results.append(finding("motif_family_context","motif_segmented_rewrites",
        ["motif.segmented_rewrites"] if evidence else [],summarize_segmented(segmented),
        [0,features["end_tick"]],candidates=evidence,
        limits=["two or more supported local rational scales; fixed pitch sign with independent offsets",
                "local date grids and unresolved jointures; explicit bounds and no identity inferred"]))
    for axis, order, extents in (('midi_key',True,False),('pitch_class',True,False),('midi_key',False,True)):
        _kw = dict(max_checks=6000,max_output=8000,max_evidence=250000,maximum=20) if order else dict(max_checks=1600,max_output=20000,max_evidence=400000)
        ordered = discover_order_extents(runs,axis,frames=order_frames,arrivals=order_arrivals,
                                         include_order=order,include_extents=extents,**_kw)
        evidence = [ordered] if any(ordered.get(k) for k in ('reversals','permutations','extent_relations')) else []
        results.append(finding("motif_family_context", "motif_order_rewriting" if order else "motif_extent_alternatives",
            ["motif.ordered_rewriting" if order else "motif.free_extent_alternatives"] if evidence else [],
            summarize_order_extents(ordered), [0,features["end_tick"]], candidates=evidence,
            limits=["explicit monophonic runs, independent order and sounding-interval reflection",
                    "multiset alternatives are not ordered identity; no phrase or cadence function inferred",
                    "bounded reversal/permutation search and separately bounded affine extent search"]))
    for axis in ('midi_key','pitch_class'):
        retro = maximal_retrogrades(runs,axis,max_steps=120000)
        evidence = [retro] if retro.get('relations') else []
        results.append(finding("motif_family_context","motif_maximal_retrogrades",
            ["motif.ordered_rewriting"] if evidence else [],summarize_long_order(retro),
            [0,features["end_tick"]],candidates=evidence,
            limits=["maximal disjoint reverse windows by independent pitch, attack, and interval bases",
                    "no fixed attack ceiling; bounded work and evidence; no thematic identity"]))
    rhythm = rhythmic_permutation_search(runs,max_checks=30000,max_pairs=800,max_evidence=60000)
    evidence = [rhythm] if rhythm.get('relations') else []
    results.append(finding("motif_family_context","motif_rhythmic_permutations",
        ["motif.ordered_rewriting"] if evidence else [],summarize_long_order(rhythm),
        [0,features["end_tick"]],candidates=evidence,
        limits=["independent gate and onset-gap multisets, rational scaling, nontrivial order",
                "not a unique editing history; 4–12 attacks by default"]))
    boundary_windows = list(features.get('motif_boundary_windows',[]))
    for row in formal_observations(features, include_partial=True):
        layer=row['source_partition']
        line=f"track:{layer['track']}:channel:{layer['channel']}"
        if line not in lines:continue
        dates=[span['span_ticks'][0] for span in row['spans']]+[row['spans'][-1]['span_ticks'][1]]
        boundary_windows.extend(boundary_spans(dates,'explicit_meter_grid',line,max_intervals=2))
    for segment in order_segments:
        if not segment:continue
        dates=[segment[a['arrival_index']]['span'][0] for a in cadential_arrivals(segment)]
        if dates:
            boundary_windows.extend(boundary_spans([segment[0]['span'][0],*dates,segment[-1]['span'][1]],
                                                   'cadential_candidate_interval',max_intervals=2))
    bounded=boundary_extent_context(runs,boundary_windows,arrivals=order_arrivals,frames=order_frames)
    evidence=[bounded] if bounded.get('relations') else []
    results.append(finding("motif_family_context","motif_boundary_extent_alternatives",
        ["motif.free_extent_alternatives"] if evidence else [],summarize_boundary_extents(bounded),
        [0,features["end_tick"]],candidates=evidence,
        limits=["independently supplied bounds, complete gates, no crossing run barrier",
                "candidate arrivals and explicit roles do not establish phrase functions"]))
    network = transformation_network(report, bridges, sparse, runs,
                                     frames=order_frames)
    evidence = [network] if network.get('edges') else []
    results.append(finding("motif_family_context", "motif_transformation_network" if evidence else "motif_network_scope",
        ["motif.transformation_network"] if evidence else [], summarize_network(network), [0,features["end_tick"]],
        candidates=evidence, limits=["two-hop and longer transformations composed on common exact persistent anchor offsets",
            "chronological nonoverlapping witnesses are verified separately; no inferred causal descent",
            "strict families unchanged; singleton endpoints excluded and upstream blockages explicit"]))
    harmony_lines={n['id']:f"track:{n['track']}:channel:{n['channel']}" for n in features['notes']}
    for source,source_report in [('family',report),('combined',rewrites),('segmented',segmented)]:
        anchors=family_anchor_pairs(source_report) if source=='family' else rewrite_anchor_pairs(source_report,source)
        harmony=compare_motif_harmony(anchors,features['notes'],order_frames,harmony_lines,
            arrivals=frame_arrivals(order_segments),episodes=episodes,destination_horizon_ticks=features['ticks_per_quarter'],
            max_pairs=8000,max_links=3500,max_slices=120000)
        results.append(finding("motif_family_context","motif_harmonic_context",
            ["harmony.reharmonized_invariant_line"] if harmony.get('pair_count') else [],
            dict(summarize_motif_harmony(harmony),source=source,source_status=source_report['status'],axis=source_report.get('axis')),
            [0,features['end_tick']],candidates=[harmony] if harmony.get('pair_count') else [],
            limits=harmony.get('limits',['bounded harmonic context search'])))
    return results



def clock_context(features):
    result = []
    for row in clock_observations(features):
        result.append(finding("clock_context", "metric_clock_change", ["rhythm.metric_clock_relation"], row,
            [row["tick"], row["tick"]], candidates=[row["clock_relation"]],
            limits=["perceived beat", "chosen metric modulation", "actual acoustic timing",
                    "nominal measure duration assumes constant local tempo"]))
    return result


def formal_context(features):
    rows = list(formal_observations(features))
    result = [finding("formal_context", "independent_formal_axes", ["form.independent_returns"], row,
                    row["span_ticks"], candidates=row["return_candidates"],
                    limits=["thematic identity", "harmonic function", "inferred voices", "phrase boundaries",
                            "acoustic or held-note collections", "perceived formal hierarchy"])
              for row in rows]
    for relation in relay_observations(rows, features):
        result.append(finding("formal_context", "source_profile_exchange", ["orchestration.reciprocal_exchange"],
            relation, relation["span_ticks"], candidates=[relation],
            limits=["thematic priority", "instrument identity", "perceived balance", "phrase membership",
                    "articulation and acoustic sustain", "partial or transposed exchange"]))
    for relation in register_observations(rows, features):
        result.append(finding("formal_context", "register_anchor_exchange", ["orchestration.register_anchor_exchange"],
            relation, relation["span_ticks"], candidates=[relation],
            limits=["voice separation", "harmonic bass function", "thematic identity",
                    "acoustic register", "intervening notes and sustained pitches"]))
    for relation in figuration_observations(rows, features):
        result.append(finding("formal_context", "anchor_preserving_figuration", ["motif.anchor_preserving_figuration"],
            relation, relation["span_ticks"], candidates=[relation],
            limits=["structural hierarchy", "melodic voice assignment", "ornament function",
                    "perceived thematic identity", "acoustic sustain"]))
    for relation in continuation_observations(rows, features):
        result.append(finding("formal_context", "contrasting_incipit_continuations", ["form.contrasting_continuations"],
            relation, relation["span_ticks"], candidates=[relation],
            limits=["thematic identity", "recapitulation function", "global tonality",
                    "acoustic continuity and expressive interpretation", "partial or transposed returns"]))
    for relation in order_observations(rows, features):
        result.append(finding("formal_context", "attack_block_order", ["form.attack_block_order"],
            relation, relation["span_ticks"], candidates=[relation],
            limits=["thematic identity", "section boundaries", "recapitulation function",
                    "partial or ambiguous matches", "global tonal function", "acoustic continuity"]))
    for relation in contrast_observations(rows, features):
        result.append(finding("formal_context", "independent_profile_contrasts", ["form.independent_profile_contrasts"],
            relation, relation["span_ticks"], candidates=[relation],
            limits=["thematic identity", "intentional experimental design", "perceptual independence",
                    "simultaneous dominant sonority", "cadential function", "global tonality", "acoustic continuity"]))
    for relation in placement_observations(rows, features):
        result.append(finding("formal_context", "displaced_layer_entry", ["form.displaced_layer_entry"],
            relation, relation["span_ticks"], candidates=[relation],
            limits=["thematic identity", "instrument identity", "formal or tonal return",
                    "harmonic function of incomplete pitch sets", "acoustic sustain", "perceived salience"]))
    if not any(w["kind"] in {"unmatched_attack", "unmatched_release", "overlapping_same_key"}
               for w in features["warnings"]):
        lines, _ = monophonic_source_lines(features)
        frames = [frame for segment in pitched_segments(features) for frame in segment]
        for relation in phrase_windows(frames, lines, features, SCALES):
            result.append(finding("formal_context", "phrase_role_combination", ["form.phrase_role_combination"],
                relation, relation["span_ticks"], candidates=[relation],
                limits=["actual phrase boundaries", "half cadence at midpoint", "thematic identity",
                        "historical style", "complete formal taxonomy", "global tonality"]))
        for report in sequence_context(list(lines.items()), frames):
            summary = summarize_sequences(report)
            candidates = [report] if report.get('paths') else []
            result.append(finding("formal_context", "free_cell_sequence_paths", ["motif.adjacent_cell_sequence"] if candidates else [],
                summary, [0,features["end_tick"]], candidates=candidates,
                limits=["encoded line and exact relative attack dates; no inferred voice or perceptual boundaries",
                        "bounded gap search; two-attack cells are weak evidence; blocked is not absence",
                        "harmonic sequence, modulation, causal development and formal function not established"]))
        for relation in sequence_observations(frames, lines, features, SCALES):
            result.append(finding("formal_context", "adjacent_cell_sequence", ["motif.adjacent_cell_sequence"],
                relation, relation["span_ticks"], candidates=[relation],
                limits=["thematic identity", "harmonic sequence", "modulation", "structural rank",
                        "perceived accent", "inferred voice", "unobserved tail"]))
        imitation = autonomous_imitations({line:[[n] for n in notes] for line,notes in lines.items()},
                                          minimum=4,head_limit=3,frames=frames)
        attach_arrival_context(imitation,frames,cadential_arrivals(frames))
        evidence = [imitation] if imitation.get('relations') else []
        result.append(finding("formal_context", "autonomous_cross_line_imitations", ["motif.reference_entry_coverage"] if evidence else [],
            summarize_imitations(imitation), [0,features["end_tick"]], candidates=evidence,
            limits=["explicit monophonic source lines; no inferred spelling or tonal adaptation from MIDI",
                    "searched extents not subject boundaries; strictly delayed distinct lines",
                    "overlap of spans is not a stretto verdict; blocked is not absence"]))
        opening_models=opening_model_extents({line:[[n] for n in notes] for line,notes in lines.items()},
            metric_at=lambda tick: grid_position(tick,features['ticks_per_quarter'],features['time_signature_events']))
        result.append(finding('formal_context','opening_model_extents',
            ['motif.opening_extent_alternatives'] if opening_models.get('models') else [],
            summarize_opening_models(opening_models),[0,features['end_tick']],
            candidates=[opening_models] if opening_models.get('models') else [],
            limits=['alternative early models, not an inferred subject boundary','explicit monophonic source lines','encoded gaps and meter, not acoustic silence or pickup function']))
        association_references = set()
        for relation in entry_coverage(lines):
            association_references.add(tuple(relation['reference_note_ids']))
            result.append(finding("formal_context", "reference_entry_coverage", ["motif.reference_entry_coverage"],
                relation, relation["span_ticks"], candidates=[relation],
                limits=["subject identity and extent", "tonal answer", "counter-subject",
                        "stretto function", "inferred voice", "perceptual salience"]))
        for relation in opening_extent_candidates(lines):
            association_references.update(tuple(a['reference_note_ids']) for a in relation['alternatives'])
            result.append(finding("formal_context", "opening_extent_alternatives",
                ["motif.opening_extent_alternatives"] + (["motif.recurring_entry_accompaniment"]
                    if any(a["recurring_accompaniments"] for a in relation["alternatives"]) else []),
                relation, relation["span_ticks"], candidates=[relation],
                limits=["subject boundary", "tonal answer", "countersubject function",
                        "invertible counterpoint", "actual voice identity", "perceptual identity"]))
        for reference in sorted(association_references):
            relation = counterpoint_associations(lines, reference)
            if relation is None:
                continue
            combinations = relation["combinations"]
            item = finding("formal_context", "entry_companion_associations",
                ["voices.entry_companion_association", "voices.observed_pair_disposition"],
                {k:v for k,v in relation.items() if k!="combinations"}, [0,features["end_tick"]],
                candidates=combinations, limits=["exact chromatic and rhythmic matches only",
                    "complete selected candidate extent, not certified subject",
                    "companion notes wholly inside entry, at least three attacks, distinct event sets",
                    "pair-relative consonance, not whole texture or historical correctness",
                    "absence of exact fragment does not establish independent countersubject",
                    "register reversal of selected coactive notes only, not whole work",
                    "bounded search, no inferred voices or acoustic continuity"])
            result.append(item)
    return result


def pitch_collection_context(features):
    """Attack-only evidence; no use of key-release pairing."""
    rows = list(formal_observations(features, include_partial=True))
    result = []
    for relation in measure_relations(rows, features):
        membership = relation['kind']=='measure_collection_membership'
        concepts = ['pitch.collection_class', 'pitch.scale_membership'] if membership else [
            'pitch.collection_class', 'pitch.collection_transformations']
        result.append(finding('pitch_collection_context', relation['kind'], concepts,
            relation, relation['span_ticks'], limits=['tonic or axis', 'harmonic function', 'inferred voice',
            'thematic identity', 'sounding collection', 'formal segmentation']))
    windows = midi_collection_windows(features)
    regions = [r for threshold in ('0','1/8') for r in collection_regions(windows, 'attacks', threshold)]
    for region in regions:
        result.append(finding('pitch_collection_context', 'attack_collection_region',
            ['pitch.collection_regions_attacks'], region, region['span_ticks'],
            limits=['tonal center','formal segmentation','perceived salience','individual note function']))
    notes = [n for n in features['notes'] if n['channel']!=9]
    for profile in support_observations(notes,windows,regions,
            lambda n: f"track:{n['track']}:channel:{n['channel']}"):
        result.append(finding('pitch_collection_context','attack_pitch_support',
            ['pitch.support_attacks'] + (['pitch.inversion_pair_evidence'] if profile['aggregate']['inversion_pair_axes'] or any(l['profile']['inversion_pair_axes'] for l in profile['layers']) else []),profile,profile['span_ticks'],
            limits=['tonal center','privileged axis','perceptual salience','inferred voices']))
    return result


def pitch_paired_context(features):
    """Independent key-down and ordered-row routes with explicit pairing guard."""
    segments = pitched_segments(features)
    rows = list(formal_observations(features, include_partial=True))
    lines, excluded = monophonic_source_lines(features)
    result = [finding('pitch_paired_context', 'active_pitch_class_structure', ['pitch.vertical_collection'],
              relation, relation['span_ticks'], limits=['chord function','centers','acoustic sustain'])
              for relation in frame_descriptions(segments)]
    for relation in frame_relations(segments):
        result.append(finding('pitch_paired_context', 'successive_pitch_class_relation', ['pitch.vertical_collection'],
            relation, relation['span_ticks'], limits=['voice correspondence','tonal or nonfunctional syntax',
            'perceptual continuity','sound during silence']))
    for relations in (row_relations(rows,lines), row_recurrences(lines)):
        for relation in relations:
            result.append(finding('pitch_paired_context','ordered_twelve_pitch_window_comparison',
                ['pitch.ordered_twelve_attacks'], dict(relation,excluded_source_lines=excluded),
                relation['span_ticks'], limits=['unique row segmentation','serial compositional intent',
                'serial rhythm or timbre','polyphonic row ordering','inferred voices']))
    windows = midi_collection_windows(features, duration_available=True)
    regions = [r for threshold in ('0','1/8') for r in collection_regions(windows,'duration_segments',threshold)]
    for region in regions:
        result.append(finding('pitch_paired_context','key_duration_collection_region',
            ['pitch.collection_regions_duration'], region, region['span_ticks'],
            limits=['acoustic sustain','tonal center','formal segmentation','individual note function']))
    notes = [n for n in features['notes'] if n['channel']!=9]
    scopes = regions + [r for threshold in ('0','1/8') for r in collection_regions(windows,'attacks',threshold)]
    for profile in support_observations(notes,windows,scopes,
            lambda n: f"track:{n['track']}:channel:{n['channel']}",True):
        result.append(finding('pitch_paired_context','duration_pitch_support',
            ['pitch.support_duration'] + (['pitch.layer_support_contrast'] if profile['layer_support_contrasts'] else []),profile,profile['span_ticks'],
            limits=['acoustic sustain','tonal center','perceptual salience','polytonality','inferred voices']))
    return result


def jazz_voicing_context(features, ornament_episodes=()):
    result = []
    for observation in jazz_observations(pitched_segments(features), features):
        kind = observation['kind']
        if kind == 'voicing_geometry':
            concepts = ['harmony.registered_voicing']
            candidates = observation['chord_candidates']
            if candidates:
                concepts.append('harmony.extended_chord_scale_candidates')
        else:
            concepts = ['harmony.registered_voicing']
            candidates = observation['arrival_candidates']
            if candidates:
                concepts.append('harmony.jazz_guide_arrivals')
        result.append(finding('jazz_voicing_context',kind,concepts,observation,
            observation['span_ticks'],candidates=candidates,
            limits=['harmonic function','chord spelling','unique chord or scale','inferred voice correspondence','sounding duration']))
    paths = harmonic_paths(features)
    limits = ['coattack anchors with at least three distinct pitch classes; not complete chord segmentation',
              'bass-root candidates restricted to lowest newly attacked key; active and held keys separate',
              'four-quarter onset horizon; intervening smaller attack groups recorded but not interpreted',
              'deferred_compatible_target_chord: immediate anchor not on the target root, every intervening coattack a dominant7 candidate, every onset gap within the horizon, scan stops at the first inadmissible gap, and the final dominant edge keeps the same target root and relation onto a compatible destination quality; prolongation_edges preserve each step',
              'guide pitch-class destinations are not actual voice resolutions; no key or cadence verdict',
              'rootless voicings, arpeggiated changes and other harmonic functions may be missed']
    result.append(finding('jazz_voicing_context','harmonic_path_scope',[],
        {k:v for k,v in paths.items() if k!='relations'},[0,features['end_tick']],limits=limits))
    for row in paths['relations']:
        concepts = ['harmony.associated_ii_preparation'] if row['kind']=='associated_ii_path' else ['harmony.extended_dominant_path']
        if row['kind']=='associated_ii_path' and row['incoming_preparation']:
            concepts.append('harmony.extended_dominant_path')
        result.append(finding('jazz_voicing_context',row['kind'],concepts,row,row['span_ticks'],
            candidates=[row],limits=limits))
    # Reuse the observed coattack anchors; do not run another segmentation.
    if paths['status'] == 'observed':
        mode_report = tonal_mode_relations(paths['anchors'], features['ticks_per_quarter'])
    else:
        mode_report = {'status': paths['status'], 'anchor_count': paths['anchor_count'], 'relations': []}
    mode_limits = ['exact root-position tonic/dominant coattack shapes; at least one V-to-tonic endpoint',
        'bounded brackets of up to eight anchor edges and four quarters per onset gap; intervening groups retained by index',
        'coattack and active-key collections separate; no inferred voices or spelling',
        'scale variants are conditional chord memberships, not a single governing scale or directional melodic-minor rule',
        'third-related triads or local arrivals do not establish tonal-region changes']
    result.append(finding('jazz_voicing_context','tonal_mode_scope',[],
        {k:v for k,v in mode_report.items() if k!='relations'},[0,features['end_tick']],limits=mode_limits))
    mode_concepts = {'minor_variant_context':'harmony.minor_collection_context',
                     'parallel_minor_context':'harmony.modal_mixture',
                     'third_related_sonorities':'harmony.third_related_sonorities'}
    for row in mode_report['relations']:
        result.append(finding('jazz_voicing_context',row['family'],[mode_concepts[row['family']]],
            row,row['span_ticks'],candidates=[row],limits=mode_limits))
    # Keep the ordinary coattack analysis intact; permit only independently
    # identified literal root-third arrivals into the functional vocabulary.
    if paths['status'] == 'observed':
        dyad_anchors = harmonic_anchors(features, min_pitch_classes=2)
        bridge = bridge_arrival_anchors(
            [frame for segment in pitched_segments(features) for frame in segment],
            paths['anchors'], dyad_anchors)
        functional_anchors = bridge['anchors']
        units = functional_units(functional_anchors, features['ticks_per_quarter'])
        units.update(anchor_basis='coattacks_plus_cadential_root_third_arrivals',
                     ordinary_anchor_count=bridge['original_anchor_count'],
                     promoted_anchor_count=bridge['promoted_anchor_count'])
        bridge_limits = ['same encoded events: alignment is not independent confirmation',
            'exact active note identities, collections and lowest key at both endpoints',
            'only root-position V–I candidates with an exact root-third destination are promoted',
            'no invented fifth or generalized dyad, no inferred voice, center or phrase closure']
        result.append(finding('jazz_voicing_context','cadential_anchor_alignment_scope',[],
            {k:v for k,v in bridge.items() if k not in ('anchors','relations')},
            [0,features['end_tick']],limits=bridge_limits))
        for row in bridge['relations']:
            result.append(finding('jazz_voicing_context','cadential_anchor_alignment',
                ['harmony.cadential_anchor_alignment'],row,row['span_ticks'],
                candidates=[row],limits=bridge_limits))
    else:
        units = {'status': paths['status'], 'anchor_count': paths['anchor_count'], 'relations': []}
    unit_limits = ['Beaudet-inspired candidate units, not the complete USH method or segmentation',
        'coattack and active pitch-class/bass agreement; two-class tonic only with explicit cadential alignment',
        'at most twelve anchor edges and four quarters per onset gap; no invented sustain',
        'exact tertian roles and compatible structural slots; substitutions do not replace observed notes',
        'triadic fifth motion requires reference support or chromaticity inside a reference window',
        'plagal candidates are bounded preparation-to-tonic unit candidates only (surrounding tonic or isolated pair): observed degree 2/4 preparation, tonic in the bass, explicit target, linked anchors, no dominant-to-target at the preparation anchor; isolated pairs are suppressed when the tonic anchor belongs to a functional unit in another center or reads as a predominant toward the next dominant in another center, when the preparation anchor is a principal dominant elsewhere, or when it terminates an earlier plagal candidate; no cadence, phrase boundary or closure is established for any plagal candidate',
        'local arrivals can overlap and nest; no established center, phrase closure, or complete harmonic reduction']
    boundary_limits = ['candidate-unit geometry on anchor indices only: shared anchor, nesting, overlap, contiguity or gap',
        'expanded_start/minimal_dominant_start disagreements and nested arrivals matched against the sibling terminal arrival are confrontations, not resolutions',
        'all concurrent readings preserved unmerged; pair budget explicit, truncation never a negative result',
        'no established phrase boundary, global segmentation, center, cadence or harmonic reduction']
    boundary_report = {'status':units.get('boundary_relation_status','not_computed'),
        'boundary_relation_count':len(units.get('boundary_relations') or [])}
    result.append(finding('jazz_voicing_context','candidate_boundary_scope',[],
        boundary_report,[0,features['end_tick']],limits=boundary_limits))
    for row in units.get('boundary_relations') or []:
        result.append(finding('jazz_voicing_context','candidate_boundary_confrontation',
            ['harmony.functional_unit_candidate'],row,row['span_ticks'],
            candidates=[row],limits=boundary_limits))
    result.append(finding('jazz_voicing_context','functional_unit_scope',[],
        {k:v for k,v in units.items() if k!='relations'},[0,features['end_tick']],limits=unit_limits))
    for row in units['relations']:
        concepts = ['harmony.functional_unit_candidate']
        if row.get('interventions') or any(e['preferred'] not in ('same_degree','cycle_neighbor','unresolved')
                                         for e in row.get('edges',[])):
            concepts.append('harmony.functional_cycle_intervention')
        result.append(finding('jazz_voicing_context',row['kind'],concepts,row,
            row['span_ticks'],candidates=[row],limits=unit_limits))
    if paths['status'] == 'observed':
        ush_report = ush_candidate_partitions(units, anchors=functional_anchors,
            ppq=features['ticks_per_quarter'], max_partitions=8, max_search_nodes=50000)
    else:
        ush_report = ush_candidate_partitions(units,
            anchor_count=units.get('anchor_count'), max_partitions=8, max_search_nodes=50000)
    ush_limits = unit_limits + boundary_limits + list(ush_report.get('limits') or [])
    result.append(finding('jazz_voicing_context','ush_candidate_partition_scope',[],
        {k:v for k,v in ush_report.items() if k!='partitions'},
        [0,features['end_tick']],limits=ush_limits))
    for row in ush_report.get('partitions') or []:
        span = row.get('span_ticks')
        if not (isinstance(span, list) and len(span) == 2):
            span = [0, features['end_tick']]
        result.append(finding('jazz_voicing_context','ush_candidate_partition',
            ['harmony.functional_unit_candidate'],row,span,
            candidates=[row],limits=ush_limits))
    if paths['status'] == 'observed':
        syntax = harmonic_syntax(functional_anchors, units, features['ticks_per_quarter'], include_beaudet=True, allow_jump=True)
        syntax['anchor_basis'] = units['anchor_basis']
    else:
        syntax = {'status': paths['status'], 'anchor_count': paths['anchor_count'], 'relations': []}
    syntax_limits = ['nine operational templates inspired by functional syntax, not the twenty-motif Beaudet catalogue',
        'terminal-aligned contiguous anchor suffixes by default; observed degrees and substituted structural slots distinct',
        'bounded explicit jump only after contiguous and flagged-interpolation attempts fail: at most one interior template position elided, never the principal-dominant or final position, and only with a real separating anchor between the matched positions; elided degree, template index and separating anchor index are exposed in jumped_positions, with no silent jump',
        'multiple matches may describe the same events; no frequency estimate or independent proof count',
        'recurrences pair consecutive compatible templates and may share one boundary anchor',
        'sequence models of two to six bass-anchored collections of at least three classes; promoted dyads remain boundaries',
        'fifth-only models require initial rhythmic symmetry and contrasting shapes or a dominant-seventh fifth edge',
        'bounded anchored internal variation on the chromatic path (chantier 34): a model of at least three sonorities whose first and last positions reproduce exactly (same relative shape, one constant chromatic displacement) may vary at interior positions only; every deviating position is enumerated in internal_deviations with expected vs observed shape and root, the model block itself is never rewritten to absorb a deviation, exact candidates carry internal_deviations explicitly empty, and parallel dominant endings whose head or tail does not anchor exactly are never promoted; systematic diatonic quality variation remains the separate diatonic candidate and is not duplicated here',
        'diatonic sequence candidates reuse the shared degree_readings primitive under each declared candidate tonic and single collection (major, natural/harmonic/melodic minor): immediate reproduction at one palier (plus or minus one scale degree, constant), model of at least two sonorities, quality of every sonority and its per-position change exposed; concurrent tonic/collection candidates are kept without electing a centre, the chromatic-exact path is unchanged, and no modulation or voice identity is deduced from the diatonic displacement',
        'beaudet marche classification (chantier 34, verified at the source 2026-12-20: marche.htm, classification-marche.htm fig.21, tripartite.htm): a numbered type (1-12 = model kind droit/retrograde/combinaison x progression seconde/tierce x direction descendante/ascendante) is emitted only on the diatonic path when every criterion is observed on fields already exposed by the candidate (model degrees and degree_readings roots forming the V-I reference couple, signed degree displacement, dominant/tonic structures of fig.20 restricted to the pitch-class sets read unambiguously), conditional on the candidate tonic/collection which stays not established; type 1 additionally abstains because the melodic voice symmetry required by the definition page is not established (voice_identity stays not_established); chromatic candidates (exact, anchored-variation and active-slice) always abstain with the missing criteria named (bass-anchored fundamentals only, progression interval in scale degrees not established without a declared collection or spelling), and no modulation is ever deduced from a type',
        'tripartite structure (tripartite.htm): the model block and reproduction blocks are exposed from the candidate blocks; the closing formula is attested only when a tonic-arrival formula reading in the same harmonic_syntax call starts exactly at the last reproduction anchor, otherwise the closing part stays not_established with the missing criterion named; concurrent closing readings are kept in closing_formula_candidates without election beyond catalogue-first ordering',
        'no inferred voice identity, complete chord segmentation, modulation or phrase verdict']
    beaudet_limits = syntax_limits + [
        'eleven named catalogue templates (motifs 1, 2, 3, 6, 7, 8, 11, 12, 13, 16) encoded beside the nine generic templates, which are unchanged and keep catalogue_identity not_established',
        'a beaudet reading leaves not_established only with its named motif and verified source record; motifs needing a secondary dominant, Neapolitan, inversion, optional chord or two-stave counterpoint stay explicitly unencoded',
        'beaudet kernels are read only on realised tonic arrivals; unwitnessed motifs abstain explicitly (beaudet_motif_report), never a fabricated reading',
        'combinations (melange) stay not encoded (illustrated on scores, not schematic degree figures); the twelve marche types are encoded only under their three stated classification criteria on the diatonic path, with chromatic candidates, potential type 1, models outside the V-I reference couple or of more than three sonorities, unrecognised dominant/tonic structures, and tripartite closings without a tonic-arrival formula starting at the last reproduction anchor abstaining explicitly by named missing criteria (beaudet_marche_classification, tripartite_structure)']
    result.append(finding('jazz_voicing_context','harmonic_syntax_scope',[],
        {k:v for k,v in syntax.items() if k!='relations'},[0,features['end_tick']],limits=syntax_limits))
    for row in syntax['relations']:
        cid = {'multi_sonority_sequence_candidate':'harmony.multi_sonority_sequence',
               'diatonic_sequence_candidate':'harmony.multi_sonority_sequence',
               'interpolated_sequence_candidate':'harmony.interpolated_sequence',
               'beaudet_formula_candidate':'harmony.beaudet_catalogue_motifs'}.get(
                   row['kind'],'harmony.formula_variants')
        row_limits = beaudet_limits if row['kind']=='beaudet_formula_candidate' else syntax_limits
        result.append(finding('jazz_voicing_context',row['kind'],[cid],row,
            row['span_ticks'],candidates=[row],limits=row_limits))
    diminished = diminished_paths(features, paths)
    diminished_limits = limits + ['dyad-inclusive coattack view for diminished destinations only',
        'root-third dyads are weaker than complete core arrivals; inversion kept separate',
        'singleton source partition motion, not inferred voice identity',
        'later fifth arrivals bounded by 32 quarters and first gap beyond anchor horizon; no modulation verdict']
    result.append(finding('jazz_voicing_context','diminished_path_scope',[],
        {k:v for k,v in diminished.items() if k!='relations'},[0,features['end_tick']],limits=diminished_limits))
    for row in diminished['relations']:
        result.append(finding('jazz_voicing_context',row['kind'],['harmony.diminished_extended_arrival'],row,
            row['span_ticks'],candidates=row['readings'],limits=diminished_limits))
    lines, excluded = monophonic_source_lines(features)
    melodic = melodic_harmony(features, lines)
    melodic_with_roles = attach_contrapuntal_roles(melodic, ornament_episodes)
    melodic_limits = ['each target note is compared slice by slice against every stable background frame its gate overlaps after a background-covered attack; a slice span is the note-gate x frame intersection (background_span_ticks keeps the full frame), with no background at attack counted per note without a slice',
        'source partition is not inferred melody, bass or voice; below-background targets may change the harmonic reading',
        'at least two background pitch classes; root-at-bass chord candidates plus all four exact diminished readings and rootless guide shells as concurrent hypotheses (root_present False, never bass_is_root)',
        'counts distinguish covered target slices (note x frame occurrences, a note may repeat across slices) and covered target notes (distinct notes), abstentioned slices from insufficient background classes or no declared chord reading, and notes without background at attack; multiple_readings_windows counts covered slices with more than one reading',
        'collection coverage (collection_covered/covered_by_collections) and declared-extension availability (declared_extension_available/tension_status) are separate fields: scale membership is not availability, and a declared extension outside every covering collection remains visible as declared_available_not_covered; no scale is elected',
        'extension/tension notes also carry encoded_metric_position/encoded_metric_status from the declared grid (unknown_no_declared_grid when absent) and next_in_source_line within the same slice group (move_semitones, tick gaps, in_core) or an explicit no-following status: encoded grid position is not perceived accent, and an observed return to the core is not a required resolution or a fault',
        'partition-local context (chantier 18): previous/next_in_source_line_note_id, approach/departure semitone moves, same-window (gate overlaps the background frame) and core-interval flags are the really adjacent notes of the target own monophonic partition, explicit null at partition head/end; on_encoded_beat/on_encoded_measure_start are the encoded grid position or null without a declared signature, never perceived accent',
        'resolution_within_window is attested only by the next core_member note of the same partition whose gate overlaps the same background frame (resolution_note_id), otherwise explicitly false; passing/neighbor candidates reuse stepwise_ornament_role and additionally require both bounds in that window with core intervals, appoggiatura candidates require a leap approach then an inverse stepwise exit to a core interval in-window: local geometries only, no ornament detection beyond them, style verdict or required resolution',
        'extension model and scale membership are conditional, not availability, ornament, harmonic function or style verdicts',
        'full scale coverage concerns only the covered target notes of the slice, not the work or a tonal center']
    melodic_role_limits = melodic_limits + [
        'contrapuntal_candidate_roles are joined by patient note_id from pair ornament episodes already produced by contrapuntal_context; candidates are non-exclusive and conditional, with preparation_note_id, resolution_note_id, moves_semitones and partner identifiers preserved',
        'reported metric accent is the encoded_grid_position from grid_position carried by the episode, labelled non-perceptive; perceived accent is not established',
        'a note without a matching pair episode keeps contrapuntal_candidate_roles null; no contrapuntal role is invented']
    result.append(finding('jazz_voicing_context','melodic_harmony_scope',[],
        {**{k:v for k,v in melodic.items() if k!='relations'},'excluded_source_lines':excluded},
        [0,features['end_tick']],limits=melodic_limits))
    for row in melodic_with_roles['relations']:
        result.append(finding('jazz_voicing_context','melodic_harmony_roles',['harmony.melodic_role_against_background'],row,
            row['span_ticks'],candidates=row['comparisons'],limits=melodic_role_limits))
    altered = altered_dominant_context(features, paths, melodic, lines)
    altered_limits = ['alterations are relative pitch-class spelling hypotheses, not score notation',
        'coattack bass-root readings and independent stable background readings remain distinct',
        'anchor endpoints require singleton source partitions, not inferred voice separation or adjacency',
        'melodic transitions require the actual next note in the same stable background window',
        'presence of an extension or semitone approach is not a stylistic or functional verdict']
    result.append(finding('jazz_voicing_context','altered_dominant_scope',[],
        {k:v for k,v in altered.items() if k!='relations'},[0,features['end_tick']],limits=altered_limits))
    for row in altered['relations']:
        result.append(finding('jazz_voicing_context',row['kind'],['harmony.altered_dominant_tension_context'],row,
            row['span_ticks'],limits=altered_limits))
    reharmonized = reharmonization(features, lines, melodic)
    reharm_limits = ['same monophonic source partition, exact registered intervals with constant chromatic offset (inversion excluded), relative onsets and gates, not inferred theme',
        'four-attack seeds, nonoverlapping greedy extensions per (delay, offset), no extended-rest crossing within a window',
        'entire_segment pairs cover exactly both split_at_extended_silences segment bounds (source_span_ticks equals source_segment_span_ticks and response_span_ticks equals response_segment_span_ticks, with segment indexes and attack counts); partial_window pairs are strict sub-windows of their segments, and a pairing covering both whole segments is emitted once as entire_segment, never duplicated as a partial window for the same segment couple; the extended-rest split is a search scope, not an established musical phrase, and short internal rests stay inside the relative onsets',
        'background comparisons over note-gate x stable-frame intersections after a background-covered attack, not target rests or acoustic sustain',
        'pitch-class or bass contrast is not proof of a new chord or function; stable chord roles reused only when available',
        'pitch-class collection, bass class and registered bass are separate slice axes; a bass-class change alone does not establish a collection, chord or function change',
        'paired observations may overlap across delays and partitions; no probability, aesthetic or compositional intent verdict',
        'each paired note keeps the complete source and response melodic_harmony readings (root_pc, quality, relative_pc, role, compatible_scales_at_note) for that note, strictly duplicate readings removed, distinct concurrent readings never merged and no chord, scale or center elected; pair_reading_state is identical_hypotheses, overlapping_hypotheses, disjoint_hypotheses, readings_only_on_source, readings_only_on_response or absent_on_both_sides from those two complete sets, with explicitly empty lists marking absence (including one- or two-class backgrounds); paired_note_* counters cover every paired note']
    result.append(finding('jazz_voicing_context','reharmonization_scope',[],
        {k:v for k,v in reharmonized.items() if k!='relations'},[0,features['end_tick']],limits=reharm_limits))
    for row in reharmonized['relations']:
        result.append(finding('jazz_voicing_context','repeated_line_background_comparison',
            ['harmony.reharmonized_invariant_line'],row,row['span_ticks'],limits=reharm_limits))
    layered = layered_harmony(features)
    layer_limits = ['explicit key intervals with identical attack and release in a source partition or ensemble',
        'source partition and co-gating do not establish independent musical voices or instrumental roles',
        'registered geometry, triad readings, background register relation and union chord candidates are separate',
        'independent triadic blocks require disjoint source partitions and overlapping gates; no polychord or bitonality verdict',
        'constant-geometry comparisons use adjacent nonoverlapping groups in one source partition, gap at most four quarters',
        'nontertiary layer against background: co-gated block of at least three distinct keys whose stacking family is not a triad reading, confronted with its active background slices (background keys and bass included); no triad reading is required of the layer, no function or polytonality verdict follows, and union chord readings remain separate candidates',
        'constant_layer_structure background is the pooled background of each block gate; held means the same registered bass, changed a different one, and absent stays explicit with no invented bass; the total sonority is never declared constant',
        'colour/function separation is structured, not prose only: constant_layer_structure and nontertiary_layer_background relations carry geometric_description (preserved stacking_regime/geometry/adjacent intervals), compatible_chord_reading_alternatives (unelected chord_candidates by scope: block, source_block, response_block, block_plus_background or full_sonority_slice), function_status=not_established, tonal_function_established=false and fundamental_elected=false with elected_fundamental_pc=null; a quartal geometry and a compatible chord candidate (for example a minor7 without fifth) coexist in those fields without electing a root or a tonal function, and no artificial contradiction is inferred between them',
        'existing kinds constant_layer_structure/nontertiary_layer_background/triad_layer_background/independent_triad_overlap and concepts harmony.constant_layer_structure (constant only) / harmony.layered_triad_context (other layered relations) are unchanged; the new fields are additive structured alternatives on the constant and hybrid relations']
    result.append(finding('jazz_voicing_context','layered_harmony_scope',[],
        {k:v for k,v in layered.items() if k!='relations'},[0,features['end_tick']],limits=layer_limits))
    for row in layered['relations']:
        layer_concepts = {'constant_layer_structure':'harmony.constant_layer_structure',
                          'nontertiary_layer_background':'harmony.layered_triad_context',
                          'triad_layer_background':'harmony.layered_triad_context',
                          'independent_triad_overlap':'harmony.layered_triad_context'}
        concepts = [layer_concepts.get(row['kind'],'harmony.layered_triad_context')]
        result.append(finding('jazz_voicing_context',row['kind'],concepts,row,row['span_ticks'],limits=layer_limits))
    composite=midi_composite_harmony(features)
    result.append(finding('jazz_voicing_context','composite_harmony_profile',
        ['harmony.layered_triad_context'] if composite['relations'] else [],
        summarize_composite_harmony(composite),[0,features['end_tick']],candidates=composite['relations'],
        limits=composite.get('limits',['bounded source analysis'])))
    contrasts = dominant_contrasts(features)
    contrast_limits = ['exact root-position dominant seventh or fifth-omitted shell or admitted altered shell (relative 1, 3, 6, 8) on coattack anchors, active classes and bass concordant with fundamental in the bass',
        'adjacent qualifying anchors with two pitch classes minimum, gap at most four quarters; no complete segmentation',
        'prior/later direct target support bounded by 32 quarters and same gap-delimited segment, not key inference',
        'voice tendency and uniform translation need complete singleton partition correspondence',
        'deceptive, parallel and tritone-substitute shapes are competing contextual evidence, not cadence, nonfunctional, stylistic or tension-resolution verdicts',
        'altered sources expose every spelling hypothesis from ALTERATIONS and competing natural degrees (relative 2, 4, 7, 9) present in the collection; no spelling is elected and coexistence is not a decided replacement',
        'dominant-like coattacks outside the contract (extension outside the admitted alteration set, discordant active classes or non-fundamental bass) are reported as out_of_contract occurrences, never silently classified',
        'deferred prolongation walks an admitted occurrence (exact or altered) through intervening admitted dominant anchors, every onset gap at most four quarters and every step a dominant_edge (ordinary descending fifth or tritone substitute); the walk stops at the first gap beyond the horizon, the first non-dominant intermediate, a changed target with no dominant edge, or the first compatible arrival, and a successful deferred terminal arrival exposes every edge separately from the unchanged immediate outcome',
        'an interrupted prolongation walk fabricates no arrival and leaves the immediate outcome or observed status unchanged; no modulation, established centre or functional verdict is derived from a prolongation',
        'uniform-translation dominant sequences aggregate maximal contiguous runs of at least three admitted shells (exact or altered) whose every consecutive step shares the same complete singleton-partition correspondence and one non-zero uniform line shift, every gap at most four quarters, per-step shifts listed; steps claimed by an immediate target, substitute or target-dominant outcome, by a dominant_edge or by a deferred prolongation keep that priority and break the run, so descending-fifth chains are not reported as planing sequences',
        'a broken singleton correspondence, a zero or non-uniform shift, a non-admitted intermediate or a gap beyond the horizon ends a uniform-translation sequence without fictitious extension; the relation is geometric and observed only, asserting no planing intention, perceived colour, absent function or constant structure beyond the reported steps',
        'functional-evidence separation is structured, not prose only: every dominant_context_occurrence (exact, altered, substitute, deferred or planing-sequence member) carries function_status=not_established, tonal_function_established=false, a flat evidence_status and a functional_evidence_status object (segment, target_pc, is_abstention, abstention_reason, excluded_from_contrast_outcome_counts, prior/later_target_support, deceptive_mode_support, deferred_outcome/deferred_arrival_tick, substitute_target_modes, basis); evidence_status is supported_by_direct_reference_arrival_in_segment (own immediate or deferred direct target arrival in the segment), deceptive_with_supported_mode (deceptive shape whose mode appears in a segment reference arrival), observed_continuation_without_segment_target_support (observed continuation reaching no own target or deferred target arrival in the segment; prior/later reference arrivals stay retained separately and do not by themselves reclassify it), not_observable_within_horizon_abstention (no next anchor within the horizon or confounded next anchor), or abstention_out_of_contract_not_classified',
        'abstentions are explicit and distinct from observed continuations without segment target support: not_observable_within_horizon_abstention and abstention_out_of_contract_not_classified carry is_abstention=true with an abstention_reason, are excluded_from_contrast_outcome_counts, and are counted neither as functional failure nor as perceived colour; contrast relations and uniform-translation sequences aggregate functional_evidence_status_counts plus a per-occurrence functional_evidence_by_occurrence list (anchor_tick, source_kind, outcome, evidence_status, is_abstention) and an abstention_count, without losing the distribution, and the scope finding carries the same top-level counts',
        'no evidence_status or functional_evidence_status field asserts an absent function, a tonal centre, a cadence or a perceived colour, and none describes intention; the fields describe only the evidence available in the segment for that occurrence']
    result.append(finding('jazz_voicing_context','dominant_contrast_scope',[],
        {k:v for k,v in contrasts.items() if k not in ('relations','occurrences','sequences')},[0,features['end_tick']],limits=contrast_limits))
    for row in contrasts['occurrences']:
        end = (row['following_anchor'] or row['anchor'])['tick']
        result.append(finding('jazz_voicing_context','dominant_context_occurrence',['harmony.dominant_context_contrast'],row,
            [row['anchor']['tick'],end],limits=contrast_limits))
    for row in contrasts['relations']:
        result.append(finding('jazz_voicing_context',row['kind'],['harmony.dominant_context_contrast'],row,
            row['span_ticks'],limits=contrast_limits))
    for row in contrasts.get('sequences', []):
        result.append(finding('jazz_voicing_context',row['kind'],['harmony.dominant_context_contrast'],row,
            row['span_ticks'],limits=contrast_limits))
    modes = minor_context(features)
    mode_limits = ['bounded coattack windows between matching dominant arrivals or initial tonic shape and arrival',
        'scale membership and exact tertian roles are separate from tonal function',
        'sevenths missing the fifth are explicit separate alternatives; melodic minor is an ascending collection, not melodic direction',
        'unmatched intermediate arrival breaks the window, even if a tonicization; no global key inference',
        'held pitches and bass must match anchor pitch classes and bass class for contextual labels; no perceptual claim']
    result.append(finding('jazz_voicing_context','mode_collection_scope',[],
        {k:v for k,v in modes.items() if k!='relations'},[0,features['end_tick']],limits=mode_limits))
    for row in modes['relations']:
        result.append(finding('jazz_voicing_context',row['kind'],['harmony.minor_collection_context'],row,
            row['span_ticks'],limits=mode_limits))
    for observation in reallocation_observations(features):
        result.append(finding('jazz_voicing_context','voicing_reallocation',['texture.exact_voicing_reallocation'],
            observation,observation['span_ticks'],limits=['audible balance','real instrumentation','musical role','inferred form']))
    idiom_limits = midi_idiom_limits() + [
        'same kernel as the written route; MIDI rows are observed candidates, never declared symbols',
        'written route (score_notation_context/declared_jazz_idioms) is unchanged',
        'formal_observations spans bound the searched explicit-signature grid only; '
        'they are never promoted to declared formal boundaries, and no chorus is elected']
    if paths['status'] == 'observed':
        idiom_context = midi_idiom_context(
            features, paths['anchors'],
            formal_observations_rows=list(formal_observations(features)))
    else:
        idiom_context = {'status': paths['status'], 'source': 'observed_midi_coattack',
                         'results': [], 'rootless_alternatives': [],
                         'abstentions': {}, 'anchor_count': paths.get('anchor_count', 0),
                         'declared_formal_boundaries_considered': 0,
                         'formal_observations_considered': None}
    result.append(finding('jazz_voicing_context','observed_midi_idiom_scope',[],
        {k:v for k,v in idiom_context.items() if k not in ('results','rootless_alternatives')},
        [0,features['end_tick']],limits=idiom_limits))
    for row in idiom_context.get('results', []):
        result.append(finding('jazz_voicing_context','observed_midi_idiom_candidate',
            ['harmony.formula_variants','harmony.jazz_guide_arrivals'],
            row,row['span_ticks'],candidates=[row],limits=idiom_limits))
    if idiom_context.get('rootless_alternatives'):
        result.append(finding('jazz_voicing_context','rootless_guide_shell_alternatives',[],
            {'source':'observed_midi_coattack',
             'alternatives':idiom_context['rootless_alternatives'],
             'root_certainty':'hypothetical_not_established'},
            [0,features['end_tick']],candidates=idiom_context['rootless_alternatives'],
            limits=idiom_limits))
    return result


from .layer_independence import midi_layer_context
from .voice_identity import midi_identity_context


def orchestral_texture_context(features):
    lines, excluded = monophonic_source_lines(features)
    result = []
    segments = pitched_segments(features)
    layer_context=midi_layer_context([f for segment in segments for f in segment],features,lines)
    result.append(finding('orchestral_texture_context','multiscale_layer_texture',
        ['orchestration.active_texture_density','voices.independence'],layer_context,[0,features['end_tick']],
        limits=['source layers, not perceptual voices','no acoustic salience inference']))
    identity=midi_identity_context(features)
    result.append(finding('orchestral_texture_context','voice_identity_candidates',['voices.independence'],
        identity,[0,features['end_tick']],limits=['encoded source addresses, not perceived voices','conditional path-cover alternatives']))
    for row in texture_observations(segments,features,lines):
        kind = row['kind']
        if kind == 'texture_profile':
            concepts = ['orchestration.active_texture_density']
            if row['layer_pairs']:
                concepts.append('orchestration.registral_layer_geometry')
        elif kind == 'texture_inventory_change':
            concepts = ['orchestration.layer_inventory_transition']
        else:
            concepts = ['orchestration.synchronized_layer_relation']
            row['excluded_source_lines'] = excluded
        result.append(finding('orchestral_texture_context',kind,concepts,row,row['span_ticks'],
            limits=['musical voice count','thematic or supporting role','acoustic sustain','masking or loudness',
                    'real instrument or player identity','formal boundaries']))
    for row in reorchestration_observations(features,segments):
        result.append(finding('orchestral_texture_context','reorchestrated_attack_path',
            ['orchestration.reorchestrated_material','orchestration.active_harmonic_conservation'],
            row,row['span_ticks'],limits=['thematic identity','actual voice separation','harmonic function',
                'formal section identity','acoustic equality','instrumental feasibility']))
    return result


def percussion_context(features):
    result = []
    for row in percussion_observations(features):
        kind = row['kind']
        if kind == 'percussion_attack_layout':
            concepts = ['percussion.attack_layout']
        elif kind == 'controller_command_contrast':
            concepts = ['sound.cc64_command_contrast']
        else:
            concepts = []
            if row['same_key_attack_counts'] and row['source']['distinct_dates'] != row['target']['distinct_dates']:
                concepts.append('percussion.attack_layout')
            if row['same_timing_velocity_multiset'] and not row['same_keyed_attacks']:
                concepts.append('percussion.nominal_key_contrast')
            if row['changed_assignment_groups']:
                concepts.append('percussion.source_reallocation')
            if row['same_keyed_gates'] is False:
                concepts.append('percussion.gate_contrast')
        result.append(finding('percussion_context', kind, concepts, row, row['span_ticks'],
            limits=['physical instrument identity','number of performers','gesture','acoustic decay',
                    'perceived fusion','actual device state','formal identity']))
    return result


def performance_setup_context(features, setup):
    result = []
    report = action_constraints(features['notes'], setup, gate_evidence_available(features))
    result.append(finding('performance_setup_context','declared_setup_scope',[],
        {'setup':setup,'unassigned_note_ids':report['unassigned_note_ids'],'contract':report['contract']},
        [0,features['end_tick']],limits=['complete instrument assignment','physical playability']))
    for row in report['observations']:
        budget = row['kind']=='declared_action_budget_exceeded'
        span = [row['tick'],row['tick']] if budget else row['span_ticks']
        concepts = ['performance.declared_action_budget'] if budget else ['performance.declared_transition']
        result.append(finding('performance_setup_context',row['kind'],concepts,row,span,
            limits=['limb or mallet assignment','actual movement time','acoustic release',
                    'complete playability','unassigned events']))
    return result


def score_notation_context(report, features=None):
    score = report["score"]
    limits = ["global tonal function", "perceptual articulation", "actual performance"]
    result = [finding("score_notation_context", "written_score_inventory",
        ["notation.written_concert_pitch"], {"score_sha256":score["sha256"],
        "ticks_per_quarter":score["ticks_per_quarter"], "measure_count":len(score["measures"]),
        "written_attack_count":sum(n["attack"] for n in score["notes"]),
        "note_ids":[n["id"] for n in score["notes"]], "evidence":"score_notation.score"},
        limits=limits)]
    symbols = symbol_contexts(report)
    if symbols:
        result.append(finding("score_notation_context","declared_harmony_symbols",
            ["harmony.written_symbol_context"],
            dict(summarize_symbols(symbols),coordinate_system="score_ticks",ticks_per_quarter=score["ticks_per_quarter"]),
            [0,score["end_tick"]],candidates=symbols,
            limits=["declared symbol is not a certified functional chord",
                    "missing pitches in a written part are not omitted voicing notes unless accompaniment is established",
                    "written part bass is not ensemble bass", "MIDI spelling not inferred"]))
    idioms = jazz_idiom_context(score,symbols)
    if idioms:
        result.append(finding("score_notation_context","declared_jazz_idioms",
            ["harmony.written_symbol_context","harmony.formula_variants","harmony.jazz_guide_arrivals"],
            dict(summarize_jazz_idioms(idioms),coordinate_system="score_ticks",
                 ticks_per_quarter=score["ticks_per_quarter"]),
            [0,score["end_tick"]],candidates=idioms,
            limits=["symbolic backbone is not certified genre, chorus, or harmonic function",
                    "blue degree pitch classes do not establish blue-note intonation"]))
    if symbols:
        paired = features is not None and report.get("midi_alignment") is not None
        confrontation = confront_idiom_symbols_with_midi(
            score, symbols, features, idiom_rows=idioms, paired=paired)
        alignment = report.get("midi_alignment") or {}
        result.append(finding("score_notation_context","declared_symbol_midi_confrontation",
            ["harmony.written_symbol_context","harmony.formula_variants","harmony.jazz_guide_arrivals"],
            dict(summarize_symbol_midi_confrontation(confrontation),
                 coordinate_system="score_ticks",
                 ticks_per_quarter=score["ticks_per_quarter"],
                 midi_ticks_per_quarter=(features or {}).get("ticks_per_quarter"),
                 paired_midi_alignment_summary={
                     "matched_attack_events": alignment.get("matched_attack_events"),
                     "score_mapped_attacks": alignment.get("score_mapped_attacks"),
                     "midi_attacks": alignment.get("midi_attacks"),
                     "all_attacks_match": alignment.get("all_attacks_match")}),
            [0,score["end_tick"]],candidates=confrontation["rows"],
            limits=symbol_midi_confrontation_limits()))
    hierarchies = hierarchy_context(score,symbols)
    declared_resolutions = declared_resolution_context(score,symbols)
    attach_resolution_evidence(hierarchies,declared_resolutions)
    if declared_resolutions:
        result.append(finding("score_notation_context","declared_resolution_evidence",
            ["harmony.written_symbol_context","harmony.jazz_guide_arrivals"],
            dict(summarize_declared_resolutions(declared_resolutions),coordinate_system="score_ticks",
                 ticks_per_quarter=score["ticks_per_quarter"]),[0,score["end_tick"]],
            candidates=declared_resolutions,limits=["singleton written line only; accompaniment and voicing not established",
                "nonadjacent structural dependencies do not imply voice-leading",
                "deferred destinations follow only contiguous singleton frames under the same destination symbol while pitch is retained; intermediate frames and stops are cited, immediate tendencies keep priority"]))
    if hierarchies:
        result.append(finding("score_notation_context","declared_harmonic_hierarchy",
            ["harmony.written_symbol_context","harmony.formula_variants","harmony.jazz_guide_arrivals"],
            dict(summarize_hierarchies(hierarchies),coordinate_system="score_ticks",
                 ticks_per_quarter=score["ticks_per_quarter"]),
            [0,score["end_tick"]],candidates=hierarchies,
            limits=["heuristic bounded beam, not expert tree or certified phrase segmentation",
                    "unresolved joins are not harmonic evidence; alternatives are pruned",
                    "declared roots do not establish sounding voicings"]))
    written_harmony = written_harmonic_evidence(report)
    # Declared-shell confrontation (H27): declared dominant tranches
    # without a sounding root, joined to the written root-spelling
    # hypotheses of the same scoped written slice.  Melodic tranches
    # with insufficient guides are cited as insufficient, never as
    # certified rootless shells.  No root, MIDI spelling, voicing or
    # harmonic function is certified on any row.
    declared_shell_lookup = {n["id"]: n for n in score["notes"]}
    declared_shell_rows = confront_declared_shells(
        symbols, declared_shell_lookup, idiom_rows=idioms, hierarchy_rows=hierarchies)
    if declared_shell_rows:
        result.append(finding("score_notation_context","declared_rootless_shell_confrontation",
            ["harmony.written_symbol_context","harmony.notated_dominant_degree"],
            dict(summarize_declared_shell_confrontation(declared_shell_rows),
                 coordinate_system="score_ticks",
                 ticks_per_quarter=score["ticks_per_quarter"]),
            [0,score["end_tick"]],candidates=declared_shell_rows,
            limits=["declared symbol is not a certified functional chord",
                    "hypothetical root spelling is conditional on the written guides; the root never sounds in these tranches",
                    "insufficient simultaneous written guides are not a certified rootless shell",
                    "idiom and hierarchy links are co-location witnesses, not proof of function or voicing",
                    "MIDI spelling not inferred"]))
    if any(written_harmony[k] for k in ("dominant_readings","rootless_dominant_readings","guide_paths","adjacent_written_respelling","common_tone_diminished_neighbors")):
        result.append(finding("score_notation_context","written_harmonic_evidence",
            ["harmony.notated_enharmonic_context","harmony.notated_dominant_degree"],
            dict(summarize_written_harmony(written_harmony),coordinate_system="score_ticks",
                 ticks_per_quarter=score["ticks_per_quarter"]),
            [0,score["end_tick"]],candidates=[written_harmony],
            limits=limits+["written degree is not structural chord membership",
                "chromatic motion and staff-step motion are separate",
                "deferred destinations follow only contiguous singleton-line frames while pitch is retained; breaks abstain explicitly and immediate tendencies keep priority",
                "MIDI groups are coordinate evidence, not spelling or voice identity"]))
    for row in report["spelling_contexts"]:
        concepts = ["harmony.notated_enharmonic_context"]
        if any(h["relation"]=="tritone_substitution_candidate" for h in row["candidates"]):
            concepts.append("harmony.notated_guide_resolution")
        result.append(finding("score_notation_context", "notated_harmonic_context", concepts,
            dict(row,coordinate_system="score_ticks",ticks_per_quarter=score["ticks_per_quarter"]),
            candidates=row["candidates"], limits=limits))
    composite=written_composite_harmony(score)
    result.append(finding('score_notation_context','composite_harmony_profile',[],
        summarize_composite_harmony(composite),[0,score['end_tick']],candidates=composite['relations'],
        limits=composite.get('limits',['bounded source analysis'])))
    pitched = [n for n in score["notes"] if n["kind"]=="pitched"]
    pitched_by_id = {n["id"]:n for n in pitched}
    reduction_frames = [dict(f,ids=f["note_ids"],
        line_note_ids={pitched_by_id[uid]["line"]:uid for uid in f["note_ids"]}
        if f.get("lines") is not None else None) for f in report["pitched_frames"]]
    tonal_regions=list(tonal_region_paths(reduction_frames,score["ticks_per_quarter"]))
    for row in tonal_regions:
        result.append(finding("score_notation_context","written_tonal_installation_comparison",
            ["harmony.tonal_installation_evidence","harmony.modulation"],row,row["span_ticks"],candidates=[row],
            limits=["literal concert-pitch frames; candidate arrivals and centers, not certified regions",
                    "no score/MIDI time alignment assumed"]))
    # Declared hierarchy vs written regional destinations (score_ticks only):
    # every dominant destination of the harmonic-only, terminal-head and
    # metric readings is linked or declared without correspondence. Explicit
    # accompaniment is assessed only from simultaneous written notes on
    # distinct source lines; a melodic lead sheet therefore abstains as a
    # source limit, never as a refutation of the hierarchy.
    simultaneous_frames=sum(
        len({pitched_by_id[uid]["line"] for uid in f["note_ids"] if uid in pitched_by_id})>=2
        for f in reduction_frames)
    accompaniment_assessment={
        'status':('explicit_simultaneous_written_notes_present' if simultaneous_frames
                  else 'no_explicit_accompaniment_established'),
        'basis':'written pitched frames containing notes from at least two distinct source lines; simultaneity is not a certified accompaniment role',
        'simultaneous_distinct_line_frame_count':simultaneous_frames,
        'pitched_frame_count':len(reduction_frames)}
    if hierarchies:
        confront_tonal_region_hierarchy(hierarchies,tonal_regions,accompaniment_assessment)
        declared_region=next((f for f in result if f['kind']=='declared_harmonic_hierarchy'),None)
        if declared_region:
            declared_region['observed'].update(summarize_hierarchies(hierarchies))
            declared_region['not_established'].extend([
                "declared dominant destinations are linked to written tonal-region destinations only on same target/mode and temporal overlap of both declarations",
                "absence of explicit accompaniment in the written source is a source limit, not a refutation of the declared hierarchy",
                "harmonic-only, terminal-head and metric readings remain distinct alternatives; the metric policy is not promoted"])
            if 'harmony.tonal_installation_evidence' not in declared_region['concept_ids']:
                declared_region['concept_ids'].append('harmony.tonal_installation_evidence')
    result.extend(_register_continuity_finding("score_notation_context",
        "form.written_harmonic_register_continuity", reduction_frames,
        score["ticks_per_quarter"],"score_ticks",score["notes"]))
    result.extend(_metric_reduction_finding("score_notation_context",
        "form.written_harmonic_reduction_metric",
        reduction_frames,
        [(n["onset_tick"],n["concert_pitch"]["key"],n["id"]) for n in pitched if n["attack"]],
        [m["span_ticks"] for m in score["measures"]],
        {n["id"]:n["concert_pitch"]["key"] for n in pitched},
        score["ticks_per_quarter"],"score_ticks",
        list(written_phrase_roles(score,reduction_frames,SCALES)), [0,score["end_tick"]]))
    phrase = next((f for f in result if f['kind']=='harmonic_phrase_hierarchy'),None)
    written_ornamental_rows = attach_neighbor_to_ornamental(
        list(ornamental_harmony_context(reduction_frames)),
        written_harmony.get("common_tone_diminished_neighbors") or [])
    declared = next((f for f in result if f['kind']=='declared_harmonic_hierarchy'),None)
    if phrase and declared:
        confront_phrase_hierarchy(hierarchies,phrase['candidate_interpretations'][0])
        declared['observed'].update(summarize_hierarchies(hierarchies))
        declared['concept_ids'].append('form.written_harmonic_phrase_hierarchy')
    for row in report.get("six_four_contexts", []):
        result.append(finding("score_notation_context","notated_six_four_context",
            ["harmony.notated_six_four_context"],{k:v for k,v in row.items() if k!="candidates"},
            candidates=row["candidates"],limits=limits+["chromatic compatibility is not written spelling",
                "written interval paths do not establish cadential function","score ticks are not MIDI performance ticks"]))
    for row in report["enharmonic_groups"]:
        result.append(finding("score_notation_context","notated_enharmonic_contrast",
            ["harmony.notated_enharmonic_context"], row,limits=limits))
    for row in report["percussion_layouts"]:
        result.append(finding("score_notation_context","notated_percussion_layout",
            ["notation.unpitched_part_layout"],dict(row,coordinate_system="score_ticks",
                ticks_per_quarter=score["ticks_per_quarter"]),limits=["physical performer count","playing gesture","acoustic decay"]))
    for row in written_ornamental_rows:
        result.append(finding("score_notation_context","written_chromatic_elaboration_comparison",
            ["harmony.chromatic_elaboration_context","harmony.notated_enharmonic_context"],
            row,row["span_ticks"],candidates=[row],
            limits=limits+["written neighbor evidence is joined on exact middle frame_index and score_ticks span only; no candidate is fabricated at a leading-tone slice",
                "written_spelling_certified is false and harmonic_function is not_established on the joined neighbor block",
                "local neighbor return and enclosing return do not establish ornamental function or structural rank"]))
    if report["midi_alignment"] is not None:
        result.append(finding("score_notation_context","exact_score_midi_comparison",
            ["notation.exact_score_midi_alignment"],report["midi_alignment"],
            limits=["voice correspondence","performed timing alignment","acoustic duration"]))
    return result


def audio_signal_context(report):
    metadata = report['audio']
    limits = report['limits']
    result = [finding('audio_signal_context','decoded_audio_level',
        ['audio.signal_energy'],{'audio':metadata,'overall_level':report['overall_level'],
        'overview':report['overview'],'coordinate_system':'decoded_audio_samples'},limits=limits)]
    for name,row in report['windows'].items():
        concepts = ['audio.signal_energy']
        if 'spectrum' in row:
            concepts.append('audio.spectral_distribution')
        if 'harmonics' in row and row['harmonics']['status']=='observed_peaks':
            concepts.append('audio.targeted_harmonic_peaks')
        result.append(finding('audio_signal_context','audio_window_profile',concepts,
            dict(row,window_id=name,coordinate_system='decoded_audio_samples'),limits=limits))
    for name,row in report['transitions'].items():
        concepts = ['audio.relative_envelope_transition'] if row['status']=='observed' else []
        result.append(finding('audio_signal_context','audio_envelope_transition',concepts,
            dict(row,transition_id=name,coordinate_system='decoded_audio_samples'),limits=limits))
    for row in report['comparisons']:
        result.append(finding('audio_signal_context','audio_window_comparison',
            ['audio.level_and_spectrum_contrast'],row,limits=limits))
    return result


def audio_pair_context(report):
    result=[]
    for row in report['paired_windows']:
        concepts=['audio.corresponding_signal_residual','audio.sum_energy_interaction']
        result.append(finding('audio_pair_context','paired_audio_relation',concepts,
            dict(row,reference_sha256=report['reference_audio']['sha256'],candidate_sha256=report['audio']['sha256']),
            limits=row['limits']))
    return result


def audio_midi_clock_context(report):
    row=report['midi_clock_projection']
    return [finding('audio_midi_clock_context','projected_midi_clock',
        ['audio.midi_clock_projection'],row,limits=['automatic alignment','acoustic onset','source attribution','perceptual timing'])]


def audio_gate_context(report):
    result=[]
    for row in report['gate_profiles']:
        concepts=[]
        if 'post_release_observed_energy_fraction' in row:
            concepts.append('audio.post_release_observed_energy')
        if row['status']=='observed':
            concepts.append('audio.finite_window_decay_thresholds')
        result.append(finding('audio_gate_context','projected_gate_profile',concepts,
            dict(row,audio_sha256=report['audio']['sha256']),
            limits=['nominal MIDI offset','finite mixed signal window','no acoustic source attribution','no audibility or actual sound end']))
    return result


def spectral_pitch_context(report):
    result=[]
    for name,row in report['windows'].items():
        model=row.get('spectral_model')
        if not model or model['status']!='conditional_model':continue
        result.append(finding('spectral_pitch_context','spectral_grid_projection',
            ['audio.frequency_grid_projection'],{'window_id':name,'provenance':model['provenance'],
                'grid_projections':model['grid_projections'],'excluded_ranks':model['excluded_ranks']},
            limits=['local spectral peaks, not independent voices','grid fit does not establish tuning system']))
        concepts=['audio.conditional_spectral_roughness','audio.erb_frequency_proximity']
        if 'interval_scan' in model:concepts.append('audio.spectral_interval_scan')
        result.append(finding('spectral_pitch_context','conditional_spectral_interaction',concepts,
            dict(model,window_id=name),limits=model['interactions']['limits']))
    return result


def spectral_voicing_context(report):
    result=[]
    for scenario in report['scenarios']:
        for row in scenario['frames']:
            if row['status']!='conditional_model':continue
            result.append(finding('spectral_voicing_context','conditional_voicing_interaction',
                ['orchestration.conditional_spectral_voicing'],dict(row,scenario_id=scenario['id'],
                midi_sha256=report['midi_sha256'],setup_sha256=report.get('setup_sha256')),
                span=row['span_ticks'],limits=report['limits']))
        for scope in scenario.get('layer_exposure',{}).get('summaries',[]):
            if not scope['measured_target_ticks']:
                continue
            result.append(finding('spectral_voicing_context','directed_layer_spectral_proximity',
                ['orchestration.directed_spectral_proximity'],dict(scope,scenario_id=scenario['id'],
                near_erb_distance=report['near_erb_distance'],midi_sha256=report['midi_sha256'],
                setup_sha256=report.get('setup_sha256'),frame_evidence='spectral_voicing.scenarios[].layer_exposure.frames'),
                span=scope['span_ticks'],limits=report['limits']+[
                    'Coattack geometry does not identify a perceptual stream. Coverage ignores competitor strength; the local competition index is a bounded descriptive model, not a probability of detection.',
                    'Summary includes target-only ticks; blocked and unmeasurable ticks are excluded from the numerical denominator.']))
        for scope in scenario.get('layer_exposure',{}).get('ensemble_summaries',[]):
            if not scope['measured_target_ticks']:
                continue
            result.append(finding('spectral_voicing_context','ensemble_layer_spectral_proximity',
                ['orchestration.directed_spectral_proximity'],dict(scope,scenario_id=scenario['id'],
                near_erb_distance=report['near_erb_distance'],midi_sha256=report['midi_sha256'],
                setup_sha256=report.get('setup_sha256'),frame_evidence='spectral_voicing.scenarios[].layer_exposure.ensemble_frames'),
                span=scope['span_ticks'],limits=report['limits']+[
                    'The joint exposure uses the union of the declared competing components. Removing a layer changes the model, not the recording; marginal drops are not additive.',
                    'Coattack and coactivity are written geometry, not perceptual stream or causal listening evidence.']))
        phases=scenario.get('layer_exposure',{}).get('note_phases')
        if phases:
            provenance={'scenario_id':scenario['id'],'midi_sha256':report['midi_sha256'],
                'setup_sha256':report.get('setup_sha256'),'near_erb_distance':report['near_erb_distance'],
                'bins':phases['bins'],'profile_evidence':'spectral_voicing.scenarios[].layer_exposure.note_phases.profiles'}
            for scope in phases['summaries']:
                if not scope['complete_notes']:
                    continue
                result.append(finding('spectral_voicing_context','note_phase_competition',
                    ['orchestration.temporal_layer_competition'],dict(scope,**provenance),
                    span=scope['span_ticks'],limits=report['limits']+phases['limits']))
            for scope in phases['comparisons']:
                if not scope.get('complete_pairs'):
                    continue
                result.append(finding('spectral_voicing_context','same_written_material_phase_contrast',
                    ['orchestration.temporal_layer_competition'],dict(scope,**provenance),
                    limits=report['limits']+phases['limits']))
    if len(report['scenarios'])>1:
        result.append(finding('spectral_voicing_context','explicit_spectral_scenarios',
            ['orchestration.spectral_scenario_sensitivity'],{
                'midi_sha256':report['midi_sha256'],'setup_sha256':report.get('setup_sha256'),
                'scope_layers':report['scope_layers'],
                'scenarios':[{'id':s['id'],'assignments':s['assignments'],'summaries':s['summaries']} for s in report['scenarios']]},
            limits=report['limits']+['Compare indices only with compatible amplitude references and equal eligible time scope.']))
    for item in result:
        item['claim_level']='conditional_model_observation'
    return result


def audio_rhythm_context(report):
    result=[]
    for name,row in report['windows'].items():
        rhythm=row.get('rhythm')
        if not rhythm:
            continue
        provenance={'window_id':name,'sample_span':row['sample_span'],'channel':row['channel'],
                    'audio_sha256':report['audio']['sha256'],'coordinate_system':'decoded_audio_samples'}
        if 'recurrence' in rhythm:
            measured=any(s['status']=='measured' for p in rhythm['recurrence'] for s in p['series'].values())
            result.append(finding('audio_rhythm_context','acoustic_feature_recurrence',
                ['audio.relative_pulse_recurrence'] if measured else [],
                dict(provenance,recurrence=rhythm['recurrence'],
                     feature_window_samples=rhythm['temporal_features']['window_samples'],
                     feature_hop_samples=rhythm['temporal_features']['hop_samples'],
                     flux_log_scale=rhythm['temporal_features']['flux_log_scale']),limits=rhythm['limits']))
        if 'subdivision_relief' in rhythm:
            result.append(finding('audio_rhythm_context','declared_subdivision_relief',
                ['audio.subdivision_energy_relief'],dict(provenance,relief=rhythm['subdivision_relief']),
                limits=rhythm['limits']))
    for row in report.get('rhythm_sensitivity',[]):
        concepts=[]
        if 'recurrence' in row:
            concepts.append('audio.relative_pulse_recurrence')
        if 'accent_relief' in row:
            concepts.append('audio.subdivision_energy_relief')
        result.append(finding('audio_rhythm_context','declared_rhythm_sensitivity',
            concepts,dict(row,audio_sha256=report['audio']['sha256']),limits=row['limits']))
    return result


# Execution dependencies of musical_reading/arrangement_reading, not a music
# relevance classifier. None means the entire existing detector; explicit
# concept sets identify the two narrower requests below. New consumers must
# extend their dependencies here rather than silently relying on omitted data.
READING_DETECTORS = {
    'motif_family_context': frozenset({'motif.autonomous_families'}),
    'sonority_candidates': None,
    'tonal_continuation': None,
    'tonal_context': None,
    'cadential_context': None,
    'rhythmic_context': frozenset({'rhythm.interlayer_timing', 'rhythm.subdivision_alternatives'}),
    'event_inventory': None,
    'notated_timing': None,
    'velocity_commands': None,
    'sustain_commands': None,
    # Couverture top-down des rubriques Gemini (structure/dynamique) :
    # détecteurs complets déjà existants, coût mesuré sur a19
    # formal 4.4s, orchestral_texture 6.0s, percussion 0.2s,
    # exact_recurrence 0.1s, maximal_recurrence 0.8s.
    'formal_context': None,
    'orchestral_texture_context': None,
    'percussion_context': None,
    'exact_recurrence': None,
    'maximal_recurrence_context': None,
}


def concept_requested(concept, analysis_scope):
    if analysis_scope == 'complete':
        return True
    return any(detector in READING_DETECTORS and
               (READING_DETECTORS[detector] is None or concept['id'] in READING_DETECTORS[detector])
               for detector in concept['detectors'])


DETECTORS = {
    "motif_development_context": motif_development_context,
    "motif_family_context": motif_family_context,
    "motif_direct_transposition_context": motif_direct_transposition_context,
    "motif_metric_context": motif_metric_context,
    "score_motif_context": score_motif_context,
    "audio_rhythm_context": audio_rhythm_context,
    "spectral_voicing_context": spectral_voicing_context,
    "spectral_pitch_context": spectral_pitch_context,
    "audio_gate_context": audio_gate_context,
    "audio_pair_context": audio_pair_context,
    "audio_midi_clock_context": audio_midi_clock_context,
    "audio_signal_context": audio_signal_context,
    "score_notation_context": score_notation_context,
    "percussion_context": percussion_context, "performance_setup_context": performance_setup_context,
    "orchestral_texture_context": orchestral_texture_context,
    "jazz_voicing_context": jazz_voicing_context,
    "pitch_collection_context": pitch_collection_context, "pitch_paired_context": pitch_paired_context,
    "score_entry_context": score_entry_context,
    "score_counterpoint_context": score_counterpoint_context,
    "event_inventory": event_inventory, "sonority_candidates": sonority_candidates,
    "contextual_six_four": contextual_six_four, "tonal_continuation": tonal_continuation, "chromatic_context": chromatic_context, "tonal_context": tonal_context, "contrapuntal_context": contrapuntal_context, "cross_line_melodic": cross_line_melodic, "cadential_context": cadential_context, "rhythmic_context": rhythmic_context, "pulse_context": pulse_context, "clock_context": clock_context, "formal_context": formal_context,
    "memory_context": memory_context, "relational_memory_context": relational_memory_context,
    "maximal_recurrence_context": maximal_recurrence_context,
    "exact_recurrence": exact_recurrence, "notated_timing": notated_timing,
    "velocity_commands": velocity_commands, "sustain_commands": sustain_commands,
}


def _profile_jsonable(value):
    # Fast path (même sortie canonique, cf. traits._jsonable) : un
    # conteneur composé uniquement de types JSON natifs à clés str est
    # déjà sérialisable tel quel ; conversion complète historique dès
    # qu'une valeur non native (Fraction, set, clé non-str…) apparaît.
    t = type(value)
    if t is dict or isinstance(value, dict):
        out = {}
        for k, v in value.items():
            if type(k) is not str:
                return _profile_jsonable_slow(value)
            tv = type(v)
            if tv is dict or tv is list:
                conv = _profile_jsonable(v)
                if conv is _PROFILE_NON_NATIVE:
                    return _profile_jsonable_slow(value)
                out[k] = conv
            elif v is None or tv in (str, int, float, bool):
                out[k] = v
            else:
                return _profile_jsonable_slow(value)
        return out
    if t is list or isinstance(value, list):
        out = []
        for v in value:
            tv = type(v)
            if tv is dict or tv is list:
                conv = _profile_jsonable(v)
                if conv is _PROFILE_NON_NATIVE:
                    return _profile_jsonable_slow(value)
                out.append(conv)
            elif v is None or tv in (str, int, float, bool):
                out.append(v)
            else:
                return _profile_jsonable_slow(value)
        return out
    return _profile_jsonable_slow(value)


_PROFILE_NON_NATIVE = object()


def _profile_jsonable_slow(value):
    if value is None or isinstance(value, (str, int, bool)):
        return value
    if isinstance(value, float):
        return value
    if isinstance(value, Fraction):
        return {"$fraction": [value.numerator, value.denominator]}
    if isinstance(value, dict):
        return {str(k): _profile_jsonable_slow(v) for k, v in value.items()}
    if isinstance(value, (list, tuple)):
        return [_profile_jsonable_slow(v) for v in value]
    if isinstance(value, (set, frozenset)):
        return [_profile_jsonable_slow(v) for v in sorted(value, key=repr)]
    return str(value)


def _serialized_bytes(value):
    return len(json.dumps(_profile_jsonable(value), ensure_ascii=False,
                          sort_keys=True, separators=(",", ":")).encode("utf-8"))


def canonical_fingerprint(value):
    canonical = json.dumps(_profile_jsonable(value), ensure_ascii=False,
                           sort_keys=True, separators=(",", ":"))
    return "sha256:" + hashlib.sha256(canonical.encode("utf-8")).hexdigest()


def fingerprint_prescan_report(report):
    """Canonical pre-scan fingerprints for a v1 report.

    ``detector_profile`` (r43 timing instrumentation) is excluded: it is
    opt-in measurement metadata, never a finding; including it would make
    the trait/source fingerprints differ between instrumented and plain
    runs of the same piece.  Everything else — observations (hence the
    derived traits via ``traits.report_from_v1``, whose source fingerprint
    is computed over the stripped report), ``detector_execution`` and
    ``concept_plan`` — is fingerprinted exactly as emitted.
    """
    if isinstance(report, dict) and "detector_profile" in report:
        report = {k: v for k, v in report.items() if k != "detector_profile"}
    return {
        "observations": canonical_fingerprint(report.get("observations")),
        "detector_execution": canonical_fingerprint(report.get("detector_execution")),
        "concept_plan": canonical_fingerprint(report.get("concept_plan")),
        "report": canonical_fingerprint(report),
    }


def _new_profile_row(name):
    return {"detector": name, "status": None, "seconds_wall": 0.0,
            "observations_emitted": 0, "serialized_bytes": 0,
            "bytes_by_kind": {}, "observations_by_kind": {}, "error": None}


def _profile_finish(row, status, observations, error=None, *, sizes=True):
    row["status"] = status
    row["error"] = error
    if error is not None:
        return row
    row["observations_emitted"] = len(observations)
    if not sizes:
        row['serialized_bytes'] = None
        row['bytes_by_kind'] = {}
        row['observations_by_kind'] = dict(Counter(
            item.get('kind', 'unknown') if isinstance(item, dict) else 'unknown'
            for item in observations))
        return row
    total = 0
    for item in observations:
        size = _serialized_bytes(item)
        total += size
        kind = item.get("kind") if isinstance(item, dict) else None
        kind = kind if isinstance(kind, str) else "unknown"
        row["bytes_by_kind"][kind] = row["bytes_by_kind"].get(kind, 0) + size
        row["observations_by_kind"][kind] = row["observations_by_kind"].get(kind, 0) + 1
    row["serialized_bytes"] = total
    return row


def _draw_progress(idx, total, name):
    """TUI progress line on stderr: animated bar on a TTY, one line per
    detector otherwise (log-friendly)."""
    pct = idx / total if total else 1.0
    if sys.stderr.isatty():
        bar_len = 28
        filled = int(bar_len * pct)
        bar = "█" * filled + "░" * (bar_len - filled)
        sys.stderr.write(f"\r[{bar}] {idx}/{total} {pct*100:5.1f}% {name}")
        sys.stderr.flush()
    else:
        print(f"[{idx}/{total}] {name}", file=sys.stderr, flush=True)


def run_detectors(features, performance_setup=None, score_notation=None, audio_signal=None, spectral_voicing=None, profile=None, progress=False, profile_sizes=True, analysis_scope='complete'):
    if analysis_scope not in ('complete', 'reading'):
        raise ValueError('Unknown analysis scope: ' + str(analysis_scope))
    result, execution = [], []
    profile_rows = [] if profile is not None else None
    def _begin(name):
        if profile_rows is None:
            return None, time.perf_counter()
        row = _new_profile_row(name)
        profile_rows.append(row)
        return row, time.perf_counter()
    def _end(row, tick, status, observations=(), error=None):
        if row is None:
            return
        row["seconds_wall"] = time.perf_counter() - tick
        started = time.perf_counter()
        _profile_finish(row, status, list(observations), error, sizes=profile_sizes)
        row['instrumentation_seconds_wall'] = time.perf_counter() - started
    cached_observations, jazz_ornament_episodes = {}, []
    for _idx, (name, fn) in enumerate(DETECTORS.items(), 1):
        _row, _tick = _begin(name)
        if progress:
            label = name + (' (not requested)' if analysis_scope == 'reading' and name not in READING_DETECTORS else '')
            _draw_progress(_idx, len(DETECTORS), label)
        if analysis_scope == 'reading' and name not in READING_DETECTORS:
            execution.append({'id': name, 'status': 'not_requested',
                'reason': 'not consumed by the current musical reading; available in complete analysis'})
            _end(_row, _tick, 'not_requested')
            continue
        if name == "score_motif_context":
            execution.append({"id": name, "status": "blocked", "reason": "Written pitch coordinates require the score-motifs command"})
            _end(_row, _tick, "blocked")
            continue
        if name == "score_entry_context":
            execution.append({"id": name, "status": "blocked", "reason": "Score-specific reference selection requires the score-entries command"})
            _end(_row, _tick, "blocked")
            continue
        if name == "score_counterpoint_context":
            execution.append({"id": name, "status": "blocked", "reason": "Written contrapuntal spines require the score-counterpoint command"})
            _end(_row, _tick, "blocked")
            continue
        if name == "spectral_voicing_context" and (spectral_voicing is None or not any(
                row['status']=='conditional_model' for s in spectral_voicing['scenarios']
                for row in s['frames']+s.get('layer_exposure',{}).get('frames',[])+s.get('layer_exposure',{}).get('ensemble_frames',[]))):
            execution.append({"id":name,"status":"blocked","reason":"Explicit spectral assignments and eligible key-down frames required"})
            _end(_row, _tick, "blocked")
            continue
        if name == "spectral_pitch_context" and (audio_signal is None or not any(
                row.get('spectral_model',{}).get('status')=='conditional_model' for row in audio_signal['windows'].values())):
            execution.append({"id":name,"status":"blocked","reason":"Selected harmonic peak profile and explicit spectral model required"})
            _end(_row, _tick, "blocked")
            continue
        if name == "audio_rhythm_context" and (audio_signal is None or not any(
                'rhythm' in row for row in audio_signal['windows'].values())):
            execution.append({"id":name,"status":"blocked","reason":"Explicit rhythm window and candidate periods or subdivision grid required"})
            _end(_row, _tick, "blocked")
            continue
        if name == "audio_signal_context" and audio_signal is None:
            execution.append({"id":name,"status":"blocked","reason":"Decoded audio required"})
            _end(_row, _tick, "blocked")
            continue
        if name == "audio_gate_context" and (audio_signal is None or not audio_signal.get('gate_profiles')):
            execution.append({"id":name,"status":"blocked","reason":"Explicit projected gate profile required"})
            _end(_row, _tick, "blocked")
            continue
        if name == "audio_pair_context" and (audio_signal is None or not audio_signal.get('paired_windows')):
            execution.append({"id":name,"status":"blocked","reason":"Explicit corresponding audio windows and reference required"})
            _end(_row, _tick, "blocked")
            continue
        if name == "audio_midi_clock_context" and (audio_signal is None or not audio_signal.get('midi_clock_projection') or
                audio_signal['midi_clock_projection']['status']!='projected_under_declared_offset'):
            reason = (audio_signal or {}).get('midi_clock_projection') or {}
            execution.append({"id":name,"status":"blocked","reason":reason.get('status','Explicit MIDI clock projection required')})
            _end(_row, _tick, "blocked")
            continue
        if name == "score_notation_context" and score_notation is None:
            execution.append({"id":name,"status":"blocked","reason":"Supported MusicXML score required"})
            _end(_row, _tick, "blocked")
            continue
        if name == "performance_setup_context" and performance_setup is None:
            execution.append({"id":name,"status":"blocked","reason":"Explicit performer and surface setup required"})
            _end(_row, _tick, "blocked")
            continue
        ambiguous_notes = {w["kind"] for w in features["warnings"]} & {
            "unmatched_attack", "unmatched_release", "overlapping_same_key"}
        # A balanced same-key overlap leaves the union of active keys
        # invariant under FIFO/LIFO identity choices. Only this literal
        # collection detector may proceed; line/duration mechanisms retain
        # their stricter contracts, as do unmatched attacks/releases.
        if name == "sonority_candidates":
            ambiguous_notes = ambiguous_notes - {"overlapping_same_key"}
        if name in {"motif_direct_transposition_context", "motif_metric_context", "motif_family_context", "orchestral_texture_context", "jazz_voicing_context", "pitch_paired_context", "sonority_candidates", "maximal_recurrence_context", "exact_recurrence", "contextual_six_four", "tonal_continuation", "chromatic_context", "tonal_context", "contrapuntal_context", "cross_line_melodic", "cadential_context", "memory_context", "relational_memory_context"} and ambiguous_notes:
            execution.append({"id": name, "status": "blocked",
                "reason": "Incomplete or ambiguous note pairing: " + ", ".join(sorted(ambiguous_notes))})
            _end(_row, _tick, "blocked")
            continue
        if name in {"motif_direct_transposition_context", "motif_metric_context", "motif_family_context", "motif_development_context", "percussion_context", "performance_setup_context", "pitch_collection_context", "orchestral_texture_context", "jazz_voicing_context", "pitch_paired_context", "sonority_candidates", "contextual_six_four", "tonal_continuation", "chromatic_context", "tonal_context", "contrapuntal_context", "cross_line_melodic", "cadential_context", "formal_context", "memory_context", "relational_memory_context"} and features["profile_declared"] != "gm1":
            execution.append({"id": name, "status": "blocked", "reason": "pitched/percussive channel semantics not declared"})
            _end(_row, _tick, "blocked")
            continue
        _cache_row = None
        _cache_tick = None
        if name == "jazz_voicing_context" and "contrapuntal_context" in DETECTORS and "contrapuntal_context" not in cached_observations:
            if profile_rows is not None:
                _cache_row = next((r for r in profile_rows if r["detector"] == "contrapuntal_context"), None)
                _cache_tick = time.perf_counter()
            contrapuntal_observations = DETECTORS["contrapuntal_context"](features)
            cached_observations["contrapuntal_context"] = contrapuntal_observations
            if _cache_row is not None:
                _cache_row["seconds_wall"] += time.perf_counter() - _cache_tick
                _profile_finish(_cache_row, _cache_row["status"] or "executed", contrapuntal_observations, sizes=profile_sizes)
            jazz_ornament_episodes = [episode for observation in contrapuntal_observations
                if observation.get("kind") == "pair_ornament_episodes"
                for episode in observation.get("observed", {}).get("episodes", [])]
        try:
            if analysis_scope == 'reading' and name in ('motif_family_context', 'rhythmic_context'):
                observations = fn(features, reading_only=True)
            elif name in {"audio_signal_context","audio_pair_context","audio_midi_clock_context","audio_gate_context","spectral_pitch_context","audio_rhythm_context"}:
                observations = fn(audio_signal)
            elif name == "spectral_voicing_context":
                observations = fn(spectral_voicing)
            elif name == "score_notation_context":
                observations = fn(score_notation, features)
            elif name == "performance_setup_context":
                observations = fn(features,performance_setup)
            elif name == "motif_metric_context":
                strict_observation = next((o for o in result if o["detector"]=="motif_family_context" and
                    o["kind"] in {"autonomous_motif_families","motif_family_scope"}), None)
                observations = fn(features,strict_observation)
            elif name == "jazz_voicing_context":
                observations = fn(features, jazz_ornament_episodes)
            elif name == "contrapuntal_context" and name in cached_observations:
                observations = cached_observations.pop(name)
            else:
                observations = fn(features)
        except Exception as exc:
            _end(_row, _tick, "failed", (), f"{type(exc).__name__}: {exc}")
            raise
        for item in observations:
            item["id"] = f"observation:{len(result):06d}"
            result.append(item)
        if name in {"motif_family_context", "motif_direct_transposition_context"} and observations and observations[0]["observed"]["status"] == "blocked":
            execution.append({"id": name, "status": "blocked", "reason": observations[0]["observed"]["reason"],
                              "observation_count": len(observations)})
            _end(_row, _tick, "blocked", observations)
            continue
        if name == "motif_metric_context" and observations and observations[0]["observed"]["status"] != "observed":
            scope = observations[0]["observed"]
            execution.append({"id": name, "status": "blocked", "reason": scope.get("reason",scope["status"]),
                              "observation_count": len(observations)})
            _end(_row, _tick, "blocked", observations)
            continue
        if name == "maximal_recurrence_context":
            blocked = [o["observed"] for o in observations if o["observed"]["status"] == "blocked"]
            if blocked:
                execution.append({"id": name, "status": "blocked" if len(blocked)==len(observations) else "executed",
                    "reason": "One or more source partitions exceeded recurrence scope",
                    "blocked_partitions": [{"track": r["track"], "channel_zero_based": r["channel_zero_based"], "reason": r["reason"]} for r in blocked],
                    "observation_count": len(observations)})
                _end(_row, _tick, execution[-1]["status"], observations)
                continue
        execution.append({"id": name, "status": "executed", "observation_count": len(observations),
                          "empty_result_means": "no observation under this limited mechanism, not absence of the musical concept"})
        _end(_row, _tick, "executed", observations)
    if analysis_scope == 'reading':
        for row in execution:
            if row['id'] in READING_DETECTORS and READING_DETECTORS[row['id']] is not None:
                row['requested_concepts'] = sorted(READING_DETECTORS[row['id']])
                row['subanalysis_scope'] = 'current_musical_reading_consumers_only'
    if progress:
        _draw_progress(len(DETECTORS), len(DETECTORS), "terminé")
        if sys.stderr.isatty():
            sys.stderr.write("\n")
            sys.stderr.flush()
    if profile_rows is not None:
        profile.clear()
        profile.update({"detectors": profile_rows,
                        'measurement_mode': 'timings_and_sizes' if profile_sizes else 'timings_and_counts',
                        "total_seconds_wall": sum(r["seconds_wall"] for r in profile_rows),
                        "observations_emitted": sum(r["observations_emitted"] for r in profile_rows),
                        "serialized_bytes": sum(r["serialized_bytes"] for r in profile_rows) if profile_sizes else None})
    return result, execution


def run_detectors_profiled(features, performance_setup=None, score_notation=None, audio_signal=None, spectral_voicing=None):
    profile = {}
    observations, execution = run_detectors(features, performance_setup, score_notation, audio_signal, spectral_voicing, profile=profile)
    return observations, execution, profile
