"""Whole-input harmonic evidence synthesis; no imposed global key or segmentation.

The source observations remain authoritative. Arrival dates group alternative
readings of the same events, not independent votes. Intervals between
arrival dates are navigational scopes, not inferred phrases. Twelve-bar blues
candidates are likewise listed with their declared-formal-boundary alignment
and adjacent/overlapping phase alternatives, without arrival votes or any
certified chorus boundary.
"""
from collections import defaultdict, Counter
from bisect import bisect_left, bisect_right

def harmonic_overview(observations, end_tick, ppq, coordinates='midi_ticks'):
    groups=defaultdict(list); formulas=[]; regions=[]; partitions=[]; rhythm=[]; blues_windows=[]
    def arrival(t,pc,mode,basis,index,span,**extra):
        if 0<=t<=end_tick:
            groups[t].append(dict(target_pc=pc,mode=mode,basis=basis,
                observation_index=index,support_span_ticks=span,**extra))
    for i,o in enumerate(observations):
        k=o['kind'];v=o['observed'];det=o['detector']
        if coordinates=='midi_ticks' and det=='cadential_context' and k=='cadential_shape':
            for a in o['candidate_interpretations']:
                for mode in a['tonic_modes'] or [None]:
                    arrival(v['arrival_tick'],a['candidate_tonic_pc'],mode,'literal_cadential_shape',i,
                            v['anchor_span_ticks'],relation=a['relation'],dominant_quality=a['dominant_quality'])
        if coordinates=='midi_ticks' and k=='harmonic_formula_candidate':
            formulas.append({'observation_index':i,'name':v['name'],'span_ticks':v['span_ticks'],
                             'target_pc':v['tonic_pc'],'mode':v['mode'],'terminal':v['terminal'],
                             'substitution':any(p['basis']=='structural_substitution' for p in v['positions'])})
        if (coordinates=='midi_ticks' and k=='tonal_installation_comparison') or (coordinates=='score_ticks' and k=='written_tonal_installation_comparison'):
            regions.append({'observation_index':i,'reference':v['reference_center'],'destination':v['destination_center'],
                            'reference_tick':v['reference_arrival']['tick'],
                            'destination_ticks':[a['tick'] for a in v['destination_arrivals']],
                            'support_span_ticks':v['destination_support_span_ticks'],
                            'continuation':v['continuation_evidence']})
        if k=='harmonic_phrase_hierarchy' and v.get('coordinate_system')==coordinates:
            for h in o['candidate_interpretations']:
                for a in h['arrivals']:
                    # Literal MIDI arrivals are already represented by cadential_context;
                    # preserve the H26 route separately, never count these as new votes.
                    for mode in a['modes'] or [None]:
                        arrival(a['destination']['onset_tick'],a['target_pc'],mode,'hierarchy:'+a['source'],i,a['span_ticks'],hierarchy_arrival_id=a['id'],candidate_cut_tick=a['candidate_cut_tick'])
                partitions.append({'observation_index':i,'opening':h['opening_reference_candidates'],
                    'closing':h['closing_reference_candidates'],'shared':h['shared_reference_candidates'],
                    'alternatives':[{'policies':a['policies'],'unit_count':len(a['units']),
                        'boundary_ticks':[b['tick'] for b in a['internal_boundaries']]} for a in h['alternatives']]})
        if k=='harmonic_rhythm_profile' and v.get('coordinate_system')==coordinates:
            rhythm.append({'observation_index':i,'policies':{p:{q:z for q,z in v[p].items() if q in (
                    'run_counts','supported_ticks','collection_changes','arrival_count','articulated_changes')} for p in ('literal','metric_projection')}})
        if coordinates=='score_ticks' and k=='declared_jazz_idioms':
            for a in o['candidate_interpretations']:
                if a['kind']=='twelve_bar_blues_backbone_candidate':
                    # Listed navigationally only: a blues skeleton, its declared
                    # boundary alignment and adjacent recurrence are not arrival
                    # votes and never certify a chorus boundary here.
                    blues_windows.append({'observation_index':i,'span_ticks':a.get('span_ticks'),
                        'measure_indices':a.get('measure_indices'),'tonic_pc':a.get('tonic_pc'),
                        'formal_boundary_support':a.get('formal_boundary_support','not_reported_in_source_candidate'),
                        'formal_evidence_status':a.get('formal_evidence_status','not_reported_in_source_candidate'),
                        'declared_boundary_at_start':a.get('declared_boundary_at_start'),
                        'declared_boundary_at_end':a.get('declared_boundary_at_end'),
                        'adjacent_twelve_measure_candidates':a.get('adjacent_twelve_measure_candidates',[]),
                        'overlapping_candidate_starts':a.get('overlapping_candidate_starts',[]),
                        'chorus_boundary_certified':a.get('chorus_boundary_certified',False),
                        'part':a.get('part'),'staff':a.get('staff')})
                    continue
                if a['kind'] not in ('ii_V_arrival','turnaround_candidate'):continue
                target=a['positions'][-1]
                mode={'major_quality':'major','minor_quality':'minor'}.get(target['quality'])
                if mode is None:continue
                t=target['span_ticks'][0]
                arrival(t,a['target_pc'],mode,'declared_symbol_formula',i,a['span_ticks'])
                formulas.append({'observation_index':i,'name':a.get('formula',a['kind']),
                    'span_ticks':[a['span_ticks'][0],t],'target_pc':a['target_pc'],'mode':mode,
                    'terminal':'tonic_arrival','substitution':a['dominant_route']=='tritone_substitute',
                    'direction_indices':[p['direction_indices'] for p in a['positions']]})
    dates=sorted(groups)
    # Formulas are linked only by exact terminal date, target and mode;
    # open/deceptive endings cannot support an authentic target arrival.
    by_terminal=defaultdict(list)
    for j,f in enumerate(formulas):
        if f['terminal']=='tonic_arrival':by_terminal[f['span_ticks'][1]].append(j)
    region_dates=defaultdict(list)
    for j,r in enumerate(regions):
        for t in r['destination_ticks']:region_dates[t].append(j)
    timeline=[]
    for t in dates:
        reads=groups[t]
        centers=sorted({(x['target_pc'],x['mode']) for x in reads if x['mode'] is not None})
        alternatives=[]
        for pc,mode in centers:
            alternatives.append({'pc':pc,'mode':mode,
                'bases':sorted({x['basis'] for x in reads if (x['target_pc'],x['mode'])==(pc,mode)}),
                'formula_indices':[j for j in by_terminal[t] if (formulas[j]['target_pc'],formulas[j]['mode'])==(pc,mode)],
                'region_indices':[j for j in region_dates[t] if regions[j]['destination']=={'pc':pc,'mode':mode}]})
        timeline.append({'tick':t,'center_candidates':alternatives,'readings':reads,
            'status':'competing_targets' if len(centers)>1 else 'one_target_candidate' if centers else 'non_tonic_arrival_only'})
    # Whole extent is covered by these navigational intervals. No unsupported
    # intervals are assigned a function; crossing formulas remain visible.
    cuts=sorted({0,end_tick}|set(dates))
    scopes=[{'span_ticks':[a,b],'ending_arrival_index':bisect_left(dates,b) if b in groups else None,
             'formula_indices':[j for j,f in enumerate(formulas) if a<=f['span_ticks'][0]<=f['span_ticks'][1]<=b],
             'region_indices':[j for j,r in enumerate(regions) if r['support_span_ticks'][0]<b and a<r['support_span_ticks'][1]],
             'function':'not_assigned'} for a,b in zip(cuts,cuts[1:])]
    # A shared candidate is an opening/closing relationship, not a global tonic.
    first=next((x for x in timeline if x['center_candidates']),None)
    last=next((x for x in reversed(timeline) if x['center_candidates']),None)
    def keys(x):return {(c['pc'],c['mode']) for c in x['center_candidates']} if x else set()
    shared=sorted(keys(first)&keys(last)) if first is not last else []
    return {'coordinate_system':coordinates,'ticks_per_quarter':ppq,'span_ticks':[0,end_tick],
            'status':'conditional_overview' if dates or formulas or rhythm or blues_windows else 'no_harmonic_evidence',
            'arrivals':timeline,'formulas':formulas,'region_comparisons':regions,
            'blues_windows':blues_windows,
            'partition_alternatives':partitions,'rhythm_evidence':rhythm,'navigation_scopes':scopes,
            'first_supported_arrival_tick':first['tick'] if first else None,
            'last_supported_arrival_tick':last['tick'] if last else None,
            'shared_endpoint_candidates':[{'pc':p,'mode':m} for p,m in shared],
            'tail_after_last_arrival_ticks':end_tick-last['tick'] if last else None,
            'limits':['arrival scopes are navigation, not phrase segmentation',
                      'same source events and observations are not independent proof',
                      'blues windows are skeleton candidates; declared boundary alignment or adjacent recurrence does not certify a chorus',
                      'unresolved spans remain unassigned; no definitive global key']}

