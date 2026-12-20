"""Conditional pulse evidence across source partitions and metric boundaries."""
from collections import Counter, defaultdict
from fractions import Fraction
from itertools import combinations
from math import gcd


def grid_evidence(attacks, start, end, period, phase):
    """Evaluate an explicitly supplied integer lattice, without quantization.

    Phase is absolute modulo period. Missing positions are not attacks or weak
    accents. Two observed positions are necessary for local pulse evidence.
    """
    if period <= 0 or end <= start:
        raise ValueError('positive period and window required')
    by_tick = defaultdict(list)
    for a in attacks:
        if start <= a['onset_tick'] < end:
            by_tick[a['onset_tick']].append(a)
    first = start+(phase-start)%period
    expected_count = len(range(first,end,period))
    hits = {t for t in by_tick if (t-phase)%period==0}
    others = by_tick.keys()-hits
    strong = [a['velocity'] for t in hits for a in by_tick[t]]
    weak = [a['velocity'] for t in others for a in by_tick[t]]
    tier = bool(strong and weak and min(strong)>max(weak))
    complete = len(hits)==expected_count
    observed_step = any(t+period in hits for t in hits)
    support = ('complete_stream' if complete else 'partial_stream') if not others else (
        ('complete_tier' if complete else 'partial_tier') if tier else 'occupancy_only')
    if len(hits)<2:
        support = 'insufficient_local_positions'
    return {'period_ticks':period,'absolute_phase_ticks':phase%period,
            'local_phase_ticks':(phase-start)%period,'support':support,
            'observed_step':observed_step,'complete':complete,
            'strict_velocity_tier':tier,'expected_count':expected_count,
            'observed_count':len(hits),'missing_count':expected_count-len(hits),
            'expected_grid':{'first_tick':first,'end_exclusive_tick':end,'step_ticks':period},
            'missing_ticks':[t for t in range(first,end,period) if t not in hits] if expected_count<=128 else None,
            'hit_ticks':sorted(hits),'other_ticks':sorted(others),
            'hit_note_ids':[a['note_id'] for t in sorted(hits) for a in by_tick[t]],
            'other_note_ids':[a['note_id'] for t in sorted(others) for a in by_tick[t]]}


