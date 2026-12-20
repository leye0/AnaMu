"""Recall written melodic continuations under one exact affine transform.

The same transform must fit the context and project its historical future.
The actual future is used only for retrospective comparison.
"""
from bisect import bisect_left
from collections import Counter, defaultdict
from fractions import Fraction
from pathlib import Path
from .melodic_relations import (interval_signature, compare_realizations,
                                split_at_extended_silences)
from .memory_relations import METHOD_ID as MEMORY_METHOD_ID, memory_observations


CONTEXTS = (4, 8)
HORIZONS = (1, 3)
MAX_NOTES = 4096
MAX_WITNESSES = 128
MODES = ('literal_same_line', 'literal_any_line', 'affine_same_line', 'affine_any_line')
METHOD_ID = 'memory.relational_continuation'


def _normalized_context(context):
    if context is None:
        return None
    if not isinstance(context, dict) or not context.get('work_id'):
        raise ValueError('Context requires a canonical work_id')
    return {'work_id': context['work_id'], 'variant_id': context.get('variant_id'),
            'provenance': dict(context.get('provenance') or {})}


def _apply_context(target, context):
    if context is None:
        return target
    target['work_id'] = context['work_id']
    target['variant_id'] = context['variant_id']
    target['method'] = METHOD_ID
    target['provenance'] = dict(context['provenance'])
    return target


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


def retrieve(lines, context_length, horizon, max_witnesses=MAX_WITNESSES, context=None):
    context = _normalized_context(context)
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
            rows.append(_apply_context({'query':_evidence(line,ctx),'status':'blocked_witness_budget',
                          'eligible_witnesses':len(histories),'actual_status':'observed' if actual is not None else 'right_censored'}, context))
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
            rows.append(_apply_context({'query':_evidence(line,ctx),'status':'observed',
                          'actual_continuation':actual,'actual_note_ids':[n['id'] for n in future],
                          'rejected_projections':rejected,'scopes':scopes}, context))
    fields = ('queries','evaluable','supported','supported_evaluable','actual_in_candidates',
              'unique_exact','ambiguous','candidate_total','budget_blocked')
    return {'context_attacks':context_length,'continuation_attacks':horizon,
            'summaries':{m:{k:s[k] for k in fields} for m,s in stats.items()},'queries':rows}


def relational_memory(lines, context=None):
    """Affine relational retrieval; with ``context`` every query keeps its
    canonical work, variant, this method id and provenance beside the passage
    evidence (line, note ids, onsets, keys). Without context, unchanged shape."""
    context = _normalized_context(context)
    total = sum(len(notes) for notes in lines.values())
    if total>MAX_NOTES:
        return _apply_context({'status':'blocked_note_budget','eligible_notes':total,'max_notes':MAX_NOTES}, context)
    return _apply_context({'status':'observed','eligible_notes':total,'source_lines':sorted(lines),
             'relations':[retrieve(lines,k,h,context=context) for k in CONTEXTS for h in HORIZONS]}, context)


def manifest_records(opera_entries=(), opera_root=None, pop_entries=(), pop_root=None):
    """Corpus descriptors from the existing opera/pop manifests only.

    No MIDI is read and no collection is performed. Opera entries carry a
    canonical ``work_id`` (several entries may be variants of one work); pop
    entries carry ``song_identity_group`` plus grouped catalogue variants.
    Availability is a plain local-file check when a root is supplied: in this
    public repository the private Billboard MIDI files are absent, which is
    reported per record instead of blocking the available corpus.
    """
    records = []
    for e in opera_entries:
        locator = e['score_midi']
        path = Path(opera_root)/locator if opera_root else Path(locator)
        records.append({'work_id': e['work_id'], 'variant_id': e['id'],
                        'variant_ids': [e['id']],
                        'provenance': {'corpus':'opera','manifest':'corpus/opera/manifest.json',
                                       'locator':locator,'sha256':e.get('score_midi_sha256'),
                                       'source_id':e.get('source_id'),'title':e.get('title'),
                                       'composer':e.get('composer'),'opera':e.get('opera')},
                        'locator_path': str(path),
                        'available': path.is_file() if opera_root else None,
                        'unavailable_reason': None if opera_root else 'file_presence_not_checked'})
    for e in pop_entries:
        member = e['source']['midi_member']
        grouped = [v['id'] for v in e.get('grouped_catalogue_variants') or []]
        path = Path(pop_root)/member if pop_root else None
        available = bool(path and path.is_file())
        records.append({'work_id': e.get('song_identity_group') or e['work_key'], 'variant_id': e['id'],
                        'variant_ids': [e['id']]+grouped,
                        'provenance': {'corpus':'pop','billboard_private_archive':True,
                                       'manifest':'corpus/pop/manifest.json',
                                       'archive_member':member,'sha256':(e.get('files') or {}).get('score.mid',{}).get('sha256'),
                                       'title':e.get('title'),'artist':e.get('artist')},
                        'locator_path': str(path) if path else None,
                        'available': available,
                        'unavailable_reason': None if available else 'private_archive_file_absent'})
    return records


def extract_corpus_observations(records):
    """Run both memory methods over supplied records, grouped by canonical work.

    Each record is a manifest descriptor (see :func:`manifest_records`) plus,
    for files to extract, ``features`` (existing MIDI reader output) and
    ``source_lines`` (existing monophonic partitions). Records without usable
    features are listed as unavailable with their provenance and never counted
    as extracted works; variants are grouped under their canonical ``work_id``
    and are not counted as independent works.
    """
    works = {}
    extracted_files = 0
    for record in records:
        work_id = record['work_id']
        work = works.setdefault(work_id, {'work_id':work_id,'variant_ids':set(),'extractions':[],'unavailable':[]})
        work['variant_ids'].update(record.get('variant_ids') or [record.get('variant_id')])
        features, lines = record.get('features'), record.get('source_lines')
        if record.get('available') is False or features is None or lines is None:
            reason = record.get('unavailable_reason') or ('features_not_supplied' if features is None else 'source_lines_not_supplied')
            work['unavailable'].append({'work_id':work_id,'variant_id':record.get('variant_id'),
                                        'reason':reason,'provenance':dict(record.get('provenance') or {})})
            continue
        context = {'work_id':work_id,'variant_id':record.get('variant_id'),
                   'provenance':dict(record.get('provenance') or {})}
        work['extractions'].append({'work_id':work_id,'variant_id':record.get('variant_id'),
            'provenance':dict(context['provenance']),
            'memory':list(memory_observations(features, lines, context=context)),
            'relational':relational_memory(lines, context=context)})
        extracted_files += 1
    grouped = {}
    for work_id, work in works.items():
        grouped[work_id] = {**work, 'variant_ids':sorted(v for v in work['variant_ids'] if v)}
    unavailable = [u for w in grouped.values() for u in w['unavailable']]
    return {'methods':[MEMORY_METHOD_ID, METHOD_ID],
            'record_count':len(records),
            'extracted_file_count':extracted_files,
            'distinct_work_count':sum(1 for w in grouped.values() if w['extractions']),
            'distinct_work_count_all_records':len(grouped),
            'unavailable_file_count':len(unavailable),
            'unavailable_distinct_work_count':sum(1 for w in grouped.values() if w['unavailable'] and not w['extractions']),
            'works':grouped,
            'limits':['Canonical work identity and variant grouping come from the existing manifests; no musicological re-audit or new collection.',
                      'Private Billboard POP files absent from this repository are reported as unavailable per record; they do not block extraction on available files and are never counted as extracted works.',
                      'Counts are frequencies of retrieved within-work occurrences, not perceptual probabilities or independent works.']}
