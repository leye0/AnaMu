"""Reference-driven rewrites with independent date and ordinal evidence.

The date map is fixed within one hypothesis. Multiple pitch offsets are
allowed on separate, supported stretches. No edit history or identity is inferred.
"""
from bisect import bisect_left, bisect_right
from collections import Counter, defaultdict
from fractions import Fraction
from math import comb
from .motif_rewrite_index import OriginIndex, OriginBudgetExceeded


def _rat(x):
    return [x.numerator, x.denominator]


def _gap(a, b, left, right):
    """Compact DAG of all minimum unit-cost paths between fixed anchors.

    Every residual pair costs one (possible rewrite), every unmatched attack
    costs one. A path is not a declaration of the actual edit history.
    """
    i,j=left; k,l=right
    x=list(range(i+1,k)); y=list(range(j+1,l))
    if not x and not y:return None
    n,m=len(x),len(y)
    return dict(reference_offsets=x,response_offsets=y,minimum_unit_cost=max(n,m),
                optimal_path_count=str(comb(max(n,m),min(n,m))),
                path_dag=dict(start=[0,0],end=[n,m],rules=[
                    'pair if both residual lengths are positive',
                    'omit if remaining reference length exceeds remaining response length',
                    'insert if remaining response length exceeds remaining reference length']),
                date_basis_independent=True)


def _describe(a,b,axis,sign,scale,origin,anchors,segments,grid,frames,frame_starts):
    """Record exact joint anchors and the independent date-grid residuals."""
    p=lambda n:n[axis]
    anchors=sorted(anchors); aset=set(anchors)
    ia={i for i,j in grid}; jb={j for i,j in grid}
    chromatic=b[anchors[0][1]]['midi_key']-sign*a[anchors[0][0]]['midi_key']
    gaps=[g for x,y in zip([(-1,-1),*anchors],[*anchors,(len(a),len(b))]) if (g:=_gap(a,b,x,y)) is not None]
    def frame(n):
        tick=n['onset_tick']; i=bisect_right(frame_starts,tick)-1
        return i if i>=0 and frames[i]['span'][0]<=tick<frames[i]['span'][1] else None
    def pair(i,j):
        x,y=a[i],b[j]
        return dict(reference_offset=i,response_offset=j,reference_id=x['id'],response_id=y['id'],
                    axis_offset=p(y)-sign*p(x),chromatic_offset=y['midi_key']-sign*x['midi_key'],
                    chromatic_residual_from_first_anchor=y['midi_key']-sign*x['midi_key']-chromatic,
                    gate_ratio=_rat(Fraction(y['release_tick']-y['onset_tick'],x['release_tick']-x['onset_tick'])),
                    gate_matches_scale=y['release_tick']-y['onset_tick']==scale*(x['release_tick']-x['onset_tick']),
                    frame_indices=[frame(x),frame(y)])
    return dict(pitch_sign=sign,time_scale=_rat(scale),response_origin_tick=_rat(origin),
                pitch_segments=segments,pitch_jointure_count=sum(x['axis_offset']!=y['axis_offset'] for x,y in zip(segments,segments[1:])),
                anchor_count=len(anchors),anchors=[pair(i,j) for i,j in anchors],
                same_date_nonanchor_pairs=[pair(i,j) for i,j in grid if (i,j) not in aset],
                omitted_reference_offsets=[i for i in range(len(a)) if i not in ia],
                added_response_offsets=[j for j in range(len(b)) if j not in jb],
                date_grid_edit_count=len(grid)-len(anchors)+len(a)-len(grid)+len(b)-len(grid),
                ordinal_minimum_unit_cost=sum(g['minimum_unit_cost'] for g in gaps),ordinal_gap_dags=gaps,
                reference_note_ids=[n['id'] for n in a],response_note_ids=[n['id'] for n in b],
                reference_span_ticks=[a[0]['onset_tick'],a[-1]['release_tick']],
                response_span_ticks=[b[0]['onset_tick'],b[-1]['release_tick']])


