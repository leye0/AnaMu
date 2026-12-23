"""Source-attacked harmonic cycles and independently compared return axes.

The cycle relation accepts realizations, not a piece name or a target form.
It is equally usable to evaluate a proposed repeated progression. MIDI
adaptation preserves barriers, source partitions and competing chord readings.
"""
from collections import defaultdict
from bisect import bisect_left, bisect_right

from .melodic_relations import single_pitch_attack_runs, attack_contour
from .sonority_readings import chord_options
from .section_relations import regional_line_profile, common_preceding_suffix, key_down_gaps
from .percussion_relations import measure_grid


SOURCES = [
    {"path": "docs/courses/berklee/AR-111.md",
     "heading": "Q3 — Transition et fin : une fonction de section dépend de ce qui précède **et** suit"},
    {"path": "docs/courses/mcgill/MUCO-242.md",
     "heading": "Q1 — Continuité formelle : de la phrase à une région plus vaste"},
    {"path": "docs/courses/mcgill/MUCO-242.md",
     "heading": "Q2 — Économie des moyens : matériau commun, fonctions contrastées"},
    {"path": "docs/courses/berklee/CM-103.md",
     "heading": "Q2 — Densité, registre et dynamique : tester une variable puis leur interaction"},
    {"path": "docs/courses/berklee/MHIS-322.md",
     "heading": "Apprentissage attesté : History of Rock Music"},
]


def token(options):
    return tuple(sorted((row['root_pc'], row['quality'],
                         tuple(row['additional_pitch_classes'])) for row in options))


