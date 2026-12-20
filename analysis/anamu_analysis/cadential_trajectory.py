"""Compare successive local arrival shapes without inferring a global tonic."""


def voicing_shift(first, second):
    """Exact common chromatic displacement of two pairs of ordered sonorities."""
    if len(first) != len(second) or any(len(a) != len(b) for a,b in zip(first,second)):
        return None
    shifts = {y-x for a,b in zip(first,second) for x,y in zip(sorted(a),sorted(b))}
    return next(iter(shifts)) if len(shifts) == 1 else None


def trajectory_relations(frames, arrivals):
    """Only observed authentic-compatible arrivals; keep later continuations explicit.

    No grouping into phrases is inferred from pauses or equal targets.
    Ambiguous simultaneous destinations are not treated as a succession.
    """
    by_index = {}
    for a in arrivals:
        if a['tonic_modes']:
            by_index.setdefault(a['arrival_index'], []).append(a)
    sequence = sorted(by_index.items())
    def target(a):
        return a['candidate_tonic_pc'], tuple(a['tonic_modes'])
    def anchors(a):
        return [frames[a['anchor_index']]['keys'], frames[a['arrival_index']]['keys']]
    def summary(a):
        return {'arrival_index': a['arrival_index'], 'anchor_index': a['anchor_index'],
                'arrival_tick': frames[a['arrival_index']]['span'][0],
                'target_pc': a['candidate_tonic_pc'], 'modes': a['tonic_modes'],
                'shape': a['relation'], 'anchor_and_arrival_keys': anchors(a),
                'anchor_note_ids': frames[a['anchor_index']]['ids'],
                'arrival_note_ids': frames[a['arrival_index']]['ids'],
                'next_pitched_activity_gap_ticks': a['silence_before_next_pitched_activity_ticks'],
                'no_later_pitched_activity': a['no_later_pitched_activity']}
    future = {}
    for i in range(len(sequence)-1,-1,-1):
        _, group = sequence[i]
        if len(group) != 1:
            future.clear()
            continue
        a = group[0]
        if i+1 < len(sequence) and len(sequence[i+1][1]) == 1:
            b = sequence[i+1][1][0]
            if target(a) != target(b):
                returning = future.get(target(a))
                yield {'relation': 'changed_arrival_target_with_later_return' if returning else 'changed_arrival_target',
                       'reference': summary(a), 'changed': summary(b),
                       'later_return': summary(returning) if returning else None,
                       'common_voicing_shift_semitones': voicing_shift(anchors(a), anchors(b)),
                       'global_tonic_and_form': 'not_established'}
        future[target(a)] = a
