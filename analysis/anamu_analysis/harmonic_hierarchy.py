"""Bounded, projective harmonic dependency hypotheses over declared symbols.

Independent of annotated trees or a known key. Local harmonic relations
are reused to reduce contiguous spans; head identities remain source
declarations. This is a heuristic beam, not a trained grammar, a certified
phrase segmentation, or proof of perceived tension/voice-leading.
"""
from collections import Counter
from typing import NamedTuple
from .jazz_idioms import normalized_scopes, dominant_destination_route, compare_paired_hierarchies

MAX_SYMBOLS=48
BEAM=3

class State(NamedTuple):
    score:int
    head:int
    unresolved:int
    tree:tuple

def dependency_readings(a,b):
    """Return directed support; True means the right child supplies the head."""
    delta=(b['root_pc']-a['root_pc'])%12
    route=dominant_destination_route(a,b)
    if route:
        yield True,8 if route=='ordinary' else 7,'dominant_'+route
    if a['quality'] in ('minor_quality','half_diminished_quality') and b['quality']=='dominant_quality':
        if delta in (5,11):
            yield True,6,'associated_ii'
    if delta==0 and a['quality']==b['quality']:
        yield True,6,'same_root_quality_prolongation'
        yield False,6,'same_root_quality_prolongation'
    elif delta==0:
        yield True,3,'same_root_quality_change'
        yield False,3,'same_root_quality_change'
    if delta==5 and not route and a['quality'] in ('minor_quality','half_diminished_quality','diminished_quality'):
        yield True,3,'fifth_cycle_preparation'
    if delta==7 and b['quality']=='dominant_quality' and a['quality'] in ('major_quality','minor_quality'):
        yield False,3,'departure_toward_dominant'
    if delta==5 and a['quality'] in ('major_quality','minor_quality') and b['quality'] in ('major_quality','minor_quality','dominant_quality'):
        yield False,2,'subdominant_departure_candidate'
    # A grammatical tree must not turn lack of evidence into a positive relation.
    yield True,-6,'unresolved'
    yield False,-6,'unresolved'

def metric_profiles(rows,measures):
    """Only encoded bar positions and durations; no perceived meter or hypermeter."""
    profiles=[]
    for row in rows:
        a,b=row['span_ticks']
        m=next((m for m in measures if m['span_ticks'][0]<=a<m['span_ticks'][1]),None)
        if m is None or m['implicit']:
            profiles.append({'level':0,'basis':'unavailable','measure_index':None})
            continue
        x,y=m['span_ticks']
        n,d=m['signature']
        # Conventional midpoint in simple quadruple meter; not inferred accent.
        level=2 if a==x else 1 if n==4 and d==4 and 2*(a-x)==y-x else 0
        profiles.append({'level':level,'basis':'declared_metric_grid','measure_index':m['measure_index'],
                         'onset_tick':a,'duration_ticks':b-a})
    return profiles

