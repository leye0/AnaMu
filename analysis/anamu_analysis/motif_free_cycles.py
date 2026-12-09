"""Free, attack-indexed motif cycles and relative phase; no metric cuts required."""
from collections import Counter, defaultdict
from fractions import Fraction
from itertools import combinations, groupby
from math import lcm
from .motif_development import rotation_offsets
from .phase_trajectories import phase_trajectories


def pitch_rotations(a,b):
    """All cyclic rotations of ordered pitches under one direct translation."""
    if not a or len(a)!=len(b):return []
    k=len(a);out=[]
    for shift in range(k):
        p=[a[(i+shift)%k] for i in range(k)]
        offset=b[0]-p[0]
        if all(y-x==offset for x,y in zip(p,b)):
            out.append(dict(rotation_attacks=shift,pitch_offset=offset))
    return out


def _ratio(x):
    return [x.numerator,x.denominator]


def pitch_phase_progression(cycles,k):
    """Constant modular step hypotheses, including all symmetries.

    Collapse identical phase sets into observed holds; a translation or
    an unchanged symmetric profile alone does not establish rotation.
    """
    phases=[tuple(x['rotation_attacks'] for x in c['pitch_rotation_candidates']) for c in cycles]
    states=[]
    for key,group in groupby(enumerate(phases),key=lambda item:item[1]):
        indices=[i for i,_ in group]
        states.append(dict(cycle_indices=[indices[0],indices[-1]+1],phase_candidates=list(key)))
    candidates=[]
    if len({tuple(s['phase_candidates']) for s in states})>=3:
        for start in states[0]['phase_candidates']:
            for step in range(1,k):
                if all((start+i*step)%k in state['phase_candidates'] for i,state in enumerate(states)):
                    candidates.append(dict(initial_rotation=start,step_attacks_mod_cycle=step))
    return dict(states=states,constant_step_candidates=candidates,
                observed_return_to_initial_phase=len(states)>1 and phases[-1]==phases[0])


def _phase_series(cycles,period):
    # Ordinal correspondence is supplied by the candidate cycle extent,
    # not nearest-grid projection. Retain each attack's exact residual.
    origin=cycles[0]['start_tick'];profile=cycles[0]['attack_offsets_ticks']
    k=len(profile)
    assigned=[dict(slot=i*k+j,note_id=u,
                    offset_ticks=[c['start_tick']+d-origin-i*period-profile[j],1])
              for i,c in enumerate(cycles) for j,(u,d) in enumerate(zip(c['note_ids'],c['attack_offsets_ticks']))]
    return phase_trajectories(dict(assigned=assigned,ambiguous=[]),k)


