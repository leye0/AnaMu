"""Exact ordinal reversal, multiset reordering and competing motif extents."""
from bisect import bisect_left, bisect_right
from collections import Counter, defaultdict
from math import gcd
from fractions import Fraction
from itertools import combinations
from .motif_long_order import rhythmic_permutation


def rat(x):
    return [x.numerator,x.denominator]


def _rat2(num,den):
    # Same reduced [numerator, denominator] as rat(Fraction(num, den)),
    # without constructing a Fraction per note.
    g=gcd(num,den);num//=g;den//=g
    return [-num,-den] if den<0 else [num,den]


def compare_order(a,b,axis='midi_key',sign=1,offset=None,reverse=False):
    """Evaluate chosen equal-length windows without assuming a musical boundary."""
    if len(a)!=len(b) or len(a)<3 or sign not in (1,-1):return None
    if axis not in ('midi_key','diatonic_index','pitch_class'):raise ValueError('unknown axis')
    pc=axis=='pitch_class'
    x=list(reversed(a)) if reverse else list(a)
    _x0=x[0]['midi_key']%12 if pc else x[0][axis]
    _y0=b[0]['midi_key']%12 if pc else b[0][axis]
    c=_y0-sign*_x0 if offset is None else offset
    xp=[];yp=[];_seen=set()
    for u,v in zip(x,b):
        pu=u['midi_key']%12 if pc else u[axis]
        pv=v['midi_key']%12 if pc else v[axis]
        xp.append(pu);yp.append(pv);_seen.add(pu)
        if ((sign*pu+c)%12 if pc else sign*pu+c)!=pv:return None
    if len(_seen)<2:return None
    xm=[n['midi_key'] for n in x];ym=[n['midi_key'] for n in b]
    xon=[n['onset_tick'] for n in x];yon=[n['onset_tick'] for n in b]
    xrel=[n['release_tick'] for n in x];yrel=[n['release_tick'] for n in b]
    if reverse:
        ta=[xon[0]-v for v in xon];last_rel=xrel[0];first_on=xon[-1]
    else:
        ta=[v-xon[0] for v in xon];last_rel=xrel[-1];first_on=xon[0]
    tb=[v-yon[0] for v in yon]
    if any(v<=u for seq in (ta,tb) for u,v in zip(seq,seq[1:])):return None
    attack=all(v*ta[-1]==tb[-1]*u for u,v in zip(ta,tb))
    span_a=last_rel-first_on;span_b=yrel[-1]-yon[0]
    if not span_a:raise ZeroDivisionError('Fraction denominator')
    # Expected sounding intervals use the original (unreversed) source span.
    def _exp(i):
        if reverse:return (last_rel-xrel[i],last_rel-xon[i])
        return (xon[i]-xon[0],xrel[i]-xon[0])
    reflected=all((yon[i]-yon[0])*span_a==span_b*e[0] and (yrel[i]-yon[0])*span_a==span_b*e[1]
                  for i,e in enumerate(_exp(i) for i in range(len(x))))
    base_residual=ym[0]-sign*xm[0]
    return dict(sign=sign,offset=c%12 if pc else c,reverse=reverse,source_ids=[u['id'] for u in x],response_ids=[u['id'] for u in b],
                attack_scale=_rat2(tb[-1],ta[-1]) if attack else None,interval_reflection_scale=_rat2(span_b,span_a) if reflected else None,
                gate_ratios=[_rat2(yrel[i]-yon[i],xrel[i]-xon[i]) for i in range(len(x))],chromatic_residuals=[ym[i]-sign*xm[i]-base_residual for i in range(len(x))])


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
    _cx=_revx=_cy=None
    if axis=='pitch_class':
        _counts=[0]*12
        for v in x:_counts[v]+=1
        _cx=tuple(_counts);_revx=_cx[::-1]
        _counts=[0]*12
        for v in y:_counts[v]+=1
        _cy=tuple(_counts)
    for sign in (1,-1):
        offsets=range(12) if axis=='pitch_class' else [min(y)-min(sign*v for v in x)]
        for c in offsets:
            if axis=='pitch_class':
                # Transformed pitch-class counts by rotation (sign=1) or
                # reflected rotation (sign=-1) of the source count vector.
                _tc=(_cx[-c:]+_cx[:-c] if c else _cx) if sign==1 else (_revx[11-c:]+_revx[:11-c])
                if _tc!=_cy:continue
                z=[(sign*v+c)%12 for v in x]
            else:
                z=[sign*v+c for v in x]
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
    pc=axis=='pitch_class'
    _pitches=lambda ns:[n['midi_key']%12 for n in ns] if pc else [n[axis] for n in ns]
    xp_all=_pitches(a);yp_all=_pitches(b)
    xa=[n['onset_tick'] for n in a];yb=[n['onset_tick'] for n in b]
    out=[]
    for end in ('head','tail'):
        if end=='head':
            xp,yp,xon,yon=xp_all,yp_all,xa,yb
        else:
            xp,yp,xon,yon=xp_all[::-1],yp_all[::-1],xa[::-1],yb[::-1]
        for sign in (1,-1):
            c=(yp[0]-sign*xp[0])%12 if pc else yp[0]-sign*xp[0]
            da=xon[1]-xon[0];db=yon[1]-yon[0]
            if not da or da*db<=0:continue
            k=0
            for t in range(min(len(xp),len(yp))):
                _diff=(yp[t]-sign*xp[t])%12 if pc else yp[t]-sign*xp[t]
                if _diff!=c or (yon[t]-yon[0])*da!=db*(xon[t]-xon[0]):break
                k+=1
            if k<minimum or len(set(xp[:k]))<2:continue
            u,v=(a[:k],b[:k]) if end=='head' else (a[:k][::-1],b[:k][::-1])
            relation=compare_order(u,v,axis,sign)
            out.append(dict(anchor=end,matched_attacks=k,comparison=relation,
                extent_relation='complete' if k==len(a)==len(b) else 'response_extension' if k==len(a) else 'response_truncation' if k==len(b) else 'divergent_continuations',
                unmatched_source_ids=[n['id'] for n in (a[k:] if end=='head' else a[:len(a)-k])],unmatched_response_ids=[n['id'] for n in (b[k:] if end=='head' else b[:len(b)-k])]))
    return out


