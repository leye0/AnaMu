"""Harmonic roles of source-line notes under independently stable key activity."""
from bisect import bisect_right
from collections import Counter, defaultdict
from .jazz_voicings import QUALITIES, SCALES, chord_candidates, tension_classification
from .contrapuntal_relations import grid_position, stepwise_ornament_role
from .voice_leading import step

MAX_NOTES = 4096
MAX_PARTITION_WORK = 1000000


def _layer(n):
    return f"track:{n['track']}:channel:{n['channel']}"


def stable_background(notes):
    """Half-open gate intervals, preserving the note IDs, not just pitch sets."""
    starts, ends = defaultdict(list), defaultdict(list)
    for n in notes:
        starts[n['onset_tick']].append(n)
        ends[n['release_tick']].append(n['id'])
    times = sorted(starts.keys() | ends.keys())
    active = {}
    for t,u in zip(times,times[1:]):
        for uid in ends[t]:
            active.pop(uid, None)
        for n in starts[t]:
            active[n['id']] = n
        if active:
            yield {'span_ticks':[t,u], 'keys':sorted(n['midi_key'] for n in active.values()),
                   'note_ids':sorted(active)}


def _readings(keys):
    out = []
    for c in chord_candidates(keys):
        shell,fifth,extensions = QUALITIES[c['quality']]
        # dim7 extensions are declared by the SPECS-derived QUALITIES entry,
        # so dim7 readings need no separate extension model. An exact dim7
        # core ({0,3,6,9}) is symmetric: retain all four enharmonic roots
        # chord_candidates returns, not only the bass root, as the former
        # ad hoc branch did. Other dim7 forms (core plus a
        # declared extension) follow the usual root-at-bass rule.
        exact_dim7 = (c['quality'] == 'dim7' and c['root_present']
                      and not c['missing_core_intervals'] and not c['extension_intervals'])
        # Rootless guide shells (third+seventh, optionally an extension) are
        # admitted as concurrent hypotheses: the absent root stays explicit
        # (root_present=False, bass_is_root=False) and no fundamental or
        # bass is fabricated. With the root present, only the bass-root
        # rule admits a reading (plus the exact dim7 exception above).
        rootless_shell = (not c['root_present']
                          and set(c['missing_core_intervals']) <= {0, c['fifth_interval']})
        if exact_dim7 or (c['bass_is_root'] and c['root_present']
                          and set(c['missing_core_intervals']) <= {c['fifth_interval']}):
            out.append(dict(c, core_intervals=sorted(set(shell)|{0,fifth}),
                            possible_extension_intervals=list(extensions)))
        elif rootless_shell:
            core = sorted(set(shell)|{fifth})
            out.append(dict(c, bass_is_root=False, core_intervals=core,
                            possible_extension_intervals=list(extensions)))
    return out


def _played_bend_index(features):
    """Literal pitch-wheel evidence per MIDI note id, from the existing analyzer.

    Returns a dict (possibly empty) keyed by note id: attack snapshot plus the
    wheel events occurring while that key was down. Notes on scopes without
    any attributable wheel event are absent, which ``_describe`` reports as
    unknown -- never as a straight or in-tune performance. No bend range or
    tuning is assumed beyond what ``analyze_pitch_bends`` already abstains on.
    """
    if not isinstance(features, dict) or not features.get('pitch_bend_events'):
        return {}
    if not all(k in features for k in ('notes', 'controls', 'warnings')):
        return {}
    from .midi_pitch_bends import analyze_pitch_bends
    analysis = analyze_pitch_bends(features)
    during = defaultdict(list)
    for ev in analysis['wheel_evidence']:
        for nid in ev.get('key_down_note_ids') or []:
            during[nid].append({'event_id': ev['event_id'], 'tick': ev['tick'],
                                'wheel': ev['pitch'], 'status': ev['status'],
                                'encoded_offset_semitones': ev.get('encoded_offset_semitones'),
                                'range_semitones': ev.get('range_semitones')})
    index = {}
    for snap in analysis['attack_snapshots']:
        index[snap['note_id']] = {
            'attack_snapshot': {k: snap.get(k) for k in (
                'status', 'wheel', 'range_semitones', 'encoded_offset_semitones',
                'track', 'channel', 'tick', 'midi_key', 'conditional_nominal_coordinate')},
            'during_gate_wheel_events': during.get(snap['note_id'], [])}
    return index


