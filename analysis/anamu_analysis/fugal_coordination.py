"""Coordinate written fugal evidence without promoting candidate formal functions."""
from collections import Counter, defaultdict
from itertools import combinations
from .melodic_relations import key_interval_overlap


def coordinate_fugal_evidence(entries, architecture, notes, extent, episodes,
                              role_network, articulation, arrivals=(), max_links=120000):
    """Join existing evidence; all spans half-open, identities literal."""
    if architecture is None:
        return dict(status='unavailable',reason='no_complete_entry')
    if max_links<1:raise ValueError('positive link budget required')
    lookup={n['id']:n for n in notes}
    complete={i:e for i,e in enumerate(entries) if e['complete']}
    members={i:set(e['best'].get('realization_note_ids',e['best']['note_ids'])) for i,e in complete.items()}
    if any(u not in lookup for ids in members.values() for u in ids):
        return dict(status='unavailable',reason='entry_note_identity_unresolved')
    dates={0,architecture['span_ticks'][1]}
    starts=defaultdict(list);ends=defaultdict(list)
    for i,ids in members.items():
        for u in ids:
            n=lookup[u];a,b=n['onset_tick'],n['release_tick']
            if a>=b:continue
            dates.update((a,b));starts[a].append((i,u));ends[b].append((i,u))
    dates=sorted(dates);active=defaultdict(set);density=Counter();line_density=Counter();slices=[]
    for a,b in zip(dates,dates[1:]):
        for i,u in ends[a]:active[i].discard(u)
        for i,u in starts[a]:active[i].add(u)
        ix=sorted(i for i,ids in active.items() if ids)
        lines=sorted({complete[i]['line'] for i in ix})
        density[len(ix)]+=b-a;line_density[len(lines)]+=b-a
        slices.append(dict(span_ticks=[a,b],entry_indices=ix,lines=lines))
    ep_links=defaultdict(set);pair_ep=defaultdict(set)
    for k,ep in enumerate(episodes):
        for phase in ep['dissonant_phases']:
            p,q=phase['note_ids']
            ix=[i for i,ids in members.items() if p in ids]
            jx=[i for i,ids in members.items() if q in ids]
            for i in set(ix+jx):ep_links[i].add(k)
            for i in ix:
                for j in jx:
                    if i!=j:pair_ep[tuple(sorted((i,j)))].add(k)
    companion=defaultdict(list)
    if role_network.get('status')=='observed':
        for o in role_network['occurrences']:companion[o['entry_index']].append(o['occurrence_index'])
    bounds=articulation['boundaries'];cad=articulation['cadential_release_links']
    def boundary_context(a,b):
        return dict(boundary_indices_inside=[k for k,x in enumerate(bounds) if a<=x['tick']<b],
                    boundary_indices_at_end=[k for k,x in enumerate(bounds) if x['tick']==b],
                    tonal_arrival_indices=[k for k,x in enumerate(arrivals) if a<=x['arrival_tick']<b],
                    tonal_arrival_indices_at_end=[k for k,x in enumerate(arrivals) if x['arrival_tick']==b],
                    cadential_formula_indices=[k for k,x in enumerate(cad) if a<=x['arrival_tick']<b])
    opening=set(architecture['first_entry_per_spine_scope']['first_complete_entry_indices'])
    placements=[]
    for i,e in complete.items():
        a,b=e['best']['span_ticks'];ids=members[i]
        placements.append(dict(entry_index=i,line=e['line'],span_ticks=[a,b],
            position='first_complete_on_line' if i in opening else 'reentry_candidate',
            dissonance_episode_indices=sorted(ep_links[i]),companion_occurrence_indices=companion[i],
            cadential_formula_indices_with_entry_note=[k for k,x in enumerate(cad) if ids.intersection(x['pair_note_ids'])],
            **boundary_context(a,b)))
    overlaps=[]
    for i,j in combinations(complete,2):
        x,y=complete[i],complete[j]
        if x['line']==y['line'] or members[i]&members[j]:continue
        a=max(x['best']['span_ticks'][0],y['best']['span_ticks'][0])
        b=min(x['best']['span_ticks'][1],y['best']['span_ticks'][1])
        if a>=b:continue
        n=key_interval_overlap([lookup[u] for u in members[i]],[lookup[u] for u in members[j]])
        overlaps.append(dict(entry_indices=[i,j],span_ticks=[a,b],key_overlap_ticks=n,
            timing='simultaneous_start' if x['start_tick']==y['start_tick'] else 'delayed_start',
            direct_pair_dissonance_episode_indices=sorted(pair_ep[i,j]),
            companion_occurrence_indices_by_entry=[companion[i],companion[j]],
            **boundary_context(a,b),stretto_function='not_established'))
    gaps=[]
    partials=extent.get('rows',[]) if extent.get('status')=='observed' else []
    for g in architecture['complete_entry_gaps']:
        a,b=g['span_ticks']
        material=[r['partial']['id'] for r in partials if not r['contained_complete_ids'] and
                  a<=r['partial']['span_ticks'][0] and r['partial']['span_ticks'][1]<=b]
        crossing=[r['partial']['id'] for r in partials if not r['contained_complete_ids'] and
                  max(a,r['partial']['span_ticks'][0])<min(b,r['partial']['span_ticks'][1])
                  and r['partial']['id'] not in material]
        gaps.append(dict(span_ticks=[a,b],position=g['position'],written_activity=g['written_activity'],
            contained_partial_ids=material,crossing_partial_ids=crossing,
            legacy_noncontained_prefix_indices=g['noncontained_prefix_indices'],
            **boundary_context(a,b),episode_function='not_established'))
    links=sum(len(r['entry_indices']) for r in slices)+sum(sum(len(v) for v in r.values() if isinstance(v,list)) for r in placements+overlaps+gaps)
    if links>max_links:return dict(status='blocked',reason='link_budget',link_count=links,max_links=max_links)
    return dict(status='observed',link_count=links,max_links=max_links,
        ticks_by_actual_active_entries=dict(sorted(density.items())),
        ticks_by_actual_active_entry_lines=dict(sorted(line_density.items())),
        activity_slices=slices,placements=placements,complete_cross_line_overlaps=overlaps,
        complete_entry_gaps=gaps,extent_status=extent.get('status'),companion_status=role_network.get('status'),
        summary=dict(first_complete_entries=len(opening),reentries=len(complete)-len(opening),
            actual_overlap_pairs=sum(r['key_overlap_ticks']>0 for r in overlaps),
            delayed_actual_overlap_pairs=sum(r['key_overlap_ticks']>0 and r['timing']=='delayed_start' for r in overlaps),
            simultaneous_actual_overlap_pairs=sum(r['key_overlap_ticks']>0 and r['timing']=='simultaneous_start' for r in overlaps),
            overlap_pairs_with_direct_dissonance=sum(bool(r['direct_pair_dissonance_episode_indices']) for r in overlaps),
            gaps_with_partials=sum(bool(r['contained_partial_ids'] or r['crossing_partial_ids']) for r in gaps),
            gaps_with_tonal_arrival=sum(bool(r['tonal_arrival_indices']) for r in gaps),
            entries_with_companion=sum(bool(r['companion_occurrence_indices']) for r in placements),
            entries_with_cadential_note=sum(bool(r['cadential_formula_indices_with_entry_note']) for r in placements)),
        limits=['explicit reference and recognized extents; no definitive exposition, episode or stretto assignment',
                'written key activity, not acoustic sustain; candidate overlaps and repeated hypotheses may share evidence',
                'cadential and companion links preserve source indices, not causal functions'])
