"""Use existing measure boundaries, preserving multi-layer attack provenance."""
from collections import defaultdict
from .continuation_relations import continuation_candidates


def continuation_observations(formal_rows, features):
    regions = defaultdict(list)
    for row in formal_rows:
        regions[tuple(row['span_ticks'])].append(row)
    notes = {n['id']:n for n in features['notes']}
    for region, rows in regions.items():
        by_tick = defaultdict(list)
        for row in rows:
            for span in row['spans']:
                for uid in span['note_ids']:
                    n = notes[uid]
                    by_tick[n['onset_tick']].append((n['track'],n['channel'],n['midi_key'],uid))
        groups = []
        for tick, attacks in sorted(by_tick.items()):
            ordered = sorted(attacks)
            groups.append((tick,tuple(a[:3] for a in ordered),[a[3] for a in ordered]))
        anchors = [s['span_ticks'][0] for s in rows[0]['spans']]
        for relation in continuation_candidates(groups, anchors, region[1]):
            yield dict(relation, span_ticks=list(region), signature=rows[0]['signature'],
                       source_layers=[row['source_partition'] for row in rows])
