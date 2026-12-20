"""Relations between selected motif realizations and measured cyclic processes.

A measure is a search window, not a theme boundary. No quantization or
perceptual, historical or compositional intent is inferred.
"""
from collections import Counter, defaultdict
from fractions import Fraction
from itertools import combinations, groupby

from .formal_relations import attack_profile, confront_development_plan, describe_spans


def compare_prefixes(a, b, min_attacks=3):
    """Maximal corresponding heads under a single signed pitch translation.

    Time and gate changes are evaluated independently; unmatched tails remain
    explicit. This is a relation between realizations, not a motif classifier.
    """
    if min(len(a), len(b)) < min_attacks:
        return
    for sign in (1, -1):
        offset = b[0]['midi_key'] - sign*a[0]['midi_key']
        n = 0
        for x, y in zip(a, b):
            if y['midi_key'] != sign*x['midi_key'] + offset:
                break
            n += 1
        if n < min_attacks or len({x['midi_key'] for x in a[:n]}) < 2:
            continue
        gaps = [[y['onset_tick']-x['onset_tick'] for x,y in zip(s,s[1:n])] for s in (a,b)]
        if any(g <= 0 for seq in gaps for g in seq):
            continue
        ratios = [Fraction(y,x) for x,y in zip(*gaps)]
        scale = ratios[0] if len(set(ratios)) == 1 else None
        if n == len(a) == len(b) and scale is not None:
            continue  # exact affine recurrence belongs to the existing kernel
        def fraction(r):
            return [r.numerator,r.denominator]
        def gates(seq):
            return [x['key_duration_ticks'] for x in seq[:n]]
        yield {'matched_attacks':n, 'pitch_affine_sign':sign, 'pitch_affine_offset':offset,
               'gap_ratios':[fraction(r) for r in ratios],
               'uniform_time_scale':fraction(scale) if scale is not None else None,
               'key_durations':[gates(a),gates(b)],
               'matched_note_ids':[[x['id'] for x in s[:n]] for s in (a,b)],
               'unmatched_tail_ids':[[x['id'] for x in s[n:]] for s in (a,b)],
               'extent_relation':('complete' if n == len(a) == len(b) else
                   'response_extension' if n == len(a) else 'response_truncation' if n == len(b) else 'divergent_tails'),
               'source_pitch_intervals':[y['midi_key']-x['midi_key'] for x,y in zip(a,a[1:n])],
               'response_pitch_intervals':[y['midi_key']-x['midi_key'] for x,y in zip(b,b[1:n])]}


def prefix_observations(formal_rows, lines, max_spans=256):
    """Measure-anchored comparisons within a verified monophonic source layer."""
    for row in formal_rows:
        layer = row['source_partition']
        line = f"track:{layer['track']}:channel:{layer['channel']}"
        if line not in lines:
            continue
        spans = row['spans']
        if len(spans) > max_spans:
            yield {'status':'blocked_span_budget','source_partition':layer,'span_ticks':row['span_ticks'],
                   'span_count':len(spans),'max_spans':max_spans}
            continue
        notes = {x['id']:x for x in lines[line]}
        cells = [[notes[uid] for uid in s['note_ids']] for s in spans]
        for i,j in combinations(range(len(cells)),2):
            for relation in compare_prefixes(cells[i],cells[j]):
                yield dict(relation, status='candidate', source_partition=layer,
                           span_ticks=[spans[i]['span_ticks'][0],spans[j]['span_ticks'][1]],
                           reference_span_ticks=spans[i]['span_ticks'],response_span_ticks=spans[j]['span_ticks'])


def rotation_offsets(reference, candidate, period):
    """All cyclic tick translations preserving the complete attack multiset."""
    if period <= 0 or not reference or len(reference) != len(candidate):
        return []
    if any(not 0 <= x < period for x in (*reference,*candidate)):
        return []
    target = Counter(candidate)
    return sorted(d for d in {(x-reference[0])%period for x in candidate}
                  if Counter((x+d)%period for x in reference) == target)