def metric_adjustment(profiles,start,split,end,head,dep,kind):
    if kind=='unresolved':return 0
    # A stronger-position dependency can still be musically appropriate.
    # Prefer a strong head, and a bar boundary at large constituent splits.
    # Scale by span length: a uniform bonus per split would cancel globally.
    a,b=profiles[head],profiles[dep]
    if a['basis']=='unavailable' or b['basis']=='unavailable':return 0
    head_bonus=2*(a['level']-b['level'])
    boundary=profiles[split]
    cut_bonus=0
    if boundary['basis']!='unavailable' and boundary['level']==2:
        cut_bonus=min(5,(end-start-2)//2)
    return head_bonus+cut_bonus

def parse_hierarchy(rows,max_symbols=MAX_SYMBOLS,measures=None):
    n=len(rows)
    if n<2:return {'status':'insufficient_symbols','symbol_count':n,'alternatives':[]}
    if n>max_symbols:return {'status':'blocked_symbol_budget','symbol_count':n,'alternatives':[]}
    edges={(i,j):list(dependency_readings(rows[i],rows[j])) for i in range(n) for j in range(i+1,n)}
    profiles=metric_profiles(rows,measures) if measures is not None else None
    chart={(i,i+1):[State(0,i,0,(i,))] for i in range(n)}
    terminal_state=None
    for size in range(2,n+1):
        for start in range(n-size+1):
            end=start+size
            best={}
            for split in range(start+1,end):
                for l in chart[start,split]:
                    for r in chart[split,end]:
                        for right,weight,kind in edges[l.head,r.head]:
                            head=r.head if right else l.head
                            dep=l.head if right else r.head
                            # Weak preference for short dependencies, not for an annotated head.
                            score=l.score+r.score+weight*4-min(abs(head-dep)-1,4)
                            if profiles is not None:score+=metric_adjustment(profiles,start,split,end,head,dep,kind)
                            unresolved=l.unresolved+r.unresolved+(kind=='unresolved')
                            rank=(score,-unresolved)
                            key=head
                            old=best.get(key)
                            if old is None or rank>(old.score,-old.unresolved):
                                best[key]=State(score,head,unresolved,(head,dep,kind,l.tree,r.tree))
            chart[start,end]=sorted(best.values(),key=lambda x:(-x.score,x.unresolved,x.head))[:BEAM]
            if start==0 and end==n:terminal_state=best.get(n-1)
    def materialize(tree,start=0):
        head=tree[0]
        if len(tree)==1:
            return {'span_indices':[start,start+1],'head_index':head,
                    'head_direction_indices':rows[head]['direction_indices'],'span_ticks':rows[head]['span_ticks'],'children':[]}
        _,dep,kind,left,right=tree
        l=materialize(left,start)
        r=materialize(right,l['span_indices'][1])
        return {'span_indices':[start,r['span_indices'][1]],'head_index':head,
                'head_direction_indices':rows[head]['direction_indices'],
                'dependent_direction_indices':rows[dep]['direction_indices'],
                'span_ticks':[rows[start]['span_ticks'][0],rows[r['span_indices'][1]-1]['span_ticks'][1]],
                'head_root_pc':rows[head]['root_pc'],'head_quality':rows[head]['quality'],
                'head_span_ticks':rows[head]['span_ticks'],'dependent_span_ticks':rows[dep]['span_ticks'],
                'relation':kind,'dependency_distance_symbols':abs(head-dep),'children':[l,r]}
    def render(s):
        return {'score':s.score,'unresolved_merges':s.unresolved,
                'root_direction_indices':rows[s.head]['direction_indices'],'tree':materialize(s.tree)}
    return {'status':'conditional_hierarchy','symbol_count':n,
            'span_ticks':[rows[0]['span_ticks'][0],rows[-1]['span_ticks'][1]],
            'source_direction_indices':[r['direction_indices'] for r in rows],
            'alternatives':[render(s) for s in chart[0,n]],
            'terminal_head_policy':render(terminal_state) if terminal_state else None,
            'beam_width':BEAM,'score_is_probability':False,
            'policy':'declared_metric' if profiles is not None else 'harmonic_only',
            'metric_profiles':profiles}

def hierarchy_context(score,symbols):
    results=[]
    for (part,staff),rows in normalized_scopes(symbols,score['end_tick']):
        if len(rows)<2:continue
        r=dict(parse_hierarchy(rows),part=part,staff=staff)
        if r['alternatives']:
            m=parse_hierarchy(rows,measures=score['measures'])
            r['metric_policy']={'alternatives':m['alternatives'],'terminal_head_policy':m['terminal_head_policy'],
                                'metric_profiles':m['metric_profiles']}
        results.append(r)
    return results

def confront_phrase_hierarchy(results,phrase):
    """Co-location with H26 independent sounding-support route.

    An overlapping declared relation and arrival of the same target/mode
    is a candidate correspondence, not proof of identical supports.
    """
    def overlap(a,b):return a[0]<b[1] and b[0]<a[1]
    for r in results:
        if not r['alternatives']:continue
        links=[];cuts={};roles=[]
        def walk(node,depth=0):
            if not node['children']:return
            for c in node['children'][:-1]:cuts[c['span_ticks'][1]]=depth
            if node['relation'] in ('dominant_ordinary','dominant_tritone_substitute'):
                mode={'major_quality':'major','minor_quality':'minor'}.get(node['head_quality'])
                for a in phrase['arrivals']:
                    if (mode and mode in a['modes'] and a['target_pc']==node['head_root_pc']
                        and overlap(a['span_ticks'],node['head_span_ticks'])
                        and overlap(a['span_ticks'],node['dependent_span_ticks'])):
                        links.append({'arrival_id':a['id'],'arrival_source':a['source'],
                            'node_span_ticks':node['span_ticks'],'head_direction_indices':node['head_direction_indices'],
                            'dependent_direction_indices':node['dependent_direction_indices'],
                            'target_pc':a['target_pc'],'mode':mode,'status':'co_located_candidate_not_same_support'})
            for c in node['children']:walk(c,depth+1)
        walk(r['alternatives'][0]['tree'])
        comparisons=[]
        start,end=r['span_ticks']
        for a in phrase['alternatives']:
            inside={b['tick'] for b in a['internal_boundaries'] if start<b['tick']<end}
            comparisons.append({'policies':a['policies'],'shared_cut_ticks':sorted(inside&cuts.keys()),
                                'phrase_cuts_not_symbol_tree_splits':sorted(inside-cuts.keys()),
                                'shared_cut_depths':[{'tick':t,'tree_depth':cuts[t]} for t in sorted(inside&cuts.keys())],
                                'top_two_level_shared_cut_ticks':sorted(t for t in inside if cuts.get(t,99)<=1)})
        for role in phrase.get('formal_roles',[]):
            a,b=role['span_ticks']
            if start<=a<b<=end:
                role_cuts={t for x,y in role.get('role_windows_ticks',[]) for t in (x,y) if a<t<b}
                roles.append({'role_id':role['id'],'relation':role['relation'],'span_ticks':[a,b],
                              'internal_role_cut_depths':[{'tick':t,'tree_depth':cuts.get(t)} for t in sorted(role_cuts)]})
        r['phrase_comparison']={'arrival_links':links,'boundary_comparisons':comparisons,'formal_role_comparisons':roles,
                                'independence':'not_established'}


def confront_tonal_region_hierarchy(results,regions,accompaniment=None):
    """Confront declared dominant destinations to written tonal-region destinations.

    Score-ticks route only. Every dominant destination of every reading
    policy (harmonic-only best, terminal-head, metric) is either linked to
    a written regional destination of the same target/mode whose support
    overlaps the declared head and whose comparison span overlaps the
    dependent declaration, or is declared explicitly without correspondence.
    A link is co-location of two declarations, never proof of the same
    support, an accompaniment voicing, an installed region, or independence.
    Absence of explicit written simultaneity in the source is reported as a
    source limit, never as a refutation of the declared hierarchy.
    """
    def overlap(a,b):return a[0]<b[1] and b[0]<a[1]
    regions=list(regions or [])
    accompaniment=accompaniment or {'status':'not_assessed',
        'basis':'no written-frame accompaniment assessment supplied by caller',
        'simultaneous_distinct_line_frame_count':None,'pitched_frame_count':None}
    explicit=accompaniment.get('status')=='explicit_simultaneous_written_notes_present'
    source_limits=[
        'tonal_region_destination_is_a_candidate_arrival_on_written_frames_not_a_certified_region_boundary_or_installation',
        'co_location_of_declared_and_regional_destinations_is_not_same_support_identity_or_independent_confirmation',
        'metric_policy_remains_an_unpromoted_alternative; terminal_head_policy_remains_a_distinct_alternative']
    if explicit:
        source_limits.append('explicit_simultaneous_written_notes_are_present_in_the_source; simultaneity_alone_does_not_certify_an_accompaniment_role_or_voicing')
    else:
        source_limits.append('absence_of_explicit_accompaniment_in_the_written_source_is_a_source_limit_not_a_refutation_of_the_declared_hierarchy')
    for r in results:
        policy_rows=[]
        def policy_tree(policy):
            if policy=='harmonic_only':
                return r['alternatives'][0] if r.get('alternatives') else None
            if policy=='terminal_head':
                return r.get('terminal_head_policy')
            if policy=='metric':
                alts=r.get('metric_policy',{}).get('alternatives') or []
                return alts[0] if alts else None
            return None
        for policy in ('harmonic_only','terminal_head','metric'):
            alt=policy_tree(policy)
            if not alt:continue
            destinations=[]
            def walk(node):
                if not node['children']:return
                if node['relation'] in ('dominant_ordinary','dominant_tritone_substitute'):
                    mode={'major_quality':'major','minor_quality':'minor'}.get(node['head_quality'])
                    links=[];same_target=False
                    for idx,reg in enumerate(regions):
                        dest=reg.get('destination_center') or {}
                        if not mode or dest.get('pc')!=node['head_root_pc'] or dest.get('mode')!=mode:continue
                        same_target=True
                        support=reg.get('destination_support_span_ticks')
                        if not support or not overlap(support,node['head_span_ticks']):continue
                        if not reg.get('span_ticks') or not overlap(reg['span_ticks'],node['dependent_span_ticks']):continue
                        arrivals=[a for a in reg.get('destination_arrivals',[])
                                  if overlap(a['frame']['span_ticks'],node['head_span_ticks'])]
                        if not arrivals:continue
                        links.append({'region_index':idx,
                            'reference_center':reg.get('reference_center'),
                            'destination_center':dest,'target_pc':node['head_root_pc'],'mode':mode,
                            'region_span_ticks':reg['span_ticks'],
                            'destination_support_span_ticks':support,
                            'destination_arrival_ticks':[a['tick'] for a in arrivals],
                            'destination_arrival_frame_spans':[a['frame']['span_ticks'] for a in arrivals],
                            'destination_arrival_frame_note_ids':[a['frame']['note_ids'] for a in arrivals],
                            'continuation_evidence':reg.get('continuation_evidence'),
                            'overlaps_head_span_ticks':True,
                            'overlaps_dependent_with_region_span_ticks':True,
                            'status':'co_located_candidate_not_same_support'})
                    if links:
                        status='co_located_candidate_not_same_support';reason=None
                    else:
                        status='without_correspondence'
                        reason=('declared_head_quality_has_no_major_minor_mode_for_regional_match' if not mode else
                                'no_written_tonal_region_comparison_in_source' if not regions else
                                'same_target_mode_region_without_temporal_overlap_for_both_declarations' if same_target else
                                'no_regional_destination_same_target_mode')
                    destinations.append({'relation':node['relation'],'target_pc':node['head_root_pc'],
                        'mode':mode,'head_quality':node['head_quality'],
                        'node_span_ticks':node['span_ticks'],'head_span_ticks':node['head_span_ticks'],
                        'dependent_span_ticks':node['dependent_span_ticks'],
                        'head_direction_indices':node['head_direction_indices'],
                        'dependent_direction_indices':node['dependent_direction_indices'],
                        'status':status,'reason':reason,'regional_links':links,
                        'without_correspondence_is_refutation':False})
                for c in node['children']:walk(c)
            walk(alt['tree'])
            policy_rows.append({'policy':policy,'promoted':policy=='harmonic_only',
                                'is_primary':policy=='harmonic_only',
                                'destinations':destinations})
        has_destination=any(p['destinations'] for p in policy_rows)
        has_link=any(d['regional_links'] for p in policy_rows for d in p['destinations'])
        if has_link:convergence='candidate_link_present_not_same_support'
        elif has_destination and explicit:convergence='explicit_without_correspondence_under_stated_target_mode_overlap_criteria'
        elif has_destination:convergence='not_established_no_explicit_accompaniment_in_source'
        else:convergence='no_declared_dominant_destination_in_any_policy_reading'
        r['tonal_region_comparison']={'policies':policy_rows,'region_count':len(regions),
            'accompaniment_status':accompaniment.get('status'),
            'accompaniment':accompaniment,'source_limits':source_limits,
            'symbol_accompaniment_convergence':convergence,
            'independence':'not_established'}


def attach_resolution_evidence(results,resolutions):
    """Link literal boundary witnesses to adjacent structural edges only."""
    lookup={tuple(r['direction_indices']):r for r in resolutions}
    for r in results:
        if not r['alternatives']:continue
        links=[]
        def walk(node):
            if not node['children']:return
            if node['relation'] in ('dominant_ordinary','dominant_tritone_substitute') and node['dependency_distance_symbols']==1:
                pair=(node['dependent_direction_indices'][-1],node['head_direction_indices'][0])
                obs=lookup.get(pair)
                if obs:
                    links.append({'direction_indices':list(pair),'node_span_ticks':node['span_ticks'],
                                  'boundary_tick':obs['boundary_tick'],'status':obs['status'],
                                  'motion_note_ids':[[m['source_note_id'],m.get('destination_note_id')] for m in obs['motions']],
                                  'source':'declared_resolution_evidence'})
            for c in node['children']:walk(c)
        walk(r['alternatives'][0]['tree'])
        r['adjacent_resolution_links']=links


def compare_hierarchy_versions(rows_a, rows_b, pairing=None, *,
                               transpose_mode=None, declared_pairing=None,
                               measures_a=None, measures_b=None,
                               policy='beam_best'):
    """Parse both versions and confront their predicted trees extent by extent.

    The pairing is a declared, revisable caller input, exactly as in
    ``compare_blues_windows``: without it the comparison still parses
    (``parse_hierarchy`` is reused unchanged) but its ``pairing`` part
    stays ``not_declared`` with ``identity_basis='not_established'`` and
    ``same_compositional_intent='not_established'`` in every case; no
    common intent is deduced from resemblance.  ``policy`` selects the
    predicted tree only (``beam_best`` default, ``terminal_head`` for the
    terminal-head alternative); the metric policy is available through
    ``measures_a``/``measures_b``.  Each homologous extent receives one
    of the shared classifications (``unchanged``,
    ``transformed_root_or_quality``, ``transformed_harmonic_rhythm_only``,
    ``partial_missing_bar``) kept per extent, never merged.
    """
    parsed_a = parse_hierarchy(rows_a, measures=measures_a)
    parsed_b = parse_hierarchy(rows_b, measures=measures_b)
    def pick(parsed):
        if not parsed.get('alternatives'):
            return None
        if policy == 'terminal_head' and parsed.get('terminal_head_policy'):
            return parsed['terminal_head_policy']['tree']
        return parsed['alternatives'][0]['tree']
    tree_a = pick(parsed_a)
    tree_b = pick(parsed_b)
    result = compare_paired_hierarchies(
        rows_a, rows_b, pairing=pairing, transpose_mode=transpose_mode,
        declared_pairing=declared_pairing, tree_a=tree_a, tree_b=tree_b)
    result['first_parse_status'] = parsed_a.get('status')
    result['second_parse_status'] = parsed_b.get('status')
    result['policy'] = policy
    result['first_alternatives'] = len(parsed_a.get('alternatives') or [])
    result['second_alternatives'] = len(parsed_b.get('alternatives') or [])
    return result


def summarize_hierarchies(results):
    counts=Counter(r['status'] for r in results)
    relations=Counter();long_distance=0
    def walk(n):
        nonlocal long_distance
        if n['children']:
            relations[n['relation']]+=1
            long_distance+=n['dependency_distance_symbols']>1 and n['relation']!='unresolved'
            for c in n['children']:walk(c)
    for r in results:
        if r['alternatives']:walk(r['alternatives'][0]['tree'])
    metric_compared=0;metric_changed=0
    for r in results:
        m=r.get('metric_policy',{}).get('alternatives',[])
        if m:
            metric_compared+=1
            metric_changed+=m[0]['tree']!=r['alternatives'][0]['tree']
    return {'scope_counts':dict(counts),'best_hypothesis_relation_counts':dict(relations),
            'adjacent_resolution_link_status_counts':dict(Counter(x['status'] for r in results for x in r.get('adjacent_resolution_links',[]))),
            'metric_policy_scopes':metric_compared,'metric_policy_changed_trees':metric_changed,
            'formal_role_comparisons':sum(len(r.get('phrase_comparison',{}).get('formal_role_comparisons',[])) for r in results),
            'nonadjacent_supported_dependencies':long_distance,
            'phrase_arrival_links':sum(len(r.get('phrase_comparison',{}).get('arrival_links',[])) for r in results),
            'phrase_policies_compared':sum(len(r.get('phrase_comparison',{}).get('boundary_comparisons',[])) for r in results),
            'tonal_region_comparison_scopes':sum('tonal_region_comparison' in r for r in results),
            'tonal_region_destination_counts':dict(Counter(
                f"{p['policy']}:{d['status']}" for r in results
                for p in r.get('tonal_region_comparison',{}).get('policies',[]) for d in p['destinations'])),
            'tonal_region_link_count':sum(len(d['regional_links']) for r in results
                for p in r.get('tonal_region_comparison',{}).get('policies',[]) for d in p['destinations']),
            'tonal_region_without_correspondence_count':sum(
                d['status']=='without_correspondence' for r in results
                for p in r.get('tonal_region_comparison',{}).get('policies',[]) for d in p['destinations']),
            'tonal_region_reason_counts':dict(Counter(
                d['reason'] for r in results
                for p in r.get('tonal_region_comparison',{}).get('policies',[]) for d in p['destinations'] if d['reason'])),
            'tonal_region_accompaniment_status_counts':dict(Counter(
                r['tonal_region_comparison']['accompaniment_status'] for r in results if 'tonal_region_comparison' in r)),
            'tonal_region_convergence_counts':dict(Counter(
                r['tonal_region_comparison']['symbol_accompaniment_convergence'] for r in results if 'tonal_region_comparison' in r))}
