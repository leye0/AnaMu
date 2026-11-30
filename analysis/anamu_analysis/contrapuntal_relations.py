"""Line relations under explicitly limited chromatic contrapuntal conventions.

Frames carry pitches and note identities in corresponding lines. No voice
separation, score spelling, perceived meter or historical style is inferred.
"""
from __future__ import annotations

from itertools import combinations

from .voice_leading import step

# Fourths against the bass, seconds, sevenths and the tritone are treated as
# dissonant only in this declared conventional bass-relative model.
BASS_CONSONANT = {0, 3, 4, 7, 8, 9}


def grid_position(tick, ticks_per_quarter, signatures):
    """Position relative to the latest unambiguous encoded meter origin."""
    active = [s for s in signatures if s['tick'] <= tick]
    if not active or ticks_per_quarter <= 0:
        return None
    origin = max(s['tick'] for s in active)
    values = {(s['numerator'], s['denominator']) for s in active if s['tick']==origin}
    if len(values)!=1:
        return None
    numerator, denominator = next(iter(values))
    if numerator <= 0 or denominator <= 0:
        return None
    unit = ticks_per_quarter * 4
    position = ((tick-origin)*denominator) % (unit*numerator)
    return {'signature':[numerator,denominator], 'origin_tick':origin,
            'notated_beat_number':position//unit+1,
            'on_encoded_beat':position%unit==0, 'on_encoded_measure_start':position==0,
            'subdivision_fraction':[position%unit,unit]}


def line_pairs(before, after):
    """Classify movement, repeated perfect classes and crossings, not faults."""
    a,b = before.get('lines'),after.get('lines')
    if not a or not b:
        return []
    ids1,ids2 = before.get('line_note_ids') or {},after.get('line_note_ids') or {}
    result=[]
    for x,y in combinations(sorted(a.keys() & b.keys()),2):
        dx,dy=b[x]-a[x],b[y]-a[y]
        intervals=[a[y]-a[x],b[y]-b[x]]
        classes=[abs(interval)%12 for interval in intervals]
        if not (dx or dy):
            kind='stationary'
        elif not dx or not dy:
            kind='oblique'
        elif dx*dy<0:
            kind='contrary'
        elif dx==dy:
            kind='parallel_exact'
        else:
            kind='similar'
        held=[line for line in (x,y) if line in ids1 and ids1[line]==ids2.get(line)]
        if kind=='stationary' and len(held)==2:
            continue
        result.append({'lines':[x,y],'moves_semitones':[dx,dy],
                       'signed_vertical_intervals':intervals,'interval_classes':classes,'motion':kind,
                       'same_note_event_lines':held if ids1 and ids2 else None,
                       'strict_order_reversal':intervals[0]*intervals[1]<0,
                       'similar_motion_repeated_perfect_class':bool(dx*dy>0 and
                           classes[0]==classes[1] and classes[0] in (0,7) and intervals[0]*intervals[1]>0)})
    return result


