"""Temporal organisation of observed notated entry candidates."""
from collections import Counter


def entry_architecture(entries, overlaps, spines, end_tick):
    """Keep complete-entry coverage, overlap and written activity independent.

    Entry intervals are half-open. A gap in complete-entry coverage need not
    be silent or an episode. Prefixes contained in a complete entry in the
    same spine are retained as such, not counted as separate fragment events.
    """
    complete = [(i,e) for i,e in enumerate(entries) if e['complete']]
    if not complete:
        return None
    boundaries = {0,end_tick}
    for _,e in complete:
        boundaries.update(e['best']['span_ticks'])
    boundaries = sorted(boundaries)
    slices = []
    for a,b in zip(boundaries,boundaries[1:]):
        if a>=b:
            continue
        active = [i for i,e in complete if e['best']['span_ticks'][0]<=a<e['best']['span_ticks'][1]]
        slices.append({'span_ticks':[a,b],'complete_entry_indices':active,
                       'complete_spines':sorted({entries[i]['line'] for i in active})})
    coverage = Counter()
    for s in slices:
        a,b = s['span_ticks']
        coverage[len(s['complete_entry_indices'])] += b-a
    first_by_spine = {}
    for i,e in complete:
        first_by_spine.setdefault(e['line'],i)
    opening = sorted(first_by_spine.values(),key=lambda i:entries[i]['start_tick'])
    opening_end = max(entries[i]['best']['span_ticks'][1] for i in opening)
    opening_scope = {'first_complete_entry_indices':opening,
                     'span_ticks':[entries[opening[0]]['start_tick'],opening_end],
                     'all_written_spines_represented':set(first_by_spine)==set(spines),
                     'other_complete_entries_starting_inside':[i for i,e in complete if i not in opening and e['start_tick']<opening_end],
                     'exposition_function':'not_established'}
    complete_ids = [(i,e['line'],set(e['best'].get('realization_note_ids',e['best']['note_ids']))) for i,e in complete]
    fragments = []
    for i,e in enumerate(entries):
        if e['complete']:
            continue
        a,b = e['best']['span_ticks']
        ids = set(e['best']['note_ids'])
        contained = [j for j,line,full in complete_ids if line==e['line'] and ids<=full]
        concurrent = [j for j,x in complete if x['line']!=e['line'] and a<x['best']['span_ticks'][1] and x['start_tick']<b]
        fragments.append({'entry_index':i,'contained_in_same_spine_complete_entries':contained,
                          'concurrent_other_spine_complete_entries':concurrent})
    gaps = []
    for s in slices:
        if s['complete_entry_indices']:
            continue
        a,b = s['span_ticks']
        activity = []
        for line,events in spines.items():
            selected = [n for n in events if n['onset_tick']<b and n['release_tick']>a]
            if selected:
                activity.append({'line':line,'note_ids':[n['id'] for n in selected if n['kind']=='note'],
                                 'chord_barrier_rows':[n['source_row'] for n in selected if n['kind']!='note'],
                                 'written_activity_ticks':sum(min(b,n['release_tick'])-max(a,n['onset_tick']) for n in selected)})
        partial = [f['entry_index'] for f in fragments if not f['contained_in_same_spine_complete_entries']
                   and entries[f['entry_index']]['start_tick']<b and entries[f['entry_index']]['best']['span_ticks'][1]>a]
        gaps.append({'span_ticks':[a,b],'written_activity':activity,'noncontained_prefix_indices':partial,
                     'position':'before_first' if b<=complete[0][1]['start_tick'] else
                                'after_last' if a>=max(e['best']['span_ticks'][1] for _,e in complete) else 'between_complete_entries',
                     'episode_function':'not_established'})
    # Connected components require real delayed cross-spine written-note overlap.
    graph = {i:set() for i,_ in complete}
    for o in overlaps:
        if o['both_complete'] and o['written_note_overlap_ticks']>0:
            i,j = o['entry_indices']
            graph[i].add(j)
            graph[j].add(i)
    groups = []
    remaining = set(graph)
    while remaining:
        stack = [min(remaining)]
        component = set()
        while stack:
            i = stack.pop()
            if i in component:
                continue
            component.add(i)
            stack.extend(graph[i]-component)
        remaining -= component
        if len(component)<2:
            continue
        selected = [entries[i] for i in sorted(component)]
        edges = [o for o in overlaps if o['both_complete'] and set(o['entry_indices'])<=component and o['written_note_overlap_ticks']>0]
        groups.append({'entry_indices':sorted(component),'span_ticks':[min(e['start_tick'] for e in selected),max(e['best']['span_ticks'][1] for e in selected)],
                       'spines':sorted({e['line'] for e in selected}),'overlap_edges':edges,
                       'stretto_function':'not_established'})
    return {'relation':'notated_entry_architecture','span_ticks':[0,end_tick],
            'first_entry_per_spine_scope':opening_scope,'coverage_slices':slices,
            'ticks_by_simultaneous_complete_entry_spans':dict(sorted(coverage.items())),
            'complete_entry_gaps':gaps,'delayed_overlap_groups':groups,
            'prefix_contexts':fragments,'formal_functions':'not_established'}
