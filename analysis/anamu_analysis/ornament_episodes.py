"""Ornamental roles in contiguous pair states, not harmonic verdicts."""
from collections import defaultdict, Counter
from .contrapuntal_relations import BASS_CONSONANT, stepwise_ornament_role
from .voice_leading import step


def _accent(metric):
    if metric is None:
        return None
    return 2 if metric['on_encoded_measure_start'] else 1 if metric['on_encoded_beat'] else 0


def episode_roles(pair, before, phases, after, notes, *, basis, metric_at=None):
    """Evaluate both possible patients over an entire dissonance episode.

    A pitch is not a note identity. A moving partner is evidence, not an
    automatic exclusion or proof of harmonic function. No gap is bridged.
    """
    if basis not in ('chromatic', 'written'):
        raise ValueError('Unknown interval basis')
    if not before or not after or not phases:
        return []
    states = [before, *phases, after]
    if any(a['span_ticks'][1]!=b['span_ticks'][0] for a,b in zip(states,states[1:])):
        return []
    if before['interval_context']!='consonant' or after['interval_context']!='consonant':
        return []
    if any(s['interval_context'] not in ('dissonant','bass_fourth') for s in phases):
        return []
    start,end=phases[0]['span_ticks'][0],phases[-1]['span_ticks'][1]
    metrics=[metric_at(t) if metric_at else None for t in (before['span_ticks'][0],start,end)]
    accents=[_accent(m) for m in metrics]
    result=[]
    for p in (0,1):
        q=1-p
        ids=[s['note_ids'][p] for s in states]
        partners=[s['note_ids'][q] for s in states]
        if len(set(ids[1:-1]))!=1:
            continue
        a,b,c=(notes.get(i) for i in (ids[0],ids[1],ids[-1]))
        if any(n is None for n in (a,b,c)):
            continue
        x,y,z=(n['midi_key'] for n in (a,b,c))
        approach,departure=y-x,z-y
        same_start=ids[0]==ids[1]
        same_end=ids[1]==ids[-1]
        attacked=not same_start and b.get('onset_tick')==start
        if not same_end and c.get('onset_tick')!=end:
            continue
        if not same_start and not attacked:
            continue
        in_step,out_step=step(approach),step(departure)
        in_leap,out_leap=abs(approach)>2,abs(departure)>2
        returns=x==z; repeats=y==z; preparation_repeats=x==y
        if basis=='written':
            degrees=[n.get('diatonic_index') for n in (a,b,c)]
            if None in degrees:
                continue
            d1,d2=degrees[1]-degrees[0],degrees[2]-degrees[1]
            in_step=in_step and abs(d1)==1 and d1*approach>0
            out_step=out_step and abs(d2)==1 and d2*departure>0
            in_leap=in_leap and abs(d1)>1 and d1*approach>0
            out_leap=out_leap and abs(d2)>1 and d2*departure>0
            returns=returns and degrees[0]==degrees[2]
            repeats=repeats and d2==0
            preparation_repeats=preparation_repeats and d1==0
        pp=[s['pitches'][q] for s in states]
        partner_changed_at_start=pp[0]!=pp[1]
        partner_changed_at_end=pp[-2]!=pp[-1]
        kind=None
        if same_start and not same_end and out_step and partner_changed_at_start:
            kind='suspension' if departure<0 else 'retardation'
        elif attacked and not same_end and preparation_repeats and out_step and departure<0 and partner_changed_at_start:
            kind='prepared_reattacked'
        elif attacked and in_step and repeats and partner_changed_at_end:
            kind='anticipation_held' if same_end else 'anticipation_reattacked'
        elif attacked and not same_end:
            if in_step and out_step:
                kind=stepwise_ornament_role(approach,departure,returns)
            elif in_step and out_leap and approach*departure<0:
                kind='escape'
            elif in_leap and out_step and approach*departure<0:
                kind='appoggiatura'
        if kind is None:
            continue
        # Accent is a separate compatibility axis, not the definition of a role.
        expected='accented' if kind in ('appoggiatura','suspension','retardation','prepared_reattacked') else 'weak' if kind.startswith('anticipation') or kind=='escape' else 'either'
        relative=None if None in accents else accents[1]-max(accents[0],accents[2])
        accent_support=None if accents[1] is None or expected=='either' else (accents[1]>0 if expected=='accented' else accents[1]==0)
        result.append({'role':kind,'patient_line':pair[p],'partner_line':pair[q],
            'patient_note_id':ids[1],'preparation_note_id':ids[0],'resolution_note_id':ids[-1],
            'patient_attacked_at_dissonance':attacked,'patient_retained_into_resolution':same_end,
            'moves_semitones':[approach,departure],'partner_note_ids':partners,'partner_pitches':pp,
            'partner_same_event_throughout':len(set(partners))==1,
            'partner_stationary_pitch_throughout':len(set(pp))==1,
            'partner_same_event_at_resolution':partners[-2]==partners[-1],
            'partner_changed_pitch_at_resolution':partner_changed_at_end,
            'signed_intervals':[s['pitches'][p]-s['pitches'][q] for s in states],
            'dissonance_span_ticks':[start,end],'metric_evidence':metrics,
            'relative_encoded_accent':relative,'typical_accent':expected,'typical_accent_supported':accent_support,
            'status':'conditional_role_candidate'})
    return result


