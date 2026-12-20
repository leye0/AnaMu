"""Conditional tonal tendency paths on explicit written lines.

The same relation can evaluate proposed realizations. Neither a dominant
collection nor a compatible resolution establishes the governing key.
"""
from collections import defaultdict
from bisect import bisect_left
from .tonal_relations import dominant_roots, collection
from .chromatic_relations import diminished_relations


def tendency_paths(notes, index, role, target_pc, target_letter, *, max_attacks=4, max_ticks=None):
    """Bounded same-line continuations, no crossing a rest or a chord barrier."""
    origin = notes[index]
    start_key, start_degree = origin['midi_key'], origin['diatonic_index']
    # A seventh of V can descend to the third of either target mode.
    expected = [(target_pc, target_letter, ('major', 'minor'))] if role == 'leading_tone' else [
        ((target_pc+4)%12, (target_letter+2)%7, ('major',)),
        ((target_pc+3)%12, (target_letter+2)%7, ('minor',))]
    matches, intervening = [], []
    stop = 'end_of_line'
    previous = origin
    for n in notes[index+1:index+1+max_attacks]:
        if n['kind'] != 'note':
            stop = 'chord_barrier'
            break
        if n['onset_tick'] != previous['release_tick']:
            stop = 'gap_or_overlap'
            break
        if max_ticks is not None and n['onset_tick'] - origin['release_tick'] > max_ticks:
            stop = 'time_bound'
            break
        delta = n['midi_key']-start_key
        degree_delta = n['diatonic_index']-start_degree
        for pc, letter, modes in expected:
            if n['midi_key']%12 != pc:
                continue
            # Distinguish literal step from pitch-class arrival in another octave.
            proper_direction = (delta%12 == 1 if role == 'leading_tone' else delta%12 in (10,11))
            if not proper_direction:
                continue
            spelling = (n['diatonic_index']%7 == letter and
                        degree_delta%7 == (1 if role == 'leading_tone' else 6))
            literal = (delta == 1 and degree_delta == 1 if role == 'leading_tone'
                       else delta in (-1,-2) and degree_delta == -1)
            matches.append({'resolution_note_id':n['id'], 'resolution_tick':n['onset_tick'],
                            'resolution_source_rows':n['source_rows'],
                            'semitones':delta,'diatonic_steps':degree_delta,
                            'target_modes':list(modes),'written_step':literal,
                            'written_target_compatible':spelling,
                            'register_displaced':abs(delta)>2,
                            'intervening_note_ids':list(intervening),
                            'delayed_by_intervening_attacks':bool(intervening),
                            'delay_from_release_ticks':n['onset_tick']-origin['release_tick']})
        intervening.append(n['id'])
        previous = n
        if len(intervening) == max_attacks:
            stop = 'attack_bound'
    first_compatible = None
    for match in matches:
        # A later return to an already reached written destination is not a
        # second delayed resolution of the initial note.
        match['earlier_written_destination_note_id'] = first_compatible
        match['first_written_destination'] = bool(match['written_target_compatible'] and first_compatible is None)
        if match['first_written_destination']:
            first_compatible = match['resolution_note_id']
    return {'matches':matches,'examined_note_ids':intervening,'stop':stop,
            'first_written_destination_note_id':first_compatible}


