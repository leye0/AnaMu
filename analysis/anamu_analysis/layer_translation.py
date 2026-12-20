"""Translation and deformation of source-layer attack geometry."""
from collections import defaultdict, Counter
from fractions import Fraction
from bisect import bisect_left, bisect_right
from itertools import combinations
from .interlayer_timing import ordinal_offsets
from .percussion_relations import measure_grid
from .local_performance import clock_for
from .tempo_relations import rational

MAX_CANDIDATE_PRODUCTS=65536


def layer_signature(notes,origin):
    groups=defaultdict(list)
    for n in notes:
        groups[n['onset_tick']-origin].append(n)
    return sorted(groups.items())


def geometry(groups):
    return tuple((t,len(ns)) for t,ns in groups)


def group_attributes(groups,fields):
    return [Counter(tuple(n.get(f) for f in fields) for n in ns) for _,ns in groups]


def translated_support(first,second):
    """Exact translated date overlap, preserving every tied maximum.

    For unequal supports this is a partial hypothesis, not a translation of
    the entire layer. Equal multiplicity is required at each paired date.
    """
    if len(first)*len(second)>MAX_CANDIDATE_PRODUCTS:
        return {'status':'scope_too_dense'}
    votes=defaultdict(list)
    for i,(a,ns) in enumerate(first):
        for j,(b,ms) in enumerate(second):
            if len(ns)==len(ms):
                votes[b-a].append((i,j))
    if not votes:
        return {'status':'no_equal_multiplicity_dates','max_pairs':0,'candidates':[]}
    best=max(map(len,votes.values()))
    out=[]
    for d,edges in sorted(votes.items()):
        if len(edges)!=best:continue
        ixs={i for i,j in edges};jxs={j for i,j in edges}
        out.append({'shift_ticks':d,'pairs':[{'first_ids':[n['id'] for n in first[i][1]],
                    'second_ids':[n['id'] for n in second[j][1]],
                    'first_tick':first[i][0],'second_tick':second[j][0]} for i,j in edges],
                    'unmatched_first_ids':[n['id'] for i,(_,ns) in enumerate(first) if i not in ixs for n in ns],
                    'unmatched_second_ids':[n['id'] for j,(_,ns) in enumerate(second) if j not in jxs for n in ns]})
    return {'status':'partial_support','max_pairs':best,'candidates':out,
            'first_date_count':len(first),'second_date_count':len(second)}


def clock_offset(clock,origin,relative):
    return clock.between(origin,origin+relative)


def compare_layer(first,second,origin_a,origin_b,clock,gates):
    if not first or not second:
        return {'status':'absent_in_reference' if not first else 'absent_in_current',
                'first_ids':[n['id'] for _,ns in first for n in ns],
                'second_ids':[n['id'] for _,ns in second for n in ns]}
    if len(first)!=len(second) or [len(ns) for _,ns in first]!=[len(ns) for _,ns in second]:
        return {'status':'unequal_date_support','partial':translated_support(first,second)}
    a=[(t,[n['id'] for n in ns]) for t,ns in first]
    b=[(t,[n['id'] for n in ns]) for t,ns in second]
    pairs=ordinal_offsets(a,b) if len(a)>=2 else [{'first_tick':a[0][0],'second_tick':b[0][0],
            'first_ids':a[0][1],'second_ids':b[0][1],'offset_ticks':b[0][0]-a[0][0]}]
    shifts=[p['offset_ticks'] for p in pairs]
    uniform=shifts[0] if len(set(shifts))==1 else None
    physical=[]
    for p in pairs:
        if clock:
            x=clock_offset(clock,origin_a,p['first_tick'])
            y=clock_offset(clock,origin_b,p['second_tick'])
            d=y-x;physical.append(d)
            p['relative_time_us_before']=rational(x)
            p['relative_time_us_after']=rational(y)
            p['relative_time_change_us']=rational(d)
    # Compare literal command inventories independently, without pairing
    # individual chord members or inferring voice/timbre identity.
    attributes={}
    for name,fields in [('keys',('midi_key',)),('key_velocity',('midi_key','velocity')),
                        ('key_gate',('midi_key','key_duration_ticks'))]:
        attributes[name+'_preserved']=(group_attributes(first,fields)==group_attributes(second,fields)
                                      if name!='key_gate' or gates else None)
    return {'status':'comparable','date_count':len(pairs),'single_date_only':len(pairs)==1,
            'uniform_shift_ticks':uniform,'shift_range_ticks':[min(shifts),max(shifts)],
            'adjacent_interval_changes_ticks':[v-u for u,v in zip(shifts,shifts[1:])],
            'uniform_relative_time_change_us':rational(physical[0]) if physical and len(set(physical))==1 else None,
            'physical_available':bool(clock),
            'relative_time_change_range_us':[rational(min(physical)),rational(max(physical))] if physical else None,
            'pairs':pairs,'attributes':attributes}


