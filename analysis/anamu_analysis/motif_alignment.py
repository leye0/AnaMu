"""Bounded, order-preserving pitch correspondences with explicit unmatched material.

Pitch agreement, metric agreement and gate duration are different evidence.
The best pitch correspondence is not a claim about a composer's editing process.
"""
from bisect import bisect_right
from fractions import Fraction
from itertools import combinations


def _optimal_pairs(a, b, cap):
    """All maximum-cardinality ordered exact matches, or explicit overflow."""
    n, m = len(a), len(b)
    table = [[0]*(m+1) for _ in range(n+1)]
    for i in range(n-1, -1, -1):
        for j in range(m-1, -1, -1):
            table[i][j] = max(table[i+1][j], table[i][j+1],
                              1+table[i+1][j+1] if a[i]==b[j] else 0)
    paths = []
    def visit(i, j, path):
        left = table[i][j]
        if not left:
            paths.append(path)
            return len(paths)<=cap
        for x in range(i,n):
            for y in range(j,m):
                if a[x]==b[y] and 1+table[x+1][y+1]==left:
                    if not visit(x+1,y+1,path+[(x,y)]):
                        return False
        return True
    return table[0][0], paths if visit(0,0,[]) else None


def _describe(a,b,path,origin_a,origin_b,sign,offset):
    def fraction(x):
        return [x.numerator,x.denominator]
    def notes(seq, start, end):
        return [{'id':n['id'],'key':n['midi_key'],'tick':n['onset_tick']} for n in seq[start:end]]
    pairs=[]; gaps=[]
    previous=(-1,-1)
    for i,j in path+[(len(a),len(b))]:
        x,y=previous
        if i>x+1 or j>y+1:
            where='leading' if x<0 else 'trailing' if i==len(a) else 'internal'
            left,right=notes(a,x+1,i),notes(b,y+1,j)
            kind='response_addition' if not left else 'response_omission' if not right else 'different_material'
            gaps.append({'position':where,'kind':kind,'reference':left,'response':right,
                         'possible_substitution':bool(left and right and len(left)==len(right))})
        previous=(i,j)
    for i,j in path:
        x,y=a[i],b[j]
        pairs.append({'reference_id':x['id'],'response_id':y['id'],
                      'reference_key':x['midi_key'],'response_key':y['midi_key'],
                      'relative_ticks':[x['onset_tick']-origin_a,y['onset_tick']-origin_b],
                      'gate_ticks':[x['key_duration_ticks'],y['key_duration_ticks']]})
    dates=[p['relative_ticks'] for p in pairs]
    ratios=[Fraction(y[1]-x[1],y[0]-x[0]) for x,y in zip(dates,dates[1:])]
    return {'pitch_sign':sign,'pitch_offset':offset,'pairs':pairs,'gaps':gaps,
            'same_metric_position_count':sum(x==y for x,y in dates),
            'gap_ratios':[fraction(r) for r in ratios],
            'uniform_time_scale':fraction(ratios[0]) if len(set(ratios))==1 else None}


