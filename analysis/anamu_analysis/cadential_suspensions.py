"""Four-phase written suspension profiles on explicit monophonic parts.

A stable or stepwise mobile agent brackets a dissonance and resolution.
Bounded written target elaborations remain explicit. Keep the inferred
contrapuntal unit distinct from the written meter and historical tactus.
"""
from bisect import bisect_right
from collections import Counter, defaultdict
from fractions import Fraction
from itertools import permutations, combinations
from .score_counterpoint import written_interval
from .modal_counterpoint import clausula_geometry
from .suspension_meter import grouping_hypotheses, compare_groupings
from .suspension_paths import written_step, suspension_patient_path, suspension_agent_path


def _pitch(n):
    return n['midi_key']


def _step(a,b):
    return written_step(a,b)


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
    bounded target paths are alternatives to uninterrupted dissonance and
    resolution; they do not delete notes or certify a structural reduction.
    A fifth arrival is only corroborating evidence if another patient of
    the same agent reaches an octave/unison by contrary stepwise motion.
    """
    starts={line:[n['onset_tick'] for n in ns] for line,ns in spines.items()}
    raw=[]
    for agent_line,patient_line in permutations(sorted(spines),2):
        agents,patients=spines[agent_line],spines[patient_line]
        dates=starts[patient_line]
        for k in range(1,len(agents)-1):
            pre,agent=agents[k-1:k+1]
            if any(n['kind']!='note' for n in (pre,agent)):continue
            t=agent['onset_tick']
            if pre['release_tick']!=t:continue
            i=bisect_right(dates,t)-1
            if i<0:continue
            held=patients[i]
            if held['kind']!='note' or not held['onset_tick']<t<held['release_tick']:continue
            prep=max(pre['onset_tick'],held['onset_tick'])
            if written_interval(pre,held)['family']!='consonant' or not _dissonant(agent,held,_bass_at(spines,starts,t)):continue
            for k2 in range(k+1,min(k+5,len(agents))):
                agent_path=agents[k:k2]
                next_agent=agents[k2]
                if any(n['kind']!='note' for n in [*agent_path,next_agent]):break
                if any(a['release_tick']!=b['onset_tick'] for a,b in zip(agent_path,[*agent_path[1:],next_agent])):break
                trajectory=suspension_agent_path(agent_path)
                if trajectory is None:break
                end=next_agent['onset_tick']
                if (end-t)%2:continue
                unit=(end-t)//2
                mid=t+unit
                j=bisect_right(dates,end)-1
                m=bisect_right(dates,mid)-1
                if unit<=0 or not i<m<j or patients[j]['onset_tick']!=end or patients[m]['onset_tick']!=mid:continue
                path=patients[i:j+1]
                if any(n['kind']!='note' for n in path) or any(a['release_tick']!=b['onset_tick'] for a,b in zip(path,path[1:])):continue
                resolved,final_target,perfect=patients[m],patients[j-1],patients[j]
                ornaments=patients[i+1:m]
                resolution_path=patients[m:j]
                elaboration=suspension_patient_path(held,ornaments,resolution_path,unit)
                if elaboration is None:continue
                mid_agent=_active(agents,starts[agent_line],mid)
                last_agent=agent_path[-1]
                if mid_agent is None or written_interval(mid_agent,resolved)['family']!='consonant' or written_interval(last_agent,final_target)['family']!='consonant':continue
                interval=written_interval(next_agent,perfect)
                geometry=clausula_geometry(_state(last_agent,final_target),_state(next_agent,perfect))
                primary=bool(geometry and _step(last_agent,next_agent) and _step(final_target,perfect) and interval['quality']=='perfect' and interval['generic_number']%7==1)
                fifth=bool(interval['quality']=='perfect' and interval['generic_number']%7==5 and _step(last_agent,next_agent) and _step(final_target,perfect) and (_pitch(next_agent)-_pitch(last_agent))*(_pitch(perfect)-_pitch(final_target))<0)
                if not (primary or fifth):continue
                perfection_end=min(next_agent['release_tick'],perfect['release_tick'])
                # Preserve actual intersections, splitting contextual fourths when the bass changes.
                actual=[]
                for an in agent_path:
                    for pn in patients[i:j]:
                        lo=max(t,an['onset_tick'],pn['onset_tick'])
                        hi=min(end,an['release_tick'],pn['release_tick'])
                        if lo>=hi:continue
                        dates2={lo,hi}
                        if written_interval(an,pn)['family']=='fourth_contextual':
                            for ns in spines.values():
                                for n in ns:
                                    if lo<n['onset_tick']<hi:dates2.add(n['onset_tick'])
                                    if lo<n['release_tick']<hi:dates2.add(n['release_tick'])
                        if lo<mid<hi:dates2.add(mid)
                        dates2=sorted(dates2)
                        for left,right in zip(dates2,dates2[1:]):
                            row=_phase(an,pn,left,right)
                            family=row['interval']['family']
                            row['interval_context']=('bass_fourth' if _dissonant(an,pn,_bass_at(spines,starts,left)) else 'upper_fourth_contextual') if family=='fourth_contextual' else family
                            actual.append(row)
                actual.sort(key=lambda r:r['span_ticks'])
                raw.append({'agent_line':agent_line,'patient_line':patient_line,'agent_note_id':agent['id'],
                    'patient_note_id':held['id'],'resolution_note_id':resolved['id'],'unit_ticks':unit,
                    'preparation':_phase(pre,held,prep,t),'dissonance':_phase(agent,held,t,mid),
                    'held_dissonance_end_tick':held['release_tick'],
                    'ornament_note_ids':[n['id'] for n in ornaments],
                    'ornament_phases':[r for r in actual if r['patient_note_id'] in {n['id'] for n in ornaments}],
                    'resolution':_phase(mid_agent,resolved,mid,end),
                    'perfection':_phase(next_agent,perfect,end,perfection_end),
                    'preparation_ticks':t-prep,'perfection_ticks':perfection_end-end,
                    'perfection_kind':'contrary_unison_or_octave' if primary else 'supporting_fifth',
                    'clausula_geometry':geometry if primary else None,
                    'patient_elaboration':elaboration,'agent_trajectory':trajectory,
                    'actual_encounters':actual,'structural_phase_intervals_are_representative':True,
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
