"""H29 follow-up: declared hierarchy vs written tonal regions (score_ticks).

Read-only native score route on the pinned written sources of
``h27_external_written`` (Git-blob verified by ``load``; literal written
pass only on a playback-navigation refusal, exactly as h27). No corpus is
committed, no MIDI/symbol/role/accompaniment is fabricated.

For every readable source with declared symbols, the integrated
``score_notation_context`` route is run (modest sources only, the h27
<=500 pitched-frame guard) and the ``declared_harmonic_hierarchy``
finding is examined:

- every declared dominant destination of the harmonic-only, terminal-head
  and metric readings is accounted for: either linked to a written
  ``tonal_region_paths`` destination of the same target/mode overlapping
  the declared head (region span overlapping the dependent), or declared
  ``without_correspondence`` with a named reason;
- the three readings stay distinct alternatives, metric unpromoted;
- absence of explicit simultaneous written notes on distinct source lines
  is reported in the output as a source limit, never as a refutation.

The run is a positive explicit witness when it emits at least one
co-located candidate link, or a negative explicit witness when an
accompanied source (explicit simultaneous written notes) yields only
``without_correspondence`` destinations under the stated criteria. Named
invariant failures exit non-zero. This is not a test suite.
"""
import json
import os
import sys
import tempfile
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from anamu_analysis.run_workspace import resolve_run_root as _resolve_run_root, run_tempdir as _run_tempdir
from h27_external_written import load, written_pass, SOURCES, REV, EWLD, EWLD_REV  # noqa: E402

from anamu_analysis.notation_relations import analyze_score_notation  # noqa: E402
from anamu_analysis.harmony_symbols import symbol_contexts  # noqa: E402
from anamu_analysis.detectors import score_notation_context  # noqa: E402

FAILURES = []


def fail(reason):
    FAILURES.append(reason)


def dominant_count(tree):
    if not tree or not tree.get('children'):
        return 0
    here = tree.get('relation') in ('dominant_ordinary', 'dominant_tritone_substitute')
    return int(here) + sum(dominant_count(c) for c in tree['children'])


def overlap(a, b):
    return a[0] < b[1] and b[0] < a[1]


def read_score(raw):
    with _run_tempdir('h29-hierarchy-tonal-regions') as tmp:
        p = Path(tmp) / 'score.musicxml'
        p.write_bytes(raw)
        try:
            return analyze_score_notation(p), 'native_original_xml'
        except ValueError as e:
            if 'Nonlinear playback navigation' not in str(e):
                raise
            linear, _removed = written_pass(raw)
            p.write_bytes(linear)
            return analyze_score_notation(p), 'linear_written_pass_no_repeat_expansion'


