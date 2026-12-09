"""Bounded companion-extent and ornament comparisons using shared reduction edges."""
from collections import Counter
from itertools import combinations
from .score_companions import _windows, _axis, _encounters, _compare
from .counterpoint_associations import _reference_fragments


def companion_extent_context(spines, entries, associations, reduction, reference_ids, *, minimum=4, max_checks=100000, max_results=5000):
    lookup={n['id']:(line,n) for line,ns in spines.items() for n in ns if n['kind']=='note'}
    if not associations['search_complete_under_contract'] or reduction['status']!='observed':
        return {'status':'blocked','reason':'incomplete_source_search','occurrences':[],'variants':[]}
    eligible={}
    for i,e in enumerate(entries):
        if not e['complete']:continue
        ids=e['best'].get('realization_note_ids',e['best']['note_ids'])
        if not ids or any(u not in lookup or lookup[u][0]!=e['line'] for u in ids):continue
        ns=[lookup[u][1] for u in ids]
        if any(x['release_tick']>y['onset_tick'] for x,y in zip(ns,ns[1:])):continue
        a,z=e['best']['span_ticks']
        if any(not a<=n['onset_tick']<n['release_tick']<=z for n in ns):continue
        eligible[i]=(e,ns,list(_windows(spines,e['line'],a,z,3)))
    members={u for e in entries if e['complete'] for u in e['best'].get('realization_note_ids',e['best']['note_ids'])}
    refs=[lookup[u][1] for u in reference_ids if u in lookup]
    def derivation(ns):
        if len(refs)!=len(reference_ids) or len(refs)<3:return None
        cover=set()
        for axis in ('midi_key','diatonic_index'):
            _,offsets=_reference_fragments(_axis(refs,axis),_axis(ns,axis),3)
            cover.update(offsets)
        return sorted(cover)
    def extent(i,line,ids):
        e,subject,windows=eligible[i]; ns=[lookup[u][1] for u in ids]
        a,z=e['best']['span_ticks']; start,end=ns[0]['onset_tick'],ns[-1]['release_tick']
        choices=[]
        for l,w in windows:
            if l!=line:continue
            positions={n['id']:k for k,n in enumerate(w)}
            if all(u in positions for u in ids):
                x,y=positions[ids[0]],positions[ids[-1]]
                choices.append({'preceding_ids':[n['id'] for n in w[:x]],'following_ids':[n['id'] for n in w[y+1:]],
                                'window_span_ticks':[w[0]['onset_tick'],w[-1]['release_tick']]})
        return {'entry_index':i,'line':line,'note_ids':ids,'span_ticks':[start,end],
                'entry_relative_span_ticks':[start-e['start_tick'],end-e['start_tick']],
                'entry_span_ticks':[a,z],'distance_from_entry_start_ticks':start-a,
                'distance_to_entry_end_ticks':z-end,'contiguous_window_extensions':choices,
                'reference_fragment_attack_offsets':derivation(ns),
                'other_complete_entry_note_ids':[u for u in ids if u in members],
                'pitches':[n['midi_key'] for n in ns]}
    occurrences=[];seen=set()
    for a in associations['associations']:
        for i,line,ids in zip(a['entry_indices'],a['companion_lines'],a['companion_note_ids']):
            k=(i,line,tuple(ids))
            if k not in seen and i in eligible:
                seen.add(k);occurrences.append(extent(i,line,ids))
    edges={(tuple(e['anchor_ids']),tuple(e['interior_ids'])):e for g in reduction['graphs'] for e in g['skip_edges']}
    variants=[]; checks=0;seen_variants=set()
    for (ia,(ea,sa,wa)),(ib,(eb,sb,wb)) in combinations(eligible.items(),2):
        ta,tb=ea['start_tick'],eb['start_tick']
        if ta==tb:continue
        for la,na in wa:
            for lb,nb in wb:
                ai={n['onset_tick']-ta:i for i,n in enumerate(na)}
                bi={n['onset_tick']-tb:i for i,n in enumerate(nb)}
                common=sorted(ai.keys()&bi.keys())
                for x,y in zip(common,common[1:]):
                    checks+=1
                    if checks>max_checks:return {'status':'blocked','reason':'check_budget','checks':checks,'occurrences':[],'variants':[]}
                    i,j,k,l=ai[x],ai[y],bi[x],bi[y]
                    if (j-i==1)==(l-k==1):continue
                    a_more=j-i>1
                    rich=na if a_more else nb; p,q=(i,j) if a_more else (k,l)
                    skipped=tuple(n['id'] for n in rich[p+1:q])
                    edge=edges.get(((rich[p]['id'],rich[q]['id']),skipped))
                    if edge is None:continue
                    for axis in ('midi_key','diatonic_index'):
                        shift=nb[k][axis]-na[i][axis]
                        if nb[l][axis]-na[j][axis]!=shift:continue
                        def matches(a,b):
                            return nb[b]['onset_tick']-tb==na[a]['onset_tick']-ta and nb[b][axis]-na[a][axis]==shift
                        left_a,left_b=i,k
                        while left_a>0 and left_b>0 and matches(left_a-1,left_b-1):
                            left_a-=1;left_b-=1
                        right_a,right_b=j,l
                        while right_a+1<len(na) and right_b+1<len(nb) and matches(right_a+1,right_b+1):
                            right_a+=1;right_b+=1
                        a=na[left_a:right_a+1];b=nb[left_b:right_b+1]
                        count=min(len(a),len(b))
                        if count<minimum:continue
                        ids_a=[n['id'] for n in a];ids_b=[n['id'] for n in b]
                        if ({n['id'] for n in sa}|set(ids_a))&({n['id'] for n in sb}|set(ids_b)):continue
                        key=(ia,ib,tuple(ids_a),tuple(ids_b),axis)
                        if key in seen_variants:continue
                        seen_variants.add(key)
                        va,vb=_encounters(sa,a,ta),_encounters(sb,b,tb)
                        relation=_compare(va,vb)
                        if not relation['shared_coactive_ticks']:continue
                        if len(variants)>=max_results:return {'status':'blocked','reason':'result_budget','checks':checks,'occurrences':[],'variants':[]}
                        variants.append({'entry_indices':[ia,ib],'companion_lines':[la,lb],
                            'axis':axis,'axis_shift':shift,'matched_retained_attacks':count,
                            'elaborated_side':0 if a_more else 1,'reduction_edge':edge,
                            'occurrences':[extent(ia,la,ids_a),extent(ib,lb,ids_b)],
                            'encounters':[va,vb],'disposition':relation,
                            'boundary_contract':'single local skip supported by shared reduction; exterior matching attacks at identical entry-relative dates'})
    return {'status':'observed','checks':checks,'exact_occurrence_count':len(occurrences),
            'variant_count':len(variants),'variant_axis_counts':dict(Counter(x['axis'] for x in variants)),
            'variant_role_counts':dict(Counter(x['reduction_edge']['role'] for x in variants)),
            'occurrences':occurrences,'variants':variants,
            'limits':['declared entry extent; local windows do not establish full countersubject boundaries',
                      'one reduction edge per variant, not arbitrary edit distance',
                      'no obligatory or independent countersubject inferred from absent exact fragments']}
