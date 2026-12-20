"""Pairwise contrapuntal trajectories, independent of harmonic function.

Chromatic pair-relative convention; no historical or metric verdict.
"""
from collections import defaultdict
from itertools import combinations
from .contrapuntal_relations import BASS_CONSONANT
from .voice_leading import step


def pair_runs(frames):
    """Collapse changes in unrelated voices, never bridge missing pair evidence."""
    active = {}
    for i, frame in enumerate(frames):
        lines, ids = frame.get('lines'), frame.get('line_note_ids')
        current = {}
        if lines and ids:
            for pair in combinations(sorted(lines.keys() & ids.keys()), 2):
                pitches = tuple(lines[p] for p in pair)
                event_ids = tuple(ids[p] for p in pair)
                row = {'span_ticks': list(frame['span']), 'frame_indices': [i],
                       'pitches': pitches, 'note_ids': event_ids}
                run = active.get(pair)
                if run and run[-1]['span_ticks'][1] == frame['span'][0]:
                    last = run[-1]
                    if last['note_ids'] == event_ids and last['pitches'] == pitches:
                        last['span_ticks'][1] = frame['span'][1]
                        last['frame_indices'].append(i)
                    else:
                        run.append(row)
                else:
                    run = [row]
                current[pair] = run
        for pair, run in active.items():
            if current.get(pair) is not run:
                yield pair, run
        active = current
    yield from active.items()


def _interval(row):
    return abs(row['pitches'][1] - row['pitches'][0])


def _consonant(row):
    return _interval(row) % 12 in BASS_CONSONANT


def _moves(a, b):
    return [y-x for x, y in zip(a['pitches'], b['pitches'])]


def clausula_geometry(a, b):
    """Contrary stepwise third-to-unison or sixth-to-octave geometry.

    Octave-compounded thirds/sixths are admitted, but not crossed arrivals.
    The conventional cantizans/tenorizans assignment is a candidate only.
    """
    moves = _moves(a, b)
    old = a['pitches'][1] - a['pitches'][0]
    new = b['pitches'][1] - b['pitches'][0]
    if (not all(step(d) for d in moves) or moves[0]*moves[1] >= 0
            or old*new < 0 or abs(new) % 12 != 0):
        return None
    delta = abs(new)-abs(old)
    if not ((abs(old)%12 in (3,4) and delta < 0) or
            (abs(old)%12 in (8,9) and delta > 0)):
        return None
    ascending = 0 if moves[0] > 0 else 1
    return {'arrival_pitch_class': b['pitches'][0]%12,
            'registered_intervals': [abs(old), abs(new)], 'moves_semitones': moves,
            'ascending_line_index': ascending, 'descending_line_index': 1-ascending,
            'semitone_up_whole_tone_down': moves[ascending] == 1 and moves[1-ascending] == -2}


def suspension_geometry(a, b, c):
    """Prepared held patient, changing agent and subsequent stepwise resolution.

    Ascending and descending resolutions remain distinct, independently of
    patient register. A moving agent weakens a strict suspension reading.
    All intervals are unsigned registered spans.
    """
    if not (_consonant(a) and not _consonant(b) and _consonant(c)):
        return None
    ab, bc = _moves(a,b), _moves(b,c)
    for patient in (0,1):
        agent = 1-patient
        if (a['note_ids'][patient] != b['note_ids'][patient] or ab[patient]
                or not ab[agent] or b['note_ids'][patient] == c['note_ids'][patient]
                or not step(bc[patient])):
            continue
        above = b['pitches'][patient] > b['pitches'][agent]
        if (a['pitches'][patient]-a['pitches'][agent]) * (b['pitches'][patient]-b['pitches'][agent]) < 0:
            continue
        if (c['pitches'][patient]-c['pitches'][agent]) * (b['pitches'][patient]-b['pitches'][agent]) < 0:
            continue
        return {'patient_index': patient, 'agent_index': agent,
                'patient_register': 'upper' if above else 'lower',
                'resolution_direction': 'descending' if bc[patient] < 0 else 'ascending',
                'registered_intervals': [_interval(x) for x in (a,b,c)],
                'patient_resolution_semitones': bc[patient],
                'agent_resolution_semitones': bc[agent],
                'agent_stationary_at_resolution': bc[agent] == 0,
                'agent_same_event_at_resolution': b['note_ids'][agent] == c['note_ids'][agent]}
    return None


