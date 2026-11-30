"""Select literal unique attack extrema at the existing measure anchors."""
from .register_relations import anchor_exchange_relations


def register_observations(formal_rows, features):
    if any(w['kind'] in {'unmatched_attack','unmatched_release','overlapping_same_key'}
           for w in features['warnings']):
        return
    notes = {n['id']: n for n in features['notes']}
    for row in formal_rows:
        spans = row['spans']
        anchors = []
        for span in spans:
            start = span['span_ticks'][0]
            group = sorted((notes[uid] for uid in span['note_ids'] if notes[uid]['onset_tick']==start),
                           key=lambda n: n['midi_key'])
            if (len(group)<2 or group[0]['midi_key']==group[1]['midi_key']
                    or group[-1]['midi_key']==group[-2]['midi_key']
                    or any(n['release_tick'] is None or n['release_tick']<=start for n in (group[0],group[-1]))):
                anchors.append(None)
            else:
                anchors.append((group[0],group[-1]))
        for relation in anchor_exchange_relations(anchors):
            i,j,count = (relation[k] for k in ('first_span_index','second_span_index','matched_anchors'))
            yield dict(relation,source_partition=row['source_partition'],
                       first_span_ticks=[spans[i]['span_ticks'][0],spans[i+count-1]['span_ticks'][1]],
                       second_span_ticks=[spans[j]['span_ticks'][0],spans[j+count-1]['span_ticks'][1]],
                       span_ticks=[spans[i]['span_ticks'][0],spans[j+count-1]['span_ticks'][1]])
