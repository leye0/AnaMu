"""Motivic role transfer and recurring companion evidence, on existing entry reports."""
from collections import Counter, defaultdict
from .melodic_relations import key_interval_overlap


def role_transfer(subject_lines, companion_lines):
    """Encoded assignment, separate from vertical register or musical function."""
    a,b=subject_lines;x,y=companion_lines
    return dict(subject_transfer=a!=b,companion_transfer=x!=y,
                reciprocal_voice_assignment=a==y and b==x)


def companion_role_network(entries, associations, notes, episodes=(), fragment_reports=(),
                           max_links=60000):
    """Join exact event IDs, not inferred identities; complete and partial entries differ."""
    if max_links<1:raise ValueError('positive link budget required')
    lookup={n['id']:n for n in notes}
    complete=[(i,e) for i,e in enumerate(entries) if e['complete']]
    membership={}
    for i,e in enumerate(entries):
        ids=e['best'].get('realization_note_ids',e['best']['note_ids'])
        membership[i]=set(ids)
    ep_by_pair=defaultdict(set)
    for i,ep in enumerate(episodes):
        for phase in ep['dissonant_phases']:
            ep_by_pair[frozenset(phase['note_ids'])].add(i)
    nodes=[];node_index={};edges=[];dialogues=[];counts=Counter();links=0
    def blocked():
        return dict(status='blocked',reason='link_budget',max_links=max_links)
    for ai,a in enumerate(associations['associations']):
        ids_pair=a['companion_note_ids']
        indices=a['entry_indices']
        occurrence_indices=[]
        for j,(ei,ids,line) in enumerate(zip(indices,ids_pair,a['companion_lines'])):
            key=(ei,line,tuple(ids))
            if key not in node_index:
                ns=[lookup[u] for u in ids];start=ns[0]['onset_tick'];end=max(n['release_tick'] for n in ns)
                # Earlier subject in the companion voice, now continuing under
                # the current entry; no gap bound or functional inference.
                prior=[(i,e) for i,e in complete if e['line']==line and e['best']['span_ticks'][1]<=start]
                latest=max((e['best']['span_ticks'][1] for _,e in prior),default=None)
                preceding=[i for i,e in prior if e['best']['span_ticks'][1]==latest]
                member=[i for i,e in complete if e['line']==line and membership[i]&set(ids)]
                fragments=a['companion_fragment_coverage'][j]
                derivation=('unavailable' if fragments is None else 'fully_reference_fragment_compatible'
                    if len(fragments)==len(ids) else 'partly_reference_fragment_compatible' if fragments else 'no_exact_reference_fragment_found')
                matched_ep=sorted({k for v in a['encounters'][j]
                    for k in ep_by_pair[frozenset((v['subject_note_id'],v['companion_note_id']))]
                    if max(episodes[k]['dissonance_span_ticks'][0],v['relative_span_ticks'][0]+entries[ei]['start_tick'])<
                       min(episodes[k]['dissonance_span_ticks'][1],v['relative_span_ticks'][1]+entries[ei]['start_tick'])})
                ix=len(nodes);node_index[key]=ix
                nodes.append(dict(occurrence_index=ix,entry_index=ei,subject_line=entries[ei]['line'],
                    companion_line=line,note_ids=ids,span_ticks=[start,end],
                    preceding_same_line_complete_entry_indices=preceding,
                    ticks_since_previous_complete_entry=start-latest if latest is not None else None,
                    overlapping_complete_entry_membership=member,
                    reference_fragment_status=derivation,reference_fragment_attack_offsets=fragments,
                    dissonance_episode_indices=matched_ep))
                links+=len(preceding)+len(member)+len(matched_ep)+len(ids)
            occurrence_indices.append(node_index[key])
        x,y=[nodes[i] for i in occurrence_indices]
        roles=role_transfer([x['subject_line'],y['subject_line']],[x['companion_line'],y['companion_line']])
        edges.append(dict(association_index=ai,occurrence_indices=occurrence_indices,
            **roles,classification=a['classification'],
            strict_register_reversal=a['strict_register_reversal'],
            interval_family_change_count=len(a['interval_family_changes']),
            dissonance_episode_indices=[x['dissonance_episode_indices'],y['dissonance_episode_indices']]))
        for role,observed in roles.items():counts[role]+=observed
        counts['strict_register_reversal']+=a['strict_register_reversal']
        links+=1
        if links>max_links:return blocked()
    # Include complete/partial overlaps, and fragment exchanges only when
    # the shared reference core has actual disjoint events in both voices.
    for i,a in enumerate(entries):
        for j in range(i+1,len(entries)):
            b=entries[j]
            if a['line']==b['line']:continue
            sa,sb=a['best']['span_ticks'],b['best']['span_ticks']
            if sb[0]>=sa[1]:break
            if sa[0]==sb[0]:continue
            common=max(0,min(sa[1],sb[1])-max(sa[0],sb[0]))
            if not common or membership[i]&membership[j]:continue
            overlap=key_interval_overlap([lookup[u] for u in sorted(membership[i],key=lambda u:lookup[u]['onset_tick'])],
                                         [lookup[u] for u in sorted(membership[j],key=lambda u:lookup[u]['onset_tick'])])
            dialogues.append(dict(kind='entry_overlap',entry_indices=[i,j],
                lines=[a['line'],b['line']],complete=[a['complete'],b['complete']],
                delay_ticks=sb[0]-sa[0],span_overlap_ticks=common,key_overlap_ticks=overlap))
            links+=1
            if links>max_links:return blocked()
    for oi,report in fragment_reports:
        if report['status']!='observed':continue
        fs=report['fragments']
        for ei,edge in enumerate(report['shared_core_edges']):
            i,j=edge['fragment_indices'];a,b=fs[i],fs[j]
            if a['line']==b['line']:continue
            for ci,c in enumerate(edge['shared_core_alternatives']):
                x,y=[[lookup[u] for u in ids] for ids in c['core_note_ids']]
                if not x or not y:continue
                if c['core_start_ticks'][0]==c['core_start_ticks'][1]:timing='simultaneous_start'
                else:timing='delayed_start'
                overlap=key_interval_overlap(x,y)
                spans=[[n[0]['onset_tick'],n[-1]['release_tick']] for n in (x,y)]
                span_overlap=max(0,min(z[1] for z in spans)-max(z[0] for z in spans))
                dialogues.append(dict(kind='fragment_core_exchange',fragment_observation_index=oi,
                    edge_index=ei,alternative_index=ci,lines=[a['line'],b['line']],
                    core_note_ids=c['core_note_ids'],timing=timing,
                    delay_ticks=c['core_start_delta_ticks'],span_overlap_ticks=span_overlap,
                    key_overlap_ticks=overlap,relative_time_scale=c['relative_time_scale'],
                    relative_pitch_sign=c['relative_pitch_sign']))
                links+=len(x)+len(y)+1
                if links>max_links:return blocked()
    return dict(status='observed',max_links=max_links,evidence_count=links,
        association_search_complete=associations['search_complete_under_contract'],
        fragment_search_status=[dict(observation_index=i,status=r['status']) for i,r in fragment_reports],
        occurrence_count=len(nodes),association_count=len(edges),role_transfer_counts=dict(counts),
        reference_fragment_status_counts=dict(Counter(n['reference_fragment_status'] for n in nodes)),
        dialogue_counts=dict(Counter(d['kind'] for d in dialogues)),
        actual_overlap_dialogue_count=sum(d['key_overlap_ticks']>0 for d in dialogues),
        occurrences=nodes,association_edges=edges,dialogues=dialogues,
        limits=['selected entry extents and exact companion matches, not obligatory countersubject',
                'reciprocal voice assignment and register reversal are distinct observations',
                'episode links are exact pair and time evidence, not global invertibility certification',
                'overlap and succession are not automatically stretto or dialogue function'])


def summarize_role_network(report):
    return {k:v for k,v in report.items() if k not in ('occurrences','association_edges','dialogues')}
