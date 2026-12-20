"""Measure-aligned attack evidence for independent formal descriptions."""
from collections import defaultdict
from fractions import Fraction
from .formal_relations import attack_profile, collection_labels, describe_spans


def formal_observations(features, include_partial=False):
    meters = defaultdict(set)
    for row in features["time_signature_events"]:
        meters[row["tick"]].add((row["numerator"], row["denominator"]))
    if not meters or any(len(v) != 1 for v in meters.values()):
        return
    boundaries = sorted(meters)
    pitched = [n for n in features["notes"] if n["channel"] != 9]
    for idx, start in enumerate(boundaries):
        end = boundaries[idx+1] if idx+1 < len(boundaries) else features["end_tick"]
        signature = next(iter(meters[start]))
        length = Fraction(4*signature[0]*features["ticks_per_quarter"], signature[1])
        if length.denominator != 1 or length <= 0:
            continue
        length = int(length)
        count = (end-start)//length
        if include_partial and (end-start)%length:
            count += 1
        if count < (1 if include_partial else 2):
            continue
        parts = defaultdict(lambda: defaultdict(list))
        for n in pitched:
            tick = n["onset_tick"]
            if start <= tick < min(end,start+count*length):
                parts[(n["track"], n["channel"])][(tick-start)//length].append(n)
        for (track, channel), by_bar in sorted(parts.items()):
            spans, profiles = [], []
            for i in range(count):
                origin = start+i*length
                notes = sorted(by_bar[i], key=lambda n: (n["onset_tick"], n["midi_key"], n["id"]))
                profile = attack_profile(((n["onset_tick"], n["midi_key"]) for n in notes), origin)
                pcs = sorted({k%12 for _, keys in profile for k in keys})
                spans.append({"span_ticks": [origin, min(end,origin+length)], "note_ids": [n["id"] for n in notes],
                              "attack_profile": profile, "pitch_classes": pcs, "collection_labels": collection_labels(pcs)})
                if include_partial:
                    spans[-1]["partial_grid_span"] = origin+length>end
                profiles.append(profile)
            axes, returns = describe_spans(profiles)
            for r in returns:
                r["collection_return_tick"] = spans[r["collection_return_index"]]["span_ticks"][0]
                r["pattern_return_tick"] = spans[r["pattern_return_index"]]["span_ticks"][0]
            yield {"span_ticks": [start, min(end,start+count*length)], "signature": list(signature),
                   "source_partition": {"track": track, "channel": channel},
                   "spans": spans, "axes": axes, "return_candidates": returns,
                   "time_basis": "literal attack dates; measure grid anchored at explicit signature; no note pairing or inferred voices"}
