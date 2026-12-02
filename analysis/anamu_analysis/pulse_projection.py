"""Conditional reference continuation and two-measure timeline alternatives."""
from collections import defaultdict


def layer_profiles(region):
    """Track/channel profiles; never infer a metronome or an instrument."""
    keys = sorted({(n['track'], n['channel']) for _, ns in region for n in ns})
    profiles = {key: [] for key in keys}
    for span, ns in region:
        start = span['span_ticks'][0]
        groups = defaultdict(list)
        for n in ns:
            groups[(n['track'], n['channel'])].append(n)
        for key in keys:
            events = sorted(groups[key], key=lambda n: (n['onset_tick'], n['midi_key'], n['velocity'], n['id']))
            profiles[key].append((tuple((n['onset_tick']-start, n['midi_key'], n['velocity']) for n in events),
                                  [n['id'] for n in events]))
    return profiles


def measure_runs(patterns):
    i = 0
    while i < len(patterns):
        j = i+1
        while j < len(patterns) and patterns[j] == patterns[i]:
            j += 1
        yield i, j, patterns[i]
        i = j


def reference_gaps(region, profiles):
    """Project an already repeated profile across a bounded observed absence.

    Only history before the gap supports the projection. An independently
    invariant layer is evidence of continuing encoded activity, not of a
    listener maintaining an internal beat. A return is separately observed.
    """
    for key, entries in profiles.items():
        patterns = [p for p, _ in entries]
        history = defaultdict(list)
        for i,j,p in measure_runs(patterns):
            if p:
                history[p].extend(range(i,j))
                continue
            if i == 0 or j-i < 1 or not patterns[i-1]:
                continue
            previous = patterns[i-1]
            refs = history[previous]
            if len(refs) < 2:
                continue
            stable = []
            for other, es in profiles.items():
                if other == key:
                    continue
                q = es[i-1][0]
                if q and all(es[k][0] == q for k in range(i,j)):
                    stable.append({'source_layer':list(other), 'reference_note_ids':es[i-1][1],
                                   'gap_note_ids':[eid for k in range(i,j) for eid in es[k][1]]})
            start = region[i][0]['span_ticks'][0]
            end = region[j-1][0]['span_ticks'][1]
            predicted = [{'tick':region[k][0]['span_ticks'][0]+t, 'key':pitch, 'velocity':v}
                         for k in range(i,j) for t,pitch,v in previous]
            returned = None if j==len(region) else patterns[j]==previous
            yield {'kind':'reference_layer_gap', 'source_layer':list(key), 'span_ticks':[start,end],
                   'reference_measure_starts':[region[k][0]['span_ticks'][0] for k in refs],
                   'reference_note_ids':[eid for k in refs for eid in entries[k][1]],
                   'projected_unobserved_events':predicted, 'invariant_other_layers':stable,
                   'same_profile_at_next_measure':returned,
                   'next_measure_note_ids':entries[j][1] if j<len(region) else [],
                   'right_censored_by_region_end':j==len(region)}


def reference_changes(region, profiles):
    """Adjacent stable profiles with a fixed accompanying layer."""
    for key, entries in profiles.items():
        runs = list(measure_runs([p for p,_ in entries]))
        for (a,b,x),(c,d,y) in zip(runs,runs[1:]):
            if not x or not y or min(b-a,d-c)<2:
                continue
            stable = [list(other) for other,es in profiles.items() if other!=key and es[a][0]
                      and all(es[k][0]==es[a][0] for k in range(a,d))]
            if not stable:
                continue
            xp,yp = [t for t,_,_ in x],[t for t,_,_ in y]
            if xp==yp:
                continue
            offsets = [v-u for u,v in zip(xp,yp)] if len(xp)==len(yp) else []
            shift = offsets[0] if offsets and len(set(offsets))==1 else None
            yield {'kind':'reference_layer_change','source_layer':list(key),
                   'span_ticks':[region[a][0]['span_ticks'][0],region[d-1][0]['span_ticks'][1]],
                   'boundary_tick':region[c][0]['span_ticks'][0],
                   'before_relative_dates':xp,'after_relative_dates':yp,'uniform_shift_ticks':shift,
                   'invariant_other_layers':stable,
                   'before_note_ids':[eid for k in range(a,b) for eid in entries[k][1]],
                   'after_note_ids':[eid for k in range(c,d) for eid in entries[k][1]]}


def two_measure_timelines(region, profiles):
    """All maximal alternating two-bar runs, both possible pair origins.

    A two-bar pattern is not a genre, and its start is not an inferred
    phrase boundary. Equal attack dates alone are the periodic invariant.
    """
    for key, entries in profiles.items():
        dates = [tuple(t for t,_,_ in p) for p,_ in entries]
        for i in range(len(dates)-5):
            x,y = dates[i:i+2]
            if not x or not y or x==y or (i>=2 and dates[i-2:i]==[x,y]):
                continue
            j = i+2
            while j+1<len(dates) and dates[j:j+2]==[x,y]:
                j += 2
            if j-i<6:
                continue
            stable = [list(other) for other,es in profiles.items() if other!=key and es[i][0]
                      and all(es[k][0]==es[i][0] for k in range(i,j))]
            yield {'kind':'two_measure_timeline','source_layer':list(key),
                   'span_ticks':[region[i][0]['span_ticks'][0],region[j-1][0]['span_ticks'][1]],
                   'pair_start_ticks':[region[k][0]['span_ticks'][0] for k in range(i,j,2)],
                   'relative_dates_by_measure':[list(x),list(y)],'attack_counts':[len(x),len(y)],
                   'invariant_other_layers':stable,
                   'note_ids_by_pair':[[eid for k in (m,m+1) for eid in entries[k][1]] for m in range(i,j,2)]}


def projection_observations(features):
    from .percussion_relations import measure_grid
    from .structural_rhythm import measure_sequences
    for region in measure_sequences(measure_grid(features),features['notes']):
        profiles = layer_profiles(region)
        yield from reference_changes(region,profiles)
        yield from reference_gaps(region,profiles)
        yield from two_measure_timelines(region,profiles)