def _site(line,ns,i,k):
    w=ns[i:i+k]
    return dict(line=line,start=i,attack_count=k,note_ids=[n['id'] for n in w],span_ticks=[w[0]['onset_tick'],w[-1]['release_tick']])


def discover_order_extents(runs,axis='midi_key',minimum=4,maximum=32,permutation_max=12,frames=(),arrivals=(),max_windows=60000,max_checks=500000,max_output=30000,max_evidence=1000000,include_order=True,include_extents=True):
    """Free-start finite windows: exact R/RI, ordered multisets, affine heads/tails.

    All bounds are explicit; on a budget failure the relations already
    retained are returned with status 'blocked' (partial, never complete).
    Permutations are compared up to permutation_max; heads/tails extend to
    run end, not maximum.
    """
    if axis not in ('midi_key','diatonic_index','pitch_class') or not 3<=minimum<=maximum or permutation_max<minimum or min(max_windows,max_checks,max_output,max_evidence)<=0:raise ValueError('invalid scope')
    runs=sorted([(l,list(ns)) for l,ns in runs if ns],key=lambda r:(r[0],r[1][0]['onset_tick'],r[1][0]['id']))
    frames=list(frames);arrivals=sorted(set(arrivals))
    _frame_order=sorted(range(len(frames)),key=lambda f:(frames[f]['span'][0],frames[f]['span'][1],f))
    _frame_starts=[frames[f]['span'][0] for f in _frame_order]
    _frame_ends=[frames[f]['span'][1] for f in _frame_order]
    _frames_disjoint=all(_frame_starts[g]>=_frame_ends[g-1] for g in range(1,len(_frame_starts)))
    def _frames_before(tick):
        if not _frames_disjoint:return [f for f,z in enumerate(frames) if z['span'][0]<tick<=z['span'][1]]
        g=bisect_left(_frame_starts,tick)-1
        return [_frame_order[g]] if g>=0 and tick<=_frame_ends[g] else []
    def _frames_at(tick):
        if not _frames_disjoint:return [f for f,z in enumerate(frames) if z['span'][0]<=tick<z['span'][1]]
        g=bisect_right(_frame_starts,tick)-1
        return [_frame_order[g]] if g>=0 and tick<_frame_ends[g] else []
    scope=dict(axis=axis,minimum=minimum,maximum=maximum,permutation_max=permutation_max,max_windows=max_windows,max_checks=max_checks,max_output=max_output,max_evidence=max_evidence,include_order=include_order,include_extents=include_extents)
    rev=[];perm=[];ext=[]
    def blocked(reason):return dict(scope,status='blocked',reason=reason,reversals=rev,permutations=perm,extent_relations=ext,extent_alternatives=[])
    ids=[n['id'] for _,ns in runs for n in ns]
    if len(ids)!=len(set(ids)):return blocked('reused_note_identifiers')
    if any(n.get('midi_key') is None or (axis=='diatonic_index' and n.get(axis) is None) for _,ns in runs for n in ns):return blocked('missing_coordinate')
    if any(n['release_tick']<=n['onset_tick'] for _,ns in runs for n in ns) or any(u['release_tick']>v['onset_tick'] for _,ns in runs for u,v in zip(ns,ns[1:])):return blocked('invalid_monophonic_intervals')
    def p(n):return n['midi_key']%12 if axis=='pitch_class' else n[axis]
    def mod(v):return v%12 if axis=='pitch_class' else v
    _pc=axis=='pitch_class'
    pitch_runs=[[(n['midi_key']%12 if _pc else n[axis]) for n in ns] for _,ns in runs]
    onset_runs=[[n['onset_tick'] for n in ns] for _,ns in runs]
    def norm(x):
        x0=x[0]
        return tuple((v-x0)%12 for v in x) if _pc else tuple(v-x0 for v in x)
    def orbit(x):
        if _pc:
            return min(tuple((v-x[0])%12 for v in x),tuple((x[0]-v)%12 for v in x),
                       tuple((v-x[-1])%12 for v in reversed(x)),tuple((x[-1]-v)%12 for v in reversed(x)))
        return min(tuple(v-x[0] for v in x),tuple(x[0]-v for v in x),
                   tuple(v-x[-1] for v in reversed(x)),tuple(x[-1]-v for v in reversed(x)))
    def bag(x):
        if _pc:
            # Canonical form over pitch-class count vectors (equivalent
            # grouping to sorted multisets, without 24 sorts per window).
            _cnt=[0]*12
            for v in x:_cnt[v]+=1
            _ct=tuple(_cnt);_rev=_ct[::-1]
            return min([_ct[-c:]+_ct[:-c] if c else _ct for c in range(12)]+[_rev[11-c:]+_rev[:11-c] for c in range(12)])
        mn=min(x);mx=max(x)
        return min(tuple(sorted([v-mn for v in x])),tuple(sorted([mx-v for v in x])))
    def seed_from(x,po):
        g=[v-u for u,v in zip(po,po[1:])]
        _neg=tuple((x[0]-v)%12 for v in x) if _pc else tuple(x[0]-v for v in x)
        return min(norm(x),_neg),tuple(Fraction(v,g[0]) for v in g)
    ri,pi,si=defaultdict(list),defaultdict(list),defaultdict(list);windows=checks=evidence=0
    groups=defaultdict(list)
    def charge(k):
        nonlocal checks,evidence
        checks+=1;evidence+=k
        return checks<=max_checks and evidence<=max_evidence and len(rev)+len(perm)+len(ext)<max_output
    for r,(_,ns) in enumerate(runs):
        _px=pitch_runs[r];_po=onset_runs[r]
        for i in range(len(ns)-minimum+1):
            if include_extents:
                _x0=_px[i:i+minimum]
                if len(set(_x0))>1:si[seed_from(_x0,_po[i:i+minimum])].append((r,i))
            if not include_order:continue
            _seen=set(_px[i:i+minimum])
            _fn=tuple((v-_px[i])%12 for v in _px[i:i+minimum]) if _pc else tuple(v-_px[i] for v in _px[i:i+minimum])
            _nn=tuple((_px[i]-v)%12 for v in _px[i:i+minimum]) if _pc else tuple(_px[i]-v for v in _px[i:i+minimum])
            for k in range(minimum,min(maximum,len(ns)-i)+1):
                windows+=1
                if windows>max_windows:return blocked('window_budget')
                if k>minimum:
                    _seen.add(_px[i+k-1]);_nv=_px[i+k-1]
                    _fn+=((_nv-_px[i])%12,) if _pc else ((_nv-_px[i]),)
                    _nn+=((_px[i]-_nv)%12,) if _pc else ((_px[i]-_nv),)
                if len(_seen)<2:continue
                x=_px[i:i+k]
                if _pc:
                    _orb=min(_fn,_nn,tuple((v-x[-1])%12 for v in reversed(x)),tuple((x[-1]-v)%12 for v in reversed(x)))
                else:
                    _orb=min(_fn,_nn,tuple(v-x[-1] for v in reversed(x)),tuple(x[-1]-v for v in reversed(x)))
                ri[k,_orb].append((r,i))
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
                    lo=bisect_right(arrivals,tick);hi=bisect_left(arrivals,tick)
                    return dict(tick=tick,next_attack_tick=next_tick,frame_indices_before=_frames_before(tick),frame_indices=_frames_at(tick),previous_arrival_tick=arrivals[lo-1] if lo else None,next_arrival_tick=arrivals[hi] if hi<len(arrivals) else None)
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
    return dict({k:v for k,v in report.items() if k not in keys},**{k+'_count':len(report[k]) if isinstance(report.get(k),list) else None for k in keys})
