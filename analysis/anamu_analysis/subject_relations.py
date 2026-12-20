"""Reference-relative entry coverage, independent of thematic interpretation."""
from fractions import Fraction
from .melodic_relations import split_at_extended_silences, key_interval_overlap


def entry_prefix(reference, response, min_attacks=3):
    """Strict transposition and equal relative attack dates; preserve divergence.

    The caller selects the reference and the response search window. A shorter
    prefix is never promoted to a complete entry, even if its span overlaps.
    """
    if min_attacks < 3 or len(reference) < min_attacks or len(response) < min_attacks:
        return None
    if len({n['midi_key'] for n in reference[:min_attacks]}) < 2:
        return None
    delta = response[0]['midi_key']-reference[0]['midi_key']
    delay = response[0]['onset_tick']-reference[0]['onset_tick']
    length = 0
    difference = None
    for a,b in zip(reference,response):
        if (b['midi_key']-a['midi_key'],b['onset_tick']-a['onset_tick']) != (delta,delay):
            difference = {'reference_note_id':a['id'],'response_note_id':b['id'],
                          'expected_key':a['midi_key']+delta,'observed_key':b['midi_key'],
                          'expected_tick':a['onset_tick']+delay,'observed_tick':b['onset_tick']}
            break
        length += 1
    if length < min_attacks:
        return None
    selected = response[:length]
    return {'matched_attacks':length,'reference_attacks':len(reference),
            'coverage_fraction':[Fraction(length,len(reference)).numerator,Fraction(length,len(reference)).denominator],
            'coverage':'complete' if length==len(reference) else 'prefix_only',
            'stop_reason':'reference_complete' if length==len(reference) else 'divergence' if difference else 'response_window_end',
            'first_difference':difference,'pitch_shift_semitones':delta,
            'matched_durations_equal':all(a['key_duration_ticks']==b['key_duration_ticks'] for a,b in zip(reference,selected)),
            'note_ids':[n['id'] for n in selected], 'span_ticks':[selected[0]['onset_tick'],selected[-1]['release_tick']]}


def entry_coverage(lines, min_attacks=3):
    """Compare the earliest uniquely starting rest-bounded cell to later windows.

    Only report when a full transposed cross-layer recurrence supports the
    reference. Search every start in each later window, not marker labels.
    The initial window is a proposed extent, not a subject definition.
    """
    if len(lines)<2:
        return
    starts = sorted((ns[0]['onset_tick'],line) for line,ns in lines.items() if ns)
    if len(starts)<2 or starts[0][0]==starts[1][0]:
        return
    ref_line = starts[0][1]
    reference = split_at_extended_silences(lines[ref_line])[0]
    if len(reference)<min_attacks+1:
        return
    entries = []
    for line,ns in sorted(lines.items()):
        for window in split_at_extended_silences(ns):
            for i,n in enumerate(window):
                if n['onset_tick']<reference[0]['onset_tick']:
                    continue
                candidate = entry_prefix(reference,window[i:],min_attacks)
                if candidate:
                    entries.append(dict(candidate,line=line))
    if not any(e['line']!=ref_line and e['coverage']=='complete' for e in entries):
        return
    entries.sort(key=lambda e:(e['span_ticks'][0],e['line']))
    note_by_id = {n['id']:n for ns in lines.values() for n in ns}
    overlaps = []
    for i,a in enumerate(entries):
        for j,b in enumerate(entries[i+1:],i+1):
            delay = b['span_ticks'][0]-a['span_ticks'][0]
            if b['span_ticks'][0]>=a['span_ticks'][1]:
                break
            if not delay or a['line']==b['line']:
                continue
            overlap = min(a['span_ticks'][1],b['span_ticks'][1])-b['span_ticks'][0]
            if overlap>0:
                overlaps.append({'entry_indices':[i,j],'delay_ticks':delay,'span_overlap_ticks':overlap,
                                 'key_interval_overlap_ticks':key_interval_overlap(
                                     [note_by_id[uid] for uid in a['note_ids']],
                                     [note_by_id[uid] for uid in b['note_ids']]),
                                 'both_complete':a['coverage']==b['coverage']=='complete'})
    yield {'relation':'reference_relative_entry_coverage','reference_line':ref_line,
           'reference_note_ids':[n['id'] for n in reference], 'reference_attacks':len(reference),
           'reference_span_ticks':[reference[0]['onset_tick'],reference[-1]['release_tick']],
           'span_ticks':[reference[0]['onset_tick'],max(e['span_ticks'][1] for e in entries)],
           'entries':entries,'delayed_cross_line_overlaps':overlaps,'subject_and_stretto_function':'not_established'}
