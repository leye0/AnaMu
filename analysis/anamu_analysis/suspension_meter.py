"""Compare explicit contrapuntal-unit groupings without inferring historical tactus."""
from collections import defaultdict
from fractions import Fraction


def _rational(value):
    return [value.numerator, value.denominator]


def grouping_hypotheses(unit, dissonance_tick, perfection_tick, meters, barlines, ppq):
    """Two- and three-unit grids sharing an actual written bar origin.

    The dissonance meter is used, not the meter after a possible change at
    perfection. A grid is only a conditional hearing. Its compatibility
    with encoded bars and its placement of perfection are separate facts.
    """
    if unit <= 0 or ppq <= 0 or perfection_tick-dissonance_tick != 2*unit:
        raise ValueError('Expected two equal positive contrapuntal units')
    regions = sorted(meters, key=lambda m: m['tick'])
    current = next((m for m in reversed(regions) if m['tick']<=dissonance_tick), None)
    later = [m for m in regions if dissonance_tick<m['tick']<=perfection_tick]
    signature = current.get('signature') if current else None
    if not signature or min(signature)<=0:
        return {'status':'unknown_meter','candidates':[], 'historical_tactus':'not_established'}
    numerator, denominator, ratio = signature
    beat = Fraction(4*ppq*ratio, denominator)
    bar = numerator*beat
    bars = sorted({b['tick'] for b in barlines if current['tick']<=b['tick']<=dissonance_tick})
    if not bars:
        return {'status':'unknown_bar_origin','candidates':[], 'historical_tactus':'not_established'}
    origin=bars[0]
    relevant_bars = sorted({b['tick'] for b in barlines if origin<=b['tick']<=perfection_tick})
    irregular_bars = [t for t in relevant_bars if (t-origin)%bar]
    units=bar/Fraction(unit)
    phase_ticks=[dissonance_tick-unit,dissonance_tick,dissonance_tick+unit,perfection_tick]
    candidates=[]
    if units.denominator==1:
        for size in (2,3):
            duration=size*unit
            # Compare within-bar groupings and two-bar regrouping only.
            span_bars=1 if units%size==0 else 2 if (2*units)%size==0 else None
            if span_bars is None:
                continue
            if any((tick-origin)%unit for tick in phase_ticks):
                continue
            for offset in range(size) if span_bars==2 else (0,):
                group_origin=origin+offset*unit
                positions=[int((tick-group_origin)//unit)%size+1 for tick in phase_ticks]
                candidates.append({'group_size':size,'group_ticks':duration,'origin_tick':group_origin,
                    'offset_units':offset,'bars_per_regrouping':span_bars,'phase_slots':positions,
                    'perfection_on_group_start':positions[-1]==1,
                    'dissonance_on_group_start':positions[1]==1,
                    'written_bar_alignment':span_bars==1,
                    'relation':'within_bar_grouping' if span_bars==1 else 'two_bar_regrouping_candidate'})
    return {'status':'meter_change_at_or_before_perfection' if later else 'irregular_written_bar_grid' if irregular_bars else 'conditional_comparison',
            'meter_origin_tick':current['tick'],'written_signature':signature,
            'written_beat_ticks':_rational(beat),'written_bar_ticks':_rational(bar),
            'units_per_written_bar':_rational(units),'nominal_phase_ticks':phase_ticks,
            'perfection_on_written_barline':perfection_tick in relevant_bars,
            'perfection_written_beat_offset':_rational(Fraction((perfection_tick-origin)%bar)/beat),
            'irregular_bar_ticks':irregular_bars,
            'meter_changes':later,'candidates':candidates,'historical_tactus':'not_established'}


def compare_groupings(profiles):
    """Compare fixed grids across distinct perfection dates in one meter region.

    Multiple patients of the same cadence are one temporal witness. Changes
    of phase alignment are evidence against a fixed end-accented hearing,
    not proof of an actual hemiola or a perceptual meter change.
    """
    groups=defaultdict(list)
    for i,p in enumerate(profiles):
        metric=p.get('grouping_hypotheses',{})
        if metric.get('status')!='conditional_comparison':
            continue
        groups[(metric['meter_origin_tick'],p['unit_ticks'])].append((i,p,metric))
    result=[]
    for (origin,unit), rows in sorted(groups.items()):
        grids=defaultdict(lambda:defaultdict(list))
        all_dates={p['perfection']['span_ticks'][0] for _,p,_ in rows}
        for i,p,metric in rows:
            tick=p['perfection']['span_ticks'][0]
            for c in metric['candidates']:
                key=(c['group_size'],c['origin_tick'],c['bars_per_regrouping'])
                grids[key][tick].append((i,c['perfection_on_group_start']))
        for (size,grid_origin,bars), dates in sorted(grids.items()):
            if len(dates)<2:
                continue
            witnesses=[{'perfection_tick':tick,'profile_indices':[i for i,_ in rs],
                        'on_group_start':all(v for _,v in rs)} for tick,rs in sorted(dates.items())]
            missing=sorted(all_dates-set(dates))
            result.append({'meter_origin_tick':origin,'unit_ticks':unit,'group_size':size,
                'grid_origin_tick':grid_origin,'bars_per_regrouping':bars,'witnesses':witnesses,
                'missing_perfection_ticks':missing,'coverage_complete':not missing,
                'all_perfections_on_group_start':False if any(not w['on_group_start'] for w in witnesses) else None if missing else True,
                'historical_tactus':'not_established'})
    return result
