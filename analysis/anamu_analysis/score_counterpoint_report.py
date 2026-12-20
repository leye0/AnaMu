"""Independent written-counterpoint route; no subject reference is required."""
from .kern_io import read_kern
from .score_tonal_context import written_frames
from .contrapuntal_relations import grid_position
from .score_counterpoint import score_counterpoint_context
from .cadential_suspensions import four_phase_profiles
from .suspension_chains import suspension_chain_network
from .cadential_closure import closure_sequences, attach_suspension_evidence
from .mensuration_relations import written_section_profiles
from .written_articulation_context import written_articulation_context
from .layer_independence import written_layer_context
from .voice_identity import written_identity_context
from .pair_motion import assess_motion_constraints
from .motion_context import assess_pair_context
from .first_species import evaluate_first_species
from .species_convention import evaluate_species_convention
from .subdivided_species import evaluate_subdivided_species
from .fourth_species import evaluate_fourth_species
from .florid_counterpoint import evaluate_florid_counterpoint


def suspension_observation(features, counterpoint=None):
    relation=four_phase_profiles(features['spines'],features.get('barlines',()),
                                 features.get('meter_regions',()),features['ticks_per_quarter'])
    if counterpoint is None:
        signatures=_written_metric_signatures(features)
        counterpoint=score_counterpoint_context(features['spines'],[],metric_at=lambda tick: grid_position(tick,features['ticks_per_quarter'],signatures),section_ticks=[r['tick'] for r in features.get('section_markers',[])],end_tick=features['end_tick'])
    chains=suspension_chain_network(counterpoint['local_suspension_links'],relation['profiles'])
    relation['suspension_chain_network']=chains
    context=counterpoint['modal_cadence_context']
    context['closure_sequences']=closure_sequences(context,features['spines'],section_ticks=[r['tick'] for r in features.get('section_markers',[])],end_tick=features['end_tick'])
    context['suspension_evidence']=attach_suspension_evidence(context,relation)
    return {'detector':'score_counterpoint_context','detector_version':1,
            'kind':'written_four_phase_suspensions','claim_level':'conditional_structural_candidates',
            'concept_ids':['voices.written_suspension_units','voices.shared_agent_suspensions','voices.written_patient_network'],
            'span_ticks':[0,features['end_tick']],
            'observed':{'profile_count':len(relation['profiles']),
                        'shared_agent_group_count':len(relation['shared_agent_groups']),
                        'grouping_counts':relation['grouping_counts'],
                        'grouping_comparison_count':len(relation['grouping_comparisons']),
                        'local_suspension_link_count':len(chains['links']),
                        'common_agent_overlap_count':len(chains['common_agent_groups']),
                        'chain_component_count':len(chains['chain_components'])},
            'candidate_interpretations':[relation],
            'not_established':['historical tactus or perceived metric hierarchy',
                               'all possible suspension ornaments and reductions',
                               'global modal or cadential function','stylistic correctness']}


def evaluate_written_motion_pair(report, pair, constraints):
    """Explicit pair and rule selection; never infer a style or modify the score."""
    selected=tuple(sorted(pair))
    if len(selected)!=2 or selected[0]==selected[1]:
        raise ValueError('Select exactly two distinct written spines')
    if any(line not in report['score']['spines'] for line in selected):
        raise ValueError('Unknown source spine')
    relations=next(o['candidate_interpretations'][0] for o in report['observations']
                   if o['kind']=='written_counterpoint_in_entry_context')
    rows=[{'tick':r['tick'],'before_note_ids':r['before_note_ids'],'after_note_ids':r['after_note_ids'],
           'assessment':assess_motion_constraints(r,constraints,written=True)}
          for r in relations['pair_motion_transitions'] if tuple(r['lines'])==selected]
    return {'lines':list(selected),'declared_constraints':sorted(set(constraints)),
            'status':'observed' if rows else 'no_contiguous_pair_transition',
            'transitions':rows,'global_style_compliance':'not_established'}


