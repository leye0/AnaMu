"""Preparation and arrival relations on declared windows, not inferred phrase labels."""
from bisect import bisect_left
from collections import Counter, defaultdict
from .tempo_relations import rational


def command_profile(notes, origin, fields):
    return tuple(sorted((n["onset_tick"]-origin, *(n[k] for k in fields)) for n in notes))


def window_profile(notes, start, end, last_release, clock):
    """Measure density, spacing and key inactivity on one explicit window."""
    dates=sorted({n["onset_tick"] for n in notes})
    half=(start+end)/2
    layers=Counter((n["track"],n["channel"]) for n in notes)
    gap=None if last_release is None else max(0,min(end-start,end-last_release))
    return {"span_ticks":[start,end],"attack_count":len(notes),"distinct_dates":len(dates),
            "half_attack_counts":[sum(n["onset_tick"]<half for n in notes),sum(n["onset_tick"]>=half for n in notes)],
            "layer_counts":[[list(k),v] for k,v in sorted(layers.items())],
            "successive_attack_intervals_ticks":[b-a for a,b in zip(dates,dates[1:])],
            "last_attack_gap_ticks":end-dates[-1] if dates else None,
            "key_inactive_within_window_ticks":gap,
            "key_inactive_within_window_us":None if gap is None or clock is None else rational(clock.between(end-gap,end)),
            "note_ids":[n["id"] for n in notes]}


def continuation_comparison(a,b):
    """Same relative attack dates, multiplicities and sources; compare other commands."""
    axes=("track","channel")
    if not a["notes"] or command_profile(a["notes"],a["start"],axes)!=command_profile(b["notes"],b["start"],axes):
        return None
    x,y=a["notes"],b["notes"]
    def equal(fields):
        return command_profile(x,a["start"],fields)==command_profile(y,b["start"],fields)
    # A common pitch shift is tested per aligned date/source group, retaining percussion.
    def groups(ns,start):
        d=defaultdict(list)
        for n in ns: d[(n["onset_tick"]-start,n["track"],n["channel"])].append(n["midi_key"])
        return {k:sorted(v) for k,v in d.items()}
    left,right=groups(x,a["start"]),groups(y,b["start"])
    shifts={v-u for k,vs in left.items() if k[2]!=9 for u,v in zip(vs,right[k])}
    percussion_equal=all(v==right[k] for k,v in left.items() if k[2]==9)
    return {"same_attack_geometry":True,"same_pitch_commands":equal(axes+("midi_key",)),
            "same_pitch_velocity_commands":equal(axes+("midi_key","velocity")),
            "same_velocity_geometry":equal(axes+("velocity",)),
            "uniform_pitched_transposition":next(iter(shifts)) if len(shifts)==1 and percussion_equal else None,
            "reference_note_ids":[n["id"] for n in x],"current_note_ids":[n["id"] for n in y]}


