"""Proper reference cores in exact rewrite reports, with unresolved boundaries."""
from collections import Counter


def fragment_rewrite_cores(reports, entries, notes, ppq, arrivals=(),
                           min_attacks=6, min_reference_ticks=None,
                           max_cores=10000, max_links=50000, max_evidence=1000000):
    """Keep proper anchored reference extents, not inferred fragment identities.

    The parent rewrite's coverage, budgets and time maps still apply. A core
    trims only outside the first and last anchors; intervening attacks and
    gaps remain present. Rows point back to the source rewrite observation.
    """
    minimum=2*ppq if min_reference_ticks is None else min_reference_ticks
    if ppq<=0 or min_attacks<3 or min(minimum,max_cores,max_links,max_evidence)<=0:
        raise ValueError('invalid fragment core bounds')
    by_id={n['id']:n for n in notes}
    complete=[]
    for i,e in enumerate(entries):
        if e['complete']:
            best=e['best']
            complete.append((i,e['line'],best['span_ticks'],
                             set(best.get('realization_note_ids',best['note_ids']))))
    availability=[dict(observation_index=i,axis=r.get('axis'),status=r['status'],
                       reason=r.get('reason')) for i,r in reports]
    scope=dict(min_attacks=min_attacks,min_reference_ticks=minimum,
               max_cores=max_cores,max_links=max_links,max_evidence=max_evidence,
               reports=availability,all_reports_observed=all(r['status']=='observed' for r in availability))
    def blocked(reason):
        return dict(scope,status='blocked',reason=reason)
    found={}; links=evidence=0
    excluded=Counter(); positions=Counter(); axes=Counter(); temporal=Counter()
    for oi,report in reports:
        if report['status']!='observed':
            continue
        for ri,row in enumerate(report['relations']):
            anchors=row['anchors']
            if len(anchors)<min_attacks:
                excluded['too_few_anchors']+=1
                continue
            a,b=row['reference_note_ids'],row['response_note_ids']
            x0,x1=anchors[0]['reference_offset'],anchors[-1]['reference_offset']+1
            y0,y1=anchors[0]['response_offset'],anchors[-1]['response_offset']+1
            if x0==0 and x1==len(a):
                excluded['whole_reference_core']+=1
                continue
            aa,bb=a[x0:x1],b[y0:y1]
            if by_id[aa[-1]]['onset_tick']-by_id[aa[0]]['onset_tick']<minimum:
                excluded['short_reference_extent']+=1
                continue
            line=row['response_line']; members=set(bb)
            if any(line==voice and members<=whole for _,voice,_,whole in complete):
                excluded['contained_in_complete_entry']+=1
                continue
            key=(row['reference_id'],line,x0,x1,tuple(bb))
            span=[by_id[bb[0]]['onset_tick'],by_id[bb[-1]]['release_tick']]
            if key not in found:
                if len(found)>=max_cores:
                    return blocked('core_budget')
                pos='head' if x0==0 else 'tail' if x1==len(a) else 'interior'
                positions[pos]+=1
                found[key]=dict(template_id=row['reference_id'],line=line,
                    reference_offsets=[x0,x1],reference_position=pos,reference_note_ids=aa,
                    response_note_ids=bb,response_span_ticks=span,
                    overlapping_same_spine_complete_entry_indices=[i for i,v,_,whole in complete if v==line and members&whole],
                    concurrent_other_spine_complete_entry_indices=[i for i,v,s,_ in complete if v!=line and s[0]<span[1] and span[0]<s[1]],
                    arrival_indices_in_recognized_span=[i for i,a in enumerate(arrivals) if span[0]<=a['arrival_tick']<span[1]],
                    alternatives=[])
                evidence+=len(aa)+len(bb)
            scales=sorted({tuple(b['scale']) for b in row['blocks']}) if 'blocks' in row else [tuple(row['time_scale'])]
            kind='multiple_time_scales' if len(scales)>1 else 'uniform_time_scale'
            axes[report['axis']]+=1;temporal[kind]+=1
            found[key]['alternatives'].append(dict(observation_index=oi,relation_index=ri,
                axis=report['axis'],pitch_sign=row['pitch_sign'],time_relation=kind,
                time_scales=[list(s) for s in scales],anchor_count=len(anchors),
                anchor_offsets=[[a['reference_offset']-x0,a['response_offset']-y0] for a in anchors],
                unresolved_reference_boundary_ids=[a[:x0],a[x1:]],
                outside_response_core_ids=[b[:y0],b[y1:]],
                reduction_support_state=row.get('reduction_support',{}).get('state')))
            links+=1;evidence+=len(anchors)+len(a)-len(aa)+len(b)-len(bb)
            if links>max_links or evidence>max_evidence:
                return blocked('link_or_evidence_budget')
    rows=sorted(found.values(),key=lambda r:(r['response_span_ticks'],r['line'],r['template_id'],r['reference_offsets'],r['response_note_ids']))
    for i,r in enumerate(rows):r['core_index']=i
    return dict(scope,status='observed',cores=rows,core_count=len(rows),link_count=links,
                position_counts=dict(positions),axis_link_counts=dict(axes),time_link_counts=dict(temporal),
                excluded_link_counts=dict(excluded),evidence_count=evidence,
                limits=['proper anchored reference cores, not inferred fragment boundaries',
                        'parent search bounds still apply; unobserved or short cores are not refuted',
                        'interior material retained; no interpolated time map between blocks',
                        'not causal descent, perceptual identity, citation or formal function'])
