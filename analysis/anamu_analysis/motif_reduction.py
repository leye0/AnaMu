"""Competing melodic skeletons as an exact ordered DAG, not a tonal verdict."""
from bisect import bisect_right
from collections import Counter, defaultdict
from fractions import Fraction

from .contrapuntal_relations import BASS_CONSONANT, stepwise_ornament_role
from .voice_leading import step


def reduction_geometry(notes, basis):
    """A skip edge explains all interior attacks, on the original line only."""
    keys=[n['midi_key'] for n in notes]
    moves=[b-a for a,b in zip(keys,keys[1:])]
    if basis=='written':
        degrees=[n['diatonic_index'] for n in notes]
        dm=[b-a for a,b in zip(degrees,degrees[1:])]
        if any((d!=0 if m==0 else abs(d)!=1 or d*m<=0) for m,d in zip(moves,dm)):
            return None
    if not any(moves):return 'repeated_pitch'
    if len(notes)==3:
        return stepwise_ornament_role(*moves,keys[0]==keys[-1])
    if all(step(m) for m in moves) and (all(m>0 for m in moves) or all(m<0 for m in moves)):
        return 'passing_chain'
    return None


def reduction_graphs(runs, *, basis='chromatic', frames=(), metric_at=None,
                     ornament_episodes=None, max_interior=4, max_articulation_gap=(1,4),
                     max_attacks=10000,max_checks=100000,max_edges=30000,max_evidence=500000):
    """All path alternatives within stated local geometry and run boundaries.

    Adjacent edges always retain the surface; skip edges never bridge a long
    silence. Context and accents are evidence, not mandatory ornament filters.
    """
    gap=Fraction(*max_articulation_gap)
    if basis not in ('chromatic','written') or gap<0 or max_interior<1 or min(max_attacks,max_checks,max_edges,max_evidence)<=0:
        raise ValueError('invalid reduction scope')
    runs=[(line,list(ns)) for line,ns in runs if ns]
    scope=dict(basis=basis,max_interior=max_interior,max_articulation_gap=[gap.numerator,gap.denominator],run_count=len(runs),attack_count=sum(len(ns) for _,ns in runs),max_attacks=max_attacks,max_checks=max_checks,max_edges=max_edges,max_evidence=max_evidence)
    checks=edges_total=evidence=0; graphs=[]; kinds=Counter()
    def blocked(reason):return dict(scope,status='blocked',reason=reason,checks=checks,edge_count=edges_total)
    if scope['attack_count']>max_attacks:return blocked('attack_budget')
    ids=[n['id'] for _,ns in runs for n in ns]
    if len(ids)!=len(set(ids)):return blocked('reused_identifiers')
    if any(not isinstance(n.get('midi_key'),int) or (basis=='written' and not isinstance(n.get('diatonic_index'),int)) or n['release_tick']<=n['onset_tick'] for _,ns in runs for n in ns):return blocked('missing_or_invalid_coordinates')
    if any(a['release_tick']>b['onset_tick'] for _,ns in runs for a,b in zip(ns,ns[1:])):return blocked('non_monophonic_run')
    frames=sorted(frames,key=lambda f:f['span'][0]);starts=[f['span'][0] for f in frames]
    # Only attacked, separately identifiable patients may be removed from a
    # three-attack skeleton by contextual evidence. Held suspensions and
    # anticipations retain the original note event and are not skip edges.
    contextual_roles={'appoggiatura','escape','anticipation_reattacked','prepared_reattacked'}
    cp=defaultdict(list)
    for index,ep in enumerate(ornament_episodes or ()):
        for r in ep.get('candidates',[]):
            cp[r['patient_note_id']].append(dict(episode_index=index,role=r['role'],
                preparation_note_id=r['preparation_note_id'],resolution_note_id=r['resolution_note_id'],
                partner_line=r['partner_line'],moves_semitones=r.get('moves_semitones'),
                signed_intervals=r.get('signed_intervals'),partner_note_ids=r.get('partner_note_ids'),
                dissonance_span_ticks=r.get('dissonance_span_ticks'),
                typical_accent_supported=r.get('typical_accent_supported'),
                patient_attacked_at_dissonance=r.get('patient_attacked_at_dissonance'),
                patient_retained_into_resolution=r.get('patient_retained_into_resolution')))
    def metric(n):
        m=metric_at(n['onset_tick']) if metric_at else None
        return None if m is None else dict(m,encoded_accent_rank=2 if m['on_encoded_measure_start'] else 1 if m['on_encoded_beat'] else 0)
    def context(n):
        idx=max(0,bisect_right(starts,n['onset_tick'])-1); out=[]
        while idx<len(frames) and frames[idx]['span'][0]<n['release_tick']:
            f=frames[idx];idx+=1
            a,b=max(f['span'][0],n['onset_tick']),min(f['span'][1],n['release_tick'])
            if a>=b or n['id'] not in f['ids'] or n['midi_key'] not in f['keys']:continue
            keys=list(f['keys']);keys.remove(n['midi_key']);bass=min(f['keys'])
            intervals=[(n['midi_key']-k) for k in keys]
            out.append(dict(frame_index=idx-1,span_ticks=[a,b],other_note_ids=[u for u in f['ids'] if u!=n['id']],other_keys=keys,signed_intervals=intervals,
                bass_relative_class=(n['midi_key']-bass)%12 if keys else None,
                bass_relative_consonant=((n['midi_key']-bass)%12 in BASS_CONSONANT) if keys and n['midi_key']>bass else None))
        return out
    for ri,(line,ns) in enumerate(runs):
        n=len(ns);adj=[[] for _ in ns];local=[];nodes=[]
        for note in ns:
            m=metric(note);ctx=context(note);roles=cp.get(note['id'],[])
            evidence+=1+sum(1+len(f['other_note_ids'])+len(f['other_keys']) for f in ctx)+len(roles)
            if evidence>max_evidence:return blocked('evidence_budget')
            nodes.append(dict(id=note['id'],onset_tick=note['onset_tick'],release_tick=note['release_tick'],midi_key=note['midi_key'],diatonic_index=note.get('diatonic_index'),metric=m,vertical_context=ctx,counterpoint_role_candidates=roles if ornament_episodes is not None else None))
        for i in range(n-1):
            adj[i].append(i+1)
            for j in range(i+2,min(n,i+max_interior+2)):
                checks+=j-i
                if checks>max_checks:return blocked('check_budget')
                seq=ns[i:j+1]
                rests=[b['onset_tick']-a['release_tick'] for a,b in zip(seq,seq[1:])]
                if any(r>gap*(b['onset_tick']-a['onset_tick']) for r,a,b in zip(rests,seq,seq[1:])):break
                role=reduction_geometry(seq,basis)
                role_source='melodic_geometry'
                contextual=[]
                if role is None and len(seq)==3:
                    contextual=[r for r in cp.get(seq[1]['id'],())
                        if r['role'] in contextual_roles
                        and r['preparation_note_id']==seq[0]['id']
                        and r['resolution_note_id']==seq[2]['id']
                        and r['patient_attacked_at_dissonance'] is True
                        and r['patient_retained_into_resolution'] is False]
                    if contextual:
                        alternatives=sorted({r['role'] for r in contextual})
                        role=alternatives[0] if len(alternatives)==1 else 'contextual_ornament'
                        role_source='counterpoint_episode'
                if role is None:continue
                matching_roles={r['role'] for r in contextual} if contextual else {role}
                adj[i].append(j);edges_total+=1;kinds[role]+=1;evidence+=j-i+1+len(contextual)
                if edges_total>max_edges or evidence>max_evidence:return blocked('edge_or_evidence_budget')
                accents=[v['metric']['encoded_accent_rank'] if v['metric'] is not None else None for v in nodes[i:j+1]]
                local.append(dict(from_offset=i,to_offset=j,role=role,role_source=role_source,contextual_role_candidates=contextual,anchor_ids=[ns[i]['id'],ns[j]['id']],interior_ids=[v['id'] for v in ns[i+1:j]],
                    gap_ticks=rests,metric_ranks=accents,interior_weaker_than_both_anchors=None if None in accents else max(accents[1:-1])<min(accents[0],accents[-1]),
                    counterpoint_role_agreement=[dict(note_id=ns[k]['id'],matching_episodes=[r['episode_index'] for r in cp.get(ns[k]['id'],[]) if r['role'] in matching_roles and r['preparation_note_id']==ns[i]['id'] and r['resolution_note_id']==ns[j]['id']]) for k in range(i+1,j)] if ornament_episodes is not None else None))
        # Exact path counts and min/max retained attack counts. Retaining all
        # notes always remains possible, so no structural note is inferred.
        forward=[0]*n;forward[0]=1;backward=[0]*n;backward[-1]=1
        shortest=[1]*n
        for i in range(n):
            for j in adj[i]:forward[j]+=forward[i]
        for i in range(n-2,-1,-1):
            backward[i]=sum(backward[j] for j in adj[i]);shortest[i]=1+min(shortest[j] for j in adj[i])
        if local:
            total=forward[-1]
            graphs.append(dict(line=line,run_index=ri,nodes=nodes,skip_edges=local,adjacent_edges_implicit=True,
                path_count=str(total),minimum_retained_attacks=shortest[0],maximum_retained_attacks=n,
                mandatory_offsets=[i for i in range(n) if forward[i]*backward[i]==total],
                optional_offsets=[i for i in range(n) if forward[i]*backward[i]<total]))
    return dict(scope,status='observed',checks=checks,edge_count=edges_total,evidence_count=evidence,role_counts=dict(kinds),graphs=graphs,
                counterpoint_context_supplied=ornament_episodes is not None,
                limits=['all paths between encoded run endpoints; local passing/neighbor/repeated-pitch geometry and exact attacked ornament episodes','not a unique structural reduction; metric ranks, gates and actual vertical intervals are separate evidence','no inferred pitches, no temporal map after reduction, no deletion of source events'])


def summarize_reduction(report):
    return dict({k:v for k,v in report.items() if k!='graphs'},graph_count=len(report['graphs']) if report['status']=='observed' else None)
