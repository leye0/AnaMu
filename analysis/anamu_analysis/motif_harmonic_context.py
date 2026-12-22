"""Compare motivic appuis against independent backgrounds and arrival evidence."""
from bisect import bisect_right
from collections import Counter, defaultdict
from fractions import Fraction
from .melodic_harmony import _readings, _describe


def family_anchor_pairs(report):
    """Reference-to-member comparisons, no new family search."""
    for family in report.get('families') or []:
        a=family['occurrences'][family['reference_member_index']]
        for i,b in enumerate(family['occurrences']):
            if i==family['reference_member_index'] or set(a['note_ids'])&set(b['note_ids']):continue
            yield dict(source=['family',report['axis'],family['family_index'],i],
                       pairs=list(zip(a['note_ids'],b['note_ids'])))


def rewrite_anchor_pairs(report, source):
    # Partial (blocked) rewrite reports still carry retained relations;
    # their anchors remain usable evidence, marked by the source status.
    for i,row in enumerate(report.get('relations') or []):
        yield dict(source=[source,report.get('axis'),i],
                   pairs=[(a['reference_id'],a['response_id']) for a in row['anchors']])


def entry_anchor_pairs(answers):
    if answers.get('status')!='observed':return
    for i,row in enumerate(answers['relations']):
        for j,c in enumerate(row['comparisons']):
            yield dict(source=['reference_answer',i,j],
                       pairs=list(zip(c['reference_note_ids'],c['response_note_ids'])))


