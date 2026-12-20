"""Causal retrieval of previously completed written attack continuations.

A historical exemplar must finish strictly before the current context starts.
This is within-work memory evidence, not a model of human expectation.
"""
from bisect import bisect_left
from collections import Counter, defaultdict


CONTEXT_LENGTHS = (2, 4, 8)
CONTINUATION_LENGTHS = (1, 3)
RECENT_QUARTERS = 16
MAX_EXEMPLARS = 128
MAX_GROUPS = 4096
METHOD_ID = 'memory.within_work_continuation'


def _normalized_context(context, features):
    if context is None:
        return None
    if not isinstance(context, dict) or not context.get('work_id'):
        raise ValueError('Context requires a canonical work_id')
    provenance = dict(context.get('provenance') or {})
    provenance.setdefault('sha256', features.get('sha256'))
    provenance.setdefault('locator', features.get('input_path'))
    return {'work_id': context['work_id'], 'variant_id': context.get('variant_id'),
            'provenance': provenance}


def _apply_context(target, context):
    if context is None:
        return target
    target['work_id'] = context['work_id']
    target['variant_id'] = context['variant_id']
    target['method'] = METHOD_ID
    target['provenance'] = dict(context['provenance'])
    return target


def attack_groups(notes):
    """Same literal layer/key attack signature as continuation_observations."""
    by_tick = defaultdict(list)
    for n in notes:
        by_tick[n['onset_tick']].append((n['track'], n['channel'], n['midi_key'], n['id']))
    return [(t, tuple(r[:3] for r in sorted(rows)), [r[3] for r in sorted(rows)])
            for t, rows in sorted(by_tick.items())]


def _signature(groups, origin):
    return tuple((t-origin, keys) for t, keys, _ in groups)


def _evidence(groups):
    return [uid for _, _, ids in groups for uid in ids]


def _outcome(candidate, actual):
    if actual is None:
        return 'right_censored'
    if candidate == actual:
        return 'exact'
    pitch = tuple(keys for _, keys in candidate) == tuple(keys for _, keys in actual)
    timing = tuple(t for t, _ in candidate) == tuple(t for t, _ in actual)
    return 'pitch_only' if pitch else 'timing_only' if timing else 'neither'


