"""Compose verified anchor mappings, not transitive motif identities."""
from collections import defaultdict, Counter
from fractions import Fraction
from itertools import combinations


def _fraction(value):
    return [value.numerator,value.denominator]


def _affine(a,b,pairs,axis):
    """Map relative attack dates and pitch coordinates on selected anchors."""
    if len(pairs)<2 or any(i>=j or k>=l for (i,k),(j,l) in zip(pairs,pairs[1:])):
        return None
    i,j=pairs[0];u,v=pairs[-1]
    if not (a[u]['onset_tick']>a[i]['onset_tick'] and b[v]['onset_tick']>b[j]['onset_tick']):
        return None
    scale=Fraction(b[v]['onset_tick']-b[j]['onset_tick'],a[u]['onset_tick']-a[i]['onset_tick'])
    origin_a=a[0]['onset_tick'];origin_b=b[0]['onset_tick']
    offset=Fraction(b[j]['onset_tick']-origin_b)-scale*(a[i]['onset_tick']-origin_a)
    if any(b[j]['onset_tick']-origin_b!=scale*(a[i]['onset_tick']-origin_a)+offset for i,j in pairs):
        return None
    if len({a[i][axis] for i,j in pairs})<2:
        return None
    for sign in (1,-1):
        shift=b[pairs[0][1]][axis]-sign*a[pairs[0][0]][axis]
        if all(b[j][axis]==sign*a[i][axis]+shift for i,j in pairs):
            return sign,shift,scale,offset
    return None


def _describe(p):
    sign,shift,scale,offset=p
    return {'pitch_sign':sign,'axis_offset':shift,'time_scale':_fraction(scale),
            'relative_onset_offset_ticks':_fraction(offset)}


def _compose(x,y):
    a,b,c,d=x;e,f,g,h=y
    return e*a,e*b+f,g*c,g*d+h


