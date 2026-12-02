"""Directed dominant paths and alternative arrivals on observed harmonic frames.

Independent of MIDI and creative search; pitch-class readings are conditional.
"""
from .tonal_relations import collection, dominant_roots, tonic_modes, tendency_motion
from .tonal_context import diatonic_roles


def pcs(frame):
    return {k % 12 for k in frame['keys']}


def linked_anchors(frames):
    """Retain attacks and skip only literal release tails (strict event subsets).

    A short gap permits comparison, not a claim of acoustic continuity.
    Each item identifies the original frame and its trailing release-only frames.
    """
    groups = []
    for i, frame in enumerate(frames):
        if (i and frame['span'][0] == frames[i-1]['span'][1]
                and set(frame['ids']) < set(frames[i-1]['ids'])):
            groups[-1].append(i)
        else:
            groups.append([i])
    return groups


def gap_between(frames, left, right):
    a, b = frames[left[0]], frames[right[0]]
    gap = b['span'][0] - frames[left[-1]]['span'][1]
    if 0 <= gap <= min(a['span'][1]-a['span'][0], b['span'][1]-b['span'][0]):
        return gap
    return None


def tonic_shapes(frame, target):
    """Root-position triadic or explicit seventh arrival, not a tonality."""
    keys = frame['keys']
    results = [{'mode': mode, 'shape': 'triad'}
               for mode in tonic_modes(keys, target, min(keys))]
    if min(keys)%12 == target:
        for mode, name, third, seventh in (
                ('major','major_seventh',4,11), ('minor','minor_seventh',3,10),
                ('minor','minor_major_seventh',3,11)):
            if pcs(frame) == collection(target,(0,third,7,seventh)):
                results.append({'mode':mode, 'shape':name})
    return results


def rooted_dominant(frame):
    return [(r,q) for r,q in dominant_roots(frame['keys']) if min(frame['keys'])%12 == r]


def deceptive_modes(frame, target):
    """Major vi or minor VI, including explicit seventh variants; bass required."""
    result = []
    for mode, root, third, seventh in (('major',(target+9)%12,3,10),
                                       ('minor',(target+8)%12,4,11)):
        if min(frame['keys'])%12 != root:
            continue
        for shape, intervals in (('triad',(0,third,7)),('seventh',(0,third,7,seventh))):
            if pcs(frame) == collection(root,intervals):
                result.append({'mode':mode,'arrival_root_pc':root,'shape':shape})
    return result


def edge(frames, groups, gaps, k, root, quality):
    a,b = [frames[groups[j][0]] for j in (k,k+1)]
    target = (root+5)%12
    return {'source_index':groups[k][0], 'destination_index':groups[k+1][0],
            'dominant_root_pc':root,'quality':quality,'expected_target_pc':target,
            'gap_ticks':gaps[k],'release_tail_indices':groups[k][1:],
            'tendency_motion':tendency_motion(a.get('lines'),b.get('lines'),root),
            'target_root_in_bass':min(b['keys'])%12==target,
            'target_tonic_shapes':tonic_shapes(b,target)}


def evidence(groups, start, end):
    return [i for group in groups[start:end+1] for i in group]


