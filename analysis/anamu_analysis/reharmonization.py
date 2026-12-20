"""Exact repeated source lines, compared under their written backgrounds.

Repeated lines are matched by their interval and relative-attack signature
(``interval_signature``), so a directly transposed repetition with a constant
chromatic offset is admitted alongside the exact repetition (offset 0).
Inversion remains excluded: only the direct sign is compared. A candidate
pair is emitted only when ``compare_realizations`` confirms time_scale
[1, 1] with every key duration preserved exactly, so differing durations
or relative attacks never yield a transposed pair. Whole segments from
``split_at_extended_silences`` are also compared as entire segments under
the same gates and labelled ``entire_segment``; strict sub-windows stay
labelled ``partial_window``, and a pairing covering both whole segments
exactly is emitted once, as the entire segment. Gates are compared
against the written stable background, never inferred themes.
"""
from bisect import bisect_right
from collections import Counter, defaultdict
from .melodic_harmony import stable_background
from .melodic_relations import (compare_realizations, interval_signature,
                                split_at_extended_silences)

MIN_ATTACKS = 4
MAX_NOTES = 4096
MAX_SEED_PAIRS = 20000
MAX_PAIRED_NOTES = 10000
MAX_BACKGROUND_SLICES = 50000
MAX_PARTITION_WORK = 1000000


def _layer(n):
    return f"track:{n['track']}:channel:{n['channel']}"


def _seed_signature(notes):
    """Transposition-invariant seed: interval + relative-attack signature.

    The constant chromatic offset is not part of the signature. Window seeds
    additionally carry exact relative attacks and durations; final acceptance
    still requires ``compare_realizations`` with time_scale [1, 1] and every
    duration preserved, so any attack or duration mismatch rejects.
    """
    sig = interval_signature(notes)
    if sig is None:
        return None
    spans = tuple(b['onset_tick']-a['onset_tick'] for a, b in zip(notes, notes[1:]))
    durations = tuple(n['release_tick']-n['onset_tick'] for n in notes)
    return sig, spans, durations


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