def cyclic_process(profiles, period):
    """Compare a contiguous series against its first full cycle.

    A constant nonzero modular step between at least three distinct states
    supports a rule candidate. Symmetry, failed matches and unequal holding
    lengths remain visible. The last state may be right censored.
    """
    if len(profiles) < 3 or not profiles[0]:
        return None
    offsets = [rotation_offsets(profiles[0],p,period) for p in profiles]
    if all(o == offsets[0] for o in offsets):
        return None
    states = []
    for key, group in groupby(enumerate(offsets),key=lambda x:tuple(x[1])):
        indices = [i for i,_ in group]
        states.append({'cycle_indices':[indices[0],indices[-1]+1],'offset_candidates_ticks':list(key)})
    unique = all(len(s['offset_candidates_ticks'])==1 for s in states)
    steps = [(b['offset_candidates_ticks'][0]-a['offset_candidates_ticks'][0])%period
             for a,b in zip(states,states[1:])] if unique else []
    holds = [s['cycle_indices'][1]-s['cycle_indices'][0] for s in states]
    distinct = len({tuple(s['offset_candidates_ticks']) for s in states})
    constant = bool(unique and distinct>=3 and steps and len(set(steps))==1 and steps[0])
    hold_equal = len(set(holds[:-1]))==1 and holds[-1]<=holds[0]
    return {'period_ticks':period,'states':states,'steps_ticks_mod_period':steps,'hold_cycles':holds,
            'constant_nonzero_step_candidate':constant,'equal_hold_candidate':hold_equal,
            'stepwise_candidate':constant and hold_equal and holds[0]>1,
            'one_step_per_cycle_candidate':constant and hold_equal and holds[0]==1,
            'unmatched_cycle_indices':[i for i,o in enumerate(offsets) if not o],
            'returned_to_initial_phase':bool(unique and len(states)>1 and offsets[-1]==offsets[0]),
            'last_state_right_censored':True}


def apply_motif_transformation(source_notes, relation, *, destination_start=None,
                               derived_prefix='motif-derived'):
    """Apply one declared prefix relation to an explicitly selected cell.

    The transformation is the affine map measured by :func:`compare_prefixes`
    (``pitch_affine_sign``/``pitch_affine_offset`` and, when present, its
    ``uniform_time_scale``; a measured non-uniform gap sequence is refused,
    never approximated). It materializes a new realization as note dicts
    linked by ``derived_from`` to the selected source events; the source is
    copied, never mutated. Pitches outside 0..127, non-monophonic or
    unsorted cells, unknown durations and unknown destination starts refuse
    the materialization with an explicit reason. No motif inventory is built:
    the cell and the relation are caller-declared.
    """
    if not isinstance(relation, dict) or relation.get('pitch_affine_sign') not in (1, -1) \
            or not isinstance(relation.get('pitch_affine_offset'), int):
        return {'status': 'refused', 'reason': 'invalid_relation'}
    if relation.get('uniform_time_scale') is None and relation.get('gap_ratios') \
            and len({tuple(r) for r in relation['gap_ratios']}) > 1:
        return {'status': 'refused', 'reason': 'non_uniform_time_scale_not_materialized'}
    sign = relation['pitch_affine_sign']
    offset = relation['pitch_affine_offset']
    scale = Fraction(*relation['uniform_time_scale']) if relation.get('uniform_time_scale') else Fraction(1)
    if scale <= 0:
        return {'status': 'refused', 'reason': 'invalid_time_scale'}
    notes = [dict(n) for n in source_notes]
    if len(notes) < 3 or len({n.get('midi_key') for n in notes}) < 2:
        return {'status': 'refused', 'reason': 'invalid_cell'}
    if any(n.get('release_tick') is None or n.get('onset_tick') is None
           or n.get('release_tick', 0) <= n.get('onset_tick', 0) for n in notes) \
            or any(b['onset_tick'] < a['release_tick'] for a, b in zip(notes, notes[1:])):
        return {'status': 'refused', 'reason': 'non_monophonic_or_unknown_duration_cell'}
    origin = notes[0]['onset_tick'] if destination_start is None else destination_start
    if not isinstance(origin, int):
        return {'status': 'refused', 'reason': 'invalid_destination_start'}
    derived = []
    for n in notes:
        pitch = sign * n['midi_key'] + offset
        if not 0 <= pitch <= 127:
            return {'status': 'refused', 'reason': 'pitch_out_of_range', 'source_id': n['id']}
        onset = origin + scale * (n['onset_tick'] - notes[0]['onset_tick'])
        release = origin + scale * (n['release_tick'] - notes[0]['onset_tick'])
        if onset.denominator != 1 or release.denominator != 1:
            return {'status': 'refused', 'reason': 'non_integer_tick_result', 'source_id': n['id']}
        derived.append(dict(n, id=f"{derived_prefix}:{n['id']}", midi_key=pitch,
                            onset_tick=int(onset), release_tick=int(release),
                            key_duration_ticks=int(release - onset),
                            derived_from=n['id']))
    intervals = [b['midi_key'] - a['midi_key'] for a, b in zip(derived, derived[1:])]
    expected = [sign * (b['midi_key'] - a['midi_key']) for a, b in zip(notes, notes[1:])]
    gaps = [b['onset_tick'] - a['onset_tick'] for a, b in zip(derived, derived[1:])]
    source_gaps = [b['onset_tick'] - a['onset_tick'] for a, b in zip(notes, notes[1:])]
    invariants = {
        'pitch_intervals_preserved_up_to_sign': intervals == expected,
        'attack_ratios_preserved': all(Fraction(g, s) == scale for g, s in zip(gaps, source_gaps)),
        'key_durations_scaled': all(d['key_duration_ticks'] == scale * (s['key_duration_ticks'] if 'key_duration_ticks' in s else s['release_tick'] - s['onset_tick']) for d, s in zip(derived, notes)),
        'monophonic_order_preserved': all(b['onset_tick'] >= a['release_tick'] for a, b in zip(derived, derived[1:])),
        'source_events_linked': [d['derived_from'] for d in derived] == [n['id'] for n in notes],
    }
    return {'status': 'materialized', 'pitch_affine_sign': sign, 'pitch_affine_offset': offset,
            'uniform_time_scale': [scale.numerator, scale.denominator],
            'source_note_ids': [n['id'] for n in notes],
            'source_span_ticks': [notes[0]['onset_tick'], notes[-1]['release_tick']],
            'derived': derived, 'invariants': invariants,
            'invariants_satisfied': all(invariants.values())}


