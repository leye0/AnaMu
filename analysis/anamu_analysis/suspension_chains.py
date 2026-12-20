"""Suspension links and chains on explicit pair runs, without requiring cadences."""
from collections import defaultdict, Counter
from .suspension_paths import written_step, suspension_patient_path


def local_suspension_links(pair, run, notes, metric_at=None):
    """Prepared held note, actual encounters, and alternative resolution targets.

    A later target may have a bounded C09 elaboration before it. Its selection
    does not erase an earlier consonance, and duration alone is not a tactus.
    """
    dissonant={'dissonant','bass_fourth'}
    for i in range(1,len(run)):
        pre,first=run[i-1:i+1]
        if pre['interval_context']!='consonant' or first['interval_context'] not in dissonant:
            continue
        if pre['span_ticks'][1]!=first['span_ticks'][0]:
            continue
        start=first['span_ticks'][0]
        for p in (0,1):
            q=1-p
            uid=first['note_ids'][p]
            if pre['note_ids'][p]!=uid or pre['pitches'][q]==first['pitches'][q]:
                continue
            held=notes[uid]
            if not held['onset_tick']<start<held['release_tick']:
                continue
            attacks=[]; targets=[]; seen={uid}; resolved_ids=set(); last=uid
            for j in range(i+1,len(run)):
                old,cur=run[j-1:j+1]
                if old['span_ticks'][1]!=cur['span_ticks'][0]:
                    break
                n=notes[cur['note_ids'][p]]
                if n['id']!=last:
                    if n['id'] in seen or n['onset_tick']!=cur['span_ticks'][0]:
                        break
                    seen.add(n['id']); attacks.append(n); last=n['id']
                if len(attacks)>7:
                    break
                if not attacks or n['id']!=attacks[-1]['id'] or n['id'] in resolved_ids:
                    continue
                if cur['interval_context']!='consonant' or not written_step(held,n):
                    continue
                tick=cur['span_ticks'][0]
                elapsed=n['onset_tick']-start
                if elapsed<=0:
                    continue
                if len(attacks)==1:
                    elaboration={'before_structural_resolution':[],'target_note_id':n['id'],'structural_reduction':'candidate_only'}
                else:
                    elaboration=suspension_patient_path(held,attacks[:-1],[n],elapsed)
                    if elaboration is None:
                        continue
                encounters=run[i:j]
                if any(s['interval_context'] not in dissonant|{'consonant'} for s in encounters):
                    continue
                partners=list(dict.fromkeys(s['note_ids'][q] for s in [first,*encounters,cur]))
                first_consonance=next((s['span_ticks'][0] for s in encounters if s['interval_context']=='consonant'),tick)
                resolved_ids.add(n['id'])
                targets.append({'resolution_note_id':n['id'],'resolution_tick':tick,
                    'patient_step_tick':n['onset_tick'],'consonance_delay_after_step_ticks':tick-n['onset_tick'],
                    'resolution_span_ticks':cur['span_ticks'],'resolution_agent_note_id':cur['note_ids'][q],
                    'resolution_direction':'descending' if n['midi_key']<held['midi_key'] else 'ascending',
                    'elaboration':elaboration,'actual_encounters':encounters,
                    'first_consonance_tick':first_consonance,
                    'later_than_first_consonance':tick>first_consonance,
                    'pre_target_ornament_count':len(attacks)-1,
                    'agent_note_ids':partners,'agent_changed_event':len(partners)>1,
                    'metric_evidence':metric_at(tick) if metric_at else None})
                if len(attacks)==1 and n['midi_key']>held['midi_key']:
                    break
            held_end=held['release_tick']
            initial_end=first['span_ticks'][1]
            for s in run[i+1:]:
                if s['span_ticks'][0]!=initial_end or s['note_ids'][p]!=uid or s['interval_context'] not in dissonant:
                    break
                initial_end=s['span_ticks'][1]
            yield {'patient_line':pair[p],'agent_line':pair[q],'patient_note_id':uid,
                'initial_agent_note_id':first['note_ids'][q],'preparation_span_ticks':pre['span_ticks'],
                'dissonance_start_tick':start,'initial_held_dissonance_span_ticks':[start,initial_end],
                'patient_release_tick':held_end,'initial_interval':first['written_interval'],
                'initial_metric':metric_at(start) if metric_at else None,
                'targets':targets,'status':'candidate' if targets else 'resolution_not_established'}