def _describe(reading, keys, melody, metric_grid=None, source_line=None, window_span_ticks=None,
              pitch_bend_index=None):
    root = reading['root_pc']
    pcs = {k%12 for k in keys}
    # Full source-line partition (chantier 18): prev/next are the really
    # adjacent notes of the target's own partition, which may lie outside
    # the slice group `melody`.  Callers that pass only a window (no
    # source_line/window span) keep that window as their partition: the
    # defaults preserve the historical behaviour for such callers.
    source = list(source_line) if source_line is not None else list(melody)
    source_index = {n['id']: i for i, n in enumerate(source)}
    window_ids = {n['id'] for n in melody}

    def in_same_window(m):
        if window_span_ticks is None:
            return m['id'] in window_ids
        release = m.get('release_tick')
        return m['onset_tick'] < window_span_ticks[1] and (release is None or release > window_span_ticks[0])

    def bound_role(m):
        m_rel = (m['midi_key']-root)%12
        if m_rel not in reading['core_intervals']:
            return 'non_core', False
        return ('core_member' if (m['midi_key']%12) in pcs else 'completes_missing_core'), True

    core_member_positions = [i for i, m in enumerate(source)
                             if in_same_window(m) and bound_role(m)[0] == 'core_member']

    roles = []
    # The following-note lookup uses the complete source line when the
    # caller provides it: groups may be singletons per intersected slice,
    # so the next note of the same line often sits in another group.  The
    # lookup is by onset order in that line; melody itself still defines
    # which notes are described (spans and encoded fields unchanged).
    next_by_id = {}
    if source_line:
        ordered = sorted(source_line, key=lambda x: (x['onset_tick'], x['id']))
        next_by_id = {a['id']: b for a, b in zip(ordered, ordered[1:])}
    for idx, n in enumerate(melody):
        pc = n['midi_key']%12
        rel = (pc-root)%12
        if rel in reading['core_intervals']:
            role = 'core_member' if pc in pcs else 'completes_missing_core'
            tension = None
        else:
            # Separate facts for every non-core target (chantier 16):
            # collection_covered is membership in a collection already
            # covering the background classes; declared_extension_available
            # is membership in the quality's declared extensions.  Neither
            # implies the other, and neither elects a scale.  ``role``
            # keeps its historical vocabulary for core/extension/outside.
            tension = tension_classification(rel, reading['quality'], reading['compatible_scales'])
            role = 'modeled_extension' if tension['declared_extension_available'] else 'outside_declared_chord_model'
        # Local source-line context (chantier 18): prev/next are the notes
        # really adjacent to this target in its own partition (`source`),
        # explicit None at the head/end of that partition; approach and
        # departure are their semitone moves.  A bound is in the same
        # window when its gate overlaps the background frame span (or, for
        # window-only callers, when it belongs to the passed window), and
        # in the core when its relative pc is a core interval of this
        # reading (core_member or completes_missing_core).  Encoded metric
        # position comes only from grid_position on the declared
        # time_signature_events: on_encoded_* are null without a signature,
        # never a perceived accent.  Resolution is attested only by the
        # next core_member note in the same window, scanned forward in the
        # partition; otherwise resolution_within_window is explicitly
        # False.  Candidate roles reuse stepwise_ornament_role for
        # passing/neighbor (both bounds in-window core intervals of this
        # reading) and add only the leap-then-inverse-step geometry as an
        # appoggiatura candidate; no style verdict is stated.
        src_pos = source_index.get(n['id'])
        prev_src = source[src_pos-1] if src_pos else None
        next_src = source[src_pos+1] if src_pos is not None and src_pos+1 < len(source) else None
        approach = n['midi_key']-prev_src['midi_key'] if prev_src is not None else None
        departure = next_src['midi_key']-n['midi_key'] if next_src is not None else None
        prev_in_window = in_same_window(prev_src) if prev_src is not None else None
        next_in_window = in_same_window(next_src) if next_src is not None else None
        prev_in_core = bound_role(prev_src)[1] if prev_src is not None else None
        next_in_core = bound_role(next_src)[1] if next_src is not None else None
        stepwise_role = (stepwise_ornament_role(approach, departure,
                                                prev_src['midi_key'] == next_src['midi_key'])
                         if prev_src is not None and next_src is not None else None)
        local_encoded = grid_position(n['onset_tick'], *metric_grid) if metric_grid is not None else None
        resolution_note_id = None
        candidate_role = None
        if tension is not None:
            if src_pos is not None:
                j = bisect_right(core_member_positions, src_pos)
                if j < len(core_member_positions):
                    resolution_note_id = source[core_member_positions[j]]['id']
            if prev_src is not None and next_src is not None:
                if stepwise_role in ('passing', 'neighbor') and prev_in_window and next_in_window \
                        and prev_in_core and next_in_core:
                    candidate_role = stepwise_role
                elif abs(approach) > 2 and step(departure) and approach*departure < 0 \
                        and next_in_window and next_in_core:
                    candidate_role = 'appoggiatura'
        # Encoded context for extension/tension targets (chantier 16):
        # metric_position is the declared-grid position only; unknown stays
        # explicit when the grid is absent.  next_in_source_line is the
        # following note of the same source line (complete line when
        # provided, otherwise the described melody itself), with its
        # motion in semitones, tick gap from this note's release, and its
        # membership to this reading's core.  Absence of a following note
        # in the line stays explicit.  Distinct from the partition
        # adjacency fields above, which carry both bounds for every note.
        # Neither field states a perceived accent nor a required resolution.
        # Three axes stay separate on every row: the nominal pitch class
        # (written 12-TET key, relative to this reading's root -- a chord
        # root, not an established tonic, so a b3/b5/b7 label here is only
        # versus that root), the chordal role/tension fields below, and the
        # played expressive observation. The latter exists only when the
        # caller supplies a played bend index (the MIDI route): literal
        # wheel snapshots during the gate, performed gate ticks and MIDI
        # velocity. Absent bend/trajectory evidence stays unknown; no
        # blue-note intonation verdict is derived from nominal pitch alone,
        # and a conditional nominal coordinate is not a heard frequency.
        bend = pitch_bend_index.get(n['id']) if pitch_bend_index is not None else None
        bend_during = bend['during_gate_wheel_events'] if bend else []
        bend_snap = bend['attack_snapshot'] if bend else None
        if pitch_bend_index is None:
            bend_status = 'unknown_no_played_trajectory_supplied_to_this_describe'
        elif bend is None:
            bend_status = 'unknown_no_attributable_pitch_bend_event_for_note'
        elif any(ev.get('encoded_offset_semitones') is not None for ev in bend_during):
            bend_status = 'observed_literal_wheel_trajectory_during_gate'
        elif bend_snap is not None and bend_snap.get('encoded_offset_semitones') is not None:
            bend_status = 'observed_literal_wheel_offset_at_attack'
        elif bend_snap is not None and bend_snap.get('wheel') is not None:
            bend_status = 'literal_wheel_observed_offset_unknown_range'
        else:
            bend_status = 'unknown_no_wheel_state_for_note'
        played_supplied = pitch_bend_index is not None
        gate_ticks = (n['release_tick'] - n['onset_tick']
                      if played_supplied and isinstance(n.get('onset_tick'), int)
                      and isinstance(n.get('release_tick'), int)
                      and not isinstance(n.get('onset_tick'), bool)
                      and not isinstance(n.get('release_tick'), bool)
                      and n['release_tick'] > n['onset_tick'] else None)
        velocity = (n.get('velocity') if played_supplied and isinstance(n.get('velocity'), int)
                    and not isinstance(n.get('velocity'), bool) else None)
        played_expressive = {
            'status': bend_status,
            'pitch_bend_attack_snapshot': bend_snap,
            'during_gate_wheel_events': bend_during,
            'during_gate_wheel_event_count': len(bend_during),
            'gate_duration_ticks': gate_ticks,
            'gate_status': ('observed_midi_gate' if gate_ticks is not None
                            else 'unknown_no_performed_gate_in_input'),
            'velocity': velocity,
            'velocity_status': ('observed_midi_velocity' if velocity is not None
                                else 'unknown_no_velocity_in_input'),
            'blue_note_intonation_verdict': 'not_established',
            'perceived_intonation': 'unknown_requires_audio_evidence',
            'contract': ('literal MIDI wheel/gate/velocity only, with no assumed bend range '
                         'beyond the analyzer abstentions; nominal 12-TET pitch classes and '
                         'chordal roles above do not establish perceived blue-note intonation')}
        row = {'note_id':n['id'],'tick':n['onset_tick'],'key':n['midi_key'],
                      'release_tick':n['release_tick'],'relative_pc':rel,'role':role,'pitch_class_in_background':pc in pcs,
                      'bass_relation':('below_background' if n['midi_key']<min(keys) else
                                       'at_background_bass' if n['midi_key']==min(keys) else 'above_background'),
                      'compatible_scales_at_note':[name for name in reading['compatible_scales'] if rel in SCALES[name]],
                      'tension_classification':tension,
                      'collection_covered':tension['collection_covered'] if tension else None,
                      'covered_by_collections':tension['covered_by_collections'] if tension else None,
                      'declared_extension_available':tension['declared_extension_available'] if tension else None,
                      'tension_status':tension['status'] if tension else None,
                      'encoded_metric_position':None,
                      'encoded_metric_status':None,
                      'next_in_source_line':None,
                      'observed_context_status':None,
                      'previous_in_source_line_note_id':prev_src['id'] if prev_src is not None else None,
                      'next_in_source_line_note_id':next_src['id'] if next_src is not None else None,
                      'approach_move_semitones':approach,
                      'departure_move_semitones':departure,
                      'previous_in_same_window':prev_in_window,
                      'next_in_same_window':next_in_window,
                      'previous_in_core_intervals':prev_in_core,
                      'next_in_core_intervals':next_in_core,
                      'on_encoded_beat':local_encoded['on_encoded_beat'] if local_encoded is not None else None,
                      'on_encoded_measure_start':local_encoded['on_encoded_measure_start'] if local_encoded is not None else None,
                      'resolution_within_window':resolution_note_id is not None,
                      'resolution_note_id':resolution_note_id,
                      'local_candidate_role':candidate_role,
                      'stepwise_ornament_role':stepwise_role,
                      'nominal_class_vs_reading_root':{
                          'midi_key':n['midi_key'],'pitch_class':pc,'relative_pc':rel,
                          'relative_to':'reading_root_not_established_tonic',
                          'tonic_established':False,
                          'blue_class_label_vs_reading_root':{3:'b3',6:'b5',10:'b7'}.get(rel)},
                      'played_expressive_observation':played_expressive}
        if tension is not None:
            row['encoded_metric_position'] = local_encoded
            row['encoded_metric_status'] = ('observed' if row['encoded_metric_position'] is not None
                                            else 'unknown_no_declared_grid')
            nxt = next_by_id.get(n['id'])
            if nxt is None and not source_line:
                nxt = melody[idx+1] if idx+1 < len(melody) else None
            if nxt is not None:
                nxt_rel = (nxt['midi_key']-root)%12
                row['next_in_source_line'] = {
                    'note_id':nxt['id'],'key':nxt['midi_key'],'tick':nxt['onset_tick'],
                    'release_tick':nxt['release_tick'],'relative_pc':nxt_rel,
                    'move_semitones':nxt['midi_key']-n['midi_key'],
                    'gap_ticks_from_release':nxt['onset_tick']-n['release_tick'],
                    'onset_gap_ticks':nxt['onset_tick']-n['onset_tick'],
                    'in_core':nxt_rel in reading['core_intervals'],
                    'pitch_class_in_background':(nxt['midi_key']%12) in pcs}
            prefix = '' if row['encoded_metric_position'] is not None else 'unknown_encoded_grid_'
            if row['next_in_source_line'] is not None and row['next_in_source_line']['in_core']:
                row['observed_context_status'] = prefix + 'next_in_core_observed'
            elif row['next_in_source_line'] is None:
                row['observed_context_status'] = prefix + 'no_following_note_in_window'
            else:
                row['observed_context_status'] = prefix + 'next_not_in_core_observed'
        roles.append(row)
    scales = [{'name':name,'pitch_classes':sorted((root+s)%12 for s in SCALES[name]),'outside_note_ids':[r['note_id'] for r in roles if name not in r['compatible_scales_at_note']]}
              for name in reading['compatible_scales']]
    non_core = [r for r in roles if r['tension_classification'] is not None]
    tension_counts = dict(Counter(r['tension_status'] for r in non_core))
    context_counts = dict(Counter(r['observed_context_status'] for r in non_core))
    return {'reading':reading,'notes':roles,'scale_comparison':scales,
            'scales_covering_all_target_notes':[r['name'] for r in scales if not r['outside_note_ids']],
            'non_core_tension_counts':tension_counts,
            'observed_context_counts':context_counts,
            'encoded_metric_unknown_note_ids':[r['note_id'] for r in non_core if r['encoded_metric_position'] is None],
            'next_in_core_note_ids':[r['note_id'] for r in non_core if (r['observed_context_status'] or '').endswith('next_in_core_observed')],
            'no_following_note_note_ids':[r['note_id'] for r in non_core if (r['observed_context_status'] or '').endswith('no_following_note_in_window')],
            'available_tensions':[r['note_id'] for r in non_core if r['declared_extension_available']],
            'covered_not_available_note_ids':[r['note_id'] for r in non_core
                                              if r['collection_covered'] and not r['declared_extension_available']],
            'passing_candidate_note_ids':[r['note_id'] for r in non_core if r['local_candidate_role']=='passing'],
            'neighbor_candidate_note_ids':[r['note_id'] for r in non_core if r['local_candidate_role']=='neighbor'],
            'appoggiatura_candidate_note_ids':[r['note_id'] for r in non_core if r['local_candidate_role']=='appoggiatura'],
            'resolution_within_window_note_ids':[r['note_id'] for r in non_core if r['resolution_within_window']]}


