"""Bridge literal MIDI features to the shared rhythmic relations."""
from collections import defaultdict
from fractions import Fraction
from .rhythmic_relations import accent_relations, nearest_grid
from .metric_hierarchy import metric_hierarchy
from .subdivision_relations import subdivision_profile


def rhythmic_observations(features):
    meters = defaultdict(set)
    for event in features["time_signature_events"]:
        meters[event["tick"]].add((event["numerator"], event["denominator"]))
    if not meters or any(len(values) != 1 for values in meters.values()):
        return
    changes = sorted(meters)
    ppq = features["ticks_per_quarter"]
    for i, start in enumerate(changes):
        end = changes[i+1] if i+1 < len(changes) else features["end_tick"]
        numerator, denominator = next(iter(meters[start]))
        # Eighth-note comparison grid for quarter-note meters as well as /8.
        # Other meters and partial measures are outside this initial contract.
        if denominator not in (4, 8) or not 1 <= numerator <= 12:
            continue
        slots_count = numerator*(8//denominator)
        unit = Fraction(ppq, 2)
        bar_length = slots_count*unit
        if unit.denominator != 1:
            continue
        unit, bar_length = int(unit), int(bar_length)
        bar_count = max(0, (end-start)//bar_length)
        by_bar = defaultdict(lambda: defaultdict(list))
        for note in features["notes"]:
            tick = note["onset_tick"]
            if not start <= tick < start+bar_count*bar_length:
                continue
            layer = (note["track"], note["channel"],
                     note["midi_key"] if features["profile_declared"] == "gm1" and note["channel"] == 9 else None)
            by_bar[(tick-start)//bar_length][layer].append(note)
        for bar, layers in sorted(by_bar.items()):
            origin = start+bar*bar_length
            for layer, notes in sorted(layers.items()):
                slots = [[] for _ in range(slots_count)]
                timing = []
                for note in sorted(notes, key=lambda n: (n["onset_tick"], n["id"])):
                    tick = note["onset_tick"]
                    choices = nearest_grid(tick, origin, unit)
                    timing.append({"note_id": note["id"], "onset_tick": tick,
                                   "velocity": note["velocity"],
                                   "nearest_grid_slots": [{"slot": k, "offset_ticks": int(delta)} for k,delta in choices]})
                    if (tick-origin)%unit == 0:
                        slots[(tick-origin)//unit].append(note["velocity"])
                on_grid = all(item["nearest_grid_slots"][0]["offset_ticks"] == 0 for item in timing)
                candidates = accent_relations(slots) if denominator == 8 and on_grid else []
                reliable_releases = not any(w["kind"] in {"overlapping_same_key", "unmatched_attack", "unmatched_release"}
                                            for w in features.get("warnings", []))
                readings = metric_hierarchy((numerator, denominator), slots, unit, origin,
                                            notes if reliable_releases else (), layer[2] is not None) if on_grid else []
                yield {"span_ticks": [origin, origin+bar_length], "signature": [numerator, denominator],
                       "meter_anchor_tick": start, "bar_index_in_meter_region": bar,
                       "source_layer": {"track": layer[0], "channel": layer[1], "gm_percussion_key": layer[2]},
                       "grid_unit_ticks": unit, "grid_slot_count": slots_count,
                       "on_grid": on_grid, "attacks": timing, "velocity_slots": slots,
                       "grouping_candidates": candidates, "metric_readings": readings,
                       "metric_release_pairing_reliable": reliable_releases,
                       "subdivision_profile": subdivision_profile(timing, origin, ppq, numerator)
                       if denominator == 4 else None}
