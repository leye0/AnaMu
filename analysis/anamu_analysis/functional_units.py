"""Bounded functional paths inspired by Beaudet's harmonic structural units.

Not a full USH segmentation: observations are coattack anchors, not phrases.
The cycle and intervention relations can also evaluate a proposed realization.

``boundary_relations`` confront two candidate units from the same sweep by
anchor-index geometry only (shared anchor, nesting, overlap, gap, boundary
candidate disagreement, nested arrival matched against the other unit's
terminal arrival). All concurrent readings are preserved; neither a phrase
boundary nor a global segmentation is established.
"""
from .tonal_relations import dominant_roots, collection
from .tonal_context import diatonic_roles, TONAL_SCALE_VARIANTS
from .dominant_paths import tonic_shapes, deceptive_modes
from .predominant_relations import preparation_shapes
from .tonal_region_paths import chromatic_connection

CYCLE = {1:4, 4:7, 7:3, 3:6, 6:2, 2:5, 5:1}
# Beaudet pleonastic pairs (interpolation type 3): juxtaposed degrees that can
# substitute for one another, e.g. IV-II in I-VI-IV-II-V-I and III-I in
# III-I-II-V-I. Pairs are unordered: either observed order may occur.
PLEONASTIC_PAIRS = ((4,2),(3,1))
MAX_ANCHORS = 4096
MAX_EDGES = 12


def clear(anchor):
    return (set(k%12 for k in anchor['keys']) == set(k%12 for k in anchor['active_keys'])
            and min(anchor['active_keys'])%12 == anchor['root_pc'])


def dominants(anchor):
    return [(r,q) for r,q in dominant_roots(anchor['keys'])
            if clear(anchor) and r==anchor['root_pc']]


def tonics(anchor, target):
    if not clear(anchor):
        return []
    shapes = tonic_shapes(anchor,target)
    if len({k%12 for k in anchor['keys']}) == 2:
        return [dict(t, shape='root_third_dyad') for t in shapes
                if any(e['target_pc']==target and t['mode'] in e['modes']
                       for e in anchor.get('arrival_bridge_evidence', []))]
    return shapes


def degree_readings(anchor, target, mode):
    if not clear(anchor):
        return []
    if len({k%12 for k in anchor['keys']}) == 2:
        return ([{'degree':1, 'root_pc':target, 'chord_size':2,
                 'intervals':sorted({(k-target)%12 for k in anchor['keys']}),
                 'collection':'cadential_root_third', 'parallel_borrowing':False,
                 'bass_interval':0, 'unobserved_fifth_pc':(target+7)%12}]
                if any(t['mode']==mode for t in tonics(anchor,target)) else [])
    families = ('major','natural_minor') if mode=='major' else (
        'natural_minor','harmonic_minor','melodic_minor')
    return [dict(r,collection=m,parallel_borrowing=m=='natural_minor' and mode=='major',
                 bass_interval=(anchor['root_pc']-r['root_pc'])%12)
            for m in families for r in diatonic_roles(anchor['keys'],target,m)]


def degrees(roles):
    return {r['degree'] for r in roles}


def edge_readings(left, right, initial=False, chromatic_to_dominant=None):
    """Order explicit alternatives, never equate skipped degrees with errors.

    ``chromatic_to_dominant`` is the observed ``chromatic_connection``
    evidence (existing primitive, pitch-class level) for a joint chromatic
    displacement into the right-hand anchor when that anchor is degree 5;
    it distinguishes Beaudet deviation type 3 from the dry jump type 4.
    Historical kinds keep their relative rank; the Beaudet preference
    substitution > interpolation > deviation(1,2,3,4) orders the rest.
    """
    a,b=degrees(left),degrees(right)
    result=[]
    for x in sorted(a):
        for y in sorted(b):
            if x==y:
                kind='same_degree'
            elif CYCLE[x]==y:
                kind='cycle_neighbor'
            elif x==4 and y==5:
                kind='iv_for_ii_substitution_candidate'
                result.append({'from_degree':x,'to_degree':y,'kind':kind})
                if chromatic_to_dominant:
                    result.append({'from_degree':x,'to_degree':y,
                                   'kind':'deviation_type3_chromatic_glide_candidate',
                                   'chromatic_connection':chromatic_to_dominant})
                continue
            elif initial and x==6 and y==5:
                # Beaudet head substitution: VI occupies the tonic slot and
                # the dry jump to V (deviation type 4, or type 3 with an
                # observed chromatic glide) stays exposed as a concurrent
                # alternative; substitution outranks it in the ordering.
                result.append({'from_degree':x,'to_degree':y,
                               'kind':'tonic_substitute_head_candidate',
                               'substituted_degree':1})
                result.append({'from_degree':x,'to_degree':y,
                               'kind':'deviation_type3_chromatic_glide_candidate' if chromatic_to_dominant else 'jump_to_dominant_candidate',
                               **({'chromatic_connection':chromatic_to_dominant} if chromatic_to_dominant else {})})
                continue
            elif initial and x==3 and y==2:
                # Beaudet head substitution: III occupies the tonic slot
                # before II-V (III-II-V-I for I-II-V-I); no historical
                # reading existed for this joint.
                kind='tonic_substitute_head_candidate'
            elif initial and x==1:
                kind='introductory_tonic_candidate'
            elif y==5:
                kind='deviation_type3_chromatic_glide_candidate' if chromatic_to_dominant else 'jump_to_dominant_candidate'
            else:
                continue
            reading={'from_degree':x,'to_degree':y,'kind':kind}
            if kind=='tonic_substitute_head_candidate':
                reading['substituted_degree']=1
            if kind=='deviation_type3_chromatic_glide_candidate':
                reading['chromatic_connection']=chromatic_to_dominant
            result.append(reading)
    # Historical relative ranks are preserved (same/cycle < iv/intro < jump);
    # Beaudet deviations slot between interpolation-ranked kinds and the
    # dry jump: substitution(2) > interpolation(2-3) > deviation 1,2,3,4.
    order={'same_degree':0,'cycle_neighbor':0,'tonic_substitute_deceptive_candidate':0,
           'tonic_substitute_head_candidate':2,
           'iv_for_ii_substitution_candidate':2,'introductory_tonic_candidate':2,
           'chromatic_preparation_candidate':2,
           'deviation_type1_semantic_reinterpretation_candidate':3,
           'deviation_type2_enharmonic_reinterpretation_candidate':4,
           'deviation_type3_chromatic_glide_candidate':5,'jump_to_dominant_candidate':6}
    return sorted(result,key=lambda r:order[r['kind']])


