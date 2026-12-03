"""Written harmonic role and motion evidence on existing chromatic readings.

No enharmonic spelling is inferred from MIDI. Root spelling alternatives
are taken only from actual written pitches at the sounding root class.
"""
from collections import defaultdict, Counter
from .pitch_coordinates import spelled_interval
from .jazz_voicings import chord_candidates
from .altered_dominant import alteration_description

# Staff-step offset and pitch-class offset, relative to a witnessed root.
# The same tempered pitch may occupy different chord-degree coordinates.
DOMINANT_DEGREES = {
    (0,0):'root', (2,4):'major_third', (4,7):'perfect_fifth',
    (6,10):'minor_seventh', (1,1):'flat_ninth', (1,2):'natural_ninth',
    (1,3):'sharp_ninth', (2,3):'minor_third_enharmonic',
    (3,5):'natural_eleventh', (3,6):'sharp_eleventh',
    (4,6):'flat_fifth', (4,8):'sharp_fifth',
    (5,8):'flat_thirteenth', (5,9):'natural_thirteenth',
    (5,10):'augmented_sixth',
}


def root_relative_role(root_pitch, note_pitch):
    """A written role, not a claim that the note is structurally chordal."""
    interval=spelled_interval(root_pitch,note_pitch)
    if interval['diatonic_steps'] is None:
        return {'interval':interval,'role':None,'status':'unknown_spelling'}
    coord=(interval['diatonic_steps']%7,interval['semitones']%12)
    return {'interval':interval,'relative_coordinates':list(coord),
        'role':DOMINANT_DEGREES.get(coord),
        'status':'recognized_written_role' if coord in DOMINANT_DEGREES else 'other_spelling'}


def written_harmonic_evidence(report):
    score=report['score']
    frames=report['pitched_frames']
    lookup={n['id']:n for n in score['notes']}
    contexts={c['frame_index']:c for c in report['spelling_contexts']}
    alignment=report.get('midi_alignment') or {}
    groups={uid:g for g in alignment.get('attack_groups',[]) for uid in g['score_attack_ids']}
    def attack_evidence(n):
        uid=n.get('tie_chain_id') or n['id']
        g=groups.get(uid)
        return {'score_note_id':n['id'],'score_attack_id':uid,
            'concert_pitch':n['concert_pitch'],'written_pitch':n['written_pitch'],
            'line':n['line'],'attack':n['attack'],
            'midi_coordinate_group':None if g is None else {
                'quarter_onset':g['quarter_onset'],'key':g['key'],
                'status':g['coordinate_status'],'score_attack_ids':g['score_attack_ids'],
                'midi_attack_ids':g['midi_attack_ids'],'max_attack_pairs':g['max_attack_pairs'],
                'duration_evidence':g['duration_evidence']}}
    def note_groups(f):
        lines=defaultdict(list)
        for uid in f['note_ids']:
            n=lookup[uid];lines[n['line']].append(n)
        return lines
    def following_motion(n,i):
        """Immediate contiguous singleton correspondence, no fabricated voice."""
        x=frames[i]
        if i+1>=len(frames) or x['span'][1]!=frames[i+1]['span'][0]:
            return None
        y=frames[i+1];a,b=note_groups(x),note_groups(y)
        line=n['line']
        if len(a[line])!=1 or len(b[line])!=1:return None
        dest=b[line][0]
        return {'source':attack_evidence(n),'destination':attack_evidence(dest),
            'destination_frame_index':i+1,
            'same_event':n['id']==dest['id'],
            'same_tie_chain':n.get('tie_chain_id') is not None and n['tie_chain_id']==dest.get('tie_chain_id'),
            'written_interval':spelled_interval(n['written_pitch'],dest['written_pitch']),
            'concert_interval':spelled_interval(n['concert_pitch'],dest['concert_pitch'])}
    dominants=[];guide_paths=[];respellings=[]
    for i,f in enumerate(frames):
        notes=[lookup[uid] for uid in f['note_ids']]
        for c in chord_candidates(f['keys']):
            if c['quality']!='dominant7' or not c['root_present']:continue
            root=c['root_pc']
            # Root position and exact inverted V7 are admitted. More remote
            # shell-only interpretations belong to the existing voicing model.
            if not c['bass_is_root'] and {k%12 for k in f['keys']}!={(root+d)%12 for d in (0,4,7,10)}:continue
            roots=[n for n in notes if n['concert_pitch']['key']%12==root]
            by_spelling=defaultdict(list)
            for n in roots:
                p=n['concert_pitch'];d=p['diatonic']
                by_spelling[None if d is None else d%7].append(n)
            for _,root_notes in sorted(by_spelling.items(),key=lambda x:str(x[0])):
                rp=root_notes[0]['concert_pitch']
                roles=[];matched=set();contradictions=[];unknown=[]
                for n in notes:
                    p=n['concert_pitch'];pc=(p['key']-root)%12
                    role=root_relative_role(rp,p)
                    ev=dict(attack_evidence(n),relative_pc=pc,**role)
                    expected={0:'root',4:'major_third',10:'minor_seventh'}
                    if pc in expected:
                        ev['expected_core_role']=expected[pc]
                        if role['status']=='unknown_spelling':unknown.append(n['id'])
                        elif role['role']==expected[pc]:matched.add(pc)
                        else:contradictions.append(n['id'])
                    if pc in (1,3,6,8):
                        ev['alteration_hypotheses']=alteration_description(root,pc,f['keys'])
                        ev['next_contiguous_line_motion']=following_motion(n,i)
                    roles.append(ev)
                status=('contradicted_core_spelling' if contradictions else
                        'unknown_core_spelling' if unknown else
                        'compatible_written_core' if matched=={0,4,10} else 'unresolved_core_spelling')
                dominants.append({'frame_index':i,'span_ticks':f['span'],'candidate':c,
                    'root_note_ids':[n['id'] for n in root_notes],
                    'root_concert_pitch':rp,'written_core_status':status,
                    'contradicting_note_ids':contradictions,'unknown_note_ids':unknown,
                    'notes':roles,'harmonic_function':'not_established'})
        ctx=contexts.get(i)
        for c in ctx['candidates'] if ctx else []:
            kind=c['relation']; specs=[]
            if kind=='diminished_leading_tone_reading':
                if not c['arrival_modes']:continue
                specs=[('leading_tone',c['leading_tone_pc'],[1],1)]
            elif kind=='german_sixth_preparation_candidate':
                goal=c['dominant_goal_pc']
                specs=[('lowered_sixth',(goal+1)%12,[-1],-1),
                       ('raised_fourth',(goal-1)%12,[1],1)]
            elif kind=='dominant_seventh_candidate':
                if not c['arrival_modes']:continue
                root=c['dominant_root_pc']
                specs=[('leading_tone',(root+4)%12,[1],1),
                       ('seventh',(root+10)%12,[-1,-2],-1)]
            elif kind=='tritone_substitution_candidate':
                target=c['target_pc']
                specs=[('ordinary_dominant_leading_tone',(target-1)%12,[1],1),
                       ('ordinary_dominant_seventh',(target+5)%12,[-1,-2],-1)]
            if not specs:continue
            rows=[]
            for role,pc,moves,diatonic in specs:
                for n in notes:
                    if n['concert_pitch']['key']%12!=pc:continue
                    m=following_motion(n,i)
                    interval=m['concert_interval'] if m else None
                    chromatic=interval['semitones'] in moves if interval else None
                    written=(interval['diatonic_steps']==diatonic if interval and
                             interval['diatonic_steps'] is not None else None)
                    rows.append({'role':role,'source':attack_evidence(n),'motion':m,
                        'expected_chromatic_moves':moves,'expected_diatonic_steps':diatonic,
                        'chromatic_tendency_compatible':chromatic,
                        'diatonic_step_compatible':written,
                        'status':('unavailable_line' if m is None else
                            'chromatic_and_written_step' if chromatic and written else
                            'chromatic_with_other_spelling' if chromatic and written is False else
                            'chromatic_spelling_unknown' if chromatic else 'other_motion')})
            guide_paths.append({'frame_index':i,'span_ticks':f['span'],'candidate':c,
                'guide_evidence':rows,'resolution_function':'not_established'})
        if i and frames[i-1]['span'][1]==f['span'][0]:
            prev=frames[i-1];a,b=note_groups(prev),note_groups(f)
            for line in sorted(a.keys()&b.keys()):
                if len(a[line])!=1 or len(b[line])!=1:continue
                u,v=a[line][0],b[line][0]
                if u['id']==v['id'] or not v['attack']:continue
                interval=spelled_interval(u['concert_pitch'],v['concert_pitch'])
                if interval['enharmonic_same_pitch']:
                    respellings.append({'frame_indices':[i-1,i],'line':line,
                        'source':attack_evidence(u),'destination':attack_evidence(v),
                        'concert_interval':interval,'same_registered_multiset':prev['registered_multiset']==f['registered_multiset'],
                        'functional_reinterpretation':'not_established'})
    return {'dominant_readings':dominants,'guide_paths':guide_paths,
        'adjacent_written_respelling':respellings,
        'midi_spelling_inferred':False}


