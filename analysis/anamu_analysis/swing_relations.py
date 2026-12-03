"""Conditional unequal pairs and independent encoded backbeat evidence."""
from bisect import bisect_left, bisect_right
from collections import defaultdict
from fractions import Fraction
from .subdivision_relations import cell_grid_evidence, FINE_DIVISIONS, rational
from .rhythmic_relations import nearest_grid
from .percussion_relations import measure_grid
from .tempo_relations import TempoClock
from .tempo_observations import event_groups
from .accent_evidence import contrast


def pair_observation(a,b,c,origin,period,clock=None):
    """Three actual consecutive distinct attack dates; do not invent the third.

    The caller supplies a parent period. A phase-shifted or approximate
    triple is not automatically a pair of notated eighth notes.
    """
    x,y,z=(row[0] for row in (a,b,c))
    if not x<y<z or period<=0:
        raise ValueError('ordered distinct dates and positive period required')
    u,v=y-x,z-y
    phases=nearest_grid(x,origin,period)
    return {'span_ticks':[x,z],'attack_ids':[a[1],b[1],c[1]],
            'interval_ticks':[u,v],'ratio':rational(Fraction(u,v)),
            'parent_residual_ticks':rational(Fraction(z-x)-period),
            'first_parent_phase_choices':[{'slot':i,'residual_ticks':rational(t)} for i,t in phases],
            'anchored_exact':(z-x==period and any(t==0 for _,t in phases)),
            'split_fraction':rational(Fraction(u,u+v)),
            'interval_us':[rational(clock.between(x,y)),rational(clock.between(y,z))] if clock else None,
            'time_ratio':rational(clock.between(x,y)/clock.between(y,z)) if clock else None}


def pair_runs(dates,origin,period,clock=None,near_fraction=Fraction(1,16)):
    """Keep both parity chains, break on incomplete or incompatible triples.

    A near-parent candidate has an explicitly declared maximum period
    deviation, not a tolerance on either attack or a perceptual criterion.
    Both orientations (long-short and short-long) remain possible.
    """
    if period<=0 or near_fraction<0 or near_fraction>=Fraction(1,2):
        raise ValueError('invalid parent period or candidate bound')
    limit=period*near_fraction
    chains=[]
    for parity in (0,1):
        run=[]
        for i in range(parity,len(dates)-2,2):
            a,b,c=dates[i:i+3]
            if abs(Fraction(c[0]-a[0])-period)>limit:
                if run:chains.append({'start_parity':parity,'pairs':run})
                run=[]
                continue
            run.append(pair_observation(a,b,c,origin,period,clock))
        if run:chains.append({'start_parity':parity,'pairs':run})
    for chain in chains:
        pairs=chain['pairs']
        for i,p in enumerate(pairs):
            p['span_exact']=p['parent_residual_ticks']==[0,1]
            if i:
                old=pairs[i-1]
                p['ratio_change']=rational(Fraction(*p['ratio'])-Fraction(*old['ratio']))
        chain['span_ticks']=[pairs[0]['span_ticks'][0],pairs[-1]['span_ticks'][1]]
        chain['exact_parent_pairs']=sum(p['span_exact'] for p in pairs)
        chain['anchored_pairs']=sum(p['anchored_exact'] for p in pairs)
        chain['ratio_changes']=sum(p.get('ratio_change',[0,1])!=[0,1] for p in pairs)
        chain['repeated_pair_count']=len(pairs)
    return chains


def nominal_pairs(dates,start,end,period,clock):
    """Reuse R06's lattice evaluator on exactly two dates anchored to a cell."""
    ticks=[a[0] for a in dates]
    by_date=dict(dates)
    count=Fraction(end-start)/period
    if count.denominator!=1:
        return []
    rows=[]
    for i in range(int(count)):
        a=start+i*period;z=a+period
        ds=ticks[bisect_left(ticks,a):bisect_left(ticks,z)]
        if len(ds)!=2 or ds[0]!=a:
            continue
        y=ds[1]
        u=y-a;v=z-y
        compatible=[]
        for d in FINE_DIVISIONS:
            e=cell_grid_evidence(ds,a,z,d)
            if e['informative_half_tick']:
                compatible.append({'division':d,'exact':e['informative_exact'],
                                   'complete_exact':e['complete_exact']})
        rows.append({'span_ticks':[rational(a),rational(z)],
                     'first_ids':by_date[a],'second_ids':by_date[y],
                     'next_boundary_ids':by_date.get(z,[]),
                     'ratio':rational(u/v),'split_fraction':rational(u/period),
                     'interval_ticks':[rational(u),rational(v)],
                     'nominal_time_ratio':rational(clock.between(a,y)/clock.between(y,z)) if clock else None,
                     'compatible_grids':compatible})
    return rows


