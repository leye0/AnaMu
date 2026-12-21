"""Written harmonic role and motion evidence on existing chromatic readings.

No enharmonic spelling is inferred from MIDI. Root spelling alternatives
are taken only from actual written pitches at the sounding root class.
"""
from collections import defaultdict, Counter
from .pitch_coordinates import spelled_interval, pitch_coordinates, NATURAL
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


def _attack_evidence(groups, n):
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


def _note_groups(lookup, f):
    lines=defaultdict(list)
    for uid in f['note_ids']:
        n=lookup[uid];lines[n['line']].append(n)
    return lines


def _following_motion(lookup, frames, groups, n, i):
    """Immediate contiguous singleton correspondence, no fabricated voice."""
    x=frames[i]
    if i+1>=len(frames) or x['span'][1]!=frames[i+1]['span'][0]:
        return None
    y=frames[i+1];a,b=_note_groups(lookup,x),_note_groups(lookup,y)
    line=n['line']
    if len(a[line])!=1 or len(b[line])!=1:return None
    dest=b[line][0]
    return {'source':_attack_evidence(groups,n),'destination':_attack_evidence(groups,dest),
        'destination_frame_index':i+1,
        'same_event':n['id']==dest['id'],
        'same_tie_chain':n.get('tie_chain_id') is not None and n['tie_chain_id']==dest.get('tie_chain_id'),
        'written_interval':spelled_interval(n['written_pitch'],dest['written_pitch']),
        'concert_interval':spelled_interval(n['concert_pitch'],dest['concert_pitch'])}


def written_alteration_witnesses(report):
    """Written altered tensions on a simultaneous compatible written core.

    A row is emitted only when the same frame carries written root,
    major third and minor seventh at the exact relative coordinates
    (0,0), (2,4) and (6,10) against one witnessed root spelling, with
    no contradicted or unknown core spelling. Bass position is not
    required and is recorded separately; harmonic function is never
    established here. The chromatic hypotheses of
    ``alteration_description`` (for relative classes 1, 3, 6 and 8)
    are kept apart from the exact written role: tempered class 6 at
    (4,6) is ``flat_fifth`` and at (3,6) is ``sharp_eleventh``.
    """
    score=report['score']
    frames=report['pitched_frames']
    lookup={n['id']:n for n in score['notes']}
    alignment=report.get('midi_alignment') or {}
    groups={uid:g for g in alignment.get('attack_groups',[]) for uid in g['score_attack_ids']}
    expected={0:'root',4:'major_third',10:'minor_seventh'}
    rows=[]
    for i,f in enumerate(frames):
        notes=[lookup[uid] for uid in f['note_ids']]
        for c in chord_candidates(f['keys']):
            if c['quality']!='dominant7' or not c['root_present']:
                continue
            root=c['root_pc']
            roots=[n for n in notes if n['concert_pitch']['key']%12==root]
            by_spelling=defaultdict(list)
            for n in roots:
                p=n['concert_pitch'];d=p['diatonic']
                by_spelling[None if d is None else d%7].append(n)
            for _,root_notes in sorted(by_spelling.items(),key=lambda x:str(x[0])):
                rp=root_notes[0]['concert_pitch']
                roles=[root_relative_role(rp,n['concert_pitch']) for n in notes]
                matched=set();contradictions=[];unknown=[]
                for n,role in zip(notes,roles):
                    pc=(n['concert_pitch']['key']-root)%12
                    if pc in expected:
                        if role['status']=='unknown_spelling':unknown.append(n['id'])
                        elif role['role']==expected[pc]:matched.add(pc)
                        else:contradictions.append(n['id'])
                if contradictions or unknown or matched!={0,4,10}:
                    continue
                for n,role in zip(notes,roles):
                    pc=(n['concert_pitch']['key']-root)%12
                    if pc not in (1,3,6,8):
                        continue
                    rows.append({'frame_index':i,'span_ticks':f['span'],
                        'written_core_status':'compatible_written_core',
                        'root_note_ids':[x['id'] for x in root_notes],
                        'root_concert_pitch':rp,'root_pc':root,
                        'bass_is_root':c['bass_is_root'],
                        'note_id':n['id'],'note_concert_pitch':n['concert_pitch'],
                        'note_written_pitch':n['written_pitch'],'line':n['line'],
                        'relative_pc':pc,
                        'relative_coordinates':role.get('relative_coordinates'),
                        'role':role['role'],'role_status':role['status'],
                        'alteration_description':alteration_description(root,pc,f['keys']),
                        'next_contiguous_line_motion':_following_motion(lookup,frames,groups,n,i),
                        'harmonic_function':'not_established'})
    return rows


def summarize_alteration_witnesses(rows):
    def picked(role,coords):
        return [r for r in rows if r['role']==role and r['relative_coordinates']==coords]
    flat=picked('flat_fifth',[4,6]);sharp=picked('sharp_eleventh',[3,6])
    counts=Counter()
    for r in rows:
        coords=r['relative_coordinates']
        label='(%d,%d)'%tuple(coords) if coords else 'unknown_spelling'
        counts['%s@%s'%(r['role'] or 'unrecognized',label)]+=1
    complete=lambda picked_rows:[r for r in picked_rows if r['next_contiguous_line_motion'] is not None]
    both={'flat_fifth@(4,6)':len(flat),'sharp_eleventh@(3,6)':len(sharp)}
    for key,value in counts.items():both.setdefault(key,value)
    both.update({k:counts.get(k,0) for k in ('flat_fifth@(4,6)','sharp_eleventh@(3,6)')})
    return {'witness_count':len(rows),'role_coordinate_counts':both,
        'flat_fifth_written_count':len(flat),
        'flat_fifth_complete_count':len(complete(flat)),
        'flat_fifth_witnesses':flat,'flat_fifth_complete_witnesses':complete(flat),
        'sharp_eleventh_written_count':len(sharp),
        'sharp_eleventh_complete_count':len(complete(sharp)),
        'sharp_eleventh_witnesses':sharp,
        'sharp_eleventh_complete_witnesses':complete(sharp),
        'complete_voicing_without_simultaneous_written_core':0}


