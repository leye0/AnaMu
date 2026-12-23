"""Exact affine pitch and time relations between explicitly corresponding lines.

These operations compare realizations, not inferred themes, subjects or voices.
"""
from __future__ import annotations

from collections import defaultdict
from fractions import Fraction
from itertools import combinations
from math import gcd


def single_pitch_attack_runs(notes):
    """Keep single-pitch attack groups; polyphonic attacks are explicit barriers.

    No highest-note selection, gate clipping or voice assignment. Literal
    unison multiplicity retains every source ID. A run is an attack trajectory,
    not a certified monophonic sounding voice or a perceived phrase.
    """
    groups = defaultdict(list)
    for note in notes:
        groups[note['onset_tick']].append(note)
    runs, current, barriers = [], [], []
    for tick, group in sorted(groups.items()):
        keys = sorted({note['midi_key'] for note in group})
        ids = sorted(note['id'] for note in group)
        if len(keys) != 1:
            if current:
                runs.append(current)
                current = []
            barriers.append({'tick': tick, 'midi_keys': keys, 'source_note_ids': ids})
            continue
        current.append({'id': ids[0], 'source_note_ids': ids,
                        'onset_tick': tick, 'midi_key': keys[0]})
    if current:
        runs.append(current)
    return {'runs': runs, 'polyphonic_barriers': barriers,
            'attack_group_count': len(groups),
            'single_pitch_group_count': sum(len(run) for run in runs)}


def attack_contour(notes):
    """Chromatic direction and interval counts on a supplied attack trajectory."""
    intervals = [b['midi_key'] - a['midi_key'] for a, b in zip(notes, notes[1:])]
    signs = [(delta > 0) - (delta < 0) for delta in intervals if delta]
    changes = [a != b for a, b in zip(signs, signs[1:])]
    if not intervals:
        shape = 'single_attack'
    elif not signs:
        shape = 'repeated_pitch'
    elif all(sign == 1 for sign in signs):
        shape = 'ascending'
    elif all(sign == -1 for sign in signs):
        shape = 'descending'
    elif sum(changes) == 1:
        shape = 'arch' if signs[0] == 1 else 'valley'
    else:
        shape = 'mixed'
    return {'shape': shape, 'intervals_semitones': intervals,
            'repeated_intervals': intervals.count(0),
            'step_intervals': sum(0 < abs(delta) <= 2 for delta in intervals),
            'larger_intervals': sum(abs(delta) > 2 for delta in intervals),
            'direction_changes': sum(changes)}