def compare_motif_harmony(comparisons, notes, frames, line_by_id, arrivals=(), episodes=(), pair_arrivals=(),
                          destination_horizon_ticks=480, max_pairs=60000,
                          max_links=120000, max_slices=200000):
    """Compare full corresponding gates on a common fractional gate coordinate.

    The target source line is excluded from its background. All observed
    pitches remain in the full sonority. Frame absence is distinct from an
    observed empty background. No chord or tonic is imposed on a dyad.
    """
    if min(max_pairs,max_links,max_slices)<1 or destination_horizon_ticks<0:
        raise ValueError('invalid harmonic comparison bounds')
    notes={n['id']:n for n in notes}
    frames=sorted(frames,key=lambda f:f['span'][0])
    starts=[f['span'][0] for f in frames]
    if any(a['span'][1]>b['span'][0] for a,b in zip(frames,frames[1:])):
        return dict(status='blocked',reason='overlapping_frames')
    ep_by_note=defaultdict(list)
    for i,e in enumerate(episodes):
        for role in e.get('candidates',[]):
            uid=role.get('patient_note_id')
            if uid is not None:ep_by_note[uid].append((i,role))
    arrival_rows=sorted(enumerate(arrivals),key=lambda p:p[1]['arrival_tick'])
    aticks=[a['arrival_tick'] for _,a in arrival_rows]
    cp_by_note=defaultdict(list)
    for i,v in enumerate(pair_arrivals):
        for phase_index,phase in enumerate(v['phases']):
            for uid in phase['note_ids']:
                cp_by_note[uid].append(dict(arrival_index=i,tick=v['arrival_tick'],
                    phase='prearrival' if phase_index==0 else 'arrival',
                    lines=v['lines'],arrival_pitch_class=v['arrival_pitch_class'],
                    registered_intervals=v['registered_intervals'],moves_semitones=v['moves_semitones']))
    profiles={};contexts=[];reading_cache={};slice_count=0;skipped_pairs=0
    def role_readings(keys,n):
        if len({k%12 for k in keys})<2:return []
        key=tuple(keys)
        if key not in reading_cache:reading_cache[key]=_readings(keys)
        return [dict(root_pc=c['root_pc'],quality=c['quality'],relative_pc=d['relative_pc'],
                    role=d['role'],pitch_class_in_background=d['pitch_class_in_background'])
                for c in reading_cache[key] for d in _describe(c,keys,[n])['notes']]
    def frame_at(t):
        i=bisect_right(starts,t)-1
        return i if i>=0 and t<frames[i]['span'][1] else None
    def profile(uid):
        if uid in profiles:return profiles[uid]
        n=notes[uid];line=line_by_id[uid];a,b=n['onset_tick'],n['release_tick']
        if b<=a:raise ValueError('nonpositive gate')
        i=max(0,bisect_right(starts,a)-1)
        cuts={a,b}
        while i<len(frames) and frames[i]['span'][0]<b:
            cuts.update(t for t in frames[i]['span'] if a<t<b);i+=1
        ordered=sorted(cuts);slices=[]
        for x,y in zip(ordered,ordered[1:]):
            fi=frame_at(x)
            if fi is None:
                slices.append(dict(span_ticks=[x,y],frame_index=None,status='frame_unavailable'));continue
            f=frames[fi]
            if n.get('source_event_id',uid) not in f['ids']:
                slices.append(dict(span_ticks=[x,y],frame_index=fi,status='target_not_in_frame'));continue
            if any(u not in notes or u not in line_by_id for u in f['ids']):
                slices.append(dict(span_ticks=[x,y],frame_index=fi,status='unresolved_frame_members'));continue
            bg=[u for u in f['ids'] if line_by_id[u]!=line]
            keys=sorted(k for u in bg for k in ([notes[u]['midi_key']] if 'midi_key' in notes[u] else notes[u]['midi_keys']))
            slices.append(dict(span_ticks=[x,y],frame_index=fi,status='observed',background_note_ids=bg,
                background_keys=keys,background_pcs=sorted({k%12 for k in keys}),
                relative_background_pcs=sorted({(k-n['midi_key'])%12 for k in keys}),
                bass_key=min(keys) if keys else None,
                target_minus_bass_pc=(n['midi_key']-min(keys))%12 if keys else None,
                chord_roles=role_readings(keys,n),
                full_sonority_pcs=sorted({k%12 for k in f['keys']})))
        eps=[dict(episode_index=i,role=r['role'],resolution_note_id=r.get('resolution_note_id'),
                  partner_line=r.get('partner_line')) for i,r in ep_by_note[uid]]
        lo=bisect_right(aticks,a-1);hi=bisect_right(aticks,b+destination_horizon_ticks)
        dest=[dict(arrival_index=i,tick=v['arrival_tick'],offset_from_attack_ticks=v['arrival_tick']-a,
                   position='during_gate' if v['arrival_tick']<b else 'at_or_after_release',
                   candidate_tonic_pc=v['relation'].get('candidate_tonic_pc'),
                   relative_target_pc=(v['relation']['candidate_tonic_pc']-n['midi_key'])%12 if v['relation'].get('candidate_tonic_pc') is not None else None,
                   relation=v['relation']['relation']) for i,v in arrival_rows[lo:hi]]
        ix=len(contexts);profiles[uid]=ix
        contexts.append(dict(context_index=ix,note_id=uid,line=line,pitch=n['midi_key'],span_ticks=[a,b],
                             slices=slices,ornament_candidates=eps,arrival_candidates=dest,
                             contrapuntal_arrival_candidates=cp_by_note[uid]))
        return ix
    def fractional(s,c):return Fraction(s-c['span_ticks'][0],c['span_ticks'][1]-c['span_ticks'][0])
    def rat(x):return [x.numerator,x.denominator]
    pair_index={};pairs=[];rows=[];counts=Counter();links=0
    def blocked(reason):return dict(status='blocked',reason=reason,max_pairs=max_pairs,max_links=max_links,max_slices=max_slices,
        pair_count=len(pairs),context_count=len(contexts),comparison_count=len(rows),
        link_count=links,slice_count=slice_count,unresolved_pair_uses=skipped_pairs,counts=dict(counts),contexts=contexts,pairs=pairs,comparisons=rows,
        destination_horizon_ticks=destination_horizon_ticks,
        limits=['target line excluded; dyads do not imply chord roots; candidate readings not unique functions',
                'gate fractions compare corresponding normalized times, not a continuous time map',
                'relative support is normalized to each target pitch, not evidence of harmonic equivalence under inversion',
                'D02 patient roles, exact pair-arrival membership and nearby harmonic arrival candidates are distinct evidence, not inferred destination or phrase closure'])
    for row in comparisons:
        indices=[]
        for u,v in row['pairs']:
            if u==v:continue
            if u not in notes or v not in notes or u not in line_by_id or v not in line_by_id:
                skipped_pairs+=1;continue
            key=(u,v)
            if key not in pair_index:
                if len(pairs)>=max_pairs:return blocked('pair_budget')
                ai,bi=profile(u),profile(v);a,b=contexts[ai],contexts[bi]
                cuts=sorted({fractional(t,c) for c in (a,b) for s in c['slices'] for t in s['span_ticks']})
                slices=[]
                for x,y in zip(cuts,cuts[1:]):
                    sa=next(i for i,s in enumerate(a['slices']) if fractional(s['span_ticks'][0],a)<=x<fractional(s['span_ticks'][1],a))
                    sb=next(i for i,s in enumerate(b['slices']) if fractional(s['span_ticks'][0],b)<=x<fractional(s['span_ticks'][1],b))
                    p,q=a['slices'][sa],b['slices'][sb]
                    if p['status']!='observed' or q['status']!='observed':kind='unavailable'
                    elif bool(p['background_keys'])!=bool(q['background_keys']):kind='background_presence_change'
                    elif not p['background_keys']:kind='both_without_background'
                    elif p['relative_background_pcs']!=q['relative_background_pcs'] or p['target_minus_bass_pc']!=q['target_minus_bass_pc']:kind='relative_pitch_class_or_bass_change'
                    elif [k-a['pitch'] for k in p['background_keys']]!=[k-b['pitch'] for k in q['background_keys']]:kind='relative_register_change_only'
                    else:kind='same_relative_background'
                    def roles(s):return {(r['quality'],r['relative_pc'],r['role']) for r in s.get('chord_roles',[])}
                    rp,rq=roles(p),roles(q)
                    role_state=('unavailable' if not rp or not rq else 'same_role_candidates' if rp==rq else 'overlapping_role_candidates' if rp&rq else 'different_role_candidates')
                    slices.append(dict(gate_fraction=[rat(x),rat(y)],context_slice_indices=[sa,sb],kind=kind,role_state=role_state))
                    counts[kind]+=1;counts[role_state]+=1
                slice_count+=len(slices)
                if slice_count>max_slices:return blocked('slice_budget')
                ix=len(pairs);pair_index[key]=ix
                da={d['relative_target_pc'] for d in a['arrival_candidates'] if d['relative_target_pc'] is not None}
                db={d['relative_target_pc'] for d in b['arrival_candidates'] if d['relative_target_pc'] is not None}
                destination_state=('unavailable_on_one_or_both_sides' if not da or not db else
                    'same_relative_target_candidates' if da==db else 'overlapping_relative_target_candidates' if da&db else 'different_relative_target_candidates')
                counts[destination_state]+=1
                counts['pairs_with_contrapuntal_arrival_participant']+=bool(a['contrapuntal_arrival_candidates'] or b['contrapuntal_arrival_candidates'])
                pairs.append(dict(pair_index=ix,note_ids=[u,v],context_indices=[ai,bi],slices=slices,
                    destination_state=destination_state,
                    same_registered_pitch=a['pitch']==b['pitch'],pitch_difference=b['pitch']-a['pitch']))
            indices.append(pair_index[key]);links+=1
            if links>max_links:return blocked('link_budget')
        if indices:rows.append(dict(source=row['source'],pair_indices=indices))
    return dict(status='observed',pair_count=len(pairs),context_count=len(contexts),comparison_count=len(rows),
                link_count=links,slice_count=slice_count,unresolved_pair_uses=skipped_pairs,counts=dict(counts),contexts=contexts,pairs=pairs,comparisons=rows,
                destination_horizon_ticks=destination_horizon_ticks,
                limits=['target line excluded; dyads do not imply chord roots; candidate readings not unique functions',
                        'gate fractions compare corresponding normalized times, not a continuous time map',
                        'relative support is normalized to each target pitch, not evidence of harmonic equivalence under inversion',
                        'D02 patient roles, exact pair-arrival membership and nearby harmonic arrival candidates are distinct evidence, not inferred destination or phrase closure'])


def summarize_motif_harmony(report):
    return {k:v for k,v in report.items() if k not in ('contexts','pairs','comparisons')}


def written_harmonic_inputs(spines):
    """Keep chord event IDs for the frame and member IDs for selected anchors."""
    from .grouped_entry_relations import attack_positions
    notes={};lines={}
    for line,events in spines.items():
        for n in events:
            notes[n['id']]=n;lines[n['id']]=line
        for group in attack_positions(events):
            for n in group:notes[n['id']]=n;lines[n['id']]=line
    return list(notes.values()),lines


def frame_arrivals(segments):
    from .cadential_relations import cadential_arrivals
    return [dict(arrival_tick=segment[r['arrival_index']]['span'][0],relation=r,
                 anchor_span_ticks=segment[r['anchor_index']]['span'],
                 arrival_span_ticks=segment[r['arrival_index']]['span'])
            for segment in segments for r in cadential_arrivals(segment)]
