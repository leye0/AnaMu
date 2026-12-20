"""Independent registral, temporal and inversion-pair evidence for pitch support.

No weighted centricity score, inferred musical voice, tonic or privileged axis.
"""
from collections import Counter, defaultdict
from itertools import combinations
from .pitch_class_relations import describe_collection


def _leaders(values):
    maximum = max(values.values(), default=0)
    return sorted(k for k, v in values.items() if v == maximum) if maximum > 0 else []


def support_profile(notes, spans, duration_available=False):
    """Summarize one contiguous explicit scope, retaining independent criteria.

    Attack dates count once per source event. Simultaneous pair evidence counts
    once per registered pitch pair per attack instant, not once per doubling.
    Key-down/written duration is clipped; extrema are elapsed time, not note mass.
    """
    if not spans:
        return None
    if any(a['span_ticks'][1] != b['span_ticks'][0] for a,b in zip(spans,spans[1:])):
        raise ValueError('Support scope must use contiguous windows')
    lo, hi = spans[0]['span_ticks'][0], spans[-1]['span_ticks'][1]
    starts = {s['span_ticks'][0] for s in spans}
    attacks = defaultdict(lambda: defaultdict(list))
    duration = defaultdict(int)
    duration_ids = defaultdict(set)
    ranges = defaultdict(list)
    changes = defaultdict(lambda: {'starts': [], 'ends': []})
    criteria = {k: Counter() for k in ('attacks', 'measure_start_attacks',
                'lowest_attack_groups', 'highest_attack_groups')}
    if duration_available:
        criteria.update({k: Counter() for k in ('note_duration_ticks', 'lowest_active_ticks', 'highest_active_ticks')})
    for n in notes:
        if n.get('grace'):
            continue
        t, key, uid = n['onset_tick'], n['midi_key'], n['id']
        pc = key%12
        if lo <= t < hi and n.get('attack', True):
            attacks[t][key].append(uid)
            criteria['attacks'][pc] += 1
            if t in starts:
                criteria['measure_start_attacks'][pc] += 1
            ranges[pc].append(key)
        if duration_available and n.get('release_tick') is not None:
            a,b = max(lo,t), min(hi,n['release_tick'])
            if b > a:
                duration[pc] += b-a
                duration_ids[pc].add(uid)
                changes[a]['starts'].append(key)
                changes[b]['ends'].append(key)
                ranges[pc].append(key)
    attack_ids = defaultdict(list)
    axes = defaultdict(list)
    for t,group in sorted(attacks.items()):
        keys = sorted(group)
        criteria['lowest_attack_groups'][keys[0]%12] += 1
        criteria['highest_attack_groups'][keys[-1]%12] += 1
        for key,ids in group.items():
            attack_ids[key%12].extend(ids)
        for a,b in combinations(keys,2):
            if a%12 == b%12:
                continue
            axes[(a+b)%12].append({'tick': t, 'registered_pair': [a,b],
                'twice_registered_midpoint': a+b, 'note_ids': [group[a],group[b]]})
    active_intervals = []
    if duration_available:
        criteria['note_duration_ticks'].update(duration)
        active = Counter()
        prev = lo
        for t,c in sorted(changes.items()):
            if active and t>prev:
                if active_intervals and active_intervals[-1][1]==prev:
                    active_intervals[-1][1] = t
                else:
                    active_intervals.append([prev,t])
                criteria['lowest_active_ticks'][min(active)%12] += t-prev
                criteria['highest_active_ticks'][max(active)%12] += t-prev
            for key in c['ends']:
                active[key]-=1
                if not active[key]:
                    del active[key]
            for key in c['starts']:
                active[key]+=1
            prev=t
    if not ranges:
        return None
    pcs = sorted(ranges)
    collection = describe_collection(pcs)
    all_axes = {op['offset'] for op in collection['self_transformations'] if op['sign']==-1}
    return {'span_ticks': [lo,hi], 'measure_labels': [s.get('label') for s in spans],
        'duration_available': duration_available, 'collection': collection,
        'attack_instants': sorted(attacks), 'active_intervals': active_intervals if duration_available else None,
        'leaders': {name: _leaders(c) for name,c in criteria.items()},
        'pitch_classes': [{'pc': pc, 'criteria': {name: c[pc] for name,c in criteria.items()},
            'register': [min(ranges[pc]), max(ranges[pc])], 'attack_note_ids': attack_ids[pc],
            'duration_note_ids': sorted(duration_ids[pc]) if duration_available else None} for pc in pcs],
        'inversion_pair_axes': [{'offset': i, 'preserves_scope_collection': i in all_axes,
            'distinct_attack_instants': len({p['tick'] for p in pairs}),
            'distinct_pc_pairs': sorted({tuple(sorted(k%12 for k in p['registered_pair'])) for p in pairs}),
            'registered_midpoints_twice': sorted({p['twice_registered_midpoint'] for p in pairs}),
            'pairs': pairs} for i,pairs in sorted(axes.items())]}


