"""Relate causal written-memory retrieval to seventh-chord target candidates."""
from bisect import bisect_right
from .tonal_relations import dominant_roots, dominant_relation


def harmonic_memory(rows, segments):
    """Use existing literal sonorities, not an inferred key or predicted gates.

    Compare only ensemble one-attack continuations. Historical full sonorities
    are witnessed alternatives, not synthesized realizations of the query.
    """
    frames = [f for segment in segments for f in segment]
    starts = [f['span'][0] for f in frames]
    def at(tick):
        i = bisect_right(starts, tick)-1
        return frames[i] if i>=0 and tick<frames[i]['span'][1] else None
    def evidence(frame,tick):
        return {'tick':tick,'keys':frame['keys'],'note_ids':frame['ids']} if frame else None
    def relation(before,after,root):
        if not before or not after:return None
        return next((r for r in dominant_relation(before,after)
                     if r['quality']=='seventh' and r['dominant_root_pc']==root),None)
    for row in rows:
        if row['scope']!='ensemble' or row['status']!='observed':continue
        for model in row['relations']:
            if model['continuation_groups']!=1:continue
            for query in model['queries']:
                tick=query['query_tick']; before=at(tick)
                if not before:continue
                for root,quality in dominant_roots(before['keys']):
                    if quality!='seventh':continue
                    scopes=[]
                    for scope in query['scopes']:
                        candidates=[]
                        for c in scope['candidates']:
                            witnesses=[]
                            for x in c['exemplars']:
                                t=x['context_span_ticks'][1]; u=x['continuation_span_ticks'][0]
                                old,following=at(t),at(u)
                                rel=relation(old,following,root)
                                witnesses.append({'context':evidence(old,t),'destination':evidence(following,u),
                                    'relation':rel,'status':'same_seventh_root' if rel else 'not_comparable'})
                            candidates.append({'continuation':c['continuation'],'count':c['count'],
                                'witnesses':witnesses,'unshown_exemplars':c['count']-len(witnesses),
                                'retrospective_attack_outcome':c['outcome']})
                        scopes.append({'scope':scope['scope'],'omitted_exemplars':scope['omitted_exemplars'],
                            'candidates':candidates})
                    future=query['actual_continuation']; actual=None
                    if future is not None:
                        u=tick+future[0][0]; after=at(u)
                        actual={'destination':evidence(after,u),'relation':relation(before,after,root)}
                    yield {'query_tick':tick,'context_groups':model['context_groups'],
                        'current':evidence(before,tick),'dominant_root_pc':root,'expected_target_pc':(root+5)%12,
                        'scopes':scopes,'retrospective_actual':actual,
                        'contract':'Next attack sonority, possibly separated by releases or silence; no cadence, key, or causal listening verdict.'}
