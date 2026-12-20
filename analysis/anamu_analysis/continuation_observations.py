"""Use existing measure anchors and retain attacks through the actual region end."""
from collections import Counter, defaultdict
from .continuation_relations import continuation_candidates


def continuation_observations(formal_rows, features):
    regions = defaultdict(list)
    for row in formal_rows:
        regions[tuple(row['span_ticks'])].append(row)
    notes = {n['id']:n for n in features['notes']}
    changes = sorted({e['tick'] for e in features['time_signature_events']})
    ambiguous = any(w['kind'] in {'unmatched_attack','unmatched_release','overlapping_same_key'}
                    for w in features['warnings'])
    for region, rows in regions.items():
        start = region[0]
        end = next((t for t in changes if t>start), features['end_tick'])
        by_tick = defaultdict(list)
        layers = set()
        for n in notes.values():
            if start <= n['onset_tick'] < end and n['channel'] != 9:
                layers.add((n['track'],n['channel']))
                by_tick[n['onset_tick']].append((n['track'],n['channel'],n['midi_key'],n['id']))
        groups = []
        for tick, attacks in sorted(by_tick.items()):
            ordered = sorted(attacks)
            groups.append((tick,tuple(a[:3] for a in ordered),[a[3] for a in ordered]))
        anchors = [s['span_ticks'][0] for s in rows[0]['spans']]
        for relation in continuation_candidates(groups, anchors, end):
            for comparison in relation['comparisons']:
                def commands(ids, origin, field):
                    return Counter((notes[uid]['onset_tick']-origin, notes[uid]['track'],
                                    notes[uid]['channel'],notes[uid]['midi_key'],notes[uid][field]) for uid in ids)
                def equal(field):
                    return commands(comparison['matched_reference_ids'],relation['reference_tick'],field) == commands(
                        comparison['matched_return_ids'],comparison['return_tick'],field)
                comparison['matched_velocity_commands_equal'] = equal('velocity')
                comparison['matched_key_durations_equal'] = None if ambiguous else equal('key_duration_ticks')
            yield dict(relation, span_ticks=[start,end], complete_measure_span_ticks=list(region),
                       signature=rows[0]['signature'], source_layers=[{'track':t,'channel':c} for t,c in sorted(layers)])
