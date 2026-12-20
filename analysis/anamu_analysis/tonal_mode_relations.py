"""Tonal support brackets and third-related sonorities, on explicit anchors.

Anchor selection is an observation strategy; scale roles and triad relations
are reusable without MIDI, tonal inference or creative search.
"""
from collections import defaultdict
from .tonal_relations import collection, dominant_roots
from .tonal_context import diatonic_roles

# Canonical ascending melodic-minor collection, not a law of melodic direction.
MINOR_MODES = ('natural_minor', 'harmonic_minor', 'melodic_minor')
MAX_ANCHORS = 4096
MAX_BRACKET_EDGES = 8


def pitch_set(keys):
    return {k % 12 for k in keys}


def triad_readings(keys):
    """Exact major/minor triads, including inversions, no omitted/extra notes."""
    if not keys:
        return []
    pitches = pitch_set(keys)
    return [{'root_pc':r, 'mode':m, 'bass_interval':(min(keys)-r)%12}
            for r in sorted(pitches) for m,t in (('major',4),('minor',3))
            if pitches == collection(r,(0,t,7))]


def third_geometry(x,y):
    """Root/mode geometry usable for observed triads or candidate centers.

    Canonical triad classes of centers are theoretical, not sounding notes.
    """
    delta=(y['root_pc']-x['root_pc'])%12
    if delta not in (3,4,8,9):return None
    a=collection(x['root_pc'],(0,4 if x['mode']=='major' else 3,7))
    b=collection(y['root_pc'],(0,4 if y['mode']=='major' else 3,7))
    shared=sorted(a&b)
    return {'root_displacement_pc':delta,'common_pitch_classes':shared,
            'left_only_pitch_classes':sorted(a-b),'right_only_pitch_classes':sorted(b-a),
            'collection_relation':('chromatic_mediant_compatible' if x['mode']==y['mode'] and len(shared)==1
                else 'double_chromatic_mediant_compatible' if not shared
                else 'two_common_tones' if len(shared)==2 else 'third_related_other')}


def third_relation(left, right):
    """Collection relationship; common classes are not held voices."""
    for x in triad_readings(left):
        for y in triad_readings(right):
            geometry=third_geometry(x,y)
            if geometry:
                yield {'left_triad':x,'right_triad':y,**geometry}


def literal_third_relations(frames):
    """Compare actual contiguous exact triads, including inversions.

    No voice assignment from common pitch classes. Singleton line movements
    and retained event identities are separate evidence.
    """
    for a,b in zip(frames,frames[1:]):
        if a['span'][1]!=b['span'][0]:continue
        for rel in third_relation(a['keys'],b['keys']):
            x,y=a.get('lines'),b.get('lines')
            yield dict(rel,span_ticks=[a['span'][0],b['span'][1]],
                boundary_tick=b['span'][0],
                left={'span_ticks':a['span'],'keys':a['keys'],'note_ids':a['ids']},
                right={'span_ticks':b['span'],'keys':b['keys'],'note_ids':b['ids']},
                retained_note_ids=sorted(set(a['ids'])&set(b['ids'])),
                source_line_motion_semitones={k:y[k]-x[k] for k in x.keys()&y.keys()} if x is not None and y is not None else None,
                region_change='not_established')

def variant_roles(keys, tonic):
    """Compare exact tertian chords from the four named collections.

    The same scale-degree primitive serves ordinary diatonic and variant
    readings. The raised degrees are observations, not inferred spellings.
    """
    return {mode:[dict(role,bass_interval=(min(keys)-role['root_pc'])%12)
                  for role in diatonic_roles(keys,tonic,mode)]
            for mode in ('major',)+MINOR_MODES}


def tonic_anchor(a):
    """Root-position exact triad; a held foreign note can weaken the reading."""
    return [r for r in triad_readings(a['keys']) if r['bass_interval']==0]


def anchor_arrivals(anchors, gaps):
    arrivals={}
    for i,(a,b) in enumerate(zip(anchors,anchors[1:])):
        if not gaps[i]: continue
        for root,quality in dominant_roots(a['keys']):
            if min(a['keys'])%12!=root: continue
            for r in tonic_anchor(b):
                if r['root_pc']!=(root+5)%12: continue
                arrivals.setdefault(i+1,[]).append({'source_index':i,'destination_index':i+1,
                    'tonic_pc':r['root_pc'],'mode':r['mode'],'dominant_quality':quality,
                    'coattack_active_agreement':(pitch_set(a['keys'])==pitch_set(a['active_keys'])
                                                  and pitch_set(b['keys'])==pitch_set(b['active_keys'])),
                    'intervening_attack_groups':b['attack_group_index']-a['attack_group_index']-1})
    return arrivals


def relative_degrees(keys, tonic):
    relative=pitch_set(keys)
    return {name:(tonic+offset)%12 in relative for name,offset in
            (('lowered_sixth',8),('raised_sixth',9),('lowered_seventh',10),('raised_seventh',11))}


