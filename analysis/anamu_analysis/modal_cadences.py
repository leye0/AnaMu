"""Cadential voice roles and boundary evidence, independent of tonal labels."""
from bisect import bisect_left
from collections import defaultdict, Counter
from .suspension_paths import written_step


def bass_leap(before, after):
    """Spelled fifth down/fourth up or fourth down/fifth up."""
    sem=after['midi_key']-before['midi_key']
    deg=after['diatonic_index']-before['diatonic_index']
    kind={(-7,-4):'fifth_descent',(5,3):'fourth_ascent',(-5,-3):'fourth_descent',(7,4):'fifth_ascent'}.get((sem,deg))
    if kind:
        return {'kind':kind,'semitones':sem,'diatonic_steps':deg,'note_ids':[before['id'],after['id']]}


def cadential_voice_roles(arrival, notes):
    """Use the existing contrary-perfect evidence; do not infer ficta."""
    a,b=arrival['phases']; asc=arrival['ascending_line_index']; desc=1-asc
    moves=arrival['moves_semitones']
    roles=[]
    for name,i in [('cantizans',asc),('tenorizans',desc)]:
        x,y=(notes[s['note_ids'][i]] for s in (a,b))
        if not written_step(x,y):
            return None
        roles.append({'role':name,'line':arrival['lines'][i],'note_ids':[x['id'],y['id']],
            'source_rows':[x['source_rows'],y['source_rows']],'semitones':moves[i]})
    kind='regular' if (moves[asc],moves[desc])==(1,-2) else 'in_mi' if (moves[asc],moves[desc])==(2,-1) else 'other_contrary_steps'
    return {'formula':kind,'roles':roles,'target_pc':arrival['arrival_pitch_class'],
            'pair_note_ids':list(b['note_ids']),'arrival_interval':b['written_interval']}


