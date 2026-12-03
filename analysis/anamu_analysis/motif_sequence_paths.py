"""Exact cell sequence paths on encoded monophonic attacks, without metric cuts."""
from bisect import bisect_left, bisect_right
from collections import defaultdict
from fractions import Fraction


def sequence_paths(runs, axis='midi_key', min_attacks=3, max_attacks=32,
                   max_gap_attacks=8, max_windows=250000, max_evidence=2000000,
                   max_link_checks=1000000):
    """Exact relative pitch and onset signatures; all selected lengths and phases.

    Adjacent paths use every compatible edge. Interrupted paths follow the
    earliest compatible disjoint occurrence within the declared attack gap;
    alternative adjacent paths remain separate. No bound on path cell count.
    Fragmentation connects repeated runs at contiguous or bounded-gap attack boundaries,
    retaining every matching proper subwindow of the last longer cell.
    """
    if axis not in ('midi_key','diatonic_index') or not 2<=min_attacks<=max_attacks or max_gap_attacks<0 or min(max_windows,max_evidence,max_link_checks)<=0:
        raise ValueError('invalid sequence bounds')
    runs=[(line,list(notes)) for line,notes in runs if notes]
    scope=dict(axis=axis,min_attacks=min_attacks,max_attacks=max_attacks,max_gap_attacks=max_gap_attacks,
               max_windows=max_windows,max_evidence=max_evidence,max_link_checks=max_link_checks,attack_count=sum(len(ns) for _,ns in runs))
    def blocked(reason):
        return dict(scope,status='blocked',reason=reason)
    ids=[n['id'] for _,ns in runs for n in ns]
    if len(set(ids))!=len(ids):
        return blocked('reused_note_identifiers')
    if any(n.get(axis) is None or n.get('midi_key') is None for _,ns in runs for n in ns):
        return blocked('missing_pitch_coordinate')
    if any(n['release_tick']<=n['onset_tick'] for _,ns in runs for n in ns) or any(a['release_tick']>b['onset_tick'] for _,ns in runs for a,b in zip(ns,ns[1:])):
        return blocked('invalid_monophonic_run')
    windows=sum(max(0,len(ns)-size+1) for _,ns in runs for size in range(min_attacks,max_attacks+1))
    scope['window_count']=windows
    if windows>max_windows:
        return blocked('window_budget')
    index=[];paths=[];links=[];evidence=0;link_checks=0
    for ri,(line,ns) in enumerate(runs):
        index.append(dict(line=line,note_ids=[n['id'] for n in ns]))
        def signature(i,k):
            p,t=ns[i][axis],ns[i]['onset_tick']
            return tuple((n[axis]-p,n['onset_tick']-t) for n in ns[i:i+k])
        def span(i,k):
            return [ns[i]['onset_tick'],ns[i+k-1]['release_tick']]
        def describe(starts,k,kind):
            nonlocal evidence
            offsets=[ns[b][axis]-ns[a][axis] for a,b in zip(starts,starts[1:])]
            gaps=[b-a-k for a,b in zip(starts,starts[1:])]
            delays=[ns[b]['onset_tick']-ns[a]['onset_tick'] for a,b in zip(starts,starts[1:])]
            evidence+=k*len(starts)+sum(gaps)
            return dict(id=len(paths),run=ri,kind=kind,starts=starts,cell_attacks=k,
                spans_ticks=[span(i,k) for i in starts],offsets=offsets,skipped_attacks=gaps,
                onset_delays_ticks=delays,intercell_silences_ticks=[ns[b]['onset_tick']-ns[a+k-1]['release_tick'] for a,b in zip(starts,starts[1:])],
                offset_per_tick=[str(Fraction(d,t)) for d,t in zip(offsets,delays)],
                duration_matches=[sum(x['release_tick']-x['onset_tick']==y['release_tick']-y['onset_tick'] for x,y in zip(ns[a:a+k],ns[b:b+k])) for a,b in zip(starts,starts[1:])],
                chromatic_offsets=[[y['midi_key']-x['midi_key'] for x,y in zip(ns[a:a+k],ns[b:b+k])] for a,b in zip(starts,starts[1:])],
                stationary=not any(offsets),reversal=any(d>0 for d in offsets) and any(d<0 for d in offsets),
                constant_nonzero_displacement=bool(offsets and offsets[0] and len(set(offsets))==1))
        begin=len(paths)
        for k in range(min_attacks,min(max_attacks,len(ns)//2)+1):
            groups=defaultdict(list)
            for i in range(len(ns)-k+1):
                sig=signature(i,k)
                if any(p for p,_ in sig):
                    groups[sig].append(i)
            for starts in groups.values():
                known=set(starts)
                for mode in ('adjacent','interrupted'):
                    edges={}
                    for i in starts:
                        if mode=='adjacent':
                            if i+k in known:
                                edges[i]=i+k
                        else:
                            j=bisect_left(starts,i+k)
                            if j<len(starts) and starts[j]-i-k<=max_gap_attacks:
                                edges[i]=starts[j]
                    incoming=set(edges.values())
                    for i in edges:
                        if i in incoming:
                            continue
                        chain=[i]
                        while chain[-1] in edges:
                            chain.append(edges[chain[-1]])
                        if mode=='interrupted' and (len(chain)<3 or all(b-a==k for a,b in zip(chain,chain[1:]))):
                            continue
                        paths.append(describe(chain,k,mode))
                        if evidence>max_evidence:
                            return blocked('evidence_budget')
        # All alternatives at nearby attack boundaries, not an inferred phrase cut.
        targets=defaultdict(list)
        for p in paths[begin:]:
            if p['kind']=='adjacent':
                targets[p['starts'][0]].append(p)
        for p in paths[begin:]:
            if p['kind']!='adjacent':
                continue
            a,k=p['starts'][-1],p['cell_attacks']
            for q in (q for i in range(a+k,a+k+max_gap_attacks+1) for q in targets.get(i,())):
                b,n=q['starts'][0],q['cell_attacks']
                if n>=k:
                    continue
                for offset in range(k-n+1):
                    link_checks+=1
                    if link_checks>max_link_checks:
                        return blocked('fragmentation_check_budget')
                    if signature(a+offset,n)!=signature(b,n):
                        continue
                    evidence+=n
                    if evidence>max_evidence:
                        return blocked('evidence_budget')
                    links.append(dict(source=p['id'],target=q['id'],source_subwindow=[a+offset,a+offset+n],
                                      target_subwindow=[b,b+n],skipped_attacks=b-a-k,boundary='prefix' if offset==0 else 'suffix' if offset+n==k else 'internal',
                                      displacement=ns[b][axis]-ns[a+offset][axis]))
    # The graph is acyclic because the target begins after the last source cell.
    depth={p['id']:0 for p in paths};parent={}
    outgoing=defaultdict(list)
    for link in links:
        outgoing[link['source']].append(link['target'])
    for p in sorted(paths,key=lambda p:(p['run'],p['starts'][0],p['id'])):
        for q in outgoing[p['id']]:
            if depth[p['id']]+1>depth[q]:
                depth[q]=depth[p['id']]+1;parent[q]=p['id']
    witness=[]
    if links:
        p=max(depth,key=depth.get);witness=[p]
        while p in parent:
            p=parent[p];witness.append(p)
        witness.reverse()
    return dict(scope,status='observed',runs=index,paths=paths,fragmentation_links=links,
                max_fragmentation_steps=max(depth.values(),default=0),fragmentation_witness=witness,evidence_attacks=evidence,fragmentation_checks=link_checks,
                limits=['exact onset offsets and direct pitch translations only; no perceptual segmentation',
                        'interrupted paths use nearest nonoverlapping occurrence, not all possible skips',
                        'fragmentation is a proper subwindow relation between repeated runs, not a causal or formal conclusion',
                        'harmonic sequence, modulation and tonal function not established'])


def summarize_sequences(report):
    return dict({k:v for k,v in report.items() if k not in ('runs','paths','fragmentation_links','support_by_tick')},
                path_count=len(report['paths']) if report['status']=='observed' else None,
                fragmentation_link_count=len(report['fragmentation_links']) if report['status']=='observed' else None)


def sequence_context(runs, frames, axes=('midi_key',), **bounds):
    """Shared analysis/realization evaluation; attach literal vertical evidence.

    The same support frame may serve several candidate paths. It does not
    establish a harmonic sequence, cadence or modulation. Two-attack cells
    are permitted here but are weak identity evidence.
    """
    runs=list(runs)
    frames=sorted(frames,key=lambda f:f['span'][0])
    dates=[f['span'][0] for f in frames]
    bounds.setdefault('min_attacks',2)
    for axis in axes:
        report=sequence_paths(runs,axis,**bounds)
        if report['status']=='observed':
            ticks=sorted({span[0] for p in report['paths'] for span in p['spans_ticks']})
            support={}
            for tick in ticks:
                i=bisect_right(dates,tick)-1
                frame=frames[i] if i>=0 and tick<frames[i]['span'][1] else None
                support[str(tick)]=dict(span_ticks=frame['span'],keys=frame['keys'],note_ids=frame['ids']) if frame else None
            report['support_by_tick']=support
            report['support_tick_count']=len(support)
        yield report
