"""Bounded comparisons of tonal installation and possible junctions.

Arrivals and dual roles are evidence, not inferred region boundaries.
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


def compare_boundary(frames, start, stop, old, new, ppq):
    if stop-start>=MAX_WINDOW_FRAMES or frames[stop]['span'][0]-frames[start]['span'][0]>MAX_WINDOW_QUARTERS*ppq:
        return {'status':'window_budget_exceeded','dual_roles':[], 'chromatic_junctions':[], 'gap_boundaries':[]}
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
    return {'status':'observed','dual_roles':dual,'chromatic_junctions':junctions,'gap_boundaries':gaps,
            'juxtaposition':'not_established_without_formal_boundary'}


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


def tonal_region_paths(frames, ppq):
    if ppq<=0:raise ValueError('Positive PPQ required')
    runs=arrival_runs(frames,list(cadential_arrivals(frames)),ppq)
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
        boundary=compare_boundary(frames,a['arrival_index'],b['anchor_index'],old['center'],new['center'],ppq) if a['arrival_index']<=b['anchor_index'] else {'status':'overlapping_arrivals','dual_roles':[],'chromatic_junctions':[],'gap_boundaries':[]}
        end=new['arrivals'][-1]['arrival_index']
        evidence_end=following_run['arrivals'][0]['arrival_index'] if following_run else end
        yield {'relation':'tonal_installation_comparison','span_ticks':[a['tick'],frames[evidence_end]['span'][1]],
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
