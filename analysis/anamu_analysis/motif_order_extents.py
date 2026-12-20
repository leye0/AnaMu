"""Exact ordinal reversal, multiset reordering and competing motif extents."""
from collections import Counter, defaultdict
from fractions import Fraction
from itertools import combinations
from .motif_long_order import rhythmic_permutation


def rat(x):
    return [x.numerator,x.denominator]


def compare_order(a,b,axis='midi_key',sign=1,offset=None,reverse=False):
    """Evaluate chosen equal-length windows without assuming a musical boundary."""
    if len(a)!=len(b) or len(a)<3 or sign not in (1,-1):return None
    if axis not in ('midi_key','diatonic_index','pitch_class'):raise ValueError('unknown axis')
    def pitch(n):return n['midi_key']%12 if axis=='pitch_class' else n[axis]
    x=list(reversed(a)) if reverse else list(a)
    c=pitch(b[0])-sign*pitch(x[0]) if offset is None else offset
    mod=lambda v:v%12 if axis=='pitch_class' else v
    if len({pitch(n) for n in a})<2 or any(mod(sign*pitch(u)+c)!=pitch(v) for u,v in zip(x,b)):return None
    ta=[(x[0]['onset_tick']-u['onset_tick'] if reverse else u['onset_tick']-x[0]['onset_tick']) for u in x]
    tb=[u['onset_tick']-b[0]['onset_tick'] for u in b]
    if any(v<=u for seq in (ta,tb) for u,v in zip(seq,seq[1:])):return None
    scale=Fraction(tb[-1],ta[-1]); attack=all(v==scale*u for u,v in zip(ta,tb))
    span_a=a[-1]['release_tick']-a[0]['onset_tick'];span_b=b[-1]['release_tick']-b[0]['onset_tick']
    gate_scale=Fraction(span_b,span_a)
    expected=[(a[-1]['release_tick']-u['release_tick'],a[-1]['release_tick']-u['onset_tick']) if reverse else (u['onset_tick']-a[0]['onset_tick'],u['release_tick']-a[0]['onset_tick']) for u in x]
    observed=[(u['onset_tick']-b[0]['onset_tick'],u['release_tick']-b[0]['onset_tick']) for u in b]
    gates=[Fraction(v['release_tick']-v['onset_tick'],u['release_tick']-u['onset_tick']) for u,v in zip(x,b)]
    return dict(sign=sign,offset=mod(c),reverse=reverse,source_ids=[u['id'] for u in x],response_ids=[u['id'] for u in b],
                attack_scale=rat(scale) if attack else None,interval_reflection_scale=rat(gate_scale) if all(v==gate_scale*u for p,q in zip(expected,observed) for u,v in zip(p,q)) else None,
                gate_ratios=[rat(g) for g in gates],chromatic_residuals=[v['midi_key']-sign*u['midi_key']-(b[0]['midi_key']-sign*x[0]['midi_key']) for u,v in zip(x,b)])


def compare_permutation(a,b,axis='midi_key'):
    """All affine multiset maps; repeated pitch occurrences stay ambiguous.

    LCS gives one maximum order-preserving witness, not a unique permutation.
    Independent reverse-order witness and exact T/I/R/RI are kept separately.
    """
    if len(a)!=len(b) or len(a)<3:return []
    if axis not in ('midi_key','diatonic_index','pitch_class'):raise ValueError('unknown axis')
    def p(n):return n['midi_key']%12 if axis=='pitch_class' else n[axis]
    x,y=[p(n) for n in a],[p(n) for n in b];n=len(x)
    if len(set(x))<2:return []
    def lcs(u,v):
        d=[[0]*(n+1) for _ in range(n+1)]
        for i in range(n-1,-1,-1):
            for j in range(n-1,-1,-1):d[i][j]=1+d[i+1][j+1] if u[i]==v[j] else max(d[i+1][j],d[i][j+1])
        i=j=0;path=[]
        while i<n and j<n:
            if u[i]==v[j]:path.append([i,j]);i+=1;j+=1
            elif d[i+1][j]>=d[i][j+1]:i+=1
            else:j+=1
        return path
    result=[]
    for sign in (1,-1):
        offsets=range(12) if axis=='pitch_class' else [min(y)-min(sign*v for v in x)]
        for c in offsets:
            z=[(sign*v+c)%12 if axis=='pitch_class' else sign*v+c for v in x]
            if Counter(z)!=Counter(y):continue
            direct=lcs(z,y);back=[[n-1-i,j] for i,j in lcs(z[::-1],y)]
            result.append(dict(sign=sign,offset=c,exact_forward=z==y,exact_reverse=z[::-1]==y,
                ordered_witness=direct,reversed_witness=back,
                rhythm=rhythmic_permutation(a,b,axis,sign,c) if all(n.get('onset_tick') is not None and n.get('release_tick') is not None for n in list(a)+list(b)) else None,
                pitch_groups=[dict(pitch=k,source_offsets=[i for i,v in enumerate(z) if v==k],response_offsets=[i for i,v in enumerate(y) if v==k]) for k in sorted(set(y))]))
    return result


