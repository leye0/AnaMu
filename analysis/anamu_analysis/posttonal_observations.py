"""Evidence adapters for post-tonal pitch relations, without inferred segmentation."""
from bisect import bisect_right
from collections import defaultdict
from itertools import combinations

from .pitch_class_relations import (describe_collection, collection_relation,
                                    collection_memberships, ordered_relation, ordered_class)
from .melodic_relations import split_at_extended_silences


def _note_evidence(notes, span):
    return {'span_ticks': list(span), 'note_ids': [n['id'] for n in notes],
            'attack_count': len(notes), 'collection': describe_collection(n['midi_key'] for n in notes),
            'register': [min(n['midi_key'] for n in notes), max(n['midi_key'] for n in notes)] if notes else None,
            'attack_dates_ticks': [n['onset_tick'] for n in notes]}


def _ordered(notes):
    return all(a['onset_tick']<b['onset_tick'] for a,b in zip(notes,notes[1:]))


def frame_descriptions(segments):
    """Describe active-key collections independently of chord function."""
    for frames in segments:
        for frame in frames:
            description = describe_collection(frame['keys'])
            if description['cardinality']>=3:
                yield {'span_ticks':frame['span'], 'frame':frame, 'collection':description}


def frame_relations(segments):
    """Successive key-down sets, allowing a short explicitly measured gap."""
    previous = None
    for frames in segments:
        for b in frames:
            a, previous = previous, b
            if a is None:
                continue
            gap = b['span'][0]-a['span'][1]
            if not 0<=gap<=min(a['span'][1]-a['span'][0],b['span'][1]-b['span'][0]):
                continue
            relation = collection_relation(a['keys'], b['keys'])
            if min(relation['source']['cardinality'],relation['target']['cardinality'])<3:
                continue
            if not relation['transformations'] and not relation['z_related']:
                continue
            yield {'span_ticks':[a['span'][0],b['span'][1]], 'relation':relation,
                   'source_frame':a, 'target_frame':b, 'interframe_silence_ticks':gap,
                   'shared_note_ids':sorted(set(a['ids']) & set(b['ids'])),
                   'same_collection': relation['source']['pitch_classes']==relation['target']['pitch_classes'],
                   'same_registered_keys': a['keys']==b['keys']}


def measure_relations(rows, features):
    """Use existing meter-aligned source profiles, not inferred phrases."""
    by_id = {n['id']:n for n in features['notes']}
    regions = defaultdict(list)
    for row in rows:
        regions[tuple(row['span_ticks'])].append(row)
        part = row['source_partition']
        spans = row['spans']
        for a,b in zip(spans,spans[1:]):
            an,bn = ([by_id[uid] for uid in s['note_ids']] for s in (a,b))
            rel = collection_relation((n['midi_key'] for n in an),(n['midi_key'] for n in bn))
            if min(rel['source']['cardinality'],rel['target']['cardinality'])<3:
                continue
            order = ordered_relation([n['midi_key'] for n in an],[n['midi_key'] for n in bn]) if _ordered(an) and _ordered(bn) else None
            yield {'kind':'measure_collection_relation','span_ticks':[a['span_ticks'][0],b['span_ticks'][1]],
                   'source_partition':part,'source_partial_grid_span':a.get('partial_grid_span',False),
                   'target_partial_grid_span':b.get('partial_grid_span',False),'source':_note_evidence(an,a['span_ticks']),
                   'target':_note_evidence(bn,b['span_ticks']), 'relation':rel, 'ordered_relation':order,
                   'same_relative_attack_dates': [n['onset_tick']-a['span_ticks'][0] for n in an]==[n['onset_tick']-b['span_ticks'][0] for n in bn]}
    # The same absolute measure may contain several layers. Do not treat a
    # layer collection as the aggregate of the entire texture.
    for rows in regions.values():
        previous = None
        for i, span in enumerate(rows[0]['spans']):
            lo,hi = span['span_ticks']
            layers = []
            notes = []
            for row in rows:
                selected = [by_id[uid] for uid in row['spans'][i]['note_ids']]
                notes.extend(selected)
                if selected:
                    layers.append(dict(_note_evidence(selected,(lo,hi)),source_partition=row['source_partition'],
                                       memberships=collection_memberships(n['midi_key'] for n in selected)))
            memberships = collection_memberships(n['midi_key'] for n in notes)
            keys = [n['midi_key'] for n in notes]
            if memberships or any(layer['memberships'] for layer in layers):
                yield {'kind':'measure_collection_membership','span_ticks':[lo,hi],
                       'aggregate':_note_evidence(sorted(notes,key=lambda n:(n['onset_tick'],n['id'])),(lo,hi)),
                       'layers':layers,'memberships':memberships,'partial_grid_span':span.get('partial_grid_span',False),
                       'previous_measure_relation':collection_relation(previous,keys) if previous else None,
                       'scope':'attacks within the measure; held notes from earlier measures excluded'}
            previous = keys


