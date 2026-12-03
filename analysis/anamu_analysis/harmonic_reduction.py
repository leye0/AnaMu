"""Evidence-preserving harmonic projections at declared metric scales.

An accumulated collection is not a sounding chord. A repeated registered
attack pattern or a literally invariant vertical collection supports a
conditional anchor; all other windows remain available but unpromoted.
"""
from bisect import bisect_left, bisect_right
from collections import defaultdict
from .formal_relations import attack_profile
from .harmonic_geometry import six_four_geometry
from .six_four_inventory import figure_key
from .tonal_relations import dominant_relation
from .reduction_context import return_network, link_projected_six_fours, held_bass_arpeggio_projections
from .irregular_reduction import irregular_reductions


def metric_reduction(frames, attacks, grid, templates, return_horizon=24, note_keys=None):
    """Frames: disjoint active spans with keys/ids; attacks: (tick,key,id).

    Grid: disjoint explicit (start,end) measures, including partial measures
    if supplied. Preserve whole, half and quarter windows as alternatives.
    No note is discarded, no voice is interpolated, no chord is synthesized.
    """
    frames = sorted(frames, key=lambda f:f['span'])
    attacks = sorted(attacks)
    starts = [f['span'][0] for f in frames]
    ends = [f['span'][1] for f in frames]
    dates = [a[0] for a in attacks]
    grid = sorted(set(tuple(g) for g in grid))
    if any(a>=b for a,b in grid) or any(x[1]>y[0] for x,y in zip(grid,grid[1:])):
        raise ValueError('Reduction grid must be disjoint and positive')
    if any(x['span'][1]>y['span'][0] for x,y in zip(frames,frames[1:])):
        raise ValueError('Reduction frames must be disjoint')
    windows = []
    note_keys = note_keys or {}

    def readings_for(keys):
        pcs={k%12 for k in keys}
        return [{'root_pc':r,'template':name,'lowest_key_interval':(min(keys)-r)%12}
                for r in sorted(pcs) for name,shape in templates.items()
                if pcs=={(r+i)%12 for i in shape}]

    def observe(a,b,level,parent=None):
        index = len(windows)
        span_frames = []
        keys, basses, active_ids = set(), set(), set()
        activity = {}
        for f in frames[bisect_right(ends,a):bisect_left(starts,b)]:
            x,y = max(a,f['span'][0]),min(b,f['span'][1])
            if x>=y:continue
            ps = {k%12 for k in f['keys']}
            keys.update(f['keys']); basses.add(min(f['keys'])); active_ids.update(f['ids'])
            for pc in ps:activity[pc] = activity.get(pc,0)+y-x
            span_frames.append({'span_ticks':[x,y],'keys':f['keys'],'note_ids':f['ids']})
        aa = attacks[bisect_left(dates,a):bisect_left(dates,b)]
        profile = attack_profile(((t,k) for t,k,_ in aa),a)
        pcs = {k%12 for k in keys}
        silence = b-a-sum(f['span_ticks'][1]-f['span_ticks'][0] for f in span_frames)
        complete = sum({k%12 for k in f['keys']}==pcs for f in span_frames)
        readings = readings_for(keys)
        bass = next(iter(basses)) if len(basses)==1 else None
        known_ids = bool(active_ids) and active_ids<=note_keys.keys()
        bass_ids = sorted(uid for uid in active_ids if uid in note_keys and note_keys[uid]==bass)
        held_bass_ids = (sorted(set.intersection(*(set(f['note_ids']) & set(bass_ids) for f in span_frames)))
                         if known_ids and bass is not None and not silence else None)
        # The removed pitch is registered, not the entire pitch class.
        upper = keys-{bass} if bass is not None else set()
        row = {'window_index':index,'span_ticks':[a,b],'level':level,'parent_index':parent,
               'children':[],'keys':sorted(keys),'pitch_classes':sorted(pcs),
               'lowest_registered_keys':sorted(basses),'stable_registered_bass':len(basses)==1,
               'silence_ticks':silence,'class_activity_ticks':activity,
               'surface_frames':span_frames,'active_note_ids':sorted(active_ids),
               'attack_note_ids':[uid for _,_,uid in aa],'attack_profile':profile,
               'complete_literal_frame_count':complete,'exact_collection_readings':readings,
               'repeated_registered_attack_pattern':False,
               'bass_event_ids':bass_ids if known_ids and bass is not None else None,
               'bass_events_covering_window':held_bass_ids,
               'upper_collection_without_registered_bass':sorted({k%12 for k in upper}) if bass is not None else None,
               'upper_exact_readings':readings_for(upper),
               'support':'literal_invariant_collection' if readings and span_frames and not silence
                         and complete==len(span_frames) else 'unresolved'}
        windows.append(row)
        if level<2 and (b-a)%2==0:
            mid=(a+b)//2
            children=[observe(a,mid,level+1,index),observe(mid,b,level+1,index)]
            row['children']=children
            x,y=[windows[j] for j in children]
            # Repetition is registered attack evidence, not inferred voice identity.
            # Carry-in notes are included in both child surface collections.
            if (not silence and x['pitch_classes']==y['pitch_classes']==row['pitch_classes']
                    and len(x['attack_profile'])>=3 and x['attack_profile']==y['attack_profile']):
                row['repeated_registered_attack_pattern']=True
                if row['support']=='unresolved' and readings:
                    row['support']='repeated_registered_attack_projection'
        return index

    roots=[observe(a,b,0) for a,b in grid]
    selected=[]
    def partition(i):
        row=windows[i]
        if row['support']!='unresolved' or row['repeated_registered_attack_pattern'] or not row['children']:
            selected.append(i)
        else:
            for j in row['children']:partition(j)
    for i in roots:partition(i)
    # A supported projection may still have changing bass. Do not treat its
    # lowest ever pitch as a persistent bass or use it in functional edges.
    def eligible(i):
        row=windows[i]
        return row['support']!='unresolved' and row['stable_registered_bass']
    def adjacent(i,j):
        return windows[i]['span_ticks'][1]==windows[j]['span_ticks'][0]
    def projected(i):
        return {'keys':windows[i]['keys'],'lines':None,'span':windows[i]['span_ticks']}
    edges=[]; six_fours=[]; returns=[]; pedal_runs=[]
    run=[]
    def emit_pedal():
        if len(run)<2 or len({tuple(windows[i]['pitch_classes']) for i in run})<2:return
        rows=[windows[i] for i in run]
        ids=[r['bass_event_ids'] for r in rows]
        common=sorted(set.intersection(*(set(x) for x in ids))) if all(x is not None for x in ids) else None
        held=[r['bass_events_covering_window'] for r in rows]
        continuous=sorted(set.intersection(*(set(x) for x in held))) if all(x is not None for x in held) else None
        # A return under a stable bass need not traverse fully classified
        # chords. Only pattern-supported or literal windows entered this run.
        # Keep the unresolved interior rather than promote it to a function.
        returns_under_bass=[]
        for q,right in enumerate(rows):
            differing=False
            for p in range(q-1,max(-1,q-return_horizon-1),-1):
                left=rows[p];same=left['pitch_classes']==right['pitch_classes']
                if same and differing:
                    returns_under_bass.append({'window_indices':[run[p],run[q]],
                        'span_ticks':[left['span_ticks'][0],right['span_ticks'][1]],
                        'collection':left['pitch_classes'],'interior_windows':run[p+1:q],
                        'unresolved_interior_windows':[run[j] for j in range(p+1,q)
                            if rows[j]['support']=='unresolved'],
                        'function':'not_established'})
                differing=differing or not same
        pedal_runs.append({'window_indices':list(run),'span_ticks':[rows[0]['span_ticks'][0],rows[-1]['span_ticks'][1]],
            'registered_bass':rows[0]['lowest_registered_keys'][0],
            'bass_event_ids_by_window':ids,'shared_bass_event_ids':common,
            'continuous_bass_event_ids':continuous,'collection_returns_under_bass':returns_under_bass,
            'changing_full_collections':[r['pitch_classes'] for r in rows],
            'upper_readings_by_window':[r['upper_exact_readings'] for r in rows],
            'pedal_function':'candidate_not_established'})
    for i in selected:
        row=windows[i]
        if not row['stable_registered_bass'] or not (eligible(i) or row['repeated_registered_attack_pattern']):
            emit_pedal();run=[];continue
        if run and (not adjacent(run[-1],i) or windows[run[-1]]['lowest_registered_keys']!=row['lowest_registered_keys']):
            emit_pedal();run=[]
        run.append(i)
    emit_pedal()
    for pos,i in enumerate(selected):
        if not eligible(i):continue
        prev=selected[pos-1] if pos and eligible(selected[pos-1]) and adjacent(selected[pos-1],i) else None
        nxt=selected[pos+1] if pos+1<len(selected) and eligible(selected[pos+1]) and adjacent(i,selected[pos+1]) else None
        if prev is not None:
            a,b=projected(prev),projected(i)
            edges.append({'window_indices':[prev,i],'span_ticks':[a['span'][0],b['span'][1]],
                'bass_motion_semitones':min(b['keys'])-min(a['keys']),
                'common_pitch_classes':sorted({k%12 for k in a['keys']} & {k%12 for k in b['keys']}),
                'dominant_candidates':dominant_relation(a,b),
                'basis':'projected_collections_not_voice_resolution'})
        rel=six_four_geometry(projected(prev) if prev is not None else None,projected(i),
                              projected(nxt) if nxt is not None else None)
        if figure_key(projected(i)) is not None:
            six_fours.append({'window_index':i,'neighbor_window_indices':[prev,nxt],
                              'candidates':rel,'basis':'projected_geometry_not_literal_figure',
                              'literal_six_four_frame_count':sum(figure_key(f) is not None for f in windows[i]['surface_frames']),
                              'span_ticks':windows[i]['span_ticks']})
        # Search competing local and broader returns, without crossing an
        # unsupported window or gap. Inclusion does not establish dependence.
        differing=False
        for p in range(pos-1,max(-1,pos-return_horizon-1),-1):
            j=selected[p]
            if not eligible(j) or not adjacent(j,selected[p+1]):break
            same=windows[j]['pitch_classes']==windows[i]['pitch_classes']
            if same and differing:
                returns.append({'return_id':f'return:{j}:{i}','start_window':j,'end_window':i,
                    'partition_positions':[p,pos],'span_ticks':[windows[j]['span_ticks'][0],windows[i]['span_ticks'][1]],
                    'interior_windows':selected[p+1:pos], 'collection':windows[i]['pitch_classes'],
                    'same_outer_registered_keys':windows[j]['keys']==windows[i]['keys'],
                    'same_outer_registered_bass':windows[j]['lowest_registered_keys']==windows[i]['lowest_registered_keys'],
                    'structural_dependency':'not_established'})
            differing=differing or not same
    by_start = defaultdict(list)
    for row in returns:by_start[row['partition_positions'][0]].append(row)
    arrival_edges = {e['window_indices'][0]:e['window_indices'] for e in edges
                     if any(d['arrival_modes'] for d in e['dominant_candidates'])}
    for row in returns:
        p,q=row['partition_positions']
        row['contained_return_ids']=[r['return_id'] for j in range(p,q) for r in by_start[j]
            if r['return_id']!=row['return_id'] and r['partition_positions'][1]<=q]
        row['contained_dominant_edges']=[arrival_edges[selected[j]] for j in range(p,q)
            if selected[j] in arrival_edges]
    network = return_network(windows, selected, returns, pedal_runs, edges)
    link_projected_six_fours(windows, selected, six_fours, frames, attacks, network)
    held_projections = held_bass_arpeggio_projections(frames, attacks, grid, note_keys)
    irregular = irregular_reductions(frames, attacks, windows, templates, note_keys)
    return {'irregular_reduction':irregular, 'held_bass_six_four_projections':held_projections, 'return_network':network, 'windows':windows,'coarsest_supported_partition':selected,'edges':edges,
            'projected_six_four_contexts':six_fours,'collection_returns':returns,'registered_bass_contexts':pedal_runs,
            'return_horizon_windows':return_horizon,'structural_rank':'not_established'}
