"""Bridge strict families without turning approximate similarity into membership."""
from collections import defaultdict
from fractions import Fraction
from itertools import combinations
from math import gcd


def _signature(notes, axis):
    intervals = tuple(b[axis]-a[axis] for a,b in zip(notes,notes[1:]))
    gaps = tuple(b['onset_tick']-a['onset_tick'] for a,b in zip(notes,notes[1:]))
    if not any(intervals) or min(gaps)<=0:
        return None
    mirror=tuple(-v for v in intervals)
    canonical,orientation=(intervals,1) if intervals<=mirror else (mirror,-1)
    divisor=gcd(*gaps[1:])
    return (len(notes),canonical,tuple(x//divisor for x in gaps[1:])),orientation


def _fraction(x):
    return [x.numerator,x.denominator]


def _rat2(num,den):
    g=gcd(num,den);num//=g;den//=g
    return [-num,-den] if den<0 else [num,den]


def _notes(member, by_id):
    return [by_id[u] for u in member['note_ids']]


def _head_relation(a,b,axis,sign):
    scale=Fraction(b[2]['onset_tick']-b[1]['onset_tick'],a[2]['onset_tick']-a[1]['onset_tick'])
    delta=Fraction(b[1]['onset_tick']-b[0]['onset_tick'])-scale*(a[1]['onset_tick']-a[0]['onset_tick'])
    if not delta:
        return None
    if any(seq[0]['release_tick']!=seq[1]['onset_tick'] for seq in (a,b)):
        return None
    offset=b[0][axis]-sign*a[0][axis]
    if any(y[axis]!=sign*x[axis]+offset for x,y in zip(a,b)):
        return None
    if any(y['onset_tick']-b[1]['onset_tick']!=scale*(x['onset_tick']-a[1]['onset_tick']) for x,y in zip(a[1:],b[1:])):
        return None
    chromatic=b[0]['midi_key']-sign*a[0]['midi_key']
    return {'pitch_sign':sign,'axis_offset':offset,'body_time_scale':_fraction(scale),
            'first_gap_change_ticks':_fraction(delta),
            'head_change':'lengthened' if delta>0 else 'shortened',
            'head_gap_ticks':[a[1]['onset_tick']-a[0]['onset_tick'],b[1]['onset_tick']-b[0]['onset_tick']],
            'body_duration_matches':[y['release_tick']-y['onset_tick']==scale*(x['release_tick']-x['onset_tick']) for x,y in zip(a[1:],b[1:])],
            'chromatic_residuals':[y['midi_key']-sign*x['midi_key']-chromatic for x,y in zip(a,b)]}


def _anchor_relations(short,long,axis):
    """Full shorter path, same first anchor, one affine time/pitch relation."""
    origin_a,origin_b=short[0]['onset_tick'],long[0]['onset_tick']
    dates={n['onset_tick']-origin_b:i for i,n in enumerate(long)}
    gap=short[1]['onset_tick']-origin_a
    results=[]
    for sign in (1,-1):
        offset=long[0][axis]-sign*short[0][axis]
        for second in long[1:]:
            if second[axis]!=sign*short[1][axis]+offset:
                continue
            _p,_q=_rat2(second['onset_tick']-origin_b,gap)
            mapping=[]
            for n in short:
                _num=_p*(n['onset_tick']-origin_a)
                if _num%_q:
                    break
                i=dates.get(_num//_q)
                if i is None or long[i][axis]!=sign*n[axis]+offset:
                    break
                mapping.append(i)
            if len(mapping)!=len(short):
                continue
            used=set(mapping)
            internal=[i for i in range(1,mapping[-1]) if i not in used]
            if not internal:
                continue
            chromatic=long[0]['midi_key']-sign*short[0]['midi_key']
            results.append({'pitch_sign':sign,'axis_offset':offset,'time_scale':[_p,_q],
                            'anchor_mapping':[[i,j] for i,j in enumerate(mapping)],
                            'internal_addition_offsets':internal,
                            'trailing_addition_offsets':list(range(mapping[-1]+1,len(long))),
                            'anchor_duration_matches':[(long[j]['release_tick']-long[j]['onset_tick'])*_q==_p*(short[i]['release_tick']-short[i]['onset_tick']) for i,j in enumerate(mapping)],
                            'chromatic_residuals':[long[j]['midi_key']-sign*short[i]['midi_key']-chromatic for i,j in enumerate(mapping)]})
    return results


def bridge_families(report,runs,min_head_attacks=5,max_windows=60000,max_head_checks=60000,
                    max_family_pairs=100000,max_relations=20000):
    """Compare closed-family representatives; preserve strict membership.

    Head variants may be singletons. For densification, every anchor of the
    shorter family must match from the first attack; no arbitrary LCS score.
    Each stage has a separate budget and never silently truncates evidence.
    """
    if min_head_attacks<3 or min(max_windows,max_head_checks,max_family_pairs,max_relations)<=0:
        raise ValueError('invalid family bridge bounds')
    if not report.get('families'):
        return {'status':'blocked','reason':'strict_families_blocked'}
    axis=report['axis']; runs=list(runs)
    by_id={n['id']:n for _,ns in runs for n in ns}
    closed=[f for f in report['families'] if f['closed_within_search_bounds']]
    reps={f['family_index']:_notes(f['occurrences'][0],by_id) for f in closed}
    membership={tuple(o['note_ids']):f['family_index'] for f in report['families'] for o in f['occurrences']}
    scope={'axis':axis,'closed_family_count':len(closed),'min_head_attacks':min_head_attacks,
           'max_windows':max_windows,'max_head_checks':max_head_checks,
           'max_family_pairs':max_family_pairs,'max_relations':max_relations}
    seeds=defaultdict(list)
    for f in closed:
        fid=f['family_index']; a=reps[fid]
        if len(a)>=min_head_attacks:
            sig=_signature(a,axis)
            if sig: seeds[sig[0]].append((fid,sig[1]))
    lengths=sorted({k[0] for k in seeds})
    windows=sum(max(0,len(ns)-l+1) for _,ns in runs for l in lengths)
    head=[]; checks=0; head_status='observed'
    _run_arrays=[([n[axis] for n in ns],[n['onset_tick'] for n in ns]) for _,ns in runs]
    _run_diffs=[([y-x for x,y in zip(ks,ks[1:])],[y-x for x,y in zip(os_,os_[1:])]) for ks,os_ in _run_arrays]
    if windows>max_windows:
        head_status='blocked_window_budget'
    else:
        for _ri,(line,ns) in enumerate(runs):
            _idiff,_odiff=_run_diffs[_ri]
            if head_status!='observed': break
            for l in lengths:
                if head_status!='observed': break
                for start in range(len(ns)-l+1):
                    b=ns[start:start+l]
                    _intervals=tuple(_idiff[start:start+l-1]);_gaps=tuple(_odiff[start:start+l-1])
                    if not any(_intervals) or min(_gaps)<=0: continue
                    _mirror=tuple(-v for v in _intervals)
                    _canon,_orient=(_intervals,1) if _intervals<=_mirror else (_mirror,-1)
                    _div=gcd(*_gaps[1:])
                    sig=((l,_canon,tuple(x//_div for x in _gaps[1:])),_orient)
                    ids=tuple(n['id'] for n in b)
                    for fid,orient in seeds.get(sig[0],()):
                        if membership.get(ids)==fid: continue
                        checks+=1
                        if checks>max_head_checks:
                            head_status='blocked_check_budget'; break
                        relation=_head_relation(reps[fid],b,axis,orient*sig[1])
                        if relation is None: continue
                        if len(head)>=max_relations:
                            head_status='blocked_relation_budget'; break
                        shared=set(ids)
                        overlaps=[i for i,o in enumerate(report['families'][fid]['occurrences']) if shared.intersection(o['note_ids'])]
                        head.append(dict(relation,reference_family=fid,response_strict_family=membership.get(ids),
                            response_line=line,response_note_ids=list(ids),response_span_ticks=[b[0]['onset_tick'],b[-1]['release_tick']],
                            overlapping_reference_member_indices=overlaps))
                    if head_status!='observed': break
    pairs=enumerated=0; anchors=[]; anchor_status='observed'
    for fa,fb in combinations(closed,2):
        enumerated+=1
        if enumerated>max_family_pairs:
            anchor_status='blocked_pair_budget'; break
        if fa['attack_count']==fb['attack_count']: continue
        s,l=sorted((fa,fb),key=lambda f:f['attack_count'])
        if l['attack_count']>2*s['attack_count']: continue
        pairs+=1
        a,b=reps[s['family_index']],reps[l['family_index']]
        options=_anchor_relations(a,b,axis)
        if options:
            # Require an event-disjoint support pair, but do not infer a history.
            witness=next(([i,j] for i,x in enumerate(s['occurrences']) for j,y in enumerate(l['occurrences'])
                          if not set(x['note_ids']).intersection(y['note_ids'])),None)
            if witness is None: continue
            if len(anchors)>=max_relations:
                anchor_status='blocked_relation_budget'; break
            anchors.append({'short_family':s['family_index'],'long_family':l['family_index'],'disjoint_support_member_indices':witness,
                            'alternatives':options})
    return dict(scope,status='observed' if head_status==anchor_status=='observed' else 'partial_blocked',
                head={'status':head_status,'window_count':windows,'checks':checks,'relations':head},
                densification={'status':anchor_status,'checked_family_pairs':pairs,'enumerated_family_pairs':enumerated,'relations':anchors},
                limits=['strict membership unchanged; links are not equivalence or causal lineage',
                        'head gap variation requires contiguous first gate; suffix exact in pitch and proportional onset',
                        'densification requires first-anchored full shorter path, at least one internal addition and length ratio at most two',
                        'closed families only; no substitutions, omitted first anchor, or perceived motif boundary established'])


def summarize_bridges(report):
    if report['status']=='blocked':
        return dict(report)
    return {**{k:v for k,v in report.items() if k not in ('head','densification')},
            **{stage:{**{k:v for k,v in report[stage].items() if k!='relations'},
                      'relation_count':len(report[stage]['relations']) if isinstance(report[stage].get('relations'),list) else None}
               for stage in ('head','densification')}}


def has_bridge_evidence(report):
    return any(report.get(stage,{}).get('relations') for stage in ('head','densification'))
