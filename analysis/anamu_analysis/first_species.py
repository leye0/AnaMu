"""Evaluate note-against-note realizations against an explicitly chosen cantus."""
from collections import Counter
from .contrapuntal_relations import BASS_CONSONANT
from .pair_motion import pair_motion_geometry


def evaluate_first_species(lines, cantus_line, counterpoint_line, *, basis='chromatic',
                           allowed_opening=(0, 7), allowed_closing=(0,)):
    """Local pedagogical convention, not a historical or aesthetic verdict.

    Input is the complete selected exercise, with explicit note identities.
    Attack alignment and sounding continuity are separate; no inference of
    cantus identity or repair of missing notes. Endpoints are evaluated only
    if both full lines have exactly the same attack grid.
    """
    if cantus_line == counterpoint_line or basis not in ('chromatic', 'written'):
        raise ValueError('Select distinct lines and a supported interval basis')
    if any(c not in (0, 7) for c in (*allowed_opening, *allowed_closing)):
        raise ValueError('Endpoint conventions must select perfect classes 0 or 7')
    if any(line not in lines for line in (cantus_line, counterpoint_line)):
        raise ValueError('Unknown selected line')
    selected = [lines[cantus_line], lines[counterpoint_line]]
    grids = []
    profiles = []
    for ns in selected:
        if not ns or any(n.get('kind', 'note') != 'note' for n in ns):
            raise ValueError('Nonempty explicit monophonic note lines required')
        if any(n['release_tick'] <= n['onset_tick'] for n in ns) or any(
                a['release_tick'] > b['onset_tick'] for a, b in zip(ns, ns[1:])):
            raise ValueError('Invalid, unordered or overlapping notes')
        grids.append({n['onset_tick']: n for n in ns})
        keys = [n['midi_key'] for n in ns]
        profiles.append({'note_ids': [n['id'] for n in ns], 'ambitus_semitones': max(keys)-min(keys),
                         'moves_semitones': [b-a for a,b in zip(keys,keys[1:])],
                         'internal_gap_ticks': [b['onset_tick']-a['release_tick'] for a,b in zip(ns,ns[1:])]})
    left, right = grids
    ticks = sorted(left.keys() | right.keys())
    rows, transitions = [], []
    previous = None
    for tick in ticks:
        pair = [left.get(tick), right.get(tick)]
        if any(n is None for n in pair):
            rows.append({'tick': tick, 'note_ids': [n['id'] if n else None for n in pair], 'aligned': False})
            previous = None
            continue
        pitches = [n['midi_key'] for n in pair]
        gap = abs(pitches[1]-pitches[0])
        written = None
        consonant = gap % 12 in BASS_CONSONANT
        perfect_class = gap % 12 if gap % 12 in (0, 7) else None
        if basis == 'written':
            if any(n.get('diatonic_index') is None for n in pair):
                consonant = perfect_class = None
            else:
                from .score_counterpoint import written_interval
                written = written_interval(*pair)
                consonant = (None if written['family'] == 'unclassified' else written['family'] == 'consonant')
                perfect_class = (gap % 12 if written['quality'] == 'perfect' and
                                 written['generic_number'] % 7 in (1, 5) else -1)
        row = {'tick': tick, 'note_ids': [n['id'] for n in pair], 'aligned': True,
               'pitches': pitches, 'release_ticks': [n['release_tick'] for n in pair],
               'signed_interval': pitches[1]-pitches[0], 'consonant': consonant,
               'perfect_class': perfect_class, 'written_interval': written}
        rows.append(row)
        if previous is not None:
            motion = pair_motion_geometry(previous['pitches'], pitches)
            transitions.append(dict(motion, from_ids=previous['note_ids'], to_ids=row['note_ids'], tick=tick,
                                    gaps_ticks=[tick-r for r in previous['release_ticks']]))
        previous = row
    aligned = [r for r in rows if r['aligned']]
    complete = len(aligned) == len(rows)
    def endpoint(row, allowed):
        if basis == 'written' and row['perfect_class'] is None:
            return None
        return row['perfect_class'] in allowed
    return {'relation': 'declared_cantus_first_species_evaluation', 'basis': basis,
            'cantus_line': cantus_line, 'counterpoint_line': counterpoint_line,
            'complete_attack_alignment': complete, 'coattack_count': len(aligned),
            'unpaired_attack_dates': [r['tick'] for r in rows if not r['aligned']],
            'equal_release_count': sum(r['release_ticks'][0] == r['release_ticks'][1] for r in aligned),
            'consonance_counts': dict(Counter('unknown' if r['consonant'] is None else
                                      'consonant' if r['consonant'] else 'dissonant' for r in aligned)),
            'opening_allowed': endpoint(rows[0], allowed_opening) if complete else None,
            'closing_allowed': endpoint(rows[-1], allowed_closing) if complete else None,
            'endpoint_convention': {'opening': list(allowed_opening), 'closing': list(allowed_closing)},
            'states': rows, 'transitions': transitions, 'line_profiles': profiles,
            'historical_style_compliance': 'not_established'}
