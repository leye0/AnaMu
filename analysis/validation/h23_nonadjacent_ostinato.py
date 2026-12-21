"""H23 native walkthrough: nonadjacent occurrences of an exact repeated cell.

Runs the existing written-counterpoint analysis on the pinned BWV 846-849
inputs of ``c14_native.py`` and reports, per case, the grouped disjoint
nonadjacent occurrences built by ``voice_support_context`` from maximal
recurrences: recorded pitches and attack offsets per occurrence, gaps between
occurrences, coexisting other-parts pitch-class collections and their distinct
count per occurrence (repetition carries no formal function), plus the
counter-cases -- single-pitch reattacks stay stationary supports, adjacent
chains stay in ``repeated_supports``, and overlapping or collapsed candidates
are excluded rather than counted as independent occurrences.

Invariants are rechecked here from the emitted groups and any violation raises.
This is a musical walkthrough on written entries, not a unit-test suite.
"""
from collections import Counter
from copy import deepcopy
from hashlib import sha1
from pathlib import Path
from tempfile import TemporaryDirectory
from urllib.request import urlopen
import json
import subprocess
import sys
from pathlib import Path as _Path
sys.path.insert(0, str(_Path(__file__).resolve().parents[1]))
from anamu_analysis.run_workspace import run_tempdir as _run_tempdir
from anamu_analysis.score_counterpoint_report import analyse_counterpoint_score

REV = '5095752e0503c63663f28f4b8d21a5b6ea081a08'
CASES = [
    ('wtc1f01.krn', '3070752d4acc73f654f21e44ce11b4c9831e07b9'),
    ('wtc1f02.krn', '4d273662cf70443b94392e69cc95c5d731e1e507'),
    ('wtc1f03.krn', 'fc22a8a33080e381d1630f48778b61f9ce60df28'),
    ('wtc1f04.krn', '3008416080f634bb983abc401035ebf6e4de98d8'),
]


def emit(value):
    print(json.dumps(value, ensure_ascii=False), flush=True)


def _trim(group):
    """Copy an example group with bounded context phases and seed pairs."""
    group = deepcopy(group)
    group['seed_maximal_pairs'] = group['seed_maximal_pairs'][:5]
    for occ in group['occurrences']:
        gap = occ.get('gap_to_previous')
        if gap is not None:
            gap['intervening_note_ids'] = gap['intervening_note_ids'][:5]
        context = occ.get('coexisting_context')
        if context:
            phases = context['phases']
            selected = phases[:3]
            for phase in phases:
                if phase['other_harmonic_readings'] and phase not in selected:
                    selected.append(phase)
                    if len(selected) >= 8:
                        break
            context['phases'] = selected
            context['phase_count'] = len(phases)
    return group


def _check(groups):
    """Recheck the acceptance invariants on emitted groups; count violations."""
    violations = Counter()
    for group in groups:
        occs = group['occurrences']
        if len(set(group['cell_keys'])) < 2:
            violations['single_pitch_cell'] += 1
        if group['formal_function'] != 'not_established':
            violations['formal_function_assigned'] += 1
        if group['span_ticks'] != [occs[0]['span_ticks'][0], occs[-1]['span_ticks'][1]]:
            violations['group_span'] += 1
        intervals = [(o['run_start_index'], o['run_end_index_exclusive']) for o in occs]
        if any(b[0] < a[1] for a, b in zip(intervals, intervals[1:])):
            violations['overlapping_occurrences'] += 1
        starts = [o['run_start_index'] for o in occs]
        if len(starts) != len(set(starts)):
            violations['duplicate_occurrence_start'] += 1
        for i, occ in enumerate(occs):
            if occ['midi_keys'] != group['cell_keys']:
                violations['recorded_pitches_differ'] += 1
            if occ['attack_offsets_ticks'] != group['attack_offsets_ticks']:
                violations['attack_offsets_differ'] += 1
            if occ['pitch_offset_semitones'] != 0:
                violations['nonzero_pitch_offset_literal'] += 1
            if len(occ['gate_durations_ticks']) != group['cell_attacks']:
                violations['gate_duration_count'] += 1
            if occ['other_collection_count'] != len({tuple(c) for c in occ['other_pitch_class_collections']}):
                violations['other_collection_count_mismatch'] += 1
            if occ['function'] != 'not_established':
                violations['occurrence_function_assigned'] += 1
            if i and (occ['gap_to_previous'] is None or occ['gap_to_previous']['adjacent']):
                violations['adjacent_consecutive_occurrences'] += 1
    return violations


