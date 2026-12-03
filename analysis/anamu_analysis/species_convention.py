"""Combine first-species observations with explicit pedagogical constraints."""
from .first_species import evaluate_first_species
from .pair_motion import assess_motion_constraints, written_perfect_evidence
from .modal_counterpoint import clausula_geometry
from .motion_context import assess_contextual_transition


def evaluate_species_convention(lines, cantus_line, counterpoint_line, *, basis='chromatic',
                                motion_constraints=(), max_ambitus=None, max_leap=None,
                                recover_leaps_at=None, require_equal_releases=False,
                                require_contiguous=False, require_clausula=False,
                                avoid_interior_unisons=False, allowed_opening=(0, 7),
                                allowed_closing=(0,)):
    """Evaluate a declared profile, not a universal or historical style.

    Limits in semitones apply only to the counterpoint. The cantus is fixed.
    Missing evidence is not satisfaction; incomplete grids cannot pass the
    whole exercise. Attack-to-attack moves do not imply continuous sound.
    """
    for limit in (max_ambitus, max_leap, recover_leaps_at):
        if limit is not None and (not isinstance(limit, int) or limit <= 0):
            raise ValueError('Melodic limits must be positive semitone integers')
    base = evaluate_first_species(lines, cantus_line, counterpoint_line, basis=basis,
                                  allowed_opening=allowed_opening, allowed_closing=allowed_closing)
    written = basis == 'written'
    notes = {n['id']: n for line in (cantus_line, counterpoint_line) for n in lines[line]}
    checks = []
    def add(rule, value, ids=(), **evidence):
        checks.append(dict(rule=rule, status='undetermined' if value is None else
                           'satisfied' if value else 'violated', note_ids=list(ids), **evidence))
    complete = base['complete_attack_alignment']
    add('one_to_one_attacks', complete, unpaired_ticks=base['unpaired_attack_dates'])
    states = [r for r in base['states'] if r['aligned']]
    for r in states:
        add('vertical_consonance', r['consonant'], r['note_ids'], tick=r['tick'])
        if require_equal_releases:
            add('equal_releases', r['release_ticks'][0] == r['release_ticks'][1], r['note_ids'], tick=r['tick'])
    add('opening', base['opening_allowed'], states[0]['note_ids'] if complete else ())
    add('closing', base['closing_allowed'], states[-1]['note_ids'] if complete else ())
    if avoid_interior_unisons and complete:
        for r in states[1:-1]:
            unison = r['signed_interval'] == 0
            if written and r['written_interval'] is None:
                add('interior_unison', None, r['note_ids'], tick=r['tick'])
            else:
                add('interior_unison', not unison, r['note_ids'], tick=r['tick'])
    lookup = {tuple(r['note_ids']): r for r in states}
    rules = set(motion_constraints)
    for tr in base['transitions']:
        a, b = lookup[tuple(tr['from_ids'])], lookup[tuple(tr['to_ids'])]
        geometry = dict(tr)
        if written and a['written_interval'] is not None and b['written_interval'] is not None:
            geometry.update(written_perfect_evidence(geometry, a['written_interval'], b['written_interval'],
                [notes[i]['diatonic_index'] for i in a['note_ids']],
                [notes[i]['diatonic_index'] for i in b['note_ids']]))
        shared = assess_motion_constraints(geometry, rules - {'avoid_direct_perfect_upper_leap'}, written=written)
        if 'avoid_direct_perfect_upper_leap' in rules:
            direct = assess_contextual_transition(geometry, {'avoid_direct_perfect_upper_leap'}, written=written)
            for key in ('violated', 'satisfied_locally', 'undetermined'):
                shared[key] += direct[key]
        for key, value in [('violated', False), ('satisfied_locally', True), ('undetermined', None)]:
            for rule in shared[key]:
                add(rule, value, a['note_ids'] + b['note_ids'], tick=tr['tick'], gaps_ticks=tr['gaps_ticks'])
    counter = lines[counterpoint_line]
    if max_ambitus is not None:
        width = base['line_profiles'][1]['ambitus_semitones']
        add('counterpoint_ambitus', width <= max_ambitus, [n['id'] for n in counter], semitones=width)
    def step(a, b):
        delta = b['midi_key'] - a['midi_key']
        if written:
            if a.get('diatonic_index') is None or b.get('diatonic_index') is None:
                return None
            return abs(b['diatonic_index'] - a['diatonic_index']) == 1 and abs(delta) in (1, 2)
        return abs(delta) in (1, 2)
    for i, (a, b) in enumerate(zip(counter, counter[1:])):
        move = b['midi_key'] - a['midi_key']
        if max_leap is not None:
            add('counterpoint_max_leap', abs(move) <= max_leap, [a['id'], b['id']], semitones=move)
        if recover_leaps_at is not None and abs(move) >= recover_leaps_at:
            c = counter[i+2] if i+2 < len(counter) else None
            valid = False if c is None else step(b, c)
            if c is not None and valid is not None:
                valid = valid and move * (c['midi_key'] - b['midi_key']) < 0
            add('counterpoint_leap_recovery', valid, [n['id'] for n in (a, b, c) if n], semitones=move)
    if require_contiguous:
        for line in (cantus_line, counterpoint_line):
            for a, b in zip(lines[line], lines[line][1:]):
                add('contiguous_notes', a['release_tick'] == b['onset_tick'], [a['id'], b['id']], line=line)
    cadence = None
    if require_clausula:
        if complete and len(states) >= 2:
            a, b = states[-2:]
            cadence = clausula_geometry(a, b)
            valid = cadence is not None
            if written and valid:
                steps = [step(notes[x], notes[y]) for x, y in zip(a['note_ids'], b['note_ids'])]
                intervals = [r['written_interval'] for r in (a, b)]
                if None in steps or any(v is None for v in intervals):
                    valid = None
                else:
                    old, new = intervals
                    valid = all(steps) and old['family'] == 'consonant' and new['quality'] == 'perfect' and new['generic_number'] % 7 == 1
            add('terminal_clausula', valid, a['note_ids'] + b['note_ids'], geometry=cadence)
        else:
            add('terminal_clausula', None)
    statuses = {r['status'] for r in checks}
    outcome = 'violated' if 'violated' in statuses else 'undetermined' if 'undetermined' in statuses else 'satisfied_within_declared_profile'
    return {'observations': base, 'checks': checks, 'outcome': outcome,
            'terminal_clausula_geometry': cadence, 'historical_style_compliance': 'not_established',
            'profile': {'motion_constraints': sorted(rules), 'max_ambitus': max_ambitus,
                        'max_leap': max_leap, 'recover_leaps_at': recover_leaps_at,
                        'require_equal_releases': require_equal_releases, 'require_contiguous': require_contiguous,
                        'require_clausula': require_clausula, 'avoid_interior_unisons': avoid_interior_unisons}}
