"""Adjacent cell transformations and their harmonic evidence."""
from bisect import bisect_left, bisect_right
from fractions import Fraction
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
                    for rel in adjacent_cell_runs(cells,scale):
                        a,b = rel['cell_indices']
                        if not any(rel['shifts']):
                            continue  # exact repetition is already reported elsewhere
                        if scale is None:
                            chromatic.add((a,b))
                        elif (a,b) in chromatic and all(r['chromatic_shift'] is not None for r in rel['pair_relations']):
                            # The chromatic relation already describes this exact run;
                            # retain diatonic runs only when they add coverage or evidence.
                            continue
                        chosen = cells[a:b]
                        signature = (rel['shift_basis'],key,tuple(tuple(n['id'] for n in cell['anchors']) for cell in chosen))
                        if signature in seen:
                            continue
                        seen.add(signature)
                        occurrences = []
                        for cell in chosen:
                            occurrences.append({'span_ticks':[cell['start'],cell['end']],
                                                'nominal_end_tick':cell['nominal_end'],
                                                'anchor_note_ids':[n['id'] for n in cell['anchors']],
                                                'anchor_keys':[n['midi_key'] for n in cell['anchors']],
                                                'interstitial_note_ids':[n['id'] for n in cell['interstitial']],
                                                'attack_count':len(cell['anchors'])+len(cell['interstitial']),
                                                'initial_sonority':evidence(at(cell['start']))})
                        yield dict(rel, source_line=line, span_ticks=[chosen[0]['start'],chosen[-1]['end']],
                                   comparison_grid_ticks=grid, encoded_beat_ticks=beat, occurrences=occurrences,
                                   scale_reference=None if key is None else {'tonic_pc':key[0],'mode':key[1],
                                       'supporting_arrival_ticks':refs[key]},
                                   harmonic_sequence_and_modulation='not_established')
