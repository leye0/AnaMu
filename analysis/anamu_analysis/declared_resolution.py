"""Written singleton-line evidence at contiguous declared dominant boundaries.

A melody alone can witness one tendency, not an accompaniment or voice
assignment. Written and concert interval coordinates are both preserved.
Nonadjacent structural dependencies are not projected into voice-leading.
"""
from collections import Counter, defaultdict
from .jazz_idioms import normalized_scopes, dominant_destination_route
from .pitch_coordinates import spelled_interval


def declared_resolution_context(score,symbols):
    lookup={n['id']:n for n in score['notes']}
    by_id={s['direction_index']:s for s in symbols}
    result=[]
    for (part,staff),rows in normalized_scopes(symbols,score['end_tick']):
        for a,b in zip(rows,rows[1:]):
            route=dominant_destination_route(a,b)
            if not route or b['quality'] not in ('major_quality','minor_quality'):continue
            ai,bi=a['direction_indices'][-1],b['direction_indices'][0]
            t=b['span_ticks'][0]
            src=[f for f in by_id[ai]['frame_comparisons'] if f['span_ticks'][1]==t]
            dst=[f for f in by_id[bi]['frame_comparisons'] if f['span_ticks'][0]==t]
            row={'part':part,'staff':staff,'direction_indices':[ai,bi],
                 'boundary_tick':t,'route':route,'target_pc':b['root_pc'],
                 'target_quality':b['quality'],'motions':[],
                 'source_frame_index':src[0]['frame_index'] if len(src)==1 else None,
                 'destination_frame_index':dst[0]['frame_index'] if len(dst)==1 else None,
                 'status':'boundary_frames_unavailable','voicing_certified':False}
            result.append(row)
            if len(src)!=1 or len(dst)!=1:continue
            x,y=src[0],dst[0]
            if x['frame_index']+1!=y['frame_index'] and x['frame_index']!=y['frame_index']:
                row['status']='noncontiguous_frames';continue
            left,right=defaultdict(list),defaultdict(list)
            for f,groups in ((x,left),(y,right)):
                for n in f['notes']:
                    groups[tuple(lookup[n['note_id']]['line']) if isinstance(lookup[n['note_id']]['line'],list) else lookup[n['note_id']]['line']].append(n)
            root=b['root_pc']
            third=(root+(4 if b['quality']=='major_quality' else 3))%12
            # Guide PCs of ordinary dominant and subV are enharmonically
            # shared; the role here is relative to the destination.
            specs={(root-1)%12:('leading_tone',root,1),(root+5)%12:('seventh_tendency',third,-1 if b['quality']=='major_quality' else -2)}
            for line,ns in left.items():
                for n in ns:
                    pc=n['written_pitch']['key']%12
                    if pc not in specs:continue
                    role,goal,move=specs[pc]
                    ev={'source_note_id':n['note_id'],'line':line,'role':role,
                        'source_written_pitch':n['written_pitch'],'expected_destination_pc':goal,
                        'expected_signed_semitones':move,'status':'ambiguous_or_missing_singleton_line'}
                    row['motions'].append(ev)
                    if len(ns)!=1 or len(right[line])!=1:continue
                    z=right[line][0]
                    wi=spelled_interval(n['written_pitch'],z['written_pitch'])
                    ci=spelled_interval(n['concert_pitch'],z['concert_pitch'])
                    ok=wi['semitones']==move and ci['semitones']==move and z['written_pitch']['key']%12==goal
                    # Written member checks are literal to each declaration.
                    member=n['status']=='written_member' and z['status']=='written_member'
                    ev.update(destination_note_id=z['note_id'],destination_written_pitch=z['written_pitch'],
                              written_interval=wi,concert_interval=ci,
                              source_member_status=n['status'],destination_member_status=z['status'],
                              status='compatible_written_tendency' if ok and member else
                                  'chromatic_tendency_other_spelling_or_membership' if ok else
                                  'retained_pitch' if wi['semitones']==0 and ci['semitones']==0 else 'other_motion')
            witnessed={m['role'] for m in row['motions'] if m['status']=='compatible_written_tendency'}
            row['status']='both_guide_tendencies' if len(witnessed)==2 else 'one_guide_tendency' if witnessed else (
                'no_guide_tendency' if row['motions'] else 'no_source_guide_in_boundary_frame')
    return result


def summarize_declared_resolutions(rows):
    return {'boundary_count':len(rows),'boundary_status_counts':dict(Counter(r['status'] for r in rows)),
            'motion_status_counts':dict(Counter(m['status'] for r in rows for m in r['motions'])),
            'examples':[r for r in rows if r['status'] in ('one_guide_tendency','both_guide_tendencies')][:5]}
