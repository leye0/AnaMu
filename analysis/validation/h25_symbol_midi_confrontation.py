"""H25 confrontation declared symbols vs played MIDI voicings.

Declared original pedagogical paired realization (in memory, then as a
generated MusicXML+MIDI pair exercised through the analyse CLI): a
12-bar blues grid in C followed by a I-vi-ii-V-I turnaround, with
deliberate voicing deviations (omitted fifth, rootless shell, outside
pitch class, declared-bass contradiction, melody-only bar).  This
proves the confrontation mechanics only; it is not a historical
performance.  A real paired repository source without harmony symbols
(HR-211) must abstain, never fabricate a confrontation.
"""
import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path

import mido

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from anamu_analysis.compact_report import read_report_value
from anamu_analysis.run_workspace import run_tempdir as _run_tempdir
from anamu_analysis.harmony_symbols import symbol_contexts
from anamu_analysis.jazz_idioms import (
    confront_idiom_symbols_with_midi, jazz_idiom_context,
    summarize_symbol_midi_confrontation)
from anamu_analysis.midi_io import read_midi
from anamu_analysis.notation_relations import analyze_score_notation

REPO = Path(__file__).resolve().parents[2]
PPQ = 480
BAR = 4 * PPQ
KINDS = {
    'dominant': [(1, 0), (3, 4), (5, 7), (7, 10)],
    'major': [(1, 0), (3, 4), (5, 7)],
    'minor-seventh': [(1, 0), (3, 3), (5, 7), (7, 10)],
    'minor': [(1, 0), (3, 3), (5, 7)],
}
# (root_key, kind, declared_bass_key or None)
GRID = [
    (60, 'dominant', None), (60, 'dominant', None), (60, 'dominant', None),
    (60, 'dominant', None), (65, 'dominant', None), (65, 'dominant', 63),
    (60, 'dominant', None), (60, 'dominant', None), (67, 'dominant', None),
    (67, 'dominant', None), (60, 'dominant', None), (67, 'dominant', None),
    (60, 'major', None), (69, 'minor', None), (62, 'minor-seventh', None),
    (67, 'dominant', None), (60, 'major', None),
]
VOICINGS = [
    [48, 52, 55, 58], [48, 52, 58], [52, 55, 58], [48, 51, 55, 58],
    [53, 57, 60, 63], [53, 57, 60, 63],
    [72], [48, 52, 55, 58], [55, 59, 62, 65], [55, 59, 62, 66],
    [48, 52, 55, 58], [55, 59, 62, 65],
    [48, 52, 55], [57, 60, 64], [53, 57, 60],
    [55, 59, 62, 65], [48, 52, 55, 58],
]
EXPECTED = [
    'concordant', 'concordant', 'concordant', 'discordant',
    'concordant', 'discordant', 'non_confrontable', 'concordant',
    'concordant', 'discordant', 'concordant', 'concordant',
    'concordant', 'concordant', 'concordant', 'concordant', 'discordant',
]


def declared_symbol(root_key, kind, bass_key):
    degrees = [[(d - 1) % 7, pc] for d, pc in KINDS[kind]]
    return {
        'status': 'interpreted_declared_symbol',
        'root': {'key': root_key, 'diatonic': root_key},
        'bass': ({'key': bass_key, 'diatonic': bass_key}
                 if bass_key is not None else None),
        'kind': kind,
        'degrees': [{'relative_coordinates': c} for c in degrees]}


def build_in_memory():
    symbols = [{
        'part': 'P1', 'staff': None,
        'span_ticks': [i * BAR, (i + 1) * BAR], 'direction_index': i,
        'simultaneous_declaration_alternatives': 1,
        'declaration': declared_symbol(root, kind, bass),
        'frame_comparisons': [],
    } for i, (root, kind, bass) in enumerate(GRID)]
    score = {
        'ticks_per_quarter': PPQ, 'end_tick': len(GRID) * BAR,
        'measures': [{'span_ticks': [i * BAR, (i + 1) * BAR],
                      'implicit': False, 'signature': [4, 4],
                      'measure_index': i + 1, 'measure_label': str(i + 1)}
                     for i in range(len(GRID))],
        'notes': [], 'directions': [], 'section_markers': [],
        'sound_declarations': [], 'explicit_barlines': []}
    notes, nid = [], 0
    for i, keys in enumerate(VOICINGS):
        for key in keys:
            notes.append({'id': f'n{nid}', 'track': 0, 'channel': 0,
                          'midi_key': key, 'onset_tick': i * BAR,
                          'release_tick': (i + 1) * BAR, 'velocity': 80})
            nid += 1
    features = {'ticks_per_quarter': PPQ, 'end_tick': len(GRID) * BAR,
                'notes': notes}
    return score, symbols, features


