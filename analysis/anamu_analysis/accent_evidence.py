"""Independent encoded accent evidence, conditional on a proposed hierarchy."""
from collections import defaultdict


def contrast(strong, other):
    """Strict range separation; overlapping ranges do not imply opposition."""
    if not strong or not other:
        status = 'insufficient'
    elif min(strong) > max(other):
        status = 'supports'
    elif max(strong) < min(other):
        status = 'opposes'
    elif min(strong) == max(strong) == min(other) == max(other):
        status = 'neutral'
    else:
        status = 'overlapping'
    return {'status':status, 'higher_range':[min(strong),max(strong)] if strong else None,
            'lower_range':[min(other),max(other)] if other else None}


def accent_evidence(attacks, origin, step, levels, gates_reliable=False):
    """Evaluate each hierarchical cut within one source, without weighted voting.

    Empty positions count only for attack occupancy; multiplicity, velocity and
    gate compare occupied positions. Gate is not acoustic duration. Off-grid
    attacks prevent an exact-grid conclusion rather than being dropped silently.
    """
    if step<=0 or not levels:
        raise ValueError('positive grid and nonempty hierarchy required')
    slots=[[] for _ in levels]
    off=[]
    for a in attacks:
        delta=a['onset_tick']-origin
        if delta<0 or delta>=step*len(levels) or delta%step:
            off.append(a['id'])
        else:
            slots[delta//step].append(a)
    if off:
        return {'status':'off_grid','off_grid_note_ids':off,'cuts':[]}
    details=[{'slot':i,'note_ids':[a['id'] for a in ns],
              'attack_count':len(ns),'velocities':[a['velocity'] for a in ns],
              'gate_ticks':[a['release_tick']-a['onset_tick'] for a in ns]
              if gates_reliable and all(a.get('release_tick') is not None for a in ns) else None}
             for i,ns in enumerate(slots)]
    cuts=[]
    for threshold in sorted(set(levels))[1:]:
        high=[s for s in details if levels[s['slot']]>=threshold]
        low=[s for s in details if levels[s['slot']]<threshold]
        def vals(rows,axis):
            if axis=='occupancy':
                return [int(bool(s['attack_count'])) for s in rows]
            occupied=[s for s in rows if s['attack_count']]
            if axis=='multiplicity':
                return [s['attack_count'] for s in occupied]
            if axis=='gate_ticks' and any(s[axis] is None for s in occupied):
                return []
            return [v for s in occupied for v in s[axis]]
        axes={k:contrast(vals(high,k),vals(low,k)) for k in
              ('occupancy','multiplicity','velocities','gate_ticks')}
        support=[k for k,v in axes.items() if v['status']=='supports']
        oppose=[k for k,v in axes.items() if v['status']=='opposes']
        cuts.append({'threshold':threshold,'higher_slots':[s['slot'] for s in high],
                     'axes':axes,'supporting_axes':support,'opposing_axes':oppose,
                     'relation':'mixed_direction' if support and oppose else
                     'supported' if support else 'opposed' if oppose else 'unresolved'})
    return {'status':'evaluated','slots':details,'cuts':cuts}


def _layer(row):
    s=row['source_layer']
    return (s['track'],s['channel'],s['gm_percussion_key'])


def accent_contexts(rows, notes):
    """Reuse existing meter readings and observed grouping candidates.

    Compare support for the SAME cut in different source partitions; retain
    individual evidence. Neither source count nor velocity values across
    instruments are a measure of perceptual salience.
    """
    by_id={n['id']:n for n in notes}
    windows=defaultdict(list)
    for row in rows:
        windows[tuple(row['span_ticks'])].append(row)
    for span, layers in sorted(windows.items()):
        start,end=span
        # The existing bridge uses eighth units, including /4 meters.
        step=layers[0]['grid_unit_ticks']
        count=layers[0]['grid_slot_count']
        if any(r['grid_unit_ticks']!=step or r['grid_slot_count']!=count for r in layers):
            continue
        candidates={}
        for row in layers:
            if not row['on_grid']:
                continue
            for r in row['metric_readings']:
                levels=tuple(r['slot_strengths'])
                candidates.setdefault(levels,{'groups':r['groups'],
                    'conventional_for_signature':r['conventional_for_signature']})
            for p in row.get('accent_grid_profiles',[]):
                if p['off_grid_note_ids']:
                    continue
                for r in p['supported_groupings']:
                    starts={i*p['grid_ticks']//step for i in r['group_starts']}
                    levels=tuple(2 if i==0 else 1 if i in starts else 0 for i in range(count))
                    candidates.setdefault(levels,{'groups':None,'conventional_for_signature':None})
        if not candidates:
            continue
        evaluated=[]
        for levels, reading in sorted(candidates.items()):
            records=[]
            for row in layers:
                ns=[by_id[a['note_id']] for a in row['attacks']]
                gates=(row['metric_release_pairing_reliable'] and row['source_layer']['channel']!=9)
                e=accent_evidence(ns,start,step,levels,gates)
                records.append({'source_layer':row['source_layer'],**e})
            cuts=[]
            for threshold in sorted(set(levels))[1:]:
                axes={}
                for record in records:
                    for cut in record['cuts']:
                        if cut['threshold']!=threshold:
                            continue
                        for axis, value in cut['axes'].items():
                            if value['status'] in ('supports','opposes'):
                                axes.setdefault(axis,{'supports':[],'opposes':[]})[value['status']].append(record['source_layer'])
                supporting=[axis for axis,e in axes.items() if e['supports']]
                opposing=[axis for axis,e in axes.items() if e['opposes']]
                cuts.append({'threshold':threshold,'axis_layers':axes,
                             'relation':'mixed_direction' if supporting and opposing else
                             'supported' if supporting else 'opposed' if opposing else 'unresolved'})
            evaluated.append({'slot_strengths':list(levels),**reading,'layers':records,'cuts':cuts})
        yield {'kind':'multiaxis_accent_context','span_ticks':list(span),'grid_ticks':step,
               'signature':layers[0]['signature'],'readings':evaluated}
