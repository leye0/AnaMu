"""Exact repeated source lines, compared under their written backgrounds."""
from bisect import bisect_right
from collections import Counter, defaultdict
from .melodic_harmony import stable_background
from .melodic_relations import compare_realizations, split_at_extended_silences

MIN_ATTACKS = 4
MAX_NOTES = 4096
MAX_SEED_PAIRS = 20000
MAX_PAIRED_NOTES = 10000
MAX_BACKGROUND_SLICES = 50000
MAX_PARTITION_WORK = 1000000


def _layer(n):
    return f"track:{n['track']}:channel:{n['channel']}"


def _signature(notes):
    t = notes[0]['onset_tick']
    return tuple((n['onset_tick']-t,n['midi_key'],n['release_tick']-n['onset_tick']) for n in notes)


def _matches(a,b,delay):
    return (b['onset_tick']-a['onset_tick']==delay and
            b['release_tick']-a['release_tick']==delay and a['midi_key']==b['midi_key'])


def _frame_at(frames,starts,t):
    i=bisect_right(starts,t)-1
    return frames[i] if i>=0 and t<frames[i]['span_ticks'][1] else None


def _background_at(frame,key):
    keys=frame['keys'] if frame else []
    return {'keys':keys,'pitch_classes':sorted({k%12 for k in keys}),
            'note_ids':frame['note_ids'] if frame else [],
            'bass_key':min(keys) if keys else None,
            'bass_pc':min(keys)%12 if keys else None,
            'target_minus_background_bass':key-min(keys) if keys else None,
            'target_minus_background_bass_pc':(key-min(keys))%12 if keys else None,
            'target_below_background':key<min(keys) if keys else None}


def _pitch_class_multiplicity(keys):
    return sorted(Counter(k%12 for k in keys).items())


def _without_one(keys,value):
    rest=list(keys);rest.remove(value);return sorted(rest)


def _revoicing(left,right):
    source_keys=left['keys'];response_keys=right['keys']
    if (not source_keys or not response_keys or source_keys==response_keys
            or left['pitch_classes']!=right['pitch_classes']
            or left['bass_pc']!=right['bass_pc']):
        return None
    if (len(source_keys)==len(response_keys) and left['bass_key']!=right['bass_key']
            and (right['bass_key']-left['bass_key'])%12==0
            and _without_one(source_keys,left['bass_key'])==_without_one(response_keys,right['bass_key'])):
        return None
    source_counts=dict(_pitch_class_multiplicity(source_keys))
    response_counts=dict(_pitch_class_multiplicity(response_keys))
    return {'source_pitch_class_multiplicity':sorted(source_counts.items()),
            'response_pitch_class_multiplicity':sorted(response_counts.items()),
            'pitch_class_multiplicity_delta':[[pc,response_counts.get(pc,0)-source_counts.get(pc,0)]
                for pc in sorted(set(source_counts)|set(response_counts))],
            'source_key_count':len(source_keys),'response_key_count':len(response_keys),
            'registered_bass_delta_semitones':right['bass_key']-left['bass_key'],
            'source_extent_keys':[min(source_keys),max(source_keys)],
            'response_extent_keys':[min(response_keys),max(response_keys)],
            'source_extent_semitones':max(source_keys)-min(source_keys),
            'response_extent_semitones':max(response_keys)-min(response_keys)}


def _gate_boundaries(frames,starts,n):
    a,b=n['onset_tick'],n['release_tick']
    i=max(0,bisect_right(starts,a)-1)
    bounds={0,b-a}
    while i<len(frames) and frames[i]['span_ticks'][0]<b:
        bounds.update(t-a for t in frames[i]['span_ticks'] if a<t<b)
        i+=1
    return bounds


def _compare_note(a,b,frames,starts,roles):
    cuts=sorted(_gate_boundaries(frames,starts,a)|_gate_boundaries(frames,starts,b))
    slices=[]
    for u,v in zip(cuts,cuts[1:]):
        left=_background_at(_frame_at(frames,starts,a['onset_tick']+u),a['midi_key'])
        right=_background_at(_frame_at(frames,starts,b['onset_tick']+u),b['midi_key'])
        both_present=bool(left['keys'] and right['keys'])
        presence_changed=bool(left['keys'])!=bool(right['keys'])
        collection_changed=both_present and left['pitch_classes']!=right['pitch_classes']
        bass_class_changed=both_present and left['bass_pc']!=right['bass_pc']
        registered_bass_changed=both_present and left['bass_key']!=right['bass_key']
        revoicing=None
        if presence_changed:
            kind='background_presence_change'
        elif not both_present:
            kind='both_silent'
        elif collection_changed or bass_class_changed:
            kind='pitch_class_or_bass_class_change'
        elif left['keys']!=right['keys']:
            revoicing=_revoicing(left,right)
            kind='revoicing_same_collection_and_bass_class' if revoicing is not None else 'registered_background_change_only'
        else:
            kind='same_registered_background'
        background_slice={'relative_gate_span':[u,v],'kind':kind,
            'pitch_class_collection_changed':collection_changed,
            'bass_class_changed':bass_class_changed,
            'registered_bass_changed':registered_bass_changed,
            'background_presence_changed':presence_changed,
            'source':left,'response':right}
        if revoicing is not None:
            background_slice['revoicing']=revoicing
        slices.append(background_slice)
    return {'source_note_id':a['id'],'response_note_id':b['id'],'key':a['midi_key'],
            'source_tick':a['onset_tick'],'response_tick':b['onset_tick'],
            'duration_ticks':a['release_tick']-a['onset_tick'],'background_slices':slices,
            'source_stable_chord_roles':roles.get(a['id'],[]),
            'response_stable_chord_roles':roles.get(b['id'],[])}


