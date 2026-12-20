"""Exact **kern reciprocal durations on an explicitly chosen tick grid."""
from fractions import Fraction


def reciprocal_ticks(number, ratio, dots, ppq):
    if ppq <= 0 or not number.isdigit() or any(c!='.' for c in dots):
        raise ValueError('Invalid kern reciprocal')
    if set(number)=={'0'}:
        if ratio is not None:
            raise ValueError('Ratio with a long-value zero reciprocal')
        value=Fraction(2**len(number))
    else:
        if number.startswith('0') or (ratio is not None and (not ratio.isdigit() or int(ratio)<=0)):
            raise ValueError('Invalid kern reciprocal')
        value=Fraction(int(ratio) if ratio is not None else 1,int(number))
    ticks=4*ppq*value*sum(Fraction(1,2**i) for i in range(len(dots)+1))
    if ticks.denominator!=1 or ticks<=0:
        raise ValueError('Duration not represented on selected tick grid')
    return int(ticks)
