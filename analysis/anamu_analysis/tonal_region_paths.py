"""Bounded comparisons of tonal installation and possible junctions.

Arrivals and dual roles are evidence, not inferred region boundaries.
A formal boundary may be *declared* by the caller (frame indices, the
convention of the kernel's ``align_form_boundaries``); it is never
inferred here, and a key-activity gap (silence) is never a formal
boundary.  Juxtaposition is established only when both centers are
arrival-anchored and no dual reading and no qualified narrow chromatic
junction is observed in the comparison window, while the region change
coincides with a declared formal boundary and no silence gap is relied
on.  Without a declared formal boundary the verdict stays
``not_established_without_formal_boundary`` exactly as before.
"""
from itertools import permutations
from .cadential_relations import cadential_arrivals
from .tonal_context import diatonic_roles
from .tonal_relations import collection
from .tonal_mode_relations import third_geometry

MAX_WINDOW_QUARTERS = 32
MAX_WINDOW_FRAMES = 128


def readings(frame, center):
    root, mode = center
    families = ('major',) if mode == 'major' else ('natural_minor','harmonic_minor','melodic_minor')
    return [dict(r, collection=m) for m in families for r in diatonic_roles(frame['keys'],root,m)]


def frame_evidence(frames, i):
    f=frames[i]
    return {'frame_index':i, 'span_ticks':f['span'], 'keys':f['keys'], 'note_ids':f['ids']}


def chromatic_connection(a,b):
    """Equal cardinality, common classes and one/two semitone replacements.

    Pitch-class bijections are not actual corresponding voice motion.
    """
    x,y=({k%12 for k in f['keys']} for f in (a,b))
    shared=x&y; removed=sorted(x-y); added=sorted(y-x)
    if len(removed)!=len(added) or not 1<=len(removed)<=2 or not shared:
        return []
    return [{'common_pitch_classes':sorted(shared), 'semitone_class_pairs':list(zip(removed,order))}
            for order in permutations(added) if all((q-p)%12 in (1,11) for p,q in zip(removed,order))]


def _formal_boundary_indices(formal_boundaries):
    try:
        values=tuple(formal_boundaries)
    except TypeError as exc:
        raise ValueError('formal_boundaries must be an iterable of frame indices') from exc
    for value in values:
        if isinstance(value,bool) or not isinstance(value,int) or value<0:
            raise ValueError('formal_boundaries must hold non-negative frame indices')
    return tuple(sorted(set(values)))


def _align_form_boundaries(region_boundaries, formal_boundaries):
    """Align region-change frame indices on declared form boundaries.

    Delegates to the kernel operation ``align_form_boundaries`` of
    ``anamu.tonal.modulation`` (same frame-index convention: a boundary
    is the index of the first frame of the following region) without
    copying its logic.  Without declared formal boundaries the kernel
    reports ``no_data``; that is also the legacy behaviour here.
    """
    try:
        from anamu.tonal.modulation import align_form_boundaries
    except ImportError:
        return None
    return align_form_boundaries(tuple(region_boundaries),tuple(formal_boundaries)).as_dict()


def _juxtaposition_verdict(*, frames, start, stop, region_boundary, declared, dual, junctions, gaps):
    """Establish juxtaposition only on a declared formal boundary.

    Conditions (all required): both centers arrival-anchored (the
    caller only reaches this comparison with unique seventh-to-tonic
    arrivals for both centers), no dual reading and no qualified
    narrow chromatic junction in the window, the region change
    coinciding with a declared formal boundary, and no silence gap
    relied on (a gap in the window blocks the verdict; it never
    grounds it).  The returned record carries the ticks of both
    arrivals, of the region change and of the declared boundary.
    """
    evidence={'region_boundary_frame_index':region_boundary,
              'region_boundary_tick':frames[region_boundary]['span'][0] if 0<=region_boundary<len(frames) else None,
              'declared_formal_boundaries':list(declared),
              'declared_boundary_ticks':[frames[i]['span'][0] for i in declared if 0<=i<len(frames)],
              'window_start_frame_index':start,'window_stop_frame_index':stop,
              'dual_role_frame_indices':[d['frame']['frame_index'] for d in dual],
              'chromatic_junction_left_frame_indices':[j['left']['frame_index'] for j in junctions],
              'gap_boundaries':gaps,'silence_gap_invoked':False}
    if not declared:
        return {'status':'not_established_without_formal_boundary','kind':'juxtaposition',
                'anchor':'none','reasons':['no_declared_formal_boundary'],'evidence':evidence}
    reasons=[]
    if dual:reasons.append('dual_reading_in_window')
    if junctions:reasons.append('qualified_chromatic_junction_in_window')
    if gaps:reasons.append('silence_gap_in_window_not_a_formal_boundary')
    coincident=region_boundary in declared
    if not coincident:reasons.append('region_change_without_declared_formal_boundary')
    if reasons:
        return {'status':'not_established','kind':'juxtaposition','anchor':'none',
                'reasons':reasons,'evidence':evidence,
                'form_alignment':_align_form_boundaries((region_boundary,),declared)}
    return {'status':'established','kind':'juxtaposition','anchor':'declared_formal_boundary',
            'reasons':['declared_formal_boundary_coincides_with_region_change',
                       'both_centers_arrival_anchored','no_dual_reading_in_window',
                       'no_qualified_chromatic_junction_in_window','no_silence_gap_invoked'],
            'region_boundary_frame_index':region_boundary,
            'declared_formal_boundary_frame_index':region_boundary,
            'declared_formal_boundary_tick':frames[region_boundary]['span'][0],
            'evidence':evidence,
            'form_alignment':_align_form_boundaries((region_boundary,),declared)}


