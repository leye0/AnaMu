"""Local partial order-preserving temporal correspondence, not gesture identity."""
from collections import defaultdict
from fractions import Fraction
from itertools import combinations
from bisect import bisect_left
from .percussion_relations import measure_grid
from .rhythmic_relations import nearest_grid
from .local_performance import clock_for
from .tempo_relations import rational

MAX_DP_CELLS=65536


def exact_coincidences(first,second):
    """Dates, not pairings of individual chord members."""
    a,b=dict(first),dict(second)
    return {'shared':[{'tick':t,'first_ids':a[t],'second_ids':b[t]}
                      for t in sorted(a.keys()&b.keys())],
            'first_only':[{'tick':t,'ids':a[t]} for t in sorted(a.keys()-b.keys())],
            'second_only':[{'tick':t,'ids':b[t]} for t in sorted(b.keys()-a.keys())]}


def partial_ordered(first,second,bound,minimum_distance=True):
    """All possible/forced edges among optimal monotone one-to-one date matches.

    Maximize number of pairs inside an inclusive absolute lag bound. Optionally
    minimize total absolute lag at that cardinality. Prefix/suffix optimum
    tables expose all optimal transitions without enumerating alignments.
    A skip is possible iff some optimum contains it. No tie is broken by
    source order or arbitrary choice. Each date group remains indivisible.
    """
    if bound<0:raise ValueError('negative lag bound')
    n,m=len(first),len(second)
    if any(x[0]>=y[0] for seq in (first,second) for x,y in zip(seq,seq[1:])):
        raise ValueError('strictly ordered unique dates required')
    if (n+1)*(m+1)>MAX_DP_CELLS:
        return {'status':'scope_too_dense','first_count':n,'second_count':m,
                'bound_ticks':rational(bound),'max_dp_cells':MAX_DP_CELLS}
    zero=(0,0)
    def add(a,b):return (a[0]+b[0],a[1]+b[1])
    def edge(i,j):
        d=abs(second[j][0]-first[i][0])
        return (1,-d if minimum_distance else 0) if d<=bound else None
    pre=[[zero]*(m+1) for _ in range(n+1)]
    for i in range(n+1):
        for j in range(m+1):
            if i==0 and j==0:continue
            choices=[]
            if i:choices.append(pre[i-1][j])
            if j:choices.append(pre[i][j-1])
            if i and j:
                e=edge(i-1,j-1)
                if e is not None:choices.append(add(pre[i-1][j-1],e))
            pre[i][j]=max(choices)
    suf=[[zero]*(m+1) for _ in range(n+1)]
    for i in range(n,-1,-1):
        for j in range(m,-1,-1):
            if i==n and j==m:continue
            choices=[]
            if i<n:choices.append(suf[i+1][j])
            if j<m:choices.append(suf[i][j+1])
            if i<n and j<m:
                e=edge(i,j)
                if e is not None:choices.append(add(e,suf[i+1][j+1]))
            suf[i][j]=max(choices)
    best=pre[n][m]
    a_skip=set();b_skip=set();a_edges=defaultdict(list);b_edges=defaultdict(list)
    for i in range(n+1):
        for j in range(m+1):
            if i<n and add(pre[i][j],suf[i+1][j])==best:a_skip.add(i)
            if j<m and add(pre[i][j],suf[i][j+1])==best:b_skip.add(j)
            if i<n and j<m:
                e=edge(i,j)
                if e is not None and add(add(pre[i][j],e),suf[i+1][j+1])==best:
                    a_edges[i].append(j);b_edges[j].append(i)
    pairs=[]
    for i,js in sorted(a_edges.items()):
        for j in js:
            forced=len(js)==1 and i not in a_skip
            pairs.append({'first_index':i,'second_index':j,
                          'first_tick':first[i][0],'second_tick':second[j][0],
                          'first_ids':first[i][1],'second_ids':second[j][1],
                          'lag_ticks':second[j][0]-first[i][0],
                          'forced_in_all_optima':forced})
    def states(seq,edges,skips):
        return [{'index':i,'tick':t,'ids':ids,'possible_partner_indices':edges.get(i,[]),
                 'possibly_unmatched':i in skips,
                 'status':'necessarily_unmatched' if i not in edges else
                 'forced_partner' if len(edges[i])==1 and i not in skips else 'ambiguous'}
                for i,(t,ids) in enumerate(seq)]
    return {'status':'optimal_edges','bound_ticks':rational(bound),
            'objective':'max_pairs_then_min_absolute_lag' if minimum_distance else 'max_pairs_only',
            'first_count':n,'second_count':m,'max_pairs':best[0],
            'minimum_total_absolute_lag_ticks':-best[1] if minimum_distance else None,
            'first_unmatched_min':n-best[0],'second_unmatched_min':m-best[0],
            'possible_pairs':pairs,'forced_pair_count':sum(p['forced_in_all_optima'] for p in pairs),
            'first_states':states(first,a_edges,a_skip),'second_states':states(second,b_edges,b_skip)}


