"""Score-only entry analysis; explicit reference, no implicit MIDI alignment."""
from collections import Counter
from pathlib import Path
from .kern_io import read_kern, monophonic_runs
from .written_continuity import kern_written_continuity
from .written_layout import kern_layout
from .notated_entry_relations import scan_notated_entries
from .grouped_entry_relations import attack_positions, select_reference, scan_grouped_entries
from .fugal_architecture import entry_architecture
from .fugal_coordination import coordinate_fugal_evidence
from .notated_dialogue import dialogue_context
from .score_tonal_context import score_arrival_context, written_frames
from .imitative_answers import reference_answers, summarize_imitations, attach_arrival_context
from .imitative_voice_context import imitation_voice_context, written_affine_imitations
from .cadential_relations import cadential_arrivals
from .score_counterpoint import score_counterpoint_context
from .score_counterpoint_report import suspension_observation, _written_metric_signatures, modal_section_observations
from .contrapuntal_relations import grid_position
from .score_companions import written_companion_associations
from .registered_exchange import observed_exchange_context
from .companion_extent import companion_extent_context
from .motif_companion_roles import companion_role_network, summarize_role_network
from .motif_harmonic_context import (compare_motif_harmony, summarize_motif_harmony,
    family_anchor_pairs, rewrite_anchor_pairs, entry_anchor_pairs, written_harmonic_inputs, frame_arrivals)
from .fragment_lineage import scan_fragments, attach_arrivals
from .fragment_rewrite_cores import fragment_rewrite_cores
from .motif_formal_extent import entry_extent_context
from .motif_rewrites import scan_reference_rewrites, summarize_rewrites
from .motif_segmented_rewrites import segmented_rewrites, summarize_segmented
from .motif_reduction import reduction_graphs, summarize_reduction
from .motif_reduction_alignment import attach_reduction_support
from .motif_thematic_concordance import thematic_rewrite_concordance


CONCEPT_ID = 'motif.notated_entry_variants'


