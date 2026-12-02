"""Reusable scale membership, common-chord and tritone substitution relations."""
from __future__ import annotations

from .chromatic_relations import directed_lines, pcs
from .tonal_relations import collection, contextual_relations, dominant_roots, tonic_modes


SCALES = {'major': (0, 2, 4, 5, 7, 9, 11),
          'natural_minor': (0, 2, 3, 5, 7, 8, 10)}

# Keep the original two-mode search space for phrase/sequence consumers.
TONAL_SCALE_VARIANTS = {**SCALES, 'harmonic_minor': (0, 2, 3, 5, 7, 8, 11),
                        'melodic_minor': (0, 2, 3, 5, 7, 9, 11)}


def diatonic_roles(keys, tonic, mode):
    """Exact diatonic triads and seventh chords, independent of inversion."""
    return diatonic_roles_for_scale(keys, tonic, TONAL_SCALE_VARIANTS[mode])


def diatonic_roles_for_scale(keys, tonic, intervals, allow_omitted_fifth=False):
    """Tertian roles, optionally including seventh chords missing only the fifth."""
    if len(intervals) != 7 or len(set(intervals)) != 7:
        raise ValueError('Seven distinct scale degrees required')
    scale = [(tonic + offset) % 12 for offset in intervals]
    pitches = {k % 12 for k in keys}
    roles = []
    for i, root in enumerate(scale):
        for size in (3, 4):
            chord = {scale[(i+2*j)%7] for j in range(size)}
            omitted = scale[(i+4)%7]
            missing_fifth = allow_omitted_fifth and size==4 and pitches==chord-{omitted}
            if chord == pitches or missing_fifth:
                roles.append({'degree': i+1, 'root_pc': root, 'chord_size': size,
                              'intervals': sorted((p-root)%12 for p in chord)})
                if missing_fifth:
                    roles[-1]['omitted_fifth_pc'] = omitted
    return roles


def tritone_substitution(before, after, reference_pc=None):
    """Compare a dominant seventh with the ordinary dominant of a target.

    This is a structural substitution candidate, not a jazz/style assertion.
    """
    result = []
    for root, quality in dominant_roots(before['keys']):
        if quality != 'seventh' or pcs(before) != collection(root, (0,4,7,10)):
            continue
        target = (root-1)%12
        if reference_pc is not None and reference_pc != target:
            continue
        if min(before['keys'])%12 != root or min(after['keys'])-min(before['keys']) != -1:
            continue
        modes = tonic_modes(after['keys'], target, min(after['keys']))
        if not modes:
            continue
        ordinary = (target+7)%12
        shared = collection(root,(4,10)) & collection(ordinary,(4,10))
        rising = directed_lines(before,after,(target-1)%12,1)
        falling = None if rising is None else (directed_lines(before,after,(target+5)%12,-1) + directed_lines(before,after,(target+5)%12,-2))
        result.append({'relation':'tritone_substitution_candidate','substitute_root_pc':root,
                       'ordinary_dominant_root_pc':ordinary,'target_pc':target,'arrival_modes':modes,
                       'shared_guide_pitch_classes':sorted(shared),
                       'full_pitch_class_intersection':sorted(pcs(before)&collection(ordinary,(0,4,7,10))),
                       'bass_motion_semitones':-1,'leading_tone_up_lines':rising,
                       'seventh_down_lines':sorted(falling) if falling is not None else None,
                       'support':'bass_and_guide_resolution' if rising and falling else 'bass_and_target_only'})
    return result


def tonal_context_relations(frames):
    """Locate modal borrowing and pivot candidates between actual arrivals."""
    relations = list(contextual_relations(frames))
    arrivals = {r['edge_index']:r for r in relations if r['quality']=='seventh' and r['arrival_modes']}
    for i, frame in enumerate(frames):
        before = [j for j in arrivals if j+1 < i]
        after = [j for j in arrivals if j > i]
        if i+1 < len(frames):
            ref = arrivals[max(before)]['expected_target_pc'] if before else None
            for rel in tritone_substitution(frame,frames[i+1],ref):
                yield dict(rel, frame_index=i, evidence_indices=sorted({i,i+1}|({max(before),max(before)+1} if before else set())))
        if not (before and after):
            continue
        a,b=max(before),min(after)
        prior,following=arrivals[a],arrivals[b]
        tonic=prior['expected_target_pc']
        if (tonic != following['expected_target_pc'] or 'major' not in prior['arrival_modes']
                or 'major' not in following['arrival_modes']):
            continue
        borrowed=diatonic_roles(frame['keys'],tonic,'natural_minor')
        if borrowed and not diatonic_roles(frame['keys'],tonic,'major'):
            yield {'relation':'parallel_minor_borrowing_candidate','frame_index':i,'target_pc':tonic,
                   'borrowed_roles':borrowed,'outside_major_pitch_classes':sorted(pcs(frame)-collection(tonic,SCALES['major'])),
                   'evidence_indices':sorted({a,a+1,i,b,b+1})}
    seen_transitions = set()
    for r in relations:
        if r['relation'] != 'new_region_supported_candidate':
            continue
        old_edge, new_edge = r['reference_arrival_edge'],r['edge_index']
        transition = (old_edge, r['expected_target_pc'])
        if old_edge not in arrivals or transition in seen_transitions:
            continue
        seen_transitions.add(transition)
        old=arrivals[old_edge]
        for i in range(old_edge+1,new_edge):
            for old_mode in old['arrival_modes']:
                for new_mode in r['arrival_modes']:
                    modes=[m if m=='major' else 'natural_minor' for m in (old_mode,new_mode)]
                    roles1=diatonic_roles(frames[i]['keys'],old['expected_target_pc'],modes[0])
                    roles2=diatonic_roles(frames[i]['keys'],r['expected_target_pc'],modes[1])
                    if roles1 and roles2:
                        later=r['later_reference_or_target_arrivals'][0]['edge_index']
                        yield {'relation':'diatonic_pivot_candidate','frame_index':i,
                               'old_center_pc':old['expected_target_pc'],'target_pc':r['expected_target_pc'],
                               'old_mode':old_mode,'new_mode':new_mode,'old_roles':roles1,'new_roles':roles2,
                               'evidence_indices':sorted({old_edge,old_edge+1,i,new_edge,new_edge+1,later,later+1})}