def evaluate_derived_realization(source_notes, derived_notes, relation, *, zone_ticks=None):
    """Evaluate a derived realization against its declared affine relation.

    ``source_notes`` is the template cell the derived notes claim to realize
    and ``relation`` a measured affine map (``pitch_affine_sign``/
    ``pitch_affine_offset`` plus ``uniform_time_scale`` or ``time_scale``).
    Invariants are recomputed from the two note lists, never copied from a
    materialization report: intervals up to sign, attack ratios against the
    declared scale, scaled key durations, monophonic order and source-event
    linkage. Unknown durations or gaps yield explicit ``None`` invariants
    instead of a fabricated pass. ``proximity`` describes the literal
    distance between derived and source notes (exact pitch and pitch-class
    matches, mean absolute pitch distance, shared pitches, identical
    relative onsets); it is a descriptive comparison to the template, not a
    perceptual similarity score. With ``zone_ticks`` the same declared-
    boundary objections as bounded proposals apply and
    ``boundaries_respected`` is False when derived material leaves the zone.
    """
    if not isinstance(relation, dict) or relation.get('pitch_affine_sign') not in (1, -1) \
            or not isinstance(relation.get('pitch_affine_offset'), int):
        return {'status': 'refused', 'reason': 'invalid_relation'}
    sign = relation['pitch_affine_sign']
    offset = relation['pitch_affine_offset']
    raw_scale = relation.get('uniform_time_scale') or relation.get('time_scale') or [1, 1]
    try:
        scale = Fraction(*raw_scale)
    except (TypeError, ValueError, ZeroDivisionError):
        return {'status': 'refused', 'reason': 'invalid_time_scale'}
    if scale <= 0:
        return {'status': 'refused', 'reason': 'invalid_time_scale'}
    if zone_ticks is not None and not (isinstance(zone_ticks, (list, tuple)) and len(zone_ticks) == 2
                                       and all(isinstance(x, int) and not isinstance(x, bool) for x in zone_ticks)
                                       and 0 <= zone_ticks[0] < zone_ticks[1]):
        return {'status': 'refused', 'reason': 'invalid_zone_ticks'}
    source = [dict(n) for n in source_notes]
    derived = [dict(n) for n in derived_notes]
    paired = len(source) == len(derived) and bool(source)
    def fraction_pair(value):
        return [value.numerator, value.denominator] if isinstance(value, Fraction) else None
    invariants = {'paired_attack_count': paired}
    proximity = {'attack_count': len(derived), 'source_attack_count': len(source)}
    if paired:
        source_intervals = [b['midi_key'] - a['midi_key'] for a, b in zip(source, source[1:])]
        derived_intervals = [b['midi_key'] - a['midi_key'] for a, b in zip(derived, derived[1:])]
        invariants['pitch_intervals_preserved_up_to_sign'] = derived_intervals == [sign * v for v in source_intervals]
        invariants['pitches_follow_declared_map'] = all(
            d['midi_key'] == sign * s['midi_key'] + offset for s, d in zip(source, derived))
        source_gaps = [b['onset_tick'] - a['onset_tick'] for a, b in zip(source, source[1:])]
        derived_gaps = [b['onset_tick'] - a['onset_tick'] for a, b in zip(derived, derived[1:])]
        if all(g > 0 for g in source_gaps):
            invariants['attack_ratios_preserved'] = all(
                Fraction(g, s) == scale for g, s in zip(derived_gaps, source_gaps))
        else:
            invariants['attack_ratios_preserved'] = None
        def duration(note):
            if note.get('release_tick') is None or note.get('onset_tick') is None:
                return None
            return note['release_tick'] - note['onset_tick']
        source_durations = [duration(n) for n in source]
        derived_durations = [duration(n) for n in derived]
        if all(v is not None for v in (*source_durations, *derived_durations)):
            invariants['key_durations_scaled'] = all(
                d == scale * s for s, d in zip(source_durations, derived_durations))
        else:
            invariants['key_durations_scaled'] = None
        invariants['monophonic_order_preserved'] = all(
            b['onset_tick'] >= a['release_tick'] for a, b in zip(derived, derived[1:])
            if a.get('release_tick') is not None) if len(derived) > 1 else True
        if any(n.get('release_tick') is None for n in derived):
            invariants['monophonic_order_preserved'] = None
        invariants['source_events_linked'] = [d.get('derived_from') for d in derived] == [n.get('id') for n in source]
        exact = sum(d['midi_key'] == s['midi_key'] for s, d in zip(source, derived))
        pitch_class = sum(d['midi_key'] % 12 == s['midi_key'] % 12 for s, d in zip(source, derived))
        shared = sum((Counter(d['midi_key'] for d in derived) & Counter(s['midi_key'] for s in source)).values())
        distance = Fraction(sum(abs(d['midi_key'] - s['midi_key']) for s, d in zip(source, derived)), len(source))
        relative_onsets = lambda seq: [n['onset_tick'] - seq[0]['onset_tick'] for n in seq]
        proximity.update({
            'exact_pitch_matches': exact,
            'exact_pitch_match_fraction': fraction_pair(Fraction(exact, len(source))),
            'pitch_class_exact_matches': pitch_class,
            'pitch_class_exact_match_fraction': fraction_pair(Fraction(pitch_class, len(source))),
            'shared_pitch_count': shared,
            'mean_absolute_pitch_distance_semitones': fraction_pair(distance),
            'interval_sequence_preserved_up_to_sign': invariants['pitch_intervals_preserved_up_to_sign'],
            'relative_onset_pattern_identical': relative_onsets(derived) == relative_onsets(source),
            'literal_identity': all(d['midi_key'] == s['midi_key'] for s, d in zip(source, derived))
                                and relative_onsets(derived) == relative_onsets(source),
            'is_literal_transform': sign == 1 and offset == 0 and scale == 1})
    else:
        for name in ('pitch_intervals_preserved_up_to_sign', 'pitches_follow_declared_map',
                     'attack_ratios_preserved', 'key_durations_scaled',
                     'monophonic_order_preserved', 'source_events_linked'):
            invariants[name] = None
        proximity.update({'exact_pitch_matches': None, 'exact_pitch_match_fraction': None,
                          'pitch_class_exact_matches': None, 'pitch_class_exact_match_fraction': None,
                          'shared_pitch_count': None, 'mean_absolute_pitch_distance_semitones': None,
                          'interval_sequence_preserved_up_to_sign': None,
                          'relative_onset_pattern_identical': None, 'literal_identity': None,
                          'is_literal_transform': sign == 1 and offset == 0 and scale == 1})
    objections = _zone_objections({'derived': derived}, zone_ticks) if zone_ticks is not None else []
    known = [v for v in invariants.values() if v is not None]
    satisfied = None
    if known and len(known) == len(invariants):
        satisfied = all(known) and not objections
    return {'status': 'evaluated', 'pitch_affine_sign': sign, 'pitch_affine_offset': offset,
            'uniform_time_scale': fraction_pair(scale), 'invariants': invariants,
            'invariants_satisfied': satisfied, 'satisfied': satisfied,
            'proximity': proximity,
            'zone_ticks': list(zone_ticks) if zone_ticks is not None else None,
            'zone_objections': objections,
            'boundaries_respected': (not objections) if zone_ticks is not None else None,
            'limits': ['invariants are recomputed from the supplied notes; unknown durations stay None, not passes',
                       'proximity compares derived notes literally with the template cell; it is not a perceptual score',
                       'zone_ticks is a declared boundary only; without it no boundary is inferred']}