def _matches(a,b,delay,offset):
    return (b['onset_tick']-a['onset_tick']==delay and
            b['release_tick']-a['release_tick']==delay and
            b['midi_key']-a['midi_key']==offset)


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
    source=_dedup_readings(roles.get(a['id'],[]))
    response=_dedup_readings(roles.get(b['id'],[]))
    return {'source_note_id':a['id'],'response_note_id':b['id'],'key':a['midi_key'],
            'source_key':a['midi_key'],'response_key':b['midi_key'],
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
                index[_seed_signature(segment[i:i+MIN_ATTACKS])].append((si,i))
        # Flatten only for pairing; each seed signature matches its own
        # occurrence copies, exact or transposed, independently.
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
        segment_index_by_position={i:si for si,seg in enumerate(segments) for i in range(offsets[si],offsets[si]+len(seg))}
        by_delay_offset=defaultdict(list)
        for i,j in seeds:
            if i+MIN_ATTACKS<=j:
                by_delay_offset[(seq[j]['onset_tick']-seq[i]['onset_tick'],
                                  seq[j]['midi_key']-seq[i]['midi_key'])].append((i,j))
        for (delay,offset), matches in sorted(by_delay_offset.items()):
            covered_until=0
            for i,j in sorted(matches):
                if i<covered_until:
                    continue
                length=MIN_ATTACKS
                while i+length<min(j,end_by_index[i]) and j+length<end_by_index[j] and _matches(seq[i+length],seq[j+length],delay,offset):
                    length+=1
                a,b=seq[i:i+length],seq[j:j+length]
                if len({n['midi_key'] for n in a})<2:
                    continue
                rel=compare_realizations(a,b,1)
                if rel is None or rel['pitch_affine_offset']!=offset or rel['time_scale']!=[1,1] or not rel['all_key_durations_scale']:
                    continue
                covered_until=i+length
                source_segment_index=segment_index_by_position[i];response_segment_index=segment_index_by_position[j]
                pairs.append((line,a,b,rel,'partial_window',source_segment_index,response_segment_index,
                              segments[source_segment_index],segments[response_segment_index]))
        by_signature=defaultdict(list)
        for si,segment in enumerate(segments):
            if len(segment)>=MIN_ATTACKS:
                signature=_seed_signature(segment)
                if signature is not None:
                    by_signature[signature].append(si)
        entire_keys=set()
        for segment_indexes in by_signature.values():
            for x,si in enumerate(segment_indexes):
                for sj in segment_indexes[x+1:]:
                    source_segment,response_segment=segments[si],segments[sj]
                    if len({n['midi_key'] for n in source_segment})<2:
                        continue
                    rel=compare_realizations(source_segment,response_segment,1)
                    if rel is None or rel['pitch_affine_offset']!=response_segment[0]['midi_key']-source_segment[0]['midi_key'] or rel['time_scale']!=[1,1] or not rel['all_key_durations_scale']:
                        continue
                    key=(tuple(n['id'] for n in source_segment),tuple(n['id'] for n in response_segment))
                    if key in entire_keys:
                        continue
                    entire_keys.add(key)
                    pairs.append((line,source_segment,response_segment,rel,'entire_segment',si,sj,
                                  source_segment,response_segment))
        if entire_keys:
            pairs=[pair for pair in pairs if pair[0]!=line or pair[4]!='partial_window' or
                   (tuple(n['id'] for n in pair[1]),tuple(n['id'] for n in pair[2])) not in entire_keys]
    if sum(len(pair[1]) for pair in pairs)>MAX_PAIRED_NOTES:
        return {'status':'blocked_paired_note_budget','relations':[]}
    frames_by_line={}; rows=[]; counts=Counter(); slice_count=0
    for line,a,b,rel,coverage,source_segment_index,response_segment_index,source_segment,response_segment in pairs:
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
        counts.update('paired_note_'+n['pair_reading_state'] for n in compared)
        counts['paired_notes_with_stable_roles_on_both_sides']+=sum(n['pair_reading_state'] in ('identical_hypotheses','overlapping_hypotheses','disjoint_hypotheses') for n in compared)
        counts['pairs']+=1
        counts[coverage+'_pairs']+=1
        kind=('changed_pitch_class_or_bass_context' if kinds['pitch_class_or_bass_class_change'] else
              'changed_background_presence' if kinds['background_presence_change'] else
              'registered_change_only' if kinds['registered_background_change_only'] or kinds['revoicing_same_collection_and_bass_class'] else
              'same_registered_background' if kinds['same_registered_background'] else 'no_background')
        counts[kind+'_pairs']+=1
        rows.append({'kind':kind,'line':line,'span_ticks':[a[0]['onset_tick'],b[-1]['release_tick']],
                     'source_span_ticks':[a[0]['onset_tick'],a[-1]['release_tick']],
                     'response_span_ticks':[b[0]['onset_tick'],b[-1]['release_tick']],
                     'coverage':coverage,'entire_segment':coverage=='entire_segment',
                     'source_segment_index':source_segment_index,'response_segment_index':response_segment_index,
                     'source_segment_span_ticks':[source_segment[0]['onset_tick'],source_segment[-1]['release_tick']],
                     'response_segment_span_ticks':[response_segment[0]['onset_tick'],response_segment[-1]['release_tick']],
                     'source_segment_attack_count':len(source_segment),'response_segment_attack_count':len(response_segment),
                     'delay_ticks':b[0]['onset_tick']-a[0]['onset_tick'],'exact_line_relation':rel,
                     'slice_counts':dict(kinds),'slice_axis_counts':axis_counts,'notes':compared})
    return {'status':'observed','counts':dict(counts),'seed_pairs':work,'melodic_role_status':melodic['status'],'relations':rows}
