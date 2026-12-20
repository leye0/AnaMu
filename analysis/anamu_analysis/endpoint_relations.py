"""Bounded, non-combined variants of the ends of a written model."""
from .notated_entry_relations import _describe


def endpoint_variants(reference, positions):
    """All attack dates of the model must survive, with a strict chromatic body.

    One initial passing note, one rewritten neighbor figure, or one terminal
    octave displacement is allowed. Neither time warping nor internal edits.
    The selected path and the unaligned extra attack are separate evidence.
    """
    length = len(reference)
    if length < 4 or len({n['midi_key'] for n in reference}) < 2:
        return
    def single(count):
        return len(positions)>=count and all(len(p)==1 for p in positions[:count])
    def compare(path, kind, extra=None):
        if any(b['onset_tick']-path[0]['onset_tick']!=a['onset_tick']-reference[0]['onset_tick']
               for a,b in zip(reference,path)):
            return None
        shift = path[1]['midi_key']-reference[1]['midi_key']
        residuals = [b['midi_key']-a['midi_key']-shift for a,b in zip(reference,path)]
        if any(residuals[1:-1]):
            return None
        if kind=='terminal_octave':
            if residuals[0] or abs(residuals[-1])!=12:
                return None
        elif residuals[-1] or (kind=='initial_passing' and residuals[0]):
            return None
        result = _describe(reference,path,'midi_key',shift,0,length,None)
        result.update(endpoint_variant=kind, chromatic_shift_semitones=shift,
                      chromatic_residuals_semitones=residuals,
                      position_offsets=list(range(length)) if extra is None else [0]+list(range(2,length+1)),
                      extra_attack_note_ids=[] if extra is None else [extra['id']],
                      realization_note_ids=[n['id'] for n in path] if extra is None else
                          [path[0]['id'],extra['id']]+[n['id'] for n in path[1:]],
                      extra_attack=None if extra is None else {'note_id':extra['id'], 'midi_key':extra['midi_key'],
                          'onset_tick':extra['onset_tick'],'release_tick':extra['release_tick'],
                          'source_event_id':extra['source_event_id']})
        return result
    if single(length):
        path = [p[0] for p in positions[:length]]
        candidate = compare(path,'terminal_octave')
        if candidate:
            yield candidate
    if not single(length+1):
        return
    notes = [p[0] for p in positions[:length+1]]
    first,extra,second = notes[:3]
    if not (first['onset_tick']<extra['onset_tick']<second['onset_tick'] and
            first['release_tick']==extra['onset_tick'] and extra['release_tick']==second['onset_tick']):
        return
    a,b = extra['midi_key']-first['midi_key'],second['midi_key']-extra['midi_key']
    da,db = extra['diatonic_index']-first['diatonic_index'],second['diatonic_index']-extra['diatonic_index']
    if abs(a) not in (1,2) or abs(b) not in (1,2) or abs(da)!=1 or abs(db)!=1:
        return
    if a*b>0 and da==db and a*da>0 and b*db>0:
        kind = 'initial_passing'
    elif a==-b and da==-db and a*da>0 and b*db>0 and reference[0]['midi_key']!=reference[1]['midi_key']:
        kind = 'initial_neighbor_rewrite'
    else:
        return
    candidate = compare([first]+notes[2:],kind,extra)
    if candidate:
        yield candidate