def _reading_for_candidate(reading):
    if isinstance(reading, dict) and 'root_pc' not in reading and isinstance(reading.get('reading'), dict):
        reading = reading['reading']
    if not isinstance(reading, dict):
        raise ValueError('reading must be a declared reading mapping')
    if 'core_intervals' not in reading:
        if not {'quality', 'fifth_interval', 'root_present', 'compatible_scales'} <= set(reading):
            raise ValueError('reading must declare root_pc, quality, core_intervals and compatible_scales, or the shell fields needed to derive the core')
        shell = reading.get('shell_intervals') or QUALITIES[reading['quality']][0]
        core = sorted(set(shell) | {reading['fifth_interval']} | ({0} if reading['root_present'] else set()))
        reading = dict(reading, core_intervals=core)
    missing = {'root_pc', 'quality', 'core_intervals', 'compatible_scales'} - set(reading)
    if missing:
        raise ValueError(f'reading missing declared fields: {sorted(missing)}')
    return reading


def _background_keys_and_span(background):
    span = None
    while isinstance(background, dict) and 'keys' not in background and isinstance(background.get('background'), dict):
        background = background['background']
    if isinstance(background, dict):
        if 'keys' in background:
            keys, span = list(background['keys']), background.get('span_ticks')
        elif 'background_keys' in background:
            keys, span = list(background['background_keys']), background.get('span_ticks')
        else:
            raise ValueError('background mapping must declare keys (a stable frame) or background_keys')
    else:
        try:
            keys = list(background)
        except TypeError:
            raise ValueError('background must be a stable frame, a relation row, or an iterable of midi keys') from None
    if not keys or any(isinstance(k, bool) or not isinstance(k, int) for k in keys):
        raise ValueError('background must contain at least one integer midi key')
    return keys, span


