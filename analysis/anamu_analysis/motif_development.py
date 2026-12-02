"""Relations between selected motif realizations and measured cyclic processes.

A measure is a search window, not a theme boundary. No quantization or
perceptual, historical or compositional intent is inferred.
"""
from collections import Counter, defaultdict
from fractions import Fraction
from itertools import combinations, groupby


def compare_prefixes(a, b, min_attacks=3):
    """Maximal corresponding heads under a single signed pitch translation.

    Time and gate changes are evaluated independently; unmatched tails remain
    explicit. This is a relation between realizations, not a motif classifier.
    """
    if min(len(a), len(b)) < min_attacks:
        return
    for sign in (1, -1):
        offset = b[0]['midi_key'] - sign*a[0]['midi_key']
        n = 0
        for x, y in zip(a, b):
            if y['midi_key'] != sign*x['midi_key'] + offset:
                break
            n += 1
        if n < min_attacks or len({x['midi_key'] for x in a[:n]}) < 2:
            continue
        gaps = [[y['onset_tick']-x['onset_tick'] for x,y in zip(s,s[1:n])] for s in (a,b)]
        if any(g <= 0 for seq in gaps for g in seq):
            continue
        ratios = [Fraction(y,x) for x,y in zip(*gaps)]
        scale = ratios[0] if len(set(ratios)) == 1 else None
        if n == len(a) == len(b) and scale is not None:
            continue  # exact affine recurrence belongs to the existing kernel
        def fraction(r):
            return [r.numerator,r.denominator]
        def gates(seq):
            return [x['key_duration_ticks'] for x in seq[:n]]
        yield {'matched_attacks':n, 'pitch_affine_sign':sign, 'pitch_affine_offset':offset,
               'gap_ratios':[fraction(r) for r in ratios],
               'uniform_time_scale':fraction(scale) if scale is not None else None,
               'key_durations':[gates(a),gates(b)],
               'matched_note_ids':[[x['id'] for x in s[:n]] for s in (a,b)],
               'unmatched_tail_ids':[[x['id'] for x in s[n:]] for s in (a,b)],
               'extent_relation':('complete' if n == len(a) == len(b) else
                   'response_extension' if n == len(a) else 'response_truncation' if n == len(b) else 'divergent_tails'),
               'source_pitch_intervals':[y['midi_key']-x['midi_key'] for x,y in zip(a,a[1:n])],
               'response_pitch_intervals':[y['midi_key']-x['midi_key'] for x,y in zip(b,b[1:n])]}


def prefix_observations(formal_rows, lines, max_spans=256):
    """Measure-anchored comparisons within a verified monophonic source layer."""
    for row in formal_rows:
        layer = row['source_partition']
        line = f"track:{layer['track']}:channel:{layer['channel']}"
        if line not in lines:
            continue
        spans = row['spans']
        if len(spans) > max_spans:
            yield {'status':'blocked_span_budget','source_partition':layer,'span_ticks':row['span_ticks'],
                   'span_count':len(spans),'max_spans':max_spans}
            continue
        notes = {x['id']:x for x in lines[line]}
        cells = [[notes[uid] for uid in s['note_ids']] for s in spans]
        for i,j in combinations(range(len(cells)),2):
            for relation in compare_prefixes(cells[i],cells[j]):
                yield dict(relation, status='candidate', source_partition=layer,
                           span_ticks=[spans[i]['span_ticks'][0],spans[j]['span_ticks'][1]],
                           reference_span_ticks=spans[i]['span_ticks'],response_span_ticks=spans[j]['span_ticks'])


def rotation_offsets(reference, candidate, period):
    """All cyclic tick translations preserving the complete attack multiset."""
    if period <= 0 or not reference or len(reference) != len(candidate):
        return []
    if any(not 0 <= x < period for x in (*reference,*candidate)):
        return []
    target = Counter(candidate)
    return sorted(d for d in {(x-reference[0])%period for x in candidate}
                  if Counter((x+d)%period for x in reference) == target)


def cyclic_process(profiles, period):
    """Compare a contiguous series against its first full cycle.

    A constant nonzero modular step between at least three distinct states
    supports a rule candidate. Symmetry, failed matches and unequal holding
    lengths remain visible. The last state may be right censored.
    """
    if len(profiles) < 3 or not profiles[0]:
        return None
    offsets = [rotation_offsets(profiles[0],p,period) for p in profiles]
    if all(o == offsets[0] for o in offsets):
        return None
    states = []
    for key, group in groupby(enumerate(offsets),key=lambda x:tuple(x[1])):
        indices = [i for i,_ in group]
        states.append({'cycle_indices':[indices[0],indices[-1]+1],'offset_candidates_ticks':list(key)})
    unique = all(len(s['offset_candidates_ticks'])==1 for s in states)
    steps = [(b['offset_candidates_ticks'][0]-a['offset_candidates_ticks'][0])%period
             for a,b in zip(states,states[1:])] if unique else []
    holds = [s['cycle_indices'][1]-s['cycle_indices'][0] for s in states]
    distinct = len({tuple(s['offset_candidates_ticks']) for s in states})
    constant = bool(unique and distinct>=3 and steps and len(set(steps))==1 and steps[0])
    hold_equal = len(set(holds[:-1]))==1 and holds[-1]<=holds[0]
    return {'period_ticks':period,'states':states,'steps_ticks_mod_period':steps,'hold_cycles':holds,
            'constant_nonzero_step_candidate':constant,'equal_hold_candidate':hold_equal,
            'stepwise_candidate':constant and hold_equal and holds[0]>1,
            'one_step_per_cycle_candidate':constant and hold_equal and holds[0]==1,
            'unmatched_cycle_indices':[i for i,o in enumerate(offsets) if not o],
            'returned_to_initial_phase':bool(unique and len(states)>1 and offsets[-1]==offsets[0]),
            'last_state_right_censored':True}


def cycle_observations(rows):
    """Use existing rhythmic grid observations, including GM percussion layers."""
    groups = defaultdict(list)
    for row in rows:
        layer = row['source_layer']
        key = (row['meter_anchor_tick'],row['span_ticks'][1]-row['span_ticks'][0],
               layer['track'],layer['channel'],layer['gm_percussion_key'])
        groups[key].append(row)
    for (_,period,*_), items in groups.items():
        items.sort(key=lambda r:r['span_ticks'][0])
        # Do not bridge missing/empty cycles or meter changes.
        for _, run in groupby(enumerate(items),key=lambda x:x[1]['bar_index_in_meter_region']-x[0]):
            selected = [r for _,r in run]
            profiles = [[a['onset_tick']-r['span_ticks'][0] for a in r['attacks']] for r in selected]
            relation = cyclic_process(profiles,period)
            if relation is None:
                continue
            yield dict(relation, source_layer=selected[0]['source_layer'],
                       span_ticks=[selected[0]['span_ticks'][0],selected[-1]['span_ticks'][1]],
                       cycle_note_ids=[[a['note_id'] for a in r['attacks']] for r in selected])
