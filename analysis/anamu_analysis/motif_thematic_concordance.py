"""Join written thematic comparisons to exact rewrite anchors, not thematic verdicts."""
from collections import Counter, defaultdict


def thematic_rewrite_concordance(variants, reports, max_links=100000):
    """Keep all same-start and shared-pair alternatives for each comparison.

    Reports are (observation index, report) pairs. Link indices address the
    original observations, including the reduction evidence carried by a row.
    An ordinal pair from the written comparison is supported only by the
    identical pair of source IDs; a common start alone is not corroboration.
    """
    if max_links < 1:
        raise ValueError('max_links must be positive')
    indexed = []
    availability = []
    for oi, report in reports:
        status = report['status']
        availability.append(dict(observation_index=oi, axis=report.get('axis'),
                                 status=status, reason=report.get('reason')))
        if status != 'observed':
            continue
        starts, pairs, data = defaultdict(list), defaultdict(list), []
        for ri, row in enumerate(report['relations']):
            key = (row['reference_id'], row['response_line'], row['pitch_sign'])
            anchors = {(a['reference_id'], a['response_id']): i
                       for i, a in enumerate(row['anchors'])}
            starts[key, row['response_span_ticks'][0]].append(ri)
            for pair in anchors:
                pairs[key, pair].append(ri)
            data.append(anchors)
        indexed.append((oi, report, starts, pairs, data))
    rows, counts, status_counts = [], Counter(), Counter()
    link_count = 0
    for vi, variant in enumerate(variants):
        for ci, cmp in enumerate(variant['comparisons']):
            key = (cmp['template_id'], variant['line'], cmp['pitch_affine_sign'])
            expected = list(zip(cmp['reference_note_ids'], cmp['note_ids']))
            expected_set = set(expected)
            links = []
            for oi, report, starts, pairs, data in indexed:
                same = set(starts.get((key, variant['start_tick']), ()))
                possible = set(same)
                for pair in expected:
                    possible.update(pairs.get((key, pair), ()))
                for ri in sorted(possible):
                    if link_count >= max_links:
                        return dict(status='blocked', reason='link_budget', max_links=max_links,
                                    reports=availability, comparison_count=None, link_count=None)
                    row = report['relations'][ri]
                    anchors = data[ri]
                    shared = [[i, anchors[pair]] for i, pair in enumerate(expected) if pair in anchors]
                    category = ('all_recognized_pairs' if len(shared)==len(expected)
                                else 'some_recognized_pairs' if shared
                                else 'same_start_only')
                    extra = [i for pair,i in anchors.items() if pair not in expected_set]
                    links.append(dict(observation_index=oi,relation_index=ri,
                        axis=report['axis'], classification=category,
                        same_start=ri in same, same_span=row['response_span_ticks']==cmp['span_ticks'],
                        response_span_ticks=row['response_span_ticks'],
                        shared_pair_offsets=shared, extra_anchor_offsets=extra,
                        missing_comparison_offsets=[i for i,pair in enumerate(expected) if pair not in anchors],
                        reduction_support_state=row.get('reduction_support',{}).get('state')))
                    link_count += 1
                    counts[category] += 1
            state = ('all_pairs_available' if any(l['classification']=='all_recognized_pairs' for l in links)
                     else 'partial_pairs_available' if any(l['shared_pair_offsets'] for l in links)
                     else 'same_start_only' if links else 'no_link_observed')
            status_counts[state] += 1
            rows.append(dict(variant_index=vi, comparison_index=ci, line=variant['line'],
                             start_tick=variant['start_tick'], template_id=cmp['template_id'],
                             relation=cmp['relation'], pitch_sign=cmp['pitch_affine_sign'],
                             recognized_pair_count=len(expected), state=state, links=links))
    return dict(status='observed', max_links=max_links, reports=availability,
                all_reports_observed=all(a['status']=='observed' for a in availability),
                comparison_count=len(rows), link_count=link_count, link_counts=dict(counts),
                comparison_counts=dict(status_counts), comparisons=rows,
                limits=['same source events, not independent confirmations',
                        'no link is not a rejection; budgets and search contracts differ',
                        'same start alone is not an alignment; shared pairs are exact identifiers',
                        'no inferred subject identity, function or unique edit history'])