def _candidate_detached_note(candidate, onset_tick, release_tick, candidate_id):
    defaulted = []
    if isinstance(candidate, bool):
        raise ValueError('candidate must be a note mapping or an integer midi key')
    if isinstance(candidate, int):
        note = {'id': candidate_id, 'midi_key': candidate,
                'onset_tick': onset_tick, 'release_tick': release_tick}
        if note['release_tick'] is None and note['onset_tick'] is not None:
            note['release_tick'] = note['onset_tick']
        defaulted = [field for field in ('id', 'onset_tick', 'release_tick') if note[field] is None or (field == 'release_tick' and release_tick is None and onset_tick is not None)]
        return note, defaulted
    if not isinstance(candidate, dict):
        raise ValueError('candidate must be a note mapping or an integer midi key')
    pitch = None
    for name in ('midi_key', 'key', 'pitch', 'midi'):
        if name in candidate:
            pitch = candidate[name]
            break
    if pitch is None or isinstance(pitch, bool) or not isinstance(pitch, int):
        raise ValueError('candidate note must declare an integer midi_key (or key/pitch)')
    note = dict(candidate)
    note['midi_key'] = pitch
    if note.get('id') is None:
        note['id'] = candidate_id if candidate_id is not None else note.get('note_id')
        if note['id'] is None:
            defaulted.append('id')
    if note.get('onset_tick') is None:
        note['onset_tick'] = next((note[name] for name in ('tick', 'onset') if note.get(name) is not None), onset_tick)
        if note['onset_tick'] is None:
            defaulted.append('onset_tick')
    if note.get('release_tick') is None:
        note['release_tick'] = next((note[name] for name in ('release', 'end_tick') if note.get(name) is not None), release_tick)
        if note['release_tick'] is None:
            note['release_tick'] = note['onset_tick']
            defaulted.append('release_tick')
    return note, defaulted


