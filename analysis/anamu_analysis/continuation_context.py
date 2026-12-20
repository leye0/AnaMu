"""Evaluate recalled attacks against explicitly fixed, observed accompaniment.

This is a retrospective conditional comparison, never a causal forecast of
other voices. No future gate or sounding duration of a candidate is assumed.
"""
from collections import Counter, defaultdict
from .tonal_relations import dominant_roots, dominant_relation
from .contrapuntal_relations import BASS_CONSONANT, line_pairs


def _frame(notes, target, tick, key):
    background = [n for n in notes if n['line'] != target and n['onset_tick'] <= tick < n['release_tick']]
    parts = defaultdict(list)
    for n in background:
        parts[n['line']].append(n['midi_key'])
    parts[target].append(key)
    keys = sorted({k for v in parts.values() for k in v})
    lines = {p: v[0] for p, v in parts.items()} if all(len(v)==1 for v in parts.values()) else None
    bass = min(keys)
    # Only intervals involving the substituted note are attributed to it.
    if key == bass:
        intervals = sorted({(n['midi_key']-key)%12 for n in background})
    else:
        intervals = [(key-bass)%12]
    return {'keys': keys, 'lines': lines, 'bass_key': bass, 'target_key': key,
            'background_note_ids': [n['id'] for n in background],
            'target_bass_relative_classes': intervals if background else [],
            'target_has_bass_relative_dissonance': (any(v not in BASS_CONSONANT for v in intervals)
                                                      if background else None)}


def _step(before, after, target):
    pairs = [r for r in line_pairs(before, after) if target in r['lines']]
    roots = [r for r, quality in dominant_roots(before['keys']) if quality=='seventh']
    relations = [r for r in dominant_relation(before, after) if r['quality']=='seventh']
    return {'target_line_pairs': pairs if before['lines'] is not None and after['lines'] is not None else None,
            'prior_seventh_roots': roots, 'dominant_relations': relations,
            'target_tendency_observations': [
                {'root_pc': root, 'target_pc': (root+5)%12,
                 'leading_tone_up': after['target_key']-before['target_key']==1
                    if before['target_key']%12==(root+4)%12 else None,
                 'seventh_down': after['target_key']-before['target_key'] in (-1,-2)
                    if before['target_key']%12==(root+10)%12 else None}
                for root in roots]}


def contextual_continuations(model, notes, end_tick):
    """Sample candidate attacks and the actual target at matching attack dates.

    notes contain all eligible pitched notes, including polyphonic partitions.
    A different attack date or censored actual has no paired comparison.
    Endpoint movement is not adjacent contrapuntal voice leading.
    """
    if model['status']!='observed':
        return {'status':'blocked_memory','relations':[]}
    if len(notes)>4096:
        return {'status':'blocked_background_budget','eligible_notes':len(notes),'relations':[]}
    cost = sum(len(c['continuation'])*(1+len(c['witnesses']))
               for r in model['relations'] for q in r['queries'] if q['status']=='observed'
               for c in q['scopes']['affine_any_line'])
    if cost>50000:
        return {'status':'blocked_projection_budget','sample_cost':cost,'max_cost':50000,'relations':[]}
    output=[]
    for relation in model['relations']:
        counts=Counter(); rows=[]
        for query in relation['queries']:
            if query['status']!='observed':
                continue
            q=query['query']; target=q['line']; origin=q['onsets_ticks'][-1]
            actual=dict(query['actual_continuation'] or ())
            before=_frame(notes,target,origin,q['keys'][-1])
            candidates=[]
            for c in query['scopes']['affine_any_line']:
                counts['candidates']+=1
                previous=before; prev_tick=origin; steps=[]
                for j,(dt,key) in enumerate(c['continuation']):
                    tick=origin+dt
                    if tick>=end_tick:
                        counts['outside_file']+=1
                        steps.append({'tick':tick,'key':key,'status':'outside_file'})
                        break
                    after=_frame(notes,target,tick,key)
                    movement=_step(previous,after,target)
                    actual_key=actual.get(dt)
                    paired=None
                    if actual_key is not None:
                        observed=_frame(notes,target,tick,actual_key)
                        a,b=after['target_has_bass_relative_dissonance'],observed['target_has_bass_relative_dissonance']
                        contrast=('not_comparable' if a is None or b is None else
                                  'same' if a==b else 'candidate_only' if a else 'actual_only')
                        paired={'actual_key':actual_key,'actual_frame':observed,'dissonance_contrast':contrast}
                        counts['paired_attacks']+=1
                        counts['contrast_'+contrast]+=1
                    histories=[]
                    for w in c['witnesses']:
                        src=w['historical_continuation']; old_tick=src['onsets_ticks'][j]
                        old=_frame(notes,src['line'],old_tick,src['keys'][j])
                        a,b=after['target_has_bass_relative_dissonance'],old['target_has_bass_relative_dissonance']
                        contrast=('not_comparable' if a is None or b is None else
                                  'same' if a==b else 'projected_only' if a else 'historical_only')
                        histories.append({'line':src['line'],'tick':old_tick,'note_id':src['note_ids'][j],
                                          'frame':old,'dissonance_contrast':contrast})
                        counts['history_'+contrast]+=1
                    counts['sampled_attacks']+=1
                    counts['with_background']+=bool(after['background_note_ids'])
                    counts['candidate_dissonant']+=after['target_has_bass_relative_dissonance'] is True
                    counts['seventh_context_steps']+=bool(movement['prior_seventh_roots'])
                    counts['target_arrival_steps']+=any(r['arrival_modes'] for r in movement['dominant_relations'])
                    counts['repeated_perfect_steps']+=any(r['similar_motion_repeated_perfect_class'] for r in movement['target_line_pairs'] or [])
                    steps.append({'tick':tick,'key':key,'status':'conditional_fixed_background',
                                  'previous_tick':prev_tick,'frame':after,'endpoint_relations':movement,'paired_actual':paired,
                                  'historical_frames':histories})
                    previous,prev_tick=after,tick
                candidates.append({'continuation':c['continuation'],'witness_count':c['witness_count'],
                                   'retrospective_outcome':c['outcome'],'steps':steps})
            if candidates:
                counts['queries']+=1
                rows.append({'query':q,'query_frame':before,'candidates':candidates})
        fields=('queries','candidates','sampled_attacks','outside_file','with_background','candidate_dissonant',
                'paired_attacks','contrast_same','contrast_candidate_only','contrast_actual_only','contrast_not_comparable',
                'seventh_context_steps','target_arrival_steps','repeated_perfect_steps',
                'history_same','history_projected_only','history_historical_only','history_not_comparable')
        output.append({'context_attacks':relation['context_attacks'],'continuation_attacks':relation['continuation_attacks'],
                       'counts':{k:counts[k] for k in fields},'queries':rows})
    return {'status':'observed','contract':'retrospective fixed other-part key activity; attack instants only', 'relations':output}