def reharmonization(features,lines,melodic):
    notes=[n for n in features['notes'] if n['channel']!=9 and n['release_tick'] is not None and n['release_tick']>n['onset_tick']]
    if len(notes)>MAX_NOTES or len(notes)*len(lines)>MAX_PARTITION_WORK:
        return {'status':'blocked_note_budget','relations':[]}
    roles=defaultdict(list)
    for row in melodic.get('relations',[]):
        for comparison in row['comparisons']:
            c=comparison['reading']
            for n in comparison['notes']:
                roles[n['note_id']].append({'root_pc':c['root_pc'],'quality':c['quality'],
                    'relative_pc':n['relative_pc'],'role':n['role'],'compatible_scales_at_note':n['compatible_scales_at_note']})
    work=0; pairs=[]
    for line,seq in sorted(lines.items()):
        # Search across rests using whole-gate equality, but no individual window crosses an extended rest.
        segments=split_at_extended_silences(seq); index=defaultdict(list)
        for si,segment in enumerate(segments):
            for i in range(len(segment)-MIN_ATTACKS+1):
                index[_signature(segment[i:i+MIN_ATTACKS])].append((si,i))
        # Flatten only for pairing; segment bounds prevent extension across a rest.
        offsets=[]; cursor=0
        for seg in segments:
            offsets.append(cursor);cursor+=len(seg)
        seeds=[]
        for occurrences in index.values():
            work+=len(occurrences)*(len(occurrences)-1)//2
            if work>MAX_SEED_PAIRS:
                return {'status':'blocked_seed_pair_budget','relations':[]}
            for j,(sj,k) in enumerate(occurrences):
                for si,i in occurrences[:j]:
                    seeds.append((offsets[si]+i,offsets[sj]+k))
        # Preserve maximal non-overlapping windows inside their respective segments.
        end_by_index={i:offsets[si]+len(seg) for si,seg in enumerate(segments) for i in range(offsets[si],offsets[si]+len(seg))}
        by_delay=defaultdict(list)
        for i,j in seeds:
            if i+MIN_ATTACKS<=j:
                by_delay[seq[j]['onset_tick']-seq[i]['onset_tick']].append((i,j))
        for delay, matches in sorted(by_delay.items()):
            covered_until=0
            for i,j in sorted(matches):
                if i<covered_until:
                    continue
                length=MIN_ATTACKS
                while i+length<min(j,end_by_index[i]) and j+length<end_by_index[j] and _matches(seq[i+length],seq[j+length],delay):
                    length+=1
                a,b=seq[i:i+length],seq[j:j+length]
                if len({n['midi_key'] for n in a})<2:
                    continue
                rel=compare_realizations(a,b,1)
                if rel is None or rel['pitch_affine_offset']!=0 or rel['time_scale']!=[1,1] or not rel['all_key_durations_scale']:
                    continue
                covered_until=i+length
                pairs.append((line,a,b,rel))
    if sum(len(a) for _,a,_,_ in pairs)>MAX_PAIRED_NOTES:
        return {'status':'blocked_paired_note_budget','relations':[]}
    frames_by_line={}; rows=[]; counts=Counter(); slice_count=0
    for line,a,b,rel in pairs:
        if line not in frames_by_line:
            frames=list(stable_background(n for n in notes if _layer(n)!=line))
            frames_by_line[line]=(frames,[f['span_ticks'][0] for f in frames])
        frames,starts=frames_by_line[line]
        compared=[_compare_note(x,y,frames,starts,roles) for x,y in zip(a,b)]
        kinds=Counter(s['kind'] for n in compared for s in n['background_slices'])
        axis_names=('pitch_class_collection_changed','bass_class_changed','registered_bass_changed','background_presence_changed')
        axis_counts={name:sum(bool(s[name]) for n in compared for s in n['background_slices']) for name in axis_names}
        slice_count+=sum(kinds.values())
        if slice_count>MAX_BACKGROUND_SLICES:
            return {'status':'blocked_background_slice_budget','relations':[]}
        counts.update(kinds); counts.update(axis_counts); counts['paired_notes']+=len(a)
        counts['revoicing_slices']+=kinds['revoicing_same_collection_and_bass_class']
        counts['registered_bass_octave_only_slices']+=kinds['registered_background_change_only']
        counts['paired_notes_with_stable_roles_on_both_sides']+=sum(bool(n['source_stable_chord_roles'] and n['response_stable_chord_roles']) for n in compared)
        counts['pairs']+=1
        kind=('changed_pitch_class_or_bass_context' if kinds['pitch_class_or_bass_class_change'] else
              'changed_background_presence' if kinds['background_presence_change'] else
              'registered_change_only' if kinds['registered_background_change_only'] or kinds['revoicing_same_collection_and_bass_class'] else
              'same_registered_background' if kinds['same_registered_background'] else 'no_background')
        counts[kind+'_pairs']+=1
        rows.append({'kind':kind,'line':line,'span_ticks':[a[0]['onset_tick'],b[-1]['release_tick']],
                     'source_span_ticks':[a[0]['onset_tick'],a[-1]['release_tick']],
                     'response_span_ticks':[b[0]['onset_tick'],b[-1]['release_tick']],
                     'delay_ticks':b[0]['onset_tick']-a[0]['onset_tick'],'exact_line_relation':rel,
                     'slice_counts':dict(kinds),'slice_axis_counts':axis_counts,'notes':compared})
    return {'status':'observed','counts':dict(counts),'seed_pairs':work,'melodic_role_status':melodic['status'],'relations':rows}
