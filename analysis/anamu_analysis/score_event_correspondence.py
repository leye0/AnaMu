"""Exact coordinate evidence; a matching is not a musical identity assertion."""
from collections import defaultdict


def attack_group_evidence(kind, onset, key, score_rows, midi_rows, gates):
    ns, nm = len(score_rows), len(midi_rows)
    matched = min(ns, nm)
    result = {'kind': kind, 'quarter_onset': str(onset), 'key': key,
              'score_attack_ids': sorted(uid for uid, _ in score_rows),
              'midi_attack_ids': sorted(uid for uid, _ in midi_rows),
              'max_attack_pairs': matched, 'unpaired_score_min': ns-matched,
              'unpaired_midi_min': nm-matched,
              'coordinate_status': ('score_only' if not nm else 'midi_only' if not ns else
                                    'singleton_pair' if ns == nm == 1 else 'ambiguous_group'),
              'duration_evidence': None}
    if gates and all(d is not None for _, d in (*score_rows, *midi_rows)):
        a, b = defaultdict(list), defaultdict(list)
        for uid, duration in score_rows:
            a[duration].append(uid)
        for uid, duration in midi_rows:
            b[duration].append(uid)
        buckets = [{'quarter_duration': str(d), 'score_attack_ids': sorted(a[d]),
                    'midi_attack_ids': sorted(b[d]), 'max_pairs': min(len(a[d]), len(b[d]))}
                   for d in sorted(a.keys() | b.keys())]
        count = sum(row['max_pairs'] for row in buckets)
        result['duration_evidence'] = {'buckets': buckets, 'max_equal_duration_pairs': count,
                                       'duration_disagreement_min_among_max_attack_pairs': matched-count}
    return result


def summarize_attack_groups(groups, gates):
    comparable = gates and all(g['duration_evidence'] is not None for g in groups)
    return {'singleton_coordinate_pairs': sum(g['coordinate_status'] == 'singleton_pair' for g in groups),
            'ambiguous_coordinate_groups': sum(g['coordinate_status'] == 'ambiguous_group' for g in groups),
            'max_attack_pairs': sum(g['max_attack_pairs'] for g in groups),
            'unpaired_score_min': sum(g['unpaired_score_min'] for g in groups),
            'unpaired_midi_min': sum(g['unpaired_midi_min'] for g in groups),
            'max_equal_duration_pairs': sum(g['duration_evidence']['max_equal_duration_pairs'] for g in groups) if comparable else None,
            'min_duration_disagreements_among_max_attack_pairs': sum(g['duration_evidence']['duration_disagreement_min_among_max_attack_pairs'] for g in groups) if comparable else None}


def temporal_correspondence(score_groups, midi_groups, tolerance, offset=0):
    """Compare attacks under a declared translation and symmetric quarter tolerance.

    Each edge is admissible, not selected. Components retain all alternatives;
    chronological greedy cardinality is exact for equal-radius interval edges.
    No voice assignment or duration optimization is inferred.
    """
    from bisect import bisect_left, bisect_right
    from fractions import Fraction
    tolerance, offset = Fraction(tolerance), Fraction(offset)
    if tolerance < 0:
        raise ValueError('Negative attack tolerance')
    axes = defaultdict(lambda: [[], []])
    for side, groups in enumerate((score_groups, midi_groups)):
        for (kind, date, key), rows in groups.items():
            axes[kind, key][side].extend((date, uid) for uid, _ in rows)
    components = []
    for (kind, key), (left, right) in sorted(axes.items()):
        left.sort(); right.sort()
        dates = [t for t, _ in right]
        parent = list(range(len(left)+len(right)))
        def root(i):
            while parent[i] != i:
                parent[i] = parent[parent[i]]
                i = parent[i]
            return i
        edges = []
        for i, (t, _) in enumerate(left):
            for j in range(bisect_left(dates, t+offset-tolerance), bisect_right(dates, t+offset+tolerance)):
                parent[root(len(left)+j)] = root(i)
                edges.append((i,j))
        buckets = defaultdict(lambda: [[], [], []])
        for i in range(len(left)):
            buckets[root(i)][0].append(i)
        for j in range(len(right)):
            buckets[root(len(left)+j)][1].append(j)
        for i,j in edges:
            buckets[root(i)][2].append((i,j))
        for li, ri, links in buckets.values():
            i=j=matched=0
            while i<len(li) and j<len(ri):
                delta=right[ri[j]][0]-left[li[i]][0]-offset
                if delta < -tolerance:
                    j+=1
                elif delta > tolerance:
                    i+=1
                else:
                    matched+=1; i+=1; j+=1
            components.append({'kind':kind,'key':key,
                'score_attack_ids':[left[i][1] for i in li],
                'midi_attack_ids':[right[j][1] for j in ri],
                'candidate_edges':[{'score_id':left[i][1],'midi_id':right[j][1],
                    'signed_quarter_residual':str(right[j][0]-left[i][0]-offset)} for i,j in links],
                'max_pairs':matched,'unpaired_score_min':len(li)-matched,'unpaired_midi_min':len(ri)-matched,
                'status':'midi_only' if not li else 'score_only' if not ri else
                    'singleton_candidate' if len(li)==len(ri)==1 else 'multiple_candidates'})
    by_kind = {}
    for kind in sorted({c['kind'] for c in components}):
        rows=[c for c in components if c['kind']==kind]
        ns=sum(len(c['score_attack_ids']) for c in rows); nm=sum(len(c['midi_attack_ids']) for c in rows)
        by_kind[kind]={'score_attacks':ns,'midi_attacks':nm,
            'scope_status':'both_observed' if ns and nm else 'score_only_kind' if ns else 'midi_only_kind',
            'max_pairs':sum(c['max_pairs'] for c in rows),
            'unpaired_score_min':sum(c['unpaired_score_min'] for c in rows),
            'unpaired_midi_min':sum(c['unpaired_midi_min'] for c in rows),
            'multiple_candidate_components':sum(c['status']=='multiple_candidates' for c in rows)}
    return {'quarter_offset':str(offset),'quarter_tolerance':str(tolerance),'by_kind':by_kind,
            'components':components,'contract':'Conditional coordinate candidates only; unrepresented kinds are not proven errors. No pair chosen in a multiple-candidate component; no repeats or time warping inferred.'}


def offset_hypotheses(score_groups, midi_groups, radius):
    """Enumerate exact constant shifts inside a declared radius, without selecting one."""
    from bisect import bisect_left, bisect_right
    from fractions import Fraction
    radius=Fraction(radius)
    if radius<0:
        raise ValueError('Negative offset radius')
    axes=defaultdict(list)
    for (kind,t,key),rows in midi_groups.items():
        if rows:
            axes[kind,key].append(t)
    for ts in axes.values():
        ts.sort()
    scores=defaultdict(int); scores[Fraction(0)]=0
    for (kind,t,key),rows in score_groups.items():
        if not rows:
            continue
        ts=axes[kind,key]
        for u in ts[bisect_left(ts,t-radius):bisect_right(ts,t+radius)]:
            scores[u-t]+=min(len(rows),len(midi_groups[kind,u,key]))
    return {'quarter_radius':str(radius),'candidates':[{'quarter_offset':str(d),'max_exact_pairs':n}
        for d,n in sorted(scores.items(),key=lambda row:(-row[1],abs(row[0]),row[0]))],
        'contract':'Each offset is a separate conditional exact comparison; repeated patterns can support several offsets. No selection or proof of synchronization.'}
