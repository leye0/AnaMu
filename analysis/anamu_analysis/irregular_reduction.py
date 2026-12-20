"""Event-anchored alternatives for unresolved harmonic windows.

No metric partition is overwritten. Chord members, proven stepwise
excursions, and an independently observed lowest pitch remain separate.
"""
from collections import defaultdict
from .voice_leading import step
from .tonal_relations import dominant_relation


def irregular_reductions(frames, attacks, windows, templates, note_keys, max_cuts=64):
    if not note_keys:
        return {'contexts': [], 'arrival_candidates': [], 'adjacent_core_comparisons': [], 'unresolved_runs': [], 'skipped': []}
    events = {}
    for f in frames:
        inverse = {uid: line for line, uid in (f.get('line_note_ids') or {}).items()}
        for uid in f['ids']:
            if uid not in note_keys:
                continue
            if uid not in events:
                events[uid]={'id':uid,'key':note_keys[uid], 'span_ticks':list(f['span']),
                    'line':inverse.get(uid),'continuous':True}
            else:
                e=events[uid]
                if e['span_ticks'][1]!=f['span'][0]:e['continuous']=False
                e['span_ticks'][1]=f['span'][1]
                if e['line']!=inverse.get(uid):e['line']=None
    attack_ids={uid for _,_,uid in attacks}
    by_line=defaultdict(list)
    for e in events.values():
        if e['line'] is not None:by_line[e['line']].append(e)
    paths=defaultdict(list)
    for line,es in by_line.items():
        es.sort(key=lambda e:(e['span_ticks'],e['id']))
        for i,e in enumerate(es):
            # Up to three interior events. All movements remain literal.
            for n in range(1,4):
                seq=es[i:i+n+2]
                if len(seq)!=n+2 or not all(x['continuous'] and x['id'] in attack_ids for x in seq):continue
                if any(x['span_ticks'][1]!=y['span_ticks'][0] for x,y in zip(seq,seq[1:])):continue
                ds=[y['key']-x['key'] for x,y in zip(seq,seq[1:])]
                if not all(step(d) for d in ds):continue
                if all(d>0 for d in ds) or all(d<0 for d in ds):kind='stepwise_passing_path'
                elif seq[0]['key']==seq[-1]['key'] and sum(x*y<0 for x,y in zip(ds,ds[1:]))==1:kind='stepwise_return_excursion'
                else:continue
                row={'relation':kind,'line':line,'events':seq,'moves_semitones':ds}
                for x in seq[1:-1]:paths[x['id']].append(row)
    shapes=defaultdict(list)
    for root in range(12):
        for name, offsets in templates.items():
            cs=frozenset((root+d)%12 for d in offsets)
            shapes[len(cs)].append((root,name,cs))
    contexts=[];skipped=[];unresolved=[]
    for w in windows:
        if w['level']!=0 or w['support']!='unresolved':continue
        fs=w['surface_frames']; runs=[]
        for f in fs:
            bass=min(f['keys'])
            if not runs or runs[-1][-1]['span_ticks'][1]!=f['span_ticks'][0] or min(runs[-1][-1]['keys'])!=bass:
                runs.append([])
            runs[-1].append(f)
        for run in runs:
            a,b=run[0]['span_ticks'][0],run[-1]['span_ticks'][1]
            bass=min(run[0]['keys']); candidates=[]
            if len(run)>max_cuts:
                skipped.append({'window_index':w['window_index'],'span_ticks':[a,b],'reason':'cut_budget_full_span_only'})
                spans=[(0,len(run))]
            else:
                # Prefixes/suffixes anchored in a real measure/bass/gap edge;
                # arbitrary interior cherry-picking is not permitted.
                spans=sorted({(0,j) for j in range(3,len(run)+1)}|{(j,len(run)) for j in range(max(0,len(run)-2))})
            for i,j in spans:
                part=run[i:j];start,end=part[0]['span_ticks'][0],part[-1]['span_ticks'][1]
                ids=set().union(*(set(f['note_ids']) for f in part))
                if not ids<=events.keys() or any(set(f['keys'])!={events[uid]['key'] for uid in f['note_ids']} for f in part):continue
                bass_ids={uid for uid in ids if events[uid]['key']==bass}
                held=set.intersection(*(set(f['note_ids'])&bass_ids for f in part))
                for mode in ('whole_texture','upper_over_registered_bass'):
                    active=ids if mode=='whole_texture' else ids-bass_ids
                    pcs={events[uid]['key']%12 for uid in active}
                    if len(pcs)<3:continue
                    for size in (3,4):
                        for root,name,cs in shapes[size]:
                            if not cs<=pcs:continue
                            if mode!='whole_texture' and bass%12 in cs:continue
                            foreign={uid for uid in active if events[uid]['key']%12 not in cs}
                            proofs=[];covered=set()
                            for uid in sorted(foreign):
                                for path in paths[uid]:
                                    seq=path['events']
                                    if not all(x['id'] in active and start<=x['span_ticks'][0] and x['span_ticks'][1]<=end for x in seq):continue
                                    if seq[0]['key']%12 not in cs or seq[-1]['key']%12 not in cs:continue
                                    if not all(x['id'] in foreign for x in seq[1:-1]):continue
                                    covered.update(x['id'] for x in seq[1:-1])
                                    if path not in proofs:proofs.append(path)
                            if covered!=foreign:continue
                            core_ids=active-foreign
                            core_keys=sorted({events[uid]['key'] for uid in core_ids})
                            onset_groups={events[uid]['span_ticks'][0] for uid in core_ids-bass_ids if uid in attack_ids and start<=events[uid]['span_ticks'][0]<end}
                            literal=any(cs<={events[uid]['key']%12 for uid in f['note_ids'] if uid in core_ids} for f in part)
                            if not literal and (len(onset_groups)<3 or not (held or w['repeated_registered_attack_pattern'] or proofs)):continue
                            if not proofs and mode=='whole_texture' and literal and all({k%12 for k in f['keys']}==cs for f in part):continue
                            candidates.append({'span_ticks':[start,end],'mode':mode,'root_pc':root,'template':name,
                                'core_pitch_classes':sorted(cs),'core_keys':core_keys,'core_event_ids':sorted(core_ids),
                                'ornamental_event_ids':sorted(foreign),'ornament_paths':proofs,'registered_bass':bass,
                                'bass_event_ids':sorted(bass_ids),'held_bass_event_ids':sorted(held),
                                'literal_core_cooccurrence':literal,'surface_event_ids':sorted(ids),
                                'basis':'explicit_stepwise_elaboration' if proofs else 'independent_bass_and_upper_collection' if mode!='whole_texture' else 'nonrepeating_accumulation',
                                'outside_candidate_spans':([ [a,start] ] if a<start else [])+([ [end,b] ] if end<b else []),
                                'function':'not_established'})
            # Containment is only a search pruning rule for the same reading,
            # not preference over different chord identities or bass models.
            groups=defaultdict(list)
            for c in candidates:groups[(c['mode'],c['root_pc'],c['template'])].append(c)
            maximal=[]
            for group in groups.values():
                furthest=-1
                for c in sorted(group,key=lambda c:(c['span_ticks'][0],-c['span_ticks'][1])):
                    if c['span_ticks'][1]>furthest:maximal.append(c);furthest=c['span_ticks'][1]
            if maximal:
                maximal.sort(key=lambda c:(c['span_ticks'],c['mode'],c['root_pc'],c['template']))
                for k,c in enumerate(maximal):c['id']=f"irregular:{w['window_index']}:{a}:{k}"
                contexts.append({'window_index':w['window_index'],'span_ticks':[a,b], 'candidates':maximal,
                    'uncovered_surface_spans':[f['span_ticks'] for f in run if not any(c['span_ticks'][0]<=f['span_ticks'][0] and f['span_ticks'][1]<=c['span_ticks'][1] for c in maximal)],
                    'selection':'not_established'})
            else:
                unresolved.append({'window_index':w['window_index'],'span_ticks':[a,b],
                    'surface_event_ids':sorted(set().union(*(set(f['note_ids']) for f in run))),
                    'reason':'no_supported_core_in_search_perimeter'})
    # Compare only touching anchor endpoints, not arbitrary later targets.
    arrivals=[];targets={w['span_ticks'][0]:w for w in windows if w['level']==0 and w['support']!='unresolved' and w['stable_registered_bass']}
    for context in contexts:
        for c in context['candidates']:
            target=targets.get(c['span_ticks'][1])
            if target is None:continue
            for d in dominant_relation({'keys':c['core_keys'],'lines':None},{'keys':target['keys'],'lines':None}):
                if d['arrival_modes']:
                    arrivals.append({'source_candidate_id':c['id'],'target_window_index':target['window_index'], 'relation':d,
                        'registered_bass_motion':min(target['keys'])-c['registered_bass'], 'basis':'projected_core_to_supported_collection_not_voice_resolution'})
    # Keep touching alternatives, including different cuts. A comparison of
    # cores cannot make the omitted surface into a sounding chord or cadence.
    starts=defaultdict(list); ends=defaultdict(list)
    for context in contexts:
        for c in context['candidates']:
            starts[c['span_ticks'][0]].append(c);ends[c['span_ticks'][1]].append(c)
    for w in targets.values():
        c={'id':f"window:{w['window_index']}",'core_keys':w['keys'],
            'registered_bass':min(w['keys']),'mode':'supported_metric_window'}
        starts[w['span_ticks'][0]].append(c);ends[w['span_ticks'][1]].append(c)
    comparisons=[]
    for t in sorted(starts.keys()&ends.keys()):
        for x in ends[t]:
            for y in starts[t]:
                if x['mode']==y['mode']=='supported_metric_window':continue
                comparisons.append({'boundary_tick':t,'source_id':x['id'],'target_id':y['id'],
                    'common_pitch_classes':sorted({k%12 for k in x['core_keys']}&{k%12 for k in y['core_keys']}),
                    'registered_bass_motion':y['registered_bass']-x['registered_bass'],
                    'dominant_candidates':dominant_relation({'keys':x['core_keys'],'lines':None},{'keys':y['core_keys'],'lines':None}),
                    'basis':'touching_candidate_cores_not_voice_motion'})
    return {'contexts':contexts,'arrival_candidates':arrivals,'adjacent_core_comparisons':comparisons,
            'unresolved_runs':unresolved,'skipped':skipped}
