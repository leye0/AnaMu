"""Literal spacing, articulation and harmonic surroundings at a source attack.

A source attack group is not an inferred voice or a perceived accent. All
durations use the same exact clock; a signed release-to-next-attack interval
does not establish silence in the source, much less in the acoustic signal.
"""
from bisect import bisect_right
from collections import defaultdict
from .tempo_relations import rational


def attack_context(before, target, after, clock, held_before, other_active):
    """Evaluate three consecutive source attack groups, with explicit held keys."""
    x,y,z = (g[0]["onset_tick"] for g in (before,target,after))
    if not x<y<z:
        return None
    def pitches(g):
        return sorted(n["midi_key"] for n in g)
    def ids(g):
        return [n["id"] for n in g]
    gates=[]
    for n in sorted(target,key=lambda n:(n["midi_key"],n["id"])):
        release=n["release_tick"]
        gates.append({"note_id":n["id"],"pitch":n["midi_key"],"velocity":n["velocity"],
            "gate_ticks":None if release is None else release-y,
            "gate_us":None if release is None else rational(clock.between(y,release)),
            "signed_gap_ticks":None if release is None else z-release,
            "signed_gap_us":None if release is None else rational(clock.between(release,z))})
    source_keys=held_before+target
    releases=[n["release_tick"] for n in source_keys]
    inactive=None if any(t is None for t in releases) else max(0,z-max(releases))
    return {"target_tick":y,"neighbor_ticks":[x,z],"pitch_groups":[pitches(g) for g in (before,target,after)],
            "note_ids":[ids(g) for g in (before,target,after)],
            "before_ticks":y-x,"after_ticks":z-y,
            "before_us":rational(clock.between(x,y)),"after_us":rational(clock.between(y,z)),
            "target_gates":gates,"source_held_note_ids":ids(held_before),
            "source_inactive_before_next_ticks":inactive,
            "source_inactive_before_next_us":None if inactive is None else rational(clock.between(z-inactive,z)),
            "other_active_note_ids":ids(other_active),
            "active_pitch_classes":sorted({n["midi_key"]%12 for n in source_keys+other_active}),
            "internal_clock_boundaries":[t for t in clock.ticks if x<t<z or (z<=t<max([z]+[v for v in releases if v is not None]))],
            "accent_perceived":"undetermined"}


def compare_attack_contexts(a,b):
    """Independent nominal, elapsed, gate, velocity and surrounding-pitch axes."""
    if a["pitch_groups"]!=b["pitch_groups"]:
        return None
    def signature(row,k):
        return sorted((n["pitch"],str(n[k])) for n in row["target_gates"])
    axes=[k for k in ("before_ticks","after_ticks","before_us","after_us",
           "source_inactive_before_next_ticks","source_inactive_before_next_us","active_pitch_classes")
           if a[k]!=b[k]]
    for k in ("gate_ticks","gate_us","velocity","signed_gap_ticks","signed_gap_us"):
        if signature(a,k)!=signature(b,k):
            axes.append(k)
    if not axes:
        return None
    return {"changed_axes":axes,"occurrence":b,
            "same_nominal_spacing":a["before_ticks"]==b["before_ticks"] and a["after_ticks"]==b["after_ticks"],
            "same_elapsed_spacing":a["before_us"]==b["before_us"] and a["after_us"]==b["after_us"],
            "clock_boundary_in_either_context":bool(a["internal_clock_boundaries"] or b["internal_clock_boundaries"])}


def agogic_observations(spans, notes, clock):
    """Repeated exact pitch-group triplets at the same phase, including polyphony.

    Gate evidence must be reliable at the caller. Source layers are explicit
    track/channel partitions. Other sounding keys are literal note intervals,
    not harmonic labels or inferred voices.
    """
    layers=defaultdict(lambda:defaultdict(list))
    by_tick=defaultdict(list)
    for n in notes:
        if n["channel"]==9: continue
        key=(n["track"],n["channel"])
        layers[key][n["onset_tick"]].append(n)
        by_tick[n["onset_tick"]].append(n)
    active_by_tick={}
    active=[]
    for t,ns in sorted(by_tick.items()):
        active=[n for n in active if n["release_tick"] is None or n["release_tick"]>t]
        active_by_tick[t]=active+ns
        active=active_by_tick[t]
    starts=[s["span_ticks"][0] for s in spans]
    groups=defaultdict(list)
    for layer,by_date in sorted(layers.items()):
        dates=sorted(by_date)
        for x,y,z in zip(dates,dates[1:],dates[2:]):
            i=bisect_right(starts,y)-1
            if i<0 or spans[i]["partial"] or y>=spans[i]["span_ticks"][1]: continue
            at=active_by_tick[y]
            held=[n for n in at if (n["track"],n["channel"])==layer and n["onset_tick"]<y]
            others=[n for n in at if (n["track"],n["channel"])!=layer]
            row=attack_context(by_date[x],by_date[y],by_date[z],clock,held,others)
            if row is None: continue
            key=(layer,tuple(spans[i]["signature"]),y-starts[i],tuple(tuple(g) for g in row["pitch_groups"]))
            groups[key].append(row)
    for (layer,meter,phase,pitches),rows in groups.items():
        if len(rows)<2: continue
        ref=rows[0]
        contrasts=[c for row in rows[1:] if (c:=compare_attack_contexts(ref,row)) is not None]
        if not contrasts: continue
        # The original monophonic kernel remains authoritative for constant
        # clock non-overlapping single notes; extend it rather than duplicate.
        extended=any(len(g)>1 for g in pitches) or any(row["source_held_note_ids"] or
            row["internal_clock_boundaries"] or any(n["signed_gap_ticks"] is not None and n["signed_gap_ticks"]<0 for n in row["target_gates"]) for row in rows)
        extended=extended or any(c["same_nominal_spacing"] and not c["same_elapsed_spacing"] or
            "active_pitch_classes" in c["changed_axes"] for c in contrasts)
        if not extended: continue
        yield {"kind":"agogic_context_contrast","span_ticks":[ref["neighbor_ticks"][0],rows[-1]["neighbor_ticks"][1]],
            "source_layer":list(layer),"signature":list(meter),"target_phase_ticks":phase,
            "pitch_groups":[list(g) for g in pitches],"reference":ref,"contrasts":contrasts,
            "correspondence_basis":"same_ordered_pitch_groups_at_same_encoded_metric_phase",
            "harmonic_function":"undetermined","acoustic_articulation":"undetermined"}
