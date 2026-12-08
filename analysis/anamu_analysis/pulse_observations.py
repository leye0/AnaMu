"""Bridge rhythmic grid profiles to layer and cross-boundary pulse relations."""
from collections import defaultdict
from itertools import combinations
from .rhythmic_observations import rhythmic_observations
from .pulse_relations import cross_pulse, contextual_cross_pulse, union_reduction, regular_runs, cross_boundary_cycle, distribution_change, concurrent_cycle_relation


def layer_key(row):
    layer = row["source_layer"]
    return layer["track"], layer["channel"], layer["gm_percussion_key"]


def relative_attacks(row):
    return [a["onset_tick"]-row["span_ticks"][0] for a in row["attacks"]]


def pulse_observations(features):
    bars = defaultdict(dict)
    regions = defaultdict(list)
    for row in rhythmic_observations(features):
        key = layer_key(row)
        bars[tuple(row["span_ticks"])][key] = row
        regions[(row["meter_anchor_tick"], row["span_ticks"][1]-row["span_ticks"][0], key)].append(row)
    refs, previous_end, previous_anchor, previous_layers = {}, None, None, {}
    for (start, end), layers in sorted(bars.items()):
        anchor = next(iter(layers.values()))["meter_anchor_tick"]
        if previous_end != start or previous_anchor != anchor:
            refs = {}
            previous_layers = {}
        next_refs = {}
        for ka, kb in combinations(sorted(layers), 2):
            a, b = layers[ka], layers[kb]
            first, second = relative_attacks(a), relative_attacks(b)
            pair = (ka, kb)
            relation = cross_pulse(first, second, end-start)
            evidence = [a, b]
            if relation:
                next_refs[pair] = (a, b)
            elif pair in refs:
                ra, rb = refs[pair]
                relation = union_reduction(relative_attacks(ra), relative_attacks(rb), first, second)
                contextual = contextual_cross_pulse(relative_attacks(ra), relative_attacks(rb), first, second, end-start)
                if relation and contextual:
                    relation["compatible_pulse_reference"] = contextual
                elif contextual:
                    relation = contextual
                if relation:
                    relation["reference_span_ticks"] = ra["span_ticks"]
                    evidence = [ra, rb, a, b]
                    next_refs[pair] = (ra, rb)
            if ka in previous_layers and kb in previous_layers:
                pa, pb = previous_layers[ka], previous_layers[kb]
                change = distribution_change(relative_attacks(pa), relative_attacks(pb), first, second)
                if change:
                    change["reference_span_ticks"] = pa["span_ticks"]
                    if relation:
                        relation["distribution_change"] = change
                        if len(evidence) == 2:
                            evidence = [pa, pb, a, b]
                        elif pa["span_ticks"] != evidence[0]["span_ticks"]:
                            evidence = [*evidence[:2], pa, pb, a, b]
                    else:
                        relation, evidence = change, [pa, pb, a, b]
            if relation:
                yield {"kind": "layer_pulse_relation", "span_ticks": [evidence[0]["span_ticks"][0], end],
                       "current_span_ticks": [start, end], "source_layers": [a["source_layer"], b["source_layer"]],
                       "attack_counts": [len(first), len(second)], "evidence": evidence,
                       "relation": relation}
        refs, previous_end, previous_anchor, previous_layers = next_refs, end, anchor, layers
    runs_by_region = defaultdict(list)
    for (anchor, bar_length, key), rows in regions.items():
        attacks = [a for row in rows for a in row["attacks"]]
        for dates, period in regular_runs(a["onset_tick"] for a in attacks):
            relation = cross_boundary_cycle(dates, period, anchor, bar_length)
            chosen = set(dates)
            run_evidence = [a for a in attacks if a["onset_tick"] in chosen]
            runs_by_region[(anchor, bar_length)].append((key, dates, period, run_evidence, rows[0]["source_layer"], bool(relation)))
            if not relation:
                continue
            chosen = set(dates)
            yield {"kind": "cross_boundary_pulse", "span_ticks": [dates[0], dates[-1]+1],
                   "source_layer": rows[0]["source_layer"],
                   "evidence": [a for a in attacks if a["onset_tick"] in chosen], "relation": relation}

    for runs in runs_by_region.values():
        active = []
        for run in sorted(runs, key=lambda q: (q[1][0], q[1][-1])):
            key, dates, period, evidence, source, crosses = run
            active = [q for q in active if q[1][-1] > dates[0]]
            for other_key, other_dates, other_period, other_evidence, other_source, other_crosses in active:
                if key == other_key or not (crosses or other_crosses):
                    continue
                relation = concurrent_cycle_relation(other_dates, other_period, dates, period)
                if relation:
                    lo, hi = relation["observed_overlap_ticks"]
                    yield {"kind": "cross_boundary_pulse", "span_ticks": [lo, hi+1],
                           "source_layers": [other_source, source],
                           "evidence": [a for a in other_evidence + evidence if lo <= a["onset_tick"] <= hi],
                           "relation": relation}
            active.append(run)
