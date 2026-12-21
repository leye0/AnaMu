"""Diatonic mode compatibility under recurring observed bass support.

Do not infer a mode from a collection alone or reconstruct an unheard pedal.
A bass-free variant below evaluates the same collections on a declared
active-frame window without any recurring-bass condition; it likewise
elects no centre and does not reconstruct a pedal.
The bass-conditioned comparison also confronts each source line counted
over its frames with every candidate rotation: attacks and clipped ticks
by degree interval relative to the conditional bass pitch class, the
line's outside notes per candidate, and its first/last pitch. These are
per-line facts only; no line elects a centre or a melodic mode verdict.
"""
from collections import Counter
from .bass_support_relations import persistent_bass_support
from .cadential_relations import cadential_arrivals
from .cp_profiles import MODE_NAMES
from .tonal_context import SCALES, TONAL_SCALE_VARIANTS, diatonic_roles_for_scale
from .tonal_relations import collection, dominant_relation


def bass_support_groups(segments, notes, ppq):
    """Join only adjacent whole segment endpoints, across explicit short gaps."""
    group=[]
    previous_segment=None
    for si, segment in enumerate(segments):
        for support in persistent_bass_support(segment,notes):
            if group:
                last=group[-1]; gap=support['span_ticks'][0]-last['span_ticks'][1]
                adjacent=(previous_segment==si-1 and last['span_ticks'][1]==segments[si-1][-1]['span'][1]
                          and support['span_ticks'][0]==segment[0]['span'][0])
                if not (adjacent and 0<=gap<=ppq/4 and last['bass_midi_key']==support['bass_midi_key']
                        and last['source_partition']==support['source_partition']):
                    yield group;group=[]
            group.append(support);previous_segment=si
    if group:yield group


def _source_line_key(note):
    return (note.get('track'), note.get('channel'))


