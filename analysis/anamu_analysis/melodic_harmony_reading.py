"""Consume literal source collections for localized melodic/chord relationships.

Use the existing sonority reader's gate collections, not a newly parsed MIDI
or a predicted harmonic cycle. Chord alternatives and unassigned notes stay
explicit. The detailed whole-ensemble melodic_harmony operator remains
available for its different chord/scale and expressive questions.
"""
from bisect import bisect_right
from collections import Counter, defaultdict

from anamu.sonority.qualities import SPECS, Quality
from .melodic_relations import single_pitch_attack_runs, split_at_extended_silences
from .sonority_readings import chord_options
from .contrapuntal_relations import grid_position
from .section_relations import chord_relative_cell


SOURCES = [
    {'path': 'docs/courses/berklee/HR-215.md',
     'heading': "Q2 — Analyse note par note : rôle d'une tension mélodique dans un accord"},
    {'path': 'docs/courses/mcgill/MUTH-150.md',
     'heading': "Q3 — Embellissement local : tension de note étrangère sans changement d'harmonie"},
]


def melodic_harmony_reading(features, partitions, clock):
    if features['profile_declared'] != 'gm1':
        return {'status': 'blocked_pitch_semantics_not_declared', 'source_refs': SOURCES}
    note_by_id = {n['id']: n for n in features['notes']}
    layers = defaultdict(list)
    for n in features['notes']:
        if n['channel'] != 9:
            layers[(n['track'], n['channel'])].append(n)
    trajectories, known_trajectories = {}, {}
    for source, notes in layers.items():
        runs = single_pitch_attack_runs(notes)['runs']
        known_runs = []
        for run in runs:
            known = []
            for n in run:
                releases = [note_by_id[id_].get('release_tick') for id_ in n['source_note_ids']]
                n['source_release_ticks'] = releases
                # Union of simultaneous unison gates, preserving every ID.
                n['release_tick'] = max(releases) if None not in releases else None
                if n['release_tick'] is None or n['release_tick'] <= n['onset_tick']:
                    known_runs.extend(split_at_extended_silences(known))
                    known = []
                else:
                    known.append(n)
            known_runs.extend(split_at_extended_silences(known))
        trajectories[source] = [n for run in runs for n in run]
        known_trajectories[source] = known_runs
    seconds = lambda span: [round(float(clock.at(t) / 1_000_000), 6) for t in span] if clock else None
    comparisons, cells, coverage = [], [], []
    for partition_index, partition in enumerate(partitions):
        source = (partition['track'], partition['channel_zero_based'])
        runs = partition['runs']
        options_by_run = []
        for run in runs:
            options = {}
            for option in chord_options(run['pitch_classes']):
                try:
                    core = sorted((option['root_pc'] + interval) % 12 for interval in SPECS[Quality(option['quality'])].core)
                except ValueError:
                    continue  # An open fifth never acquires an invented third.
                options[(option['root_pc'], option['quality'])] = {'chord_option': option, 'core_pitch_classes': core}
            options_by_run.append(options)
        if not any(options_by_run):
            continue
        dates = [run['span_ticks'][0] for run in runs]
        for target, attacks in sorted(trajectories.items()):
            if target == source:
                continue
            assignments, grouped = {}, defaultdict(list)
            absent = unnamed = 0
            for n in attacks:
                index = bisect_right(dates, n['onset_tick']) - 1
                if index < 0 or n['onset_tick'] >= runs[index]['span_ticks'][1]:
                    absent += 1
                    continue
                assignments[n['id']] = index
                if not options_by_run[index]:
                    unnamed += 1
                for key in options_by_run[index]:
                    grouped[(index, key)].append(n)
            coverage.append({'harmonic_source': list(source), 'target_source': list(target),
                'singleton_attack_count': len(attacks), 'no_background_at_attack': absent,
                'no_complete_named_core_at_attack': unnamed,
                'covered_distinct_attacks': len(attacks) - absent - unnamed})
            comparison_indices = {}
            for (index, key), selected in sorted(grouped.items()):
                run, option = runs[index], options_by_run[index][key]
                root = option['chord_option']['root_pc']
                core = option['core_pitch_classes']
                comparison_indices[(index, key)] = len(comparisons)
                comparisons.append(dict(option, source_partition_index=partition_index,
                    source_run_index=index, harmonic_source=list(source), target_source=list(target),
                    span_ticks=run['span_ticks'], span_seconds=run['span_seconds'],
                    background_source_note_ids=run['source_note_ids'],
                    background_observation_indices=run['observation_indices'],
                    singleton_attack_count=len(selected),
                    core_member_attack_count=sum(n['midi_key'] % 12 in core for n in selected),
                    non_core_attack_count=sum(n['midi_key'] % 12 not in core for n in selected),
                    pitch_attack_counts=sorted(Counter(n['midi_key'] for n in selected).items()),
                    attacks=[dict(n, nominal_interval_from_chord_root=(n['midi_key']-root)%12,
                        core_member=n['midi_key']%12 in core) for n in selected]))
            for trajectory in known_trajectories[target]:
                for a, b, c in zip(trajectory, trajectory[1:], trajectory[2:]):
                    indices = [assignments.get(n['id']) for n in (a, b, c)]
                    if None in indices:
                        continue
                    shared = set(options_by_run[indices[0]]).intersection(
                        options_by_run[indices[1]], options_by_run[indices[2]])
                    for key in sorted(shared):
                        # Missing/contradictory active collections between the
                        # attacks cannot be hidden by matching endpoint chords.
                        if any(key not in options_by_run[j] for j in range(indices[0], indices[2]+1)):
                            continue
                        core = options_by_run[indices[1]][key]['core_pitch_classes']
                        relation = chord_relative_cell([a, b, c], core)
                        if not relation['relation']:
                            continue
                        support = runs[indices[0]:indices[2]+1]
                        gaps = [[x['span_ticks'][1], y['span_ticks'][0]] for x, y in zip(support, support[1:])
                                if x['span_ticks'][1] < y['span_ticks'][0]]
                        span = [a['onset_tick'], c['onset_tick']]
                        cells.append(dict(relation, comparison_index=comparison_indices[(indices[1], key)],
                            support_source_run_indices=list(range(indices[0], indices[2]+1)),
                            span_ticks=span, span_seconds=seconds(span),
                            source_note_ids=[id_ for n in (a, b, c) for id_ in n['source_note_ids']],
                            middle_note_id=b['id'],
                            inter_attack_key_gaps_ticks=[b['onset_tick']-a['release_tick'],c['onset_tick']-b['release_tick']],
                            background_key_down_gaps_ticks=gaps, continuous_core_support=not gaps,
                            encoded_metric_position=grid_position(b['onset_tick'], features['ticks_per_quarter'], features['time_signature_events']),
                            status='local_geometry_candidate_not_certified_ornament_or_phrase'))
    return {'status': 'observed', 'source_refs': SOURCES, 'comparisons': comparisons,
        'local_cells': cells, 'source_pair_coverage': coverage,
        'distinct_cell_count': len({(tuple(comparisons[c['comparison_index']]['harmonic_source']),
            tuple(comparisons[c['comparison_index']]['target_source']), c['relation'],
            tuple(c['source_note_ids'])) for c in cells}),
        'limits': ['each background is an independent literal source partition, not elected global harmony',
            'source partitions and singleton attacks are not identified voices or vocal roles',
            'polyphonic barriers, unknown target gates and extended rests stop local cell searches',
            'non-core membership is conditional on each alternative, not an error or an automatic ornament',
            'step geometry means one or two chromatic semitones, not recovered diatonic spelling',
            'all three attacks require the complete core literally present in the independent background',
            'intervening contradictory collections stop a cell; background key gaps stay explicit',
            'source-run background IDs are unions over the run; individual gates remain in the MIDI',
            'coverage concerns the supplied sonority observations; missing observations are not a proof of musical absence',
            'accent, spelling, duration and phrase context can change an ornament interpretation']}