def evaluate_written_pair_context(report, pair, constraints):
    """Evaluate selected local and plateau constraints on one explicit pair."""
    selected = tuple(sorted(pair))
    if len(selected) != 2 or selected[0] == selected[1]:
        raise ValueError('Select exactly two distinct written spines')
    if any(line not in report['score']['spines'] for line in selected):
        raise ValueError('Unknown source spine')
    relations = next(o['candidate_interpretations'][0] for o in report['observations']
                     if o['kind'] == 'written_counterpoint_in_entry_context')
    rows = [r for r in relations['pair_motion_transitions'] if tuple(r['lines']) == selected]
    paths = [p for p in relations['unison_paths'] if tuple(p['lines']) == selected]
    return dict(assess_pair_context(rows, paths, constraints, written=True), lines=list(selected))


def evaluate_written_first_species(report, cantus_line, counterpoint_line, **convention):
    """Evaluate two explicitly designated complete written lines."""
    return evaluate_first_species(report['score']['spines'], cantus_line,
                                  counterpoint_line, basis='written', **convention)


def evaluate_written_species_convention(report, cantus_line, counterpoint_line, **profile):
    """Apply the caller's first-species profile to two explicit written lines."""
    return evaluate_species_convention(report['score']['spines'], cantus_line,
                                       counterpoint_line, basis='written', **profile)


