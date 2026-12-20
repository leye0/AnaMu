"""Conditional blues and jazz turnaround readings of literal harmonic symbols.

Root movement, quality, written measure location and melody evidence are
separate. These operators accept normalized declarations, not MIDI guesses,
and can also evaluate proposed harmonic plans without generating music.
Academic scope: HR-112, HR-211 Q1/Q3, HR-213 Q2, ISKB-211, MUJZ 225/226.
"""
from collections import Counter, defaultdict

TONIC_KINDS = {'major', 'major-sixth', 'major-seventh', 'major-ninth',
               'major-11th', 'major-13th', 'minor', 'minor-sixth',
               'minor-seventh', 'minor-ninth', 'minor-11th', 'minor-13th',
               'major-minor'}


def quality(declaration):
    """Use actual decoded degrees, including degree operations."""
    degrees = {tuple(d['relative_coordinates']) for d in declaration['degrees']}
    if {(2,4),(6,10)} <= degrees:
        return 'dominant_quality'
    if {(2,3),(4,6),(6,10)} <= degrees and (2,4) not in degrees:
        return 'half_diminished_quality'
    if {(2,3),(4,6)} <= degrees and (2,4) not in degrees:
        return 'diminished_quality'
    if (2,3) in degrees and (2,4) not in degrees:
        return 'minor_quality'
    if (2,4) in degrees and (2,3) not in degrees:
        return 'major_quality'
    return 'other_quality'


def normalized_scopes(symbols, end_tick):
    """Unambiguous contiguous symbol spans; competing or unsupported rows break paths."""
    groups = defaultdict(list)
    for s in symbols:
        groups[(s['part'],s['staff'])].append(s)
    for scope, rows in groups.items():
        seq = []
        for s in sorted(rows,key=lambda s:(s['span_ticks'],s['direction_index'])):
            a,b = s['span_ticks']
            d = s['declaration']
            valid = (0 <= a < b <= end_tick and s['simultaneous_declaration_alternatives']==1
                     and d['status']=='interpreted_declared_symbol')
            if not valid:
                if seq: yield scope,seq
                seq=[]
                continue
            if seq and seq[-1]['span_ticks'][1]!=a:
                yield scope,seq
                seq=[]
            seq.append({'span_ticks':[a,b],'root_pc':d['root']['key']%12,
                        'root':d['root'],'bass':d['bass'],'kind':d['kind'],'quality':quality(d),
                        'degree_coordinates':sorted(tuple(x['relative_coordinates']) for x in d['degrees']),
                        'direction_indices':[s['direction_index']]})
        if seq: yield scope,seq


def relative(row,tonic):
    return (row['root_pc']-tonic)%12


def compress(rows):
    """Merge reiterated identical harmonic claims, keeping every source index."""
    out=[]
    for row in rows:
        signature=lambda r:(r['root_pc'],r['root']['diatonic'],r['bass'],r['kind'],r['degree_coordinates'])
        if out and out[-1]['span_ticks'][1]==row['span_ticks'][0] and signature(out[-1])==signature(row):
            out[-1]['span_ticks'][1]=row['span_ticks'][1]
            out[-1]['direction_indices']+=row['direction_indices']
        else:
            out.append(dict(row,span_ticks=list(row['span_ticks']),
                            direction_indices=list(row['direction_indices'])))
    return out


