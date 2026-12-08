"""Model-relative fragments and shared-core recurrence, not inferred descent."""
from collections import defaultdict
from fractions import Fraction
from itertools import combinations
from .melodic_relations import interval_signature, affine_parameters, matches_note, compare_realizations


def _span(notes):
    return [notes[0]['onset_tick'], notes[-1]['release_tick']]


def scan_fragments(templates, runs, entries, ppq, min_attacks=6, min_reference_ticks=None,
                   max_seed_hits=50000, max_occurrences=1000, max_edges=10000, axis='midi_key'):
    """Index contiguous reference seeds, extend under one affine pitch/time map.

    Complete-entry realizations are excluded by actual note membership, not
    by time alone. Other overlaps, rival reference locations, and transformed
    time scales are preserved. All bounds are search policies, not definitions
    of a motif. A blocked scope is never returned as an empty success.
    """
    if axis not in ('midi_key','diatonic_index'):
        raise ValueError('unknown fragment pitch axis')
    if ppq <= 0 or min_attacks < 3:
        raise ValueError('positive PPQ and at least three seed attacks required')
    minimum = 2*ppq if min_reference_ticks is None else min_reference_ticks
    if minimum <= 0 or min(max_seed_hits,max_occurrences,max_edges) <= 0:
        raise ValueError('positive search limits required')
    runs = [(line,list(ns)) for line,ns in runs]
    original_model = {t['id']:t['notes'] for t in templates}
    # Reuse the exact affine arithmetic on an explicitly declared coordinate.
    # In the written view, retain the original semitone coordinate separately.
    def project(ns):
        return ns if axis=='midi_key' else [dict(n,midi_key=n[axis],source_midi_key=n['midi_key']) for n in ns]
    model = original_model
    if len(model)!=len(templates):
        raise ValueError('duplicate template identifiers')
    scope = {'axis':axis,'min_attacks':min_attacks,'min_reference_ticks':minimum,
             'max_seed_hits':max_seed_hits,'max_occurrences':max_occurrences,'max_edges':max_edges,
             'template_ids':list(model)}
    def blocked(reason, **counts):
        return dict(scope,status='blocked',reason=reason,**counts)
    if any(n.get(axis) is None or n.get('midi_key') is None for ns in [*model.values(),*(ns for _,ns in runs)] for n in ns):
        return blocked('missing_pitch_coordinate')
    model = {tid:project(ns) for tid,ns in model.items()}
    runs = [(line,project(ns)) for line,ns in runs]
    index = defaultdict(list)
    for tid, notes in model.items():
        for i in range(len(notes)-min_attacks+1):
            sig=interval_signature(notes[i:i+min_attacks])
            if sig:
                index[sig].append((tid,i))
    complete=[]
    for i,e in enumerate(entries):
        if e['complete']:
            best=e['best']
            complete.append((i,e['line'],best['span_ticks'],set(best.get('realization_note_ids',best['note_ids']))))
    found={}; seed_hits=0; full=set(); contained=set()
    for line, notes in runs:
        for j in range(len(notes)-min_attacks+1):
            sig=interval_signature(notes[j:j+min_attacks])
            if not sig:
                continue
            for sign in (1,-1):
                key=(tuple(sign*v for v in sig[0]),sig[1])
                for tid,i in index.get(key,()):
                    seed_hits+=1
                    if seed_hits>max_seed_hits:
                        return blocked('seed_hit_budget',seed_hits=seed_hits)
                    ref=model[tid]
                    params=affine_parameters(ref[i:i+2],notes[j:j+2],sign)
                    if i and j and matches_note(ref[i-1],notes[j-1],params):
                        continue  # the maximal correspondence starts earlier
                    length=min_attacks
                    while i+length<len(ref) and j+length<len(notes) and matches_note(ref[i+length],notes[j+length],params):
                        length+=1
                    a,b=ref[i:i+length],notes[j:j+length]
                    if a[-1]['onset_tick']-a[0]['onset_tick']<minimum:
                        continue
                    ids=tuple(n['id'] for n in b); identity=(line,ids)
                    if length==len(ref):
                        full.add((line,ids,tid))
                        continue  # not a proper fragment of this template
                    membership=set(ids)
                    if any(line==voice and membership<=whole for _,voice,_,whole in complete):
                        contained.add(identity)
                        continue
                    relation=compare_realizations(a,b,sign)
                    if relation is None:
                        continue
                    relation['pitch_axis']=axis
                    if axis=='diatonic_index':
                        ca=[n['source_midi_key'] for n in a]; cb=[n['source_midi_key'] for n in b]
                        offsets=[y-sign*x for x,y in zip(ca,cb)]
                        relation.update(source_intervals_diatonic_steps=relation['source_intervals_semitones'],
                            response_intervals_diatonic_steps=relation['response_intervals_semitones'],
                            source_intervals_semitones=[y-x for x,y in zip(ca,ca[1:])],
                            response_intervals_semitones=[y-x for x,y in zip(cb,cb[1:])],
                            first_pitch_difference_semitones=cb[0]-ca[0],
                            chromatic_offsets_by_attack=offsets,
                            chromatic_residuals_from_first_anchor=[x-offsets[0] for x in offsets])
                    span=_span(b)
                    option=dict(relation,template_id=tid,reference_attack_offsets=[i,i+length],
                                reference_note_ids=[n['id'] for n in a],
                                fragment_position='head' if i==0 else 'tail' if i+length==len(ref) else 'interior',
                                time_relation='same_inter_attack_dates' if relation['time_scale']==[1,1] else 'scaled_inter_attack_dates')
                    if identity not in found:
                        if len(found)>=max_occurrences:
                            return blocked('occurrence_budget',seed_hits=seed_hits,occurrences=len(found))
                        found[identity]={'line':line,'note_ids':list(ids),'span_ticks':span,'source_row':b[0].get('source_row'),
                            'source_onsets_ticks':[n['onset_tick'] for n in b],
                            'overlapping_same_spine_complete_entry_indices':[k for k,v,s,whole in complete if v==line and membership&whole],
                            'concurrent_other_spine_complete_entry_indices':[k for k,v,s,whole in complete if v!=line and span[0]<s[1] and s[0]<span[1]],
                            'comparisons':[]}
                    found[identity]['comparisons'].append(option)
    # Remove nested observations only if every interpretation is contained in
    # a longer one with the same model, transformation and target mapping.
    rows=sorted(found.values(),key=lambda r:(-len(r['note_ids']),r['span_ticks'][0],r['line']))
    kept=[]
    def covers(big, small):
        if big['line']!=small['line'] or len(big['note_ids'])<=len(small['note_ids']):
            return False
        try:
            shift=big['note_ids'].index(small['note_ids'][0])
        except ValueError:
            return False
        if big['note_ids'][shift:shift+len(small['note_ids'])]!=small['note_ids']:
            return False
        return all(any(x['template_id']==y['template_id'] and
                       x['reference_attack_offsets'][0]+shift==y['reference_attack_offsets'][0] and
                       x['pitch_affine_sign']==y['pitch_affine_sign'] and
                       x['pitch_affine_offset']==y['pitch_affine_offset'] and x['time_scale']==y['time_scale']
                       for x in big['comparisons']) for y in small['comparisons'])
    for r in rows:
        if not any(covers(big,r) for big in kept):
            kept.append(r)
    rows=sorted(kept,key=lambda r:(r['span_ticks'][0],r['line'],r['span_ticks'][1],r['note_ids']))
    groups=defaultdict(list)
    for i,r in enumerate(rows):
        r['fragment_index']=i
        a,b=r['span_ticks']
        groups[(r['line'],a)].append(i)
        previous=max((s[1] for _,_,s,_ in complete if s[1]<=a),default=None)
        following=min((s[0] for _,_,s,_ in complete if s[0]>=b),default=None)
        r['last_complete_entry_end_at_or_before_start']=previous
        r['next_complete_entry_start_at_or_after_end']=following
    start_groups=[{'line':line,'start_tick':tick,'fragment_indices':indices}
                  for (line,tick),indices in groups.items()]
    edges=[]
    for a,b in combinations(rows,2):
        if set(a['note_ids'])&set(b['note_ids']):
            continue  # no recurrence edge from reusing the same written event
        alternatives=[]
        for x in a['comparisons']:
            for y in b['comparisons']:
                if x['template_id']!=y['template_id']:
                    continue
                l=max(x['reference_attack_offsets'][0],y['reference_attack_offsets'][0])
                h=min(x['reference_attack_offsets'][1],y['reference_attack_offsets'][1])
                ref=model[x['template_id']]
                if h-l<min_attacks or ref[h-1]['onset_tick']-ref[l]['onset_tick']<minimum:
                    continue
                core=ref[l:h]
                if interval_signature(core) is None:
                    continue
                sign=x['pitch_affine_sign']*y['pitch_affine_sign']
                scale=Fraction(*y['time_scale'])/Fraction(*x['time_scale'])
                i=l-x['reference_attack_offsets'][0];j=l-y['reference_attack_offsets'][0]
                dates=[a['source_onsets_ticks'][i],b['source_onsets_ticks'][j]]
                alternatives.append({'template_id':x['template_id'],'shared_reference_offsets':[l,h],
                    'shared_reference_note_ids':[n['id'] for n in core],
                    'core_note_ids':[a['note_ids'][i:i+h-l],b['note_ids'][j:j+h-l]],
                    'core_start_ticks':dates,'core_start_delta_ticks':dates[1]-dates[0],
                    'pitch_axis':axis,'relative_pitch_sign':sign,'relative_pitch_offset':y['pitch_affine_offset']-sign*x['pitch_affine_offset'],
                    'relative_time_scale':[scale.numerator,scale.denominator]})
        if alternatives:
            if len(edges)>=max_edges:
                return blocked('edge_budget',seed_hits=seed_hits,occurrences=len(rows),edges=len(edges))
            edges.append({'fragment_indices':[a['fragment_index'],b['fragment_index']],
                          'span_overlap_ticks':max(0,min(a['span_ticks'][1],b['span_ticks'][1])-max(a['span_ticks'][0],b['span_ticks'][0])),
                          'same_spine':a['line']==b['line'],'shared_core_alternatives':alternatives})
    return dict(scope,status='observed',seed_hits=seed_hits,fragments=rows,shared_core_edges=edges,
                start_groups=start_groups,
                whole_template_match_count=len(full),contained_match_count=len(contained),
                nested_occurrence_count=len(found)-len(rows),
                limits=['shared reference is not causal descent or independent thematic identity',
                        'contiguous affine correspondence on the declared pitch axis; no inserted attacks or inferred voices',
                        'written pitch steps use explicit spelling, not tonal function; semitone residuals retained',
                        'minimum extent is measured in the reference; shorter responses can be proportional'])


def attach_arrivals(report, arrivals):
    """Relate actual fragment spans to independently observed arrival candidates."""
    if report['status']!='observed':
        return
    for fragment in report['fragments']:
        a,b=fragment['span_ticks']
        fragment['arrival_indices_in_recognized_span']=[i for i,x in enumerate(arrivals) if a<=x['arrival_tick']<b]
        after=min((x['arrival_tick'] for x in arrivals if x['arrival_tick']>=b),default=None)
        fragment['next_arrival_tick_at_or_after_end']=after
        fragment['next_arrival_indices']=[i for i,x in enumerate(arrivals) if x['arrival_tick']==after]