def compare_translation(first,second,origin_a,origin_b,clock=None,gates=False):
    """Compare identical source partitions with explicit partial abstentions.

    Translation classes are maximal sets of uniformly displaced layers.
    A singleton date offers only a conditional displacement observation.
    A clock-based common change is independent of the tick-based class.
    """
    rows=[]
    classes=defaultdict(list)
    physical_classes=defaultdict(list)
    for k in sorted(first.keys()|second.keys()):
        row=compare_layer(first.get(k,[]),second.get(k,[]),origin_a,origin_b,clock,gates)
        row['source_layer']=list(k);rows.append(row)
        if row['status']=='comparable' and not row['single_date_only']:
            if row['uniform_shift_ticks'] is not None:
                classes[row['uniform_shift_ticks']].append(k)
            if row['uniform_relative_time_change_us'] is not None:
                physical_classes[tuple(row['uniform_relative_time_change_us'])].append(k)
    full=all(r['status']=='comparable' and not r['single_date_only'] for r in rows)
    shifts=[r['uniform_shift_ticks'] for r in rows if r['status']=='comparable']
    if not full:kind='partial_or_single_date_support'
    elif not shifts:kind='no_support'
    elif None in shifts:kind='nonuniform_layer_displacement'
    elif len(set(shifts))==1:kind='unchanged' if shifts[0]==0 else 'common_translation'
    else:kind='differential_translation'
    groups=[{'shift_ticks':d,'layers':[list(k) for k in ks],
             'internal_tick_offsets_preserved':True if len(ks)>1 else None}
            for d,ks in sorted(classes.items())]
    relative=[]
    comparable=[r for r in rows if r['status']=='comparable']
    # Range of change of ALL cross-layer lags between ordinal date pairs.
    # If each displacement range is [min,max], extrema of B-A are exact.
    for a,b in combinations(comparable,2):
        x,y=a['shift_range_ticks'];u,v=b['shift_range_ticks']
        bounds=[u-y,v-x]
        physical_bounds=None
        if a['relative_time_change_range_us'] is not None and b['relative_time_change_range_us'] is not None:
            ax,ay=map(lambda t:Fraction(*t),a['relative_time_change_range_us'])
            bx,by=map(lambda t:Fraction(*t),b['relative_time_change_range_us'])
            physical_bounds=[rational(bx-ay),rational(by-ax)]
        relative.append({'first_layer':a['source_layer'],'second_layer':b['source_layer'],
                         'physical_lag_change_range_us':physical_bounds,
                         'all_physical_lags_preserved':physical_bounds==[[0,1],[0,1]] if physical_bounds is not None else None,
                         'lag_change_range_ticks':bounds,
                         'all_cross_layer_lags_preserved':bounds==[0,0],
                         'conditional_on_single_date':a['single_date_only'] or b['single_date_only']})
    return {'relation':kind,'layer_evidence':rows,'translation_classes':groups,
            'relative_lag_changes':relative,'complete_multi_date_support':full,
            'physical_translation_classes':[{'relative_time_change_us':list(d),'layers':[list(k) for k in ks]}
                                            for d,ks in sorted(physical_classes.items())],
            'clock_available':bool(clock),'expressive_intention':None,
            'all_comparable_tick_dates_unchanged':bool(comparable) and all(r['shift_range_ticks']==[0,0] for r in comparable),
            'any_comparable_physical_date_changed':any(r['relative_time_change_range_us']!=[[0,1],[0,1]] for r in comparable if r['physical_available']) if clock else None}


def translation_contexts(features):
    ppq=features['ticks_per_quarter']
    if ppq<=0:return
    clock=clock_for(features)
    gates=not any(w['kind'] in {'overlapping_same_key','unmatched_attack','unmatched_release'}
                  for w in features.get('warnings',[]))
    notes=sorted(features['notes'],key=lambda n:(n['onset_tick'],n['id']))
    ticks=[n['onset_tick'] for n in notes]
    anchors=sorted({e['tick'] for e in features['time_signature_events']})
    previous=initial=None;seen={}
    def state(layers):return tuple((k,geometry(v)) for k,v in sorted(layers.items()))
    for span in measure_grid(features):
        if span['partial']:
            previous=initial=None;seen={};continue
        start,end=span['span_ticks']
        anchor=anchors[bisect_right(anchors,start)-1]
        layers=defaultdict(list)
        for n in notes[bisect_left(ticks,start):bisect_left(ticks,end)]:
            k=(n['track'],n['channel'],n['midi_key'] if n['channel']==9 else -1)
            layers[k].append(n)
        layers={k:layer_signature(ns,start) for k,ns in layers.items()}
        current=(start,end,anchor,layers)
        if previous is None or previous[1]!=start or previous[2]!=anchor:
            previous=None;initial=current;seen={}
        current_state=state(layers)
        refs=[]
        if previous is not None:
            refs.append(('previous_measure',previous))
            if initial[0]!=previous[0] and current_state!=state(previous[3]):
                refs.append(('initial_measure',initial))
            if current_state!=state(previous[3]) and current_state in seen:
                old=seen[current_state]
                refs.append(('exact_geometry_return',old))
        for reference,old in refs:
            if len(set(old[3])|set(layers))<2:continue
            q=compare_translation(old[3],layers,old[0],start,clock,gates)
            # Retain unchanged geometry only when time or command attributes differ,
            # or the reference is a return; no repetitive empty report rows.
            meaningful=q['relation']!='unchanged' or reference=='exact_geometry_return' or any(
                r.get('status')=='comparable' and (any(v is False for v in r['attributes'].values())
                  or (r['physical_available'] and r['uniform_relative_time_change_us']!=[0,1]))
                for r in q['layer_evidence'])
            if meaningful:
                yield {'kind':'layer_translation_context','span_ticks':[old[0],end],
                       'reference_kind':reference,'reference_span_ticks':[old[0],old[1]],
                       'current_span_ticks':[start,end],'signature':span['signature'],**q}
        seen[current_state]=current
        previous=current
