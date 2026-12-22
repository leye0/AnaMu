"""Model-free exact recurrent families, with explicit competing extents.

An occurrence is a contiguous window of an encoded monophonic run, not a
perceptual unit. Membership uses exact affine pitch and attack-time evidence;
no chaining of approximate similarities establishes thematic identity.
"""
from collections import defaultdict, Counter
from math import gcd
from .melodic_relations import interval_signature, compare_realizations, split_at_extended_silences


def _canonical(intervals):
    mirror = tuple(-x for x in intervals)
    return (intervals, 1) if intervals <= mirror else (mirror, -1)


def _independent(sites, length):
    """Maximum number of disjoint equal-length windows within each run."""
    selected = []
    stops = {}
    for run, start in sorted(sites):
        if start >= stops.get(run, 0):
            selected.append((run, start))
            stops[run] = start + length
    return selected


def discover_families(runs, axis='midi_key', min_attacks=4, max_attacks=32,
                      max_windows=60000, max_memberships=30000,
                      max_families=8000, max_edges=16000):
    """Index every eligible extent, then expose exact containment of families.

    Inversion is canonicalized for membership, not imposed on the music.
    A family requires two disjoint occurrences. Nested windows with the same
    complete support remain inspectable but are marked non-closed. Weaker
    rhythm and contour counts are empirical contrasts in the *same input*,
    not probabilities of chance or perceptual salience.
    """
    if axis not in ('midi_key', 'diatonic_index') or not 3 <= min_attacks <= max_attacks:
        raise ValueError('invalid axis or attack bounds')
    if min(max_windows,max_memberships,max_families,max_edges) <= 0:
        raise ValueError('positive budgets required')
    raw = sorted(((line, list(ns)) for line,ns in runs if ns),
                 key=lambda r:(r[0],r[1][0]['onset_tick'],r[1][0]['id']))
    scope = {'axis':axis,'min_attacks':min_attacks,'max_attacks':max_attacks,
             'max_windows':max_windows,'max_memberships':max_memberships,
             'max_families':max_families,'max_edges':max_edges,
             'run_count':len(raw),'attack_count':sum(len(ns) for _,ns in raw)}
    families=[];edges=[]
    def blocked(reason, **counts):
        return dict(scope,status='blocked',reason=reason,families=families,containment_edges=edges,**counts)
    if any(axis not in n for _,ns in raw for n in ns):
        return blocked('missing_pitch_coordinate')
    ids = [n['id'] for _,ns in raw for n in ns]
    if len(ids)!=len(set(ids)):
        return blocked('reused_note_identifiers')
    if any(y['onset_tick']<=x['onset_tick'] or x['release_tick']>y['onset_tick']
           for _,ns in raw for x,y in zip(ns,ns[1:])):
        return blocked('non_monophonic_run')
    projected = [[dict(n,midi_key=n[axis]) for n in ns] for _,ns in raw]
    windows = sum(sum(max(0,len(ns)-length+1) for length in range(min_attacks,min(max_attacks,len(ns))+1))
                  for ns in projected)
    _truncated=windows>max_windows
    parrays=[([n['midi_key'] for n in ns],[n['onset_tick'] for n in ns],[n['release_tick'] for n in ns]) for ns in projected]
    pdiffs=[([y-x for x,y in zip(ks,ks[1:])],[y-x for x,y in zip(os_,os_[1:])],
             tuple((v>0)-(v<0) for v in (y-x for x,y in zip(ks,ks[1:])))) for ks,os_,_rl in parrays]
    rawkeys=[[n['midi_key'] for n in ns] for _,ns in raw]
    index=defaultdict(list); rhythm_counts=Counter(); contour_counts=Counter(); eligible=0
    if _truncated:
        _count=0
        for length in range(max_attacks,min_attacks-1,-1):
            if _count>=max_windows:break
            for ri,ns in enumerate(projected):
                if _count>=max_windows:break
                if length>len(ns):continue
                _idiff,_odiff,_signs=pdiffs[ri]
                for start in range(len(ns)-length+1):
                    if _count>=max_windows:break
                    _count+=1
                    intervals=tuple(_idiff[start:start+length-1])
                    _gaps=tuple(_odiff[start:start+length-1])
                    if not _gaps or min(_gaps)<=0 or not any(intervals):
                        continue
                    _div=gcd(*_gaps); gaps=tuple(g//_div for g in _gaps)
                    canonical,orientation=_canonical(intervals)
                    shape,_=_canonical(tuple(_signs[start:start+length-1]))
                    rhythm_counts[length,gaps]+=1; contour_counts[length,shape]+=1; eligible+=1
                    index[length,canonical,gaps].append((ri,start,orientation))
    for ri,ns in ([] if _truncated else enumerate(projected)):
        _idiff,_odiff,_signs=pdiffs[ri]
        for length in range(min_attacks,min(max_attacks,len(ns))+1):
            for start in range(len(ns)-length+1):
                intervals=tuple(_idiff[start:start+length-1])
                _gaps=tuple(_odiff[start:start+length-1])
                if not _gaps or min(_gaps)<=0 or not any(intervals):
                    continue
                _div=gcd(*_gaps); gaps=tuple(g//_div for g in _gaps)
                canonical,orientation=_canonical(intervals)
                shape,_=_canonical(tuple(_signs[start:start+length-1]))
                rhythm_counts[length,gaps]+=1; contour_counts[length,shape]+=1; eligible+=1
                index[length,canonical,gaps].append((ri,start,orientation))
    lookup={}; memberships=0
    def compute_edges(fams):
        _edges=[]
        for parent in fams:
            length=parent['attack_count']-1
            if length<min_attacks:
                continue
            # Immediate subwindows retain their offset and occurrence mapping.
            for offset in (0,1):
                mapped=defaultdict(list)
                for pi,o in enumerate(parent['occurrences']):
                    hit=lookup.get((o['run_index'],o['start_attack']+offset,length))
                    if hit is not None:
                        child,ci=hit;mapped[child].append([pi,ci])
                for child,pairs in sorted(mapped.items()):
                    target=fams[child]
                    all_parent=len(pairs)==len(parent['occurrences'])
                    all_child=len({p[1] for p in pairs})==len(target['occurrences'])
                    if len(pairs)<2 or not all_parent:
                        continue
                    if len(_edges)>=max_edges:
                        return _edges,True
                    if all_child:
                        target['closed_within_search_bounds']=False
                    _edges.append({'parent_family':parent['family_index'],'child_family':child,
                                   'child_offset':offset,'occurrence_mapping':pairs,
                                   'all_child_occurrences_contained':all_child})
        return _edges,False
    # Longest first, then lexicographic signature. No arbitrary weighted score.
    for (length,intervals,gaps),sites in sorted(index.items(),key=lambda x:(-x[0][0],x[0][1:])):
        if len(sites)<2:
            continue
        independent=_independent([(r,s) for r,s,_ in sites],length)
        if len(independent)<2:
            continue
        memberships+=len(sites)
        if len(families)>=max_families or memberships>max_memberships:
            edges,_over=compute_edges(families)
            return blocked('family_or_membership_budget',window_count=windows,
                           eligible_windows=eligible,family_count=len(families),memberships=memberships)
        fid=len(families)
        sites.sort(key=lambda t:(raw[t[0]][1][t[1]]['onset_tick'],raw[t[0]][0],t[0],t[1]))
        ref_run,ref_start,ref_orientation=sites[0]
        reference=projected[ref_run][ref_start:ref_start+length]
        actual_ref=raw[ref_run][1][ref_start:ref_start+length]
        _rk,_ro,_rr=parrays[ref_run]; _rk=_rk[ref_start:ref_start+length];_ro=_ro[ref_start:ref_start+length];_rr=_rr[ref_start:ref_start+length]
        _raw_ref=rawkeys[ref_run][ref_start:ref_start+length]
        independent=set(independent); members=[]
        for ri,start,orientation in sites:
            notes=raw[ri][1][start:start+length]
            sign=orientation*ref_orientation
            _ck,_co,_cr=parrays[ri]; _ck=_ck[start:start+length];_co=_co[start:start+length];_cr=_cr[start:start+length]
            _off=_ck[0]-sign*_rk[0]
            _A1=_ro[1]-_ro[0];_B1=_co[1]-_co[0]
            _g=gcd(_B1,_A1)
            if any(_ck[q]!=sign*_rk[q]+_off for q in range(length)) or any((_co[q]-_co[0])*_A1!=_B1*(_ro[q]-_ro[0]) for q in range(length)):
                raise ValueError('canonical signature inconsistent with affine evaluator')
            relation={'pitch_affine_offset':_off,'time_scale':[_B1//_g,_A1//_g],
                      'duration_matches_by_attack':[(_cr[q]-_co[q])*_A1==_B1*(_rr[q]-_ro[q]) for q in range(length)]}
            _raw_notes=rawkeys[ri][start:start+length]
            chromatic_offset=_raw_notes[0]-sign*_raw_ref[0]
            residuals=[y-sign*x-chromatic_offset for x,y in zip(_raw_ref,_raw_notes)]
            member={'run_index':ri,'start_attack':start,'line':raw[ri][0],
                    'span_ticks':[notes[0]['onset_tick'],notes[-1]['release_tick']],
                    'note_ids':[n['id'] for n in notes],
                    'pitch_sign':sign,'axis_offset':relation['pitch_affine_offset'],
                    'time_scale':relation['time_scale'],
                    'duration_matches_by_attack':relation['duration_matches_by_attack'],
                    'chromatic_offset':chromatic_offset,'chromatic_residuals':residuals,
                    'independent_support_witness':(ri,start) in independent}
            lookup[ri,start,length]=(fid,len(members));members.append(member)
        shape,_=_canonical(tuple((v>0)-(v<0) for v in intervals))
        families.append({'family_index':fid,'attack_count':length,'intervals_canonical':list(intervals),
                         'gap_proportions':list(gaps),'reference_member_index':0,'occurrences':members,
                         'independent_occurrence_count':len(independent),
                         'distinct_lines':sorted({m['line'] for m in members}),
                         'distinct_pitches_in_reference':len({n['midi_key'] for n in reference}),
                         'rhythm_only_window_count':rhythm_counts[length,gaps],
                         'contour_only_window_count':contour_counts[length,shape],
                         'closed_within_search_bounds':True})
    edges,_over=compute_edges(families)
    if _over:
        return blocked('edge_budget',window_count=windows,family_count=len(families),edges=len(edges))
    if _truncated:
        return blocked('window_budget',window_count=windows,eligible_windows=eligible,memberships=memberships)
    return dict(scope,status='observed',window_count=windows,eligible_windows=eligible,
                memberships=memberships,families=families,containment_edges=edges,
                closed_family_count=sum(f['closed_within_search_bounds'] for f in families),
                max_extent_family_count=sum(f['attack_count']==max_attacks for f in families),
                limits=['no motif boundaries, thematic rank, causal descent or perceptual identity established',
                        'exact affine pitch/time only; no insertion, omission or retrograde in membership',
                        'closure is relative to configured attack lengths and encoded runs'])


def midi_family_runs(lines):
    """Reuse the existing extended-silence boundary policy, not meter bars."""
    return [(line,run) for line,notes in lines.items() for run in split_at_extended_silences(notes)]


def compare_pitch_axes(chromatic, diatonic):
    """Join only identical written windows, not similar family names or ranks."""
    if chromatic['status']!='observed' or diatonic['status']!='observed':
        return {'status':'blocked','reason':'one_or_both_axes_blocked'}
    if chromatic['axis']!='midi_key' or diatonic['axis']!='diatonic_index':
        raise ValueError('expected chromatic and diatonic reports')
    index = {tuple(o['note_ids']): (f['family_index'],i)
             for f in diatonic['families'] for i,o in enumerate(f['occurrences'])}
    links=[]; unmapped=[]
    for f in chromatic['families']:
        mapped=defaultdict(list); missing=[]
        for i,o in enumerate(f['occurrences']):
            hit=index.get(tuple(o['note_ids']))
            if hit is None:
                missing.append(i)
            else:
                fid,j=hit;mapped[fid].append([i,j])
        if missing:
            unmapped.append({'chromatic_family':f['family_index'],'occurrence_indices':missing})
        for fid,pairs in sorted(mapped.items()):
            links.append({'chromatic_family':f['family_index'],'diatonic_family':fid,'occurrence_mapping':pairs,
                          'all_chromatic_occurrences_mapped_here':len(pairs)==len(f['occurrences']),
                          'all_diatonic_occurrences_mapped_here':len(pairs)==len(diatonic['families'][fid]['occurrences'])})
    return {'status':'observed','links':links,'chromatic_occurrences_without_recurrent_diatonic_family':unmapped}
