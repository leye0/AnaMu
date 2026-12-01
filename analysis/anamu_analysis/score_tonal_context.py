"""Literal written sonorities and arrival evidence in an imitative context."""
from collections import defaultdict
from .cadential_relations import cadential_arrivals
from .tonal_relations import dominant_relation


def written_frames(spines):
    """Sweep notated intervals; chord pitches are not assigned separate voices."""
    starts, ends = defaultdict(list), defaultdict(list)
    for line,events in spines.items():
        for event in events:
            starts[event['onset_tick']].append((line,event))
            ends[event['release_tick']].append(event['id'])
    dates = sorted(starts.keys() | ends.keys())
    active = {}
    frames = []
    for tick,stop in zip(dates,dates[1:]):
        for uid in ends[tick]:
            active.pop(uid,None)
        for line,event in starts[tick]:
            active[event['id']] = (line,event)
        if not active:
            continue
        keys = []
        lines = {}
        monophonic = True
        for line,n in active.values():
            if n['kind']=='note':
                keys.append(n['midi_key'])
                if line in lines:
                    monophonic = False
                lines[line] = n['midi_key']
            else:
                keys.extend(n['midi_keys'])
                monophonic = False
        frames.append({'span':[tick,stop],'keys':sorted(keys),'ids':sorted(active),
                       'lines':lines if monophonic else None})
    return frames


def score_arrival_context(spines, entries):
    """Relate cadence-compatible sonorities to full entries and their endings.

    Every existing cadence candidate is kept. No minimum duration or metrical
    ranking turns a local arrival into a modulation or phrase boundary.
    """
    frames = written_frames(spines)
    if not frames:
        return None
    complete = [(i,e) for i,e in enumerate(entries) if e['complete']]
    arrivals = []
    for rel in cadential_arrivals(frames):
        before,after = frames[rel['anchor_index']],frames[rel['arrival_index']]
        tick = after['span'][0]
        context = {'complete_entries_in_progress':[i for i,e in complete if e['start_tick']<=tick<e['best']['span_ticks'][1]],
                   'complete_entries_ending_here':[i for i,e in complete if e['best']['span_ticks'][1]==tick],
                   'last_complete_entry_end_at_or_before_tick':max((e['best']['span_ticks'][1] for _,e in complete if e['best']['span_ticks'][1]<=tick),default=None),
                   'next_complete_entry_start_after_tick':min((e['start_tick'] for _,e in complete if e['start_tick']>tick),default=None)}
        tendencies = [r for r in dominant_relation(before,after) if r['expected_target_pc']==rel['candidate_tonic_pc']]
        arrivals.append({'arrival_tick':tick,'relation':rel,'anchor':before,'arrival':after,
                         'entry_context':context,'tonal_edge_evidence':tendencies})
    final = frames[-1]
    return {'relation':'written_arrivals_in_entry_context','span_ticks':[frames[0]['span'][0],final['span'][1]],
            'frame_count':len(frames),'arrivals':arrivals,'final_written_sonority':final,
            'global_tonality_and_modulation':'not_established'}