def accent_pattern(notes,start,end,ppq):
    """Strict velocity tier on a single GM snare source, never compare instruments."""
    slots=defaultdict(list)
    off=[]
    for n in notes:
        if not start<=n['onset_tick']<end:continue
        phase=Fraction(n['onset_tick']-start,ppq)
        slots[phase].append(n)
        if phase.denominator!=1:off.append(n['id'])
    patterns=[]
    for label,targets in [('backbeat_2_4',(1,3)),('half_time_3',(2,))]:
        wanted=[n for t in targets for n in slots.get(t,[])]
        others=[n for t,ns in slots.items() if t not in targets for n in ns]
        occupied=all(t in slots for t in targets)
        e=contrast([n['velocity'] for n in wanted],[n['velocity'] for n in others])
        supported=occupied and (not others or e['status']=='supports')
        patterns.append({'pattern':label,'required_phases':list(targets),
                         'all_targets_occupied':occupied,
                         'target_note_ids':[n['id'] for n in wanted],
                         'other_note_ids':[n['id'] for n in others],
                         'velocity_contrast':e,'support':('exclusive_attack_positions' if not others else 'strict_velocity_tier') if supported else None})
    return {'phases':[{'quarter_phase':rational(t),'note_ids':[n['id'] for n in ns],
                       'velocities':[n['velocity'] for n in ns]} for t,ns in sorted(slots.items())],
            'off_quarter_note_ids':off,'patterns':patterns}


