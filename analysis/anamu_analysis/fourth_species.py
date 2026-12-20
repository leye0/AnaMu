"""Declared fourth-species evaluation on two explicit monophonic lines."""
from bisect import bisect_right
from .contrapuntal_relations import BASS_CONSONANT, grid_position
from .voice_leading import step


def evaluate_fourth_species(lines, cantus_line, patient_line, *, basis='chromatic',
                            require_half_syncopation=True, require_stable_partner=True,
                            accent='none', signatures=(), ticks_per_quarter=480,
                            allow_consonant_syncopation=True, require_terminal_perfect=False):
    """Check each contiguous cantus boundary, not every vertical independently.

    The strict profile requires a prepared held event across the boundary,
    resolution at the midpoint and continuous coverage through the cantus.
    A relaxed profile may permit a changing partner at resolution, but not
    skip intermediate partner changes. Meter is evidence, never inferred
    historical tactus. Consonant syncopations need not descend by step.
    """
    if cantus_line == patient_line or basis not in ('written', 'chromatic') or accent not in ('none', 'beat', 'bar'):
        raise ValueError('Select distinct lines, interval basis and accent convention')
    signatures = tuple(signatures)
    anchors, patients = lines[cantus_line], lines[patient_line]
    for ns in (anchors, patients):
        if not ns or any(n.get('kind', 'note') != 'note' or n['release_tick'] <= n['onset_tick'] for n in ns):
            raise ValueError('Explicit nonempty monophonic pitched lines required')
        if any(a['release_tick'] > b['onset_tick'] for a,b in zip(ns, ns[1:])):
            raise ValueError('Overlapping or unordered notes')
    if len({n['id'] for n in (*anchors, *patients)}) != len(anchors)+len(patients):
        raise ValueError('Source note IDs must be unique')
    ad = [n['onset_tick'] for n in anchors]
    pd = [n['onset_tick'] for n in patients]
    def active(ns, dates, tick):
        i = bisect_right(dates, tick)-1
        return ns[i] if i >= 0 and tick < ns[i]['release_tick'] else None
    def interval(a,b):
        gap = b['midi_key']-a['midi_key']
        spelled = None
        consonant = abs(gap)%12 in BASS_CONSONANT
        if basis == 'written':
            if any(n.get('diatonic_index') is None for n in (a,b)):
                consonant = None
            else:
                from .score_counterpoint import written_interval
                spelled = written_interval(a,b)
                consonant = None if spelled['family']=='unclassified' else spelled['family']=='consonant'
        return {'note_ids':[a['id'],b['id']], 'signed_interval_semitones':gap,
                'consonant':consonant,'written_interval':spelled}
    terminal=None
    if require_terminal_perfect:
        a,b=anchors[-1],patients[-1]
        evidence=interval(a,b)
        perfect=abs(evidence['signed_interval_semitones'])%12==0
        if basis=='written':
            w=evidence['written_interval']
            perfect=None if w is None else w['quality']=='perfect' and w['generic_number']%7==1
        together=a['release_tick']==b['release_tick'] and a['onset_tick']==b['onset_tick']
        terminal=dict(evidence,coattack_and_corelease=together,allowed=False if not together else perfect)
    rows = []
    for pre, agent in zip(anchors, anchors[1:]):
        t = agent['onset_tick']
        row = {'tick':t,'anchor_note_id':agent['id'],'previous_anchor_note_id':pre['id'],
               'metric':grid_position(t,ticks_per_quarter,signatures),'checks':{}}
        rows.append(row)
        checks = row['checks']
        if pre['release_tick'] != t:
            row.update(kind='cantus_gap',outcome='undetermined')
            continue
        held = active(patients,pd,t)
        if held is None or held['onset_tick'] == t:
            before = active(patients,pd,t-1)
            if terminal and terminal['allowed'] is True and agent is anchors[-1] and before and before['release_tick']==t:
                prepared=interval(pre,before)
                row.update(kind='declared_terminal_coattack',preparation=prepared,
                           boundary_interval=interval(agent,held),outcome='satisfied_within_declared_profile' if prepared['consonant'] is True else 'violated' if prepared['consonant'] is False else 'undetermined')
                continue
            row.update(kind='no_held_patient',outcome='violated',
                       patient_note_id=held['id'] if held else None,
                       same_pitch_reattack=bool(held and before and held['midi_key']==before['midi_key']),
                       boundary_interval=interval(agent,held) if held else None)
            continue
        prep, encounter = interval(pre,held), interval(agent,held)
        end = held['release_tick']
        res = active(patients,pd,end)
        partner = active(anchors,ad,end)
        intermediate = [n['id'] for n in anchors[bisect_right(ad,t):bisect_right(ad,end-1)]]
        row.update(patient_note_id=held['id'],patient_register='upper' if encounter['signed_interval_semitones']>0 else 'lower' if encounter['signed_interval_semitones']<0 else 'unison',
                   preparation=dict(prep,span_ticks=[max(pre['onset_tick'],held['onset_tick']),t]),
                   encounter=dict(encounter,span_ticks=[t,min(end,agent['release_tick'])]),
                   held_end_tick=end,intermediate_anchor_ids=intermediate,
                   written_tie_crossing=None if basis=='chromatic' else any(s==t for s in held.get('tie_continuation_ticks',())))
        # Actual hold, not inferred tie glyph; merged notes can be unsplit values.
        if basis=='written' and 'tie_continuation_ticks' not in held:
            row['written_tie_crossing']=None
        checks['prepared_consonance']=prep['consonant']
        if require_half_syncopation:
            checks['half_syncopation']=(2*held['onset_tick']==pre['onset_tick']+t and 2*end==t+agent['release_tick'])
        if accent!='none':
            metric=row['metric']
            checks['declared_accent']=None if metric is None else metric['on_encoded_beat' if accent=='beat' else 'on_encoded_measure_start']
        if res is None or partner is None or res['onset_tick'] != end:
            row.update(kind='held_without_observed_resolution',outcome='violated' if False in checks.values() else 'undetermined')
            continue
        resolution=interval(partner,res)
        delta=res['midi_key']-held['midi_key']
        joint=step(delta)
        if basis=='written':
            joint=None if any(n.get('diatonic_index') is None for n in (held,res)) else joint and abs(res['diatonic_index']-held['diatonic_index'])==1
        same=partner['id']==agent['id']
        stationary=partner['midi_key']==agent['midi_key']
        row.update(resolution=dict(resolution,span_ticks=[end,min(res['release_tick'],partner['release_tick'])]),
                   patient_move_semitones=delta,step_resolution=joint,
                   partner_same_event_at_resolution=same,partner_stationary_pitch_at_resolution=stationary)
        checks['no_intermediate_anchor_change']=not intermediate
        checks['continuous_partner_to_resolution']=same or (not intermediate and agent['release_tick']==partner['onset_tick']==end)
        checks['resolution_consonance']=resolution['consonant']
        if require_half_syncopation:
            checks['coverage_to_next_boundary']=res['release_tick']>=agent['release_tick']
        if encounter['consonant'] is False:
            row['kind']='prepared_dissonant_suspension' if prep['consonant'] is True else 'unprepared_held_dissonance'
            checks['descending_step']=None if joint is None else joint and delta<0
            if require_stable_partner:
                checks['same_partner_event']=same
        elif encounter['consonant'] is True:
            row['kind']='consonant_syncopation'
            checks['consonant_syncopation_allowed']=allow_consonant_syncopation
        else:
            row['kind']='unknown_interval'
            checks['encounter_classified']=None
        row['outcome']='violated' if False in checks.values() else 'undetermined' if None in checks.values() else 'satisfied_within_declared_profile'
    chains=[]
    for a,b in zip(rows,rows[1:]):
        if a.get('resolution') and b.get('encounter') and a['resolution']['note_ids'][1]==b.get('patient_note_id'):
            chains.append({'boundary_ticks':[a['tick'],b['tick']], 'shared_note_id':b['patient_note_id']})
    statuses={r['outcome'] for r in rows} or {'undetermined'}
    if terminal is not None:
        statuses.add('violated' if terminal['allowed'] is False else 'undetermined' if terminal['allowed'] is None else 'satisfied_within_declared_profile')
    return {'relation':'declared_fourth_species','basis':basis,'cantus_line':cantus_line,'patient_line':patient_line,
            'boundaries':rows,'resolution_preparation_chains':chains,'terminal':terminal,
            'outcome':'violated' if 'violated' in statuses else 'undetermined' if 'undetermined' in statuses else 'satisfied_within_declared_profile',
            'convention':{'require_half_syncopation':require_half_syncopation,'require_stable_partner':require_stable_partner,
                          'accent':accent,'allow_consonant_syncopation':allow_consonant_syncopation,'require_terminal_perfect':require_terminal_perfect},
            'historical_style_compliance':'not_established'}