def compare_boundary(frames, start, stop, old, new, ppq, formal_boundaries=()):
    declared=_formal_boundary_indices(formal_boundaries)
    if stop-start>=MAX_WINDOW_FRAMES or frames[stop]['span'][0]-frames[start]['span'][0]>MAX_WINDOW_QUARTERS*ppq:
        result={'status':'window_budget_exceeded','dual_roles':[], 'chromatic_junctions':[], 'gap_boundaries':[]}
        if declared:
            result.update({'formal_boundaries':list(declared),
                           'formal_boundaries_out_of_range':[i for i in declared if not 0<=i<len(frames)],
                           'juxtaposition':'not_evaluated_window_budget_exceeded'})
        else:
            result['juxtaposition']='not_established_without_formal_boundary'
        return result
    roles=[(readings(frames[i],old),readings(frames[i],new)) for i in range(start,stop+1)]
    dual=[]; junctions=[]; gaps=[]
    for k,(left,right) in enumerate(roles):
        i=start+k
        if left and right:
            dual.append({'frame':frame_evidence(frames,i), 'departing_roles':left,'destination_roles':right})
        if k==len(roles)-1:continue
        gap=frames[i+1]['span'][0]-frames[i]['span'][1]
        if gap>0:gaps.append({'left_index':i,'right_index':i+1,'key_up_gap_ticks':gap})
        # A potential chromatic joint is old-compatible -> new-compatible,
        # not proof that either frame is the last/first function of a region.
        if left and roles[k+1][1] and not gap:
            links=chromatic_connection(frames[i],frames[i+1])
            if links:
                a,b=frames[i].get('lines'),frames[i+1].get('lines')
                motion={line:b[line]-p for line,p in a.items() if line in b} if a is not None and b is not None else None
                junctions.append({'left':frame_evidence(frames,i),'right':frame_evidence(frames,i+1),
                    'departing_roles':left,'destination_roles':roles[k+1][1],
                    'pitch_class_connections':links,'source_line_motion_semitones':motion})
    verdict=_juxtaposition_verdict(frames=frames,start=start,stop=stop,region_boundary=stop+1,
                                   declared=declared,dual=dual,junctions=junctions,gaps=gaps)
    result={'status':'observed','dual_roles':dual,'chromatic_junctions':junctions,'gap_boundaries':gaps}
    if not declared:
        # Legacy behaviour, byte-identical shape: no declared formal
        # boundary, no verdict beyond the historical constant.
        result['juxtaposition']='not_established_without_formal_boundary'
        return result
    result.update({'formal_boundaries':list(declared),
                   'formal_boundaries_out_of_range':[i for i in declared if not 0<=i<len(frames)],
                   'region_boundary_frame_index':stop+1,
                   'region_boundary_tick':frames[stop+1]['span'][0] if stop+1<len(frames) else None,
                   'coincides_with_declared_formal_boundary':verdict['anchor']=='declared_formal_boundary',
                   'juxtaposition':verdict,
                   'juxtaposition_verdict':verdict,
                   'form_alignment':verdict.get('form_alignment') or _align_form_boundaries((stop+1,),declared)})
    return result


