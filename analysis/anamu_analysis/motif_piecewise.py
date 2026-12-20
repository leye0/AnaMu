"""Ordinal melodic transformations with independent pitch and attack-time maps."""
from collections import Counter
from fractions import Fraction


def rational(x):
    return [x.numerator,x.denominator]


def describe_pair(a,b,axis='midi_key'):
    """Compare equal-length contiguous attack lists; no edit alignment inferred."""
    if len(a)!=len(b) or len(a)<3 or axis not in ('midi_key','diatonic_index'):
        return None
    x=[n[axis] for n in a]; y=[n[axis] for n in b]
    dx=[v-u for u,v in zip(x,x[1:])]; dy=[v-u for u,v in zip(y,y[1:])]
    if not any(dx) or any(abs(u)!=abs(v) for u,v in zip(dx,dy)):
        return None
    ga=[v['onset_tick']-u['onset_tick'] for u,v in zip(a,a[1:])]
    gb=[v['onset_tick']-u['onset_tick'] for u,v in zip(b,b[1:])]
    if min(ga+gb)<=0:return None
    signs=[0 if u==0 else 1 if u==v else -1 for u,v in zip(dx,dy)]
    # Maximal signed spans include all adjacent zero intervals. At a flat
    # turning region either sign can own the zero intervals; keep the range.
    groups=[]
    for i,s in enumerate(signs):
        if not s:continue
        if not groups or groups[-1][0]!=s:groups.append([s,i,i,1])
        else:groups[-1][2]=i;groups[-1][3]+=1
    pitch=[]; pivots=[]
    for i,(s,first,last,n) in enumerate(groups):
        start=groups[i-1][2]+1 if i else 0
        stop=groups[i+1][1] if i+1<len(groups) else len(dx)
        offset=y[start]-s*x[start]
        chrom=b[start]['midi_key']-s*a[start]['midi_key']
        pitch.append(dict(attack_offsets=[start,stop],sign=s,axis_offset=offset,
            reflection_axis=rational(Fraction(offset,2)) if s==-1 else None,
            nonzero_intervals=n,chromatic_residuals=[b[k]['midi_key']-s*a[k]['midi_key']-chrom for k in range(start,stop+1)]))
        if i:pivots.append([start,first])
    ratios=[Fraction(v,u) for u,v in zip(ga,gb)]
    time=[];start=0
    for stop in range(1,len(ratios)+1):
        if stop<len(ratios) and ratios[stop]==ratios[start]:continue
        scale=ratios[start]
        time.append(dict(attack_offsets=[start,stop],scale=rational(scale),gap_count=stop-start,
                         relative_offset_ticks=rational(Fraction(b[start]['onset_tick']-b[0]['onset_tick'])-scale*(a[start]['onset_tick']-a[0]['onset_tick'])),
                         supported_by_multiple_gaps=stop-start>=2))
        start=stop
    gates=[]
    for k,(u,v) in enumerate(zip(a,b)):
        da=u['release_tick']-u['onset_tick']; db=v['release_tick']-v['onset_tick']
        incoming=ratios[k-1] if k else None; outgoing=ratios[k] if k<len(ratios) else None
        gates.append(dict(duration_ratio=rational(Fraction(db,da)) if da>0 else None,
                          incoming_match=db==incoming*da if incoming is not None else None,
                          outgoing_match=db==outgoing*da if outgoing is not None else None))
    kind='inversion' if len(groups)==1 and groups[0][0]==-1 else 'direct' if len(groups)==1 else 'mixed_pivot'
    head=None
    if len(time)==2 and time[0]['gap_count']==1:
        body=ratios[1]; delta=Fraction(gb[0])-body*ga[0]
        head=dict(body_scale=rational(body),first_gap_residual_ticks=rational(delta),
                  contiguous_first_gate=a[0]['release_tick']==a[1]['onset_tick'] and b[0]['release_tick']==b[1]['onset_tick'],
                  direction='lengthened' if delta>0 else 'shortened')
    return dict(pitch_kind=kind,pitch_segments=pitch,pivot_ranges=pivots,time_segments=time,
                uniform_time_scale=rational(ratios[0]) if len(time)==1 else None,
                head_change=head,gate_comparisons=gates,
                source_note_ids=[n['id'] for n in a],response_note_ids=[n['id'] for n in b],
                source_span_ticks=[a[0]['onset_tick'],a[-1]['release_tick']],response_span_ticks=[b[0]['onset_tick'],b[-1]['release_tick']])


