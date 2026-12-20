"""Evaluate explicit spectra over written key-down arrangements, not their rendered sound."""
from collections import defaultdict
from functools import lru_cache
from itertools import combinations
from math import fsum, isfinite

from .spectral_pitch import frequency_at_cents, partial_pair, positive, validate_partials
from .layer_exposure import (exposure_pairs, exposure_frame, exposure_summaries,
    exposure_ensembles, ensemble_frame, ensemble_summaries)
from .note_exposure import phase_count, phase_comparisons, note_exposure_profiles


def _layer(row):
    return row['track'],row['channel']


def _profiles(spec):
    result={}
    for name,p in spec['profiles'].items():
        if not name or not p.get('provenance'):raise ValueError('Profile ID and provenance required')
        rows=validate_partials(p['partials'])
        if len(rows)>32:raise ValueError('Voicing profiles support at most 32 components')
        result[name]=(positive(p['fundamental_hz']),rows)
    if not result:raise ValueError('At least one explicit spectral profile required')
    return result


def _assignments(scenario,profiles,scope):
    mapping={}
    for row in scenario['assignments']:
        layer=_layer(row);name=row['profile'];gain=float(row.get('gain',1));offset=float(row.get('offset_cents',0))
        if layer in mapping or layer not in scope or name not in profiles or not isfinite(gain) or gain<0 or not isfinite(offset):
            raise ValueError('Invalid, duplicate or out-of-scope spectral assignment')
        mapping[layer]=(name,gain,offset)
    return mapping


def active_frames(notes,end_tick):
    changes=defaultdict(lambda:[[],[]]);changes[0];changes[end_tick]
    for n in notes:
        a,b=n['onset_tick'],n['release_tick']
        if b is None or not 0<=a<b<=end_tick:raise ValueError('Complete positive note gates required')
        changes[a][0].append(n);changes[b][1].append(n)
    active={};times=sorted(changes)
    for a,b in zip(times,times[1:]):
        starts,ends=changes[a]
        for n in ends:active.pop(n['id'])
        for n in starts:active[n['id']]=n
        yield a,b,sorted(active.values(),key=lambda n:(n['midi_key'],n['track'],n['channel'],n['id']))


def _scope_summaries(frames,spans):
    result=[]
    for span in spans:
        a,b=span['span_ticks'];eligible=blocked=empty_or_single=0;rough=[];weights=[]
        for row in frames:
            x,y=row['span_ticks'];dt=max(0,min(y,b)-max(x,a))
            if not dt:continue
            if row['status']=='blocked_unassigned_profiles' or row['status']=='blocked_density':blocked+=dt
            elif row['status']=='fewer_than_two_notes':empty_or_single+=dt
            else:
                eligible+=dt;rough.append(dt*row['between_note_weighted_sum']);weights.append(dt*row['amplitude_product_sum'])
        total=fsum(rough);weight=fsum(weights)
        result.append(dict(span,eligible_coactive_ticks=eligible,blocked_ticks=blocked,empty_or_single_ticks=empty_or_single,
            mean_between_note_sum_over_eligible_ticks=total/eligible if eligible else None,
            pair_weighted_mean_over_eligible_ticks=total/weight if weight else None,
            integrated_sum_ticks=total,integrated_amplitude_product_ticks=weight))
    return result


