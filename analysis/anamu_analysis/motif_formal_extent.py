"""Formal placement of motif extent evidence, independent of thematic verdicts."""
from collections import Counter, defaultdict
from itertools import combinations


def _intersection(a,b):
    return max(0,min(a[1],b[1])-max(a[0],b[0]))


def _union_ticks(spans):
    total=0;end=None
    for a,b in sorted(spans):
        if end is None or a>=end:total+=b-a;end=b
        elif b>end:total+=b-end;end=b
    return total


def _key_overlap(a,b,by_id):
    if not a or not b or any(u not in by_id for u in (*a,*b)):return None
    left=[by_id[u] for u in a];right=[by_id[u] for u in b]
    spans=[(max(x['onset_tick'],y['onset_tick']),min(x['release_tick'],y['release_tick']))
           for x in left for y in right if x['onset_tick']<y['release_tick'] and y['onset_tick']<x['release_tick']]
    return _union_ticks(spans)


def fragment_successions(rows,notes,minimum_core=3,max_checks=200000,max_relations=10000):
    """Separate actual fragment succession from a projected common reference core.

    Equal reference offsets mean shared model positions, not an independently
    inferred melodic identity. Different templates are not aligned implicitly.
    Full interval and common-core interval relations remain separate.
    """
    if minimum_core<3 or min(max_checks,max_relations)<=0:raise ValueError('invalid relay bounds')
    by_id={n['id']:n for n in notes};sites={}
    for row in rows:
        p=row['partial']
        if row['contained_complete_ids']:continue
        lo,hi=p['reference_offsets'];ids=p['note_ids']
        if p.get('affine_prefix_attacks') is not None and p['affine_prefix_attacks']<hi-lo:
            hi=lo+p['affine_prefix_attacks'];ids=ids[:hi-lo]
        if hi-lo!=len(ids) or len(ids)<minimum_core or any(u not in by_id for u in ids):continue
        key=(p['line'],tuple(ids),lo,hi,p.get('template_id') or 'subject')
        if key not in sites:
            sites[key]=dict(line=p['line'],note_ids=list(ids),reference_offsets=[lo,hi],template_id=key[-1],
                span_ticks=[by_id[ids[0]]['onset_tick'],by_id[ids[-1]]['release_tick']],witness_ids=[],positions=[])
        sites[key]['witness_ids'].append(p['id']);sites[key]['positions'].append(row['position'])
    sites=sorted(sites.values(),key=lambda q:(q['span_ticks'][0],q['line'],q['reference_offsets'],q['note_ids']))
    checks=len(sites)*(len(sites)-1)//2
    scope=dict(site_count=len(sites),pair_checks_required=checks,minimum_core=minimum_core,max_checks=max_checks,max_relations=max_relations)
    if checks>max_checks:return dict(scope,status='blocked',reason='pair_budget')
    starts=sorted({q['span_ticks'][0] for q in sites});following=dict(zip(starts,starts[1:]));relations=[]
    def span(ids):return [by_id[ids[0]]['onset_tick'],by_id[ids[-1]]['release_tick']]
    for (i,a),(j,b) in combinations(enumerate(sites),2):
        if a['line']==b['line'] or a['span_ticks'][0]==b['span_ticks'][0] or set(a['note_ids'])&set(b['note_ids']):continue
        adjacent=following.get(a['span_ticks'][0])==b['span_ticks'][0]
        lo=max(a['reference_offsets'][0],b['reference_offsets'][0]);hi=min(a['reference_offsets'][1],b['reference_offsets'][1]);core=None
        if a['template_id']==b['template_id'] and hi-lo>=minimum_core:
            u=a['note_ids'][lo-a['reference_offsets'][0]:hi-a['reference_offsets'][0]]
            v=b['note_ids'][lo-b['reference_offsets'][0]:hi-b['reference_offsets'][0]]
            x,y=span(u),span(v)
            core=dict(reference_offsets=[lo,hi],note_ids=[u,v],span_ticks=[x,y],start_delta_ticks=y[0]-x[0],
                signed_gap_ticks=y[0]-x[1],span_overlap_ticks=_intersection(x,y),key_overlap_ticks=_key_overlap(u,v,by_id),
                nonoverlapping_prefix_ends=[k for k in range(lo+minimum_core,hi+1) if by_id[u[k-lo-1]]['release_tick']<=y[0]],
                contiguous_handoff_prefix_ends=[k for k in range(lo+minimum_core,hi+1) if by_id[u[k-lo-1]]['release_tick']==y[0]])
        if not adjacent and core is None:continue
        if len(relations)>=max_relations:return dict(scope,status='blocked',reason='output_budget')
        x,y=a['span_ticks'],b['span_ticks']
        relations.append(dict(site_indices=[i,j],adjacent_distinct_start_groups=adjacent,start_delta_ticks=y[0]-x[0],
            signed_gap_ticks=y[0]-x[1],span_overlap_ticks=_intersection(x,y),key_overlap_ticks=_key_overlap(a['note_ids'],b['note_ids'],by_id),shared_core=core))
    return dict(scope,status='observed',sites=sites,relations=relations)


