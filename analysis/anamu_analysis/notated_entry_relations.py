"""Compare a selected notated model using sounding and spelled pitch axes."""
from .subject_relations import entry_prefix
from .melodic_relations import key_interval_overlap


def _comparison(reference, response, pitch_axis, head_extension, min_attacks):
    if len(response)<min_attacks:
        return None
    if pitch_axis=='midi_key' and not head_extension:
        strict = entry_prefix(reference,response,min_attacks)
        if strict is None:
            return None
        count = strict['matched_attacks']
        difference = strict['first_difference']
        if difference:
            difference = {'reference_note_id':difference['reference_note_id'],
                          'response_note_id':difference['response_note_id'],
                          'expected_pitch_coordinate':difference['expected_key'],
                          'actual_pitch_coordinate':difference['observed_key'],
                          'expected_tick':difference['expected_tick'],
                          'actual_tick':difference['observed_tick']}
        return _describe(reference,response,pitch_axis,strict['pitch_shift_semitones'],0,count,difference)
    shift = response[0][pitch_axis]-reference[0][pitch_axis]
    delay = response[0]['onset_tick']-reference[0]['onset_tick']
    difference = None
    count = 0
    for i,(a,b) in enumerate(zip(reference,response)):
        expected_tick = a['onset_tick']+delay+(head_extension if i else 0)
        if b[pitch_axis]!=a[pitch_axis]+shift or b['onset_tick']!=expected_tick:
            difference = {'reference_note_id':a['id'],'response_note_id':b['id'],
                          'expected_pitch_coordinate':a[pitch_axis]+shift,'actual_pitch_coordinate':b[pitch_axis],
                          'expected_tick':expected_tick,'actual_tick':b['onset_tick']}
            break
        count += 1
    if count<min_attacks:
        return None
    return _describe(reference,response,pitch_axis,shift,head_extension,count,difference)


def _describe(reference,response,pitch_axis,shift,head_extension,count,difference):
    actual = response[:count]
    chromatic_shift = actual[0]['midi_key']-reference[0]['midi_key']
    residuals = [b['midi_key']-a['midi_key']-chromatic_shift for a,b in zip(reference,actual)]
    return {'pitch_axis':pitch_axis,'pitch_shift':shift,'head_extension_ticks':head_extension,
            'matched_attacks':count,'complete':count==len(reference),'first_difference':difference,
            'stop_reason':'reference_complete' if count==len(reference) else 'divergence' if difference else 'response_window_end',
            'chromatic_shift_semitones':chromatic_shift,'chromatic_residuals_semitones':residuals,
            'duration_differences_ticks':[b['key_duration_ticks']-a['key_duration_ticks'] for a,b in zip(reference,actual)],
            'note_ids':[b['id'] for b in actual], 'span_ticks':[actual[0]['onset_tick'],actual[-1]['release_tick']]}


def compare_notated_prefix(reference,response,min_attacks=3):
    """Retain strict and spelling-based alternatives without assigning function.

    The optional head extension requires a longer first written note with no
    intervening rest in either realization; every subsequent attack date must
    have the same offset. Durations are otherwise evidence, not a filter.
    """
    if min_attacks<3 or len(reference)<min_attacks or len(response)<min_attacks:
        return []
    if len({n['midi_key'] for n in reference[:min_attacks]})<2:
        return []
    extensions = [0]
    a,b = reference[:2],response[:2]
    extension = b[0]['key_duration_ticks']-a[0]['key_duration_ticks']
    if extension>0 and a[0]['release_tick']==a[1]['onset_tick'] and b[0]['release_tick']==b[1]['onset_tick']:
        extensions.append(extension)
    result = []
    for ext in extensions:
        for axis in ('midi_key','diatonic_index'):
            rel = _comparison(reference,response,axis,ext,min_attacks)
            if rel:
                result.append(rel)
    return result


def scan_notated_entries(reference,runs,min_attacks=3):
    """Search explicitly separated monophonic runs against a chosen model."""
    if len(reference)<min_attacks:
        raise ValueError('Reference shorter than minimum prefix')
    entries = []
    by_id = {n['id']:n for line_runs in runs.values() for ns in line_runs for n in ns}
    for line,line_runs in runs.items():
        for ns in line_runs:
            for i in range(len(ns)-min_attacks+1):
                options = compare_notated_prefix(reference,ns[i:i+len(reference)],min_attacks)
                if not options:
                    continue
                best = max(options,key=lambda c:(c['matched_attacks'],not c['head_extension_ticks'],c['pitch_axis']=='midi_key'))
                entries.append({'line':line,'start_tick':ns[i]['onset_tick'],'source_row':ns[i]['source_row'],
                                'complete':best['complete'],'best':best,'comparisons':options})
    entries.sort(key=lambda e:(e['start_tick'],e['line']))
    overlaps = entry_overlaps(entries,by_id)
    return {'entries':entries,'delayed_cross_line_overlaps':overlaps,
            'reference_attacks':len(reference),'reference_note_ids':[n['id'] for n in reference],
            'full_length_windows':sum(max(0,len(ns)-len(reference)+1) for line_runs in runs.values() for ns in line_runs),
            'subject_and_tonal_answer_function':'not_established'}


def entry_overlaps(entries, by_id):
    """Compare ordered entry occurrences using their selected note evidence."""
    overlaps = []
    for i,a in enumerate(entries):
        x = a['best']
        for j,b in enumerate(entries[i+1:],i+1):
            y = b['best']
            if b['start_tick']>=x['span_ticks'][1]:
                break
            if a['line']==b['line'] or a['start_tick']==b['start_tick'] or not (a['complete'] or b['complete']):
                continue
            overlaps.append({'entry_indices':[i,j],'delay_ticks':b['start_tick']-a['start_tick'],
                             'span_overlap_ticks':min(x['span_ticks'][1],y['span_ticks'][1])-b['start_tick'],
                             'written_note_overlap_ticks':key_interval_overlap([by_id[u] for u in x.get('realization_note_ids',x['note_ids'])],
                                                                               [by_id[u] for u in y.get('realization_note_ids',y['note_ids'])]),
                             'both_complete':a['complete'] and b['complete']})
    return overlaps
