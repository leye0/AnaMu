"""Harmonic roles of source-line notes under independently stable key activity."""
from bisect import bisect_right
from collections import Counter, defaultdict
from .jazz_voicings import QUALITIES, SCALES, chord_candidates, tension_classification

MAX_NOTES = 4096
MAX_PARTITION_WORK = 1000000


def _layer(n):
    return f"track:{n['track']}:channel:{n['channel']}"


def stable_background(notes):
    """Half-open gate intervals, preserving the note IDs, not just pitch sets."""
    starts, ends = defaultdict(list), defaultdict(list)
    for n in notes:
        starts[n['onset_tick']].append(n)
        ends[n['release_tick']].append(n['id'])
    times = sorted(starts.keys() | ends.keys())
    active = {}
    for t,u in zip(times,times[1:]):
        for uid in ends[t]:
            active.pop(uid, None)
        for n in starts[t]:
            active[n['id']] = n
        if active:
            yield {'span_ticks':[t,u], 'keys':sorted(n['midi_key'] for n in active.values()),
                   'note_ids':sorted(active)}


def _readings(keys):
    out = []
    for c in chord_candidates(keys):
        shell,fifth,extensions = QUALITIES[c['quality']]
        # dim7 extensions are declared by the SPECS-derived QUALITIES entry,
        # so dim7 readings need no separate extension model. An exact dim7
        # core ({0,3,6,9}) is symmetric: retain all four enharmonic roots
        # chord_candidates returns, not only the bass root, as the former
        # ad hoc branch did. Other dim7 forms (core plus a
        # declared extension) follow the usual root-at-bass rule.
        exact_dim7 = (c['quality'] == 'dim7' and c['root_present']
                      and not c['missing_core_intervals'] and not c['extension_intervals'])
        # Rootless guide shells (third+seventh, optionally an extension) are
        # admitted as concurrent hypotheses: the absent root stays explicit
        # (root_present=False, bass_is_root=False) and no fundamental or
        # bass is fabricated. With the root present, only the bass-root
        # rule admits a reading (plus the exact dim7 exception above).
        rootless_shell = (not c['root_present']
                          and set(c['missing_core_intervals']) <= {0, c['fifth_interval']})
        if exact_dim7 or (c['bass_is_root'] and c['root_present']
                          and set(c['missing_core_intervals']) <= {c['fifth_interval']}):
            out.append(dict(c, core_intervals=sorted(set(shell)|{0,fifth}),
                            possible_extension_intervals=list(extensions)))
        elif rootless_shell:
            core = sorted(set(shell)|{fifth})
            out.append(dict(c, bass_is_root=False, core_intervals=core,
                            possible_extension_intervals=list(extensions)))
    return out


def _describe(reading, keys, melody):
    root = reading['root_pc']
    pcs = {k%12 for k in keys}
    roles = []
    for n in melody:
        pc = n['midi_key']%12
        rel = (pc-root)%12
        if rel in reading['core_intervals']:
            role = 'core_member' if pc in pcs else 'completes_missing_core'
            tension = None
        else:
            # Separate facts for every non-core target (chantier 16):
            # collection_covered is membership in a collection already
            # covering the background classes; declared_extension_available
            # is membership in the quality's declared extensions.  Neither
            # implies the other, and neither elects a scale.  ``role``
            # keeps its historical vocabulary for core/extension/outside.
            tension = tension_classification(rel, reading['quality'], reading['compatible_scales'])
            role = 'modeled_extension' if tension['declared_extension_available'] else 'outside_declared_chord_model'
        roles.append({'note_id':n['id'],'tick':n['onset_tick'],'key':n['midi_key'],
                      'release_tick':n['release_tick'],'relative_pc':rel,'role':role,'pitch_class_in_background':pc in pcs,
                      'bass_relation':('below_background' if n['midi_key']<min(keys) else
                                       'at_background_bass' if n['midi_key']==min(keys) else 'above_background'),
                      'compatible_scales_at_note':[name for name in reading['compatible_scales'] if rel in SCALES[name]],
                      'tension_classification':tension,
                      'collection_covered':tension['collection_covered'] if tension else None,
                      'covered_by_collections':tension['covered_by_collections'] if tension else None,
                      'declared_extension_available':tension['declared_extension_available'] if tension else None,
                      'tension_status':tension['status'] if tension else None})
    scales = [{'name':name,'pitch_classes':sorted((root+s)%12 for s in SCALES[name]),'outside_note_ids':[r['note_id'] for r in roles if name not in r['compatible_scales_at_note']]}
              for name in reading['compatible_scales']]
    non_core = [r for r in roles if r['tension_classification'] is not None]
    tension_counts = dict(Counter(r['tension_status'] for r in non_core))
    return {'reading':reading,'notes':roles,'scale_comparison':scales,
            'scales_covering_all_target_notes':[r['name'] for r in scales if not r['outside_note_ids']],
            'non_core_tension_counts':tension_counts,
            'available_tensions':[r['note_id'] for r in non_core if r['declared_extension_available']],
            'covered_not_available_note_ids':[r['note_id'] for r in non_core
                                              if r['collection_covered'] and not r['declared_extension_available']]}