def ornament_relations(previous, current, following, metric=None):
    """Compare held and newly attacked bass-relative dissonances.

    The same 4-3 may be a suspension, appoggiatura, or a sonority in a
    broader harmonic context. These criteria are deliberately not exhaustive.
    """
    frames=(previous,current,following)
    if any(not frame or not frame.get('lines') or not frame.get('line_note_ids') for frame in frames):
        return []
    a,b,c=(frame['lines'] for frame in frames)
    ai,bi,ci=(frame['line_note_ids'] for frame in frames)
    lower=[]
    for lines in (a,b,c):
        basses=[line for line,pitch in lines.items() if pitch==min(lines.values())]
        if len(basses)!=1:
            return []
        lower.append(basses[0])
    if len(set(lower))!=1:
        return []
    bass=lower[0]
    if b[bass]!=c[bass]:
        return []
    result=[]
    for line in sorted((a.keys() & b.keys() & c.keys())-{bass}):
        intervals=[(p[line]-p[bass])%12 for p in (a,b,c)]
        if intervals[0] not in BASS_CONSONANT or intervals[1] in BASS_CONSONANT or intervals[2] not in BASS_CONSONANT:
            continue
        approach,departure=b[line]-a[line],c[line]-b[line]
        if not step(departure) or bi[line]==ci[line]:
            continue
        held=ai[line]==bi[line]
        bass_changed=a[bass]!=b[bass]
        metric_support=None if metric is None else metric['on_encoded_measure_start']
        relation=None
        if held and approach==0 and bass_changed and departure<0:
            relation='prepared_held_suspension_candidate'
        elif not held and approach==0 and bass_changed and departure<0:
            relation='prepared_pitch_reattacked_candidate'
        elif not held and abs(approach)>2 and approach*departure<0:
            relation='leap_approached_appoggiatura_candidate'
        elif not held and not bass_changed and step(approach):
            if approach*departure>0:
                relation='stepwise_passing_dissonance_candidate'
            elif a[line]==c[line]:
                relation='stepwise_neighbor_dissonance_candidate'
        if relation:
            result.append({'relation':relation,'upper_line':line,'bass_line':bass,
                           'interval_classes':intervals,'upper_moves_semitones':[approach,departure],
                           'bass_moves_semitones':[b[bass]-a[bass],c[bass]-b[bass]],
                           'note_ids':[ai[line],bi[line],ci[line]],'same_prepared_note_event':held,
                           'encoded_measure_start':metric_support,'notated_position':metric})
    return result


def two_line_rhythmic_relations(frames):
    """Count independent attacks over a continuously encoded lower-line note.

    Restrict to two distinct source lines; 2:1 is a relationship, not a
    declaration that the passage conforms to all second-species rules.
    """
    i=0
    while i<len(frames):
        frame=frames[i]
        lines,ids=frame.get('lines'),frame.get('line_note_ids')
        if not lines or not ids or len(lines)!=2 or len(set(lines.values()))!=2:
            i+=1
            continue
        bass,upper=sorted(lines,key=lines.get)
        previous=frames[i-1].get('line_note_ids') if i else None
        if previous and previous.get(bass)==ids[bass]:
            i+=1
            continue
        j=i+1
        while j<len(frames):
            current=frames[j]
            current_lines,current_ids=current.get('lines'),current.get('line_note_ids')
            if (not current_lines or not current_ids or current_lines.keys()!=lines.keys()
                    or current_lines[bass]>=current_lines[upper] or current_ids[bass]!=ids[bass]):
                break
            j+=1
        # A line that continues beyond the valid two-line window has not had
        # its entire note observed in this contract.
        next_ids=frames[j].get('line_note_ids') if j<len(frames) else None
        if next_ids and next_ids.get(bass)==ids[bass]:
            i=j
            continue
        upper_events=[]
        last=previous.get(upper) if previous else None
        carried=last==ids[upper]
        for k in range(i,j):
            f=frames[k]
            uid=f['line_note_ids'][upper]
            if uid!=last:
                upper_events.append({'note_id':uid,'frame_index':k,'tick':f['span'][0],
                    'interval_class':(f['lines'][upper]-f['lines'][bass])%12})
            last=uid
        start,end=frame['span'][0],frames[j-1]['span'][1]
        note_span=(frame.get('line_note_spans') or {}).get(bass)
        if not carried and len(upper_events)==2 and note_span == [start,end]:
            second=upper_events[1]['tick']
            yield {'relation':'two_attacks_over_one_lower_note','frame_indices':list(range(i,j)),
                   'bass_line':bass,'upper_line':upper,'bass_note_id':ids[bass],
                   'upper_attacks':upper_events,'span_ticks':[start,end],
                   'equal_halves':2*(second-start)==end-start,
                   'bass_relative_consonance':[event['interval_class'] in BASS_CONSONANT for event in upper_events]}
        i=j