def rootless_dominant_spellings(pitches, candidate):
    """Conditional root spellings from written third/seventh, never root notes.

    Reuses the chromatic voicing candidate. A third and seventh with
    incompatible spelling support different hypotheses, not a forced root.
    Normalization to octave four is only a coordinate convention.
    """
    if candidate['quality'] != 'dominant7' or candidate['root_present']:
        return []
    root = candidate['root_pc']
    guide_specs = {4: (2, 'major_third'), 10: (6, 'minor_seventh')}
    proposed = {}
    for p in pitches:
        rel = (p['key'] - root) % 12
        if rel not in guide_specs or p['diatonic'] is None:
            continue
        step = (p['diatonic'] - guide_specs[rel][0]) % 7
        # Select the representative closest to the natural pitch of this
        # staff step; this affects only the displayed octave/alteration.
        natural = NATURAL[step]
        key = 60 + natural + (root - natural + 6) % 12 - 6
        proposed[step] = pitch_coordinates(28 + step, key)
    rows = []
    for rp in proposed.values():
        roles = [root_relative_role(rp, p) for p in pitches]
        matched, conflicts, unknown = set(), [], []
        for i, (p, role) in enumerate(zip(pitches, roles)):
            rel = (p['key'] - root) % 12
            if rel not in guide_specs:
                continue
            if role['status'] == 'unknown_spelling':
                unknown.append(i)
            elif role['role'] == guide_specs[rel][1]:
                matched.add(rel)
            else:
                conflicts.append(i)
        status = ('contradicted_guide_spelling' if conflicts else
                  'unknown_guide_spelling' if unknown else
                  'compatible_written_guides' if matched == {4, 10} else
                  'unresolved_guide_spelling')
        rows.append({'hypothetical_root': rp, 'root_sounding': False,
                     'root_spelling_origin': 'conditional_inverse_of_written_guide',
                     'guide_status': status, 'matched_guide_intervals': sorted(matched),
                     'contradicting_indices': conflicts, 'unknown_indices': unknown,
                     'roles': roles})
    return rows


