"""Compare source-layer exchanges using existing formal attack observations."""
from collections import Counter, defaultdict
from .relay_relations import exchange_relations


def relay_observations(formal_rows, features):
    regions = defaultdict(dict)
    notes = {n['id']: n for n in features['notes']}
    ambiguous = any(w['kind'] in {'unmatched_attack', 'unmatched_release', 'overlapping_same_key'}
                    for w in features['warnings'])
    for row in formal_rows:
        part = row['source_partition']
        layer = f"track:{part['track']}:channel:{part['channel']}"
        regions[tuple(row['span_ticks'])][layer] = row['spans']
    for region, layers in regions.items():
        count = len(next(iter(layers.values())))
        bars = [{layer: spans[i]['attack_profile'] for layer, spans in layers.items()}
                for i in range(count)]
        for relation in exchange_relations(bars):
            i, j, length = (relation[k] for k in ('first_span_index', 'second_span_index', 'matched_spans'))
            a,b = relation['exchanged_layers']
            def occurrence(layer, start):
                spans = layers[layer][start:start+length]
                return {'layer': layer, 'span_ticks': [spans[0]['span_ticks'][0], spans[-1]['span_ticks'][1]],
                        'note_ids': [uid for span in spans for uid in span['note_ids']]}
            def commands(occ, field):
                origin = occ['span_ticks'][0]
                return Counter((notes[uid]['onset_tick']-origin, notes[uid]['midi_key'], notes[uid][field])
                               for uid in occ['note_ids'])
            correspondences = []
            for left,right in [(a,b),(b,a)]+[(layer,layer) for layer in relation['unchanged_active_layers']]:
                first, second = occurrence(left,i), occurrence(right,j)
                correspondences.append({'first': first, 'second': second, 'attack_count': len(first['note_ids']),
                    'velocity_commands_equal': commands(first,'velocity') == commands(second,'velocity'),
                    'key_durations_equal': None if ambiguous else commands(first,'key_duration_ticks') == commands(second,'key_duration_ticks')})
            yield dict(relation, correspondences=correspondences,
                       span_ticks=[correspondences[0]['first']['span_ticks'][0],correspondences[0]['second']['span_ticks'][1]],
                       region_span_ticks=list(region))