def summarize_overview(r):
    arr=r['arrivals']
    return {k:r[k] for k in ('coordinate_system','ticks_per_quarter','span_ticks','status',
        'first_supported_arrival_tick','last_supported_arrival_tick','shared_endpoint_candidates','tail_after_last_arrival_ticks')}|{
        'arrival_dates':len(arr),'competing_arrival_dates':sum(x['status']=='competing_targets' for x in arr),
        'linked_formula_count':len({j for a in arr for c in a['center_candidates'] for j in c['formula_indices']}),
        'formula_count':len(r['formulas']),'region_count':len(r['region_comparisons']),
        'region_links':sum(len(c['region_indices']) for a in arr for c in a['center_candidates']),
        'partition_count':sum(len(p['alternatives']) for p in r['partition_alternatives']),
        'rhythm_profile_count':len(r['rhythm_evidence']),
        'arrival_examples':[{'tick':a['tick'],'centers':a['center_candidates']} for a in arr[:4]],
        'region_examples':r['region_comparisons'][:3],
        'blues_window_count':len(r.get('blues_windows',[])),
        'blues_declared_boundary_aligned_count':sum(1 for b in r.get('blues_windows',[]) if b.get('declared_boundary_at_start')),
        'blues_limited_evidence_count':sum(1 for b in r.get('blues_windows',[]) if str(b.get('formal_evidence_status') or '').startswith('limited')),
        'blues_window_examples':r.get('blues_windows',[])[:5],
        'navigation_scope_count':len(r['navigation_scopes'])}
