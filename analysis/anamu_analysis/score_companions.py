"""Compare written companions of already recognized complete entry candidates."""
from collections import Counter
from itertools import combinations
from .counterpoint_associations import _matching_runs, _reference_fragments
from .melodic_relations import split_at_extended_silences
from .score_counterpoint import written_interval


def _axis(notes, axis):
    return [dict(n, midi_key=n[axis]) for n in notes]


def _windows(spines, line, start, end, minimum):
    for other, events in sorted(spines.items()):
        if other == line:
            continue
        run = []
        for n in events:
            if n['onset_tick'] >= end:
                break
            if n['release_tick'] <= start:
                continue
            if n['kind'] == 'note' and start <= n['onset_tick'] and n['release_tick'] <= end:
                run.append(n)
            else:
                for window in split_at_extended_silences(run):
                    if len(window) >= minimum:
                        yield other, window
                run = []
        for window in split_at_extended_silences(run):
            if len(window) >= minimum:
                yield other, window


def _encounters(subject, companion, start):
    i = j = 0
    result = []
    while i < len(subject) and j < len(companion):
        a, b = subject[i], companion[j]
        left, right = max(a['onset_tick'], b['onset_tick']), min(a['release_tick'], b['release_tick'])
        if left < right:
            result.append({'relative_span_ticks':[left-start,right-start],
                'subject_note_id':a['id'],'companion_note_id':b['id'],
                'signed_semitones':b['midi_key']-a['midi_key'],
                'signed_diatonic_steps':b['diatonic_index']-a['diatonic_index'],
                'written_interval':written_interval(a,b)})
        if a['release_tick'] <= b['release_tick']:
            i += 1
        else:
            j += 1
    return result


def _compare(a, b):
    i = j = shared = 0
    semitone_differences, diatonic_differences = set(), set()
    changes = []
    while i < len(a) and j < len(b):
        x,y = a[i],b[j]
        p,q = x['relative_span_ticks'],y['relative_span_ticks']
        start,end = max(p[0],q[0]),min(p[1],q[1])
        if start < end:
            shared += end-start
            semitone_differences.add(y['signed_semitones']-x['signed_semitones'])
            diatonic_differences.add(y['signed_diatonic_steps']-x['signed_diatonic_steps'])
            if x['written_interval']['family'] != y['written_interval']['family']:
                changes.append({'relative_span_ticks':[start,end],
                    'first_interval':x['written_interval'],'second_interval':y['written_interval'],
                    'first_note_ids':[x['subject_note_id'],x['companion_note_id']],
                    'second_note_ids':[y['subject_note_id'],y['companion_note_id']]})
        if p[1] <= q[1]:
            i += 1
        else:
            j += 1
    grid = bool(a and b) and [v['relative_span_ticks'] for v in a] == [v['relative_span_ticks'] for v in b]
    reversed_order = bool(a and b) and ((all(v['signed_semitones']>0 for v in a) and all(v['signed_semitones']<0 for v in b)) or
                         (all(v['signed_semitones']<0 for v in a) and all(v['signed_semitones']>0 for v in b)))
    family = 'changed_disposition'
    if grid and reversed_order and len(diatonic_differences)==1 and abs(next(iter(diatonic_differences))) in (7,9,11):
        steps=abs(next(iter(diatonic_differences)))
        family={7:'written_octave_exchange',9:'written_tenth_exchange',11:'written_twelfth_exchange'}[steps]
        if steps==7 and semitone_differences not in ({12},{-12}):
            family='diatonic_octave_exchange_with_chromatic_variation'
    elif reversed_order:
        family='register_exchange_unclassified'
    elif grid and semitone_differences=={0} and diatonic_differences=={0}:
        family='unchanged_written_disposition'
    return {'classification':family,'equal_encounter_grid':grid,'strict_register_reversal':reversed_order,
        'shared_coactive_ticks':shared,'relative_chromatic_differences':sorted(semitone_differences),
        'relative_diatonic_differences':sorted(diatonic_differences),'interval_family_changes':changes}