def interval_signature(notes):
    """Signed intervals and reduced positive inter-onset proportions."""
    intervals=tuple(b['midi_key']-a['midi_key'] for a,b in zip(notes,notes[1:]))
    gaps=tuple(b['onset_tick']-a['onset_tick'] for a,b in zip(notes,notes[1:]))
    if not gaps or min(gaps)<=0 or not any(intervals):
        return None
    divisor=gcd(*gaps)
    return intervals,tuple(gap//divisor for gap in gaps)


def affine_parameters(a,b,sign):
    scale=Fraction(b[1]['onset_tick']-b[0]['onset_tick'],a[1]['onset_tick']-a[0]['onset_tick'])
    return sign,b[0]['midi_key']-sign*a[0]['midi_key'],scale,Fraction(b[0]['onset_tick'])-scale*a[0]['onset_tick']


def matches_note(a,b,params):
    sign,pitch_offset,scale,time_offset=params
    return b['midi_key']==sign*a['midi_key']+pitch_offset and b['onset_tick']==scale*a['onset_tick']+time_offset


def key_interval_overlap(a,b):
    """Total intersection of two ordered nonoverlapping key-interval lists."""
    i=j=total=0
    while i<len(a) and j<len(b):
        left,right=a[i],b[j]
        total+=max(0,min(left['release_tick'],right['release_tick'])-max(left['onset_tick'],right['onset_tick']))
        if left['release_tick']<=right['release_tick']:
            i+=1
        else:
            j+=1
    return total


def compare_realizations(a,b,sign):
    """Evaluate complete selected sequences under one pitch/time transform."""
    if len(a)!=len(b) or len(a)<2 or sign not in (-1,1):
        return None
    am=[n['midi_key'] for n in a];bm=[n['midi_key'] for n in b]
    aon=[n['onset_tick'] for n in a];bon=[n['onset_tick'] for n in b]
    arel=[n['release_tick'] for n in a];brel=[n['release_tick'] for n in b]
    a_int=[y-x for x,y in zip(am,am[1:])];a_gaps=[y-x for x,y in zip(aon,aon[1:])]
    b_int=[y-x for x,y in zip(bm,bm[1:])];b_gaps=[y-x for x,y in zip(bon,bon[1:])]
    if min(a_gaps)<=0 or min(b_gaps)<=0 or not any(a_int) or not any(b_int):
        return None
    offset=bm[0]-sign*am[0]
    if any(bm[i]!=sign*am[i]+offset for i in range(len(a))):
        return None
    # Affine time map through the first two attacks, checked by integer
    # cross-multiplication: bon[i]-bon[0] == (B1/A1)*(aon[i]-aon[0]).
    A1=a_gaps[0];B1=b_gaps[0]
    if any((bon[i]-bon[0])*A1!=B1*(aon[i]-aon[0]) for i in range(len(a))):
        return None
    g=gcd(B1,A1)
    scale_num,scale_den=B1//g,A1//g
    durations=[(brel[i]-bon[i])*A1==B1*(arel[i]-aon[i]) for i in range(len(a))]
    return {'pitch_transform':'direct_transposition' if sign==1 else 'interval_inversion',
            'pitch_affine_sign':sign,'pitch_affine_offset':offset,
            'first_pitch_difference_semitones':bm[0]-am[0],
            'time_scale':[scale_num,scale_den],
            'all_key_durations_scale':all(durations),
            'duration_matches_by_attack':durations,
            'source_intervals_semitones':a_int,
            'response_intervals_semitones':b_int}


def occurrence(line,notes):
    return {'line':line,'span_ticks':[notes[0]['onset_tick'],notes[-1]['release_tick']],
            'note_ids':[n['id'] for n in notes],
            'onsets_ticks':[n['onset_tick'] for n in notes],
            'midi_keys':[n['midi_key'] for n in notes]}


def split_at_extended_silences(notes):
    """Search windows split by a rest longer than both neighboring notes.

    This relative condition is a configurable search scope, not a claim of
    phrase boundaries. Articulation gaps remain inside the window.
    """
    if not notes:
        return []
    result=[[notes[0]]]
    for a,b in zip(notes,notes[1:]):
        rest=b['onset_tick']-a['release_tick']
        if rest>max(a['release_tick']-a['onset_tick'],b['release_tick']-b['onset_tick']):
            result.append([])
        result[-1].append(b)
    return result


def _window_transformations(a,b,x,y,min_attacks):
    index=defaultdict(list)
    for i in range(len(a)-min_attacks+1):
        sig=interval_signature(a[i:i+min_attacks])
        if sig:
            index[sig].append(i)
    for j in range(len(b)-min_attacks+1):
        sig=interval_signature(b[j:j+min_attacks])
        if not sig:
            continue
        for sign in (1,-1):
            lookup=(tuple(sign*v for v in sig[0]),sig[1])
            for i in index.get(lookup,()):
                params=affine_parameters(a[i:i+2],b[j:j+2],sign)
                if i and j and matches_note(a[i-1],b[j-1],params):
                    continue  # the maximal window starts earlier
                length=min_attacks
                while i+length<len(a) and j+length<len(b) and matches_note(a[i+length],b[j+length],params):
                    length+=1
                left,right=a[i:i+length],b[j:j+length]
                left_line,right_line=x,y
                if left[0]['onset_tick']>right[0]['onset_tick']:
                    left,right=right,left
                    left_line,right_line=right_line,left_line
                relation=compare_realizations(left,right,sign)
                if relation is None:
                    continue
                source,response=occurrence(left_line,left),occurrence(right_line,right)
                delay=response['span_ticks'][0]-source['span_ticks'][0]
                overlap=max(0,min(source['span_ticks'][1],response['span_ticks'][1])-response['span_ticks'][0])
                yield dict(relation,relation='cross_line_melodic_transform_candidate',
                           source=source,response=response,matched_attacks=length,
                           delay_ticks=delay,span_overlap_ticks=overlap,
                           key_interval_overlap_ticks=key_interval_overlap(left,right),
                           temporal_relation=('simultaneous_start' if not delay else
                                              'delayed_overlapping_spans' if overlap else 'successive_spans'),
                           seed_attacks=min_attacks)


def cross_line_transformations(lines,min_attacks=4,split_extended_silences=True):
    """Find maximal exact contiguous windows in distinct monophonic lines.

    Seed length and silence splitting are search parameters, not a definition
    of thematic identity. Durations are evaluated separately from attacks.
    """
    if min_attacks<3:
        raise ValueError('A transformation search needs at least three seed attacks')
    windows={line:split_at_extended_silences(notes) if split_extended_silences else [notes]
             for line,notes in lines.items()}
    for x,y in combinations(sorted(windows),2):
        for a in windows[x]:
            for b in windows[y]:
                for relation in _window_transformations(a,b,x,y,min_attacks):
                    yield dict(relation,split_extended_silences=split_extended_silences)
