"""Bounded, projective harmonic dependency hypotheses over declared symbols.

Independent of annotated trees or a known key. Local harmonic relations
are reused to reduce contiguous spans; head identities remain source
declarations. This is a heuristic beam, not a trained grammar, a certified
phrase segmentation, or proof of perceived tension/voice-leading.
"""
from collections import Counter
from typing import NamedTuple
from .jazz_idioms import normalized_scopes, dominant_destination_route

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

def parse_hierarchy(rows,max_symbols=MAX_SYMBOLS):
    n=len(rows)
    if n<2:return {'status':'insufficient_symbols','symbol_count':n,'alternatives':[]}
    if n>max_symbols:return {'status':'blocked_symbol_budget','symbol_count':n,'alternatives':[]}
    edges={(i,j):list(dependency_readings(rows[i],rows[j])) for i in range(n) for j in range(i+1,n)}
    chart={(i,i+1):[State(0,i,0,(i,))] for i in range(n)}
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
                            unresolved=l.unresolved+r.unresolved+(kind=='unresolved')
                            rank=(score,-unresolved)
                            key=head
                            old=best.get(key)
                            if old is None or rank>(old.score,-old.unresolved):
                                best[key]=State(score,head,unresolved,(head,dep,kind,l.tree,r.tree))
            chart[start,end]=sorted(best.values(),key=lambda x:(-x.score,x.unresolved,x.head))[:BEAM]
    def materialize(tree,start=0):
        head=tree[0]
        if len(tree)==1:
            return {'span_indices':[start,start+1],'head_index':head,
                    'head_direction_indices':rows[head]['direction_indices'],'children':[]}
        _,dep,kind,left,right=tree
        l=materialize(left,start)
        r=materialize(right,l['span_indices'][1])
        return {'span_indices':[start,r['span_indices'][1]],'head_index':head,
                'head_direction_indices':rows[head]['direction_indices'],
                'dependent_direction_indices':rows[dep]['direction_indices'],
                'relation':kind,'dependency_distance_symbols':abs(head-dep),'children':[l,r]}
    return {'status':'conditional_hierarchy','symbol_count':n,
            'span_ticks':[rows[0]['span_ticks'][0],rows[-1]['span_ticks'][1]],
            'source_direction_indices':[r['direction_indices'] for r in rows],
            'alternatives':[{'score':s.score,'unresolved_merges':s.unresolved,
                             'root_direction_indices':rows[s.head]['direction_indices'],
                             'tree':materialize(s.tree)} for s in chart[0,n]],
            'beam_width':BEAM,'score_is_probability':False}

def hierarchy_context(score,symbols):
    return [dict(parse_hierarchy(rows),part=part,staff=staff)
            for (part,staff),rows in normalized_scopes(symbols,score['end_tick']) if len(rows)>=2]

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
    return {'scope_counts':dict(counts),'best_hypothesis_relation_counts':dict(relations),
            'nonadjacent_supported_dependencies':long_distance}
