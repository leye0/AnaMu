"""Sparse internal changes with exact outer anchors; no inferred edit history."""
from collections import defaultdict
from fractions import Fraction


def _rational(x):
    return [x.numerator,x.denominator]


def compare_sparse(a,b,axis,max_edits=2,min_anchors=5):
    """Keep endpoint-anchored hypotheses on a date grid and ordinal path.

    Both endpoints must agree under one affine pitch and time map. Each
    unmatched date or substituted pitch costs one edit on the date grid.
    An ordinal path can instead move an attack (with or without a pitch
    change). The two descriptions are not automatically equivalent.
    """
    if min(len(a),len(b))<min_anchors or abs(len(a)-len(b))>max_edits:
        return []
    da=a[-1]['onset_tick']-a[0]['onset_tick']; db=b[-1]['onset_tick']-b[0]['onset_tick']
    if da<=0 or db<=0:
        return []
    # Both outer attacks must agree under one signed pitch map; this O(1)
    # test rejects most candidate pairs before any date-grid construction.
    if not any(b[-1][axis]==sign*a[-1][axis]+(b[0][axis]-sign*a[0][axis]) for sign in (1,-1)):
        return []
    if any(y['onset_tick']<=x['onset_tick'] for seq in (a,b) for x,y in zip(seq,seq[1:])):
        return []
    required=max(min_anchors,(3*max(len(a),len(b))+3)//4)
    # Integer cross-products avoid rounding or repeated rational calculations.
    dates_a=[(n['onset_tick']-a[0]['onset_tick'])*db for n in a]
    dates_b=[(n['onset_tick']-b[0]['onset_tick'])*da for n in b]
    scale=Fraction(db,da)
    # Shared-date grid by merging the two strictly increasing scaled dates.
    grid=[];_omitted=[];_added=[];_i=_j=0
    while _i<len(dates_a) and _j<len(dates_b):
        if dates_a[_i]==dates_b[_j]:grid.append([_i,_j]);_i+=1;_j+=1
        elif dates_a[_i]<dates_b[_j]:_omitted.append(_i);_i+=1
        else:_added.append(_j);_j+=1
    _omitted.extend(range(_i,len(dates_a)));_added.extend(range(_j,len(dates_b)))
    _grid_viable=len(_omitted)+len(_added)<=max_edits
    out=[]
    for sign in (1,-1):
        offset=b[0][axis]-sign*a[0][axis]
        if b[-1][axis]!=sign*a[-1][axis]+offset:
            continue
        expected=None;actual=None
        def describe(kind,pairs,omitted,added):
            if len(omitted)+len(added)>max_edits:return
            changes=[];anchors=[]
            for i,j in pairs:
                pitch=actual[j]-expected[i]
                time=dates_b[j]-dates_a[i]
                if pitch or time:
                    changes.append({'reference_offset':i,'response_offset':j,
                                    'pitch_residual':pitch,'onset_residual_ticks':_rational(Fraction(time,da))})
                    if len(changes)+len(omitted)+len(added)>max_edits:return
                else:
                    anchors.append([i,j])
            edits=len(changes)+len(omitted)+len(added)
            if not 0<edits<=max_edits or len(anchors)<required or len({a[i][axis] for i,_ in anchors})<2:
                return
            chromatic=b[0]['midi_key']-sign*a[0]['midi_key']
            out.append({'alignment_basis':kind,'pitch_sign':sign,'axis_offset':offset,
                        'time_scale':_rational(scale),'edit_count':edits,'anchor_count':len(anchors),
                        'required_anchor_count':required,'anchors':anchors,'paired_offsets':pairs,
                        'changes':changes,'omitted_reference_offsets':omitted,'added_response_offsets':added,
                        'duration_matches_by_pair':[b[j]['release_tick']-b[j]['onset_tick']==scale*(a[i]['release_tick']-a[i]['onset_tick']) for i,j in pairs],
                        'chromatic_residuals_by_pair':[b[j]['midi_key']-sign*a[i]['midi_key']-chromatic for i,j in pairs]})
        if _grid_viable:
            expected=[sign*n[axis]+offset for n in a];actual=[n[axis] for n in b]
            describe('shared_date_grid',grid,_omitted,_added)
        if len(a)==len(b) and dates_a!=dates_b:
            if expected is None:
                expected=[sign*n[axis]+offset for n in a];actual=[n[axis] for n in b]
            describe('ordinal_attack_path',[[i,i] for i in range(len(a))],[],[])
    return out


def discover_sparse_variants(report,runs,min_attacks=6,max_edits=2,max_windows=60000,
                             max_checks=250000,max_relations=10000):
    """Search closed families against all eligible windows, even singletons.

    Indexed by absolute endpoint interval and attack count, not pitch names
    or presumed key. At least one reference member must be event-disjoint.
    Results never modify strict families or their containment relationships.
    """
    if min_attacks<5 or not 1<=max_edits<=3 or min(max_windows,max_checks,max_relations)<=0:
        raise ValueError('invalid sparse search bounds')
    if not report.get('families'):
        return {'status':'blocked','reason':'strict_families_blocked'}
    axis=report['axis'];runs=list(runs);by_id={n['id']:n for _,ns in runs for n in ns}
    closed=[f for f in report['families'] if f['closed_within_search_bounds'] and f['attack_count']>=min_attacks]
    maximum=report['max_attacks']
    min_length=max(5,min_attacks-max_edits)
    scope={'axis':axis,'min_reference_attacks':min_attacks,'max_edits':max_edits,'max_response_attacks':maximum,
           'max_windows':max_windows,'max_checks':max_checks,'max_relations':max_relations,'eligible_closed_families':len(closed)}
    lengths=sorted({n for f in closed for n in range(max(min_length,f['attack_count']-max_edits),min(maximum,f['attack_count']+max_edits)+1)})
    windows=sum(max(0,len(ns)-n+1) for _,ns in runs for n in lengths)
    relations=[]
    def blocked(reason,**counts):
        return dict(scope,status='blocked',reason=reason,window_count=windows,relations=relations,**counts)
    if windows>max_windows:
        return blocked('window_budget')
    index=defaultdict(list)
    for ri,(line,ns) in enumerate(runs):
        for n in lengths:
            for start in range(len(ns)-n+1):
                index[n,abs(ns[start+n-1][axis]-ns[start][axis])].append((ri,start))
    membership={tuple(o['note_ids']):f['family_index'] for f in report['families'] for o in f['occurrences']}
    checks=0
    for f in closed:
        fid=f['family_index'];a=[by_id[u] for u in f['occurrences'][0]['note_ids']];length=len(a)
        span=abs(a[-1][axis]-a[0][axis]);members=[set(o['note_ids']) for o in f['occurrences']]
        for n in range(max(min_length,length-max_edits),min(maximum,length+max_edits)+1):
            for ri,start in index.get((n,span),()):
                line,ns=runs[ri];b=ns[start:start+n];ids=tuple(x['id'] for x in b)
                if membership.get(ids)==fid:
                    continue
                checks+=1
                if checks>max_checks:
                    return blocked('check_budget',checks=checks)
                options=compare_sparse(a,b,axis,max_edits)
                if not options:
                    continue
                shared=set(ids)
                witness=next((i for i,m in enumerate(members) if not m&shared),None)
                if witness is None:
                    continue
                if len(relations)>=max_relations:
                    return blocked('relation_budget',checks=checks)
                relations.append({'reference_family':fid,'reference_member_index':0,
                                  'response_strict_family':membership.get(ids),'response_line':line,
                                  'response_note_ids':list(ids),'response_span_ticks':[b[0]['onset_tick'],b[-1]['release_tick']],
                                  'disjoint_reference_member_index':witness,'alternatives':options})
    return dict(scope,status='observed',window_count=windows,checks=checks,relations=relations,
                limits=['both outer attacks conserved under one affine map; at least five and three quarters exact joint anchors',
                        'date-grid and ordinal hypotheses independent; no edit chronology or perceptual identity',
                        'closed representatives only, contiguous windows, no inferred path through chords or missing endpoints',
                        'response lengths bounded by strict search; strict membership unchanged'])


def summarize_sparse(report):
    return {**{k:v for k,v in report.items() if k!='relations'},
            'relation_count':len(report['relations']) if isinstance(report.get('relations'),list) else None}
