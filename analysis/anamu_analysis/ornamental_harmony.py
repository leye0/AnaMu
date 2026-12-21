"""Compare local chromatic elaboration and wider harmonic return evidence."""
from .chromatic_relations import diminished_relations, augmented_sixth_relations, exact_neighbor_motif, pcs
from .harmonic_geometry import augmented_triad_context
from .reduction_relations import local_reductions, harmonic_return_spans
from .tonal_relations import collection, contextual_relations


def _is_augmented(frame):
    p = pcs(frame)
    return len(p) == 3 and p == collection(min(p), (0, 4, 8))


def _augmented_windows(frames):
    """Map each augmented *group middle* to its augmented context row.

    ``augmented_triad_context`` groups consecutive identical collections
    and reads immediate/later distinct collections from the group. The
    three-slice comparison below therefore windows on the group's last
    frame when the group starts the segment (as in MUTH-251/exemple.mid,
    where no preceding slice exists): the window is then
    [group last, next distinct, later distinct], still three contiguous
    slices, and both timings stay explicit. A singleton group in the
    segment interior windows on itself, as before.
    """
    spans = {(f['span'][0], f['span'][1]): j for j, f in enumerate(frames)}
    windows = {}
    for row in augmented_triad_context(frames):
        evidence = row['evidence']
        group = [f for f in evidence if _is_augmented(f)]
        if not group:
            continue
        # The group's own frames are the leading evidence frames carrying
        # the augmented collection; prior/next/later frames follow them.
        indices = [spans.get((f['span'][0], f['span'][1])) for f in group]
        indices = [j for j in indices if j is not None]
        if not indices:
            continue
        middle = indices[-1] if indices[0] == 0 else indices[-1]
        windows[middle] = row
    return windows


def _family_readings(frames, i, augmented_by_middle, reference_pc):
    """Every concurrent reading of the middle frame, each with its own timing.

    Diminished readings keep their immediate following-frame arrivals.
    Augmented readings keep immediate and one-distinct-collection-later
    arrivals; their immediate destination is the next *distinct*
    collection, not a repeated augmented frame. German-sixth and
    enharmonic dominant-seventh readings co-exist; the German reading
    keeps its following 6/4 / dominant compatibility and its
    one-further-frame dominant compatibility, the enharmonic reading
    keeps its own immediate target.
    """
    a, b, c = frames[i-1], frames[i], frames[i+1]
    readings = []
    diminished = diminished_relations(a, b, c)
    if diminished:
        readings.append({'family': 'diminished_seventh',
                         'readings': diminished,
                         'immediate_destinations': [r for r in diminished if r.get('arrival_modes')],
                         'deferred_destinations': []})
    augmented = augmented_by_middle.get(i)
    if augmented:
        immediate, deferred, per_root = [], [], []
        for ring in augmented['root_readings']:
            per_root.append({'root_pc': ring['root_pc'],
                             'observed_bass_intervals': ring.get('observed_bass_intervals', []),
                             'possible_destinations': ring.get('possible_destinations', []),
                             'immediate_destinations': ring.get('direct_arrivals', []),
                             'deferred_destinations': ring.get('later_arrivals', [])})
            immediate.extend(ring.get('direct_arrivals', []))
            deferred.extend(ring.get('later_arrivals', []))
        readings.append({'family': 'augmented_triad',
                         'readings': per_root,
                         'root_readings': augmented['root_readings'],
                         'immediate_destinations': immediate,
                         'deferred_destinations': deferred,
                         'immediate_basis': 'next_distinct_collection',
                         'deferred_basis': 'later_distinct_collection_only'})
    later = frames[i+2] if i + 2 < len(frames) else None
    german = augmented_sixth_relations(b, c, later, reference_pc)
    if german:
        ger = [r for r in german if r['relation'] == 'german_sixth_preparation_candidate']
        readings.append({'family': 'german_sixth_enharmonic',
                         'readings': german,
                         'immediate_destinations': ger,
                         'deferred_destinations': ger,
                         'immediate_basis': 'following_collection_and_lines',
                         'deferred_basis': 'later_dominant_compatible'})
    return readings