def compare_extent_windows(a,b,axis='midi_key',minimum=3):
    """Chosen boundaries: both heads and tails; unmatched material stays literal."""
    if min(len(a),len(b))<minimum:return []
    if axis not in ('midi_key','diatonic_index','pitch_class'):raise ValueError('unknown axis')
    p=lambda n:n['midi_key']%12 if axis=='pitch_class' else n[axis]
    mod=lambda v:v%12 if axis=='pitch_class' else v
    out=[]
    for end in ('head','tail'):
        x,y=(a,b) if end=='head' else (a[::-1],b[::-1])
        for sign in (1,-1):
            c=mod(p(y[0])-sign*p(x[0])); da=x[1]['onset_tick']-x[0]['onset_tick'];db=y[1]['onset_tick']-y[0]['onset_tick']
            if not da or da*db<=0:continue
            scale=Fraction(db,da);k=0
            for u,v in zip(x,y):
                if mod(p(v)-sign*p(u))!=c or v['onset_tick']-y[0]['onset_tick']!=scale*(u['onset_tick']-x[0]['onset_tick']):break
                k+=1
            if k<minimum or len({p(n) for n in x[:k]})<2:continue
            u,v=(x[:k],y[:k]) if end=='head' else (x[:k][::-1],y[:k][::-1])
            relation=compare_order(u,v,axis,sign)
            out.append(dict(anchor=end,matched_attacks=k,comparison=relation,
                extent_relation='complete' if k==len(a)==len(b) else 'response_extension' if k==len(a) else 'response_truncation' if k==len(b) else 'divergent_continuations',
                unmatched_source_ids=[n['id'] for n in (x[k:] if end=='head' else x[k:][::-1])],unmatched_response_ids=[n['id'] for n in (y[k:] if end=='head' else y[k:][::-1])]))
    return out


def _site(line,ns,i,k):
    w=ns[i:i+k]
    return dict(line=line,start=i,attack_count=k,note_ids=[n['id'] for n in w],span_ticks=[w[0]['onset_tick'],w[-1]['release_tick']])


