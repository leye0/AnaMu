"""Conditional multilevel contrapuntal reductions over existing note identities."""
from collections import Counter, defaultdict
from bisect import bisect_left, bisect_right
from .motif_reduction import reduction_graphs, reduction_geometry
from .reduction_relations import local_reductions, harmonic_return_spans
from .cadential_relations import cadential_arrivals
from .voice_support import _line_runs


def _select_path(offsets, edges, protected):
    """Shortest admissible path, retaining exact tie count and edge provenance."""
    adjacency=defaultdict(list)
    for a,b in zip(offsets,offsets[1:]):
        adjacency[a].append((b,None))
    for e in edges:
        a,b=e['from_offset'],e['to_offset']
        if any(k in protected for k in e['interior_offsets']):
            continue
        adjacency[a].append((b,e))
    costs={offsets[-1]:1}; ties={offsets[-1]:1}; next_edge={}
    for a in reversed(offsets[:-1]):
        best=min(costs[b] for b,_ in adjacency[a])+1
        choices=[(b,e) for b,e in adjacency[a] if costs[b]+1==best]
        costs[a]=best
        ties[a]=sum(ties[b] for b,_ in choices)
        # Deterministic representative, not a preferred musicological reading.
        next_edge[a]=max(choices,key=lambda item:item[0])
    path=[offsets[0]]; selected=[]
    while path[-1]!=offsets[-1]:
        b,e=next_edge[path[-1]]
        if e is not None:
            selected.append(e)
        path.append(b)
    return path, selected, str(ties[offsets[0]])


def _edge_context(edge,nodes):
    a,b=edge['from_offset'],edge['to_offset']
    return dict(edge,interior_offsets=list(range(a+1,b)),
                span_ticks=[nodes[a]['onset_tick'],nodes[b]['release_tick']])


def _coarse_edges(nodes, offsets, previous, max_interior=4):
    """Compose skip relations over the prior representative, not new notes.
    
    The original surface between anchors remains explicit; no long source
    rest can be bridged simply because an earlier level omitted attacks.
    """
    previous_by_start={e['from_offset']:e for e in previous}
    for i,a in enumerate(offsets):
        for j in range(i+2,min(len(offsets),i+max_interior+2)):
            b=offsets[j]
            if any(4*(y['onset_tick']-x['release_tick'])>y['onset_tick']-x['onset_tick']
                   for x,y in zip(nodes[a:b],nodes[a+1:b+1])):
                break
            seq=[nodes[k] for k in offsets[i:j+1]]
            role=reduction_geometry(seq,'written')
            if role is None:
                continue
            yield {'from_offset':a,'to_offset':b,'interior_offsets':offsets[i+1:j],
                   'role':role,'role_source':'geometry_on_prior_level',
                   'anchor_ids':[nodes[a]['id'],nodes[b]['id']],
                   'interior_ids':[nodes[k]['id'] for k in offsets[i+1:j]],
                   'surface_interior_ids':[n['id'] for n in nodes[a+1:b]],
                   'child_relations':[previous_by_start[k] for k in offsets[i:j] if k in previous_by_start],
                   'span_ticks':[nodes[a]['onset_tick'],nodes[b]['release_tick']]}


def _surface_segments(frames, spines):
    lookup={n['id']:(line,n) for line,ns in spines.items() for n in ns}
    result=[]
    for f in frames:
        lines=f.get('lines')
        ids={lookup[uid][0]:uid for uid in f['ids']} if lines is not None else None
        row=dict(f,line_note_ids=ids)
        if not result or result[-1][-1]['span'][1]!=f['span'][0]:
            result.append([])
        result[-1].append(row)
    return result


