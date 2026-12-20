"""Recall written melodic continuations under one exact affine transform.

The same transform must fit the context and project its historical future.
The actual future is used only for retrospective comparison.
"""
from bisect import bisect_left
from collections import Counter, defaultdict
from fractions import Fraction
from math import gcd
from pathlib import Path
from .melodic_relations import (interval_signature, compare_realizations,
                                split_at_extended_silences)
from .memory_relations import METHOD_ID as MEMORY_METHOD_ID, memory_observations
from .motif_development import apply_motif_transformation, evaluate_derived_realization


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


def _fraction_pair(value):
    return [value.numerator, value.denominator]


def _resolve_evidence_notes(lines, evidence):
    """Full notes for one witness evidence entry, or None when unresolvable."""
    if not isinstance(evidence, dict) or evidence.get('line') not in lines:
        return None
    by_id = {n['id']: n for n in lines[evidence['line']]}
    try:
        notes = [by_id[note_id] for note_id in evidence['note_ids']]
    except (KeyError, TypeError):
        return None
    return [dict(n) for n in notes]


def _notes_usable(notes):
    return bool(notes) and all(
        isinstance(n.get('midi_key'), int) and not isinstance(n.get('midi_key'), bool)
        and isinstance(n.get('onset_tick'), int) and isinstance(n.get('release_tick'), int)
        and n['release_tick'] > n['onset_tick'] for n in notes)