def suspension_chain_network(links, profiles=()):
    """Join identities, not nearest pitches; separate simultaneous from successive roles.

    Links are pair-relative. Targets are alternatives, not independent notes.
    C09 structural evidence is attached rather than counted as another link.
    """
    links=sorted(links,key=lambda r:(r['dissonance_start_tick'],r['patient_line'],r['agent_line']))
    by_patient=defaultdict(list); by_agent=defaultdict(list); by_key=defaultdict(list)
    for i,r in enumerate(links):
        by_patient[r['patient_note_id']].append(i)
        by_agent[r['initial_agent_note_id']].append(i)
        by_key[(r['patient_note_id'],r['initial_agent_note_id'],r['dissonance_start_tick'])].append(i)
    structural=[]
    for k,p in enumerate(profiles):
        key=(p['patient_note_id'],p['agent_note_id'],p['dissonance']['span_ticks'][0])
        for i in by_key.get(key,[]):
            structural.append({'link_index':i,'four_phase_profile_index':k,
                'structural_resolution_tick':p['resolution']['span_ticks'][0],
                'structural_resolution_note_id':p['resolution_note_id'],
                'perfection_tick':p['perfection']['span_ticks'][0],
                'unit_ticks':p['unit_ticks'],'patient_elaboration':p['patient_elaboration'],
                'agent_trajectory':p['agent_trajectory'],
                'grouping_hypotheses':p['grouping_hypotheses']})
    def overlaps(indices, distinct):
        dates=sorted({t for i in indices for t in links[i]['initial_held_dissonance_span_ticks']})
        rows=[]
        for a,b in zip(dates,dates[1:]):
            active=[i for i in indices if links[i]['initial_held_dissonance_span_ticks'][0]<=a and b<=links[i]['initial_held_dissonance_span_ticks'][1]]
            identities=sorted({links[i][distinct] for i in active})
            if len(identities)>1:
                rows.append({'span_ticks':[a,b],'link_indices':active,'distinct_note_ids':identities})
        return rows
    multi=[]; common=[]
    for uid,indices in sorted(by_patient.items()):
        if len({links[i]['agent_line'] for i in indices})>1:
            multi.append({'patient_note_id':uid,'link_indices':indices,
                'simultaneous':overlaps(indices,'initial_agent_note_id')})
    for uid,indices in sorted(by_agent.items()):
        concurrent=overlaps(indices,'patient_note_id')
        if concurrent:
            aligned=[]
            for overlap in concurrent:
                by_tick=defaultdict(list)
                for i in overlap['link_indices']:
                    for k,t in enumerate(links[i]['targets']):
                        by_tick[t['resolution_tick']].append({'link_index':i,'target_index':k,'patient_note_id':links[i]['patient_note_id']})
                for tick,rs in sorted(by_tick.items()):
                    if len({r['patient_note_id'] for r in rs})>1:
                        aligned.append({'dissonance_overlap_ticks':overlap['span_ticks'],'resolution_tick':tick,'targets':rs})
            common.append({'agent_note_id':uid,'link_indices':indices,'simultaneous':concurrent,
                'aligned_resolution_candidates':aligned,
                'status':'shared_resolution_candidate' if aligned else 'overlap_only_or_unaligned',
                'distinct_patient_note_ids':sorted({p for r in concurrent for p in r['distinct_note_ids']}),
                'resolution_alternatives':[{ 'link_index':i,'ticks':sorted({t['resolution_tick'] for t in links[i]['targets']})} for i in indices]})
    edges=[]; relays=[]
    for i,r in enumerate(links):
        for k,t in enumerate(r['targets']):
            tick=t['resolution_tick']
            for shared,kind in ((t['resolution_note_id'],'resolution_to_preparation'),(t['resolution_agent_note_id'],'agent_becomes_patient')):
                for j in by_patient.get(shared,[]):
                    n=links[j]
                    nt=n['dissonance_start_tick']
                    if i==j or nt<=r['dissonance_start_tick'] or nt<tick:
                        continue
                    # The exact note must still be the prepared patient; the
                    # new preparation must intersect the previous resolution.
                    a,b=n['preparation_span_ticks']; x,y=t['resolution_span_ticks']
                    if max(a,x)>=min(b,y):
                        continue
                    edge={'from_link':i,'from_target':k,'to_link':j,'shared_note_id':shared,
                        'kind':kind,'same_partner':r['agent_line']==n['agent_line'],
                        'resolution_to_next_dissonance_ticks':nt-tick,
                        'start_to_start_ticks':nt-r['dissonance_start_tick'],
                        'metric_evidence':[r['initial_metric'],t['metric_evidence'],n['initial_metric']]}
                    (edges if kind=='resolution_to_preparation' else relays).append(edge)
    # Connected directed paths, retaining branching instead of enumerating
    # exponentially many possible maximal chains.
    outgoing=defaultdict(list); incoming=defaultdict(list)
    for e in [*edges,*relays]:
        outgoing[e['from_link']].append(e['to_link']); incoming[e['to_link']].append(e['from_link'])
    seen=set(); components=[]
    for root in sorted(set(outgoing)|set(incoming)):
        if root in seen:continue
        stack=[root]; component=set()
        while stack:
            i=stack.pop()
            if i in component:continue
            component.add(i); stack.extend(outgoing[i]); stack.extend(incoming[i])
        seen.update(component)
        ordered=sorted(component,key=lambda i:(links[i]['dissonance_start_tick'],i))
        depth={}
        for i in ordered:
            depth[i]=1+max((depth[j] for j in incoming[i]),default=0)
        components.append({'link_indices':ordered,'max_directed_links':max(depth.values()),
            'branching':any(len(set(outgoing[i]))>1 or len(set(incoming[i]))>1 for i in ordered),
            'terminal_link_indices':[i for i in ordered if not outgoing[i]],
            'unresolved_terminal_indices':[i for i in ordered if not outgoing[i] and not links[i]['targets']],
            'edge_intervals_ticks':sorted({e['start_to_start_ticks'] for e in [*edges,*relays] if e['from_link'] in component}),
            'patient_note_ids':sorted({links[i]['patient_note_id'] for i in ordered}),
            'span_ticks':[min(links[i]['dissonance_start_tick'] for i in ordered),
                          max(max([links[i]['initial_held_dissonance_span_ticks'][1],*[t['resolution_tick'] for t in links[i]['targets']]]) for i in ordered)]})
    return {'links':links,'distinct_patient_notes':len(by_patient),'multi_partner_patients':multi,
        'common_agent_groups':common,'resolution_to_preparation_edges':edges,'agent_to_patient_relays':relays,
        'chain_components':components,'four_phase_attachments':structural,
        'target_counts':dict(Counter('ornamented' if t['elaboration']['before_structural_resolution'] else 'direct' for r in links for t in r['targets'])),
        'historical_classification':'candidate_only'}