def unit_readings(anchors, start, v, end, target, mode, terminal, arrivals):
    rows=[]
    for i in range(start,end+1):
        a=anchors[i]
        rs=degree_readings(a,target,mode)
        # Preserve ordinary V even when its fifth is omitted (no invented degree elsewhere).
        ds=dominants(a)
        if any(r==(target+7)%12 for r,q in ds) and 5 not in degrees(rs):
            rs=rs+[{'degree':5,'root_pc':(target+7)%12,'collection':'dominant_shell',
                    'parallel_borrowing':False,'bass_interval':0}]
        rows.append({'anchor_index':i,'anchor':{k:a[k] for k in ('tick','attack_group_index','keys','root_pc','note_ids','held_note_ids','active_keys','arrival_bridge_evidence') if k in a},'degree_readings':rs,
                     'dominant_candidates':[{'root_pc':r,'quality':q,'expected_target_pc':(r+5)%12} for r,q in ds],
                     'preparation_shapes':list(preparation_shapes(a,target)) if clear(a) and i==v-1 else []})
    edges=[]; interventions=[]
    for j,(a,b) in enumerate(zip(rows,rows[1:])):
        i=start+j
        # Beaudet type 3 needs an observed joint chromatic displacement
        # into the dominant anchor (existing chromatic_connection primitive
        # on pitch classes; no voice correspondence is asserted). Without
        # it, a jump to V stays the historical jump_to_dominant_candidate.
        chrom_link=None
        if i+1==v and 5 in degrees(b['degree_readings']):
            links=chromatic_connection(anchors[i],anchors[i+1])
            if links:
                chrom_link=links[0]
        readings=edge_readings(a['degree_readings'],b['degree_readings'],j==0,
                               chromatic_to_dominant=chrom_link)
        if i==v and terminal=='deceptive':
            readings.insert(0,{'kind':'tonic_substitute_deceptive_candidate','from_degree':5,
                               'to_degree':6})
        if i==v-1 and not readings:
            chrom=[p for p in a['preparation_shapes'] if p['family']!='diatonic_predominant']
            if chrom:
                readings.append({'kind':'chromatic_preparation_candidate','shapes':chrom})
        # Beaudet deviation types 1 and 2: one anchor, two concurrent
        # functional readings. Both readings are carried verbatim and
        # nothing is elected; the ordinary edge alternatives are kept.
        for side,row in (('from',a),('to',b)):
            anchor=anchors[row['anchor_index']]
            idx=row['anchor_index']
            pcs={k%12 for k in anchor['keys']}
            # Type 2 (enharmonic): a German-sixth collection relative to
            # the unit tonic (pcs == tonic+(0,3,6,8), preparation family
            # is not emitted for it by preparation_shapes) is
            # enharmonically a dominant seventh whose expected target
            # differs from the unit tonic (existing dominant_roots
            # primitive; augmented_sixth_relations in chromatic_relations
            # holds the same pair under both names).
            if clear(anchor) and pcs==collection(target,(0,3,6,8)):
                for r,q in dominants(anchor):
                    if q!='seventh' or (r+5)%12==target:
                        continue
                    readings.append({'kind':'deviation_type2_enharmonic_reinterpretation_candidate',
                                     'anchor_index':idx,'side':side,
                                     'readings':[{'role':'german_sixth_preparation','family':'german_sixth',
                                                  'unit_tonic_pc':target,
                                                  'bass_interval_from_root':(min(anchor['keys'])%12-(target+8)%12)%12},
                                                 {'role':'enharmonic_dominant_seventh','root_pc':r,
                                                  'quality':q,'expected_target_pc':(r+5)%12,'mode':'major' if mode=='major' else 'minor'}],
                                     'election':'not_established'})
            # Type 1 (semantic): the same anchor is a diatonic degree in
            # the unit tonic and a local dominant of a different degree.
            # Triadic diatonic major roots are excluded (existing guard):
            # only seventh dominants qualify. The local dominant must not
            # merely restate the ordinary edge destination (its expected
            # target is not the neighbouring anchor's root), otherwise
            # the ordinary alternatives already carry the reading.
            if clear(anchor) and row['degree_readings']:
                for d in row['dominant_candidates']:
                    exp=d['expected_target_pc']
                    if exp==target or d['quality']!='seventh':
                        continue
                    if side=='from' and exp==anchors[idx+1]['root_pc']:
                        continue
                    if side=='to' and idx>start and exp==anchors[idx-1]['root_pc']:
                        continue
                    scale=TONAL_SCALE_VARIANTS['major' if mode=='major' else 'natural_minor']
                    local=None
                    for k,off in enumerate(scale,1):
                        if (target+off)%12==exp:
                            local=k; break
                    if local is None or local==5:
                        continue
                    readings.append({'kind':'deviation_type1_semantic_reinterpretation_candidate',
                                     'anchor_index':idx,'side':side,
                                     'readings':[dict(r,role='diatonic_degree_in_unit_tonic') for r in row['degree_readings']],
                                     'local_dominant':dict(d,role='local_dominant_of_degree',destination_degree=local),
                                     'unit_tonic_pc':target,'unit_mode':mode,
                                     'election':'not_established'})
        # Stable Beaudet preference within an edge: substitution >
        # interpolation > deviation (1,2,3,4) > dry jump; historical
        # same/cycle/deceptive kinds keep rank 0, iv/intro/chromatic 2.
        _order={'same_degree':0,'cycle_neighbor':0,'tonic_substitute_deceptive_candidate':0,
                'tonic_substitute_head_candidate':2,
                'iv_for_ii_substitution_candidate':2,'introductory_tonic_candidate':2,
                'chromatic_preparation_candidate':2,
                'deviation_type1_semantic_reinterpretation_candidate':3,
                'deviation_type2_enharmonic_reinterpretation_candidate':4,
                'deviation_type3_chromatic_glide_candidate':5,'jump_to_dominant_candidate':6}
        readings=sorted(readings,key=lambda r:_order.get(r['kind'],6))
        edges.append({'indices':[i,i+1],'alternatives':readings,
                      'preferred':readings[0]['kind'] if readings else 'unresolved',
                      'intervening_attack_groups':anchors[i+1]['attack_group_index']-anchors[i]['attack_group_index']-1})
        # An applied dominant can replace the ordinary predecessor or be inserted
        # after an observed predecessor. The actual successor must support its root.
        if i<v:
            for d in a['dominant_candidates']:
                if (d['expected_target_pc']==target or d['expected_target_pc']!=anchors[i+1]['root_pc']
                        or not clear(anchors[i+1])):
                    continue
                # A diatonic major triad need not have applied-dominant function.
                if d['quality']=='triad' and a['degree_readings']:
                    continue
                dest=degrees(b['degree_readings'])
                if not dest and b['dominant_candidates']:
                    dest={k for k,off in enumerate(TONAL_SCALE_VARIANTS['major' if mode=='major' else 'natural_minor'],1)
                          if (target+off)%12==anchors[i+1]['root_pc']}
                if not dest: continue
                for degree in sorted(dest):
                    pred=next(k for k,value in CYCLE.items() if value==degree)
                    # The degree root itself must be the source root, not just
                    # a dominant fifth away from some unrelated chromatic chord.
                    scale=TONAL_SCALE_VARIANTS['major' if mode=='major' else 'natural_minor']
                    substitute=(target+scale[pred-1])%12==d['root_pc']
                    prior=degrees(rows[j-1]['degree_readings']) if j else set()
                    if pred in prior:
                        interventions.append({'kind':'applied_dominant_interpolation_candidate',
                            'indices':[i-1,i,i+1],'predecessor_degree':pred,'destination_degree':degree,
                            'local_dominant':d,'same_root_substitution_also_compatible':substitute})
                    elif substitute:
                        interventions.append({'kind':'applied_dominant_substitution_candidate',
                            'indices':[i,i+1],'replaced_degree':pred,'destination_degree':degree,'local_dominant':d})
                    else:
                        interventions.append({'kind':'applied_dominant_local_candidate',
                            'indices':[i,i+1],'destination_degree':degree,'local_dominant':d})
    # Both IV and II before V can realize one preparation region, without
    # treating the actual IV->II motion as a literal fifth-cycle edge.
    if v>=start+2 and {4,2} <= (degrees(rows[v-start-2]['degree_readings']) | degrees(rows[v-start-1]['degree_readings'])):
        a,b=degrees(rows[v-start-2]['degree_readings']),degrees(rows[v-start-1]['degree_readings'])
        if (4 in a and 2 in b) or (2 in a and 4 in b):
            interventions.append({'kind':'adjacent_predominant_interpolation_candidate',
                                  'indices':[v-2,v-1,v],'degrees':[sorted(a),sorted(b),[5]]})
    # Pleonastic pairs may occur anywhere before the principal dominant, not
    # only at v-2/v-1. Both degrees must be observed in contiguous anchors;
    # nothing is elected, removed or rewritten -- the projection below only
    # marks both anchors as interpolation candidates.
    for j in range(len(rows)-1):
        if start+j+1>=v: break
        a,b=degrees(rows[j]['degree_readings']),degrees(rows[j+1]['degree_readings'])
        for pair in PLEONASTIC_PAIRS:
            for x,y in (pair,pair[::-1]):
                if x in a and y in b:
                    interventions.append({'kind':'pleonastic_pair_candidate',
                        'indices':[start+j,start+j+1],'degrees':[x,y],
                        'degree_readings':[[r for r in rows[j]['degree_readings'] if r['degree']==x],
                                           [r for r in rows[j+1]['degree_readings'] if r['degree']==y]]})
    # Keep the actual degrees separate from candidate structural slots. A
    # secondary dominant substitution supplies the missing cycle predecessor;
    # neither its pitch classes nor the intervening event IDs are overwritten.
    projection=[{'anchor_index':row['anchor_index'],
                 'observed_degree_options':sorted(degrees(row['degree_readings'])),
                 'substitution_slot_options':[], 'interpolation_candidate':False}
                for row in rows]
    for edge in edges:
        for reading in edge['alternatives']:
            if reading['kind']=='iv_for_ii_substitution_candidate':
                projection[edge['indices'][0]-start]['substitution_slot_options'].append(2)
            elif reading['kind']=='tonic_substitute_deceptive_candidate':
                projection[edge['indices'][1]-start]['substitution_slot_options'].append(1)
            elif reading['kind']=='tonic_substitute_head_candidate':
                # Head substitute (VI before V, III before II-V): the first
                # anchor occupies structural slot 1; its observed degrees
                # in observed_degree_options are preserved verbatim.
                projection[edge['indices'][0]-start]['substitution_slot_options'].append(1)
    for intervention in interventions:
        if intervention['kind']=='applied_dominant_substitution_candidate':
            projection[intervention['indices'][0]-start]['substitution_slot_options'].append(intervention['replaced_degree'])
        elif intervention['kind']=='applied_dominant_interpolation_candidate':
            projection[intervention['indices'][1]-start]['interpolation_candidate']=True
        elif intervention['kind']=='pleonastic_pair_candidate':
            for idx in intervention['indices']:
                projection[idx-start]['interpolation_candidate']=True
    for row in projection:
        row['substitution_slot_options']=sorted(set(row['substitution_slot_options']))
    return {'kind':'functional_unit_candidate','tonic_pc':target,'mode':mode,
            'terminal':terminal,'principal_dominant_index':v,'start_index':start,'end_index':end,
            'span_ticks':[anchors[start]['tick'],anchors[end]['tick']], 'rows':rows,'edges':edges,
            'interventions':interventions,'structural_slot_options':projection,
            'boundary_candidates':{'expanded_start_index':start,'minimal_dominant_start_index':v,
                                   'observed_terminal_index':end},
            'nested_local_arrivals':[r for r in arrivals if start<=r['source_index'] and r['arrival_index']<=end
                                     and (r['tonic_pc'],r['mode'])!=(target,mode)],
            'phrase_boundary':'not_established','global_segmentation':'not_established'}


