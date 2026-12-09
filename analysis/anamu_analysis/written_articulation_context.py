"""Written polyphonic boundary evidence; not an inference of breathing or phrase function."""
from collections import defaultdict, Counter
from bisect import bisect_right
from .written_continuity import kern_written_continuity
from .modal_counterpoint import line_articulations


def written_articulation_context(score, cadence_context):
    spines=score['spines']
    continuity=kern_written_continuity(score)
    frames=continuity['frames']; dates=[f['span_ticks'][0] for f in frames]
    def frame_at(t):
        i=bisect_right(dates,t)-1
        return frames[i] if i>=0 and frames[i]['span_ticks'][0]<=t<frames[i]['span_ticks'][1] else None
    events=score['written_events']; starts=defaultdict(list); ends=defaultdict(list)
    for n in events:
        starts[n['onset_tick']].append(n);ends[n['release_tick']].append(n)
    releases=defaultdict(list); line_dates={}
    for line,ns in spines.items():
        line_dates[line]=[n['onset_tick'] for n in ns]
        for n in ns:
            releases[n['release_tick']].append((line,n))
    def next_note(line,n):
        ns=spines[line]; i=bisect_right(line_dates[line],n['onset_tick'])
        return ns[i] if i<len(ns) else None
    def context(t):
        f=frame_at(t)
        return {'states_after':{line:s['state'] for line,s in f['lines'].items()} if f else {},
                'held_chain_ids':sorted({i for s in f['lines'].values() for i in s['continuing_chain_ids']}) if f else [],
                'attacked_segment_ids':sorted({i for s in f['lines'].values() for i in s['attack_ids']}) if f else [],
                'collective_state_after':f['state'] if f else 'score_endpoint'}
    def gap_evidence(line,lo,hi):
        if hi<=lo:return {'explicit_rest_ticks':0,'uncovered_ticks':0,'rest_segment_ids':[]}
        i=max(0,bisect_right(dates,lo)-1);rest=0;ids=set()
        for f in frames[i:]:
            a,b=f['span_ticks']
            if a>=hi:break
            s=f['lines'][line]
            if s['state']=='explicit_rest':
                rest+=max(0,min(b,hi)-max(a,lo));ids.update(s['rest_ids'])
        return {'explicit_rest_ticks':rest,'uncovered_ticks':hi-lo-rest,'rest_segment_ids':sorted(ids)}
    marks=[]
    for n in events:
        for field,kind,tick in [('phrase_start_marks','phrase_start',n['onset_tick']),
                                ('phrase_end_marks','phrase_end',n['release_tick']),
                                ('fermata_mark','fermata_on_written_segment',n['release_tick'])]:
            if n.get(field):
                marks.append({'kind':kind,'tick':tick,'line':n['line'],'segment_id':n['id'],
                              'chain_id':n['tie_chain_id'],'source_row':n['source_row'],'mark_count':int(n[field])})
    marks_at=defaultdict(list)
    for m in marks:marks_at[m['tick']].append(m)
    sections={r['tick']:r for r in score.get('section_markers',[])}
    boundaries=[]
    for t in sorted(set(releases)|set(marks_at)|set(sections)|{score['end_tick']}):
        breaks=[]; reattacks=[]
        for line,n in releases[t]:
            nxt=next_note(line,n);nt=nxt['onset_tick'] if nxt else None
            row={'line':line,'released_event_id':n['id'],'kind':n['kind'],
                 'release_tick':t,'next_attack_tick':nt,'next_event_id':nxt['id'] if nxt else None}
            if nt==t:reattacks.append(row);continue
            hi=nt if nt is not None else score['end_tick']
            breaks.append(dict(row,**gap_evidence(line,t,hi),terminal_in_line=nxt is None,
                               gap_ticks=hi-t))
        if not (breaks or marks_at[t] or t in sections or t==score['end_tick']):continue
        c=context(t)
        boundaries.append({'tick':t,'breaks':breaks,'contiguous_rearticulations':reattacks,
                           'literal_marks':marks_at[t],'section_marker':sections.get(t),
                           'score_endpoint':t==score['end_tick'],**c})
    by_tick={r['tick']:r for r in boundaries}
    by_id={n['id']:(line,n) for line,ns in spines.items() for n in ns}
    arrivals=[]
    for a in cadence_context['arrivals']:
        for f in a['formulas']:
            ids=f['pair_note_ids'];ns=[by_id[i] for i in ids]
            ticks=[n['release_tick'] for _,n in ns];lo,hi=min(ticks),max(ticks)
            witnesses=[]
            for line,n in ns:
                t=n['release_tick'];b=by_tick.get(t,{});nxt=next_note(line,n)
                witnesses.append({'line':line,'arrival_event_id':n['id'],'release_tick':t,
                    'next_attack_tick':nxt['onset_tick'] if nxt else None,
                    'has_break':any(x['released_event_id']==n['id'] for x in b.get('breaks',[])),
                    'literal_closure_marks':[m for m in marks_at[t] if m['line']==line and m['chain_id']==n['id'] and m['kind']!='phrase_start'],
                    'other_held_chain_ids':[i for i in context(t)['held_chain_ids'] if i not in ids]})
            arrivals.append({'arrival_tick':a['tick'],'arrival_index':f['arrival_index'],
                             'formula':f['formula'],'target_pc':f['target_pc'],'pair_note_ids':ids,
                             'release_span_ticks':[lo,hi],'synchronous_pair_release':lo==hi,
                             'pair_release_offset_ticks':hi-lo,
                             'witnesses':witnesses,'other_material_after_last_release':context(hi)['collective_state_after'],
                             'encoded_section_end':a['encoded_section_end'],'terminal_arrival':a['terminal_arrival'],
                             'phrase_function':'not_established'})
    section_profiles=[]
    for t in sorted(set(sections)|{score['end_tick']}):
        if t==0:continue
        prev=max([0]+[x for x in sections if x<t])
        lines=[]
        for line,ns in spines.items():
            # Include a note crossing the boundary, not just one beginning in the section.
            candidates=[n for n in ns if n['onset_tick']<t and n['release_tick']>prev]
            if not candidates:
                lines.append({'line':line,'state':'no_material_in_section'});continue
            n=max(candidates,key=lambda n:n['release_tick'])
            rt=n['release_tick']
            lines.append({'line':line,'state':'crossing' if rt>t else 'release_at_boundary' if rt==t else 'earlier_release',
                          'last_event_id':n['id'],'last_release_tick':rt,'attacks_in_section':sum(prev<=x['onset_tick']<t for x in candidates),
                          'distance_to_boundary_ticks':t-rt})
        active=[x for x in lines if 'last_release_tick' in x]
        section_profiles.append({'span_ticks':[prev,t],'boundary_marker':sections.get(t),
            'lines':lines,'all_participating_lines_release_at_boundary':bool(active) and all(x['state']=='release_at_boundary' for x in active),
            'arrival_formula_indices':[a['arrival_index'] for a in arrivals if a['release_span_ticks'][1]==t],
            'phrase_function':'not_established'})
    return {'boundaries':boundaries,'literal_marks':marks,'cadential_release_links':arrivals,
            'section_boundaries':section_profiles,'summary':{
                'boundary_count':len(boundaries),'local_break_boundaries':sum(bool(r['breaks']) for r in boundaries),
                'break_with_other_hold':sum(bool(r['breaks'] and r['held_chain_ids']) for r in boundaries),
                'break_with_other_attack':sum(bool(r['breaks'] and r['attacked_segment_ids']) for r in boundaries),
                'collective_explicit_rest_boundaries':sum(r['collective_state_after']=='all_observed_lines_rest' for r in boundaries),
                'literal_mark_counts':dict(Counter(m['kind'] for m in marks)),
                'cadential_formula_count':len(arrivals),'synchronous_pair_releases':sum(r['synchronous_pair_release'] for r in arrivals),
                'staggered_pair_releases':sum(not r['synchronous_pair_release'] for r in arrivals),
                'cadential_links_with_break':sum(any(w['has_break'] for w in r['witnesses']) for r in arrivals)},
            'limits':['literal notation and event continuity, not acoustic sustain or breathing',
                      'fermata and section markers are evidence, not inferred phrase endings',
                      'chords remain grouped; no unencoded part or phrase reconstructed']}
