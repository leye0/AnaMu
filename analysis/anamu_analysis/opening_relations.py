"""Opening extent alternatives and recurring accompaniment after an entry."""
from itertools import combinations
from .subject_relations import entry_prefix
from .melodic_relations import split_at_extended_silences, key_interval_overlap


def _continuation(earlier, later, lines, min_attacks):
    """Whole attacks of the previous opening after its proposed end."""
    start = max(earlier['span_ticks'][1], later['span_ticks'][0])
    end = later['span_ticks'][1]
    if start >= end:
        return []
    notes = [n for n in lines[earlier['line']]
             if n['onset_tick'] < end and n['release_tick'] > start]
    if len(notes) < min_attacks or any(n['onset_tick'] < start or n['release_tick'] > end for n in notes):
        return []
    return notes


def _accompaniment_pairs(reference, entries, lines, min_attacks):
    complete = [e for e in entries if e['coverage'] == 'complete']
    continuations = []
    for a,b in zip(complete,complete[1:]):
        if a['span_ticks'][0] >= b['span_ticks'][0]:
            continue
        notes = _continuation(a,b,lines,min_attacks)
        if not notes:
            continue
        offset = notes[0]['onset_tick']-b['span_ticks'][0]
        fragments = []
        for i in range(len(reference)-len(notes)+1):
            match = entry_prefix(reference[i:i+len(notes)],notes,min_attacks)
            if match and match['coverage']=='complete':
                fragments.append({'reference_attack_offset':i,'note_ids':[n['id'] for n in reference[i:i+len(notes)]],
                                  'shift_semitones':match['pitch_shift_semitones']})
        occurrence = {'line':a['line'],'accompanied_line':b['line'],
                      'accompanied_entry_tick':b['span_ticks'][0], 'relative_offset_ticks':offset,
                      'span_ticks':[notes[0]['onset_tick'],notes[-1]['release_tick']],
                      'note_ids':[n['id'] for n in notes],'subject_fragment_matches':fragments}
        continuations.append((occurrence,notes))
    pairs = []
    for (a,x),(b,y) in combinations(continuations,2):
        if a['relative_offset_ticks'] != b['relative_offset_ticks'] or len(x)!=len(y):
            continue
        relation = entry_prefix(x,y,min_attacks)
        if not relation or relation['coverage']!='complete':
            continue
        pairs.append({'relation':'recurring_subject_derived_accompaniment' if a['subject_fragment_matches'] or b['subject_fragment_matches']
                      else 'recurring_accompaniment_candidate', 'first':a,'second':b,
                      'comparison':relation,'countersubject_function':'not_established'})
    return [o for o,_ in continuations],pairs


def opening_extent_candidates(lines, min_attacks=4):
    """Compare first entries without requiring a rest after the subject.

    Every distinct maximal matching prefix length is an alternative, not a
    voted subject boundary. Only first rest-bounded windows are searched.
    """
    if min_attacks < 3:
        raise ValueError('minimum three attacks')
    starts = sorted((ns[0]['onset_tick'],line) for line,ns in lines.items() if ns)
    if len(starts)<2 or starts[0][0]==starts[1][0]:
        return
    ref_line = starts[0][1]
    windows = {line:split_at_extended_silences(lines[line])[0] for _,line in starts}
    opening = windows[ref_line]
    lengths = set()
    maxima = []
    for tick,line in starts[1:]:
        match = entry_prefix(opening,windows[line],min_attacks)
        if match:
            lengths.add(match['matched_attacks'])
            maxima.append(dict(match,line=line))
    if not lengths:
        return
    alternatives = []
    for length in sorted(lengths):
        reference = opening[:length]
        entries = []
        for _,line in starts:
            result = entry_prefix(reference,windows[line],min_attacks)
            if result:
                entries.append(dict(result,line=line))
        overlaps = []
        for a,b in combinations(entries,2):
            delay = b['span_ticks'][0]-a['span_ticks'][0]
            if delay<=0 or b['span_ticks'][0]>=a['span_ticks'][1]:
                continue
            x,y = windows[a['line']][:a['matched_attacks']],windows[b['line']][:b['matched_attacks']]
            overlaps.append({'lines':[a['line'],b['line']], 'delay_ticks':delay,
                             'span_overlap_ticks':min(a['span_ticks'][1],b['span_ticks'][1])-b['span_ticks'][0],
                             'key_interval_overlap_ticks':key_interval_overlap(x,y),
                             'both_complete':a['coverage']==b['coverage']=='complete'})
        continuations,pairs = _accompaniment_pairs(reference,entries,lines,min_attacks-1 if min_attacks>3 else 3)
        alternatives.append({'reference_attacks':length,'reference_note_ids':[n['id'] for n in reference],
                             'entries':entries,'complete_entry_count':sum(e['coverage']=='complete' for e in entries),
                             'delayed_overlaps':overlaps,'continuations':continuations,'recurring_accompaniments':pairs})
    yield {'relation':'opening_extent_alternatives','reference_line':ref_line,
           'span_ticks':[opening[0]['onset_tick'],max(e['span_ticks'][1] for a in alternatives for e in a['entries'])],
           'opening_window_attack_count':len(opening),'maximal_cross_line_prefixes':maxima,
           'alternatives':alternatives,'subject_extent_and_countersubject':'not_established'}
