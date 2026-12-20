"""Registered exchange: evaluate proposed transpositions and actual recurring dispositions."""
from collections import Counter, defaultdict
from itertools import combinations
from .vertical_consonance import evaluate_pair
from .contrapuntal_relations import line_pairs

EXCHANGES=((7,12),(9,15),(9,16),(11,19))

def _pair_states(ns, interval):
    bass=min(n['midi_key'] for n in ns)
    basses=[n for n in ns if n['midi_key']==bass]
    return {tuple(sorted((a['id'],b['id']))):evaluate_pair(a,b,basses,bass_key=bass,written_interval=interval)
            for a,b in combinations(ns,2)}

def _changed(before,after):
    return [{'note_ids':list(k),'before':before[k]['status'],'after':after[k]['status'],
             'before_geometry':before[k]['geometry'],'after_geometry':after[k]['geometry']}
            for k in before if before[k]['status']!=after[k]['status']]

def conditional_exchange_runs(spines,frames,interval,max_states=100000):
    """Maximal continuous strict reversal with a fixed written transposition.

    All explicit coactive parts are evaluated, not merely the exchanged pair.
    No new score is produced; non-monophonic barriers end a window.
    """
    lookup={n['id']:(line,n) for line,ns in spines.items() for n in ns}
    active={};runs=[];checks=0
    def finish(rows):
        if not rows:return
        first,last=rows[0],rows[-1]
        runs.append({'lower_line':first['lower_line'],'upper_line':first['upper_line'],
                     'exchange_generic_number':first['shift_steps']+1,'shift_semitones':first['shift_semitones'],
                     'span_ticks':[first['span_ticks'][0],last['span_ticks'][1]],
                     'source_attack_count':len({u for r in rows for u in r['pair_note_ids']}),
                     'frame_count':len(rows),'frames':rows,
                     'pair_status_changes':sum(r['pair_status_changed'] for r in rows),
                     'other_pair_status_changes':sum(r['other_pair_status_change_count'] for r in rows),
                     'new_dissonance_frames':sum(r['new_dissonance'] for r in rows)})
    for fi,f in enumerate(frames):
        current={}
        if f.get('lines') is not None:
            ns=[lookup[u][1] for u in f['ids']]
            by_line={lookup[u][0]:lookup[u][1] for u in f['ids']}
            before=_pair_states(ns,interval)
            for x,y in combinations(sorted(by_line),2):
                lower,upper=sorted((x,y),key=lambda l:by_line[l]['midi_key'])
                a,b=by_line[lower],by_line[upper]
                gap=b['midi_key']-a['midi_key'];steps=b['diatonic_index']-a['diatonic_index']
                for ds,cs in EXCHANGES:
                    if not (0<gap<cs and 0<steps<ds and b['midi_key']>=cs):continue
                    checks+=1
                    if checks>max_states:return {'status':'blocked','reason':'state_budget','runs':[]}
                    p=dict(b,midi_key=b['midi_key']-cs,diatonic_index=b['diatonic_index']-ds)
                    projected=[p if n['id']==b['id'] else n for n in ns]
                    after=_pair_states(projected,interval);k=tuple(sorted((a['id'],b['id'])))
                    changes=_changed(before,after)
                    key=(lower,upper,ds,cs)
                    prev=active.get(key)
                    coords={l:n['midi_key'] for l,n in by_line.items()};coords[upper]=p['midi_key']
                    ids={l:n['id'] for l,n in by_line.items()}
                    row={'frame_index':fi,'span_ticks':f['span'],'lower_line':lower,'upper_line':upper,
                         'shift_steps':ds,'shift_semitones':cs,'pair_note_ids':list(k),
                         'original_pair':before[k],'projected_pair':after[k],
                         'source_ids':f['ids'],'other_line_count':len(ns)-2,
                         'pair_status_changed':before[k]['status']!=after[k]['status'],
                         'other_pair_status_change_count':sum(tuple(c['note_ids'])!=k for c in changes),
                         'new_dissonance':any(c['after']=='dissonant' and c['before']!='dissonant' for c in changes),
                         'changed_pairs':changes,'projected_keys':coords,'line_note_ids':ids,
                         'projected_motion':[]}
                    if prev and prev[-1]['span_ticks'][1]==f['span'][0]:
                        row['projected_motion']=line_pairs({'lines':prev[-1]['projected_keys'],
                            'line_note_ids':prev[-1]['line_note_ids']},{'lines':coords,'line_note_ids':ids})
                        prev.append(row);current[key]=prev
                    else:current[key]=[row]
        for k,rows in active.items():
            if k not in current or current[k] is not rows:finish(rows)
        active=current
    for rows in active.values():finish(rows)
    return {'status':'observed','frame_projections':checks,'runs':runs,
            'run_counts':dict(Counter(r['exchange_generic_number'] for r in runs)),
            'limits':['fixed transposition of upper line, not melodic inversion or newly composed music',
                      'strict written and chromatic reversal; chords and unisons are barriers',
                      'other parts unchanged; contextual evaluation, not stylistic certification']}