def melodic_harmony(features, lines):
    notes = [n for n in features['notes'] if n['channel']!=9 and n['release_tick'] is not None
             and n['release_tick']>n['onset_tick']]
    if len(notes)>MAX_NOTES or len(notes)*len(lines)>MAX_PARTITION_WORK:
        return {'status':'blocked_budget','eligible_notes':len(notes),'source_lines':len(lines),'relations':[]}
    rows = []; counts = Counter(); covered_note_ids = set()
    for line, melody in sorted(lines.items()):
        frames = list(stable_background(n for n in notes if _layer(n)!=line))
        starts = [f['span_ticks'][0] for f in frames]
        # Each target note is compared slice by slice against every stable
        # background frame it actually overlaps after a background-covered
        # attack.  A slice is one emitted line: span = note gate x frame
        # intersection, grouped by frame and intersection so every compared
        # note shares that exact span.  A note without background at its
        # attack is counted per note and produces no slice.
        groups = {}
        for n in melody:
            counts['target_notes'] += 1
            i = bisect_right(starts,n['onset_tick'])-1
            if i<0 or n['onset_tick']>=frames[i]['span_ticks'][1]:
                counts['no_background_at_attack'] += 1
                continue
            j = i
            while j < len(frames) and frames[j]['span_ticks'][0] < n['release_tick']:
                lo = max(n['onset_tick'], frames[j]['span_ticks'][0])
                hi = min(n['release_tick'], frames[j]['span_ticks'][1])
                if lo < hi:
                    if len({k%12 for k in frames[j]['keys']}) < 2:
                        counts['insufficient_background_classes'] += 1
                    else:
                        groups.setdefault((j,lo,hi), []).append(n)
                j += 1
        for (i,lo,hi), group in groups.items():
            frame = frames[i]
            readings = _readings(frame['keys'])
            if not readings:
                counts['no_declared_chord_reading'] += len(group)
                continue
            counts['covered_target_slices'] += len(group)
            covered_note_ids.update(n['id'] for n in group)
            counts['stable_background_windows'] += 1
            counts['multiple_readings_windows'] += len(readings)>1
            comparisons = [_describe(c,frame['keys'],group) for c in readings]
            counts['reading_note_comparisons'] += len(readings)*len(group)
            counts['scale_hypotheses_without_full_coverage'] += sum(bool(s['outside_note_ids']) for c in comparisons for s in c['scale_comparison'])
            rows.append({'line':line,'span_ticks':[lo,hi], 'background_span_ticks':frame['span_ticks'],
                         'background':frame,
                         'target_note_ids':[n['id'] for n in group], 'comparisons':comparisons})
    counts['covered_target_notes'] = len(covered_note_ids)
    fields=('target_notes','no_background_at_attack','covered_target_slices','covered_target_notes',
            'insufficient_background_classes','no_declared_chord_reading','stable_background_windows',
            'multiple_readings_windows','reading_note_comparisons','scale_hypotheses_without_full_coverage')
    return {'status':'observed','counts':{k:counts[k] for k in fields},'relations':rows}