def turnaround_candidates(rows):
    """Local return formulas; a bare ii-V-I is not called a turnaround."""
    rows=compress(rows)
    for i in range(len(rows)-2):
        a,b,c=rows[i:i+3]
        tonic=c['root_pc']
        if c['kind'] not in TONIC_KINDS:
            continue
        if a['quality'] not in ('minor_quality','half_diminished_quality') or b['quality']!='dominant_quality':
            continue
        if relative(a,tonic)!=2 or relative(b,tonic) not in (7,1):
            continue
        base={'target_pc':tonic,'dominant_route':'ordinary' if relative(b,tonic)==7 else 'tritone_substitute',
              'target_quality':c['quality'],'preparation_quality':a['quality'],'function':'candidate_not_certified'}
        yield dict(base,kind='ii_V_arrival',span_ticks=[a['span_ticks'][0],c['span_ticks'][1]],positions=[a,b,c])
        if i<1:continue
        prev=rows[i-1]
        if relative(prev,tonic) not in (9,3) or prev['quality'] not in ('minor_quality','dominant_quality'):
            continue
        if relative(prev,tonic)==3 and prev['quality']!='dominant_quality':continue
        # VI7/vi or tritone substitute bIII7 before ii; require prior I or iii
        # to distinguish a return formula from a generic applied-dominant chain.
        if i<2:continue
        start=rows[i-2]
        if relative(start,tonic)==0 and start['kind'] in TONIC_KINDS:
            label='I_vi_ii_V_I'
        elif relative(start,tonic)==4 and start['quality']=='minor_quality':
            label='iii_vi_ii_V_I'
        else:continue
        yield dict(base,kind='turnaround_candidate',formula=label,
                   submediant_route='tritone_substitute' if relative(prev,tonic)==3 else prev['quality'],
                   span_ticks=[start['span_ticks'][0],c['span_ticks'][1]],
                   positions=[start,prev,a,b,c])


def blues_window(bars,rows):
    """Conservative 12-bar backbone, not a genre detector or exhaustive grid.

    A major/minor tonic candidate must be supported at bars 1, 7 and 11;
    IV at bar 5; V or ii at bar 9. Other chords remain literal.
    """
    if len(bars)!=12:return None
    if any(m['implicit'] for m in bars):return None
    if any(m['signature']!=bars[0]['signature'] for m in bars):return None
    if any(a['span_ticks'][1]!=b['span_ticks'][0] for a,b in zip(bars,bars[1:])):return None
    start,end=bars[0]['span_ticks'][0],bars[-1]['span_ticks'][1]
    if not rows or rows[0]['span_ticks'][0]>start or rows[-1]['span_ticks'][1]<end:return None
    by_bar=[]
    for m in bars:
        x,y=m['span_ticks']
        active=[r for r in rows if r['span_ticks'][0]<y and r['span_ticks'][1]>x]
        if not active:return None
        by_bar.append(active)
    first=by_bar[0][0]
    tonic=first['root_pc']
    def has(index,degree,qualities=None):
        return any(relative(r,tonic)==degree and (qualities is None or r['quality'] in qualities)
                   for r in by_bar[index])
    family={'major_quality','dominant_quality'} if first['quality'] in ('major_quality','dominant_quality') else {'minor_quality'}
    if first['quality'] not in family:return None
    if not all(has(i,0,family) for i in (0,6,10)) or not has(4,5,{'minor_quality','major_quality','dominant_quality'}):return None
    ninth_routes=[]
    if has(8,7,{'dominant_quality'}):ninth_routes.append('V')
    if has(8,2,{'minor_quality','half_diminished_quality'}):ninth_routes.append('ii')
    if has(8,1,{'dominant_quality'}):ninth_routes.append('subV')
    # Minor blues may approach V from bVI; require actual dominant in bar ten.
    if first['quality']=='minor_quality' and has(8,8,{'major_quality','dominant_quality'}) and has(9,7,{'dominant_quality'}):
        ninth_routes.append('bVI_to_V')
    if not ninth_routes:return None
    ninth_route=ninth_routes[0]
    # Require a departure from tonic and evidence of a return; IV in bar 10
    # or V in bar 9/10 is compatible, not mandatory in all blues traditions.
    anchor_support = {'bar_5_begins_on_IV':relative(by_bar[4][0],tonic)==5,
        'bar_7_begins_on_I':relative(by_bar[6][0],tonic)==0,
        'bar_9_begins_on_V_or_ii':relative(by_bar[8][0],tonic) in (7,2),
        'bar_9_begins_on_supported_route':relative(by_bar[8][0],tonic) in ({'V':7,'ii':2,'subV':1,'bVI_to_V':8}[r] for r in ninth_routes),
        'bar_11_begins_on_I':relative(by_bar[10][0],tonic)==0,
        'bar_6_retains_IV':has(5,5),'bar_8_retains_I':has(7,0),
        'bar_12_ends_on_dominant':relative(by_bar[-1][-1],tonic)==7 and
            by_bar[-1][-1]['quality']=='dominant_quality'}
    seventh_contexts=[]
    for i,rr in enumerate(by_bar):
        for r in rr:
            degree=relative(r,tonic)
            if r['quality']=='dominant_quality' and degree in (0,5,7):
                seventh_contexts.append({'bar':i+1,'relative_pc':degree,
                    'contextual_slot':{0:'I7',5:'IV7',7:'V7'}[degree],
                    'direction_indices':r['direction_indices']})
    return {'kind':'twelve_bar_blues_backbone_candidate','tonic_pc':tonic,
            'alignment_support':anchor_support,'dominant_quality_contexts':seventh_contexts,
            'tonic_quality_family':'major_or_dominant' if 'major_quality' in family else 'minor',
            'span_ticks':[start,end],'measure_indices':[m['measure_index'] for m in bars],
            'quick_IV':has(1,5),'ninth_bar_route':ninth_route,'ninth_bar_routes':ninth_routes,'IV_in_bar_ten':has(9,5),
            'V_in_bar_ten':has(9,7,{'dominant_quality'}),
            'bars':[{'measure_index':m['measure_index'],'measure_label':m['measure_label'],
                     'span_ticks':m['span_ticks'],
                     'chords':[dict(r,relative_pc=relative(r,tonic)) for r in rr]}
                    for m,rr in zip(bars,by_bar)],
            'form_and_genre':'not_established'}