def observed_exchange_context(associations,entries,vertical,episodes):
    """Compare actual register exchanges on common relative dates with real basses."""
    if vertical['status']!='observed':return {'status':'blocked','reason':'vertical_context','relations':[]}
    by_pair=defaultdict(list);ep_by_pair=defaultdict(set)
    for f in vertical['frames']:
        for p in f['pairs']:by_pair[tuple(sorted(p['note_ids']))].append((f,p))
    for i,e in enumerate(episodes):
        for p in e['dissonant_phases']:ep_by_pair[tuple(sorted(p['note_ids']))].add(i)
    result=[]
    for ai,a in enumerate(associations['associations']):
        if not a['strict_register_reversal']:continue
        sides=[]
        for ei,enc in zip(a['entry_indices'],a['encounters']):
            offset=entries[ei]['start_tick'];rows=[]
            for v in enc:
                key=tuple(sorted((v['subject_note_id'],v['companion_note_id'])))
                for f,p in by_pair[key]:
                    lo=max(v['relative_span_ticks'][0],f['span_ticks'][0]-offset)
                    hi=min(v['relative_span_ticks'][1],f['span_ticks'][1]-offset)
                    if lo>=hi:continue
                    rows.append({'relative_span_ticks':[lo,hi],'note_ids':list(key),
                        'signed_steps':v['signed_diatonic_steps'],'signed_semitones':v['signed_semitones'],
                        'status':p['statuses']['bass_relative'],'bass_key':f['bass_key'],
                        'other_note_ids':[u for u in f['source_event_ids'] if u not in key],
                        'texture_status':f['profiles']['bass_relative']['texture_status'],
                        'episode_indices':sorted(ep_by_pair[key])})
            sides.append(rows)
        i=j=0;common=[];first,second=sides
        while i<len(first) and j<len(second):
            x,y=first[i],second[j];p,q=x['relative_span_ticks'],y['relative_span_ticks']
            lo,hi=max(p[0],q[0]),min(p[1],q[1])
            if lo<hi:common.append({'span_ticks':[lo,hi],'first':x,'second':y})
            if p[1]<=q[1]:i+=1
            else:j+=1
        if not common:continue
        shifts={y['second']['signed_steps']-y['first']['signed_steps'] for y in common}
        chromatic={y['second']['signed_semitones']-y['first']['signed_semitones'] for y in common}
        ds=abs(next(iter(shifts))) if len(shifts)==1 else None
        generic=ds+1 if ds in (7,9,11) else None
        result.append({'association_index':ai,'entry_indices':a['entry_indices'],
            'matched_attacks':a['matched_attacks'],'generic_exchange_number':generic,
            'relative_semitone_shifts':sorted(chromatic),'relative_written_shifts':sorted(shifts),
            'equal_encounter_grid':a['equal_encounter_grid'],
            'shared_ticks':sum(r['span_ticks'][1]-r['span_ticks'][0] for r in common),
            'status_change_ticks':sum(r['span_ticks'][1]-r['span_ticks'][0] for r in common if r['first']['status']!=r['second']['status']),
            'texture_change_ticks':sum(r['span_ticks'][1]-r['span_ticks'][0] for r in common if r['first']['texture_status']!=r['second']['texture_status']),
            'episode_indices_by_side':[sorted({k for r in rows for k in r['episode_indices']}) for rows in sides],
            'common_phases':common,'global_invertibility':'not_established'})
    return {'status':'observed','association_search_complete':associations['search_complete_under_contract'],
        'relations':result,'generic_counts':dict(Counter(str(r['generic_exchange_number']) for r in result)),
        'limits':['observed local companion recurrence; full phrase function not inferred',
                  'equal grid distinguished from partial common coactivity; contextual status and episodes distinct']}
