"""Explicit subject/answer templates and simultaneous written attack positions."""
from .notated_entry_relations import compare_notated_prefix, _describe, entry_overlaps
from .endpoint_relations import endpoint_variants
from .thematic_variants import scan_thematic_variants


def attack_positions(events):
    """One position per written attack; chord members retain source-event identity."""
    for event in events:
        if event['kind']=='note':
            yield [dict(event,source_event_id=event['id'])]
        else:
            yield [dict(event,kind='note',id=f"{event['id']}:member:{i}",
                        source_event_id=event['id'],midi_key=key,diatonic_index=degree,
                        key_duration_ticks=event['release_tick']-event['onset_tick'])
                   for i,(key,degree) in enumerate(zip(event['midi_keys'],event['diatonic_indices']))]


def select_reference(positions, start, length):
    """An explicit monophonic template; do not infer a path through a chord."""
    selected = positions[start:start+length]
    if start<0 or len(selected)!=length or any(len(p)!=1 for p in selected):
        raise ValueError('Reference must contain the requested number of single-note attack positions')
    return [p[0] for p in selected]


def grouped_comparisons(reference, positions, minimum):
    if len(positions)<minimum:
        return []
    if all(len(p)==1 for p in positions):
        return compare_notated_prefix(reference,[p[0] for p in positions],minimum)
    if len({n['midi_key'] for n in reference[:minimum]})<2:
        return []
    result = []
    for first in positions[0]:
        extensions = [0]
        extension = first['key_duration_ticks']-reference[0]['key_duration_ticks']
        if (extension>0 and reference[0]['release_tick']==reference[1]['onset_tick']
                and first['release_tick']==positions[1][0]['onset_tick']):
            extensions.append(extension)
        for ext in extensions:
            for axis in ('midi_key','diatonic_index'):
                shift = first[axis]-reference[0][axis]
                delay = first['onset_tick']-reference[0]['onset_tick']
                path = [first]
                difference = None
                for i,(a,p) in enumerate(zip(reference[1:],positions[1:]),1):
                    expected = a[axis]+shift
                    tick = a['onset_tick']+delay+ext
                    choices = [n for n in p if n[axis]==expected and n['onset_tick']==tick]
                    if len(choices)!=1:
                        difference = {'reference_note_id':a['id'],'expected_pitch_coordinate':expected,
                                      'expected_tick':tick,'actual_tick':p[0]['onset_tick'],
                                      'available_pitch_coordinates':[n[axis] for n in p],
                                      'response_note_ids':[n['id'] for n in p],
                                      'reason':'ambiguous_matching_pitch' if choices else 'no_matching_pitch_and_date'}
                        break
                    path.append(choices[0])
                if len(path)>=minimum:
                    result.append(_describe(reference,path,axis,shift,ext,len(path),difference))
    return result


def scan_grouped_entries(templates, spines, minimum=3, allow_chords=True, allow_endpoint_variants=False, allow_thematic_variants=False, thematic_prefix_fraction='3/4'):
    """Scan templates independently and merge matches at the same written start.

    Templates have one common length; no new entry is counted for a second
    compatible template. Chord positions require a unique matching member
    for each pitch axis. No lowest/highest-note rule or voice separation.
    """
    lengths = {len(t['notes']) for t in templates}
    if len(lengths)!=1 or minimum<3 or next(iter(lengths))<minimum:
        raise ValueError('Templates must have the same length, at least the minimum prefix')
    length = next(iter(lengths))
    positions = {line:list(attack_positions(ns)) for line,ns in spines.items()}
    by_id = {n['id']:n for ps in positions.values() for p in ps for n in p}
    runs = []
    for line,ps in positions.items():
        if allow_chords:
            runs.append((line,ps))
        else:
            start = 0
            for i,p in enumerate(ps):
                if len(p)>1:
                    runs.append((line,ps[start:i]))
                    start = i+1
            runs.append((line,ps[start:]))
    entries = []
    for line,ps in runs:
        for i in range(len(ps)-minimum+1):
            options = []
            for t in templates:
                comparisons = grouped_comparisons(t['notes'],ps[i:i+length],minimum)
                if allow_endpoint_variants:
                    comparisons.extend(endpoint_variants(t['notes'],ps[i:i+length+1]))
                for c in comparisons:
                    selected = [by_id[u] for u in c['note_ids']]
                    c['template_id'] = t['id']
                    c['source_event_ids'] = [n['source_event_id'] for n in selected]
                    offsets = c.get('position_offsets',range(len(selected)))
                    c['chord_positions'] = [{'attack_offset':j,'selected_note_id':n['id'],
                                             'source_event_id':n['source_event_id'],
                                             'selected_midi_key':n['midi_key'],
                                             'other_midi_keys':[x['midi_key'] for x in ps[i+j] if x['id']!=n['id']]}
                                            for j,n in zip(offsets,selected) if len(ps[i+j])>1]
                    options.append(c)
            if not options:
                continue
            best = max(options,key=lambda c:(c['matched_attacks'],not c.get('endpoint_variant'),not c['head_extension_ticks'],c['pitch_axis']=='midi_key'))
            entries.append({'line':line,'start_tick':ps[i][0]['onset_tick'],'source_row':ps[i][0]['source_row'],
                            'complete':best['complete'],'best':best,'comparisons':options})
    entries.sort(key=lambda e:(e['start_tick'],e['line']))
    result = {'entries':entries,'delayed_cross_line_overlaps':entry_overlaps(entries,by_id),
            'reference_attacks':length,'reference_note_ids':[n['id'] for n in templates[0]['notes']],
            'templates':[{'id':t['id'],'line':t['line'],'start_attack':t['start_attack'],
                          'note_ids':[n['id'] for n in t['notes']]} for t in templates],
            'full_length_windows':sum(max(0,len(ps)-length+1) for _,ps in runs),
            'subject_and_tonal_answer_function':'not_established'}
    if allow_thematic_variants:
        complete_starts = {(e['line'],e['start_tick']) for e in entries if e['complete']}
        result['thematic_variants'] = scan_thematic_variants(templates,runs,complete_starts,prefix_fraction=thematic_prefix_fraction)
    return result
