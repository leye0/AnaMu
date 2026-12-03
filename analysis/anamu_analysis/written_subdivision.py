"""Literal MusicXML subdivision evidence, separate from attack-grid hypotheses."""
from fractions import Fraction
from collections import defaultdict
from .subdivision_relations import rational

TYPE_LENGTHS={'maxima':32,'long':16,'breve':8,'whole':4,'half':2,'quarter':1,
              'eighth':Fraction(1,2),'16th':Fraction(1,4),'32nd':Fraction(1,8),
              '64th':Fraction(1,16),'128th':Fraction(1,32),'256th':Fraction(1,64),
              '512th':Fraction(1,128),'1024th':Fraction(1,256)}


def written_subdivision(score):
    """Preserve explicit marks, ratios, durations and numbered group extents.

    Time modification alone may represent a tremolo or compound ratios.
    An unmatched/ambiguous mark is retained, not repaired from MIDI dates.
    """
    rows,groups,unresolved=[],[],[]
    active=defaultdict(list)
    ppq=score['ticks_per_quarter']
    for n in score['notes']:
        tm=n.get('time_modification')
        marks=n.get('tuplet_marks',[])
        if not tm and not marks:
            continue
        row={'note_id':n['id'],'line':n['line'],'span_ticks':[n['onset_tick'],n['release_tick']],
             'kind':n['kind'],'attack':n['attack'],'time_modification':tm,'tuplet_marks':marks}
        if tm:
            try:
                actual,normal=int(tm['actual_notes']),int(tm['normal_notes'])
                if actual<=0 or normal<=0:raise ValueError()
                factor=Fraction(normal,actual)
            except (TypeError,ValueError):
                factor=None
            base=TYPE_LENGTHS.get(n.get('written_note_type'))
            observed=Fraction(n['release_tick']-n['onset_tick'],ppq)
            expected=(Fraction(base)*sum(Fraction(1,2**i) for i in range(n.get('written_dot_count',0)+1))*factor
                      if base is not None and factor is not None else None)
            row.update(duration_ratio=rational(factor) if factor is not None else None,
                       observed_quarters=rational(observed),
                       nominal_type_scaled_quarters=rational(expected) if expected is not None else None,
                       type_scaled_duration_matches=observed==expected if expected is not None else None)
        rows.append(row)
        for m in marks:
            key=(n['line'],m['attributes'].get('number','1'))
            typ=m['attributes'].get('type')
            if typ=='start':
                active[key].append(row)
            elif typ=='stop' and len(active[key])==1:
                a=active[key].pop()
                groups.append({'line':key[0],'number':key[1],
                               'start_note_id':a['note_id'],'stop_note_id':n['id'],
                               'span_ticks':[a['span_ticks'][0],n['release_tick']]})
            else:
                unresolved.append({'note_id':n['id'],'line':key[0],'number':key[1],
                                   'reason':'unmatched_or_ambiguous_mark','mark':m})
                if typ=='stop':
                    active[key].clear()
    for key,rs in active.items():
        for row in rs:
            unresolved.append({'note_id':row['note_id'],'line':key[0],'number':key[1],
                               'reason':'unclosed_start'})
    nested=[]
    for a in groups:
        for b in groups:
            x,y=a['span_ticks'];u,v=b['span_ticks']
            if a['line']==b['line'] and x<=u and v<=y and (x,y)!=(u,v):
                nested.append({'outer_start_note_id':a['start_note_id'],'outer_number':a['number'],
                               'inner_start_note_id':b['start_note_id'],'inner_number':b['number']})
    return {'marked_notes':rows,'explicit_groups':groups,'unresolved_marks':unresolved,
            'strictly_nested_group_spans':nested,
            'limits':['time modification alone is not proof of a printed tuplet',
                      'group spans are literal mark pairs, not reconstructed notation',
                      'no inferred expressive timing or perceptual subdivision']}
