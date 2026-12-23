"""Explicit line identity and conditional implicit-stream path covers.

A cover is a mathematical assignment under declared criteria, never a
reconstruction of a performer's or listener's voices.
"""
from collections import defaultdict
from functools import lru_cache
from heapq import heappush, heappop
from .texture_relations import synchronized_runs, layer_id


def _minimum_cost_matching(n, edges, excluded=(), forced=None):
    """Maximum cardinality, then minimum integer cost; residual augmentations."""
    source,sink=2*n,2*n+1;size=2*n+2;g=[[] for _ in range(size)]
    fixed=[];used_l=set();used_r=set();fixed_cost=0
    if forced is not None:
        i,j,c=forced;fixed=[(i,j)];used_l.add(i);used_r.add(j);fixed_cost=c
    def add(u,v,cap,cost):
        e=[v,len(g[v]),cap,cost];g[u].append(e);g[v].append([u,len(g[u])-1,0,-cost]);return e
    for i in range(n):
        if i not in used_l:add(source,i,1,0)
        if i not in used_r:add(n+i,sink,1,0)
    tracked=[]
    excluded=set(excluded)
    for i,j,c in edges:
        if i not in used_l and j not in used_r and (i,j) not in excluded:
            tracked.append((i,j,c,add(i,n+j,1,c)))
    potential=[0]*size
    while True:
        dist=[None]*size;dist[source]=0;parent=[None]*size;heap=[(0,source)]
        while heap:
            d,u=heappop(heap)
            if d!=dist[u]:continue
            for k,(v,rev,cap,c) in enumerate(g[u]):
                if not cap:continue
                z=d+c+potential[u]-potential[v]
                if dist[v] is None or z<dist[v]:
                    dist[v]=z;parent[v]=(u,k);heappush(heap,(z,v))
        if parent[sink] is None:break
        for u,d in enumerate(dist):
            if d is not None:potential[u]+=d
        v=sink
        while v!=source:
            u,k=parent[v];e=g[u][k];e[2]-=1;g[v][e[1]][2]+=1;v=u
    selected=[(i,j) for i,j,c,e in tracked if not e[2]]
    cost=fixed_cost+sum(c for i,j,c,e in tracked if not e[2])
    return len(selected)+len(fixed),cost,sorted(selected+fixed)


@lru_cache(maxsize=256)
def _optimal_cover_edges(n, edges):
    """Reuse the exact assignment for repeated local rhythmic/pitch geometry.

    Edges contain indices and integer costs only: source IDs, absolute dates
    and transposition are deliberately absent. Every occurrence below still
    receives its own IDs and gates; no musical passages are merged.
    """
    cardinality,cost,rep=_minimum_cost_matching(n,edges)
    selected=set(rep)
    source,sink=2*n,2*n+1
    residual=[]
    used_left={i for i,j in rep};used_right={j for i,j in rep}
    for i in range(n):
        residual.append((i,source,0) if i in used_left else (source,i,0))
        residual.append((sink,n+i,0) if i in used_right else (n+i,sink,0))
    for i,j,c in edges:
        residual.append((n+j,i,-c) if (i,j) in selected else (i,n+j,c))
    # A super-source with zero arcs to every vertex gives feasible potentials
    # even for components unreachable from the original source. Exact integer
    # costs: no numerical tolerance or loss of tied optimal alternatives.
    size=2*n+2
    potential=[0]*size
    for _ in range(size):
        changed=False
        for u,v,c in residual:
            candidate=potential[u]+c
            if candidate<potential[v]:
                potential[v]=candidate;changed=True
        if not changed:break
    else:
        raise ValueError('negative cycle in an allegedly optimal matching')
    zero=[[] for _ in range(size)];reverse=[[] for _ in range(size)]
    for u,v,c in residual:
        if c+potential[u]-potential[v]==0:
            zero[u].append(v);reverse[v].append(u)
    # Kosaraju on zero reduced-cost arcs. An arc can change at unchanged
    # cardinality/cost iff it belongs to a zero-cost residual cycle: its
    # endpoints must share an SCC and the arc itself must have zero cost.
    seen=set();order=[]
    for root in range(size):
        if root in seen:continue
        seen.add(root);stack=[(root,iter(zero[root]))]
        while stack:
            u,neighbors=stack[-1]
            v=next(neighbors,None)
            if v is None:
                order.append(u);stack.pop()
            elif v not in seen:
                seen.add(v);stack.append((v,iter(zero[v])))
    components=[None]*size
    for root in reversed(order):
        if components[root] is not None:continue
        components[root]=root;stack=[root]
        while stack:
            for v in reverse[stack.pop()]:
                if components[v] is None:
                    components[v]=root;stack.append(v)
    possible=[];mandatory=[]
    for i,j,c in edges:
        exchangeable=(components[i]==components[n+j] and c+potential[i]-potential[n+j]==0)
        if (i,j) in selected:
            possible.append((i,j))
            if not exchangeable:mandatory.append((i,j))
        elif exchangeable:
            possible.append((i,j))
    return cardinality,cost,tuple(rep),tuple(possible),tuple(mandatory)