def _written_metric_signatures(score):
    """Use literal meter and bar origins; unsupported meters remain unknown."""
    regions = score.get('meter_regions', [])
    dates = sorted({r['tick'] for r in regions} | {r['tick'] for r in score.get('barlines', [])})
    signatures = []
    for tick in dates:
        region = next((r for r in reversed(regions) if r['tick'] <= tick), None)
        sig = region.get('signature') if region else None
        if sig and sig[1] % sig[2] == 0:
            signatures.append({'tick': tick, 'numerator': sig[0], 'denominator': sig[1] // sig[2]})
        else:
            signatures.append({'tick': tick, 'numerator': 0, 'denominator': 0})
    return signatures


def _kern_reduction_grid(score):
    """Literal barline spans; a meter-region change interrupts the grid.

    Music always starts at kern tick 0 and ends at ``end_tick``; a first
    barline after tick 0 therefore yields the literal partial (pickup) span,
    and a missing terminal barline yields the literal trailing span. Without
    any barline there is no explicit measure grid and no span is invented.
    """
    if not score.get('barlines'):
        return [], []
    changes = sorted({r['tick'] for r in score.get('meter_regions', []) if r.get('signature')})
    ticks = sorted({0, score['end_tick']} | {b['tick'] for b in score['barlines']} | set(changes))
    return [(a, b) for a, b in zip(ticks, ticks[1:]) if b > a], changes


def _kern_expected_measure_ticks(score, tick):
    """Full-measure length under the literal meter active at ``tick``.

    Mirrors ``_written_metric_signatures`` (``denominator // ratio``);
    returns ``None`` when the active meter is absent or unsupported, so a
    span is then never labelled partial by invention.
    """
    ppq = score['ticks_per_quarter']
    region = next((r for r in reversed(score.get('meter_regions', [])) if r['tick'] <= tick), None)
    sig = region.get('signature') if region else None
    if not sig or sig[2] <= 0 or sig[1] % sig[2] != 0:
        return None
    num, den = sig[0], sig[1] // sig[2]
    full = 4 * num * ppq
    return full // den if den and full % den == 0 else None


def _kern_phrase_roles(score, frames):
    """Formal roles only through the written operator, on literal spines.

    The MusicXML ``written_phrase_roles`` contract (``score.notes`` with
    ``concert_pitch``/``attack``/``tie_chain_id`` and ``measures``) cannot be
    fabricated from kern spines, and ``chord_barrier`` events are whole-spine
    barriers, not monophonic line notes. The honest result is therefore the
    explicit empty role list; ``phrase_hierarchy`` still runs without roles.
    """
    return []


def _kern_metric_reduction_observations(score, frames=None):
    """Publish the existing H26 kernels through the native kern route.

    Frames come from ``written_frames`` on the literal spines (a chord stays a
    single ``chord_barrier`` event; no voice is invented). Attacks and note
    keys come from the literal spine events (pitched attacks only, rests
    excluded), preserving ``spine:ligne:rangée`` ids; chord attacks carry the
    single barrier id once per member. The measure grid
    is derived from barlines and literal meter regions in kern ticks; partial
    measures and meter changes interrupt it exactly as on the MIDI/MusicXML
    routes. ``coordinate_system`` is the explicit ``kern_ticks``, distinct
    from ``midi_ticks``/``score_ticks``: ticks are never silently converted.
    ``register_continuity`` is excluded by construction (not called).
    """
    frames = written_frames(score['spines']) if frames is None else frames
    grid, changes = _kern_reduction_grid(score)
    if not frames or not grid:
        return []
    attacks = []
    note_keys = {}
    for line_events in score['spines'].values():
        for note in line_events:
            if note['kind'] == 'note':
                note_keys[note['id']] = note['midi_key']
                attacks.append((note['onset_tick'], note['midi_key'], note['id']))
            else:  # chord_barrier: one literal event, members never separated
                for key in note['midi_keys']:
                    attacks.append((note['onset_tick'], key, note['id']))
    # Chord barriers are not single-key notes for the reduction kernels, but
    # their literal id must still be cited by every window surface frame.
    # The kernels only read a scalar key for note events they can resolve;
    # leaving the barrier out of note_keys keeps that contract intact while
    # written_frames already records the barrier id in the surface frames.
    if not attacks:
        return []
    from .detectors import _metric_reduction_finding
    ppq = score['ticks_per_quarter']
    extent = [0, score['end_tick']]
    observations = _metric_reduction_finding(
        'score_counterpoint_context', 'form.written_harmonic_reduction_metric',
        frames, attacks, grid, note_keys, ppq, 'kern_ticks',
        _kern_phrase_roles(score, frames), extent)
    grid_provenance = {
        'coordinate_system': 'kern_ticks',
        'ticks_per_quarter': ppq,
        'barline_count': len(set(b['tick'] for b in score.get('barlines', []))),
        'meter_region_ticks': changes,
        'meter_regions': score.get('meter_regions', []),
        'grid_span_count': len(grid),
        'grid_spans': [list(span) for span in grid],
        'partial_span_count': sum(
            1 for a, b in grid
            if _kern_expected_measure_ticks(score, a) is not None
            and b - a != _kern_expected_measure_ticks(score, a)),
        'partial_spans': [list(span) for span in grid
                          if _kern_expected_measure_ticks(score, span[0]) is not None
                          and span[1] - span[0] != _kern_expected_measure_ticks(score, span[0])],
        'policy': 'literal barline spans in kern ticks; meter change interrupts; no tick conversion',
    }
    for observation in observations:
        observation['observed']['kern_grid'] = grid_provenance
    return observations


def evaluate_written_subdivided_species(report, cantus_line, mobile_line, **profile):
    score = report['score']
    return evaluate_subdivided_species(score['spines'], cantus_line, mobile_line, basis='written',
                                      ticks_per_quarter=score['ticks_per_quarter'], signatures=_written_metric_signatures(score),
                                      **profile)


def evaluate_written_fourth_species(report, cantus_line, patient_line, **profile):
    """Evaluate declared cantus boundaries; preserve literal tie continuations."""
    score = report['score']
    spines = score['spines']
    if 'written_events' in score:
        ties = {}
        for event in score['written_events']:
            if event.get('kind')=='pitched' and event.get('attack') is False and event.get('tie_chain_id'):
                ties.setdefault(event['tie_chain_id'], []).append(event['onset_tick'])
        spines = {line:[dict(n, tie_continuation_ticks=ties.get(n['id'], [])) for n in spines[line]]
                  for line in (cantus_line, patient_line)}
    return evaluate_fourth_species(spines, cantus_line, patient_line, basis='written',
                                   ticks_per_quarter=score['ticks_per_quarter'], signatures=_written_metric_signatures(score),
                                   **profile)


def evaluate_written_florid_counterpoint(report, cantus_line, mobile_line, **profile):
    """Inspect mixed rhythms and contrapuntal roles in explicitly chosen lines."""
    score = report['score']
    spines = score['spines']
    if 'written_events' in score:
        ties = {}
        for event in score['written_events']:
            if event.get('kind')=='pitched' and event.get('attack') is False and event.get('tie_chain_id'):
                ties.setdefault(event['tie_chain_id'], []).append(event['onset_tick'])
        spines = {line:[dict(n, tie_continuation_ticks=ties.get(n['id'], [])) for n in spines[line]]
                  for line in (cantus_line, mobile_line)}
    return evaluate_florid_counterpoint(spines, cantus_line, mobile_line, basis='written',
                                        ticks_per_quarter=score['ticks_per_quarter'],
                                        signatures=_written_metric_signatures(score), **profile)


def analyse_counterpoint_score(path):
    score=read_kern(path)
    signatures=_written_metric_signatures(score)
    relation=score_counterpoint_context(score['spines'],[],metric_at=lambda tick: grid_position(tick,score['ticks_per_quarter'],signatures), section_ticks=[r['tick'] for r in score.get('section_markers',[])],end_tick=score['end_tick'])
    observations=[{'detector':'score_counterpoint_context','detector_version':1,
        'kind':'written_counterpoint_in_entry_context','claim_level':'conditional_structural_candidates',
        'concept_ids':['voices.written_interval_context','voices.written_dissonance_trajectories',
                       'voices.written_patient_network','voices.written_motion_geometry','voices.unison_order_trajectory'],
        'span_ticks':[0,score['end_tick']],
        'observed':{'pair_state_count':relation['pair_state_count'],'entry_context':'not_requested'},
        'candidate_interpretations':[relation],
        'not_established':['thematic entry identity','harmonic arrivals','historical style',
                           'perceptual voice identity','global contrapuntal correctness']}]
    observations.append(suspension_observation(score,relation))
    observations.extend(modal_section_observations(score,relation))
    observations.extend(_kern_metric_reduction_observations(score))
    for i,o in enumerate(observations):
        o['id']=f'observation:{i:06d}'
    metric_reduction = next((o for o in observations if o['kind']=='metric_harmonic_reduction'), None)
    phrase_hierarchy = next((o for o in observations if o['kind']=='harmonic_phrase_hierarchy'), None)
    return {'schema_version':1,'analysis_scope':'written_counterpoint_without_theme_reference',
            'input_modalities':{'score':{'state':'parsed','sha256':score['sha256'],
                                        'format':'restricted_humdrum_kern'},
                                'midi':{'state':'not_provided'}},
            'score':score,'observations':observations,
            'summary':{'pair_states':relation['pair_state_count'],
                       'pair_motion_counts':relation['pair_motion_counts'],
                       'unison_path_count':len(relation['unison_paths']),
                       'dissonance_episodes':len(relation['dissonance_episodes']),
                       'ornament_role_counts':relation['ornament_role_network']['role_counts'],
                       'four_phase_suspensions':observations[1]['observed'],
                       'modal_cadence_counts':{k:relation['modal_cadence_context'][k] for k in ('formula_counts','bassizans_counts','plagal_counts')},
                       'written_section_profiles':[o['observed'] for o in observations
                           if o['kind']=='written_section_proportional_and_modal_evidence'],
                       'metric_harmonic_reduction':metric_reduction['observed'] if metric_reduction else None,
                       'harmonic_phrase_hierarchy':phrase_hierarchy['observed'] if phrase_hierarchy else None,
                       'complete_piece_analysis':False}}


def modal_section_observations(score,relation):
    observations=[]
    for profile in written_section_profiles(score,cadences=relation['modal_cadence_context'],episodes=relation['dissonance_episodes']):
        modal=profile['modal_endpoint_evidence']
        historical=profile['historical_modal_evidence']
        observations.append({'detector':'score_counterpoint_context','detector_version':1,
            'kind':'written_section_proportional_and_modal_evidence','claim_level':'conditional_structural_candidates',
            'concept_ids':['voices.written_proportional_prefixes','voices.written_section_modal_endpoints'],
            'span_ticks':profile['span_ticks'],
            'observed':{'status':profile['status'],'eligible_attack_counts':profile['eligible_attack_counts'],
                        'source_marker':profile['source_marker'],'excluded_lines':profile['excluded_lines'],
                        'empty_lines':profile['empty_lines'],
                        'proportional_pair_count':len(profile['proportional_pairs']),
                        'coherent_triple_count':len(profile['coherent_triples']),
                        'internal_canon_window_count':len(profile['canon_context']['internal_relations']['windows']) if profile['canon_context'] else None,
                        'internal_canon_status':profile['canon_context']['internal_relations']['status'] if profile['canon_context'] else None,
                        'omitted_rest_window_count':len(profile['canon_context']['omitted_rest_relations']['windows']) if profile['canon_context'] else None,
                        'omitted_rest_status':profile['canon_context']['omitted_rest_relations']['status'] if profile['canon_context'] else None,
                        'mensuration_declaration_count':len(profile['canon_context']['declarations']) if profile['canon_context'] else None,
                        'modal_candidate_count':len(modal['candidates']) if modal else 0,
                        'historical_range_candidate_count':len(historical['candidates']) if historical else 0,
                        'written_inflection_count':len(historical['written_inflections']) if historical else 0},
            'candidate_interpretations':[profile],
            'not_established':['historical mensuration sign interpretation','historical canon intent and unique extent',
                               'unmatched tails generated by the same rule','historical mode or finalis',
                               'authentic or plagal classification','perceived voice identity']})
    articulation=written_articulation_context(score,relation['modal_cadence_context'])
    observations.append({'detector':'score_counterpoint_context','detector_version':1,
        'kind':'written_polyphonic_articulation','claim_level':'conditional_structural_candidates',
        'concept_ids':['voices.written_section_modal_endpoints'],
        'span_ticks':[0,score['end_tick']], 'observed':articulation['summary'],
        'candidate_interpretations':[articulation],
        'not_established':['perceived phrase closure','breath or acoustic sustain','historical phrase function']})
    texture=written_layer_context(score)
    observations.append({'detector':'score_counterpoint_context','detector_version':1,
        'kind':'written_multiscale_texture','claim_level':'encoded_event_observation',
        'concept_ids':['orchestration.active_texture_density','orchestration.registral_layer_geometry','voices.independence'],
        'span_ticks':[0,score['end_tick']],
        'observed':{k:v for k,v in texture.items() if k not in ('trajectory','transitions','attack_samples','attack_transitions','continuous_profile','whole_span_rhythm_pairs','local_rhythm_windows','synchronized_runs')},
        'candidate_interpretations':[texture],
        'not_established':['perceived voice identity','perceptual salience','acoustic sustain']})
    identity=written_identity_context(score)
    observations.append({'detector':'score_counterpoint_context','detector_version':1,
        'kind':'written_voice_identity_candidates','claim_level':'conditional_structural_candidates',
        'concept_ids':['voices.independence'],'span_ticks':[0,score['end_tick']],
        'observed':identity['summary'],'candidate_interpretations':[identity],
        'not_established':['perceived voice identity','unique implicit voice allocation']})
    return observations