def examine(label, report):
    findings = score_notation_context(report)
    declared = [f for f in findings if f['kind'] == 'declared_harmonic_hierarchy']
    if len(declared) == 0:
        # Symbols exist but no scope reaches a hierarchy (e.g. fewer than
        # two symbols in every part/staff scope): an abstention, not a
        # confrontation failure.
        return {'abstention': 'symbols_present_no_declared_hierarchy_scope'}
    if len(declared) != 1:
        fail(f'hierarchy_finding_count:{label}:{len(declared)}')
        return None
    finding = declared[0]
    hierarchies = finding['candidate_interpretations']
    row = {
        'id': label,
        'coordinate_system': 'score_ticks',
        'pitched_frames': len(report['pitched_frames']),
        'hierarchy_scopes': len(hierarchies),
        'tonal_region_destination_counts': finding['observed'].get('tonal_region_destination_counts', {}),
        'tonal_region_link_count': finding['observed'].get('tonal_region_link_count', 0),
        'tonal_region_without_correspondence_count': finding['observed'].get(
            'tonal_region_without_correspondence_count', 0),
        'tonal_region_reason_counts': finding['observed'].get('tonal_region_reason_counts', {}),
        'tonal_region_accompaniment_status_counts': finding['observed'].get(
            'tonal_region_accompaniment_status_counts', {}),
        'tonal_region_convergence_counts': finding['observed'].get(
            'tonal_region_convergence_counts', {}),
        'example_links': [],
        'example_without_correspondence': [],
    }
    if 'harmony.tonal_installation_evidence' not in finding['concept_ids']:
        fail(f'tonal_region_concept_missing:{label}')
    limits_text = ' '.join(finding.get('not_established', []))
    if 'not a refutation of the declared hierarchy' not in limits_text:
        fail(f'source_limit_not_in_finding_limits:{label}')
    for h in hierarchies:
        comp = h.get('tonal_region_comparison')
        if comp is None:
            fail(f'tonal_region_comparison_missing:{label}')
            continue
        policies = {p['policy']: p for p in comp['policies']}
        # Distinct readings preserved whenever the source reading exists.
        expected = {'harmonic_only'}
        if h.get('alternatives'):
            expected.add('harmonic_only')
        if h.get('terminal_head_policy'):
            expected.add('terminal_head')
        if (h.get('metric_policy') or {}).get('alternatives'):
            expected.add('metric')
        if set(policies) != expected:
            fail(f'policy_set:{label}:{sorted(policies)}!={sorted(expected)}')
        trees = {
            'harmonic_only': h['alternatives'][0]['tree'] if h.get('alternatives') else None,
            'terminal_head': h['terminal_head_policy']['tree'] if h.get('terminal_head_policy') else None,
            'metric': (h['metric_policy']['alternatives'][0]['tree']
                       if (h.get('metric_policy') or {}).get('alternatives') else None),
        }
        for policy, prow in policies.items():
            if prow.get('promoted') != (policy == 'harmonic_only'):
                fail(f'metric_promoted:{label}:{policy}:{prow.get("promoted")}')
            recount = dominant_count(trees.get(policy))
            if recount != len(prow['destinations']):
                fail(f'destination_accounting:{label}:{policy}:{len(prow["destinations"])}!={recount}')
            for d in prow['destinations']:
                if d['without_correspondence_is_refutation'] is not False:
                    fail(f'without_is_refutation:{label}:{policy}')
                if d['status'] == 'co_located_candidate_not_same_support':
                    if d['reason'] is not None or not d['regional_links']:
                        fail(f'link_status_inconsistent:{label}:{policy}')
                    for link in d['regional_links']:
                        if link['target_pc'] != d['target_pc'] or link['mode'] != d['mode']:
                            fail(f'link_target_mode:{label}:{policy}')
                        if not overlap(link['destination_support_span_ticks'], d['head_span_ticks']):
                            fail(f'link_head_overlap:{label}:{policy}')
                        if not overlap(link['region_span_ticks'], d['dependent_span_ticks']):
                            fail(f'link_dependent_overlap:{label}:{policy}')
                        if len(row['example_links']) < 3:
                            row['example_links'].append({
                                'policy': policy, 'target_pc': d['target_pc'], 'mode': d['mode'],
                                'head_span_ticks': d['head_span_ticks'],
                                'region_index': link['region_index'],
                                'destination_arrival_ticks': link['destination_arrival_ticks'],
                                'status': link['status']})
                elif d['status'] == 'without_correspondence':
                    if d['reason'] is None or d['regional_links']:
                        fail(f'without_status_inconsistent:{label}:{policy}')
                    if len(row['example_without_correspondence']) < 3:
                        row['example_without_correspondence'].append({
                            'policy': policy, 'target_pc': d['target_pc'], 'mode': d['mode'],
                            'reason': d['reason'], 'head_span_ticks': d['head_span_ticks']})
                else:
                    fail(f'unknown_destination_status:{label}:{policy}:{d["status"]}')
        if comp['accompaniment_status'] == 'no_explicit_accompaniment_established':
            joined = ' '.join(comp['source_limits'])
            if 'not_a_refutation_of_the_declared_hierarchy' not in joined:
                fail(f'accompaniment_source_limit_missing:{label}')
            if any(d['status'] == 'without_correspondence'
                   for p in comp['policies'] for d in p['destinations']):
                if comp['symbol_accompaniment_convergence'] == 'explicit_without_correspondence_under_stated_target_mode_overlap_criteria':
                    fail(f'melodic_without_claimed_explicit_negative:{label}')
    return row


