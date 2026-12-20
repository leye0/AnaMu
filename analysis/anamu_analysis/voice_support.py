"""Persistent and repeated support in explicit lines; no inferred voice or key."""
from bisect import bisect_left, bisect_right
from collections import Counter
from .tonal_relations import collection, dominant_roots
from .cadential_relations import cadential_arrivals
from .melodic_relations import occurrence
from .exact_recurrence import maximal_recurrences


def _line_runs(events):
    """A chord or overlapping event is a barrier, never a guessed voice."""
    run=[]
    blocked_until=-1
    for i,n in enumerate(events):
        if n['kind']!='note' or n['onset_tick']<blocked_until or (
                i+1<len(events) and events[i+1]['onset_tick']<n['release_tick']):
            if run:
                yield run
                run=[]
            blocked_until=max(blocked_until,n['release_tick'])
            continue
        if run and run[-1]['release_tick']>n['onset_tick']:
            yield run
            run=[]
        run.append(n)
    if run:
        yield run


def stationary_runs(notes):
    """Maximal registered support; separate physical holding and reattack."""
    i=0
    while i<len(notes):
        j=i+1
        while j<len(notes) and notes[j-1]['release_tick']==notes[j]['onset_tick'] and (
                notes[j]['midi_key']==notes[i]['midi_key']):
            j+=1
        yield notes[i:j]
        i=j


