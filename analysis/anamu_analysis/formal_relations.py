"""Relations between independent descriptions of musical spans."""
from collections import defaultdict


def attack_profile(attacks, origin):
    """Relative attack groups with literal pitch multiplicity, without note pairing."""
    groups = defaultdict(list)
    for tick, key in attacks:
        groups[tick-origin].append(key)
    return tuple((tick, tuple(sorted(keys))) for tick, keys in sorted(groups.items()))


def collection_labels(pcs):
    pcs = set(pcs)
    result = []
    for name, template in (("whole_tone", (0,2,4,6,8,10)),
                           ("major_pentatonic", (0,2,4,7,9))):
        seen = set()
        for root in range(12):
            candidate = frozenset((root+i)%12 for i in template)
            if candidate == pcs and candidate not in seen:
                result.append({"family": name, "pitch_classes": sorted(candidate)})
                seen.add(candidate)
    return result


def runs(values):
    result = []
    for i, value in enumerate(values):
        if result and result[-1]["value"] == value:
            result[-1]["end_index_exclusive"] = i+1
        else:
            result.append({"start_index": i, "end_index_exclusive": i+1, "value": value})
    return result


def describe_spans(profiles):
    """Compare collections, exact pitch/attack patterns and attack rhythms separately."""
    collections = [tuple(sorted({k%12 for _, keys in p for k in keys})) for p in profiles]
    rhythms = [tuple(tick for tick, _ in p) for p in profiles]
    bass_attacks = [min(p[0][1]) if p and p[0][0] == 0 else None for p in profiles]
    axes = {"collection": runs(collections), "attack_pattern": runs(profiles),
            "attack_rhythm": runs(rhythms), "lowest_initial_attack": runs(bass_attacks)}
    collection_at = {i: run for run in axes["collection"]
                     for i in range(run["start_index"], run["end_index_exclusive"])}
    past = defaultdict(list)
    returns = []
    for pattern in axes["attack_pattern"]:
        i, value = pattern["start_index"], pattern["value"]
        prior = past[value]
        if prior and len(value) >= 3 and len(collections[i]) > 1:
            j = prior[-1]["start_index"]
            old, new = collection_at[j], collection_at[i]
            if old["start_index"] != new["start_index"] and old["value"] == new["value"]:
                return_at = new["start_index"]
                returns.append({"relation": "staggered_collection_and_pattern_return" if return_at < i else "coincident_collection_and_pattern_return",
                                "reference_pattern_index": j, "reference_collection_index": old["start_index"],
                                "collection_return_index": return_at, "pattern_return_index": i,
                                "delay_in_spans": i-return_at,
                                "pitch_classes": list(new["value"]),
                                "collection_labels": collection_labels(new["value"])})
        past[value].append(pattern)
    return axes, returns
