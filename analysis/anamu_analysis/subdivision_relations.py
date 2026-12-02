"""Exact alternative subdivisions and anchored unequal pairs, without quantization."""
from fractions import Fraction
from collections import Counter


DIVISIONS = (2, 3, 4, 5, 6, 8)


def rational(value):
    value = Fraction(value)
    return [value.numerator, value.denominator]


def subdivision_profile(attacks, origin, unit, count, divisions=DIVISIONS):
    """Compare positions within explicit equal cells; retain sparse-grid alternatives.

    An attack at the origin is not evidence for a subdivision. A cell with all
    three thirds occupied is stronger structural evidence than two positions
    compatible with thirds, but neither proves written tuplets or heard swing.
    """
    if unit <= 0 or count <= 0 or any(d < 2 for d in divisions):
        raise ValueError('positive cell size/count and subdivisions >= 2 required')
    cells = [{} for _ in range(count)]
    for a in attacks:
        delta = a['onset_tick'] - origin
        if 0 <= delta < unit * count:
            cell, offset = divmod(delta, unit)
            cells[cell].setdefault(offset, []).append(a['note_id'])
    profiles = []
    for d in divisions:
        errors = []
        complete, informative = [], []
        for i, dates in enumerate(cells):
            slots = set()
            exact = True
            for offset in sorted(dates):
                phase = Fraction(offset * d, unit)
                lo = phase.numerator // phase.denominator
                error = min(abs(Fraction(offset) - Fraction(j * unit, d))
                            for j in (lo, lo + 1))
                errors.append(error)
                if error:
                    exact = False
                else:
                    slots.add(int(phase))
            if exact and any(slots - {0}):
                informative.append(i)
            if exact and slots == set(range(d)):
                complete.append(i)
        profiles.append({'divisions': d, 'exact_dates': sum(e == 0 for e in errors),
                         'within_half_tick_dates': sum(e <= Fraction(1, 2) for e in errors),
                         'max_abs_residual_ticks': rational(max(errors, default=0)),
                         'mean_abs_residual_ticks': rational(sum(errors) / len(errors) if errors else 0),
                         'informative_exact_cells': informative, 'fully_occupied_cells': complete})
    pairs = []
    for i, dates in enumerate(cells):
        # A nominal quarter boundary is not a fabricated third attack. Preserve
        # whether the next actual cell starts with an attack as separate evidence.
        if len(dates) != 2 or 0 not in dates:
            continue
        offset = max(dates)
        ratio = Fraction(offset, unit - offset)
        pairs.append({'cell': i, 'span_ticks': [origin + i * unit, origin + (i + 1) * unit],
                      'first_ids': dates[0], 'second_ids': dates[offset],
                      'next_boundary_ids': cells[i+1].get(0, []) if i+1 < count else [],
                      'nominal_interval_ticks': [offset, unit - offset],
                      'first_fraction': rational(Fraction(offset, unit)), 'ratio': rational(ratio)})
    return {'cell_ticks': unit, 'cell_count': count,
            'distinct_dates': sum(map(len, cells)),
            'grid_candidates': profiles, 'anchored_pairs': pairs,
            'pair_ratio_counts': [{'ratio': list(r), 'count': c} for r, c in
                                  sorted(Counter(tuple(p['ratio']) for p in pairs).items())]}