def check_confrontation(rows, label, context=None):
    by_bar = {}
    for row in rows:
        bar = row['declared']['span_ticks'][0] // BAR
        assert bar not in by_bar, (label, 'duplicate bar', bar)
        by_bar[bar] = row
    assert sorted(by_bar) == list(range(len(GRID))), (label, sorted(by_bar))
    for bar, row in by_bar.items():
        assert row['classification'] == EXPECTED[bar], (
            label, bar, row['classification'], row['reasons'])
        assert row['midi_segments'] or row['classification'] == 'non_confrontable', (
            label, bar, 'confronted symbol without cited MIDI segment')
    bar1 = by_bar[1]  # fifth omitted, still concordant
    assert bar1['fifth_omitted'] is True and bar1['fundamental_absent'] is False
    assert [7] == by_bar[1]['declared']['declared_fifth_relative_pcs']
    bar2 = by_bar[2]  # rootless guide shell, observed bass is the third
    assert bar2['fundamental_absent'] is True and bar2['fifth_omitted'] is False
    assert bar2['observed_bass_relative_pcs'] == [4]
    assert bar2['midi_segments'][0]['chord_candidates_at_declared_root']
    assert bar2['midi_segments'][0]['voicing_geometry']['registered_keys'] == [52, 55, 58]
    bar3 = by_bar[3]  # Eb outside the declared dominant degrees
    assert bar3['midi_segments'][0]['outside_declared_relative_pcs'] == [3]
    bar5 = by_bar[5]  # F7/Eb declared, F played in the bass
    assert bar5['observed_bass_matches_declared_bass'] is False
    assert bar5['observed_bass_relative_pcs'] == [0]
    assert bar5['declared']['declared_bass_pc'] == 3
    bar6 = by_bar[6]  # melody alone is not accompaniment
    assert bar6['midi_segments'] == []
    assert len(bar6['excluded_melody_only_segments']) == 1
    assert bar6['excluded_melody_only_segments'][0]['note_ids']
    assert 'no_accompaniment_segment_overlapping_declared_span' in bar6['reasons']
    assert by_bar[9]['midi_segments'][0]['outside_declared_relative_pcs'] == [11]
    assert by_bar[14]['fundamental_absent'] is True  # rootless Dm7 shell
    assert by_bar[16]['midi_segments'][0]['outside_declared_relative_pcs'] == [10]
    summary = summarize_symbol_midi_confrontation(
        context if context is not None else {'rows': rows})
    assert summary['classification_counts'] == {
        'concordant': 12, 'discordant': 4, 'non_confrontable': 1}, summary
    assert summary['fundamental_absent_symbol_count'] == 2
    assert summary['fifth_omitted_symbol_count'] == 1
    assert summary['declared_bass_mismatch_symbol_count'] == 1
    return summary


def write_musicxml(path):
    spelling = {60: ('C', 0, 4), 62: ('D', 0, 4), 65: ('F', 0, 4),
                67: ('G', 0, 4), 69: ('A', 0, 4)}
    measures = []
    for i, (root, kind, bass) in enumerate(GRID):
        step, alter, octave = spelling[root]
        harmony = (f'<harmony><root><root-step>{step}</root-step>'
                   f'<root-alter>{alter}</root-alter></root>'
                   f'<kind>{kind}</kind>')
        if bass is not None:
            harmony += ('<bass><bass-step>E</bass-step>'
                        '<bass-alter>-1</bass-alter></bass>')
        harmony += '</harmony>'
        measures.append(
            f'<measure number="{i + 1}">{harmony}'
            f'<note><pitch><step>{step}</step><alter>{alter}</alter>'
            f'<octave>{octave}</octave></pitch><duration>{BAR}</duration>'
            f'<voice>1</voice><type>whole</type><staff>1</staff></note></measure>')
    attributes = ('<attributes><divisions>480</divisions>'
                  '<key><fifths>0</fifths></key>'
                  '<time><beats>4</beats><beat-type>4</beat-type></time>'
                  '<staves>1</staves><clef number="1"><sign>G</sign>'
                  '<line>2</line></clef></attributes>')
    measures[0] = measures[0].replace('<harmony>', attributes + '<harmony>', 1)
    xml = ('<?xml version="1.0" encoding="UTF-8"?>\n'
           '<score-partwise version="4.0"><part-list>'
           '<score-part id="P1"><part-name>Reduction</part-name></score-part>'
           '</part-list><part id="P1">' + ''.join(measures) +
           '</part></score-partwise>')
    path.write_text(xml, encoding='utf-8')


def write_midi(path):
    track = mido.MidiTrack()
    track.append(mido.MetaMessage('time_signature', numerator=4,
                                  denominator=4, clocks_per_click=24,
                                  notated_32nd_notes_per_beat=8, time=0))
    events = []
    for i, keys in enumerate(VOICINGS):
        for key in keys:
            events.append((i * BAR, 'on', key))
            events.append(((i + 1) * BAR, 'off', key))
    events.sort(key=lambda e: (e[0], e[1] == 'on'))
    last = 0
    for tick, kind, key in events:
        delta = tick - last
        last = tick
        if kind == 'on':
            track.append(mido.Message('note_on', note=key, velocity=80,
                                      time=delta, channel=0))
        else:
            track.append(mido.Message('note_off', note=key, velocity=0,
                                      time=delta, channel=0))
    track.append(mido.MetaMessage('end_of_track', time=0))
    midi = mido.MidiFile(type=0, ticks_per_beat=PPQ)
    midi.tracks.append(track)
    midi.save(str(path))