def analyze_spectral_voicing(features,spec):
    """Use same pair kernel as frequency/partial studies, with explicit counterfactual spectra.

    No program-to-spectrum lookup, velocity response, sustain, pitch-bend or audio
    synthesis. Only registered MIDI keys and literal positive key-down intervals.
    """
    if features['profile_declared']!='gm1':raise ValueError('Explicit GM1 required for pitched scope')
    if {w['kind'] for w in features['warnings']}&{'overlapping_same_key','unmatched_attack','unmatched_release','zero_key_duration'}:
        raise ValueError('Ambiguous or incomplete note gates')
    pitched=[n for n in features['notes'] if n['channel']!=9];present={_layer(n) for n in pitched}
    scope={tuple(x) for x in spec.get('layers',sorted(present))}
    if not scope or not scope<=present:raise ValueError('Explicit layers must be present pitched layers')
    notes=[n for n in pitched if _layer(n) in scope];profiles=_profiles(spec);a4=positive(spec.get('reference_a4_hz',440))
    end=features['end_tick'];spans=spec.get('spans',[{'id':'whole','span_ticks':[0,end]}]);ids=set()
    for s in spans:
        a,b=s['span_ticks']
        if not isinstance(s['id'],str) or s['id'] in ids or type(a)!=int or type(b)!=int or not 0<=a<b<=end:
            raise ValueError('Invalid or duplicate summary span')
        ids.add(s['id'])
    threshold=positive(spec.get('near_erb_distance',1));frames=list(active_frames(notes,end))
    directed_pairs=exposure_pairs(spec,scope);ensembles=exposure_ensembles(spec,scope)
    bins=phase_count(spec,ensembles);compare_spans=phase_comparisons(spec,spans,bins)
    scenarios=spec['scenarios'];scenario_ids=set();out=[]
    if not 1<=len(scenarios)<=16:raise ValueError('Require 1..16 explicit scenarios')
    @lru_cache(maxsize=4096)
    def realized(name,key,gain,offset):
        f0,p=profiles[name];f=frequency_at_cents(a4,100*(key-69)+offset)
        return tuple(dict(r,frequency_hz=r['frequency_hz']*f/f0,amplitude=r['amplitude']*gain) for r in p)
    @lru_cache(maxsize=8192)
    def pair_result(first,second):
        a,b=realized(*first),realized(*second);rows=[partial_pair(x,y) for x in a for y in b]
        weight=fsum(r['amplitude_product'] for r in rows);rough=fsum(r['weighted_roughness'] for r in rows)
        near=[r for r in rows if r['erb_model_frequency_scope'] and r['erb_rate_distance']<=threshold]
        return {'partial_pair_count':len(rows),'amplitude_product_sum':weight,'weighted_sum':rough,
                'weighted_mean':rough/weight if weight else None,
                'near_erb_pair_count':len(near),'near_erb_amplitude_product_sum':fsum(r['amplitude_product'] for r in near),
                'out_of_erb_scope_pairs':sum(not r['erb_model_frequency_scope'] for r in rows),
                'largest_contributions':sorted(rows,key=lambda r:r['weighted_roughness'],reverse=True)[:3]}
    for scenario in scenarios:
        sid=scenario['id']
        if not isinstance(sid,str) or not sid or sid in scenario_ids:raise ValueError('Unique scenario IDs required')
        scenario_ids.add(sid);mapping=_assignments(scenario,profiles,scope);rows=[];exposure_rows=[];ensemble_rows=[]
        for a,b,active in frames:
            if directed_pairs:
                exposure_rows.extend(exposure_frame(active,mapping,realized,directed_pairs,threshold,(a,b)))
            if ensembles:
                ensemble_rows.extend(ensemble_frame(active,mapping,realized,ensembles,threshold,(a,b)))
            row={'span_ticks':[a,b],'note_ids':[n['id'] for n in active],'keys':[n['midi_key'] for n in active]}
            missing=[n['id'] for n in active if _layer(n) not in mapping]
            if missing:rows.append(dict(row,status='blocked_unassigned_profiles',unassigned_note_ids=missing));continue
            if len(active)<2:rows.append(dict(row,status='fewer_than_two_notes'));continue
            if len(active)>32:rows.append(dict(row,status='blocked_density'));continue
            pairs=[]
            for x,y in combinations(active,2):
                args=[]
                for n in (x,y):
                    name,gain,offset=mapping[_layer(n)];args.append((name,n['midi_key'],gain,offset))
                p=pair_result(*args)
                pairs.append(dict(p,note_ids=[x['id'],y['id']],keys=[x['midi_key'],y['midi_key']],
                    layers=[list(_layer(x)),list(_layer(y))],profiles=[args[0][0],args[1][0]]))
            rough=fsum(p['weighted_sum'] for p in pairs);weight=fsum(p['amplitude_product_sum'] for p in pairs)
            rows.append(dict(row,status='conditional_model',pairs=pairs,between_note_weighted_sum=rough,
                amplitude_product_sum=weight,between_note_weighted_mean=rough/weight if weight else None,
                note_pair_count=len(pairs),near_erb_pair_count=sum(p['near_erb_pair_count'] for p in pairs)))
        scenario_result={'id':sid,'assignments':scenario['assignments'],'frames':rows,'summaries':_scope_summaries(rows,spans)}
        if directed_pairs or ensembles:
            exposure={'frames':exposure_rows,'summaries':exposure_summaries(exposure_rows,directed_pairs,spans,notes)}
            if ensembles:
                exposure.update(ensemble_frames=ensemble_rows,ensemble_summaries=ensemble_summaries(ensemble_rows,ensembles,spans,notes))
            if bins is not None:
                exposure['note_phases']=note_exposure_profiles(ensemble_rows,ensembles,spans,notes,bins,compare_spans)
            scenario_result['layer_exposure']=exposure
        out.append(scenario_result)
    return {'midi_sha256':features['sha256'],'ticks_per_quarter':features['ticks_per_quarter'],
            'scope_layers':sorted(scope),'selected_attacks':len(notes),'excluded_pitched_attacks':len(pitched)-len(notes),
            'excluded_percussion_attacks':len(features['notes'])-len(pitched),'near_erb_distance':threshold,
            'spec':spec,'scenarios':out,'limits':['Conditional frequency-scaled profiles, not actual MIDI render or instrument identity.',
                'No velocity-to-amplitude mapping, pitch bends, sustain, phase interference, perceptual masking or consonance verdict.',
                'Literal key-down tick weights; between-note interactions only, not within-note roughness or acoustic energy.',
                'Missing active assignment blocks the roughness frame; directed exposure requires only the declared pair. Excluded layers are outside declared scope.',
                'Directed proximity uses squared component amplitudes within a hard ERB-rate neighborhood (100–10000 Hz), not a calibrated masking filter. Competitors outside the declared pair or ensemble are not included.',
                'Ensemble removal marginals are conditional recalculations on the same target mass and time; they are not additive or causal acoustic effects.']}