def scan_ornament_episodes(pair, run, notes, *, basis='chromatic', metric_at=None):
    """Group consecutive dissonances; retain unresolved and ambiguous episodes."""
    if basis=='chromatic':
        run=[dict(s,interval_context='consonant' if abs(s['pitches'][1]-s['pitches'][0])%12 in BASS_CONSONANT else 'dissonant') for s in run]
    dissonant={'dissonant','bass_fourth'}
    i=0
    while i<len(run):
        if run[i]['interval_context'] not in dissonant:
            i+=1
            continue
        j=i+1
        while j<len(run) and run[j]['interval_context'] in dissonant and run[j-1]['span_ticks'][1]==run[j]['span_ticks'][0]:
            j+=1
        phases=run[i:j]; before=run[i-1] if i else None; after=run[j] if j<len(run) else None
        roles=episode_roles(pair,before,phases,after,notes,basis=basis,metric_at=metric_at)
        yield {'lines':list(pair),'dissonance_span_ticks':[phases[0]['span_ticks'][0],phases[-1]['span_ticks'][1]],
               'preparation':before,'dissonant_phases':phases,'following_state':after,'candidates':roles,
               'status':'alternative_patients' if len(roles)>1 else 'candidate' if roles else 'undetermined'}
        i=j


def ornament_role_network(episodes):
    """Join candidates by source note; never count partners as extra notes."""
    by_note=defaultdict(list)
    for i,e in enumerate(episodes):
        for r in e['candidates']:
            by_note[r['patient_note_id']].append({'episode_index':i,**r})
    groups=[]; changes=[]
    for uid,rs in sorted(by_note.items()):
        if len(rs)>1:
            groups.append({'patient_note_id':uid,'relations':rs,'distinct_roles':sorted({r['role'] for r in rs}),
                           'distinct_partners':sorted({r['partner_line'] for r in rs})})
        for r in rs:
            for nxt in by_note.get(r['resolution_note_id'],[]):
                if r['patient_note_id']!=nxt['patient_note_id'] and r['patient_line']==nxt['patient_line'] and r['dissonance_span_ticks'][1]<=nxt['dissonance_span_ticks'][0]:
                    changes.append({'from_episode':r['episode_index'],'to_episode':nxt['episode_index'],
                                    'shared_resolution_note_id':nxt['patient_note_id'],'roles':[r['role'],nxt['role']]})
    return {'distinct_patient_notes':len(by_note),'role_counts':dict(Counter(r['role'] for rs in by_note.values() for r in rs)),
            'multiple_relation_notes':groups,'resolution_to_ornament_edges':changes}