def _structure_from_pair(context_notes, continuation_notes, transform):
    """Scale-free structure of one witness pair; no ids or absolute pitches.

    Intervals are signed semitone differences, gaps and continuation onsets
    and durations are ratios to the greatest common divisor of the context
    gaps, and the continuation is measured from the last context attack.
    The witness transform contributes only its sign, time scale and duration
    flag here: its pitch offset and every absolute pitch/onset stay with the
    source instantiation. Durations are ``None`` when a release is unknown.
    """
    context_intervals = [b['midi_key'] - a['midi_key'] for a, b in zip(context_notes, context_notes[1:])]
    context_gaps = [b['onset_tick'] - a['onset_tick'] for a, b in zip(context_notes, context_notes[1:])]
    unit = gcd(*context_gaps) if context_gaps and all(g > 0 for g in context_gaps) else None
    last = context_notes[-1]
    if unit and continuation_notes and all(
            n.get('release_tick') is not None for n in continuation_notes):
        duration_ratios = [_fraction_pair(Fraction(n['release_tick'] - n['onset_tick'], unit))
                           for n in continuation_notes]
    else:
        duration_ratios = None
    canonical = lambda values: min(tuple(values), tuple(-v for v in values))
    transform = transform or {}
    return {
        'context': {
            'attack_count': len(context_notes),
            'intervals': context_intervals,
            'canonical_intervals': list(canonical(context_intervals)),
            'gap_proportions': [g // unit for g in context_gaps] if unit else None,
        },
        'continuation': {
            'attack_count': len(continuation_notes),
            'intervals_from_context_end': [n['midi_key'] - last['midi_key'] for n in continuation_notes],
            'internal_intervals': [b['midi_key'] - a['midi_key']
                                   for a, b in zip(continuation_notes, continuation_notes[1:])],
            'onset_ratios_from_context_end': (
                [_fraction_pair(Fraction(n['onset_tick'] - last['onset_tick'], unit))
                 for n in continuation_notes] if unit else None),
            'key_duration_ratios_to_context_unit': duration_ratios,
        },
        'memorized_transform': {
            'pitch_transform': transform.get('pitch_transform'),
            'pitch_affine_sign': transform.get('pitch_affine_sign'),
            'time_scale': transform.get('time_scale'),
            'all_key_durations_scale': transform.get('all_key_durations_scale'),
        },
        'contains_source_notes': False,
    }


def _structural_key(structure):
    context, continuation = structure['context'], structure['continuation']

    def freeze(value):
        if isinstance(value, list):
            return tuple(freeze(v) for v in value)
        return value
    return (freeze(context['canonical_intervals']), freeze(context['gap_proportions']),
            freeze(min(tuple(continuation['intervals_from_context_end']),
                       tuple(-v for v in continuation['intervals_from_context_end']))),
            freeze(continuation['onset_ratios_from_context_end']),
            freeze(continuation['key_duration_ratios_to_context_unit']))


def abstract_solution_from_witness(witness, lines, *, context=None, mode=None):
    """Distil one retrieval witness into an abstract solution.

    The returned ``structure`` holds only signed intervals, reduced gap
    proportions and continuation ratios; the notes of the source work
    (evidence, resolved full notes and the absolute witness transform) are
    kept separately under ``source_instantiation`` and are never part of the
    structure used to match new material.
    """
    context = _normalized_context(context)
    source_notes = _resolve_evidence_notes(lines, witness.get('source') or {})
    continuation_notes = _resolve_evidence_notes(lines, witness.get('historical_continuation') or {})
    resolved = source_notes is not None and continuation_notes is not None
    if resolved:
        structure = _structure_from_pair(source_notes, continuation_notes, witness.get('transform'))
    else:
        def evidence_notes(evidence):
            return [{'midi_key': k, 'onset_tick': o, 'release_tick': None}
                    for k, o in zip(evidence.get('keys') or (), evidence.get('onsets_ticks') or ())]
        structure = _structure_from_pair(evidence_notes(witness.get('source') or {}),
                                         evidence_notes(witness.get('historical_continuation') or {}),
                                         witness.get('transform'))
    limits = [
        'structure contains intervals and reduced time ratios only; source note ids, absolute pitches and onsets stay in source_instantiation',
        'matching is exact under one affine sign and the declared gap proportions; approximate matches are refused, not scored',
        'witness frequency is a count of retrieved occurrences, not a probability or a quality judgement']
    if not resolved:
        limits.append('source notes could not be resolved from lines; durations stay unknown and reinstantiation will refuse')
    return {
        'structure': structure,
        'source_instantiation': {
            'context_evidence': witness.get('source'),
            'continuation_evidence': witness.get('historical_continuation'),
            'transform': witness.get('transform'),
            'same_line': witness.get('same_line'),
            'resolved_notes': resolved,
            'context_notes': source_notes,
            'continuation_notes': continuation_notes,
        },
        'scope_modes': [mode] if mode else [],
        'witness_count': 1,
        'provenance': {'source': context, 'method': METHOD_ID},
        'limits': limits,
    }


def extract_abstract_solutions(lines, relational_result, *, context=None):
    """Collect deduplicated abstract solutions from a retrieval result.

    ``relational_result`` is ``relational_memory`` output (or one
    ``retrieve`` relation). Identical witnesses reached through several
    nested scopes count once; solutions are deduplicated on structure alone
    (canonical intervals, gap proportions, continuation ratios), so two
    occurrences sharing only absolute notes never merge, and two occurrences
    differing only by transposition of the whole passage do. Each solution
    keeps every distinct source instantiation beside its structure.
    """
    context = _normalized_context(context)
    relations = relational_result.get('relations') if isinstance(relational_result, dict) else None
    if relations is None:
        relations = [relational_result] if isinstance(relational_result, dict) else []
    solutions = []
    by_key = {}
    seen = {}
    for relation in relations:
        for query in relation.get('queries') or ():
            if query.get('status') != 'observed':
                continue
            for mode in MODES:
                for candidate in (query.get('scopes') or {}).get(mode) or ():
                    for witness in candidate.get('witnesses') or ():
                        solution = abstract_solution_from_witness(witness, lines, context=context, mode=mode)
                        key = _structural_key(solution['structure'])
                        witness_key = (
                            (witness.get('source') or {}).get('line'),
                            tuple((witness.get('source') or {}).get('note_ids') or ()),
                            tuple((witness.get('historical_continuation') or {}).get('note_ids') or ()))
                        if key not in by_key:
                            by_key[key] = solution
                            solutions.append(solution)
                            seen[key] = set()
                            solution['source_instantiations'] = [solution.pop('source_instantiation')]
                        target = by_key[key]
                        if mode and mode not in target['scope_modes']:
                            target['scope_modes'].append(mode)
                        if witness_key not in seen[key]:
                            seen[key].add(witness_key)
                            if target is not solution:
                                target['source_instantiations'].append(solution['source_instantiation'])
                            target['witness_count'] = len(seen[key])
    for index, solution in enumerate(solutions):
        solution['solution_id'] = f'abstract-solution:{index}'
        solution['scope_modes'] = [m for m in MODES if m in solution['scope_modes']]
    return {
        'status': 'observed' if solutions else 'no_solution',
        'solutions': solutions,
        'solution_count': len(solutions),
        'distinct_witness_count': sum(s['witness_count'] for s in solutions),
        'provenance': {'source': context,
                       'result_work_id': relational_result.get('work_id') if isinstance(relational_result, dict) else None,
                       'method': METHOD_ID},
        'limits': ['deduplication uses structure only; source instantiations remain listed per solution',
                   'a solution with unresolved source notes keeps unknown durations and cannot be materialized',
                   'extraction invents no occurrence: only witnesses already returned by retrieve are abstracted'],
    }


def _project_short_continuation(source_context, continuation_notes, target_context, relation, derived_prefix):
    """Affine projection for continuations shorter than a motif cell (<3)."""
    sign, offset = relation['pitch_affine_sign'], relation['pitch_affine_offset']
    scale = Fraction(*relation['time_scale'])
    origin = target_context[-1]['onset_tick']
    derived = []
    for n in continuation_notes:
        pitch = sign * n['midi_key'] + offset
        if not 0 <= pitch <= 127:
            return {'status': 'refused', 'reason': 'pitch_out_of_range', 'source_id': n['id']}
        onset = origin + scale * (n['onset_tick'] - source_context[-1]['onset_tick'])
        release = origin + scale * (n['release_tick'] - source_context[-1]['onset_tick'])
        if onset.denominator != 1 or release.denominator != 1:
            return {'status': 'refused', 'reason': 'non_integer_tick_result', 'source_id': n['id']}
        derived.append(dict(n, id=f"{derived_prefix}:{n['id']}", midi_key=pitch,
                            onset_tick=int(onset), release_tick=int(release),
                            key_duration_ticks=int(release - onset),
                            derived_from=n['id']))
    return {'status': 'materialized', 'derived': derived}


def reinstantiate_abstract_solution(solution, target_context_notes, *, target_context=None,
                                    declared_zone_ticks=None, derived_prefix='memory-derived'):
    """Reinstantiate one memorized solution on explicitly supplied new material.

    ``target_context_notes`` is the new material's context cell (full notes
    with onsets, releases and keys); ``target_context`` declares its work,
    variant and provenance, and ``declared_zone_ticks`` optionally bounds
    where the derived continuation may land. The target must match the
    solution structure exactly under one sign (intervals and reduced gap
    proportions); the memorized continuation is then projected by the affine
    map measured from the representative source context to the target, using
    :func:`~motif_development.apply_motif_transformation` for continuations
    of at least three attacks and the same projection directly for shorter
    ones. The new realization is evaluated in its declared context: the
    full source-to-target sequence relation is recomputed, invariants and
    literal proximity to the source continuation are reported by
    :func:`~motif_development.evaluate_derived_realization`, and zone or
    overlap violations are explicit objections rather than silent passes.
    Nothing is adopted into any corpus or document; source notes are copied,
    never mutated.
    """
    normalized_target = _normalized_context(target_context)
    structure = (solution or {}).get('structure') or {}
    provenance = {'source': ((solution or {}).get('provenance') or {}).get('source'),
                  'target': normalized_target, 'method': METHOD_ID}
    limits = list((solution or {}).get('limits') or []) + [
        'reinstantiation is exact-projection only; a merely similar target context is refused with expected and actual structure',
        'proximity compares the derived continuation literally with the representative source continuation',
        'no adoption: the derived notes are a proposal-like realization in the declared target context']
    def refused(reason, **extra):
        return {'status': 'refused', 'reason': reason, 'structure': structure,
                'provenance': provenance, 'limits': limits, **extra}
    instantiations = (solution or {}).get('source_instantiations') or \
        ([solution['source_instantiation']] if (solution or {}).get('source_instantiation') else [])
    representative = next((i for i in instantiations if i.get('resolved_notes')), None)
    if representative is None:
        return refused('source_notes_unavailable')
    source_context = [dict(n) for n in representative.get('context_notes') or ()]
    continuation = [dict(n) for n in representative.get('continuation_notes') or ()]
    if not _notes_usable(source_context) or not _notes_usable(continuation):
        return refused('source_notes_unavailable')
    if declared_zone_ticks is not None and not (
            isinstance(declared_zone_ticks, (list, tuple)) and len(declared_zone_ticks) == 2
            and all(isinstance(x, int) and not isinstance(x, bool) for x in declared_zone_ticks)
            and 0 <= declared_zone_ticks[0] < declared_zone_ticks[1]):
        return refused('invalid_declared_zone', declared_zone_ticks=declared_zone_ticks)
    target = [dict(n) for n in target_context_notes or ()]
    expected_count = (structure.get('context') or {}).get('attack_count')
    if expected_count is not None and len(target) != expected_count:
        return refused('target_context_length_mismatch',
                       expected_attack_count=expected_count, actual_attack_count=len(target))
    if not _notes_usable(target):
        return refused('invalid_target_context')
    target_signature = interval_signature(target)
    if target_signature is None:
        return refused('invalid_target_context')
    target_intervals, target_proportions = list(target_signature[0]), list(target_signature[1])
    expected_intervals = (structure.get('context') or {}).get('intervals')
    expected_proportions = (structure.get('context') or {}).get('gap_proportions')
    structure_match = {
        'expected_intervals': expected_intervals,
        'actual_intervals': target_intervals,
        'expected_gap_proportions': expected_proportions,
        'actual_gap_proportions': target_proportions,
        'intervals_match_up_to_sign': None,
        'gap_proportions_match': expected_proportions == target_proportions,
    }
    matched = None
    for sign in (1, -1):
        if expected_intervals is not None and target_intervals != [sign * v for v in expected_intervals]:
            continue
        if expected_proportions is not None and target_proportions != list(expected_proportions):
            continue
        relation = compare_realizations(source_context, target, sign)
        if relation is not None:
            matched = (sign, relation)
            structure_match['intervals_match_up_to_sign'] = sign
            break
    if matched is None:
        return refused('target_context_does_not_match_structure', structure_match=structure_match)
    sign, relation = matched
    scale = Fraction(*relation['time_scale'])
    destination = Fraction(target[-1]['onset_tick']) + scale * (
        Fraction(continuation[0]['onset_tick'] - source_context[-1]['onset_tick']))
    if destination.denominator != 1:
        return refused('non_integer_destination_start',
                       destination_start=[destination.numerator, destination.denominator],
                       structure_match=structure_match, transform=relation)
    transform_relation = {'pitch_affine_sign': sign, 'pitch_affine_offset': relation['pitch_affine_offset'],
                          'uniform_time_scale': relation['time_scale']}
    if len(continuation) >= 3:
        materialized = apply_motif_transformation(
            continuation, transform_relation, destination_start=int(destination),
            derived_prefix=derived_prefix)
        if materialized['status'] != 'materialized':
            return refused(materialized['reason'], source_id=materialized.get('source_id'),
                           structure_match=structure_match, transform=relation)
        derived = materialized['derived']
    else:
        projected = _project_short_continuation(source_context, continuation, target, relation, derived_prefix)
        if projected['status'] != 'materialized':
            return refused(projected['reason'], source_id=projected.get('source_id'),
                           structure_match=structure_match, transform=relation)
        derived = projected['derived']
    evaluation = evaluate_derived_realization(continuation, derived, transform_relation,
                                              zone_ticks=list(declared_zone_ticks) if declared_zone_ticks else None)
    full_relation = compare_realizations(source_context + continuation, target + derived, sign)
    full_matches = bool(full_relation and full_relation['pitch_affine_offset'] == relation['pitch_affine_offset']
                        and full_relation['time_scale'] == relation['time_scale'])
    overlaps = []
    if derived and target[-1].get('release_tick') is not None and derived[0]['onset_tick'] < target[-1]['release_tick']:
        overlaps.append({'kind': 'derived_overlaps_target_context',
                         'message': 'first derived attack starts before the declared target context releases',
                         'derived_note_id': derived[0]['id'],
                         'onset_tick': derived[0]['onset_tick'],
                         'target_last_release_tick': target[-1]['release_tick']})
    evaluation.update({
        'structure_match': structure_match,
        'declared_context': normalized_target,
        'full_sequence_relation': full_relation,
        'full_sequence_matches_transform': full_matches,
        'context_overlap_objections': overlaps,
    })
    evaluation['satisfied'] = bool(evaluation.get('satisfied')) and full_matches and not overlaps
    result = {
        'status': 'materialized', 'structure': structure,
        'source_instantiation_summary': {
            'context_note_ids': [n['id'] for n in source_context],
            'continuation_note_ids': [n['id'] for n in continuation],
            'context_evidence': representative.get('context_evidence'),
            'continuation_evidence': representative.get('continuation_evidence'),
            'memorized_transform': representative.get('transform'),
            'same_line': representative.get('same_line'),
        },
        'target_context_note_ids': [n['id'] for n in target],
        'transform': relation, 'derived': derived,
        'evaluation': evaluation, 'proximity': evaluation['proximity'],
        'provenance': provenance, 'limits': limits,
    }
    if evaluation['zone_objections']:
        return {**result, 'status': 'refused', 'reason': 'outside_declared_zone',
                'objections': evaluation['zone_objections']}
    return result


def retrieve_and_reinstantiate(lines, target_context_notes, *, context_length=4, horizon=3,
                               source_context=None, target_context=None,
                               declared_zone_ticks=None, derived_prefix='memory-derived'):
    """Retrieve memorized solutions from ``lines`` and reinstantiate the first fitting one.

    Every extracted solution is attempted in extraction order against the
    declared target context; attempts and their refusal reasons are kept in
    ``attempts`` so a non-fitting memory is visible rather than silently
    skipped. The first materialized realization, if any, is returned whole
    (structure, evaluation, proximity, provenance, limits).
    """
    memory = relational_memory(lines, context=source_context)
    if memory.get('status') != 'observed':
        return {'status': memory.get('status'), 'memory': memory, 'attempts': [],
                'result': None, 'provenance': {'source': _normalized_context(source_context),
                                               'target': _normalized_context(target_context),
                                               'method': METHOD_ID}}
    extracted = extract_abstract_solutions(lines, memory, context=source_context)
    attempts = []
    chosen = None
    for solution in extracted['solutions']:
        attempt = reinstantiate_abstract_solution(
            solution, target_context_notes, target_context=target_context,
            declared_zone_ticks=declared_zone_ticks, derived_prefix=derived_prefix)
        attempts.append({'solution_id': solution['solution_id'],
                         'status': attempt['status'],
                         'reason': attempt.get('reason'),
                         'witness_count': solution['witness_count']})
        if attempt['status'] == 'materialized' and chosen is None:
            chosen = attempt
    return {'status': 'materialized' if chosen else 'refused_no_matching_solution',
            'attempt_count': len(attempts), 'attempts': attempts, 'result': chosen,
            'extracted': {'status': extracted['status'], 'solution_count': extracted['solution_count'],
                          'distinct_witness_count': extracted['distinct_witness_count']},
            'provenance': {'source': _normalized_context(source_context),
                           'target': _normalized_context(target_context), 'method': METHOD_ID},
            'limits': ['first fitting solution in extraction order is returned; other attempts stay listed',
                       'no solution is ranked by frequency or proximity']}