def transformation_network(report,bridges,sparse,runs,min_anchors=4,max_edges=10000,max_checks=100000,max_paths=10000):
    """Normalize evidence to actual family representatives, then compose two hops.

    Only recurrent family endpoints are joined; singleton variants remain in
    upstream reports. Reverse traversal is a mathematical inverse, not a
    statement about historical order. No connected-component identity rule.
    """
    if min_anchors<3 or min(max_edges,max_checks,max_paths)<=0:
        raise ValueError('invalid transformation network limits')
    if report['status']!='observed':
        return {'status':'blocked','reason':'strict_families_blocked'}
    axis=report['axis'];by_id={n['id']:n for _,ns in runs for n in ns}
    families={f['family_index']:f for f in report['families']}
    reps={i:[by_id[u] for u in f['occurrences'][0]['note_ids']] for i,f in families.items()}
    members={tuple(o['note_ids']):(i,j) for i,f in families.items() for j,o in enumerate(f['occurrences'])}
    upstream={'head':bridges.get('head',{}).get('status','blocked'),
              'densification':bridges.get('densification',{}).get('status','blocked'),
              'sparse':sparse['status']}
    scope={'axis':axis,'min_anchors':min_anchors,'max_edges':max_edges,'max_checks':max_checks,
           'max_paths':max_paths,'upstream_status':upstream,'max_hops':2}
    def blocked(reason,**counts):
        return dict(scope,status='blocked',reason=reason,**counts)
    edges={};skipped=Counter()
    def add(source,target,target_ids,pairs,evidence):
        if target is None:
            skipped['singleton_endpoint']+=1;return
        if source==target:
            skipped['same_family']+=1;return
        pairs=tuple(tuple(p) for p in pairs)
        if len(pairs)<min_anchors:
            skipped['insufficient_edge_anchors']+=1;return
        a=reps[source];b=reps[target]
        if members.get(tuple(target_ids),(None,None))[0]!=target:
            raise ValueError('response membership inconsistent with strict families')
        if _affine(a,[by_id[u] for u in target_ids],pairs,axis) is None:
            skipped['actual_mapping_not_affine']+=1;return
        params=_affine(a,b,pairs,axis)
        if params is None:
            skipped['normalized_mapping_not_affine']+=1;return
        # A canonical direction eliminates reciprocal duplicates while keeping evidence.
        if source>target:
            source,target=target,source;pairs=tuple((j,i) for i,j in pairs)
            params=_affine(b,a,pairs,axis)
        key=(source,target,pairs)
        if key not in edges:
            edges[key]={'families':[source,target],'anchor_offsets':[list(p) for p in pairs],
                        'transform':_describe(params),'evidence':[]}
        edges[key]['evidence'].append(evidence)
    for i,r in enumerate(bridges.get('head',{}).get('relations',[])):
        # The first attack has a different temporal map; only the suffix composes.
        f=r['reference_family'];n=len(reps[f]);ids=r['response_note_ids']
        add(f,r['response_strict_family'],ids,[(k,k) for k in range(1,n)],
            {'stage':'head','relation_index':i,'reference_family':f,'response_member':members.get(tuple(ids))})
    for i,r in enumerate(bridges.get('densification',{}).get('relations',[])):
        f,g=r['short_family'],r['long_family'];ids=families[g]['occurrences'][0]['note_ids']
        for j,o in enumerate(r['alternatives']):
            add(f,g,ids,o['anchor_mapping'],{'stage':'densification','relation_index':i,'alternative_index':j,'reference_family':f,'response_member':[g,0]})
    for i,r in enumerate(sparse.get('relations',[])):
        f=r['reference_family'];ids=r['response_note_ids']
        for j,o in enumerate(r['alternatives']):
            add(f,r['response_strict_family'],ids,o['anchors'],{'stage':'sparse','relation_index':i,'alternative_index':j,'reference_family':f,'response_member':members.get(tuple(ids))})
    if len(edges)>max_edges:
        return blocked('edge_budget',edge_count=len(edges))
    adjacency=defaultdict(list);rows=[]
    for eid,(key,row) in enumerate(sorted(edges.items())):
        f,g,pairs=key;row['edge_index']=eid;rows.append(row)
        adjacency[f].append((g,eid,pairs,_affine(reps[f],reps[g],pairs,axis)))
        rev=tuple((j,i) for i,j in pairs)
        adjacency[g].append((f,eid,rev,_affine(reps[g],reps[f],rev,axis)))
    # Earliest finishing occurrence is sufficient for an existence witness of
    # three nonoverlapping spans in a specified family order. This is not a
    # ranking of musical realizations, and no causal order is inferred.
    ordered={fid:sorted(enumerate(f['occurrences']),key=lambda x:(x[1]['span_ticks'][1],x[1]['span_ticks'][0],x[0]))
             for fid,f in families.items() if fid in adjacency}
    def chronological_witness(ids,triples):
        selected=[];end=None
        for fid in ids:
            match=next(((i,o) for i,o in ordered[fid] if end is None or o['span_ticks'][0]>=end),None)
            if match is None:return None
            i,o=match;selected.append((i,o));end=o['span_ticks'][1]
        seqs=[[by_id[u] for u in o['note_ids']] for _,o in selected]
        first=_affine(seqs[0],seqs[1],[(i,j) for i,j,k in triples],axis)
        second=_affine(seqs[1],seqs[2],[(j,k) for i,j,k in triples],axis)
        direct=_affine(seqs[0],seqs[2],[(i,k) for i,j,k in triples],axis)
        if first is None or second is None or direct is None or direct!=_compose(first,second):
            raise ValueError('strict membership failed chronological composition')
        return {'families':list(ids),'member_indices':[i for i,o in selected],
                'lines':[o['line'] for i,o in selected],'span_ticks':[o['span_ticks'] for i,o in selected],
                'composed_transform':_describe(direct)}
    paths=[];checks=0;rejected=Counter();chronological=0
    for middle in sorted(adjacency):
        adjacent=sorted(adjacency[middle],key=lambda x:(x[0],x[1]))
        for (a,e1,mapping1,p1),(c,e2,mapping2,p2) in combinations(adjacent,2):
            checks+=1
            if checks>max_checks:return blocked('path_check_budget',edge_count=len(rows),checks=checks)
            if a==c:
                rejected['same_endpoint']+=1;continue
            left,right=dict(mapping1),dict(mapping2)
            common=sorted(left.keys()&right.keys())
            pairs=[(left[j],right[j]) for j in common]
            required=max(min_anchors,(max(len(reps[a]),len(reps[c]))+1)//2)
            if len(pairs)<required:
                rejected['insufficient_surviving_anchors']+=1;continue
            first=_affine(reps[a],reps[middle],[(i,j) for j,i in mapping1],axis)
            direct=_affine(reps[a],reps[c],pairs,axis)
            if direct is None or first is None or p2 is None or direct!=_compose(first,p2):
                rejected['composed_map_not_verified']+=1;continue
            if len(paths)>=max_paths:return blocked('path_budget',edge_count=len(rows),checks=checks)
            triples=[[i,j,k] for (i,k),j in zip(pairs,common)]
            witnesses=[w for w in (chronological_witness((a,middle,c),triples),
                        chronological_witness((c,middle,a),[[k,j,i] for i,j,k in triples])) if w is not None]
            chronological+=bool(witnesses)
            paths.append({'families':[a,middle,c],'edge_indices':[e1,e2],
                          'surviving_anchor_offsets':triples,'anchor_count':len(pairs),'required_anchor_count':required,
                          'composed_transform':_describe(direct),'chronological_witnesses':witnesses})
    return dict(scope,status='observed' if all(x=='observed' for x in upstream.values()) else 'partial_upstream_blocked',
                edges=rows,paths=paths,path_checks=checks,paths_with_chronological_witness=chronological,skipped_edge_evidence=dict(skipped),rejected_path_counts=dict(rejected),
                limits=['two-hop paths only; chronological witnesses are actual nonoverlapping spans, not causal descent',
                        'common anchors cover at least half of both endpoint representatives',
                        'representatives normalized on exact anchor offsets, then composition verified against encoded events',
                        'singletons and other upstream observations stay in their original reports'])


def summarize_network(report):
    return {**{k:v for k,v in report.items() if k not in ('edges','paths')},
            'edge_count':len(report['edges']) if 'edges' in report else None,
            'verified_path_count':len(report['paths']) if 'paths' in report else None}
