"""Exact affine pitch and time relations between explicitly corresponding lines.

These operations compare realizations, not inferred themes, subjects or voices.
"""
from __future__ import annotations

from collections import defaultdict
from fractions import Fraction
from itertools import combinations
from math import gcd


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
    if interval_signature(a) is None or interval_signature(b) is None:
        return None
    params=affine_parameters(a,b,sign)
    if not all(matches_note(x,y,params) for x,y in zip(a,b)):
        return None
    _,offset,scale,_=params
    durations=[y['release_tick']-y['onset_tick']==scale*(x['release_tick']-x['onset_tick']) for x,y in zip(a,b)]
    return {'pitch_transform':'direct_transposition' if sign==1 else 'interval_inversion',
            'pitch_affine_sign':sign,'pitch_affine_offset':offset,
            'first_pitch_difference_semitones':b[0]['midi_key']-a[0]['midi_key'],
            'time_scale':[scale.numerator,scale.denominator],
            'all_key_durations_scale':all(durations),
            'duration_matches_by_attack':durations,
            'source_intervals_semitones':[y['midi_key']-x['midi_key'] for x,y in zip(a,a[1:])],
            'response_intervals_semitones':[y['midi_key']-x['midi_key'] for x,y in zip(b,b[1:])]}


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
