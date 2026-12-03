"""Local written occupancy, preserving event identity and explicit rests."""
from collections import Counter, defaultdict


def written_continuity(score):
    """Sweep half-open score intervals; a line is a written address, not a performer.

    Reusable on observed or proposed written events with the same representation.
    Missing events are not rests. Unpitched durations are notation, not decay.
    """
    notes = score['notes']
    end = score['end_tick']
    lines = sorted({n['line'] for n in notes})
    changes = defaultdict(lambda: {'start': [], 'end': []})
    changes[0]; changes[end]
    for m in score['measures']:
        for tick in m['span_ticks']:
            changes[tick]
    for n in notes:
        a, b = n['onset_tick'], n['release_tick']
        if not 0 <= a < b <= end:
            raise ValueError('Written event outside score extent: ' + n['id'])
        changes[a]['start'].append(n)
        changes[b]['end'].append(n)
    active = {line: {} for line in lines}
    totals = {line: Counter() for line in lines}
    collective = Counter()
    frames = []
    ticks = sorted(changes)
    for a, b in zip(ticks, ticks[1:]):
        previous = {line: {n['tie_chain_id'] for n in events.values() if n['kind'] != 'rest'}
                    for line, events in active.items()}
        for n in changes[a]['end']:
            del active[n['line']][n['id']]
        for n in changes[a]['start']:
            active[n['line']][n['id']] = n
        states = {}
        for line, events in active.items():
            material = [n for n in events.values() if n['kind'] != 'rest']
            rests = [n for n in events.values() if n['kind'] == 'rest']
            chains = {n['tie_chain_id'] for n in material}
            state = ('mixed_written_evidence' if material and rests else
                     'material' if material else 'explicit_rest' if rests else 'unspecified')
            totals[line][state] += b-a
            states[line] = {'state': state,
                            'material_ids': sorted(n['id'] for n in material),
                            'rest_ids': sorted(n['id'] for n in rests),
                            'attack_ids': sorted(n['id'] for n in material if n['attack'] and n['onset_tick'] == a),
                            'continuing_chain_ids': sorted(previous[line] & chains),
                            'ended_chain_ids': sorted(previous[line] - chains)}
        kinds = {s['state'] for s in states.values()}
        if not lines or kinds == {'unspecified'}:
            status = 'unspecified'
        elif 'mixed_written_evidence' in kinds:
            status = 'mixed_written_evidence'
        elif kinds == {'explicit_rest'}:
            status = 'all_observed_lines_rest'
        elif 'material' in kinds and 'explicit_rest' in kinds:
            status = 'material_with_local_rest'
        elif 'material' in kinds:
            status = 'material_without_explicit_rest'
        else:
            status = 'partial_rest_evidence'
        collective[status] += b-a
        frames.append({'span_ticks': [a,b], 'state': status, 'lines': states})
    return {'ticks_per_quarter': score['ticks_per_quarter'], 'line_addresses': lines,
            'line_state_ticks': {line: dict(counts) for line, counts in totals.items()},
            'collective_state_ticks': dict(collective), 'frames': frames,
            'contract': 'Written events only; all observed lines excludes unencoded parts/voices. '
                        'Continuity is tie-chain identity, not pitch equality, phrase or acoustic sustain. '
                        'Unspecified spans are not explicit rests; coincident material and rest are retained.'}
