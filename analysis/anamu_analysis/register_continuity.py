"""Register and exchange candidates on explicit line identities, not inferred voices."""
from collections import defaultdict
from itertools import combinations
from .pair_motion import pair_motion_geometry
from .voice_leading import step


def register_continuity(frames, templates, written_notes=(), horizon=8):
    """Compare literal anchor collections through bounded continuous line paths.

    Source-line octave motion, reciprocal exchange and written-rest relay are
    different observations. No structural voice is assigned to a pitch class.
    An incoming written note attacking strictly before the outgoing note of
    the same class has released is a distinct overlapping relay candidate;
    the overlap is cited in ticks and never merged into one held note.
    """
    readings = defaultdict(list)
    for root in range(12):
        for name, shape in templates.items():
            readings[frozenset((root+d)%12 for d in shape)].append({'root_pc':root,'template':name})
    lookup = {n['id']:n for n in written_notes}
    rests = defaultdict(list)
    for n in written_notes:
        if n['kind']=='rest':rests[n['line']].append(n)
    transfers=[]; exchanges=[]; redistributions=[]; relays=[]; overlapping=[]; exchange_options={}; overlap_options={}
    counts=defaultdict(int)
    def valid(f):
        lines,ids=f.get('lines'),f.get('line_note_ids')
        return bool(lines and ids and lines.keys()==ids.keys() and len(set(ids.values()))==len(ids)
            and set(ids.values())==set(f['ids']) and set(lines.values())==set(f['keys']))
    def evidence(f,line):
        uid=f['line_note_ids'][line];n=lookup.get(uid,{})
        return {'line':line,'id':uid,'key':f['lines'][line],'span_ticks':f['span'],
            'written_pitch':n.get('written_pitch'),'concert_pitch':n.get('concert_pitch'),
            'tie_chain_id':n.get('tie_chain_id'),'part':n.get('part'),'staff':n.get('staff')}
    def trace(run,line):
        out=[]
        for f in run:
            e=evidence(f,line)
            if not out or out[-1]['id']!=e['id']:
                out.append(dict(e,span_ticks=list(e['span_ticks'])))
            else:out[-1]['span_ticks'][1]=f['span'][1]
        return out
    def spelling(a,b):
        p,q=a['concert_pitch'],b['concert_pitch']
        if p is None or q is None or p.get('diatonic') is None or q.get('diatonic') is None:return None
        return q['diatonic']-p['diatonic']==7*((b['key']-a['key'])//12)
    def background(run,excluded):
        common=set.intersection(*(set(f['lines']) for f in run))-set(excluded)
        return [{'line':l,'key':run[0]['lines'][l], 'event_ids':sorted({f['line_note_ids'][l] for f in run}),
                 'same_event':len({f['line_note_ids'][l] for f in run})==1,
                 'same_written_tie_chain':len({lookup.get(f['line_note_ids'][l],{}).get('tie_chain_id') for f in run})==1
                     and all(lookup.get(f['line_note_ids'][l],{}).get('tie_chain_id') is not None for f in run)}
                for l in sorted(common) if len({f['lines'][l] for f in run})==1]
    def context(run):
        x,y=run[0],run[-1];pcs=frozenset(k%12 for k in x['keys'])
        if pcs!=frozenset(k%12 for k in y['keys']) or not readings.get(pcs):return None
        return {'span_ticks':[x['span'][0],y['span'][1]],'outer_pitch_classes':sorted(pcs),
            'outer_readings':readings[pcs], 'outer_bass_keys':[min(x['keys']),min(y['keys'])],
            'surface':[{'span_ticks':f['span'],'keys':f['keys'],'line_note_ids':f['line_note_ids']} for f in run],
            'structural_dependency':'not_established'}
    def rest_at(line,f):
        a,b=f['span'];hits=[n for n in rests[line] if n['onset_tick']<=a and b<=n['release_tick']]
        return hits[0]['id'] if len(hits)==1 else None
    for i,x in enumerate(frames):
        if not valid(x):counts['ambiguous_frames']+=1;continue
        for j in range(i+1,min(len(frames),i+horizon+1)):
            y=frames[j]
            if frames[j-1]['span'][1]!=y['span'][0] or not valid(y):break
            run=frames[i:j+1];ctx=context(run)
            if j==i+1:
                common=x['lines'].keys()&y['lines'].keys()
                for l in sorted(common):
                    a,b=evidence(x,l),evidence(y,l);d=b['key']-a['key']
                    if not d or d%12 or a['id']==b['id']:continue
                    counts['literal_octave_moves']+=1
                    bg=background(run,[l]);row={'relation':'same_source_octave_motion','events':[a,b],
                        'octaves':d//12,'spelled_octave_compatible':spelling(a,b),'stationary_background':bg,
                        'structural_dependency':'not_established'}
                    if ctx and bg and row['spelled_octave_compatible'] is not False:transfers.append({**ctx,**row,'relation':'harmonic_register_transfer_candidate','harmonic_support':'same_exact_collection'})
                    else:redistributions.append(dict(row,harmonic_support='insufficient_anchor_context'))
                if lookup:
                    for l in sorted(x['lines'].keys()-y['lines'].keys()):
                        for m in sorted(y['lines'].keys()-x['lines'].keys()):
                            a,b=evidence(x,l),evidence(y,m);u,v=lookup.get(a['id']),lookup.get(b['id'])
                            if not u or not v or a['key']%12!=b['key']%12:continue
                            t=y['span'][0];r0,r1=rest_at(m,x),rest_at(l,y)
                            if not r0 or not r1 or u['release_tick']!=t or v['onset_tick']!=t or not v['attack']:continue
                            bg=background(run,[l,m]);pc=a['key']%12
                            unique = all(sum(k%12==pc for k in f['lines'].values())==1 for f in (x,y))
                            held = any(z['same_event'] or z['same_written_tie_chain'] for z in bg)
                            row = {'relation':'written_rest_bounded_relay_candidate','events':[a,b],
                                'span_ticks':[x['span'][0],y['span'][1]],'boundary_tick':t,
                                'source_rest_after_id':r1,'target_rest_before_id':r0,'stationary_background':bg,
                                'unique_pitch_class_at_endpoints':unique,'held_background':held,
                                'spelled_octave_compatible':spelling(a,b),
                                'different_parts':u['part']!=v['part'] if u.get('part') is not None and v.get('part') is not None else None,
                                'outer_pitch_classes':[sorted({k%12 for k in f['keys']}) for f in (x,y)],
                                'outer_readings':[readings.get(frozenset(k%12 for k in f['keys']),[]) for f in (x,y)],
                                'harmonic_support':'same_exact_collection' if ctx else 'distinct_or_unclassified_collections',
                                'structural_dependency':'not_established',
                                'interpretation':'rest_bounded_relay_with_held_context' if unique and held and spelling(a,b) is not False else 'ambiguous_relay_or_doubling'}
                            (relays if row['interpretation']=='rest_bounded_relay_with_held_context' else redistributions).append(row)
            if not ctx:continue
            common=set.intersection(*(set(f['lines']) for f in run))
            for l,m in combinations(sorted(common),2):
                a,b=x['lines'][l],x['lines'][m];c,d=y['lines'][l],y['lines'][m]
                if a%12==b%12 or a%12!=d%12 or b%12!=c%12 or (c-a)*(d-b)>=0:continue
                paths=[trace(run,z) for z in (l,m)]
                if any(len(p)<2 or len(p)>5 for p in paths):continue
                if any(len(p)>2 and not (all(step(q['key']-p0['key']) for p0,q in zip(p,p[1:])) and
                    (all(q['key']>p0['key'] for p0,q in zip(p,p[1:])) or all(q['key']<p0['key'] for p0,q in zip(p,p[1:])))) for p in paths):continue
                key=tuple(tuple(e['id'] for e in p) for p in paths)
                bg=background(run,[l,m]);other_doublings=[z for z in sorted((x['lines'].keys()|y['lines'].keys())-{l,m})
                    if any(z in f['lines'] and f['lines'][z]%12 in {a%12,b%12} for f in (x,y))]
                spelled=[spelling(paths[0][0],paths[1][-1]),spelling(paths[1][0],paths[0][-1])]
                row=dict(ctx,relation='reciprocal_voice_exchange_candidate',lines=[l,m],paths=paths,
                    exchange_type='exact_registered_swap' if (a,b)==(d,c) else 'octave_adjusted_swap',
                    exchanged_pitch_classes=[a%12,b%12],pair_motion=pair_motion_geometry([a,b],[c,d]),
                    cross_endpoint_spelling=spelled,
                    stationary_background=bg,other_lines_doubling_exchanged_classes=other_doublings,
                    interpretation='supported_harmonic_exchange_candidate' if bg and not other_doublings and False not in spelled else 'ambiguous_redistribution')
                # A held endpoint can be sampled at multiple surface slices.
                # Preserve the alternatives; prefer the strongest explicit context,
                # then the tightest interval for the representative of one path.
                exchange_options.setdefault(key,[]).append(row)
    for options in exchange_options.values():
        options.sort(key=lambda r:(r['interpretation']!='supported_harmonic_exchange_candidate',
            -sum(z['same_event'] or z['same_written_tie_chain'] for z in r['stationary_background']),
            r['span_ticks'][1]-r['span_ticks'][0],r['span_ticks']))
        row=options[0]
        row['alternative_context_spans']=[{'span_ticks':x['span_ticks'],'interpretation':x['interpretation'],
            'stationary_background':x['stationary_background']} for x in options[1:]]
        (exchanges if row['interpretation']=='supported_harmonic_exchange_candidate' else redistributions).append(row)
    if lookup:
        for i,x in enumerate(frames):
            if not valid(x):continue
            for j in range(i+1,min(len(frames),i+horizon+1)):
                y=frames[j]
                if not valid(y):continue
                run=frames[i:j+1];usable=[f for f in run if valid(f)]
                clean=len(usable)==len(run) and all(p['span'][1]==q['span'][0] for p,q in zip(run,run[1:]))
                for l in sorted(x['lines'].keys()-y['lines'].keys()):
                    for m in sorted(y['lines'].keys()-x['lines'].keys()):
                        a,b=evidence(x,l),evidence(y,m);u,v=lookup.get(a['id']),lookup.get(b['id'])
                        if not u or not v or a['key']%12!=b['key']%12 or a['id']==b['id'] or not v.get('attack'):continue
                        ticks=(u.get('onset_tick'),u.get('release_tick'),v.get('onset_tick'),v.get('release_tick'))
                        if any(t is None for t in ticks):continue
                        if not (u['onset_tick']<v['onset_tick']<u['release_tick']<=v['release_tick']):continue
                        lo=max(u['onset_tick'],v['onset_tick']);hi=min(u['release_tick'],v['release_tick'])
                        if lo>=hi:continue
                        bad=False
                        for f in usable:
                            fs,fe=f['span']
                            if fs<u['release_tick'] and u['onset_tick']<fe and f['line_note_ids'].get(l)!=a['id']:bad=True;break
                            if fs<v['release_tick'] and v['onset_tick']<fe and f['line_note_ids'].get(m)!=b['id']:bad=True;break
                        if bad:continue
                        bg=background(usable,[l,m]);pc=a['key']%12
                        unique=all(sum(k%12==pc for k in f['lines'].values())==1 for f in (x,y))
                        held=any(z['same_event'] or z['same_written_tie_chain'] for z in bg)
                        spelled=spelling(a,b);ctx=context(run) if clean else None
                        supported=clean and unique and held and spelled is not False
                        row={'relation':'written_overlapping_relay_candidate','events':[a,b],
                            'span_ticks':[x['span'][0],y['span'][1]],
                            'overlap_span_ticks':[lo,hi],'overlap_ticks':hi-lo,
                            'incoming_onset_tick':v['onset_tick'],'outgoing_release_tick':u['release_tick'],
                            'source_rest_after_id':rest_at(l,y),'target_rest_before_id':rest_at(m,x),
                            'stationary_background':bg,'unique_pitch_class_at_endpoints':unique,'held_background':held,
                            'run_contiguous_and_valid':clean,'spelled_octave_compatible':spelled,
                            'different_parts':u['part']!=v['part'] if u.get('part') is not None and v.get('part') is not None else None,
                            'outer_pitch_classes':[sorted({k%12 for k in f['keys']}) for f in (x,y)],
                            'outer_readings':[readings.get(frozenset(k%12 for k in f['keys']),[]) for f in (x,y)],
                            'harmonic_support':'same_exact_collection' if ctx else 'distinct_or_unclassified_collections',
                            'structural_dependency':'not_established','single_held_note_inferred':False,
                            'interpretation':'overlapping_relay_with_held_context' if supported else 'ambiguous_overlapping_relay_or_doubling'}
                        overlap_options.setdefault((a['id'],b['id'],l,m),[]).append(row)
        for options in overlap_options.values():
            options.sort(key=lambda r:(r['interpretation']!='overlapping_relay_with_held_context',
                -sum(z['same_event'] or z['same_written_tie_chain'] for z in r['stationary_background']),
                r['span_ticks'][1]-r['span_ticks'][0],r['span_ticks']))
            row=options[0]
            if len(options)>1:
                row['alternative_context_spans']=[{'span_ticks':z['span_ticks'],'interpretation':z['interpretation'],
                    'stationary_background':z['stationary_background']} for z in options[1:]]
            # Supported overlaps also join the written relay candidates counted
            # by existing consumers; ambiguous ones stay redistributions.
            if row['interpretation']=='overlapping_relay_with_held_context':
                overlapping.append(row);relays.append(row)
            else:redistributions.append(row)
    return {'register_transfers':transfers,'voice_exchanges':exchanges,'redistributions':redistributions,
        'written_relay_candidates':relays,'written_overlapping_relay_candidates':overlapping,'counts':dict(counts),'horizon_frames':horizon,
        'structural_voice_identity':'not_established'}