def _melody_confrontation_by_source_line(counted_by_line, notes, center,
                                         candidates, span_ticks,
                                         bass_partition):
    """Per-source-line melodic facts over the counted bass-support frames.

    ``counted_by_line`` maps a ``(track, channel)`` source line to
    ``{note_id: [clipped_ticks, attack_in_span]}`` accumulated over exactly
    the upper-sonority frames of ``compare_bass_modes``, so per-line sums
    reconcile with the global attack/tick counts by pitch class. Degrees
    are semitone intervals from the bass pitch class taken only as the
    conditional centre of the candidates. A line with no counted note in
    the span is an explicit abstention, never silence. Characteristic
    degrees are published as per-line outside-collection facts (for
    example the degree-9 notes a line holds against the aeolian rotation
    on the same conditional centre); no line elects a centre and no
    melodic mode verdict is issued.
    """
    universe = set(counted_by_line)
    for note in notes.values():
        if note.get('channel') == 9:
            continue
        universe.add(_source_line_key(note))
    bass_key = (bass_partition.get('track'), bass_partition.get('channel'))
    lines = []
    characteristic_facts = []
    try:
        ordered_keys = sorted(universe)
    except TypeError:
        ordered_keys = sorted(universe,
                              key=lambda k: (str(k[0]), str(k[1])))
    for key in ordered_keys:
        track, channel = key
        line_id = f'track:{track}:channel:{channel}'
        entries = counted_by_line.get(key, {})
        ordered = sorted(
            entries.items(),
            key=lambda item: (notes[item[0]]['onset_tick'],
                              notes[item[0]]['midi_key'], item[0]))
        details = []
        for uid, (clipped_ticks, attack_in_span) in ordered:
            n = notes[uid]
            pc = n['midi_key'] % 12
            details.append({
                'note_id': uid, 'midi_key': n['midi_key'], 'pitch_class': pc,
                'degree_interval': (pc - center) % 12,
                'onset_tick': n['onset_tick'], 'release_tick': n['release_tick'],
                'clipped_note_ticks': clipped_ticks,
                'attack_in_span': bool(attack_in_span)})
        if not details:
            lines.append({
                'source_line': {'track': track, 'channel': channel},
                'line_id': line_id, 'status': 'abstention',
                'abstention_reason': 'no_counted_note_over_bass_support_frames_in_span',
                'is_bass_source_partition': key == bass_key,
                'attack_count': 0, 'counted_note_count': 0,
                'first_pitch': None, 'last_pitch': None,
                'attack_counts_by_degree_interval': {},
                'note_ticks_by_degree_interval': {},
                'attack_counts_by_pitch_class': {},
                'note_ticks_by_pitch_class': {},
                'notes': [], 'candidate_confrontations': [],
                'elected_center_pc': None,
                'center_established_by_this_line': False,
                'melodic_mode_verdict': 'not_established'})
            continue
        line_pcs = {d['pitch_class'] for d in details}
        attack_details = [d for d in details if d['attack_in_span']]
        confrontations = []
        for candidate in candidates:
            collection_set = set(candidate['collection'])
            outside = [d for d in details
                       if d['pitch_class'] not in collection_set]
            outside_attacks = [d for d in outside if d['attack_in_span']]
            confrontations.append({
                'mode_rotation': candidate['mode_rotation'],
                'conditional_center_pc': center,
                'equivalent_ionian_center_pc':
                    candidate['equivalent_ionian_center_pc'],
                'collection': candidate['collection'],
                'observed_degree_intervals': sorted(
                    (pc - center) % 12 for pc in line_pcs & collection_set),
                'outside_pitch_classes': sorted(
                    {d['pitch_class'] for d in outside}),
                'outside_degree_intervals': sorted(
                    {d['degree_interval'] for d in outside}),
                'outside_attack_count': len(outside_attacks),
                'outside_note_ticks': sum(
                    d['clipped_note_ticks'] for d in outside),
                'outside_note_ids': [d['note_id'] for d in outside],
                'outside_notes': outside,
                'elected_center_pc': None,
                'center_established_by_this_line': False,
                'melodic_mode_verdict': 'not_established'})
            by_degree = {}
            for d in outside:
                by_degree.setdefault(d['degree_interval'], []).append(d)
            for degree_interval in sorted(by_degree):
                group = by_degree[degree_interval]
                characteristic_facts.append({
                    'source_line': {'track': track, 'channel': channel},
                    'line_id': line_id,
                    'mode_rotation': candidate['mode_rotation'],
                    'conditional_center_pc': center,
                    'degree_interval': degree_interval,
                    'pitch_class': (center + degree_interval) % 12,
                    'attack_count': sum(
                        1 for d in group if d['attack_in_span']),
                    'note_ticks': sum(
                        d['clipped_note_ticks'] for d in group),
                    'note_ids': [d['note_id'] for d in group],
                    'midi_keys': [d['midi_key'] for d in group],
                    'fact_scope': (
                        'outside_notes_of_this_line_against_candidate_'
                        'collection; no melodic_mode_verdict')})
        lines.append({
            'source_line': {'track': track, 'channel': channel},
            'line_id': line_id, 'status': 'observed',
            'abstention_reason': None,
            'is_bass_source_partition': key == bass_key,
            'attack_count': len(attack_details),
            'counted_note_count': len(details),
            'first_pitch': details[0], 'last_pitch': details[-1],
            'attack_counts_by_degree_interval': dict(sorted(Counter(
                d['degree_interval'] for d in attack_details).items())),
            'note_ticks_by_degree_interval': dict(sorted(Counter(
                {interval: sum(d['clipped_note_ticks'] for d in details
                               if d['degree_interval'] == interval)
                 for interval in {d['degree_interval'] for d in details}}
            ).items())),
            'attack_counts_by_pitch_class': dict(sorted(Counter(
                d['pitch_class'] for d in attack_details).items())),
            'note_ticks_by_pitch_class': dict(sorted(Counter(
                {pc: sum(d['clipped_note_ticks'] for d in details
                         if d['pitch_class'] == pc) for pc in line_pcs}
            ).items())),
            'notes': details,
            'candidate_confrontations': confrontations,
            'elected_center_pc': None,
            'center_established_by_this_line': False,
            'melodic_mode_verdict': 'not_established'})
    return {
        'relation': 'melodic_evidence_by_source_line_over_bass_conditioned_span',
        'span_ticks': list(span_ticks),
        'conditional_bass_center_pc': center,
        'basis': ('same upper-sonority frames and clipped ticks as the '
                  'global comparison; degree intervals are semitones from '
                  'the bass pitch class as conditional centre only'),
        'lines': lines,
        'line_count': len(lines),
        'observed_line_count': sum(
            1 for row in lines if row['status'] == 'observed'),
        'abstention_line_count': sum(
            1 for row in lines if row['status'] == 'abstention'),
        'characteristic_degree_facts': characteristic_facts,
        'elected_center_pc': None,
        'elected_mode_rotation': None,
        'center_established_by_any_line': False,
        'melodic_mode_verdict': 'not_established',
        'center_and_modal_function': 'not_established'}


