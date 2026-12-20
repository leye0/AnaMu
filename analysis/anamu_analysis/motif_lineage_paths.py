"""Multi-hop composition on persistent anchors; chronology is separate evidence."""
from bisect import bisect_right
from collections import Counter, defaultdict
from .motif_transformation_graph import _affine, _compose, _describe


def vertical_support_lookup(frames):
    """Deduplicate literal active sonorities by attack date, not proof count."""
    frame_list=sorted(frames or (),key=lambda f:f['span'][0]); dates=[f['span'][0] for f in frame_list]
    support={}
    def at(tick):
        key=str(tick)
        if key not in support:
            i=bisect_right(dates,tick)-1
            f=frame_list[i] if i>=0 and tick<frame_list[i]['span'][1] else None
            support[key]=dict(span_ticks=f['span'],keys=f['keys'],note_ids=f['ids']) if f else None
        return key
    return support,at


def chronological_lineage_witness(ids, anchors, ordered, by_id, axis, support_at=None):
    """Earliest-ending nonoverlapping witnesses, verified on every actual hop."""
    selected=[];end=None
    for fid in ids:
        match=next(((i,o) for i,o in ordered[fid] if end is None or o['span_ticks'][0]>=end),None)
        if match is None:
            return None
        selected.append(match);end=match[1]['span_ticks'][1]
    seqs=[[by_id[u] for u in o['note_ids']] for _,o in selected]
    steps=[];total=None
    for col,(a,b) in enumerate(zip(seqs,seqs[1:])):
        pairs=[(row[col],row[col+1]) for row in anchors]
        p=_affine(a,b,pairs,axis)
        if p is None:
            raise ValueError('actual hop is not affine')
        total=p if total is None else _compose(total,p)
        sign,_,scale,_=p
        offsets=[b[j]['midi_key']-sign*a[i]['midi_key'] for i,j in pairs]
        steps.append(dict(transform=_describe(p),chromatic_offsets=offsets,
                          duration_matches=[b[j]['release_tick']-b[j]['onset_tick']==scale*(a[i]['release_tick']-a[i]['onset_tick']) for i,j in pairs]))
    direct=_affine(seqs[0],seqs[-1],[(row[0],row[-1]) for row in anchors],axis)
    if direct is None or direct!=total:
        raise ValueError('actual terminal composition disagrees')
    return dict(families=list(ids),member_indices=[i for i,o in selected],
                lines=[o['line'] for i,o in selected],span_ticks=[o['span_ticks'] for i,o in selected],
                anchor_note_ids=[[seqs[col][row[col]]['id'] for row in anchors] for col in range(len(ids))],
                anchor_support_ticks=[[support_at(seqs[col][row[col]]['onset_tick']) for row in anchors] for col in range(len(ids))] if support_at is not None else None,
                hop_evidence=steps,composed_transform=_describe(direct))


