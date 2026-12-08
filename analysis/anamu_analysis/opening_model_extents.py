"""Alternative opening model boundaries, with explicit whole returns and prefixes."""
from collections import Counter, defaultdict
from .imitative_answers import _compare, _rhythm, _valid_positions


def opening_model_extents(positions, minimum=4, maximum=64, opening_starts=4,
                          head_limit=3, metric_at=None, bar_ticks=(),
                          max_checks=250000, max_models=1000, max_comparisons=30000,
                          max_evidence=1500000, max_alternatives=20000):
    """Use early attack starts of every encoded line, not a unique first voice.

    Candidate lengths are distinct maximal cross-line prefix lengths on the
    existing imitation contracts. Re-evaluate each against every compatible
    start, including earlier, simultaneous and same-line starts. Long rests
    remain encoded in onset differences; grouped source positions are barriers.
    """
    if not 1<=head_limit<minimum<=maximum or min(opening_starts,max_checks,max_models,max_comparisons,max_evidence,max_alternatives)<=0:
        raise ValueError('invalid opening model bounds')
    scope=dict(minimum=minimum,maximum=maximum,opening_starts_per_line=opening_starts,
        head_limit=head_limit,max_checks=max_checks,max_models=max_models,max_comparisons=max_comparisons,
        max_evidence=max_evidence,max_alternatives=max_alternatives)
    checks=comparisons=evidence=0
    def blocked(reason):
        return dict(scope,status='blocked',reason=reason,pair_checks=checks)
    if not _valid_positions(positions):
        return blocked('invalid_attack_positions')
    bar_ticks=sorted(set(bar_ticks))
    by_id={n['id']:n for ps in positions.values() for p in ps for n in p}
    def context(ids):
        ns=[by_id[u] for u in ids];first,last=ns[0],ns[-1]
        span=[first['onset_tick'],last['release_tick']]
        gaps=[dict(left_note_id=a['id'],right_note_id=b['id'],span_ticks=[a['release_tick'],b['onset_tick']],
                   ticks=b['onset_tick']-a['release_tick'])
              for a,b in zip(ns,ns[1:]) if a['release_tick']<b['onset_tick']]
        return dict(span_ticks=span,internal_key_gaps=gaps,
                    crossed_written_bar_ticks=[t for t in bar_ticks if span[0]<t<span[1]],
                    start_metric=metric_at(span[0]) if metric_at else None,
                    last_attack_metric=metric_at(last['onset_tick']) if metric_at else None,
                    end_metric=metric_at(span[1]) if metric_at else None)
    index=defaultdict(list)
    for line,ps in positions.items():
        for j in range(len(ps)-minimum+1):
            sig=_rhythm(ps[j:j+minimum])
            if sig is not None:index[sig].append((line,j))
    models=[]
    for line,ps in sorted(positions.items()):
        for i in range(min(opening_starts,len(ps))):
            ref=[]
            for p in ps[i:i+maximum]:
                if len(p)!=1:break
                ref.append(p[0])
            if len(ref)<minimum:continue
            sig=_rhythm([[n] for n in ref[:minimum]])
            if sig is None:continue
            targets=index[sig]
            lengths=set(); possible=[]
            for other,j in targets:
                if other==line and i==j:continue
                checks+=1
                if checks>max_checks:return blocked('pair_check_budget')
                opts=_compare(ref,positions[other][j:j+maximum],minimum,head_limit,max_alternatives)
                if opts is None:return blocked('member_path_budget')
                if opts:
                    possible.append((other,j))
                    if other!=line:
                        lengths.update(c['matched_attacks'] for c in opts)
            for length in sorted(lengths):
                selected=ref[:length];ids=[n['id'] for n in selected];members=set(ids)
                model=dict(model_index=len(models),line=line,opening_attack_offset=i,
                    reference_note_ids=ids,reference_attacks=length,reference_context=context(ids),
                    preceding_opening_note_ids=[n['id'] for p in ps[:i] for n in p],
                    following_position_note_ids=[n['id'] for n in ps[i+length]] if i+length<len(ps) else [],
                    occurrences=[])
                evidence+=len(ids)
                for other,j in possible:
                    checks+=1
                    if checks>max_checks:return blocked('pair_check_budget')
                    target=positions[other][j:j+length]
                    opts=_compare(selected,target,minimum,head_limit,max_alternatives)
                    if opts is None:return blocked('member_path_budget')
                    if not opts:continue
                    alternatives=[]
                    for c in opts:
                        response=c['response_note_ids'];count=c['matched_attacks']
                        disjoint=not members.intersection(response)
                        state='complete' if count==length else 'prefix_only'
                        stop='reference_complete' if count==length else 'encoded_line_end' if j+count==len(positions[other]) else 'divergence'
                        alternatives.append(dict(c,coverage=state,stop_reason=stop,event_disjoint=disjoint,
                            response_context=context(response),
                            following_position_note_ids=[n['id'] for n in positions[other][j+count]] if j+count<len(positions[other]) else []))
                        comparisons+=1;evidence+=count
                        if comparisons>max_comparisons or evidence>max_evidence:return blocked('comparison_or_evidence_budget')
                    tick=target[0][0]['onset_tick']
                    model['occurrences'].append(dict(line=other,start_tick=tick,
                        delay_ticks=tick-selected[0]['onset_tick'],comparisons=alternatives))
                model['occurrences'].sort(key=lambda r:(r['start_tick'],r['line']))
                # Count sites, not alternative pitch readings.
                model['complete_sites']=sum(any(c['coverage']=='complete' and c['event_disjoint'] for c in r['comparisons']) for r in model['occurrences'])
                model['prefix_only_sites']=sum(any(c['coverage']=='prefix_only' and c['event_disjoint'] for c in r['comparisons']) and
                    not any(c['coverage']=='complete' and c['event_disjoint'] for c in r['comparisons']) for r in model['occurrences'])
                model['complete_cross_line_sites']=sum(r['line']!=line and any(c['coverage']=='complete' for c in r['comparisons']) for r in model['occurrences'])
                if model['complete_cross_line_sites']==0:continue
                if len(models)>=max_models:return blocked('model_budget')
                models.append(model)
    # Link model extents that are actually realized by another model's return.
    lookup=defaultdict(list)
    for m in models:lookup[tuple(m['reference_note_ids'])].append(m['model_index'])
    links=0;positions_count=Counter()
    for m in models:
        positions_count[m['opening_attack_offset']]+=1
        for o in m['occurrences']:
            for c in o['comparisons']:
                c['other_opening_model_indices']=lookup.get(tuple(c['response_note_ids']),[]) if c['reference_complete'] and c['event_disjoint'] else []
                links+=len(c['other_opening_model_indices'])
                evidence+=len(c['other_opening_model_indices'])
                if evidence>max_evidence:return blocked('comparison_or_evidence_budget')
    return dict(scope,status='observed',model_count=len(models),pair_checks=checks,comparison_count=comparisons,
                evidence_count=evidence,model_link_count=links,opening_offset_counts=dict(positions_count),models=models,
                limits=['early starts and distinct maximal supported prefix lengths are explicit search bounds',
                        'model occurrence not subject identity; complete/prefix relative to the proposed length',
                        'no inferred voice, pickup function, cadence or countersubject',
                        'gaps are encoded key intervals, not acoustic silence; written bars and meter context separate',
                        'shared event overlaps not counted as independent returns'])


def summarize_opening_models(report):
    return {k:v for k,v in report.items() if k!='models'}