def ornamental_harmony_context(frames, hierarchy=None):
    """Relate existing chromatic, reduction and return evidence by frame identity.

    A repeated common pitch is not a held event. No reduction deletes notes.
    Only exact collections are examined: diminished sevenths, augmented
    triads and the enharmonic German-sixth/dominant-seventh pair. Every
    concurrent reading is retained; an exact neighbor motif is reported
    present or explicitly absent per family, never promoted to an
    ornamental function. Each row is annotated with its containment in the
    candidate phrase partitions of ``hierarchy`` (see
    ``phrase_containment_annotation``); without a hierarchy the annotation
    is explicitly ``unavailable`` and the row is still emitted.
    """
    local = list(local_reductions(frames))
    by_middle = {r['frame_indices'][1]: r for r in local}
    wider = list(harmonic_return_spans(frames, local))
    # Provisional reference centers, the same evidence the chromatic
    # detector passes to augmented_sixth_relations.
    refs = {r['edge_index']: r for r in contextual_relations(frames)}
    # Augmented context groups consecutive identical collections; window
    # on each group's last frame (see _augmented_windows) so the
    # three-slice comparison stays contiguous-span exact even when the
    # group opens the segment and has no preceding slice.
    augmented_by_middle = _augmented_windows(frames)
    middles = set(range(1, len(frames)-1)) | {
        j for j in augmented_by_middle
        if 0 < j < len(frames)-1}
    # A group opening the segment has its middle at index 0, hence no
    # preceding slice in the segment; its window is taken explicitly
    # below as the group's own three distinct collections.
    for i in sorted(middles):
        a, b, c = frames[i-1:i+2]
        if a['span'][1] != b['span'][0] or b['span'][1] != c['span'][0]:
            continue
        families = _family_readings(frames, i, augmented_by_middle,
                                     refs.get(i, {}).get('reference_center_pc'))
        if not families:
            continue
        yield _comparison_row(frames, i, a, b, c, families, by_middle, wider, hierarchy=hierarchy)
    for middle, aug_row in sorted(augmented_by_middle.items()):
        if middle != 0 or len(frames) < 3:
            continue
        # Opening group: window is [augmented, next distinct, later
        # distinct] reusing the existing context's own evidence frames.
        ev = aug_row['evidence']
        group = [f for f in ev if _is_augmented(f)]
        rest = [f for f in ev if f not in group]
        if len(rest) < 1:
            continue
        a = group[-1]
        b = rest[0]
        c = rest[1] if len(rest) > 1 else None
        if c is None or a['span'][1] != b['span'][0] or b['span'][1] != c['span'][0]:
            continue
        families = [{'family': 'augmented_triad',
                     'readings': [{'root_pc': r['root_pc'],
                                   'observed_bass_intervals': r.get('observed_bass_intervals', []),
                                   'possible_destinations': r.get('possible_destinations', []),
                                   'immediate_destinations': r.get('direct_arrivals', []),
                                   'deferred_destinations': r.get('later_arrivals', [])}
                                  for r in aug_row['root_readings']],
                     'root_readings': aug_row['root_readings'],
                     'immediate_destinations': [d for r in aug_row['root_readings'] for d in r.get('direct_arrivals', [])],
                     'deferred_destinations': [d for r in aug_row['root_readings'] for d in r.get('later_arrivals', [])],
                     'immediate_basis': 'next_distinct_collection',
                     'deferred_basis': 'later_distinct_collection_only',
                     'window_note': 'segment-opening augmented group; window is augmented, next distinct, later distinct'}]
        yield _comparison_row(frames, middle, a, b, c, families, by_middle, wider,
                              window_note='segment_opening_augmented_window', hierarchy=hierarchy)


