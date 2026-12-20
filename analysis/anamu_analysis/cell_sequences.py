"""Adjacent cell transformations and their harmonic evidence."""
from bisect import bisect_left, bisect_right
from fractions import Fraction
from itertools import chain
from .phrase_relations import pattern_relation
from .cadential_relations import cadential_arrivals
from .tonal_relations import collection


def displacement_kind(shifts):
    """Distinguish repetition, regular displacement and reversals."""
    nonzero = [d for d in shifts if d]
    if not nonzero:
        return 'stationary_repetition'
    if len(shifts) == 1:
        return 'single_displacement'
    if len(nonzero) != len(shifts):
        return 'displacement_with_repetition'
    if len(set(shifts)) == 1:
        return 'constant_displacement'
    if all(d>0 for d in shifts) or all(d<0 for d in shifts):
        return 'variable_directional_displacement'
    return 'direction_reversal'


def adjacent_cell_runs(cells, scale=None, min_attacks=3):
    """Maximal adjacent runs of complete selected attack patterns.

    Each cell has explicit bounds and separate anchor/interstitial notes.
    This operation neither assigns structural rank nor infers a segmentation.
    """
    shift_field = 'diatonic_shift' if scale else 'chromatic_shift'
    run = []
    for i,(a,b) in enumerate(zip(cells,cells[1:])):
        rel = pattern_relation(a['anchors'],b['anchors'],a['start'],b['start'],scale)
        if len(a['anchors']) < min_attacks or rel is None or rel[shift_field] is None:
            if run:
                yield _describe_run(cells,i-len(run),i+1,run,shift_field)
                run = []
            continue
        run.append(rel)
    if run:
        yield _describe_run(cells,len(cells)-len(run)-1,len(cells),run,shift_field)


def _describe_run(cells,start,end,relations,field):
    shifts = [r[field] for r in relations]
    return {'relation':'adjacent_cell_transformations_candidate',
            'cell_indices':[start,end], 'shift_basis':field, 'shifts':shifts,
            'displacement_kind':displacement_kind(shifts),
            'direction_reversal_observed':any(d>0 for d in shifts) and any(d<0 for d in shifts),
            'stationary_edges':sum(d==0 for d in shifts), 'pair_relations':relations}