def _scope_cover(notes,ppq,max_notes,max_edges,max_gap,max_leap):
    ns=sorted(notes,key=lambda n:(n['onset_tick'],n['release_tick'],n['id']))
    span=[ns[0]['onset_tick'],max(n['release_tick'] for n in ns)]
    base={'span_ticks':span,'note_ids':[n['id'] for n in ns],'note_count':len(ns)}
    if len(ns)>max_notes:return dict(base,status='blocked',reason='note_budget')
    edges=[];n=len(ns);weight=n*max_gap+1
    for i,a in enumerate(ns):
        for j in range(i+1,n):
            b=ns[j];gap=b['onset_tick']-a['release_tick']
            if gap>max_gap:break
            move=abs(b['midi_key']-a['midi_key'])
            if gap>=0 and move<=max_leap:edges.append((i,j,move*weight+gap))
    if len(edges)>max_edges:return dict(base,status='blocked',reason='edge_budget')
    cardinality,cost,rep,possible,mandatory=_optimal_cover_edges(n,tuple(edges))
    def paths(selected):
        following=dict(selected);incoming={j for i,j in selected};out=[]
        for i in range(n):
            if i in incoming:continue
            row=[ns[i]['id']]
            while i in following:i=following[i];row.append(ns[i]['id'])
            out.append(row)
        return out
    def describe(i,j):
        a,b=ns[i],ns[j]
        return {'from_id':a['id'],'to_id':b['id'],'movement_semitones':b['midi_key']-a['midi_key'],
                'gap_ticks':b['onset_tick']-a['release_tick'],'forced_under_objective':(i,j) in mandatory}
    return dict(base,status='observed',admissible_edge_count=len(edges),selected_edge_count=cardinality,
        minimum_path_count=n-cardinality,total_motion_semitones=cost//weight,total_gap_ticks=cost%weight,
        representative_paths=paths(rep),optimal_edge_candidates=[describe(i,j) for i,j in possible],
        forced_edge_count=len(mandatory),ambiguous_edge_count=len(possible)-len(mandatory),
        unique_optimum=len(possible)==len(mandatory))


def implicit_stream_covers(notes,ppq,*,max_notes=64,max_edges=512,max_leap=12):
    """Split at gaps larger than a quarter; preserve competing optimum edges.

    The objective is minimum number of paths, then minimum total registered
    movement, then minimum total gap. This is a declared comparison policy.
    The union of possible edges need not itself be a feasible cover.
    """
    if ppq<=0 or min(max_notes,max_edges,max_leap)<=0:raise ValueError('invalid scope')
    if not notes:return []
    if any(n['release_tick'] is None or n['release_tick']<=n['onset_tick'] for n in notes):
        return [{'status':'blocked','reason':'invalid_gate'}]
    runs=[];current=[];last=None
    for n in sorted(notes,key=lambda n:(n['onset_tick'],n['id'])):
        if current and n['onset_tick']-last>ppq:runs.append(current);current=[];last=None
        current.append(n);last=n['release_tick'] if last is None else max(last,n['release_tick'])
    if current:runs.append(current)
    result=[]
    for ns in runs:
        whole=_scope_cover(ns,ppq,max_notes,max_edges,ppq,max_leap)
        result.append(dict(whole,scope_kind='gap_delimited'))
        if whole['status']!='blocked':continue
        # A bounded local view is not a substitute for the blocked whole cover.
        windows=set();active=[]
        for i,n in enumerate(ns):
            active=[j for j in active if ns[j]['release_tick']>n['onset_tick']]
            if active:
                lo=max(0,i-8);hi=min(len(ns),i+9)
                windows.add((lo,hi))
            active.append(i)
        for lo,hi in sorted(windows):
            if hi-lo<=max_notes:
                result.append(dict(_scope_cover(ns[lo:hi],ppq,max_notes,max_edges,ppq,max_leap),
                    scope_kind='local_overlap_window',parent_span_ticks=whole['span_ticks']))
    return result


