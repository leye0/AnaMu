"""Conditional tonic/dominant exchange and contrapuntal evidence for existing imitations."""
from collections import Counter, defaultdict
from itertools import combinations
from .kern_io import monophonic_runs
from .melodic_relations import cross_line_transformations


def _role(pc, tonic):
    return 'tonic' if pc==tonic else 'dominant' if pc==(tonic+7)%12 else 'other'


def _key_context(declarations, line, span, tonic):
    eligible=[d for d in declarations if d['line']==line and d['kind']=='encoded_key_designation']
    prior=[d for d in eligible if d['tick']<=span[0]]
    active=max(prior,key=lambda d:(d['tick'],d['source_row'])) if prior else None
    changes=[d for d in eligible if span[0]<d['tick']<span[1]]
    pc=None
    if active:
        token=active['source_token']
        pc=((0,2,4,5,7,9,11)['cdefgab'.index(token[1].lower())]+token.count('#')-token.count('-'))%12
    return {'active_at_start':active,'changes_inside':changes,'declared_pc':pc,
            'matches_hypothetical_tonic':pc==tonic if pc is not None else None}


def _answer_hypothesis(c, notes, arrivals, head_limit, declarations, lines):
    # This is a restricted interpretation of an already recognized P4/P5
    # adjustment, not another similarity search or an inferred global key.
    if c['kind']!='fourth_fifth_head_exchange':
        return None
    k=c['adapted_attack_offset']
    a=[notes.get(uid) for uid in c['reference_note_ids']]
    b=[notes.get(uid) for uid in c['response_note_ids']]
    if any(n is None for n in a+b):
        return {'status':'blocked','reason':'unresolved_attack_identity'}
    body_shift=7 if c['axis_shift']%7==4 else 5
    a_pc,b_pc=a[k]['midi_key']%12,b[k]['midi_key']%12
    tonic=b_pc if body_shift==7 else a_pc
    roles=[(_role(x['midi_key']%12,tonic),_role(y['midi_key']%12,tonic)) for x,y in zip(a,b)]
    exchanged=[i for i,(x,y) in enumerate(roles) if (x,y) in (('tonic','dominant'),('dominant','tonic'))]
    principal=[i for i,(x,y) in enumerate(roles) if x!='other']
    departures=[i for i in principal if i not in exchanged]
    contexts={}
    for role in ('source','response'):
        ctx=c.get(role+'_arrival_context',{})
        within=ctx.get('within_span_indices',[])
        preceding=ctx.get('preceding_indices',[])
        contexts[role]={'within_candidate_indices':[i for i in within if arrivals[i]['candidate_tonic_pc']==tonic],
            'within_dominant_candidate_indices':[i for i in within if arrivals[i]['candidate_tonic_pc']==(tonic+7)%12],
            'within_other_candidate_indices':[i for i in within if arrivals[i]['candidate_tonic_pc'] not in (tonic,(tonic+7)%12)],
            'preceding_candidate_indices':[i for i in preceding if arrivals[i]['candidate_tonic_pc']==tonic],
            'preceding_distance_ticks':ctx.get('preceding_distance_ticks')}
    head_exchange=k in exchanged and any(i!=k for i in exchanged if i<head_limit)
    within=any(v['within_candidate_indices'] for v in contexts.values())
    keys={role:_key_context(declarations,line,c[role+'_span_ticks'],tonic) for role,line in zip(('source','response'),lines)}
    # Even a corroborated tonic hypothesis is not a historical answer verdict.
    return {'status':'conditional','tonic_pc':tonic,'dominant_pc':(tonic+7)%12,
            'body_shift_class':body_shift,'adapted_attack_offset':k,
            'adapted_note_ids':[a[k]['id'],b[k]['id']],
            'adapted_pitch_classes':[a_pc,b_pc],
            'role_pairs_by_attack':roles,'exchanged_principal_attack_indices':exchanged,
            'other_principal_attack_indices':departures,
            'paired_head_exchange':head_exchange,
            'arrival_context':contexts,'within_span_tonic_corroboration':within,
            'within_span_dominant_corroboration':any(v['within_dominant_candidate_indices'] for v in contexts.values()),
            'encoded_key_context':keys,
            'reading':('tonic_dominant_head_exchange_candidate' if head_exchange else
                       'isolated_fourth_fifth_adjustment'),
            'function_verdict':'not_established'}


def _episode_index(episodes):
    index=defaultdict(set)
    for i,e in enumerate(episodes):
        for phase in e['dissonant_phases']:
            index[frozenset(phase['note_ids'])].add(i)
    return index


def _episode_membership(ids, episodes, index):
    # Membership is a literal attack identity, not merely overlap in time.
    found=set()
    for uid in ids:
        found.update(index.get(uid,()))
    return sorted(found)


