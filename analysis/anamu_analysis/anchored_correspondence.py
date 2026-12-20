"""Conditional monotone clock maps shared by score and MIDI comparison."""
from bisect import bisect_right
from collections import Counter, defaultdict
from fractions import Fraction
from .score_event_correspondence import temporal_correspondence


def anchored_correspondence(reference, target, anchors, tolerance):
    """Use explicitly declared quarter-note coordinates, never infer a score identity.

    The two windows are half-open; no extrapolation or matching across their bounds.
    Interior anchors partition a strictly increasing piecewise affine map. Retain
    original dates and source IDs; only comparison coordinates are transformed.
    """
    points = [(Fraction(x), Fraction(y)) for x, y in anchors]
    if len(points) < 2 or any(x1 >= x2 or y1 >= y2 for (x1,y1),(x2,y2) in zip(points,points[1:])):
        raise ValueError("At least two strictly increasing anchors in both clocks required")
    dates = [x for x,_ in points]
    mapped, scoped_target = defaultdict(list), defaultdict(list)
    original = {}
    excluded = [[], []]
    for (kind,t,key),rows in reference.items():
        if not rows:
            continue
        if not dates[0] <= t < dates[-1]:
            excluded[0].extend(uid for uid,_ in rows)
            continue
        i = bisect_right(dates,t)-1
        x,y = points[i]; u,v = points[i+1]
        projected = y+(t-x)*(v-y)/(u-x)
        for uid,duration in rows:
            original[uid] = t
            # Durations are deliberately not warped or used as matching evidence.
            mapped[kind,projected,key].append((uid,None))
    for (kind,t,key),rows in target.items():
        if points[0][1] <= t < points[-1][1]:
            scoped_target[kind,t,key].extend(rows)
        else:
            excluded[1].extend(uid for uid,_ in rows)
    result = temporal_correspondence(mapped,scoped_target,tolerance)
    residuals = defaultdict(Counter)
    unshifted = defaultdict(Counter)
    for component in result["components"]:
        for edge in component["candidate_edges"]:
            t = original[edge["score_id"]]
            edge["reference_quarter_onset"] = str(t)
            i = bisect_right(dates,t)-1
            x,y = points[i]; u,v = points[i+1]
            predicted = y+(t-x)*(v-y)/(u-x)
            edge["projected_quarter_onset"] = str(predicted)
            actual = predicted+Fraction(edge["signed_quarter_residual"])
            edge["target_quarter_onset"] = str(actual)
            if component["status"] == "singleton_candidate":
                axis = component["kind"],component["key"]
                residuals[axis][actual-predicted] += 1
                unshifted[axis][actual-t-(points[0][1]-points[0][0])] += 1
    def histogram(counter):
        return [{"quarter_residual":str(t),"count":n} for t,n in sorted(counter.items())]
    result.update(anchors=[[str(x),str(y)] for x,y in points],
        segments=[{"reference_span":[str(x),str(u)],"target_span":[str(y),str(v)],
                   "target_quarters_per_reference_quarter":str((v-y)/(u-x))}
                  for (x,y),(u,v) in zip(points,points[1:])],
        excluded_reference_ids=sorted(excluded[0]), excluded_target_ids=sorted(excluded[1]),
        excluded_counts={"reference":len(excluded[0]),"target":len(excluded[1])},
        singleton_residuals_by_key=[{"kind":k,"key":key,"after_map":histogram(residuals[k,key]),
                                     "after_first_anchor_translation":histogram(unshifted[k,key])}
                                    for k,key in sorted(residuals)],
        contract="Declared monotone coordinate map, not inferred synchronization. Half-open source scopes; no extrapolation, repeat expansion, duration warp or perceptual claim. Only singleton components contribute residual summaries.")
    return result


def midi_attack_groups(midi):
    if midi["profile_declared"] != "gm1":
        raise ValueError("Explicit GM1 required")
    groups = defaultdict(list)
    for n in midi["notes"]:
        kind = "unpitched" if n["channel"] == 9 else "pitched"
        t = Fraction(n["onset_tick"],midi["ticks_per_quarter"])
        groups[kind,t,n["midi_key"]].append((n["id"],None))
    return groups


def compare_midi_windows(reference, target, anchors, tolerance):
    result = anchored_correspondence(midi_attack_groups(reference),midi_attack_groups(target),anchors,tolerance)
    return {"reference_sha256":reference["sha256"],"target_sha256":target["sha256"],
            "alignment":result,"contract":"Comparison of declared MIDI windows; neither is assumed to be written notation."}


def parse_anchors(values):
    return [tuple(Fraction(x) for x in value.split(":")) for value in values]
