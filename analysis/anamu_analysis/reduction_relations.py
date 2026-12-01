"""Explicit local elaborations and larger harmonic return candidates.

No events are removed from the source; a reduction is a relation between
observed anchors and an intervening realization, not a structural verdict.
"""
from .voice_leading import motion, pitch_classes, step, six_four_relations
from .tonal_relations import collection, dominant_relation


def line_elaborations(previous, current, following):
    """Classify the middle pitch in explicitly corresponding source lines."""
    a,b,c = (f.get('lines') for f in (previous,current,following))
    ids = [f.get('line_note_ids') for f in (previous,current,following)]
    if not a or not b or not c or not all(ids) or a.keys()!=b.keys() or b.keys()!=c.keys():
        return []
    up,down = motion(a,b),motion(b,c)
    relations = []
    for line in sorted(a):
        x,y = up[line],down[line]
        if x==y==0:
            kind = 'stable_pitch'
        elif step(x) and y==-x:
            kind = 'neighbor_elaboration_candidate'
        elif step(x) and step(y) and x*y>0:
            kind = 'passing_elaboration_candidate'
        else:
            kind = 'retained_motion'
        relations.append({'line':line,'relation':kind,'pitches':[a[line],b[line],c[line]],
                          'moves_semitones':[x,y], 'note_ids':[f[line] for f in ids]})
    return relations


def local_reductions(frames):
    """Propose local edges only when the outer pitch collection returns.

    All other line motions are retained rather than treated as embellishments.
    The same collection in two inversions is not an exact voicing return.
    """
    for i in range(1,len(frames)-1):
        a,b,c = frames[i-1:i+2]
        if a['span'][1]!=b['span'][0] or b['span'][1]!=c['span'][0]:
            continue
        relations = line_elaborations(a,b,c)
        if not relations:
            continue
        outer = pitch_classes(a['lines'])
        if outer!=pitch_classes(c['lines']) or outer==pitch_classes(b['lines']):
            continue
        elaborations = [r for r in relations if r['relation'] in
                        ('neighbor_elaboration_candidate','passing_elaboration_candidate')]
        if not elaborations:
            continue
        basses = [line for line in b['lines'] if b['lines'][line]==min(b['lines'].values())]
        six_four = six_four_relations(a['lines'],b['lines'],c['lines'],basses[0],
                                     frames[i+2].get('lines') if i+2<len(frames) else None) if len(basses)==1 else []
        arrivals = [r for r in dominant_relation(b,c) if r['arrival_modes']]
        complete = all(r['relation']!='retained_motion' for r in relations)
        yield {'relation':'local_collection_return_reduction_candidate',
               'frame_indices':[i-1,i,i+1], 'span_ticks':[a['span'][0],c['span'][1]],
               'outer_pitch_classes':sorted(outer), 'inner_pitch_classes':sorted(pitch_classes(b['lines'])),
               'exact_outer_voicing_return':a['lines']==c['lines'],
               'line_relations':relations,
               'all_lines_explained_by_stability_or_stepwise_elaboration':complete,
               'middle_to_following_dominant_arrivals':arrivals,
               'middle_six_four_candidates':six_four,
               'reduction_scope':('retain_functional_arrival' if arrivals else
                                  'complete_stepwise_line_description' if complete else 'partial_line_description'),
               'anchor_note_ids':[a['ids'],c['ids']], 'interior_note_ids':b['ids']}


def harmonic_return_spans(frames, local):
    """Relate local edges to a later observed V7-target return.

    The search begins after the previous supported seventh arrival (including
    its arrival frame). Retain all matching earlier root-position triads.
    A contained local edge is not proof of a single prolongational reading.
    """
    start = 0
    for i,(before,after) in enumerate(zip(frames,frames[1:])):
        for rel in dominant_relation(before,after):
            if rel['quality']!='seventh' or not rel['arrival_modes']:
                continue
            root = rel['expected_target_pc']
            for mode in rel['arrival_modes']:
                triad = collection(root,(0,4 if mode=='major' else 3,7))
                if {k%12 for k in after['keys']}!=triad:
                    continue
                anchors = [j for j in range(start,i) if min(frames[j]['keys'])%12==root
                           and {k%12 for k in frames[j]['keys']}==triad]
                if not anchors:
                    continue
                first = anchors[0]
                yield {'relation':'harmonic_return_with_local_reduction_context',
                       'target_pc':root,'target_mode':mode,'prior_anchor_indices':anchors,
                       'dominant_index':i,'arrival_index':i+1,
                       'span_ticks':[frames[first]['span'][0],after['span'][1]],
                       'contained_local_reductions':[r for r in local if first<=r['frame_indices'][0]
                                                     and r['frame_indices'][-1]<=i+1],
                       'frame_evidence':[{'index':j,'span_ticks':frames[j]['span'],
                                          'keys':frames[j]['keys'],'note_ids':frames[j]['ids']}
                                         for j in range(first,i+2)],
                       'dominant_tendency_evidence':rel['tendency_motion'],
                       'global_prolongation':'not_established'}
            start = i+1
