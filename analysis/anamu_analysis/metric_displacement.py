"""Conditional attack and held-note displacement on explicit metric hierarchies."""
from bisect import bisect_left, bisect_right
from collections import defaultdict
from fractions import Fraction
from .metric_hierarchy import metric_hierarchy
from .percussion_relations import measure_grid
from .accent_evidence import contrast
from .grouping_transitions import observed_groupings
from .contrapuntal_relations import grid_position, ornament_relations


def fine_levels(eighth_levels):
    """Refine the established hierarchy; inserted sixteenths are below eighths."""
    return tuple(v for level in eighth_levels for v in (level+1, 0))


def displacement_reading(notes, start, step, levels, following_bars=0,
                         gates_reliable=True):
    """Evaluate one explicitly proposed repeating hierarchy on a source layer.

    Only attacks in the first bar are targets. Later observed complete bars
    allow a held event to cross a boundary; no projection beyond that scope.
    Half-open note intervals: release exactly at a point is not a crossing.
    Other attacks in the same source are not inferred to be the same voice.
    Off-grid attack dates are retained but assigned no metric rank.
    """
    if step <= 0 or not levels or following_bars < 0:
        raise ValueError('positive grid, nonempty hierarchy, nonnegative extent required')
    count = len(levels)
    end = start+step*count
    scope_end = end+step*count*following_bars
    dates = defaultdict(list)
    for n in notes:
        if start <= n['onset_tick'] < scope_end:
            dates[n['onset_tick']].append(n['id'])
    attacks, held, off_grid, unpaired = [], [], [], []
    for n in notes:
        onset = n['onset_tick']
        if not start <= onset < end:
            continue
        pos = Fraction(onset-start)/step
        if pos.denominator != 1:
            off_grid.append(n['id'])
            continue
        slot = int(pos)
        strength = levels[slot]
        attacks.append({'note_id':n['id'],'tick':onset,'slot':slot,'strength':strength})
        release = n.get('release_tick')
        if not gates_reliable or release is None or release <= onset:
            unpaired.append(n['id'])
            continue
        crossed = []
        stop = min(Fraction(release), scope_end)
        for j in range(slot+1, count*(following_bars+1)):
            tick = start+j*step
            if tick >= stop:
                break
            if levels[j%count] <= strength:
                continue
            crossed.append({'tick':int(tick) if tick.denominator == 1 else
                                   [tick.numerator,tick.denominator],
                            'strength':levels[j%count], 'bar_offset':j//count,
                            'same_source_attack_ids':dates.get(tick,[])})
        if crossed:
            held.append({'note_id':n['id'],'onset_tick':onset,'release_tick':release,
                         'onset_strength':strength,'crossed_stronger_points':crossed,
                         'unarticulated_points':[p for p in crossed if not p['same_source_attack_ids']],
                         'truncated_at_scope':release>scope_end})
    return {'attacks':attacks,'held_displacements':held,'off_grid_note_ids':off_grid,
            'release_unavailable_or_excluded_ids':unpaired}


def _candidates(signature, count, eighth_slots):
    # Reuse the engine's conventional and alternative metric readings.
    seen=set()
    for reading in metric_hierarchy(signature,eighth_slots,1,0):
        if len(reading['slot_strengths']) == count:
            levels=fine_levels(reading['slot_strengths'])
            seen.add(levels)
            yield {'groups':reading['groups'], 'group_unit':'eighth',
                   'conventional_for_signature':reading['conventional_for_signature'],
                   'slot_strengths':list(levels)}
    grids=[(1,eighth_slots)]
    if signature[1]==4 and count%2==0 and not any(eighth_slots[1::2]):
        grids.append((2,eighth_slots[::2]))
    for scale, slots in grids:
        for reading in observed_groupings(slots):
            starts={s*scale for s in reading['group_starts']}
            levels=fine_levels([2 if i==0 else 1 if i in starts else 0 for i in range(count)])
            if levels in seen:
                continue
            seen.add(levels)
            yield {'groups':reading['groups'],'group_unit':'eighth' if scale==1 else 'quarter',
                   'conventional_for_signature':False,'slot_strengths':list(levels)}