def confront_declared_shells(symbols, lookup, idiom_rows=(), hierarchy_rows=()):
    """Join declared dominant shells to written root-spelling hypotheses.

    Every hypothesis is recomputed on the *declared slice itself*:
    the written pitches of the notes the declared symbol actually
    covers (same part, and same staff when the declaration names
    one), in the written axis of that declaration.  The independent
    chromatic candidate is likewise recomputed on that slice, so a
    global frame (all parts together, concert axis) is never
    recycled as evidence for a scoped written slice.  Hypotheses use
    the existing ``rootless_dominant_spellings`` operator unchanged.

    A tranche is admitted as ``simultaneous_written_guides`` only
    when the declared shell status says so (two written guide notes
    sounding together in the declared part/staff) *and* the slice
    candidate at the declared root class is an independent
    ``dominant7`` candidate without a sounding root.  Compatible,
    contradicted, unknown and unresolved hypotheses are all kept.
    A tranche whose guides are merely chromatic or insufficient is
    cited as insufficient, never as a certified rootless shell.
    Nothing here writes a root note, a MIDI spelling or a harmonic
    function into the score: ``root_sounding`` stays False and
    ``harmonic_function`` stays ``not_established`` on every row.
    Idiom and hierarchy rows are linked by exact declared symbol /
    span overlap only, as witnesses, never as proof of function.
    """
    def overlap(a, b):
        return a[0] < b[1] and b[0] < a[1]

    # Hierarchy nodes: collect spans covering each declared symbol.
    def hierarchy_nodes(rows):
        found = []

        def walk(node, policy):
            if not node.get('children'):
                return
            found.append({'span_ticks': node.get('span_ticks'),
                          'relation': node.get('relation'),
                          'head_direction_indices': node.get('head_direction_indices'),
                          'dependent_direction_indices': node.get('dependent_direction_indices'),
                          'policy': policy})
            for child in node.get('children') or []:
                walk(child, policy)

        for row in rows or []:
            for alt in row.get('alternatives') or []:
                walk(alt.get('tree') or {}, 'harmonic_only')
            for alt in (row.get('metric_policy') or {}).get('alternatives') or []:
                walk(alt.get('tree') or {}, 'declared_metric')
        return found

    hier_nodes = hierarchy_nodes(hierarchy_rows)

    # Idiom witnesses: rows whose positions name this direction index,
    # or whose span covers the declared symbol span.
    def idiom_links(sym):
        idx = sym.get('direction_index')
        span = sym.get('span_ticks')
        links = []
        for row in idiom_rows or []:
            kind = row.get('kind')
            named = False
            for pos in row.get('positions') or []:
                if idx in (pos.get('direction_indices') or []):
                    named = True
                    break
            if not named:
                for ctx in row.get('dominant_quality_contexts') or []:
                    if idx in (ctx.get('direction_indices') or []):
                        named = True
                        break
            if not named and row.get('span_ticks') and span:
                if overlap(row['span_ticks'], span):
                    named = True
            if named:
                links.append({'kind': kind, 'span_ticks': row.get('span_ticks'),
                              'positions_direction_indices':
                                  [p.get('direction_indices') for p in row.get('positions') or []]})
        return links

    def hierarchy_links(part, staff, span, direction_index):
        links = []
        for h in hierarchy_rows or []:
            if h.get('part') != part or h.get('staff') != staff:
                continue
            for node in hier_nodes:
                ns = node.get('span_ticks')
                if not ns or not span or not overlap(ns, span):
                    continue
                if direction_index in (node.get('head_direction_indices') or []) \
                        or direction_index in (node.get('dependent_direction_indices') or []):
                    links.append(dict(node))
        return links

    rows = []
    for sym in symbols or []:
        decl = sym.get('declaration') or {}
        if decl.get('status') != 'interpreted_declared_symbol':
            continue
        kind = decl.get('kind') or ''
        if not kind.startswith('dominant'):
            continue
        root = decl.get('root') or {}
        root_pc = root.get('key')
        if root_pc is None:
            continue
        root_pc %= 12
        part, staff = sym.get('part'), sym.get('staff')
        for frame in sym.get('frame_comparisons') or []:
            shell = frame.get('declared_dominant_shell_evidence')
            if shell is None:
                continue
            fspan = frame.get('span_ticks')
            if not fspan:
                continue
            frame_note_ids = {n.get('note_id') for n in frame.get('notes') or []}
            common = {
                'direction_index': sym.get('direction_index'),
                'part': part, 'staff': staff,
                'span_ticks': fspan,
                'declared_span_ticks': sym.get('span_ticks'),
                'declared_symbol': {'root': root, 'kind': kind,
                                     'bass': decl.get('bass'),
                                     'degrees': decl.get('degrees')},
                'declared_root_pc': root_pc,
                'written_guide_note_ids': shell.get('written_guide_note_ids') or [],
                'chromatic_guide_note_ids': shell.get('chromatic_guide_note_ids') or [],
                'idiom_links': idiom_links(sym),
                'hierarchy_links': hierarchy_links(part, staff, fspan, sym.get('direction_index')),
                'root_sounding': False,
                'harmonic_function': 'not_established',
                'declared_voicing_realized': 'not_established',
                'certifies_voicing_or_function': False,
                'midi_spelling_inferred': False}
            # Only tranches without a sounding declared root enter this
            # confrontation.  A tranche where the root sounds is not a
            # shell candidate at all; it stays in the declared-symbol
            # findings and is never cited here as rootless.
            if shell.get('root_present'):
                continue
            # Declared tranches: identical declared part/staff slice,
            # slice overlap, root class, two written guides, no root.
            if shell.get('status') == 'simultaneous_written_guides' \
                    and shell.get('written_guides_present'):
                # Recompute the independent candidate and its spelling
                # hypotheses on this declared written slice only.
                slice_pitches = []
                for nid in sorted(frame_note_ids):
                    note = lookup.get(nid)
                    if note is not None:
                        slice_pitches.append(note['written_pitch'])
                slice_candidate = None
                for cand in chord_candidates([p['key'] for p in slice_pitches]):
                    if cand.get('quality') == 'dominant7' \
                            and cand.get('root_pc') == root_pc \
                            and not cand.get('root_present'):
                        slice_candidate = cand
                        break
                hypotheses = []
                candidate_note = None
                if slice_candidate is not None:
                    candidate_note = slice_candidate
                    for h in rootless_dominant_spellings(slice_pitches, slice_candidate):
                        hypotheses.append({
                            'hypothetical_root': h.get('hypothetical_root'),
                            'guide_status': h.get('guide_status'),
                            'matched_guide_intervals': h.get('matched_guide_intervals'),
                            'contradicting_indices': h.get('contradicting_indices'),
                            'unknown_indices': h.get('unknown_indices'),
                            'root_sounding': False,
                            'root_spelling_origin': 'conditional_inverse_of_written_guide',
                            'candidate': slice_candidate,
                            'slice_note_ids': sorted(frame_note_ids),
                            'frame_index': frame.get('frame_index'),
                            'reading_span_ticks': fspan})
                matched_statuses = sorted({h['guide_status'] for h in hypotheses}) if hypotheses else []
                rows.append(dict(common,
                    declared_shell_status=shell.get('status'),
                    shell_status='simultaneous_written_guides',
                    slice_candidate=candidate_note,
                    slice_candidate_status=('independent_dominant7_at_declared_root_class'
                                            if slice_candidate is not None else 'no_independent_slice_candidate'),
                    root_spelling_hypotheses=hypotheses,
                    hypothesis_guide_statuses=matched_statuses,
                    guide_status_counts=dict(Counter(h['guide_status'] for h in hypotheses)),
                    root_present_in_slice=False))
            else:
                # Melodic / insufficient tranches: cited as such, never
                # promoted to a certified rootless shell.
                rows.append(dict(common,
                    declared_shell_status=shell.get('status'),
                    shell_status='insufficient_simultaneous_guides',
                    classification='insufficient_written_guides_not_a_certified_rootless_shell',
                    distinct_pitch_classes=shell.get('distinct_pitch_classes'),
                    root_spelling_hypotheses=[],
                    hypothesis_guide_statuses=[],
                    root_present_in_slice=bool(shell.get('root_present'))))
    return rows


