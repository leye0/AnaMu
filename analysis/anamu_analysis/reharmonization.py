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


def _reading_key(reading):
    return (reading['root_pc'],reading['quality'],reading['relative_pc'],reading['role'],
            tuple(reading['compatible_scales_at_note']))


def _dedup_readings(readings):
    seen=set();result=[]
    for reading in readings:
        key=_reading_key(reading)
        if key in seen:
            continue
        seen.add(key)
        result.append({'root_pc':reading['root_pc'],'quality':reading['quality'],
                       'relative_pc':reading['relative_pc'],'role':reading['role'],
                       'compatible_scales_at_note':reading['compatible_scales_at_note']})
    return result


def _pair_reading_state(source,response):
    if not source and not response:
        return 'absent_on_both_sides'
    if not source:
        return 'readings_only_on_response'
    if not response:
        return 'readings_only_on_source'
    source_keys={_reading_key(r) for r in source}
    response_keys={_reading_key(r) for r in response}
    if source_keys==response_keys:
        return 'identical_hypotheses'
    if source_keys&response_keys:
        return 'overlapping_hypotheses'
    return 'disjoint_hypotheses'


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
            'target_minus_background_bass':key-min(keys) if keys else None,
            'target_minus_background_bass_pc':(key-min(keys))%12 if keys else None,
            'target_below_background':key<min(keys) if keys else None}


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
        if not left['keys'] or not right['keys']:
            kind='background_presence_change' if bool(left['keys'])!=bool(right['keys']) else 'both_silent'
        elif left['pitch_classes']!=right['pitch_classes'] or left['target_minus_background_bass_pc']!=right['target_minus_background_bass_pc']:
            kind='pitch_class_or_bass_class_change'
        elif left['keys']!=right['keys']:
            kind='registered_background_change_only'
        else:
            kind='same_registered_background'
        slices.append({'relative_gate_span':[u,v],'kind':kind,'source':left,'response':right})
    source=_dedup_readings(roles.get(a['id'],[]))
    response=_dedup_readings(roles.get(b['id'],[]))
    return {'source_note_id':a['id'],'response_note_id':b['id'],'key':a['midi_key'],
            'source_tick':a['onset_tick'],'response_tick':b['onset_tick'],
            'duration_ticks':a['release_tick']-a['onset_tick'],'background_slices':slices,
            'source_stable_chord_roles':source,
            'response_stable_chord_roles':response,
            'pair_reading_state':_pair_reading_state(source,response)}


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
        slice_count+=sum(kinds.values())
        if slice_count>MAX_BACKGROUND_SLICES:
            return {'status':'blocked_background_slice_budget','relations':[]}
        counts.update(kinds); counts['paired_notes']+=len(a)
        counts.update('paired_note_'+n['pair_reading_state'] for n in compared)
        counts['paired_notes_with_stable_roles_on_both_sides']+=sum(n['pair_reading_state'] in ('identical_hypotheses','overlapping_hypotheses','disjoint_hypotheses') for n in compared)
        counts['pairs']+=1
        kind=('changed_pitch_class_or_bass_context' if kinds['pitch_class_or_bass_class_change'] else
              'changed_background_presence' if kinds['background_presence_change'] else
              'registered_change_only' if kinds['registered_background_change_only'] else
              'same_registered_background' if kinds['same_registered_background'] else 'no_background')
        counts[kind+'_pairs']+=1
        rows.append({'kind':kind,'line':line,'span_ticks':[a[0]['onset_tick'],b[-1]['release_tick']],
                     'source_span_ticks':[a[0]['onset_tick'],a[-1]['release_tick']],
                     'response_span_ticks':[b[0]['onset_tick'],b[-1]['release_tick']],
                     'delay_ticks':b[0]['onset_tick']-a[0]['onset_tick'],'exact_line_relation':rel,
                     'slice_counts':dict(kinds),'notes':compared})
    return {'status':'observed','counts':dict(counts),'seed_pairs':work,'melodic_role_status':melodic['status'],'relations':rows}