def _declared_metric_grid(metric_grid):
    if metric_grid is None:
        return None
    if isinstance(metric_grid, dict):
        if 'ticks_per_quarter' not in metric_grid:
            raise ValueError('declared metric grid mapping must declare ticks_per_quarter')
        return (metric_grid['ticks_per_quarter'],
                metric_grid.get('time_signature_events', metric_grid.get('signatures', [])))
    try:
        ticks_per_quarter, signatures = metric_grid
    except (TypeError, ValueError):
        raise ValueError('metric_grid must be a (ticks_per_quarter, signatures) pair or a mapping declaring them') from None
    return (ticks_per_quarter, signatures)


def evaluate_candidate_note(reading, background, candidate, metric_grid=None, source_line=None, *, onset_tick=None, release_tick=None, candidate_id=None):
    """Evaluate a proposed note against one declared reading, without observing it.

    The candidate is detached (copied) and described by ``_describe``
    itself, so its role -- core member / completes a missing core
    interval / modeled extension / outside the declared chord model --
    its compatible scales at the note, and, for non-core intervals, the
    separate collection-coverage vs declared-extension-availability
    classification are exactly those the same pitch, tick and
    background would receive if the note were observed in the source
    line. Nothing is written back: reading, background, candidate and
    source_line are left untouched, no line is generated and no scale
    is elected. The result is conditional on the single declared
    reading passed in; every concurrent reading of the same background
    remains evaluable by calling this function again with that reading.

    ``background`` may be a ``stable_background`` frame, a
    ``melodic_harmony`` relation row, or a plain iterable of midi keys.
    ``candidate`` may be a note mapping (``midi_key``/``key``, ``id``,
    ``onset_tick``, ``release_tick``) or a bare midi key, with
    ``onset_tick``/``release_tick``/``candidate_id`` supplying missing
    event fields; synthesized fields are listed in
    ``candidate_fields_defaulted``. A declared ``metric_grid`` -- a
    ``(ticks_per_quarter, signatures)`` pair or a mapping with
    ``ticks_per_quarter`` and ``time_signature_events``/``signatures``
    -- requires a declared candidate tick; its encoded position is
    carried in the row exactly as ``_describe`` reports it (for
    non-core targets, as there).

    Following-note context is reported only when the candidate id is
    found in the supplied ``source_line`` -- the note that would
    actually follow a substitution; otherwise it stays explicitly
    unknown for the candidate instead of being asserted absent. The
    caller declares that the background applies at the candidate tick:
    a supplied frame span is returned for that check but not enforced.
    The candidate is not observed, so its ``played_expressive_observation``
    stays unknown (no supplied bend index); nominal class versus the reading
    root and chordal role remain reported on their own axes.
    """
    reading_used = _reading_for_candidate(reading)
    keys, span = _background_keys_and_span(background)
    note, defaulted = _candidate_detached_note(candidate, onset_tick, release_tick, candidate_id)
    grid = _declared_metric_grid(metric_grid)
    if grid is not None and note['onset_tick'] is None:
        raise ValueError('a declared metric grid requires a declared candidate onset_tick')
    following_declared = source_line is not None and note['id'] in {n.get('id') for n in source_line}
    row = _describe(reading_used, keys, [note], grid, source_line)['notes'][0]
    if row['tension_classification'] is not None and not following_declared:
        prefix = '' if row['encoded_metric_position'] is not None else 'unknown_encoded_grid_'
        row['observed_context_status'] = prefix + 'unknown_candidate_following_note'
    return {'candidate_note': row, 'reading': reading_used, 'background_keys': keys,
            'background_span_ticks': span, 'observed_in_source': False,
            'following_note_context': ('from_supplied_source_line' if following_declared
                                       else 'not_declared_for_candidate'),
            'candidate_fields_defaulted': defaulted, 'scale_election': None}


