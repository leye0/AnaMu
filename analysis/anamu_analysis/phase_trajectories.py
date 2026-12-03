"""Conditional phase trajectories on a supplied lattice; never quantize attacks."""
from collections import defaultdict
from fractions import Fraction


def _ratio(value):
    return [value.numerator, value.denominator]


def _describe_run(events):
    values = [Fraction(*e['offset_ticks']) for e in events]
    differences = [b-a for a,b in zip(values, values[1:])]
    if not any(differences):
        shape = 'constant_residual'
    elif len(set(differences)) == 1:
        shape = 'exact_affine_residual'
    elif all(d >= 0 for d in differences) or all(d <= 0 for d in differences):
        shape = 'monotonic_residual'
    else:
        shape = 'mixed_residual'
    plateaus = []
    i = 0
    while i < len(events):
        j = i+1
        while j < len(events) and values[j] == values[i]:
            j += 1
        if j-i >= 2:
            plateaus.append({'first_index':i,'last_index':j-1,
                             'residual_ticks':_ratio(values[i])})
        i = j
    steps = [{'before_index':a['last_index'],'after_index':b['first_index'],
              'delta_ticks':_ratio(values[b['first_index']]-values[a['last_index']])}
             for a,b in zip(plateaus,plateaus[1:])
             if a['last_index']+1 == b['first_index']]
    # Strict directional segments, not a statistical drift estimator. A
    # reversal or zero delta ends the segment; neighbouring segments may
    # share their boundary observation.
    directional = []
    i = 0
    while i < len(differences):
        d = differences[i]
        if not d:
            i += 1
            continue
        j = i+1
        while j < len(differences) and differences[j]*d > 0:
            j += 1
        if j-i >= 2:
            directional.append({'first_index':i,'last_index':j,
                                'direction':'later' if d>0 else 'earlier',
                                'net_delta_ticks':_ratio(values[j]-values[i]),
                                'exact_affine':len(set(differences[i:j]))==1})
        i = j
    return {'slots':[e['slot'] for e in events],
            'note_ids':[e['note_id'] for e in events],
            'shape':shape,'residuals_ticks':[_ratio(v) for v in values],
            'successive_deltas_ticks':[_ratio(d) for d in differences],
            'net_delta_ticks':_ratio(values[-1]-values[0]),
            'exact_plateaus':plateaus,'adjacent_plateau_steps':steps,
            'directional_segments':directional}


def phase_trajectories(profile, cycle_slots):
    """Compare like phases, with exclusive nearest-slot correspondence.

    Input is a timing_profile (any explicitly supplied rational grid).
    cycle_slots=1 follows each pulse; larger values compare the same phase
    across cycles. Tied or multiply occupied slots break runs, as do missing
    occurrences. A run requires >=3 observations. A monotonic/affine residual
    is conditional on this correspondence, not evidence of intended drift,
    continuous motion between attacks, or the listener's tactus. No unwrapping:
    another origin or a slip by a whole grid period can change the reading.
    """
    if cycle_slots <= 0:
        raise ValueError('positive cycle size required')
    occupied, tied = defaultdict(list), defaultdict(list)
    for e in profile['assigned']:
        occupied[e['slot']].append(e)
    for e in profile['ambiguous']:
        for choice in e['choices']:
            tied[choice['slot']].append(e['note_id'])
    excluded = [{'slot':s,'assigned_ids':[e['note_id'] for e in occupied[s]],
                 'tied_ids':tied[s]}
                for s in sorted(occupied.keys() | tied.keys())
                if len(occupied[s])>1 or tied[s]]
    phases = defaultdict(list)
    for s in sorted(occupied):
        if len(occupied[s])==1 and not tied[s]:
            phases[s%cycle_slots].append(occupied[s][0])
    result = []
    for phase, events in sorted(phases.items()):
        runs = []
        current = []
        for event in events:
            if current and event['slot']-current[-1]['slot'] != cycle_slots:
                runs.append(current)
                current = []
            current.append(event)
        if current:
            runs.append(current)
        result.append({'phase_slot':phase,
                       'unique_observation_count':len(events),
                       'short_run_note_ids':[[e['note_id'] for e in r]
                                             for r in runs if len(r)<3],
                       'runs':[_describe_run(r) for r in runs if len(r)>=3]})
    return {'cycle_slots':cycle_slots,'excluded_slots':excluded,'phases':result,
            'limits':['nearest-slot conditional correspondence; no phase unwrapping',
                      'gaps and ambiguous or multiple slots break trajectories',
                      'shape is encoded residual geometry, not perceived pulse or intention']}