def interrupted_cell_runs(cells, scale=None, min_attacks=3, max_skipped=2):
    """Link successive occurrences of one invariant, not inferred missing notes.

    A gap is bounded by a declared number of intervening comparison cells.
    Keep all such cells as evidence; an interrupted return is not automatically
    a continuous sequence, even if displacement per elapsed cell is constant.
    """
    if max_skipped < 1:
        return
    field = 'diatonic_shift' if scale else 'chromatic_shift'
    groups = {}
    for i, cell in enumerate(cells):
        notes = cell['anchors']
        keys = [n['midi_key'] for n in notes]
        if len(keys) < min_attacks or len(set(keys)) < 2:
            continue
        if scale:
            if any(k % 12 not in scale for k in keys):
                continue
            keys = [(k // 12) * len(scale) + scale.index(k % 12) for k in keys]
        signature = (tuple(n['onset_tick']-cell['start'] for n in notes),
                     tuple(k-keys[0] for k in keys))
        groups.setdefault(signature, []).append(i)
    for indices in groups.values():
        runs = [[]]
        for i in indices:
            if runs[-1] and i-runs[-1][-1] > max_skipped+1:
                runs.append([])
            runs[-1].append(i)
        for run in runs:
            steps = [b-a for a,b in zip(run,run[1:])]
            if len(run)<3 or not any(step>1 for step in steps):
                continue
            relations = [pattern_relation(cells[a]['anchors'],cells[b]['anchors'],
                         cells[a]['start'],cells[b]['start'],scale) for a,b in zip(run,run[1:])]
            if any(r is None or r[field] is None for r in relations):
                continue
            result = _describe_run(cells,run[0],run[-1]+1,relations,field)
            rates = [Fraction(d,step) for d,step in zip(result['shifts'],steps)]
            yield dict(result, relation='interrupted_cell_return_candidate',
                       matched_cell_indices=run, skipped_cell_indices=[i for i in range(run[0],run[-1]+1) if i not in run],
                       elapsed_cell_steps=steps, max_skipped_cells_per_edge=max_skipped,
                       displacement_per_elapsed_cell=[str(rate) for rate in rates],
                       constant_displacement_per_elapsed_cell=len(set(rates))==1,
                       continuous_sequence='not_established')


def fragmentation_candidates(cells, scale=None, min_attacks=3):
    """A proper prefix or suffix of a longer preceding pattern recurs.

    Compare only adjacent one/two-cell source windows and complete selected
    target cells; keep both boundary readings when both are compatible.
    A smaller attack count alone is not evidence of fragmentation.
    """
    field = 'diatonic_shift' if scale else 'chromatic_shift'
    for run in adjacent_cell_runs(cells,scale,min_attacks):
        a,b = run['cell_indices']
        target = cells[a]['anchors']
        for width in (1,2):
            if a<width:
                continue
            source = [n for cell in cells[a-width:a] for n in cell['anchors']]
            if len(source)<=len(target):
                continue
            for boundary, fragment in (('prefix',source[:len(target)]),('suffix',source[-len(target):])):
                rel = pattern_relation(fragment,target,fragment[0]['onset_tick'],target[0]['onset_tick'],scale)
                if rel is None or rel[field] is None:
                    continue
                yield dict(run, relation='shorter_cell_fragmentation_candidate',
                           source_cell_indices=[a-width,a], source_anchor_note_ids=[n['id'] for n in source],
                           source_anchor_count=len(source), fragment_anchor_count=len(fragment),
                           fragment_boundary=boundary, source_fragment_relation=rel,
                           progressive_fragmentation_and_formal_function='not_established')


def sequence_observations(frames, lines, features, scales):
    """Search measure-aligned cells on beat and half-beat comparison grids.

    Include a terminal partial measure with its actual coverage distinguished
    from its nominal bounds. Diatonic readings need an observed cadential
    reference in the same meter region; a reference is not an established key.
    """
    meters = {}
    for e in features['time_signature_events']:
        meters.setdefault(e['tick'],set()).add((e['numerator'],e['denominator']))
    if not meters or any(len(v)!=1 for v in meters.values()):
        return
    changes = sorted(meters)
    dates = [f['span'][0] for f in frames]
    arrivals = [a for a in cadential_arrivals(frames) if a['dominant_quality']=='seventh'
                and a['tonic_modes']]
    def at(tick):
        i = bisect_right(dates,tick)-1
        return frames[i] if i>=0 and tick<frames[i]['span'][1] else None
    def evidence(frame):
        return {'span_ticks':frame['span'],'keys':frame['keys'],'note_ids':frame['ids']} if frame else None
    for i,start in enumerate(changes):
        end = changes[i+1] if i+1<len(changes) else features['end_tick']
        numerator,denominator = next(iter(meters[start]))
        if numerator<=0 or denominator<=0 or end<=start:
            continue
        beat = Fraction(4*features['ticks_per_quarter'],denominator)
        if beat.denominator!=1 or beat<=0:
            continue
        beat = int(beat)
        measure = numerator*beat
        refs = {}
        for a in arrivals:
            tick = frames[a['arrival_index']]['span'][0]
            if start<=tick<end:
                for mode in a['tonic_modes']:
                    refs.setdefault((a['candidate_tonic_pc'],mode),[]).append(tick)
        scale_options = [(None,None)] + [(key,sorted(collection(key[0],scales[key[1] if key[1]=='major' else 'natural_minor']))) for key in sorted(refs)]
        for line,notes in lines.items():
            onsets = [n['onset_tick'] for n in notes]
            seen = set()
            for grid in [beat]+([beat//2] if beat%2==0 else []):
                cells = []
                for origin in range(start,end,measure):
                    stop = min(origin+measure,end)
                    ns = notes[bisect_left(onsets,origin):bisect_left(onsets,stop)]
                    anchors = [n for n in ns if (n['onset_tick']-origin)%grid==0]
                    extra = [n for n in ns if (n['onset_tick']-origin)%grid!=0]
                    cells.append({'start':origin,'end':stop,'nominal_end':origin+measure,
                                  'anchors':anchors,'interstitial':extra})
                chromatic = set()
                for key,scale in scale_options:
                    for rel in chain(adjacent_cell_runs(cells,scale),
                                     interrupted_cell_runs(cells,scale),
                                     fragmentation_candidates(cells,scale)):
                        a,b = rel['cell_indices']
                        fragment = rel.get('source_fragment_relation')
                        if not any(rel['shifts']) and fragment is None:
                            continue  # stationary returns are reported elsewhere
                        indices = rel.get('matched_cell_indices',list(range(a,b)))
                        source_indices = rel.get('source_cell_indices')
                        shape = (rel['relation'],tuple(indices),
                                 tuple(source_indices or ()),rel.get('fragment_boundary'))
                        if scale is None:
                            chromatic.add(shape)
                        elif (shape in chromatic
                              and all(r['chromatic_shift'] is not None for r in rel['pair_relations'])
                              and (fragment is None or fragment['chromatic_shift'] is not None)):
                            continue
                        chosen = [cells[i] for i in indices]
                        signature = (rel['shift_basis'],key,rel['relation'],rel.get('fragment_boundary'),
                                     tuple(rel.get('source_anchor_note_ids',())),
                                     tuple(tuple(n['id'] for n in cell['anchors']) for cell in chosen))
                        if signature in seen:
                            continue
                        seen.add(signature)
                        def occurrence(cell):
                            return {'span_ticks':[cell['start'],cell['end']],
                                    'nominal_end_tick':cell['nominal_end'],
                                    'anchor_note_ids':[n['id'] for n in cell['anchors']],
                                    'anchor_keys':[n['midi_key'] for n in cell['anchors']],
                                    'interstitial_note_ids':[n['id'] for n in cell['interstitial']],
                                    'attack_count':len(cell['anchors'])+len(cell['interstitial']),
                                    'initial_sonority':evidence(at(cell['start']))}
                        detail = {}
                        if 'skipped_cell_indices' in rel:
                            detail['skipped_occurrences'] = [occurrence(cells[j]) for j in rel['skipped_cell_indices']]
                        if source_indices:
                            detail['source_occurrences'] = [occurrence(c) for c in cells[source_indices[0]:source_indices[1]]]
                        yield dict(rel, source_line=line,
                                   span_ticks=[cells[source_indices[0]]['start'] if source_indices else chosen[0]['start'],chosen[-1]['end']],
                                   comparison_grid_ticks=grid, encoded_beat_ticks=beat,
                                   occurrences=[occurrence(cell) for cell in chosen],
                                   scale_reference=None if key is None else {'tonic_pc':key[0],'mode':key[1],
                                       'supporting_arrival_ticks':refs[key]},
                                   harmonic_sequence_and_modulation='not_established', **detail)
