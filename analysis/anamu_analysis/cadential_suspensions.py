"""Four-phase written suspension profiles on explicit monophonic parts.

The agent's held event brackets a dissonance and its resolution. A lower
neighbor excursion can precede the structural resolution. Keep the inferred
contrapuntal unit distinct from the written meter and historical tactus.
"""
from bisect import bisect_right
from collections import Counter, defaultdict
from fractions import Fraction
from itertools import permutations, combinations
from .score_counterpoint import written_interval
from .modal_counterpoint import clausula_geometry
from .suspension_meter import grouping_hypotheses, compare_groupings


def _pitch(n):
    return n['midi_key']


def _step(a,b):
    return abs(a['diatonic_index']-b['diatonic_index'])==1 and abs(_pitch(a)-_pitch(b)) in (1,2)


def _state(a,b):
    return {'pitches':[_pitch(a),_pitch(b)]}


def _active(events, starts, tick):
    i=bisect_right(starts,tick)-1
    return events[i] if i>=0 and tick<events[i]['release_tick'] else None


def _bass_at(spines, starts, tick):
    keys=[]
    for line,ns in spines.items():
        n=_active(ns,starts[line],tick)
        if n is not None:
            keys.extend([_pitch(n)] if n['kind']=='note' else n['midi_keys'])
    return min(keys) if keys else None


def _dissonant(a,b,bass):
    family=written_interval(a,b)['family']
    return family=='dissonant' or (family=='fourth_contextual' and min(_pitch(a),_pitch(b))==bass)


def _meter_support(unit, tick, meters, barlines, ppq):
    current=next((m for m in reversed(meters) if m['tick']<=tick),None)
    if current is None or current.get('signature') is None:
        return {'grouping_candidate':'undetermined','reason':'no_uniform_written_meter'}
    numerator,denominator,ratio=current['signature']
    beat=Fraction(4*ppq*ratio,denominator)
    if beat==2*unit:
        group='binary_subdivision_of_written_beat'
    elif beat==unit and numerator%3==0 and numerator%2!=0:
        group='ternary_written_beat_group'
    else:
        group='undetermined'
    bar=next((b for b in reversed(barlines) if b['tick']<=tick),None)
    return {'grouping_candidate':group,'written_signature':current['signature'],
            'written_beat_ticks':[beat.numerator,beat.denominator],
            'perfection_at_written_barline':bool(bar and bar['tick']==tick),
            'barline':bar,'historical_tactus':'not_established'}


def _phase(a,b,lo,hi):
    return {'span_ticks':[lo,hi],'agent_note_id':a['id'],'patient_note_id':b['id'],
            'interval':written_interval(a,b),'source_rows':[a['source_rows'],b['source_rows']]}


