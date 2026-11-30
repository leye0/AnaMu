"""Independent changes of aligned source-layer attack profiles."""
from collections import defaultdict
from itertools import combinations
from .tonal_relations import dominant_roots, tonic_modes


def changed_coordinates(a, b):
    return {key for key in a.keys() | b.keys() if a.get(key, ()) != b.get(key, ())}


def profile_key(profiles):
    return tuple(sorted((key, value) for key, value in profiles.items() if value))


def independent_contrasts(passages):
    """Find four observed combinations of two disjoint, nonempty changes.

    Passages have an explicitly aligned span/layer coordinate system. The
    fourth realization must exactly equal the combination of both changes.
    No perceptual independence or thematic function is asserted.
    """
    index = defaultdict(list)
    for i, passage in enumerate(passages):
        index[profile_key(passage)].append(i)
    for i, base in enumerate(passages):
        differences = {j: changed_coordinates(base, other)
                       for j, other in enumerate(passages) if j > i}
        for j,k in combinations(differences,2):
            a,b = differences[j],differences[k]
            if not a or not b or a & b:
                continue
            # Require an observed common full span, not just a shared empty cell.
            touched_spans = {key[0] for key in a | b}
            common_spans = sorted({key[0] for key,v in base.items() if v} - touched_spans)
            if not common_spans:
                continue
            combined = dict(base)
            for key in a:
                combined[key] = passages[j].get(key, ())
            for key in b:
                combined[key] = passages[k].get(key, ())
            for l in index.get(profile_key(combined), ()):
                if l <= i or l in (j,k):
                    continue
                yield {'relation':'independent_profile_contrasts_candidate',
                       'passage_indices':[i,j,k,l],
                       'axis_coordinates':[sorted(a),sorted(b)],
                       'common_span_indices':common_spans}


def terminal_collection_arrivals(before, after):
    """Compare a distributed attack collection to the next initial attack group.

    Profiles are (relative tick, track, channel, key). This is not a vertical
    dominant chord or a cadence: the preparation may be arpeggiated.
    """
    pre_initial = [p[3] for p in before if p[0] == 0]
    arrival = [p[3] for p in after if p[0] == 0]
    if not pre_initial or not arrival:
        return []
    keys = [p[3] for p in before]
    result = []
    for root, quality in dominant_roots(keys):
        if quality != 'seventh' or min(pre_initial)%12 != root:
            continue
        target = (root+5)%12
        modes = tonic_modes(arrival,target,min(arrival))
        if modes:
            result.append({'relation':'distributed_dominant_collection_to_initial_target_candidate',
                           'dominant_root_pc':root,'target_pc':target,'target_modes':modes,
                           'preparation_attack_pitch_classes':sorted({k%12 for k in keys}),
                           'arrival_initial_attack_pitch_classes':sorted({k%12 for k in arrival})})
    return result