def layer_candidates(row, ppq):
    """Finite measure-relative and observed interval candidates, all phases.

    No partial hypothesis is promoted merely because it matches two notes.
    A non-observed interval remains compatible, not an articulated step.
    """
    start,end = row['span_ticks']
    length = end-start
    dates = sorted({a['onset_tick'] for a in row['attacks']})
    periods = {int(p) for p in (Fraction(ppq,2),Fraction(ppq),Fraction(3*ppq,2),
                                *(Fraction(length,n) for n in range(2,13)))
               if p.denominator==1 and 0<p<=length//2}
    periods.update(b-a for a,b in zip(dates,dates[1:]) if b-a<=length//2)
    candidates = []
    for period in sorted(periods):
        for phase,count in sorted(Counter(t%period for t in dates).items()):
            if count<2:
                continue
            evidence = grid_evidence(row['attacks'],start,end,period,phase)
            if evidence['support'] != 'insufficient_local_positions' and (
                    evidence['support'] != 'occupancy_only' or evidence['complete']):
                candidates.append(evidence)
    return candidates


def lattice_relation(a,b):
    """Infinite-grid relation; coincidence in a finite window is separate."""
    p,x = a
    q,y = b
    if (p,x)==(q,y):
        return 'equal'
    if (p%q==0 and (x-y)%q==0) or (q%p==0 and (y-x)%p==0):
        return 'nested'
    return 'intersecting_non_nested' if (x-y)%gcd(p,q)==0 else 'disjoint'


def key(candidate):
    return candidate['period_ticks'],candidate['absolute_phase_ticks']


def layer_context(span, layers):
    """Compare actual evidence sets without voting for a perceived tactus.

    Source partitions are not statistically independent listeners or players.
    An unsupported layer is not counted as contradicting a candidate.
    """
    complete = [{key(c):c for c in r['candidates'] if c['support'] in
                 ('complete_stream','complete_tier')} for r in layers]
    partial = [{key(c):c for c in r['candidates'] if c['support'] in
                ('partial_stream','partial_tier')} for r in layers]
    occupancy = [{key(c):c for c in r['candidates'] if c['support']=='occupancy_only'} for r in layers]
    all_keys = sorted(set().union(*(set(c)|set(p)|set(o) for c,p,o in zip(complete,partial,occupancy))))
    shared = []
    for candidate in all_keys:
        full = [i for i,d in enumerate(complete) if candidate in d]
        compatible = [i for i,d in enumerate(partial) if candidate in d]
        occupied = [i for i,d in enumerate(occupancy) if candidate in d]
        if len(full)+len(compatible)+len(occupied)>=2:
            shared.append({'lattice':list(candidate),'complete_layers':full,
                           'partial_layers':compatible,'occupancy_only_layers':occupied})
    # Compare phases of the same period on explicit evidence sets. Neither
    # a majority vote nor a comparison of different hierarchical levels.
    by_period = defaultdict(list)
    for candidate in all_keys:
        full = {i for i,d in enumerate(complete) if candidate in d}
        compatible = full | {i for i,d in enumerate(partial) if candidate in d}
        step = {i for i,r in enumerate(layers) for c in r['candidates']
                if key(c)==candidate and c['observed_step']}
        tier = {i for i,r in enumerate(layers) for c in r['candidates']
                if key(c)==candidate and c['strict_velocity_tier']}
        occupied = full | {i for i,d in enumerate(occupancy) if candidate in d}
        by_period[candidate[0]].append((candidate[1],(full,step,tier,compatible,occupied)))
    phase_comparisons = []
    for period,options in sorted(by_period.items()):
        if len(options)<2:
            continue
        def dominates(a,b):
            return all(x>=y for x,y in zip(a,b)) and any(x>y for x,y in zip(a,b))
        maximal = [phase for phase,e in options if not any(dominates(other,e) for _,other in options)]
        phase_comparisons.append({'period_ticks':period,'maximal_evidence_phases':maximal,
                                  'alternatives':[{'absolute_phase_ticks':phase,
                                                   'complete_layers':sorted(e[0]),'step_layers':sorted(e[1]),
                                                   'tier_layers':sorted(e[2]),'compatible_layers':sorted(e[3]),
                                                   'fully_occupied_layers':sorted(e[4])}
                                                  for phase,e in options]})
    pairs = []
    for i,j in combinations(range(len(layers)),2):
        if not complete[i] or not complete[j]:
            continue
        common = set(complete[i]) & set(complete[j])
        relations = sorted({lattice_relation(a,b) for a in complete[i] for b in complete[j]})
        pairs.append({'layer_indices':[i,j], 'common_complete_lattices':[list(k) for k in sorted(common)],
                      'possible_relations':relations})
    return {'kind':'contextual_pulse_grid','span_ticks':list(span),'layers':layers,
            'shared_candidates':shared,'complete_layer_pairs':pairs,
            'phase_comparisons':phase_comparisons}


def phase_changes(before,after):
    """Same period in adjacent windows, compare only actually supported phases."""
    if before['span_ticks'][1]!=after['span_ticks'][0]:
        return []
    if before['signature']!=after['signature'] or before['meter_anchor_tick']!=after['meter_anchor_tick']:
        return []
    def by_period(row):
        result = defaultdict(set)
        for c in row['candidates']:
            if c['observed_step'] and c['support'] in ('complete_stream','complete_tier','partial_stream','partial_tier'):
                result[c['period_ticks']].add(c['absolute_phase_ticks'])
        return result
    old,new = by_period(before),by_period(after)
    result = []
    for p in sorted(old.keys() & new.keys()):
        if old[p]==new[p]:
            continue
        result.append({'period_ticks':p,'before_phases':sorted(old[p]),'after_phases':sorted(new[p]),
                       'retained_phases':sorted(old[p]&new[p]),
                       'possible_phase_shifts_ticks':sorted({(b-a)%p for a in old[p] for b in new[p]})})
    return result


def floating_runs(rows):
    """Observed consecutive equal intervals with a period not dividing the bar.

    Only the observed run [first,last] is covered. A one-hit measure gets its
    phase from the surrounding run, not from the single attack in isolation.
    """
    by_tick = defaultdict(list)
    for r in rows:
        for a in r['attacks']:
            by_tick[a['onset_tick']].append(a)
    dates = sorted(by_tick)
    length = rows[0]['span_ticks'][1]-rows[0]['span_ticks'][0]
    i = 0
    while i+2<len(dates):
        p = dates[i+1]-dates[i]
        j = i+1
        while j+1<len(dates) and dates[j+1]-dates[j]==p:
            j+=1
        if j-i>=2 and length%p and p<length:
            first,last = dates[i],dates[j]
            windows = [r for r in rows if r['span_ticks'][0]<=last and r['span_ticks'][1]>first]
            if len(windows)>=2:
                phase = first%p
                phases=[]
                for r in windows:
                    a,b=r['span_ticks']
                    covered = [t for t in dates[i:j+1] if a<=t<b]
                    phases.append({'measure_span_ticks':[a,b],'local_phase_ticks':(phase-a)%p,
                                   'observed_ticks':covered,'run_note_ids':[n['note_id'] for t in covered for n in by_tick[t]],
                                   'window_fully_inside_run':first<=a and b<=last+1})
                yield {'kind':'floating_pulse_run','span_ticks':[first,last+1],
                       'source_layer':rows[0]['source_layer'],'period_ticks':p,'absolute_phase_ticks':phase,
                       'bar_length_ticks':length,'phase_repeat_measures':p//gcd(p,length),
                       'measure_phases':phases,'observed_dates':dates[i:j+1]}
        i=j


def contextual_pulse_observations(rows,ppq):
    bars = defaultdict(list)
    regions = defaultdict(list)
    previous = {}
    for row in rows:
        source = row['source_layer']
        identity = source['track'],source['channel'],source['gm_percussion_key']
        candidates = layer_candidates(row,ppq)
        profile = {'source_layer':source,'span_ticks':row['span_ticks'],'signature':row['signature'],
                   'meter_anchor_tick':row['meter_anchor_tick'],'candidates':candidates,'note_ids':[a['note_id'] for a in row['attacks']]}
        bars[tuple(row['span_ticks'])].append(profile)
        if identity in previous:
            changes = phase_changes(previous[identity],profile)
            if changes:
                yield {'kind':'contextual_phase_change','span_ticks':[previous[identity]['span_ticks'][0],row['span_ticks'][1]],
                       'source_layer':source,'changes':changes,'before':previous[identity],'after':profile}
        previous[identity]=profile
        regions[(identity,row['meter_anchor_tick'],tuple(row['signature']))].append(row)
    for span,layers in sorted(bars.items()):
        if any(r['candidates'] for r in layers):
            yield layer_context(span,layers)
    for region in regions.values():
        # Do not bridge an absent measure when deriving a run.
        runs=[]
        for row in region:
            if not runs or runs[-1][-1]['span_ticks'][1]!=row['span_ticks'][0]:
                runs.append([])
            runs[-1].append(row)
        for run in runs:
            yield from floating_runs(run)
