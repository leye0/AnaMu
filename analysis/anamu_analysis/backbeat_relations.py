"""Backbeat geometry, accent support and independent contextual axes."""
from bisect import bisect_left,bisect_right
from collections import defaultdict
from fractions import Fraction
from .accent_evidence import contrast
from .percussion_relations import measure_grid
from .swing_relations import nominal_pairs
from .local_performance import clock_for
from .tempo_relations import rational


def pulse_level_backbeats(features):
    """Evaluate the existing snare relation at neighboring beat levels.

    Four candidate beats may occupy half, one or two written 4/4 measures.
    These are explicit metrical hypotheses, never changes to source tempo
    or assertions of a listener's beat. The same geometric evaluator serves
    existing/proposed drum parts without a second set of musical rules.
    """
    if features.get('profile_declared') != 'gm1':
        return
    ppq = features['ticks_per_quarter']
    grid = measure_grid(features)
    clock = clock_for(features)
    snares = defaultdict(list)
    for note in features['notes']:
        if note['channel'] == 9 and note['midi_key'] in (38, 40):
            snares[(note['track'], note['channel'], note['midi_key'])].append(note)
    for notes in snares.values():
        notes.sort(key=lambda note: (note['onset_tick'], note['id']))
    dates = {key: [note['onset_tick'] for note in notes] for key, notes in snares.items()}
    for i, bar in enumerate(grid):
        if bar['partial'] or bar['signature'] != [4, 4]:
            continue
        a, b = bar['span_ticks']
        windows = [(a, b, Fraction(ppq), [i])]
        windows += [(start, start + 2 * ppq, Fraction(ppq, 2), [i])
                    for start in (a, a + 2 * ppq)]
        if i + 1 < len(grid):
            following = grid[i + 1]
            if (not following['partial'] and following['signature'] == [4, 4]
                    and following['span_ticks'][0] == b):
                windows.append((a, following['span_ticks'][1], Fraction(2 * ppq), [i, i + 1]))
        for start, end, beat, parents in windows:
            for key, notes in sorted(snares.items()):
                local = notes[bisect_left(dates[key], start):bisect_left(dates[key], end)]
                if not local:
                    continue
                evidence = backbeat_candidates(local, start, beat)
                candidates = [{"pattern": row['pattern'], "support": row['support'],
                    "dominant_relative_ticks": [rational(t) for t in row['dominant_relative_ticks']],
                    "candidate_beat_phases": row['dominant_quarter_phases'],
                    "dominant_note_ids": row['dominant_ids'], "other_note_ids": row['other_ids'],
                    "velocity_contrast": row['velocity_contrast']} for row in evidence['candidates']]
                bpm = ([round(float(Fraction(60_000_000) / clock.between(start + j * beat, start + (j + 1) * beat)), 6)
                        for j in range(4)] if clock else None)
                yield {"kind": "pulse_level_backbeat_context", "span_ticks": [start, end],
                    "source_measure_indices": parents, "source_signature": [4, 4],
                    "candidate_meter": [4, 4], "beat_to_written_quarter_ratio": rational(beat / ppq),
                    "candidate_beat_ticks": rational(beat), "candidate_beat_bpm": bpm,
                    "snare_source": list(key), "attack_count": len(local),
                    "source_note_ids": [note['id'] for note in local], "candidates": candidates,
                    "status": "supported_geometry" if candidates else "no_supported_geometry_at_this_level",
                    "perceived_beat": "not_selected"}


