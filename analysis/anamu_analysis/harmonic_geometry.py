"""Contextual geometry of 6/4 and augmented triads without inferred voices."""
from .tonal_relations import collection, tonic_modes
from .voice_leading import step, motion


def pcset(frame):
    return {k % 12 for k in frame['keys']}


def six_four_geometry(previous, current, following, continuation=None):
    """Lower-evidence collection/bass alternatives, distinct from line proofs.

    Frames must be adjacent active-key spans supplied by the caller. The bass
    is the lowest observed key, not a reconstructed voice.
    """
    bass = min(current['keys'])
    p = pcset(current)
    if p not in (collection(bass, (0,5,8)), collection(bass, (0,5,9))):
        return []
    result = []
    before = pcset(previous) if previous else None
    after = pcset(following) if following else None
    b0 = min(previous['keys']) if previous else None
    b1 = min(following['keys']) if following else None
    target = (bass + 5) % 12
    pedal = previous is not None and following is not None and b0 == bass == b1 and before == after != p
    if following and b1 == bass and after in (collection(bass,(0,3,7)), collection(bass,(0,4,7)), collection(bass,(0,4,7,10))):
        modes = tonic_modes(continuation['keys'],target,min(continuation['keys'])) if continuation else []
        result.append({'relation':'cadential_six_four_candidate','basis':'collection_and_lowest_key',
                       'bass_motion_semitones':0,'fourth_sixth_pitch_classes':sorted(p-{bass%12}),
                       'following_root_position_tonic_modes':modes,
                       'contextual_support':'competing_pedal_return' if pedal and not modes else 'compatible_geometry_only',
                       'line_resolution':'not_established'})
    if previous and following and before == after != p and step(bass-b0) and step(b1-bass) and (bass-b0)*(b1-bass)>0:
        result.append({'relation':'passing_six_four_candidate','basis':'collection_and_lowest_key',
                       'bass_steps_semitones':[bass-b0,b1-bass],
                       'outer_collection':sorted(before),'line_resolution':'not_established'})
    if pedal:
        result.append({'relation':'pedal_neighbor_six_four_candidate','basis':'collection_and_lowest_key',
                       'outer_collection':sorted(before),'bass_motion_semitones':[0,0],
                       'line_resolution':'not_established'})
    same = [side for side, f in (('previous',previous),('following',following)) if f and pcset(f)==p
            and min(f['keys'])%12!=bass%12]
    if same:
        paths=[]
        for side, f in (('previous',previous),('following',following)):
            if side not in same:continue
            a,b = (f,current) if side=='previous' else (current,f)
            lo_a,lo_b = min(a['keys']),min(b['keys'])
            source_a,source_b = a.get('lines'),b.get('lines')
            if source_a is None or source_b is None:continue
            aligned = sorted(line for line,pitch in source_a.items()
                             if pitch==lo_a and source_b.get(line)==lo_b)
            ia,ib = a.get('line_note_ids') or {},b.get('line_note_ids') or {}
            paths.append({'side':side,'from_span_ticks':a['span'],'to_span_ticks':b['span'],
                          'lowest_key_motion_semitones':lo_b-lo_a,
                          'corresponding_bass_lines':aligned,
                          'same_pitch_lines':sorted(line for line,pitch in source_a.items()
                                                    if source_b.get(line)==pitch),
                          'same_event_lines':sorted(line for line in ia.keys()&ib.keys()
                                                    if ia[line]==ib[line])})
        result.append({'relation':'arpeggiating_six_four_candidate','basis':'collection_and_lowest_key',
                       'same_collection_sides':same,'bass_path_evidence':paths,
                       'line_resolution':'not_established','function':'not_established'})
    return result