def displacement_observations(features):
    """Complete /4 and /8 bars, rational sixteenths, source partitions.

    An alternative hierarchy repeated into contiguous same-signature bars is
    a conditional reading, not an assertion of unchanging performed accents.
    No crossing hierarchy is inferred over a signature change or partial bar.
    """
    ppq = features['ticks_per_quarter']
    if ppq <= 0:
        return
    step = Fraction(ppq,4)
    spans = measure_grid(features)
    notes = features['notes']
    layers = defaultdict(list)
    gm = features.get('profile_declared') == 'gm1'
    reliable = not any(w['kind'] in {'overlapping_same_key','unmatched_attack','unmatched_release'}
                       for w in features.get('warnings',[]))
    all_dates=defaultdict(list)
    for n in notes:
        key=(n['track'],n['channel'],n['midi_key'] if gm and n['channel']==9 else -1)
        layers[key].append(n)
        all_dates[n['onset_tick']].append((key,n['id']))
    for ns in layers.values():
        ns.sort(key=lambda n:(n['onset_tick'],n['id']))
    indices={k:[n['onset_tick'] for n in ns] for k,ns in layers.items()}
    anchors={s['tick'] for s in features['time_signature_events']}
    region_end=[i+1 for i in range(len(spans))]
    for i in range(len(spans)-2,-1,-1):
        a,b=spans[i],spans[i+1]
        if (not a['partial'] and not b['partial'] and a['signature']==b['signature'] and
                a['span_ticks'][1]==b['span_ticks'][0] and b['span_ticks'][0] not in anchors):
            region_end[i]=region_end[i+1]
    for i,span in enumerate(spans):
        start,end=span['span_ticks']
        signature=span['signature']
        if span['partial'] or signature[1] not in (4,8):
            continue
        count=Fraction(end-start,ppq)*2
        if count.denominator!=1 or not 2<=count<=12:
            continue
        count=int(count)
        # The latest explicit signature event is an anchor even if the value
        # repeats. Do not bridge a newly declared origin.
        next_i=region_end[i]
        scope_end=spans[next_i-1]['span_ticks'][1]
        for key, ns in sorted(layers.items()):
            ts=indices[key]
            lo,mid=bisect_left(ts,start),bisect_left(ts,end)
            if lo==mid:
                continue
            targets=ns[lo:mid]
            # Only examine the continuation up to the last observed release
            # of the target notes, not every note in the rest of the piece.
            max_release=max([end]+[n['release_tick'] for n in targets
                                  if n.get('release_tick') is not None])
            bars=min(next_i-i-1,max(0,(max_release-start-1)//(end-start)))
            bound=min(scope_end,end+bars*(end-start))
            selected=ns[lo:bisect_left(ts,bound)]
            eighth_slots=[[] for _ in range(count)]
            for n in targets:
                slot=Fraction(n['onset_tick']-start,ppq)*2
                if slot.denominator==1:
                    eighth_slots[int(slot)].append(n['velocity'])
            readings=[]
            # Do not use observed grouping support from an eighth subset
            # if a finer/off-grid attack was omitted.
            exact_eighth=all(Fraction(n['onset_tick']-start,ppq)*2 % 1==0 for n in targets)
            for reading in _candidates(signature,count,eighth_slots if exact_eighth else [[] for _ in range(count)]):
                value=displacement_reading(selected,start,step,reading['slot_strengths'],bars,
                                            reliable and key[1]!=9)
                for hold in value['held_displacements']:
                    for point in hold['crossed_stronger_points']:
                        tick=point['tick']
                        if isinstance(tick,int):
                            point['other_source_attack_ids']=[uid for layer,uid in all_dates.get(tick,[]) if layer!=key]
                        else:
                            point['other_source_attack_ids']=[]
                # Encoded velocity evidence is assessed only on the exact
                # refined lattice, not a silently quantized subset.
                if value['off_grid_note_ids']:
                    tier=None
                else:
                    high=[n['velocity'] for n in targets if reading['slot_strengths'][int(Fraction(n['onset_tick']-start)/step)]>=2]
                    low=[n['velocity'] for n in targets if reading['slot_strengths'][int(Fraction(n['onset_tick']-start)/step)]<2]
                    tier=contrast(high,low)
                readings.append({**reading,**value,'velocity_group_contrast':tier})
            if readings:
                yield {'kind':'metric_displacement_context','span_ticks':[start,bound],
                       'attack_window_ticks':[start,end],'signature':signature,
                       'grid_step_ticks':[step.numerator,step.denominator],
                       'source_layer':list(key),'following_complete_bars':bars,
                       'readings':readings}


def ornament_accent_evidence(a, b, c, candidate, notes, rank_lookup):
    """Describe the physical commands and metric relation, not heard accent.

    Compare ranks only within a single unchanged explicit hierarchy. Do not
    combine independent choices across windows into a fictitious reading.
    The bass-relative frame change is not a classification of tonal function.
    """
    patient = notes[candidate['note_ids'][1]]
    resolution = notes[candidate['note_ids'][2]]
    line = candidate['upper_line']
    onset, dissonance, arrival = patient['onset_tick'], b['span'][0], c['span'][0]
    # A frame may change because of release rather than an attack.
    def event(frame, tick):
        ids = list(frame['line_note_ids'].values())
        attacks = [uid for uid in ids if notes[uid]['onset_tick'] == tick]
        return {'tick': tick, 'active_note_ids': ids, 'attacking_note_ids': attacks,
                'patient_attacks': frame['line_note_ids'][line] in attacks,
                'distinct_active_pitches': sorted(set(frame['lines'].values()))}
    rb, rc = rank_lookup(dissonance), rank_lookup(arrival)
    def key(r):
        return (tuple(r['slot_strengths']), r['conventional_for_signature'],
                r['meter_region_anchor_tick'])
    end = {key(r):r for r in rc}
    comparisons = []
    for r in rb:
        q = end.get(key(r))
        if q is None:
            continue
        delta = q['strength'] - r['strength']
        comparisons.append({'slot_strengths':r['slot_strengths'],
            'conventional_for_signature':r['conventional_for_signature'],
            'meter_region_anchor_tick':r['meter_region_anchor_tick'],
            'dissonance_strength':r['strength'], 'resolution_strength':q['strength'],
            'relation':'resolution_weaker' if delta<0 else
                       'resolution_stronger' if delta>0 else 'equal_rank'})
    return {'preparation_frame':event(a,a['span'][0]),
            'dissonance_frame':event(b,dissonance), 'resolution_frame':event(c,arrival),
            'patient_held_at_dissonance':onset<dissonance,
            'patient_velocity':patient['velocity'], 'resolution_velocity':resolution['velocity'],
            'velocity_delta_resolution_minus_dissonant_note':resolution['velocity']-patient['velocity'],
            'dissonance_frame_ticks':b['span'][1]-dissonance,
            'resolution_frame_ticks':c['span'][1]-arrival,
            'patient_ticks_before_dissonance':dissonance-onset,
            'metric_rank_comparisons':comparisons,
            'perceived_accent':{'status':'unknown','requires':'listener_evidence',
                'reason':'metric rank, attack commands, velocity and frame duration are distinct proxies'}}


def ornament_metric_context(segments, features, profiles):
    """Relate the existing contrapuntal candidates to fine metric readings.

    A dissonance onset is the start of its sonority frame, not necessarily
    the attack of the dissonant note. Do not classify harmony or perception.
    """
    by_window=defaultdict(dict)
    for p in profiles:
        key=tuple(p['attack_window_ticks'])
        for r in p['readings']:
            by_window[key][tuple(r['slot_strengths'])]=r['conventional_for_signature']
    windows=sorted(by_window)
    starts=[w[0] for w in windows]
    notes={n['id']:n for n in features['notes']}
    meter_anchors=sorted({s['tick'] for s in features['time_signature_events']})
    step=Fraction(features['ticks_per_quarter'],4)
    if step<=0:
        return
    def ranks(tick):
        i=bisect_right(starts,tick)-1
        if i<0 or tick>=windows[i][1]:
            return []
        pos=Fraction(tick-windows[i][0])/step
        if pos.denominator!=1:
            return []
        anchor_index=bisect_right(meter_anchors,tick)-1
        if anchor_index<0:
            return []
        return [{'slot_strengths':list(levels),'conventional_for_signature':conv,
                 'meter_region_anchor_tick':meter_anchors[anchor_index],
                 'slot':int(pos),'strength':levels[int(pos)]}
                for levels,conv in sorted(by_window[windows[i]].items())]
    for segment in segments:
        for a,b,c in zip(segment,segment[1:],segment[2:]):
            if a['span'][1]!=b['span'][0] or b['span'][1]!=c['span'][0]:
                continue
            tick=b['span'][0]
            metric=grid_position(tick,features['ticks_per_quarter'],features['time_signature_events'])
            for candidate in ornament_relations(a,b,c,metric):
                note=notes[candidate['note_ids'][1]]
                yield {'kind':'ornament_metric_context','span_ticks':[a['span'][0],c['span'][1]],
                       'candidate':candidate,'dissonant_note_attack_tick':note['onset_tick'],
                       'dissonance_tick':tick,'resolution_tick':c['span'][0],
                       'attack_ranks':ranks(note['onset_tick']),
                       'dissonance_ranks':ranks(tick),'resolution_ranks':ranks(c['span'][0]),
                       'accent_evidence':ornament_accent_evidence(a,b,c,candidate,notes,ranks)}
