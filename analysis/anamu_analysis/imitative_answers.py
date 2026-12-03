"""Delayed imitative relations on encoded attack positions, not inferred voices."""
from collections import defaultdict, Counter
from fractions import Fraction
from math import gcd
from bisect import bisect_right


def _rhythm(positions):
    gaps=[b[0]['onset_tick']-a[0]['onset_tick'] for a,b in zip(positions,positions[1:])]
    if not gaps or min(gaps)<=0:
        return None
    divisor=gcd(*gaps)
    return tuple(g//divisor for g in gaps)


def _compare(reference, positions, minimum, head_limit, max_alternatives):
    """Maximal prefix per fixed map and member path; retain ambiguity explicitly."""
    if min(len(reference),len(positions))<minimum or len({n['midi_key'] for n in reference[:minimum]})<2:
        return []
    a0,b0=reference[0]['onset_tick'],positions[0][0]['onset_tick']
    da=reference[1]['onset_tick']-a0;db=positions[1][0]['onset_tick']-b0
    if da<=0 or db<=0:
        return []
    scale=Fraction(db,da)
    length=0
    for a,p in zip(reference,positions):
        if (a['onset_tick']-a0)*scale!=p[0]['onset_tick']-b0:
            break
        length+=1
    if length<minimum:
        return []
    rules=[]
    for axis in ('midi_key','diatonic_index'):
        if not all(n.get(axis) is not None for n in reference[:length]) or not all(n.get(axis) is not None for p in positions[:length] for n in p):
            continue
        for shift in sorted({n[axis]-reference[0][axis] for n in positions[0]}):
            rules.append((axis,shift,None,0))
        if axis=='diatonic_index':
            for shift in sorted({n[axis]-reference[head_limit][axis] for n in positions[head_limit]}):
                if shift%7 not in (3,4):
                    continue
                delta=1 if shift%7==3 else -1
                for h in range(head_limit):
                    rules.append((axis,shift,h,delta))
    results=[]; expansions=0
    for axis,shift,changed,delta in rules:
        paths=[()]
        finished=[]
        for i,(a,p) in enumerate(zip(reference[:length],positions[:length])):
            expected=a[axis]+shift+(delta if i==changed else 0)
            choices=[n for n in p if n[axis]==expected]
            if not choices:
                finished=paths
                break
            expansions+=len(paths)*len(choices)
            if expansions>max_alternatives:
                return None
            paths=[path+(n,) for path in paths for n in choices]
        else:
            finished=paths
        for path in finished:
            if len(path)<minimum:
                continue
            count=len(path); source=reference[:count]
            chromatic=[b['midi_key']-a['midi_key'] for a,b in zip(source,path)]
            generic=[b['diatonic_index']-a['diatonic_index'] for a,b in zip(source,path)] if all(n.get('diatonic_index') is not None for n in list(source)+list(path)) else None
            if changed is not None:
                # A perfect fourth/fifth exchange is narrower than arbitrary
                # one-note similarity. The body may have chromatic inflections.
                body=chromatic[head_limit:]
                expected_pc=5 if shift%7==3 else 7
                altered_pc=7 if expected_pc==5 else 5
                if chromatic[changed]%12!=altered_pc or not body or sum(d%12==expected_pc for d in body)*2<len(body):
                    continue
            kind='fourth_fifth_head_exchange' if changed is not None else 'constant_chromatic_translation' if axis=='midi_key' else 'constant_written_translation'
            results.append(dict(kind=kind,axis=axis,axis_shift=shift,adapted_attack_offset=changed,
                adapted_degree_delta=delta,time_scale=[scale.numerator,scale.denominator],matched_attacks=count,
                reference_complete=count==len(reference),initial_chromatic_shift=chromatic[0],
                span_overlap_ticks=max(0,min(source[-1]['release_tick'],path[-1]['release_tick'])-max(a0,b0)),reference_note_ids=[n['id'] for n in source],
                response_note_ids=[n['id'] for n in path],chromatic_offsets=chromatic,written_offsets=generic,
                source_span_ticks=[a0,source[-1]['release_tick']],response_span_ticks=[b0,path[-1]['release_tick']],
                duration_matches=[b['release_tick']-b['onset_tick']==scale*(a['release_tick']-a['onset_tick']) for a,b in zip(source,path)],
                simultaneous_response_members=[dict(attack_offset=i,selected_note_id=n['id'],other_note_ids=[x['id'] for x in positions[i] if x['id']!=n['id']]) for i,n in enumerate(path) if len(positions[i])>1],
                tonal_function='not_established'))
    return results


def _validate(minimum,head_limit,max_checks,max_results,max_alternatives):
    if not 1<=head_limit<minimum or minimum<3 or min(max_checks,max_results,max_alternatives)<=0:
        raise ValueError('invalid imitation bounds')


def _valid_positions(positions_by_line):
    ids=set()
    for ps in positions_by_line.values():
        previous=None
        for p in ps:
            if not p:
                return False
            tick=p[0]['onset_tick']
            if previous is not None and tick<=previous:
                return False
            previous=tick
            for n in p:
                if n['id'] in ids or n['onset_tick']!=tick or n['release_tick']<=tick or n.get('midi_key') is None:
                    return False
                ids.add(n['id'])
    return True


def _context(rows,frames):
    if frames is None:
        return {}
    frames=sorted(frames,key=lambda f:f['span'][0]); dates=[f['span'][0] for f in frames];support={}
    for row in rows:
        for rel in row['comparisons']:
            for span in (rel['source_span_ticks'],rel['response_span_ticks']):
                tick=span[0];key=str(tick)
                if key not in support:
                    i=bisect_right(dates,tick)-1
                    f=frames[i] if i>=0 and tick<frames[i]['span'][1] else None
                    support[key]=dict(span_ticks=f['span'],keys=f['keys'],note_ids=f['ids']) if f else None
    return support


def _report(scope,rows,checks,frames):
    return dict(scope,status='observed',pair_checks=checks,relations=rows,
        kinds=dict(Counter(c['kind'] for row in rows for c in row['comparisons'])),support_by_tick=_context(rows,frames),
        limits=['encoded positions only; no inferred voice through chords','one head fourth/fifth exchange at most, not arbitrary tonal adaptation',
                'proportional attack dates; gates compared independently','subject boundaries, tonal function and historical imitation not established'])


def reference_answers(reference,positions_by_line,reference_line,minimum=6,head_limit=4,allow_chords=True,
                      max_checks=100000,max_results=10000,max_alternatives=20000,frames=None):
    """Compare full selected model without supplying a second response template."""
    _validate(minimum,head_limit,max_checks,max_results,max_alternatives)
    scope=dict(mode='selected_reference',minimum=minimum,head_limit=head_limit,reference_attacks=len(reference),max_checks=max_checks,max_results=max_results,max_alternatives=max_alternatives)
    if not _valid_positions(positions_by_line) or not _valid_positions({'reference':[[n] for n in reference]}):
        return dict(scope,status='blocked',reason='invalid_attack_positions')
    rows=[];checks=0;count=0
    if len(reference)<minimum:
        return dict(scope,status='not_applicable',reason='reference_below_minimum')
    signature=_rhythm([[n] for n in reference[:minimum]])
    if signature is None:
        return dict(scope,status='not_applicable',reason='nonpositive_reference_gaps')
    for line,positions in positions_by_line.items():
        for j in range(len(positions)-len(reference)+1):
            target=positions[j:j+len(reference)]
            if target[0][0]['onset_tick']<=reference[0]['onset_tick'] or (not allow_chords and any(len(p)>1 for p in target)):
                continue
            if _rhythm(target[:minimum])!=signature:
                continue
            checks+=1
            if checks>max_checks:
                return dict(scope,status='blocked',reason='pair_check_budget',pair_checks=checks)
            options=_compare(reference,target,minimum,head_limit,max_alternatives)
            if options is None:
                return dict(scope,status='blocked',reason='alternative_budget',pair_checks=checks)
            options=[c for c in options if c['reference_complete']]
            if options:
                count+=len(options)
                if count>max_results:
                    return dict(scope,status='blocked',reason='result_budget',pair_checks=checks)
                rows.append(dict(source_line=reference_line,response_line=line,source_start_tick=reference[0]['onset_tick'],response_start_tick=target[0][0]['onset_tick'],comparisons=options))
    return _report(scope,rows,checks,frames)


def autonomous_imitations(positions_by_line,minimum=6,maximum=64,head_limit=4,max_checks=250000,
                          max_results=20000,max_alternatives=20000,max_windows=60000,frames=None):
    """Every seed start, distinct lines and strictly delayed target; no subject supplied.

    Maximal prefixes within the declared extent, not a unique segmentation.
    Source windows stop at groups; response groups preserve all member paths.
    """
    _validate(minimum,head_limit,max_checks,max_results,max_alternatives)
    if maximum<minimum or max_windows<=0:
        raise ValueError('invalid imitation window bounds')
    scope=dict(mode='autonomous',minimum=minimum,maximum=maximum,head_limit=head_limit,max_checks=max_checks,max_results=max_results,max_alternatives=max_alternatives,max_windows=max_windows)
    if not _valid_positions(positions_by_line):
        return dict(scope,status='blocked',reason='invalid_attack_positions')
    windows=sum(max(0,len(ps)-minimum+1) for ps in positions_by_line.values())
    if windows>max_windows:
        return dict(scope,status='blocked',reason='window_budget',window_count=windows)
    index=defaultdict(lambda: defaultdict(list))
    for line,ps in positions_by_line.items():
        for i in range(len(ps)-minimum+1):
            sig=_rhythm(ps[i:i+minimum])
            if sig is not None:
                index[sig][line].append((ps[i][0]['onset_tick'],i))
    rows=[];checks=0;count=0
    for groups in index.values():
        for line,sites in groups.items():
            for tick,i in sites:
                ps=positions_by_line[line];ref=[]
                for p in ps[i:i+maximum]:
                    if len(p)!=1:
                        break
                    ref.append(p[0])
                if len(ref)<minimum:
                    continue
                for other,targets in groups.items():
                    if other==line:
                        continue
                    for k in range(bisect_right(targets,(tick,float('inf'))),len(targets)):
                        later,j=targets[k]
                        checks+=1
                        if checks>max_checks:
                            return dict(scope,status='blocked',reason='pair_check_budget',pair_checks=checks)
                        options=_compare(ref,positions_by_line[other][j:j+maximum],minimum,head_limit,max_alternatives)
                        if options is None:
                            return dict(scope,status='blocked',reason='alternative_budget',pair_checks=checks)
                        if options:
                            for c in options:
                                c['searched_source_extent_reached']=c.pop('reference_complete')
                                c['source_window_attacks']=len(ref)
                                c['source_extent_limit']='configured_maximum' if len(ref)==maximum else 'next_group' if i+len(ref)<len(ps) else 'encoded_line_end'
                            count+=len(options)
                            if count>max_results:
                                return dict(scope,status='blocked',reason='result_budget',pair_checks=checks)
                            rows.append(dict(source_line=line,response_line=other,source_start_tick=tick,response_start_tick=later,
                                delay_ticks=later-tick,comparisons=options))
    rows.sort(key=lambda r:(r['source_start_tick'],r['response_start_tick'],r['source_line'],r['response_line']))
    return _report(dict(scope,window_count=windows),rows,checks,frames)


def summarize_imitations(report):
    return dict({k:v for k,v in report.items() if k not in ('relations','support_by_tick','arrival_context')},
                pair_count=len(report['relations']) if report['status']=='observed' else None,
                support_tick_count=len(report.get('support_by_tick',{})) if report['status']=='observed' else None,
                arrival_context_count=len(report.get('arrival_context',[])) if report['status']=='observed' else None)


def attach_arrival_context(report, frames, arrivals):
    """Attach existing tonal-arrival candidates, not a key or answer verdict.

    The nearest preceding date and all dates in the realized span remain
    separate. Competing readings at a date are kept; a distant arrival is
    not treated as a local tonic. No evidence is synthesized from pitches.
    """
    if report['status']!='observed':
        return report
    records=[]
    for a in arrivals:
        before,after=frames[a['anchor_index']],frames[a['arrival_index']]
        records.append(dict(arrival_tick=after['span'][0],candidate_tonic_pc=a['candidate_tonic_pc'],
                            tonic_modes=a['tonic_modes'],dominant_quality=a['dominant_quality'],relation=a['relation'],
                            anchor_note_ids=before['ids'],arrival_note_ids=after['ids']))
    records.sort(key=lambda a:a['arrival_tick'])
    dates=[a['arrival_tick'] for a in records]
    for row in report['relations']:
        for c in row['comparisons']:
            for role in ('source','response'):
                start,end=c[role+'_span_ticks']
                first=bisect_right(dates,start-1)
                stop=bisect_right(dates,end-1)
                previous=dates[first-1] if first else None
                i=first
                while i and dates[i-1]==previous:
                    i-=1
                c[role+'_arrival_context']=dict(preceding_indices=list(range(i,first)),
                    preceding_distance_ticks=start-previous if previous is not None else None,
                    within_span_indices=list(range(first,stop)))
    report['arrival_context']=records
    return report
