"""Written singleton-line evidence at contiguous declared dominant boundaries.

A melody alone can witness one tendency, not an accompaniment or voice
assignment. Written and concert interval coordinates are both preserved.
Nonadjacent structural dependencies are not projected into voice-leading.

Beyond the immediate destination frame, a bounded deferred destination may
be cited only while frames under the same destination symbol remain
contiguous on the same singleton line and the pitch is retained; the first
pitch change there is the destination. The walk stops explicitly at the
first contiguity break, line/staff change, non-singleton line, or the end
of the destination symbol. Immediate behaviour remains unchanged and
takes priority over any deferred reading.
"""
from collections import Counter, defaultdict
from .jazz_idioms import normalized_scopes, dominant_destination_route
from .pitch_coordinates import spelled_interval


def declared_resolution_context(score,symbols):
    lookup={n['id']:n for n in score['notes']}
    by_id={s['direction_index']:s for s in symbols}
    def line_of(note):
        raw=lookup[note['note_id']]['line']
        return tuple(raw) if isinstance(raw,list) else raw
    def singleton_in(frame,line):
        rows=[nn for nn in frame['notes'] if line_of(nn)==line]
        return (rows[0] if len(rows)==1 else None),rows
    def deferred_destination(n,line,x,frames_b,y,goal,move,source_singleton):
        record={'source_note_id':n['note_id'],'source_span_ticks':list(x['span_ticks']),
                'source_frame_index':x['frame_index'],'line':line,
                'destination_note_id':None,'destination_span_ticks':None,
                'destination_frame_index':None,'intermediate_frame_indices':[],
                'written_interval':None,'concert_interval':None,'timing':None,
                'status':'unavailable_line','reason':'source_line_not_singleton',
                'expected_destination_pc':goal,'expected_signed_semitones':move,
                'source_member_status':n['status'],'destination_member_status':None}
        if not source_singleton:return record
        cur,rows=singleton_in(y,line)
        if cur is None:
            record['reason']=('destination_line_not_singleton' if rows
                              else 'destination_line_absent');return record
        pos=next(k for k,f in enumerate(frames_b) if f['frame_index']==y['frame_index'])
        retained=[];prev=y
        while True:
            wi=spelled_interval(n['written_pitch'],cur['written_pitch'])
            ci=spelled_interval(n['concert_pitch'],cur['concert_pitch'])
            if wi['semitones']!=0 or ci['semitones']!=0:
                timing='immediate' if not retained else 'deferred'
                compatible=(wi['semitones']==move and ci['semitones']==move
                    and cur['written_pitch']['key']%12==goal
                    and n['status']=='written_member' and cur['status']=='written_member')
                record.update(destination_note_id=cur['note_id'],
                    destination_span_ticks=list(prev['span_ticks']),
                    destination_frame_index=prev['frame_index'],
                    intermediate_frame_indices=retained,written_interval=wi,
                    concert_interval=ci,timing=timing,
                    reason='first_pitch_change_on_singleton_line',
                    status=timing if compatible else 'other_motion',
                    destination_member_status=cur['status'])
                return record
            retained.append(prev['frame_index'])
            if pos+1>=len(frames_b):
                record.update(status='constant_pitch',reason='destination_symbol_end');break
            nxt=frames_b[pos+1]
            if (nxt['frame_index']!=prev['frame_index']+1
                    or nxt['span_ticks'][0]!=prev['span_ticks'][1]):
                record.update(status='constant_pitch',reason='noncontiguous_frames');break
            cur,rows=singleton_in(nxt,line)
            if cur is None:
                record.update(status='constant_pitch',
                    reason='destination_line_not_singleton' if rows
                    else 'destination_line_absent');break
            prev=nxt;pos+=1
        last,_=singleton_in(prev,line)
        record.update(destination_note_id=last['note_id'],
            destination_span_ticks=list(prev['span_ticks']),
            destination_frame_index=prev['frame_index'],
            intermediate_frame_indices=retained[:-1],
            written_interval=spelled_interval(n['written_pitch'],last['written_pitch']),
            concert_interval=spelled_interval(n['concert_pitch'],last['concert_pitch']),
            destination_member_status=last['status'])
        return record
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
                    if len(ns)!=1 or len(right[line])!=1:
                        ev['deferred_motion']=deferred_destination(
                            n,line,x,by_id[bi]['frame_comparisons'],y,goal,move,len(ns)==1)
                        continue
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
                    ev['deferred_motion']=deferred_destination(
                        n,line,x,by_id[bi]['frame_comparisons'],y,goal,move,True)
            witnessed={m['role'] for m in row['motions'] if m['status']=='compatible_written_tendency'}
            row['status']='both_guide_tendencies' if len(witnessed)==2 else 'one_guide_tendency' if witnessed else (
                'no_guide_tendency' if row['motions'] else 'no_source_guide_in_boundary_frame')
    return result


def summarize_declared_resolutions(rows):
    deferred=[]
    for r in rows:
        for m in r['motions']:
            dm=m.get('deferred_motion')
            if dm:deferred.append((r,m,dm))
    return {'boundary_count':len(rows),'boundary_status_counts':dict(Counter(r['status'] for r in rows)),
            'motion_status_counts':dict(Counter(m['status'] for r in rows for m in r['motions'])),
            'deferred_motion_status_counts':dict(Counter(dm['status'] for _,_,dm in deferred)),
            'deferred_tendency_examples':[
                {'direction_indices':r['direction_indices'],'boundary_tick':r['boundary_tick'],
                 'role':m['role'],'status':dm['status'],'timing':dm['timing'],
                 'source_note_id':dm['source_note_id'],'destination_note_id':dm['destination_note_id'],
                 'source_span_ticks':dm['source_span_ticks'],
                 'destination_span_ticks':dm['destination_span_ticks'],
                 'source_frame_index':dm['source_frame_index'],
                 'destination_frame_index':dm['destination_frame_index'],
                 'intermediate_frame_indices':dm['intermediate_frame_indices'],
                 'written_interval':dm['written_interval'],'concert_interval':dm['concert_interval']}
                for r,m,dm in deferred if dm['status']=='deferred'][:5],
            'examples':[r for r in rows if r['status'] in ('one_guide_tendency','both_guide_tendencies')][:5]}