def melodic_harmony(features, lines):
    notes = [n for n in features['notes'] if n['channel']!=9 and n['release_tick'] is not None
             and n['release_tick']>n['onset_tick']]
    if len(notes)>MAX_NOTES or len(notes)*len(lines)>MAX_PARTITION_WORK:
        return {'status':'blocked_budget','eligible_notes':len(notes),'source_lines':len(lines),'relations':[]}
    rows = []; counts = Counter(); covered_note_ids = set()
    bend_index = _played_bend_index(features)
    for line, melody in sorted(lines.items()):
        frames = list(stable_background(n for n in notes if _layer(n)!=line))
        starts = [f['span_ticks'][0] for f in frames]
        # Each target note is compared slice by slice against every stable
        # background frame it actually overlaps after a background-covered
        # attack.  A slice is one emitted line: span = note gate x frame
        # intersection, grouped by frame and intersection so every compared
        # note shares that exact span.  A note without background at its
        # attack is counted per note and produces no slice.
        groups = {}
        for n in melody:
            counts['target_notes'] += 1
            i = bisect_right(starts,n['onset_tick'])-1
            if i<0 or n['onset_tick']>=frames[i]['span_ticks'][1]:
                counts['no_background_at_attack'] += 1
                continue
            j = i
            while j < len(frames) and frames[j]['span_ticks'][0] < n['release_tick']:
                lo = max(n['onset_tick'], frames[j]['span_ticks'][0])
                hi = min(n['release_tick'], frames[j]['span_ticks'][1])
                if lo < hi:
                    if len({k%12 for k in frames[j]['keys']}) < 2:
                        counts['insufficient_background_classes'] += 1
                    else:
                        groups.setdefault((j,lo,hi), []).append(n)
                j += 1
        for (i,lo,hi), group in groups.items():
            frame = frames[i]
            readings = _readings(frame['keys'])
            if not readings:
                counts['no_declared_chord_reading'] += len(group)
                continue
            counts['covered_target_slices'] += len(group)
            covered_note_ids.update(n['id'] for n in group)
            counts['stable_background_windows'] += 1
            counts['multiple_readings_windows'] += len(readings)>1
            metric_grid = (features['ticks_per_quarter'], features.get('time_signature_events') or [])
            comparisons = [_describe(c,frame['keys'],group,metric_grid,source_line=melody,
                                     window_span_ticks=frame['span_ticks'],
                                     pitch_bend_index=bend_index) for c in readings]
            counts['reading_note_comparisons'] += len(readings)*len(group)
            counts['scale_hypotheses_without_full_coverage'] += sum(bool(s['outside_note_ids']) for c in comparisons for s in c['scale_comparison'])
            rows.append({'line':line,'span_ticks':[lo,hi], 'background_span_ticks':frame['span_ticks'],
                         'background':frame,
                         'target_note_ids':[n['id'] for n in group], 'comparisons':comparisons})
    counts['covered_target_notes'] = len(covered_note_ids)
    # Distinct-attack counting: the same note reappears across slices and
    # concurrent readings, so occurrences are not independent attacks. The
    # b3/b5/b7 label is versus each reading's root (not an established
    # tonic); a note may carry different labels under concurrent readings,
    # hence per-label distinct counts are not additive.
    blue_occurrences = 0; blue_attacks = set(); blue_by_label = defaultdict(set)
    status_by_note = {}
    for emitted in rows:
        for comparison in emitted['comparisons']:
            for note in comparison['notes']:
                status_by_note.setdefault(
                    note['note_id'], note['played_expressive_observation']['status'])
                label = note['nominal_class_vs_reading_root']['blue_class_label_vs_reading_root']
                if label:
                    blue_occurrences += 1
                    blue_attacks.add(note['note_id'])
                    blue_by_label[label].add(note['note_id'])
    counts['blue_class_vs_reading_root_occurrences'] = blue_occurrences
    counts['blue_class_vs_reading_root_distinct_attack_count'] = len(blue_attacks)
    counts['blue_class_vs_reading_root_distinct_counts_by_label'] = {
        k: len(v) for k, v in sorted(blue_by_label.items())}
    counts['played_expressive_status_distinct_note_counts'] = dict(Counter(status_by_note.values()))
    fields=('target_notes','no_background_at_attack','covered_target_slices','covered_target_notes',
            'insufficient_background_classes','no_declared_chord_reading','stable_background_windows',
            'multiple_readings_windows','reading_note_comparisons','scale_hypotheses_without_full_coverage',
            'blue_class_vs_reading_root_occurrences',
            'blue_class_vs_reading_root_distinct_attack_count',
            'blue_class_vs_reading_root_distinct_counts_by_label',
            'played_expressive_status_distinct_note_counts')
    return {'status':'observed','counts':{k:counts[k] for k in fields},'relations':rows,
            'blue_note_expressive_contract':(
                'nominal_class_vs_reading_root, chordal role/tension and '
                'played_expressive_observation are separate axes; absent pitch-bend '
                'trajectory evidence stays unknown and no blue-note intonation verdict '
                'is derived from nominal 12-TET pitch classes; blue-class occurrences '
                'repeat across slices/readings and are not independent attacks')}
