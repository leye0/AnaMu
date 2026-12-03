"""Note-table evidence without invented rests or arbitrary tie assignment."""
from collections import defaultdict
from .written_continuity import written_continuity


def dcml_written_continuity(data):
    """Project the parsed linear DCML tables onto the shared occupancy sweep.

    Match explicit tie flags only at a unique same-address, same-spelling,
    contiguous boundary on both sides. Unresolved identities remain unknown.
    This adapter observes notes only: uncovered time is not evidence of rest.
    """
    spans = data['spans']
    origin = spans[0]['span_ticks'][0]
    end = spans[-1]['span_ticks'][1] - origin
    excluded = [n['id'] for n in data['notes'] if n['grace'] or n['onset_tick'] == n['release_tick']]
    ordinary = sorted((n for n in data['notes'] if not n['grace'] and n['onset_tick'] < n['release_tick']),
                      key=lambda n: (n['onset_tick'], n['id']))
    incoming, outgoing, other_addresses = defaultdict(list), defaultdict(list), defaultdict(list)

    def boundary(n, tick):
        return (n['staff'], n['voice'], n['midi_key'], n['tpc'], tick)

    for n in ordinary:
        if n['tie'] in ('0', '-1'):
            incoming[boundary(n, n['onset_tick'])].append(n['id'])
        if n['tie'] in ('1', '0'):
            key = boundary(n, n['release_tick'])
            outgoing[key].append(n['id'])
            other_addresses[key[2:]].append(n['id'])
    chain_ids, links, events = {}, [], []
    for n in ordinary:
        uid = n['id']
        attack = n['tie'] not in ('0', '-1')
        chain = uid if attack else None
        if not attack:
            key = boundary(n, n['onset_tick'])
            candidates = sorted(outgoing[key])
            predecessor = candidates[0] if len(candidates) == len(incoming[key]) == 1 else None
            if predecessor is not None:
                chain = chain_ids.get(predecessor)
            links.append({'continuation_id': uid, 'predecessor_candidates': candidates,
                          'competing_continuation_ids': sorted(incoming[key]),
                          'other_address_predecessor_candidates': sorted(set(other_addresses[key[2:]])-set(candidates)),
                          'unique_predecessor_id': predecessor, 'tie_chain_id': chain})
        chain_ids[uid] = chain
        events.append({'id': uid, 'kind': 'pitched', 'line': f"staff:{n['staff']}:voice:{n['voice']}",
                       'onset_tick': n['onset_tick']-origin, 'release_tick': n['release_tick']-origin,
                       'attack': attack, 'tie_chain_id': chain})
    report = written_continuity({'notes': events, 'ticks_per_quarter': data['ticks_per_quarter'],
        'end_tick': end, 'measures': [{'span_ticks': [t-origin for t in s['span_ticks']]} for s in spans]})
    return dict(report, source_origin_tick=origin, tie_links=links, excluded_note_ids=excluded,
                notes_sha256=data.get('notes_sha256'), measures_sha256=data.get('measures_sha256'),
                source_evidence='notes_only; absent intervals are unspecified, not explicit rests; '
                                'observed addresses are not declarations of when a voice exists')