def _boundary_side(unit):
    side={'kind':unit.get('kind'),'tonic_pc':unit.get('tonic_pc'),'mode':unit.get('mode'),
          'start_index':unit.get('start_index'),'end_index':unit.get('end_index'),
          'principal_dominant_index':unit.get('principal_dominant_index'),
          'span_ticks':unit.get('span_ticks')}
    if 'boundary_candidates' in unit:
        side['boundary_candidates']=unit['boundary_candidates']
    return side


def boundary_relations(relations, unlinked_edges=(), max_units=512, max_rows=4096):
    """Confront candidate units from the same sweep, without fusing readings.

    Each row states only anchor-index geometry between two candidate units:
    shared start/end/boundary anchor, nesting, overlap, contiguity or a gap
    (inside or outside the search horizon), disagreement between their
    expanded/minimal boundary candidates, and nested local arrivals of one
    unit that coincide with the other unit's terminal arrival. Both readings
    are preserved verbatim; no phrase boundary or global segmentation is
    established here.
    """
    if len(relations)>max_units:
        return {'status':'blocked_pair_budget','unit_count':len(relations),'relations':[]}
    unlinked=set(unlinked_edges)
    rows=[]; truncated=False
    for i in range(len(relations)):
        if truncated: break
        for j in range(i+1,len(relations)):
            if len(rows)>=max_rows:
                truncated=True; break
            a,b=relations[i],relations[j]
            s1,e1=a['start_index'],a['end_index']; s2,e2=b['start_index'],b['end_index']
            lo,hi=max(s1,s2),min(e1,e2)
            shared=list(range(lo,hi+1)) if lo<=hi else []
            if (s1,e1)==(s2,e2):
                geometry='same_span_concurrent_readings'
            elif (s1<=s2 and e2<=e1) or (s2<=s1 and e1<=e2):
                geometry='nested'
            elif shared and len(shared)==1 and (e1==s2 or e2==s1):
                geometry='shared_anchor_adjacent'
            elif shared:
                geometry='overlapping'
            elif max(e1,e2)+1==min(s1,s2):
                geometry='adjacent_disjoint'
            else:
                geometry='disjoint'
            gap=None if shared else min(s1,s2)-max(e1,e2)-1
            if gap is not None and gap<0:
                gap=0  # contiguous disjoint spans: no anchor between them
            outside=bool(gap is not None and unlinked
                         and any(max(e1,e2)<=k<min(s1,s2) for k in unlinked))
            confrontations=[]
            for oi,outer,ii,inner in ((i,a,j,b),(j,b,i,a)):
                for arr in outer.get('nested_local_arrivals') or []:
                    if not (inner['start_index']<=arr['source_index']
                            and arr['arrival_index']<=inner['end_index']):
                        continue
                    term=inner.get('terminal_arrival_evidence')
                    confrontations.append({
                        'outer_unit_index':oi,'inner_unit_index':ii,'arrival':arr,
                        'arrival_matches_inner_terminal':bool(term) and all(
                            term[k]==arr[k] for k in ('source_index','arrival_index','tonic_pc','mode')),
                        'inner_terminal_evidence':term,
                        'arrival_strictly_interior':arr['arrival_index']<outer['end_index']})
            disagreement=None
            ca,cb=a.get('boundary_candidates'),b.get('boundary_candidates')
            if ca and cb:
                disagreement={
                    'expanded_start_indices':[ca['expanded_start_index'],cb['expanded_start_index']],
                    'expanded_start_agrees':ca['expanded_start_index']==cb['expanded_start_index'],
                    'minimal_dominant_start_indices':[ca['minimal_dominant_start_index'],cb['minimal_dominant_start_index']],
                    'minimal_dominant_start_agrees':ca['minimal_dominant_start_index']==cb['minimal_dominant_start_index'],
                    'observed_terminal_indices':[ca['observed_terminal_index'],cb['observed_terminal_index']]}
            span=None
            if a.get('span_ticks') and b.get('span_ticks'):
                span=[min(a['span_ticks'][0],b['span_ticks'][0]),max(a['span_ticks'][1],b['span_ticks'][1])]
            rows.append({'kind':'candidate_boundary_confrontation','geometry':geometry,
                         'first_unit_index':i,'second_unit_index':j,
                         'first':_boundary_side(a),'second':_boundary_side(b),
                         'span_ticks':span,'shared_anchor_indices':shared,
                         'shared_start_index':s1 if s1==s2 else None,
                         'shared_end_index':e1 if e1==e2 else None,
                         'shared_boundary_anchor_index':e1 if e1==s2 else (e2 if e2==s1 else None),
                         'anchor_gap_between_spans':gap,
                         'outside_search_horizon':outside,
                         'boundary_candidate_disagreement':disagreement,
                         'nested_arrival_confrontations':confrontations,
                         'readings_preserved':True,
                         'phrase_boundary':'not_established','global_segmentation':'not_established'})
    return {'status':'truncated_pair_budget' if truncated else 'observed',
            'unit_count':len(relations),'relations':rows}


