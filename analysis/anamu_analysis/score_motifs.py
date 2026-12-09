"""Model-free discovery on explicitly voiced kern notation."""
from .kern_io import read_kern, monophonic_runs
from .motif_discovery import discover_families, compare_pitch_axes
from .motif_family_variants import bridge_families, summarize_bridges, has_bridge_evidence
from .motif_sparse_variants import discover_sparse_variants, summarize_sparse
from .motif_rewrites import family_rewrite_scan, explicit_rewrite_scan, summarize_rewrites
from .motif_segmented_rewrites import segmented_rewrites, summarize_segmented
from .motif_reduction import reduction_graphs, summarize_reduction
from .motif_reduction_alignment import attach_reduction_support
from .score_counterpoint_report import _written_metric_signatures
from .score_counterpoint import score_counterpoint_context
from .contrapuntal_relations import grid_position
from .motif_transformation_graph import transformation_network, summarize_network
from .motif_direct_transpositions import score_direct_transposition_reports, summarize_transpositions
from .motif_sequence_paths import sequence_context, summarize_sequences
from .motif_piecewise import piecewise_relations, summarize_piecewise
from .motif_order_extents import discover_order_extents, summarize_order_extents
from .motif_long_order import maximal_retrogrades, rhythmic_permutation_search, summarize_long_order
from .motif_boundary_context import boundary_spans, boundary_extent_context, summarize_boundary_extents
from .score_tonal_context import written_frames
from .grouped_entry_relations import attack_positions
from .imitative_answers import autonomous_imitations, summarize_imitations, attach_arrival_context
from .imitative_voice_context import imitation_voice_context, written_affine_imitations
from .opening_model_extents import opening_model_extents, summarize_opening_models
from .motif_free_cycles import free_motif_cycles, summarize_free_cycles
from .motif_harmonic_context import (compare_motif_harmony, summarize_motif_harmony,
    family_anchor_pairs, rewrite_anchor_pairs, entry_anchor_pairs, written_harmonic_inputs, frame_arrivals)
from .cadential_relations import cadential_arrivals


def _summary(report):
    return {**{k:v for k,v in report.items() if k not in ('families','containment_edges')},
            'family_count':len(report['families']) if report['status']=='observed' else None,
            'edge_count':len(report['containment_edges']) if report['status']=='observed' else None}