def _overlap_ticks(a,b):
    if a is None or b is None:
        return None
    total = i = j = 0
    while i<len(a) and j<len(b):
        total += max(0,min(a[i][1],b[j][1])-max(a[i][0],b[j][0]))
        if a[i][1]<=b[j][1]:
            i+=1
        else:
            j+=1
    return total


def layered_support(notes, spans, layer_key, duration_available=False):
    """Compare aggregate with source partitions; never assign a layer a tonic."""
    notes = list(notes)
    aggregate = support_profile(notes,spans,duration_available)
    if aggregate is None:
        return None
    groups = defaultdict(list)
    for n in notes:
        groups[layer_key(n)].append(n)
    layers = []
    for layer,group in sorted(groups.items()):
        profile = support_profile(group,spans,duration_available)
        if profile:
            layers.append({'source_layer': layer, 'profile': profile})
    contrasts = []
    for a,b in combinations(layers,2):
        x,y = a['profile'],b['profile']
        disjoint = [name for name,l in x['leaders'].items() if l and y['leaders'][name]
                    and not set(l)&set(y['leaders'][name])]
        if disjoint:
            contrasts.append({'layers': [a['source_layer'],b['source_layer']],
                'disjoint_leader_criteria': disjoint,
                'common_pitch_classes': sorted(set(x['collection']['pitch_classes'])&set(y['collection']['pitch_classes'])),
                'coincident_attack_instants': len(set(x['attack_instants'])&set(y['attack_instants'])),
                'concurrent_active_ticks': _overlap_ticks(x['active_intervals'],y['active_intervals']),
                'meaning': 'Different observed support criteria; not distinct tonal centers'})
    return {'span_ticks': aggregate['span_ticks'], 'aggregate': aggregate,
            'layers': layers, 'layer_support_contrasts': contrasts}


def support_scopes(windows, regions=(), explicit_ranges=()):
    """Deduplicate contiguous whole-grid, collection-region and selected spans."""
    groups = {}
    def add(scope, reason):
        if scope:
            key = (scope[0]['span_ticks'][0],scope[-1]['span_ticks'][1])
            groups.setdefault(key, {'spans':scope,'scope_reasons':[]})['scope_reasons'].append(reason)
    run = []
    for w in windows:
        if run and run[-1]['span_ticks'][1]!=w['span_ticks'][0]:
            add(run,'contiguous_grid');run=[]
        run.append(w)
    add(run,'contiguous_grid')
    for region in regions:
        lo,hi = region['span_ticks']
        add([w for w in windows if lo<=w['span_ticks'][0] and w['span_ticks'][1]<=hi],
            {'collection': region['collection'], 'family': region['family'],
             'basis': region['basis'], 'max_outside_fraction': region['max_outside_fraction']})
    for lo,hi in explicit_ranges:
        scope = [w for w in windows if lo<=w.get('mc',-1)<=hi]
        if not scope or scope[0]['mc']!=lo or scope[-1]['mc']!=hi:
            raise ValueError(f'Unknown explicit measure range {lo}:{hi}')
        add(scope,{'explicit_measure_range':[lo,hi]})
    return [groups[k] for k in sorted(groups)]


def support_observations(notes, windows, regions, layer_key, duration_available=False, explicit_ranges=()):
    notes = list(notes)
    for scope in support_scopes(windows,regions,explicit_ranges):
        profile = layered_support(notes,scope['spans'],layer_key,duration_available)
        if profile:
            yield dict(profile,scope_reasons=scope['scope_reasons'])