def imitation_voice_context(report, positions, episodes, *, entries=(), companions=None, declarations=()):
    """Join existing imitation, arrival and dissonance evidence without relabeling subjects."""
    notes={n['id']:n for ps in positions.values() for p in ps for n in p}
    by_note=defaultdict(set)
    for i,e in enumerate(episodes):
        for phase in e['dissonant_phases']:
            for uid in phase['note_ids']:
                by_note[uid].add(i)
    pair_index=_episode_index(episodes)
    comparisons=[]
    for row in report.get('relations',[]):
        for c in row['comparisons']:
            source=set(c['reference_note_ids']);response=set(c['response_note_ids'])
            a=_episode_membership(source,episodes,by_note);b=_episode_membership(response,episodes,by_note)
            shared=[]
            for i in sorted(set(a)&set(b)):
                if row['source_line']!=row['response_line'] and any(set(p['note_ids'])&source and set(p['note_ids'])&response
                       for p in episodes[i]['dissonant_phases']):
                    shared.append(i)
            hypothesis=_answer_hypothesis(c,notes,report.get('arrival_context',[]),report.get('head_limit',4),declarations,(row['source_line'],row['response_line']))
            comparisons.append({'source_line':row['source_line'],'response_line':row['response_line'],
                'source_span_ticks':c['source_span_ticks'],'response_span_ticks':c['response_span_ticks'],
                'matched_attacks':c['matched_attacks'],'kind':c['kind'],
                'source_note_ids':c['reference_note_ids'],'response_note_ids':c['response_note_ids'],
                'source_dissonance_episode_indices':a,'response_dissonance_episode_indices':b,
                'direct_source_response_dissonance_episode_indices':shared,
                'functional_hypothesis':hypothesis})
    complete=[]
    for i,e in enumerate(entries):
        if not e['complete']:
            continue
        best=e['best'];ids=best.get('realization_note_ids',best['note_ids'])
        complete.append({'entry_index':i,'line':e['line'],'span_ticks':best['span_ticks'],
            'note_ids':ids,'dissonance_episode_indices':_episode_membership(ids,episodes,by_note)})
    linked=[]
    for i,a in enumerate((companions or {}).get('associations',[])):
        witnesses=[]
        for side,encounters in enumerate(a['encounters']):
            hits=set()
            for p in encounters:
                hits.update(pair_index.get(frozenset((p['subject_note_id'],p['companion_note_id'])),()))
            witnesses.append(sorted(hits))
        linked.append({'association_index':i,'entry_indices':a['entry_indices'],
            'companion_lines':a['companion_lines'],'matched_attacks':a['matched_attacks'],
            'dissonance_episode_indices_by_occurrence':witnesses,
            'unexplained_by_reference_or_entry':all(x==[] for x in a['companion_fragment_coverage']) and
                all(not x for x in a['companion_ids_in_complete_entries'])})
    lines=sorted({e['line'] for e in complete} or {x[k] for x in comparisons for k in ('source_line','response_line')})
    counts=Counter()
    for c in comparisons:
        counts[c['kind']]+=1
        h=c['functional_hypothesis']
        if h and h['status']=='conditional':
            counts[h['reading']]+=1
            counts['within_span_tonic_corroboration']+=h['within_span_tonic_corroboration']
            counts['within_span_dominant_corroboration']+=h['within_span_dominant_corroboration']
            counts['encoded_source_tonic_match']+=h['encoded_key_context']['source']['matches_hypothetical_tonic'] is True
            counts['encoded_source_tonic_conflict']+=h['encoded_key_context']['source']['matches_hypothetical_tonic'] is False
        counts['with_response_dissonance']+=bool(c['response_dissonance_episode_indices'])
        counts['with_direct_source_response_dissonance']+=bool(c['direct_source_response_dissonance_episode_indices'])
    return {'status':report['status'],'comparison_count':len(comparisons),'lines':lines,'counts':dict(counts),
        'comparisons':comparisons,'complete_entries':complete,'companion_links':linked,
        'companion_search_complete':(companions or {}).get('search_complete_under_contract'),
        'limits':['conditional P4/P5 head adjustment only; no inferred key or historical function',
                  'candidate entries, not unique subjects or independent countersubjects',
                  'dissonance links use explicit written attack identities; no inferred voice']}


def written_affine_imitations(spines, minimum=6, pair_budget=2000000, result_budget=12000):
    """Reuse the exact affine comparator on distinct explicit lines and chord-free runs."""
    runs={line:list(monophonic_runs(events)) for line,events in spines.items()}
    pairs=[(x,y,a,b) for x,y in combinations(sorted(runs),2) for a in runs[x] for b in runs[y]
           if len(a)>=minimum and len(b)>=minimum]
    budget=sum((len(a)-minimum+1)*(len(b)-minimum+1) for _,_,a,b in pairs)
    if budget>pair_budget:
        return {'status':'blocked','reason':'pair_budget','pair_upper_bound':budget,'relations':[]}
    result=[]
    for x,y,a,b in pairs:
        for r in cross_line_transformations({x:a,y:b},min_attacks=minimum):
            if r['delay_ticks']<=0:
                continue
            if len(result)>=result_budget:
                return {'status':'blocked','reason':'result_budget','pair_upper_bound':budget,'relations':[]}
            result.append(r)
    return {'status':'observed','pair_upper_bound':budget,'minimum_attacks':minimum,
            'counts':dict(Counter(r['pitch_transform'] for r in result)),
            'relations':result,'limits':['exact maximal affine windows; not inferred subjects',
                'chord and extended-silence barriers, no implicit voice separation']}