def repeated_cells(notes, min_attacks=2, max_attacks=12):
    """Adjacent exact registered attack patterns, with literal duration evidence.
    
    Require a repeated multi-pitch cell; single-pitch reattacks belong to
    stationary support. Period size is a search bound, not a formal decision.
    """
    if min_attacks<2 or max_attacks<min_attacks:
        raise ValueError('Invalid repetition bounds')
    for i in range(len(notes)):
        for size in range(min_attacks,min(max_attacks,(len(notes)-i)//2)+1):
            a=notes[i:i+size]
            keys=tuple(n['midi_key'] for n in a)
            if len(set(keys))<2:
                continue
            # Reject larger exact multiples of an already periodic cell.
            period=notes[i+size]['onset_tick']-a[0]['onset_tick']
            if period<=0:
                continue
            offsets=tuple(n['onset_tick']-a[0]['onset_tick'] for n in a)
            if any(size%d==0 and keys==keys[:d]*(size//d) and
                   all(offsets[k]==offsets[k%d]+(k//d)*offsets[d] for k in range(size))
                   for d in range(1,size)):
                continue
            def matches(j):
                if j<0 or j+size>len(notes):
                    return False
                b=notes[j:j+size]
                return (tuple(n['midi_key'] for n in b)==keys and
                        tuple(n['onset_tick']-b[0]['onset_tick'] for n in b)==offsets)
            if matches(i-size) and a[0]['onset_tick']-notes[i-size]['onset_tick']==period:
                continue
            j=i+size
            while matches(j) and notes[j]['onset_tick']==a[0]['onset_tick']+(j-i)//size*period:
                j+=size
            if j-i<2*size:
                continue
            # Reject duplicate phase-shifted rotations of a longer chain.
            if i and notes[i-1]['midi_key']==notes[i+size-1]['midi_key'] and (
                    notes[i+size-1]['onset_tick']-notes[i-1]['onset_tick']==period):
                continue
            yield {'notes':notes[i:j],'cell_attacks':size,'period_ticks':period,
                   'repetitions':(j-i)//size,'cell_keys':list(keys),'attack_offsets':list(offsets),
                   'durations_equal':all(n['key_duration_ticks']==a[k%size]['key_duration_ticks']
                                         for k,n in enumerate(notes[i:j]))}


def _phase_summary(index, phase):
    return {'phase_index': index, 'span_ticks': phase['span_ticks'],
            'support_note_id': phase['support_note_id'], 'support_pc': phase.get('support_pc'),
            'harmonic_classification': phase.get('harmonic_classification'),
            'support_pc_member': phase.get('support_pc_member'),
            'other_note_ids': phase['other_note_ids'],
            'other_pitch_classes': phase['other_pitch_classes'],
            'other_harmonic_readings': phase['other_harmonic_readings'],
            'interval_classes_from_support': phase['interval_classes_from_support']}


def _harmonic_transitions(phases):
    """Ordered adjacent-phase changes; unclassified is a state, not a reading."""
    transitions = []
    for index in range(1, len(phases)):
        before, after = phases[index - 1], phases[index]
        tick = after['span_ticks'][0]
        collection_changed = before['other_pitch_classes'] != after['other_pitch_classes']

        def reading_key(phase):
            return tuple(sorted((h['root_pc'], h['quality'], h['support_pc_member'])
                                for h in phase['other_harmonic_readings']))

        reading_changed = reading_key(before) != reading_key(after)
        covering = after.get('arrival_candidates_covering_phase') or []
        at_tick = [a for a in covering if a['tick'] == tick]
        if collection_changed:
            kind = 'collection_change'
        elif reading_changed:
            kind = 'reading_change_at_constant_collection'
        elif (before['support_note_id'] != after['support_note_id'] or
              before['interval_classes_from_support'] != after['interval_classes_from_support']):
            kind = 'support_or_interval_change_at_constant_collection'
        else:
            kind = 'unchanged_harmonic_reading'
        kinds = [kind]
        if at_tick:
            kinds.append('arrival_candidate_at_tick')
        elif covering:
            kinds.append('arrival_candidate_covering_phase')
        transitions.append({'tick': tick, 'from_phase_index': index - 1, 'to_phase_index': index,
                            'kind': kind, 'kinds': kinds,
                            'collection_changed': collection_changed, 'reading_changed': reading_changed,
                            'harmonic_classification_changed':
                                before.get('harmonic_classification') != after.get('harmonic_classification'),
                            'support_pc_member_changed':
                                before.get('support_pc_member') != after.get('support_pc_member'),
                            'support_note_changed': before['support_note_id'] != after['support_note_id'],
                            'interval_classes_changed':
                                before['interval_classes_from_support'] != after['interval_classes_from_support'],
                            'arrival_candidates_at_tick': at_tick,
                            'arrival_candidates_covering_phase': covering,
                            'before': _phase_summary(index - 1, before),
                            'after': _phase_summary(index, after)})
    return transitions


def _context(line, notes, frames, starts, ends, lookup, arrivals):
    lo,hi=notes[0]['onset_tick'],notes[-1]['release_tick']
    ids={n['id'] for n in notes}
    phases=[]
    for f in frames[bisect_right(ends,lo):bisect_left(starts,hi)]:
        active=[lookup[uid] for uid in f['ids'] if uid in ids]
        if len(active)!=1:
            continue
        n=active[0]
        others=[k for uid in f['ids'] if uid!=n['id'] for k in (
            [lookup[uid]['midi_key']] if lookup[uid]['kind']=='note' else lookup[uid]['midi_keys'])]
        if not others:
            continue
        key=n['midi_key']
        rank=('bass' if key<min(others) else 'upper' if key>max(others) else
              'shared_extreme' if key in (min(others),max(others)) else 'inner')
        pcs={k%12 for k in others}
        other_readings=[]
        for root in sorted(pcs):
            for mode,third in (('major',4),('minor',3)):
                if pcs==collection(root,(0,third,7)):
                    other_readings.append({'root_pc':root,'quality':mode,'support_pc_member':key%12 in pcs})
        for root,quality in dominant_roots(others):
            if quality=='seventh':
                other_readings.append({'root_pc':root,'quality':'dominant_seventh',
                                       'support_pc_member':key%12 in pcs})
        member_states = sorted({h['support_pc_member'] for h in other_readings})
        phases.append({'span_ticks':[max(lo,f['span'][0]),min(hi,f['span'][1])],
                       'phase_index':len(phases),
                       'support_note_id':n['id'],'support_pc':key%12,
                       'register_role':rank,
                       'harmonic_classification':'classified' if other_readings else 'unclassified',
                       'support_pc_member':member_states[0] if len(member_states)==1 else None,
                       'support_pc_member_states':member_states,
                       'other_note_ids':[uid for uid in f['ids'] if uid!=n['id']],
                       'other_pitch_classes':sorted(pcs),'other_harmonic_readings':other_readings,
                       'interval_classes_from_support':sorted({(k-key)%12 for k in others})})
    if not phases:
        return None
    role_ticks=Counter()
    for p in phases:
        role_ticks[p['register_role']]+=p['span_ticks'][1]-p['span_ticks'][0]
    local=[a for a in arrivals if lo<=a['tick']<hi]
    for phase in phases:
        phase['arrival_candidates_covering_phase']=[a for a in local
            if phase['span_ticks'][0]<=a['tick']<phase['span_ticks'][1]]
    transitions=_harmonic_transitions(phases)
    return {'span_ticks':[lo,hi],'line':line,'note_ids':[n['id'] for n in notes],
            'register_role_ticks':dict(role_ticks),'coactive_ticks':sum(role_ticks.values()),
            'other_collection_count':len({tuple(p['other_pitch_classes']) for p in phases}),
            'phases':phases,'harmonic_transitions':transitions,
            'arrival_candidates':local,'function':'not_established'}


def _cell_pattern(notes, allow_transposition):
    keys=tuple(n['midi_key'] for n in notes)
    offsets=tuple(n['onset_tick']-notes[0]['onset_tick'] for n in notes)
    if allow_transposition:
        return (tuple(k-keys[0] for k in keys), offsets)
    return (keys, offsets)


def _nonadjacent_ostinato_groups(line, run_index, run, frames, starts, ends, lookup,
                                 arrivals, section_ticks, *, min_attacks,
                                 max_cell_attacks, allow_transposition,
                                 max_pair_checks, max_pairs):
    """Disjoint nonadjacent exact cells from maximal pairs, with per-occurrence context.

    Attack equality defines the cell (literal recorded pitches by default, or a
    constant transposition only when explicitly allowed); gate durations are
    reported separately. Only maximal pairs seed candidates, so subwindows of a
    maximal pair are never separate occurrences. Overlapping candidates are
    excluded greedily by earliest start in the run, and back-to-back adjacent
    occurrences collapse to their first member (adjacent repetition is already
    covered by ``repeated_cells``). A single recorded pitch reattacked is
    stationary support, never a multi-pitch cell here.
    """
    if len(run)<2*min_attacks:
        return [],None
    report=maximal_recurrences(run,allow_transposition=allow_transposition,
                               min_groups=min_attacks,max_pair_checks=max_pair_checks,
                               max_pairs=max_pairs)
    if report.get('status')!='observed':
        return [],{'line':line,'run_index':run_index,'status':report.get('status'),
                   'reason':report.get('reason')}
    tick_groups=report['groups']
    by_id={n['id']:n for n in run}
    position={n['id']:i for i,n in enumerate(run)}

    def window(group_start,group_count):
        groups=tick_groups[group_start:group_start+group_count]
        if len(groups)!=group_count or any(len(g['note_ids'])!=1 for g in groups):
            return None
        notes=[by_id[g['note_ids'][0]] for g in groups]
        positions=[position[n['id']] for n in notes]
        if positions!=list(range(positions[0],positions[0]+group_count)):
            return None
        return notes

    candidates={}
    for pair in report['pairs']:
        if pair['basis']!='attacks' or not pair['event_disjoint']:
            continue
        size=pair['group_count']
        if size<min_attacks or size>max_cell_attacks:
            continue
        windows=[window(pair['reference_start'],size),window(pair['response_start'],size)]
        if any(w is None for w in windows):
            continue
        patterns=[_cell_pattern(w,allow_transposition) for w in windows]
        if patterns[0]!=patterns[1]:
            continue
        if len({n['midi_key'] for n in windows[0]})<2:
            continue
        entry=candidates.setdefault(patterns[0],{'size':size,'starts':set(),'pairs':[]})
        entry['starts'].update(position[w[0]['id']] for w in windows)
        entry['pairs'].append({'reference_start':pair['reference_start'],
                               'response_start':pair['response_start'],
                               'group_count':size,
                               'pitch_offset_semitones':pair['pitch_offset_semitones'],
                               'event_disjoint':True})
    grouped=[]
    for entry in candidates.values():
        size=entry['size']
        selected,overlapping=[],[]
        last_end=-1
        for start in sorted(entry['starts']):
            if start>=last_end:
                selected.append(start)
                last_end=start+size
            else:
                overlapping.append(start)
        kept,collapsed=[],[]
        previous=None
        for start in selected:
            notes=run[start:start+size]
            if previous is not None:
                prev_notes=run[previous:previous+size]
                if (start==previous+size and
                        notes[0]['onset_tick']==prev_notes[-1]['release_tick']):
                    collapsed.append(start)
                    previous=start
                    continue
            kept.append(start)
            previous=start
        if len(kept)<2:
            continue
        occurrences=[]
        first_keys=first_gates=None
        for index,start in enumerate(kept):
            notes=run[start:start+size]
            if first_keys is None:
                first_keys=[n['midi_key'] for n in notes]
            gates=[n['release_tick']-n['onset_tick'] for n in notes]
            if first_gates is None:
                first_gates=gates
            context=_context(line,notes,frames,starts,ends,lookup,arrivals)
            collections=[]
            for phase in (context or {}).get('phases',[]):
                coll=phase['other_pitch_classes']
                if coll not in collections:
                    collections.append(coll)
            gap=None
            if index:
                prev_notes=run[kept[index-1]:kept[index-1]+size]
                intervening=run[kept[index-1]+size:start]
                gap_ticks=notes[0]['onset_tick']-prev_notes[-1]['release_tick']
                gap={'from_occurrence_index':index-1,'to_occurrence_index':index,
                     'gap_ticks':gap_ticks,'intervening_note_count':len(intervening),
                     'intervening_note_ids':[n['id'] for n in intervening],
                     'adjacent':not intervening and gap_ticks==0}
            record=occurrence(line,notes)
            record.update({'run_start_index':start,'run_end_index_exclusive':start+size,
                           'pitch_offset_semitones':notes[0]['midi_key']-first_keys[0],
                           'attack_offsets_ticks':[n['onset_tick']-notes[0]['onset_tick'] for n in notes],
                           'gate_durations_ticks':gates,
                           'durations_equal_to_first':gates==first_gates,
                           'gap_to_previous':gap,
                           'other_pitch_class_collections':collections,
                           'other_collection_count':context['other_collection_count'] if context else 0,
                           'coexisting_context':context,
                           'coexisting_context_status':'observed' if context else 'absent_no_coactive_other_parts',
                           'section_boundaries_inside':[t for t in section_ticks
                                                        if notes[0]['onset_tick']<t<notes[-1]['release_tick']],
                           'function':'not_established'})
            occurrences.append(record)
        union_collections=[]
        for record in occurrences:
            for coll in record['other_pitch_class_collections']:
                if coll not in union_collections:
                    union_collections.append(coll)
        grouped.append({'line':line,'run_index':run_index,'cell_attacks':size,
                        'cell_keys':first_keys,
                        'cell_intervals_semitones':[k-first_keys[0] for k in first_keys],
                        'attack_offsets_ticks':occurrences[0]['attack_offsets_ticks'],
                        'equality':'constant_transposition_attacks' if allow_transposition else 'literal_attacks',
                        'pitch_offsets_semitones':[o['pitch_offset_semitones'] for o in occurrences],
                        'durations_equal':all(o['durations_equal_to_first'] for o in occurrences),
                        'durations_equal_by_attack':[all(o['gate_durations_ticks'][p]==occurrences[0]['gate_durations_ticks'][p]
                                                          for o in occurrences) for p in range(size)],
                        'occurrences':occurrences,'occurrence_count':len(occurrences),
                        'gaps_between_occurrences':[o['gap_to_previous'] for o in occurrences[1:]],
                        'span_ticks':[occurrences[0]['span_ticks'][0],occurrences[-1]['span_ticks'][1]],
                        'other_pitch_class_collections':union_collections,
                        'distinct_other_collection_count':len(union_collections),
                        'overlapping_candidate_starts_excluded':overlapping,
                        'adjacent_candidate_starts_collapsed':collapsed,
                        'seed_maximal_pair_count':len(entry['pairs']),
                        'seed_maximal_pairs':entry['pairs'],
                        'function':'not_established','formal_function':'not_established'})
    grouped.sort(key=lambda g:(g['span_ticks'][0],-g['cell_attacks'],g['span_ticks'][1]))
    return grouped,None


def voice_support_context(spines, frames, *, max_cell_attacks=12, section_ticks=(),
                          nonadjacent_min_attacks=2, nonadjacent_allow_transposition=False,
                          nonadjacent_max_pair_checks=2_000_000, nonadjacent_max_pairs=20_000):
    """Compare stationary/ostinato spans and independent harmonic witnesses.

    Adjacent exact cells (``repeated_supports``) are complemented by grouped
    disjoint nonadjacent occurrences of the same cell
    (``nonadjacent_repeated_supports``), each carrying its coexisting-other-parts
    context from the same frames. Repetition establishes no formal function.
    """
    if nonadjacent_min_attacks<2 or nonadjacent_min_attacks>max_cell_attacks:
        raise ValueError('Invalid nonadjacent repetition bounds')
    lookup={n['id']:n for ns in spines.values() for n in ns}
    starts=[f['span'][0] for f in frames]
    ends=[f['span'][1] for f in frames]
    arrivals=[{'tick':frames[a['arrival_index']]['span'][0],
               'target_pc':a['candidate_tonic_pc'],'modes':a['tonic_modes'],
               'relation':a['relation'],'note_ids':frames[a['arrival_index']]['ids']}
              for a in cadential_arrivals(frames)]
    fixed=[]; repeated=[]; grouped=[]; blocked=[]
    for line,events in sorted(spines.items()):
        for run_index,run in enumerate(_line_runs(events)):
            for ns in stationary_runs(run):
                x=_context(line,ns,frames,starts,ends,lookup,arrivals)
                if not x or x['other_collection_count']<2:
                    continue
                x['support_key']=ns[0]['midi_key']
                x['support_type']='single_held_event' if len(ns)==1 else 'contiguous_reattacks'
                x['support_event_count']=len(ns)
                x['section_boundaries_inside']=[t for t in section_ticks if x['span_ticks'][0]<t<x['span_ticks'][1]]
                evidence=[p for p in x['phases'] if p['other_harmonic_readings']]
                x['harmonic_membership_states']=sorted({h['support_pc_member'] for p in evidence for h in p['other_harmonic_readings']})
                x['pedal_candidate_basis']='fixed_registered_pitch_against_changing_other_collections'
                fixed.append(x)
            for cell in repeated_cells(run,max_attacks=max_cell_attacks):
                ns=cell.pop('notes')
                x=_context(line,ns,frames,starts,ends,lookup,arrivals)
                if not x:
                    continue
                x.update(cell)
                x['occurrences']=[occurrence(line,ns[i:i+cell['cell_attacks']]) for i in range(0,len(ns),cell['cell_attacks'])]
                x['section_boundaries_inside']=[t for t in section_ticks if x['span_ticks'][0]<t<x['span_ticks'][1]]
                repeated.append(x)
            groups,block=_nonadjacent_ostinato_groups(
                line,run_index,run,frames,starts,ends,lookup,arrivals,section_ticks,
                min_attacks=nonadjacent_min_attacks,max_cell_attacks=max_cell_attacks,
                allow_transposition=nonadjacent_allow_transposition,
                max_pair_checks=nonadjacent_max_pair_checks,max_pairs=nonadjacent_max_pairs)
            grouped.extend(groups)
            if block:
                blocked.append(block)
    grouped.sort(key=lambda g:(g['line'],g['span_ticks'][0],-g['cell_attacks'],g['span_ticks'][1]))
    return {'stationary_supports':fixed,'repeated_supports':repeated,
            'nonadjacent_repeated_supports':grouped,
            'nonadjacent_recurrence_scope':{
                'min_attacks':nonadjacent_min_attacks,'max_cell_attacks':max_cell_attacks,
                'allow_transposition':nonadjacent_allow_transposition,
                'max_pair_checks':nonadjacent_max_pair_checks,'max_pairs':nonadjacent_max_pairs,
                'blocked_runs':blocked,
                'semantics':['maximal pairs only; subwindows of a maximal pair are not separate occurrences',
                             'occurrences are pairwise disjoint in the run; consecutive occurrences are nonadjacent',
                             'attack equality defines the cell (literal recorded pitches by default); gate durations compared separately',
                             'single-pitch reattacks remain stationary supports, not multi-pitch ostinato cells',
                             'repetition carries no formal function']},
            'max_cell_attacks':max_cell_attacks,'structural_priority':'not_established'}