def modal_trajectories(frames):
    """Keep resolution and a following distinct perfect arrival separate.

    Only the immediate next pair state is considered for perfection; a mere
    consonant successor without clausula geometry does not qualify.
    """
    for pair, run in pair_runs(frames):
        for i in range(1,len(run)):
            a,b = run[i-1:i+1]
            cadence = clausula_geometry(a,b)
            if cadence:
                start = b['span_ticks'][0]
                context = frames[b['frame_indices'][0]]
                others = {k:v for k,v in (context.get('line_note_spans') or {}).items() if k not in pair}
                yield dict(cadence, relation='contrary_step_perfect_arrival', lines=pair,
                           phases=[a,b], span_ticks=[a['span_ticks'][0],b['span_ticks'][1]],
                           other_lines_held_through_arrival=sorted(k for k,s in others.items() if s[0]<start<s[1]),
                           other_lines_attacked_at_arrival=sorted(k for k,s in others.items() if s[0]==start))
            if i+1 >= len(run):
                continue
            c = run[i+1]
            suspension = suspension_geometry(a,b,c)
            if suspension is None:
                continue
            d = run[i+2] if i+2 < len(run) else None
            perfection = clausula_geometry(c,d) if d else None
            phases = [a,b,c] + ([d] if perfection else [])
            yield dict(suspension, relation='pair_suspension_trajectory', lines=pair, phases=phases,
                       span_ticks=[a['span_ticks'][0],phases[-1]['span_ticks'][1]],
                       perfection_candidate=perfection,
                       resolution_is_perfect_class=_interval(c)%12==0,
                       phase_durations_ticks=[p['span_ticks'][1]-p['span_ticks'][0] for p in phases],
                       following_pair_state=d if d and not perfection else None)


def line_articulations(lines):
    """Observe release boundaries in validated monophonic source partitions.

    Gaps are key-up intervals, not necessarily rests or phrase endings.
    Simultaneous reattacks are not counted as gaps; no duration threshold.
    Caller supplies ordered, nonoverlapping pitched source notes.
    """
    starts, ends = defaultdict(list), defaultdict(list)
    for line, group in lines.items():
        for i,n in enumerate(group):
            next_note = group[i+1] if i+1 < len(group) else None
            starts[n['onset_tick']].append((line,n))
            ends[n['release_tick']].append((line,n,next_note))
    active = {}
    for tick in sorted(starts.keys() | ends.keys()):
        releases = ends.get(tick, [])
        for line,_,_ in releases:
            active.pop(line,None)
        held = dict(active)
        attacks = dict(starts.get(tick, []))
        active.update(attacks)
        breaks = []
        for line,n,next_note in releases:
            if line in attacks:
                continue
            next_tick = next_note['onset_tick'] if next_note else None
            breaks.append({'line':line,'released_note_id':n['id'],
                'next_attack_tick':next_tick,'next_note_id':next_note['id'] if next_note else None,
                'key_up_gap_ticks':next_tick-tick if next_tick is not None else None,
                'last_encoded_note':next_note is None})
        if not breaks or not (len(releases)>1 or held or attacks):
            continue
        yield {'relation':'source_line_articulation_boundary','tick':tick,
               'breaks':breaks,'released_note_ids':{line:n['id'] for line,n,_ in releases},
               'held_note_ids':{line:n['id'] for line,n in held.items()},
               'attacked_note_ids':{line:n['id'] for line,n in attacks.items()},
               'all_eligible_lines_inactive_after_boundary':not active}