def score_motif_context(score):
    runs=[(line,run) for line,events in score['spines'].items() for run in monophonic_runs(events)]
    minimum=score.get('motif_min_attacks',4)
    maximum=score.get('motif_max_attacks',32)
    reports=[discover_families(runs,axis,minimum,maximum) for axis in ('midi_key','diatonic_index')]
    def observation(kind,observed,candidates,concept='motif.notated_family_axes'):
        return {'detector':'score_motif_context','detector_version':1,'kind':kind,
                'claim_level':'conditional_structural_candidates' if candidates else 'encoded_event_observation',
                'concept_ids':[concept] if candidates else [],
                'span_ticks':[0,score['end_tick']],'observed':observed,
                'candidate_interpretations':candidates,
                'not_established':['subject boundaries','formal function','causal thematic descent',
                                   'perceptual identity','acoustic continuity']}
    result=[]
    for axis in ('midi_key','diatonic_index'):
        free=free_motif_cycles(runs,axis)
        # Append later to preserve existing positional summary indices.
        if axis=='midi_key': free_cycles=[free]
        else: free_cycles.append(free)
    for report in reports:
        result.append(observation('notated_motif_families',_summary(report),
                      [report] if report.get('families') else []))
    joined=compare_pitch_axes(*reports)
    result.append(observation('notated_motif_axis_comparison',
                 {'status':joined['status'],'reason':joined.get('reason'),
                  'link_count':len(joined['links']) if joined['status']=='observed' else None},
                 [joined] if (joined.get('links') or joined.get('chromatic_occurrences_without_recurrent_diatonic_family')) else []))
    bridge_reports=[]
    for report in reports:
        bridges=bridge_families(report,runs)
        bridge_reports.append(bridges)
        result.append(observation('notated_family_variation_bridges',summarize_bridges(bridges),
                     [bridges] if has_bridge_evidence(bridges) else [],'motif.notated_family_variation_bridges'))
    sparse_reports=[]
    for report in reports:
        sparse=discover_sparse_variants(report,runs)
        sparse_reports.append(sparse)
        result.append(observation('notated_sparse_family_variants',summarize_sparse(sparse),
                     [sparse] if sparse.get('relations') else [],'motif.notated_sparse_family_variants'))
    for report,bridges,sparse in zip(reports,bridge_reports,sparse_reports):
        network=transformation_network(report,bridges,sparse,runs,frames=written_frames(score['spines']))
        result.append(observation('notated_motif_transformation_network',summarize_network(network),
                     [network] if network.get('edges') else [],'motif.notated_transformation_network'))
    for report in score_direct_transposition_reports(score):
        result.append(observation('notated_direct_transpositions',summarize_transpositions(report),
                     [report] if report.get('pairs') else [],'motif.notated_direct_pitch_transposition'))
    for report in sequence_context(runs, written_frames(score['spines']), ('midi_key','diatonic_index')):
        result.append(observation('notated_cell_sequence_paths',summarize_sequences(report),
                      [report] if report.get('paths') else [],'motif.notated_family_axes'))
    for axis in ('midi_key','diatonic_index'):
        piecewise=piecewise_relations(runs,axis,minimum)
        result.append(observation('notated_piecewise_transformations',summarize_piecewise(piecewise),
                      [piecewise] if piecewise.get('relations') else [],'motif.notated_piecewise_transformations'))
    frames=written_frames(score['spines'])
    arrival_ticks=[frames[a['arrival_index']]['span'][0] for a in cadential_arrivals(frames)]
    signatures=_written_metric_signatures(score)
    metric_at=lambda tick: grid_position(tick,score['ticks_per_quarter'],signatures)
    counterpoint=score_counterpoint_context(score['spines'],[],metric_at=metric_at,
        section_ticks=[r['tick'] for r in score.get('section_markers',[])],end_tick=score['end_tick'])
    reductions = {}
    for basis in ('chromatic','written'):
        reduction=reduction_graphs(runs,basis=basis,frames=frames,
            metric_at=metric_at,
            ornament_episodes=counterpoint['dissonance_episodes'] if basis=='written' else None)
        reductions['midi_key' if basis == 'chromatic' else 'diatonic_index'] = reduction
        result.append(observation('notated_motif_reduction_alternatives',summarize_reduction(reduction),
                      [reduction] if reduction.get('graphs') else [],'motif.notated_reduction_alternatives'))
    for report in reports:
        if 'motif_rewrite_references' in score:
            rewrites=explicit_rewrite_scan(score['motif_rewrite_references'],runs,report['axis'],frames=frames)
        else:
            rewrites=family_rewrite_scan(report,runs,frames=frames,
                                         max_references=score.get('motif_rewrite_max_references'),
                                         reference_slice=score.get('motif_rewrite_reference_slices',{}).get(report['axis']))
        attach_reduction_support(rewrites, reductions[report['axis']])
        result.append(observation('notated_combined_rewrites',summarize_rewrites(rewrites),
                      [rewrites] if rewrites.get('relations') else [],'motif.notated_combined_rewrites'))
        if 'motif_rewrite_references' in score:
            segmented=explicit_rewrite_scan(score['motif_rewrite_references'],runs,report['axis'],
                                            frames=frames,scanner=segmented_rewrites)
        else:
            segmented=family_rewrite_scan(report,runs,frames=frames,scanner=segmented_rewrites,
                max_references=score.get('motif_rewrite_max_references'),
                reference_slice=score.get('motif_segmented_rewrite_reference_slices',
                    score.get('motif_rewrite_reference_slices',{})).get(report['axis']))
        attach_reduction_support(segmented, reductions[report['axis']])
        result.append(observation('notated_segmented_rewrites',summarize_segmented(segmented),
                      [segmented] if segmented.get('relations') else [],'motif.notated_segmented_rewrites'))
    for axis,order,extents in (('midi_key',True,False),('diatonic_index',True,False),('pitch_class',True,False),
                               ('midi_key',False,True),('diatonic_index',False,True)):
        ordered=discover_order_extents(runs,axis,minimum,maximum,permutation_max=max(minimum,12),
                    frames=frames,arrivals=arrival_ticks,include_order=order,include_extents=extents)
        evidence=[ordered] if any(ordered.get(k) for k in ('reversals','permutations','extent_relations')) else []
        result.append(observation('notated_order_rewriting' if order else 'notated_extent_alternatives',
                    summarize_order_extents(ordered),evidence,'motif.notated_ordered_rewriting' if order else 'motif.notated_free_extent_alternatives'))
    for axis in ('midi_key','diatonic_index','pitch_class'):
        retro=maximal_retrogrades(runs,axis,minimum)
        result.append(observation('notated_maximal_retrogrades',summarize_long_order(retro),
                    [retro] if retro.get('relations') else [],'motif.notated_ordered_rewriting'))
    rhythm=rhythmic_permutation_search(runs,minimum,max(12,minimum))
    result.append(observation('notated_rhythmic_permutations',summarize_long_order(rhythm),
                [rhythm] if rhythm.get('relations') else [],'motif.notated_ordered_rewriting'))
    boundary_windows=list(score.get('motif_boundary_windows',[]))
    bar_ticks=[b['tick'] for b in score.get('barlines',[])]
    if bar_ticks:
        boundary_windows.extend(boundary_spans([0,*bar_ticks,score['end_tick']],'written_bar',max_intervals=2))
    if arrival_ticks:
        boundary_windows.extend(boundary_spans([0,*arrival_ticks,score['end_tick']],
                                               'cadential_candidate_interval',max_intervals=2))
    for axis in ('midi_key','diatonic_index'):
        bounded=boundary_extent_context(runs,boundary_windows,axis,minimum,arrival_ticks,frames)
        result.append(observation('notated_boundary_extent_alternatives',summarize_boundary_extents(bounded),
                    [bounded] if bounded.get('relations') else [],'motif.notated_free_extent_alternatives'))
    positions={line:list(attack_positions(events)) for line,events in score['spines'].items()}
    imitation=autonomous_imitations(positions,frames=frames)
    attach_arrival_context(imitation,frames,cadential_arrivals(frames))
    voice_context=imitation_voice_context(imitation,positions,counterpoint['dissonance_episodes'],declarations=score.get('part_declarations',[]))
    affine=written_affine_imitations(score['spines'])
    result.append(observation('written_autonomous_imitative_voice_context',
                  {'comparison_count':voice_context['comparison_count'],'counts':voice_context['counts'],
                   'lines':voice_context['lines'],'affine_status':affine['status'],'affine_counts':affine.get('counts',{})},
                  [dict(voice_context,affine=affine)] if voice_context['comparisons'] or affine['relations'] else [],
                  'motif.notated_entry_variants'))
    result.append(observation('notated_autonomous_imitations',summarize_imitations(imitation),
                  [imitation] if imitation.get('relations') else [],'motif.notated_entry_variants'))
    opening=opening_model_extents(positions,minimum=6,head_limit=4,
        metric_at=lambda tick: grid_position(tick,score['ticks_per_quarter'],signatures),
        bar_ticks=[r['tick'] for r in score.get('barlines',[])])
    result.append(observation('notated_opening_model_extents',summarize_opening_models(opening),
                  [opening] if opening.get('models') else [],'motif.opening_extent_alternatives'))
    for free in free_cycles:
        result.append(observation('notated_free_motif_cycles',summarize_free_cycles(free),
                    [free] if free.get('series') else [],'motif.cyclic_process'))
    harmony_notes,harmony_lines=written_harmonic_inputs(score['spines'])
    harmony_arrivals=frame_arrivals([frames])
    for report in reports:
        harmony=compare_motif_harmony(family_anchor_pairs(report),harmony_notes,frames,harmony_lines,
            arrivals=harmony_arrivals,episodes=counterpoint['dissonance_episodes'],pair_arrivals=counterpoint['contrary_perfect_arrivals'],
            destination_horizon_ticks=score['ticks_per_quarter'])
        result.append(observation('notated_motif_harmonic_context',
            dict(summarize_motif_harmony(harmony),source='family',axis=report['axis'],source_status=report['status']),
            [harmony] if harmony.get('pair_count') else [],'harmony.reharmonized_invariant_line'))
    return result