def summarize_declared_shell_confrontation(rows):
    """Counts over confrontation rows; insufficient never reads as rootless."""
    declared = [r for r in rows if r.get('shell_status') == 'simultaneous_written_guides']
    insufficient = [r for r in rows if r.get('shell_status') == 'insufficient_simultaneous_guides']
    hyp_statuses = Counter(h.get('guide_status')
                           for r in declared for h in r.get('root_spelling_hypotheses') or [])
    return {
        'tranche_count': len(rows),
        'simultaneous_written_guide_tranche_count': len(declared),
        'insufficient_guide_tranche_count': len(insufficient),
        'insufficient_tranches_are_certified_rootless_shells': False,
        'hypothesis_guide_status_counts': dict(hyp_statuses),
        'hypothesis_tranches_with_contradiction': sum(
            1 for r in declared if 'contradicted_guide_spelling' in r.get('hypothesis_guide_statuses', [])),
        'hypothesis_tranches_fully_compatible': sum(
            1 for r in declared if r.get('root_spelling_hypotheses')
            and all(h.get('guide_status') == 'compatible_written_guides'
                    for h in r.get('root_spelling_hypotheses') or [])),
        'idiom_link_count': sum(len(r.get('idiom_links') or []) for r in rows),
        'hierarchy_link_count': sum(len(r.get('hierarchy_links') or []) for r in rows),
        'readings_with_idiom_link': sum(1 for r in rows if r.get('idiom_links')),
        'readings_with_hierarchy_link': sum(1 for r in rows if r.get('hierarchy_links')),
        'all_root_sounding_false': all(r.get('root_sounding') is False for r in rows),
        'all_harmonic_function_not_established':
            all(r.get('harmonic_function') == 'not_established' for r in rows),
        'midi_spelling_inferred': False,
        'examples': rows[:5]}