def functional_units(anchors, ppq, max_gap_quarters=4):
    if ppq<=0 or max_gap_quarters<=0:
        raise ValueError('Positive PPQ and horizon required')
    if len(anchors)>MAX_ANCHORS:
        return {'status':'blocked_anchor_budget','anchor_count':len(anchors),'relations':[],
                'boundary_relations':[],'boundary_relation_status':'blocked_anchor_budget'}
    linked=[0<b['tick']-a['tick']<=ppq*max_gap_quarters for a,b in zip(anchors,anchors[1:])]
    ds=[dominants(a) for a in anchors]
    arrivals=[]; relations=[]
    raw=[]
    for i in range(len(anchors)-1):
        if not linked[i]: continue
        for root,q in ds[i]:
            for t in tonics(anchors[i+1],(root+5)%12):
                raw.append({'source_index':i,'arrival_index':i+1,'tonic_pc':(root+5)%12,
                                 'mode':t['mode'],'dominant_quality':q,'arrival_shape':t['shape']})
    # Triadic fifth motion is weaker than seventh-to-tonic evidence.
    # Accept a triadic local arrival only with a prior same-center tonic
    # at a segment start/strong arrival, or a chromatic source inside an
    # independently supported reference window.
    strong=[r for r in raw if r['dominant_quality']=='seventh']
    strong_indices={(r['arrival_index'],r['tonic_pc'],r['mode']) for r in strong}
    def context_start(r):
        v=r['source_index']; target=r['tonic_pc']; mode=r['mode']; start=v
        while start>0 and v-start<MAX_EDGES-1 and linked[start-1]:
            start-=1
            if (start==0 or not linked[start-1] or (start,target,mode) in strong_indices) and any(
                    t['mode']==mode for t in tonics(anchors[start],target)):
                return start
        return None
    supported=[r for r in raw if r['dominant_quality']=='seventh' or context_start(r) is not None]
    windows_by_source={}
    for parent in supported:
        lo=context_start(parent)
        if lo is not None:
            for k in range(lo,parent['arrival_index']):
                windows_by_source.setdefault(k,[]).append(parent)
    supported_keys={(r['source_index'],r['tonic_pc'],r['mode']) for r in supported}
    for r in raw:
        if (r['source_index'],r['tonic_pc'],r['mode']) in supported_keys:
            arrivals.append(dict(r,evidence_level='seventh_arrival' if r['dominant_quality']=='seventh' else 'triad_with_reference_tonic'))
        elif any(r['arrival_index']<parent['arrival_index']
                 and not degree_readings(anchors[r['source_index']],parent['tonic_pc'],parent['mode'])
                 for parent in windows_by_source.get(r['source_index'],[])):
            arrivals.append(dict(r,evidence_level='chromatic_triad_within_reference_window'))
    def lower_bound(v,target):
        start=v
        while start>0 and v-start<MAX_EDGES-1 and linked[start-1]:
            if any((root+5)%12==target for root,q in ds[start-1]): break
            start-=1
        return start
    def prior_tonic(v,target,mode,lo):
        return next((i for i in range(v-1,lo-1,-1) if any(t['mode']==mode for t in tonics(anchors[i],target))),None)
    def choose_start(v,target,mode,lo,head_supported=False):
        prior=prior_tonic(v,target,mode,lo)
        if prior is not None: return prior
        start=v
        while start>lo:
            a,b=anchors[start-1],anchors[start]
            ra,rb=degree_readings(a,target,mode),degree_readings(b,target,mode)
            options=edge_readings(ra,rb)
            applied=any(q=='seventh' and (r+5)%12==b['root_pc'] for r,q in ds[start-1])
            chrom=start==v and clear(a) and any(p['family']!='diatonic_predominant' for p in preparation_shapes(a,target))
            if applied or chrom or any(x['kind']!='jump_to_dominant_candidate' for x in options):
                start-=1
                continue
            # Beaudet head-tonic substitutes, admitted only on an already
            # supported arrival (seventh or triad with reference tonic;
            # the caller supplies that evidence level, no arrival is
            # created here) and only where the observed suffix realizes
            # the cycle to the arrival: VI immediately before the
            # principal dominant (VI-V-I), or III immediately before II
            # when II-V is the cycle step already traversed (III-II-V-I).
            # A real prior tonic above wins first, so I-headed units are
            # unchanged. Admission stops at the substitute anchor: it is
            # the head, and unit_readings projects slot 1 onto it while
            # preserving its observed degrees.
            if head_supported:
                pred_degrees=degrees(ra)
                cur_degrees=set(degrees(rb))
                if any(r==(target+7)%12 for r,q in ds[start]):
                    cur_degrees.add(5)
                if start==v and 6 in pred_degrees and 5 in cur_degrees:
                    return start-1
                if start==v-1 and 3 in pred_degrees and 2 in cur_degrees:
                    dom_degrees=set(degrees(degree_readings(anchors[v],target,mode)))
                    if any(r==(target+7)%12 for r,q in ds[v]):
                        dom_degrees.add(5)
                    if 5 in dom_degrees:
                        return start-1
            break
        return start
    for a in arrivals:
        v=a['source_index']; target=a['tonic_pc']; mode=a['mode']; end=a['arrival_index']
        lo=lower_bound(v,target)
        start=choose_start(v,target,mode,lo,
                           a.get('evidence_level') in ('seventh_arrival','triad_with_reference_tonic'))
        relations.append(dict(unit_readings(anchors,start,v,end,target,mode,'tonic_arrival',arrivals),
                              terminal_arrival_evidence=a))
    # A final open V or V-vi/VI is conditional on an earlier same tonic shape.
    for v,a in enumerate(anchors):
        for r,q in ds[v]:
            target=(r+5)%12; lo=lower_bound(v,target)
            if v+1==len(anchors) or not linked[v]:
                alternatives=[(mode,v,'open_dominant') for mode in ('major','minor')] if q=='seventh' else []
            elif q=='seventh' and clear(anchors[v+1]):
                alternatives=[(x['mode'],v+1,'deceptive') for x in deceptive_modes(anchors[v+1],target)]
            else:
                alternatives=[]
            for mode,end,terminal in alternatives:
                start=prior_tonic(v,target,mode,lo)
                if start is not None:
                    relations.append(unit_readings(anchors,start,v,end,target,mode,terminal,arrivals))
    # Plagal unit candidates only: a bounded preparation-to-tonic pair, never
    # a cadence, phrase or closure verdict (the cadence classification in
    # anamu/domains/harmony/cadences.py is a separate contract and is not
    # duplicated here). Two anchorings, same exclusion: no dominant whose
    # expected target is the arrival tonic may sit at the preparation anchor.
    # (a) Surrounding tonic: tonic - IV/ii - tonic.
    # (b) Isolated pair: IV/ii - tonic with the tonic in the bass, an observed
    #     degree-2/4 preparation and an explicit target. It is suppressed when
    #     the tonic anchor already belongs to a functional unit in another
    #     center (e.g. as its principal dominant, the cadential six-four case),
    #     when the preparation anchor is a principal dominant elsewhere, when
    #     the tonic anchor itself reads as a predominant (degree 2/4) toward
    #     the target of the immediately following dominant in another center,
    #     or when the preparation anchor is the terminal tonic of an earlier
    #     plagal candidate (no chained reinterpretation in a new center).
    # (c) Start-degree contents: an observed degree-6 or degree-3 anchor
    #     (VI-IV-I, III-II-I) before the preparation, one concurrent
    #     candidate per observed start degree, under the same exclusions
    #     and sibling suppressions as the isolated pair. The preparation
    #     may be the neapolitan family only when preparation_shapes emits
    #     it for that anchor and target; every row consigns the observed
    #     preparation families/shapes and, absent that family, the explicit
    #     neapolitan abstention instead of inventing it.
    def plagal_row(start,i,target,mode,t,prep,shape,start_readings=(),start_degree=None,
                   prep_shapes=(),neapolitan_shapes=()):
        return {'kind':'plagal_unit_candidate','tonic_pc':target,'target_pc':target,'mode':mode,
            'anchor_shape':shape,'arrival_shape':t['shape'],'tonic_in_bass':True,
            'arrival_bass_pc':min(anchors[i]['active_keys'])%12,
            'start_index':start,'end_index':i,'preparation_anchor_index':i-1,
            'arrival_anchor_index':i,'principal_dominant_index':None,
            'span_ticks':[anchors[start]['tick'],anchors[i]['tick']],
            'anchors':[{k:a[k] for k in ('tick','attack_group_index','keys','root_pc','note_ids','held_note_ids','active_keys')} for a in anchors[start:i+1]],
            'start_degree':start_degree,
            'start_degree_readings':list(start_readings),
            'preparation_degree_readings':prep,
            'preparation_degrees':sorted(degrees(prep)&{2,4}),
            'preparation_shapes':[dict(s) for s in prep_shapes],
            'preparation_families':sorted({s['family'] for s in prep_shapes}),
            'neapolitan_preparation':bool(neapolitan_shapes),
            'neapolitan_preparation_shapes':[dict(s) for s in neapolitan_shapes],
            'neapolitan_abstention':(None if neapolitan_shapes else
                'no_neapolitan_family_in_preparation_shapes_for_anchor_and_target'),
            'cadence':'not_established','phrase_boundary':'not_established',
            'closure':'not_established','global_segmentation':'not_established'}
    def plagal_preparation(idx,target,mode):
        # Diatonic degree-2/4 readings plus the families preparation_shapes
        # actually emits for this anchor and target. A neapolitan
        # preparation is admitted only when that family is really present;
        # otherwise plagal_row consigns the explicit abstention above.
        prep=[r for r in degree_readings(anchors[idx],target,mode) if r['degree'] in (2,4)]
        shapes=list(preparation_shapes(anchors[idx],target)) if clear(anchors[idx]) else []
        neapolitan=[s for s in shapes if s['family']=='neapolitan']
        return prep,shapes,neapolitan
    for i in range(2,len(anchors)):
        if not (linked[i-2] and linked[i-1] and clear(anchors[i])): continue
        target=anchors[i]['root_pc']
        for t in tonics(anchors[i],target):
            mode=t['mode']
            if not any(x['mode']==mode for x in tonics(anchors[i-2],target)): continue
            prep_all=degree_readings(anchors[i-1],target,mode)
            prep,shapes,neapolitan=plagal_preparation(i-1,target,mode)
            if not prep and not neapolitan: continue
            if any((r+5)%12==target for r,q in ds[i-1]): continue
            start_readings=[r for r in degree_readings(anchors[i-2],target,mode) if r['degree']==1]
            relations.append(plagal_row(i-2,i,target,mode,t,prep_all,'surrounding_tonic',
                start_readings=start_readings,start_degree=1,
                prep_shapes=shapes,neapolitan_shapes=neapolitan))
    functional=[r for r in relations if r['kind']=='functional_unit_candidate']
    plagal_ends={(r['end_index'],r['mode']) for r in relations if r['kind']=='plagal_unit_candidate'}
    plagal_end_indices={r['end_index'] for r in relations if r['kind']=='plagal_unit_candidate'}
    # Chain guard shared across anchorings: surrounding ends first, then the
    # admissible isolated ends pre-scanned below (without emitting them yet,
    # so a start-degree candidate cannot chain onto an isolated plagal end
    # merely because its loop runs first), then start-degree ends as emitted.
    plagal_chain_ends=set(plagal_end_indices)
    start_degree_end_indices=set()
    def plagal_blocked_by_sibling(i,target,mode):
        # Anti-chaining suppressions shared by the isolated pair and the
        # VI/III-start contents: no chained plagal->plagal in a new center
        # (preparation anchor terminating an earlier plagal candidate), no
        # preparation anchor that is a principal dominant elsewhere, and no
        # tonic anchor that is the principal dominant of a sibling
        # functional unit, belongs to a functional unit in another center,
        # or reads as a predominant toward the next dominant in another
        # center.
        if (i-1) in plagal_chain_ends: return True
        if any(u['principal_dominant_index']==i-1 for u in functional): return True
        if any(u['principal_dominant_index']==i for u in functional): return True
        if any(u['start_index']<=i<=u['end_index']
               and (u['tonic_pc'],u['mode'])!=(target,mode) for u in functional): return True
        if i+1<len(anchors) and linked[i] and any(
                (r+5)%12!=target and any(degrees(degree_readings(anchors[i],(r+5)%12,m2))&{2,4}
                for m2 in ('major','minor')) for r,q in ds[i+1]): return True
        return False
    # Pre-scan the isolated-pair candidates under the surrounding ends only;
    # they are emitted after the start-degree loop (which takes precedence
    # at a shared end) but their ends already block chaining here.
    pending_isolated=[]
    for i in range(1,len(anchors)):
        if not (linked[i-1] and clear(anchors[i])): continue
        target=anchors[i]['root_pc']
        for t in tonics(anchors[i],target):
            mode=t['mode']
            if (i,mode) in plagal_ends: continue
            prep,shapes,neapolitan=plagal_preparation(i-1,target,mode)
            if not prep and not neapolitan: continue
            if any((r+5)%12==target for r,q in ds[i-1]): continue
            if plagal_blocked_by_sibling(i,target,mode): continue
            pending_isolated.append((i,target,mode,t,prep,shapes,neapolitan))
            plagal_chain_ends.add(i)
    # (c) Beaudet start-degree contents: VI-IV-I / III-II-I (any observed
    #     degree-3/6 start degree followed by an observed degree-2/4 or
    #     neapolitan preparation and the tonic). One concurrent candidate
    #     per observed start degree; the same exclusion and sibling
    #     suppressions as the isolated pair apply.
    for i in range(2,len(anchors)):
        if not (linked[i-2] and linked[i-1] and clear(anchors[i])): continue
        target=anchors[i]['root_pc']
        for t in tonics(anchors[i],target):
            mode=t['mode']
            if (i,mode) in plagal_ends: continue
            prep,shapes,neapolitan=plagal_preparation(i-1,target,mode)
            if not prep and not neapolitan: continue
            if any((r+5)%12==target for r,q in ds[i-1]): continue
            if plagal_blocked_by_sibling(i,target,mode): continue
            start_readings=degree_readings(anchors[i-2],target,mode)
            for sd in sorted(degrees(start_readings)&{3,6}):
                relations.append(plagal_row(i-2,i,target,mode,t,prep,'start_degree_preparation_tonic',
                    start_readings=[r for r in start_readings if r['degree']==sd],start_degree=sd,
                    prep_shapes=shapes,neapolitan_shapes=neapolitan))
            if degrees(start_readings)&{3,6}:
                plagal_ends.add((i,mode)); plagal_end_indices.add(i)
                plagal_chain_ends.add(i); start_degree_end_indices.add(i)
    for i,target,mode,t,prep,shapes,neapolitan in pending_isolated:
        if (i,mode) in plagal_ends: continue
        if (i-1) in start_degree_end_indices: continue
        relations.append(plagal_row(i-1,i,target,mode,t,prep,'isolated_preparation_tonic',
            prep_shapes=shapes,neapolitan_shapes=neapolitan))
        plagal_ends.add((i,mode)); plagal_end_indices.add(i)
    boundaries=boundary_relations(sorted(relations,key=lambda r:(r['end_index'],r['start_index'])),
                                  unlinked_edges=[k for k,ok in enumerate(linked) if not ok])
    return {'status':'observed','anchor_count':len(anchors),'max_edges':MAX_EDGES,
            'max_gap_quarters':max_gap_quarters,
            'boundary_relations':boundaries['relations'],
            'boundary_relation_status':boundaries['status'],
            'relations':sorted(relations,key=lambda r:(r['end_index'],r['start_index']))}
