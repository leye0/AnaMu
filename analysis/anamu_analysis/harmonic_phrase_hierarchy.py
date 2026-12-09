"""Confront harmonic appuis with independent phrase evidence, without a unique graph.

A cut is a candidate at an observed support's end, not a certified phrase
boundary. All alternative partitions retain unresolved surface and local
arrivals. The input reduction remains unchanged.
"""
from collections import defaultdict, Counter
from bisect import bisect_left, bisect_right
from .cadential_relations import cadential_arrivals
from .tonal_relations import tonic_modes
from .phrase_relations import phrase_windows


def phrase_hierarchy(reduction, frames, phrase_roles=(), extent=None):
    windows = reduction['windows']
    selected = [windows[i] for i in reduction['coarsest_supported_partition']]
    if not frames or not selected:
        return None
    start,end = extent or (selected[0]['span_ticks'][0],selected[-1]['span_ticks'][1])
    if start>=end:
        return None
    bar_ends = {w['span_ticks'][1] for w in windows if w['level']==0}
    arrivals = []
    def add(source, target, modes, span, cut, anchor, dest, cues, quality):
        if not (start<=span[0]<span[1]<=end and start<cut<=end):
            return
        arrivals.append({'id':f'arrival:{len(arrivals)}','source':source,
            'target_pc':target,'modes':list(modes),'span_ticks':list(span),
            'candidate_cut_tick':cut,'anchor':anchor,'destination':dest,
            'boundary_evidence':cues,'quality':quality})
    for rel in cadential_arrivals(frames):
        a,b = (frames[rel[k]] for k in ('anchor_index','arrival_index'))
        cut=rel['arrival_key_activity_end_tick']
        add('literal_cadential_shape',rel['candidate_tonic_pc'],rel['tonic_modes'],
            [a['span'][0],cut],cut,
            {'frame_index':rel['anchor_index'],'note_ids':a['ids']},
            {'frame_index':rel['arrival_index'],'note_ids':b['ids'],'onset_tick':b['span'][0]},
            {'positive_pitched_inactivity_after':(rel['silence_before_next_pitched_activity_ticks'] or 0)>0,
             'grid_end':cut in bar_ends,'no_later_pitched_activity':rel['no_later_pitched_activity']},
            rel['relation'])
    for e in reduction['edges']:
        i,j=e['window_indices']; a,b=windows[i],windows[j]
        for d in e['dominant_candidates']:
            if not d['arrival_modes']:continue
            cut=b['span_ticks'][1]
            add('metric_projection',d['expected_target_pc'],d['arrival_modes'],
                [a['span_ticks'][0],cut],cut,{'window_index':i},{'window_index':j,'onset_tick':b['span_ticks'][0]},
                {'grid_end':cut in bar_ends},d['quality'])
    irregular=reduction.get('irregular_reduction',{})
    cores={c['id']:c for context in irregular.get('contexts',[]) for c in context['candidates']}
    for e in irregular.get('arrival_candidates',[]):
        c=cores[e['source_candidate_id']]; j=e['target_window_index']; b=windows[j]; d=e['relation']
        cut=b['span_ticks'][1]
        add('irregular_core_projection',d['expected_target_pc'],d['arrival_modes'],
            [c['span_ticks'][0],cut],cut,{'core_id':c['id']},{'window_index':j,'onset_tick':b['span_ticks'][0]},
            {'grid_end':cut in bar_ends},d['quality'])
    # A literal arrival and projected arrival can overlap but have different
    # endpoints. Link rather than count them as independent confirmation.
    arrivals.sort(key=lambda a:(a['candidate_cut_tick'],a['span_ticks'],a['source'],a['target_pc']))
    groups=defaultdict(list)
    for a in arrivals:
        groups[a['candidate_cut_tick']].append(a)
    returns=reduction['return_network']['nodes']
    roles=[]
    for r in phrase_roles:
        a,b=r['span_ticks']
        if start<=a<b<=end:
            roles.append({'id':f'phrase_role:{len(roles)}','span_ticks':[a,b],
                'relation':r['relation'],'source_line':r.get('source_line'),
                'reference_pc':r.get('reference_pc'),'reference_mode':r.get('reference_mode'),
                'role_windows_ticks':r.get('role_windows_ticks',[]),
                'evidence':r})
    # Match overlapping literal and projected evidence by target, mode and
    # intersection of both the preparation and destination supports.
    def support_span(ref):
        if 'frame_index' in ref:return frames[ref['frame_index']]['span']
        if 'window_index' in ref:return windows[ref['window_index']]['span_ticks']
        return cores[ref['core_id']]['span_ticks']
    def intersects(x,y):return x[0]<y[1] and y[0]<x[1]
    linked=[]
    literals=defaultdict(list)
    for a in arrivals:
        if a['source']=='literal_cadential_shape':
            literals[a['target_pc']].append(a)
    for p in arrivals:
        if p['source']=='literal_cadential_shape':continue
        for l in literals[p['target_pc']]:
            if (set(p['modes'])&set(l['modes'])
                    and intersects(support_span(p['anchor']),support_span(l['anchor']))
                    and intersects(support_span(p['destination']),support_span(l['destination']))):
                linked.append({'literal_id':l['id'],'projected_id':p['id'],
                    'same_cut_tick':l['candidate_cut_tick']==p['candidate_cut_tick'],
                    'common_modes':sorted(set(p['modes'])&set(l['modes'])),
                    'independent_confirmation':False})
    # Same opening and closing root-position readings are a candidate frame of
    # reference; do not choose a center from a histogram of chord frequencies.
    def anchors(f):
        return {(r,m) for r in range(12) for m in tonic_modes(f['keys'],r,min(f['keys']))}
    def supported_anchor(w):
        if w['support']=='unresolved' or not w['stable_registered_bass']:return set()
        return anchors(w)
    opening=anchors(frames[0]); closing=anchors(frames[-1])
    if selected[0]['span_ticks'][0]==frames[0]['span'][0]:
        opening |= supported_anchor(selected[0])
    if selected[-1]['span_ticks'][1]==frames[-1]['span'][1]:
        closing |= supported_anchor(selected[-1])
    references=sorted(opening&closing)
    # Endpoints derive from harmonic evidence, articulation and independently
    # recognized formal roles. Deceptive arrivals (empty modes) stay recorded,
    # but are not used to create an authentic closure.
    specs=[('local_arrival_partition',None,{t for t,aa in groups.items() if any(a['modes'] for a in aa)}),
           ('articulation_supported_partition',None,{t for t,aa in groups.items() if any(a['modes'] and a['boundary_evidence'].get('positive_pitched_inactivity_after') for a in aa)}),
           ('metric_aligned_arrival_partition',None,{t for t,aa in groups.items() if any(a['modes'] and a['boundary_evidence'].get('grid_end') for a in aa)})]
    for pc,mode in references:
        specs.append(('shared_reference_partition',{'pc':pc,'mode':mode},
                      {t for t,aa in groups.items() if any(a['target_pc']==pc and mode in a['modes'] for a in aa)}))
    if roles:
        specs.append(('formal_role_span_partition',None,{t for r in roles for t in r['span_ticks']}))
        # Internal role units are subphrase evidence, not additional
        # cadential closures. Their cuts need not refine arrival partitions.
        role_cuts={t for r in roles for a,b in r['role_windows_ticks']
                   if r['span_ticks'][0]<=a<b<=r['span_ticks'][1] for t in (a,b)}
        if role_cuts:
            specs.append(('formal_role_unit_partition',None,role_cuts|{t for r in roles for t in r['span_ticks']}))
    policies=[]
    for name,reference,cuts in specs:
        cuts=sorted({start,end}|{t for t in cuts if start<t<end})
        policies.append({'policy':name,'reference':reference,'cuts_ticks':cuts})
    # Equal partitions are one set of intervals with multiple bases, not
    # independent evidence. The whole-work span never requires a cadence.
    alternatives={}
    win_starts=[w['span_ticks'][0] for w in selected]
    win_ends=[w['span_ticks'][1] for w in selected]
    date_keys=sorted(groups)
    for p in policies:
        cuts=p['cuts_ticks']; key=tuple(cuts)
        if key in alternatives:
            alternatives[key]['policies'].append(p['policy'])
            if p['reference'] is not None:alternatives[key]['references'].append(p['reference'])
            continue
        units=[]
        for a,b in zip(cuts,cuts[1:]):
            ws=selected[bisect_right(win_ends,a):bisect_left(win_starts,b)]
            overlap=lambda span: span[0]<b and a<span[1]
            contains=lambda span: a<=span[0] and span[1]<=b
            unit_arrivals=[x for t in date_keys[bisect_right(date_keys,a):bisect_right(date_keys,b)] for x in groups[t]]
            ticks=sum(min(b,w['span_ticks'][1])-max(a,w['span_ticks'][0]) for w in ws)
            units.append({'span_ticks':[a,b],
                'intersecting_selected_window_indices':[w['window_index'] for w in ws],
                'unresolved_window_indices':[w['window_index'] for w in ws if w['support']=='unresolved'],
                'uncovered_by_grid_ticks':b-a-ticks,
                'contained_arrival_ids':[x['id'] for x in unit_arrivals if contains(x['span_ticks'])],
                'arrival_ids_crossing_start':[x['id'] for x in unit_arrivals if x['span_ticks'][0]<a],
                'ending_arrival_ids':[x['id'] for x in groups.get(b,[])],
                'contained_return_ids':[n['id'] for n in returns if contains(n['span_ticks'])],
                'overlapping_uncontained_return_ids':[n['id'] for n in returns if overlap(n['span_ticks']) and not contains(n['span_ticks'])],
                'contained_formal_role_ids':[r['id'] for r in roles if contains(r['span_ticks'])],
                'overlapping_uncontained_formal_role_ids':[r['id'] for r in roles if overlap(r['span_ticks']) and not contains(r['span_ticks'])],
                'phrase_function':'not_established'})
        boundaries=[]
        for t in cuts[1:-1]:
            boundaries.append({'tick':t,'arrival_ids':[a['id'] for a in groups.get(t,[])],
                'crossing_return_ids':[n['id'] for n in returns if n['span_ticks'][0]<t<n['span_ticks'][1]],
                'crossing_formal_role_ids':[r['id'] for r in roles if r['span_ticks'][0]<t<r['span_ticks'][1]]})
        alternatives[key]={'id':f'hierarchy:{len(alternatives)}','policies':[p['policy']],
            'references':[p['reference']] if p['reference'] is not None else [],
            'span_ticks':[start,end],'units':units,'internal_boundaries':boundaries,
            'selection':'not_established'}
    # Local arrival inside longer return, including conflicting reference
    # targets. A return can cross a plausible phrase end without cancelling it.
    nested=[]
    for n in returns:
        a,b=n['span_ticks']
        inside=[x for t in date_keys[bisect_right(date_keys,a):bisect_left(date_keys,b)] for x in groups[t]
                if a<=x['span_ticks'][0] and x['modes']]
        if inside:
            nested.append({'return_id':n['id'],'span_ticks':[a,b],
                'interior_arrival_ids':[x['id'] for x in inside],
                'interior_target_pcs':sorted({x['target_pc'] for x in inside}),
                'different_target_arrival_ids':[x['id'] for x in inside if x['target_pc'] not in
                    {r['root_pc'] for r in windows[n['window_indices'][0]]['exact_collection_readings']} ]})
    # A hierarchy of partitions exists only when all cuts of one partition
    # are present in another. Preserve nonnested competing decompositions.
    relations=[]
    for i,(x,a) in enumerate(alternatives.items()):
        for y,b in list(alternatives.items())[i+1:]:
            cx,cy=set(x),set(y)
            if cx<cy or cy<cx:
                coarse,fine=(a,b) if cx<cy else (b,a)
                groups=[]
                for j,u in enumerate(coarse['units']):
                    x0,x1=u['span_ticks']
                    groups.append({'coarse_unit_index':j,'fine_unit_indices':[k for k,v in enumerate(fine['units'])
                        if x0<=v['span_ticks'][0] and v['span_ticks'][1]<=x1]})
                relations.append({'relation':'partition_refinement','coarse_id':coarse['id'],'fine_id':fine['id'],
                    'unit_correspondences':groups,'structural_dependency':'not_established'})
            else:
                relations.append({'relation':'nonnested_competing_partitions','alternative_ids':[a['id'],b['id']],
                    'shared_cut_ticks':sorted((cx&cy)-{start,end}),
                    'exclusive_cut_ticks':[sorted(cx-cy),sorted(cy-cx)]})
    # Compare every alternative with the same extent and independent role spans.
    out={'span_ticks':[start,end],'opening_reference_candidates':[{'pc':p,'mode':m} for p,m in sorted(opening)],
         'closing_reference_candidates':[{'pc':p,'mode':m} for p,m in sorted(closing)],
         'shared_reference_candidates':[{'pc':p,'mode':m} for p,m in references],
         'arrivals':arrivals,'arrival_correspondences':linked,'formal_roles':roles,'alternatives':list(alternatives.values()),
         'partition_relations':relations,
         'returns_with_interior_arrivals':nested,
         'global_tonality_and_phrase_hierarchy':'not_established'}
    return out


