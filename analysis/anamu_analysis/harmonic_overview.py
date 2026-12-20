"""Whole-input harmonic evidence synthesis; no imposed global key or segmentation.

The source observations remain authoritative. Arrival dates group alternative
readings of the same events, not independent votes. Intervals between
arrival dates are navigational scopes, not inferred phrases. Twelve-bar blues
candidates are likewise listed with their declared-formal-boundary alignment
and adjacent/overlapping phase alternatives, without arrival votes or any
certified chorus boundary.

Causal-memory destinations (``memory_harmonic_destination``) are attached
read-only to the arrivals and region comparisons already observed: their
historical witnesses and retrospective actual destination are co-localised by
tick and by expected target, without creating arrivals or votes. A query
with no realised same-root destination, a right-censored continuation, or a
witness outside the arrival chronology stays explicitly distinct.
"""
from collections import defaultdict, Counter
from bisect import bisect_left, bisect_right

def harmonic_overview(observations, end_tick, ppq, coordinates='midi_ticks'):
    groups=defaultdict(list); formulas=[]; regions=[]; partitions=[]; rhythm=[]; blues_windows=[]
    memory_queries=[]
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
        if coordinates=='midi_ticks' and k=='harmonic_phrase_hierarchy' and v.get('coordinate_system')==coordinates:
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
        # Memory destinations are collected here, never promoted to arrivals:
        # they witness historical sonorities under the same seventh root and
        # are linked below to the pre-existing chronology by tick/target only.
        if coordinates=='midi_ticks' and det=='memory_context' and k=='memory_harmonic_destination':
            memory_queries.append({'observation_index':i,'observed':v})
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
    # --- Causal-memory destination links (read-only attachment) -------------
    # Each memory query keeps its seventh root / expected target / context
    # length. Historical witnesses are deduplicated by (tick, keys): the
    # recent and long scopes and the 2/4/8 context lengths repeat the same
    # events, so a witness is listed once per query and is never an arrival.
    # Concordance requires the same tick, the expected target pc, and an
    # arrival mode in common with the witness/retrospective relation; a
    # same-target arrival under another mode, or a competing target at the
    # same tick, stays contested rather than concordant. A tick absent from
    # the chronology is declared absent, never filled in.
    by_tick={a['tick']:a for a in timeline}
    def region_indices_at(tick):
        return region_dates.get(tick,[]) if tick is not None else []
    def classify_link(tick,modes,target_pc):
        entry=by_tick.get(tick)
        if entry is None:
            return {'link':'absent_arrival_at_tick','arrival_tick':tick,'arrival_index':None,
                    'bases':[],'region_indices_at_tick':list(region_indices_at(tick))}
        centers=entry['center_candidates']
        concordant=[c for c in centers if c['pc']==target_pc and c['mode'] in modes]
        same_target=[c for c in centers if c['pc']==target_pc]
        if concordant:
            link='concordant_target_mode'
        elif same_target:
            link='same_target_other_mode'
        elif centers:
            link='competing_other_target'
        else:
            link='non_tonic_arrival_only'
        bases=sorted({x['basis'] for x in entry['readings']
                      if (x['target_pc'],x['mode']) in {(c['pc'],c['mode']) for c in concordant+same_target}})
        return {'link':link,'arrival_tick':tick,'arrival_index':bisect_left(dates,tick),
                'bases':bases,'region_indices_at_tick':list(region_indices_at(tick))}
    memory_links=[]
    for mq in memory_queries:
        v=mq['observed']
        target_pc=v.get('expected_target_pc')
        witnesses={}; not_comparable=0
        for scope in v.get('scopes') or []:
            for cand in scope.get('candidates') or []:
                for wit in cand.get('witnesses') or []:
                    dest=wit.get('destination')
                    if wit.get('status')!='same_seventh_root' or not dest:
                        not_comparable+=1
                        continue
                    rel=wit.get('relation') or {}
                    key=(dest.get('tick'),tuple(dest.get('keys') or []))
                    held=witnesses.get(key)
                    entry={'tick':dest.get('tick'),'keys':dest.get('keys'),
                           'arrival_modes':list(rel.get('arrival_modes') or []),
                           'deceptive_compatible':bool(rel.get('major_key_deceptive_compatible')),
                           'scopes':{scope.get('scope')}}
                    if held is None:
                        held=witnesses[key]=entry
                    else:
                        held['scopes'].add(scope.get('scope'))
        historical=[]
        for key in sorted(witnesses,key=lambda z:(z[0] is None,z[0] if z[0] is not None else 0,z[1])):
            w=witnesses[key]
            historical.append({'tick':w['tick'],'keys':w['keys'],
                'arrival_modes':w['arrival_modes'],'deceptive_compatible':w['deceptive_compatible'],
                'scopes':sorted(s for s in w['scopes'] if s is not None),
                **classify_link(w['tick'],w['arrival_modes'],target_pc),
                'creates_arrival':False})
        retro=v.get('retrospective_actual') or {}
        retro_dest=retro.get('destination') or {}
        retro_link=None
        if retro_dest:
            rrel=retro.get('relation') or {}
            rmodes=list(rrel.get('arrival_modes') or [])
            retro_link={'tick':retro_dest.get('tick'),'keys':retro_dest.get('keys'),
                        'arrival_modes':rmodes,
                        'deceptive_compatible':bool(rrel.get('major_key_deceptive_compatible')),
                        **classify_link(retro_dest.get('tick'),rmodes,target_pc),
                        'creates_arrival':False}
        target_arrivals=[{'tick':a['tick'],'mode':c['mode'],'bases':c['bases'],
                            'region_indices':c['region_indices']}
                           for a in timeline for c in a['center_candidates'] if c['pc']==target_pc]
        target_regions=[j for j,r in enumerate(regions)
                        if (r.get('destination') or {}).get('pc')==target_pc]
        if not v.get('scopes'):
            status='unsupported_no_memory_scope'
        elif not historical:
            status='no_realizable_destination'
        elif not retro_link:
            status='right_censored'
        else:
            status='supported'
        memory_links.append({'observation_index':mq['observation_index'],
            'query_tick':v.get('query_tick'),'context_groups':v.get('context_groups'),
            'dominant_root_pc':v.get('dominant_root_pc'),'expected_target_pc':target_pc,
            'current_keys':(v.get('current') or {}).get('keys'),
            'status':status,'supported':status=='supported',
            'right_censored':status=='right_censored',
            'historical_witnesses':historical,
            'not_comparable_witness_count':not_comparable,
            'retrospective_actual':retro_link,
            'target_arrivals':target_arrivals,'target_region_indices':target_regions,
            'creates_arrival':False})
    memory_status_counts=dict(Counter(m['status'] for m in memory_links))
    return {'coordinate_system':coordinates,'ticks_per_quarter':ppq,'span_ticks':[0,end_tick],
            'status':'conditional_overview' if dates or formulas or rhythm or blues_windows or memory_links else 'no_harmonic_evidence',
            'arrivals':timeline,'formulas':formulas,'region_comparisons':regions,
            'memory_destination_links':memory_links,
            'memory_query_status_counts':memory_status_counts,
            'blues_windows':blues_windows,
            'partition_alternatives':partitions,'rhythm_evidence':rhythm,'navigation_scopes':scopes,
            'first_supported_arrival_tick':first['tick'] if first else None,
            'last_supported_arrival_tick':last['tick'] if last else None,
            'shared_endpoint_candidates':[{'pc':p,'mode':m} for p,m in shared],
            'tail_after_last_arrival_ticks':end_tick-last['tick'] if last else None,
            'limits':['arrival scopes are navigation, not phrase segmentation',
                      'same source events and observations are not independent proof',
                      'blues windows are skeleton candidates; declared boundary alignment or adjacent recurrence does not certify a chorus',
                      'memory destination links are read-only co-locations: historical witnesses and retrospective destinations never create arrivals or votes',
                      'unresolved spans remain unassigned; no definitive global key']}

