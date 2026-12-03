"""Local dispersion and controlled support comparisons on the R09 reference grid."""
from collections import defaultdict, Counter
from fractions import Fraction
from .tempo_relations import TempoClock
from .tempo_observations import event_groups


def clock_for(features):
    groups=event_groups(features.get('tempo_events',[]),('microseconds_per_quarter',))
    if groups is None or features.get('midi_type')==2:
        return None
    return TempoClock(features['ticks_per_quarter'],
                      [(t,rs[0]['microseconds_per_quarter']) for t,rs in groups.items()])


def physical_offset(event,origin,step,clock):
    """Integrate from nominal slot to actual event, including tempo boundaries."""
    nominal=origin+event['slot']*step
    if clock is None or nominal<0:
        return None
    return clock.between(nominal,event['onset_tick'])


def stats(events,origin,step,ppq,clock):
    from .performance_timing import distribution
    def summarize(values):
        d=distribution(values)
        # Distribution has legacy tick-specific names; use unit-independent keys.
        return {k.removesuffix('_ticks'):v for k,v in d.items()}
    ticks=[Fraction(*e['offset_ticks']) for e in events]
    elapsed=[physical_offset(e,origin,step,clock) for e in events]
    return {'ticks':summarize(ticks),'quarter_fractions':summarize(t/ppq for t in ticks),
            'microseconds':summarize(v for v in elapsed if v is not None) if clock is not None else None,
            'physical_unavailable_count':sum(v is None for v in elapsed)}