def contextualize_extents(whole,partials,end_tick,arrivals=(),annotations=(),notes=(),max_checks=1000000,max_rows=20000):
    """Join supplied complete entries and partial witnesses by literal evidence.

    A complete-entry coverage gap is not an episode; after the last complete
    entry is not automatically a coda. The optional annotations are external
    assertions, never inferred from these comparisons. All spans half-open.
    """
    if end_tick<=0 or min(max_checks,max_rows)<=0:raise ValueError('invalid scope')
    whole=list(whole);partials=list(partials);arrivals=list(arrivals);annotations=list(annotations)
    scope=dict(whole_count=len(whole),partial_count=len(partials),annotation_count=len(annotations),max_checks=max_checks,max_rows=max_rows)
    def blocked(reason):return dict(scope,status='blocked',reason=reason)
    if len(partials)>max_rows or len(partials)*(len(whole)+len(arrivals)+len(annotations)+1)>max_checks:return blocked('work_budget')
    for q in whole+partials+annotations:
        a,b=q['span_ticks']
        if not 0<=a<b<=end_tick:raise ValueError('span outside input')
    if len({q['id'] for q in whole+partials})!=len(whole)+len(partials):raise ValueError('duplicate evidence IDs')
    if any(not 0<=q['tick']<=end_tick for q in arrivals):raise ValueError('arrival outside input')
    notes=list(notes);by_id={n['id']:n for n in notes}
    first=min((q['span_ticks'][0] for q in whole),default=None)
    last=max((q['span_ticks'][1] for q in whole),default=None)
    out=[];counts=Counter()
    for p in partials:
        a,b=p['span_ticks'];ids=set(p['note_ids']);contained=[];same=[];cross=[];intersections=[];inside=[];ongoing=[]
        for w in whole:
            u,v=w['span_ticks'];n=_intersection((a,b),(u,v))
            if not n:continue
            intersections.append((max(a,u),min(b,v)))
            if w['line']==p['line']:
                same.append(w['id'])
                if ids and ids<=set(w['note_ids']):contained.append(w['id'])
            else:
                cross.append(dict(id=w['id'],overlap_ticks=n,entry_start_tick=u,entry_end_tick=v,key_overlap_ticks=_key_overlap(p['note_ids'],w['note_ids'],by_id)))
                if a<u<b:inside.append(w['id'])
                if u<=a<v:ongoing.append(w['id'])
        covered=_union_ticks(intersections)
        previous=max((w['span_ticks'][1] for w in whole if w['span_ticks'][1]<=a),default=None)
        following=min((w['span_ticks'][0] for w in whole if w['span_ticks'][0]>=b),default=None)
        if not whole:position='no_complete_reference_evidence'
        elif b<=first:position='before_first_complete_entry'
        elif a>=last:position='after_last_complete_entry'
        elif covered:position='overlaps_complete_entry_coverage'
        else:position='between_complete_entries'
        hypotheses=[]
        if contained:hypotheses.append('contained_fragment_of_complete_entry')
        if same and not contained:hypotheses.append('same_line_competing_extent')
        if inside:hypotheses.append('partial_recurrence_precedes_overlapping_complete_entry')
        if ongoing:hypotheses.append('partial_recurrence_during_other_complete_entry')
        if position=='after_last_complete_entry':hypotheses.append('post_entry_material_candidate')
        if position=='between_complete_entries':hypotheses.append('inter_entry_material_candidate')
        if position=='before_first_complete_entry':hypotheses.append('pre_entry_material_candidate')
        # A supplied continuation span is distinct from the recognized core.
        continuation=p.get('continuation_span_ticks');continuation_context=None
        if continuation is not None:
            c,d=continuation
            if not a<=c<d<=end_tick:raise ValueError('invalid continuation span')
            continuation_context=dict(span_ticks=[c,d],complete_entries_overlapping=[w['id'] for w in whole if _intersection((c,d),w['span_ticks'])],
                other_line_entries_starting_here=[w['id'] for w in whole if w['line']!=p['line'] and c<=w['span_ticks'][0]<d])
        contexts=[dict(annotation_id=q['id'],role=q.get('role'),provenance=q.get('provenance'),span_ticks=q['span_ticks'],
                       overlap_ticks=_intersection((a,b),q['span_ticks']),contained=q['span_ticks'][0]<=a and b<=q['span_ticks'][1])
                  for q in annotations if q.get('line') in (None,p['line']) and _intersection((a,b),q['span_ticks'])]
        row=dict(partial=p,position=position,coverage_ticks=covered,uncovered_ticks=b-a-covered,
                 same_line_complete_ids=same,contained_complete_ids=contained,cross_line_complete_overlaps=cross,
                 later_other_line_entry_starts_inside=inside,other_line_entries_active_at_start=ongoing,
                 previous_complete_end_tick=previous,next_complete_start_tick=following,continuation_context=continuation_context,
                 arrival_ids_inside=[q['id'] for q in arrivals if a<=q['tick']<b],arrival_ids_at_end=[q['id'] for q in arrivals if q['tick']==b],
                 previous_arrival_tick=max((q['tick'] for q in arrivals if q['tick']<=a),default=None),
                 next_arrival_tick=min((q['tick'] for q in arrivals if q['tick']>=b),default=None),
                 external_annotations=contexts,structural_hypotheses=hypotheses,formal_function='not_established')
        out.append(row);counts[position]+=1
    return dict(scope,status='observed',rows=out,complete_evidence=whole,position_counts=dict(counts),first_complete_start_tick=first,last_complete_end_tick=last,
                fragment_successions=fragment_successions(out,notes),
                limits=['complete-entry scope is supplied, not a definitive thematic segmentation','external annotations are not inferred roles','span overlap is not necessarily sounding overlap or stretto'])


