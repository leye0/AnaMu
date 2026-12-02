"""Independent timing axes: local spacing, key gates, velocity and attack rate."""
from collections import defaultdict
from fractions import Fraction
from .tempo_relations import TempoClock, rational
from .percussion_relations import measure_grid, gate_evidence_available
from .tempo_observations import event_groups


def spacing_contrasts(spans, notes, clock, gates_reliable):
    """Repeated pitch triples at the same metric phase and constant clock.

    Comparisons concern the four measured axes of the middle note, not
    perceptual accents or an invariant surrounding arrangement.
    """
    if not gates_reliable:
        return
    layers = defaultdict(list)
    for n in notes:
        if n['channel'] != 9:
            layers[(n['track'], n['channel'])].append(n)
    groups = defaultdict(list)
    from bisect import bisect_right
    starts = [s['span_ticks'][0] for s in spans]
    for layer, ns in sorted(layers.items()):
        ns.sort(key=lambda n: (n['onset_tick'], n['id']))
        for a, b, c in zip(ns, ns[1:], ns[2:]):
            x, y, z = (n['onset_tick'] for n in (a,b,c))
            if not x < y < z or any(n['release_tick'] is None for n in (a,b,c)):
                continue
            if a['release_tick'] > y or b['release_tick'] > z:
                continue
            i = bisect_right(starts, y)-1
            if i < 0 or y >= spans[i]['span_ticks'][1] or spans[i]['partial']:
                continue
            if any(x < t < z for t in clock.ticks):
                continue
            tempo = clock.tempos[bisect_right(clock.ticks, x)-1]
            phase = y-starts[i]
            pitches = tuple(n['midi_key'] for n in (a,b,c))
            key = (layer, tuple(spans[i]['signature']), phase, pitches, tempo)
            groups[key].append({'target_tick': y, 'note_ids': [n['id'] for n in (a,b,c)],
                'before_ticks': y-x, 'after_ticks': z-y, 'gate_ticks': b['release_tick']-y,
                'velocity': b['velocity'], 'after_key_gap_ticks': z-b['release_tick'],
                'before_us': rational(clock.between(x,y)), 'after_us': rational(clock.between(y,z)),
                'gate_us': rational(clock.between(y,b['release_tick']))})
    axes = ('before_ticks','after_ticks','gate_ticks','velocity')
    for (layer, meter, phase, pitches, tempo), occurrences in groups.items():
        if len(occurrences) < 2:
            continue
        ref = occurrences[0]
        contrasts = []
        for item in occurrences[1:]:
            changed = [axis for axis in axes if item[axis] != ref[axis]]
            if changed:
                contrasts.append({'changed_axes': changed, 'occurrence': item})
        if contrasts:
            yield {'kind':'local_spacing_contrast', 'source_layer':list(layer), 'signature':list(meter),
                   'target_phase_ticks':phase, 'pitch_triple':list(pitches), 'quarter_us':tempo,
                   'span_ticks':[ref['target_tick']-ref['before_ticks'],
                                 max(c['occurrence']['target_tick']+c['occurrence']['after_ticks'] for c in contrasts)],
                   'reference':ref, 'contrasts':contrasts}


def active_runs(spans, notes):
    """Complete same-meter windows separated by empty attack measures."""
    from .structural_rhythm import measure_sequences
    for region in measure_sequences(spans, notes):
        run = []
        for span, ns in region:
            if ns:
                run.append((span,ns))
            elif run:
                yield run
                run = []
        if run:
            yield run


def rate_profile(run, clock):
    start, end = run[0][0]['span_ticks'][0], run[-1][0]['span_ticks'][1]
    quarters = Fraction(end-start,clock.ppq)
    duration = clock.between(start,end)
    layers = defaultdict(list)
    for _, ns in run:
        for n in ns:
            layers[(n['track'],n['channel'])].append(n)
    out = []
    for key, ns in sorted(layers.items()):
        dates = sorted({n['onset_tick'] for n in ns})
        out.append({'source_layer':list(key), 'attack_count':len(ns), 'distinct_dates':len(dates),
                    'dates_per_quarter':rational(Fraction(len(dates))/quarters),
                    'dates_per_second':rational(Fraction(len(dates)*1000000)/duration),
                    'relative_dates_ticks':[t-start for t in dates],
                    'relative_dates_us':[rational(clock.between(start,t)) for t in dates],
                    'note_ids':[n['id'] for n in ns]})
    return {'span_ticks':[start,end], 'signature':run[0][0]['signature'], 'measure_count':len(run),
            'duration_us':rational(duration), 'quarters':rational(quarters), 'layers':out}


def compare_rates(a,b):
    """Only equal notated windows; preserve exact prefix coincidence in time."""
    if (a['signature'],a['measure_count'],a['quarters']) != (b['signature'],b['measure_count'],b['quarters']):
        return None
    old = {tuple(r['source_layer']):r for r in a['layers']}
    new = {tuple(r['source_layer']):r for r in b['layers']}
    if old.keys() != new.keys():
        return None
    changes = []
    for key in sorted(old):
        x,y = old[key],new[key]
        prefix = 0
        for u,v in zip(x['relative_dates_us'],y['relative_dates_us']):
            if u != v:
                break
            prefix += 1
        changes.append({'source_layer':list(key), 'before':x, 'after':y,
                        'same_relative_dates_ticks':x['relative_dates_ticks']==y['relative_dates_ticks'],
                        'dates_per_quarter_ratio':rational(Fraction(*y['dates_per_quarter'])/Fraction(*x['dates_per_quarter'])),
                        'dates_per_second_ratio':rational(Fraction(*y['dates_per_second'])/Fraction(*x['dates_per_second'])),
                        'equal_elapsed_prefix_dates':prefix})
    if a['duration_us']==b['duration_us'] and all(r['same_relative_dates_ticks'] for r in changes):
        return None
    return {'kind':'attack_rate_contrast','span_ticks':[a['span_ticks'][0],b['span_ticks'][1]],
            'before_span_ticks':a['span_ticks'],'after_span_ticks':b['span_ticks'],
            'window_duration_ratio':rational(Fraction(*b['duration_us'])/Fraction(*a['duration_us'])),
            'layers':changes}


def temporal_expression_observations(features):
    tempos = event_groups(features['tempo_events'], ('microseconds_per_quarter',))
    if tempos is None or features['ticks_per_quarter'] <= 0:
        return
    clock = TempoClock(features['ticks_per_quarter'], [(t,rows[0]['microseconds_per_quarter']) for t,rows in tempos.items()])
    spans = measure_grid(features)
    yield from spacing_contrasts(spans,features['notes'],clock,gate_evidence_available(features))
    recent = []
    for run in active_runs(spans,features['notes']):
        profile = rate_profile(run,clock)
        for previous in recent:
            relation = compare_rates(previous,profile)
            if relation is not None:
                yield relation
        recent = (recent+[profile])[-3:]
