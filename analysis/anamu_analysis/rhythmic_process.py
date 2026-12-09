"""Rhythmic process evidence shared by analysis and future realization evaluation.

Measure windows are hypotheses, not inferred motif boundaries. Separate exact
rotations, repeated attack geometry, interval changes and relative phase evidence.
"""
from collections import defaultdict, Counter
from itertools import groupby
from math import gcd
from .motif_development import rotation_offsets, cyclic_process
from .pulse_relations import regular_runs, cross_boundary_cycle
from .rhythmic_relations import layer_relation


def compare_cycle_series(reference, moving, period):
    """Compare two complete, contiguous sets of cycle profiles.
    
    The first source must maintain the same nonempty attack multiset. The
    second is compared against its initial cycle, retaining phase symmetry.
    """
    if len(reference)!=len(moving) or len(reference)<3 or not reference[0] or not moving[0]:
        return None
    if any(Counter(p)!=Counter(reference[0]) for p in reference):
        return None
    offsets=[rotation_offsets(moving[0],p,period) for p in moving]
    if not any(offsets) or all(o==offsets[0] for o in offsets):
        return None
    if sum(bool(o) for o in offsets)<3:
        return None
    process=cyclic_process(moving,period)
    if process is None:
        return None
    joint=[]
    for i,(a,b,o) in enumerate(zip(reference,moving,offsets)):
        geometry=layer_relation(a,b)
        joint.append({"cycle_index":i,"phase_candidates_ticks":o,
                      "coincidences":geometry["coincidences"],"union":geometry["union"],
                      "first_count":len(a),"second_count":len(b),
                      "initial_joint_geometry_returned":i>0 and Counter(b)==Counter(moving[0])})
    # A unique small change between successive cycles is observed, not a
    # continuous path between attacks. Do not unwrap ambiguous half cycles.
    steps=[]
    for a,b in zip(offsets,offsets[1:]):
        if len(a)!=1 or len(b)!=1:
            steps.append(None); continue
        d=(b[0]-a[0])%period
        steps.append(None if 2*d==period else d-period if 2*d>period else d)
    return {"period_ticks":period,"process":process,"joint_cycles":joint,
            "shortest_signed_phase_steps_ticks":steps,
            "reference_profile":reference[0],"moving_initial_profile":moving[0],
            "continuous_motion_between_attacks":"undetermined",
            "basis":"fixed_observed_source_and_complete_cycle_rotation"}


def period_transition(first_dates, first_period, second_dates, second_period, ppq):
    """Two adjacent regular runs sharing one actual attack, no interpolation."""
    if (min(len(first_dates),len(second_dates))<3 or min(first_period,second_period,ppq)<=0
            or first_dates[-1]!=second_dates[0] or first_period==second_period):
        return None
    g=gcd(first_period,second_period)
    return {"periods_ticks":[first_period,second_period],
            "period_ratio_after_to_before":[second_period//g,first_period//g],
            "transition_tick":first_dates[-1],"before_dates":first_dates,"after_dates":second_dates,
            "before_quarters":[first_period//gcd(first_period,ppq),ppq//gcd(first_period,ppq)],
            "after_quarters":[second_period//gcd(second_period,ppq),ppq//gcd(second_period,ppq)],
            "shape":"discrete_observed_period_change","continuous_drift":"undetermined"}


def process_observations(rows, ppq):
    regions=defaultdict(lambda:defaultdict(dict))
    for row in rows:
        layer=row["source_layer"]
        key=(layer["track"],layer["channel"],layer["gm_percussion_key"])
        period=row["span_ticks"][1]-row["span_ticks"][0]
        regions[(row["meter_anchor_tick"],period)][key][row["bar_index_in_meter_region"]]=row
    def profile(row):
        return [a["onset_tick"]-row["span_ticks"][0] for a in row["attacks"]]
    for (anchor,period), layers in regions.items():
        for key, bars in layers.items():
            for _, run in groupby(enumerate(sorted(bars)),key=lambda q:q[1]-q[0]):
                indices=[i for _,i in run]
                selected=[bars[i] for i in indices]
                attacks=[a for row in selected for a in row["attacks"]]
                by_date=defaultdict(list)
                for a in attacks: by_date[a["onset_tick"]].append(a["note_id"])
                previous=None
                for dates,p in regular_runs(by_date):
                    if previous:
                        old,oldp=previous
                        change=period_transition(old,oldp,dates,p,ppq)
                        if change:
                            change["before_crosses_bar"]=(old[0]-anchor)//period!=(old[-1]-anchor)//period
                            change["after_crosses_bar"]=(dates[0]-anchor)//period!=(dates[-1]-anchor)//period
                            yield dict(change,kind="rhythmic_period_transition",
                                source_layer=selected[0]["source_layer"],span_ticks=[old[0],dates[-1]+1],
                                note_ids=[by_date[t] for t in sorted(set(old+dates))])
                    previous=(dates,p)
                # Maximal contiguous complete-bar exact repetitions. Keep
                # recurrence of rhythm separate from melodic identity.
                for _, same in groupby(selected,key=lambda r:tuple(sorted(profile(r)))):
                    block=list(same)
                    if len(block)<3: continue
                    yield {"kind":"rhythmic_ostinato_run","span_ticks":[block[0]["span_ticks"][0],block[-1]["span_ticks"][1]],
                           "source_layer":block[0]["source_layer"],"period_ticks":period,
                           "cycle_count":len(block),"attack_profile":profile(block[0]),
                           "cycle_note_ids":[[a["note_id"] for a in row["attacks"]] for row in block],
                           "motif_identity":"undetermined"}
        # Only compare common contiguous measures, no projection over rests.
        for key, bars in layers.items():
            for other, targets in layers.items():
                if key==other: continue
                common=sorted(bars.keys() & targets.keys())
                for _, run in groupby(enumerate(common),key=lambda q:q[1]-q[0]):
                    ids=[i for _,i in run]
                    a=[bars[i] for i in ids]; b=[targets[i] for i in ids]
                    rel=compare_cycle_series([profile(x) for x in a],[profile(x) for x in b],period)
                    if rel is None: continue
                    yield dict(rel,kind="relative_rhythmic_process",
                        span_ticks=[a[0]["span_ticks"][0],a[-1]["span_ticks"][1]],
                        source_layers=[a[0]["source_layer"],b[0]["source_layer"]],
                        cycle_spans=[x["span_ticks"] for x in a],
                        source_note_ids=[[[n["note_id"] for n in x["attacks"]] for x in seq] for seq in (a,b)])