def summarize_overview(r):
    arr=r['arrivals']
    links=r.get('memory_destination_links') or []
    status_counts=dict(r.get('memory_query_status_counts') or Counter(m['status'] for m in links))
    return {k:r[k] for k in ('coordinate_system','ticks_per_quarter','span_ticks','status',
        'first_supported_arrival_tick','last_supported_arrival_tick','shared_endpoint_candidates','tail_after_last_arrival_ticks')}|{
        'arrival_dates':len(arr),'competing_arrival_dates':sum(x['status']=='competing_targets' for x in arr),
        'linked_formula_count':len({j for a in arr for c in a['center_candidates'] for j in c['formula_indices']}),
        'formula_count':len(r['formulas']),'region_count':len(r['region_comparisons']),
        'region_links':sum(len(c['region_indices']) for a in arr for c in a['center_candidates']),
        'memory_query_count':len(links),
        'memory_query_status_counts':status_counts,
        'memory_supported_query_count':status_counts.get('supported',0),
        'memory_unsupported_query_count':status_counts.get('unsupported_no_memory_scope',0),
        'memory_right_censored_query_count':status_counts.get('right_censored',0),
        'memory_no_realizable_destination_query_count':status_counts.get('no_realizable_destination',0),
        'memory_historical_witness_count':sum(len(m['historical_witnesses']) for m in links),
        'memory_not_comparable_witness_count':sum(m.get('not_comparable_witness_count',0) for m in links),
        'memory_concordant_historical_witness_count':sum(1 for m in links for w in m['historical_witnesses'] if w['link']=='concordant_target_mode'),
        'memory_concordant_retrospective_count':sum(1 for m in links if m.get('retrospective_actual') and m['retrospective_actual']['link']=='concordant_target_mode'),
        'memory_destination_examples':links[:4],
        'partition_count':sum(len(p['alternatives']) for p in r['partition_alternatives']),
        'rhythm_profile_count':len(r['rhythm_evidence']),
        'arrival_examples':[{'tick':a['tick'],'centers':a['center_candidates']} for a in arr[:4]],
        'region_examples':r['region_comparisons'][:3],
        'blues_window_count':len(r.get('blues_windows',[])),
        'blues_declared_boundary_aligned_count':sum(1 for b in r.get('blues_windows',[]) if b.get('declared_boundary_at_start')),
        'blues_limited_evidence_count':sum(1 for b in r.get('blues_windows',[]) if str(b.get('formal_evidence_status') or '').startswith('limited')),
        'blues_window_examples':r.get('blues_windows',[])[:5],
        'navigation_scope_count':len(r['navigation_scopes'])}
