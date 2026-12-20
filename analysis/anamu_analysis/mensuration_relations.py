"""Rank-aligned proportional realizations and section endpoint evidence.

A common written start need not mean a common clock rate. Compare pitch,
attack time and sounding duration independently, retaining all unmatched tails.
"""
from fractions import Fraction
from itertools import combinations
from .melodic_relations import affine_parameters, matches_note, key_interval_overlap, interval_signature
from .cp_profiles import modal_endpoint_profile
from .written_modal_context import written_modal_context
from .canon_context import canon_section_context


def _rational(x):
    return [x.numerator,x.denominator]


def compare_proportional_prefix(a,b,minimum=4):
    """Compare from the first attack of two explicitly selected sequences.

    Orientation is faster to slower by the initial inter-onset scale, not
    register or note count. Reject a non-proportional or constant-pitch seed.
    Duration deviations do not silently invalidate matching attack ranks.
    """
    if minimum<3:raise ValueError('At least three attacks required')
    if min(len(a),len(b))<minimum:return []
    if any(y['onset_tick']<=x['onset_tick'] for ns in (a,b) for x,y in zip(ns,ns[1:])):return []
    scale=Fraction(b[1]['onset_tick']-b[0]['onset_tick'],a[1]['onset_tick']-a[0]['onset_tick'])
    if scale==1:return []
    reverse=scale<1
    if reverse:a,b=b,a
    result=[]
    for sign in (1,-1):
        params=affine_parameters(a,b,sign)
        _,shift,scale,offset=params
        count=0
        for x,y in zip(a,b):
            if not matches_note(x,y,params):break
            count+=1
        if count<minimum or interval_signature(a[:count]) is None:continue
        errors=[]
        for i,(x,y) in enumerate(zip(a[:count],b[:count])):
            expected=scale*x['key_duration_ticks']
            if y['key_duration_ticks']!=expected:
                errors.append({'rank':i,'source_note_id':x['id'],'response_note_id':y['id'],
                    'expected_response_duration':_rational(expected),'actual_response_duration':y['key_duration_ticks']})
        shorter_complete=count==min(len(a),len(b))
        interior=[e for e in errors if e['rank']!=count-1 or count!=len(b)]
        result.append({'reversed_input_order':reverse,'pitch_sign':sign,'pitch_offset':shift,
            'duration_scale':_rational(scale),'time_offset_ticks':_rational(offset),
            'matched_ranks':count,'total_attacks':[len(a),len(b)],'shorter_sequence_covered':shorter_complete,
            'duration_deviations':errors,'all_interior_durations_scale':not interior,
            'terminal_duration_exception_only':bool(errors and not interior),
            'first_unmatched_note_ids':[ns[count]['id'] if count<len(ns) else None for ns in (a,b)],
            'matched_note_ids':[[n['id'] for n in ns[:count]] for ns in (a,b)],
            'matched_spans_ticks':[[ns[0]['onset_tick'],ns[count-1]['release_tick']] for ns in (a,b)],
            'unmatched_tail_note_ids':[[n['id'] for n in ns[count:]] for ns in (a,b)],
            'matched_events_coactive_ticks':key_interval_overlap(a[:count],b[:count])})
    return result