def score_entry_context(features):
    """One observation using an explicitly selected notated reference."""
    runs = {line:list(monophonic_runs(events)) for line,events in features['spines'].items()}
    line = features['reference_spine']
    start = features['reference_start_attack']
    length = features['reference_attacks']
    minimum = features['min_attacks']
    if line not in runs or start<0 or minimum<3 or length<minimum:
        raise ValueError('Invalid score entry reference or minimum prefix')
    grouped = features.get('grouped_attacks',False)
    responses = features.get('response_references',[])
    endpoints = features.get('endpoint_variants',False)
    thematic = features.get('thematic_variants',False)
    if grouped or responses or endpoints or thematic:
        specifications = [(line,start)]
        for value in responses:
            try:
                spine,index = value.rsplit('@',1)
                index = int(index)
            except (ValueError,AttributeError) as exc:
                raise ValueError('Response reference must be SPINE@ATTACK') from exc
            specifications.append((spine,index))
        templates = []
        for i,(spine,index) in enumerate(specifications):
            if spine not in features['spines']:
                raise ValueError('Unknown reference spine: '+spine)
            notes = select_reference(list(attack_positions(features['spines'][spine])),index,length)
            templates.append({'id':'subject' if i==0 else f'response:{i}', 'line':spine,'start_attack':index,'notes':notes})
        reference = templates[0]['notes']
        result = scan_grouped_entries(templates,features['spines'],minimum,allow_chords=grouped,allow_endpoint_variants=endpoints,allow_thematic_variants=thematic,
            thematic_prefix_fraction=features.get('thematic_prefix_fraction','3/4'))
    else:
        # Index among monophonic attacks of the chosen spine. Never cross a chord barrier.
        reference = None
        offset = start
        for ns in runs[line]:
            if offset<len(ns):
                reference = ns[offset:offset+length]
                break
            offset -= len(ns)
        if reference is None or len(reference)!=length:
            raise ValueError('Reference extends past a monophonic run or spine')
        result = scan_notated_entries(reference,runs,minimum)
    # An independent full-model reading: no second response template is required.
    # Do not silently promote this broader comparison into the legacy entry count.
    answer_frames=written_frames(features['spines'])
    answers=reference_answers(reference,{spine:list(attack_positions(events)) for spine,events in features['spines'].items()},
                              line,allow_chords=grouped,frames=answer_frames)
    attach_arrival_context(answers,answer_frames,cadential_arrivals(answer_frames))
    result['single_reference_answer_comparisons']=answers
    variants = result.pop('thematic_variants',None)
    result['reference_spine'] = line
    result['reference_start_attack'] = start
    result['reference_span_ticks'] = [reference[0]['onset_tick'],reference[-1]['release_tick']]
    # Keep source locations through the score event identifiers in the input.
    observations = [{'detector':'score_entry_context','detector_version':1,'kind':'notated_entry_variants',
             'claim_level':'conditional_structural_candidates','concept_ids':[CONCEPT_ID]+(['motif.explicit_notated_response_templates'] if responses else [])
                        +(['notation.grouped_attack_positions'] if grouped else [])
                        +(['motif.notated_endpoint_variants'] if endpoints else []),
             'span_ticks':[0,features['end_tick']], 'observed':{'reference_note_ids':result['reference_note_ids'],
                        'full_length_windows':result['full_length_windows']},
             'candidate_interpretations':[result],
             'not_established':['subject extent','tonal answer function','stretto function','historical style',
                                'ornament performance','acoustic continuity','MIDI-score alignment']}]
    architecture = entry_architecture(result['entries'],result['delayed_cross_line_overlaps'],features['spines'],features['end_tick'])
    if architecture is not None:
        observations.append({'detector':'score_entry_context','detector_version':1,'kind':'notated_entry_architecture',
            'claim_level':'conditional_structural_candidates','concept_ids':['form.notated_entry_architecture'],
            'span_ticks':architecture['span_ticks'],'observed':{'entry_observation_index':0},
            'candidate_interpretations':[architecture],
            'not_established':['exposition function','episode function','stretto function','tonal plan','acoustic continuity']})
    tonal = score_arrival_context(features['spines'],result['entries'])
    if tonal is not None:
        observations.append({'detector':'score_entry_context','detector_version':1,'kind':'written_arrivals_in_entry_context',
            'claim_level':'conditional_structural_candidates','concept_ids':['form.notated_arrival_context'],
            'span_ticks':tonal['span_ticks'],'observed':{'entry_observation_index':0,'frame_count':tonal['frame_count']},
            'candidate_interpretations':[tonal],
            'not_established':['phrase closure','tonal plan','modulation','acoustic continuity']})
    if variants is not None:
        # Relate actual recognized spans to the existing evidence, not to a
        # hypothetical full subject span. The entry/arrival counts stay intact.
        complete = [(i,e) for i,e in enumerate(result['entries']) if e['complete']]
        arrival_index = next((i for i,o in enumerate(observations) if o['kind']=='written_arrivals_in_entry_context'),None)
        for variant in variants:
            for relation in variant['comparisons']:
                a,b = relation['span_ticks']
                relation['concurrent_other_spine_complete_entry_indices'] = [i for i,e in complete
                    if e['line']!=variant['line'] and e['start_tick']<b and a<e['best']['span_ticks'][1]]
                relation['arrival_indices_in_recognized_span'] = [i for i,arrival in enumerate(tonal['arrivals'])
                    if a<=arrival['arrival_tick']<b] if tonal is not None else []
        observations.append({'detector':'score_entry_context','detector_version':1,'kind':'notated_thematic_variants',
            'claim_level':'conditional_structural_candidates','concept_ids':['motif.notated_thematic_variants'],
            'span_ticks':[0,features['end_tick']],
            'observed':{'entry_observation_index':0,'arrival_observation_index':arrival_index,
                        'prefix_fraction_required':str(features.get('thematic_prefix_fraction','3/4'))},
            'candidate_interpretations':variants,
            'not_established':['integral thematic identity','subject extent','episode function','stretto function',
                               'harmonic function of a rewrite','acoustic continuity']})
    fragments = None
    if thematic:
        fragments = scan_fragments(templates, [(spine, run) for spine, line_runs in runs.items()
                                               for run in line_runs], result['entries'], features['ticks_per_quarter'])
        arrival_index = next((i for i,o in enumerate(observations) if o['kind']=='written_arrivals_in_entry_context'),None)
        if tonal is not None:
            attach_arrivals(fragments, tonal['arrivals'])
        observations.append({'detector':'score_entry_context','detector_version':1,'kind':'notated_fragment_lineage',
            'claim_level':'conditional_structural_candidates' if fragments['status']=='observed' else 'encoded_event_observation',
            'concept_ids':['motif.notated_fragment_lineage'],'span_ticks':[0,features['end_tick']],
            'observed':{'entry_observation_index':0,'arrival_observation_index':arrival_index,
                        'search_status':fragments['status']},
            'candidate_interpretations':[fragments],
            'not_established':['autonomous motif identity','causal thematic descent','episode or stretto function',
                               'tonal closure','acoustic continuity']})
    if thematic:
        written_fragments = scan_fragments(templates, [(spine, run) for spine, line_runs in runs.items()
                                                for run in line_runs], result['entries'], features['ticks_per_quarter'],
                                                axis='diatonic_index')
        if tonal is not None:
            attach_arrivals(written_fragments, tonal['arrivals'])
        observations.append({'detector':'score_entry_context','detector_version':1,'kind':'notated_written_fragment_lineage',
            'claim_level':'conditional_structural_candidates' if written_fragments['status']=='observed' else 'encoded_event_observation',
            'concept_ids':['motif.notated_fragment_lineage'],'span_ticks':[0,features['end_tick']],
            'observed':{'entry_observation_index':0,'arrival_observation_index':arrival_index,
                        'axis':'diatonic_index','search_status':written_fragments['status']},
            'candidate_interpretations':[written_fragments],
            'not_established':['autonomous motif identity','causal thematic descent','episode or stretto function',
                               'tonal closure','acoustic continuity']})
    formal_extents = entry_extent_context(result, variants=variants or (), fragments=fragments,
        notes=[n for events in features['spines'].values() for group in attack_positions(events) for n in group],
        arrivals=tonal['arrivals'] if tonal is not None else (),
        annotations=features.get('formal_extent_annotations',()),end_tick=features['end_tick'])
    observations.append({'detector':'score_entry_context','detector_version':1,
        'kind':'notated_formal_extent_context',
        'claim_level':'conditional_structural_candidates' if formal_extents['status']=='observed' else 'encoded_event_observation',
        'concept_ids':['motif.notated_formal_extent_context'] if formal_extents['status']=='observed' else [],
        'span_ticks':[0,features['end_tick']],
        'observed':{'entry_observation_index':0,'search_status':formal_extents['status'],
                    'arrival_observation_index':next((i for i,o in enumerate(observations) if o['kind']=='written_arrivals_in_entry_context'),None)},
        'candidate_interpretations':[formal_extents],
        'not_established':['episode or coda function','stretto function','thematic intent',
                           'unique motif or phrase boundary','acoustic continuity']})
    rewrite_observations = []
    if thematic:
        for axis in ('midi_key','diatonic_index'):
            rewrites=scan_reference_rewrites(templates,[(spine,run) for spine,line_runs in runs.items() for run in line_runs],
                            axis=axis,minimum=min(5,length),frames=answer_frames)
            observations.append({'detector':'score_entry_context','detector_version':1,'kind':'notated_reference_combined_rewrites',
                'claim_level':'conditional_structural_candidates' if rewrites.get('relations') else 'encoded_event_observation',
                'concept_ids':['motif.notated_combined_rewrites'] if rewrites.get('relations') else [],
                'span_ticks':[0,features['end_tick']],'observed':summarize_rewrites(rewrites),
                'candidate_interpretations':[rewrites] if rewrites.get('relations') else [],
                'not_established':['subject identity','unique edit path','formal and harmonic function','perceptual segmentation']})
            rewrite_observations.append((rewrites, observations[-1], summarize_rewrites))
            segmented=segmented_rewrites(templates,[(spine,run) for spine,line_runs in runs.items() for run in line_runs],
                                         axis=axis,frames=answer_frames)
            observations.append({'detector':'score_entry_context','detector_version':1,'kind':'notated_reference_segmented_rewrites',
                'claim_level':'conditional_structural_candidates' if segmented.get('relations') else 'encoded_event_observation',
                'concept_ids':['motif.notated_segmented_rewrites'] if segmented.get('relations') else [],
                'span_ticks':[0,features['end_tick']],'observed':summarize_segmented(segmented),
                'candidate_interpretations':[segmented] if segmented.get('relations') else [],
                'not_established':['subject identity','unique edit path','time map across jointures','formal and harmonic function']})
            rewrite_observations.append((segmented, observations[-1], summarize_segmented))
    signatures = _written_metric_signatures(features)
    counterpoint = score_counterpoint_context(features['spines'], result['entries'],
                                             tonal['arrivals'] if tonal is not None else (),
                                             metric_at=lambda tick: grid_position(tick, features['ticks_per_quarter'], signatures), section_ticks=[r['tick'] for r in features.get('section_markers',[])],end_tick=features['end_tick'])
    arrival_index = next((i for i,o in enumerate(observations)
                          if o['kind']=='written_arrivals_in_entry_context'), None)
    observations.append({'detector':'score_entry_context','detector_version':1,
        'kind':'written_counterpoint_in_entry_context','claim_level':'conditional_structural_candidates',
        'concept_ids':['voices.written_interval_context','voices.written_dissonance_trajectories',
                       'voices.written_patient_network','voices.written_motion_geometry','voices.unison_order_trajectory'],
        'span_ticks':[0,features['end_tick']],
        'observed':{'entry_observation_index':0,'arrival_observation_index':arrival_index,
                    'pair_state_count':counterpoint['pair_state_count']},
        'candidate_interpretations':[counterpoint],
        'not_established':['historical style and dissonance convention','metrical accent and tactus',
            'strict suspension or clausula function','perceptual voice identity','acoustic continuity',
            'global contrapuntal correctness','phrase closure','MIDI-score alignment']})
    companions = written_companion_associations(features['spines'], result['entries'],
                                                result['reference_note_ids'], minimum=minimum)
    observations.append({'detector':'score_entry_context','detector_version':1,
        'kind':'written_companion_associations','claim_level':'conditional_structural_candidates',
        'concept_ids':['voices.written_companion_associations','voices.written_register_exchange'],
        'span_ticks':[0,features['end_tick']],
        'observed':{'entry_observation_index':0,
                    'counterpoint_observation_index':len(observations)-1,
                    'search_complete_under_contract':companions['search_complete_under_contract']},
        'candidate_interpretations':[companions],
        'not_established':['independent countersubject','historical invertible counterpoint function',
            'whole-texture consonance or dissonance','global contrapuntal correctness',
            'ornament equivalence','acoustic continuity','exhaustive association search']})
    exchange=observed_exchange_context(companions,result['entries'],counterpoint['vertical_consonance_context'],
                                       counterpoint['dissonance_episodes'])
    observations.append({'detector':'score_entry_context','detector_version':1,'kind':'written_registered_exchange_context',
        'claim_level':'conditional_structural_candidates' if exchange['status']=='observed' else 'encoded_event_observation',
        'concept_ids':['voices.written_register_exchange'],'span_ticks':[0,features['end_tick']],
        'observed':{k:v for k,v in exchange.items() if k!='relations'},
        'candidate_interpretations':[exchange],
        'not_established':['historical invertible counterpoint function','global stylistic correctness']})
    imitation=imitation_voice_context(answers,{spine:list(attack_positions(events)) for spine,events in features['spines'].items()},
                                      counterpoint['dissonance_episodes'],entries=result['entries'],companions=companions,
                                      declarations=features.get('part_declarations',[]))
    affine=written_affine_imitations(features['spines'])
    observations.append({'detector':'score_entry_context','detector_version':1,
        'kind':'written_imitative_voice_context','claim_level':'conditional_structural_candidates',
        'concept_ids':['motif.notated_entry_variants','voices.written_companion_associations','voices.written_dissonance_trajectories'],
        'span_ticks':[0,features['end_tick']],
        'observed':{'comparison_count':imitation['comparison_count'],'counts':imitation['counts'],
                    'lines':imitation['lines'],'affine_status':affine['status'],'affine_counts':affine.get('counts',{})},
        'candidate_interpretations':[dict(imitation,affine=affine)],
        'not_established':['global key','unique subject or historical answer function','independent countersubject','perceptual voice identity']})
    role_network=companion_role_network(result['entries'],companions,
        [n for events in features['spines'].values() for group in attack_positions(events) for n in group],
        episodes=counterpoint['dissonance_episodes'],
        fragment_reports=[(i,o['candidate_interpretations'][0]) for i,o in enumerate(observations)
                          if o['kind'] in ('notated_fragment_lineage','notated_written_fragment_lineage')])
    observations.append({'detector':'score_entry_context','detector_version':1,'kind':'notated_companion_role_network',
        'claim_level':'conditional_structural_candidates' if role_network['status']=='observed' else 'encoded_event_observation',
        'concept_ids':['voices.written_companion_associations','voices.written_register_exchange'],
        'span_ticks':[0,features['end_tick']],
        'observed':dict(summarize_role_network(role_network),entry_observation_index=0,
                       companion_observation_index=next(i for i,o in enumerate(observations) if o['kind']=='written_companion_associations'),
                       counterpoint_observation_index=next(i for i,o in enumerate(observations) if o['kind']=='written_counterpoint_in_entry_context')),
        'candidate_interpretations':[role_network] if role_network['status']=='observed' else [],
        'not_established':['obligatory countersubject','global invertibility','stretto or dialogue function','perceptual identity']})
    observations.append(suspension_observation(features,counterpoint))
    observations.extend(modal_section_observations(features,counterpoint))
    articulation=next(o['candidate_interpretations'][0] for o in observations if o['kind']=='written_polyphonic_articulation')
    coordination=coordinate_fugal_evidence(result['entries'],architecture,
        [n for events in features['spines'].values() for group in attack_positions(events) for n in group],
        formal_extents,counterpoint['dissonance_episodes'],role_network,articulation,
        tonal['arrivals'] if tonal else ())
    observations.append({'detector':'score_entry_context','detector_version':1,'kind':'notated_fugal_coordination',
        'claim_level':'conditional_structural_candidates' if coordination['status']=='observed' else 'encoded_event_observation',
        'concept_ids':['form.notated_entry_architecture','form.notated_arrival_context','voices.written_companion_associations'],
        'span_ticks':[0,features['end_tick']],
        'observed':dict(status=coordination['status'],**coordination.get('summary',{})),
        'candidate_interpretations':[coordination] if coordination['status']=='observed' else [],
        'not_established':['exposition, episode or stretto function','unique thematic segmentation','acoustic continuity']})
    if thematic:
        dialogue=dialogue_context(features['spines'],[(spine,run) for spine,rs in runs.items() for run in rs],
            reference,result['entries'],role_network,answer_frames,tonal['arrivals'] if tonal else (),features['ticks_per_quarter'])
        observations.append({'detector':'score_entry_context','detector_version':1,'kind':'notated_motif_dialogue',
            'claim_level':'conditional_structural_candidates' if dialogue['status']=='observed' else 'encoded_event_observation',
            'concept_ids':['voices.written_companion_associations','form.notated_entry_architecture'],
            'span_ticks':[0,features['end_tick']],
            'observed':{k:v for k,v in dialogue.items() if k not in ('sites','transfers','sequences')},
            'candidate_interpretations':[dialogue] if dialogue['status']=='observed' else [],
            'not_established':['unique motif boundary','causal dialogue','historical episode function']})
    for basis in ('chromatic','written'):
        reduction=reduction_graphs([(spine,run) for spine,line_runs in runs.items() for run in line_runs],
            basis=basis,frames=answer_frames,metric_at=lambda tick: grid_position(tick,features['ticks_per_quarter'],signatures),
            ornament_episodes=counterpoint['dissonance_episodes'] if basis=='written' else None)
        axis = 'midi_key' if basis == 'chromatic' else 'diatonic_index'
        for report, observation, summarize in rewrite_observations:
            if report.get('axis') == axis:
                attach_reduction_support(report, reduction)
                observation['observed'] = summarize(report)
        observations.append({'detector':'score_entry_context','detector_version':1,'kind':'notated_reference_reduction_alternatives',
            'claim_level':'conditional_structural_candidates' if reduction.get('graphs') else 'encoded_event_observation',
            'concept_ids':['motif.notated_reduction_alternatives'] if reduction.get('graphs') else [],
            'span_ticks':[0,features['end_tick']],'observed':summarize_reduction(reduction),
            'candidate_interpretations':[reduction] if reduction.get('graphs') else [],
            'not_established':['structural hierarchy','thematic identity','harmonic function','perceived accent']})
    extent=companion_extent_context(features['spines'],result['entries'],companions,reduction,result['reference_note_ids'])
    observations.append({'detector':'score_entry_context','detector_version':1,'kind':'written_companion_extent_and_variants',
        'claim_level':'conditional_structural_candidates' if extent['status']=='observed' else 'encoded_event_observation',
        'concept_ids':['voices.written_companion_associations'],
        'span_ticks':[0,features['end_tick']],
        'observed':{k:v for k,v in extent.items() if k not in ('occurrences','variants')},
        'candidate_interpretations':[extent] if extent['status']=='observed' else [],
        'not_established':['full historical countersubject boundaries','obligatory function','unique reduction or ornament interpretation']})
    indexed_rewrites=[(i,report) for i,o in enumerate(observations) for report,obs,_ in rewrite_observations if o is obs]
    if thematic:
        cores=fragment_rewrite_cores(indexed_rewrites,result['entries'],
            [n for events in features['spines'].values() for group in attack_positions(events) for n in group],
            features['ticks_per_quarter'],arrivals=tonal['arrivals'] if tonal is not None else ())
        observations.append({'detector':'score_entry_context','detector_version':1,'kind':'notated_fragment_rewrite_cores',
            'claim_level':'conditional_structural_candidates' if cores.get('core_count') else 'encoded_event_observation',
            'concept_ids':['motif.notated_fragment_lineage'],'span_ticks':[0,features['end_tick']],
            'observed':{k:v for k,v in cores.items() if k!='cores'},
            'candidate_interpretations':[cores] if cores.get('core_count') else [],
            'not_established':['fragment boundaries','causal thematic descent','citation','formal function']})
    if variants is not None:
        variant_index = next(i for i,o in enumerate(observations) if o['kind']=='notated_thematic_variants')
        concordance = thematic_rewrite_concordance(variants, indexed_rewrites)
        summary = {k:v for k,v in concordance.items() if k!='comparisons'}
        summary['variant_observation_index'] = variant_index
        observations.append({'detector':'score_entry_context','detector_version':1,'kind':'notated_thematic_rewrite_concordance',
            'claim_level':'conditional_structural_candidates' if concordance.get('link_count') else 'encoded_event_observation',
            'concept_ids':['motif.notated_thematic_variants'], 'span_ticks':[0,features['end_tick']],
            'observed':summary, 'candidate_interpretations':[concordance] if concordance.get('comparison_count') else [],
            'not_established':['independent confirmation','subject identity','unique edit history','formal and harmonic function']})
    harmony_notes,harmony_lines=written_harmonic_inputs(features['spines'])
    harmony_sources=[('reference_answer',answers)]+[(o['kind'],r) for r,o,_ in rewrite_observations]
    for source,report in harmony_sources:
        pairs=entry_anchor_pairs(report) if source=='reference_answer' else rewrite_anchor_pairs(report,source)
        harmony=compare_motif_harmony(pairs,harmony_notes,answer_frames,harmony_lines,
            arrivals=tonal['arrivals'] if tonal is not None else (),
            episodes=counterpoint['dissonance_episodes'],pair_arrivals=counterpoint['contrary_perfect_arrivals'],destination_horizon_ticks=features['ticks_per_quarter'])
        observations.append({'detector':'score_entry_context','detector_version':1,'kind':'notated_motif_harmonic_context',
            'claim_level':'conditional_structural_candidates' if harmony.get('pair_count') else 'encoded_event_observation',
            'concept_ids':['harmony.reharmonized_invariant_line'] if harmony.get('pair_count') else [],
            'span_ticks':[0,features['end_tick']],
            'observed':dict(summarize_motif_harmony(harmony),source=source,source_status=report['status'],axis=report.get('axis')),
            'candidate_interpretations':[harmony] if harmony.get('pair_count') else [],
            'not_established':harmony.get('limits',['bounded harmonic context search'])})
    return observations