def scan_reference_rewrites(references,runs,axis='midi_key',scales=((1,1),(1,2),(2,1)),
                            minimum=5,coverage=(1,2),minimum_segment=3,frames=(),
                            max_maps=200000,max_checks=4000000,max_relations=10000,max_evidence=1000000,
                            max_cache_items=100000,max_dense_bits=262144):
    """All origins from reference/response date pairs at the supplied scales.

    All exact date-grid matches support a global signed pitch offset or a
    maximal run of the same offset. No forced first/last anchor. All admissible
    response subwindows between the outer anchors and the nominal date window
    are retained; the longest is materialized, not preferred musically.
    """
    if axis not in ('midi_key','diatonic_index') or minimum<3 or minimum_segment<2:raise ValueError('invalid axis or anchor minimum')
    coverage=Fraction(*coverage);scales=sorted(set(Fraction(*s) for s in scales))
    if not 0<coverage<=1 or not scales or min(scales)<=0 or min(max_maps,max_checks,max_relations,max_evidence)<=0:raise ValueError('invalid scope')
    references=[(r['id'],list(r['notes'])) for r in references];runs=[(l,list(ns)) for l,ns in runs if ns]
    scope=dict(axis=axis,minimum=minimum,coverage=_rat(coverage),minimum_segment=minimum_segment,scales=[_rat(s) for s in scales],reference_count=len(references),run_count=len(runs),max_maps=max_maps,max_checks=max_checks,max_relations=max_relations,max_evidence=max_evidence)
    origin_index=OriginIndex(max_cache_items,max_dense_bits)
    scope.update(origin_search='exact_date_vote',max_cache_items=max_cache_items,max_dense_bits=max_dense_bits)
    def index_stats():return dict(origin_index.stats,cache_items=origin_index.cache_items)
    def blocked(reason):return dict(scope,status='blocked',reason=reason,map_count=maps,work_checks=checks,evidence_count=evidence,origin_index=index_stats(),relations=rows)
    maps=checks=evidence=0;rows=[]
    def valid(ns):
        return all(axis in n and 'midi_key' in n and n['release_tick']>n['onset_tick'] for n in ns) and all(x['release_tick']<=y['onset_tick'] for x,y in zip(ns,ns[1:])) and len({n['id'] for n in ns})==len(ns)
    if any(not valid(ns) for _,ns in references+runs):return blocked('invalid_monophonic_coordinates')
    ids=[n['id'] for _,ns in runs for n in ns]
    if len(ids)!=len(set(ids)) or len({r for r,_ in references})!=len(references):return blocked('reused_identifiers')
    frames=sorted(frames,key=lambda f:f['span'][0]); frame_starts=[f['span'][0] for f in frames]
    for refid,a in references:
        if len(a)<minimum or len({n[axis] for n in a})<2:continue
        a_ids={n['id'] for n in a};dt=[n['onset_tick']-a[0]['onset_tick'] for n in a]
        required=max(minimum,(len(a)*coverage.numerator+coverage.denominator-1)//coverage.denominator)
        for run_index,(line,ns) in enumerate(runs):
            if len(ns)<minimum:continue
            ticks=[n['onset_tick'] for n in ns];by_tick={t:j for j,t in enumerate(ticks)}
            checks+=len(ns)
            if checks>max_checks:return blocked('run_index_budget')
            shared=[j for j,n in enumerate(ns) if n['id'] in a_ids]
            for scale in scales:
                p,q=scale.numerator,scale.denominator
                try:
                    origins,work=origin_index.candidates(dt,ticks,p,q,required,max_checks-checks)
                except OriginBudgetExceeded:
                    return blocked('origin_generation_budget')
                checks+=work
                for o in origins:
                    maps+=1;checks+=len(a)
                    if maps>max_maps or checks>max_checks:return blocked('map_or_grid_budget')
                    lo=bisect_left(ticks,-(-o//q));hi=bisect_right(ticks,(o+p*dt[-1])//q)
                    if hi-lo<minimum:continue
                    grid=[(i,by_tick[z//q]) for i,d in enumerate(dt) if (z:=o+p*d)%q==0 and z//q in by_tick]
                    if len(grid)<minimum or len(grid)<coverage*len(a):continue
                    for sign in (1,-1):
                        groups=defaultdict(list);stretches=[]
                        for i,j in grid:
                            c=ns[j][axis]-sign*a[i][axis];groups[c].append((i,j))
                            if stretches and stretches[-1][0]==c:stretches[-1][1].append((i,j))
                            else:stretches.append((c,[(i,j)]))
                        def segment(c,pairs):return dict(axis_offset=c,reference_offsets=[pairs[0][0],pairs[-1][0]+1],response_offsets=[pairs[0][1],pairs[-1][1]+1],anchor_offsets=[list(z) for z in pairs])
                        candidates=[('global_affine',v,[segment(c,v)]) for c,v in groups.items() if len(v)>=required]
                        strong=[(c,v) for c,v in stretches if len(v)>=minimum_segment and len({a[i][axis] for i,j in v})>=2]
                        if len(strong)>=2 and len({c for c,v in strong})>=2:
                            candidates.append(('piecewise_pitch_offsets',[z for c,v in strong for z in v],[segment(c,v) for c,v in strong]))
                        for kind,anchors,segments in candidates:
                            if len(anchors)<minimum or len(anchors)<coverage*len(a) or len({a[i][axis] for i,j in anchors})<2:continue
                            j0=anchors[0][1];j1=anchors[-1][1]
                            # A shared event inside the anchor core excludes every boundary.
                            # Outside it, only the nearest shared event on each side matters.
                            k=bisect_left(shared,j0)
                            if k<len(shared) and shared[k]<=j1:continue
                            width=len(anchors)*coverage.denominator//coverage.numerator
                            left_min=max(lo,j1+1-width,shared[k-1]+1 if k else lo)
                            right_max=min(hi,shared[k] if k<len(shared) else hi)
                            choices=[]
                            for left in range(left_min,j0+1):
                                end=min(right_max,left+width)
                                checks+=1+max(0,end-j1)
                                if checks>max_checks:return blocked('boundary_budget')
                                choices.extend([left,right] for right in range(j1+1,end+1))
                            if not choices:continue
                            left,right=min(choices,key=lambda z:(-(z[1]-z[0]),z[0],z[1]))
                            if kind=='global_affine' and len(anchors)==len(a)==right-left:continue
                            g=[(i,j-left) for i,j in grid if left<=j<right]
                            local=[(i,j-left) for i,j in anchors]
                            segs=[dict(s,response_offsets=[v-left for v in s['response_offsets']],anchor_offsets=[[i,j-left] for i,j in s['anchor_offsets']]) for s in segments]
                            evidence+=len(a)+right-left+len(choices)*2+len(local)+len(g)
                            if len(rows)>=max_relations or evidence>max_evidence:return blocked('relation_or_evidence_budget')
                            detail=_describe(a,ns[left:right],axis,sign,scale,Fraction(o,q),local,segs,g,frames,frame_starts)
                            rows.append(dict(reference_id=refid,response_line=line,response_run_index=run_index,kind=kind,
                                             nominal_response_attack_offsets=[lo,hi],materialized_response_offsets=[left,right],
                                             admissible_response_offsets=choices,**detail))
    return dict(scope,status='observed',map_count=maps,work_checks=checks,origin_index=index_stats(),evidence_count=evidence,relations=rows,
                relation_counts=dict(Counter(r['kind'] for r in rows)),limits=['fixed supplied scales, explicit reference spans and monophonic runs; no inferred edit history','all boundaries within nominal first-to-last attack dates, not a perceptual segmentation','piecewise pitch offsets share a time map; no inference of harmonic function'])


def family_rewrite_scan(report,runs,frames=(),minimum_reference_attacks=8,max_references=None,
                        reference_slice=None,scanner=scan_reference_rewrites,**kwargs):
    """All eligible closed-family members, or an explicit half-open member range.

    The ordered range addresses the list of eligible members in report order.
    A bounded result is complete only for that range, never the whole corpus.
    """
    if not report.get('families'):return dict(status='blocked',reason='strict_families_blocked',axis=report.get('axis'))
    runs=list(runs);by_id={n['id']:n for _,ns in runs for n in ns}
    families=[f for f in report['families'] if f['closed_within_search_bounds'] and f['attack_count']>=minimum_reference_attacks]
    members=[(f['family_index'],i,m) for f in families for i,m in enumerate(f['occurrences'])]
    count=len(members)
    if reference_slice is not None and (not isinstance(reference_slice,(list,tuple)) or len(reference_slice)!=2):
        return dict(status='blocked',reason='invalid_reference_slice',axis=report['axis'],eligible_reference_count=count)
    start,stop=(0,count) if reference_slice is None else reference_slice
    if not isinstance(start,int) or not isinstance(stop,int) or not 0<=start<=stop<=count:
        return dict(status='blocked',reason='invalid_reference_slice',axis=report['axis'],eligible_reference_count=count)
    scope=dict(eligible_reference_count=count,eligible_family_count=len(families),reference_slice=[start,stop],
               whole_reference_scope=start==0 and stop==count,max_references=max_references)
    if max_references is not None and stop-start>max_references:
        return dict(scope,status='blocked',reason='reference_scope_budget',axis=report['axis'],reference_count=stop-start)
    refs=[dict(id=f"family:{fid}:{i}",notes=[by_id[u] for u in m['note_ids']]) for fid,i,m in members[start:stop]]
    result=scanner(refs,runs,report['axis'],frames=frames,**kwargs)
    return dict(result,**scope,reference_scope_complete=result['status']=='observed' and start==0 and stop==count)


def explicit_rewrite_scan(specifications,runs,axis='midi_key',frames=(),scanner=scan_reference_rewrites,**kwargs):
    """Resolve caller-proposed reference bounds by exact contiguous note IDs."""
    runs=list(runs);specifications=list(specifications)
    refs=[];index={}
    for ri,(_,ns) in enumerate(runs):
        for i,n in enumerate(ns):
            if n['id'] in index:return dict(status='blocked',reason='reused_identifiers',axis=axis)
            index[n['id']]=(ri,i)
    for spec in specifications:
        ids=spec.get('note_ids',[])
        if not ids or ids[0] not in index or 'id' not in spec:
            return dict(status='blocked',reason='unresolved_reference_boundary',axis=axis)
        ri,i=index[ids[0]];ns=runs[ri][1][i:i+len(ids)]
        if [n['id'] for n in ns]!=ids:return dict(status='blocked',reason='noncontiguous_reference_boundary',axis=axis)
        refs.append(dict(id=spec['id'],notes=ns))
    return scanner(refs,runs,axis,frames=frames,**kwargs)


def summarize_rewrites(report):
    return dict({k:v for k,v in report.items() if k!='relations'},relation_count=len(report['relations']) if isinstance(report.get('relations'),list) else None)
