"""Persistent and repeated support in explicit lines; no inferred voice or key."""
from bisect import bisect_left, bisect_right
from collections import Counter
from .tonal_relations import collection, dominant_roots
from .cadential_relations import cadential_arrivals
from .melodic_relations import occurrence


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
        phases.append({'span_ticks':[max(lo,f['span'][0]),min(hi,f['span'][1])],
                       'support_note_id':n['id'],'register_role':rank,
                       'other_note_ids':[uid for uid in f['ids'] if uid!=n['id']],
                       'other_pitch_classes':sorted(pcs),'other_harmonic_readings':other_readings,
                       'interval_classes_from_support':sorted({(k-key)%12 for k in others})})
    if not phases:
        return None
    role_ticks=Counter()
    for p in phases:
        role_ticks[p['register_role']]+=p['span_ticks'][1]-p['span_ticks'][0]
    local=[a for a in arrivals if lo<=a['tick']<hi]
    return {'span_ticks':[lo,hi],'line':line,'note_ids':[n['id'] for n in notes],
            'register_role_ticks':dict(role_ticks),'coactive_ticks':sum(role_ticks.values()),
            'other_collection_count':len({tuple(p['other_pitch_classes']) for p in phases}),
            'phases':phases,'arrival_candidates':local,'function':'not_established'}


def voice_support_context(spines, frames, *, max_cell_attacks=12, section_ticks=()):
    """Compare stationary/ostinato spans and independent harmonic witnesses."""
    lookup={n['id']:n for ns in spines.values() for n in ns}
    starts=[f['span'][0] for f in frames]
    ends=[f['span'][1] for f in frames]
    arrivals=[{'tick':frames[a['arrival_index']]['span'][0],
               'target_pc':a['candidate_tonic_pc'],'modes':a['tonic_modes'],
               'relation':a['relation'],'note_ids':frames[a['arrival_index']]['ids']}
              for a in cadential_arrivals(frames)]
    fixed=[]; repeated=[]
    for line,events in sorted(spines.items()):
        for run in _line_runs(events):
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
    return {'stationary_supports':fixed,'repeated_supports':repeated,
            'max_cell_attacks':max_cell_attacks,'structural_priority':'not_established'}