def repeated_cycles(events, maximum_period=16):
    """Maximal adjacent exact pitch-option/time cycles, preserving unknowns.

    At least two complete repetitions and two different chord tokens are
    needed. This is a definition of recurrence, not a salience threshold.
    Search is bounded in chord-change count, explicitly reported by callers.
    The terminal grid date is a prediction, never a note-off observation.
    """
    tokens = [token(row['options']) for row in events]
    found = []
    for i in range(len(events)):
        if not tokens[i]:
            continue
        for period in range(2, min(maximum_period, (len(events) - i) // 2) + 1):
            pattern = tokens[i:i + period]
            if not all(pattern) or len(set(pattern)) < 2:
                continue
            duration = events[i + period]['tick'] - events[i]['tick']
            offsets = [row['tick'] - events[i]['tick'] for row in events[i:i + period]]
            count = 1
            while i + (count + 1) * period <= len(events):
                start = i + count * period
                if (tokens[start:start + period] != pattern or
                    any(events[start + j]['tick'] != events[i]['tick'] + count * duration + offsets[j]
                        for j in range(period))):
                    break
                count += 1
            if count < 2:
                continue
            end_index = i + count * period
            predicted_end = events[i]['tick'] + count * duration
            # A following change/barrier before the expected boundary contradicts
            # the last cycle's inferred extent. Keep the preceding complete ones.
            if end_index < len(events) and events[end_index]['tick'] < predicted_end:
                count -= 1
                end_index -= period
                predicted_end -= duration
            if count < 2:
                continue
            gaps = [b - a for a, b in zip(offsets, offsets[1:] + [duration])]
            rotations = [tuple(zip(pattern[j:] + pattern[:j], gaps[j:] + gaps[:j]))
                         for j in range(period)]
            family = min(rotations)
            found.append({'_family': family, 'event_indices': [i, end_index],
                'span_ticks': [events[i]['tick'], predicted_end],
                'last_observed_attack_tick': events[end_index - 1]['tick'],
                'terminal_boundary_basis': 'predicted_from_exact_repeated_attack_grid',
                'period_ticks': duration, 'chord_change_count_per_cycle': period,
                'repetitions': count, 'pattern': [row['options'] for row in events[i:i + period]],
                'pattern_offsets_ticks': offsets})
    # Prefer the primitive period and earliest maximal extent over rotations,
    # nested subwindows and doubled/tripled descriptions of the same material.
    selected = []
    for row in sorted(found, key=lambda r: (r['chord_change_count_per_cycle'],
                    -(r['span_ticks'][1] - r['span_ticks'][0]), r['span_ticks'][0])):
        a, b = row['span_ticks']
        if any(old['span_ticks'][0] <= a and b <= old['span_ticks'][1] for old in selected):
            continue
        selected.append(row)
    return sorted(selected, key=lambda r: r['span_ticks'])


def conditional_centers(pattern):
    """All fully diatonic major/natural-minor readings; no tonic election.

    Root spelling below is a MIDI display convention only. Inversions and
    cadences are deliberately not fabricated from the root/quality bridge.
    """
    from anamu.tonal.chords import Chord, QUALITY_INTERVALS
    from anamu.tonal.pitch import parse_pitch
    from anamu.tonal.function import read_chord_all, DegreeReading
    names = ('C', 'C#', 'D', 'Eb', 'E', 'F', 'F#', 'G', 'Ab', 'A', 'Bb', 'B')
    results = []
    for tonic in range(12):
        for mode in ('major', 'natural_minor'):
            degrees = []
            for options in pattern:
                alternatives = []
                for option in options:
                    if option['quality'] not in QUALITY_INTERVALS or option['additional_pitch_classes']:
                        continue
                    chord = Chord(parse_pitch(names[option['root_pc']]), option['quality'])
                    alternatives.extend({'label': reading.label, 'root_pc': option['root_pc'],
                                         'quality': option['quality']}
                        for reading in read_chord_all(chord, tonic, mode)
                        if reading.status == DegreeReading.OBSERVED)
                if not alternatives:
                    break
                degrees.append(alternatives)
            if len(degrees) == len(pattern):
                results.append({'tonic_pc': tonic, 'mode': mode, 'degrees': degrees,
                    'basis': 'conditional_diatonic_compatibility_not_established_key'})
    return results


def _attacks(notes):
    groups = defaultdict(list)
    for note in notes:
        groups[note['onset_tick']].append(note)
    changes = []
    for tick, group in sorted(groups.items()):
        keys = sorted({note['midi_key'] for note in group})
        options = chord_options(keys)
        ids = [note['id'] for note in group]
        releases = [note.get('release_tick') for note in group]
        row = {'tick': tick, 'last_attack_tick': tick, 'midi_keys': keys,
               'options': options, 'source_note_ids': ids,
               'last_attack_release_ticks': releases, 'attack_group_count': 1}
        if changes and options and token(changes[-1]['options']) == token(options):
            previous = changes[-1]
            previous['last_attack_tick'] = tick
            previous['last_attack_release_ticks'] = releases
            previous['source_note_ids'].extend(ids)
            previous['attack_group_count'] += 1
        else:
            changes.append(row)
    return changes


def _region_profile(layers, starts, span, ppq):
    a, b = span
    result = []
    for source, notes in sorted(layers.items()):
        selected = notes[bisect_left(starts[source], a):bisect_left(starts[source], b)]
        if not selected:
            continue
        pitches = sorted(note['midi_key'] for note in selected)
        result.append({'source': list(source), 'note_attack_count': len(selected),
            'attacks_per_written_quarter': len(selected) * ppq / (b - a),
            'pitch_range': [pitches[0], pitches[-1]],
            'linear_attack_profile': regional_line_profile(selected),
            'source_note_ids': [note['id'] for note in selected]})
    return result


def compare_return_axes(before, after):
    """Compare matched-material regions without adding perceptual scores."""
    first = {tuple(row['source']): row for row in before}
    second = {tuple(row['source']): row for row in after}
    shared = sorted(first.keys() & second.keys())
    return {'entered_attacking_sources': [list(key) for key in sorted(second.keys() - first.keys())],
        'exited_attacking_sources': [list(key) for key in sorted(first.keys() - second.keys())],
        'shared_source_axes': [{'source': list(key),
            'attack_density_delta': second[key]['attacks_per_written_quarter'] - first[key]['attacks_per_written_quarter'],
            'upper_register_delta_semitones': second[key]['pitch_range'][1] - first[key]['pitch_range'][1],
            'lower_register_delta_semitones': second[key]['pitch_range'][0] - first[key]['pitch_range'][0]}
            for key in shared],
        'perceptual_climax': None, 'loudness': None}


def _melodic_cells(layers, starts, block):
    """Exactly repeated attack cells on the harmonic grid, without voice choice."""
    result = defaultdict(dict)
    a, b = block['span_ticks']
    duration = block['period_ticks']
    for source, notes in layers.items():
        for begin in range(a, b, duration):
            cell = notes[bisect_left(starts[source], begin):bisect_left(starts[source], begin + duration)]
            fragments = single_pitch_attack_runs(cell)
            # A polyphonic cell is not silently reduced to its top notes.
            if fragments['polyphonic_barriers'] or len(cell) < 2:
                continue
            attacks = fragments['runs'][0]
            if len({note['midi_key'] for note in attacks}) < 2:
                continue
            signature = tuple((note['onset_tick'] - begin, note['midi_key']) for note in attacks)
            result[source].setdefault(signature, {'span_ticks': [begin, begin + duration],
                'source_note_ids': [id_ for note in attacks for id_ in note['source_note_ids']]})
    return result


def _section_hypotheses(families, layers, starts, features, seconds):
    """Operational form hypotheses requiring independent harmonic/linear evidence.

    The course's AnaMu application procedure motivates these comparisons;
    the criteria below are an implementation hypothesis, not a syllabus rule.
    """
    results = []
    for index, family in enumerate(families):
        blocks = family['blocks']
        if len(blocks) < 2:
            continue
        witnesses = [j for j, other in enumerate(families) if j != index and
            other['source'] != family['source'] and len(other['blocks']) == len(blocks) and
            all(a['span_ticks'] == b['span_ticks'] and a['period_ticks'] == b['period_ticks'] and
                [[o['root_pc'] for o in opts] for opts in a['pattern']] ==
                [[o['root_pc'] for o in opts] for opts in b['pattern']]
                for a, b in zip(blocks, other['blocks']))]
        # Each synchronized harmonic group is described once.
        if any(j < index for j in witnesses):
            continue
        cells = [_melodic_cells(layers, starts, block) for block in blocks]
        harmonic_sources = {tuple(family['source'])} | {tuple(families[j]['source']) for j in witnesses}
        matches = []
        for k, cell in enumerate(cells[1:], 1):
            for source in sorted((cells[0].keys() & cell.keys()) - harmonic_sources):
                common = sorted(cells[0][source].keys() & cell[source].keys())
                if common:
                    matches.append({'source': list(source), 'compared_block_index': k,
                        'distinct_shared_cell_count': len(common),
                        'witnesses': [{'reference': cells[0][source][sig], 'return': cell[source][sig]}
                                      for sig in common]})
        if not matches:
            continue
        entrances = []
        for block in blocks:
            a, _ = block['span_ticks']
            preceding = _region_profile(layers, starts, [max(0, a - block['period_ticks']), a], features['ticks_per_quarter']) if a else []
            entrances.append(compare_return_axes(preceding, block['regional_axes']))
        contrasting_entries = [k for k, axes in enumerate(entrances)
            if axes['entered_attacking_sources'] or axes['exited_attacking_sources'] or
            any(abs(row['attack_density_delta']) > 1e-9 or row['upper_register_delta_semitones'] or
                row['lower_register_delta_semitones'] for row in axes['shared_source_axes'])]
        if not contrasting_entries:
            continue
        last_end = min(blocks[-1]['span_ticks'][1], features['end_tick'])
        next_block = min((block['span_ticks'][0] for other in families for block in other['blocks']
                          if block['span_ticks'][0] >= last_end), default=features['end_tick'])
        following_end = min(next_block, features['end_tick'])
        tail = _region_profile(layers, starts, [last_end, following_end], features['ticks_per_quarter']) if last_end < following_end else []
        results.append({'family_index': index, 'synchronized_harmonic_family_indices': witnesses,
            'candidate_roles': ['refrain', 'recurrent_instrumental_section', 'recurrent_verse'],
            'role_status': 'competing_hypotheses_no_lyrics_or_perceptual_validation',
            'basis': 'recurrent_harmony_independent_exact_linear_cells_and_context_change',
            'melodic_material_matches': matches, 'entrance_axes': entrances,
            'context_change_block_indices': contrasting_entries,
            'linear_material_match_return_indices': sorted({row['compared_block_index'] for row in matches}),
            'post_final_return': {'span_ticks': [last_end, following_end],
                'span_seconds': seconds([last_end, following_end]),
                'reaches_piece_end': following_end == features['end_tick'],
                'regional_axes': tail,
                'comparison': compare_return_axes(blocks[-1]['regional_axes'], tail)},
            'interpretation_method': 'AnaMu_operational_hypothesis_not_attested_syllabus_rule'})
    return results


def _preparation_contexts(sections, families, layers, starts, features, seconds, maximum_measures=8):
    """Compare bounded, unquantized attack contexts before homologous returns.

    A shared suffix has a located beginning only if earlier contexts differ.
    Its formal role remains a hypothesis; a repeated accompaniment alone
    cannot make the entire preceding verse into a prechorus.
    """
    grid = measure_grid(features)
    if not grid:
        return {'status': 'missing_or_conflicting_measure_grid', 'preparations': []}
    dates = [m['span_ticks'][0] for m in grid]
    layouts = {}
    for source, notes in layers.items():
        source_rows = []
        for measure in grid:
            a, b = measure['span_ticks']
            selected = notes[bisect_left(starts[source], a):bisect_left(starts[source], b)]
            source_rows.append((tuple(measure['signature']), b - a,
                tuple(sorted((n['onset_tick'] - a, n['midi_key']) for n in selected))))
        layouts[source] = source_rows
    preparations, interstitials = [], []
    all_layers = defaultdict(list)
    for note in features['notes']:
        all_layers[(note['track'], note['channel'])].append(note)
    for section in sections:
        family_index = section['family_index']
        blocks = families[family_index]['blocks']
        indices = [bisect_right(dates, block['span_ticks'][0]) - 1 for block in blocks]
        if any(i <= 0 for i in indices):
            continue
        # Do not cross the previous occurrence or an undefined/partial measure.
        windows = []
        for k, i in enumerate(indices):
            lower = blocks[k - 1]['span_ticks'][1] if k else 0
            begin = i
            while (begin > 0 and i - begin < maximum_measures and
                   grid[begin - 1]['span_ticks'][0] >= lower and
                   not grid[begin - 1]['partial'] and
                   grid[begin - 1]['span_ticks'][1] == grid[begin]['span_ticks'][0]):
                begin -= 1
            windows.append((begin, i))
        witnesses = []
        for source, rows in sorted(layouts.items()):
            relation = common_preceding_suffix([rows[a:b] for a, b in windows])
            length = relation['length']
            # Ignore a suffix consisting solely of absent attacks and trim
            # leading empty bars, whose absence cannot locate preparation.
            while length and not rows[indices[0] - length][2]:
                length -= 1
            if not length or not relation['beginning_observed']:
                continue
            spans = [[grid[i - length]['span_ticks'][0], grid[i]['span_ticks'][0]] for i in indices]
            witnesses.append({'source': list(source), 'shared_measure_count': length,
                'common_suffix_including_leading_empty_measures': relation['length'],
                'earlier_differing_measure_contexts': [{
                    'span_ticks': grid[i - relation['length'] - 1]['span_ticks'],
                    'signature': list(rows[i - relation['length'] - 1][0]),
                    'pitch_attacks_relative_to_measure': list(rows[i - relation['length'] - 1][2]),
                    'source_note_ids': [n['id'] for n in layers[source][
                        bisect_left(starts[source], grid[i - relation['length'] - 1]['span_ticks'][0]):
                        bisect_left(starts[source], grid[i - relation['length'] - 1]['span_ticks'][1])]]}
                    for i in indices],
                'span_ticks': spans, 'span_seconds': [seconds(span) for span in spans],
                'match': 'exact_pitch_attack_multiset_and_meter_not_gates_or_velocity',
                'source_note_ids_by_occurrence': [[n['id'] for n in layers[source][
                    bisect_left(starts[source], a):bisect_left(starts[source], b)]] for a, b in spans]})
        if not witnesses:
            continue
        length = max(w['shared_measure_count'] for w in witnesses)
        occurrences = []
        for block, i in zip(blocks, indices):
            span = [grid[i - length]['span_ticks'][0], grid[i]['span_ticks'][0]]
            gaps = key_down_gaps(features['notes'], [span[0], block['span_ticks'][0]])
            terminal_gaps = []
            for source, notes in sorted(all_layers.items()):
                relevant = [n for n in notes if n['onset_tick'] < block['span_ticks'][0] and
                            (n.get('release_tick') is None or n['release_tick'] > span[0])]
                if not relevant or any(n.get('release_tick') is None for n in relevant):
                    continue
                release = max(n['release_tick'] for n in relevant)
                if release < block['span_ticks'][0]:
                    gap_span = [release, block['span_ticks'][0]]
                    terminal_gaps.append({'source': list(source), 'span_ticks': gap_span,
                        'span_seconds': seconds(gap_span),
                        'duration_written_quarters': (gap_span[1] - gap_span[0]) / features['ticks_per_quarter'],
                        'last_release_note_ids': [n['id'] for n in relevant if n['release_tick'] == release]})
            occurrences.append({'span_ticks': span, 'span_seconds': seconds(span),
                'destination_attack_tick': block['span_ticks'][0],
                'destination_offset_from_measure_start_ticks': block['span_ticks'][0] - span[1],
                'regional_axes': _region_profile(layers, starts, span, features['ticks_per_quarter']),
                'key_down_gap_status': gaps['status'],
                'terminal_source_key_down_gaps': terminal_gaps,
                'key_down_gaps': [{'span_ticks': gap, 'span_seconds': seconds(gap),
                    'duration_written_quarters': (gap[1] - gap[0]) / features['ticks_per_quarter']}
                    for gap in gaps['gaps']]})
        preparations.append({'family_index': family_index,
            'candidate_roles': ['preparation_of_recurrent_section', 'preceding_section_suffix'],
            'role_status': 'contextual_hypothesis_not_confirmed_prechorus',
            'basis': 'exact_shared_source_suffix_after_differing_earlier_contexts_and_common_destination',
            'witnesses': witnesses, 'occurrences': occurrences})
        for k in range(1, len(blocks)):
            a, b = blocks[k - 1]['span_ticks'][1], occurrences[k]['span_ticks'][0]
            if b <= a:
                continue
            regional = _region_profile(layers, starts, [a, b], features['ticks_per_quarter'])
            introduced = [row['source'] for row in regional if a <= starts[tuple(row['source'])][0] < b]
            known_cycles = [{'family_index': j, 'span_ticks': other['span_ticks']}
                for j, other_family in enumerate(families) for other in other_family['blocks']
                if a <= other['span_ticks'][0] and other['span_ticks'][1] <= b]
            interstitials.append({'family_index': family_index, 'before_return_index': k,
                'span_ticks': [a, b], 'span_seconds': seconds([a, b]),
                'regional_axes': regional, 'first_appearance_sources': introduced,
                'contained_harmonic_cycles': known_cycles,
                'candidate_roles': ['contrasting_interlude', 'bridge', 'extended_transition', 'verse_return'],
                'role_status': 'unresolved_context_between_homologous_returns_not_automatic_bridge'})
    return {'status': 'observed', 'maximum_preceding_measures': maximum_measures,
        'match': 'exact_not_quantized', 'preparations': preparations,
        'intervening_regions': interstitials,
        'limits': ['measure contexts are not perceived phrase boundaries',
            'shared suffixes reaching the search bound do not locate an onset and are omitted',
            'preparation boundaries use bars; destination attacks retain their literal offsets',
            'key-down gaps include percussion gates but not sustain, reverberation or acoustic silence',
            'new sources and intervening position alone do not certify a bridge']}


def piece_context(features, clock):
    if features['profile_declared'] != 'gm1':
        return {'status': 'blocked_pitch_percussion_semantics_not_declared', 'source_refs': SOURCES}
    layers = defaultdict(list)
    for note in features['notes']:
        if note['channel'] != 9:
            layers[(note['track'], note['channel'])].append(note)
    for notes in layers.values():
        notes.sort(key=lambda n: (n['onset_tick'], n['id']))
    starts = {key: [note['onset_tick'] for note in notes] for key, notes in layers.items()}
    seconds = lambda span: [round(float(clock.at(t) / 1_000_000), 6) for t in span] if clock else None
    sources, families = [], []
    for source, notes in sorted(layers.items()):
        note_by_id = {note['id']: note for note in notes}
        fragments = single_pitch_attack_runs(notes)
        melody = []
        for run in fragments['runs']:
            keys = [note['midi_key'] for note in run]
            span = [run[0]['onset_tick'], run[-1]['onset_tick']]
            melody.append({'span_ticks': span, 'span_seconds': seconds(span),
                'attack_count': len(run), 'pitch_range': [min(keys), max(keys)],
                'contour': attack_contour(run),
                'source_note_ids': [id_ for note in run for id_ in note['source_note_ids']]})
        events = _attacks(notes)
        blocks = repeated_cycles(events)
        grouped = defaultdict(list)
        for block in blocks:
            family = block.pop('_family')
            block['span_seconds'] = seconds(block['span_ticks'])
            i, j = block['event_indices']
            a, b = block['span_ticks']
            block['source_note_ids'] = [id_ for event in events[i:j] for id_ in event['source_note_ids']
                                       if a <= note_by_id[id_]['onset_tick'] < b]
            block_notes = [note_by_id[id_] for id_ in block['source_note_ids']]
            last_tick = max(note['onset_tick'] for note in block_notes)
            block['last_observed_attack_tick'] = last_tick
            block['last_attack_release_ticks'] = [note.get('release_tick') for note in block_notes
                                                 if note['onset_tick'] == last_tick]
            block['regional_axes'] = _region_profile(layers, starts, block['span_ticks'], features['ticks_per_quarter'])
            grouped[family].append(block)
        for members in grouped.values():
            comparisons = [dict(compare_return_axes(members[0]['regional_axes'], member['regional_axes']),
                                reference_block_index=0, compared_block_index=index)
                           for index, member in enumerate(members[1:], 1)]
            families.append({'source': list(source), 'blocks': members,
                'conditional_centers': conditional_centers(members[0]['pattern']),
                'return_comparisons': comparisons,
                'formal_role': None,
                'formal_candidates': ['recurrent_section_material', 'within_section_ostinato'],
                'verse_chorus_assignment': 'requires_cross_layer_thematic_and_boundary_evidence'})
        sources.append({'source': list(source), 'attack_changes': events,
            'single_pitch_fragments': melody,
            'single_pitch_attack_count': fragments['single_pitch_group_count'],
            'polyphonic_barriers': fragments['polyphonic_barriers']})
    sections = _section_hypotheses(families, layers, starts, features, seconds)
    return {'status': 'observed', 'source_refs': SOURCES, 'sources': sources,
        'recurring_section_hypotheses': sections,
        'section_context': _preparation_contexts(sections, families, layers, starts, features, seconds),
        'harmonic_cycle_families': families,
        'search_bounds': {'maximum_chord_changes_per_cycle': 16, 'timing_match': 'exact'},
        'limits': ['source attacks, not all simultaneously sounding notes or inferred voices',
            'single-pitch runs stop at polyphonic attacks, not at inferred phrase boundaries',
            'cycle terminal dates are grid predictions; literal releases remain separate',
            'regional axes count pitched attacks only, not percussion or acoustic loudness',
            'diatonic compatibility does not establish tonic, cadence or modulation',
            'recurring chords alone do not distinguish verse, chorus or bridge']}