def written_tonal_tendencies(spines, frames, *, max_attacks=4, max_ticks=None):
    """Evaluate every locally evidenced V candidate and preserve rival spellings."""
    positions = {n['id']:(line,i,n) for line,ns in spines.items() for i,n in enumerate(ns)
                 if n['kind']=='note'}
    starts = [f['span'][0] for f in frames]
    rows = {}
    for frame_index,f in enumerate(frames):
        active = [positions[uid] for uid in f['ids'] if uid in positions]
        roots = [(root,quality,(root+5)%12,False) for root,quality in dominant_roots(f['keys'])]
        previous_frame=frames[frame_index-1] if frame_index and frames[frame_index-1]['span'][1]==f['span'][0] else None
        following_frame=frames[frame_index+1] if frame_index+1<len(frames) and f['span'][1]==frames[frame_index+1]['span'][0] else None
        diminished=diminished_relations(previous_frame,f,following_frame)
        roots.extend((h['leading_tone_pc'],'diminished_seventh',h['target_pc'],True)
                     for h in diminished if h['relation']=='diminished_leading_tone_reading')
        for root,quality,target,is_diminished in roots:
            root_letters = sorted({n['diatonic_index']%7 for _,_,n in active if n['midi_key']%12==root})
            # No invented spelling when the root is inside an unsplit chord.
            for line,i,n in active:
                role = ('leading_tone' if n['midi_key']%12==root else None) if is_diminished else (
                        'leading_tone' if n['midi_key']%12==(root+4)%12 else
                        'chordal_seventh' if n['midi_key']%12==(root+10)%12 else None)
                if role is None:
                    continue
                # An overlapping same-spine attack is not an explicit voice.
                if sum(1 for a,b,c in active if a==line)!=1:
                    continue
                if f.get('lines') is None:
                    # Unknown other chord voices are allowed only if this note
                    # is the sole active source event on its spine.
                    if any(e['kind']!='note' and e['onset_tick']<=f['span'][0]<e['release_tick']
                           for e in spines[line]):
                        continue
                for root_letter in root_letters:
                    target_letter = (root_letter+(1 if is_diminished else 3))%7
                    key = (n['id'],root,root_letter,quality)
                    if key in rows:
                        rows[key]['anchor_spans'].append(f['span'])
                        continue
                    expected_degree = root_letter if is_diminished else (root_letter+(2 if role=='leading_tone' else 6))%7
                    written_shape = None
                    if is_diminished:
                        # Compare the entire spelling, not just the candidate
                        # leading tone's own letter.
                        if not f.get('lines') is None:
                            relative = {((a['diatonic_index']-root_letter)%7,(a['midi_key']-root)%12) for _,_,a in active}
                            written_shape = relative == {(0,0),(2,3),(4,6),(6,9)}
                    path = tendency_paths(spines[line],i,role,target,target_letter,
                                          max_attacks=max_attacks,max_ticks=max_ticks)
                    for match in path['matches']:
                        j = bisect_left(starts,match['resolution_tick'])
                        dest = frames[j] if j<len(frames) and starts[j]==match['resolution_tick'] else None
                        pcs = {k%12 for k in dest['keys']} if dest else set()
                        match['destination_frame_note_ids'] = dest['ids'] if dest else []
                        match['target_triad_compatible_modes'] = [
                            mode for mode,third in (('major',4),('minor',3))
                            if collection(target,(0,third))<=pcs<=collection(target,(0,third,7))]
                        match['destination_pitch_classes']=sorted(pcs)
                        match['target_bass_compatible']=bool(dest and min(dest['keys'])%12==target)
                        vi=(target+9)%12
                        match['major_key_deceptive_destination_compatible']=bool(dest and min(dest['keys'])%12==vi and pcs in (
                            collection(vi,(0,3,7)),collection(vi,(0,3,7,10))))
                        match['other_dominant_root_candidates']=[r for r,q in dominant_roots(dest['keys'])] if dest else []
                    previous = spines[line][i-1] if i else None
                    preparation = None
                    if previous and previous['kind']=='note' and previous['release_tick']==n['onset_tick']:
                        preparation={'note_id':previous['id'],'semitones':n['midi_key']-previous['midi_key'],
                                     'diatonic_steps':n['diatonic_index']-previous['diatonic_index']}
                    rows[key]={'line':line,'note_id':n['id'],'source_rows':n['source_rows'],
                               'role':role,'dominant_root_pc':root,'dominant_quality':quality,
                               'root_letter':root_letter,'target_pc':target,'target_letter':target_letter,
                               'written_role_compatible':n['diatonic_index']%7==expected_degree,
                               'diminished_written_shape_compatible':written_shape,
                               'anchor_frame_note_ids':f['ids'],
                               'anchor_pitch_classes':sorted({k%12 for k in f['keys']}),
                               'alternative_diminished_targets':sorted(h['target_pc'] for h in diminished if h['relation']=='diminished_leading_tone_reading' and h['target_pc']!=target),
                               'anchor_spans':[f['span']],'preparation':preparation,
                               'held_into_anchor':n['onset_tick']<f['span'][0],
                               'path':path}
    alternatives=defaultdict(set)
    for row in rows.values():
        alternatives[row['note_id']].add((row['dominant_root_pc'],row['root_letter'],row['role']))
    for row in rows.values():
        row['competing_role_count']=len(alternatives[row['note_id']])
    # Corroborate independent guide-tone paths only when their original
    # dominant frames overlap and their first compatible destinations align.
    groups=defaultdict(list)
    for row in rows.values():
        if row['dominant_quality']=='diminished_seventh' or not row['written_role_compatible']:
            continue
        for m in row['path']['matches']:
            if m['first_written_destination']:
                groups[row['dominant_root_pc'],row['root_letter'],m['resolution_tick']].append((row,m))
    concurrent=[]
    for (root,letter,tick),items in groups.items():
        for a,ma in items:
            if a['role']!='leading_tone':
                continue
            for b,mb in items:
                if b['role']!='chordal_seventh' or a['line']==b['line']:
                    continue
                overlap=sorted({(max(x[0],y[0]),min(x[1],y[1]))
                                for x in a['anchor_spans'] for y in b['anchor_spans']
                                if max(x[0],y[0])<min(x[1],y[1])})
                if overlap:
                    concurrent.append({'dominant_root_pc':root,'root_letter':letter,'resolution_tick':tick,
                                       'lines':[a['line'],b['line']],'origin_note_ids':[a['note_id'],b['note_id']],
                                       'resolution_note_ids':[ma['resolution_note_id'],mb['resolution_note_id']],
                                       'common_anchor_spans':overlap,
                                       'both_literal_steps':ma['written_step'] and mb['written_step'],
                                       'destination_modes':ma['target_triad_compatible_modes']})
    return {'candidates':list(rows.values()),'concurrent_guide_resolutions':concurrent,
            'search_bounds':{'max_attacks':max_attacks,'max_ticks':max_ticks},
            'governing_key_and_style':'not_established'}