def eight_bar_blues_window(bars,rows):
    """Declared eight-bar backbone, distinct from the twelve-bar contract.

    Requires a major/minor tonic family at bar 1, a IV-family entry at bar 3
    or 5, an I-family return at bar 5 or 6, a supported dominant route at
    bar 7 (V, ii, subV, or minor-family bVI with V ending bar 8) and a
    dominant-quality ending in bar 8. V in bar 2 and other placements are
    recorded, not required. The early IV entry follows documented eight-bar
    descriptions; this remains a bounded AnaMu formalization, not a genre
    verdict. Sixteen, nine and other lengths are out of contract here.
    """
    if len(bars)!=8:return None
    if any(m['implicit'] for m in bars):return None
    if any(m['signature']!=bars[0]['signature'] for m in bars):return None
    if any(a['span_ticks'][1]!=b['span_ticks'][0] for a,b in zip(bars,bars[1:])):return None
    start,end=bars[0]['span_ticks'][0],bars[-1]['span_ticks'][1]
    if not rows or rows[0]['span_ticks'][0]>start or rows[-1]['span_ticks'][1]<end:return None
    by_bar=[]
    for m in bars:
        x,y=m['span_ticks']
        active=[r for r in rows if r['span_ticks'][0]<y and r['span_ticks'][1]>x]
        if not active:return None
        by_bar.append(active)
    first=by_bar[0][0]
    tonic=first['root_pc']
    def has(index,degree,qualities=None):
        return any(relative(r,tonic)==degree and (qualities is None or r['quality'] in qualities)
                   for r in by_bar[index])
    if first['quality'] in ('major_quality','dominant_quality'):
        family={'major_quality','dominant_quality'}
    elif first['quality']=='minor_quality':
        family={'minor_quality'}
    else:return None
    if not has(0,0,family):return None
    fourth_qualities={'minor_quality','major_quality','dominant_quality'}
    fourth_entry_bars=[i+1 for i in (2,4) if has(i,5,fourth_qualities)]
    if not fourth_entry_bars:return None
    return_bars=[i+1 for i in (4,5) if has(i,0,family)]
    if not return_bars:return None
    routes=[]
    if has(6,7,{'dominant_quality'}):routes.append('V')
    if has(6,2,{'minor_quality','half_diminished_quality'}):routes.append('ii')
    if has(6,1,{'dominant_quality'}):routes.append('subV')
    # Minor blues may approach the ending dominant from bVI at bar 7; require
    # the actual dominant-quality ending in bar 8.
    if first['quality']=='minor_quality' and has(6,8,{'major_quality','dominant_quality'}) and has(7,7,{'dominant_quality'}):
        routes.append('bVI_to_V')
    if not routes:return None
    last=by_bar[-1][-1]
    ending_route={7:'V',1:'subV'}.get(relative(last,tonic))
    if ending_route is None or last['quality']!='dominant_quality':return None
    anchor_support = {'bar_1_begins_on_I':relative(by_bar[0][0],tonic)==0,
        'bar_3_begins_on_IV':relative(by_bar[2][0],tonic)==5,
        'bar_5_begins_on_IV':relative(by_bar[4][0],tonic)==5,
        'bar_5_begins_on_I':relative(by_bar[4][0],tonic)==0,
        'bar_7_begins_on_supported_route':relative(by_bar[6][0],tonic) in ({'V':7,'ii':2,'subV':1,'bVI_to_V':8}[r] for r in routes),
        'bar_8_ends_on_dominant':relative(last,tonic) in (7,1) and last['quality']=='dominant_quality'}
    seventh_contexts=[]
    for i,rr in enumerate(by_bar):
        for r in rr:
            degree=relative(r,tonic)
            if r['quality']=='dominant_quality' and degree in (0,5,7):
                seventh_contexts.append({'bar':i+1,'relative_pc':degree,
                    'contextual_slot':{0:'I7',5:'IV7',7:'V7'}[degree],
                    'direction_indices':r['direction_indices']})
    return {'kind':'eight_bar_blues_backbone_candidate','tonic_pc':tonic,
            'alignment_support':anchor_support,'dominant_quality_contexts':seventh_contexts,
            'tonic_quality_family':'major_or_dominant' if 'major_quality' in family else 'minor',
            'span_ticks':[start,end],'measure_indices':[m['measure_index'] for m in bars],
            'IV_entry_bars':fourth_entry_bars,'I_return_bars':return_bars,
            'V_in_bar_two':has(1,7,{'dominant_quality'}),
            'dominant_bar_route':routes[0],'dominant_bar_routes':routes,
            'ending_dominant_route':ending_route,
            'bars':[{'measure_index':m['measure_index'],'measure_label':m['measure_label'],
                     'span_ticks':m['span_ticks'],
                     'chords':[dict(r,relative_pc=relative(r,tonic)) for r in rr]}
                    for m,rr in zip(bars,by_bar)],
            'form_and_genre':'not_established'}


