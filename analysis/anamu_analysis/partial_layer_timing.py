"""Local partial order-preserving temporal correspondence, not gesture identity."""
from collections import defaultdict
from functools import lru_cache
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


def _partial_ordered_uncached(first,second,bound,minimum_distance=True):
    """All possible/forced edges among optimal monotone one-to-one date matches.

    Maximize number of pairs inside an inclusive absolute lag bound. Optionally
    minimize total absolute lag at that cardinality. Prefix/suffix optimum
    tables expose all optimal transitions without enumerating alignments.
    A skip is possible iff some optimum contains it. The union of possible
    edges need not be jointly realizable. No tie is broken by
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


@lru_cache(maxsize=128)
def _partial_geometry(first_offsets, second_offsets, bound, minimum_distance):
    return _partial_ordered_uncached([(t, ()) for t in first_offsets],
                                    [(t, ()) for t in second_offsets], bound, minimum_distance)


def partial_ordered(first, second, bound, minimum_distance=True):
    """Reuse repeated timing geometry while attaching each passage's own events.

    Only small local grids enter the bounded cache. Denser comparisons keep
    the original path and cell budget. No edge or alternative is removed.
    Cached mutable containers are never exposed to callers.
    """
    if ((len(first) + 1) * (len(second) + 1) > 1024
            or any(not isinstance(t, (int, Fraction)) for seq in (first, second) for t, _ in seq)):
        return _partial_ordered_uncached(first, second, bound, minimum_distance)
    origin = min([seq[0][0] for seq in (first, second) if seq] or [0])
    template = _partial_geometry(tuple(t - origin for t, _ in first),
                                 tuple(t - origin for t, _ in second), bound, minimum_distance)
    result = dict(template, bound_ticks=list(template["bound_ticks"]))
    result["possible_pairs"] = [dict(row,
        first_tick=first[row["first_index"]][0], second_tick=second[row["second_index"]][0],
        first_ids=first[row["first_index"]][1], second_ids=second[row["second_index"]][1])
        for row in template["possible_pairs"]]
    for field, sequence in (("first_states", first), ("second_states", second)):
        result[field] = [dict(row, tick=sequence[row["index"]][0], ids=sequence[row["index"]][1],
            possible_partner_indices=list(row["possible_partner_indices"])) for row in template[field]]
    return result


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


def pitched_layer_evidence(notes,query_dates,gates):
    """Sweep literal attacks/releases once; retain strict interior key holds."""
    from heapq import heappush,heappop
    groups=defaultdict(list)
    for n in notes:groups[n['onset_tick']].append(n)
    dates=sorted(groups)
    active={};releases=[];cursor=0;held={};motions={}
    for t in sorted(set(query_dates)|set(dates)):
        while cursor<len(dates) and dates[cursor]<t:
            for n in groups[dates[cursor]]:
                if gates and n.get('release_tick') is not None:
                    active[n['id']]=n
                    heappush(releases,(n['release_tick'],n['id']))
            cursor+=1
        while releases and releases[0][0]<=t:
            _,uid=heappop(releases);active.pop(uid,None)
        held[t]=sorted(active) if gates else None
        if t not in groups:continue
        # Local motion is between consecutive singleton attacks without
        # sounding overlap of earlier keys at the new attack.
        pos=bisect_left(dates,t)
        motion=None
        if gates and not active and len(groups[t])==1 and pos>0 and len(groups[dates[pos-1]])==1:
            p=groups[dates[pos-1]][0];q=groups[t][0]
            if p.get('release_tick') is not None and p['release_tick']<=t:
                motion={'previous_id':p['id'],'current_id':q['id'],
                        'semitones':q['midi_key']-p['midi_key'],
                        'inter_attack_ticks':t-p['onset_tick']}
        motions[t]=motion
    return {'held':held,'motions':motions,'notes':{n['id']:n for n in notes}}


def polyphonic_context(pair,first,second):
    """Contextualize a candidate without assuming voice or gesture identity."""
    def side(evidence,own,other,ids):
        return {'attack_keys':sorted(evidence['notes'][uid]['midi_key'] for uid in ids),
                'held_ids_at_other_attack':evidence['held'].get(other),
                'previous_singleton_motion':evidence['motions'].get(own)}
    a=side(first,pair['first_tick'],pair['second_tick'],pair['first_ids'])
    b=side(second,pair['second_tick'],pair['first_tick'],pair['second_ids'])
    x,y=a['previous_singleton_motion'],b['previous_singleton_motion']
    relation=None
    if x is not None and y is not None:
        u,v=x['semitones'],y['semitones']
        relation=('both_stationary' if u==v==0 else 'oblique' if not u or not v else
                  'same_direction' if u*v>0 else 'opposite_direction')
    return {'first':a,'second':b,'local_motion_relation':relation,
            'gesture_identity':'unresolved'}


def held_against_attacks(attacks,other):
    """One layer attacks while another holds keys: no paired attack required."""
    return [{'attack_tick':t,'attack_ids':ids,'other_held_ids':other['held'][t]}
            for t,ids in attacks if other['held'].get(t)]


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
    pitched={}
    if gm:
        # One sweep per pitched layer over actual pitched attack dates.
        all_dates={n['onset_tick'] for k,ns in layers.items() if k[1]!=9 for n in ns}
        pitched={k:pitched_layer_evidence(ns,all_dates,gates) for k,ns in layers.items() if k[1]!=9}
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
        # Include pitched layers holding across a measure with no new attack.
        active_keys=set(local)
        if pitched and gates:
            query={t for k,ds in local.items() if k in pitched for t,_ in ds}
            active_keys.update(k for k,e in pitched.items() if any(e['held'].get(t) for t in query))
        for ka,kb in combinations(sorted(active_keys),2):
            a,b=local.get(ka,[]),local.get(kb,[])
            if not a and not b:continue
            if (not a or not b) and not (ka in pitched and kb in pitched):continue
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
            contexts=[];holds=None
            if ka in pitched and kb in pitched:
                holds={'first_attacks_against_second_holds':held_against_attacks(a,pitched[kb]),
                       'second_attacks_against_first_holds':held_against_attacks(b,pitched[ka])} if gates else None
                q=alternatives[-1]
                for p in q.get('possible_pairs',[]):
                    if p['forced_in_all_optima']:
                        contexts.append({'first_ids':p['first_ids'],'second_ids':p['second_ids'],
                                         **polyphonic_context(p,pitched[ka],pitched[kb])})
            yield {'kind':'partial_layer_correspondence','span_ticks':[start,end],
                   'signature':span['signature'],'source_layers':[list(ka),list(kb)],
                   'exact_date_relation':exact,'shared_sixteenth_slots':shared,
                   'ordered_alternatives':alternatives,'polyphonic_contexts':contexts,'independent_held_relations':holds,
                   'gate_pairing_reliable':gates,'source_partition':'raw_channel9_key_or_track_channel'}
