"""Internal written canon windows, realized proportions and source declarations.

A geometric recurrence is not a historical attribution. Rscale display
instructions are retained, never applied a second time to realized durations.
"""
from collections import Counter, defaultdict
from fractions import Fraction
from itertools import combinations
import re
from .melodic_relations import cross_line_transformations, key_interval_overlap


def mensuration_declaration(token):
    """Read conventional sign components without deriving an absolute duration."""
    if token.startswith('*rscale:'):
        try:
            factor=Fraction(token.split(':',1)[1])
            return {'kind':'editorial_rscale','display_factor':[factor.numerator,factor.denominator],
                    'status':'encoded_positive_factor' if factor>0 else 'unsupported',
                    'realized_ticks_rescaled':False}
        except (ValueError,ZeroDivisionError):
            return {'kind':'editorial_rscale','status':'unsupported','realized_ticks_rescaled':False}
    if token.startswith('*met(') and token.endswith(')'):
        sign=token[5:-1]
        parsed=re.fullmatch(r'([CO])([.|]{0,2})([1-9][0-9]*)?',sign)
        if parsed and len(set(parsed[2]))==len(parsed[2]):
            return {'kind':'mensuration_sign','status':'conventional_components',
                    'tempus_candidate':'perfect' if sign[0]=='O' else 'imperfect',
                    'prolatio_candidate':'major' if '.' in sign else 'minor',
                    'cut_mark':'|' in parsed[2],'numeric_qualifier':int(parsed[3]) if parsed[3] else None,
                    'absolute_proportion':'not_established',
                    'realized_ticks_rescaled':False}
        if sign.isdigit() and int(sign)>0:
            return {'kind':'numeric_mensuration_sign','status':'encoded_number',
                    'number':int(sign),'absolute_proportion':'not_established','realized_ticks_rescaled':False}
        return {'kind':'mensuration_sign','status':'unsupported','absolute_proportion':'not_established',
                'realized_ticks_rescaled':False}
    return {'kind':'source_annotation','status':'documentary_only','realized_ticks_rescaled':False}


def _section_declarations(declarations,lo,hi):
    rows=[]
    by_line_kind=defaultdict(list)
    for d in declarations:
        if d['kind'] in ('mensuration_sign','editorial_rscale','canon_annotation'):
            by_line_kind[d['line'],d['kind']].append(d)
    for (_,kind),ds in sorted(by_line_kind.items()):
        # A textual annotation does not continue as a state beyond its date.
        earlier=[d for d in ds if d['tick']<lo]
        if earlier and kind!='canon_annotation' and not any(d['tick']==lo for d in ds):
            d=max(earlier,key=lambda d:(d['tick'],d['source_row']))
            rows.append(dict(d,relation_to_section='active_at_opening',reading=mensuration_declaration(d['source_token'])))
        for d in ds:
            if lo<=d['tick']<hi:
                rows.append(dict(d,relation_to_section='declared_inside',reading=mensuration_declaration(d['source_token'])))
    return sorted(rows,key=lambda d:(d['tick'],d['source_row'],d['line']))


def _pair_index(episodes):
    index=defaultdict(list)
    for i,e in enumerate(episodes):
        for phase in e['dissonant_phases']:
            index[frozenset(phase['note_ids'])].append((i,phase['span_ticks']))
    return index


def _vertical(a,b,index):
    """Observe actual simultaneous ranks; corresponding ranks need not be coactive."""
    i=j=0; overlaps=[]; dissonances=set()
    while i<len(a) and j<len(b):
        x,y=a[i],b[j]
        lo=max(x['onset_tick'],y['onset_tick']); hi=min(x['release_tick'],y['release_tick'])
        if lo<hi:
            pair=frozenset((x['id'],y['id']))
            hits=sorted({k for k,(start,end) in index.get(pair,[]) if start<hi and lo<end})
            dissonances.update(hits)
            overlaps.append({'ranks':[i,j],'note_ids':[x['id'],y['id']],'span_ticks':[lo,hi],
                             'signed_semitones':y['midi_key']-x['midi_key'],
                             'dissonance_episode_indices':hits})
        if x['release_tick']<=y['release_tick']:i+=1
        else:j+=1
    return {'coactive_ticks':sum(v['span_ticks'][1]-v['span_ticks'][0] for v in overlaps),
            'same_rank_coactive_ticks':sum(v['span_ticks'][1]-v['span_ticks'][0] for v in overlaps if v['ranks'][0]==v['ranks'][1]),
            'encounter_count':len(overlaps),'dissonance_episode_indices':sorted(dissonances),
            'encounters':overlaps}