def lineage_paths(families, edges, runs, axis, frames=None, min_anchors=4,
                  max_hops=5, max_checks=200000, max_paths=10000,
                  max_evidence=1000000):
    """Enumerate simple paths of 3+ hops on normalized family edges.

    None for max_hops means no hop ceiling other than distinct families and
    budgets. A failed endpoint coverage test does not prune extensions: a
    later endpoint can be smaller. Lost anchors can never be reacquired.
    Reversal-equivalent paths are stored once, not distinct anchor mappings.
    """
    if min_anchors<3 or (max_hops is not None and max_hops<3) or min(max_checks,max_paths,max_evidence)<=0:
        raise ValueError('invalid lineage bounds')
    scope=dict(axis=axis,min_anchors=min_anchors,max_hops=max_hops,max_checks=max_checks,
               max_paths=max_paths,max_evidence=max_evidence,edge_count=len(edges))
    by_id={n['id']:n for _,ns in runs for n in ns}
    fam={f['family_index']:f for f in families}
    reps={i:[by_id[u] for u in f['occurrences'][0]['note_ids']] for i,f in fam.items()}
    adjacency=defaultdict(list)
    for edge in edges:
        a,b=edge['families']; eid=edge['edge_index']; pairs=tuple(map(tuple,edge['anchor_offsets']))
        for x,y,mapping in ((a,b,pairs),(b,a,tuple((j,i) for i,j in pairs))):
            params=_affine(reps[x],reps[y],mapping,axis)
            if params is None:
                raise ValueError('normalized edge is not affine')
            adjacency[x].append((y,eid,dict(mapping),params))
    ordered={i:sorted(enumerate(fam[i]['occurrences']),key=lambda x:(x[1]['span_ticks'][1],x[1]['span_ticks'][0],x[0])) for i in adjacency}
    support,at=vertical_support_lookup(frames)
    paths=[]; checks=0; evidence=0; rejected=Counter()
    def blocked(reason):
        return dict(scope,status='blocked',reason=reason,path_checks=checks,evidence_items=evidence)
    def witness(ids, anchors):
        return chronological_lineage_witness(ids,anchors,ordered,by_id,axis,at if frames is not None else None)
    for root in sorted(adjacency):
        # Stack of prefixes; anchor tuples preserve all intermediate positions.
        stack=[((root,),(),tuple((i,) for i in range(len(reps[root]))),None)]
        while stack:
            ids,eids,anchors,total=stack.pop()
            if max_hops is not None and len(eids)>=max_hops:
                continue
            for nxt,eid,mapping,params in adjacency[ids[-1]]:
                checks+=1
                if checks>max_checks:
                    return blocked('path_check_budget')
                if nxt in ids:
                    rejected['repeated_family']+=1;continue
                rows=tuple(row+(mapping[row[-1]],) for row in anchors if row[-1] in mapping)
                if len(rows)<min_anchors or len({reps[root][row[0]][axis] for row in rows})<2:
                    rejected['persistent_core_too_small_or_constant']+=1;continue
                composed=params if total is None else _compose(total,params)
                direct=_affine(reps[root],reps[nxt],[(row[0],row[-1]) for row in rows],axis)
                if direct is None or direct!=composed:
                    raise ValueError('normalized terminal composition disagrees')
                new_ids=ids+(nxt,);new_eids=eids+(eid,)
                stack.append((new_ids,new_eids,rows,composed))
                if len(new_eids)<3 or root>nxt:
                    continue
                required=max(min_anchors,(max(len(reps[root]),len(reps[nxt]))+1)//2)
                if len(rows)<required:
                    rejected['endpoint_coverage_insufficient']+=1;continue
                evidence+=len(rows)*len(new_ids)
                if len(paths)>=max_paths or evidence>max_evidence:
                    return blocked('path_or_evidence_budget')
                witnesses=[w for w in (witness(new_ids,rows),witness(new_ids[::-1],tuple(row[::-1] for row in rows))) if w is not None]
                evidence+=sum(len(rows)*len(new_ids) for _ in witnesses)
                if evidence>max_evidence:
                    return blocked('evidence_budget')
                paths.append(dict(families=list(new_ids),edge_indices=list(new_eids),
                    surviving_anchor_offsets=[list(row) for row in rows],anchor_count=len(rows),required_anchor_count=required,
                    composed_transform=_describe(direct),chronological_witnesses=witnesses))
    paths.sort(key=lambda p:(len(p['edge_indices']),p['families'],p['edge_indices']))
    return dict(scope,status='observed',paths=paths,path_checks=checks,evidence_items=evidence,
                path_counts_by_hops=dict(Counter(len(p['edge_indices']) for p in paths)),
                paths_with_chronological_witness=sum(bool(p['chronological_witnesses']) for p in paths),
                support_by_tick=support,context_status='literal_frames' if frames is not None else 'not_provided',
                rejected_path_counts=dict(rejected),limits=['distinct families, bounded simple paths; no transitive identity',
                    'exact persistent anchors; half of both endpoints; no requirement on intermediate family coverage',
                    'earliest-finishing disjoint witness per direction; no causal or formal inference',
                    'vertical frames and gate matches are observations, not harmonic function or perceived identity'])


def summarize_lineage(report):
    return dict({k:v for k,v in report.items() if k not in ('paths','support_by_tick')},
                path_count=len(report['paths']) if report['status']=='observed' else None,
                support_tick_count=len(report.get('support_by_tick',{})) if report['status']=='observed' else None)
