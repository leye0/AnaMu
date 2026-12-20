"""Root-position fifth chains and parallel sonority displacements."""
from .tonal_relations import collection, dominant_relation


def rooted_shape(keys):
    """Exact pitch-class template at the lowest key; not inferred function."""
    root = min(keys)%12
    pcs = {k%12 for k in keys}
    templates = [('major', (0,4,7)), ('minor', (0,3,7)),
                 ('diminished', (0,3,6)), ('dominant_seventh', (0,4,7,10)),
                 ('minor_seventh', (0,3,7,10)), ('major_seventh', (0,4,7,11)),
                 ('half_diminished_seventh', (0,3,6,10)), ('major_without_fifth', (0,4)),
                 ('minor_without_fifth', (0,3)), ('dominant_seventh_without_fifth', (0,4,10))]
    for name, intervals in templates:
        if pcs == collection(root, intervals):
            return root, name
    return None


def collapse_shapes(frames):
    """Merge contiguous equal shapes, preserving all original frames."""
    groups = []
    for frame in frames:
        shape = rooted_shape(frame['keys'])
        if (shape is not None and groups and groups[-1]['shape']==shape
                and groups[-1]['frames'][-1]['span'][1]==frame['span'][0]):
            groups[-1]['frames'].append(frame)
        else:
            groups.append({'shape':shape,'frames':[frame]})
    return groups


def uniform_line_shift(before, after):
    a,b = before.get('lines'), after.get('lines')
    if not a or not b or a.keys()!=b.keys():
        return None
    shifts = {b[line]-a[line] for line in a}
    return next(iter(shifts)) if len(shifts)==1 and next(iter(shifts)) else None


def evidence(group):
    root,shape = group['shape']
    frames = group['frames']
    return {'root_pc':root,'shape':shape,'span_ticks':[frames[0]['span'][0],frames[-1]['span'][1]],
            'frames':[{'span_ticks':f['span'],'keys':f['keys'],'note_ids':f['ids']} for f in frames]}


def harmonic_sequence_candidates(frames):
    """Maximal contiguous chains of fifth motion or parallel line shifts.

    Two edges are needed to show a chain. A fifth-chain may contain a single
    dominant arrival, several, or none. Parallel displacements do not prove
    that a sonority lacks tonal function. Root-position support is required.
    """
    groups = collapse_shapes(frames)
    for kind in ('descending_fifth','parallel_same_shape'):
        start = None
        shifts = []
        for i in range(len(groups)):
            shift = None
            if i+1 < len(groups):
                a,b = groups[i:i+2]
                left,right = a['frames'][-1],b['frames'][0]
                if a['shape'] and b['shape'] and left['span'][1]==right['span'][0]:
                    if kind=='descending_fifth' and (b['shape'][0]-a['shape'][0])%12==5:
                        shift = 5
                    elif kind=='parallel_same_shape' and a['shape'][1]==b['shape'][1]:
                        shift = uniform_line_shift(left,right)
            if shift is not None:
                if start is None:
                    start = i
                shifts.append(shift)
                continue
            if start is not None and len(shifts)>=2:
                selected = groups[start:i+1]
                edge_evidence = []
                for a,b in zip(selected,selected[1:]):
                    x,y = a['frames'][-1],b['frames'][0]
                    edge_evidence.append({'from_tick':x['span'][0],'to_tick':y['span'][0],
                                          'dominant_arrival_candidates':[r for r in dominant_relation(x,y) if r['arrival_modes']],
                                          'uniform_line_shift_semitones':uniform_line_shift(x,y)})
                yield {'relation':kind+'_chain_candidate','span_ticks':[selected[0]['frames'][0]['span'][0],selected[-1]['frames'][-1]['span'][1]],
                       'root_pcs':[g['shape'][0] for g in selected], 'shifts':shifts,
                       'shift_basis':'root_pitch_class_mod_12' if kind=='descending_fifth' else 'literal_line_semitones',
                       'constant_shift':len(set(shifts))==1,'groups':[evidence(g) for g in selected],
                       'edges':edge_evidence,'harmonic_function_and_modulation':'not_established'}
            start,shifts = None,[]
