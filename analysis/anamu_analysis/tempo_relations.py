"""Exact clock arithmetic and equivalence of independently specified durations."""
from bisect import bisect_right
from fractions import Fraction


DEFAULT_QUARTER_US = 500000  # SMF playback convention, not a declared tempo.
VALUES = {
    "sixteenth": Fraction(1, 4), "eighth_triplet": Fraction(1, 3),
    "eighth": Fraction(1, 2), "quarter_triplet": Fraction(2, 3),
    "dotted_eighth": Fraction(3, 4), "quarter": Fraction(1),
    "half_triplet": Fraction(4, 3), "dotted_quarter": Fraction(3, 2),
    "half": Fraction(2), "dotted_half": Fraction(3), "whole": Fraction(4),
}


def rational(value):
    f = Fraction(value)
    return [f.numerator, f.denominator]


def quarter_length_of_bar(signature):
    return Fraction(4*signature[0], signature[1]) if signature else None


class TempoClock:
    """Piecewise constant tempo map, with exact elapsed microseconds."""
    def __init__(self, ppq, changes):
        if ppq <= 0:
            raise ValueError("positive PPQ required")
        mapping = {0: DEFAULT_QUARTER_US}
        for tick, tempo in changes:
            if tick < 0 or tempo <= 0:
                raise ValueError("invalid tempo event")
            mapping[tick] = tempo
        self.ppq = ppq
        self.ticks = sorted(mapping)
        self.tempos = [mapping[t] for t in self.ticks]
        self.elapsed = [Fraction(0)]
        for i in range(1, len(self.ticks)):
            self.elapsed.append(self.elapsed[-1]+Fraction((self.ticks[i]-self.ticks[i-1])*self.tempos[i-1], ppq))

    def at(self, tick):
        if tick < 0:
            raise ValueError("negative tick")
        i = bisect_right(self.ticks, tick)-1
        return self.elapsed[i]+Fraction((tick-self.ticks[i])*self.tempos[i], self.ppq)

    def between(self, start, end):
        return self.at(end)-self.at(start)


def compare_clocks(before_tempo, after_tempo, before_meter, after_meter):
    """Separate nominal quarter/measure changes and arithmetic note-value equivalences."""
    old_bar, new_bar = quarter_length_of_bar(before_meter), quarter_length_of_bar(after_meter)
    old_us = old_bar*before_tempo if old_bar is not None else None
    new_us = new_bar*after_tempo if new_bar is not None else None
    matches = []
    for a, old in VALUES.items():
        for b, new in VALUES.items():
            if old*before_tempo == new*after_tempo:
                matches.append({"before_value": a, "after_value": b,
                                "duration_us": rational(old*before_tempo)})
    return {"quarter_duration_ratio_after_to_before": rational(Fraction(after_tempo, before_tempo)),
            "nominal_bar_duration_us_before": rational(old_us) if old_us is not None else None,
            "nominal_bar_duration_us_after": rational(new_us) if new_us is not None else None,
            "nominal_bar_duration_ratio_after_to_before": rational(new_us/old_us) if old_us is not None and new_us is not None else None,
            "equal_value_candidates": matches,
            "quarter_duration_preserved": before_tempo == after_tempo,
            "nominal_bar_duration_preserved": old_us == new_us if old_us is not None and new_us is not None else None}


def clock_span_profile(clock, start, end, reference_quarter_us):
    """Exact elapsed-time departures from an explicitly chosen constant reference."""
    if end <= start or reference_quarter_us <= 0:
        raise ValueError("positive span and reference required")
    boundaries = [start] + [t for t in clock.ticks if start < t < end] + [end]
    segments, residuals = [], [Fraction(0)]
    for a, b in zip(boundaries, boundaries[1:]):
        actual = clock.between(a, b)
        expected = Fraction((b-a)*reference_quarter_us, clock.ppq)
        residuals.append(residuals[-1]+actual-expected)
        segments.append({"span_ticks": [a,b], "quarter_us": rational(actual*clock.ppq/(b-a)),
                         "duration_us": rational(actual), "departure_us": rational(actual-expected)})
    return {"span_ticks": [start,end], "reference_quarter_us": reference_quarter_us,
            "segments": segments, "duration_us": rational(clock.between(start,end)),
            "boundary_departures_us": [rational(v) for v in residuals],
            "net_departure_us": rational(residuals[-1]),
            "opposing_departures": any(v > 0 for v in (b-a for a,b in zip(residuals,residuals[1:]))) and
                                   any(v < 0 for v in (b-a for a,b in zip(residuals,residuals[1:]))),
            "compensated": residuals[-1] == 0 and any(residuals),
            "reference_is_hypothesis": True}


def pivot_evidence(candidates, before, after, boundary):
    """Arithmetic pivot alternatives, qualified by adjacent observed intervals."""
    result = []
    for candidate in candidates:
        duration = candidate["duration_us"]
        old = [i for i in before if i["duration_us"] == duration]
        new = [i for i in after if i["duration_us"] == duration]
        if not old and not new:
            continue
        result.append(dict(candidate, before_matches=old, after_matches=new,
            before_consecutive_pair=any(a["ticks"][1]==b["ticks"][0] for a,b in zip(old,old[1:])),
            after_consecutive_pair=any(a["ticks"][1]==b["ticks"][0] for a,b in zip(new,new[1:])),
            touches_boundary=bool(old and new and old[-1]["ticks"][1]==boundary==new[0]["ticks"][0]),
            status="observed_both_sides" if old and new else "one_side_only"))
    return result