def contrapuntal_hierarchy(spines,frames,episodes,*, metric_at=None,section_ticks=(),
                          entries=(),voice_support=None,modal_context=None):
    """Compare reductions under explicit evidence policies, preserving conflicts."""
    runs=[(line,run) for line,events in sorted(spines.items()) for run in _line_runs(events)]
    graph=reduction_graphs(runs,basis='written',frames=frames,metric_at=metric_at,
                           ornament_episodes=episodes)
    if graph['status']!='observed':
        return {'status':'blocked','graph':graph,'structural_verdict':'not_established'}
    protected=defaultdict(set)
    def protect(ids,reason):
        for uid in ids:
            protected[uid].add(reason)
    arrivals=[]
    for r in cadential_arrivals(frames):
        a,b=(frames[r[k]] for k in ('anchor_index','arrival_index'))
        ids=sorted(set(a['ids'])|set(b['ids']))
        protect(ids,'tonal_arrival_candidate')
        arrivals.append({'span_ticks':[a['span'][0],b['span'][1]],'target_pc':r['candidate_tonic_pc'],
                         'modes':r['tonic_modes'],'relation':r['relation'],'note_ids':ids})
    for r in (modal_context or {}).get('arrivals',[]):
        for f in r['formulas']:
            if f['formula'] in ('regular','in_mi'):
                protect([uid for role in f['roles'] for uid in role['note_ids']],'modal_clausula_candidate')
    for s in (voice_support or {}).get('stationary_supports',[]):
        memberships=set()
        covering_arrivals=[]
        for phase in s.get('phases',[]):
            memberships.update(phase.get('support_pc_member_states',[]))
            covering_arrivals.extend(phase.get('arrival_candidates_covering_phase',[]))
        transitions=s.get('harmonic_transitions',[])
        multi_state=len(memberships)>1 or any(
            transition.get('support_pc_member_changed') for transition in transitions)
        if multi_state or s.get('arrival_candidates') or covering_arrivals:
            protect([s['note_ids'][0],s['note_ids'][-1]],'contextual_stationary_support')
    for s in (voice_support or {}).get('repeated_supports',[]):
        if s['other_collection_count']>1:
            protect([n['note_ids'][0] for n in s['occurrences']],'repeated_cell_onset')
    for e in entries:
        if not e.get('complete'):
            continue
        best=e['best']; ids=best.get('realization_note_ids',best.get('note_ids',[]))
        if ids:
            protect([ids[0],ids[-1]],'complete_entry_boundary')
    for line,ns in runs:
        dates=[n['onset_tick'] for n in ns]
        for tick in section_ticks:
            j=bisect_left(dates,tick)
            if j<len(ns):
                protect([ns[j]['id']],'encoded_section_boundary')
            if j:
                protect([ns[j-1]['id']],'encoded_section_boundary')
    local=[]; returns=[]
    frame_offset=0
    for segment in _surface_segments(frames,spines):
        rows=list(local_reductions(segment))
        for r in rows:
            r['id']=f'local:{len(local)}'
            r['global_frame_indices']=[frame_offset+i for i in r['frame_indices']]
            r['polyphonic_context']=len(r['line_relations'])>=2
            local.append(r)
        for r in harmonic_return_spans(segment,rows):
            r['id']=f'return:{len(returns)}'
            r['global_anchor_indices']=[frame_offset+i for i in r['prior_anchor_indices']]
            r['global_dominant_index']=frame_offset+r['dominant_index']
            r['global_arrival_index']=frame_offset+r['arrival_index']
            returns.append(r)
        frame_offset+=len(segment)
    for r in local:
        if r['middle_to_following_dominant_arrivals']:
            protect(r['interior_note_ids'],'local_functional_arrival')
    for r in returns:
        protect(r['frame_evidence'][0]['note_ids']+r['frame_evidence'][-1]['note_ids'],
                'harmonic_return_endpoint')
    output=[]
    policies=('geometry','metric_or_context','preserve_contextual_anchors')
    aggregate={p:{'surface_attacks':0,'level_one_attacks':0,'level_two_attacks':0} for p in policies}
    for g in graph['graphs']:
        ns=g['nodes']; offsets=list(range(len(ns)))
        edges=[_edge_context(e,ns) for e in g['skip_edges']]
        protected_offsets={i for i,n in enumerate(ns) if n['id'] in protected}
        variants=[]
        for policy in policies:
            candidates=edges
            if policy=='metric_or_context':
                candidates=[e for e in edges if e['interior_weaker_than_both_anchors'] or
                            e['contextual_role_candidates'] or any(x['matching_episodes'] for x in
                                e['counterpoint_role_agreement'] or [])]
            protected_here=protected_offsets if policy=='preserve_contextual_anchors' else set()
            first,selected,ties=_select_path(offsets,candidates,protected_here)
            coarse=list(_coarse_edges(ns,first,selected)) if policy!='metric_or_context' else []
            second,coarser,ties2=_select_path(first,coarse,protected_here)
            removed=[n['id'] for i,n in enumerate(ns) if i not in set(second)]
            conflicts=[{'note_id':uid,'reasons':sorted(protected[uid])} for uid in removed if uid in protected]
            variants.append({'policy':policy,'level_one_note_ids':[ns[k]['id'] for k in first],
                             'level_two_note_ids':[ns[k]['id'] for k in second],
                             'level_one_relations':selected,'level_two_relations':coarser,
                             'shortest_path_tie_count':ties,'second_level_tie_count':ties2,
                             'removed_note_ids':removed,'contextual_anchor_conflicts':conflicts})
            a=aggregate[policy];a['surface_attacks']+=len(ns);a['level_one_attacks']+=len(first);a['level_two_attacks']+=len(second)
        comparisons=[]
        for i,a in enumerate(variants):
            for b in variants[i+1:]:
                x,y=set(a['level_two_note_ids']),set(b['level_two_note_ids'])
                comparisons.append({'policies':[a['policy'],b['policy']],
                                    'relation':'equal' if x==y else 'first_refines_second' if y<x else
                                               'second_refines_first' if x<y else 'non_nested',
                                    'only_first_ids':sorted(x-y),'only_second_ids':sorted(y-x)})
        output.append({'line':g['line'],'run_index':g['run_index'],'surface_note_ids':[n['id'] for n in ns],
                       'span_ticks':[ns[0]['onset_tick'],ns[-1]['release_tick']],
                       'protected_note_ids':[{'note_id':ns[k]['id'],'reasons':sorted(protected[ns[k]['id']])} for k in sorted(protected_offsets)],
                       'all_geometry_path_count':g['path_count'],'available_skip_relations':edges,
                       'variants':variants,'comparisons':comparisons})
    # Whole-piece context is the product of line alternatives, not a claim of
    # synchronized structural time. Keep unmodified runs and chord barriers.
    all_surface={n['id'] for ns in spines.values() for n in ns}
    analysed={uid for g in output for uid in g['surface_note_ids']}
    global_policies=[]
    for policy in policies:
        removed={uid for g in output for v in g['variants'] if v['policy']==policy for uid in v['removed_note_ids']}
        global_policies.append({'policy':policy,'retained_source_ids':sorted(all_surface-removed),
                                'omitted_in_candidate_ids':sorted(removed),
                                'unchanged_outside_reducible_runs':len(all_surface-analysed)})
    global_comparisons=[]
    for i,a in enumerate(global_policies):
        for b in global_policies[i+1:]:
            x,y=set(a['retained_source_ids']),set(b['retained_source_ids'])
            global_comparisons.append({'policies':[a['policy'],b['policy']],
                'relation':'equal' if x==y else 'first_refines_second' if y<x else
                           'second_refines_first' if x<y else 'non_nested',
                'only_first_ids':sorted(x-y),'only_second_ids':sorted(y-x)})
    return {'status':'observed','graph_summary':{k:v for k,v in graph.items() if k!='graphs'},
            'line_alternatives':output,'global_policies':global_policies,'global_comparisons':global_comparisons,'aggregate':aggregate,
            'local_collection_returns':local,'harmonic_return_spans':returns,
            'tonal_arrivals':arrivals,'encoded_section_ticks':list(section_ticks),
            'structural_verdict':'not_established'}
