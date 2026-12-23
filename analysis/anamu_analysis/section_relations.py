"""Relations on supplied regional realizations, usable for analysis or creation.

These comparisons describe attacks and preceding contexts. They do not elect
a melody, establish sounding voices or prescribe a verse/chorus form.
"""
from collections import Counter

from .melodic_relations import single_pitch_attack_runs, attack_contour
from .reduction_relations import line_elaborations


def chord_relative_cell(attacks, core_pitch_classes):
    """Evaluate three supplied attacks against a declared chord core.

    Reuse the shared chromatic elaboration geometry. Membership is a
    separate requirement; a stepwise chord tone is not called an ornament.
    Metric accent, performed duration and formal function remain separate.
    """
    if len(attacks) != 3:
        raise ValueError('A local cell requires three explicitly adjacent attacks')
    frames = [{'lines': {'target': n['midi_key']}, 'line_note_ids': {'target': n['id']}}
              for n in attacks]
    geometry = line_elaborations(*frames)[0]
    members = [n['midi_key'] % 12 in core_pitch_classes for n in attacks]
    relation = None
    if members == [True, False, True] and geometry['relation'] in (
            'neighbor_elaboration_candidate', 'passing_elaboration_candidate'):
        relation = geometry['relation']
    elif all(members) and len({n['midi_key'] % 12 for n in attacks}) == 3 and any(
            abs(delta) > 2 for delta in geometry['moves_semitones']):
        relation = 'chord_tone_arpeggiation_candidate'
    return {'relation': relation, 'geometry': geometry['relation'],
        'midi_keys': geometry['pitches'], 'moves_semitones': geometry['moves_semitones'],
        'core_membership': members}


def regional_line_profile(notes):
    """Characterize singleton trajectories, preserving polyphonic barriers."""
    fragments = single_pitch_attack_runs(notes)
    runs = fragments['runs']
    counts = Counter(n['midi_key'] for run in runs for n in run)
    contours = [attack_contour(run) for run in runs]
    longest = max(runs, key=len, default=[])
    return {'single_pitch_attack_count': sum(counts.values()),
        'polyphonic_barrier_count': len(fragments['polyphonic_barriers']),
        'fragment_count': len(runs),
        'pitch_attack_counts': sorted(counts.items()),
        'repeated_intervals': sum(c['repeated_intervals'] for c in contours),
        'step_intervals': sum(c['step_intervals'] for c in contours),
        'larger_intervals': sum(c['larger_intervals'] for c in contours),
        'longest_fragment': {'midi_keys': [n['midi_key'] for n in longest],
            'onset_ticks': [n['onset_tick'] for n in longest],
            'source_note_ids': [i for n in longest for i in n['source_note_ids']],
            'contour': attack_contour(longest)}}


def common_preceding_suffix(sequences):
    """Longest exact suffix of comparable contexts in chronological order.

    Caller supplies tokens and bounds. A suffix reaching a supplied bound
    has no demonstrated beginning. Empty contexts do not establish activity.
    """
    if len(sequences) < 2 or any(not seq for seq in sequences):
        return {'length': 0, 'beginning_observed': False}
    available = min(map(len, sequences))
    length = 0
    for offset in range(1, available + 1):
        if len({seq[-offset] for seq in sequences}) != 1:
            break
        length += 1
    return {'length': length, 'beginning_observed': length < available}


def key_down_gaps(notes, span):
    """Union complement of literal known key gates, not acoustic silences.

    Include gates attacked before the window. Unknown releases block this
    operation rather than pretending that an unknown duration is silent.
    """
    a, b = span
    if any(n.get('release_tick') is None for n in notes if n['onset_tick'] < b):
        return {'status': 'unknown_releases', 'gaps': []}
    gates = sorted((max(a, n['onset_tick']), min(b, n['release_tick']))
                   for n in notes if n['onset_tick'] < b and n['release_tick'] > a)
    cursor, gaps = a, []
    for start, end in gates:
        if start > cursor:
            gaps.append([cursor, start])
        cursor = max(cursor, end)
    if cursor < b:
        gaps.append([cursor, b])
    return {'status': 'literal_known_key_gates', 'gaps': gaps}