def summarize_phrase_hierarchy(row):
    """Compact comparable evidence; full paths remain in the observation."""
    return {'span_ticks':row['span_ticks'],
        'opening_reference_candidates':row['opening_reference_candidates'],
        'closing_reference_candidates':row['closing_reference_candidates'],
        'shared_reference_candidates':row['shared_reference_candidates'],
        'arrival_counts_by_source':dict(Counter(a['source'] for a in row['arrivals'])),
        'arrival_targets':dict(Counter(str(a['target_pc']) for a in row['arrivals'] if a['modes'])),
        'overlapping_literal_projected_arrivals':len(row['arrival_correspondences']),
        'partition_relation_counts':dict(Counter(r['relation'] for r in row['partition_relations'])),
        'formal_role_count':len(row['formal_roles']),
        'formal_role_kinds':dict(Counter(r['relation'] for r in row['formal_roles'])),
        'alternatives':[{'policies':a['policies'],'references':a['references'],
                         'unit_count':len(a['units']),
                         'first_internal_cut_ticks':[b['tick'] for b in a['internal_boundaries'][:12]],
                         'boundaries_crossed_by_returns':sum(bool(b['crossing_return_ids']) for b in a['internal_boundaries']),
                         'boundaries_crossed_by_formal_roles':sum(bool(b['crossing_formal_role_ids']) for b in a['internal_boundaries']),
                         'units_with_unresolved_windows':sum(bool(u['unresolved_window_indices']) for u in a['units']),
                         'uncovered_by_grid_ticks':sum(u['uncovered_by_grid_ticks'] for u in a['units'])}
                        for a in row['alternatives']],
        'returns_with_interior_arrivals':len(row['returns_with_interior_arrivals']),
        'returns_with_different_target_arrivals':sum(bool(n['different_target_arrival_ids']) for n in row['returns_with_interior_arrivals']),
        'global_tonality_and_phrase_hierarchy':row['global_tonality_and_phrase_hierarchy']}