def discover_order_extents(runs,axis='midi_key',minimum=4,maximum=32,permutation_max=12,frames=(),arrivals=(),max_windows=60000,max_checks=500000,max_output=30000,max_evidence=1000000,include_order=True,include_extents=True):
    """Free-start finite windows: exact R/RI, ordered multisets, affine heads/tails.

    All bounds are explicit; no partial result on a budget failure. Permutations
    are compared up to permutation_max; heads/tails extend to run end, not maximum.
    """
    if axis not in ('midi_key','diatonic_index','pitch_class') or not 3<=minimum<=maximum or permutation_max<minimum or min(max_windows,max_checks,max_output,max_evidence)<=0:raise ValueError('invalid scope')
    runs=sorted([(l,list(ns)) for l,ns in runs if ns],key=lambda r:(r[0],r[1][0]['onset_tick'],r[1][0]['id']))
    frames=list(frames);arrivals=sorted(set(arrivals))
    scope=dict(axis=axis,minimum=minimum,maximum=maximum,permutation_max=permutation_max,max_windows=max_windows,max_checks=max_checks,max_output=max_output,max_evidence=max_evidence,include_order=include_order,include_extents=include_extents)
    def blocked(reason):return dict(scope,status='blocked',reason=reason)
    ids=[n['id'] for _,ns in runs for n in ns]
    if len(ids)!=len(set(ids)):return blocked('reused_note_identifiers')
    if any(n.get('midi_key') is None or (axis=='diatonic_index' and n.get(axis) is None) for _,ns in runs for n in ns):return blocked('missing_coordinate')
    if any(n['release_tick']<=n['onset_tick'] for _,ns in runs for n in ns) or any(u['release_tick']>v['onset_tick'] for _,ns in runs for u,v in zip(ns,ns[1:])):return blocked('invalid_monophonic_intervals')
    def p(n):return n['midi_key']%12 if axis=='pitch_class' else n[axis]
    def mod(v):return v%12 if axis=='pitch_class' else v
    def norm(x):return tuple(mod(v-x[0]) for v in x)
    def orbit(x):return min(norm([s*v for v in z]) for z in (x,x[::-1]) for s in (1,-1))
    def bag(x):
        if axis=='pitch_class':return min(tuple(sorted((s*v+c)%12 for v in x)) for s in (1,-1) for c in range(12))
        return min(tuple(sorted(v-min(z) for v in z)) for z in (x,[-v for v in x]))
    def seed(w):
        x=[p(n) for n in w];g=[v['onset_tick']-u['onset_tick'] for u,v in zip(w,w[1:])]
        return min(norm(x),norm([-v for v in x])),tuple(Fraction(v,g[0]) for v in g)
    ri,pi,si=defaultdict(list),defaultdict(list),defaultdict(list);windows=checks=evidence=0
    rev=[];perm=[];ext=[];groups=defaultdict(list)
    def charge(k):
        nonlocal checks,evidence
        checks+=1;evidence+=k
        return checks<=max_checks and evidence<=max_evidence and len(rev)+len(perm)+len(ext)<max_output
    for r,(_,ns) in enumerate(runs):
        for i in range(len(ns)-minimum+1):
            w=ns[i:i+minimum];x=[p(n) for n in w]
            if include_extents and len(set(x))>1:si[seed(w)].append((r,i))
            if not include_order:continue
            for k in range(minimum,min(maximum,len(ns)-i)+1):
                windows+=1
                if windows>max_windows:return blocked('window_budget')
                x=[p(n) for n in ns[i:i+k]]
                if len(set(x))<2:continue
                ri[k,orbit(x)].append((r,i))
                if k<=permutation_max:pi[k,bag(x)].append((r,i))
    def disjoint(r,i,s,j,k):return r!=s or i+k<=j or j+k<=i
    for (k,_),sites in ri.items():
        for (r,i),(s,j) in combinations(sites,2):
            if not charge(0):return blocked('comparison_budget')
            if not disjoint(r,i,s,j,k):continue
            l,a=runs[r];m,b=runs[s];aa=a[i:i+k];bb=b[j:j+k]
            opts=[v for sign in (1,-1) if (v:=compare_order(aa,bb,axis,sign,reverse=True)) is not None]
            if opts:
                if not charge(k*len(opts)):return blocked('output_or_evidence_budget')
                rev.append(dict(source=_site(l,a,i,k),response=_site(m,b,j,k),comparisons=opts,
                    forward_alternatives=[{'sign':sign,'offset':v['offset']} for sign in (1,-1) if (v:=compare_order(aa,bb,axis,sign)) is not None]))
    for (k,_),sites in pi.items():
        for (r,i),(s,j) in combinations(sites,2):
            if not charge(0):return blocked('comparison_budget')
            if not disjoint(r,i,s,j,k):continue
            l,a=runs[r];m,b=runs[s];opts=compare_permutation(a[i:i+k],b[j:j+k],axis)
            opts=[v for v in opts if not v['exact_forward'] and not v['exact_reverse']]
            if opts:
                if not charge(k*len(opts)):return blocked('output_or_evidence_budget')
                perm.append(dict(source=_site(l,a,i,k),response=_site(m,b,j,k),comparisons=opts))
    # For each start pair, keep its longest affine head and both adjacent notes.
    # Do not discard starts nested in longer matches: those are rival extents.
    for sites in si.values():
        for (r,i),(s,j) in combinations(sites,2):
            if not charge(0):return blocked('comparison_budget')
            if not disjoint(r,i,s,j,minimum):continue
            l,a=runs[r];m,b=runs[s]
            scale=Fraction(b[j+1]['onset_tick']-b[j]['onset_tick'],a[i+1]['onset_tick']-a[i]['onset_tick'])
            for sign in (1,-1):
                c=mod(p(b[j])-sign*p(a[i]));k=0
                while i+k<len(a) and j+k<len(b) and (r!=s or i+k<j):
                    if mod(p(b[j+k])-sign*p(a[i+k]))!=c or b[j+k]['onset_tick']-b[j]['onset_tick']!=scale*(a[i+k]['onset_tick']-a[i]['onset_tick']):break
                    k+=1
                if k<minimum:continue
                def neighbor(ns,h):return dict(note_id=ns[h]['id'],pitch=p(ns[h]),tick=ns[h]['onset_tick']) if 0<=h<len(ns) else None
                before=[neighbor(a,i-1),neighbor(b,j-1)];after=[neighbor(a,i+k),neighbor(b,j+k)]
                def divergence(pair):
                    u,v=pair
                    if not u or not v:return 'run_boundary'
                    pitch_diff=mod(v['pitch']-sign*u['pitch'])!=c
                    date_diff=v['tick']-b[j]['onset_tick']!=scale*(u['tick']-a[i]['onset_tick'])
                    if pitch_diff and date_diff:return 'pitch_and_date_difference'
                    if pitch_diff:return 'pitch_difference'
                    if date_diff:return 'date_difference'
                    return 'matching_neighbor'
                def boundary(ns,h):
                    tick=ns[h]['release_tick'];next_tick=ns[h+1]['onset_tick'] if h+1<len(ns) else None
                    return dict(tick=tick,next_attack_tick=next_tick,frame_indices_before=[f for f,z in enumerate(frames) if z['span'][0]<tick<=z['span'][1]],frame_indices=[f for f,z in enumerate(frames) if z['span'][0]<=tick<z['span'][1]],previous_arrival_tick=max((t for t in arrivals if t<=tick),default=None),next_arrival_tick=min((t for t in arrivals if t>=tick),default=None))
                if not charge(k):return blocked('output_or_evidence_budget')
                q=dict(source=_site(l,a,i,k),response=_site(m,b,j,k),sign=sign,offset=c,scale=rat(scale),before=before,after=after,left_reason=divergence(before),right_reason='disjointness_boundary' if r==s and i+k==j else divergence(after),boundaries=[boundary(a,i+k-1),boundary(b,j+k-1)])
                z=len(ext);ext.append(q)
                for rr,h in ((r,i),(s,j)):groups['head',rr,h].append((k,z))
                for rr,h in ((r,i+k-1),(s,j+k-1)):groups['tail',rr,h].append((k,z))
    alternatives=[]
    for (kind,r,h),members in sorted(groups.items()):
        lengths=sorted({k for k,_ in members})
        if len(lengths)>1:alternatives.append(dict(kind=kind,line=runs[r][0],anchor_id=runs[r][1][h]['id'],lengths=lengths,witnesses=[dict(attack_count=k,relation_indices=[z for n,z in members if n==k]) for k in lengths]))
    return dict(scope,status='observed',window_count=windows,work_checks=checks,evidence_attacks=evidence,frame_count=len(frames),arrival_ticks=arrivals,reversals=rev,permutations=perm,extent_relations=ext,extent_alternatives=alternatives)


def summarize_order_extents(report):
    keys=('reversals','permutations','extent_relations','extent_alternatives')
    return dict({k:v for k,v in report.items() if k not in keys},**{k+'_count':len(report[k]) if report['status']=='observed' else None for k in keys})
