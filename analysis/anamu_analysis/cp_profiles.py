"""Complementary contrapuntal profiles on explicit monophonic source lines.

These describe realizations, not cantus selection, historical modes, stylistic
faults or perceived fusion. Attack-grid alignment and sounding gates differ.
"""
from collections import Counter, defaultdict
from itertools import combinations
from .contrapuntal_relations import BASS_CONSONANT, line_pairs
from .modal_counterpoint import clausula_geometry
from .pitch_class_relations import pitch_classes
from .tonal_context import SCALES


def _melodic_profile(notes):
    keys = [n['midi_key'] for n in notes]
    return {'note_ids':[n['id'] for n in notes], 'ambitus_keys':[min(keys),max(keys)],
            'ambitus_semitones':max(keys)-min(keys),
            'moves_semitones':[b-a for a,b in zip(keys,keys[1:])],
            'first_key':keys[0], 'last_key':keys[-1]}


def note_against_note_runs(lines, minimum=3):
    """Maximal runs of successive aligned attacks, with no intervening attacks
    in either line. Unequal releases and silence are explicit, not erased.
    The chosen pair can be embedded in a larger texture; no species verdict.
    """
    if minimum < 2:
        raise ValueError('At least two coattacks required')
    for a,b in combinations(sorted(lines),2):
        left,right=lines[a],lines[b]
        i=j=0; run=[]
        def describe(pairs):
            if len(pairs)<minimum:
                return None
            states=[]
            for x,y in pairs:
                gap=y['midi_key']-x['midi_key']
                states.append({'tick':x['onset_tick'],'pitches':[x['midi_key'],y['midi_key']],
                    'note_ids':[x['id'],y['id']], 'release_ticks':[x['release_tick'],y['release_tick']],
                    'signed_interval_semitones':gap,'pair_consonant':abs(gap)%12 in BASS_CONSONANT})
            transitions=[]
            for x,y in zip(states,states[1:]):
                def frame(s):
                    return {'lines':dict(zip((a,b),s['pitches'])),
                            'line_note_ids':dict(zip((a,b),s['note_ids']))}
                motion=line_pairs(frame(x),frame(y))
                transitions.append({'from_note_ids':x['note_ids'],'to_note_ids':y['note_ids'],
                    'motion':motion[0] if motion else None,
                    'clausula_geometry':clausula_geometry(x,y),
                    'gap_after_pair_ticks':max(0,y['tick']-max(x['release_ticks']))})
            return {'relation':'aligned_note_against_note_run','lines':[a,b],
                    'span_ticks':[states[0]['tick'],max(states[-1]['release_ticks'])],
                    'coattack_count':len(states),'equal_release_count':sum(x['release_ticks'][0]==x['release_ticks'][1] for x in states),
                    'pair_consonant_count':sum(x['pair_consonant'] for x in states),
                    'states':states,'transitions':transitions,
                    'line_profiles':[_melodic_profile([p[k] for p in pairs]) for k in (0,1)],
                    'initial_final_perfect_classes':[abs(states[k]['signed_interval_semitones'])%12 in (0,7) for k in (0,-1)]}
        while i<len(left) and j<len(right):
            x,y=left[i],right[j]
            if x['onset_tick']==y['onset_tick']:
                if run:
                    p,q=run[-1]
                    rest=x['onset_tick']-max(p['release_tick'],q['release_tick'])
                    if rest>max(p['key_duration_ticks'],q['key_duration_ticks'],x['key_duration_ticks'],y['key_duration_ticks']):
                        row=describe(run)
                        if row: yield row
                        run=[]
                run.append((x,y));i+=1;j+=1
            else:
                row=describe(run)
                if row: yield row
                run=[]
                if x['onset_tick']<y['onset_tick']: i+=1
                else: j+=1
        row=describe(run)
        if row: yield row


# Rotations of the shared modern diatonic collection; not the eight historical modes.
MODE_NAMES=('ionian','dorian','phrygian','lydian','mixolydian','aeolian','locrian')


