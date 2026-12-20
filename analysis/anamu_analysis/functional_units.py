"""Bounded functional paths inspired by Beaudet's harmonic structural units.

Not a full USH segmentation: observations are coattack anchors, not phrases.
The cycle and intervention relations can also evaluate a proposed realization.
"""
from .tonal_relations import dominant_roots
from .tonal_context import diatonic_roles, TONAL_SCALE_VARIANTS
from .dominant_paths import tonic_shapes, deceptive_modes
from .predominant_relations import preparation_shapes

CYCLE = {1:4, 4:7, 7:3, 3:6, 6:2, 2:5, 5:1}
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


def edge_readings(left, right, initial=False):
    """Order explicit alternatives, never equate skipped degrees with errors."""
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
            elif initial and x==1:
                kind='introductory_tonic_candidate'
            elif y==5:
                kind='jump_to_dominant_candidate'
            else:
                continue
            result.append({'from_degree':x,'to_degree':y,'kind':kind})
    order={'same_degree':0,'cycle_neighbor':0,'iv_for_ii_substitution_candidate':1,
           'introductory_tonic_candidate':1,'jump_to_dominant_candidate':3}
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
        readings=edge_readings(a['degree_readings'],b['degree_readings'],j==0)
        if i==v and terminal=='deceptive':
            readings.insert(0,{'kind':'tonic_substitute_deceptive_candidate','from_degree':5,
                               'to_degree':6})
        if i==v-1 and not readings:
            chrom=[p for p in a['preparation_shapes'] if p['family']!='diatonic_predominant']
            if chrom:
                readings.append({'kind':'chromatic_preparation_candidate','shapes':chrom})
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
    for intervention in interventions:
        if intervention['kind']=='applied_dominant_substitution_candidate':
            projection[intervention['indices'][0]-start]['substitution_slot_options'].append(intervention['replaced_degree'])
        elif intervention['kind']=='applied_dominant_interpolation_candidate':
            projection[intervention['indices'][1]-start]['interpolation_candidate']=True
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


def functional_units(anchors, ppq, max_gap_quarters=4):
    if ppq<=0 or max_gap_quarters<=0:
        raise ValueError('Positive PPQ and horizon required')
    if len(anchors)>MAX_ANCHORS:
        return {'status':'blocked_anchor_budget','anchor_count':len(anchors),'relations':[]}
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
    def choose_start(v,target,mode,lo):
        prior=prior_tonic(v,target,mode,lo)
        if prior is not None: return prior
        start=v
        while start>lo:
            a,b=anchors[start-1],anchors[start]
            ra,rb=degree_readings(a,target,mode),degree_readings(b,target,mode)
            options=edge_readings(ra,rb)
            applied=any(q=='seventh' and (r+5)%12==b['root_pc'] for r,q in ds[start-1])
            chrom=start==v and clear(a) and any(p['family']!='diatonic_predominant' for p in preparation_shapes(a,target))
            if not (applied or chrom or any(x['kind']!='jump_to_dominant_candidate' for x in options)): break
            start-=1
        return start
    for a in arrivals:
        v=a['source_index']; target=a['tonic_pc']; mode=a['mode']; end=a['arrival_index']
        lo=lower_bound(v,target); start=choose_start(v,target,mode,lo)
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
    def plagal_row(start,i,target,mode,t,prep,shape):
        return {'kind':'plagal_unit_candidate','tonic_pc':target,'target_pc':target,'mode':mode,
            'anchor_shape':shape,'arrival_shape':t['shape'],'tonic_in_bass':True,
            'arrival_bass_pc':min(anchors[i]['active_keys'])%12,
            'start_index':start,'end_index':i,'preparation_anchor_index':i-1,
            'arrival_anchor_index':i,'principal_dominant_index':None,
            'span_ticks':[anchors[start]['tick'],anchors[i]['tick']],
            'anchors':[{k:a[k] for k in ('tick','attack_group_index','keys','root_pc','note_ids','held_note_ids','active_keys')} for a in anchors[start:i+1]],
            'preparation_degree_readings':prep,
            'preparation_degrees':sorted(degrees(prep)&{2,4}),
            'cadence':'not_established','phrase_boundary':'not_established',
            'closure':'not_established','global_segmentation':'not_established'}
    for i in range(2,len(anchors)):
        if not (linked[i-2] and linked[i-1] and clear(anchors[i])): continue
        target=anchors[i]['root_pc']
        for t in tonics(anchors[i],target):
            mode=t['mode']
            if not any(x['mode']==mode for x in tonics(anchors[i-2],target)): continue
            prep=degree_readings(anchors[i-1],target,mode)
            if not degrees(prep)&{2,4} or any((r+5)%12==target for r,q in ds[i-1]): continue
            relations.append(plagal_row(i-2,i,target,mode,t,prep,'surrounding_tonic'))
    functional=[r for r in relations if r['kind']=='functional_unit_candidate']
    plagal_ends={(r['end_index'],r['mode']) for r in relations if r['kind']=='plagal_unit_candidate'}
    plagal_end_indices={r['end_index'] for r in relations if r['kind']=='plagal_unit_candidate'}
    for i in range(1,len(anchors)):
        if not (linked[i-1] and clear(anchors[i])): continue
        target=anchors[i]['root_pc']
        for t in tonics(anchors[i],target):
            mode=t['mode']
            if (i,mode) in plagal_ends: continue
            prep=[r for r in degree_readings(anchors[i-1],target,mode) if r['degree'] in (2,4)]
            if not prep or any((r+5)%12==target for r,q in ds[i-1]): continue
            if (i-1) in plagal_end_indices: continue
            if any(u['principal_dominant_index']==i-1 for u in functional): continue
            if any(u['start_index']<=i<=u['end_index']
                   and (u['tonic_pc'],u['mode'])!=(target,mode) for u in functional): continue
            if i+1<len(anchors) and linked[i] and any(
                    (r+5)%12!=target and any(degrees(degree_readings(anchors[i],(r+5)%12,m2))&{2,4}
                    for m2 in ('major','minor')) for r,q in ds[i+1]): continue
            relations.append(plagal_row(i-1,i,target,mode,t,prep,'isolated_preparation_tonic'))
            plagal_ends.add((i,mode)); plagal_end_indices.add(i)
    return {'status':'observed','anchor_count':len(anchors),'max_edges':MAX_EDGES,
            'max_gap_quarters':max_gap_quarters,'relations':sorted(relations,key=lambda r:(r['end_index'],r['start_index']))}