def main():
    _rt = os.environ.get('RUNNER_TEMP', '').strip()
    out = (Path(_rt) if _rt else _resolve_run_root() / 'anamu-runs') / 'h29-hierarchy-tonal-regions'
    out.mkdir(parents=True, exist_ok=True)
    sources = [(label, 'music21/corpus/' + path, blob, 'cuthbertLab/music21', REV)
               for label, path, blob in SOURCES]
    sources += [(label, path, blob, '00sapo/OpenEWLD', EWLD_REV) for label, path, blob in EWLD]
    results = []
    for label, path, blob, repo, revision in sources:
        row = {'id': label, 'source_blob': blob, 'coordinate_system': 'score_ticks'}
        try:
            raw, url = load(path, blob, repo, revision)
            row['source_url'] = url
            report, mode = read_score(raw)
            row['read_mode'] = mode
            symbols = symbol_contexts(report)
            row['symbol_count'] = len(symbols)
            row['pitched_frames'] = len(report['pitched_frames'])
            if not symbols:
                row['status'] = 'abstained_no_declared_symbols'
            elif len(report['pitched_frames']) > 500:
                row['status'] = 'abstained_frame_budget_h27_guard'
            else:
                examined = examine(label, report)
                if examined is None:
                    row['status'] = 'executed_invariant_failure'
                elif 'abstention' in examined:
                    row.update(status='executed_abstention_no_hierarchy', **examined)
                else:
                    row.update(status='executed', **examined)
                    row.pop('pitched_frames', None)
                    row['pitched_frames'] = examined['pitched_frames']
        except Exception as e:  # unreadable pinned source: abstention, never repaired
            row.update(status='abstained_unreadable', reason=type(e).__name__ + ': ' + str(e))
        print(json.dumps(row, ensure_ascii=False), flush=True)
        results.append(row)
    (out / 'execution.json').write_text(json.dumps(results, ensure_ascii=False, indent=2))
    executed = [r for r in results if r.get('status') == 'executed']
    totals = {
        'destination_counts': dict(Counter(
            k for r in executed for k, v in r['tonal_region_destination_counts'].items()
            for _ in range(v))),
        'link_count': sum(r['tonal_region_link_count'] for r in executed),
        'without_correspondence_count': sum(
            r['tonal_region_without_correspondence_count'] for r in executed),
        'reason_counts': dict(Counter(
            k for r in executed for k, v in r['tonal_region_reason_counts'].items()
            for _ in range(v))),
        'accompaniment_status_counts': dict(Counter(
            k for r in executed for k, v in r['tonal_region_accompaniment_status_counts'].items()
            for _ in range(v))),
        'convergence_counts': dict(Counter(
            k for r in executed for k, v in r['tonal_region_convergence_counts'].items()
            for _ in range(v))),
    }
    explicit_negative_ids = [r['id'] for r in executed
                             if 'explicit_without_correspondence_under_stated_target_mode_overlap_criteria'
                             in r['tonal_region_convergence_counts']]
    positive_ids = [r['id'] for r in executed if r['tonal_region_link_count'] > 0]
    source_limit_ids = [r['id'] for r in executed
                        if 'not_established_no_explicit_accompaniment_in_source'
                        in r['tonal_region_convergence_counts']]
    attestation = {
        'pinned_source_count': len(results),
        'executed_with_hierarchies': [r['id'] for r in executed],
        'abstained_ids': [r['id'] for r in results if r.get('status') != 'executed'],
        'totals': totals,
        'positive_candidate_link_source_ids': positive_ids,
        'explicit_negative_witness_source_ids': explicit_negative_ids,
        'source_limit_abstention_source_ids': source_limit_ids,
        'coordinate_system': 'score_ticks',
        'midi_fabricated': False,
        'symbols_fabricated': False,
        'accompaniment_fabricated_on_melodic_lead_sheets': False,
        'metric_policy_promoted': False,
        'failures': FAILURES,
    }
    print('H29_HIERARCHY_TONAL_REGIONS_ATTESTATION ' + json.dumps(attestation, ensure_ascii=False), flush=True)
    (out / 'attestation.json').write_text(json.dumps(attestation, ensure_ascii=False, indent=2))
    if not executed:
        fail('no_executed_source_with_declared_hierarchy')
    if not positive_ids and not explicit_negative_ids:
        fail('no_positive_or_explicit_negative_witness')
    if not source_limit_ids:
        fail('no_source_limit_abstention_witness')
    if FAILURES:
        print('H29 hierarchy/tonal-regions validation FAILED: ' + '; '.join(FAILURES), file=sys.stderr)
        return 1
    attestation['status'] = 'complete'
    print('H29_HIERARCHY_TONAL_REGIONS_ATTESTATION ' + json.dumps(attestation, ensure_ascii=False), flush=True)
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
