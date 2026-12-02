"""Connect literal cadential evidence to existing coattack functional anchors.

Never admit arbitrary dyads, invent missing chord members, or infer voices.
"""
from .cadential_relations import cadential_arrivals
from .tonal_relations import collection


def pitch_set(keys):
    return {k % 12 for k in keys}


def anchor_match(frame, anchor):
    if anchor is None or anchor['tick'] != frame['span'][0]:
        return False
    return (set(frame['ids']) == set(anchor['note_ids']) | set(anchor['held_note_ids'])
            and pitch_set(frame['keys']) == pitch_set(anchor['active_keys'])
            and min(frame['keys']) == min(anchor['active_keys']))


def bridge_arrival_anchors(frames, anchors, dyad_anchors):
    """Promote only root-position tonic dyads at an existing supported V–I edge.

    Both source and destination must be coattacked collections concordant with
    literal active events. Keep all other missing/ambiguous endpoints explicit.
    Three-class anchors retain their original contents and order.
    """
    ordinary = {a['tick']: a for a in anchors}
    dyads = {a['tick']: a for a in dyad_anchors if len(pitch_set(a['keys'])) == 2}
    added = {}
    relations = []
    for a in cadential_arrivals(frames):
        if not a['tonic_modes']:
            continue
        before, after = (frames[a[k]] for k in ('anchor_index','arrival_index'))
        v, t = before['span'][0], after['span'][0]
        target = a['candidate_tonic_pc']
        source = ordinary.get(v)
        dest = ordinary.get(t) or dyads.get(t)
        source_match = anchor_match(before, source)
        dest_match = anchor_match(after, dest)
        source_clear = source_match and pitch_set(source['keys']) == pitch_set(before['keys']) and min(source['keys']) == min(before['keys'])
        dest_clear = dest_match and pitch_set(dest['keys']) == pitch_set(after['keys']) and min(dest['keys']) == min(after['keys'])
        root_position = a['dominant_root_position'] and a['arrival_tonic_in_bass']
        missing_fifth = [m for m in a['tonic_modes'] if pitch_set(after['keys']) == collection(target,(0,4 if m=='major' else 3))]
        support = {'target_pc':target,'modes':a['tonic_modes'], 'source_tick':v,
                   'arrival_tick':t,'cadential_shape':a['relation'],
                   'source_note_ids':before['ids'],'arrival_note_ids':after['ids'],
                   'dominant_quality':a['dominant_quality']}
        if source_clear and dest_clear and root_position and missing_fifth and t not in ordinary:
            if t not in added:
                added[t] = dict(dest, arrival_bridge_evidence=[])
            added[t]['arrival_bridge_evidence'].append(support)
            status = 'promoted_root_third_arrival'
        elif source_clear and dest_clear and t in ordinary:
            status = 'both_collections_already_observed'
        elif not root_position:
            status = 'inverted_endpoint_not_promoted'
        elif not source_match or not dest_match:
            status = 'missing_or_nonmatching_coattack_endpoint'
        else:
            status = 'active_and_coattack_collections_differ'
        relations.append({'relation':'cadential_anchor_alignment','span_ticks':[v,after['span'][1]],
                          'support':support,'cadential_evidence':a,
                          'source_matches_active_events':bool(source_match),
                          'destination_matches_active_events':bool(dest_match),
                          'source_collection_concordant':bool(source_clear),
                          'destination_collection_concordant':bool(dest_clear),
                          'source_frame':before,'arrival_frame':after,
                          'missing_fifth_modes':missing_fifth,'status':status,
                          'no_independent_confirmation':'same_encoded_events'})
    return {'anchors':sorted([*anchors,*added.values()],key=lambda a:a['tick']),
            'original_anchor_count':len(anchors),'promoted_anchor_count':len(added),
            'relations':relations}
