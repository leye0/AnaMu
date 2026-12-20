"""Observed supra-measure groupings, without inferring heard strong bars."""
from collections import defaultdict
from itertools import groupby
from math import gcd, lcm


def compare_measure_cycles(first, second):
    """Compare two explicit recurrence runs on their common observed support."""
    a,b=first["measure_indices"],second["measure_indices"]
    p,q=first["period_measures"],second["period_measures"]
    lo,hi=max(a[0],b[0]),min(a[-1],b[-1])
    if hi-lo<max(p,q):
        return None
    aa=[i for i in a if lo<=i<=hi]
    bb=[i for i in b if lo<=i<=hi]
    if min(len(aa),len(bb))<2:
        return None
    if p==q and (a[0]-b[0])%p==0:
        return None
    d=gcd(p,q)
    return {"periods_measures":[p,q],"period_ratio":[p//d,q//d],
            "phase_offsets_measures":[a[0]%p,b[0]%q],
            "relation":"phase_displacement" if p==q else "competing_periods",
            "phase_repeat_measures":lcm(p,q),
            "meeting_possible":(a[0]-b[0])%d==0,
            "observed_overlap_indices":[lo,hi],
            "observed_meetings":sorted(set(aa)&set(bb)),
            "observed_first":aa,"observed_second":bb,
            "perceived_hypermeter":"undetermined"}


def grouping_changes(indices):
    """Literal inter-occurrence distances; distinguish one anomaly from a new run."""
    if len(indices)<4:
        return None
    gaps=[b-a for a,b in zip(indices,indices[1:])]
    if len(set(gaps))==1 or not any(a==b and a>1 for a,b in zip(gaps,gaps[1:])):
        return None
    runs=[]
    cursor=0
    for gap, items in groupby(gaps):
        n=len(list(items))
        runs.append({"period_measures":gap,"interval_count":n,
                     "measure_indices":indices[cursor:cursor+n+1],
                     "status":"repeated_interval" if n>=2 else "isolated_interval"})
        cursor+=n
    return {"measure_indices":indices,"successive_gaps_measures":gaps,
            "runs":runs,"sustained_period_change":len({r["period_measures"] for r in runs if r["interval_count"]>=2})>1,
            "phrase_boundary":"undetermined"}


def _layer_profiles(region):
    """Preserve ensemble attack-empty barriers; source inactivity is not silence."""
    groups=defaultdict(list)
    segment=0
    for i,(span,notes) in enumerate(region):
        if not notes:
            segment+=1
            continue
        start=span["span_ticks"][0]
        layers=defaultdict(list)
        for n in notes:
            layers[(n["track"],n["channel"])].append(n)
        for key,ns in layers.items():
            geometry=tuple(sorted(n["onset_tick"]-start for n in ns))
            groups[(segment,key,"attack_geometry",geometry)].append((i,ns))
            boundary=tuple(sorted(n["velocity"] for n in ns if n["onset_tick"]==start))
            if boundary:
                groups[(segment,key,"boundary_velocity_vector",boundary)].append((i,ns))
    return groups


def _runs(entries, periods):
    for p in periods:
        j=0
        while j<len(entries)-1:
            k=j
            while k+1<len(entries) and entries[k+1][0]-entries[k][0]==p:
                k+=1
            if k-j>=2:
                yield p,entries[j:k+1]
            j=max(j+1,k)


def hypermetric_observations(region, periods=(2,3,4)):
    """Groupings supported by actual attacks or commanded boundary dynamics.

    Compare alternative phases without selecting a winner. Dynamic vectors are
    only compared within a source; no cross-instrument velocity ranking.
    """
    if len(region)<4:
        return
    groups=_layer_profiles(region)
    cycles=defaultdict(list)
    dynamic_context=defaultdict(dict)
    for (segment,layer,axis,profile),entries in groups.items():
        if axis=="boundary_velocity_vector":
            for i,ns in entries: dynamic_context[(segment,layer)][i]=profile
    def span(indices):
        return [region[indices[0]][0]["span_ticks"][0],region[indices[-1]][0]["span_ticks"][1]]
    def evidence(entries):
        return [{"measure_index":i,"measure_span_ticks":region[i][0]["span_ticks"],
                 "note_ids":[n["id"] for n in ns]} for i,ns in entries]
    for (segment,layer,axis,profile),entries in groups.items():
        indices=[i for i,_ in entries]
        for p,run in _runs(entries,periods):
            ids=[i for i,_ in run]
            row={"source_layer":list(layer),"axis":axis,"profile":list(profile),
                 "period_measures":p,"measure_indices":ids,"occurrences":evidence(run)}
            if axis=="boundary_velocity_vector":
                other=[(i,v) for i,v in dynamic_context[(segment,layer)].items()
                       if ids[0]<=i<=ids[-1] and i not in ids]
                if not other: continue
                # Strict comparison within this source and comparable attack count.
                comparable=[(i,v) for i,v in other if len(v)==len(profile)]
                row["other_boundary_vectors"]=[{"measure_index":i,"velocities":list(v)} for i,v in other]
                row["strictly_stronger_than_comparable"]=(bool(comparable) and all(min(profile)>max(v) for _,v in comparable))
                row["strictly_weaker_than_comparable"]=(bool(comparable) and all(max(profile)<min(v) for _,v in comparable))
                yield dict(row,kind="hypermetric_dynamic_recurrence",span_ticks=span(ids),
                           perceived_hypermeter="undetermined")
                if not row["strictly_stronger_than_comparable"]: continue
            cycles[segment].append(row)
        change=grouping_changes(indices)
        if change and axis=="attack_geometry":
            yield dict(change,kind="hypermetric_grouping_change",source_layer=list(layer),
                       axis=axis,profile=list(profile),span_ticks=span(indices),occurrences=evidence(entries))
    for rows in cycles.values():
        # Restrict overlap comparisons by start/end rather than the whole piece.
        active=[]
        for row in sorted(rows,key=lambda r:r["measure_indices"][0]):
            start=row["measure_indices"][0]
            active=[a for a in active if a["measure_indices"][-1]>start]
            for other in active:
                if row["source_layer"]==other["source_layer"] and row["axis"]==other["axis"]:
                    continue
                rel=compare_measure_cycles(other,row)
                if rel is None: continue
                lo,hi=rel["observed_overlap_indices"]
                yield dict(rel,kind="hypermetric_competing_groupings",span_ticks=span([lo,hi]),
                           first=other,second=row)
            active.append(row)


    # Compare supported periods across neighboring attack-active sections.
    # Never treat the intervening empty measures as observed cycle events.
    previous={}
    section_origins={}
    section=0
    for i,(_,notes) in enumerate(region):
        if not notes:
            section+=1
        elif section not in section_origins:
            section_origins[section]=i
    for segment,rows in sorted(cycles.items()):
        current=defaultdict(list)
        for row in rows:
            if row["axis"]=="attack_geometry":
                current[(tuple(row["source_layer"]),tuple(row["profile"]))].append(row)
        for key, candidates in current.items():
            if key not in previous: continue
            old_segment,old_rows=previous[key]
            if old_segment>=segment: continue
            # All supported alternatives remain visible. Compare only the
            # final run of each period before and first run after the barrier.
            last={}; first={}
            for row in sorted(old_rows,key=lambda r:r["measure_indices"][-1]):
                last[row["period_measures"]]=row
            for row in sorted(candidates,key=lambda r:r["measure_indices"][0],reverse=True):
                first[row["period_measures"]]=row
            for p,a in last.items():
                for q,b in first.items():
                    old_phase=(a["measure_indices"][0]-section_origins[old_segment])%p
                    new_phase=(b["measure_indices"][0]-section_origins[segment])%q
                    if p==q and old_phase==new_phase: continue
                    empty=[i for i in range(a["measure_indices"][-1]+1,b["measure_indices"][0]) if not region[i][1]]
                    if not empty: continue
                    yield {"kind":"hypermetric_section_contrast",
                           "span_ticks":span([a["measure_indices"][0],b["measure_indices"][-1]]),
                           "source_layer":list(key[0]),"profile":list(key[1]),
                           "before":a,"after":b,"periods_measures":[p,q],
                           "section_relative_phases_measures":[old_phase,new_phase],
                           "empty_attack_measure_indices":empty,
                           "empty_attack_spans":[region[i][0]["span_ticks"] for i in empty],
                           "continuous_process_established":False,
                           "phrase_boundary":"candidate_from_attack_interruption_only"}
        previous={key:(segment,rows) for key,rows in current.items()}