def prefix_vertical_evidence(relations,lines,episodes):
    lookup={n['id']:n for ns in lines.values() for n in ns}
    index=_pair_index(episodes)
    for r in relations:
        a,b=([lookup[uid] for uid in ids] for ids in r['matched_note_ids'])
        r['vertical_evidence']=_vertical(a,b,index)


def internal_canon_windows(lines,episodes,minimum=8,pair_budget=2000000,result_budget=4000):
    """Maximal exact chromatic or written-affine windows including internal starts.

    Written-affine geometry permits chromatic variations without claiming an
    ornament or omitted-rest alignment. Equal-rate and differing-rate cases
    are separate. Only coactive windows are retained as canon candidates;
    successive similarities are counted separately, not promoted to canon.
    """
    if minimum<3:raise ValueError('at least three attacks required')
    budget=sum(max(0,len(a)-minimum+1)*max(0,len(b)-minimum+1)
               for a,b in combinations(lines.values(),2))*2
    if budget>pair_budget:
        return {'status':'blocked_pair_budget','pair_upper_bound':budget,'windows':[]}
    lookup={n['id']:n for ns in lines.values() for n in ns}
    first={line:ns[0]['id'] for line,ns in lines.items() if ns}
    index=_pair_index(episodes); windows=[]; successive=Counter()
    for axis in ('midi_key','diatonic_index'):
        if any(n.get(axis) is None for ns in lines.values() for n in ns):
            continue
        mapped={line:[dict(n,midi_key=n[axis]) for n in ns] for line,ns in lines.items()}
        for r in cross_line_transformations(mapped,min_attacks=minimum):
            a,b=([lookup[u] for u in r[side]['note_ids']] for side in ('source','response'))
            if not key_interval_overlap(a,b):
                successive[axis]+=1;continue
            if len(windows)>=result_budget:
                return {'status':'blocked_result_budget','pair_upper_bound':budget,'windows':[]}
            sign=r['pitch_affine_sign']
            shifts=[y['midi_key']-sign*x['midi_key'] for x,y in zip(a,b)]
            offsets=[y['diatonic_index']-sign*x['diatonic_index'] for x,y in zip(a,b)] if all(n.get('diatonic_index') is not None for n in a+b) else None
            left,right=r['source']['line'],r['response']['line']
            windows.append({'axis':axis,'lines':[left,right],
                'pitch_sign':sign,'pitch_transform':r['pitch_transform'],
                'axis_offset':r['pitch_affine_offset'],'matched_ranks':r['matched_attacks'],
                'duration_scale':r['time_scale'],'delay_ticks':r['delay_ticks'],
                'initial_chromatic_interval':b[0]['midi_key']-a[0]['midi_key'],
                'initial_written_interval':b[0]['diatonic_index']-a[0]['diatonic_index'] if offsets is not None else None,
                'internal_start_flags':[a[0]['id']!=first[left],b[0]['id']!=first[right]],
                'temporal_class':'simultaneous_equal_rate' if r['delay_ticks']==0 and r['time_scale']==[1,1] else 'proportional_coactive' if r['time_scale']!=[1,1] else 'delayed_coactive',
                'matched_spans_ticks':[r['source']['span_ticks'],r['response']['span_ticks']],
                'matched_note_ids':[r['source']['note_ids'],r['response']['note_ids']],
                'chromatic_affine_offsets':shifts,'written_affine_offsets':offsets,
                'chromatic_affine_constant':len(set(shifts))==1,
                'duration_matches_by_attack':r['duration_matches_by_attack'],
                'vertical_evidence':_vertical(a,b,index)})
    return {'status':'observed','pair_upper_bound':budget,'minimum_attacks':minimum,
            'successive_noncoactive_by_axis':dict(successive),'windows':windows,
            'limits':['bounded exact windows, not unique canon extents',
                      'written-affine chromatic variants, not omitted-rest or arbitrary rhythmic rewrite',
                      'coactivity and dissonances are actual written encounters, not stylistic verdicts']}



