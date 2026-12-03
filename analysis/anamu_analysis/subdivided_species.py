"""Declared 2:1, 3:1 and 4:1 species profiles on explicit source lines."""
from .polyphonic_relations import rhythmic_roles
from .contrapuntal_relations import grid_position, BASS_CONSONANT
from .voice_leading import step
from .pair_motion import pair_motion_geometry, assess_motion_constraints, written_perfect_evidence


def evaluate_subdivided_species(lines, cantus_line, mobile_line, *, ratio,
                                weak_slots, basis='chromatic', ticks_per_quarter=480,
                                signatures=(), allow_terminal_one_to_one=False,
                                motion_constraints=()):
    """Separate anchor-relative slots from encoded meter; do not infer style.

    A dissonant weak slot is supported only by a contiguous, stepwise, same-
    direction passage between consonances. A terminal weak slot may resolve
    on the next contiguous coattack with its own anchor and consonance.
    Missing continuation remains unknown, not a manufactured resolution.
    The convention is deliberately limited to passing dissonance.
    """
    weak = set(weak_slots)
    motion_constraints = tuple(sorted(set(motion_constraints)))
    signatures = tuple(signatures)
    if ratio not in (2, 3, 4) or not weak <= set(range(1, ratio)):
        raise ValueError('Select ratio 2, 3 or 4 and zero-based noninitial weak slots')
    if cantus_line == mobile_line or basis not in ('chromatic', 'written'):
        raise ValueError('Select two distinct lines and interval basis')
    selected = {k: lines[k] for k in (cantus_line, mobile_line)}
    events = {}
    notes = {}
    for line, ns in selected.items():
        if not ns or any(n.get('kind', 'note') != 'note' for n in ns):
            raise ValueError('Select nonempty monophonic lines without chord barriers')
        if any(n['release_tick'] <= n['onset_tick'] for n in ns) or any(
                a['release_tick'] > b['onset_tick'] for a, b in zip(ns, ns[1:])):
            raise ValueError('Invalid or overlapping source notes')
        for n in ns:
            if n['id'] in notes:
                raise ValueError('Source note IDs must be unique')
            notes[n['id']] = n
            events.setdefault(n['onset_tick'], [[], []])[1].append((line, n))
            events.setdefault(n['release_tick'], [[], []])[0].append((line, n))
    active, frames = {}, []
    ticks = sorted(events)
    for t, end in zip(ticks, ticks[1:]):
        stops, starts = events[t]
        for line, n in stops:
            active.pop(line, None)
        for line, n in starts:
            active[line] = n
        frames.append({'span': [t, end], 'lines': {k: n['midi_key'] for k, n in active.items()},
                       'line_note_ids': {k: n['id'] for k, n in active.items()},
                       'line_note_spans': {k: [n['onset_tick'], n['release_tick']] for k, n in active.items()}})
    profiles = {p['anchor_note_id']: p for p in rhythmic_roles(frames)
                if p['anchor_line'] == cantus_line and p['mobile_line'] == mobile_line}
    rows = []
    def consonance(anchor, mobile):
        if basis == 'chromatic':
            return abs(anchor['midi_key'] - mobile['midi_key']) % 12 in BASS_CONSONANT, None
        if any(n.get('diatonic_index') is None for n in (anchor, mobile)):
            return None, None
        from .score_counterpoint import written_interval
        interval = written_interval(anchor, mobile)
        return (None if interval['family'] == 'unclassified' else interval['family'] == 'consonant'), interval
    def melodic_step(a, b):
        if basis == 'written':
            if any(n.get('diatonic_index') is None for n in (a, b)):
                return None
            if abs(a['diatonic_index'] - b['diatonic_index']) != 1:
                return False
        return step(b['midi_key'] - a['midi_key'])
    anchors = selected[cantus_line]
    mobile_by_onset = {n['onset_tick']: n for n in selected[mobile_line]}
    for index, anchor in enumerate(anchors):
        aid = anchor['id']
        p = profiles.get(aid)
        expected = 1 if (allow_terminal_one_to_one and index > 0 and index == len(anchors)-1 and p and p['attack_count'] == 1) else ratio
        if p is None:
            rows.append({'anchor_note_id': aid, 'span_ticks': [anchor['onset_tick'], anchor['release_tick']],
                         'status': 'incomplete_pair_coverage', 'outcome': 'undetermined'})
            continue
        regular = p['attack_count'] == expected and p['equal_subdivision']
        mobile_events = p['mobile_events']
        slots = []
        for i, event in enumerate(mobile_events):
            n = notes[event['note_id']]
            c, interval = consonance(anchor, n)
            slots.append(dict(event, slot=i if regular else None,
                              weak_slot=(i in weak and expected != 1) if regular else None,
                              metric=grid_position(event['entry_tick'], ticks_per_quarter, signatures),
                              consonant=c, written_interval=interval))
        for i, s in enumerate(slots):
            s['passing_evidence'] = None
            if s['consonant'] is True:
                s['outcome'] = 'consonant'
            elif s['consonant'] is None or not regular:
                s['outcome'] = 'undetermined'
            elif not s['weak_slot']:
                s['outcome'] = 'dissonance_on_required_consonance_slot'
            else:
                a, b = (notes[v['note_id']] for v in slots[i-1:i+1])
                if i+1 < len(slots):
                    c = notes[slots[i+1]['note_id']]
                    resolution_consonance = slots[i+1]['consonant']
                    resolution_anchor = anchor
                else:
                    resolution_anchor = anchors[index+1] if index+1 < len(anchors) else None
                    c = mobile_by_onset.get(b['release_tick'])
                    if (resolution_anchor is None or c is None or
                            resolution_anchor['onset_tick'] != anchor['release_tick'] or
                            c['onset_tick'] != resolution_anchor['onset_tick']):
                        s['outcome'] = 'boundary_resolution_not_established'
                        continue
                    resolution_consonance, _ = consonance(resolution_anchor, c)
                moves = [b['midi_key']-a['midi_key'], c['midi_key']-b['midi_key']]
                steps = [melodic_step(a, b), melodic_step(b, c)]
                endpoints = [slots[i-1]['consonant'], resolution_consonance]
                supported = None if None in steps or None in endpoints else all(steps) and all(endpoints) and moves[0]*moves[1] > 0
                s['passing_evidence'] = {'note_ids': [a['id'], b['id'], c['id']], 'moves_semitones': moves,
                                         'endpoint_consonances': endpoints, 'supported': supported,
                                         'resolution_anchor_id': resolution_anchor['id']}
                s['outcome'] = ('undetermined' if supported is None else 'supported_passing_dissonance' if supported else 'unsupported_weak_dissonance')
        outcomes = {s['outcome'] for s in slots}
        violated = not regular or bool(outcomes & {'dissonance_on_required_consonance_slot', 'unsupported_weak_dissonance'})
        unknown = bool(outcomes & {'undetermined', 'boundary_resolution_not_established'})
        rows.append(dict(p, expected_ratio=expected, regular=regular, slots=slots,
                         outcome='violated' if violated else 'undetermined' if unknown else 'satisfied_within_declared_profile'))
    outside = sorted({f['line_note_ids'][mobile_line] for f in frames
                      if mobile_line in f['lines'] and cantus_line not in f['lines']})
    motion = []
    # Compare structural coattacks on consecutive complete anchors only.
    for a, b in zip(rows, rows[1:]):
        if not a.get('regular') or not b.get('regular') or a['span_ticks'][1] != b['span_ticks'][0]:
            continue
        ids = [[r['anchor_note_id'], r['slots'][0]['note_id']] for r in (a,b)]
        pairs = [[notes[i] for i in side] for side in ids]
        g = pair_motion_geometry(*[[n['midi_key'] for n in side] for side in pairs])
        if basis == 'written' and all(n.get('diatonic_index') is not None for side in pairs for n in side):
            g.update(written_perfect_evidence(g, a['slots'][0]['written_interval'], b['slots'][0]['written_interval'],
                        *[[n['diatonic_index'] for n in side] for side in pairs]))
        assessment = assess_motion_constraints(g, motion_constraints, written=basis == 'written')
        motion.append({'note_ids': ids, 'geometry': g, 'assessment': assessment})
    statuses = {r['outcome'] for r in rows}
    if motion_constraints and len(motion) != len(rows)-1:
        statuses.add('undetermined')
    if any(m['assessment']['violated'] for m in motion):
        statuses.add('violated')
    if any(m['assessment']['undetermined'] for m in motion):
        statuses.add('undetermined')
    outcome = ('violated' if outside or 'violated' in statuses else 'undetermined' if 'undetermined' in statuses else 'satisfied_within_declared_profile')
    return {'relation': 'declared_subdivided_species', 'cantus_line': cantus_line, 'mobile_line': mobile_line,
            'ratio': ratio, 'weak_slots': sorted(weak), 'basis': basis,
            'allow_terminal_one_to_one': allow_terminal_one_to_one, 'anchor_profiles': rows,
            'mobile_without_anchor_note_ids': outside, 'structural_motion': motion,
            'motion_constraints': sorted(set(motion_constraints)), 'outcome': outcome,
            'historical_style_compliance': 'not_established'}
