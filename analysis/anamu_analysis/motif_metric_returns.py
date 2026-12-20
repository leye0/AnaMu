"""Repeated measured melodic material, including recitation and internal rests."""
from bisect import bisect_left
from collections import Counter, defaultdict
from .melodic_relations import split_at_extended_silences


def metric_returns(formal_rows, lines, strict_report=None, max_bars=32, min_attacks=3,
                   max_windows=25000, max_memberships=30000, max_families=8000):
    """Index literal/direct-transposed attack blocks on the shared meter grid.

    Every complete block in a meter region is eligible, including silent bars.
    Compare only the same source partition, signature and measured length.
    Closure is exact support containment under one common bar offset, not
    selection of the perceptual hook or section boundary.
    """
    if min_attacks<2 or max_bars<1 or min(max_windows,max_memberships,max_families)<=0:
        raise ValueError('invalid metric return search bounds')
    scope={'max_bars':max_bars,'min_attacks':min_attacks,'max_windows':max_windows,
           'max_memberships':max_memberships,'max_families':max_families}
    regions=[]
    for row in formal_rows:
        p=row['source_partition'];line=f"track:{p['track']}:channel:{p['channel']}"
        if line not in lines:
            continue
        spans=[s for s in row['spans'] if not s.get('partial_grid_span',False)]
        if spans:
            regions.append((line,tuple(row['signature']),spans))
    regions.sort(key=lambda x:(x[0],x[2][0]['span_ticks'][0],x[1]))
    windows=sum(sum(len(spans)-n+1 for n in range(1,min(max_bars,len(spans))+1))
                for _,_,spans in regions)
    def blocked(reason,**counts):
        return dict(scope,status='blocked',reason=reason,window_count=windows,**counts)
    if windows>max_windows:
        return blocked('window_budget')
    by_id={n['id']:n for ns in lines.values() for n in ns}
    strict_lookup=None
    if strict_report and strict_report['status']=='observed':
        strict_lookup={tuple(o['note_ids']):f['family_index'] for f in strict_report['families'] for o in f['occurrences']}
    groups=defaultdict(list);rhythms=Counter();eligible=0
    for ri,(line,sig,spans) in enumerate(regions):
        for start in range(len(spans)):
            ids=[];origin=spans[start]['span_ticks'][0]
            for n in range(1,min(max_bars,len(spans)-start)+1):
                ids.extend(spans[start+n-1]['note_ids'])
                if len(ids)<min_attacks:
                    continue
                end=spans[start+n-1]['span_ticks'][1]
                ns=[by_id[u] for u in ids]
                dates=tuple(x['onset_tick']-origin for x in ns)
                pitch=tuple(x['midi_key']-ns[0]['midi_key'] for x in ns)
                key=(line,sig,n,end-origin,dates)
                rhythms[key]+=1;eligible+=1
                groups[key,pitch].append((ri,start,tuple(ids),origin,end))
    line_dates={line:[n['onset_tick'] for n in ns] for line,ns in lines.items()}
    families=[];lookup={};memberships=0
    for ((line,sig,n,duration,dates),pitch),sites in sorted(groups.items(),key=lambda x:(-x[0][0][2],x[0])):
        if len(sites)<2:
            continue
        sites.sort(key=lambda s:(s[3],s[4],s[0],s[1]))
        independent=[];stop=None
        for i,site in enumerate(sites):
            if stop is None or site[3]>=stop:
                independent.append(i);stop=site[4]
        if len(independent)<2:
            continue
        memberships+=len(sites)
        if memberships>max_memberships or len(families)>=max_families:
            return blocked('family_or_membership_budget',family_count=len(families),memberships=memberships)
        fid=len(families);reference=[by_id[u] for u in sites[0][2]];members=[]
        # The line is monophonic; at most one earlier key can cross the origin.
        line_notes=lines[line]
        def carry(tick):
            pos=bisect_left(line_dates[line],tick)-1
            return [line_notes[pos]['id']] if pos>=0 and line_notes[pos]['release_tick']>tick else []
        for mi,(ri,start,ids,a,b) in enumerate(sites):
            ns=[by_id[u] for u in ids];shift=ns[0]['midi_key']-reference[0]['midi_key']
            members.append({'region_index':ri,'bar_offset':start,'span_ticks':[a,b],'note_ids':list(ids),
                'pitch_offset_semitones':shift,'all_key_durations_equal':all(x['key_duration_ticks']==y['key_duration_ticks'] for x,y in zip(reference,ns)),
                'extended_internal_silence_count':len(split_at_extended_silences(ns))-1,
                'leading_no_attack_ticks':ns[0]['onset_tick']-a,'trailing_no_attack_ticks':b-ns[-1]['onset_tick'],
                'carry_in_note_ids':carry(a),
                'carry_out_note_ids':carry(b),
                'strict_family_index':strict_lookup.get(ids) if strict_lookup is not None else None})
            lookup[ri,start,n]=fid
        earliest_end=sites[0][4];last_start=sites[-1][3]
        families.append({'family_index':fid,'line':line,'signature':list(sig),'bar_count':n,'duration_ticks':duration,
            'attack_count':len(reference),'constant_pitch':not any(pitch),
            'independent_member_indices':independent,'literal_return_count':sum(m['pitch_offset_semitones']==0 for m in members),
            'rhythm_only_window_count':rhythms[line,sig,n,duration,dates],
            'separated_return':last_start>earliest_end,'maximum_intervening_gap_ticks':max(0,last_start-earliest_end),
            'closed_within_search_bounds':True,'occurrences':members})
    containment=[]
    for f in families:
        n=f['bar_count']-1
        if n<1:continue
        for offset in (0,1):
            child_ids=[lookup.get((o['region_index'],o['bar_offset']+offset,n)) for o in f['occurrences']]
            if None in child_ids or len(set(child_ids))!=1:continue
            child=families[child_ids[0]]
            all_child=len(child['occurrences'])==len(f['occurrences'])
            containment.append({'parent_family':f['family_index'],'child_family':child['family_index'],
                'child_bar_offset':offset,'all_child_occurrences_contained':all_child})
            if all_child:child['closed_within_search_bounds']=False
    closed=[f for f in families if f['closed_within_search_bounds']]
    separated=[f for f in closed if f['separated_return']]
    covered={u for f in separated for o in f['occurrences'] for u in o['note_ids']}
    return dict(scope,status='observed' if regions else 'no_eligible_grid',region_count=len(regions),window_count=windows,
                eligible_windows=eligible,memberships=memberships,families=families,containment_edges=containment,
                closed_family_count=len(closed),separated_closed_family_count=len(separated),
                constant_pitch_family_count=sum(f['constant_pitch'] for f in families),
                maximum_extent_family_count=sum(f['bar_count']==max_bars for f in families),
                source_note_count=len(by_id),separated_return_covered_note_count=len(covered),
                strict_comparison_status=strict_report['status'] if strict_report else 'not_provided',
                limits=['attack dates relative to complete meter-grid blocks, no inferred phrase boundaries',
                        'direct transposition only; no tempo scaling, inversion, or approximate match',
                        'gates and boundary carry are separate, no sounding-state or perceptual inference',
                        'coverage is union of note identifiers in separated closed candidates, not a chorus classifier'])


def summarize_metric_returns(report):
    return {**{k:v for k,v in report.items() if k not in ('families','containment_edges')},
            'family_count':len(report['families']) if 'families' in report else None,
            'containment_edge_count':len(report['containment_edges']) if 'containment_edges' in report else None}