def backbeat_candidates(notes,start,ppq):
    """Exact dominant two-quarter pair or singleton on an explicit 4/4 bar.

    Strict same-source velocity separation or exclusive attack positions;
    no fixed MIDI velocity threshold. Cyclic displacement is a class, not
    an inferred direction of movement across the barline.
    """
    groups=defaultdict(list)
    for n in notes:groups[n['onset_tick']-start].append(n)
    dates=sorted(groups)
    out=[]
    def candidate(ts,label,cyclic=None):
        wanted=[n for t in ts for n in groups[t]]
        rest=[n for t in dates if t not in ts for n in groups[t]]
        e=contrast([n['velocity'] for n in wanted],[n['velocity'] for n in rest])
        support='exclusive_attack_positions' if not rest else 'strict_velocity_tier' if e['status']=='supports' else None
        if not support:return
        row={'pattern':label,'dominant_relative_ticks':list(ts),
             'dominant_quarter_phases':[rational(Fraction(t,ppq)) for t in ts],
             'support':support,'velocity_contrast':e,
             'dominant_ids':[n['id'] for n in wanted],'other_ids':[n['id'] for n in rest],
             'dominant_velocities':[n['velocity'] for n in wanted],
             'other_velocities':[n['velocity'] for n in rest]}
        if cyclic is not None:
            row['cyclic_shift_ticks']=cyclic
            # Both directions are equivalent mod 2 quarters. Ordered
            # positions give the direct within-bar alternative separately.
            row['signed_cyclic_alternatives_ticks']=[cyclic-2*ppq,cyclic] if cyclic else [0]
            row['ordered_shift_from_2_4_ticks']=[ts[0]-ppq,ts[1]-3*ppq]
        out.append(row)
    for t in dates:
        if t+2*ppq not in groups:continue
        ts=(t,t+2*ppq)
        shift=(t-ppq)%(2*ppq)
        label='backbeat_2_4' if shift==0 else 'inverted_1_3' if shift==ppq else 'displaced_two_quarter_pair'
        candidate(ts,label,shift)
    if 2*ppq in groups:candidate((2*ppq,),'half_time_3')
    return {'candidates':out,'attack_layout':[{'relative_tick':t,'ids':[n['id'] for n in groups[t]],
                'velocities':[n['velocity'] for n in groups[t]]} for t in dates],
            'unresolved':not out,'perceived_accent':None}


def context_state(notes,start):
    return sorted((n['onset_tick']-start,n['midi_key'],n['velocity']) for n in notes)


def compare_backbeat(before,after,ppq):
    """Separate support, layout, dynamics, subdivisions and other layers."""
    a,b=before['evidence'],after['evidence']
    def layout(e):return [(r['relative_tick'],len(r['ids'])) for r in e['attack_layout']]
    def dynamics(e):return [(r['relative_tick'],sorted(r['velocities'])) for r in e['attack_layout']]
    relations=[]
    for x in a['candidates']:
        for y in b['candidates']:
            p,q=x['dominant_relative_ticks'],y['dominant_relative_ticks']
            offsets=[v-u for u,v in zip(p,q)] if len(p)==len(q) else None
            relations.append({'first_pattern':x['pattern'],'second_pattern':y['pattern'],
                'first_ids':x['dominant_ids'],'second_ids':y['dominant_ids'],
                'dominant_geometry_preserved':p==q,'ordered_offsets_ticks':offsets,
                'cyclic_shift_difference_ticks':(y['cyclic_shift_ticks']-x['cyclic_shift_ticks'])%(2*ppq)
                     if 'cyclic_shift_ticks' in x and 'cyclic_shift_ticks' in y else None,
                'dominant_velocities_preserved':sorted(x['dominant_velocities'])==sorted(y['dominant_velocities']),
                'other_velocities_preserved':sorted(x['other_velocities'])==sorted(y['other_velocities']),
                'dominant_date_count_changed':len(p)!=len(q)})
    return {'snare_attack_geometry_preserved':layout(a)==layout(b),
            'snare_velocity_layout_preserved':dynamics(a)==dynamics(b),
            'kick_commands_preserved':before['kick']==after['kick'],
            'subdivision_ratios_preserved':before['ratios']==after['ratios'] if before['ratios'] and after['ratios'] else None,
            'other_layer_commands_preserved':before['other']==after['other'],
            'quarter_durations_preserved':before['quarter_us']==after['quarter_us'] if before['quarter_us'] is not None and after['quarter_us'] is not None else None,
            'candidate_relations':relations}


def command_key(evidence):
    return tuple((r['relative_tick'],tuple(sorted(r['velocities']))) for r in evidence['attack_layout'])


