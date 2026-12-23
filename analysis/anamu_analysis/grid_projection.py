"""Conditional grid projection; preserve event identity and alternative targets."""
from collections import defaultdict
from fractions import Fraction
from .rhythmic_relations import nearest_grid


def ratio(value):
    value = Fraction(value)
    return [value.numerator, value.denominator]


def grid_projection(attacks, origin, step):
    """Evaluate proposed onset positions, never mutate events or merge attacks.

    Same-source same-key targets may collide even when the original dates
    differ. Ties retain both candidates; definite and possible collisions
    are distinguished. No claim about notation, intended timing or releases.
    """
    if step <= 0:
        raise ValueError('positive grid step required')
    targets, proposals = defaultdict(list), []
    by_tick = {}
    for note in sorted(attacks, key=lambda n: (n['onset_tick'], n['id'])):
        tick = note['onset_tick']
        if tick not in by_tick:
            by_tick[tick] = tuple((s, tuple(ratio(origin+s*step)), tuple(ratio(-d)))
                                 for s,d in nearest_grid(tick, origin, step))
        choices = by_tick[tick]
        source = (note['track'], note['channel'], note['midi_key'])
        p = {'note_id':note['id'], 'onset_tick':note['onset_tick'],
             'source':list(source), 'targets':[{'slot':s, 'tick':list(target),
                                              'delta_ticks':list(delta)} for s,target,delta in choices]}
        proposals.append(p)
        for s,_,_ in choices:
            targets[(source,s)].append(p)
    collisions = []
    for (source,s), ps in sorted(targets.items()):
        if len(ps)<2:
            continue
        forced = [p for p in ps if len(p['targets'])==1]
        distinct = len({p['onset_tick'] for p in forced})>1
        collisions.append({'source':list(source),'slot':s,
                           'note_ids':[p['note_id'] for p in ps],
                           'forced_ids':[p['note_id'] for p in forced],
                           'distinct_original_ticks':sorted({p['onset_tick'] for p in ps}),
                           'new_collision_possible':len({p['onset_tick'] for p in ps})>1,
                           'new_collision_forced':distinct})
    return {'origin_tick':origin, 'step_ticks':ratio(step), 'attack_count':len(proposals),
            'exact_count':sum(any(t['delta_ticks']==[0,1] for t in p['targets']) for p in proposals),
            'ambiguous_count':sum(len(p['targets'])>1 for p in proposals),
            'proposals':proposals,'collisions':collisions}


def compare_projections(before, after, origin, step):
    """Compare two explicitly related realizations by per-source-key order.

    Require equal key/velocity sequences; otherwise abstain for that source.
    Correspondence is ordinal and conditional, not identity of a performance.
    """
    def groups(notes):
        out = defaultdict(list)
        for n in sorted(notes,key=lambda n:(n['onset_tick'],n['id'])):
            out[(n['track'],n['channel'],n['midi_key'])].append(n)
        return out
    a,b=groups(before),groups(after)
    projection=grid_projection(before,origin,step)
    by_id={p['note_id']:p for p in projection['proposals']}
    risky={i for c in projection['collisions'] if c['new_collision_possible'] for i in c['note_ids']}
    pairs,excluded=[],[]
    for k in sorted(a.keys()|b.keys()):
        x,y=a[k],b[k]
        if ([n['velocity'] for n in x]!=[n['velocity'] for n in y] or
                any(len({n['onset_tick'] for n in z})!=len(z) for z in (x,y))):
            excluded.append({'source':list(k),'before_ids':[n['id'] for n in x],
                             'after_ids':[n['id'] for n in y]})
            continue
        for u,v in zip(x,y):
            p=by_id[u['id']]
            moved=u['onset_tick']!=v['onset_tick']
            target=any(Fraction(*t['tick'])==v['onset_tick'] for t in p['targets'])
            pairs.append({'source':list(k),'before_id':u['id'],'after_id':v['id'],
                          'before_tick':u['onset_tick'],'after_tick':v['onset_tick'],
                          'delta_ticks':v['onset_tick']-u['onset_tick'],
                          'moved':moved,'after_is_nearest_target':target,
                          'collision_risk':u['id'] in risky,
                          'duration_equal':u.get('key_duration_ticks') is not None and
                              u.get('key_duration_ticks')==v.get('key_duration_ticks')})
    return {'pairs':pairs,'excluded_sources':excluded,'before_projection':projection,
            'after_projection':grid_projection(after,origin,step)}


def grid_resolutions(attacks, origin, ppq, divisions=(2,3,4,6,8)):
    """Compact evidence on competing resolutions of the same quarter grid.

    Smaller residual on a denser grid is not evidence of intended notation.
    All targets are reconstructible from the unchanged observations and grid.
    """
    rows = []
    for d in divisions:
        if d <= 0:
            raise ValueError('positive division required')
        p = grid_projection(attacks, origin, Fraction(ppq,d))
        errors = [abs(Fraction(*a['targets'][0]['delta_ticks'])) for a in p['proposals']]
        rows.append({'divisions_per_quarter':d, 'step_ticks':p['step_ticks'],
                     'exact_count':p['exact_count'], 'ambiguous_count':p['ambiguous_count'],
                     'mean_absolute_offset_ticks':ratio(sum(errors)/len(errors)) if errors else None,
                     'collisions':p['collisions']})
    return rows