def _groups(relations):
    """One common faster reference, corroborated by every slower-pair edge.

    A coherent group is not an assertion of a complete canon: the shared rank
    count, tails and terminal duration exceptions remain separate evidence.
    """
    edges={(tuple(r['lines']),r['pitch_sign'],r['pitch_offset'],tuple(r['duration_scale']),tuple(r['time_offset_ticks'])):i
           for i,r in enumerate(relations) if r['shorter_sequence_covered'] and r['all_interior_durations_scale']}
    roots=sorted({k[0][0] for k in edges})
    result=[]
    for root in roots:
        candidates=[i for k,i in edges.items() if k[0][0]==root]
        if len(candidates)<2:continue
        # Retain corroborated triples independently; avoid exponential clique search.
        for i,j in combinations(candidates,2):
            a,b=sorted((relations[i],relations[j]),key=lambda r:Fraction(*r['duration_scale']))
            x,y=a['lines'][1],b['lines'][1]
            ratio=Fraction(*b['duration_scale'])/Fraction(*a['duration_scale'])
            if x==y or ratio<=1:continue
            sign=a['pitch_sign']*b['pitch_sign']
            shift=b['pitch_offset']-sign*a['pitch_offset']
            offset=Fraction(*b['time_offset_ticks'])-ratio*Fraction(*a['time_offset_ticks'])
            k=((x,y),sign,shift,tuple(_rational(ratio)),tuple(_rational(offset)))
            if k not in edges:continue
            third=relations[edges[k]]
            result.append({'lines':[root,x,y],'relative_duration_scales':[[1,1],a['duration_scale'],b['duration_scale']],
                'relative_pitch_signs':[1,a['pitch_sign'],b['pitch_sign']],
                'relative_pitch_offsets':[0,a['pitch_offset'],b['pitch_offset']],
                'pair_indices':[i,j,edges[k]],'shared_rank_count':min(a['matched_ranks'],b['matched_ranks'],third['matched_ranks'])})
    return result


def written_section_profiles(score,minimum=4,*,cadences=None,episodes=()):
    """Respect explicitly marked section boundaries, no automatic segmentation.

    Chords/overlapping or boundary-crossing events exclude a source line for
    the entire affected section. Empty parts are distinguished from exclusions.
    A full-score fallback is one scope, not an inferred formal section.
    """
    end=score['end_tick']; regions=score.get('section_markers',[])
    markers={r['tick']:r for r in regions if 0<=r['tick']<end}
    starts=sorted({0,end}|set(markers));out=[]
    for lo,hi in zip(starts,starts[1:]):
        lines={};empty=[];excluded=[]
        for line,ns in sorted(score['spines'].items()):
            selected=[n for n in ns if n['onset_tick']<hi and lo<n['release_tick']]
            if not selected:empty.append(line);continue
            if any(n['kind']!='note' or not lo<=n['onset_tick']<n['release_tick']<=hi for n in selected) or any(a['release_tick']>b['onset_tick'] for a,b in zip(selected,selected[1:])):
                excluded.append(line);continue
            lines[line]=selected
        row={'span_ticks':[lo,hi],'source_marker':markers.get(lo),'empty_lines':empty,'excluded_lines':excluded,
             'eligible_attack_counts':{line:len(ns) for line,ns in lines.items()},'proportional_pairs':[],'coherent_triples':[],
             'modal_endpoint_evidence':None,'historical_modal_evidence':None,'canon_context':None,'status':'observed'}
        if len(lines)>32 or sum(map(len,lines.values()))>4096:
            row['status']='blocked_section_budget';out.append(row);continue
        for a,b in combinations(sorted(lines),2):
            for r in compare_proportional_prefix(lines[a],lines[b],minimum):
                row['proportional_pairs'].append(dict(r,lines=[b,a] if r['reversed_input_order'] else [a,b]))
        row['coherent_triples']=_groups(row['proportional_pairs'])
        row['canon_context']=canon_section_context(lines,row['proportional_pairs'],episodes,
            score.get('part_declarations',[]),[lo,hi])
        if len(lines)>=2:
            row['modal_endpoint_evidence']=modal_endpoint_profile(lines)
            if cadences is not None:
                # Use explicit source names only; a missing or multiple tenor
                # designation does not justify selecting one by register.
                declarations=[d for d in score.get('part_declarations',[]) if d['tick']<hi and d['line'] in lines]
                names={d['line']:d['source_token'][3:].strip().casefold() for d in declarations if d['kind']=='part_name' and d['tick']<=lo}
                tenors=[line for line,name in names.items() if name=='tenor']
                tenor=tenors[0] if len(tenors)==1 else None
                h=written_modal_context(lines,row['modal_endpoint_evidence'],cadences,[lo,hi],declared_tenor=tenor,declarations=declarations)
                h['source_part_declarations']=declarations
                h['tenor_selection_basis']='unique_explicit_part_name' if tenor else 'not_established'
                row['historical_modal_evidence']=h
        out.append(row)
    return out