def swing_contexts(features,near_fraction=Fraction(1,16)):
    """Explicit complete cells and contiguous metric regions; no style verdict."""
    ppq=features['ticks_per_quarter']
    if ppq<=0:return
    tempos=event_groups(features['tempo_events'],('microseconds_per_quarter',))
    clock=TempoClock(ppq,[(t,rs[0]['microseconds_per_quarter']) for t,rs in tempos.items()]) if tempos is not None else None
    gm=features.get('profile_declared')=='gm1'
    by_layer=defaultdict(lambda:defaultdict(list))
    notes_by_layer=defaultdict(list)
    for n in features['notes']:
        # Raw channel-9 keys are source partitions, not inferred instruments.
        key=(n['track'],n['channel'],n['midi_key'] if n['channel']==9 else -1)
        by_layer[key][n['onset_tick']].append(n['id'])
        notes_by_layer[key].append(n)
    dates={k:sorted(v.items()) for k,v in by_layer.items()}
    ticks={k:[t for t,_ in v] for k,v in dates.items()}
    anchors=sorted({e['tick'] for e in features['time_signature_events']})
    regions=[]
    prior_bar=None
    for span in measure_grid(features):
        start,end=span['span_ticks'];num,den=span['signature']
        if span['partial'] or den not in (4,8):
            prior_bar=None
            continue
        anchor=anchors[bisect_right(anchors,start)-1]
        if regions and prior_bar==start and regions[-1][2:]==[span['signature'],anchor]:
            regions[-1][1]=end
        else:regions.append([start,end,span['signature'],anchor])
        prior_bar=end
    for start,end,signature,anchor in regions:
        num,den=signature
        periods={Fraction(ppq):['quarter']}
        if den==8 and num>=6 and num%3==0:
            periods.setdefault(Fraction(3*ppq,2),[]).append('compound_conventional')
        for period,labels in periods.items():
            if (end-start)%period:continue
            for k,ds in sorted(dates.items()):
                ts=ticks[k]
                selected=ds[bisect_left(ts,start):bisect_right(ts,end)]
                if len(selected)<2:continue
                pairs=nominal_pairs(selected,start,end,period,clock)
                runs=pair_runs(selected,anchor,period,clock,near_fraction)
                if not pairs and not runs:continue
                yield {'kind':'unequal_pair_context','span_ticks':[start,end],'signature':signature,
                       'source_layer':list(k),'parent_ticks':rational(period),'parent_readings':labels,
                       'near_parent_bound_fraction':rational(near_fraction),'nominal_pairs':pairs,
                       'observed_pair_chains':runs,'perceived_swing':None}
    # A second, independent axis: GM1 snare command layout on complete 4/4.
    # Compare adjacent bars only within the same explicit meter region.
    if not gm:return
    last={}
    for span in measure_grid(features):
        start,end=span['span_ticks']
        if span['partial'] or span['signature']!=[4,4]:
            last={};continue
        if start in anchors:last={}
        for hat,ds in sorted(dates.items()):
            if hat[1]!=9 or hat[2] not in (42,44,46,51,59):continue
            ns=ds[bisect_left(ticks[hat],start):bisect_right(ticks[hat],end)]
            ps=nominal_pairs(ns,start,end,Fraction(ppq),clock)
            if len(ps)!=4:continue
            ratios=[p['ratio'] for p in ps]
            for snare,snotes in sorted(notes_by_layer.items()):
                if snare[1]!=9 or snare[2] not in (38,40):continue
                evidence=accent_pattern(snotes,start,end,ppq)
                if not evidence['phases']:continue
                kick=[]
                for k,kn in sorted(notes_by_layer.items()):
                    if k[1]==9 and k[2] in (35,36):
                        kick.extend((list(k),n['onset_tick']-start,n['velocity']) for n in kn if start<=n['onset_tick']<end)
                key=(hat,snare)
                state={'ratios':ratios,'snare_layout':[(p['quarter_phase'],p['velocities']) for p in evidence['phases']],
                       'kick_layout':sorted(kick),
                       'quarter_us':[rational(clock.between(start+i*ppq,start+(i+1)*ppq)) for i in range(4)] if clock else None}
                prior=last.get(key)
                change=None
                if prior and prior[0]==start:
                    change={'subdivision_changed':state['ratios']!=prior[1]['ratios'],
                            'snare_commands_changed':state['snare_layout']!=prior[1]['snare_layout'],
                            'kick_commands_changed':state['kick_layout']!=prior[1]['kick_layout'],
                            'quarter_durations_changed':state['quarter_us']!=prior[1]['quarter_us']}
                last[key]=(end,state)
                yield {'kind':'subdivision_backbeat_context','span_ticks':[start,end],
                       'subdivision_source':list(hat),'snare_source':list(snare),
                       'ratios':ratios,'snare_evidence':evidence,'kick_layout':state['kick_layout'],
                       'quarter_durations_us':state['quarter_us'],
                       'change_from_previous_bar':change,'style':None}


def paired_phase_energy(x,sr,clock,parent_starts,period,phases,offset_seconds=0,window_seconds=.04):
    """Compare equal windows at explicit alternative phases of the same parents.

    No offset estimation, separation of instruments or perceptual loudness.
    A candidate is comparable only when every declared window fits the signal.
    """
    from .audio_relations import signal_level
    if period<=0 or sr<=0 or window_seconds<=0:
        raise ValueError('positive period, sample rate and window required')
    result=[]
    for phase in phases:
        if not 0<phase<1:raise ValueError('internal phases required')
        windows=[]
        for start in parent_starts:
            t=float(clock.at(start+phase*period))/1e6+offset_seconds
            a,z=round(t*sr),round((t+window_seconds)*sr)
            if 0<=a<z<=len(x):
                windows.append({'start_sample':a,'end_sample':z,
                                'mean_square':signal_level(x[a:z])['mean_square']})
        mean=sum(w['mean_square'] for w in windows)/len(windows) if windows else None
        result.append({'phase':rational(phase),'windows':windows,
                       'complete':len(windows)==len(parent_starts),
                       'mean_square':mean})
    comparable=bool(parent_starts) and all(r['complete'] for r in result)
    maxima=[r['phase'] for r in result if r['mean_square']==max(q['mean_square'] for q in result)] if comparable and result else []
    return {'assumed_offset_seconds':offset_seconds,'window_seconds':window_seconds,
            'parent_count':len(parent_starts),'phase_profiles':result,
            'comparable':comparable,'energy_maximizers':maxima,'perceived_swing':None}
