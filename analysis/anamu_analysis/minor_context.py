"""Parallel-mode contrasts and minor inflections within bounded arrival pairs."""
from .harmonic_paths import harmonic_anchors, MAX_ANCHORS
from .jazz_voicings import SCALES
from .tonal_context import diatonic_roles_for_scale
from .tonal_relations import dominant_roots


FAMILIES = {'major': 'ionian', 'natural_minor': 'aeolian',
            'harmonic_minor': 'harmonic_minor', 'melodic_minor_ascending_collection': 'melodic_minor'}


def _pcs(keys):
    return {k % 12 for k in keys}


def _unconfounded(anchor):
    return (_pcs(anchor['keys']) == _pcs(anchor['active_keys']) and
            min(anchor['active_keys'])%12 == anchor['root_pc'])


def tonic_shapes(anchor, tonic):
    """Exact root-position tonic triad or major/minor tonic seventh."""
    if not _unconfounded(anchor) or anchor['root_pc'] != tonic:
        return []
    rel = {(k-tonic)%12 for k in anchor['keys']}
    templates = {'major': ({0,4,7}, {0,4,7,11}),
                 'minor': ({0,3,7}, {0,3,7,10}, {0,3,7,11})}
    return [mode for mode, shapes in templates.items() if rel in shapes]


def collection_readings(anchor, tonic, mode):
    """Evaluate each scale independently; exact roles are not functions."""
    keys = anchor['keys']
    relative = {(k-tonic)%12 for k in keys}
    families = {}
    for name, scale_name in FAMILIES.items():
        scale = SCALES[scale_name]
        roles = diatonic_roles_for_scale(keys,tonic,scale,allow_omitted_fifth=True)
        families[name] = {'exact_roles': [r for r in roles if 'omitted_fifth_pc' not in r],
                          'seventh_without_fifth_roles': [r for r in roles if 'omitted_fifth_pc' in r],
                          'outside_pitch_classes': sorted((tonic+p)%12 for p in relative-set(scale))}
    labels = []
    if _unconfounded(anchor):
        if mode=='major' and families['natural_minor']['exact_roles'] and families['major']['outside_pitch_classes']:
            labels.append('parallel_natural_minor_role_candidate')
        if mode=='minor':
            if families['natural_minor']['exact_roles']:
                labels.append('natural_minor_role_compatible')
            for pc,label in ((11,'minor_raised_seventh_candidate'),(9,'minor_raised_sixth_candidate')):
                if pc in relative and any(families[n]['exact_roles'] for n in ('harmonic_minor','melodic_minor_ascending_collection')):
                    labels.append(label)
    return {'anchor':anchor,'relative_pitch_classes':sorted(relative),'families':families,
            'labels':labels,'active_pitch_classes_match':_unconfounded(anchor)}


def minor_context(features, max_gap_quarters=4, max_window_quarters=32):
    """Compare adjacent supported arrivals with no contradictory arrival between.

    A first exact tonic-shaped anchor can provisionally bound the first window.
    Other windows need two same-center, same-mode dominant arrivals.
    """
    if max_gap_quarters<=0 or max_window_quarters<=0 or features['ticks_per_quarter']<=0:
        raise ValueError('Positive quarter horizons required')
    anchors = harmonic_anchors(features)
    if len(anchors)>MAX_ANCHORS:
        return {'status':'blocked_anchor_budget','anchor_count':len(anchors),'relations':[]}
    ppq=features['ticks_per_quarter']; gap=max_gap_quarters*ppq; width=max_window_quarters*ppq
    arrivals=[]; windows=[]; previous=None; segment_start=0
    for i, current in enumerate(anchors):
        if i==0 or current['tick']-anchors[i-1]['tick']>gap:
            previous=None; segment_start=i
            continue
        source=anchors[i-1]
        if not _unconfounded(source):
            continue
        roots=[r for r,q in dominant_roots(source['keys']) if q=='seventh' and r==source['root_pc']]
        for root in roots:
            target=(root+5)%12
            for mode in tonic_shapes(current,target):
                event={'anchor_index':i,'source_index':i-1,'target_pc':target,'mode':mode,
                       'source_tick':source['tick'],'target_tick':current['tick'],
                       'source_note_ids':source['note_ids'],'target_note_ids':current['note_ids']}
                arrivals.append(event)
                start=None; prior=None; boundary=None
                if previous and (previous['target_pc'],previous['mode'])==(target,mode):
                    start=previous['anchor_index']; prior=previous; boundary='two_matching_arrivals'
                elif previous is None and mode in tonic_shapes(anchors[segment_start],target):
                    start=segment_start; boundary='initial_tonic_shape_and_arrival'
                if start is not None and current['tick']-anchors[start]['tick']<=width:
                    rows=[collection_readings(a,target,mode) for a in anchors[start:i+1]]
                    windows.append({'kind':'bounded_mode_collection_context','target_pc':target,'mode':mode,
                                    'boundary_support':boundary,'prior_arrival':prior,'closing_arrival':event,
                                    'span_ticks':[anchors[start]['tick'],current['tick']], 'rows':rows})
                previous=event
    return {'status':'observed','anchor_count':len(anchors),'arrival_count':len(arrivals),
            'arrivals':arrivals,'max_gap_quarters':max_gap_quarters,'max_window_quarters':max_window_quarters,
            'relations':windows}
