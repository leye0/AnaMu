"""Observe changes of declared clock and compare nearby actual attack intervals."""
from collections import defaultdict
from bisect import bisect_left
from fractions import Fraction
from .tempo_relations import DEFAULT_QUARTER_US, TempoClock, compare_clocks, quarter_length_of_bar, rational, clock_span_profile, pivot_evidence
from .percussion_relations import measure_grid


def event_groups(events, fields):
    result = defaultdict(list)
    for row in events:
        result[row["tick"]].append(row)
    if any(len({tuple(row[f] for f in fields) for row in group}) != 1 for group in result.values()):
        return None
    return result


def layer_key(note, gm):
    return note["track"], note["channel"], note["midi_key"] if gm and note["channel"] == 9 else None


def interval_evidence(dates, by_tick, clock):
    return [{"ticks": [a,b], "duration_us": rational(clock.between(a,b)),
             "start_note_ids": by_tick[a], "end_note_ids": by_tick[b]} for a,b in zip(dates, dates[1:])]


def clock_observations(features):
    tempos = event_groups(features["tempo_events"], ("microseconds_per_quarter",))
    meters = event_groups(features["time_signature_events"], ("numerator", "denominator"))
    if tempos is None or meters is None:
        return
    ppq = features["ticks_per_quarter"]
    clock = TempoClock(ppq, [(tick, rows[0]["microseconds_per_quarter"]) for tick, rows in tempos.items()])
    tempo, meter, tempo_ids, meter_ids = DEFAULT_QUARTER_US, None, [], []
    effective = []
    for tick in sorted({0, *tempos, *meters}):
        before = {"tempo_quarter_us": tempo, "signature": meter, "tempo_event_ids": tempo_ids, "meter_event_ids": meter_ids}
        if tick in tempos:
            tempo = tempos[tick][0]["microseconds_per_quarter"]
            tempo_ids = [row["event_id"] for row in tempos[tick]]
        if tick in meters:
            meter = [meters[tick][0]["numerator"], meters[tick][0]["denominator"]]
            meter_ids = [row["event_id"] for row in meters[tick]]
        after = {"tempo_quarter_us": tempo, "signature": meter, "tempo_event_ids": tempo_ids, "meter_event_ids": meter_ids}
        if tick == 0 or before["tempo_quarter_us"] != tempo or before["signature"] != meter:
            effective.append((tick,before,after))
    layers = defaultdict(lambda: defaultdict(list))
    for note in features["notes"]:
        layers[layer_key(note, features["profile_declared"] == "gm1")][note["onset_tick"]].append(note["id"])
    dates_by_layer = {key: sorted(by_tick) for key, by_tick in layers.items()}
    spans = measure_grid(features)
    span_starts = [s["span_ticks"][0] for s in spans]
    last_tempo_state = {effective[0][2]["tempo_quarter_us"]: 0}
    for i, (tick, before, after) in enumerate(effective[1:], 1):
        previous_tick = effective[i-1][0]
        next_tick = effective[i+1][0] if i+1 < len(effective) else features["end_tick"]
        old_bar = quarter_length_of_bar(before["signature"])
        new_bar = quarter_length_of_bar(after["signature"])
        # Compare two nearby nominal measures (or eight quarters when meter is unknown).
        # Clip to actual steady-clock regions. No event beyond the change is treated as prior activity.
        left = max(previous_tick, Fraction(tick)-ppq*(2*old_bar if old_bar is not None else 8))
        right = min(next_tick, Fraction(tick)+ppq*(2*new_bar if new_bar is not None else 8))
        relation = compare_clocks(before["tempo_quarter_us"],after["tempo_quarter_us"],before["signature"],after["signature"])
        evidence = []
        for key, by_tick in sorted(layers.items()):
            dates = dates_by_layer[key]
            cut = bisect_left(dates, tick)
            a = dates[bisect_left(dates,left):cut]
            b = dates[cut:bisect_left(dates,right)]
            if tick in by_tick and a:
                a = a+[tick]  # The interval ending at the boundary belongs to the prior clock.
            old = interval_evidence(a,by_tick,clock)
            new = interval_evidence(b,by_tick,clock)
            if not old and not new:
                continue
            old_values = {tuple(row["duration_us"]) for row in old}
            new_values = {tuple(row["duration_us"]) for row in new}
            evidence.append({"source_layer": {"track":key[0],"channel":key[1],"gm_percussion_key":key[2]},
                             "before_intervals":old,"after_intervals":new,
                             "common_observed_durations_us":[list(v) for v in sorted(old_values & new_values)],
                             "pivot_evidence": pivot_evidence(relation["equal_value_candidates"],old,new,tick) if before["tempo_quarter_us"] != after["tempo_quarter_us"] else []})
        containing = bisect_left(span_starts, tick)-1
        measure = None
        if containing >= 0:
            span = spans[containing]
            a,b = span["span_ticks"]
            if a < tick < b and before["signature"] == after["signature"]:
                measure = dict(clock_span_profile(clock,a,b,before["tempo_quarter_us"]), partial=span["partial"])
        tempo_return = None
        if before["tempo_quarter_us"] != after["tempo_quarter_us"]:
            target = after["tempo_quarter_us"]
            if target in last_tempo_state:
                j = last_tempo_state[target]
                initial_tick = effective[j][0]
                if tick > initial_tick:
                    seq = [(t, x["tempo_quarter_us"], y["tempo_quarter_us"]) for t,x,y in effective[j+1:i+1]
                           if x["tempo_quarter_us"] != y["tempo_quarter_us"]]
                    tempo_return = dict(clock_span_profile(clock, initial_tick, tick, target),
                        transitions=[{"tick": t, "before_us": x, "after_us": y, "speed_ratio": rational(Fraction(x,y))} for t,x,y in seq],
                        net_speed_ratio=rational(Fraction(effective[j][2]["tempo_quarter_us"],target)),
                        same_signature=effective[j][2]["signature"] == after["signature"])
            last_tempo_state[target] = i
        yield {"tick":tick,"elapsed_us":rational(clock.at(tick)),"before":before,"after":after,
               "clock_relation":relation, "containing_measure_clock":measure, "tempo_return":tempo_return,
               "comparison_windows_ticks":[rational(left),rational(tick),rational(right)],"layer_evidence":evidence}
