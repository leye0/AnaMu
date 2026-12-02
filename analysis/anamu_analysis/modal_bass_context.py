"""Diatonic mode compatibility under recurring observed bass support.

Do not infer a mode from a collection alone or reconstruct an unheard pedal.
"""
from collections import Counter
from .bass_support_relations import persistent_bass_support
from .cp_profiles import MODE_NAMES
from .tonal_context import SCALES
from .tonal_relations import collection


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