def analyse_score_entries(path: Path, reference_spine: str, reference_attacks: int,
                          reference_start_attack=0, min_attacks=3, grouped_attacks=False, response_references=(), endpoint_variants=False, thematic_variants=False, thematic_prefix_fraction='3/4'):
    score = read_kern(path)
    score.update(reference_spine=reference_spine, reference_attacks=reference_attacks,
                 reference_start_attack=reference_start_attack,min_attacks=min_attacks,
                 grouped_attacks=grouped_attacks,response_references=list(response_references),
                 endpoint_variants=endpoint_variants)
    if thematic_variants:
        score['thematic_variants'] = True
        score['thematic_prefix_fraction'] = str(thematic_prefix_fraction)
    observations = score_entry_context(score)
    for i,observation in enumerate(observations):
        observation['id'] = f'observation:{i:06d}'
    candidates = observations[0]['candidate_interpretations'][0]
    complete = [e for e in candidates['entries'] if e['complete']]
    strict = [e for e in complete if e['best']['pitch_axis']=='midi_key' and not e['best']['head_extension_ticks']
              and not e['best'].get('endpoint_variant')]
    extended = [e for e in complete if e['best']['head_extension_ticks']]
    endpoint = [e for e in complete if e['best'].get('endpoint_variant')]
    return {'schema_version':1,'analysis_scope':'notated_entry_comparison_architecture_and_arrivals',
            'input_modalities':{'score':{'state':'parsed','sha256':score['sha256'],'format':'restricted_humdrum_kern'},
                                'midi':{'state':'not_provided'}},
            'score':score,'written_continuity':kern_written_continuity(score),'written_layout':kern_layout(score),'observations':observations,
            'summary':{'complete_entries':len(complete),'strict_chromatic_entries':len(strict),
                       'spelling_based_unextended_entries':len(complete)-len(strict)-len(extended)-len(endpoint),
                       'head_extended_entries':len(extended),
                       'endpoint_variant_entries':len(endpoint),
                       'endpoint_variant_counts':dict(sorted(Counter(e['best']['endpoint_variant'] for e in endpoint).items())),
                       'prefix_only_candidates':len(candidates['entries'])-len(complete),
                       'complete_by_spine':dict(sorted(Counter(e['line'] for e in complete).items())),
                       'full_length_windows':candidates['full_length_windows'],
                       'single_reference_answers':summarize_imitations(candidates['single_reference_answer_comparisons']),
                       'monophonic_attacks':sum(e['kind']=='note' for events in score['spines'].values() for e in events),
                       'chord_barrier_attacks':sum(e.get('attack_count',0) for events in score['spines'].values() for e in events),
                       'architecture': None if not any(o['kind']=='notated_entry_architecture' for o in observations) else {
                           'complete_entry_coverage_ticks':score['end_tick']-observations[1]['candidate_interpretations'][0]['ticks_by_simultaneous_complete_entry_spans'].get(0,0),
                           'delayed_overlap_groups':len(observations[1]['candidate_interpretations'][0]['delayed_overlap_groups']),
                           'complete_entry_gaps':len(observations[1]['candidate_interpretations'][0]['complete_entry_gaps'])},
                       'written_arrival_candidates':sum(len(o['candidate_interpretations'][0]['arrivals']) for o in observations if o['kind']=='written_arrivals_in_entry_context'),
                       **({'thematic_variant_starts':len(next(o['candidate_interpretations'] for o in observations
                           if o['kind']=='notated_thematic_variants'))} if thematic_variants else {}),
                       **({'fragment_lineage':next({
                           'status':f['status'],'distinct_start_groups':len(f.get('start_groups',[])) if f['status']=='observed' else None,
                           'fragment_extents':len(f.get('fragments',[])) if f['status']=='observed' else None,
                           'shared_core_edges':len(f.get('shared_core_edges',[])) if f['status']=='observed' else None}
                           for o in observations if o['kind']=='notated_fragment_lineage' for f in o['candidate_interpretations'])}
                           if thematic_variants else {}),
                       **({'written_fragment_lineage':next({
                           'status':f['status'],'distinct_start_groups':len(f.get('start_groups',[])) if f['status']=='observed' else None,
                           'fragment_extents':len(f.get('fragments',[])) if f['status']=='observed' else None,
                           'shared_core_edges':len(f.get('shared_core_edges',[])) if f['status']=='observed' else None}
                           for o in observations if o['kind']=='notated_written_fragment_lineage' for f in o['candidate_interpretations']),
                           'fragment_rewrite_cores':next(o['observed'] for o in observations if o['kind']=='notated_fragment_rewrite_cores')}
                           if thematic_variants else {}),
                       'formal_extent_context':next({
                           'status':r['status'],'partial_comparisons':len(r.get('rows',[])) if r['status']=='observed' else None,
                           'position_counts':r.get('position_counts'),
                           'succession_status':r.get('fragment_successions',{}).get('status'),
                           'succession_count':len(r['fragment_successions']['relations']) if r.get('fragment_successions',{}).get('status')=='observed' else None}
                           for o in observations if o['kind']=='notated_formal_extent_context' for r in o['candidate_interpretations']),
                       **({'reference_combined_rewrites':{o['observed']['axis']:o['observed']
                          for o in observations if o['kind']=='notated_reference_combined_rewrites'}} if thematic_variants else {}),
                       **({'reference_segmented_rewrites':{o['observed']['axis']:o['observed']
                          for o in observations if o['kind']=='notated_reference_segmented_rewrites'}} if thematic_variants else {}),
                       **({'thematic_rewrite_concordance':next(o['observed'] for o in observations
                           if o['kind']=='notated_thematic_rewrite_concordance')} if thematic_variants else {}),
                       'motif_reduction_alternatives':{o['observed']['basis']:o['observed'] for o in observations if o['kind']=='notated_reference_reduction_alternatives'},
                       'written_counterpoint':next({
                           'pair_states':r['pair_state_count'],
                           'dissonance_episodes':len(r['dissonance_episodes']),
                           'role_counts':r['role_counts'],
                           'contrary_perfect_arrivals':len(r['contrary_perfect_arrivals']),
                           'distinct_resolved_patients':r['patient_network']['distinct_resolved_patient_note_count'],
                           'multi_partner_patients':len(r['patient_network']['multi_partner_patient_groups']),
                           'resolution_to_next_patient_edges':len(r['patient_network']['resolution_to_next_patient_edges'])
                           } for o in observations if o['kind']=='written_counterpoint_in_entry_context'
                             for r in o['candidate_interpretations']),
                       'written_companion_associations':next({
                           'eligible_entries':r['eligible_entry_count'],
                           'comparison_count':r['comparison_count'],
                           'search_complete_under_contract':r['search_complete_under_contract'],
                           'association_count':len(r['associations']),
                           'classification_counts':dict(sorted(Counter(a['classification']
                               for a in r['associations']).items()))
                           } for o in observations if o['kind']=='written_companion_associations'
                             for r in o['candidate_interpretations']),
                       'companion_role_network':next(o['observed'] for o in observations if o['kind']=='notated_companion_role_network'),
                       'four_phase_suspensions':next(o['observed'] for o in observations
                           if o['kind']=='written_four_phase_suspensions'),
                       **({'motif_dialogue':next(o['observed'] for o in observations if o['kind']=='notated_motif_dialogue')} if thematic_variants else {}),
                       'complete_piece_analysis':False}}
