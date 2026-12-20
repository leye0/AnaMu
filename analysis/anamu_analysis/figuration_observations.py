"""Relate repeated grid profiles and interstitial attacks to source events."""
from collections import Counter
from .figuration_relations import figuration_relations


def figuration_observations(formal_rows, features):
    unit = features['ticks_per_quarter']
    notes = {n['id']:n for n in features['notes']}
    for row in formal_rows:
        spans = row['spans']
        if not spans or (spans[0]['span_ticks'][1]-spans[0]['span_ticks'][0])%unit:
            continue
        for relation in figuration_relations([s['attack_profile'] for s in spans],unit):
            i,j,length = (relation[k] for k in ('first_span_index','second_span_index','matched_spans'))
            def describe(start):
                block = spans[start:start+length]
                origin = block[0]['span_ticks'][0]
                ids = [uid for span in block for uid in span['note_ids']]
                anchors = [uid for uid in ids if (notes[uid]['onset_tick']-origin)%unit == 0]
                anchor_set = set(anchors)
                interstitial = [uid for uid in ids if uid not in anchor_set]
                return {'span_ticks':[origin,block[-1]['span_ticks'][1]],'anchor_note_ids':anchors,
                        'interstitial_note_ids':interstitial}
            first,second = describe(i),describe(j)
            def commands(occ,field):
                return Counter((notes[uid]['onset_tick']-occ['span_ticks'][0],notes[uid]['midi_key'],notes[uid][field])
                               for uid in occ['anchor_note_ids'])
            ambiguous = any(w['kind'] in {'unmatched_attack','unmatched_release','overlapping_same_key'} for w in features['warnings'])
            yield dict(relation,source_partition=row['source_partition'],first=first,second=second,
                       anchor_velocities_equal=commands(first,'velocity')==commands(second,'velocity'),
                       anchor_durations_equal=None if ambiguous else commands(first,'key_duration_ticks')==commands(second,'key_duration_ticks'),
                       span_ticks=[first['span_ticks'][0],second['span_ticks'][1]])
