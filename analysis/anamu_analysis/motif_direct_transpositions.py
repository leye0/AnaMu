"""Maximal direct pitch translations, with timing as an independent invariant."""
from collections import Counter
from fractions import Fraction


def _rational(value):
    return [value.numerator, value.denominator]


def direct_transpositions(runs, axis='midi_key', min_attacks=3, max_pair_checks=2000000,
                          max_pairs=20000, max_evidence_attacks=2000000):
    """Enumerate all maximal direct translations of contiguous encoded runs.

    Two bases: exact directed pitch intervals alone, or the same intervals
    with proportional positive onset gaps. Neither basis bounds motif length.
    Every eligible subwindow is recoverable by restriction of a maximal pair.
    Run boundaries are supplied by the caller, not inferred as phrases.
    """
    if axis not in ('midi_key','diatonic_index') or min_attacks<3 or min(max_pair_checks,max_pairs,max_evidence_attacks)<=0:
        raise ValueError('invalid direct transposition bounds')
    runs=sorted(((line,list(ns)) for line,ns in runs if ns),key=lambda r:(r[0],r[1][0]['onset_tick'],r[1][0]['id']))
    count=sum(len(ns) for _,ns in runs)
    checks=count*(count-1)//2
    scope=dict(axis=axis,min_attacks=min_attacks,max_pair_checks=max_pair_checks,max_pairs=max_pairs,
               max_evidence_attacks=max_evidence_attacks,attack_count=count,run_count=len(runs),pair_checks_required=checks)
    def blocked(reason,**details):
        return dict(scope,status='blocked',reason=reason,**details)
    ids=[n['id'] for _,ns in runs for n in ns]
    if len(ids)!=len(set(ids)):
        return blocked('reused_note_identifiers')
    if any(n.get(axis) is None or n.get('midi_key') is None for _,ns in runs for n in ns):
        return blocked('missing_pitch_coordinate')
    if any(n.get('release_tick') is None or n['release_tick']<=n['onset_tick'] for _,ns in runs for n in ns):
        return blocked('invalid_key_interval')
    if any(x['release_tick']>y['onset_tick'] for _,ns in runs for x,y in zip(ns,ns[1:])):
        return blocked('non_monophonic_run')
    if checks>max_pair_checks:
        return blocked('pair_check_budget')
    descriptors=[];index=[]
    for line,ns in runs:
        pitch=[n[axis] for n in ns];dates=[n['onset_tick'] for n in ns]
        gaps=[b-a for a,b in zip(dates,dates[1:])]
        descriptors.append(([b-a for a,b in zip(pitch,pitch[1:])],gaps))
        index.append({'line':line,'note_ids':[n['id'] for n in ns]})
    pairs=[];evidence=0
    for ri,(line,a) in enumerate(runs):
        ia,ga=descriptors[ri]
        for rj in range(ri,len(runs)):
            other,b=runs[rj];ib,gb=descriptors[rj]
            na,nb=len(ia),len(ib)
            next_p=[0]*(nb+1);next_t=[0]*(nb+1)
            for i in range(na-1,-1,-1):
                p=[0]*(nb+1);t=[0]*(nb+1)
                for j in range(i+1 if ri==rj else 0,nb):
                    if ia[i]!=ib[j]:
                        continue
                    p[j]=1+next_p[j+1]
                    t[j]=1+(next_t[j+1] if i+1<na and j+1<nb and ga[i]*gb[j+1]==gb[j]*ga[i+1] else 0)
                    left=i>0 and j>0 and ia[i-1]==ib[j-1]
                    left_time=left and ga[i-1]*gb[j]==gb[j-1]*ga[i]
                    for basis,k,extend_left in (('pitch_only',p[j]+1,left),('pitch_and_proportional_attacks',t[j]+1,left_time)):
                        if k<min_attacks or extend_left:
                            continue
                        if len(pairs)>=max_pairs:
                            return blocked('pair_output_budget',pairs_found_at_least=len(pairs)+1)
                        evidence+=k
                        if evidence>max_evidence_attacks:
                            return blocked('evidence_budget',evidence_attacks_at_least=evidence)
                        aa=a[i:i+k];bb=b[j:j+k]
                        offsets=[y['midi_key']-x['midi_key'] for x,y in zip(aa,bb)]
                        written=[y['diatonic_index']-x['diatonic_index'] for x,y in zip(aa,bb)] if all(n.get('diatonic_index') is not None for n in aa+bb) else None
                        scale=Fraction(gb[j],ga[i])
                        proportional=t[j]+1>=k
                        def residuals(values):
                            return dict(sorted(Counter(v-values[0] for v in values).items())) if values is not None else None
                        pairs.append(dict(basis=basis,reference_run=ri,response_run=rj,reference_start=i,response_start=j,
                            attack_count=k,axis_offset=bb[0][axis]-aa[0][axis],constant_pitch=all(x[axis]==aa[0][axis] for x in aa),
                            chromatic_offset=offsets[0],chromatic_residual_counts=residuals(offsets),
                            diatonic_offset=written[0] if written is not None else None,diatonic_residual_counts=residuals(written),
                            time_scale=_rational(scale) if proportional else None,
                            duration_matches=sum(y['release_tick']-y['onset_tick']==scale*(x['release_tick']-x['onset_tick']) for x,y in zip(aa,bb)) if proportional else None,
                            event_disjoint=ri!=rj or i+k<=j,
                            reference_span_ticks=[aa[0]['onset_tick'],aa[-1]['release_tick']],response_span_ticks=[bb[0]['onset_tick'],bb[-1]['release_tick']]))
                next_p,next_t=p,t
    pairs.sort(key=lambda x:(-x['attack_count'],x['reference_run'],x['reference_start'],x['response_run'],x['response_start'],x['basis']))
    return dict(scope,status='observed',runs=index,pairs=pairs,counts=dict(Counter(x['basis'] for x in pairs)),
                evidence_attacks=evidence,limits=['direct translations only; no contour-only or approximate identity',
                   'pitch-only equality does not establish rhythmic equality; proportional onsets and gates independent',
                   'generic written intervals are not inferred from MIDI or a key',
                   'all subwindows recoverable; no inferred boundaries, tonal function or perceptual identity'])


def summarize_transpositions(report):
    return {**{k:v for k,v in report.items() if k not in ('runs','pairs')},
            'pair_count':len(report['pairs']) if report['status']=='observed' else None}


def score_direct_transposition_reports(score, **bounds):
    from .kern_io import monophonic_runs
    runs=[(line,run) for line,events in score['spines'].items() for run in monophonic_runs(events)]
    return [direct_transpositions(runs,axis,**bounds) for axis in ('midi_key','diatonic_index')]
