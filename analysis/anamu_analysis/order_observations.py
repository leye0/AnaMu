"""Multi-layer measure profiles and evidence for reordered attack runs."""
from collections import Counter, defaultdict
from .order_relations import order_relations


def order_observations(formal_rows, features):
    regions = defaultdict(list)
    for row in formal_rows:
        regions[tuple(row['span_ticks'])].append(row)
    notes = {n['id']:n for n in features['notes']}
    ambiguous = any(w['kind'] in {'unmatched_attack','unmatched_release','overlapping_same_key'}
                    for w in features['warnings'])
    for region, rows in regions.items():
        spans = rows[0]['spans']
        by_span = [[uid for row in rows for uid in row['spans'][i]['note_ids']]
                   for i in range(len(spans))]
        profiles = [tuple(sorted((notes[uid]['onset_tick']-span['span_ticks'][0],
                                  notes[uid]['track'],notes[uid]['channel'],notes[uid]['midi_key'])
                                 for uid in ids)) for span,ids in zip(spans,by_span)]
        for relation in order_relations(profiles):
            i,k = relation['reference_span_indices']
            j,l = relation['response_span_indices']
            def describe(start,end):
                return {'span_ticks':[spans[start]['span_ticks'][0],spans[end-1]['span_ticks'][1]],
                        'note_ids':[uid for ids in by_span[start:end] for uid in ids]}
            def commands(occ,field,shift=0):
                return Counter((notes[uid]['onset_tick']-occ['span_ticks'][0],notes[uid]['track'],
                                notes[uid]['channel'],notes[uid]['midi_key']+shift,notes[uid][field])
                               for uid in occ['note_ids'])
            blocks = []
            for block in relation['blocks']:
                a = describe(i+block['reference_start'],i+block['reference_end'])
                b = describe(j+block['response_start'],j+block['response_end'])
                shift = block['shift_semitones']
                blocks.append(dict(block, reference=a, response=b, attack_count=len(a['note_ids']),
                                   velocity_commands_equal=commands(a,'velocity',shift)==commands(b,'velocity'),
                                   key_durations_equal=None if ambiguous else commands(a,'key_duration_ticks',shift)==commands(b,'key_duration_ticks')))
            yield dict(relation, blocks=blocks, signature=rows[0]['signature'],
                       reference=describe(i,k), response=describe(j,l),
                       span_ticks=[spans[i]['span_ticks'][0],spans[l-1]['span_ticks'][1]],
                       scope='complete measure attack runs; no held-note or formal segmentation claim')