def _scope(anchors,start,end):
    return {'anchor_indices':list(range(start,end+1)),
            'span_ticks':[anchors[start]['tick'],anchors[end]['tick']],
            'anchors':[{k:a[k] for k in ('tick','attack_group_index','keys','active_keys',
                                          'note_ids','held_note_ids','root_pc')}
                       for a in anchors[start:end+1]]}


def tonal_mode_relations(anchors, ticks_per_quarter, max_gap_quarters=4):
    """Bounded brackets of matching tonic-shaped anchors and third relations.

    At least one bracket endpoint must be an actual V->tonic shape; a repeated
    tonic-shaped chord alone is insufficient. Other arrivals within the bracket
    are retained. Coattack and active-key readings remain distinct.
    """
    if ticks_per_quarter<=0 or max_gap_quarters<=0:
        raise ValueError('Positive PPQ and gap horizon required')
    if len(anchors)>MAX_ANCHORS:
        return {'status':'blocked_anchor_budget','anchor_count':len(anchors),'relations':[]}
    gaps=[0<b['tick']-a['tick']<=max_gap_quarters*ticks_per_quarter for a,b in zip(anchors,anchors[1:])]
    arrivals=anchor_arrivals(anchors,gaps)
    brackets_by_edge=defaultdict(list); recent={}; relations=[]
    for j,a in enumerate(anchors):
        if j and not gaps[j-1]: recent.clear()
        for role in tonic_anchor(a):
            key=(role['root_pc'],role['mode']); i=recent.get(key); recent[key]=j
            if i is None or not 2<=j-i<=MAX_BRACKET_EDGES: continue
            support=[r for k in (i,j) for r in arrivals.get(k,[]) if (r['tonic_pc'],r['mode'])==key]
            if not support: continue
            tonic,mode=key
            rows=[]
            for k in range(i,j+1):
                f=anchors[k]; roles=variant_roles(f['keys'],tonic)
                active_roles=variant_roles(f['active_keys'],tonic)
                minor_roles={m:roles[m] for m in MINOR_MODES if roles[m]}
                rows.append({'anchor_index':k,'coattack_roles':roles,'active_roles':active_roles,
                    'coattack_relative_degrees':relative_degrees(f['keys'],tonic),
                    'active_relative_degrees':relative_degrees(f['active_keys'],tonic),
                    'parallel_minor_role_without_major_role':bool(minor_roles and not roles['major']),
                    'dominant_candidates':[{'root_pc':r,'quality':q,'expected_target_pc':(r+5)%12}
                                           for r,q in dominant_roots(f['keys'])],
                    'coattack_active_agreement':pitch_set(f['keys'])==pitch_set(f['active_keys'])})
            borrowed=[r['anchor_index'] for r in rows[1:-1] if r['parallel_minor_role_without_major_role']]
            other=[r for k in range(i+1,j) for r in arrivals.get(k,[]) if (r['tonic_pc'],r['mode'])!=key]
            bracket={'tonic_pc':tonic,'mode':mode,'start_index':i,'end_index':j,
                     'endpoint_arrival_support':support,'competing_local_arrivals':other}
            for edge_index in range(i,j):
                brackets_by_edge[edge_index].append(bracket)
            if mode=='minor' or borrowed:
                start=min([i]+[r['source_index'] for r in support]);
                relations.append({'family':'minor_variant_context' if mode=='minor' else 'parallel_minor_context',
                    'relation':'tonal_bracket_candidate',**bracket,**_scope(anchors,start,j),
                    'role_rows':rows,'borrowed_role_indices':borrowed if mode=='major' else [],
                    'variant_usage':'collection_compatibility_only',
                    'degree_reference':'lowered/raised relative to minor sixth/seventh variants',
                    'global_mode_and_center':'not_established'})
    for i,(a,b) in enumerate(zip(anchors,anchors[1:])):
        if not gaps[i]: continue
        for relation in third_relation(a['keys'],b['keys']):
            matching=brackets_by_edge[i]
            local=[r for k in (i,i+1) for r in arrivals.get(k,[])]
            # A third relation alone is not a tonal-region relation; preserve
            # it even without context, but make the weaker scope explicit.
            start=min([i]+[r['source_index'] for r in local]+[r['start_index'] for r in matching]
                      +[s['source_index'] for r in matching for s in r['endpoint_arrival_support']])
            end=max([i+1]+[r['end_index'] for r in matching])
            relations.append({'family':'third_related_sonorities','relation':'third_related_triad_candidate',
                **relation,**_scope(anchors,start,end),'edge_indices':[i,i+1],
                'containing_tonic_brackets':matching,'local_arrival_support':local,
                'active_collection_agreement':(pitch_set(a['keys'])==pitch_set(a['active_keys']) and
                                               pitch_set(b['keys'])==pitch_set(b['active_keys'])),
                'intervening_attack_groups':b['attack_group_index']-a['attack_group_index']-1,
                'region_change':'not_established'})
    return {'status':'observed','anchor_count':len(anchors),'max_gap_quarters':max_gap_quarters,
            'max_bracket_edges':MAX_BRACKET_EDGES,'relations':relations}