def phrase_containment_annotation(row_span, hierarchy=None, return_spans=()):
    """Annotate containment of one ornamental row in candidate phrase partitions.

    Pure tick containment against the candidate partitions of
    ``harmonic_phrase_hierarchy.phrase_hierarchy`` and the nested
    ``reduction_relations.harmonic_return_spans`` of the same segment. Every
    alternative partition and every nested return span is retained as-is,
    including competing and non-nested partitions; containment alone never
    certifies a unique structural rank. ``global_tonality_and_phrase_hierarchy``
    stays ``not_established``. When no hierarchy is supplied the annotation is
    explicitly ``unavailable`` and the ornamental row is still emitted.
    """
    start, end = row_span
    returns = []
    for span in return_spans or ():
        rs, re_ = span['span_ticks']
        returns.append({'span_ticks': [rs, re_], 'target_pc': span.get('target_pc'),
                        'target_mode': span.get('target_mode'),
                        'containment': ('contained' if rs <= start and end <= re_
                                        else 'straddles' if start < re_ and rs < end
                                        else 'disjoint')})
    if hierarchy is None:
        return {'status': 'unavailable', 'reason': 'no_phrase_hierarchy_available',
                'row_span_ticks': [start, end], 'partitions': [], 'nested_returns': returns,
                'partition_relations': [],
                'global_tonality_and_phrase_hierarchy': 'not_established',
                'structural_rank': 'not_established'}
    partitions = []
    for alt in hierarchy.get('alternatives', []):
        cuts = [b['tick'] for b in alt.get('internal_boundaries', [])]
        unit_index = next((k for k, u in enumerate(alt.get('units', []))
                           if u['span_ticks'][0] <= start and end <= u['span_ticks'][1]), None)
        straddled = [t for t in cuts if start < t < end]
        contains = unit_index is not None
        partitions.append({'alternative_id': alt.get('id'), 'policies': list(alt.get('policies', [])),
                           'references': list(alt.get('references', [])),
                           'units_span_ticks': [list(u['span_ticks']) for u in alt.get('units', [])],
                           'cuts_ticks': cuts, 'containing_unit_index': unit_index,
                           'containing_unit_span_ticks': (list(alt['units'][unit_index]['span_ticks'])
                                                          if contains else None),
                           'containment': 'contained' if contains and not straddled
                           else 'straddles' if straddled else 'outside',
                           'straddled_cut_ticks': straddled,
                           'selection': alt.get('selection', 'not_established'),
                           'phrase_function': ('not_established' if not contains else
                                               alt['units'][unit_index].get('phrase_function', 'not_established'))})
    relations = [{'relation': r.get('relation'),
                  'alternative_ids': r.get('alternative_ids'),
                  'coarse_id': r.get('coarse_id'), 'fine_id': r.get('fine_id'),
                  'shared_cut_ticks': r.get('shared_cut_ticks'),
                  'exclusive_cut_ticks': r.get('exclusive_cut_ticks'),
                  'structural_dependency': r.get('structural_dependency', 'not_established')}
                 for r in hierarchy.get('partition_relations', [])]
    return {'status': 'annotated', 'row_span_ticks': [start, end],
            'hierarchy_span_ticks': list(hierarchy.get('span_ticks', [])),
            'partitions': partitions, 'nested_returns': returns,
            'partition_relations': relations,
            'global_tonality_and_phrase_hierarchy': hierarchy.get(
                'global_tonality_and_phrase_hierarchy', 'not_established'),
            'structural_rank': 'not_established'}


