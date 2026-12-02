"""Independent written-counterpoint route; no subject reference is required."""
from .kern_io import read_kern
from .score_counterpoint import score_counterpoint_context
from .cadential_suspensions import four_phase_profiles


def suspension_observation(features):
    relation=four_phase_profiles(features['spines'],features.get('barlines',()),
                                 features.get('meter_regions',()),features['ticks_per_quarter'])
    return {'detector':'score_counterpoint_context','detector_version':1,
            'kind':'written_four_phase_suspensions','claim_level':'conditional_structural_candidates',
            'concept_ids':['voices.written_suspension_units','voices.shared_agent_suspensions'],
            'span_ticks':[0,features['end_tick']],
            'observed':{'profile_count':len(relation['profiles']),
                        'shared_agent_group_count':len(relation['shared_agent_groups']),
                        'grouping_counts':relation['grouping_counts']},
            'candidate_interpretations':[relation],
            'not_established':['historical tactus or perceived metric hierarchy',
                               'all possible suspension ornaments and reductions',
                               'global modal or cadential function','stylistic correctness']}


def analyse_counterpoint_score(path):
    score=read_kern(path)
    relation=score_counterpoint_context(score['spines'],[])
    observations=[{'detector':'score_counterpoint_context','detector_version':1,
        'kind':'written_counterpoint_in_entry_context','claim_level':'conditional_structural_candidates',
        'concept_ids':['voices.written_interval_context','voices.written_dissonance_trajectories',
                       'voices.written_patient_network'],
        'span_ticks':[0,score['end_tick']],
        'observed':{'pair_state_count':relation['pair_state_count'],'entry_context':'not_requested'},
        'candidate_interpretations':[relation],
        'not_established':['thematic entry identity','harmonic arrivals','historical style',
                           'perceptual voice identity','global contrapuntal correctness']}]
    observations.append(suspension_observation(score))
    for i,o in enumerate(observations):
        o['id']=f'observation:{i:06d}'
    return {'schema_version':1,'analysis_scope':'written_counterpoint_without_theme_reference',
            'input_modalities':{'score':{'state':'parsed','sha256':score['sha256'],
                                        'format':'restricted_humdrum_kern'},
                                'midi':{'state':'not_provided'}},
            'score':score,'observations':observations,
            'summary':{'pair_states':relation['pair_state_count'],
                       'dissonance_episodes':len(relation['dissonance_episodes']),
                       'four_phase_suspensions':observations[1]['observed'],
                       'complete_piece_analysis':False}}
