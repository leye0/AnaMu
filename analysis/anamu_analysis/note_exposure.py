"""Phase-resolved conditional exposure, localized to literal note gates."""
from collections import Counter, defaultdict
from math import fsum


def phase_count(spec, ensembles):
    """Opt-in: compare equal fractional portions of each target key gate."""
    value = (spec.get('layer_exposure') or {}).get('note_phase_bins')
    if value is not None and (type(value) is not int or not 2 <= value <= 8 or not ensembles):
        raise ValueError('note_phase_bins requires 2..8 bins and declared ensembles')
    return value


def phase_comparisons(spec, spans, bins):
    """Pairs of explicitly selected spans, not an automatic search for phrases."""
    pairs = (spec.get('layer_exposure') or {}).get('note_phase_compare_spans', [])
    ids = {s['id'] for s in spans}
    if not isinstance(pairs,list) or len(pairs)>16 or (pairs and bins is None):
        raise ValueError('At most 16 note phase comparisons; bins required')
    result=[]
    for pair in pairs:
        if not isinstance(pair,list) or len(pair)!=2 or any(not isinstance(v,str) or v not in ids for v in pair) or pair[0]==pair[1]:
            raise ValueError('Compare two distinct declared span IDs')
        if tuple(pair) in result:
            raise ValueError('Duplicate note phase comparison')
        result.append(tuple(pair))
    return result


def _phase(rows, lo, hi, competitors):
    measured = blocked = unmeasurable = overlap = coactive = 0
    masses, covered, competition = [], [], []
    removals={b:{'note_ids':set(),'coactive_ticks':0,'covered':[],'competition':[]} for b in competitors}
    for r in rows:
        x, y = r['span_ticks']; dt = max(0, min(y, hi)-max(x, lo))
        if not dt:
            continue
        if len(r['target_note_ids']) != 1:
            overlap += dt
        elif r['status'] == 'blocked':
            blocked += dt
        elif r['status'] != 'conditional_model':
            unmeasurable += dt
        else:
            measured += dt; coactive += dt*bool(r['competitor_note_ids'])
            masses.append(dt*r['in_scope_target_squared_amplitude'])
            covered.append(dt*r['covered_target_squared_amplitude'])
            competition.append(dt*r['weighted_local_competition_sum'])
            for m in r['removals']:
                rec=removals[tuple(m['removed_layer'])]
                rec['note_ids'].update(m['removed_note_ids'])
                rec['coactive_ticks']+=dt*bool(m['removed_note_ids'])
                rec['covered'].append(dt*m['covered_mass_drop'])
                rec['competition'].append(dt*m['competition_sum_drop'])
    mass = fsum(masses)
    missing = hi-lo-measured-blocked-unmeasurable-overlap
    if missing < 0:
        raise ValueError('Overlapping exposure frames')
    return {'span_ticks':[lo,hi], 'measured_ticks':measured, 'blocked_ticks':blocked,
        'unmeasurable_ticks':unmeasurable, 'polyphonic_target_ticks':overlap,
        'missing_ticks':missing, 'measured_coactive_ticks':coactive,
        'in_scope_target_mass_ticks':mass,
        'covered_fraction':fsum(covered)/mass if mass else None,
        'competition_index':fsum(competition)/mass if mass else None,
        'removal_marginals':[{'removed_layer':list(b),'note_ids':sorted(m['note_ids']),
            'measured_coactive_ticks':m['coactive_ticks'],
            'coverage_drop':fsum(m['covered'])/mass if mass else None,
            'competition_drop':fsum(m['competition'])/mass if mass else None} for b,m in removals.items()],
        'complete':hi>lo and measured==hi-lo}