def arrival_observations(spans, notes, clock, gates_reliable):
    """Boundary candidates, including pickups into a bar and non-repeated arrivals.

    Require evidence beyond a regular barline: a texture entrance, attack
    interruption, partial written grid, or a local departure from repeated
    preceding rhythm. No claim of a perceived fill or phrase function.
    """
    ordered=sorted(notes,key=lambda n:(n["onset_tick"],n["id"]))
    dates=[n["onset_tick"] for n in ordered]
    def slice_notes(a,b): return ordered[bisect_left(dates,a):bisect_left(dates,b)]
    releases=[0]
    for n in ordered:
        releases.append(max(releases[-1],n["release_tick"] or 0))
    def release_at(t): return releases[bisect_left(dates,t)] if gates_reliable else None
    profiles=[]
    for s in spans:
        a,b=s["span_ticks"]; ns=slice_notes(a,b)
        profiles.append({"start":a,"end":b,"notes":ns,"signature":s["signature"],"partial":s["partial"],
                         "geometry":command_profile(ns,a,("track","channel"))})
    previous=defaultdict(list)
    for i,cur in enumerate(profiles):
        t=cur["start"]
        ns=cur["notes"]
        if i==0 or not ns or ns[0]["onset_tick"]!=t: continue
        old=profiles[i-1]
        if old["end"]!=t: continue
        reasons=[]
        if not old["notes"]: reasons.append("arrival_after_attack_empty_window")
        if old["partial"]: reasons.append("arrival_after_partial_declared_window")
        if old["signature"]!=cur["signature"]: reasons.append("meter_change")
        old_layers={(n["track"],n["channel"]) for n in old["notes"]}
        current_layers={(n["track"],n["channel"]) for n in ns if n["onset_tick"]==t}
        entering=sorted(current_layers-old_layers)
        if entering: reasons.append("source_entrance_at_boundary")
        if i>=3:
            a,b=profiles[i-3:i-1]
            if (a["signature"]==b["signature"]==old["signature"]==cur["signature"]
                    and a["end"]==b["start"] and b["end"]==old["start"]
                    and not any(q["partial"] for q in (a,b,old,cur))
                    and a["geometry"] and a["geometry"]==b["geometry"]!=old["geometry"]
                    and cur["geometry"]==a["geometry"]):
                reasons.append("local_departure_then_rhythm_return")
        # Late start after an attack-free first half; preserve partial and
        # written-bar evidence separately from a genuine notated pickup.
        if old["notes"] and old["notes"][0]["onset_tick"] >= (old["start"]+t)/2:
            reasons.append("late_preceding_entry")
        pickups=[]
        old_by_layer=defaultdict(list)
        for n in old["notes"]: old_by_layer[(n["track"],n["channel"])].append(n)
        earlier_layers={(n["track"],n["channel"]) for n in profiles[i-2]["notes"]} if i>=2 and profiles[i-2]["end"]==old["start"] else set()
        for layer in sorted(current_layers & old_layers):
            events=old_by_layer[layer]
            first=events[0]["onset_tick"]
            if first>=(old["start"]+t)/2 and layer not in earlier_layers:
                pickups.append({"source_layer":list(layer),"first_attack_tick":first,
                                "lead_ticks":t-first,"lead_us":None if clock is None else rational(clock.between(first,t)),
                                "preboundary_note_ids":[n["id"] for n in events],
                                "boundary_note_ids":[n["id"] for n in ns if n["onset_tick"]==t and (n["track"],n["channel"])==layer]})
        if pickups: reasons.append("late_source_entry_continues_at_boundary")
        if reasons:
            starts=sorted({old["start"],(old["start"]+t)//2,
                           profiles[i-2]["start"] if i>=2 and profiles[i-2]["end"]==old["start"] else old["start"]})
            yield {"kind":"rhythmic_arrival_context","span_ticks":[starts[0],cur["end"]],
                   "arrival_tick":t,"arrival_note_ids":[n["id"] for n in ns if n["onset_tick"]==t],
                   "reasons":reasons,"entering_source_layers":[list(k) for k in entering],"pickup_candidates":pickups,
                   "preparation_windows":[window_profile(slice_notes(s,t),s,t,release_at(t),clock) for s in starts if s<t],
                   "arrival_window":window_profile(ns,t,cur["end"],release_at(cur["end"]),clock),
                   "formal_function":"candidate_not_established","notated_pickup":"undetermined"}
        # Two complete measures with identical layer/date geometry are a
        # reusable continuation relation even if pitch/dynamics are transformed.
        if i+1>=len(profiles) or old["partial"] or cur["partial"]: continue
        nxt=profiles[i+1]
        if nxt["partial"] or nxt["start"]!=cur["end"] or nxt["signature"]!=cur["signature"] or not nxt["notes"]: continue
        if cur["geometry"]==nxt["geometry"]: continue
        end=nxt["end"]; cont={"start":t,"notes":ns+nxt["notes"]}
        key=(tuple(cur["signature"]),end-t,command_profile(cont["notes"],t,("track","channel")))
        # Ignore pitch-only changes in pitched sources: a different chord
        # is not by itself a different rhythmic preparation.
        prep=tuple(sorted((n["onset_tick"]-old["start"],n["track"],n["channel"],
                           n["midi_key"] if n["channel"]==9 else -1,n["velocity"]) for n in old["notes"]))
        for j,prior,prior_prep in reversed(previous[key]):
            if profiles[j+1]["end"]>t or prior_prep==prep: continue
            rel=continuation_comparison(prior,cont)
            if not rel: continue
            # Exact continuations already have the original specialized kernel;
            # here retain only changed pitch or dynamics.
            if rel["same_pitch_velocity_commands"]: continue
            yield dict(rel,kind="rhythmic_transformed_preparation",span_ticks=[profiles[j-1]["start"],end],
                       arrival_ticks=[prior["start"],t],
                       preparation_windows=[window_profile(profiles[j-1]["notes"],profiles[j-1]["start"],prior["start"],release_at(prior["start"]),clock),
                                            window_profile(old["notes"],old["start"],t,release_at(t),clock)],
                       formal_function="conditional_preparation_relation")
            break
        previous[key].append((i,cont,prep))
        previous[key]=previous[key][-12:]