def compare_bass_modes(group, notes, ppq):
    """Count unique events and clipped active-note time; do not double count frames."""
    first,last=group[0],group[-1];bass=first['bass_midi_key'];center=bass%12
    spans=[s['span_ticks'] for s in group]
    support_ticks=sum(b-a for a,b in spans)
    if support_ticks<4*ppq:return None
    duration=Counter(); ids=set(); attack_ids=set(); upper_pcs=set(); upper_events=set()
    counted_by_line={}
    for run in group:
        for row in run['upper_sonorities']:
            a,b=row['span_ticks']
            for uid in set(row['upper_note_ids'])|{row['bass_note_id']}:
                n=notes[uid]; ticks=min(b,n['release_tick'])-max(a,n['onset_tick'])
                if ticks<=0:continue
                pc=n['midi_key']%12
                duration[pc]+=ticks;ids.add(uid)
                slot=counted_by_line.setdefault(_source_line_key(n),{}).setdefault(uid,[0,False])
                slot[0]+=ticks
                if a<=n['onset_tick']<b:attack_ids.add(uid);slot[1]=True
                if uid!=row['bass_note_id']:upper_pcs.add(pc);upper_events.add(uid)
    observed=set(duration)
    if len(observed)<5:return None
    attack_counts=Counter(notes[i]['midi_key']%12 for i in attack_ids)
    template=SCALES['major']; candidates=[]
    for mode,offset in zip(MODE_NAMES,template):
        major_base=(center-offset)%12
        pcs=collection(major_base,template);outside=observed-pcs
        candidates.append({'mode_rotation':mode,'bass_center_pc':center,
                           'equivalent_ionian_center_pc':major_base,'collection':sorted(pcs),
                           'observed_degree_intervals':sorted((p-center)%12 for p in observed&pcs),
                           'missing_pitch_classes':sorted(pcs-observed),
                           'complete_collection_observed':observed==pcs,
                           'outside_pitch_classes':sorted(outside),
                           'outside_attack_count':sum(attack_counts[p] for p in outside),
                           'outside_note_ticks':sum(duration[p] for p in outside),
                           'outside_note_ids':sorted(i for i in ids if notes[i]['midi_key']%12 in outside),
                           'equivalent_mode_centers':[{'mode_rotation':n,'center_pc':(major_base+d)%12} for n,d in zip(MODE_NAMES,template)]})
    best_attacks=min(c['outside_attack_count'] for c in candidates)
    best_ticks=min(c['outside_note_ticks'] for c in candidates)
    for c in candidates:
        c['best_by_both_observation_counts']=(c['outside_attack_count']==best_attacks and c['outside_note_ticks']==best_ticks)
    exact=[c['mode_rotation'] for c in candidates if not c['outside_pitch_classes']]
    complete=[c['mode_rotation'] for c in candidates if c['complete_collection_observed']]
    melody=_melody_confrontation_by_source_line(
        counted_by_line,notes,center,candidates,
        [spans[0][0],spans[-1][1]],first['source_partition'])
    return {'relation':'modal_collection_over_recurring_bass_candidate','span_ticks':[spans[0][0],spans[-1][1]],
            'bass_midi_key':bass,'bass_center_pc':center,'source_partition':first['source_partition'],
            'bass_support_ticks':support_ticks,'support_spans_ticks':spans,
            'key_up_gaps_ticks':[b[0]-a[1] for a,b in zip(spans,spans[1:])],
            'bass_events':[e for s in group for e in s['bass_events']],
            'upper_pitch_classes':sorted(upper_pcs),'observed_pitch_classes':sorted(observed),
            'attack_counts_by_pc':dict(sorted(attack_counts.items())), 'note_ticks_by_pc':dict(sorted(duration.items())),
            'upper_note_ids':sorted(upper_events),'candidates':candidates,
            'melody_confrontation_by_source_line':melody,
            'exact_compatible_modes_at_bass':exact,'complete_observed_modes_at_bass':complete,
            'center_and_modal_function':'not_established'}


def modal_bass_context(segments, notes, ppq):
    if ppq<=0:raise ValueError('Positive PPQ required')
    for group in bass_support_groups(segments,notes,ppq):
        result=compare_bass_modes(group,notes,ppq)
        if result:yield result