def note_exposure_profiles(rows, ensembles, spans, notes, bins, compare_spans=()):
    """Reuse ensemble frame evidence; never assign an aggregate chord score to one note.

    Bins split each gate by integer tick floor, not by measured acoustic attack time.
    Equal-note summaries contain only fully measured notes wholly inside the span.
    """
    by_id = defaultdict(list)
    for row in rows:
        for uid in row['target_note_ids']:
            by_id[row['ensemble_id'],uid].append(row)
    profiles=[]; summaries=[]; comparisons=[]
    for eid, target, others in ensembles:
        line=sorted((n for n in notes if (n['track'],n['channel'])==target),
                    key=lambda n:(n['onset_tick'],n['id']))
        local=[]; previous=None; max_release=-1
        onset_counts=Counter(n['onset_tick'] for n in line)
        for n in line:
            lo,hi=n['onset_tick'],n['release_tick']; duration=hi-lo
            evidence=by_id[eid,n['id']]
            boundaries=[lo+duration*i//bins for i in range(bins+1)]
            phases=[_phase(evidence,a,b,others) for a,b in zip(boundaries,boundaries[1:])]
            complete=all(p['complete'] for p in phases)
            context=None
            if (previous is not None and max_release<=lo and previous['release_tick']==max_release
                    and previous['onset_tick']<lo and onset_counts[lo]==onset_counts[previous['onset_tick']]==1):
                # Consecutive source events, not automatically a phrase or voice.
                context={'previous_note_id':previous['id'], 'gap_ticks':lo-previous['release_tick'],
                         'interval_semitones':n['midi_key']-previous['midi_key']}
            whole=_phase(evidence,lo,hi,others)
            row={'ensemble_id':eid,'target':list(target),'note_id':n['id'],
                'midi_key':n['midi_key'],'velocity':n['velocity'],'span_ticks':[lo,hi],
                'source_predecessor':context,'whole':whole,'phases':phases,'complete':complete,
                'last_minus_first_competition':phases[-1]['competition_index']-phases[0]['competition_index'] if complete else None}
            profiles.append(row);local.append(row);previous=n;max_release=max(max_release,hi)
        for span in spans:
            lo,hi=span['span_ticks']
            selected=[r for r in local if lo<=r['span_ticks'][0] and r['span_ticks'][1]<=hi]
            crossing=[r['note_id'] for r in local if r['span_ticks'][0]<hi and r['span_ticks'][1]>lo and (r['span_ticks'][0]<lo or r['span_ticks'][1]>hi)]
            complete=[r for r in selected if r['complete']]
            means=[fsum(r['phases'][i]['competition_index'] for r in complete)/len(complete) if complete else None for i in range(bins)]
            deltas=[r['last_minus_first_competition'] for r in complete]
            summaries.append({'id':span['id'],'span_ticks':[lo,hi],'ensemble_id':eid,'target':list(target),
                'contained_notes':len(selected),'complete_notes':len(complete),'boundary_crossing_note_ids':crossing,
                'incomplete_note_ids':[r['note_id'] for r in selected if not r['complete']],
                'mean_competition_by_phase':means,'mean_last_minus_first':fsum(deltas)/len(deltas) if deltas else None,
                'decrease_count':sum(v < -1e-9 for v in deltas),'increase_count':sum(v > 1e-9 for v in deltas),
                'unchanged_count':sum(abs(v)<=1e-9 for v in deltas),
                'complete_note_ids':[r['note_id'] for r in complete]})
        span_index={s['id']:s['span_ticks'] for s in spans}
        for first,second in compare_spans:
            comparisons.append(compare_note_profiles(local,eid,target,first,second,span_index,bins))
    return {'bins':bins,'profiles':profiles,'summaries':summaries,'comparisons':comparisons,
        'limits':['Relative key-gate phases, not acoustic attack/sustain/release envelopes.',
                  'No allocation of a polyphonic target layer aggregate to an individual note.',
                  'Phase means weight complete notes equally, not by gate length or spectral mass.',
                  'Source predecessor and pitch interval do not establish melody or phrase boundaries.',
                  'Span comparisons require identical relative note onset, gate, key and velocity; no inferred thematic equivalence.',
                  'Removal marginals share each phase denominator and are not additive or acoustic causal estimates.']}


def compare_note_profiles(profiles, eid, target, first, second, span_index, bins):
    """Compare the same written target material in different declared contexts."""
    a,b=span_index[first],span_index[second]
    result={'ensemble_id':eid,'target':list(target),'span_ids':[first,second],
            'span_ticks':[list(a),list(b)],'pairs':[]}
    def material(span):
        lo,hi=span
        rows=[r for r in profiles if r['span_ticks'][0]<hi and r['span_ticks'][1]>lo]
        crossing=[r['note_id'] for r in rows if r['span_ticks'][0]<lo or r['span_ticks'][1]>hi]
        signatures=[(r['span_ticks'][0]-lo,r['span_ticks'][1]-r['span_ticks'][0],r['midi_key'],r['velocity']) for r in rows]
        return rows,crossing,signatures
    x,xc,xs=material(a); y,yc,ys=material(b)
    result.update(target_note_counts=[len(x),len(y)],boundary_crossing_note_ids=[xc,yc])
    if xc or yc or a[1]-a[0]!=b[1]-b[0] or xs!=ys or len(set(xs))!=len(xs):
        return dict(result,status='different_or_ambiguous_written_material')
    if not x:
        return dict(result,status='no_target_notes')
    for u,v,signature in zip(x,y,xs):
        complete=u['complete'] and v['complete']
        delta=[q['competition_index']-p['competition_index'] for p,q in zip(u['phases'],v['phases'])] if complete else None
        result['pairs'].append({'relative_note_signature':list(signature),'note_ids':[u['note_id'],v['note_id']],
            'complete':complete,'second_minus_first_by_phase':delta})
    known=[r['second_minus_first_by_phase'] for r in result['pairs'] if r['complete']]
    result.update(status='complete' if len(known)==len(x) else 'partial',matched_notes=len(x),complete_pairs=len(known),
        mean_second_minus_first_by_phase=[fsum(v[i] for v in known)/len(known) for i in range(bins)] if known else None,
        max_absolute_phase_difference=max((abs(z) for v in known for z in v),default=None))
    return result