def directed_dominant_paths(frames):
    groups = linked_anchors(frames)
    anchors = [frames[g[0]] for g in groups]
    gaps = [gap_between(frames,a,b) for a,b in zip(groups,groups[1:])]
    ds = [rooted_dominant(f) for f in anchors]
    # Exact root-position dominant templates have a unique root here.
    start = None
    for k in range(len(anchors)):
        connects = (k+1 < len(anchors) and gaps[k] is not None and ds[k] and ds[k+1]
                    and ds[k][0][1] == ds[k+1][0][1] == 'seventh'
                    and (ds[k][0][0]+5)%12 == ds[k+1][0][0])
        if connects:
            if start is None: start = k
            continue
        if start is None: continue
        roots = [ds[j][0][0] for j in range(start,k+1)]
        edges = [edge(frames,groups,gaps,j,*ds[j][0]) for j in range(start,k)]
        destination = (roots[-1]+5)%12
        final = None
        end = k
        if k+1<len(anchors) and gaps[k] is not None:
            final = edge(frames,groups,gaps,k,*ds[k][0])
            end = k+1
        yield {'family':'dominant_chain','relation':'directed_dominant_chain_candidate',
               'dominant_roots_pc':roots,'dominant_qualities':[ds[j][0][1] for j in range(start,k+1)],
               'intermediate_edges':edges,'terminal_edge':final,'expected_final_tonic_pc':destination,
               'final_tonic_shapes':final['target_tonic_shapes'] if final else [],
               'evidence_indices':evidence(groups,start,end), 'modulation':'not_established'}
        start = None
    # Compare diverted arrivals with actual same-target tonic evidence in a local
    # window. No crossing gaps that fail the adjacency contract.
    for k in range(len(anchors)-1):
        if gaps[k] is None: continue
        a,b = anchors[k:k+2]
        for root,quality in dominant_roots(a['keys']):
            target=(root+5)%12
            variants=deceptive_modes(b,target)
            if not variants: continue
            e=edge(frames,groups,gaps,k,root,quality)
            support=[]
            for step,start_idx in ((-1,k-1),(1,k+2)):
                j=start_idx
                while 0<=j<len(anchors) and abs(j-k)<=5:
                    crossed=j if step<0 else j-1
                    if gaps[crossed] is None: break
                    shapes=tonic_shapes(anchors[j],target)
                    if shapes:
                        support.append({'frame_index':groups[j][0], 'shapes':shapes,
                                        'direction':'prior' if step<0 else 'later'})
                        break
                    if ds[j] and ds[j][0][1]=='seventh' and (ds[j][0][0]+5)%12 != target:
                        break
                    j+=step
            for variant in variants:
                matching=[s for s in support if any(v['mode']==variant['mode'] for v in s['shapes'])]
                if quality=='triad' and not (matching or (e['tendency_motion'] or {}).get('leading_tone_up')):
                    continue
                indices=set(evidence(groups,k,k+1))
                for s in support:
                    indices.update(range(min(s['frame_index'],groups[k][0]), max(s['frame_index'],groups[k+1][-1])+1))
                yield dict(variant,family='deceptive_arrival',relation='deceptive_arrival_candidate',
                           edge=e,reference_tonic_pc=target,local_tonic_support=support,
                           matching_mode_support=matching,evidence_indices=sorted(indices),
                           phrase_closure='not_established')
    # ii–V or ii–subV with an actual terminal arrival, including seventh tonic.
    for k in range(len(anchors)-2):
        if gaps[k] is None or gaps[k+1] is None: continue
        a,b,c=anchors[k:k+3]
        roots=rooted_dominant(b)
        # Exact altered shell attested in HR-213: root, third, #11, seventh.
        # It is kept as an altered reading, not promoted to a standard V7.
        rb=min(b['keys'])%12
        if pcs(b)==collection(rb,(0,4,6,10)):
            roots=roots+[(rb,'seventh_sharp_eleven_without_fifth')]
        for root,quality in roots:
            for kind,target in (('ordinary',(root+5)%12),('tritone_substitute',(root-1)%12)):
                terminal=tonic_shapes(c,target)
                if not terminal or (kind=='tritone_substitute' and quality=='triad'): continue
                # Check ii collections using the same diatonic-role primitive as tonal_context.
                for mode in ('major','natural_minor'):
                    for role in diatonic_roles(a['keys'],target,mode):
                        if role['degree']!=2 or min(a['keys'])%12!=role['root_pc']: continue
                        ordinary=(target+7)%12
                        yield {'family':'associated_ii','relation':'associated_ii_arrival_candidate',
                               'preparation_mode':mode,'preparation_role':role,'dominant_kind':kind,
                               'dominant_root_pc':root,'dominant_quality':quality,'target_tonic_pc':target,
                               'terminal_tonic_shapes':terminal,'gap_ticks':gaps[k:k+2],
                               'guide_pitch_classes':sorted(pcs(b) & collection(root,(4,10)) & collection(ordinary,(4,10))),
                               'guide_motion':tendency_motion(b.get('lines'),c.get('lines'),ordinary),
                               'evidence_indices':evidence(groups,k,k+2),'phrase_closure':'not_established'}
