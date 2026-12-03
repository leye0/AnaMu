"""Exact coordinate evidence; a matching is not a musical identity assertion."""
from collections import defaultdict


def attack_group_evidence(kind, onset, key, score_rows, midi_rows, gates):
    ns, nm = len(score_rows), len(midi_rows)
    matched = min(ns, nm)
    result = {'kind': kind, 'quarter_onset': str(onset), 'key': key,
              'score_attack_ids': sorted(uid for uid, _ in score_rows),
              'midi_attack_ids': sorted(uid for uid, _ in midi_rows),
              'max_attack_pairs': matched, 'unpaired_score_min': ns-matched,
              'unpaired_midi_min': nm-matched,
              'coordinate_status': ('score_only' if not nm else 'midi_only' if not ns else
                                    'singleton_pair' if ns == nm == 1 else 'ambiguous_group'),
              'duration_evidence': None}
    if gates and all(d is not None for _, d in (*score_rows, *midi_rows)):
        a, b = defaultdict(list), defaultdict(list)
        for uid, duration in score_rows:
            a[duration].append(uid)
        for uid, duration in midi_rows:
            b[duration].append(uid)
        buckets = [{'quarter_duration': str(d), 'score_attack_ids': sorted(a[d]),
                    'midi_attack_ids': sorted(b[d]), 'max_pairs': min(len(a[d]), len(b[d]))}
                   for d in sorted(a.keys() | b.keys())]
        count = sum(row['max_pairs'] for row in buckets)
        result['duration_evidence'] = {'buckets': buckets, 'max_equal_duration_pairs': count,
                                       'duration_disagreement_min_among_max_attack_pairs': matched-count}
    return result


def summarize_attack_groups(groups, gates):
    comparable = gates and all(g['duration_evidence'] is not None for g in groups)
    return {'singleton_coordinate_pairs': sum(g['coordinate_status'] == 'singleton_pair' for g in groups),
            'ambiguous_coordinate_groups': sum(g['coordinate_status'] == 'ambiguous_group' for g in groups),
            'max_attack_pairs': sum(g['max_attack_pairs'] for g in groups),
            'unpaired_score_min': sum(g['unpaired_score_min'] for g in groups),
            'unpaired_midi_min': sum(g['unpaired_midi_min'] for g in groups),
            'max_equal_duration_pairs': sum(g['duration_evidence']['max_equal_duration_pairs'] for g in groups) if comparable else None,
            'min_duration_disagreements_among_max_attack_pairs': sum(g['duration_evidence']['duration_disagreement_min_among_max_attack_pairs'] for g in groups) if comparable else None}
