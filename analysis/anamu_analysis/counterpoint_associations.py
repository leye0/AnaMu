"""Recurring subject/companion combinations relative to a selected reference.

Compare observed realizations, not inferred subject boundaries or stylistic
correctness. Use exact transposition and relative attack dates; gate equality
and actual vertical encounters are separate evidence.
"""
from itertools import combinations
from .subject_relations import entry_prefix
from .melodic_relations import split_at_extended_silences
from .contrapuntal_relations import BASS_CONSONANT
from .motif_companion_roles import role_transfer


def _entries(lines, reference, minimum, limit):
    result = []
    for line, notes in sorted(lines.items()):
        for window in split_at_extended_silences(notes):
            for i in range(len(window)-len(reference)+1):
                selected = window[i:i+len(reference)]
                match = entry_prefix(reference, selected, minimum)
                if match and match['coverage'] == 'complete':
                    result.append((line, selected, match))
                    if len(result) > limit:
                        return None
    return sorted(result, key=lambda e: (e[1][0]['onset_tick'], e[0]))


def _companions(entry, lines, minimum):
    line, subject, match = entry
    start, end = match['span_ticks']
    for other, notes in sorted(lines.items()):
        if other == line:
            continue
        selected = [n for n in notes if start <= n['onset_tick'] and n['release_tick'] <= end]
        for window in split_at_extended_silences(selected):
            if len(window) >= minimum:
                yield other, window


def _matching_runs(a, b, start_a, start_b, minimum):
    """Maximal contiguous matches with equal entry-relative attack positions."""
    i = j = 0
    while i < len(a) and j < len(b):
        x, y = a[i]['onset_tick']-start_a, b[j]['onset_tick']-start_b
        if x < y:
            i += 1
        elif y < x:
            j += 1
        else:
            shift = b[j]['midi_key']-a[i]['midi_key']
            end_i, end_j = i+1, j+1
            while end_i < len(a) and end_j < len(b):
                p, q = a[end_i], b[end_j]
                if q['midi_key']-p['midi_key'] != shift or q['onset_tick']-start_b != p['onset_tick']-start_a:
                    break
                end_i += 1
                end_j += 1
            if end_i-i >= minimum and len({n['midi_key'] for n in a[i:end_i]}) > 1:
                yield a[i:end_i], b[j:end_j], shift
            i, j = end_i, end_j


def _encounters(subject, companion):
    """Actual half-open intersections; interval signed companion minus subject."""
    start = subject[0]['onset_tick']
    i = j = 0
    while i < len(subject) and j < len(companion):
        a, b = subject[i], companion[j]
        left = max(a['onset_tick'], b['onset_tick'])
        right = min(a['release_tick'], b['release_tick'])
        if left < right:
            gap = b['midi_key']-a['midi_key']
            yield {'relative_span_ticks': [left-start,right-start],
                   'subject_note_id': a['id'], 'companion_note_id': b['id'],
                   'signed_interval_semitones': gap,
                   'pair_relative_consonance': abs(gap)%12 in BASS_CONSONANT}
        if a['release_tick'] <= b['release_tick']:
            i += 1
        else:
            j += 1


def _reference_fragments(reference, notes, minimum):
    """Maximal matches at each offset, including partial derivation of a line."""
    matches = []
    covered = set()
    for i in range(len(reference)-minimum+1):
        for j in range(len(notes)-minimum+1):
            m = entry_prefix(reference[i:], notes[j:], minimum)
            if not m:
                continue
            count = m['matched_attacks']
            if i and j and (reference[i-1]['midi_key']-notes[j-1]['midi_key'] ==
                            reference[i]['midi_key']-notes[j]['midi_key'] and
                            reference[i-1]['onset_tick']-notes[j-1]['onset_tick'] ==
                            reference[i]['onset_tick']-notes[j]['onset_tick']):
                continue
            covered.update(range(j,j+count))
            matches.append({'reference_offset':i,'companion_offset':j,'matched_attacks':count})
    return matches, sorted(covered)


def _compare_encounters(a,b):
    """Compare common coactive time even if attacks or releases diverge."""
    i = j = shared = 0
    changes = []
    while i < len(a) and j < len(b):
        p,q = a[i],b[j]
        x,y = p['relative_span_ticks'],q['relative_span_ticks']
        start,end = max(x[0],y[0]),min(x[1],y[1])
        if start < end:
            shared += end-start
            if p['pair_relative_consonance'] != q['pair_relative_consonance']:
                changes.append({'relative_span_ticks':[start,end],
                    'first_interval_semitones':p['signed_interval_semitones'],
                    'second_interval_semitones':q['signed_interval_semitones'],
                    'first_consonant':p['pair_relative_consonance'],
                    'second_consonant':q['pair_relative_consonance']})
        if x[1] <= y[1]:
            i += 1
        else:
            j += 1
    return shared,changes