def analyse_score_motifs(path,min_attacks=4,max_attacks=32,rewrite_reference_slices=None,segmented_rewrite_reference_slices=None):
    score=read_kern(path)
    score.update(motif_min_attacks=min_attacks,motif_max_attacks=max_attacks)
    if rewrite_reference_slices is not None:
        score['motif_rewrite_reference_slices']=rewrite_reference_slices
    if segmented_rewrite_reference_slices is not None:
        score['motif_segmented_rewrite_reference_slices']=segmented_rewrite_reference_slices
    observations=score_motif_context(score)
    for i,o in enumerate(observations):
        o['id']=f'observation:{i:06d}'
    return {'schema_version':1,'analysis_scope':'model_free_notated_motif_families',
            'input_modalities':{'score':{'state':'parsed','sha256':score['sha256'],'format':'restricted_humdrum_kern'},
                                'midi':{'state':'not_provided'}},
            'score':score,'observations':observations,
            'summary':{'axes':{o['observed']['axis']:o['observed'] for o in observations[:2]},
                       'axis_comparison':observations[2]['observed'],
                       'family_bridges':{report['observed'].get('axis',axis):report['observed'] for axis,report in zip(('midi_key','diatonic_index'),observations[3:5])},
                       'sparse_variants':{report['observed'].get('axis',axis):report['observed'] for axis,report in zip(('midi_key','diatonic_index'),observations[5:7])},
                       'transformation_networks':{report['observed'].get('axis',axis):report['observed'] for axis,report in zip(('midi_key','diatonic_index'),observations[7:9])},
                       'direct_transpositions':{o['observed']['axis']:o['observed'] for o in observations[9:11]},
                       'cell_sequences':{o['observed']['axis']:o['observed'] for o in observations if o['kind']=='notated_cell_sequence_paths'},
                       'imitative_relations':next(o['observed'] for o in observations if o['kind']=='notated_autonomous_imitations'),
                       'opening_model_extents':next(o['observed'] for o in observations if o['kind']=='notated_opening_model_extents'),
                       'piecewise_transformations':{o['observed']['axis']:o['observed'] for o in observations if o['kind']=='notated_piecewise_transformations'},
                       'ordered_rewriting':{o['observed']['axis']:o['observed'] for o in observations if o['kind']=='notated_order_rewriting'},
                       'extent_alternatives':{o['observed']['axis']:o['observed'] for o in observations if o['kind']=='notated_extent_alternatives'},
                       'maximal_retrogrades':{o['observed']['axis']:o['observed'] for o in observations if o['kind']=='notated_maximal_retrogrades'},
                       'rhythmic_permutations':next(o['observed'] for o in observations if o['kind']=='notated_rhythmic_permutations'),
                       'boundary_extent_alternatives':{o['observed']['axis']:o['observed'] for o in observations if o['kind']=='notated_boundary_extent_alternatives'},
                       'combined_rewrites':{o['observed']['axis']:o['observed'] for o in observations if o['kind']=='notated_combined_rewrites'},
                       'segmented_rewrites':{o['observed']['axis']:o['observed'] for o in observations if o['kind']=='notated_segmented_rewrites'},
                       'motif_reduction_alternatives':{o['observed']['basis']:o['observed'] for o in observations if o['kind']=='notated_motif_reduction_alternatives'},
                       'free_motif_cycles':{o['observed']['axis']:o['observed'] for o in observations if o['kind']=='notated_free_motif_cycles'},
                       'complete_piece_analysis':False}}
