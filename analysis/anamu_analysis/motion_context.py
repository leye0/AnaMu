"""Explicit contrapuntal constraints on local moves and complete unison paths.

A constraint is a caller's musical intention, not an inferred historical rule.
The same evaluators can be used on an observed or proposed realization.
"""

TRANSITION_RULES = frozenset({
    'avoid_similar_arrival_unison', 'avoid_similar_departure_unison_to_perfect',
    'avoid_direct_perfect_upper_leap',
})
PATH_RULES = frozenset({'avoid_crossing_through_unison'})


def _result(hits):
    return {'violated': sorted(k for k, v in hits.items() if v is True),
            'satisfied_locally': sorted(k for k, v in hits.items() if v is False),
            'undetermined': sorted(k for k, v in hits.items() if v is None)}


def assess_contextual_transition(row, constraints, written=True):
    """Assess a single observed transition; no missing spelling fallback."""
    rules = set(constraints)
    if rules - TRANSITION_RULES:
        raise ValueError('Unknown contextual transition constraint')
    hits = {}
    for rule in rules:
        if rule == 'avoid_similar_arrival_unison':
            key = 'written_similar_into_unison' if written else 'similar_motion_into_unison'
            hits[rule] = row.get(key)
        elif rule == 'avoid_similar_departure_unison_to_perfect':
            key = ('written_similar_from_unison_into_perfect' if written
                   else 'similar_motion_from_unison_into_perfect')
            hits[rule] = row.get(key)
        else:
            direct = row.get('written_direct_new_perfect' if written
                             else 'similar_motion_into_new_perfect_class')
            if direct is not True:
                hits[rule] = direct
            elif written:
                approach = row.get('upper_approach')
                hits[rule] = (True if approach == 'written_leap' else
                              False if approach == 'written_step' else None)
            else:
                move = row.get('arrival_upper_move_semitones')
                hits[rule] = None if move is None else abs(move) > 2
    return _result(hits)


def assess_unison_path(path, constraints):
    """Only a bracketed plateau establishes crossing or return of order."""
    rules = set(constraints)
    if rules - PATH_RULES:
        raise ValueError('Unknown unison path constraint')
    relation = path.get('relation')
    crossing = (True if relation == 'crossing_through_unison' else
                False if relation == 'touch_and_return' else None)
    return _result({rule: crossing for rule in rules})


def assess_pair_context(transitions, paths, constraints, written=True):
    """Assess multiple evidence scales without treating missing paths as passes.

    Inputs belong to one explicitly selected pair. No historical profile is
    selected here. Counts are evidence items, not independent musical faults.
    """
    rules = set(constraints)
    if rules - (TRANSITION_RULES | PATH_RULES):
        raise ValueError('Unknown contextual pair constraint')
    trules, prules = rules & TRANSITION_RULES, rules & PATH_RULES
    local = [dict(tick=row['tick'], before_note_ids=row['before_note_ids'],
                  after_note_ids=row['after_note_ids'],
                  assessment=assess_contextual_transition(row, trules, written))
             for row in transitions] if trules else []
    path_rows = [dict(unison_span_ticks=p['unison_span_ticks'], relation=p['relation'],
                      entry_note_ids=p['entry_note_ids'], exit_note_ids=p['exit_note_ids'],
                      assessment=assess_unison_path(p, prules)) for p in paths] if prules else []
    coverage = {}
    for rule in sorted(rules):
        rows = local if rule in trules else path_rows
        counts = {key: sum(rule in row['assessment'][key] for row in rows)
                  for key in ('violated', 'satisfied_locally', 'undetermined')}
        coverage[rule] = dict(counts, evidence_count=len(rows),
                              status='observed' if rows else 'no_eligible_evidence')
    return {'basis': 'written' if written else 'chromatic',
            'declared_constraints': sorted(rules), 'transition_assessments': local,
            'unison_path_assessments': path_rows, 'coverage': coverage,
            'global_style_compliance': 'not_established'}