def bass_free_modal_window(frames, notes, ppq, segment_gap_ticks=(),
                           window_source='declared_active_frames'):
    """Seven diatonic rotations on a declared window, with no bass condition.

    The window is declared only by its active/stable frames (``span`` +
    ``ids`` per frame, as built by ``pitched_segments``). No recurring or
    persistent bass, lowest pitch, source partition or pedal is required,
    assumed or reconstructed: every active pitch class in the window,
    lowest included, is evidence on the same footing. Unique attacks and
    clipped active-note ticks follow ``compare_bass_modes`` exactly. At
    least five distinct pitch classes are required (inherited threshold);
    fewer yields an explicit abstention with the observed evidence, never
    a centre. Equivalent centres of the same collection are listed for
    every rotation; none is elected, and
    ``center_and_modal_function`` stays ``not_established``.
    """
    if ppq<=0:raise ValueError('Positive PPQ required')
    frames=list(frames)
    duration=Counter(); ids=set(); attack_ids=set()
    for frame in frames:
        a,b=frame['span']
        for uid in set(frame['ids']):
            n=notes[uid]
            release=n['release_tick'] if n['release_tick'] is not None else b
            ticks=min(b,release)-max(a,n['onset_tick'])
            if ticks<=0:continue
            duration[n['midi_key']%12]+=ticks;ids.add(uid)
            if a<=n['onset_tick']<b:attack_ids.add(uid)
    observed=set(duration)
    attack_counts=Counter(notes[i]['midi_key']%12 for i in attack_ids)
    template=SCALES['major']
    evaluations=[]
    for major_base in range(12):
        pcs=collection(major_base,template);outside=observed-pcs;missing=pcs-observed
        equivalent=[{'mode_rotation':name,'center_pc':(major_base+d)%12}
                    for name,d in zip(MODE_NAMES,template)]
        rotations=[]
        for mode,offset in zip(MODE_NAMES,template):
            center=(major_base+offset)%12
            rotations.append({'mode_rotation':mode,'center_pc':center,
                              'equivalent_ionian_center_pc':major_base,
                              'collection':sorted(pcs),
                              'observed_degree_intervals':sorted((p-center)%12 for p in observed&pcs),
                              'missing_pitch_classes':sorted(missing),
                              'complete_collection_observed':observed==pcs,
                              'exact_compatible':not outside,
                              'outside_pitch_classes':sorted(outside),
                              'outside_attack_count':sum(attack_counts[p] for p in outside),
                              'outside_note_ticks':sum(duration[p] for p in outside),
                              'outside_note_ids':sorted(i for i in ids if notes[i]['midi_key']%12 in outside),
                              'equivalent_mode_centers':equivalent,
                              'center_established':False})
        evaluations.append({'equivalent_ionian_center_pc':major_base,
                            'collection':sorted(pcs),
                            'missing_pitch_classes':sorted(missing),
                            'complete_collection_observed':observed==pcs,
                            'exact_compatible':not outside,
                            'outside_pitch_classes':sorted(outside),
                            'outside_attack_count':sum(attack_counts[p] for p in outside),
                            'outside_note_ticks':sum(duration[p] for p in outside),
                            'equivalent_mode_centers':equivalent,
                            'rotations':rotations})
    if evaluations:
        best_attacks=min(e['outside_attack_count'] for e in evaluations)
        best_ticks=min(e['outside_note_ticks'] for e in evaluations)
        for evaluation in evaluations:
            evaluation['best_by_both_observation_counts']=(
                evaluation['outside_attack_count']==best_attacks
                and evaluation['outside_note_ticks']==best_ticks)
    abstained=len(observed)<5
    retained=[];selection_basis=None
    if not abstained:
        exact=[e for e in evaluations if e['exact_compatible']]
        if exact:
            retained=exact
            selection_basis='exact_compatible_collections_retained_without_election'
        else:
            both=[e for e in evaluations if e['best_by_both_observation_counts']]
            if both:
                retained=both
                selection_basis='collections_minimal_by_both_outside_attacks_and_ticks_retained_without_election'
            else:
                lowest=min((e['outside_attack_count'],e['outside_note_ticks']) for e in evaluations)
                retained=[e for e in evaluations
                          if (e['outside_attack_count'],e['outside_note_ticks'])==lowest]
                selection_basis='collections_lexicographically_minimal_outside_attacks_then_ticks_retained_without_election'
    candidates=[dict(rotation,retained_collection_ionian_center_pc=evaluation['equivalent_ionian_center_pc'],
                       collection_selection_basis=selection_basis)
                for evaluation in retained for rotation in evaluation['rotations']]
    span_ticks=([min(f['span'][0] for f in frames),max(f['span'][1] for f in frames)]
                if frames else None)
    return {'relation':'diatonic_mode_compatibility_without_recurring_bass_candidate',
            'status':('abstention' if abstained else 'candidates'),
            'abstention_reason':('fewer_than_five_distinct_pitch_classes' if abstained else None),
            'minimum_distinct_pitch_classes':5,
            'distinct_pitch_class_count':len(observed),
            'span_ticks':span_ticks,
            'window_source':window_source,
            'frame_count':len(frames),
            'frame_spans_ticks':[list(f['span']) for f in frames],
            'segment_gap_ticks':[int(g) for g in segment_gap_ticks],
            'active_frame_ticks':sum(f['span'][1]-f['span'][0] for f in frames),
            'bass_condition':'none_no_recurring_bass_required_or_assumed',
            'bass_condition_required':False,
            'observed_pitch_classes':sorted(observed),
            'attack_count':len(attack_ids),
            'attack_counts_by_pc':dict(sorted(attack_counts.items())),
            'note_ticks_by_pc':dict(sorted(duration.items())),
            'note_ids':sorted(ids),
            'collection_evaluations':evaluations,
            'retained_collection_ionian_center_pcs':[e['equivalent_ionian_center_pc'] for e in retained],
            'collection_selection_basis':selection_basis,
            'equivalent_centers_by_retained_collection':[
                {'equivalent_ionian_center_pc':e['equivalent_ionian_center_pc'],
                 'collection':e['collection'],
                 'equivalent_mode_centers':e['equivalent_mode_centers']} for e in retained],
            'candidates':candidates,
            'candidate_rotation_count':len(candidates),
            'exact_compatible_collections':[e['equivalent_ionian_center_pc'] for e in evaluations if e['exact_compatible']],
            'complete_observed_collections':[e['equivalent_ionian_center_pc'] for e in evaluations if e['complete_collection_observed']],
            'elected_center_pc':None,
            'elected_mode_rotation':None,
            'center_and_modal_function':'not_established'}