def cyclic_return_candidates(rows):
    """Compare a written ending to the actual first chord, conditionally on repeat.

    No repeat or additional sounding event is asserted. The projected endpoint
    is only used to evaluate the same local relation as an internal turnaround.
    """
    if not rows:return
    start=rows[0]
    end=rows[-1]['span_ticks'][1]
    if rows[-1]['root_pc']==start['root_pc'] and rows[-1]['quality']==start['quality']:
        return
    endpoint=dict(start,span_ticks=[end,end],direction_indices=list(start['direction_indices']))
    for r in turnaround_candidates(rows+[endpoint]):
        if r['positions'][-1]['span_ticks']!=[end,end]:continue
        # The final position refers to an actual earlier declaration, not a
        # declaration at the projected end.
        positions=r['positions'][:-1]
        yield dict(r,kind='cyclic_'+r['kind'],positions=positions,
                   conditional_repeat_target=start,span_ticks=[positions[0]['span_ticks'][0],end],
                   repeat_performed='not_established')


def cyclic_terminal_tail_candidates(rows):
    """Short written tails after a local tonic, conditional on the first chord.

    A final dominant alone or a ii–V may serve as a turnaround. Require
    a witnessed tonic before the tail; do not treat every last V as one.
    """
    seq=compress(rows)
    if len(seq)<2:return
    target=seq[0]
    if target['kind'] not in TONIC_KINDS:return
    tonic=target['root_pc']
    family=target['quality']
    final=seq[-1]
    if final['quality']!='dominant_quality' or relative(final,tonic) not in (7,1):return
    route='ordinary' if relative(final,tonic)==7 else 'tritone_substitute'
    for size in (1,2,3):
        if len(seq)<=size:continue
        start=seq[-size-1]
        tail=seq[-size:]
        if start['root_pc']!=tonic or start['quality']!=family:continue
        if size>=2 and (relative(tail[-2],tonic)!=2 or tail[-2]['quality'] not in
                        ('minor_quality','half_diminished_quality')):continue
        if size==3 and not ((relative(tail[0],tonic)==9 and tail[0]['quality'] in
                            ('minor_quality','dominant_quality')) or
                           (relative(tail[0],tonic)==3 and tail[0]['quality']=='dominant_quality')):continue
        yield {'kind':'cyclic_terminal_tail_candidate','target_pc':tonic,
               'target_quality':family,'dominant_route':route,
               'tail_length':size,'positions':[start]+tail,
               'span_ticks':[start['span_ticks'][0],final['span_ticks'][1]],
               'conditional_repeat_target':target,'repeat_performed':'not_established',
               'function':'candidate_not_certified'}