def _document_event_ticks(event, ticks_per_quarter):
    """Exact integer ticks for one canonical document event; None if unrepresentable."""
    def ticks(value):
        if isinstance(value, (list, tuple)) and len(value) == 2:
            try:
                fraction = Fraction(int(value[0]), int(value[1]))
            except (TypeError, ValueError, ZeroDivisionError):
                return None
        elif isinstance(value, Fraction):
            fraction = value
        elif isinstance(value, int) and not isinstance(value, bool):
            fraction = Fraction(value)
        else:
            return None
        scaled = fraction * ticks_per_quarter
        return scaled.numerator if scaled.denominator == 1 else None
    start = ticks(event.get('start', [0, 1]))
    duration = event.get('duration')
    length = ticks(duration) if duration is not None else None
    if start is None or length is None and duration is not None:
        return None
    return start, length


def validate_development_plan(plan):
    """Validate a caller-declared local development plan.

    ``zone_ticks`` ``[begin, end)`` is a declared boundary in the same tick
    basis as the document events: a hard limit that derived material must
    respect. ``hypotheses`` (optional) are analytic expectations to test
    against the existing formal observations, never boundaries; an invalid
    zone or a non-mapping ``hypotheses`` refuses the plan explicitly.
    """
    if not isinstance(plan, dict):
        return {'status': 'refused', 'reasons': ['invalid_development_plan']}
    zone = plan.get('zone_ticks')
    if not (isinstance(zone, (list, tuple)) and len(zone) == 2
            and all(isinstance(x, int) and not isinstance(x, bool) for x in zone)
            and 0 <= zone[0] < zone[1]):
        return {'status': 'refused', 'reasons': ['invalid_zone_ticks']}
    hypotheses = plan.get('hypotheses')
    if hypotheses is None:
        hypotheses = {}
    if not isinstance(hypotheses, dict):
        return {'status': 'refused', 'reasons': ['invalid_plan_hypotheses']}
    return {'status': 'valid', 'zone_ticks': [zone[0], zone[1]], 'hypotheses': hypotheses}


