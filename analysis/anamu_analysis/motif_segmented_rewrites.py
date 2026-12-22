"""Exact chains of supported affine blocks with unresolved jointures."""
from collections import defaultdict, Counter
from fractions import Fraction
from bisect import bisect_left, bisect_right
from math import comb


def rat(value):
    return [value.numerator,value.denominator]


class _Budget(Exception):
    pass


def segmented_rewrites(references,runs,axis='midi_key',scales=((1,2),(1,1),(2,1)),
                       min_block=3,coverage=(1,2),max_blocks=3,frames=(),
                       max_work=5000000,max_blocks_total=50000,max_relations=10000,
                       max_evidence=1000000):
    """Enumerate all ordered chains of supported blocks within declared bounds.

    A block contains a contiguous sublist of all joint matches for one affine
    map; unmatched attacks inside its extent remain visible. Adjacent blocks
    may share one anchor or leave a jointure with no inferred time map.
    """
    scales=sorted({Fraction(*s) for s in scales}); coverage=Fraction(*coverage)
    if axis not in ('midi_key','diatonic_index') or min_block<3 or max_blocks<2 or not scales or min(scales)<=0 or not 0<coverage<=1 or min(max_work,max_blocks_total,max_relations,max_evidence)<=0:
        raise ValueError('invalid segmented rewrite scope')
    references=[(r['id'],list(r['notes'])) for r in references]
    runs=[(line,list(ns)) for line,ns in runs if ns]
    scope=dict(successor_search='ordered_start_index',axis=axis,scales=[rat(s) for s in scales],min_block=min_block,coverage=rat(coverage),max_blocks=max_blocks,
               reference_count=len(references),run_count=len(runs),max_work=max_work,max_blocks_total=max_blocks_total,max_relations=max_relations,max_evidence=max_evidence)
    work=blocks_total=evidence=0; rows=[]
    def charge(n=1):
        nonlocal work
        work+=n
        if work>max_work:raise _Budget('work_budget')
    def blocked(reason):return dict(scope,status='blocked',reason=reason,work=work,block_count=blocks_total,evidence_count=evidence,relations=rows)
    def valid(ns):
        return all(isinstance(n.get(axis),int) and isinstance(n.get('midi_key'),int) and isinstance(n.get('onset_tick'),int) and isinstance(n.get('release_tick'),int) and n['release_tick']>n['onset_tick'] for n in ns) and all(x['release_tick']<=y['onset_tick'] for x,y in zip(ns,ns[1:])) and len({n['id'] for n in ns})==len(ns)
    if any(not valid(ns) for _,ns in references+runs):return blocked('invalid_monophonic_coordinates')
    ids=[n['id'] for _,ns in runs for n in ns]
    if len(ids)!=len(set(ids)) or len({r for r,_ in references})!=len(references):return blocked('reused_identifiers')
    frames=sorted(frames,key=lambda f:f['span'][0]); starts=[f['span'][0] for f in frames]
    def frame(t):
        i=bisect_right(starts,t)-1
        return i if i>=0 and t<frames[i]['span'][1] else None
    try:
        for refid,a in references:
            if len(a)<2*min_block-1:continue
            required=(len(a)*coverage.numerator+coverage.denominator-1)//coverage.denominator
            a_ids={n['id'] for n in a}; origin=a[0]['onset_tick']; dt=[n['onset_tick']-origin for n in a]
            for ri,(line,b) in enumerate(runs):
                if len(b)<2*min_block-1:continue
                shared=[0]
                for n in b:shared.append(shared[-1]+int(n['id'] in a_ids))
                by_tick={n['onset_tick']:j for j,n in enumerate(b)}
                for sign in (1,-1):
                    blocks=[]
                    for scale in scales:
                        p,q=scale.numerator,scale.denominator
                        charge(len(a)*len(b)); groups=defaultdict(list)
                        for i,x in enumerate(a):
                            for j,y in enumerate(b):
                                if y['id'] in a_ids:continue
                                groups[(q*y['onset_tick']-p*dt[i],y[axis]-sign*x[axis])].append((i,j))
                        for (o,c),pairs in groups.items():
                            if len(pairs)<min_block:continue
                            for start in range(len(pairs)-min_block+1):
                                for end in range(start+min_block,len(pairs)+1):
                                    charge(end-start)
                                    anchors=pairs[start:end]; i0,j0=anchors[0]; i1,j1=anchors[-1]
                                    if shared[j1+1]!=shared[j0] or len({a[i][axis] for i,j in anchors})<2:continue
                                    blocks_total+=1
                                    if blocks_total>max_blocks_total:raise _Budget('block_budget')
                                    blocks.append((scale,o,c,tuple(anchors)))
                    blocks.sort(key=lambda z:(z[3][0],z[3][-1],z[0],z[1],z[2]))
                    # Index compatible successor starts rather than scanning the
                    # entire suffix of blocks at each recursion. Both coordinates
                    # must increase strictly, except for one shared endpoint.
                    by_start=defaultdict(list)
                    for z in blocks:by_start[z[3][0][0]].append(z)
                    start_offsets=sorted(by_start)
                    response_starts={i:[z[3][0][1] for z in zs] for i,zs in by_start.items()}
                    def describe(path,anchors):
                        nonlocal evidence
                        i0,j0=anchors[0];i1,j1=anchors[-1]
                        charge(len(anchors))
                        if len(anchors)<required or len(anchors)<coverage*(j1-j0+1) or shared[j1+1]!=shared[j0]:return
                        if len({z[0] for z in path})<2:return
                        blocks_out=[]; mapped_a=set(); mapped_b=set(); omitted=set(); added=set(); substitutions=set(); support=defaultdict(list)
                        for scale,o,c,ps in path:
                            p,q=scale.numerator,scale.denominator; x0,y0=ps[0];x1,y1=ps[-1]
                            charge(x1-x0+y1-y0+2)
                            ra=set(range(x0,x1+1)); rb=set(range(y0,y1+1)); mapped_a|=ra; mapped_b|=rb
                            grid=[]
                            for i in range(x0,x1+1):
                                z=o+p*dt[i];j=by_tick.get(z//q) if z%q==0 else None
                                if j is not None and y0<=j<=y1:grid.append((i,j))
                            om=ra-{i for i,j in grid};ad=rb-{j for i,j in grid};sub=set(grid)-set(ps)
                            omitted|=om;added|=ad;substitutions|=sub
                            for i,j in ps:support[i,j].append(len(blocks_out))
                            blocks_out.append(dict(scale=rat(scale),response_origin_tick=rat(Fraction(o,q)),axis_offset=c,
                                reference_offsets=[x0,x1+1],response_offsets=[y0-j0,y1-j0+1],anchors=[[i,j-j0] for i,j in ps],
                                date_grid=[[i,j-j0] for i,j in grid],omitted_reference_offsets=sorted(om),added_response_offsets=sorted(j-j0 for j in ad),
                                substitutions=[dict(reference_offset=i,response_offset=j-j0,axis_residual=b[j][axis]-sign*a[i][axis]-c) for i,j in sorted(sub)]))
                        joint_a=set(range(i0,i1+1))-mapped_a;joint_b=set(range(j0,j1+1))-mapped_b
                        if not (omitted or added or substitutions or joint_a or joint_b):return
                        pairs=[]
                        for i,j in anchors:
                            x,y=a[i],b[j]; gate=Fraction(y['release_tick']-y['onset_tick'],x['release_tick']-x['onset_tick'])
                            pairs.append(dict(reference_offset=i,response_offset=j-j0,reference_id=x['id'],response_id=y['id'],
                                chromatic_offset=y['midi_key']-sign*x['midi_key'],gate_ratio=rat(gate),block_indices=support[i,j],
                                matching_gate_scales=[k for k in support[i,j] if gate==path[k][0]],frame_indices=[frame(x['onset_tick']),frame(y['onset_tick'])]))
                        gaps=[]
                        for (i,j),(k,l) in zip(anchors,anchors[1:]):
                            n,m=k-i-1,l-j-1
                            if n or m:gaps.append(dict(reference_offsets=list(range(i+1,k)),response_offsets=list(range(j-j0+1,l-j0)),minimum_unit_cost=max(n,m),optimal_path_count=str(comb(max(n,m),min(n,m)))))
                        jointures=[]
                        for k,(left,right) in enumerate(zip(path,path[1:])):
                            i,j=left[3][-1];x,y=right[3][0]
                            da=a[x]['onset_tick']-a[i]['onset_tick'];db=b[y]['onset_tick']-b[j]['onset_tick']
                            jointures.append(dict(left_block=k,right_block=k+1,shared_anchor=(i,j)==(x,y),
                                reference_offsets=[i,x],response_offsets=[j-j0,y-j0],
                                boundary_gap_ticks=[da,db],observed_gap_ratio=rat(Fraction(db,da)) if da else None,
                                time_map_between_blocks='not_inferred' if da else 'shared_anchor',
                                frame_indices=[frame(a[i]['onset_tick']),frame(b[j]['onset_tick']),frame(a[x]['onset_tick']),frame(b[y]['onset_tick'])]))
                        evidence+=len(a)+j1-j0+1+sum(len(z[3]) for z in path)+len(pairs)+len(gaps)+len(jointures)
                        if len(rows)>=max_relations or evidence>max_evidence:raise _Budget('relation_or_evidence_budget')
                        rows.append(dict(reference_id=refid,response_line=line,response_run_index=ri,pitch_sign=sign,anchor_count=len(anchors),anchors=pairs,blocks=blocks_out,jointures=jointures,
                            reference_note_ids=[n['id'] for n in a],response_note_ids=[n['id'] for n in b[j0:j1+1]],response_run_offsets=[j0,j1+1],
                            reference_span_ticks=[a[0]['onset_tick'],a[-1]['release_tick']],reference_core_offsets=[i0,i1+1],response_span_ticks=[b[j0]['onset_tick'],b[j1]['release_tick']],
                            unresolved_reference_boundaries=[list(range(i0)),list(range(i1+1,len(a)))],
                            unresolved_jointure_reference_offsets=sorted(joint_a),unresolved_jointure_response_offsets=sorted(j-j0 for j in joint_b),
                            omitted_reference_offsets=sorted(omitted),added_response_offsets=sorted(j-j0 for j in added),
                            substitution_count=len(substitutions),ordinal_gap_counts=gaps,ordinal_minimum_unit_cost=sum(g['minimum_unit_cost'] for g in gaps)))
                    def visit(path,anchors):
                        # The bound uses only still available attack positions.
                        # It cannot exclude any chain satisfying the reference
                        # coverage, irrespective of later scales or offsets.
                        last=path[-1];i,j=anchors[-1]
                        # A response satisfying coverage can never span more
                        # than the maximum possible final anchor count divided
                        # by coverage. This cuts distant successors exactly.
                        max_final_anchors=len(anchors)+len(a)-i-1
                        max_end=anchors[0][1]+max_final_anchors*coverage.denominator//coverage.numerator-1
                        if j>max_end:return
                        remaining=min(len(a)-i-1,len(b)-j-1,max_end-j)
                        if len(anchors)+remaining<required:return
                        distinct_scales={z[0] for z in path}
                        if len(path)>=2 and len(distinct_scales)>=2:
                            describe(path,anchors)
                        if len(path)==max_blocks or remaining==0:return
                        final_step=len(path)+1==max_blocks
                        for xi in range(bisect_left(start_offsets,i),len(start_offsets)):
                            charge()
                            x=start_offsets[xi]; zs=by_start[x]; ys=response_starts[x]
                            # A shared endpoint requires both offsets to agree.
                            # Otherwise both starts must be strictly later.
                            if x==i:
                                lo=bisect_left(ys,j);hi=bisect_right(ys,j)
                            else:
                                lo=bisect_right(ys,j);hi=bisect_right(ys,max_end)
                            for k in range(lo,hi):
                                charge();z=zs[k]
                                if z[:3]==last[:3]:continue
                                if final_step and len(distinct_scales)==1 and z[0] in distinct_scales:continue
                                if shared[z[3][-1][1]+1]!=shared[anchors[0][1]]:continue
                                appended=z[3][int(x==i):]
                                end_i,end_j=z[3][-1]
                                if end_j>max_end:continue
                                if len(anchors)+len(appended)+min(len(a)-end_i-1,len(b)-end_j-1,max_end-end_j)<required:continue
                                visit(path+[z],anchors+appended)
                    for z in blocks:visit([z],z[3])
    except _Budget as exc:return blocked(str(exc))
    return dict(scope,status='observed',work=work,block_count=blocks_total,evidence_count=evidence,relations=rows,
                relation_counts=dict(Counter(str(len(r['blocks'])) for r in rows)),limits=['positive supplied rational scales; fixed pitch sign, independent offsets; all chains up to max_blocks','at least two distinct scales and residual material inside the core; outer reference material and jointures unresolved','no interpolated time map across unsupported jointures, no thematic identity or causal edit history'])


def summarize_segmented(report):
    return dict({k:v for k,v in report.items() if k!='relations'},relation_count=len(report['relations']) if isinstance(report.get('relations'),list) else None)
