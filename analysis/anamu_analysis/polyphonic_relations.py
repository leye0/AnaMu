"""Pairwise rhythmic roles and octave exchange on explicit aligned source lines.

These operations compare realizations; neither selects a cantus nor certifies
species, historical correctness, perceived voices or compositional intent.
"""
from itertools import combinations

from .contrapuntal_relations import BASS_CONSONANT, line_pairs


def _usable(frame):
    lines = frame.get('lines')
    ids = frame.get('line_note_ids')
    spans = frame.get('line_note_spans')
    return bool(lines and ids and spans and lines.keys() == ids.keys() == spans.keys())


def _pair(frame, a, b):
    return _usable(frame) and a in frame['lines'] and b in frame['lines']


def rhythmic_roles(frames):
    """Count attacks against each complete anchor event, in either register.

    Additional explicit lines may coexist. Pair-relative consonance is not
    a full-texture verdict. Boundary carry-ins/outs are reported separately.
    """
    for i, first in enumerate(frames):
        if not _usable(first):
            continue
        for anchor in sorted(first['lines']):
            start, end = first['line_note_spans'][anchor]
            if first['span'][0] != start or end <= start:
                continue
            aid = first['line_note_ids'][anchor]
            for mobile in sorted(first['lines'].keys() - {anchor}):
                events, indices = [], []
                j, cursor, last = i, start, None
                while j < len(frames) and cursor < end:
                    f = frames[j]
                    if (not _pair(f, anchor, mobile) or f['span'][0] != cursor
                            or f['span'][1] > end or f['line_note_ids'][anchor] != aid):
                        break
                    uid = f['line_note_ids'][mobile]
                    onset, release = f['line_note_spans'][mobile]
                    if uid != last:
                        gap = f['lines'][mobile] - f['lines'][anchor]
                        events.append({'note_id': uid, 'note_span_ticks': [onset, release],
                            'entry_tick': cursor, 'attack_in_anchor': onset == cursor,
                            'signed_interval_semitones': gap,
                            'pair_relative_consonance': abs(gap) % 12 in BASS_CONSONANT})
                    last = uid
                    indices.append(j)
                    cursor = f['span'][1]
                    j += 1
                if cursor != end or not events:
                    continue
                attacks = [e for e in events if e['attack_in_anchor']]
                # A carried event is not a new attack at the anchor boundary.
                carry_in = events[0]['note_span_ticks'][0] < start
                carry_out = events[-1]['note_span_ticks'][1] > end
                count = len(attacks)
                equal = (not carry_in and not carry_out and count > 0 and
                    all((e['entry_tick']-start)*count == k*(end-start)
                        and (e['note_span_ticks'][1]-start)*count == (k+1)*(end-start)
                        for k, e in enumerate(attacks)))
                yield {'relation': 'complete_anchor_attack_profile', 'anchor_line': anchor,
                    'mobile_line': mobile, 'anchor_note_id': aid, 'span_ticks': [start, end],
                    'frame_indices': indices, 'attack_count': count, 'equal_subdivision': equal,
                    'carry_in': carry_in, 'carry_out': carry_out, 'mobile_events': events,
                    'anchor_registers': sorted({'lower' if f['lines'][anchor] < f['lines'][mobile]
                        else 'upper' if f['lines'][anchor] > f['lines'][mobile] else 'unison'
                        for f in (frames[k] for k in indices)})}


def octave_exchange(lower, upper):
    """Lower the upper line by one octave, without reversing its melody.

    Only a strict original and exchanged register ordering is eligible.
    Return the geometry, not a claim that the resulting music is acceptable.
    """
    gap = upper - lower
    if not 0 < gap < 12 or upper < 12:
        return None
    exchanged = 12 - gap
    return {'original_interval_semitones': gap, 'exchanged_interval_semitones': exchanged,
            'original_pair_consonance': gap in BASS_CONSONANT,
            'exchanged_pair_consonance': exchanged in BASS_CONSONANT}


def octave_exchange_runs(frames):
    """Maximal contiguous eligible pair windows with one fixed transposition.

    Report changed consonance and adjacent motion in the projected pair.
    Other parts are not projected or adjudicated by this operation.
    """
    active = {}

    def summarize(run):
        if not run:
            return None
        return {'relation': 'conditional_octave_exchange', 'lower_line': run[0]['lower_line'],
                'upper_line': run[0]['upper_line'],
                'span_ticks': [run[0]['span_ticks'][0], run[-1]['span_ticks'][1]],
                'frames': run,
                'consonance_losses': [r['frame_index'] for r in run if r['original_pair_consonance'] and not r['exchanged_pair_consonance']],
                'consonance_gains': [r['frame_index'] for r in run if not r['original_pair_consonance'] and r['exchanged_pair_consonance']]}

    for i, frame in enumerate(frames):
        current = {}
        if _usable(frame):
            for a, b in combinations(sorted(frame['lines']), 2):
                lower, upper = sorted((a, b), key=frame['lines'].get)
                relation = octave_exchange(frame['lines'][lower], frame['lines'][upper])
                if relation is None:
                    continue
                key = (lower, upper)
                projected = {'lines': {lower: frame['lines'][lower], upper: frame['lines'][upper]-12},
                             'line_note_ids': {line: frame['line_note_ids'][line] for line in key}}
                row = dict(relation, lower_line=lower, upper_line=upper, frame_index=i,
                           span_ticks=frame['span'], note_ids=projected['line_note_ids'],
                           projected_pitches=projected['lines'], projected_motion=[])
                old = active.get(key)
                if old and old[-1]['span_ticks'][1] == frame['span'][0]:
                    prev = old[-1]
                    row['projected_motion'] = line_pairs({'lines': prev['projected_pitches'],
                        'line_note_ids': prev['note_ids']}, projected)
                    old.append(row)
                    current[key] = old
                else:
                    current[key] = [row]
        for key, run in active.items():
            if key not in current or current[key][0] is not run[0]:
                yield summarize(run)
        active = current
    for run in active.values():
        yield summarize(run)