def dominant_destination_route(a,b):
    """Shared root/quality relation; no asserted resolution of actual voices."""
    if a['quality']!='dominant_quality':return None
    return {5:'ordinary',11:'tritone_substitute'}.get((b['root_pc']-a['root_pc'])%12)


def dominant_chain_candidates(rows):
    """Actual adjacent dominant destinations, retaining ordinary/subV alternatives."""
    rows=compress(rows)
    for i in range(len(rows)-1):
        a,b=rows[i:i+2]
        route=dominant_destination_route(a,b)
        if not route:continue
        yield {'kind':'declared_dominant_destination','target_pc':b['root_pc'],
               'target_quality':b['quality'],'dominant_route':route,
               'span_ticks':[a['span_ticks'][0],b['span_ticks'][1]],
               'positions':[a,b],'guide_pc_classes':sorted((a['root_pc']+x)%12 for x in (4,10)),
               'function':'candidate_not_certified'}
        if i==0:continue
        p=rows[i-1]
        preceding_route=dominant_destination_route(p,a)
        if not preceding_route:continue
        yield {'kind':'declared_dominant_chain','target_pc':b['root_pc'],
               'target_quality':b['quality'],'dominant_route':route,
               'preceding_route':preceding_route,
               'span_ticks':[p['span_ticks'][0],b['span_ticks'][1]],
               'positions':[p,a,b],'function':'candidate_not_certified'}


def compare_blues_windows(a,b):
    """Compare homologous written bars, not an asserted common composition."""
    changed=[]
    for i,(x,y) in enumerate(zip(a['bars'],b['bars'])):
        def profile(bar):
            start,end=bar['span_ticks']
            return [{'relative_pc':r['relative_pc'],'quality':r['quality'],
                     'degrees':r['degree_coordinates'],
                     'relative_span':[(max(start,r['span_ticks'][0])-start)/(end-start),
                                      (min(end,r['span_ticks'][1])-start)/(end-start)],
                     'direction_indices':r['direction_indices']} for r in bar['chords']]
        left,right=profile(x),profile(y)
        signature=lambda rr:[(r['relative_pc'],r['quality'],r['degrees'],r['relative_span']) for r in rr]
        if signature(left)!=signature(right):
            changed.append({'bar':i+1,'first':left,'second':right})
    return {'kind':'blues_grid_variant_comparison','target_pc':b['tonic_pc'],
            'span_ticks':[a['span_ticks'][0],b['span_ticks'][1]],
            'first_measure_indices':a['measure_indices'],'second_measure_indices':b['measure_indices'],
            'tonic_displacement_pc':(b['tonic_pc']-a['tonic_pc'])%12,
            'changed_bars':changed,'unchanged_bar_count':12-len(changed),
            'same_compositional_intent':'not_established'}