def written_harmonic_evidence(report):
    score=report['score']
    frames=report['pitched_frames']
    lookup={n['id']:n for n in score['notes']}
    contexts={c['frame_index']:c for c in report['spelling_contexts']}
    alignment=report.get('midi_alignment') or {}
    groups={uid:g for g in alignment.get('attack_groups',[]) for uid in g['score_attack_ids']}
    def attack_evidence(n):
        return _attack_evidence(groups,n)
    def note_groups(f):
        return _note_groups(lookup,f)
    def _singleton_note(frame_index,line):
        rows=note_groups(frames[frame_index]).get(line,[])
        return rows[0] if len(rows)==1 else None
    def deferred_motion(n,i,expected_moves=None):
        """Bounded deferred destination on the same singleton line.

        Walks only contiguous frames while the pitch is retained (both
        written and concert semitone intervals zero); the first pitch change
        on that line is the destination. Stops explicitly at the first
        contiguity break, absent or non-singleton line (a staff change away
        from the source line included), or the end of frames. An immediate
        pitch change keeps priority and is never relabelled deferred. No
        destination is projected across a break.
        """
        line=n['line']
        record={'source_note_id':n['id'],'source_span_ticks':list(frames[i]['span']),
            'source_frame_index':i,'line':line,'destination_note_id':None,
            'destination_span_ticks':None,'destination_frame_index':None,
            'intermediate_frame_indices':[],'written_interval':None,
            'concert_interval':None,'timing':None,'status':'unavailable_line',
            'reason':'line_not_singleton','expected_chromatic_moves':expected_moves}
        if _singleton_note(i,line) is None:return record
        retained=[];j=i
        while True:
            if j+1>=len(frames):
                record.update(reason='no_following_frame',
                    status='constant_pitch' if retained else 'unavailable_line');break
            if frames[j]['span'][1]!=frames[j+1]['span'][0]:
                record.update(reason='noncontiguous_frames',
                    status='constant_pitch' if retained else 'unavailable_line');break
            dest=_singleton_note(j+1,line)
            if dest is None:
                rows=note_groups(frames[j+1]).get(line,[])
                record.update(reason='line_not_singleton' if rows else 'line_absent',
                    status='constant_pitch' if retained else 'unavailable_line');break
            if (spelled_interval(n['written_pitch'],dest['written_pitch'])['semitones']==0
                    and spelled_interval(n['concert_pitch'],dest['concert_pitch'])['semitones']==0):
                retained.append(j+1);j+=1;continue
            timing='immediate' if j+1==i+1 else 'deferred'
            wi=spelled_interval(n['written_pitch'],dest['written_pitch'])
            ci=spelled_interval(n['concert_pitch'],dest['concert_pitch'])
            compatible=expected_moves is None or ci['semitones'] in expected_moves
            record.update(destination_note_id=dest['id'],
                destination_span_ticks=list(frames[j+1]['span']),destination_frame_index=j+1,
                intermediate_frame_indices=retained,written_interval=wi,concert_interval=ci,
                timing=timing,reason='first_pitch_change_on_singleton_line',
                status=timing if compatible else 'other_motion',
                destination_same_event=dest['id']==n['id'],
                destination_same_tie_chain=(n.get('tie_chain_id') is not None
                    and n['tie_chain_id']==dest.get('tie_chain_id')))
            break
        if record['destination_note_id'] is None:
            record['intermediate_frame_indices']=retained[:-1] if retained else retained
            if retained:
                last=_singleton_note(retained[-1],line)
                record.update(destination_note_id=last['id'],
                    destination_span_ticks=list(frames[retained[-1]]['span']),
                    destination_frame_index=retained[-1],
                    written_interval=spelled_interval(n['written_pitch'],last['written_pitch']),
                    concert_interval=spelled_interval(n['concert_pitch'],last['concert_pitch']))
        return record
    def following_motion(n,i,expected_moves=None):
        """Immediate contiguous singleton correspondence, no fabricated voice.

        The returned motion also carries its bounded deferred record under
        'deferred_motion'; when no immediate motion exists, callers obtain
        the explicit deferred abstention from deferred_motion directly.
        """
        motion=_following_motion(lookup,frames,groups,n,i)
        if motion is not None:
            motion['deferred_motion']=deferred_motion(n,i,expected_moves)
        return motion
    dominants=[];guide_paths=[];respellings=[];rootless=[];common_neighbors=[]
    for i,f in enumerate(frames):
        notes=[lookup[uid] for uid in f['note_ids']]
        for c in chord_candidates(f['keys']):
            if c['quality']!='dominant7':continue
            if not c['root_present']:
                pitches=[n['concert_pitch'] for n in notes]
                hypotheses=rootless_dominant_spellings(pitches,c)
                guide_motion=[]
                for n in notes:
                    rel=(n['concert_pitch']['key']-c['root_pc'])%12
                    if rel not in (4,10):continue
                    expected=[1] if rel==4 else [-1,-2]
                    m=following_motion(n,i,expected)
                    interval=m['concert_interval'] if m else None
                    guide_motion.append({'source_note_id':n['id'],'relative_pc':rel,
                        'expected_chromatic_moves':expected,'motion':m,
                        'deferred_motion':m['deferred_motion'] if m else deferred_motion(n,i,expected),
                        'status':('unavailable_line' if m is None else
                            'same_registered_pitch' if interval['semitones']==0 else
                            'compatible_chromatic_tendency' if interval['semitones'] in expected
                            else 'other_motion')})
                rootless.append({'frame_index':i,'span_ticks':f['span'],'candidate':c,
                    'note_evidence':[attack_evidence(n) for n in notes],
                    'guide_motion':guide_motion,
                    'root_spelling_hypotheses':hypotheses,
                    'spelling_status':'hypotheses_available' if hypotheses else 'unknown',
                    'harmonic_function':'not_established'})
                continue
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
                        motion=following_motion(n,i)
                        ev['next_contiguous_line_motion']=motion
                        ev['deferred_contiguous_line_motion']=(motion['deferred_motion'] if motion
                            else deferred_motion(n,i))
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
            elif kind=='enharmonic_dominant_seventh_reading':
                # Not gated on arrival_modes: the enharmonic reading is
                # kept alongside the german preparation even when its own
                # target is not observed. Guide tendencies are those of
                # this reading's own dominant root; expected moves are
                # computed exactly as for dominant_seventh_candidate.
                root=c['dominant_root_pc']
                specs=[('enharmonic_leading_tone',(root+4)%12,[1],1),
                       ('enharmonic_seventh',(root+10)%12,[-1,-2],-1)]
            elif kind=='common_tone_diminished_neighbor_candidate':
                # No single directed guide: the written evidence for this
                # candidate is the full three-frame line motion (prior ->
                # current -> following), exposed by the dedicated block
                # below, not a tendency towards another frame.
                specs=[]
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
                    m=following_motion(n,i,moves)
                    interval=m['concert_interval'] if m else None
                    chromatic=interval['semitones'] in moves if interval else None
                    written=(interval['diatonic_steps']==diatonic if interval and
                             interval['diatonic_steps'] is not None else None)
                    dm=m['deferred_motion'] if m else deferred_motion(n,i,moves)
                    if dm['timing']!='deferred':
                        deferred_status=('immediate' if dm['timing']=='immediate'
                            else dm['status'])
                    elif dm['concert_interval']['semitones'] not in moves:
                        deferred_status='deferred_other_motion'
                    elif dm['written_interval']['diatonic_steps'] is None:
                        deferred_status='deferred_chromatic_spelling_unknown'
                    elif dm['written_interval']['diatonic_steps']==diatonic:
                        deferred_status='deferred_chromatic_and_written_step'
                    else:
                        deferred_status='deferred_chromatic_with_other_spelling'
                    rows.append({'role':role,'source':attack_evidence(n),'motion':m,
                        'deferred_motion':dm,'deferred_status':deferred_status,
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
                # Tied continuation: the attack id already folds the chain,
                # but a written respelling across a tie is not a new attack
                # and must never read as an adjacent respelling.
                if (u.get('tie_chain_id') is not None
                        and u['tie_chain_id']==v.get('tie_chain_id')):continue
                interval=spelled_interval(u['concert_pitch'],v['concert_pitch'])
                if interval['enharmonic_same_pitch']:
                    respellings.append({'frame_indices':[i-1,i],'line':line,
                        'source':attack_evidence(u),'destination':attack_evidence(v),
                        'concert_interval':interval,'same_registered_multiset':prev['registered_multiset']==f['registered_multiset'],
                        'functional_reinterpretation':'not_established'})
        # Common-tone diminished neighbor: written three-frame evidence.
        for c in ctx['candidates'] if ctx else []:
            if c['relation']!='common_tone_diminished_neighbor_candidate':
                continue
            stable=list(c.get('stable_lines') or [])
            neighbors=list(c.get('neighbor_lines') or [])
            prior_ok=i>0 and frames[i-1]['span'][1]==f['span'][0]
            foll_ok=i+1<len(frames) and f['span'][1]==frames[i+1]['span'][0]
            pg=note_groups(frames[i-1]) if prior_ok else {}
            cg=note_groups(f)
            ng=note_groups(frames[i+1]) if foll_ok else {}
            def _line_evidence(line,role_filter):
                def one(src_frame,src_idx,dst_frame,dst_idx):
                    if dst_idx is None:
                        return {'status':'unavailable_line','reason':'no_contiguous_frame',
                            'source':None,'destination':None,
                            'written_interval':None,'concert_interval':None}
                    srcs=src_frame.get(line) or []
                    dsts=dst_frame.get(line) or []
                    if len(srcs)!=1 or len(dsts)!=1:
                        return {'status':'unavailable_line',
                            'reason':('multiple_notes_on_line' if srcs or dsts else 'line_absent'),
                            'source':attack_evidence(srcs[0]) if len(srcs)==1 else None,
                            'destination':attack_evidence(dsts[0]) if len(dsts)==1 else None,
                            'written_interval':None,'concert_interval':None}
                    s,d=srcs[0],dsts[0]
                    wi=spelled_interval(s['written_pitch'],d['written_pitch'])
                    ci=spelled_interval(s['concert_pitch'],d['concert_pitch'])
                    if ci['diatonic_steps'] is None or wi['diatonic_steps'] is None:
                        status='chromatic_spelling_unknown'
                    else:
                        status='reported'
                    return {'status':status,'reason':None,
                        'source':attack_evidence(s),'destination':attack_evidence(d),
                        'written_interval':wi,'concert_interval':ci,
                        'same_event':s['id']==d['id'],
                        'same_tie_chain':(s.get('tie_chain_id') is not None
                            and s['tie_chain_id']==d.get('tie_chain_id'))}
                return {'line':line,'role':role_filter,
                    'prior_to_current':one(pg,i-1,cg,i) if prior_ok else
                        {'status':'unavailable_line','reason':'no_contiguous_prior_frame',
                         'source':None,'destination':None,'written_interval':None,
                         'concert_interval':None},
                    'current_to_following':one(cg,i,ng,i+1) if foll_ok else
                        {'status':'unavailable_line','reason':'no_contiguous_following_frame',
                         'source':None,'destination':None,'written_interval':None,
                         'concert_interval':None}}
            retained=[]
            for line in stable:
                ev=_line_evidence(line,'stable_line')
                p2c=ev['prior_to_current'];c2f=ev['current_to_following']
                retained_ok=(p2c['status']=='reported' and c2f['status']=='reported'
                    and p2c['concert_interval']['semitones']==0
                    and c2f['concert_interval']['semitones']==0)
                ev['retained_across_all_three']=retained_ok
                retained.append(ev)
            moved=[]
            for line in neighbors:
                ev=_line_evidence(line,'neighbor_line')
                p2c=ev['prior_to_current'];c2f=ev['current_to_following']
                if p2c['status']=='reported' and c2f['status']=='reported':
                    ev['returns_to_prior_registered_pitch']=(
                        c2f['destination']['concert_pitch']['key']
                        ==p2c['source']['concert_pitch']['key'])
                moved.append(ev)
            common_neighbors.append({
                'frame_index':i,'span_ticks':f['span'],
                'prior_frame_index':i-1 if prior_ok else None,
                'following_frame_index':i+1 if foll_ok else None,
                'prior_contiguous':prior_ok,'following_contiguous':foll_ok,
                'candidate':c,
                'spelled_shape_compatible':c.get('spelled_shape_compatible'),
                'stable_lines':stable,'neighbor_lines':neighbors,
                'stable_line_evidence':retained,'neighbor_line_evidence':moved,
                'evidence_status':('complete_written_evidence'
                    if all(e['prior_to_current']['status']=='reported'
                           and e['current_to_following']['status']=='reported'
                           for e in retained+moved)
                    else 'partial_written_evidence_with_explicit_unavailabilities'),
                'written_spelling_certified':False,
                'harmonic_function':'not_established',
                'functional_reinterpretation':'not_established',
                'resolution_function':'not_established'})
    return {'dominant_readings':dominants,'rootless_dominant_readings':rootless,'guide_paths':guide_paths,
        'common_tone_diminished_neighbors':common_neighbors,
        'adjacent_written_respelling':respellings,
        'adjacent_respelling_summary':{
            'count':len(respellings),
            'same_registered_multiset_count':sum(
                1 for r in respellings if r['same_registered_multiset']),
            'same_registered_multiset_indicator':True,
            'examples':_adjacent_respelling_examples(respellings),
            'source_requirement':'same_key_singleton_line_distinct_contiguous_attacks',
            'non_singleton_line_status':'unavailable_line',
            'functional_reinterpretation':'not_established'},
        'midi_spelling_inferred':False}


def _adjacent_respelling_examples(rows, limit=5):
    """Bounded readout of already-detected adjacent written respellings.

    Each row names frame indices, line, source/destination note and
    attack ids, their written and concert spellings, the concert
    interval, the MIDI coordinate-group status of each attack, and the
    recorded same-multiset indicator. Rows already exclude same-event
    identities, tied continuations (the destination is an attack), and
    non-singleton lines; functional reinterpretation stays
    ``not_established``.
    """
    out=[]
    for r in rows[:limit]:
        src,dst=r['source'],r['destination']
        def _pitch_label(p):
            return [p.get('step'),p.get('alter'),p.get('octave'),p.get('key')]
        out.append({'frame_indices':r['frame_indices'],'line':r['line'],
            'source_note_id':src['score_note_id'],'source_attack_id':src['score_attack_id'],
            'source_written_pitch':_pitch_label(src['written_pitch']),
            'source_concert_pitch':_pitch_label(src['concert_pitch']),
            'source_midi_coordinate_group_status':
                (src.get('midi_coordinate_group') or {}).get('status','unavailable'),
            'source_midi_attack_ids':
                (src.get('midi_coordinate_group') or {}).get('midi_attack_ids',[]),
            'destination_note_id':dst['score_note_id'],
            'destination_attack_id':dst['score_attack_id'],
            'destination_written_pitch':_pitch_label(dst['written_pitch']),
            'destination_concert_pitch':_pitch_label(dst['concert_pitch']),
            'destination_midi_coordinate_group_status':
                (dst.get('midi_coordinate_group') or {}).get('status','unavailable'),
            'destination_midi_attack_ids':
                (dst.get('midi_coordinate_group') or {}).get('midi_attack_ids',[]),
            'concert_interval':r['concert_interval'],
            'same_registered_multiset':r['same_registered_multiset'],
            'functional_reinterpretation':'not_established'})
    return out


def attach_neighbor_to_ornamental(rows, neighbors):
    """Join written neighbor evidence to ornamental comparison rows.

    Join key is exact, on score frames only: ``middle_frame_index``
    equals the neighbor ``frame_index`` and the middle frame span
    (``frame_evidence[1]['span']``) equals the neighbor ``span_ticks``.
    A row without an exact neighbor at its middle frame gets an
    explicit ``written_neighbor_evidence: []`` and
    ``written_neighbor_join_status: 'no_exact_written_neighbor_at_middle_frame'``
    -- no neighbor candidate is fabricated for a leading-tone slice.
    Matched rows keep the written block unchanged (legs with written/
    concert intervals, ``same_event``/``same_tie_chain``,
    ``retained_across_all_three``); nothing certifies a spelling or a
    harmonic function here.
    """
    by_frame = {}
    for nb in neighbors or []:
        by_frame.setdefault(nb.get('frame_index'), []).append(nb)
    out = []
    for row in rows or []:
        mid = (row.get('frame_evidence') or [None, None])[1] if row.get('frame_evidence') else None
        mid_span = list(mid['span']) if mid and mid.get('span') else None
        matched = [nb for nb in by_frame.get(row.get('middle_frame_index'), [])
                   if list(nb.get('span_ticks') or []) == mid_span]
        new = dict(row)
        new['written_neighbor_evidence'] = matched
        new['written_neighbor_join_status'] = (
            'joined_exact_frame_index_and_span' if matched
            else 'no_exact_written_neighbor_at_middle_frame')
        new['written_spelling_certified'] = False
        new['harmonic_function'] = 'not_established'
        out.append(new)
    return out


def summarize_written_harmony(row):
    ds=row['dominant_readings'];paths=row['guide_paths']
    neighbors=row.get('common_tone_diminished_neighbors') or []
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
    rootless=row.get('rootless_dominant_readings',[])
    pc6_all=Counter(n['role'] for n in notes if n.get('relative_pc')==6)
    pc6_core=Counter(n['role'] for d in ds if d['written_core_status']=='compatible_written_core'
        for n in d['notes'] if 'alteration_hypotheses' in n and n.get('relative_pc')==6)
    shell_examples=[]
    for r in rootless:
        for h in r['root_spelling_hypotheses']:
            if h['guide_status']!='compatible_written_guides':continue
            shell_examples.append({'span_ticks':r['span_ticks'],
                'root':pitch_label(h['hypothetical_root']),
                'pitches':[pitch_label(n['concert_pitch']) for n in r['note_evidence']],
                'roles':[n['role'] for n in h['roles']],
                'missing_core_intervals':r['candidate']['missing_core_intervals'],
                'guide_motion':[{'relative_pc':g['relative_pc'],'status':g['status'],
                    'motion_semitones':g['motion']['concert_interval']['semitones'] if g['motion'] else None}
                    for g in r['guide_motion']]})
    deferred_examples=[]
    for p in paths:
        for g in p['guide_evidence']:
            if g.get('deferred_status') not in ('deferred_chromatic_and_written_step',
                    'deferred_chromatic_with_other_spelling',
                    'deferred_chromatic_spelling_unknown'):continue
            dm=g['deferred_motion']
            deferred_examples.append({'frame_index':p['frame_index'],'relation':p['candidate']['relation'],
                'role':g['role'],'deferred_status':g['deferred_status'],
                'source_note_id':dm['source_note_id'],'destination_note_id':dm['destination_note_id'],
                'source_span_ticks':dm['source_span_ticks'],'destination_span_ticks':dm['destination_span_ticks'],
                'intermediate_frame_indices':dm['intermediate_frame_indices'],
                'written_interval':dm['written_interval'],'concert_interval':dm['concert_interval']})
    # Common-tone diminished neighbor: bounded written examples. Each
    # line names its prior->current and current->following written and
    # concert intervals, or an explicit unavailable_line /
    # chromatic_spelling_unknown status. Nothing here certifies a
    # neighbor function or a written spelling beyond what is observed.
    neighbor_examples=[]
    neighbor_line_statuses=Counter()
    for nb in neighbors:
        for ev in nb['stable_line_evidence']+nb['neighbor_line_evidence']:
            for leg in ('prior_to_current','current_to_following'):
                st=ev[leg]['status']
                neighbor_line_statuses['%s:%s'%(ev['role'],st)]+=1
        def _leg(x):
            return {'status':x['status'],'reason':x.get('reason'),
                'written_interval':x['written_interval'],
                'concert_interval':x['concert_interval'],
                'same_event':x.get('same_event'),'same_tie_chain':x.get('same_tie_chain'),
                'written_spelling_certified':False,'harmonic_function':'not_established',
                'source_note_id':(x['source'] or {}).get('score_note_id'),
                'destination_note_id':(x['destination'] or {}).get('score_note_id')}
        neighbor_examples.append({
            'frame_index':nb['frame_index'],'span_ticks':nb['span_ticks'],
            'prior_frame_index':nb['prior_frame_index'],
            'following_frame_index':nb['following_frame_index'],
            'prior_contiguous':nb['prior_contiguous'],
            'following_contiguous':nb['following_contiguous'],
            'spelled_shape_compatible':nb['spelled_shape_compatible'],
            'evidence_status':nb['evidence_status'],
            'stable_lines':[{'line':e['line'],
                'prior_to_current':_leg(e['prior_to_current']),
                'current_to_following':_leg(e['current_to_following']),
                'retained_across_all_three':e.get('retained_across_all_three')}
                for e in nb['stable_line_evidence']],
            'neighbor_lines':[{'line':e['line'],
                'prior_to_current':_leg(e['prior_to_current']),
                'current_to_following':_leg(e['current_to_following']),
                'returns_to_prior_registered_pitch':e.get('returns_to_prior_registered_pitch')}
                for e in nb['neighbor_line_evidence']],
            'written_spelling_certified':False,
            'harmonic_function':'not_established'})
    # German preparation and its enharmonic dominant reading coexist on
    # the same keys/root class. Guide roles stay reading-specific; a
    # spelled_shape_compatible value is an observed written-shape
    # comparison, never a certified spelling or function.
    coexistence=[]
    by_frame={}
    for p in paths:
        by_frame.setdefault(p['frame_index'],[]).append(p)
    for fi,group in sorted(by_frame.items()):
        germ=[p for p in group if p['candidate']['relation']=='german_sixth_preparation_candidate']
        enh=[p for p in group if p['candidate']['relation']=='enharmonic_dominant_seventh_reading']
        for g in germ:
            for e in enh:
                if g['candidate'].get('enharmonic_dominant_root_pc')==e['candidate'].get('dominant_root_pc'):
                    coexistence.append({
                        'frame_index':fi,'span_ticks':g['span_ticks'],
                        'shared_root_pc':e['candidate']['dominant_root_pc'],
                        'german_dominant_goal_pc':g['candidate'].get('dominant_goal_pc'),
                        'enharmonic_expected_target_pc':e['candidate'].get('expected_target_pc'),
                        'german_spelled_shape_compatible':g['candidate'].get('spelled_shape_compatible'),
                        'enharmonic_spelled_shape_compatible':e['candidate'].get('spelled_shape_compatible'),
                        'german_guide_roles':[x['role'] for x in g['guide_evidence']],
                        'enharmonic_guide_roles':[x['role'] for x in e['guide_evidence']],
                        'enharmonic_support':e['candidate'].get('support'),
                        'enharmonic_arrival_modes':e['candidate'].get('arrival_modes'),
                        'written_spelling_certified':False,
                        'harmonic_function':'not_established'})
    return {'dominant_reading_count':len(ds),
        'rootless_dominant_reading_count':len(rootless),
        'rootless_guide_status_counts':dict(Counter(h['guide_status'] for r in rootless
            for h in r['root_spelling_hypotheses'])),
        'rootless_written_guide_examples':shell_examples[:5],
        'rootless_guide_motion_counts':dict(Counter(g['status'] for r in rootless for g in r['guide_motion'])),
        'rootless_deferred_guide_motion_counts':dict(Counter(
            g['deferred_motion']['status'] for r in rootless for g in r['guide_motion']
            if g.get('deferred_motion'))),
        'deferred_alteration_motion_counts':dict(Counter(
            n['deferred_contiguous_line_motion']['status'] for n in notes
            if n.get('deferred_contiguous_line_motion'))),
        'deferred_guide_evidence_counts':dict(Counter(g.get('deferred_status','unavailable_line') for g in guides)),
        'deferred_guide_examples':deferred_examples[:4],
        'core_conflict_examples':conflicts[:4],
        'chromatic_other_spelling_examples':alternate[:4],
        'core_status_counts':dict(Counter(d['written_core_status'] for d in ds)),
        'written_alteration_role_counts':dict(Counter(n['role'] or n['status'] for n in notes)),
        'written_pc6_role_counts':{'flat_fifth@(4,6)':pc6_all.get('flat_fifth',0),'sharp_eleventh@(3,6)':pc6_all.get('sharp_eleventh',0)},
        'written_pc6_compatible_core_role_counts':{'flat_fifth@(4,6)':pc6_core.get('flat_fifth',0),'sharp_eleventh@(3,6)':pc6_core.get('sharp_eleventh',0)},
        'guide_path_counts':dict(Counter(p['candidate']['relation'] for p in paths)),
        'german_enharmonic_coexistence_count':len(coexistence),
        'german_enharmonic_coexistence_examples':coexistence[:4],
        'common_tone_diminished_neighbor_count':len(neighbors),
        'common_tone_diminished_neighbor_line_leg_status_counts':dict(neighbor_line_statuses),
        'common_tone_diminished_neighbor_examples':neighbor_examples[:4],
        'common_tone_diminished_neighbor_written_spelling_certified':False,
        'guide_evidence_counts':dict(Counter(g['status'] for g in guides)),
        'adjacent_respelling_count':len(row['adjacent_written_respelling']),
        'adjacent_respelling_same_multiset_count':sum(
            1 for r in row['adjacent_written_respelling'] if r['same_registered_multiset']),
        'adjacent_respelling_examples':_adjacent_respelling_examples(
            row['adjacent_written_respelling']),
        'guide_source_midi_group_counts':dict(Counter(
            (g['source']['midi_coordinate_group'] or {}).get('status','unavailable') for g in guides)),
        'midi_spelling_inferred':False}