def main():
    emit({'checkout': subprocess.check_output(['git', 'rev-parse', 'HEAD'], text=True).strip(),
          'scope': 'H23 nonadjacent ostinato occurrences over written frames (BWV 846-849 inputs of c14_native.py)'})
    with _run_tempdir('h23-nonadjacent-ostinato') as tmp:
        for name, digest in CASES:
            with urlopen('https://raw.githubusercontent.com/humdrum-tools/bach-wtc-fugues/' + REV + '/kern/' + name, timeout=30) as response:
                raw = response.read()
            if sha1(b'blob ' + str(len(raw)).encode() + b'\0' + raw).hexdigest() != digest:
                raise ValueError('Source blob mismatch: ' + name)
            path = Path(tmp) / name
            path.write_bytes(raw)
            report = analyse_counterpoint_score(path)
            relation = next(o['candidate_interpretations'][0] for o in report['observations']
                            if o['kind'] == 'written_counterpoint_in_entry_context')
            support = relation['voice_support_context']
            groups = support['nonadjacent_repeated_supports']
            violations = _check(groups)
            if violations:
                raise ValueError(f'{name}: invariant violations {dict(violations)}')
            counts = Counter()
            counts['nonadjacent_groups'] += len(groups)
            counts['occurrences'] += sum(g['occurrence_count'] for g in groups)
            counts['groups_all_durations_equal'] += sum(g['durations_equal'] for g in groups)
            counts['groups_with_changing_other_collections'] += sum(
                g['distinct_other_collection_count'] > 1 for g in groups)
            counts['occurrences_with_changing_other_collections'] += sum(
                o['other_collection_count'] > 1 for g in groups for o in g['occurrences'])
            counts['occurrences_without_coexisting_context'] += sum(
                o['coexisting_context'] is None for g in groups for o in g['occurrences'])
            counts['overlapping_candidates_excluded'] += sum(
                len(g['overlapping_candidate_starts_excluded']) for g in groups)
            counts['adjacent_candidates_collapsed'] += sum(
                len(g['adjacent_candidate_starts_collapsed']) for g in groups)
            counts['cell_attacks_max'] = max((g['cell_attacks'] for g in groups), default=0)
            counter = Counter()
            counter['stationary_supports'] += len(support['stationary_supports'])
            counter['single_pitch_contiguous_reattacks'] += sum(
                x['support_type'] == 'contiguous_reattacks' for x in support['stationary_supports'])
            counter['single_held_events'] += sum(
                x['support_type'] == 'single_held_event' for x in support['stationary_supports'])
            counter['adjacent_repeated_supports'] += len(support['repeated_supports'])
            counter['nonadjacent_groups_single_pitch'] += sum(
                len(set(g['cell_keys'])) < 2 for g in groups)
            examples = sorted(groups, key=lambda g: (-g['cell_attacks'], -g['occurrence_count'], g['span_ticks']))[:3]
            emit({'case': name,
                  'events': sum(len(ns) for ns in report['score']['spines'].values()),
                  'counts': dict(counts),
                  'invariant_violations': dict(violations),
                  'counter_cases': dict(counter),
                  'blocked_runs': support['nonadjacent_recurrence_scope']['blocked_runs'],
                  'examples': [_trim(g) for g in examples]})


if __name__ == '__main__':
    main()