def omitted_rest_windows(lines,episodes,minimum=8,pair_budget=2000000,result_budget=4000):
    """Compare realized rank/gate proportions after explicit gap removal.

    The source must contain at least one positive inter-note rest and the
    response must have none inside the matching span. A match is an exact
    compressed-clock relation, not a reconstruction of an unencoded cantus.
    Actual dates and encounters always use original events.
    """
    budget=sum(max(0,len(a)-minimum+1)*max(0,len(b)-minimum+1)
               for a,b in combinations(lines.values(),2))*2
    if budget>pair_budget:
        return {'status':'blocked_pair_budget','pair_upper_bound':budget,'windows':[]}
    lookup={n['id']:n for ns in lines.values() for n in ns}
    index=_pair_index(episodes);out=[];seen=set()
    for axis in ('midi_key','diatonic_index'):
        if any(n.get(axis) is None for ns in lines.values() for n in ns):
            continue
        mapped={}
        for line,ns in lines.items():
            clock=0; mapped[line]=[]
            for n in ns:
                duration=n['release_tick']-n['onset_tick']
                mapped[line].append(dict(n,midi_key=n[axis],onset_tick=clock,release_tick=clock+duration))
                clock+=duration
        for r in cross_line_transformations(mapped,min_attacks=minimum,split_extended_silences=False):
            x,y=([lookup[u] for u in r[side]['note_ids']] for side in ('source','response'))
            for reverse in (False,True):
                a,b=(y,x) if reverse else (x,y)
                la,lb=(r['response']['line'],r['source']['line']) if reverse else (r['source']['line'],r['response']['line'])
                gaps_a=[v['onset_tick']-u['release_tick'] for u,v in zip(a,a[1:])]
                gaps_b=[v['onset_tick']-u['release_tick'] for u,v in zip(b,b[1:])]
                if not any(g>0 for g in gaps_a) or any(g<0 for g in gaps_a) or any(g!=0 for g in gaps_b):
                    continue
                scale=Fraction(*r['time_scale'])
                if reverse: scale=1/scale
                gates=[(v['release_tick']-v['onset_tick'])==scale*(u['release_tick']-u['onset_tick']) for u,v in zip(a,b)]
                if not all(gates[:-1]):
                    continue
                key=(axis,tuple(n['id'] for n in a),tuple(n['id'] for n in b))
                if key in seen:continue
                seen.add(key)
                if len(out)>=result_budget:
                    return {'status':'blocked_result_budget','pair_upper_bound':budget,'windows':[]}
                vertical=_vertical(a,b,index)
                out.append({'axis':axis,'lines':[la,lb],'matched_ranks':len(a),
                    'pitch_sign':r['pitch_affine_sign'],'duration_scale':[scale.numerator,scale.denominator],
                    'matched_note_ids':[list(key[1]),list(key[2])],
                    'matched_spans_ticks':[[ns[0]['onset_tick'],ns[-1]['release_tick']] for ns in (a,b)],
                    'removed_gap_witnesses':[{'after_note_id':a[i]['id'],'before_note_id':a[i+1]['id'],
                                              'gap_ticks':g} for i,g in enumerate(gaps_a) if g>0],
                    'duration_matches_by_attack':gates,'vertical_evidence':vertical,
                    'interpretation':'conditional_omitted_rest_alignment'})
    return {'status':'observed','pair_upper_bound':budget,'windows':out,
            'limits':['positive gaps in source, no gaps in response; proportional compressed attack clock',
                      'not a reconstruction of an absent voice or a historical mensuration instruction']}

def canon_section_context(lines,relations,episodes,declarations,span):
    prefix_vertical_evidence(relations,lines,episodes)
    return {'declarations':_section_declarations(declarations,*span),
            'internal_relations':internal_canon_windows(lines,episodes),
            'omitted_rest_relations':omitted_rest_windows(lines,episodes),
            'historical_mensuration_verdict':'not_established',
            'declaration_policy':'encoded mensuration/display signs and annotations, not automatic historical tempo conversion'}