def _comparison_row(frames, i, a, b, c, families, by_middle, wider, window_note=None, hierarchy=None):
    diminished = next((f['readings'] for f in families if f['family'] == 'diminished_seventh'), [])
    readings_by_family = {f['family']: f for f in families}
    reduction = by_middle.get(i)
    motif = exact_neighbor_motif(a, b, c)
    neighbor = [r for r in diminished if r['relation'] == 'common_tone_diminished_neighbor_candidate']
    collection_neighbor = [r for r in diminished if r['relation'] == 'diminished_neighbor_collection_candidate']
    arrivals = [r for r in diminished if r.get('arrival_modes')]
    # Exact-neighbor motif presence/absence is stated per family: the
    # diminished family keeps its historical candidate when present;
    # augmented and German families share the same literal motif
    # test on the same three frames, reported, never promoted.
    motif_present = motif is not None
    neighbor_evidence_by_family = {}
    for name in readings_by_family:
        if name == 'diminished_seventh':
            neighbor_evidence_by_family[name] = neighbor
        else:
            neighbor_evidence_by_family[name] = [motif] if motif_present else []
    stable = []
    if a.get('lines') and b.get('lines') and c.get('lines'):
        ids = [f.get('line_note_ids') for f in (a, b, c)]
        for line in sorted(a['lines'].keys() & b['lines'].keys() & c['lines'].keys()):
            if a['lines'][line] != b['lines'][line] or b['lines'][line] != c['lines'][line]:
                continue
            event_ids = [d.get(line) for d in ids] if all(ids) else None
            stable.append({'line': line, 'key': b['lines'][line], 'note_ids': event_ids,
                           'event_continuity': ('one_note_event' if len(set(event_ids)) == 1 else 'multiple_note_events') if event_ids and all(x is not None for x in event_ids) else 'unknown'})
    enclosing = [{'span_ticks': r['span_ticks'], 'target_pc': r['target_pc'], 'target_mode': r['target_mode'],
                  'prior_anchor_indices': r['prior_anchor_indices'], 'dominant_index': r['dominant_index'],
                  'arrival_index': r['arrival_index'], 'dominant_tendency_evidence': r['dominant_tendency_evidence']}
                 for r in wider if r['prior_anchor_indices'][0] <= i-1 and i+1 <= r['arrival_index']]
    # Pattern names stay historical for the diminished family; for the
    # new families the same literal evidence is described without
    # claiming a neighbor/target function.
    has_deferred = any(f.get('deferred_destinations') for f in families)
    has_immediate = any(f.get('immediate_destinations') for f in families)
    if neighbor and arrivals:
        pattern = 'both_neighbor_and_target'
    elif neighbor:
        pattern = 'neighbor_return'
    elif collection_neighbor and arrivals:
        pattern = 'both_neighbor_and_target_collection_level'
    elif collection_neighbor:
        pattern = 'neighbor_return_collection_level'
    elif arrivals:
        pattern = 'different_target'
    elif has_immediate or has_deferred:
        pattern = 'different_target'
    elif motif_present:
        pattern = 'neighbor_return'
    else:
        pattern = 'unresolved'
    row = {'relation': 'chromatic_elaboration_function_comparison', 'span_ticks': [a['span'][0], c['span'][1]],
           'middle_frame_index': i, 'frame_evidence': [a, b, c],
           'common_pitch_classes_all_three': sorted(set(k % 12 for k in a['keys']) & set(k % 12 for k in b['keys']) & set(k % 12 for k in c['keys'])),
           'stable_registered_lines': stable, 'diminished_readings': diminished, 'local_reduction': reduction,
           'neighbor_evidence': neighbor, 'immediate_target_evidence': arrivals, 'enclosing_returns': enclosing,
           'local_evidence_pattern': pattern,
           'ornamental_function_and_structural_rank': 'not_established',
           'reading_families': families,
           'exact_neighbor_motif': {'present': motif_present,
                                      'motif': motif,
                                      'by_family': {name: {'present': bool(ev), 'evidence': ev}
                                                    for name, ev in neighbor_evidence_by_family.items()}},
                                     'window_note': window_note,
                                     'phrase_containment': phrase_containment_annotation(
                                         [a['span'][0], c['span'][1]], hierarchy, wider),
                                     'family_destinations': {name: {'immediate': f.get('immediate_destinations', []),
                                           'deferred': f.get('deferred_destinations', [])}
                                   for name, f in readings_by_family.items()}}
    if collection_neighbor:
        # Separate from the exact line return: no voice correspondence
        # is asserted at collection level.
        row['neighbor_evidence_collection_level'] = collection_neighbor
    if any(f.get('lines') is None for f in (a, b, c)) and not stable:
        row['stable_registered_lines_status'] = 'unavailable_line'
    return row