def _zone_objections(materialized, zone_ticks):
    objections = []
    for n in materialized['derived']:
        if n['onset_tick'] < zone_ticks[0] or n['release_tick'] > zone_ticks[1]:
            objections.append({
                'kind': 'derived_outside_declared_zone', 'source': 'declared_boundary',
                'message': (f"derived event {n['id']} "
                            f"[{n['onset_tick']}, {n['release_tick']}) lies outside "
                            f"the declared zone {list(zone_ticks)}"),
                'derived_note_id': n['id'], 'derived_from': n.get('derived_from'),
                'onset_tick': n['onset_tick'], 'release_tick': n['release_tick'],
                'zone_ticks': list(zone_ticks)})
    return objections


def _formal_spans_valid(profiles_before, span_ticks):
    return (isinstance(span_ticks, (list, tuple)) and profiles_before is not None
            and len(span_ticks) == len(profiles_before)
            and all(isinstance(s, (list, tuple)) and len(s) == 2
                    and all(isinstance(x, int) and not isinstance(x, bool) for x in s)
                    and s[0] < s[1] for s in span_ticks))


def _profiles_after_development(profiles_before, span_ticks, derived):
    additions = [[] for _ in profiles_before]
    outside = []
    for n in derived:
        span = next((i for i, (begin, end) in enumerate(span_ticks)
                     if begin <= n['onset_tick'] < end), None)
        if span is None:
            outside.append(n)
        else:
            additions[span].append((n['onset_tick'], n['midi_key']))
    profiles = []
    for i, profile in enumerate(profiles_before):
        origin = span_ticks[i][0]
        merged = [(origin + tick, key) for tick, keys in profile for key in keys] + additions[i]
        profiles.append(attack_profile(merged, origin))
    return profiles, outside


