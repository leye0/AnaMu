"""Relations between harmonic projections, literal figures and return intervals.

Containment is temporal evidence, not a selected structural hierarchy.
A projected resolution is never presented as a corresponding voice motion.
"""
from bisect import bisect_left, bisect_right
from collections import defaultdict
from .harmonic_geometry import six_four_geometry, six_four_evidence
from .six_four_inventory import inventory, figure_key


def return_network(windows, selected, strict, pedals, edges):
    """One node per endpoint pair; strict and stable-bass evidence can coincide."""
    positions = {i:p for p,i in enumerate(selected)}
    nodes = {}
    def register(i,j,kind):
        key=(i,j)
        if key not in nodes:
            a,b=windows[i],windows[j]
            p,q=positions[i],positions[j]
            nodes[key]={'id':f'return:{i}:{j}','window_indices':[i,j],
                'partition_positions':[p,q],'span_ticks':[a['span_ticks'][0],b['span_ticks'][1]],
                'collection':a['pitch_classes'],'support_types':[],
                'interior_windows':selected[p+1:q],
                'unresolved_interior_windows':[k for k in selected[p+1:q] if windows[k]['support']=='unresolved'],
                'same_registered_keys':a['keys']==b['keys'],
                'same_registered_bass':a['lowest_registered_keys']==b['lowest_registered_keys'],
                'common_registered_keys':sorted(set(a['keys'])&set(b['keys'])),
                'shared_event_ids':sorted(set(a['active_note_ids'])&set(b['active_note_ids'])),
                'anchor_readings':[a['exact_collection_readings'],b['exact_collection_readings']],
                'local_arrivals':[],'structural_dependency':'not_established'}
        n=nodes[key]
        if kind not in n['support_types']:n['support_types'].append(kind)
        return n
    for row in strict:register(row['start_window'],row['end_window'],'strict_supported_path')
    for pedal in pedals:
        for row in pedal['collection_returns_under_bass']:
            n=register(*row['window_indices'],'stable_registered_bass_path')
            n['bass_context_span_ticks']=pedal['span_ticks']
    arrivals={e['window_indices'][0]:e for e in edges if any(d['arrival_modes'] for d in e['dominant_candidates'])}
    by_start=defaultdict(list)
    for n in nodes.values():by_start[n['partition_positions'][0]].append(n)
    rows=sorted(nodes.values(),key=lambda n:(n['partition_positions'][1]-n['partition_positions'][0],n['partition_positions']))
    for n in rows:
        p,q=n['partition_positions']; contained=[]; overlaps=[]
        for k in range(p,q+1):
            for m in by_start[k]:
                if m is n:continue
                u,v=m['partition_positions']
                if v<=q:contained.append(m)
                elif p< u <= q:overlaps.append({'other_id':m['id'],'kind':'shared_anchor' if u==q else 'crossing_interval','common_windows':selected[u:q+1]})
        # Cover relation of interval inclusion, not a selected prolongational tree.
        direct=[]; furthest=-1
        for m in sorted(contained,key=lambda z:(z['partition_positions'][0],-z['partition_positions'][1])):
            if m['partition_positions'][1]>furthest:
                direct.append(m);furthest=m['partition_positions'][1]
        n['direct_contained_ids']=[m['id'] for m in direct]
        n['all_contained_ids']=[m['id'] for m in contained]
        n['nesting_depth']=1+max((m['nesting_depth'] for m in direct),default=0)
        n['rightward_overlaps']=overlaps
        n['local_arrivals']=[{'window_indices':arrivals[k]['window_indices'],
            'readings':[d for d in arrivals[k]['dominant_candidates'] if d['arrival_modes']]}
            for k in selected[p:q] if k in arrivals]
    child_ids={i for n in rows for i in n['direct_contained_ids']}
    return {'nodes':rows,'root_ids':[n['id'] for n in rows if n['id'] not in child_ids],
            'maximum_nesting_depth':max((n['nesting_depth'] for n in rows),default=0),
            'hierarchy':'alternative_interval_inclusion_not_structural_dependency'}