def _compare(a, b, x, y, companion_shift, reference, minimum, entry_membership):
    la, sa, ma = a
    lb, sb, mb = b
    ca, na = x
    cb, nb = y
    # Two separate occurrences, not two views of the same encoded attacks.
    if {n['id'] for n in sa+na} & {n['id'] for n in sb+nb}:
        return None
    va, vb = list(_encounters(sa,na)), list(_encounters(sb,nb))
    if not va or not vb:
        return None
    subject_shift = mb['pitch_shift_semitones']-ma['pitch_shift_semitones']
    relative_shift = companion_shift-subject_shift
    same_grid = [v['relative_span_ticks'] for v in va] == [v['relative_span_ticks'] for v in vb]
    ia, ib = [[v['signed_interval_semitones'] for v in vs] for vs in (va,vb)]
    reversed_order = ((all(n>0 for n in ia) and all(n<0 for n in ib)) or
                      (all(n<0 for n in ia) and all(n>0 for n in ib)))
    exact_octave = same_grid and reversed_order and abs(relative_shift)==12
    classification = ('observed_octave_exchange' if exact_octave else
        'observed_register_exchange' if reversed_order else
        'common_transposition' if same_grid and relative_shift==0 else
        'changed_relative_disposition')
    fragments, covered = _reference_fragments(reference,na,minimum)
    first_entry_notes = [n['id'] for n in na if n['id'] in entry_membership]
    second_entry_notes = [n['id'] for n in nb if n['id'] in entry_membership]
    shared, changes = _compare_encounters(va,vb)
    if len(covered)==len(na):
        kind = 'reference_fragments_cover_companion'
    elif covered:
        kind = 'partly_reference_fragment_compatible'
    else:
        kind = 'no_exact_reference_fragment_found'
    def realization(line, subject, other, notes, encounters):
        return {'subject_line':line,'subject_note_ids':[n['id'] for n in subject],
                'subject_span_ticks':[subject[0]['onset_tick'],subject[-1]['release_tick']],
                'companion_line':other,'companion_note_ids':[n['id'] for n in notes],
                'companion_span_ticks':[notes[0]['onset_tick'],notes[-1]['release_tick']],
                'encounters':encounters}
    return {'relation':'recurring_entry_companion_combination',
            'classification':classification,'matched_companion_attacks':len(na),
            **role_transfer([la,lb],[ca,cb]),
            'subject_shift_semitones':subject_shift,'companion_shift_semitones':companion_shift,
            'relative_shift_semitones':relative_shift,'same_encounter_grid':same_grid,
            'subject_gate_equality':all(p['key_duration_ticks']==q['key_duration_ticks'] for p,q in zip(sa,sb)),
            'companion_gate_equality':all(p['key_duration_ticks']==q['key_duration_ticks'] for p,q in zip(na,nb)),
            'strict_register_order_reversed':reversed_order,'reference_fragment_matches':fragments,
            'companion_attack_indices_covered_by_fragments':covered,'companion_kind':kind,
            'first_companion_note_ids_in_complete_entries':first_entry_notes,
            'second_companion_note_ids_in_complete_entries':second_entry_notes,
            'first':realization(la,sa,ca,na,va),'second':realization(lb,sb,cb,nb,vb),
            'shared_coactive_ticks':shared,
            'first_coactive_ticks':sum(v['relative_span_ticks'][1]-v['relative_span_ticks'][0] for v in va),
            'second_coactive_ticks':sum(v['relative_span_ticks'][1]-v['relative_span_ticks'][0] for v in vb),
            'consonance_changes_on_common_coactive_time':changes,
            'span_ticks':[sa[0]['onset_tick'],max(sa[-1]['release_tick'],sb[-1]['release_tick'])]}


def counterpoint_associations(lines, reference_note_ids, minimum=3, entry_limit=64, comparison_limit=12000, note_limit=4096):
    """Search every complete exact entry of an existing candidate extent.

    Bounds are explicit. No positive result is required; no complete coverage
    is asserted if the entry or comparison budget prevents the search.
    """
    lookup = {n['id']:n for ns in lines.values() for n in ns}
    reference = [lookup[uid] for uid in reference_note_ids]
    if len(reference) < minimum:
        return None
    out = {'reference_note_ids':list(reference_note_ids),'reference_attacks':len(reference),
           'complete_entry_count':None,'comparison_count':0,'entry_limit':entry_limit,
           'comparison_limit':comparison_limit,'note_limit':note_limit,
           'search_complete_under_contract':False,'combinations':[]}
    if len(lookup)>note_limit:
        out['reason'] = 'note_limit_exceeded'
        return out
    entries = _entries(lines,reference,minimum,entry_limit)
    if entries is None:
        out['reason'] = 'entry_limit_exceeded'
        return out
    out.update(complete_entry_count=len(entries),search_complete_under_contract=True)
    entry_membership = {n['id'] for _,ns,_ in entries for n in ns}
    companions = [list(_companions(e,lines,minimum)) for e in entries]
    for i,j in combinations(range(len(entries)),2):
        a,b = entries[i], entries[j]
        ta,tb = a[1][0]['onset_tick'],b[1][0]['onset_tick']
        if ta == tb:
            continue
        for ca,na in companions[i]:
            for cb,nb in companions[j]:
                if out['comparison_count'] >= comparison_limit:
                    out.update(search_complete_under_contract=False,reason='comparison_limit_exceeded')
                    return out
                out['comparison_count'] += 1
                for x,y,shift in _matching_runs(na,nb,ta,tb,minimum):
                    row = _compare(a,b,(ca,x),(cb,y),shift,reference,minimum,entry_membership)
                    if row:
                        out['combinations'].append(row)
    return out