def retrieve_continuations(groups, ppq, context_length, continuation_length,
                           recent_quarters=RECENT_QUARTERS, max_exemplars=MAX_EXEMPLARS):
    """Return support by exact preceding context, with two nested memory scopes.

    An index of context occurrences is queried only up to the strict causal
    boundary; the observed future is used solely for retrospective evaluation.
    Counts are frequencies of retrieved occurrences, not perceptual probabilities.
    """
    if type(ppq) is not int or ppq <= 0 or context_length < 2 or continuation_length < 1 or recent_quarters <= 0 or max_exemplars < 1:
        raise ValueError('Invalid memory parameters')
    if any(a[0] >= b[0] for a, b in zip(groups, groups[1:])):
        raise ValueError('Attack groups must be strictly ordered')
    index = defaultdict(list)
    dates = defaultdict(list)
    statistics = {name: Counter() for name in ('recent', 'long')}
    rows = []
    for i in range(context_length-1, len(groups)):
        start = i-context_length+1
        context = groups[start:i+1]
        origin = context[-1][0]
        key = _signature(context, origin)
        history = index[key]
        # The index is populated with an occurrence only after its continuation
        # has been observed. The additional cut rules out overlap with the query.
        end = bisect_left(dates[key], context[0][0])
        recent_start = bisect_left(dates[key], origin-recent_quarters*ppq, 0, end)
        actual_groups = groups[i+1:i+1+continuation_length]
        actual = _signature(actual_groups, origin) if len(actual_groups)==continuation_length else None
        scopes = []
        for name, lo in (('recent', recent_start), ('long', 0)):
            stats = statistics[name]
            stats['queries'] += 1
            stats['evaluable_queries'] += actual is not None
            stats['right_censored_queries'] += actual is None
            count = end-lo
            if not count:
                stats['unsupported_queries'] += 1
                continue
            stats['supported_queries'] += 1
            stats['supported_evaluable_queries'] += actual is not None
            selected = history[max(lo, end-max_exemplars):end]
            alternatives = defaultdict(list)
            for j in selected:
                future = groups[j+1:j+1+continuation_length]
                alternatives[_signature(future, groups[j][0])].append(j)
            candidates = []
            for signature, occurrences in sorted(alternatives.items(), key=lambda kv:(-len(kv[1]),kv[0])):
                exemplars = []
                for j in occurrences[-2:]:
                    source = groups[j-context_length+1:j+1]
                    future = groups[j+1:j+1+continuation_length]
                    exemplars.append({'context_span_ticks':[source[0][0],source[-1][0]],
                                      'continuation_span_ticks':[future[0][0],future[-1][0]],
                                      'context_note_ids':_evidence(source),'continuation_note_ids':_evidence(future)})
                candidates.append({'continuation':signature,'count':len(occurrences),
                                   'outcome':_outcome(signature,actual),'exemplars':exemplars})
            if actual is not None:
                stats['exact_supported'] += any(c['outcome']=='exact' for c in candidates)
                stats['pitch_supported'] += any(c['outcome'] in ('exact','pitch_only') for c in candidates)
                stats['timing_supported'] += any(c['outcome'] in ('exact','timing_only') for c in candidates)
                best = candidates[0]['count']
                stats['max_count_ties'] += sum(c['count']==best for c in candidates)>1
                stats['max_count_exact'] += any(c['count']==best and c['outcome']=='exact' for c in candidates)
            stats['queries_with_omitted_exemplars'] += count>len(selected)
            scopes.append({'scope':name,'eligible_exemplars':count,'retained_exemplars':len(selected),
                           'omitted_exemplars':count-len(selected),'candidates':candidates})
        if scopes:
            rows.append({'query_tick':origin,'context_span_ticks':[context[0][0],origin],
                         'context_note_ids':_evidence(context),'context_signature':key,
                         'actual_continuation':actual,'observed_future_note_ids':_evidence(actual_groups),
                         'actual_status':'observed' if actual is not None else 'right_censored',
                         'scopes':scopes})
        # Occurrence j becomes available only at the attack that completes it.
        j = i-continuation_length
        if j>=context_length-1:
            previous = groups[j-context_length+1:j+1]
            previous_key = _signature(previous, groups[j][0])
            index[previous_key].append(j)
            dates[previous_key].append(groups[i][0])
    fields = ('queries','evaluable_queries','right_censored_queries','unsupported_queries','supported_queries',
              'supported_evaluable_queries','exact_supported','pitch_supported','timing_supported',
              'max_count_ties','max_count_exact','queries_with_omitted_exemplars')
    return {'context_groups':context_length,'continuation_groups':continuation_length,
            'recent_quarters':recent_quarters,'max_exemplars':max_exemplars,
            'summaries':{name:{k:stats[k] for k in fields} for name,stats in statistics.items()},'queries':rows}


def memory_observations(features, source_lines, max_groups=MAX_GROUPS, context=None):
    """Whole pitched attack stream and separately eligible monophonic source lines.

    With ``context`` (canonical ``work_id``, ``variant_id`` and ``provenance``),
    every yielded scope row, relation model and query keeps that work identity,
    the method id and the provenance beside its passage spans and note evidence.
    Without context the historical output shape is unchanged.
    """
    context = _normalized_context(context, features)
    scopes = [('ensemble', [n for n in features['notes'] if n['channel']!=9])]
    scopes.extend(sorted(source_lines.items()))
    for name, notes in scopes:
        groups = attack_groups(notes)
        row = {'scope':name,'attack_groups':len(groups),'attacks':len(notes)}
        if len(groups)>max_groups:
            yield _apply_context(dict(row,status='blocked_group_budget',max_groups=max_groups), context)
            continue
        relations = [retrieve_continuations(groups,features['ticks_per_quarter'],k,h)
                     for k in CONTEXT_LENGTHS for h in CONTINUATION_LENGTHS]
        if context is not None:
            for model in relations:
                _apply_context(model, context)
                for query in model['queries']:
                    _apply_context(query, context)
        yield _apply_context(dict(row,status='observed',relations=relations), context)