def link_projected_six_fours(windows, selected, projected_rows, frames, attacks, network, horizon=4):
    """Confront projected geometry with literal H07 evidence and delayed classes.

    A class-level path may cross a repeated but unclassified window only when
    all frames retain the same registered lowest key, with no silence. The
    original 4 and 6 must each disappear monotonically into compatible target
    classes. Other attacks are retained, including contrary motions.
    """
    segments=[]
    event_lines={}
    for f in frames:
        if not segments or segments[-1][-1]['span'][1]!=f['span'][0]:segments.append([])
        segments[-1].append(dict(f,lines=f.get('lines')))
        event_lines.update({uid:line for line,uid in (f.get('line_note_ids') or {}).items()})
    literal=[x for segment in segments for x in inventory(segment,six_four_evidence)]
    starts=[x['figure_span_ticks'][0] for x in literal]
    ends=[x['figure_span_ticks'][1] for x in literal]
    positions={i:p for p,i in enumerate(selected)}
    dates=[a[0] for a in attacks]
    def attack_slots(row):
        a,b=row['span_ticks'];groups=defaultdict(list)
        for tick,key,uid in attacks[bisect_left(dates,a):bisect_left(dates,b)]:
            groups[tick-a].append({'key':key,'event_id':uid,'source_line':event_lines.get(uid)})
        return groups
    def frame(i):return {'keys':windows[i]['keys'],'lines':None,'span':windows[i]['span_ticks']}
    def classes(i,bass):return {(k-bass)%12 for k in windows[i]['keys']}
    bass_returns=defaultdict(list)
    for n in network['nodes']:
        if 'stable_registered_bass_path' in n['support_types']:
            p,q=n['partition_positions']
            for k in selected[p:q+1]:bass_returns[k].append(n)
    for row in projected_rows:
        i=row['window_index']; w=windows[i];a,b=w['span_ticks'];p=positions[i];bass=min(w['keys']);origin=figure_key(frame(i))[1]
        linked=[]
        for lit in literal[bisect_right(ends,a):bisect_left(starts,b)]:
            if lit['lowest_active_key']==bass and tuple(lit['interval_classes_above_bass'])==origin:
                linked.append({'figure_span_ticks':lit['figure_span_ticks'],'figure_states':lit['figure_states'],
                    'candidates':lit['candidates'],'resolution_trace':lit['resolution_trace']})
        row['literal_figure_links']=linked
        row['literal_resolution_count']=sum(bool(x['resolution_trace'] and x['resolution_trace']['completed']) for x in linked)
        row['delayed_class_paths']=[]
        sixth=next(x for x in origin if x!=0 and x!=5)
        previous=selected[p-1] if p and windows[selected[p-1]]['span_ticks'][1]==a and windows[selected[p-1]]['support']!='unresolved' and windows[selected[p-1]]['stable_registered_bass'] else None
        path=[i];states=[set(origin)];resolved={}
        for j in selected[p+1:p+1+horizon]:
            x=windows[j]
            if (windows[path[-1]]['span_ticks'][1]!=x['span_ticks'][0] or x['silence_ticks']
                or x['lowest_registered_keys']!=[bass] or (x['support']=='unresolved' and not x['repeated_registered_attack_pattern'])):break
            cs=classes(j,bass)
            if not cs <= {0,3,4,5,7,sixth,10}:break
            valid=True
            for src,dest in ((5,{3,4}),(sixth,{7})):
                if src in resolved:
                    if src in cs or not dest&cs:valid=False
                elif src not in cs:
                    if not dest&cs:valid=False
                    else:resolved[src]=j
            if not valid:break
            path.append(j);states.append(cs)
            if len(resolved)==2 and cs in ({0,3,7},{0,4,7},{0,4,7,10}):
                if len(path)>2 and len(set(resolved.values()))==2 and x['support']!='unresolved':
                    profiles=[attack_slots(windows[k]) for k in path]
                    slots=[]
                    if all(set(g)==set(profiles[0]) for g in profiles):
                        for offset,group in sorted(profiles[0].items()):
                            if len(group)!=1 or any(len(g[offset])!=1 for g in profiles):continue
                            events=[g[offset][0] for g in profiles]
                            lines=[e['source_line'] for e in events]
                            slots.append({'relative_attack_tick':offset,'events':events,
                                'moves_semitones':[y['key']-z['key'] for z,y in zip(events,events[1:])],
                                'same_explicit_source_line':bool(lines[0]) and len(set(lines))==1})
                    readings=six_four_geometry(frame(previous) if previous is not None else None,frame(i),frame(j))
                    row['delayed_class_paths'].append({'window_indices':path,'span_ticks':[a,x['span_ticks'][1]],
                        'interval_classes_by_window':[sorted(s) for s in states],
                        'fourth_replaced_window':resolved[5],'sixth_replaced_window':resolved[sixth],
                        'unclassified_interior_windows':[k for k in path[1:-1] if windows[k]['support']=='unresolved'],
                        'outer_geometry_candidates':readings,'outer_geometry_basis':'nonadjacent_endpoint_comparison',
                        'enclosing_stable_bass_return_ids':[n['id'] for n in bass_returns[i]
                            if n['partition_positions'][1]>=positions[j]],
                        'corresponding_attack_slots':slots,
                        'basis':'successive_projected_collections_not_voice_resolution','function':'not_established'})
                break
    return projected_rows
