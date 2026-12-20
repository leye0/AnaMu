"""Bass-anchored coattack paths for associated ii and extended dominants.

Coattack candidates are not chord segmentation or harmonic-function verdicts.
"""
from collections import defaultdict
from .jazz_voicings import chord_candidates

PREPARATIONS = {'minor7', 'half_diminished7', 'minor_triad', 'diminished_triad'}
DESTINATIONS = {'major_triad', 'minor_triad', 'major7', 'minor7',
                'major6', 'minor6', 'minor_major7'}
MAX_ANCHORS = 4096


def _qualities(keys):
    return [c for c in chord_candidates(keys) if c['bass_is_root'] and c['root_present']]


def harmonic_anchors(features, min_pitch_classes=3):
    """Keep coattacks separate from the full active-key sonority at the date."""
    if min_pitch_classes not in (2, 3):
        raise ValueError('Expected two or three distinct pitch classes')
    notes = [n for n in features['notes'] if n['channel'] != 9 and
             n['release_tick'] is not None and n['release_tick'] > n['onset_tick']]
    groups = defaultdict(list)
    for n in notes:
        groups[n['onset_tick']].append(n)
    active = []
    anchors = []
    for i, (tick, attacks) in enumerate(sorted(groups.items())):
        active = [n for n in active if n['release_tick'] > tick]
        held = list(active)
        active.extend(attacks)
        keys = sorted(n['midi_key'] for n in attacks)
        if len({k % 12 for k in keys}) < min_pitch_classes:
            continue
        full = sorted(n['midi_key'] for n in active)
        anchors.append({'tick':tick,'attack_group_index':i,'keys':keys,
                        'root_pc':min(keys)%12,'note_ids':[n['id'] for n in attacks],
                        'held_note_ids':[n['id'] for n in held], 'active_keys':full,
                        'coattack_candidates':_qualities(keys),'active_candidates':_qualities(full)})
    return anchors


def _roles(anchor, qualities):
    return [c for c in anchor['coattack_candidates'] if c['quality'] in qualities]


def _edge(a,b):
    return {'onset_distance_ticks':b['tick']-a['tick'],
            'intervening_attack_groups':b['attack_group_index']-a['attack_group_index']-1}


def dominant_edge(a,b):
    """Direct fifth or descending-semitone substitute; no inferred voice."""
    if not _roles(a, {'dominant7'}):
        return None
    root,target = a['root_pc'],b['root_pc']
    delta = (target-root)%12
    if delta not in (5,11):
        return None
    modes = _roles(b,DESTINATIONS)
    next_dominant = _roles(b,{'dominant7'})
    ordinary = (target+7)%12
    return {'relation':'ordinary_fifth' if delta==5 else 'tritone_substitute_root',
            'source_root_pc':root,'target_root_pc':target,
            'source_chords':_roles(a,{'dominant7'}),'target_chords':modes,
            'target_dominant_candidates':next_dominant,
            'shared_guide_pitch_classes':sorted({(root+i)%12 for i in (4,10)} &
                                                {(ordinary+i)%12 for i in (4,10)}),
            'target_contains_leading_tone_destination':target in {k%12 for k in b['keys']},
            'target_contains_seventh_step_destination':bool({(target+3)%12,(target+4)%12} & {k%12 for k in b['keys']}),
            **_edge(a,b)}


