"""Join cadential boundaries, sustained destinations and actual suspension evidence."""
from collections import defaultdict, Counter
from bisect import bisect_right


def goal_continuity(notes, start, stop, pc):
    """Continuous exact registered goal, possibly rearticulated, not a pitch-class collage."""
    selected=[n for n in notes if n['onset_tick']<=stop and n['release_tick']>start]
    if not selected or selected[0]['onset_tick']>start or selected[-1]['release_tick']<=stop:
        return None
    if any(n['kind']!='note' for n in selected):
        return None
    first=selected[0]
    if first['midi_key']%12!=pc or any((n['midi_key'],n['diatonic_index'])!=(first['midi_key'],first['diatonic_index']) for n in selected):
        return None
    if any(a['release_tick']!=b['onset_tick'] for a,b in zip(selected,selected[1:])):
        return None
    return {'note_ids':[n['id'] for n in selected],'key':first['midi_key'],
            'kind':'same_event' if len(selected)==1 else 'contiguous_reattacks'}


def closure_sequences(context, spines, *, section_ticks=(), end_tick=None, declared_center_pc=None, phrase_boundary_ticks=()):
    """Compare structural hypotheses; a declared center is independent evidence."""
    if declared_center_pc is not None and declared_center_pc not in range(12):
        raise ValueError('Expected pitch-class center 0..11')
    rows=context['arrivals']
    sections=sorted(set(section_ticks))
    end_tick=end_tick if end_tick is not None else max((n['release_tick'] for ns in spines.values() for n in ns),default=0)
    phrases=set(phrase_boundary_ticks)
    prior=[]; results=[]
    for r in rows:
        tick=r['tick']; section=bisect_right(sections,tick)
        for p in r['plagal_candidates']:
            goal=p['bass']['arrival_pc']
            latest=next((a['tick'] for a in reversed(prior) if a['section']==section),None)
            previous=[a for a in prior if a['section']==section and a['tick']==latest]
            matching=[a for a in previous if a['target_pc']==goal and a['bassizans_supported']]
            witnesses=[]
            if matching:
                for line,ns in spines.items():
                    if line==p['bass']['line']:continue
                    w=goal_continuity(ns,latest,tick,goal)
                    if w:
                        witnesses.append(dict(w,line=line))
            # Explicit supplied phrase boundaries are not inferred from a rest.
            at_phrase=tick in phrases
            final=r['terminal_arrival']; section_end=r['encoded_section_end']
            boundary='terminal' if final else 'section' if section_end else 'declared_phrase' if at_phrase else 'not_established'
            # A final bass and an upper goal may remain through a boundary
            # even while other parts continue their contrapuntal ornamentation.
            boundary_tick=r['following_section_boundary_tick']
            plateau=None
            if boundary_tick is not None and boundary_tick>tick:
                bass=goal_continuity(spines[p['bass']['line']],tick,boundary_tick-1,goal)
                if bass and all(min([n['midi_key']] if n['kind']=='note' else n['midi_keys'])>=bass['key'] for ns in spines.values() for n in ns if n['onset_tick']<boundary_tick and n['release_tick']>tick):
                    upper=[dict(w,line=line) for line,ns in spines.items() if line!=p['bass']['line'] and (w:=goal_continuity(ns,tick,boundary_tick-1,goal))]
                    if upper:
                        plateau={'span_ticks':[tick,boundary_tick],'bass':bass,'upper_goal_witnesses':upper,'other_voices_may_continue':True}
                        if boundary=='not_established':boundary='terminal_goal_plateau' if boundary_tick==end_tick else 'section_goal_plateau'
            relative=None if declared_center_pc is None else (goal-declared_center_pc)%12
            result={'tick':tick,'bass_note_ids':p['bass']['note_ids'],'goal_pc':goal,
                'boundary':boundary,'goal_plateau':plateau,'declared_center_pc':declared_center_pc,'degree_relative_to_declared_center':relative,
                'previous_regular':previous,'matching_bass_supported_regular':matching,'continuous_goal_witnesses':witnesses,
                'supplementum_candidate':bool(witnesses and boundary!='not_established' and not p['mi_formula_indices']),
                'competing_previous_goals':sorted({a['target_pc'] for a in previous if a['target_pc']!=goal}),
                'independent_plagal_boundary_candidate':bool(boundary!='not_established' and not p['mi_formula_indices'] and not witnesses),
                'mi_associated':bool(p['mi_formula_indices']),
                'historical_function':'not_established'}
            if relative==7 and boundary!='not_established':
                result['fifth_degree_boundary_candidate']=True
            else:
                result['fifth_degree_boundary_candidate']=False
            results.append(result)
        for f in r['formulas']:
            if f['formula']=='regular':
                prior.append({'tick':tick,'section':section,'target_pc':f['target_pc'],
                    'arrival_index':f['arrival_index'],'bassizans_supported':bool(f['bassizans_candidates'])})
    return results


def attach_suspension_evidence(context, suspension):
    """Exact arrival identities; support fifths never counted as primary clausulae."""
    index=defaultdict(list)
    for r in context['arrivals']:
        for f in r['formulas']:
            index[(r['tick'],tuple(sorted(f['pair_note_ids'])))].append(f['arrival_index'])
    profiles=suspension['profiles']
    chain=suspension.get('suspension_chain_network',{})
    by_profile=defaultdict(list)
    for a in chain.get('four_phase_attachments',[]):
        by_profile[a['four_phase_profile_index']].append(a['link_index'])
    links_to_components=defaultdict(list)
    for i,c in enumerate(chain.get('chain_components',[])):
        for link in c['link_indices']:
            links_to_components[link].append(i)
    attachments=[]; fifths=[]
    for i,p in enumerate(profiles):
        arrival=p['perfection']; tick=arrival['span_ticks'][0]
        ids=[arrival['agent_note_id'],arrival['patient_note_id']]
        matches=index.get((tick,tuple(sorted(ids))),[])
        links=sorted(set(by_profile[i]))
        attachments.append({'profile_index':i,'perfection_tick':tick,'arrival_note_ids':ids,
            'perfection_kind':p['perfection_kind'],'formula_indices':matches,
            'chain_link_indices':links,'chain_component_indices':sorted({j for l in links for j in links_to_components[l]})})
    for g in suspension['shared_agent_groups']:
        primary=[i for i in g['profile_indices'] if profiles[i]['perfection_kind']=='contrary_unison_or_octave']
        for i in g['profile_indices']:
            if profiles[i]['perfection_kind']!='supporting_fifth':continue
            a=attachments[i]
            fifths.append({'support_profile_index':i,'perfection_tick':a['perfection_tick'],
                'support_note_ids':a['arrival_note_ids'],'primary_profile_indices':primary,
                'primary_formula_indices':sorted({j for k in primary for j in attachments[k]['formula_indices']})})
    return {'profile_attachments':attachments,'supporting_fifths':fifths,
        'matched_primary_profiles':sum(bool(a['formula_indices']) for a in attachments if a['perfection_kind']=='contrary_unison_or_octave'),
        'profiles_with_chain_components':sum(bool(a['chain_component_indices']) for a in attachments)}