def identity_context(layers,ppq,*,explicit_written=False):
    """Keep encoded addresses, gate continuity, doubling and inferred covers separate."""
    rows=[];monophonic={}
    for line,notes in sorted(layers.items()):
        ns=sorted(notes,key=lambda n:(n['onset_tick'],n['id']))
        invalid=any(n['release_tick'] is None or n['release_tick']<=n['onset_tick'] for n in ns)
        overlaps=[];active=[];cont=[];same_pitch=[]
        if not invalid:
            for n in ns:
                active=[x for x in active if x['release_tick']>n['onset_tick']]
                for x in active:
                    overlaps.append([x['id'],n['id']])
                    if x['midi_key']==n['midi_key']:same_pitch.append([x['id'],n['id']])
                active.append(n)
            if not overlaps:
                monophonic[line]=ns
                for a,b in zip(ns,ns[1:]):
                    cont.append({'note_ids':[a['id'],b['id']],'gap_ticks':b['onset_tick']-a['release_tick'],
                        'same_pitch_reattack':a['midi_key']==b['midi_key'],
                        'movement_semitones':b['midi_key']-a['midi_key']})
        rows.append({'line':line,'note_count':len(ns),'encoded_address':True,
            'status':'invalid_gate' if invalid else 'polyphonic_address' if overlaps else 'monophonic_address',
            'overlapping_event_pairs':overlaps,'same_pitch_overlap_pairs':same_pitch,
            'successive_event_relations':cont,
            'conditional_stream_covers':implicit_stream_covers(ns,ppq) if overlaps else [],
            'musical_voice_identity':'not_established'})
    sync=list(synchronized_runs(monophonic))
    return {'status':'observed','source_kind':'written_address' if explicit_written else 'midi_track_channel',
        'layers':rows,'synchronized_runs':sync,
        'summary':{'encoded_layer_count':len(rows),'monophonic_address_count':len(monophonic),
            'polyphonic_address_count':sum(r['status']=='polyphonic_address' for r in rows),
            'overlap_pair_count':sum(len(r['overlapping_event_pairs']) for r in rows),
            'conditional_cover_count':sum(len(r['conditional_stream_covers']) for r in rows),
            'octave_or_unison_runs':sum(r['octave_or_unison'] and r['pitch_varies'] for r in sync)},
        'policy':{'max_gap_ticks':ppq,'max_leap_semitones':12,'objective':['minimum_path_count','minimum_total_pitch_motion','minimum_total_gap'],
            'max_notes_per_scope':64,'max_edges_per_scope':512},
        'limits':['no perceptual voice identity or selected performer','path cover is conditional, not authoritative',
            'no inferred new notes, no arbitrary splitting of held events','source doubling candidates are not perceptual fusion']}


def written_identity_context(score):
    # Use individual written tie chains; chord components remain at their
    # common encoded address, rather than assigning them to implicit voices.
    chains={}
    for n in score['written_events']:
        if n['kind']!='pitched':continue
        uid=n['tie_chain_id']
        if uid not in chains:
            chains[uid]=dict(n,id=uid,key_duration_ticks=n['release_tick']-n['onset_tick'])
        else:
            x=chains[uid];x['release_tick']=max(x['release_tick'],n['release_tick'])
            x['key_duration_ticks']=x['release_tick']-x['onset_tick']
    layers=defaultdict(list)
    for n in chains.values():layers[n['line']].append(n)
    return identity_context(layers,score['ticks_per_quarter'],explicit_written=True)


def midi_identity_context(features):
    from .percussion_relations import gate_evidence_available
    if not gate_evidence_available(features):
        return {'status':'blocked','reason':'unreliable_midi_gate_evidence','layers':[],
            'synchronized_runs':[],'summary':{},'limits':['no continuity or separation from ambiguous gates']}
    layers=defaultdict(list)
    for n in features['notes']:
        if n['channel']!=9:layers[layer_id(n)].append(n)
    return identity_context(layers,features['ticks_per_quarter'])
