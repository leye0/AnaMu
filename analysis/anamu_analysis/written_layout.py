"""Written addresses, topology and register evidence without inferred performers."""
from collections import Counter, defaultdict
from .pair_motion import pair_motion_geometry, unison_path_relations
from .modal_counterpoint import pair_runs


def written_layout(events, addresses, topology=(), tie_links=(), instruments=()):
    """Events have literal line addresses; no rank-based reassignment is allowed."""
    by_line = defaultdict(list)
    attacks = defaultdict(list)
    starts, ends = defaultdict(list), defaultdict(list)
    instrument_usage = defaultdict(list)
    for n in events:
        by_line[n['line']].append(n)
        if n['kind'] != 'rest' and n['attack']:
            attacks[n['line'], n['onset_tick']].append(n)
        if n['kind'] == 'pitched':
            starts[n['onset_tick']].append(n)
            ends[n['release_tick']].append(n)
        if n['kind'] != 'rest' and n.get('instrument_id') is not None:
            instrument_usage[n.get('part'), n['instrument_id']].append(n['id'])
    catalog = []
    for line in sorted(set(addresses) | set(by_line)):
        ns = by_line[line]
        catalog.append(dict(addresses.get(line, {}), line=line,
            event_ids=[n['id'] for n in ns], segment_counts=dict(Counter(n['kind'] for n in ns)),
            attack_count=sum(n['kind'] != 'rest' and n['attack'] for n in ns),
            observed_staffs=sorted({str(n['staff']) for n in ns if n.get('staff') is not None})))
    groups = [{'line': line, 'onset_tick': tick, 'event_ids': [n['id'] for n in ns],
               'pitched_keys': sorted(n['key'] for n in ns if n['kind'] == 'pitched'),
               'unpitched_ids': [n['id'] for n in ns if n['kind'] == 'unpitched'],
               'instrument_ids': sorted({n['instrument_id'] for n in ns if n.get('instrument_id') is not None})}
              for (line, tick), ns in sorted(attacks.items()) if len(ns) > 1]
    active = {}
    ambiguous = []
    def frames():
        dates = sorted(starts.keys() | ends.keys())
        for a, b in zip(dates, dates[1:]):
            for n in ends[a]:
                active.pop(n['id'], None)
            for n in starts[a]:
                active[n['id']] = n
            current = defaultdict(list)
            for n in active.values():
                current[n['line']].append(n)
            single = {line: ns[0] for line, ns in current.items() if len(ns) == 1}
            for line, ns in current.items():
                if len(ns) > 1:
                    ambiguous.append({'line': line, 'span_ticks': [a, b], 'event_ids': sorted(n['id'] for n in ns)})
            yield {'span': [a, b], 'lines': {line: n['key'] for line, n in single.items()},
                   'line_note_ids': {line: n['id'] for line, n in single.items()}}
    crossings, unisons = [], []
    for pair, run in pair_runs(frames()):
        for a, b in zip(run, run[1:]):
            geometry = pair_motion_geometry(a['pitches'], b['pitches'])
            if geometry['strict_order_reversal']:
                crossings.append({'lines': pair, 'boundary_tick': b['span_ticks'][0],
                    'before_note_ids': a['note_ids'], 'after_note_ids': b['note_ids'],
                    'before_keys': a['pitches'], 'after_keys': b['pitches']})
        unisons.extend(dict(r, lines=pair) for r in unison_path_relations(run))
    return {'addresses': catalog, 'declared_topology': list(topology), 'coattack_groups': groups,
            'polyphonic_address_spans': ambiguous, 'strict_register_reversals': crossings,
            'bracketed_unison_paths': unisons, 'cross_address_tie_candidates': list(tie_links),
            'instrument_declarations': [dict(i, event_ids=instrument_usage[i['part'], i['instrument_id']]) for i in instruments],
            'contract': 'Addresses are source labels, not inferred voices or performers. Register reversals use contiguous singleton pair evidence only; chords remain unresolved. Cross-address ties are candidates, not identity assignments.'}


def musicxml_layout(score):
    events, addresses, instruments = [], {}, []
    for part, info in score['parts'].items():
        instruments.extend(dict(value, part=part, instrument_id=uid) for uid, value in info['instruments'].items())
    for n in score['notes']:
        addresses[n['line']] = {'part': n['part'], 'staff': n['staff'], 'voice_label': n['voice'],
            'address_kind': 'part_staff_voice', 'part_name': score['parts'][n['part']]['name']}
        events.append(dict(n, key=n['concert_pitch']['key'] if n['kind'] == 'pitched' else None))
    result = written_layout(events, addresses, topology=score.get('staff_declarations', ()), instruments=instruments)
    result['address_evidence'] = [{'id': n['id'], 'staff_origin': n.get('staff_origin'),
        'voice_origin': n.get('voice_origin'), 'instrument_origin': n.get('instrument_origin')} for n in events]
    result['declared_parts'] = sorted(score['parts'])
    return result


def kern_layout(score):
    addresses = {line: {'address_kind': 'spine', 'start_tick': tick} for line, tick in score['line_start_ticks'].items()}
    events = [dict(n, key=n['midi_key']) for n in score['written_events']]
    return written_layout(events, addresses, topology=score.get('spine_topology', ()))


def dcml_layout(data, continuity):
    events, addresses = [], {}
    for n in data['notes']:
        if n['grace'] or n['release_tick'] <= n['onset_tick']:
            continue
        line = f"staff:{n['staff']}:voice:{n['voice']}"
        addresses[line] = {'address_kind': 'staff_voice', 'staff': n['staff'], 'voice_label': n['voice']}
        events.append(dict(n, line=line, kind='pitched', key=n['midi_key']))
    lookup = {n['id']: n for n in events}
    links = []
    for link in continuity['tie_links']:
        target = lookup[link['continuation_id']]
        for uid in link['other_address_predecessor_candidates']:
            source = lookup[uid]
            links.append({'source_id': uid, 'target_id': target['id'], 'boundary_tick': target['onset_tick'],
                'source_line': source['line'], 'target_line': target['line'], 'same_voice_label': source['voice'] == target['voice'],
                'staff_changed': source['staff'] != target['staff'], 'same_address_candidate_ids': link['predecessor_candidates'],
                'identity_status': 'candidate_only'})
    return written_layout(events, addresses, tie_links=links)