def harmonic_paths(features, max_gap_quarters=4):
    """Read adjacent qualifying groups; retain ii-V without target confirmation."""
    if max_gap_quarters <= 0 or features['ticks_per_quarter'] <= 0:
        raise ValueError('Positive quarter horizon and PPQ required')
    anchors = harmonic_anchors(features)
    if len(anchors)>MAX_ANCHORS:
        return {'status':'blocked_anchor_budget','anchor_count':len(anchors),'relations':[]}
    limit = max_gap_quarters*features['ticks_per_quarter']
    edges = [(dominant_edge(a,b) if b['tick']-a['tick']<=limit else None)
             for a,b in zip(anchors,anchors[1:])]
    paths = []
    for i, edge in enumerate(edges):
        if edge and (edge['target_chords'] or edge['target_dominant_candidates']):
            paths.append({'kind':'extendeddominant_edge','target_pc':edge['target_root_pc'],
                          'edge':edge,'anchors':anchors[i:i+2]})
    for i,(a,v) in enumerate(zip(anchors,anchors[1:])):
        if v['tick']-a['tick']>limit or not _roles(v,{'dominant7'}):
            continue
        prep = _roles(a,PREPARATIONS)
        if not prep:
            continue
        target = (a['root_pc']-2)%12
        if v['root_pc'] not in ((target+7)%12,(target+1)%12):
            continue
        role = 'ordinary_fifth' if v['root_pc']==(target+7)%12 else 'tritone_substitute_root'
        following = anchors[i+2] if i+2<len(anchors) and anchors[i+2]['tick']-v['tick']<=limit else None
        edge = edges[i+1] if following is not None else None
        matched = edge is not None and edge['target_root_pc']==target and edge['relation']==role
        destination_roles = edge['target_chords'] if matched else []
        destination_dominants = edge['target_dominant_candidates'] if matched else []
        # Deferred destination: when the immediate anchor does not already
        # arrive on the target root, walk a bounded dominant prolongation
        # (every intervening coattack a dominant7 candidate, every onset gap
        # within the horizon) and stop at the first inadmissible gap, as in
        # diminished_paths.later_fifth_arrivals. The final edge must keep the
        # same target root and dominant relation and land on a compatible
        # destination quality. Immediate arrivals keep their status unchanged.
        deferred_edge = None
        deferred_index = None
        if not matched:
            j = i + 2
            while j + 1 < len(anchors):
                if anchors[j]['tick'] - anchors[j-1]['tick'] > limit or not _roles(anchors[j], {'dominant7'}):
                    break
                candidate = edges[j]
                if (anchors[j+1]['tick'] - anchors[j]['tick'] <= limit and candidate
                        and candidate['target_root_pc'] == target and candidate['relation'] == role
                        and candidate['target_chords']):
                    deferred_edge = candidate
                    deferred_index = j + 1
                    break
                j += 1
        path = {'kind':'associated_ii_path','target_pc':target,'dominant_relation':role,
                      'preparation_chords':prep,'preparation_edge':_edge(a,v),
                      'destination_status':('compatible_target_chord' if destination_roles else
                                            'target_dominant_only' if destination_dominants else
                                            'target_root_without_supported_quality' if matched else
                                            'different_next_anchor' if following else 'no_next_anchor_within_horizon'),
                      'destination_chords':destination_roles,'destination_dominants':destination_dominants,
                      'destination_edge':edge if matched else None,
                      'incoming_preparation':({'edge':edges[i-1],'anchor':anchors[i-1]}
                          if i and edges[i-1] and edges[i-1]['target_chords'] else None),
                      'anchors':[a,v]+([following] if following else [])}
        if deferred_edge is not None:
            path['destination_status'] = 'deferred_compatible_target_chord'
            path['destination_chords'] = deferred_edge['target_chords']
            path['destination_dominants'] = deferred_edge['target_dominant_candidates']
            path['destination_edge'] = deferred_edge
            path['anchors'] = anchors[i:deferred_index+1]
            path['prolongation_edges'] = edges[i+1:deferred_index]
        paths.append(path)
    # Maximal uninterrupted ordinary-fifth chain, not every suffix.
    i=0
    while i<len(edges):
        e=edges[i]
        if not e or e['relation']!='ordinary_fifth':
            i+=1
            continue
        j=i
        while j+1<len(edges) and edges[j]['target_dominant_candidates'] and edges[j+1] and edges[j+1]['relation']=='ordinary_fifth':
            j+=1
        if j>i:
            last=edges[j]
            paths.append({'kind':'extended_dominant_chain','target_pc':last['target_root_pc'],
                          'dominant_count':j-i+1,'edges':edges[i:j+1],
                          'terminal_chords':last['target_chords'],
                          'terminal_dominants':last['target_dominant_candidates'],
                          'anchors':anchors[i:j+2]})
        i=j+1
    for p in paths:
        incoming = p.get('incoming_preparation')
        p['span_ticks']=[incoming['anchor']['tick'] if incoming else p['anchors'][0]['tick'],p['anchors'][-1]['tick']]
    return {'status':'observed','anchor_count':len(anchors),'max_gap_quarters':max_gap_quarters,
            'anchors':anchors,'relations':paths}