def main():
    score, symbols, features = build_in_memory()
    idioms = jazz_idiom_context(score, symbols)
    kinds = [r['kind'] for r in idioms]
    assert 'twelve_bar_blues_backbone_candidate' in kinds, kinds
    assert 'turnaround_candidate' in kinds, kinds
    confrontation = confront_idiom_symbols_with_midi(
        score, symbols, features, idiom_rows=idioms, paired=True)
    summary = check_confrontation(confrontation['rows'], 'in-memory', confrontation)
    print(json.dumps({'in_memory_declared_pedagogical': summary},
                     ensure_ascii=False), flush=True)

    abstained = confront_idiom_symbols_with_midi(
        score, symbols, None, idiom_rows=idioms, paired=False)
    assert abstained['status'] == 'abstained_no_paired_midi_source_declared'
    assert abstained['rows'] and all(
        r['classification'] == 'non_confrontable'
        and r['reasons'] == ['no_paired_midi_source_declared']
        and r['midi_segments'] == [] for r in abstained['rows'])
    print(json.dumps({'abstention_without_paired_source': {
        'status': abstained['status'], 'rows': len(abstained['rows'])}}),
        flush=True)

    # Real paired repository source (HR-211): score+MIDI, but the score
    # carries no harmony symbols, so no symbol can be confronted.
    real_score = REPO / 'docs/courses/berklee/HR-211/partition-substitution-deux-notes-guides.musicxml'
    real_midi = REPO / 'docs/courses/berklee/HR-211/substitution-deux-notes-guides.mid'
    report = analyze_score_notation(real_score, read_midi(real_midi, 'gm1'))
    real_symbols = symbol_contexts(report)
    real_midi_features = read_midi(real_midi, 'gm1')
    real_confrontation = confront_idiom_symbols_with_midi(
        report['score'], real_symbols, real_midi_features,
        paired=True)
    assert real_confrontation['status'] == 'no_declared_symbol_under_blues_or_turnaround_idiom', (
        real_confrontation['status'], len(real_symbols))
    assert real_confrontation['rows'] == []
    print(json.dumps({'real_paired_hr211': {
        'declared_symbols': len(real_symbols),
        'status': real_confrontation['status']}}), flush=True)

    # End-to-end authorised musical path: generated paired MusicXML+MIDI
    # through the analyse CLI (declared original construction).
    with _run_tempdir('h25-symbol-midi-confrontation') as tmp:
        tmp_path = Path(tmp)
        xml_path, mid_path, out_path = (tmp_path / 'grid.musicxml',
                                        tmp_path / 'accompaniment.mid',
                                        tmp_path / 'out')
        write_musicxml(xml_path)
        write_midi(mid_path)
        # Detector without paired MIDI features: explicit abstention.
        from anamu_analysis.detectors import score_notation_context
        bare = [f for f in score_notation_context(
            analyze_score_notation(xml_path))
            if f['kind'] == 'declared_symbol_midi_confrontation']
        assert len(bare) == 1
        assert bare[0]['observed']['status'] == (
            'abstained_no_paired_midi_source_declared')
        assert bare[0]['observed']['classification_counts'] == {
            'non_confrontable': 17}
        print(json.dumps({'detector_abstention_without_midi': {
            'status': bare[0]['observed']['status']}}), flush=True)
        proc = subprocess.run(
            [sys.executable, '-m', 'anamu_analysis.cli', '--repo', str(REPO),
             'analyse', str(mid_path), '--midi-profile', 'gm1',
             '--score', str(xml_path), '--out', str(out_path)],
            cwd=REPO, capture_output=True, text=True, timeout=600,
            env={**os.environ,
                 'PYTHONPATH': str(REPO / 'analysis')})
        assert proc.returncode == 0, (proc.stdout[-2000:], proc.stderr[-2000:])
        report_path = out_path / 'report.json'
        cli_report = read_report_value(report_path)
        findings = [o for o in cli_report['observations']
                    if o['kind'] == 'declared_symbol_midi_confrontation']
        assert len(findings) == 1, [o['kind'] for o in cli_report['observations']]
        cli_summary = check_confrontation(
            findings[0]['candidate_interpretations'], 'cli')
        print(json.dumps({'cli_generated_pair': cli_summary},
                         ensure_ascii=False), flush=True)
    print(json.dumps({'h25_symbol_midi_confrontation': 'ok'}))


if __name__ == '__main__':
    main()