def modal_cadence_context(spines, frames, arrivals, *, metric_at=None, section_ticks=(), end_tick=None):
    """Enrich pair arrivals and actual lowest-line leaps; retain negative cases.

    Boundary evidence is factual (release, gap, section marker, endpoint).
    It is never a claim of text closure, historical mode, or harmonic function.
    """
    notes={n['id']:n for ns in spines.values() for n in ns if n['kind']=='note'}
    dates=[f['span'][0] for f in frames]
    end_tick=end_tick if end_tick is not None else max((f['span'][1] for f in frames),default=0)
    markers=sorted(set(section_ticks)|{end_tick})
    attack_dates=sorted({n['onset_tick'] for ns in spines.values() for n in ns})
    per_line={line:sorted(ns,key=lambda n:n['onset_tick']) for line,ns in spines.items()}
    indices={n['id']:(line,i) for line,ns in per_line.items() for i,n in enumerate(ns)}
    by_tick=defaultdict(list)
    for i,r in enumerate(arrivals):
        roles=cadential_voice_roles(r,notes)
        if roles:
            by_tick[r['arrival_tick']].append(dict(roles,arrival_index=i))
    leaps={}
    for i,(a,b) in enumerate(zip(frames,frames[1:]),1):
        if a['span'][1]!=b['span'][0]:continue
        for line in a['lines'].keys()&b['lines'].keys():
            if a['lines'][line]!=a['bass_key'] or b['lines'][line]!=b['bass_key']:continue
            x,y=notes[a['line_note_ids'][line]],notes[b['line_note_ids'][line]]
            if x['release_tick']!=b['span'][0] or y['onset_tick']!=b['span'][0]:continue
            leap=bass_leap(x,y)
            if leap:
                leaps.setdefault(i,[]).append(dict(leap,line=line,arrival_pc=y['midi_key']%12,
                    source_rows=[x['source_rows'],y['source_rows']]))
    ticks=set(by_tick)|{dates[i] for i in leaps}
    out=[]
    for tick in sorted(ticks):
        i=bisect_left(dates,tick)
        if i==0 or i>=len(frames) or dates[i]!=tick:continue
        a,b=frames[i-1:i+1]
        if a['span'][1]!=tick:continue
        formulas=by_tick[tick]
        bass=leaps.get(i,[])
        for f in formulas:
            pair_lines={r['line'] for r in f['roles']}
            f['bassizans_candidates']=[]
            for l in bass:
                if l['line'] in pair_lines:continue
                relation=(l['arrival_pc']-f['target_pc'])%12
                if f['formula']=='regular' and relation==0 and l['kind'] in ('fifth_descent','fourth_ascent'):
                    kind='regular_same_goal'
                elif f['formula']=='in_mi' and relation==5 and l['kind'] in ('fourth_descent','fifth_ascent'):
                    kind='mi_fifth_below_goal'
                else:
                    continue
                f['bassizans_candidates'].append(dict(l,relation=kind))
        # Actual sounding upper-note motion, including same event vs reattack.
        changes=[]
        for line in sorted(a['lines'].keys()&b['lines'].keys()):
            x,y=notes[a['line_note_ids'][line]],notes[b['line_note_ids'][line]]
            changes.append({'line':line,'note_ids':[x['id'],y['id']],
                'pitches':[x['midi_key'],y['midi_key']],'same_event':x['id']==y['id'],
                'written_step':written_step(x,y),'semitones':y['midi_key']-x['midi_key']})
        releases=[]
        for line,uid in sorted(b['line_note_ids'].items()):
            n=notes[uid]; _,k=indices[uid]; ns=per_line[line]; nxt=ns[k+1] if k+1<len(ns) else None
            gap=None if nxt is None else nxt['onset_tick']-n['release_tick']
            releases.append({'line':line,'note_id':uid,'release_tick':n['release_tick'],
                'next_attack_tick':None if nxt is None else nxt['onset_tick'],
                'terminal':nxt is None,'gap_ticks':gap})
        boundary=next((m for m in markers if m>tick),None)
        all_terminal=bool(releases) and all(r['terminal'] for r in releases) and not b.get('chord_or_overlap_lines')
        section_end=bool(boundary is not None and releases and all(r['release_tick']<=boundary and (r['next_attack_tick'] is None or r['next_attack_tick']>=boundary) for r in releases) and max(r['release_tick'] for r in releases)==boundary and not b.get('chord_or_overlap_lines'))
        # Exclude silent lines that re-enter before the alleged section end.
        next_attack=attack_dates[bisect_left(attack_dates,tick+1)] if bisect_left(attack_dates,tick+1)<len(attack_dates) else None
        if section_end:
            section_end=next_attack is None or next_attack>=boundary
        if all_terminal:
            all_terminal=next_attack is None
        plagal=[]
        for l in bass:
            if l['kind'] not in ('fourth_descent','fifth_ascent'):continue
            goal=l['arrival_pc']
            associated=[f['arrival_index'] for f in formulas if any(x['line']==l['line'] and x['relation']=='mi_fifth_below_goal' for x in f['bassizans_candidates'])]
            uppers=[c for c in changes if c['line']!=l['line']]
            plagal.append({'bass':l,'mi_formula_indices':associated,
                'upper_continuities':uppers,
                'held_goal_note_ids':[c['note_ids'][1] for c in uppers if c['same_event'] and c['pitches'][1]%12==goal],
                'goal_support_note_ids':[uid for line,uid in b['line_note_ids'].items() if line!=l['line'] and notes[uid]['midi_key']%12==goal],
                'candidate_kind':'mi_with_plagal_bass' if associated else 'plagal_bass_without_local_mi',
                'other_mi_formula_indices':[f['arrival_index'] for f in formulas if f['formula']=='in_mi' and f['arrival_index'] not in associated],
                'boundary_supported':all_terminal or section_end})
        out.append({'tick':tick,'metric_evidence':metric_at(tick) if metric_at else None,
            'formulas':formulas,'bass_leaps':bass,'plagal_candidates':plagal,'line_changes':changes,
            'arrival_note_ids':dict(b['line_note_ids']),'arrival_bass_key':b['bass_key'],
            'releases':releases,'terminal_arrival':all_terminal,'encoded_section_end':section_end,
            'following_section_boundary_tick':boundary,
            'historical_function':'not_established'})
    # Previous genuine pair formula to the same bass goal: temporal relation
    # only, not proof of a post-cadential supplementum.
    last_regular={}
    for r in out:
        for p in r['plagal_candidates']:
            prev=last_regular.get(p['bass']['arrival_pc'])
            p['previous_regular_same_goal_tick']=prev
            p['ticks_since_previous_regular']=None if prev is None else r['tick']-prev
        for f in r['formulas']:
            if f['formula']=='regular':last_regular[f['target_pc']]=r['tick']
    final_bass=next((f['bass_key'] for f in reversed(frames) if f['bass_key'] is not None),None)
    for r in out:
        for p in r['plagal_candidates']:
            p['bass_goal_relative_to_final_sounding_bass_pc']=None if final_bass is None else (p['bass']['arrival_pc']-final_bass)%12
    return {'arrivals':out,'formula_counts':dict(Counter(f['formula'] for r in out for f in r['formulas'])),
        'bassizans_counts':dict(Counter(x['relation'] for r in out for f in r['formulas'] for x in f['bassizans_candidates'])),
        'plagal_counts':dict(Counter(p['candidate_kind'] for r in out for p in r['plagal_candidates'])),
        'final_sounding_bass_pc':None if final_bass is None else final_bass%12,
        'historical_finalis':'not_established'}
