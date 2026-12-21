"""Written harmonic overview (score_ticks) on pinned sources.

Reuses the h27 blueprint verbatim (``load`` with Git-blob verification,
``written_pass`` stripping only playback navigation, pinned source lists)
and feeds the ``score_notation_context`` observations of each readable
source to ``harmonic_overview(..., coordinates='score_ticks')``. No MIDI
is fabricated and no corpus byte is committed: sources are fetched at the
pinned revision, the blob is checked, and only derived summaries are
printed / written under ``$RUNNER_TEMP/h28-written-overview/``.

Per source the row reports ``summarize_overview`` (status, arrivals,
linked_formula_count, region_links, competing targets, blues windows,
limits) plus explicit basis counts. A jazz source is a positive witness
only when its score_ticks overview is ``conditional_overview`` with at
least one formula linked by base ``declared_symbol_formula`` whose idiom
name is ``ii_V_arrival`` or a turnaround (``I_vi_ii_V_I``). Sources
without such a link stay listed as explicit abstentions: no global key
is imposed (``harmonic_overview`` returns ``shared_endpoint_candidates``
only from first/last arrivals and scops carry ``function =
not_assigned``), and unreadable sources abstain with their reason.

Joplin, Maple Leaf Rag (music21 corpus, pinned blob, no declared
symbols, 579 written slices) is excluded from the integrated h27
detector run by its >500-slice guard, so this script reuses the same
existing written routes (``tonal_region_paths`` via
``written_tonal_installation_comparison`` and ``harmonic_phrase_hierarchy``)
through ``harmonic_overview`` in score_ticks. A positive literal link
for Joplin is a ``region_indices`` entry on an arrival — or,
equivalently, an arrival whose tick and center match a
``destination_arrivals`` entry of a written tonal installation
comparison. Such regional dates are conditional arrivals on a distinct
basis, never independent votes and never a global key. No symbol is
fabricated and no repeat is expanded: the h27 ``written_pass`` strips
navigation only, preserving every pitch, duration, tie and harmony, and
the removed navigation is reported per row.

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
from anamu_analysis.run_workspace import resolve_run_root as _resolve_run_root, run_tempdir as _run_tempdir
from h27_external_written import (  # noqa: E402
    load, written_pass, EWLD, EWLD_REV, SOURCES, REV)

from anamu_analysis.detectors import score_notation_context  # noqa: E402
from anamu_analysis.harmonic_overview import (  # noqa: E402
    harmonic_overview, summarize_overview)
from anamu_analysis.notation_relations import analyze_score_notation  # noqa: E402

POSITIVE_NAMES = {'ii_V_arrival', 'I_vi_ii_V_I'}

# Joplin, Maple Leaf Rag: pinned music21-corpus blob declared in h27
# SOURCES (no written symbols, 579 written slices). The music21 path is
# prefixed 'music21/corpus/' by the h27 run, as load() expects.
JOPLIN_LABEL = 'joplin-maple-leaf'
JOPLIN_REPO = 'cuthbertLab/music21'


def joplin_source():
    for label, path, blob in SOURCES:
        if label == JOPLIN_LABEL:
            return path, blob
    raise ValueError('joplin-maple-leaf missing from h27 SOURCES')


def read_score(raw):
    """Native read first; literal written pass only on navigation refusal."""
    with _run_tempdir('h28-written-overview') as tmp:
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


def overview_row(label, path, blob, repo, revision, load_path=None):
    row = {'id': label, 'source_blob': blob, 'source_revision': revision,
           'source_path': path, 'source_repository': repo,
           'coordinate_system': 'score_ticks'}
    try:
        raw, url = load(load_path or path, blob, repo, revision)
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
        # Literal written link audit: an arrival center linked to a
        # written tonal installation comparison. The tick and center must
        # match a destination_arrivals entry of that comparison exactly;
        # the comparison stays a separate regional basis, never a vote.
        literal_links = []
        for a in overview['arrivals']:
            for c in a['center_candidates']:
                for j in c['region_indices']:
                    comparison = overview['region_comparisons'][j]
                    literal_links.append({
                        'arrival_tick': a['tick'],
                        'center': {'pc': c['pc'], 'mode': c['mode']},
                        'region_index': j,
                        'destination_center': comparison['destination'],
                        'destination_ticks': comparison['destination_ticks'],
                        'reference_center': comparison['reference'],
                        'continuation': comparison['continuation'],
                        'bases': c['bases']})
        row['literal_region_links'] = literal_links
        row['literal_region_link_count'] = len(literal_links)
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
        row['competing_arrival_dates'] = summary['competing_arrival_dates']
        row['positive_witness'] = positive
        if positive:
            row['status'] = 'executed_positive'
        elif label == JOPLIN_LABEL and literal_links:
            # No declared symbols therefore no declared-symbol formula:
            # the positive literal evidence is the written regional
            # destination arrival itself, on its distinct basis.
            row['status'] = 'executed_positive_literal_region'
            row['positive_witness'] = True
            row['positive_basis'] = 'written_region_destination_arrival'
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
                   literal_region_links=[],
                   literal_region_link_count=0,
                   competing_arrival_dates=None,
                   navigation_scopes_all_not_assigned=True,
                   limits=['unreadable source: no overview computed'],
                   shared_endpoint_candidates=[],
                   positive_witness=False)
    return row


def main():
    _rt = os.environ.get('RUNNER_TEMP', '').strip()
    out = (Path(_rt) if _rt else _resolve_run_root() / 'anamu-runs') / 'h28-written-overview'
    out.mkdir(parents=True, exist_ok=True)
    results = []
    for label, path, blob in EWLD:
        row = overview_row(label, path, blob, '00sapo/OpenEWLD', EWLD_REV)
        print(json.dumps(row, ensure_ascii=False), flush=True)
        results.append(row)
    joplin_path, joplin_blob = joplin_source()
    joplin_row = overview_row(
        JOPLIN_LABEL, joplin_path, joplin_blob, JOPLIN_REPO, REV,
        load_path='music21/corpus/' + joplin_path)
    print(json.dumps(joplin_row, ensure_ascii=False), flush=True)
    results.append(joplin_row)
    (out / 'execution.json').write_text(
        json.dumps(results, ensure_ascii=False, indent=2))
    positives = [r['id'] for r in results if r.get('positive_witness')]
    abstentions = [r['id'] for r in results
                   if r['status'] not in (
                       'executed_positive', 'executed_positive_literal_region')]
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
        'joplin_literal_region_link_count': (
            joplin_row.get('literal_region_link_count', 0)),
        'joplin_literal_region_links': joplin_row.get('literal_region_links', []),
        'joplin_read_mode': joplin_row.get('read_mode'),
        'joplin_removed_navigation': joplin_row.get('removed_navigation'),
        'joplin_positive_basis': joplin_row.get('positive_basis'),
        'coordinate_system': 'score_ticks',
        'midi_fabricated': False,
        'symbols_fabricated': False,
        'repeat_expansion': False,
        'corpus_committed': False,
        'global_key_imposed': False,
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
    if joplin_row.get('status') != 'executed_positive_literal_region':
        raise SystemExit(
            'Joplin produced no positive literal written regional link: '
            + joplin_row.get('status', 'unknown'))
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
