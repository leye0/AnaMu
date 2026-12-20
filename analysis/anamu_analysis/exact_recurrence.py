"""Complete maximal-pair recurrence on encoded source attack groups."""
from bisect import bisect_left
from collections import Counter, defaultdict


def maximal_recurrences(notes, allow_transposition=False, min_groups=3,
                        max_pair_checks=2_000_000, max_pairs=20_000):
    """Every equal contiguous window lies in one maximal aligned pair.

    Attack equality and attack+gate equality have independent maximal extents.
    Pitch offsets are constant, relative onset dates literal, and internal rests
    are retained. No bound on motif length; pair budgets are explicit.
    """
    if min_groups < 2 or min(max_pair_checks, max_pairs) <= 0:
        raise ValueError('invalid recurrence bounds')
    scope = dict(min_groups=min_groups, max_pair_checks=max_pair_checks,
                 max_pairs=max_pairs, allow_transposition=allow_transposition)
    if any(n['release_tick'] is None or n['release_tick'] < n['onset_tick'] for n in notes):
        return dict(scope, status='blocked', reason='invalid_key_interval')
    if len({n['id'] for n in notes}) != len(notes):
        return dict(scope, status='blocked', reason='duplicate_event_identity')
    by_tick = defaultdict(list)
    for note in notes:
        by_tick[note['onset_tick']].append(note)
    ticks = sorted(by_tick)
    n = len(ticks)
    checks = n*(n-1)//2
    scope.update(attack_group_count=n, note_count=len(notes), pair_checks_required=checks)
    if checks > max_pair_checks:
        return dict(scope, status='blocked', reason='pair_check_budget')
    groups, shapes, gates, roots = [], [], [], []
    for tick in ticks:
        ns = sorted(by_tick[tick], key=lambda x:(x['midi_key'], x['release_tick'], x['id']))
        root = ns[0]['midi_key'] if allow_transposition else 0
        roots.append(root)
        shapes.append(tuple(x['midi_key']-root for x in ns))
        gates.append(tuple(x['release_tick']-tick for x in ns))
        groups.append(dict(tick=tick, note_ids=[x['id'] for x in ns],
                           last_release_tick=max(x['release_tick'] for x in ns)))
    dt = [b-a for a,b in zip(ticks,ticks[1:])]
    dp = [b-a for a,b in zip(roots,roots[1:])]
    histogram = [Counter() for _ in ticks]
    next_a = next_g = next_r = [0]*(n+1)
    pairs = []
    for i in range(n-1, -1, -1):
        a, g, r = [0]*(n+1), [0]*(n+1), [0]*(n+1)
        for j in range(i+1,n):
            time_next = j+1<n and dt[i]==dt[j]
            r[j] = 1+(next_r[j+1] if time_next else 0)
            if r[j]>=min_groups:
                histogram[i][r[j]] += 1
                histogram[j][r[j]] += 1
            if shapes[i]!=shapes[j]:
                continue
            extend = time_next and dp[i]==dp[j]
            a[j] = 1+(next_a[j+1] if extend else 0)
            if gates[i]==gates[j]:
                g[j] = 1+(next_g[j+1] if extend else 0)
            left = i>0 and shapes[i-1]==shapes[j-1] and dt[i-1]==dt[j-1] and dp[i-1]==dp[j-1]
            left_gate = left and gates[i-1]==gates[j-1]
            for basis, length, left_match in (('attacks',a[j],left),('attacks_and_gates',g[j],left_gate)):
                if length<min_groups or left_match:
                    continue
                if len(pairs)>=max_pairs:
                    return dict(scope,status='blocked',reason='maximal_pair_budget',pairs_found_at_least=len(pairs)+1)
                pairs.append(dict(basis=basis, reference_start=i, response_start=j,
                                  group_count=length, pitch_offset_semitones=roots[j]-roots[i],
                                  event_disjoint=i+length<=j,
                                  longest_disjoint_subwindow_groups=min(length,j-i),
                                  all_gates_match=g[j]>=length))
        next_a,next_g,next_r=a,g,r
    # Suffix counts of all rhythm-only comparisons, including those with
    # different pitch, simultaneity/multiplicity, or constant pitch.
    contrast = []
    for hist in histogram:
        lengths = sorted(hist)
        suffix = [0]*(len(lengths)+1)
        for k in range(len(lengths)-1,-1,-1):
            suffix[k] = suffix[k+1]+hist[lengths[k]]
        contrast.append((lengths,suffix))
    for pair in pairs:
        i,j,k = (pair[x] for x in ('reference_start','response_start','group_count'))
        lengths,suffix = contrast[i]
        pair['rhythm_only_window_count'] = 1+suffix[bisect_left(lengths,k)]
        pair['reference_span_ticks'] = [ticks[i],max(x['last_release_tick'] for x in groups[i:i+k])]
        pair['response_span_ticks'] = [ticks[j],max(x['last_release_tick'] for x in groups[j:j+k])]
    pairs.sort(key=lambda x:(-x['group_count'],x['reference_start'],x['response_start'],x['basis']))
    return dict(scope,status='observed',groups=groups,pairs=pairs,
                counts=dict(Counter(x['basis'] for x in pairs)),
                semantics=['maximal pairs, not independent motifs; all subwindows recoverable',
                           'literal relative attack dates; gate equality independent',
                           'one source partition; no inferred voice or perceptual identity',
                           'rhythm contrast counts onset dates only, including reference itself'])


def source_partition_recurrences(features, **bounds):
    partitions = defaultdict(list)
    for note in features['notes']:
        partitions[note['track'],note['channel']].append(note)
    for (track,channel),notes in sorted(partitions.items()):
        report = maximal_recurrences(notes,features['profile_declared']=='gm1' and channel!=9,**bounds)
        yield dict(report,track=track,channel_zero_based=channel)