def bass_free_modal_windows(segments, notes, ppq):
    """Yield bass-free windows joining adjacent segments over short gaps only.

    Adjacent pitched segments join only when the silence between them is at
    most a quarter of a quarter note (the tolerance inherited from
    ``bass_support_groups``); the gap stays explicit and no acoustic
    sustain through it is claimed. A joined window is yielded only once it
    reaches four quarter notes of active frames, the inherited support
    bound; shorter windows are not findings at all. Within a yielded
    window, fewer than five distinct pitch classes yield the motivated
    abstention of ``bass_free_modal_window`` rather than silence.
    """
    if ppq<=0:raise ValueError('Positive PPQ required')
    window=[];gaps=[];last_end=None
    def finish():
        result=bass_free_modal_window(
            window,notes,ppq,segment_gap_ticks=gaps,
            window_source='joined_adjacent_pitched_segments_short_explicit_gaps_only')
        if result['active_frame_ticks']>=4*ppq:
            return result
    for segment in segments:
        if not segment:continue
        start=segment[0]['span'][0];end=segment[-1]['span'][1]
        if window and start-last_end>ppq/4:
            result=finish()
            if result:yield result
            window=[];gaps=[]
        elif window:
            gaps.append(start-last_end)
        window.extend(segment);last_end=end
    if window:
        result=finish()
        if result:yield result


def _overlaps(a,b):
    return a[0]<b[1] and b[0]<a[1]


_MAJOR_LIKE_ROTATIONS={'ionian','lydian','mixolydian'}


def _variant_explanations(keys, center):
    """Exact roles under the harmonic/melodic variants of the same centre."""
    return [{'variant_mode':name,
             'roles':diatonic_roles_for_scale(keys,center,TONAL_SCALE_VARIANTS[name])}
            for name in ('harmonic_minor','melodic_minor')
            if diatonic_roles_for_scale(keys,center,TONAL_SCALE_VARIANTS[name])]