def local_timing(profile,start,end,step,slots_per_bar,ppq,clock,bars_per_window=4):
    """Disjoint windows on complete bars, assigned by nominal slot.

    Tied or multiply occupied slots are not independent samples for local
    comparisons. Raw attack-weighted and exclusive statistics remain separate.
    Partial tail is retained separately, never compared to complete windows.
    """
    if bars_per_window<=0 or end<=start:
        raise ValueError('positive extent and window length required')
    occupied=defaultdict(list)
    tied=defaultdict(list)
    for e in profile['assigned']:occupied[e['slot']].append(e)
    for e in profile['ambiguous']:
        for c in e['choices']:tied[c['slot']].append(e['note_id'])
    width=slots_per_bar*bars_per_window
    complete_slots=int(Fraction(end-start)//(step*slots_per_bar))*slots_per_bar
    # The nominal slot at end is outside a half-open region.
    admissible_slots=int(-(-Fraction(end-start)//step))
    windows=[]
    for lo in range(0,admissible_slots,width):
        hi=min(lo+width,admissible_slots)
        complete=hi<=complete_slots and hi-lo==width
        slots=range(lo,hi)
        events=[e for s in slots for e in occupied.get(s,[])]
        unique=[occupied[s][0] for s in slots if len(occupied.get(s,[]))==1 and not tied.get(s)]
        exclusions=[{'slot':s,'assigned_ids':[e['note_id'] for e in occupied.get(s,[])],
                     'tied_ids':tied.get(s,[])} for s in slots if len(occupied.get(s,[]))>1 or tied.get(s)]
        phases=[]
        for phase in sorted({e['slot']%slots_per_bar for e in unique}):
            es=[e for e in unique if e['slot']%slots_per_bar==phase]
            phases.append({'phase':phase,'note_ids':[e['note_id'] for e in es],
                           'statistics':stats(es,start,step,ppq,clock)})
        windows.append({'slot_span':[lo,hi],'span_ticks':[
                [Fraction(start+lo*step).numerator,Fraction(start+lo*step).denominator],
                [Fraction(min(end,start+hi*step)).numerator,Fraction(min(end,start+hi*step)).denominator]],
            'complete_window':complete,'attack_count':len(events),
            'occupied_slots':len({e['slot'] for e in events}),
            'exclusive_count':len(unique),'exclusive_events':unique,
            'excluded_slots':exclusions,'attack_weighted':stats(events,start,step,ppq,clock),
            'exclusive':stats(unique,start,step,ppq,clock),'phase_profiles':phases})
    outside=[e['note_id'] for s,es in occupied.items() if not 0<=s<admissible_slots for e in es]
    outside_ties=sorted({uid for s,ids in tied.items() if not 0<=s<admissible_slots for uid in ids})
    crossing=[]
    if clock is not None:
        for e in profile['assigned']:
            nominal=start+e['slot']*step
            a,z=sorted((nominal,e['onset_tick']))
            # End exactly at a new tempo does not integrate the new segment.
            ts=[t for t in clock.ticks if a<t<z]
            if ts:
                crossing.append({'note_id':e['note_id'],'nominal_tick':[Fraction(nominal).numerator,Fraction(nominal).denominator],
                    'actual_tick':e['onset_tick'],'tempo_boundaries':ts,
                    'offset_ticks':e['offset_ticks'],'offset_us':_rat(physical_offset(e,start,step,clock))})
    global_phases=[]
    for phase in sorted({e['slot']%slots_per_bar for es in occupied.values() for e in es}):
        es=[events[0] for slot,events in sorted(occupied.items())
            if 0<=slot<admissible_slots and slot%slots_per_bar==phase and len(events)==1 and not tied.get(slot)]
        if es:
            global_phases.append({'phase':phase,'note_ids':[e['note_id'] for e in es],
                                  'statistics':stats(es,start,step,ppq,clock)})
    return {'bars_per_window':bars_per_window,'windows':windows,'exclusive_global_phases':global_phases,
            'out_of_region_assigned_ids':outside,'out_of_region_tied_ids':outside_ties,
            'clock_basis':'smf_piecewise_tempo_or_default' if clock else 'unavailable',
            'cross_tempo_residuals':crossing,
            'all_attack_weighted':stats(profile['assigned'],start,step,ppq,clock)}


def _rat(v):
    return [v.numerator,v.denominator] if v is not None else None


def compare_windows(a,b,origin_a,origin_b,step_a,step_b,ppq_a,ppq_b,clock_a,clock_b,cycle_slots):
    """Equal-length complete windows, exact common relative slot and raw key.

    This is equal support, not matched human gestures, timbre or style.
    No resampling or arbitrary selection among multiplicities. Report how
    much of each window survives the common support restriction.
    """
    if not a['complete_window'] or not b['complete_window']:
        return {'status':'incomplete_window'}
    if a['slot_span'][1]-a['slot_span'][0]!=b['slot_span'][1]-b['slot_span'][0] or Fraction(step_a,ppq_a)!=Fraction(step_b,ppq_b):
        return {'status':'incompatible_grid'}
    def indexed(w):
        lo=w['slot_span'][0]
        return {(e['slot']-lo,e['midi_key']):e for e in w['exclusive_events']}
    x,y=indexed(a),indexed(b)
    common=sorted(x.keys()&y.keys())
    pairs=[{'relative_slot':s,'phase':s%cycle_slots,'raw_key':k,
            'first_id':x[s,k]['note_id'],'second_id':y[s,k]['note_id'],
            'first_velocity':x[s,k]['velocity'],'second_velocity':y[s,k]['velocity'],
            'second_minus_first_quarter_fraction':_rat(Fraction(*y[s,k]['offset_ticks'])/ppq_b-Fraction(*x[s,k]['offset_ticks'])/ppq_a)} for s,k in common]
    ex=[x[k] for k in common];ey=[y[k] for k in common]
    phase_rows=[]
    for phase,key in sorted({(s%cycle_slots,k) for s,k in common}):
        ks=[(s,k) for s,k in common if s%cycle_slots==phase and k==key]
        phase_rows.append({'phase':phase,'raw_key':key,'count':len(ks),
                           'first':stats([x[k] for k in ks],origin_a,step_a,ppq_a,clock_a),
                           'second':stats([y[k] for k in ks],origin_b,step_b,ppq_b,clock_b)})
    return {'status':'common_support' if common else 'no_common_support',
            'first_exclusive_count':len(x),'second_exclusive_count':len(y),
            'common_count':len(common),'first_unmatched_count':len(x)-len(common),
            'second_unmatched_count':len(y)-len(common),'pairs':pairs,
            'first':stats(ex,origin_a,step_a,ppq_a,clock_a),
            'second':stats(ey,origin_b,step_b,ppq_b,clock_b),
            'phase_key_counts':[{'phase':p,'raw_key':k,'count':n} for (p,k),n in sorted(Counter((s%cycle_slots,k) for s,k in common).items())],
            'common_phase_key_profiles':phase_rows,
            'first_common_velocities':[e['velocity'] for e in ex],
            'second_common_velocities':[e['velocity'] for e in ey]}


def attach_local(profile,start,end,step,slots_per_bar,ppq,clock):
    result=local_timing(profile,start,end,step,slots_per_bar,ppq,clock)
    comparisons=[]
    for a,b in zip(result['windows'],result['windows'][1:]):
        row=compare_windows(a,b,start,start,step,step,ppq,ppq,clock,clock,slots_per_bar)
        comparisons.append({'first_slot_span':a['slot_span'],'second_slot_span':b['slot_span'],**row})
    result['adjacent_equal_support']=comparisons
    return result
