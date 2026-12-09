"""Model-relative dialogue across distinct voices, with literal event witnesses."""
from collections import defaultdict, Counter
from .fragment_lineage import scan_fragments
from .motif_sequence_paths import sequence_context
from .melodic_relations import key_interval_overlap


def dialogue_context(spines, runs, reference, entries, role_network, frames, arrivals, ppq,
                     max_sites=600, max_links=30000):
    lookup={n['id']:n for ns in spines.values() for n in ns if n['kind']=='note'}
    sites=[]; index={}; excluded=0
    def add(line,ids,model,entry_index=None):
        nonlocal excluded
        if not ids or any(u not in lookup for u in ids):
            excluded+=1;return
        ns=[lookup[u] for u in ids]
        key=(line,tuple(ids))
        if key not in index:
            index[key]=len(sites)
            sites.append(dict(line=line,note_ids=list(ids),span_ticks=[ns[0]['onset_tick'],ns[-1]['release_tick']],
                              models=[],entry_indices=[]))
        site=sites[index[key]]
        if model not in site['models']:site['models'].append(model)
        if entry_index is not None:site['entry_indices'].append(entry_index)
    for i,e in enumerate(entries):
        if e['complete']:
            b=e['best'];add(e['line'],b.get('realization_note_ids',b['note_ids']),
                            dict(kind='complete_entry',reference_offsets=[0,len(reference)]),i)
    reports=[]
    for axis in ('midi_key','diatonic_index'):
        f=scan_fragments([dict(id='dialogue',notes=reference)],runs,entries,ppq,
                         min_attacks=3,min_reference_ticks=max(1,ppq//2),axis=axis,
                         max_occurrences=max_sites,max_edges=max_links)
        reports.append(dict(axis=axis,status=f['status'],reason=f.get('reason')))
        if f['status']=='observed':
            for x in f['fragments']:
                for c in x['comparisons']:
                    add(x['line'],x['note_ids'],dict(kind='fragment',axis=axis,
                        reference_offsets=c['reference_attack_offsets'],pitch_sign=c['pitch_affine_sign'],
                        time_scale=c['time_scale']))
    if len(sites)>max_sites:
        return dict(status='blocked',reason='site_budget',site_count=len(sites),fragment_status=reports)
    sites.sort(key=lambda x:(x['span_ticks'][0],x['line'],x['note_ids']))
    membership=defaultdict(set)
    for i,s in enumerate(sites):
        s['site_index']=i
        for u in s['note_ids']:membership[u].add(i)
    companions=defaultdict(list)
    if role_network.get('status')=='observed':
        for x in role_network['occurrences']:companions[x['entry_index']].append(x)
    def ns(ids):return [lookup[u] for u in ids if u in lookup]
    for s in sites:
        selected=ns(s['note_ids']);a,z=s['span_ticks'];context=[]
        for line,events in spines.items():
            if line==s['line']:continue
            others=[n for n in events if n['kind']=='note' and n['onset_tick']<z and n['release_tick']>a]
            other_ids=[n['id'] for n in others]
            ids={n['id'] for n in others}
            core_sites=sorted({j for u in ids for j in membership[u]
                if key_interval_overlap(selected,ns(sites[j]['note_ids']))>0})
            companions_here=[c for ei in s['entry_indices'] for c in companions[ei]
                if c['companion_line']==line and ids.intersection(c['note_ids'])]
            context.append(dict(line=line,coactive_ticks=key_interval_overlap(selected,others),
                note_ids=other_ids,motif_site_indices=core_sites,
                companion_occurrence_indices=sorted({c['occurrence_index'] for c in companions_here})))
        s['other_lines']=context
        s['arrival_indices']=[i for i,x in enumerate(arrivals) if a<=x['arrival_tick']<z]
    groups=defaultdict(list)
    for s in sites:groups[s['span_ticks'][0]].append(s)
    ticks=sorted(groups);links=[]
    for t,u in zip(ticks,ticks[1:]):
        for a in groups[t]:
            for b in groups[u]:
                if a['line']==b['line']:continue
                common=[(x['reference_offsets'],y['reference_offsets']) for x in a['models'] for y in b['models']
                        if min(x['reference_offsets'][1],y['reference_offsets'][1])-
                           max(x['reference_offsets'][0],y['reference_offsets'][0])>=3]
                if not common:continue
                overlap=key_interval_overlap(ns(a['note_ids']),ns(b['note_ids']))
                gap=b['span_ticks'][0]-a['span_ticks'][1]
                ab=next(x for x in a['other_lines'] if x['line']==b['line'])
                ba=next(x for x in b['other_lines'] if x['line']==a['line'])
                swap=bool(ab['companion_occurrence_indices'] and ba['companion_occurrence_indices'])
                links.append(dict(site_indices=[a['site_index'],b['site_index']],lines=[a['line'],b['line']],
                    kind='coactive_transfer' if overlap else 'successive_relay' if gap>=0 else 'overlapping_spans_without_coactivity',
                    gap_ticks=gap,key_overlap_ticks=overlap,shared_reference_offsets=common,
                    reciprocal_companion_evidence=swap,
                    arrival_indices=[i for i,x in enumerate(arrivals) if t<=x['arrival_tick']<=b['span_ticks'][1]]))
                if len(links)>max_links:return dict(status='blocked',reason='link_budget',site_count=len(sites))
    seqs=[];seq_status=[];cells=0
    for report in sequence_context(runs,frames,('midi_key','diatonic_index'),min_attacks=3,
                                  max_attacks=min(12,max(3,len(reference))),max_windows=100000):
        seq_status.append(dict(axis=report['axis'],status=report['status'],reason=report.get('reason')))
        if report['status']!='observed':continue
        for p in report['paths']:
            run=report['runs'][p['run']];matched=[]
            for start in p['starts']:
                ids=run['note_ids'][start:start+p['cell_attacks']]
                common=Counter(j for u in ids for j in membership[u])
                hits=[dict(site_index=j,shared_note_count=k) for j,k in sorted(common.items()) if k>=3]
                if hits:matched.append(dict(cell_start_attack=start,site_matches=hits))
                cells+=1
                if cells>max_links:return dict(status='blocked',reason='sequence_link_budget',site_count=len(sites))
            if matched:seqs.append(dict(axis=report['axis'],path_index=p['id'],line=run['line'],
                kind=p['kind'],cell_attacks=p['cell_attacks'],cell_spans_ticks=p['spans_ticks'],
                offsets=p['offsets'],motivic_cell_links=matched))
    return dict(status='observed',site_count=len(sites),excluded_grouped_sites=excluded,
        fragment_status=reports,sequence_status=seq_status,sites=sites,transfers=links,
        sequences=seqs,transfer_counts=dict(Counter(x['kind'] for x in links)),
        reciprocal_companion_count=sum(x['reciprocal_companion_evidence'] for x in links),
        sequence_link_count=len(seqs),arrival_linked_transfers=sum(bool(x['arrival_indices']) for x in links),
        limits=['explicit model and bounded short fragments; not unique thematic segmentation',
                'consecutive distinct candidate-start groups, not a causal handoff',
                'other activity is not an inferred countersubject; reciprocal evidence requires exact companion matches',
                'sequence links require at least three shared event IDs'])