def row_relations(rows, lines):
    """Compare 12 consecutive attacks anchored at the first attack of a measure.

    Monophonic source lines and complete explicit measures only. A window is
    not a discovered row boundary; overlapping windows remain alternatives.
    """
    by_region = defaultdict(list)
    for row in rows:
        part = row['source_partition']
        key = f"track:{part['track']}:channel:{part['channel']}"
        if key not in lines:
            continue
        line = lines[key]
        indices = {n['id']:i for i,n in enumerate(line)}
        for span in row['spans']:
            if span.get('partial_grid_span') or not span['note_ids']:
                continue
            start = indices[span['note_ids'][0]]
            notes = line[start:start+12]
            if len(notes)!=12 or notes[-1]['release_tick']>row['span_ticks'][1]:
                continue
            if any(b['onset_tick']-a['release_tick']>max(a['key_duration_ticks'],b['key_duration_ticks']) for a,b in zip(notes,notes[1:])):
                continue
            if len({n['midi_key']%12 for n in notes})!=12:
                continue
            by_region[tuple(span['span_ticks'])].append((key,notes))
    for anchor, windows in sorted(by_region.items()):
        for (line_a,a),(line_b,b) in combinations(windows,2):
            relation = ordered_relation([n['midi_key'] for n in a],[n['midi_key'] for n in b])
            yield {'span_ticks':[min(a[0]['onset_tick'],b[0]['onset_tick']),max(a[-1]['release_tick'],b[-1]['release_tick'])],
                   'anchor_measure_ticks':list(anchor), 'source_line':line_a,'target_line':line_b,
                   'comparison_scope':'same_explicit_measure_cross_source_lines',
                   'source':_note_evidence(a,(a[0]['onset_tick'],a[-1]['release_tick'])),
                   'target':_note_evidence(b,(b[0]['onset_tick'],b[-1]['release_tick'])),
                   'ordered_relation':relation,
                   'same_relative_attack_dates':[n['onset_tick']-a[0]['onset_tick'] for n in a]==[n['onset_tick']-b[0]['onset_tick'] for n in b]}


def row_recurrences(lines):
    """Exact non-overlapping 12-attack T/I/R/RI recurrences within a line.

    Every consecutive window is eligible, not only downbeats. The nearest
    preceding disjoint equivalent window is retained; overlapping alternatives
    are not a segmentation into a unique row series.
    """
    for line,notes in sorted(lines.items()):
        history = defaultdict(lambda: ([],[]))
        for run in split_at_extended_silences(notes):
            for i in range(len(run)-11):
                target = run[i:i+12]
                keys = [n['midi_key'] for n in target]
                if len({k%12 for k in keys})!=12:
                    continue
                ends,windows = history[ordered_class(keys)]
                j = bisect_right(ends,target[0]['onset_tick'])-1
                if j>=0:
                    source = windows[j]
                    relation = ordered_relation([n['midi_key'] for n in source],keys)
                    yield {'span_ticks':[source[0]['onset_tick'],target[-1]['release_tick']],
                           'source_line':line,'target_line':line,'comparison_scope':'disjoint_same_source_line_windows',
                           'source':_note_evidence(source,(source[0]['onset_tick'],source[-1]['release_tick'])),
                           'target':_note_evidence(target,(target[0]['onset_tick'],target[-1]['release_tick'])),
                           'ordered_relation':relation,
                           'same_relative_attack_dates':[n['onset_tick']-source[0]['onset_tick'] for n in source]==[n['onset_tick']-target[0]['onset_tick'] for n in target]}
                ends.append(target[-1]['release_tick'])
                windows.append(target)
