"""Join pair-ornament candidates to melodic-harmony notes by patient note_id.

Pure join only: episodes and melodic comparisons are consumed as produced;
no chord, episode or metric position is recomputed here. Metric evidence
carried by an episode originates in grid_position during ornament scanning
and remains an encoded position, not a perceived accent. Candidates are
non-exclusive: both possible patients of one episode keep their own role.
"""
from collections import defaultdict
from copy import deepcopy


def _flatten(episodes):
    flattened = []
    for episode in episodes or []:
        if not isinstance(episode, dict):
            continue
        observed = episode.get('observed') if isinstance(episode.get('observed'), dict) else None
        if isinstance(episode.get('episodes'), list):
            flattened.extend(_flatten(episode['episodes']))
        elif observed is not None and isinstance(observed.get('episodes'), list):
            flattened.extend(_flatten(observed['episodes']))
        elif isinstance(episode.get('candidates'), list):
            for candidate in episode['candidates']:
                if isinstance(candidate, dict):
                    flattened.append((candidate, episode))
        elif any(k in episode for k in ('patient_note_id', 'patient_id', 'note_id')):
            flattened.append((episode, episode))
    return flattened


def _joined_role(candidate, episode, episode_index):
    metrics = deepcopy(candidate.get('metric_evidence') or [])
    encoded_position = deepcopy(metrics[1]) if len(metrics) > 1 else None
    role_name = candidate.get('role') or candidate.get('relation')
    moves = candidate.get('moves_semitones')
    if moves is None:
        moves = candidate.get('upper_moves_semitones')
    joined = deepcopy(candidate)
    joined.update({
        'role': role_name,
        'candidate_role': role_name,
        'patient_note_id': candidate.get('patient_note_id') or candidate.get('patient_id') or candidate.get('note_id'),
        'preparation_note_id': candidate.get('preparation_note_id'),
        'resolution_note_id': candidate.get('resolution_note_id'),
        'moves_semitones': deepcopy(moves),
        'partner_line': candidate.get('partner_line'),
        'partner_note_ids': deepcopy(candidate.get('partner_note_ids') or []),
        'patient_line': candidate.get('patient_line'),
        'status': candidate.get('status') or 'conditional_role_candidate',
        'non_exclusive_candidate': True,
        'source_episode_index': episode_index,
        'dissonance_span_ticks': deepcopy(candidate.get('dissonance_span_ticks') or (episode.get('dissonance_span_ticks') if isinstance(episode, dict) else None)),
        'metric_evidence': metrics,
        'encoded_metric_position': encoded_position,
        'encoded_accent_evidence': deepcopy(encoded_position),
        'accent_evidence_source': 'grid_position' if metrics else None,
        'accent_basis': 'encoded_grid_position' if metrics else None,
        'accent_label': 'encoded_grid_position_non_perceptive_not_perceived_accent',
        'perceived_accent_established': False,
    })
    if not joined['status']:
        joined['status'] = 'conditional_role_candidate'
    return joined


def contrapuntal_roles_by_note(episodes):
    by_note = defaultdict(list)
    for episode_index, (candidate, episode) in enumerate(_flatten(episodes)):
        patient_note_id = candidate.get('patient_note_id') or candidate.get('patient_id') or candidate.get('note_id')
        if patient_note_id is None:
            continue
        by_note[patient_note_id].append(_joined_role(candidate, episode, episode_index))
    return dict(by_note)


def attach_contrapuntal_roles(melodic, episodes):
    joined_melodic = deepcopy(melodic) if isinstance(melodic, dict) else {'status': 'blocked_budget', 'relations': []}
    by_note = contrapuntal_roles_by_note(episodes)
    for relation in joined_melodic.get('relations') or []:
        for comparison in relation.get('comparisons') or []:
            for note in comparison.get('notes') or []:
                roles = by_note.get(note.get('note_id'))
                note['contrapuntal_candidate_roles'] = deepcopy(roles) if roles else None
    return joined_melodic


melodic_ornament_context = attach_contrapuntal_roles
join_melodic_ornament_context = attach_contrapuntal_roles

__all__ = [
    'attach_contrapuntal_roles',
    'contrapuntal_roles_by_note',
    'join_melodic_ornament_context',
    'melodic_ornament_context',
]
