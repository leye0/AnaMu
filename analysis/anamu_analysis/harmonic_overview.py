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

Motivic harmonic contexts (``motif_harmonic_context`` /
``notated_motif_harmonic_context``) are likewise attached read-only: each
observed pair side (an occurrence gate, with its source slices, backgrounds,
arrival candidates and contrapuntal candidates) is declared contained in,
crossing, or absent from each phrase-partition alternative and each region
support span already observed. Crossing a candidate boundary invalidates
neither the partition nor the motif, and containment asserts no phrase
function. Budget-blocked or otherwise unavailable contexts abstain
explicitly, never as a silent zero.

The conflict register (``harmonic_conflict_register``) is a read-only
navigation over the proofs already above: competing centers at one arrival
date, a regional destination outside a phrase partition's shared reference
set, a declared/hierarchy arrival disjoint from the literal arrival at the
same date (or a declared dominant destination without co-located written
regional correspondence on the score route), and a memory destination whose
chronology link is not concordant with the actual arrival. Every entry
cites its source observation indices, bases, ticks and proof statuses; no
center is elected, no proof is fused, and independence is declared
``not_established`` whenever the source events overlap (never established
from co-location alone).
"""
from collections import defaultdict, Counter
from bisect import bisect_left, bisect_right

def harmonic_overview(observations, end_tick, ppq, coordinates='midi_ticks'):
    groups=defaultdict(list); formulas=[]; regions=[]; partitions=[]; rhythm=[]; blues_windows=[]
    memory_queries=[]; motif_queries=[]; declared_queries=[]; partition_spans=[]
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
                            'third_related_centers':v.get('third_related_centers'),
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
                partition_spans.append(o.get('span_ticks'))
        if k=='harmonic_rhythm_profile' and v.get('coordinate_system')==coordinates:
            rhythm.append({'observation_index':i,'policies':{p:{q:z for q,z in v[p].items() if q in (
                    'run_counts','supported_ticks','collection_changes','arrival_count','articulated_changes')} for p in ('literal','metric_projection')}})
        # Memory destinations are collected here, never promoted to arrivals:
        # they witness historical sonorities under the same seventh root and
        # are linked below to the pre-existing chronology by tick/target only.
        if coordinates=='midi_ticks' and det=='memory_context' and k=='memory_harmonic_destination':
            memory_queries.append({'observation_index':i,'observed':v})
        # Motif harmonic contexts are collected here, never searched again and
        # never promoted: each observed occurrence gate is localised below
        # against the partition alternatives and regions already observed.
        if (coordinates=='midi_ticks' and k=='motif_harmonic_context') or \
           (coordinates=='score_ticks' and k=='notated_motif_harmonic_context'):
            motif_queries.append({'observation_index':i,'kind':k,'observed':v,
                                  'candidates':o.get('candidate_interpretations') or []})
        # Declared hierarchy destinations (score route) are collected read-only
        # for the conflict register only: their tonal-region comparison
        # already distinguishes linked destinations from explicitly
        # uncorresponding ones, and neither state is re-decided here.
        if coordinates=='score_ticks' and k=='declared_harmonic_hierarchy' and v.get('coordinate_system')==coordinates:
            declared_queries.append({'observation_index':i,'observed':v,
                                     'candidates':o.get('candidate_interpretations') or []})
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
    # --- Motif-pair localisations (read-only attachment) --------------------
    # Each pair side is one occurrence gate from a motif_harmonic_context
    # context, with its source slices kept by index. Against every partition
    # alternative the gate is 'contained' (no candidate boundary strictly
    # inside it), 'crossing' (at least one boundary strictly inside; reported,
    # invalidating neither partition nor motif), or 'absent' (gate outside
    # the overview span). Against every region support span it is 'contained',
    # 'crossing_region_boundary', or 'absent'. Segment indices are navigation
    # between candidate boundary ticks only, never a phrase function.
    flat_partitions=[(pi,ai,a) for pi,p in enumerate(partitions)
                     for ai,a in enumerate(p.get('alternatives') or [])]
    def partition_localisations(span):
        s,e=span;out=[]
        for pi,ai,a in flat_partitions:
            bounds=sorted(set(a.get('boundary_ticks') or []))
            crossed=[b for b in bounds if s<b<e]
            segment=bisect_right(bounds,s)
            if not (0<=s and e<=end_tick):
                status='absent'
            elif crossed:
                status='crossing'
            else:
                status='contained'
            out.append({'partition_index':pi,'alternative_index':ai,
                        'observation_index':partitions[pi]['observation_index'],
                        'policies':a.get('policies'),'unit_count':a.get('unit_count'),
                        'boundary_ticks':list(a.get('boundary_ticks') or []),
                        'status':status,'crossed_boundary_ticks':crossed,
                        'segment_index':segment if status=='contained' else None,
                        'start_segment_index':segment,
                        'invalidates_partition':False,'invalidates_motif':False})
        return out
    def region_localisations(span):
        s,e=span;out=[]
        for j,r in enumerate(regions):
            rs,re_=r['support_span_ticks']
            contained=rs<=s and e<=re_; overlaps=s<re_ and rs<e
            out.append({'region_index':j,'observation_index':r['observation_index'],
                        'support_span_ticks':[rs,re_],'reference':r.get('reference'),
                        'destination':r.get('destination'),
                        'reference_tick':r.get('reference_tick'),
                        'destination_ticks':list(r.get('destination_ticks') or []),
                        'status':'contained' if contained else
                                'crossing_region_boundary' if overlaps else 'absent',
                        'invalidates_region':False,'invalidates_motif':False})
        return out
    def aggregate(loc,crossing_status,crossing_name,contained_name,absent_name,none_status):
        # Crossing takes precedence in the aggregate name only; the granular
        # per-alternative/per-region entries and counts keep every status.
        if not loc:return none_status
        if any(x['status']==crossing_status for x in loc):return crossing_name
        if any(x['status']=='contained' for x in loc):return contained_name
        return absent_name
    motif_links=[]
    for mq in motif_queries:
        v=mq['observed']
        link={'observation_index':mq['observation_index'],'kind':mq['kind'],
              'source':v.get('source'),'axis':v.get('axis'),
              'source_status':v.get('source_status'),
              'unresolved_pair_uses':v.get('unresolved_pair_uses'),
              'creates_arrival':False,'asserts_phrase_function':False,
              'occurrences':[],'pairs':[],'comparisons':[]}
        if v.get('status')=='blocked':
            link.update(status='budget_exceeded',reason=v.get('reason'),
                        budgets={'max_pairs':v.get('max_pairs'),
                                 'max_links':v.get('max_links'),
                                 'max_slices':v.get('max_slices')},
                        pair_count=None,context_count=None)
            motif_links.append(link);continue
        candidates=[c for c in mq['candidates'] if c and c.get('status')=='observed']
        if v.get('status')!='observed' or not candidates:
            link.update(status='no_motif_pair' if v.get('status')=='observed' else 'context_unavailable',
                        reason=None if v.get('status')=='observed' else v.get('status'),
                        pair_count=v.get('pair_count'),context_count=v.get('context_count'))
            motif_links.append(link);continue
        occurrences=[];pair_links=[];comparisons=[]
        for cand in candidates:
            comparisons.extend(cand.get('comparisons') or [])
            by_context={}
            for ctx in cand.get('contexts') or []:
                span=list(ctx['span_ticks'])
                plocs=partition_localisations(span);rlocs=region_localisations(span)
                slices=[{'slice_index':si,'span_ticks':s.get('span_ticks'),
                         'frame_index':s.get('frame_index'),'status':s.get('status'),
                         'background_note_ids':s.get('background_note_ids') if s.get('status')=='observed' else None}
                        for si,s in enumerate(ctx.get('slices') or [])]
                unavailable=sum(1 for s in slices if s['status']!='observed')
                occ={'context_index':ctx.get('context_index'),'note_id':ctx.get('note_id'),
                     'line':ctx.get('line'),'pitch':ctx.get('pitch'),'span_ticks':span,
                     'slices':slices,'unavailable_slice_count':unavailable,
                     'slice_status':'available' if not unavailable else 'unavailable_slices_present',
                     'arrival_candidates':ctx.get('arrival_candidates') or [],
                     'contrapuntal_arrival_candidates':ctx.get('contrapuntal_arrival_candidates') or [],
                     'ornament_candidates':ctx.get('ornament_candidates') or [],
                     'partition_localisations':plocs,
                     'partition_status':aggregate(plocs,'crossing','crossing_some_alternative','contained_in_some_alternative','absent_from_all_alternatives','no_partition_alternative'),
                     'contained_alternative_count':sum(1 for x in plocs if x['status']=='contained'),
                     'crossing_alternative_count':sum(1 for x in plocs if x['status']=='crossing'),
                     'absent_alternative_count':sum(1 for x in plocs if x['status']=='absent'),
                     'region_localisations':rlocs,
                     'region_status':aggregate(rlocs,'crossing_region_boundary','crossing_some_region_boundary','contained_in_some_region','absent_from_all_regions','no_region_comparison'),
                     'contained_region_count':sum(1 for x in rlocs if x['status']=='contained'),
                     'crossing_region_count':sum(1 for x in rlocs if x['status']=='crossing_region_boundary'),
                     'absent_region_count':sum(1 for x in rlocs if x['status']=='absent')}
                by_context[ctx.get('context_index')]=occ;occurrences.append(occ)
            for p in cand.get('pairs') or []:
                sides=[by_context.get(i) for i in p.get('context_indices') or []]
                def side_status(key,default):
                    return [s.get(key) if s else default for s in sides]
                crossed_by_side=[[{'partition_index':x['partition_index'],
                                   'alternative_index':x['alternative_index'],
                                   'crossed_boundary_ticks':x['crossed_boundary_ticks']}
                                  for x in (s['partition_localisations'] if s else [])
                                  if x['status']=='crossing'] for s in sides]
                pstat=side_status('partition_status','context_unavailable')
                rstat=side_status('region_status','context_unavailable')
                any_crossing_partition=any(s and s.get('crossing_alternative_count') for s in sides)
                all_contained_partition=bool(sides) and all(
                    s and s.get('contained_alternative_count')==len(flat_partitions) for s in sides)
                any_crossing_region=any(s and s.get('crossing_region_count') for s in sides)
                any_contained_region=any(s and s.get('contained_region_count') for s in sides)
                pair_links.append({'pair_index':p.get('pair_index'),
                    'note_ids':list(p.get('note_ids') or []),
                    'context_indices':list(p.get('context_indices') or []),
                    'span_ticks':[s['span_ticks'] if s else None for s in sides],
                    'slices':p.get('slices') or [],
                    'destination_state':p.get('destination_state'),
                    'same_registered_pitch':p.get('same_registered_pitch'),
                    'pitch_difference':p.get('pitch_difference'),
                    'partition_status_by_side':pstat,
                    'partition_pair_status':'no_partition_alternative' if not flat_partitions else
                        'crossing_some_partition_alternative' if any_crossing_partition else
                        'contained_in_all_partition_alternatives' if all_contained_partition else
                        'absent_from_all_partition_alternatives',
                    'crossed_boundary_ticks_by_side':crossed_by_side,
                    'region_status_by_side':rstat,
                    'region_pair_status':'no_region_comparison' if not regions else
                        'crossing_some_region_boundary' if any_crossing_region else
                        'contained_in_some_region' if any_contained_region else
                        'absent_from_all_regions',
                    'invalidates_partition':False,'invalidates_motif':False,
                    'asserts_phrase_function':False})
        link.update(status='observed',pair_count=v.get('pair_count',len(pair_links)),
                    context_count=v.get('context_count',len(occurrences)),
                    destination_horizon_ticks=v.get('destination_horizon_ticks'),
                    counts=v.get('counts'),
                    occurrences=occurrences,pairs=pair_links,comparisons=comparisons)
        motif_links.append(link)
    motif_status_counts=dict(Counter(m['status'] for m in motif_links))
    # --- Conflict register (read-only navigation, no election/fusion) -------
    # Entries cite the source observations, bases, ticks and proof statuses
    # already computed above. Co-location is exact-tick, span-overlap, or the
    # stated same-scope set comparison; agreement (concordant memory links,
    # regional destinations inside the shared set, linked declared
    # destinations) produces no entry. Independence is 'not_established'
    # when source spans overlap or an observation serves both sides, and
    # 'not_assessed' otherwise; it is never upgraded from co-location.
    def _spans_overlap(a,b):
        try:return a[0]<b[1] and b[0]<a[1]
        except Exception:return False
    def _independence(spans_a,obs_a,spans_b,obs_b):
        if set(obs_a)&set(obs_b):return 'not_established'
        if any(_spans_overlap(x,y) for x in spans_a if x for y in spans_b if y):
            return 'not_established'
        return 'not_assessed'
    def _reading_proof(role,readings,status):
        return {'role':role,'status':status,
                'centers':[{'pc':a,'mode':b} for a,b in sorted({(x['target_pc'],x['mode']) for x in readings},key=lambda z:(z[0] is None,z[0],z[1] or ''))],
                'bases':sorted({x['basis'] for x in readings}),
                'observation_indices':sorted({x['observation_index'] for x in readings}),
                'support_span_ticks':[x['support_span_ticks'] for x in readings]}
    conflicts=[]
    # A. Every date already signalled competing_targets becomes an entry
    # listing, per center, its bases and source observation indices.
    for entry in timeline:
        if entry['status']!='competing_targets':continue
        proofs=[]
        for c in entry['center_candidates']:
            reads=[x for x in entry['readings'] if (x['target_pc'],x['mode'])==(c['pc'],c['mode'])]
            p=_reading_proof('center_candidate',reads,'competing_target_candidate')
            p.update({'center':{'pc':c['pc'],'mode':c['mode']},
                      'formula_indices':list(c['formula_indices']),
                      'region_indices':list(c['region_indices'])})
            proofs.append(p)
        first_center=(entry['center_candidates'][0]['pc'],entry['center_candidates'][0]['mode'])
        conflicts.append({'kind':'competing_centers_same_date','tick':entry['tick'],
            'ticks':[entry['tick']],'status':'competing_targets','proofs':proofs,
            'bases':sorted({x['basis'] for x in entry['readings']}),
            'observation_indices':sorted({x['observation_index'] for x in entry['readings']}),
            'independence':_independence(
                [x['support_span_ticks'] for x in entry['readings'] if (x['target_pc'],x['mode'])==first_center],
                [x['observation_index'] for x in entry['readings'] if (x['target_pc'],x['mode'])==first_center],
                [x['support_span_ticks'] for x in entry['readings'] if (x['target_pc'],x['mode'])!=first_center],
                [x['observation_index'] for x in entry['readings'] if (x['target_pc'],x['mode'])!=first_center]),
            'elected_center':None,'resolution':'none_elected_or_fused'})
    # B. Regional destination outside the shared (opening/closing) reference
    # set of a co-localised phrase partition. The shared set is an
    # intersection of reference candidates, not a global tonic claim.
    region_basis=('written_tonal_installation_comparison' if coordinates=='score_ticks'
                  else 'tonal_installation_comparison')
    for pi,p in enumerate(partitions):
        shared=[(c['pc'],c['mode']) for c in p.get('shared') or []]
        if not shared:continue
        pspan=partition_spans[pi] if pi<len(partition_spans) else None
        for j,r in enumerate(regions):
            dest=r.get('destination') or {}
            dkey=(dest.get('pc'),dest.get('mode'))
            if dkey in shared:continue
            if pspan is not None and not _spans_overlap(r['support_span_ticks'],pspan):continue
            conflicts.append({'kind':'regional_destination_vs_shared_phrase_reference',
                'tick':(r.get('destination_ticks') or [None])[0],'ticks':list(r.get('destination_ticks') or []),
                'status':'regional_destination_not_in_shared_reference_set',
                'proofs':[
                    {'role':'regional_destination','status':'regional_destination_candidate',
                     'observation_index':r['observation_index'],'basis':region_basis,
                     'center':dest,'reference_center':r.get('reference'),
                     'reference_tick':r.get('reference_tick'),'destination_ticks':list(r.get('destination_ticks') or []),
                     'support_span_ticks':r.get('support_span_ticks'),'continuation':r.get('continuation')},
                    {'role':'shared_phrase_reference','status':'shared_reference_candidate',
                     'observation_index':p['observation_index'],'basis':'harmonic_phrase_hierarchy_shared_reference',
                     'centers':[{'pc':a,'mode':b} for a,b in shared],
                     'opening_reference_candidates':p.get('opening'),'closing_reference_candidates':p.get('closing'),
                     'span_ticks':pspan}],
                'bases':[region_basis,'harmonic_phrase_hierarchy_shared_reference'],
                'observation_indices':sorted({r['observation_index'],p['observation_index']}),
                'independence':_independence([r.get('support_span_ticks')],[r['observation_index']],[pspan],[p['observation_index']]),
                'elected_center':None,'resolution':'none_elected_or_fused'})
    # C1. Declared/hierarchy arrival disjoint from the literal arrival at the
    # same date (MIDI route; hierarchy:literal_* repeats the literal basis
    # and agrees by construction, so it is not a declared counter-proof).
    for entry in timeline:
        literal=[x for x in entry['readings'] if x['basis']=='literal_cadential_shape']
        declared=[x for x in entry['readings']
                  if x['basis']=='declared_symbol_formula'
                  or (x['basis'].startswith('hierarchy:') and x['basis']!='hierarchy:literal_cadential_shape')]
        if not literal or not declared:continue
        lcenters={(x['target_pc'],x['mode']) for x in literal}
        dcenters={(x['target_pc'],x['mode']) for x in declared}
        if lcenters&dcenters:continue
        conflicts.append({'kind':'declared_head_vs_literal_arrival','tick':entry['tick'],
            'ticks':[entry['tick']],'status':'disjoint_declared_and_literal_centers_same_date',
            'proofs':[_reading_proof('literal_arrival',literal,'literal_arrival_candidate'),
                      _reading_proof('declared_hierarchy_arrival',declared,'declared_arrival_candidate')],
            'bases':sorted({x['basis'] for x in literal+declared}),
            'observation_indices':sorted({x['observation_index'] for x in literal+declared}),
            'independence':_independence([x['support_span_ticks'] for x in literal],
                [x['observation_index'] for x in literal],[x['support_span_ticks'] for x in declared],
                [x['observation_index'] for x in declared]),
            'elected_center':None,'resolution':'none_elected_or_fused'})
    # C2. Declared dominant destinations on the score route already declared
    # without co-located written regional correspondence. The written side
    # is the literal regional destination route; without-correspondence is
    # a source status, never a refutation (preserved verbatim below).
    for dq in declared_queries:
        for cand in dq['candidates']:
            comp=(cand or {}).get('tonal_region_comparison') or {}
            for prow in comp.get('policies') or []:
                for d in prow.get('destinations') or []:
                    if d.get('status')!='without_correspondence':continue
                    head=list(d.get('head_span_ticks') or [])
                    conflicts.append({'kind':'declared_head_without_literal_regional_correspondence',
                        'tick':head[0] if head else None,'ticks':head,
                        'status':'declared_destination_without_correspondence',
                        'proofs':[
                            {'role':'declared_head','status':d.get('status'),'reason':d.get('reason'),
                             'observation_index':dq['observation_index'],'basis':'declared_harmonic_hierarchy',
                             'policy':prow.get('policy'),'policy_promoted':prow.get('promoted'),
                             'target':{'pc':d.get('target_pc'),'mode':d.get('mode')},
                             'head_quality':d.get('head_quality'),'head_span_ticks':head,
                             'without_correspondence_is_refutation':d.get('without_correspondence_is_refutation')},
                            {'role':'literal_written_region','status':'no_co_located_destination_same_target_mode_overlapping_both_declarations',
                             'basis':'written_tonal_installation_comparison',
                             'region_count':comp.get('region_count'),
                             'convergence':comp.get('symbol_accompaniment_convergence'),
                             'accompaniment_status':comp.get('accompaniment_status')}],
                        'bases':['declared_harmonic_hierarchy','written_tonal_installation_comparison'],
                        'observation_indices':[dq['observation_index']],
                        'independence':_independence([head],[dq['observation_index']],
                            [r.get('support_span_ticks') for r in regions],
                            [r['observation_index'] for r in regions]),
                        'elected_center':None,'resolution':'none_elected_or_fused'})
    # D. Memory destinations whose chronology link is not concordant with
    # the actual arrival (historical witnesses and retrospective actual
    # alike; concordant links produce no entry).
    for link in memory_links:
        sides=[('historical_witness',w) for w in link['historical_witnesses']]
        if link.get('retrospective_actual'):sides.append(('retrospective_actual',link['retrospective_actual']))
        for role,w in sides:
            if w['link']=='concordant_target_mode':continue
            conflicts.append({'kind':'memory_target_vs_actual_arrival','tick':w.get('tick'),
                'ticks':[w.get('tick')],'status':w['link'],'proofs':[
                    {'role':'memory_destination','basis':'memory_harmonic_destination',
                     'observation_index':link['observation_index'],'status':link['status'],
                     'query_tick':link.get('query_tick'),'expected_target_pc':link.get('expected_target_pc'),
                     'witness_role':role,'destination_tick':w.get('tick'),'destination_keys':w.get('keys'),
                     'arrival_modes':w.get('arrival_modes'),'link':w['link'],
                     'scopes':w.get('scopes') if role=='historical_witness' else None},
                    {'role':'actual_arrival','basis':w.get('bases'),'status':w['link'],
                     'tick':w.get('tick'),'arrival_index':w.get('arrival_index'),
                     'region_indices_at_tick':w.get('region_indices_at_tick')}],
                'bases':['memory_harmonic_destination']+list(w.get('bases') or []),
                'observation_indices':[link['observation_index']],
                'independence':('not_established' if w.get('arrival_index') is not None else 'not_assessed'),
                'elected_center':None,'resolution':'none_elected_or_fused'})
    conflict_register={'status':'conflicts_observed' if conflicts else 'no_conflict_observed',
                       'conflict_count':len(conflicts),
                       'conflict_kind_counts':dict(Counter(c['kind'] for c in conflicts)),
                       'conflicts':conflicts,
                       'independence':'not_established_when_source_events_overlap; never established from co-location alone',
                       'resolution':'none_elected_or_fused'}
    return {'coordinate_system':coordinates,'ticks_per_quarter':ppq,'span_ticks':[0,end_tick],
            'status':'conditional_overview' if dates or formulas or rhythm or blues_windows or memory_links or motif_links else 'no_harmonic_evidence',
            'arrivals':timeline,'formulas':formulas,'region_comparisons':regions,
            'memory_destination_links':memory_links,
            'memory_query_status_counts':memory_status_counts,
            'motif_pair_localizations':motif_links,
            'motif_query_status_counts':motif_status_counts,
            'harmonic_conflict_register':conflict_register,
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
                      'motif pair localisations are temporal co-locations only: crossing a candidate boundary invalidates neither partition nor motif, containment asserts no phrase function, and contrapuntal/arrival candidates are preserved references, never arrivals',
                      'budget-blocked (budget_exceeded) or unavailable (context_unavailable/no_motif_pair) motif contexts abstain explicitly, never as a silent zero',
                      'harmonic conflict register is navigational only: entries cite co-located disagreements with their proof statuses, elect and fuse nothing, and declare independence not established whenever source events overlap; a without_correspondence declared destination is not a refutation',
                      'unresolved spans remain unassigned; no definitive global key']}

def summarize_overview(r):
    arr=r['arrivals']
    links=r.get('memory_destination_links') or []
    status_counts=dict(r.get('memory_query_status_counts') or Counter(m['status'] for m in links))
    motif_links=r.get('motif_pair_localizations') or []
    conflict_register=r.get('harmonic_conflict_register') or {}
    conflict_entries=conflict_register.get('conflicts') or []
    motif_counts=dict(r.get('motif_query_status_counts') or Counter(m['status'] for m in motif_links))
    motif_occs=[o for m in motif_links for o in m.get('occurrences') or []]
    motif_pairs=[p for m in motif_links for p in m.get('pairs') or []]
    def occ_count(key,*vals):return sum(1 for o in motif_occs if o.get(key) in vals)
    def pair_count(key,*vals):return sum(1 for p in motif_pairs if p.get(key) in vals)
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
        'motif_query_count':len(motif_links),
        'motif_query_status_counts':motif_counts,
        'motif_observed_query_count':motif_counts.get('observed',0),
        'motif_no_pair_query_count':motif_counts.get('no_motif_pair',0),
        'motif_budget_exceeded_query_count':motif_counts.get('budget_exceeded',0),
        'motif_context_unavailable_query_count':motif_counts.get('context_unavailable',0),
        'motif_pair_count':len(motif_pairs),
        'motif_occurrence_count':len(motif_occs),
        'motif_occurrences_crossing_partition_count':occ_count('partition_status','crossing_some_alternative'),
        'motif_occurrences_contained_partition_count':occ_count('partition_status','contained_in_some_alternative'),
        'motif_occurrences_absent_partition_count':occ_count('partition_status','absent_from_all_alternatives'),
        'motif_occurrences_no_partition_count':occ_count('partition_status','no_partition_alternative'),
        'motif_occurrences_crossing_region_count':occ_count('region_status','crossing_some_region_boundary'),
        'motif_occurrences_contained_region_count':occ_count('region_status','contained_in_some_region'),
        'motif_occurrences_absent_region_count':occ_count('region_status','absent_from_all_regions'),
        'motif_occurrences_no_region_count':occ_count('region_status','no_region_comparison'),
        'motif_pairs_crossing_partition_count':pair_count('partition_pair_status','crossing_some_partition_alternative'),
        'motif_pairs_contained_partition_count':pair_count('partition_pair_status','contained_in_all_partition_alternatives'),
        'motif_pairs_crossing_region_count':pair_count('region_pair_status','crossing_some_region_boundary'),
        'motif_pairs_contained_region_count':pair_count('region_pair_status','contained_in_some_region'),
        'motif_pairs_absent_region_count':pair_count('region_pair_status','absent_from_all_regions'),
        'motif_unavailable_slice_count':sum(o.get('unavailable_slice_count') or 0 for o in motif_occs),
        'motif_pair_examples':motif_pairs[:4],
        'harmonic_conflict_register_status':conflict_register.get('status','not_reported_in_source_overview'),
        'harmonic_conflict_count':conflict_register.get('conflict_count',len(conflict_entries)),
        'harmonic_conflict_kind_counts':conflict_register.get('conflict_kind_counts') or dict(Counter(c['kind'] for c in conflict_entries)),
        'harmonic_conflict_examples':conflict_entries[:4],
        'partition_count':sum(len(p['alternatives']) for p in r['partition_alternatives']),
        'rhythm_profile_count':len(r['rhythm_evidence']),
        'arrival_examples':[{'tick':a['tick'],'centers':a['center_candidates']} for a in arr[:4]],
        'region_examples':r['region_comparisons'][:3],
        'blues_window_count':len(r.get('blues_windows',[])),
        'blues_declared_boundary_aligned_count':sum(1 for b in r.get('blues_windows',[]) if b.get('declared_boundary_at_start')),
        'blues_limited_evidence_count':sum(1 for b in r.get('blues_windows',[]) if str(b.get('formal_evidence_status') or '').startswith('limited')),
        'blues_window_examples':r.get('blues_windows',[])[:5],
        'navigation_scope_count':len(r['navigation_scopes'])}