def jazz_idiom_context(score,symbols,source='declared_written_harmony'):
    result=[]
    lookup={s['direction_index']:s for s in symbols}
    measures=score['measures']
    for (part,staff),rows in normalized_scopes(symbols,score['end_tick']):
        scope={'part':part,'staff':staff,'source':source}
        result.extend(dict(r,**scope) for r in turnaround_candidates(rows))
        result.extend(dict(r,**scope) for r in dominant_chain_candidates(rows))
        if rows[0]['span_ticks'][0]==0 and rows[-1]['span_ticks'][1]==score['end_tick']:
            result.extend(dict(r,**scope) for r in cyclic_return_candidates(rows))
            result.extend(dict(r,**scope) for r in cyclic_terminal_tail_candidates(rows))
        # Candidate windows may overlap; do not pick a chorus boundary by fiat.
        # The eight-bar contract is declared separately and never rewrites a
        # twelve-bar candidate; both competences keep their own spans.
        relevant=[m for m in measures if rows[0]['span_ticks'][0]<=m['span_ticks'][0]
                  and m['span_ticks'][1]<=rows[-1]['span_ticks'][1]]
        windows=[]
        for i in range(len(relevant)-11):
            b=blues_window(relevant[i:i+12],rows)
            if b:windows.append(b)
        for i in range(len(relevant)-7):
            b=eight_bar_blues_window(relevant[i:i+8],rows)
            if b:windows.append(b)
        for b in windows:
            # Note classes b3/b5/b7 relative to the candidate tonic are
            # observed separately from chord membership or blue-note intonation.
            t,u=b['span_ticks']; seen={}
            for row in rows:
                if row['span_ticks'][0]>=u or row['span_ticks'][1]<=t:continue
                for j in row['direction_indices']:
                    for f in lookup[j]['frame_comparisons']:
                        if f['span_ticks'][0]>=u or f['span_ticks'][1]<=t:continue
                        for n in f['notes']:
                            pc=(n['written_pitch']['key']-b['tonic_pc'])%12
                            if pc in (3,6,10):
                                key=(n['note_id'],j)
                                seen[key]={'note_id':n['note_id'],'direction_index':j,
                                    'relative_pc':pc,'written_pitch':n['written_pitch'],
                                    'symbol_membership':n['status'],'span_ticks':f['span_ticks']}
            result.append(dict(b,**scope,chromatic_blue_degree_observations=list(seen.values()),
                               blue_note_expression='not_established'))
    # A 12-measure recurring grid is stronger evidence than an isolated
    # sliding match. Preserve overlaps and all phase alternatives.
    blues=[r for r in result if r['kind']=='twelve_bar_blues_backbone_candidate']
    for r in blues:
        peers=[q for q in blues if q is not r and q['part']==r['part']
               and q['staff']==r['staff'] and q['tonic_pc']==r['tonic_pc']]
        start=r['measure_indices'][0]
        r['adjacent_twelve_measure_candidates']=[q['measure_indices'][0] for q in peers
                                                  if abs(q['measure_indices'][0]-start)==12]
        r['overlapping_candidate_starts']=[q['measure_indices'][0] for q in peers
            if max(q['span_ticks'][0],r['span_ticks'][0])<min(q['span_ticks'][1],r['span_ticks'][1])]
    # Same phase discipline for the eight-bar contract: adjacency at exactly
    # eight measures is recorded, overlaps stay visible, and no span is
    # elected as the chorus boundary.
    eight=[r for r in result if r['kind']=='eight_bar_blues_backbone_candidate']
    for r in eight:
        peers=[q for q in eight if q is not r and q['part']==r['part']
               and q['staff']==r['staff'] and q['tonic_pc']==r['tonic_pc']]
        start=r['measure_indices'][0]
        r['adjacent_eight_measure_candidates']=[q['measure_indices'][0] for q in peers
                                                 if abs(q['measure_indices'][0]-start)==8]
        r['overlapping_candidate_starts']=[q['measure_indices'][0] for q in peers
            if max(q['span_ticks'][0],r['span_ticks'][0])<min(q['span_ticks'][1],r['span_ticks'][1])]
    for a in blues:
        for b in blues:
            if a['part']==b['part'] and a['staff']==b['staff'] and a['span_ticks'][1]==b['span_ticks'][0]:
                result.append(dict(compare_blues_windows(a,b),part=a['part'],staff=a['staff'],
                                   source=source))
    return result


