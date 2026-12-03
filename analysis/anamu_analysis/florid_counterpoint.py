"""Integrate mixed contrapuntal rhythms and local roles over a declared cantus."""
from collections import Counter
from fractions import Fraction
from .subdivided_species import evaluate_subdivided_species
from .fourth_species import evaluate_fourth_species
from .contrapuntal_relations import ornament_relations, grid_position
from .voice_leading import step


def evaluate_florid_counterpoint(lines, cantus_line, mobile_line, *, basis='chromatic',
                                  weak_policy='off_anchor', signatures=(), ticks_per_quarter=480,
                                  allow_neighbor=True, suspension_accent='none'):
    """A pair-relative phrase profile, not an inferred species or style.

    Retain all rhythm changes and use the existing species evaluators for
    regular subdivisions and held boundaries. For irregular subdivisions,
    use the existing bass-relative ornament operator, with written steps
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
    for i,p in enumerate(profiles[2]['anchor_profiles']):
        aid = p['anchor_note_id']
        row = {'anchor_note_id':aid,'span_ticks':p['span_ticks'],'events':[]}
        rows.append(row)
        if 'slots' not in p:
            row.update(rhythm='incomplete_coverage',status='undetermined')
            timeline.append(None)
            continue
        count=p['attack_count']
        if p['carry_in'] or p['carry_out']:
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
    def frame(e):
        ids={cantus_line:e['anchor_note_id'],mobile_line:e['note_id']}
        return {'lines':{line:notes[uid]['midi_key'] for line,uid in ids.items()},'line_note_ids':ids}
    def written_steps(triple):
        ns=[notes[e['note_id']] for e in triple]
        if basis!='written': return True
        if any(n.get('diatonic_index') is None for n in ns): return None
        return all(abs(b['diatonic_index']-a['diatonic_index'])==1 and step(b['midi_key']-a['midi_key']) for a,b in zip(ns,ns[1:]))
    for i,e in enumerate(timeline):
        if e is None or e['consonant'] is not False or not e['attack_in_anchor'] or not 0<i<len(timeline)-1:
            continue
        a,b=timeline[i-1],timeline[i+1]
        if a is None or b is None or a['span_ticks'][1]!=e['span_ticks'][0] or e['span_ticks'][1]!=b['span_ticks'][0]:
            continue
        if a['consonant'] is not True or b['consonant'] is not True or not b['attack_in_anchor']:
            continue
        for r in ornament_relations(frame(a),frame(e),frame(b),e['metric']):
            if r['upper_line']!=mobile_line or r['bass_line']!=cantus_line:
                continue
            kind={'stepwise_passing_dissonance_candidate':'passing','stepwise_neighbor_dissonance_candidate':'neighbor'}.get(r['relation'])
            if kind=='neighbor' and basis=='written' and notes[a['note_id']].get('diatonic_index')!=notes[b['note_id']].get('diatonic_index'):
                continue
            if kind and written_steps((a,e,b)) is True and not any(c['role']==kind for c in e['role_candidates']):
                e['role_candidates'].append({'role':kind,'evidence':r,'source':'ornament_relations'})
    for row in rows:
        if not row['events']: continue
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
        row['status']='violated' if 'ornament_on_required_consonance' in statuses else 'undetermined' if statuses & {'undetermined','undetermined_dissonance'} else 'supported'
    changes=[]
    for a,b in zip(rows,rows[1:]):
        if (a['span_ticks'][1]==b['span_ticks'][0] and a['rhythm']!=b['rhythm']
                and 'incomplete_coverage' not in (a['rhythm'],b['rhythm'])):
            changes.append({'tick':b['span_ticks'][0],'from':a['rhythm'],'to':b['rhythm'],'anchor_ids':[a['anchor_note_id'],b['anchor_note_id']]})
    outside=profiles[2]['mobile_without_anchor_note_ids']
    gaps=[[a['span_ticks'][1],b['span_ticks'][0]] for a,b in zip(rows,rows[1:]) if a['span_ticks'][1]!=b['span_ticks'][0]]
    statuses={r['status'] for r in rows}
    return {'relation':'declared_florid_pair_profile','cantus_line':cantus_line,'mobile_line':mobile_line,
            'basis':basis,'weak_policy':weak_policy,'allow_neighbor':allow_neighbor,'suspension_accent':suspension_accent,
            'anchors':rows,'observed_mixed_rhythm':len({r['rhythm'] for r in rows}-{'incomplete_coverage'})>1,
            'rhythm_counts':dict(Counter(r['rhythm'] for r in rows)), 'rhythm_changes':changes,
            'event_status_counts':dict(Counter(e['status'] for r in rows for e in r['events'])),
            'cantus_gaps':gaps,'mobile_without_anchor_note_ids':outside,
            'outcome':'violated' if 'violated' in statuses else 'undetermined' if gaps or outside or 'undetermined' in statuses else 'supported_within_declared_profile',
            'not_established':['global voice-leading constraints','historical style','formal phrase boundaries'],
            'historical_style_compliance':'not_established'}