def summarize_written_harmony(row):
    ds=row['dominant_readings'];paths=row['guide_paths']
    notes=[n for d in ds for n in d['notes'] if 'alteration_hypotheses' in n]
    guides=[g for p in paths for g in p['guide_evidence']]
    # Small concrete witnesses in CLI logs; complete rows remain in JSON.
    def pitch_label(p):
        return [p['step'],p['alter'],p['octave'],p['key']]
    conflicts=[]
    for d in ds:
        for n in d['notes']:
            if n['score_note_id'] in d['contradicting_note_ids']:
                conflicts.append({'frame_index':d['frame_index'],'root':pitch_label(d['root_concert_pitch']),
                    'note':pitch_label(n['concert_pitch']),'role':n['role'],
                    'expected':n.get('expected_core_role')})
    alternate=[]
    for p in paths:
        for g in p['guide_evidence']:
            if g['status']=='chromatic_with_other_spelling':
                alternate.append({'frame_index':p['frame_index'],'relation':p['candidate']['relation'],
                    'role':g['role'],'source':pitch_label(g['source']['concert_pitch']),
                    'destination':pitch_label(g['motion']['destination']['concert_pitch']),
                    'interval':g['motion']['concert_interval']})
    return {'dominant_reading_count':len(ds),
        'core_conflict_examples':conflicts[:4],
        'chromatic_other_spelling_examples':alternate[:4],
        'core_status_counts':dict(Counter(d['written_core_status'] for d in ds)),
        'written_alteration_role_counts':dict(Counter(n['role'] or n['status'] for n in notes)),
        'guide_path_counts':dict(Counter(p['candidate']['relation'] for p in paths)),
        'guide_evidence_counts':dict(Counter(g['status'] for g in guides)),
        'adjacent_respelling_count':len(row['adjacent_written_respelling']),
        'guide_source_midi_group_counts':dict(Counter(
            (g['source']['midi_coordinate_group'] or {}).get('status','unavailable') for g in guides)),
        'midi_spelling_inferred':False}
