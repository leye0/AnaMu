"""Recall written melodic continuations under one exact affine transform.

The same transform must fit the context and project its historical future.
The actual future is used only for retrospective comparison.
"""
from bisect import bisect_left
from collections import Counter, defaultdict
from fractions import Fraction
from .melodic_relations import (interval_signature, compare_realizations,
                                split_at_extended_silences)


CONTEXTS = (4, 8)
HORIZONS = (1, 3)
MAX_NOTES = 4096
MAX_WITNESSES = 128
MODES = ('literal_same_line', 'literal_any_line', 'affine_same_line', 'affine_any_line')


def _key(notes):
    sig = interval_signature(notes)
    if sig is None:
        return None
    intervals, gaps = sig
    return min(intervals, tuple(-v for v in intervals)), gaps


def _evidence(line, notes):
    return {'line': line, 'note_ids': [n['id'] for n in notes],
            'onsets_ticks': [n['onset_tick'] for n in notes],
            'keys': [n['midi_key'] for n in notes]}


def _future(notes, origin):
    return tuple((n['onset_tick']-origin, n['midi_key']) for n in notes)


def _project(source, future, relation):
    scale = Fraction(*relation['time_scale'])
    sign = relation['pitch_affine_sign']
    offset = relation['pitch_affine_offset']
    result = []
    for n in future:
        tick = scale*(n['onset_tick']-source[-1]['onset_tick'])
        key = sign*n['midi_key']+offset
        if tick.denominator != 1 or not 0 <= key <= 127:
            return None
        result.append((int(tick), key))
    return tuple(result)


def _modes(same_line, literal):
    return tuple(m for m in MODES if (same_line or m.endswith('any_line'))
                 and (literal or m.startswith('affine')))


def retrieve(lines, context_length, horizon, max_witnesses=MAX_WITNESSES):
    if context_length < 3 or horizon < 1 or max_witnesses < 1:
        raise ValueError('Invalid relational memory parameters')
    index = defaultdict(list)
    queries = []
    for line, notes in sorted(lines.items()):
        for segment in split_at_extended_silences(notes):
            for i in range(len(segment)-context_length+1):
                ctx = segment[i:i+context_length]
                signature = _key(ctx)
                if signature is None:
                    continue
                future = segment[i+context_length:i+context_length+horizon]
                queries.append((line, ctx, future, signature))
                if len(future)==horizon:
                    index[signature].append((future[-1]['onset_tick'],line,ctx,future))
    dates = {}
    for signature, items in index.items():
        items.sort(key=lambda x:(x[0],x[1],x[2][0]['id']))
        dates[signature] = [x[0] for x in items]
    stats = {m:Counter() for m in MODES}
    rows = []
    for line, ctx, future, signature in sorted(queries,key=lambda q:(q[1][-1]['onset_tick'],q[0])):
        origin = ctx[-1]['onset_tick']
        actual = _future(future,origin) if len(future)==horizon else None
        end = bisect_left(dates.get(signature,[]),ctx[0]['onset_tick'])
        histories = index.get(signature,[])[:end]
        # Shared witness budget; truncation cannot silently favor a comparison mode.
        if len(histories)>max_witnesses:
            for m in MODES:
                stats[m]['budget_blocked'] += 1
            rows.append({'query':_evidence(line,ctx),'status':'blocked_witness_budget',
                         'eligible_witnesses':len(histories),'actual_status':'observed' if actual is not None else 'right_censored'})
            continue
        alternatives = {m:defaultdict(list) for m in MODES}
        rejected = 0
        for _, old_line, source, continuation in histories:
            sign = 1 if interval_signature(source)[0]==interval_signature(ctx)[0] else -1
            rel = compare_realizations(source,ctx,sign)
            if rel is None:
                raise ValueError('Indexed context does not satisfy affine relation')
            prediction = _project(source,continuation,rel)
            if prediction is None:
                rejected += 1
                continue
            literal = sign==1 and rel['pitch_affine_offset']==0 and rel['time_scale']==[1,1]
            witness = {'source':_evidence(old_line,source),'historical_continuation':_evidence(old_line,continuation),
                       'transform':rel,'same_line':old_line==line}
            for m in _modes(old_line==line,literal):
                alternatives[m][prediction].append(witness)
        scopes = {}
        for m, candidates in alternatives.items():
            s = stats[m]
            s['queries'] += 1
            s['evaluable'] += actual is not None
            s['supported'] += bool(candidates)
            s['supported_evaluable'] += bool(candidates) and actual is not None
            s['actual_in_candidates'] += actual is not None and actual in candidates
            s['unique_exact'] += actual is not None and len(candidates)==1 and actual in candidates
            s['ambiguous'] += len(candidates)>1
            s['candidate_total'] += len(candidates)
            scopes[m] = [{'continuation':p,'witness_count':len(ws),'witnesses':ws,
                          'outcome':'right_censored' if actual is None else 'exact' if p==actual else 'different'}
                         for p,ws in sorted(candidates.items(),key=lambda x:(-len(x[1]),x[0]))]
        if histories:
            rows.append({'query':_evidence(line,ctx),'status':'observed',
                         'actual_continuation':actual,'actual_note_ids':[n['id'] for n in future],
                         'rejected_projections':rejected,'scopes':scopes})
    fields = ('queries','evaluable','supported','supported_evaluable','actual_in_candidates',
              'unique_exact','ambiguous','candidate_total','budget_blocked')
    return {'context_attacks':context_length,'continuation_attacks':horizon,
            'summaries':{m:{k:s[k] for k in fields} for m,s in stats.items()},'queries':rows}


def relational_memory(lines):
    total = sum(len(notes) for notes in lines.values())
    if total>MAX_NOTES:
        return {'status':'blocked_note_budget','eligible_notes':total,'max_notes':MAX_NOTES}
    return {'status':'observed','eligible_notes':total,'source_lines':sorted(lines),
            'relations':[retrieve(lines,k,h) for k in CONTEXTS for h in HORIZONS]}
