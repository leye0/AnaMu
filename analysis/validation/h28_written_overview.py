"""Written harmonic overview (score_ticks) on pinned EWLD jazz lead sheets.

Reuses the h27 blueprint verbatim (``load`` with Git-blob verification,
``written_pass`` stripping only playback navigation, ``EWLD`` source list)
and feeds the ``score_notation_context`` observations of each readable
source to ``harmonic_overview(..., coordinates='score_ticks')``. No MIDI
is fabricated and no corpus byte is committed: sources are fetched at the
pinned revision, the blob is checked, and only derived summaries are
printed / written under ``$RUNNER_TEMP/h28-written-overview/``.

Per source the row reports ``summarize_overview`` (status, arrivals,
linked_formula_count, region_links, competing targets, blues windows,
limits) plus explicit basis counts. A source is a positive witness only
when its score_ticks overview is ``conditional_overview`` with at least
one formula linked by base ``declared_symbol_formula`` whose idiom name
is ``ii_V_arrival`` or a turnaround (``I_vi_ii_V_I``). Sources without
such a link stay listed as explicit abstentions: no global key is
imposed (``harmonic_overview`` returns ``shared_endpoint_candidates``
only from first/last arrivals and scops carry ``function =
not_assigned``), and unreadable sources abstain with their reason.

Score_ticks coordinates are kept separate from MIDI ticks throughout:
this script never builds a MIDI overview and never converts between the
two systems.
"""
import hashlib
import json
import os
import sys
import tempfile
from collections import Counter
from pathlib import Path

# Reuse h27 pinned loading / written pass without copying any corpus.
sys.path.insert(0, str(Path(__file__).resolve().parent))
from h27_external_written import load, written_pass, EWLD, EWLD_REV  # noqa: E402

from anamu_analysis.detectors import score_notation_context  # noqa: E402
from anamu_analysis.harmonic_overview import (  # noqa: E402
    harmonic_overview, summarize_overview)
from anamu_analysis.notation_relations import analyze_score_notation  # noqa: E402

REPO = '00sapo/OpenEWLD'
POSITIVE_NAMES = {'ii_V_arrival', 'I_vi_ii_V_I'}


def read_score(raw):
    """Native read first; literal written pass only on navigation refusal."""
    with tempfile.TemporaryDirectory() as tmp:
        p = Path(tmp) / 'score.musicxml'
        p.write_bytes(raw)
        try:
            return analyze_score_notation(p), 'native_original_xml', {}
        except ValueError as e:
            if 'Nonlinear playback navigation' not in str(e):
                raise
            linear, removed = written_pass(raw)
            p.write_bytes(linear)
            return (analyze_score_notation(p),
                    'linear_written_pass_no_repeat_expansion', removed)


def overview_row(label, path, blob):
    row = {'id': label, 'source_blob': blob, 'source_revision': EWLD_REV,
           'source_path': path, 'source_repository': REPO,
           'coordinate_system': 'score_ticks'}
    try:
        raw, url = load(path, blob, REPO, EWLD_REV)
        row['source_url'] = url
        row['xml_sha256'] = hashlib.sha256(raw).hexdigest()
        report, mode, removed = read_score(raw)
        row.update(read_mode=mode, removed_navigation=removed)
        score = report['score']
        observations = score_notation_context(report)
        overview = harmonic_overview(
            observations, score['end_tick'], score['ticks_per_quarter'],
            coordinates='score_ticks')
        summary = summarize_overview(overview)
        # Basis audit: a linked formula counts toward the acceptance only
        # through a declared_symbol_formula arrival reading.
        bases = Counter(r['basis'] for a in overview['arrivals']
                        for r in a['readings'])
        linked_names = sorted({
            overview['formulas'][j]['name']
            for a in overview['arrivals'] for c in a['center_candidates']
            for j in c['formula_indices']})
        positive = (
            summary['status'] == 'conditional_overview'
            and summary['linked_formula_count'] >= 1
            and bases.get('declared_symbol_formula', 0) >= 1
            and any(n in POSITIVE_NAMES for n in linked_names))
        row['overview_status'] = summary['status']
        row['overview'] = summary
        row['arrival_bases'] = dict(bases)
        row['linked_formula_names'] = linked_names
        row['formula_examples'] = overview['formulas'][:5]
        row['navigation_scopes_all_not_assigned'] = all(
            s['function'] == 'not_assigned'
            for s in overview['navigation_scopes'])
        row['limits'] = overview['limits']
        row['shared_endpoint_candidates'] = (
            overview['shared_endpoint_candidates'])
        row['positive_witness'] = positive
        if positive:
            row['status'] = 'executed_positive'
        elif summary['status'] == 'conditional_overview':
            # Readable score, but no ii-V / turnaround declared-symbol
            # link: explicit abstention for this idiom, never a key.
            row['status'] = 'executed_abstention_no_positive_idiom'
            row['abstention_reason'] = (
                'no declared_symbol_formula ii_V_arrival/turnaround link '
                'in score_ticks overview; no global key imposed')
        else:
            row['status'] = 'executed_abstention_no_harmonic_evidence'
            row['abstention_reason'] = (
                'score_ticks overview returned no_harmonic_evidence')
        row['ticks_per_quarter_score'] = score['ticks_per_quarter']
        row['end_tick_score'] = score['end_tick']
        row['pitched_frames'] = len(report['pitched_frames'])
    except Exception as e:  # unreadable source: abstention, never repaired
        row.update(status='abstained_unreadable',
                   reason=type(e).__name__ + ': ' + str(e),
                   overview_status=None,
                   overview=None,
                   arrival_bases={},
                   linked_formula_names=[],
                   formula_examples=[],
                   navigation_scopes_all_not_assigned=True,
                   limits=['unreadable source: no overview computed'],
                   shared_endpoint_candidates=[],
                   positive_witness=False)
    return row


def main():
    out = Path(os.environ.get('RUNNER_TEMP', tempfile.gettempdir())) \
        / 'h28-written-overview'
    out.mkdir(parents=True, exist_ok=True)
    results = []
    for label, path, blob in EWLD:
        row = overview_row(label, path, blob)
        print(json.dumps(row, ensure_ascii=False), flush=True)
        results.append(row)
    (out / 'execution.json').write_text(
        json.dumps(results, ensure_ascii=False, indent=2))
    positives = [r['id'] for r in results if r.get('positive_witness')]
    abstentions = [r['id'] for r in results
                   if r['status'] != 'executed_positive']
    attestation = {
        'pinned_sources': [{'id': r['id'], 'status': r['status'],
                             'source_blob': r['source_blob'],
                             'source_revision': r['source_revision'],
                             'source_path': r['source_path'],
                             'source_repository': r['source_repository']}
                            for r in results],
        'pinned_source_count': len(results),
        'positive_witness_ids': positives,
        'abstention_ids': abstentions,
        'coordinate_system': 'score_ticks',
        'midi_fabricated': False,
        'corpus_committed': False,
        'navigation_scopes_all_not_assigned': all(
            r.get('navigation_scopes_all_not_assigned', True)
            for r in results),
        'limits_visible_in_every_row': all(
            r.get('limits') for r in results),
    }
    print('H28_ATTESTATION ' + json.dumps(attestation, ensure_ascii=False),
          flush=True)
    (out / 'attestation.json').write_text(
        json.dumps(attestation, ensure_ascii=False, indent=2))
    if not positives:
        raise SystemExit(
            'No positive declared_symbol_formula ii_V/turnaround witness')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