def _frame_borrowing_candidates_for(modal_result, frames):
    """Parallel-exchange exact chords foreign to one conditioned rotation.

    Reuses `modal_bass_context` candidates and the historical exact
    `diatonic_roles_for_scale`: for each conditioned rotation (exact
    above all; otherwise the best-by-both-counts rotations), a frame
    inside the span whose pitch classes are not all in that rotation's
    collection and which is an exact triad/seventh of the parallel
    exchange at the bass centre (natural minor when the rotation is
    major-like, major when it is minor-like) is a colour candidate. A
    frame also exact under a harmonic/melodic variant of the same
    centre is explained by that variant and is never a borrowing
    candidate. No centre or function is elected; the label stays a
    candidate and installation/modulation stay not established.
    """
    center=modal_result['bass_center_pc']
    span=modal_result['span_ticks']
    conditioned=[c for c in modal_result['candidates']
                 if c['mode_rotation'] in modal_result['exact_compatible_modes_at_bass']]
    selection='exact_compatible_rotations_at_bass'
    if not conditioned:
        conditioned=[c for c in modal_result['candidates']
                     if c['best_by_both_observation_counts']]
        selection='best_by_both_observation_counts_rotations_at_bass'
    if not conditioned:
        return [],selection,conditioned
    in_span=[(si,fi,frame) for si,segment in enumerate(frames)
             for fi,frame in enumerate(segment)
             if _overlaps(frame['span'],span)]
    candidates=[]
    for cond in conditioned:
        rotation=cond['mode_rotation']
        if rotation in _MAJOR_LIKE_ROTATIONS:
            source_mode='natural_minor';intervals=TONAL_SCALE_VARIANTS['natural_minor']
        else:
            source_mode='major';intervals=SCALES['major']
        conditioned_collection=set(cond['collection'])
        for si,fi,frame in in_span:
            pcs={k%12 for k in frame['keys']}
            if pcs<=conditioned_collection:
                continue
            roles=diatonic_roles_for_scale(frame['keys'],center,intervals)
            if not roles:
                continue
            variants=_variant_explanations(frame['keys'],center)
            if variants:
                continue
            candidates.append({'relation':'modal_parallel_exchange_colour_candidate',
                               'segment_index':si,'frame_index':fi,
                               'frame_span_ticks':list(frame['span']),
                               'pitch_classes':sorted(pcs),
                               'note_ids':sorted(set(frame['ids'])),
                               'conditioned_rotation':rotation,
                               'conditioned_center_pc':center,
                               'conditioned_collection':sorted(conditioned_collection),
                               'conditioned_ionian_center_pc':cond['equivalent_ionian_center_pc'],
                               'source_scale':source_mode,'source_center_pc':center,
                               'source_roles':roles,
                               'outside_conditioned_pitch_classes':sorted(pcs-conditioned_collection),
                               'variant_explanation':None,
                               'function':'not_established_colours_candidate_only',
                               'modulation':'not_established',
                               'center_established':False})
    candidates.sort(key=lambda r:(r['frame_span_ticks'][0],r['frame_span_ticks'][1],
                                  r['conditioned_rotation']))
    return candidates,selection,conditioned


def modal_borrowing_candidates(segments, notes, ppq):
    """Yield, per recurring-bass span, parallel-exchange colour candidates.

    Each yielded row joins the same `modal_bass_context` span (bass-
    conditioned rotations, exact or best) to the exact chords of the
    parallel exchange at that bass centre that are foreign to the
    conditioned collection, localised frame by frame by span and note
    identities. A chord explained by a harmonic/melodic variant of the
    same centre is excluded. Cadential presence is not decided here:
    the row carries the span and candidates only; any cadential
    support is read off the separate
    `cadence_and_modal_readings_over_same_bass_support` confrontation.
    Status stays candidate colour: no centre is installed, no function
    or modulation is affirmed.
    """
    if ppq<=0:raise ValueError('Positive PPQ required')
    frames_by_segment=[list(seg) for seg in segments]
    for modal in modal_bass_context(frames_by_segment,notes,ppq):
        candidates,selection,conditioned=_frame_borrowing_candidates_for(modal,frames_by_segment)
        yield {'relation':'modal_bass_parallel_exchange_borrowing_candidates',
               'span_ticks':modal['span_ticks'],
               'bass_midi_key':modal['bass_midi_key'],
               'bass_center_pc':modal['bass_center_pc'],
               'source_partition':modal['source_partition'],
               'support_spans_ticks':modal['support_spans_ticks'],
               'observed_pitch_classes':modal['observed_pitch_classes'],
               'exact_compatible_modes_at_bass':modal['exact_compatible_modes_at_bass'],
               'complete_observed_modes_at_bass':modal['complete_observed_modes_at_bass'],
               'conditioned_rotations':[{'mode_rotation':c['mode_rotation'],
                                         'equivalent_ionian_center_pc':c['equivalent_ionian_center_pc'],
                                         'collection':c['collection']}
                                        for c in conditioned],
               'conditioning':selection,
               'borrowing_candidates':candidates,
               'borrowing_candidate_count':len(candidates),
               'center_and_modal_function':'not_established',
               'modulation':'not_established'}