def six_four_evidence(previous, current, following, continuation=None):
    """One result family: add shape evidence to matching line interpretations."""
    from .voice_leading import six_four_relations
    geometry = six_four_geometry(previous,current,following,continuation)
    lines = current.get('lines')
    basses = [line for line,p in (lines or {}).items() if p==min(current['keys'])]
    strict = six_four_relations(previous.get('lines') if previous else None,lines,
                               following.get('lines') if following else None,basses[0],
                               continuation.get('lines') if continuation else None) if len(basses)==1 else []
    result=[]
    for item in strict:
        match=next((g for g in geometry if g['relation']==item['relation']),None)
        result.append(dict(item,basis='corresponding_source_lines',collection_geometry=match))
    supported={x['relation'] for x in strict}
    for g in geometry:
        if g['relation'] not in supported:
            result.append(dict(g,source_lines_available_on_both_spans=bool(lines and following and following.get('lines'))))
    return result


def triad_readings(frame):
    if not frame:
        return []
    p=pcset(frame)
    return [{'root_pc':r,'mode':m,'bass_interval':(min(frame['keys'])-r)%12}
            for r in sorted(p) for m,t in (('major',4),('minor',3))
            if p==collection(r,(0,t,7))]


def destination_options(root):
    """Two parsimonious triads and two augmented-dominant target shapes."""
    return [('augmented_fifth_down',root,'major'),
            ('augmented_fifth_up',(root+9)%12,'minor'),
            ('augmented_dominant_target',(root+5)%12,'major'),
            ('augmented_dominant_target',(root+5)%12,'minor')]


def compare_destination(current, after, offset, root):
    observed=triad_readings(after)
    result=[]
    for reading,target,mode in destination_options(root):
        hits=[x for x in observed if (x['root_pc'],x['mode'])==(target,mode)]
        if not hits: continue
        p,q=pcset(current),pcset(after)
        a,b=current.get('lines'),after.get('lines')
        moves=motion(a,b) if offset==1 and a is not None and b is not None else None
        result.append({'reading':reading,'target':hits[0],'anchor_distance':offset,
                       'arrival_basis':'direct_collection' if offset==1 else 'later_collection_only',
                       'common_pitch_classes':sorted(p&q),'removed_pitch_classes':sorted(p-q),
                       'added_pitch_classes':sorted(q-p),'source_line_motion_semitones':moves,
                       'function':'not_established'})
    return result


def augmented_triad_context(frames):
    """Every symmetric root retained; a later triad is not direct resolution.

    Consecutive identical augmented collections are one observation with all
    their frames. Search immediate distinct collection and at most one later
    distinct collection, without crossing a segment boundary.
    """
    groups=[]
    for f in frames:
        if groups and pcset(groups[-1][-1])==pcset(f) and groups[-1][-1]['span'][1]==f['span'][0]:
            groups[-1].append(f)
        else: groups.append([f])
    for i,g in enumerate(groups):
        p=pcset(g[0]); roots=[r for r in sorted(p) if p==collection(r,(0,4,8))]
        if not roots:continue
        current=g[-1]; following=groups[i+1][0] if i+1<len(groups) else None
        later=groups[i+2][0] if i+2<len(groups) else None
        prior=groups[i-1][-1] if i else None
        if following and current['span'][1]!=following['span'][0]:following=None;later=None
        if later and groups[i+1][-1]['span'][1]!=later['span'][0]:later=None
        readings=[]
        for r in roots:
            options=destination_options(r)
            direct=compare_destination(current,following,1,r) if following else []
            delayed=compare_destination(current,later,2,r) if later else []
            readings.append({'root_pc':r,'observed_bass_intervals':sorted({(min(f['keys'])-r)%12 for f in g}),
                             'possible_destinations':[{'reading':k,'root_pc':t,'mode':m} for k,t,m in options],
                             'direct_arrivals':direct,'later_arrivals':delayed})
        evidence=([prior] if prior else [])+g+([following] if following else [])+([later] if later else [])
        yield {'relation':'augmented_triad_destination_context','span_ticks':[g[0]['span'][0],g[-1]['span'][1]],
               'observed_collection':sorted(p),'root_readings':readings,'previous_triad_readings':triad_readings(prior),
               'next_triad_readings':triad_readings(following),'later_triad_readings':triad_readings(later),
               'evidence':evidence,'enharmonic_spelling_and_function':'not_established'}