def piecewise_relations(runs,axis='midi_key',min_attacks=4,max_checks=2000000,max_pairs=60000,max_evidence=1000000):
    """All maximal absolute-interval matches, plus maximal signed spans.

    Each maximal magnitude window compactly represents all subwindows. Pure
    signed spans remain explicit even inside a mixed path. The time segments
    of each window can be intersected with its pitch segments for uniform
    affine subwindows. Never infer thematic boundaries or edits.
    """
    if axis not in ('midi_key','diatonic_index') or min_attacks<3 or min(max_checks,max_pairs,max_evidence)<=0:raise ValueError('invalid piecewise scope')
    runs=sorted([(line,list(ns)) for line,ns in runs if ns],key=lambda r:(r[0],r[1][0]['onset_tick'],r[1][0]['id']))
    n=sum(len(ns) for _,ns in runs); checks=n*(n-1)//2
    scope=dict(axis=axis,min_attacks=min_attacks,attack_count=n,pair_checks_required=checks,max_checks=max_checks,max_pairs=max_pairs,max_evidence=max_evidence)
    def blocked(reason):return dict(scope,status='blocked',reason=reason)
    ids=[n['id'] for _,ns in runs for n in ns]
    if len(ids)!=len(set(ids)):return blocked('reused_note_identifiers')
    if any(n.get(axis) is None or n.get('midi_key') is None for _,ns in runs for n in ns):return blocked('missing_pitch_coordinate')
    if any(n['release_tick']<=n['onset_tick'] for _,ns in runs for n in ns):return blocked('invalid_gate')
    if any(a['release_tick']>b['onset_tick'] for _,ns in runs for a,b in zip(ns,ns[1:])):return blocked('non_monophonic_run')
    if checks>max_checks:return blocked('pair_check_budget')
    rel=[]; evidence=0; counts=Counter(); desc=[[abs(b[axis]-a[axis]) for a,b in zip(ns,ns[1:])] for _,ns in runs]
    for ri,(line,a) in enumerate(runs):
        for rj in range(ri,len(runs)):
            other,b=runs[rj]; ia,ib=desc[ri],desc[rj];na,nb=len(ia),len(ib)
            nxt=[0]*(nb+1)
            for i in range(na-1,-1,-1):
                row=[0]*(nb+1)
                for j in range(i+1 if ri==rj else 0,nb):
                    if ia[i]!=ib[j]:continue
                    row[j]=1+nxt[j+1]
                    k=row[j]+1
                    if k<min_attacks or (i and j and ia[i-1]==ib[j-1]):continue
                    aa,bb=a[i:i+k],b[j:j+k]; match=describe_pair(aa,bb,axis)
                    if match is None:continue
                    # Store every nonconstant magnitude window, including
                    # direct unit-scale windows, to retain complete coverage.
                    evidence+=k
                    if len(rel)>=max_pairs or evidence>max_evidence:return blocked('output_or_evidence_budget')
                    match.update(source_run=ri,response_run=rj,source_start=i,response_start=j,source_line=line,response_line=other,attack_count=k,event_disjoint=ri!=rj or i+k<=j)
                    counts[match['pitch_kind']]+=1
                    counts['piecewise_time' if len(match['time_segments'])>1 else 'uniform_time']+=1
                    if match['uniform_time_scale'] not in (None,[1,1]):counts['uniform_nonunit_time']+=1
                    if sum(t['supported_by_multiple_gaps'] for t in match['time_segments'])>=2:counts['multiple_supported_time_segments']+=1
                    if match['pitch_kind']=='mixed_pivot' and sum(p['nonzero_intervals']>=2 for p in match['pitch_segments'])>=2:counts['multiple_supported_pitch_segments']+=1
                    rel.append(match)
                nxt=row
    rel.sort(key=lambda r:(-r['attack_count'],r['source_run'],r['source_start'],r['response_run'],r['response_start']))
    return dict(scope,status='observed',relations=rel,counts=dict(counts),evidence_attacks=evidence,
                limits=['maximal unsigned interval windows; signed spans and temporal segments are independent',
                        'one-gap proportions and one-interval orientations are local observations, not thematic units',
                        'ordinal correspondence only; no insertion, deletion, tonal function or causal identity'])


def summarize_piecewise(report):
    return dict({k:v for k,v in report.items() if k!='relations'},relation_count=len(report['relations']) if report['status']=='observed' else None)