def modal_endpoint_profile(lines):
    """All best-fitting diatonic collections and every center rotation.

    Attack and note-duration losses are kept separate, as are endings of
    each source line. No automatic selection of historical mode or finalis.
    """
    notes=[n for ns in lines.values() for n in ns]
    if not notes: return None
    attacks=Counter(n['midi_key']%12 for n in notes)
    durations=Counter()
    for n in notes: durations[n['midi_key']%12]+=n['key_duration_ticks']
    boundaries=[]
    for line,ns in sorted(lines.items()):
        for i,n in enumerate(ns):
            following=ns[i+1] if i+1<len(ns) else None
            if following and following['onset_tick']==n['release_tick']: continue
            previous=ns[i-1] if i else None
            boundaries.append({'line':line,'note_id':n['id'],'release_tick':n['release_tick'],
                'key':n['midi_key'],'pc':n['midi_key']%12,'terminal':following is None,
                'next_onset_tick':following['onset_tick'] if following else None,
                'previous_note_id':previous['id'] if previous else None,
                'approach_semitones':n['midi_key']-previous['midi_key'] if previous else None,
                'approach_contiguous':bool(previous and previous['release_tick']==n['onset_tick']),
                'note_duration_ticks':n['key_duration_ticks']})
    collections=[]; template=SCALES['major']
    for base in range(12):
        pcs={(base+d)%12 for d in template}
        outside=set(attacks)-pcs
        collections.append({'collection_base_pc':base,'pitch_classes':sorted(pcs),
            'outside_attack_count':sum(attacks[p] for p in outside),
            'outside_note_ticks':sum(durations[p] for p in outside),
            'outside_note_ids':[n['id'] for n in notes if n['midi_key']%12 in outside]})
    best_attacks=min(c['outside_attack_count'] for c in collections)
    best_duration=min(c['outside_note_ticks'] for c in collections)
    candidates=[]
    for c in collections:
        if c['outside_attack_count']!=best_attacks and c['outside_note_ticks']!=best_duration: continue
        for name,degree in zip(MODE_NAMES,template):
            center=(c['collection_base_pc']+degree)%12
            support=[b for b in boundaries if b['pc']==center]
            inflections=[b for b in support if b['approach_semitones'] in (-2,-1,1,2)]
            candidates.append(dict(c,mode_rotation=name,center_pc=center,
                terminal_support_note_ids=[b['note_id'] for b in support if b['terminal']],
                interruption_support_note_ids=[b['note_id'] for b in support if not b['terminal']],
                step_approaches=[{'note_id':b['note_id'],'semitones':b['approach_semitones'],
                                  'contiguous':b['approach_contiguous']} for b in inflections]))
    return {'relation':'diatonic_collection_endpoint_evidence','span_ticks':[min(n['onset_tick'] for n in notes),max(n['release_tick'] for n in notes)],
            'attack_count':len(notes),'observed_pitch_classes':list(pitch_classes(attacks)),
            'attack_counts_by_pc':dict(sorted(attacks.items())),'note_ticks_by_pc':dict(sorted(durations.items())),
            'best_outside_attack_count':best_attacks,'best_outside_note_ticks':best_duration,
            'line_profiles':[dict(_melodic_profile(ns),line=line) for line,ns in sorted(lines.items())],
            'boundaries':boundaries,'candidates':candidates}


def attack_envelope_trajectory(lines):
    """Attack-sampled aggregate geometry, including held notes and silent gaps.

    The extremal trajectories compare identical continuing line identities;
    entry/exit or a switch of extremal owner is not attributed to voice motion.
    No common clock prescription, acoustic separation or micropolyphony claim.
    """
    starts,ends=defaultdict(list),defaultdict(list)
    for line,ns in lines.items():
        for n in ns:
            starts[n['onset_tick']].append((line,n));ends[n['release_tick']].append((line,n))
    active={};samples=[];last_tick=None;silence=0
    for tick in sorted(starts.keys()|ends.keys()):
        if last_tick is not None and not active: silence+=tick-last_tick
        last_tick=tick
        for line,n in ends[tick]: active.pop(line,None)
        for line,n in starts[tick]: active[line]=n
        if not starts[tick]: continue
        keys={line:n['midi_key'] for line,n in sorted(active.items())}
        low,high=min(keys.values()),max(keys.values())
        samples.append({'tick':tick,'lines':keys,'note_ids':{line:n['id'] for line,n in sorted(active.items())},
            'attacking_lines':sorted(line for line,_ in starts[tick]),'held_lines':sorted(set(active)-{line for line,_ in starts[tick]}),
            'low_lines':sorted(l for l,k in keys.items() if k==low),'high_lines':sorted(l for l,k in keys.items() if k==high),
            'ambitus_semitones':high-low,'pitch_classes':list(pitch_classes(keys.values())),
            'chromatic_adjacent_pair_count':sum(y-x==1 for x,y in zip(sorted(set(keys.values())),sorted(set(keys.values()))[1:])),
            'silence_since_previous_sample_ticks':silence})
        silence=0
    transitions=[]
    for a,b in zip(samples,samples[1:]):
        x,y=a['lines'],b['lines']; common=x.keys()&y.keys()
        same_extrema=(len(a['low_lines'])==len(a['high_lines'])==1 and a['low_lines']==b['low_lines'] and a['high_lines']==b['high_lines'] and a['low_lines']!=a['high_lines'])
        moves={l:y[l]-x[l] for l in sorted(common)}
        delta=b['ambitus_semitones']-a['ambitus_semitones']
        if x.keys()!=y.keys(): kind='inventory_change'
        elif not same_extrema: kind='extremal_owner_change_or_tie'
        else:
            lo,hi=moves[a['low_lines'][0]],moves[a['high_lines'][0]]
            if lo>0>hi:kind='opposed_convergence'
            elif lo<0<hi:kind='opposed_divergence'
            elif moves and len(set(moves.values()))==1 and lo!=0:kind='exact_translation'
            elif delta<0:kind='compression_other_motion'
            elif delta>0:kind='expansion_other_motion'
            else:kind='constant_span_other_motion'
        transitions.append({'from_tick':a['tick'],'to_tick':b['tick'],'relation':kind,
            'span_change_semitones':delta,'continuing_line_moves':moves,
            'entered_lines':sorted(y.keys()-x.keys()),'exited_lines':sorted(x.keys()-y.keys()),
            'same_unique_extremal_owners':same_extrema,
            'silence_between_samples_ticks':b['silence_since_previous_sample_ticks']})
    if not samples:return None
    return {'relation':'attack_sampled_polyphonic_envelope','span_ticks':[samples[0]['tick'],max(ends)],
            'samples':samples,'transitions':transitions,'transition_counts':dict(Counter(t['relation'] for t in transitions)),
            'max_active_lines':max(len(s['lines']) for s in samples),
            'max_simultaneous_attacking_lines':max(len(s['attacking_lines']) for s in samples)}