def summarize_jazz_idioms(rows):
    def short(r):
        if r['kind']=='twelve_bar_blues_backbone_candidate':
            return {k:r[k] for k in ('kind','tonic_pc','span_ticks','measure_indices','quick_IV',
                      'ninth_bar_route','ninth_bar_routes','tonic_quality_family','IV_in_bar_ten','V_in_bar_ten','alignment_support',
                      'adjacent_twelve_measure_candidates','overlapping_candidate_starts')} | {
                      'dominant_quality_slots':dict(Counter(x['contextual_slot'] for x in r['dominant_quality_contexts'])),
                      'bar_roots':[[c['relative_pc'] for c in b['chords']] for b in r['bars']],
                      'bar_kinds':[[c['kind'] for c in b['chords']] for b in r['bars']],
                      'blue_degree_counts':dict(Counter(n['relative_pc'] for n in r['chromatic_blue_degree_observations']))}
        if r['kind']=='eight_bar_blues_backbone_candidate':
            return {k:r[k] for k in ('kind','tonic_pc','span_ticks','measure_indices','IV_entry_bars',
                      'I_return_bars','V_in_bar_two','dominant_bar_route','dominant_bar_routes',
                      'ending_dominant_route','tonic_quality_family','alignment_support',
                      'adjacent_eight_measure_candidates','overlapping_candidate_starts')} | {
                      'dominant_quality_slots':dict(Counter(x['contextual_slot'] for x in r['dominant_quality_contexts'])),
                      'bar_roots':[[c['relative_pc'] for c in b['chords']] for b in r['bars']],
                      'bar_kinds':[[c['kind'] for c in b['chords']] for b in r['bars']],
                      'blue_degree_counts':dict(Counter(n['relative_pc'] for n in r.get('chromatic_blue_degree_observations',[])))}
        if r['kind']=='blues_grid_variant_comparison':
            return {k:r[k] for k in ('kind','target_pc','span_ticks','first_measure_indices',
                    'second_measure_indices','unchanged_bar_count','changed_bars')}
        return {k:r[k] for k in ('kind','target_pc','dominant_route','span_ticks')} | {
            'roots':[p['root_pc'] for p in r['positions']],
            'qualities':[p['quality'] for p in r['positions']],
            'formula':r.get('formula'),'submediant_route':r.get('submediant_route'),
            'preceding_route':r.get('preceding_route'),'preparation_quality':r.get('preparation_quality'),
            'repeat_target_pc':(r.get('conditional_repeat_target') or {}).get('root_pc'),'tail_length':r.get('tail_length')}
    return {'kind_counts':dict(Counter(r['kind'] for r in rows)),
            'examples':[short(r) for kind in ('twelve_bar_blues_backbone_candidate','eight_bar_blues_backbone_candidate','blues_grid_variant_comparison','turnaround_candidate','ii_V_arrival','declared_dominant_chain','declared_dominant_destination','cyclic_turnaround_candidate','cyclic_ii_V_arrival','cyclic_terminal_tail_candidate')
                        for r in [x for x in rows if x['kind']==kind][:5]]}