def arrival_runs(frames, arrivals, ppq):
    """Unique seventh-to-tonic arrival groups; ambiguous arrivals break runs."""
    by_index={}
    for a in arrivals:
        if a['tonic_modes'] and a['dominant_quality']=='seventh':
            by_index.setdefault(a['arrival_index'],[]).append(a)
    runs=[]; previous=None
    for i,group in sorted(by_index.items()):
        centers={(a['candidate_tonic_pc'],m) for a in group for m in a['tonic_modes']}
        if len(centers)!=1:
            previous=None;continue
        center=next(iter(centers))
        # Never infer continuity across a large unobserved inter-frame gap.
        split=previous is None or any(frames[j+1]['span'][0]-frames[j]['span'][1]>ppq
                                      for j in range(previous,i))
        if split or not runs or runs[-1]['center']!=center:
            runs.append({'center':center,'arrivals':[],'new_block':split})
        runs[-1]['arrivals'].append({'arrival_index':i,'tick':frames[i]['span'][0],
            'anchor_index':min(a['anchor_index'] for a in group),'evidence':group,
            'frame':frame_evidence(frames,i)})
        previous=i
    return runs


def tonal_region_paths(frames, ppq, formal_boundaries=()):
    """Compare consecutive arrival-anchored centers.

    ``formal_boundaries`` is an optional explicit parameter: declared
    formal boundaries as frame indices (the index of the first frame
    of the following region, as in the kernel's
    ``align_form_boundaries``).  The default ``()`` reproduces the
    historical behaviour exactly (``detectors.py`` calls without it);
    no form is ever inferred here.  With declared boundaries, each
    comparison publishes its ``juxtaposition`` verdict and a work-level
    ``form_alignment`` field aligns *all* region-change indices of the
    work on the declared boundaries through the kernel operation.
    """
    if ppq<=0:raise ValueError('Positive PPQ required')
    declared=_formal_boundary_indices(formal_boundaries)
    runs=arrival_runs(frames,list(cadential_arrivals(frames)),ppq)
    region_boundaries=[]
    for j in range(1,len(runs)):
        old,new=runs[j-1:j+1]
        if new['new_block'] or old['center']==new['center']:continue
        a,b=old['arrivals'][-1],new['arrivals'][0]
        following_run=runs[j+1] if j+1<len(runs) else None
        future=following_run if following_run and not following_run['new_block'] else None
        # Count unique arrival dates, not repeated readings of the same event.
        repeat=len(new['arrivals'])>1
        returns=bool(future and future['center']==old['center'])
        outcome=('repeated_target_then_reference_return' if repeat and returns else
                 'repeated_target_support' if repeat else
                 'single_target_then_reference_return' if returns else 'single_target_unresolved')
        if a['arrival_index']<=b['anchor_index']:
            boundary=compare_boundary(frames,a['arrival_index'],b['anchor_index'],old['center'],new['center'],ppq,formal_boundaries=declared)
            if boundary.get('status')=='observed':
                region_boundaries.append(b['anchor_index']+1)
        else:
            boundary={'status':'overlapping_arrivals','dual_roles':[],'chromatic_junctions':[],'gap_boundaries':[]}
            if declared:
                boundary.update({'formal_boundaries':list(declared),
                                 'juxtaposition':'not_evaluated_overlapping_arrivals'})
        end=new['arrivals'][-1]['arrival_index']
        evidence_end=following_run['arrivals'][0]['arrival_index'] if following_run else end
        row={'relation':'tonal_installation_comparison','span_ticks':[a['tick'],frames[evidence_end]['span'][1]],
                'destination_support_span_ticks':[b['tick'],frames[end]['span'][1]],
                'reference_center':{'pc':old['center'][0],'mode':old['center'][1]},
                'destination_center':{'pc':new['center'][0],'mode':new['center'][1]},
                'reference_arrival':a,'destination_arrivals':new['arrivals'],
                'destination_arrival_count':len(new['arrivals']),
                'destination_arrival_span_ticks':new['arrivals'][-1]['tick']-b['tick'],
                'next_distinct_arrival':future['arrivals'][0] if future else None,
                'next_arrival_across_block':following_run['arrivals'][0] if following_run and not future else None,
                'continuation_evidence':outcome,'boundary_evidence':boundary,
                'third_related_centers':third_geometry({'root_pc':old['center'][0],'mode':old['center'][1]},
                    {'root_pc':new['center'][0],'mode':new['center'][1]}),
                'installation_degree_and_modulation':'not_established'}
        if declared:
            row['formal_boundaries']=list(declared)
            row['reference_arrival_tick']=a['tick']
            row['first_destination_arrival_tick']=b['tick']
            row['form_alignment']=_align_form_boundaries(tuple(region_boundaries),declared)
        yield row
