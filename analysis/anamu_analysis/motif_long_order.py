"""Maximal disjoint retrogrades and rhythm permutation witnesses on explicit runs."""
from collections import Counter, defaultdict
from fractions import Fraction


def _rat(x):
    return [x.numerator, x.denominator]


def _pitch(n, axis):
    return n['midi_key'] % 12 if axis == 'pitch_class' else n[axis]


def maximal_retrogrades(runs, axis='midi_key', minimum=4, max_steps=8000000,
                        max_pairs=30000, max_evidence=1000000):
    """All maximal disjoint contiguous reverse correspondences, separately per basis.

    Source indices increase, target indices decrease. Reflection of sounding
    intervals uses source durations and reversed inter-release gaps; attack
    reversal instead compares inter-onset gaps. No fixed length ceiling.
    On a budget failure the relations already retained are returned with
    status 'blocked' (partial, never complete).
    """
    if axis not in ('midi_key','diatonic_index','pitch_class') or minimum<3 or min(max_steps,max_pairs,max_evidence)<=0:
        raise ValueError('invalid scope')
    runs=sorted([(l,list(ns)) for l,ns in runs if ns],key=lambda r:(r[0],r[1][0]['onset_tick'],r[1][0]['id']))
    scope=dict(axis=axis,minimum=minimum,max_steps=max_steps,max_pairs=max_pairs,max_evidence=max_evidence)
    steps=evidence=0;rows=[];counts=Counter()
    def blocked(reason):
        partial=sorted(rows,key=lambda x:(-x['attack_count'],x['source_run'],x['source_start'],x['response_run'],x['response_start'],x['sign'],x['basis']))
        return dict(scope,status='blocked',reason=reason,relations=partial,counts=dict(counts),steps=steps,evidence_attacks=evidence)
    ids=[n['id'] for _,ns in runs for n in ns]
    if len(ids)!=len(set(ids)):return blocked('reused_note_identifiers')
    if any(n.get('midi_key') is None or (axis=='diatonic_index' and n.get(axis) is None) for _,ns in runs for n in ns):return blocked('missing_coordinate')
    if any(n['release_tick']<=n['onset_tick'] for _,ns in runs for n in ns) or any(a['release_tick']>b['onset_tick'] for _,ns in runs for a,b in zip(ns,ns[1:])):return blocked('invalid_monophonic_intervals')
    mod=lambda v:v%12 if axis=='pitch_class' else v
    pc=axis=='pitch_class'
    pitch_runs=[[_pitch(n,axis) for n in ns] for _,ns in runs]
    onset_runs=[[n['onset_tick'] for n in ns] for _,ns in runs]
    release_runs=[[n['release_tick'] for n in ns] for _,ns in runs]
    for r,(line,a) in enumerate(runs):
        _ap,_ao,_ar=pitch_runs[r],onset_runs[r],release_runs[r]
        for s in range(r,len(runs)):
            other,b=runs[s]
            _bp,_bo,_br=pitch_runs[s],onset_runs[s],release_runs[s]
            for i in range(len(a)-minimum+1):
                for j in range(minimum-1,len(b)):
                    cap=min(len(a)-i,j+1,(j-i+1)//2 if r==s else len(a))
                    if cap<minimum:continue
                    attack_num=_bo[j]-_bo[j-1];attack_den=_ao[i+1]-_ao[i]
                    gate_num=_br[j]-_bo[j];gate_den=_ar[i]-_ao[i]
                    for sign in (1,-1):
                        _d=_bp[j]-sign*_ap[i];c=_d%12 if pc else _d
                        def match(u,v,basis,_sign=sign,_c=c,_an=attack_num,_ad=attack_den,_gn=gate_num,_gd=gate_den,_i=i,_j=j):
                            d=_bp[v]-_sign*_ap[u]
                            if (d%12 if pc else d)!=_c:return False
                            if basis=='pitch':return True
                            if basis=='attacks':return (_bo[_j]-_bo[v])*_ad==_an*(_ao[u]-_ao[_i])
                            return ((_br[_j]-_bo[v])*_gd==_gn*(_ar[u]-_ao[_i]) and
                                    (_br[_j]-_br[v])*_gd==_gn*(_ao[u]-_ao[_i]))
                        for basis in ('pitch','attacks','intervals'):
                            steps+=1
                            if steps>max_steps:return blocked('step_budget')
                            if i and j+1<len(b) and match(i-1,j+1,basis):continue
                            k=0
                            while k<cap:
                                steps+=1
                                if steps>max_steps:return blocked('step_budget')
                                if not match(i+k,j-k,basis):break
                                k+=1
                            if k<minimum:continue
                            aa=a[i:i+k];bb=b[j-k+1:j+1]
                            if len({_pitch(n,axis) for n in aa})<2:continue
                            evidence+=k
                            if len(rows)>=max_pairs or evidence>max_evidence:return blocked('output_or_evidence_budget')
                            attack=Fraction(attack_num,attack_den);gate=Fraction(gate_num,gate_den)
                            attack_ok=all(match(i+t,j-t,'attacks') for t in range(k))
                            gate_ok=all(match(i+t,j-t,'intervals') for t in range(k))
                            rows.append(dict(basis=basis,source_run=r,response_run=s,source_line=line,response_line=other,
                                source_start=i,response_start=j-k+1,attack_count=k,sign=sign,offset=c,
                                source_ids=[n['id'] for n in aa],response_ids=[n['id'] for n in bb],
                                source_span_ticks=[aa[0]['onset_tick'],aa[-1]['release_tick']],response_span_ticks=[bb[0]['onset_tick'],bb[-1]['release_tick']],
                                attack_scale=_rat(attack) if attack_ok else None,interval_reflection_scale=_rat(gate) if gate_ok else None,
                                gate_ratios=[_rat(Fraction(v['release_tick']-v['onset_tick'],u['release_tick']-u['onset_tick'])) for u,v in zip(aa,reversed(bb))],
                                chromatic_residuals=[v['midi_key']-sign*u['midi_key']-(bb[-1]['midi_key']-sign*aa[0]['midi_key']) for u,v in zip(aa,reversed(bb))],
                                forward_alternatives=[{'sign':sg,'offset':mod(_pitch(bb[0],axis)-sg*_pitch(aa[0],axis))} for sg in (1,-1) if all(mod(_pitch(v,axis)-sg*_pitch(u,axis))==mod(_pitch(bb[0],axis)-sg*_pitch(aa[0],axis)) for u,v in zip(aa,bb))]))
                            counts[basis]+=1
    rows.sort(key=lambda x:(-x['attack_count'],x['source_run'],x['source_start'],x['response_run'],x['response_start'],x['sign'],x['basis']))
    return dict(scope,status='observed',relations=rows,counts=dict(counts),steps=steps,evidence_attacks=evidence)


def rhythmic_permutation(a,b,axis='midi_key',sign=1,offset=0):
    """Independent permutations of gates, gaps, and joint pitch/gate tokens.

    Scales are uniquely fixed by positive sums. Gaps belong to adjacent
    attacks, not to a chosen pitch token. Repeated tokens keep all offsets.
    A rhythm multiset is not evidence of a unique chronological edit.
    """
    if axis not in ('midi_key','diatonic_index','pitch_class') or sign not in (1,-1):raise ValueError('invalid operator')
    if len(a)!=len(b) or len(a)<3:return None
    gates=lambda ns:[n['release_tick']-n['onset_tick'] for n in ns]
    gaps=lambda ns:[v['onset_tick']-u['onset_tick'] for u,v in zip(ns,ns[1:])]
    ga,gb,ia,ib=gates(a),gates(b),gaps(a),gaps(b)
    if min(ga+gb+ia+ib)<=0:return None
    mod=lambda v:v%12 if axis=='pitch_class' else v
    x=[mod(sign*_pitch(n,axis)+offset) for n in a];y=[_pitch(n,axis) for n in b]
    def _groups(u,v):
        def token(q):return tuple(q) if isinstance(q,tuple) else (q,)
        src={};dst={}
        for i,z in enumerate(u):src.setdefault(z,[]).append(i)
        for i,z in enumerate(v):dst.setdefault(z,[]).append(i)
        return [dict(token=list(token(k)),source_offsets=src[k],response_offsets=dst[k]) for k in sorted(dst)]
    def compare_scaled(raw,other,scale,total_raw,total_other):
        # Multiset equality after scaling, checked on sorted integers:
        # other == scale*raw (as multisets) iff sorted(other)*total_raw
        # == sorted(raw)*total_other elementwise (positive scale).
        if len(raw)!=len(other):return None
        if any(o*total_raw!=r*total_other for r,o in zip(sorted(raw),sorted(other))):return None
        scaled=[scale*v for v in raw]
        return dict(scale=_rat(scale),same_order=scaled==other,reverse_order=scaled[::-1]==other,
                    groups=_groups(scaled,other))
    gs=Fraction(sum(gb),sum(ga));ts=Fraction(sum(ib),sum(ia))
    gate_match=compare_scaled(ga,gb,gs,sum(ga),sum(gb));gap_match=compare_scaled(ia,ib,ts,sum(ia),sum(ib))
    # Integer target coordinates; failed matches never serialize Fractions.
    if sorted(zip(x,[v*sum(gb) for v in ga]))==sorted(zip(y,[v*sum(ga) for v in gb])):
        scaled=[gs*v for v in ga]
        joint=dict(scale=_rat(gs),same_order=list(zip(x,scaled))==list(zip(y,gb)),reverse_order=list(zip(x,scaled))[::-1]==list(zip(y,gb)),
                   groups=_groups(list(zip(x,scaled)),list(zip(y,gb))))
    else:
        joint=None
    return dict(gates=gate_match,onset_gaps=gap_match,
                joint_pitch_gates=joint,
                common_scale=_rat(gs) if gate_match and gap_match and gs==ts else None)


def summarize_long_order(report):
    return dict({k:v for k,v in report.items() if k!='relations'},relation_count=len(report['relations']) if isinstance(report.get('relations'),list) else None)


def rhythmic_permutation_search(runs, minimum=4, maximum=12, max_windows=60000,
                               max_checks=250000, max_pairs=30000, max_evidence=1000000):
    """Discover nontrivial rhythm reorderings independently of pitch.

    Gate and onset-gap multiset signatures are reduced by their gcd. Both
    direct and reverse exact orders are excluded as permutation-only witnesses.
    Overlapping occurrences are excluded by actual event membership.
    On a budget failure the relations already retained are returned with
    status 'blocked' (partial, never complete).
    """
    from math import gcd
    from itertools import combinations
    if not 3<=minimum<=maximum or min(max_windows,max_checks,max_pairs,max_evidence)<=0:raise ValueError('invalid scope')
    runs=sorted([(l,list(ns)) for l,ns in runs if ns],key=lambda r:(r[0],r[1][0]['onset_tick'],r[1][0]['id']))
    scope=dict(minimum=minimum,maximum=maximum,max_windows=max_windows,max_checks=max_checks,max_pairs=max_pairs,max_evidence=max_evidence)
    count=checks=evidence=0;rows=[]
    def blocked(reason):return dict(scope,status='blocked',reason=reason,window_count=count,checks=checks,evidence_attacks=evidence,relations=rows)
    ids=[n['id'] for _,ns in runs for n in ns]
    if len(ids)!=len(set(ids)):return blocked('reused_note_identifiers')
    if any(n['release_tick']<=n['onset_tick'] for _,ns in runs for n in ns) or any(a['release_tick']>b['onset_tick'] for _,ns in runs for a,b in zip(ns,ns[1:])):return blocked('invalid_monophonic_intervals')
    index=defaultdict(list);seen=set()
    def key(seq):
        divisor=gcd(*seq)
        return tuple(sorted(v//divisor for v in seq))
    for r,(_,ns) in enumerate(runs):
        for i in range(len(ns)-minimum+1):
            for k in range(minimum,min(maximum,len(ns)-i)+1):
                count+=1
                if count>max_windows:return blocked('window_budget')
                w=ns[i:i+k];g=[n['release_tick']-n['onset_tick'] for n in w];d=[b['onset_tick']-a['onset_tick'] for a,b in zip(w,w[1:])]
                for basis,seq in (('gates',g),('onset_gaps',d)):
                    if len(set(seq))>1:index[basis,k,key(seq)].append((r,i))
    for (_,k,_),sites in index.items():
        for (r,i),(s,j) in combinations(sites,2):
            checks+=1
            if checks>max_checks:return blocked('comparison_budget')
            if r==s and i+k>j:continue
            ident=(r,i,s,j,k)
            if ident in seen:continue
            seen.add(ident)
            a,b=runs[r][1][i:i+k],runs[s][1][j:j+k]
            q=rhythmic_permutation(a,b)
            bases=[name for name in ('gates','onset_gaps') if q[name] and not q[name]['same_order'] and not q[name]['reverse_order']]
            if not bases:continue
            evidence+=k
            if len(rows)>=max_pairs or evidence>max_evidence:return blocked('output_or_evidence_budget')
            rows.append(dict(source_line=runs[r][0],response_line=runs[s][0],source_ids=[n['id'] for n in a],response_ids=[n['id'] for n in b],
                        source_span_ticks=[a[0]['onset_tick'],a[-1]['release_tick']],response_span_ticks=[b[0]['onset_tick'],b[-1]['release_tick']],
                        attack_count=k,permuted_bases=bases,gates=q['gates'],onset_gaps=q['onset_gaps']))
    return dict(scope,status='observed',window_count=count,checks=checks,evidence_attacks=evidence,relations=rows)
