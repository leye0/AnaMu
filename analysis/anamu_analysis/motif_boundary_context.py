"""Compare motif extents within independently supplied boundary alternatives."""
from bisect import bisect_left, bisect_right
from collections import Counter, defaultdict
from fractions import Fraction
from itertools import combinations


def boundary_spans(ticks, kind, line=None, max_intervals=1):
    """Consecutive supplied boundary intervals; no musical segmentation inferred."""
    if max_intervals<1:raise ValueError('positive interval count required')
    ticks=sorted(set(ticks))
    return [dict(id=f'{kind}:{line}:{a}:{b}',kind=kind,line=line,span_ticks=[a,b])
            for i,a in enumerate(ticks) for b in ticks[i+1:i+1+max_intervals]]


def boundary_extent_context(runs, windows, axis='midi_key', minimum=4, arrivals=(), frames=(),
                            max_windows=6000,max_checks=150000,max_relations=20000,max_evidence=1000000):
    """Reuse selected-window extent comparisons at independent proposed bounds.

    Full gate intervals only. Never bridge multiple supplied runs, clip notes,
    or deduce the function of a window from a matched prefix. Optional roles
    and provenance are caller-supplied annotations, not detector verdicts.
    """
    from .motif_order_extents import compare_extent_windows
    if axis not in ('midi_key','diatonic_index','pitch_class') or minimum<3 or min(max_windows,max_checks,max_relations,max_evidence)<=0:raise ValueError('invalid scope')
    scope=dict(axis=axis,minimum=minimum,max_windows=max_windows,max_checks=max_checks,max_relations=max_relations,max_evidence=max_evidence)
    rows=[];sites=[];checks=evidence=0
    def blocked(reason):return dict(scope,status='blocked',reason=reason,relations=rows,windows=sites,checks=checks,evidence_attacks=evidence)
    lines=defaultdict(list)
    for line,ns in runs:
        if ns:lines[line].append(list(ns))
    ids=[n['id'] for rs in lines.values() for ns in rs for n in ns]
    if len(ids)!=len(set(ids)):return blocked('reused_note_identifiers')
    if any(n.get('midi_key') is None or (axis=='diatonic_index' and n.get(axis) is None) for rs in lines.values() for ns in rs for n in ns):return blocked('missing_coordinate')
    if any(n['release_tick']<=n['onset_tick'] for rs in lines.values() for ns in rs for n in ns) or any(a['release_tick']>b['onset_tick'] for rs in lines.values() for ns in rs for a,b in zip(ns,ns[1:])):return blocked('invalid_monophonic_intervals')
    if len(windows)>max_windows:return blocked('window_budget')
    arrivals=sorted(set(arrivals));frames=list(frames);rejected=Counter();sites=[];sequences=[];index=defaultdict(list);work=0
    _forder=sorted(range(len(frames)),key=lambda f:(frames[f]['span'][0],frames[f]['span'][1],f))
    _fstarts=[frames[f]['span'][0] for f in _forder];_fends=[frames[f]['span'][1] for f in _forder]
    _fdisjoint=all(_fstarts[g]>=_fends[g-1] for g in range(1,len(_fstarts)))
    def _fbefore(t):
        if not _fdisjoint:return [i for i,f in enumerate(frames) if f['span'][0]<t<=f['span'][1]]
        g=bisect_left(_fstarts,t)-1
        return [_forder[g]] if g>=0 and t<=_fends[g] else []
    def _fafter(t):
        if not _fdisjoint:return [i for i,f in enumerate(frames) if f['span'][0]<=t<f['span'][1]]
        g=bisect_right(_fstarts,t)-1
        return [_forder[g]] if g>=0 and t<_fends[g] else []
    p=lambda n:n['midi_key']%12 if axis=='pitch_class' else n[axis]
    mod=lambda v:v%12 if axis=='pitch_class' else v
    def seed(ns):
        x=[p(n) for n in ns];g=[abs(v['onset_tick']-u['onset_tick']) for u,v in zip(ns,ns[1:])]
        if len(set(x))<2:return None
        return min(tuple(mod(s*(v-x[0])) for v in x) for s in (1,-1)),tuple(Fraction(v,g[0]) for v in g)
    def context(t):
        k=bisect_left(arrivals,t)
        return dict(tick=t,previous_arrival=arrivals[k-1] if k else None,
                    arrival_here=k<len(arrivals) and arrivals[k]==t,next_arrival=arrivals[k+1] if k+1<len(arrivals) and arrivals[k]==t else arrivals[k] if k<len(arrivals) and arrivals[k]>t else None,
                    frame_indices_before=_fbefore(t),
                    frame_indices_after=_fafter(t))
    for w in windows:
        a,b=w['span_ticks']
        if a>=b:raise ValueError('invalid boundary interval')
        for line in [w['line']] if w.get('line') is not None else sorted(lines):
            work+=1
            if work>max_windows:return blocked('window_line_budget')
            rs=[ns for ns in lines.get(line,[]) if ns[0]['onset_tick']<b and ns[-1]['release_tick']>a]
            if len(rs)!=1:rejected['multiple_or_no_runs']+=1;continue
            ns=rs[0];active=[n for n in ns if n['onset_tick']<b and n['release_tick']>a]
            if any(n['onset_tick']<a or n['release_tick']>b for n in active):rejected['crossing_gate']+=1;continue
            if len(active)<minimum:rejected['too_few_attacks']+=1;continue
            j=len(sites);sequences.append(active)
            sites.append(dict(window_id=w['id'],line=line,kind=w['kind'],supplied_role=w.get('role'),provenance=w.get('provenance'),
                span_ticks=[a,b],note_ids=[n['id'] for n in active],run_span_ticks=[ns[0]['onset_tick'],ns[-1]['release_tick']],
                boundary_context=[context(a),context(b)],terminal_gate_context=context(active[-1]['release_tick'])))
            for end,part in (('head',active[:minimum]),('tail',active[-minimum:][::-1])):
                k=seed(part)
                if k is not None:index[end,k].append(j)
    seen=set();counts=Counter()
    for group in index.values():
        for i,j in combinations(group,2):
            checks+=1
            if checks>max_checks:return blocked('comparison_budget')
            if (i,j) in seen:continue
            seen.add((i,j))
            if set(sites[i]['note_ids'])&set(sites[j]['note_ids']):continue
            for relation in compare_extent_windows(sequences[i],sequences[j],axis,minimum):
                evidence+=relation['matched_attacks']+len(relation['unmatched_source_ids'])+len(relation['unmatched_response_ids'])
                if len(rows)>=max_relations or evidence>max_evidence:return blocked('output_or_evidence_budget')
                rows.append(dict(source_window=i,response_window=j,**relation));counts[relation['extent_relation']]+=1
    return dict(scope,status='observed',windows=sites,relations=rows,counts=dict(counts),rejected=dict(rejected),checks=checks,evidence_attacks=evidence,
                limits=['supplied boundaries and roles are alternatives, not inferred phrase functions','crossing gates and multi-run windows excluded; context indexes refer to supplied frame list'])


def summarize_boundary_extents(report):
    return dict({k:v for k,v in report.items() if k not in ('windows','relations')},
                window_count=len(report['windows']) if isinstance(report.get('windows'),list) else None,
                relation_count=len(report['relations']) if isinstance(report.get('relations'),list) else None)