def written_companion_associations(spines, entries, reference_note_ids, minimum=3, entry_limit=64, comparison_limit=12000):
    """Reuse entry recognition, not another subject detector. Chord barriers split windows.

    Only exact, contiguous chromatic or written-diatonic companion recurrences at
    identical entry-relative attack times; no inference of a countersubject.
    Distinct source attacks required. Fourths stay contextual (pair-only model).
    """
    if minimum < 3:
        raise ValueError('At least three attacks are needed')
    lookup={n['id']:(line,n) for line,ns in spines.items() for n in ns if n['kind']=='note'}
    refs=[lookup[uid][1] for uid in reference_note_ids if uid in lookup]
    complete=[(i,e) for i,e in enumerate(entries) if e['complete']]
    result={'complete_entry_count':len(complete),'eligible_entry_count':0,'excluded_entries':[],
        'reference_fragment_search_available':len(refs)==len(reference_note_ids) and len(refs)>=minimum,
        'entry_limit':entry_limit,'comparison_limit':comparison_limit,'comparison_count':0,
        'search_complete_under_contract':False,'associations':[]}
    if len(complete)>entry_limit:
        result['reason']='entry_limit_exceeded'
        return result
    eligible=[]
    for i,e in complete:
        ids=e['best'].get('realization_note_ids',e['best']['note_ids'])
        if not ids or any(uid not in lookup or lookup[uid][0]!=e['line'] for uid in ids):
            result['excluded_entries'].append({'entry_index':i,'reason':'nonmonophonic_or_unresolved_realization'})
            continue
        notes=[lookup[uid][1] for uid in ids]
        a,b=e['best']['span_ticks']
        if len(ids)!=len(set(ids)) or any(x['release_tick']>y['onset_tick'] for x,y in zip(notes,notes[1:])) or any(not (a<=n['onset_tick']<n['release_tick']<=b) for n in notes):
            result['excluded_entries'].append({'entry_index':i,'reason':'ambiguous_or_unordered_realization'})
            continue
        eligible.append((i,e,notes,list(_windows(spines,e['line'],a,b,minimum))))
    result['eligible_entry_count']=len(eligible)
    result['search_complete_under_contract']=True
    member_ids={uid for _,e in complete for uid in e['best'].get('realization_note_ids',e['best']['note_ids'])}
    for (ia,a,sa,wa),(ib,b,sb,wb) in combinations(eligible,2):
        ta,tb=a['start_tick'],b['start_tick']
        if ta==tb:
            continue
        for la,na in wa:
            for lb,nb in wb:
                if result['comparison_count']>=comparison_limit:
                    result.update(search_complete_under_contract=False,reason='comparison_limit_exceeded')
                    return result
                result['comparison_count']+=1
                matches={}
                for axis in ('midi_key','diatonic_index'):
                    for x,y,shift in _matching_runs(_axis(na,axis),_axis(nb,axis),ta,tb,minimum):
                        key=(tuple(n['id'] for n in x),tuple(n['id'] for n in y))
                        matches.setdefault(key,{})[axis]=shift
                for (xa,xb),axes in matches.items():
                    if ({n['id'] for n in sa}|set(xa)) & ({n['id'] for n in sb}|set(xb)):
                        continue
                    x,y=([lookup[uid][1] for uid in ids] for ids in (xa,xb))
                    va,vb=_encounters(sa,x,ta),_encounters(sb,y,tb)
                    relation=_compare(va,vb)
                    if not relation['shared_coactive_ticks']:
                        continue
                    fragment_coverage=[]
                    for notes in (x,y):
                        covered=set()
                        if result['reference_fragment_search_available']:
                            for axis in ('midi_key','diatonic_index'):
                                _,indices=_reference_fragments(_axis(refs,axis),_axis(notes,axis),minimum)
                                covered.update(indices)
                        fragment_coverage.append(sorted(covered) if result['reference_fragment_search_available'] else None)
                    result['associations'].append(dict(relation,entry_indices=[ia,ib],companion_lines=[la,lb],
                        companion_note_ids=[list(xa),list(xb)],matched_attacks=len(x),matching_axes=axes,
                        companion_fragment_coverage=fragment_coverage,
                        companion_ids_in_complete_entries=[[u for u in ids if u in member_ids] for ids in (xa,xb)],
                        encounters=[va,vb]))
    return result
