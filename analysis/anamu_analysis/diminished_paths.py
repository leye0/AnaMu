"""Symmetric diminished readings, extended arrivals and bounded later evidence."""
from collections import defaultdict
from .chromatic_relations import diminished_relations
from .jazz_voicings import chord_candidates
from .harmonic_paths import DESTINATIONS, MAX_ANCHORS, harmonic_anchors, dominant_edge


def _frame(anchor, notes):
    parts = defaultdict(list)
    for uid in anchor['note_ids']:
        n = notes[uid]
        parts[(n['track'], n['channel'])].append(n['midi_key'])
    return {'keys': anchor['keys'], 'lines': {
        f'track:{t}:channel:{c}': v[0] for (t,c),v in parts.items() if len(v)==1}}


def _arrival(anchor, target):
    if anchor is None:
        return []
    rows = []
    for c in chord_candidates(anchor['keys']):
        if c['root_pc']!=target or c['quality'] not in DESTINATIONS or not c['root_present']:
            continue
        if not c['missing_core_intervals']:
            rows.append(dict(c, arrival_evidence='complete_core'))
        elif c['quality'] in ('major_triad','minor_triad') and c['missing_core_intervals']==[7]:
            rows.append(dict(c, arrival_evidence='root_third_without_fifth'))
    return rows


def diminished_paths(features, paths, confirmation_quarters=32):
    """Retain all four readings and distinguish arrival from later support.

    A second, dyad-inclusive anchor view makes incomplete tonic arrivals
    observable without changing the three-class harmonic path contract.
    Later evidence is bounded by the first gap exceeding the anchor horizon.
    """
    if confirmation_quarters <= 0:
        raise ValueError('Positive confirmation horizon required')
    if paths['status']!='observed':
        return {'status':'blocked_harmonic_paths','relations':[]}
    anchors = harmonic_anchors(features, min_pitch_classes=2)
    if len(anchors)>MAX_ANCHORS:
        return {'status':'blocked_anchor_budget','anchor_count':len(anchors),'relations':[]}
    notes = {n['id']:n for n in features['notes']}
    ppq = features['ticks_per_quarter']
    horizon = paths['max_gap_quarters']*ppq
    frames = [_frame(a, notes) for a in anchors]
    edges = [dominant_edge(a,b) if b['tick']-a['tick']<=horizon else None
             for a,b in zip(anchors,anchors[1:])]
    results = []
    for i, (a, frame) in enumerate(zip(anchors, frames)):
        previous = frames[i-1] if i and a['tick']-anchors[i-1]['tick']<=horizon else None
        following = anchors[i+1] if i+1<len(anchors) and anchors[i+1]['tick']-a['tick']<=horizon else None
        after = frames[i+1] if following else None
        # Common-tone neighbor requires complete coattack partition evidence.
        def complete(f):
            return f is not None and len(f['lines'])==len(f['keys'])
        base = diminished_relations(previous if complete(previous) and complete(frame) and complete(after) else None,
                                    frame, after)
        if not base:
            continue
        rows = []
        for reading in base:
            if reading['relation']!='diminished_leading_tone_reading':
                rows.append(reading)
                continue
            target = reading['target_pc']
            arrivals = _arrival(following, target)
            later = []
            if following:
                for j in range(i+1,len(anchors)-1):
                    x,y = anchors[j:j+2]
                    if y['tick']-x['tick']>horizon or y['tick']-a['tick']>confirmation_quarters*ppq:
                        break
                    edge = edges[j]
                    if edge and edge['relation']=='ordinary_fifth' and edge['target_root_pc']==target:
                        roles = [c for c in _arrival(y,target) if c['bass_is_root']]
                        if roles:
                            later.append({'source_tick':x['tick'],'target_tick':y['tick'],
                                          'source_note_ids':x['note_ids'],'target_note_ids':y['note_ids'],
                                          'arrival_candidates':roles})
            rows.append(dict(reading, extended_arrival_candidates=arrivals,
                             later_fifth_arrivals=later,
                             extended_support=('target_and_tendency' if arrivals and reading['leading_tone_up_lines'] else
                                               'target_collection_only' if arrivals else 'target_not_observed')))
        results.append({'kind':'diminished_extended_path','span_ticks':[a['tick'],following['tick'] if following else a['tick']],
                        'source_anchor':a,'following_anchor':following,'readings':rows,
                        'confirmation_quarters':confirmation_quarters,
                        'source_lines':frame['lines'],'following_lines':after['lines'] if after else None})
    return {'status':'observed','anchor_count':len(anchors),'min_pitch_classes':2,
            'confirmation_quarters':confirmation_quarters,'relations':results}