def propose_motif_transformation(document, cell_event_ids, relation, *, locks=(),
                                 destination_start=None, derived_prefix='motif-derived',
                                 run_id='', base_revision_id='', proposal_id=None,
                                 clock_id='score-qn', plan=None, profiles_before=None,
                                 span_ticks=None):
    """Propose, never adopt, a bounded motif transformation on a selected cell.

    ``document`` is a canonical C08 ``MusicalDocument`` (payload ``events``
    with ``pitch``/``start``/``duration`` rationals, as produced by the
    bounded MIDI conversion). ``cell_event_ids`` selects the cell explicitly
    by document event identity; no motif is inventoried or searched.
    Selected events must be representable as one monophonic tick cell
    (known duration, integer ticks, ordered, non-overlapping,
    ``key_duration_ticks`` derived when absent).

    The result is an explicit ``Proposal`` whose patch only ``create``s the
    derived events, each carrying ``derived_from`` = its source event id.
    Locked material is left intact: a selected source event covered by a
    ``modify``/``move``/``delete`` (or parent structure) lock, an insert-
    locked derived id, or a non-uniform measured relation refuses the
    proposal with declared reasons; no partial patch is emitted. The source
    document is never mutated. This module does not adopt the proposal.

    With ``plan`` (see :func:`validate_development_plan`), the development is
    bounded by a local declared zone: derived material landing outside
    ``zone_ticks`` refuses the proposal with contextualized boundary
    objections and no patch. The plan's analytic hypotheses, when
    ``profiles_before``/``span_ticks`` (the existing formal span observations
    aligned on the same ticks) are supplied, are confronted with the formal
    axes recomputed after adding the derived attacks: a contradiction keeps
    the explicit proposal but marks it ``Feasibility.VIOLATED`` with
    contextualized objections, while untested hypotheses yield ``UNKNOWN``.
    Declared boundaries and analytic hypotheses stay in separate fields, and
    no form is inferred from the motifs alone (``asserted_form`` is None).
    Without ``plan`` the previous contract is unchanged.
    """
    from anamu.application.ids import new_id
    from anamu.application.model import Feasibility, Patch, PatchOp, Proposal

    events = [dict(e) for e in document.payload.get('events') or () if isinstance(e, dict)]
    by_id = {str(e.get('id')): e for e in events if e.get('id')}
    ids = [str(x) for x in cell_event_ids]
    refused = []
    if len(set(ids)) != len(ids) or any(i not in by_id for i in ids):
        return {'status': 'refused', 'reasons': ['cell_event_not_found']}
    ticks_per_quarter = document.payload.get('ticks_per_quarter')
    if not isinstance(ticks_per_quarter, int) or ticks_per_quarter <= 0:
        return {'status': 'refused', 'reasons': ['invalid_ticks_per_quarter']}
    plan_check = None
    if plan is not None:
        plan_check = validate_development_plan(plan)
        if plan_check['status'] != 'valid':
            return {'status': 'refused', 'reasons': plan_check['reasons']}
        if profiles_before is not None and not _formal_spans_valid(profiles_before, span_ticks):
            return {'status': 'refused', 'reasons': ['invalid_formal_spans']}
    cell = []
    for event_id in ids:
        event = by_id[event_id]
        span = _document_event_ticks(event, ticks_per_quarter)
        if span is None:
            refused.append(f"event_not_representable:{event_id}")
            continue
        start, length = span
        cell.append({'id': event_id, 'midi_key': event.get('pitch'),
                     'onset_tick': start, 'release_tick': start + length,
                     'key_duration_ticks': length})
    if refused:
        return {'status': 'refused', 'reasons': refused}
    cell.sort(key=lambda n: (n['onset_tick'], n['id']))
    lock_hits = []
    for lock in locks:
        lock_id = str(lock.get('lock_id', ''))
        targets = {str(x) for x in lock.get('target_ids') or ()}
        effects = set(lock.get('effects') or ('modify', 'delete'))
        for event_id in ids:
            if event_id in targets and effects & {'modify', 'move', 'delete'}:
                lock_hits.append({'event_id': event_id, 'lock_id': lock_id,
                                  'effects': sorted(effects & {'modify', 'move', 'delete'})})
    materialized = apply_motif_transformation(cell, relation,
                                              destination_start=destination_start,
                                              derived_prefix=derived_prefix)
    if materialized['status'] != 'materialized':
        return {'status': 'refused', 'reasons': [materialized['reason']],
                'source_id': materialized.get('source_id')}
    if plan_check is not None:
        zone_objections = _zone_objections(materialized, plan_check['zone_ticks'])
        if zone_objections:
            return {'status': 'refused', 'reasons': ['outside_declared_zone'],
                    'objections': zone_objections,
                    'declared_boundaries': {'zone_ticks': plan_check['zone_ticks'],
                                            'epistemic_status': 'declared'},
                    'analytic_hypotheses': plan_check['hypotheses'],
                    'boundaries_respected': False, 'asserted_form': None,
                    'materialized': materialized, 'source_event_ids': list(ids)}
    derived_ids = [d['id'] for d in materialized['derived']]
    for lock in locks:
        targets = {str(x) for x in lock.get('target_ids') or ()}
        if 'insert' in (lock.get('effects') or ()) and targets & set(derived_ids):
            lock_hits.append({'event_id': sorted(targets & set(derived_ids))[0],
                              'lock_id': str(lock.get('lock_id', '')), 'effects': ['insert']})
    if lock_hits:
        return {'status': 'refused', 'reasons': ['locked_material'], 'lock_hits': lock_hits}
    if any(i in by_id for i in derived_ids):
        return {'status': 'refused', 'reasons': ['derived_id_collision']}
    confrontation = None
    formal_objections = []
    feasibility = Feasibility.SATISFIED
    extra_limits = []
    if plan_check is not None:
        if profiles_before is not None:
            profiles_after, outside_spans = _profiles_after_development(
                profiles_before, span_ticks, materialized['derived'])
            axes_after, returns_after = describe_spans(profiles_after)
            confrontation = confront_development_plan(
                axes_after, returns_after, plan_check['hypotheses'], span_ticks=span_ticks)
            confrontation.update({'axes_after': axes_after, 'returns_after': returns_after})
            formal_objections = list(confrontation['objections'])
            for n in outside_spans:
                formal_objections.append({
                    'kind': 'derived_outside_formal_spans', 'source': 'analytic_hypothesis',
                    'message': (f"derived event {n['id']} at tick {n['onset_tick']} "
                                f"is covered by no formal span, so the plan hypotheses "
                                f"cannot be confronted there"),
                    'derived_note_id': n['id'], 'derived_from': n.get('derived_from'),
                    'onset_tick': n['onset_tick']})
            if formal_objections:
                feasibility = Feasibility.VIOLATED
        elif plan_check['hypotheses']:
            feasibility = Feasibility.UNKNOWN
            extra_limits.append('plan hypotheses not tested: no formal span profiles supplied')
    ops = []
    for source, derived in zip(cell, materialized['derived']):
        source_event = by_id[source['id']]
        fields = {'pitch': derived['midi_key'],
                  'start': [Fraction(derived['onset_tick'], ticks_per_quarter).numerator,
                            Fraction(derived['onset_tick'], ticks_per_quarter).denominator],
                  'duration': [Fraction(derived['key_duration_ticks'], ticks_per_quarter).numerator,
                               Fraction(derived['key_duration_ticks'], ticks_per_quarter).denominator],
                  'voice': source_event.get('voice', 'unattributed'),
                  'spelling': source_event.get('spelling', 'unknown'),
                  'clock_id': source_event.get('clock_id', clock_id),
                  'derived_from': derived['derived_from']}
        if isinstance(source_event.get('velocity'), int):
            fields['velocity'] = source_event['velocity']
        if isinstance(source_event.get('source_channel'), int):
            fields['source_channel'] = source_event['source_channel']
        ops.append(PatchOp(action='create', target_id=derived['id'], fields=fields,
                           derived_from=derived['derived_from']))
    preconditions = (f"cell:{','.join(ids)}",
                     f"sign:{materialized['pitch_affine_sign']}",
                     f"offset:{materialized['pitch_affine_offset']}",
                     f"time_scale:{materialized['uniform_time_scale']}")
    limits = ['bounded explicit proposal: no adoption, no search over motifs',
              'measured non-uniform gap ratios are refused, not approximated']
    parameters = {'pitch_affine_sign': materialized['pitch_affine_sign'],
                  'pitch_affine_offset': materialized['pitch_affine_offset'],
                  'uniform_time_scale': materialized['uniform_time_scale'],
                  'source_event_ids': list(ids),
                  'derived_event_ids': derived_ids,
                  'invariants': materialized['invariants']}
    if plan_check is not None:
        preconditions += (f"declared_zone_ticks:{plan_check['zone_ticks']}",)
        limits += ['declared zone boundaries are hard limits',
                   'analytic hypotheses are tested against formal observations, not boundaries',
                   'no form is inferred from motifs alone']
        parameters.update({
            'declared_boundaries': {'zone_ticks': plan_check['zone_ticks'],
                                     'epistemic_status': 'declared'},
            'analytic_hypotheses': plan_check['hypotheses'],
            'formal_objections': formal_objections,
            'asserted_form': None})
    limits += extra_limits
    patch = Patch(patch_id=new_id('patch'), base_revision_id=base_revision_id, ops=tuple(ops),
                  preconditions=preconditions,
                  expected_effects=('motif_transformation', 'derived_events_create_only',
                                    'source_events_intact'))
    proposal = Proposal(proposal_id=proposal_id or new_id('proposal'),
                        run_id=run_id or new_id('run'),
                        base_revision_id=base_revision_id, feasibility=feasibility,
                        patch=patch, limits=tuple(limits), parameters=parameters)
    result = {'status': 'proposed', 'proposal': proposal, 'patch': patch,
              'materialized': materialized, 'source_event_ids': list(ids)}
    if plan_check is not None:
        result.update({
            'declared_boundaries': {'zone_ticks': plan_check['zone_ticks'],
                                    'epistemic_status': 'declared'},
            'analytic_hypotheses': plan_check['hypotheses'],
            'boundaries_respected': True,
            'formal_objections': formal_objections,
            'confrontation': confrontation,
            'asserted_form': None})
    return result


def cycle_observations(rows):
    """Use existing rhythmic grid observations, including GM percussion layers."""
    groups = defaultdict(list)
    for row in rows:
        layer = row['source_layer']
        key = (row['meter_anchor_tick'],row['span_ticks'][1]-row['span_ticks'][0],
               layer['track'],layer['channel'],layer['gm_percussion_key'])
        groups[key].append(row)
    for (_,period,*_), items in groups.items():
        items.sort(key=lambda r:r['span_ticks'][0])
        # Do not bridge missing/empty cycles or meter changes.
        for _, run in groupby(enumerate(items),key=lambda x:x[1]['bar_index_in_meter_region']-x[0]):
            selected = [r for _,r in run]
            profiles = [[a['onset_tick']-r['span_ticks'][0] for a in r['attacks']] for r in selected]
            relation = cyclic_process(profiles,period)
            if relation is None:
                continue
            yield dict(relation, source_layer=selected[0]['source_layer'],
                       span_ticks=[selected[0]['span_ticks'][0],selected[-1]['span_ticks'][1]],
                       cycle_note_ids=[[a['note_id'] for a in r['attacks']] for r in selected])