def _adjacent_after(span, frame_span):
    """True when a frame-span starts exactly at a span end (arrival by the next sonority)."""
    return frame_span[0]==span[1]


def _cadential_reading(arrival, frames):
    return {'relation':arrival['relation'],'anchor_index':arrival['anchor_index'],
            'arrival_index':arrival['arrival_index'],
            'anchor_span_ticks':frames[arrival['anchor_index']]['span'],
            'arrival_span_ticks':frames[arrival['arrival_index']]['span'],
            'evidence_indices':arrival['evidence_indices'],
            'evidence_spans_ticks':[frames[k]['span'] for k in arrival['evidence_indices']],
            'dominant_root_pc':arrival['dominant_root_pc'],
            'candidate_tonic_pc':arrival['candidate_tonic_pc'],
            'dominant_quality':arrival['dominant_quality'],
            'tonic_modes':arrival['tonic_modes'],
            'dominant_root_position':arrival['dominant_root_position'],
            'arrival_tonic_in_bass':arrival['arrival_tonic_in_bass'],
            'arrival_tonic_in_highest_key':arrival['arrival_tonic_in_highest_key'],
            'highest_key_motion_semitones':arrival['highest_key_motion_semitones'],
            'lowest_key_motion_semitones':arrival['lowest_key_motion_semitones'],
            'phrase_closure':arrival['phrase_closure']}


def _dominant_edge_reading(edge, before, after):
    """Project one dominant_relation edge onto the frame spans it proves.

    Kept distinct from a strict cadential_arrivals shape: a triadic arrival
    accepted here on tendency evidence alone is not a cadence shape.
    """
    return {'dominant_root_pc':edge['dominant_root_pc'],'quality':edge['quality'],
            'expected_target_pc':edge['expected_target_pc'],
            'arrival_modes':edge['arrival_modes'],
            'major_key_deceptive_compatible':edge['major_key_deceptive_compatible'],
            'anchor_span_ticks':before['span'],'arrival_span_ticks':after['span'],
            'anchor_note_ids':before['ids'],'arrival_note_ids':after['ids'],
            'tendency_motion':edge['tendency_motion']}


