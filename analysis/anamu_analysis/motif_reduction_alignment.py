"""Join independent local reduction evidence to a proposed motivic alignment.

The proposed anchors are held fixed. Consecutive anchors define an exact
retained-note skeleton; an interior gap is supported only by an existing
reduction edge with the very same endpoint and interior event identifiers.
No edit, harmonic function, or perceptual identity is inferred.
"""
from collections import Counter


def attach_reduction_support(rewrites, reduction):
    """Enrich a rewrite report in place, preserving every original hypothesis.

    The graph/edge coordinates refer to the supplied reduction report, on the
    same pitch basis. No enumeration of its potentially exponential paths.
    """
    expected = {'midi_key': 'chromatic', 'diatonic_index': 'written'}
    if rewrites.get('status') != 'observed':
        rewrites['reduction_support_summary'] = {'status': 'blocked', 'reason': 'rewrites_unavailable'}
        return rewrites
    if reduction.get('status') != 'observed':
        rewrites['reduction_support_summary'] = {'status': 'blocked', 'reason': 'reduction_unavailable'}
        return rewrites
    if expected.get(rewrites.get('axis')) != reduction.get('basis'):
        rewrites['reduction_support_summary'] = {'status': 'blocked', 'reason': 'incompatible_pitch_basis'}
        return rewrites

    edges = {}
    for gi, graph in enumerate(reduction['graphs']):
        for ei, edge in enumerate(graph['skip_edges']):
            key = (tuple(edge['anchor_ids']), tuple(edge['interior_ids']))
            edges[key] = (gi, ei, edge)
    counts = Counter()
    roles = Counter()
    def side(ids, start, stop):
        if not 0 <= start < stop < len(ids):
            raise ValueError('invalid ordered anchor offsets')
        endpoints = [ids[start], ids[stop]]
        interior = ids[start+1:stop]
        if not interior:
            return {'state': 'adjacent', 'anchor_ids': endpoints, 'interior_ids': []}
        hit = edges.get((tuple(endpoints), tuple(interior)))
        if hit is None:
            return {'state': 'unsupported_local_gap', 'anchor_ids': endpoints, 'interior_ids': interior}
        gi, ei, edge = hit
        roles[edge['role']] += 1
        return {'state': 'supported_local_reduction', 'anchor_ids': endpoints,
                'interior_ids': interior, 'graph_index': gi, 'skip_edge_index': ei,
                'role': edge['role'], 'metric_ranks': edge['metric_ranks'],
                'counterpoint_role_agreement': edge['counterpoint_role_agreement']}

    for row in rewrites['relations']:
        a, b = row['reference_note_ids'], row['response_note_ids']
        anchors = row['anchors']
        gaps = []
        for left, right in zip(anchors, anchors[1:]):
            i, j = left['reference_offset'], left['response_offset']
            k, l = right['reference_offset'], right['response_offset']
            if k == i+1 and l == j+1:
                continue
            x, y = side(a, i, k), side(b, j, l)
            states = [x['state'], y['state']]
            if 'unsupported_local_gap' in states:
                state = 'partially_supported' if 'supported_local_reduction' in states else 'unsupported'
            else:
                state = 'supported'
            counts['gap_'+state] += 1
            gaps.append({'state': state, 'reference': x, 'response': y})
        if not gaps:
            counts['no_internal_gap'] += 1
            continue
        state = ('all_internal_gaps_supported' if all(g['state']=='supported' for g in gaps)
                 else 'some_internal_gaps_supported' if any(g['state']!='unsupported' for g in gaps)
                 else 'no_internal_gap_supported')
        counts[state] += 1
        counts['relations_with_internal_gaps'] += 1
        first, last = anchors[0], anchors[-1]
        row['reduction_support'] = {
            'state': state, 'gaps': gaps,
            'unassessed_reference_boundary_ids': [a[:first['reference_offset']], a[last['reference_offset']+1:]],
            'unassessed_response_boundary_ids': [b[:first['response_offset']], b[last['response_offset']+1:]],
            'scope': 'fixed ordered anchor core only',
        }
    rewrites['reduction_support_summary'] = {
        'status': 'observed', 'basis': reduction['basis'], 'counts': dict(counts),
        'supported_edge_role_counts': dict(roles),
        'limits': ['fixed anchors; only independently supported direct local skip edges',
                   'unassessed outer boundaries; unsupported gaps are not refutations of thematic relation',
                   'shared evidence is not independent confirmation of perceptual identity or harmonic function'],
    }
    return rewrites
