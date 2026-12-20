"""Harmonic roles of source-line notes under independently stable key activity."""
from bisect import bisect_right
from collections import Counter, defaultdict
from .jazz_voicings import QUALITIES, SCALES, chord_candidates, tension_classification
from .contrapuntal_relations import grid_position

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


def _describe(reading, keys, melody, metric_grid=None, source_line=None):
    root = reading['root_pc']
    pcs = {k%12 for k in keys}
    roles = []
    # The following-note lookup uses the complete source line when the
    # caller provides it: groups may be singletons per intersected slice,
    # so the next note of the same line often sits in another group.  The
    # lookup is by onset order in that line; melody itself still defines
    # which notes are described (spans and encoded fields unchanged).
    next_by_id = {}
    if source_line:
        ordered = sorted(source_line, key=lambda x: (x['onset_tick'], x['id']))
        next_by_id = {a['id']: b for a, b in zip(ordered, ordered[1:])}
    for idx, n in enumerate(melody):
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
        # Encoded context for extension/tension targets (chantier 16):
        # metric_position is the declared-grid position only; unknown stays
        # explicit when the grid is absent.  next_in_source_line is the
        # following note of the same source line (complete line when
        # provided, otherwise the described melody itself), with its
        # motion in semitones, tick gap from this note's release, and its
        # membership to this reading's core.  Absence of a following note
        # in the line stays explicit.  Neither field states a perceived
        # accent nor a required resolution.
        row = {'note_id':n['id'],'tick':n['onset_tick'],'key':n['midi_key'],
                      'release_tick':n['release_tick'],'relative_pc':rel,'role':role,'pitch_class_in_background':pc in pcs,
                      'bass_relation':('below_background' if n['midi_key']<min(keys) else
                                       'at_background_bass' if n['midi_key']==min(keys) else 'above_background'),
                      'compatible_scales_at_note':[name for name in reading['compatible_scales'] if rel in SCALES[name]],
                      'tension_classification':tension,
                      'collection_covered':tension['collection_covered'] if tension else None,
                      'covered_by_collections':tension['covered_by_collections'] if tension else None,
                      'declared_extension_available':tension['declared_extension_available'] if tension else None,
                      'tension_status':tension['status'] if tension else None,
                      'encoded_metric_position':None,
                      'encoded_metric_status':None,
                      'next_in_source_line':None,
                      'observed_context_status':None}
        if tension is not None:
            if metric_grid is not None:
                ticks_per_quarter, signatures = metric_grid
                row['encoded_metric_position'] = grid_position(n['onset_tick'], ticks_per_quarter, signatures)
            row['encoded_metric_status'] = ('observed' if row['encoded_metric_position'] is not None
                                            else 'unknown_no_declared_grid')
            nxt = next_by_id.get(n['id'])
            if nxt is None and not source_line:
                nxt = melody[idx+1] if idx+1 < len(melody) else None
            if nxt is not None:
                nxt_rel = (nxt['midi_key']-root)%12
                row['next_in_source_line'] = {
                    'note_id':nxt['id'],'key':nxt['midi_key'],'tick':nxt['onset_tick'],
                    'release_tick':nxt['release_tick'],'relative_pc':nxt_rel,
                    'move_semitones':nxt['midi_key']-n['midi_key'],
                    'gap_ticks_from_release':nxt['onset_tick']-n['release_tick'],
                    'onset_gap_ticks':nxt['onset_tick']-n['onset_tick'],
                    'in_core':nxt_rel in reading['core_intervals'],
                    'pitch_class_in_background':(nxt['midi_key']%12) in pcs}
            prefix = '' if row['encoded_metric_position'] is not None else 'unknown_encoded_grid_'
            if row['next_in_source_line'] is not None and row['next_in_source_line']['in_core']:
                row['observed_context_status'] = prefix + 'next_in_core_observed'
            elif row['next_in_source_line'] is None:
                row['observed_context_status'] = prefix + 'no_following_note_in_window'
            else:
                row['observed_context_status'] = prefix + 'next_not_in_core_observed'
        roles.append(row)
    scales = [{'name':name,'pitch_classes':sorted((root+s)%12 for s in SCALES[name]),'outside_note_ids':[r['note_id'] for r in roles if name not in r['compatible_scales_at_note']]}
              for name in reading['compatible_scales']]
    non_core = [r for r in roles if r['tension_classification'] is not None]
    tension_counts = dict(Counter(r['tension_status'] for r in non_core))
    context_counts = dict(Counter(r['observed_context_status'] for r in non_core))
    return {'reading':reading,'notes':roles,'scale_comparison':scales,
            'scales_covering_all_target_notes':[r['name'] for r in scales if not r['outside_note_ids']],
            'non_core_tension_counts':tension_counts,
            'observed_context_counts':context_counts,
            'encoded_metric_unknown_note_ids':[r['note_id'] for r in non_core if r['encoded_metric_position'] is None],
            'next_in_core_note_ids':[r['note_id'] for r in non_core if (r['observed_context_status'] or '').endswith('next_in_core_observed')],
            'no_following_note_note_ids':[r['note_id'] for r in non_core if (r['observed_context_status'] or '').endswith('no_following_note_in_window')],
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
            metric_grid = (features['ticks_per_quarter'], features.get('time_signature_events') or [])
            comparisons = [_describe(c,frame['keys'],group,metric_grid,melody) for c in readings]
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
