"""Integrate mixed contrapuntal rhythms and local roles over a declared cantus."""
from collections import Counter
from fractions import Fraction
from .subdivided_species import evaluate_subdivided_species
from .fourth_species import evaluate_fourth_species
from .contrapuntal_relations import grid_position
from .florid_support import partial_encounters, stable_pair_ornament, phrase_constraints


def evaluate_florid_counterpoint(lines, cantus_line, mobile_line, *, basis='chromatic',
                                  weak_policy='off_anchor', signatures=(), ticks_per_quarter=480,
                                  allow_neighbor=True, suspension_accent='none',
                                  motion_constraints=(), structural_motion_constraints=(),
                                  max_ambitus=None, max_leap=None, recover_leaps_at=None,
                                  require_terminal_perfect=False):
    """A pair-relative phrase profile, not an inferred species or style.

    Retain all rhythm changes and use the existing species evaluators for
    regular subdivisions and held boundaries. For irregular subdivisions,
    use shared register-independent ornament geometry, with written steps
    checked when available. Unsupported roles remain undetermined.
    """
    if weak_policy not in ('off_anchor', 'off_encoded_beat'):
        raise ValueError('Select an explicit weak-position convention')
    signatures = tuple(signatures)
    common = dict(basis=basis, signatures=signatures, ticks_per_quarter=ticks_per_quarter)
    profiles = {ratio:evaluate_subdivided_species(lines, cantus_line, mobile_line,
                    ratio=ratio, weak_slots=range(1,ratio), **common) for ratio in (2,3,4)}
    held = evaluate_fourth_species(lines, cantus_line, mobile_line, require_half_syncopation=False,
                    require_stable_partner=True, accent=suspension_accent, **common)
    boundaries = {r['anchor_note_id']:r for r in held['boundaries']}
    notes = {n['id']:n for line in (cantus_line,mobile_line) for n in lines[line]}
    rows, timeline = [], []
    mobiles = lines[mobile_line]
    dates = [n['onset_tick'] for n in mobiles]
    for i,p in enumerate(profiles[2]['anchor_profiles']):
        aid = p['anchor_note_id']
        row = {'anchor_note_id':aid,'span_ticks':p['span_ticks'],'events':[]}
        rows.append(row)
        if 'slots' not in p:
            slots,gaps=partial_encounters(notes[aid],mobiles,dates,basis)
            p=dict(p,slots=slots,attack_count=sum(s['attack_in_anchor'] for s in slots),
                   carry_in=bool(slots and not slots[0]['attack_in_anchor']),
                   carry_out=bool(slots and slots[-1]['note_span_ticks'][1]>p['span_ticks'][1]),equal_subdivision=False)
        else:
            gaps=[]
        row['coverage_gaps']=gaps
        count=p['attack_count']
        if gaps:
            rhythm='incomplete_coverage'
        elif p['carry_in'] or p['carry_out']:
            rhythm='boundary_hold'
        elif p['equal_subdivision'] and count in (1,2,3,4):
            rhythm=f'{count}:1'
        else:
            rhythm='irregular_subdivision'
        row.update(rhythm=rhythm,attack_count=count,equal_subdivision=p['equal_subdivision'],
                   carry_in=p['carry_in'],carry_out=p['carry_out'])
        regular = profiles[count]['anchor_profiles'][i] if count in profiles and rhythm==f'{count}:1' else None
        for j,s in enumerate(p['slots']):
            t=s['entry_tick']; end=min(s['note_span_ticks'][1],p['span_ticks'][1]); metric=grid_position(t,ticks_per_quarter,signatures)
            weak=(t>p['span_ticks'][0] if weak_policy=='off_anchor' else None if metric is None else not metric['on_encoded_beat'])
            frac=Fraction(t-p['span_ticks'][0],p['span_ticks'][1]-p['span_ticks'][0])
            e=dict(s,span_ticks=[t,end],anchor_note_id=aid,anchor_fraction=[frac.numerator,frac.denominator],
                   weak_by_policy=weak,metric=metric,role_candidates=[])
            if regular:
                evidence=regular['slots'][j].get('passing_evidence')
                if evidence and evidence['supported'] is True:
                    e['role_candidates'].append({'role':'passing','evidence':evidence,'source':'subdivided_species'})
            if not s['attack_in_anchor'] and j==0:
                b=boundaries.get(aid)
                if b and b.get('patient_note_id')==s['note_id'] and b.get('kind') in ('prepared_dissonant_suspension','consonant_syncopation'):
                    e['role_candidates'].append({'role':b['kind'],'evidence':b,'source':'fourth_species'})
            row['events'].append(e); timeline.append(e)
    for i,e in enumerate(timeline[1:-1],1):
        if e['consonant'] is not False or not e['attack_in_anchor']:
            continue
        candidate=stable_pair_ornament(timeline[i-1:i+2],notes,basis)
        if candidate and not any(c['role']==candidate['role'] for c in e['role_candidates']):
            e['role_candidates'].append(candidate)
    for row in rows:
        if not row['events']:
            row['status']='undetermined'
            continue
        for e in row['events']:
            roles=e['role_candidates']
            if e['consonant'] is True:
                e['status']='consonant'
            elif e['consonant'] is None:
                e['status']='undetermined'
            elif any(c['role']=='prepared_dissonant_suspension' and c['evidence']['outcome']=='satisfied_within_declared_profile' for c in roles):
                e['status']='supported_suspension'
            elif any(c['role']=='passing' or (allow_neighbor and c['role']=='neighbor') for c in roles):
                e['status']='supported_weak_ornament' if e['weak_by_policy'] is True else 'ornament_on_required_consonance' if e['weak_by_policy'] is False else 'undetermined'
            else:
                e['status']='undetermined_dissonance'
        statuses={e['status'] for e in row['events']}
        row['status']='violated' if 'ornament_on_required_consonance' in statuses else 'undetermined' if row['coverage_gaps'] or statuses & {'undetermined','undetermined_dissonance'} else 'supported'
    changes=[]
    for a,b in zip(rows,rows[1:]):
        if (a['span_ticks'][1]==b['span_ticks'][0] and a['rhythm']!=b['rhythm']
                and 'incomplete_coverage' not in (a['rhythm'],b['rhythm'])):
            changes.append({'tick':b['span_ticks'][0],'from':a['rhythm'],'to':b['rhythm'],'anchor_ids':[a['anchor_note_id'],b['anchor_note_id']]})
    outside=profiles[2]['mobile_without_anchor_note_ids']
    gaps=[[a['span_ticks'][1],b['span_ticks'][0]] for a,b in zip(rows,rows[1:]) if a['span_ticks'][1]!=b['span_ticks'][0]]
    statuses={r['status'] for r in rows}
    constraints=phrase_constraints(lines,cantus_line,mobile_line,rows,notes,basis,
        motion_constraints=motion_constraints,structural_motion_constraints=structural_motion_constraints,
        max_ambitus=max_ambitus,max_leap=max_leap,recover_leaps_at=recover_leaps_at,
        require_terminal_perfect=require_terminal_perfect)
    statuses.add(constraints['outcome'])
    return {'relation':'declared_florid_pair_profile','cantus_line':cantus_line,'mobile_line':mobile_line,
            'basis':basis,'weak_policy':weak_policy,'allow_neighbor':allow_neighbor,'suspension_accent':suspension_accent,
            'anchors':rows,'observed_mixed_rhythm':len({r['rhythm'] for r in rows}-{'incomplete_coverage'})>1,
            'rhythm_counts':dict(Counter(r['rhythm'] for r in rows)), 'rhythm_changes':changes,
            'event_status_counts':dict(Counter(e['status'] for r in rows for e in r['events'])),
            'cantus_gaps':gaps,'mobile_without_anchor_note_ids':outside,'phrase_constraints':constraints,
            'outcome':'violated' if 'violated' in statuses else 'undetermined' if gaps or outside or 'undetermined' in statuses else 'supported_within_declared_profile',
            'not_established':['undeclared constraints','historical style','formal phrase boundaries'],
            'historical_style_compliance':'not_established'}
