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

# Distinct subdivisions of a declared parent cell; factorisations are
# alternatives of the same lattice, not evidence of nested notation.
FINE_DIVISIONS = (2, 3, 4, 5, 6, 7, 8, 9, 10, 12, 14, 15, 16, 21)


def factor_paths(number):
    if number == 1:
        return [()]
    return [(d,)+tail for d in (2,3,5,7) if number%d==0
            for tail in factor_paths(number//d)]


def cell_grid_evidence(dates, start, end, division):
    """Half-open rational cell, signed nearest residuals and rounding evidence.

    Half-tick tolerance describes representability, not a performance threshold.
    Endpoints of the next cell are never borrowed to complete this cell.
    """
    length=Fraction(end)-start
    if length<=0 or division<2:
        raise ValueError('positive cell and subdivision >=2 required')
    step=length/division
    assigned=[]
    for tick in sorted(dates):
        if not start<=tick<end:
            continue
        phase=(Fraction(tick)-start)/step
        lo=phase.numerator//phase.denominator
        choices=[(i,Fraction(tick)-start-i*step) for i in (lo,lo+1)]
        best=min(abs(v) for _,v in choices)
        nearest=[(i,v) for i,v in choices if abs(v)==best]
        assigned.append({'tick':rational(tick),'nearest':[
            {'slot':i,'residual_ticks':rational(v)} for i,v in nearest]})
    def complete_with(tolerance):
        slots=[]
        for item in assigned:
            options=item['nearest']
            if len(options)!=1 or abs(Fraction(*options[0]['residual_ticks']))>tolerance:
                return False
            slots.append(options[0]['slot'])
        return len(slots)==division and set(slots)==set(range(division))
    exact=sum(any(Fraction(*v['residual_ticks'])==0 for v in a['nearest']) for a in assigned)
    close=sum(any(abs(Fraction(*v['residual_ticks']))<=Fraction(1,2) for v in a['nearest']) for a in assigned)
    informative=any(Fraction(*a['tick'])!=start for a in assigned)
    internal_close=[any(0<=v['slot']<division and abs(Fraction(*v['residual_ticks']))<=Fraction(1,2)
                        for v in a['nearest']) for a in assigned]
    non_origin_close=any(0<v['slot']<division and abs(Fraction(*v['residual_ticks']))<=Fraction(1,2)
                         for a in assigned for v in a['nearest'])
    full=complete_with(0)
    rounded=complete_with(Fraction(1,2))
    # A complete observed lattice also admits multiple ordered factorisations.
    # Keep them only as geometry; no hierarchical accent or written tuplet inferred.
    return {'divisions':division,'step_ticks':rational(step),
            'exact_dates':exact,'within_half_tick_dates':close,
            'informative_exact':bool(informative and exact==len(assigned)),
            'informative_half_tick':bool(non_origin_close and all(internal_close)),
            'complete_exact':full,'complete_half_tick':rounded,
            'nonintegral_step':step.denominator!=1,
            'factor_paths':[list(p) for p in factor_paths(division) if len(p)>1],
            'assignments':assigned}


def rational_cell_profile(attacks, bounds, divisions=FINE_DIVISIONS):
    """Evaluate explicit adjacent cells; preserve actual next-boundary attacks."""
    from bisect import bisect_left
    by_date={}
    for a in attacks:
        by_date.setdefault(a['onset_tick'],[]).append(a['note_id'])
    ticks=sorted(by_date)
    for start,end in zip(bounds,bounds[1:]):
        if end<=start:
            raise ValueError('strictly increasing cell boundaries required')
        dates=ticks[bisect_left(ticks,start):bisect_left(ticks,end)]
        if not dates:
            continue
        candidates=[]
        for d in divisions:
            e=cell_grid_evidence(dates,start,end,d)
            # Retain signed per-date assignments for compatible candidates.
            # Incompatible candidates retain counts; the raw dates and lattice
            # allow deterministic reconstruction without duplicating large arrays.
            if not e['informative_half_tick']:
                e.pop('assignments')
            candidates.append(e)
        pair=None
        if len(dates)==2 and dates[0]==start:
            offset=Fraction(dates[1])-start
            pair={'ratio':rational(offset/(end-dates[1])),
                  'interval_ticks':[rational(offset),rational(end-dates[1])],
                  'next_boundary_ids':by_date.get(end,[])}
        # A coarse partition can contain different evidenced subdivisions.
        # Keep local child alternatives without multiplying them into one
        # global hypothesis. Require at least one internal date in every child.
        nested=[]
        for parent in (2,3):
            if len(dates)<2*parent:
                continue
            child_size=(Fraction(end)-start)/parent
            children=[]
            for i in range(parent):
                a=start+i*child_size
                z=a+child_size
                local=[t for t in dates if a<=t<z]
                supported=[d for d in (2,3,4,5,7) if
                           cell_grid_evidence(local,a,z,d)['complete_half_tick']]
                if not supported:
                    break
                children.append({'span_ticks':[rational(a),rational(z)],
                                 'complete_child_divisions':supported})
            if len(children)==parent:
                nested.append({'parent_division':parent,'children':children})
        yield {'span_ticks':[rational(start),rational(end)],
               'dates':[{'tick':rational(t),'note_ids':by_date[t]} for t in dates],
               'next_boundary_ids':by_date.get(end,[]),
               'candidates':candidates,'anchored_pair':pair,'nested_cell_candidates':nested}


def subdivision_contexts(features, divisions=FINE_DIVISIONS):
    """Quarter, written denominator and compound-beat grids independently.

    Use only complete encoded integral measures, but rational internal cells
    work even when PPQ is not divisible by the subdivisions. Never bridge a
    signature anchor with a presumed beat. A boundary attack may be observed
    even when it belongs to the following measure.
    """
    from bisect import bisect_left, bisect_right
    from collections import defaultdict
    from .percussion_relations import measure_grid
    ppq=features['ticks_per_quarter']
    if ppq<=0:
        return
    layers=defaultdict(list)
    velocity_by_id={n['id']:n['velocity'] for n in features['notes']}
    for n in features['notes']:
        key=(n['track'],n['channel'],n['midi_key'] if
             features.get('profile_declared')=='gm1' and n['channel']==9 else -1)
        layers[key].append({'note_id':n['id'],'onset_tick':n['onset_tick']})
    for key,attacks in sorted(layers.items()):
        attacks.sort(key=lambda n:n['onset_tick'])
        ticks=[a['onset_tick'] for a in attacks]
        for span in measure_grid(features):
            start,end=span['span_ticks']
            num,den=span['signature']
            if span['partial'] or den not in (2,4,8,16):
                continue
            lo,hi=bisect_left(ticks,start),bisect_left(ticks,end)
            if lo==hi:
                continue
            ns=attacks[lo:bisect_right(ticks,end)]
            unit=Fraction(4*ppq,den)
            schemes={unit:['denominator_unit']}
            if (end-start)%ppq==0:
                schemes.setdefault(Fraction(ppq),[]).append('quarter')
            if num>=6 and num%3==0 and den>=8:
                schemes.setdefault(3*unit,[]).append('compound_conventional')
            if den==8 and num>=5:
                schemes.setdefault(Fraction(end-start),[]).append('whole_measure_partition')
            # For an exact eighth-grid surface, reuse observed grouping
            # support for additive parent cells (e.g. 3+2+2 in 7/8).
            eighth=Fraction(ppq,2)
            if den in (4,8) and (end-start)%eighth==0:
                from .grouping_transitions import observed_groupings
                if all((a['onset_tick']-start)%eighth==0 for a in ns if a['onset_tick']<end):
                    values=[[] for _ in range(int((end-start)/eighth))]
                    for a in ns:
                        if a['onset_tick']<end:
                            values[int((a['onset_tick']-start)/eighth)].append(velocity_by_id[a['note_id']])
                    for grouping in observed_groupings(values):
                        groups=grouping['groups']
                        if len(set(groups))<2:
                            continue
                        bounds=[start]
                        for g in groups:
                            bounds.append(bounds[-1]+g*eighth)
                        yield {'kind':'rational_subdivision_context','span_ticks':[start,end],
                               'signature':span['signature'],'source_layer':list(key),
                               'parent_cell_ticks':None,'parent_readings':['observed_additive_grouping'],
                               'parent_grouping':grouping,
                               'cells':list(rational_cell_profile(ns,bounds,divisions))}
            for cell,labels in sorted(schemes.items()):
                count=Fraction(end-start)/cell
                if count.denominator!=1:
                    continue
                bounds=[start+i*cell for i in range(int(count)+1)]
                rows=list(rational_cell_profile(ns,bounds,divisions))
                yield {'kind':'rational_subdivision_context','span_ticks':[start,end],
                       'signature':span['signature'],'source_layer':list(key),
                       'parent_cell_ticks':rational(cell),'parent_readings':labels,
                       'cells':rows}