def written_phrase_roles(score, frames, scales):
    """Adapt explicit written addresses and tie chains to the common role operator.

    Only full aligned metric regions are admitted by this particular formal
    model; an implicit/partial bar restarts the region after its actual end.
    A chord in one written line excludes that line, not the other parts.
    """
    ppq=score['ticks_per_quarter']
    lines=defaultdict(list)
    for n in score['notes']:
        if n['kind']=='pitched':
            lines[n['line']].append(n)
    usable={}
    for line,notes in sorted(lines.items()):
        notes.sort(key=lambda n:(n['onset_tick'],n['id']))
        if any(a['release_tick']>b['onset_tick'] for a,b in zip(notes,notes[1:])):
            continue
        events=[]; chains={}
        for n in notes:
            chain=n.get('tie_chain_id')
            if n['attack']:
                event={'id':n['id'],'midi_key':n['concert_pitch']['key'],
                       'onset_tick':n['onset_tick'],'release_tick':n['release_tick'],
                       'key_duration_ticks':n['release_tick']-n['onset_tick']}
                events.append(event)
                if chain is not None:chains[chain]=event
            elif chain in chains and chains[chain]['release_tick']==n['onset_tick'] and chains[chain]['midi_key']==n['concert_pitch']['key']:
                event=chains[chain];event['release_tick']=n['release_tick']
                event['key_duration_ticks']=event['release_tick']-event['onset_tick']
            else:
                events=[];break
        if events:usable[line]=events
    # Split at meter changes, gaps and partial measures; use actual bar
    # origins. No extrapolation of an incomplete bar into a formal model.
    regions=[]
    for m in score['measures']:
        a,b=m['span_ticks'];num,den=m['signature']
        if m.get('implicit') or (b-a)*den!=4*num*ppq:
            continue
        sig=(num,den)
        if regions and regions[-1][1]==a and regions[-1][2]==sig:
            regions[-1][1]=b
        else:regions.append([a,b,sig])
    for a,b,(num,den) in regions:
        fs=[f for f in frames if a<=f['span'][0] and f['span'][1]<=b]
        if not fs:continue
        features={'time_signature_events':[{'tick':a,'numerator':num,'denominator':den}],
                  'ticks_per_quarter':ppq,'end_tick':b}
        yield from phrase_windows(fs,usable,features,scales)