def four_phase_profiles(spines, barlines=(), meters=(), ppq=480):
    """Scan descending prepared suspensions with a distinct perfect arrival.

    All selected notes must be explicit and contiguous on each part. The
    optional D–neighbor–D path is a bounded alternative to uninterrupted
    dissonance; it does not delete notes or certify a structural reduction.
    A fifth arrival is only corroborating evidence if another patient of
    the same agent reaches an octave/unison by contrary stepwise motion.
    """
    starts={line:[n['onset_tick'] for n in ns] for line,ns in spines.items()}
    raw=[]
    for agent_line,patient_line in permutations(sorted(spines),2):
        agents,patients=spines[agent_line],spines[patient_line]
        dates=starts[patient_line]
        for k in range(1,len(agents)-1):
            pre,agent,next_agent=agents[k-1:k+2]
            if any(n['kind']!='note' for n in (pre,agent,next_agent)):continue
            t,end=agent['onset_tick'],agent['release_tick']
            if pre['release_tick']!=t or next_agent['onset_tick']!=end:continue
            i=bisect_right(dates,t)-1;j=bisect_right(dates,end)-1
            if i<0 or j<=i+1 or patients[j]['onset_tick']!=end:continue
            path=patients[i:j+1]
            if any(n['kind']!='note' for n in path) or any(a['release_tick']!=b['onset_tick'] for a,b in zip(path,path[1:])):continue
            held,resolved,perfect=path[0],path[-2],path[-1]
            if not held['onset_tick']<t<held['release_tick'] or not _step(held,resolved) or _pitch(resolved)>=_pitch(held):continue
            prep=max(pre['onset_tick'],held['onset_tick'])
            if written_interval(pre,held)['family']!='consonant' or not _dissonant(agent,held,_bass_at(spines,starts,t)):continue
            if written_interval(agent,resolved)['family']!='consonant':continue
            unit=end-resolved['onset_tick'];dissonance=resolved['onset_tick']-t
            if unit<=0 or dissonance!=unit:continue
            ornaments=path[1:-2]
            if ornaments:
                if len(ornaments)!=2 or _pitch(ornaments[0])!=_pitch(resolved) or ornaments[0]['diatonic_index']!=resolved['diatonic_index']:continue
                if not (_step(ornaments[0],ornaments[1]) and _step(ornaments[1],resolved) and _pitch(ornaments[1])<_pitch(resolved)):continue
                if any(n['key_duration_ticks']>=unit for n in ornaments):continue
            interval=written_interval(next_agent,perfect)
            geometry=clausula_geometry(_state(agent,resolved),_state(next_agent,perfect))
            primary=bool(geometry and _step(agent,next_agent) and _step(resolved,perfect) and interval['quality']=='perfect' and interval['generic_number']%7==1)
            fifth=bool(interval['quality']=='perfect' and interval['generic_number']%7==5 and _step(agent,next_agent) and _step(resolved,perfect) and (_pitch(next_agent)-_pitch(agent))*(_pitch(perfect)-_pitch(resolved))<0)
            if not (primary or fifth):continue
            perfection_end=min(next_agent['release_tick'],perfect['release_tick'])
            raw.append({'agent_line':agent_line,'patient_line':patient_line,'agent_note_id':agent['id'],
                'patient_note_id':held['id'],'resolution_note_id':resolved['id'],'unit_ticks':unit,
                'preparation':_phase(pre,held,prep,t),'dissonance':_phase(agent,held,t,resolved['onset_tick']),
                'held_dissonance_end_tick':held['release_tick'],
                'ornament_note_ids':[n['id'] for n in ornaments],
                'ornament_phases':[_phase(agent,n,n['onset_tick'],n['release_tick']) for n in ornaments],
                'resolution':_phase(agent,resolved,resolved['onset_tick'],end),
                'perfection':_phase(next_agent,perfect,end,perfection_end),
                'preparation_ticks':t-prep,'perfection_ticks':perfection_end-end,
                'perfection_kind':'contrary_unison_or_octave' if primary else 'supporting_fifth',
                'clausula_geometry':geometry if primary else None,
                'metric_evidence':_meter_support(unit,end,meters,barlines,ppq),
                'grouping_hypotheses':grouping_hypotheses(unit,t,end,meters,barlines,ppq)})
    primary_keys={(r['agent_note_id'],r['unit_ticks'],r['perfection']['span_ticks'][0]) for r in raw if r['perfection_kind']=='contrary_unison_or_octave'}
    rows=[r for r in raw if (r['agent_note_id'],r['unit_ticks'],r['perfection']['span_ticks'][0]) in primary_keys]
    rows.sort(key=lambda r:(r['dissonance']['span_ticks'][0],r['agent_line'],r['patient_line']))
    groups=defaultdict(list)
    for i,r in enumerate(rows):groups[(r['agent_note_id'],r['unit_ticks'],r['perfection']['span_ticks'][0])].append(i)
    doubles=[{'agent_note_id':k[0],'unit_ticks':k[1],'perfection_tick':k[2],'profile_indices':indices,
              'patient_note_ids':sorted({rows[i]['patient_note_id'] for i in indices})}
             for k,indices in groups.items() if len({rows[i]['patient_line'] for i in indices})>1]
    return {'profiles':rows,'shared_agent_groups':doubles,
            'grouping_counts':dict(Counter(r['metric_evidence']['grouping_candidate'] for r in rows)),
            'grouping_comparisons':compare_groupings(rows),
            'historical_classification':'candidate_only'}