def free_motif_cycles(runs,axis='midi_key',max_attacks=16,min_cycles=3,
                      max_checks=3000000,max_series=12000,max_evidence=500000,max_pairs=50000):
    """Find contiguous repeated pitch-order cells, allowing cyclic pitch phase.

    No bar or presumed motif boundary. All starting phases and sizes within
    the declared bounds are searched. A primitive joint pitch/IOI profile
    avoids reporting a regular single pitch as arbitrarily many motifs.
    Time and pitch evidence remain separate; a constant pitch order is not a
    constant rhythm, and a single-attack cycle is only a pulse candidate.
    """
    if axis not in ('midi_key','diatonic_index') or max_attacks<1 or min_cycles<3 or min(max_checks,max_series,max_evidence,max_pairs)<1:
        raise ValueError('invalid cycle bounds')
    runs=[(line,list(ns)) for line,ns in runs if ns]
    scope=dict(axis=axis,max_attacks=max_attacks,min_cycles=min_cycles,
               max_checks=max_checks,max_series=max_series,max_evidence=max_evidence,max_pairs=max_pairs)
    checks=evidence=0
    def blocked(reason):
        return dict(scope,status='blocked',reason=reason,checks=checks)
    ids=[n['id'] for _,ns in runs for n in ns]
    if len(ids)!=len(set(ids)) or any(n.get(axis) is None or n.get('midi_key') is None for _,ns in runs for n in ns):
        return blocked('invalid_coordinates_or_reused_identifiers')
    if any(n.get('release_tick') is None or n['release_tick']<=n['onset_tick'] for _,ns in runs for n in ns):
        return blocked('invalid_key_interval')
    if any(a['onset_tick']>=b['onset_tick'] for _,ns in runs for a,b in zip(ns,ns[1:])):
        return blocked('nonpositive_attack_gap')
    rows=[]
    for ri,(line,ns) in enumerate(runs):
        p=[n[axis] for n in ns];t=[n['onset_tick'] for n in ns];N=len(ns)
        for k in range(1,min(max_attacks,N//min_cycles)+1):
            matches=[]
            for i in range(N-2*k+1):
                checks+=k*k
                if checks>max_checks:return blocked('comparison_budget')
                a,b=p[i:i+k],p[i+k:i+2*k]
                matches.append((t[i+1]-t[i] if a==b else None) if k==1 else bool(pitch_rotations(a,b)))
            for i in range(len(matches)):
                if not matches[i] or (i>=k and matches[i-k]==matches[i]):continue
                j=i
                while j<len(matches) and matches[j]==matches[i]:j+=k
                count=(j-i)//k+1
                if count<min_cycles:continue
                starts=list(range(i,i+count*k,k))
                periods=[t[v+k]-t[v] if v+k<N else None for v in starts]
                # Only reject an exactly repeated smaller joint cyclic pattern.
                first=p[i:i+k]
                gaps=[t[v+1]-t[v] for v in range(i,i+k)]
                tokens=list(zip(first,gaps))
                if all(p[v:v+k]==first and [t[z+1]-t[z] for z in range(v,v+k-1)]==gaps[:-1]
                       and (v+k==N or t[v+k]-t[v+k-1]==gaps[-1]) for v in starts) and any(
                       k%d==0 and all(tokens[z]==tokens[z%d] for z in range(k)) for d in range(1,k)):continue
                cycles=[]
                for ci,v in enumerate(starts):
                    cell=ns[v:v+k];profile=[n['onset_tick']-t[v] for n in cell]
                    rotations=pitch_rotations(first,p[v:v+k])
                    cycles.append(dict(start_tick=t[v],period_ticks=periods[ci],
                        note_ids=[n['id'] for n in cell],pitch_values=p[v:v+k],
                        midi_keys=[n['midi_key'] for n in cell],attack_offsets_ticks=profile,
                        key_durations_ticks=[n['release_tick']-n['onset_tick'] if n.get('release_tick') is not None else None for n in cell],
                        pitch_rotation_candidates=rotations,
                        rhythmic_rotation_candidates_ticks=rotation_offsets([x-t[i] for x in t[i:i+k]],profile,periods[0])
                            if periods[ci]==periods[0] else None))
                anchor_periods=[b['start_tick']-a['start_tick'] for a,b in zip(cycles,cycles[1:])]
                period=anchor_periods[0] if len(set(anchor_periods))==1 else None
                profile_fixed=all(c['attack_offsets_ticks']==cycles[0]['attack_offsets_ticks'] for c in cycles)
                pitch_fixed=all(c['pitch_values']==first for c in cycles)
                pitch_varied=len(set(first))>1
                # Constant pitch/key provides no pitch-order discrimination.
                # Retain a larger cycle only with observed rhythmic support.
                known=[c for c in cycles if c['period_ticks'] is not None]
                if k>1 and not pitch_varied and not profile_fixed and not (
                    len(known)>=min_cycles and all(c['rhythmic_rotation_candidates_ticks'] for c in known)):
                    continue
                # Direct ordered transposition may coexist with cyclic symmetry.
                direct=[next((x['pitch_offset'] for x in c['pitch_rotation_candidates'] if x['rotation_attacks']==0),None) for c in cycles]
                deltas=[b-a for a,b in zip(direct,direct[1:])] if None not in direct else []
                pitch_process=('constant_nonzero_translation' if deltas and len(set(deltas))==1 and deltas[0]
                    else 'fixed_pitch_order' if pitch_fixed else 'variable_translation' if deltas
                    else 'cyclic_pitch_order_alternatives')
                # Constant pitch, one attack: pulse evidence, not melodic cycle.
                if k==1 and period is None:continue
                evidence+=count*k
                if len(rows)>=max_series or evidence>max_evidence:return blocked('series_or_evidence_budget')
                rows.append(dict(series_index=len(rows),line=line,run_index=ri,attack_offsets=[i,i+count*k],
                    attacks_per_cycle=k,cycle_count=count,span_ticks=[t[i],ns[i+count*k-1]['release_tick']],
                    cycles=cycles,constant_start_period_ticks=period,start_intervals_ticks=anchor_periods,
                    fixed_relative_attack_profile=profile_fixed,fixed_absolute_pitch_order=pitch_fixed,
                    pitch_process=pitch_process,pitch_content='varying_pitch' if pitch_varied else 'constant_pitch_or_key_within_cycle',
                    pitch_phase_progression=pitch_phase_progression(cycles,k),
                    direct_pitch_offsets=direct,direct_pitch_steps=deltas,
                    returned_to_initial_pitch_order=not pitch_fixed and cycles[-1]['pitch_values']==first,
                    gate_profile_fixed=all(c['key_durations_ticks']==cycles[0]['key_durations_ticks'] for c in cycles),
                    right_boundary_period_observed=periods[-1] is not None,
                    ordinal_phase_trajectories=_phase_series(cycles,anchor_periods[0]) if not (period and profile_fixed) else None,
                    role='single_attack_pulse' if k==1 else 'multi_attack_cycle_candidate'))
    # Compare fixed-profile series on different lines at actual common starts.
    # Do not choose a closest arbitrary origin or infer correspondence through
    # missing cycles. The shared anchor is a condition, not a perceptual phase.
    stable=[r for r in rows if r['constant_start_period_ticks'] and r['fixed_relative_attack_profile'] and r['fixed_absolute_pitch_order']]
    by_tick=defaultdict(list)
    for r in stable:
        for i,c in enumerate(r['cycles'][:-min_cycles+1]):
            by_tick[c['start_tick']].append((r,i))
    pairs=[];seen=set();pair_checks=0
    for tick,items in sorted(by_tick.items()):
        for (a,i),(b,j) in combinations(items,2):
            if a['line']==b['line']:continue
            pa,pb=a['constant_start_period_ticks'],b['constant_start_period_ticks']
            if pa==pb:continue
            key=(a['series_index'],b['series_index'])
            if key in seen:continue
            pair_checks+=1
            if pair_checks>max_pairs:return blocked('relative_pair_budget')
            n=min(a['cycle_count']-i,b['cycle_count']-j)
            aa=a['cycles'][i:i+n];bb=b['cycles'][j:j+n]
            # Only pair ordinal starts within the common observed extent.
            end=min(a['span_ticks'][1],b['span_ticks'][1])
            pairs_of_cycles=[(x,y) for x,y in zip(aa,bb) if max(x['start_tick'],y['start_tick'])<end]
            if len(pairs_of_cycles)<min_cycles:continue
            seen.add(key)
            relative=[y['start_tick']-x['start_tick'] for x,y in pairs_of_cycles]
            meetings=sorted({c['start_tick'] for c in a['cycles'][i:] if c['start_tick']<end}
                            &{c['start_tick'] for c in b['cycles'][j:] if c['start_tick']<end})
            evidence+=len(relative)*2
            if evidence>max_evidence:return blocked('relative_evidence_budget')
            pairs.append(dict(series_indices=list(key),anchor_tick=tick,common_observed_end_tick=end,
                periods_ticks=[pa,pb],period_ratio=_ratio(Fraction(pb,pa)),
                ordinal_start_note_ids=[[x['note_ids'][0],y['note_ids'][0]] for x,y in pairs_of_cycles],
                relative_start_offsets_ticks=relative,relative_step_ticks=pb-pa,
                predicted_realignment_interval_ticks=lcm(pa,pb),observed_common_starts_ticks=meetings,
                continuous_motion_between_attacks='undetermined'))
    return dict(scope,status='observed',checks=checks,evidence_count=evidence,pair_checks=pair_checks,
                series_count=len(rows),relative_pair_count=len(pairs),
                pitch_process_counts=dict(Counter(r['pitch_process'] for r in rows)),
                multi_attack_series_count=sum(r['attacks_per_cycle']>1 for r in rows),
                varying_pitch_series_count=sum(r['pitch_content']=='varying_pitch' for r in rows),
                pitch_phase_step_series_count=sum(bool(r['pitch_phase_progression']['constant_step_candidates']) for r in rows),
                series=rows,relative_pairs=pairs,
                limits=['all phases and sizes in bounded contiguous encoded runs; not unique motif boundaries',
                    'pitch-order rotation and cyclic rhythm rotation are distinct; gates independent',
                    'ordinal phase motion conditional on selected cycle extent; no continuous interpolation or intention',
                    'single-attack pulses and constant-key cells are not melodic rotations; rhythmic evidence required for constant-key larger cells',
                    'cross-layer comparisons require common observed start'])


def summarize_free_cycles(report):
    return {k:v for k,v in report.items() if k not in ('series','relative_pairs')}