def shared_date_slots(first,second,origin,step):
    """Distinct date-group correspondence, excluding ties/multiple dates."""
    def index(seq):
        assigned=defaultdict(list);ties=defaultdict(list)
        for tick,ids in seq:
            choices=nearest_grid(tick,origin,step)
            if len(choices)==1:assigned[choices[0][0]].append((tick,ids))
            else:
                for slot,_ in choices:ties[slot].append((tick,ids))
        return assigned,ties
    a,at=index(first);b,bt=index(second)
    pairs=[];excluded=[]
    for s in sorted((a.keys()|at.keys())&(b.keys()|bt.keys())):
        x,y=a.get(s,[]),b.get(s,[])
        if at.get(s) or bt.get(s) or len(x)!=1 or len(y)!=1:
            excluded.append({'slot':s,'first_assigned':x,'second_assigned':y,
                             'first_tied':at.get(s,[]),'second_tied':bt.get(s,[]),
                             'reason':'equidistant' if at.get(s) or bt.get(s) else 'multiple_dates'})
        else:
            pairs.append({'slot':s,'first_tick':x[0][0],'second_tick':y[0][0],
                          'first_ids':x[0][1],'second_ids':y[0][1],
                          'lag_ticks':y[0][0]-x[0][0]})
    return {'pairs':pairs,'excluded':excluded}


def polyphonic_context(pair,first_notes,second_notes,gates):
    """Contextualize a candidate via held keys and neighboring pitch motions.

    Pitch motion is asserted only between adjacent singleton attack groups,
    with reliable release before reattack. Neither track nor chord is a voice.
    """
    def side(notes,own,other,ids):
        selected=[n for n in notes if n['id'] in ids]
        held=[n['id'] for n in notes if n['onset_tick']<other and
              n.get('release_tick') is not None and other<n['release_tick']] if gates else None
        dates=defaultdict(list)
        for n in notes:dates[n['onset_tick']].append(n)
        ts=sorted(dates);i=bisect_left(ts,own)
        motion=None
        if gates and len(selected)==1 and i>0 and len(dates[ts[i-1]])==1:
            p=dates[ts[i-1]][0];q=selected[0]
            if p.get('release_tick') is not None and p['release_tick']<=own:
                motion={'previous_id':p['id'],'current_id':q['id'],
                        'semitones':q['midi_key']-p['midi_key'],
                        'inter_attack_ticks':own-p['onset_tick']}
        return {'attack_keys':sorted(n['midi_key'] for n in selected),
                'held_ids_at_other_attack':held,'previous_singleton_motion':motion}
    a=side(first_notes,pair['first_tick'],pair['second_tick'],pair['first_ids'])
    b=side(second_notes,pair['second_tick'],pair['first_tick'],pair['second_ids'])
    x,y=a['previous_singleton_motion'],b['previous_singleton_motion']
    relation=None
    if x is not None and y is not None:
        u,v=x['semitones'],y['semitones']
        relation=('both_stationary' if u==v==0 else 'oblique' if not u or not v else
                  'same_direction' if u*v>0 else 'opposite_direction')
    return {'first':a,'second':b,'local_motion_relation':relation,
            'gesture_identity':'unresolved'}


def partial_layer_contexts(features):
    """Bounded within-measure date correspondence on literal source partitions."""
    ppq=features['ticks_per_quarter']
    if ppq<=0:return
    gm=features.get('profile_declared')=='gm1'
    clock=clock_for(features)
    gates=not any(w['kind'] in {'overlapping_same_key','unmatched_attack','unmatched_release'}
                  for w in features.get('warnings',[]))
    layers=defaultdict(list)
    for n in features['notes']:
        # Channel 9 keys remain raw source partitions even without GM1.
        layers[n['track'],n['channel'],n['midi_key'] if n['channel']==9 else -1].append(n)
    ordered={}
    for key,ns in layers.items():
        ns.sort(key=lambda n:(n['onset_tick'],n['id']))
        ordered[key]=[n['onset_tick'] for n in ns]
    for span in measure_grid(features):
        if span['partial']:continue
        start,end=span['span_ticks']
        local={}
        for k,ns in layers.items():
            ts=ordered[k];a,z=bisect_left(ts,start),bisect_left(ts,end)
            if a==z:continue
            dates=defaultdict(list)
            for n in ns[a:z]:dates[n['onset_tick']].append(n['id'])
            local[k]=sorted(dates.items())
        for ka,kb in combinations(sorted(local),2):
            a,b=local[ka],local[kb]
            exact=exact_coincidences(a,b)
            shared=shared_date_slots(a,b,start,Fraction(ppq,4))
            alternatives=[]
            for bound in (Fraction(ppq,8),Fraction(ppq,4)):
                # Keep alternatives of cardinality alone as well as cost refinement.
                for cost in (False,True):
                    q=partial_ordered(a,b,bound,cost)
                    if q['status']=='optimal_edges':
                        for p in q['possible_pairs']:
                            p['lag_us']=rational(clock.between(p['first_tick'],p['second_tick'])) if clock else None
                    alternatives.append(q)
            # Literal pitched-layer context only under GM1 (channel 9 excluded).
            contexts=[]
            if gm and ka[1]!=9 and kb[1]!=9:
                q=alternatives[-1]
                for p in q.get('possible_pairs',[]):
                    if p['forced_in_all_optima']:
                        contexts.append({'first_ids':p['first_ids'],'second_ids':p['second_ids'],
                                         **polyphonic_context(p,layers[ka],layers[kb],gates)})
            yield {'kind':'partial_layer_correspondence','span_ticks':[start,end],
                   'signature':span['signature'],'source_layers':[list(ka),list(kb)],
                   'exact_date_relation':exact,'shared_sixteenth_slots':shared,
                   'ordered_alternatives':alternatives,'polyphonic_contexts':contexts,
                   'gate_pairing_reliable':gates,'source_partition':'raw_channel9_key_or_track_channel'}