def entry_extent_context(entry_report,variants=(),fragments=None,notes=(),arrivals=(),annotations=(),end_tick=None,**bounds):
    """Adapt native entry, thematic-variant and fragment evidence without reranking."""
    entries=entry_report['entries'];length=entry_report['reference_attacks'];notes=list(notes);by_id={n['id']:n for n in notes}
    whole=[];partials=[]
    def add(id,line,c,kind,ref_offsets):
        ids=c['note_ids'];span=c['span_ticks'];all_ids=c.get('compared_response_note_ids',[])
        suffix=[by_id[u] for u in all_ids if u not in ids and u in by_id]
        if not suffix and not all_ids:
            uid=(c.get('first_difference') or {}).get('response_note_id')
            if uid in by_id and uid not in ids:suffix=[by_id[uid]]
        continuation=[min(n['onset_tick'] for n in suffix),max(n['release_tick'] for n in suffix)] if suffix else None
        partials.append(dict(id=id,line=line,span_ticks=span,note_ids=ids,reference_offsets=ref_offsets,
            reference_attack_count=length,evidence_kind=kind,matched_attacks=c.get('matched_attacks',len(ids)),
            affine_prefix_attacks=c.get('affine_prefix_attacks'),continuation_span_ticks=continuation,continuation_scope='compared_unmatched_attacks' if all_ids else 'first_difference_only' if suffix else 'not_supplied',
            stop_reason=c.get('stop_reason'),first_difference=c.get('first_difference'),
            first_nonmatching_attack_offset=c.get('first_nonmatching_attack_offset'),pitch_axis=c.get('pitch_axis'),
            pitch_affine_sign=c.get('pitch_affine_sign'),template_id=c.get('template_id')))
    for i,e in enumerate(entries):
        if e['complete']:
            c=e['best'];whole.append(dict(id=f'entry:{i}',line=e['line'],span_ticks=c['span_ticks'],note_ids=c.get('realization_note_ids',c['note_ids'])))
        else:
            for j,c in enumerate(e.get('comparisons',[e['best']])):
                if not c['complete']:add(f'entry:{i}:{j}',e['line'],c,'entry_prefix',[0,c['matched_attacks']])
    for i,v in enumerate(variants):
        for j,c in enumerate(v['comparisons']):
            if not c.get('integral_affine_match'):
                # Full-length jointure rewrites are not mislabeled as truncations.
                add(f'variant:{i}:{j}',v['line'],c,c['relation'],[0,c['matched_attacks']])
    if fragments and fragments['status']=='observed':
        for i,f in enumerate(fragments['fragments']):
            for j,c in enumerate(f['comparisons']):
                add(f'fragment:{i}:{j}',f['line'],dict(c,note_ids=f['note_ids'],span_ticks=f['span_ticks']), 'reference_fragment',c['reference_attack_offsets'])
    arrival_rows=[dict(id=f'arrival:{i}',tick=a['arrival_tick']) for i,a in enumerate(arrivals)]
    result=contextualize_extents(whole,partials,end_tick,arrival_rows,annotations,notes=notes,**bounds)
    result['fragment_search_status']=fragments['status'] if fragments is not None else 'not_requested'
    return result