def confront_bass_cadence(segments, notes, ppq):
    """Join, on the same recurring-bass span, modal rotations and cadential candidates.

    Reuses `modal_bass_context` for the bass-conditioned rotations and
    `cadential_arrivals` (strict shapes, unchanged) plus the adjacent-edge
    `dominant_relation` for cadential evidence. The join is temporal overlap
    (with the single immediately-following arrival frame at the span end) and
    shared note identities. Neither reading refutes the other: absence of a
    cadential candidate does not defeat modal compatibility, and a cadential
    candidate does not make the bass an established modal centre. No rule
    opposes modal and cadential readings, and interior supports are not
    extended to. Centre and function/phrase closure stay not established.
    The per-source-line melody confrontation of the same modal span is
    carried through unchanged; it likewise elects no centre.
    """
    if ppq<=0:raise ValueError('Positive PPQ required')
    frames_by_segment=[]
    for seg in segments:
        frames_by_segment.append(list(seg))
    # Strict cadential shapes per segment, with their note identities.
    strict_by_segment=[]
    for seg in frames_by_segment:
        rows=[]
        for arrival in cadential_arrivals(seg):
            rows.append((arrival,
                         set(seg[arrival['anchor_index']]['ids']),
                         set(seg[arrival['arrival_index']]['ids'])))
        strict_by_segment.append(rows)
    # Adjacent dominant edges per segment (the looser, tendency-based route).
    edges_by_segment=[]
    for seg in frames_by_segment:
        rows=[]
        for i in range(len(seg)-1):
            for edge in dominant_relation(seg[i],seg[i+1]):
                rows.append((i,edge))
        edges_by_segment.append(rows)
    for modal in modal_bass_context(frames_by_segment,notes,ppq):
        span=modal['span_ticks']
        borrowings,_selection,_conditioned=_frame_borrowing_candidates_for(modal,frames_by_segment)
        modal_ids=set(modal['upper_note_ids'])|{e['note_id'] for e in modal['bass_events']}
        strict=[];loose=[]
        for si,seg in enumerate(frames_by_segment):
            if not seg:continue
            seg_span=[seg[0]['span'][0],seg[-1]['span'][1]]
            if not _overlaps(span,seg_span):continue
            for arrival,anchor_ids,arrival_ids in strict_by_segment[si]:
                arr=_cadential_reading(arrival,seg)
                cand_span=[arr['anchor_span_ticks'][0],arr['arrival_span_ticks'][1]]
                in_span=_overlaps(cand_span,span)
                at_end=(_adjacent_after(span,arr['arrival_span_ticks'])
                        and _overlaps(arr['anchor_span_ticks'],span))
                if not (in_span or at_end):continue
                common=sorted((anchor_ids|arrival_ids)&modal_ids)
                strict.append({**arr,'segment_index':si,
                               'position_relative_to_span':('at_span_end' if at_end else 'overlapping_span'),
                               'common_note_ids_with_modal_span':common,
                               'common_note_count':len(common)})
            for i,edge in edges_by_segment[si]:
                before,after=seg[i],seg[i+1]
                reading=_dominant_edge_reading(edge,before,after)
                cand_span=[before['span'][0],after['span'][1]]
                in_span=_overlaps(cand_span,span)
                at_end=(_adjacent_after(span,after['span'])
                        and _overlaps(before['span'],span))
                if not (in_span or at_end):continue
                anchor_ids=set(before['ids']);arrival_ids=set(after['ids'])
                common=sorted((anchor_ids|arrival_ids)&modal_ids)
                loose.append({**reading,'segment_index':si,'edge_index':i,
                              'position_relative_to_span':('at_span_end' if at_end else 'overlapping_span'),
                              'common_note_ids_with_modal_span':common,
                              'common_note_count':len(common)})
        # Cadential support of each borrowing candidate, read only off this
        # confrontation: an overlapping-span strict shape or dominant edge
        # sharing a note identity with the candidate frame's notes. An
        # at_span_end arrival starts after the span and never supports it.
        for cand in borrowings:
            cand_ids=set(cand['note_ids']); kinds=[]
            for s in strict:
                if s['position_relative_to_span']!='overlapping_span':
                    continue
                seg=frames_by_segment[s['segment_index']]
                ids=set(seg[s['anchor_index']]['ids'])|set(seg[s['arrival_index']]['ids'])
                if ids & cand_ids:
                    kinds.append('strict_cadential_candidate_overlapping_span')
            for e in loose:
                if e['position_relative_to_span']!='overlapping_span':
                    continue
                seg=frames_by_segment[e['segment_index']]
                ids=set(seg[e['edge_index']]['ids'])|set(seg[e['edge_index']+1]['ids'])
                if ids & cand_ids:
                    kinds.append('dominant_edge_candidate_overlapping_span')
            cand['cadential_support_in_span']=bool(kinds)
            cand['cadential_support_kinds']=sorted(set(kinds))
            cand['colour_label']=('borrowing_candidate_with_cadential_support_in_span'
                                  if kinds else 'borrowing_colour_candidate_without_cadential_support')
        strict.sort(key=lambda r:(r['anchor_span_ticks'][0],r['arrival_span_ticks'][0],r['candidate_tonic_pc']))
        loose.sort(key=lambda r:(r['anchor_span_ticks'][0],r['arrival_span_ticks'][0],r['expected_target_pc']))
        yield {'relation':'cadential_and_modal_readings_over_same_bass_support',
               'span_ticks':span,'bass_midi_key':modal['bass_midi_key'],
               'bass_center_pc':modal['bass_center_pc'],
               'source_partition':modal['source_partition'],
               'support_spans_ticks':modal['support_spans_ticks'],
               'bass_events':modal['bass_events'],
               'observed_pitch_classes':modal['observed_pitch_classes'],
               'upper_pitch_classes':modal['upper_pitch_classes'],
               'upper_note_ids':modal['upper_note_ids'],
               'modal_candidates':modal['candidates'],
               'melody_confrontation_by_source_line':modal['melody_confrontation_by_source_line'],
               'exact_compatible_modes_at_bass':modal['exact_compatible_modes_at_bass'],
               'complete_observed_modes_at_bass':modal['complete_observed_modes_at_bass'],
                'cadential_candidates':strict,
                'dominant_edge_candidates':loose,
                'borrowing_candidates':borrowings,
                'borrowing_candidate_count':len(borrowings),
                'cadential_candidate_count':len(strict),
               'dominant_edge_candidate_count':len(loose),
               'readings_independent':'concurrent_readings_neither_refutes_the_other',
               'center_and_modal_function':'not_established',
               'phrase_closure':'not_established'}
