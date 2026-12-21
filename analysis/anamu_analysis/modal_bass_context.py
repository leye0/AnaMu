"""Diatonic mode compatibility under recurring observed bass support.

Do not infer a mode from a collection alone or reconstruct an unheard pedal.
A bass-free variant below evaluates the same collections on a declared
active-frame window without any recurring-bass condition; it likewise
elects no centre and does not reconstruct a pedal.
"""
from collections import Counter
from .bass_support_relations import persistent_bass_support
from .cadential_relations import cadential_arrivals
from .cp_profiles import MODE_NAMES
from .tonal_context import SCALES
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


def compare_bass_modes(group, notes, ppq):
    """Count unique events and clipped active-note time; do not double count frames."""
    first,last=group[0],group[-1];bass=first['bass_midi_key'];center=bass%12
    spans=[s['span_ticks'] for s in group]
    support_ticks=sum(b-a for a,b in spans)
    if support_ticks<4*ppq:return None
    duration=Counter(); ids=set(); attack_ids=set(); upper_pcs=set(); upper_events=set()
    for run in group:
        for row in run['upper_sonorities']:
            a,b=row['span_ticks']
            for uid in set(row['upper_note_ids'])|{row['bass_note_id']}:
                n=notes[uid]; ticks=min(b,n['release_tick'])-max(a,n['onset_tick'])
                if ticks<=0:continue
                pc=n['midi_key']%12
                duration[pc]+=ticks;ids.add(uid)
                if a<=n['onset_tick']<b:attack_ids.add(uid)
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
    return {'relation':'modal_collection_over_recurring_bass_candidate','span_ticks':[spans[0][0],spans[-1][1]],
            'bass_midi_key':bass,'bass_center_pc':center,'source_partition':first['source_partition'],
            'bass_support_ticks':support_ticks,'support_spans_ticks':spans,
            'key_up_gaps_ticks':[b[0]-a[1] for a,b in zip(spans,spans[1:])],
            'bass_events':[e for s in group for e in s['bass_events']],
            'upper_pitch_classes':sorted(upper_pcs),'observed_pitch_classes':sorted(observed),
            'attack_counts_by_pc':dict(sorted(attack_counts.items())), 'note_ticks_by_pc':dict(sorted(duration.items())),
            'upper_note_ids':sorted(upper_events),'candidates':candidates,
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
               'exact_compatible_modes_at_bass':modal['exact_compatible_modes_at_bass'],
               'complete_observed_modes_at_bass':modal['complete_observed_modes_at_bass'],
               'cadential_candidates':strict,
               'dominant_edge_candidates':loose,
               'cadential_candidate_count':len(strict),
               'dominant_edge_candidate_count':len(loose),
               'readings_independent':'concurrent_readings_neither_refutes_the_other',
               'center_and_modal_function':'not_established',
               'phrase_closure':'not_established'}