def geometry_key(evidence):
    return tuple((r['pattern'],tuple(r['dominant_relative_ticks'])) for r in evidence['candidates'])


def backbeat_contexts(features):
    """GM1 command evidence only; no backbeat/timbre assumption for raw MIDI."""
    if features.get('profile_declared')!='gm1':return
    ppq=features['ticks_per_quarter']
    if ppq<=0:return
    clock=clock_for(features)
    by_layer=defaultdict(list)
    for n in features['notes']:
        key=(n['track'],n['channel'],n['midi_key'] if n['channel']==9 else -1)
        by_layer[key].append(n)
    for ns in by_layer.values():ns.sort(key=lambda n:(n['onset_tick'],n['id']))
    ticks={k:[n['onset_tick'] for n in ns] for k,ns in by_layer.items()}
    dates={}
    for k,ns in by_layer.items():
        d=defaultdict(list)
        for n in ns:d[n['onset_tick']].append(n['id'])
        dates[k]=sorted(d.items())
    dticks={k:[t for t,_ in ds] for k,ds in dates.items()}
    history={};last_end=None
    anchors={e['tick'] for e in features['time_signature_events']}
    for bar in measure_grid(features):
        start,end=bar['span_ticks']
        if start!=last_end or start in anchors:history={}
        last_end=end
        if bar['partial'] or bar['signature']!=[4,4]:
            history={};continue
        local={k:ns[bisect_left(ticks[k],start):bisect_left(ticks[k],end)] for k,ns in by_layer.items()}
        ratios=[]
        for k,ds in dates.items():
            if k[1]!=9 or k[2] not in (42,44,46,51,59):continue
            p=nominal_pairs(ds[bisect_left(dticks[k],start):bisect_right(dticks[k],end)],start,end,Fraction(ppq),clock)
            if len(p)==4:ratios.append({'source_layer':list(k),'ratios':[q['ratio'] for q in p]})
        kick=[(list(k),context_state(ns,start)) for k,ns in sorted(local.items()) if ns and k[1]==9 and k[2] in (35,36)]
        for k,ns in sorted(local.items()):
            if k[1]!=9 or k[2] not in (38,40):continue
            if not ns:
                history.pop(k,None);continue
            e=backbeat_candidates(ns,start,ppq)
            current={'span':[start,end],'evidence':e,'ratios':ratios,'kick':kick,
                     'other':[(list(x),context_state(v,start)) for x,v in sorted(local.items()) if x!=k and v],
                     'quarter_us':[rational(clock.between(start+i*ppq,start+(i+1)*ppq)) for i in range(4)] if clock else None}
            h=history.setdefault(k,{'initial':current,'previous':None,'seen':{},'commands_seen':{}})
            previous=h['previous'];key=geometry_key(e)
            comparisons=[]
            refs=[]
            command=command_key(e)
            # Dominant geometry may be unchanged while ghost-note dynamics return.
            # Keep command recurrence distinct from a return of placement.
            if previous:
                refs.append(('previous_measure',previous))
                if h['initial']['span']!=previous['span'] and key!=geometry_key(previous['evidence']):
                    refs.append(('initial_measure',h['initial']))
                if key and key!=geometry_key(previous['evidence']) and key in h['seen']:
                    refs.append(('dominant_geometry_return',h['seen'][key]))
                if key and command!=command_key(previous['evidence']) and command in h['commands_seen']:
                    old=h['commands_seen'][command]
                    refs.append(('snare_command_return',old))
            for label,old in refs:
                comparisons.append({'reference_kind':label,'reference_span_ticks':old['span'],
                                    **compare_backbeat(old,current,ppq)})
            if key:
                h['seen'][key]=current
                h['commands_seen'][command]=current
            h['previous']=current
            yield {'kind':'backbeat_placement_context','span_ticks':[start,end],
                   'snare_source':list(k),'evidence':e,'subdivision_sources':ratios,
                   'kick_layout':kick,'quarter_durations_us':current['quarter_us'],
                   'comparisons':comparisons,'style':None,'perceived_meter':None}