def compare_internal_variants(a,b,origin_a,origin_b,min_matches=3,max_notes=16,max_alternatives=64):
    """Retain every maximal pitch mapping across translations/inversions.

    At least half of *each* selected sequence and three nonconstant attacks
    must match. Only pairs with an internal gap in at least one maximal
    alignment are emitted; leading/trailing-only rivals are kept. Bounds
    are search policies, not thresholds of perceived thematic identity.
    """
    if min(len(a),len(b))<min_matches:
        return None
    if max(len(a),len(b))>max_notes:
        return {'status':'blocked_note_budget','note_counts':[len(a),len(b)]}
    if any(y['onset_tick']<=x['onset_tick'] for seq in (a,b) for x,y in zip(seq,seq[1:])):
        return None
    if min(len({n['midi_key'] for n in seq}) for seq in (a,b))<2:
        return None
    required=max(min_matches,(max(len(a),len(b))+1)//2)
    keys_a=[n['midi_key'] for n in a];keys_b=[n['midi_key'] for n in b]
    best=required-1; hypotheses=[]; overflow=False
    for sign in (1,-1):
        for offset in sorted({y-sign*x for x in keys_a for y in keys_b}):
            transformed=[sign*x+offset for x in keys_a]
            score,paths=_optimal_pairs(transformed,keys_b,max_alternatives)
            if score<required or score<best:
                continue
            if score>best:
                best=score; hypotheses=[]; overflow=False
            if paths is None:
                overflow=True
                continue
            for path in paths:
                if len({keys_a[i] for i,j in path})>=2:
                    hypotheses.append(_describe(a,b,path,origin_a,origin_b,sign,offset))
                    if len(hypotheses)>max_alternatives:
                        overflow=True; hypotheses=hypotheses[:max_alternatives]
    if overflow:
        return {'status':'blocked_alternative_budget','max_alternatives':max_alternatives,'matched_attacks':best}
    if not any(g['position']=='internal' for h in hypotheses for g in h['gaps']):
        return None
    metric=max(h['same_metric_position_count'] for h in hypotheses)
    return {'status':'candidate','matched_attacks':best,'note_counts':[len(a),len(b)],
            'alternative_count':len(hypotheses),'best_metric_support':metric,
            'metric_supported_alternative_indices':[i for i,h in enumerate(hypotheses) if h['same_metric_position_count']==metric],
            'uniform_time_alternative_indices':[i for i,h in enumerate(hypotheses) if h['uniform_time_scale'] is not None],
            'alternatives':hypotheses}


def alignment_observations(formal_rows,lines,max_spans=128,max_distance=8):
    """Compare bounded nearby complete measures of each monophonic partition."""
    for row in formal_rows:
        layer=row['source_partition'];line=f"track:{layer['track']}:channel:{layer['channel']}"
        if line not in lines:
            continue
        spans=row['spans']
        if len(spans)>max_spans:
            yield {'status':'blocked_span_budget','source_partition':layer,'span_ticks':row['span_ticks'],'span_count':len(spans)}
            continue
        notes={n['id']:n for n in lines[line]}
        cells=[[notes[uid] for uid in s['note_ids']] for s in spans]
        for i,j in combinations(range(len(cells)),2):
            if j-i>max_distance:
                continue
            a,b=spans[i]['span_ticks'],spans[j]['span_ticks']
            relation=compare_internal_variants(cells[i],cells[j],a[0],b[0])
            if relation:
                yield dict(relation,source_partition=layer,span_ticks=[a[0],b[1]],
                           reference_span_ticks=a,response_span_ticks=b)


def attach_context(relation,frames,notes,starts):
    """Compare the actual other active source layers at corresponding attacks.

    Frames are the shared key-down evidence. Empty background and missing
    frames stay distinct. Intervals are signed from motif to background,
    not harmonic functions or predictions of listening experience.
    """
    if relation['status']!='candidate':
        return
    layer=relation['source_partition']
    target=(layer['track'],layer['channel'])
    def background(uid):
        note=notes[uid]; tick=note['onset_tick']
        index=bisect_right(starts,tick)-1
        if index<0 or tick>=frames[index]['span'][1] or uid not in frames[index]['ids']:
            return None
        others=[notes[k] for k in frames[index]['ids']
                if (notes[k]['track'],notes[k]['channel'])!=target]
        keys=sorted(n['midi_key'] for n in others)
        return {'tick':tick,'note_ids':[n['id'] for n in others],
                'keys':keys,'lowest_key':min(keys) if keys else None,
                'intervals_from_motif':[k-note['midi_key'] for k in keys]}
    for h in relation['alternatives']:
        contexts=[]
        for pair in h['pairs']:
            a,b=[background(pair[k]) for k in ('reference_id','response_id')]
            comparable=a is not None and b is not None
            contexts.append({'reference':a,'response':b,
                'literal_background_equal':a['keys']==b['keys'] if comparable else None,
                'relative_background_equal':a['intervals_from_motif']==b['intervals_from_motif'] if comparable else None})
        h['matched_attack_contexts']=contexts
