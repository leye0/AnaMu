"""Compare explicitly corresponding audio windows and project declared MIDI clocks.

A waveform residual is not an instrument stem. Neither spectral coincidence nor
signal energy determines auditory detection, fusion or masking.
"""
from collections import defaultdict
from fractions import Fraction
import math

import numpy as np

from .audio_relations import bounds, channels, db, power_spectrum, signal_level
from .tempo_relations import TempoClock, rational


def _same_shape(a,b):
    a,b=np.asarray(a,dtype=np.float64),np.asarray(b,dtype=np.float64)
    if a.ndim!=2 or a.shape!=b.shape or not a.size or not np.isfinite(a).all() or not np.isfinite(b).all():
        raise ValueError('Finite corresponding sample-by-channel arrays required')
    return a,b


def energy_interaction(a,b):
    """Numerical cross term in a declared sum, not independent acoustic sources."""
    a,b=_same_shape(a,b)
    pa,pb=float(np.mean(a*a)),float(np.mean(b*b));cross=float(np.mean(a*b))
    return {'first_mean_square':pa,'second_mean_square':pb,'mean_product':cross,
            'twice_mean_product':2*cross,'sum_mean_square':float(np.mean((a+b)**2)),
            'sum_of_individual_mean_squares':pa+pb,
            'uncentered_cosine':cross/math.sqrt(pa*pb) if pa and pb else None}


def support_gain_candidates(anchor,support,target_mean_square):
    """Nonnegative scalar gains satisfying an explicit energy target for a sum.

    No output audio is constructed or written. The caller declares the two arrays;
    this algebra does not establish their identity as distinct musical sources.
    """
    relation=energy_interaction(anchor,support)
    a,b,c=(relation['second_mean_square'],2*relation['mean_product'],
           relation['first_mean_square']-float(target_mean_square))
    if not math.isfinite(float(target_mean_square)) or target_mean_square<0:
        raise ValueError('Nonnegative finite target energy required')
    if a==0:
        return dict(relation,target_mean_square=target_mean_square,
                    status='any_nonnegative_gain' if c==0 else 'no_solution',gain_candidates=[])
    disc=b*b-4*a*c
    tolerance=1e-14*max(b*b,abs(4*a*c))
    if disc < -tolerance:
        return dict(relation,target_mean_square=target_mean_square,status='no_solution',gain_candidates=[])
    root=math.sqrt(max(0,disc))
    # Stable quadratic roots, retaining alternatives under destructive interference.
    q=-.5*(b+math.copysign(root,b))
    roots=[q/a,c/q] if q else [-b/(2*a)]
    gains=sorted(set(0.0 if g==0 else g for g in roots if math.isfinite(g) and g>=0))
    rows=[{'gain':g,'gain_db':db(g),'predicted_mean_square':relation['first_mean_square']+b*g+a*g*g} for g in gains]
    return dict(relation,target_mean_square=target_mean_square,status='observed_candidates' if rows else 'no_solution',gain_candidates=rows)


def paired_signal_relation(reference,candidate,sr,bands=(),nfft=None):
    """No inferred delay, normalization, source separation or listening outcome."""
    x,y=_same_shape(reference,candidate);residual=y-x
    a,b,d=(signal_level(z) for z in (x,y,residual))
    px,py=a['mean_square'],b['mean_square'];cross=float(np.mean(x*y))
    fit=cross/px if px else None
    r={'reference_level':a,'candidate_level':b,'residual_level':d,
       'candidate_to_reference_rms_db':db(b['rms']/a['rms']) if a['rms'] else None,
       'residual_to_reference_rms_db':db(d['rms']/a['rms']) if a['rms'] else None,
       'uncentered_cosine':cross/math.sqrt(px*py) if px and py else None,
       'scalar_only_least_squares_gain':fit,
       'scalar_only_residual_rms':signal_level(y-fit*x)['rms'] if fit is not None else None,
       'residual_decomposition':energy_interaction(x,residual),
       'sample_count':len(x),'channels':x.shape[1],
       'limits':['Residual includes every waveform and encoding difference; not an isolated stem.',
                 'No automatic alignment, loudness, masking, fusion, or layer audibility inferred.']}
    if len(x)>=8:
        f,p=power_spectrum(x,sr,nfft);_,q=power_spectrum(y,sr,nfft);_,s=power_spectrum(residual,sr,nfft)
        pt,qt=float(p.sum()),float(q.sum())
        r['normalized_spectral_overlap']=float(np.minimum(p/pt,q/qt).sum()) if pt and qt else None
        r['fft_bin_spacing_hz']=float(f[1]-f[0]);r['window_inverse_seconds_hz']=sr/len(x)
        rows=[]
        for lo,hi in bands:
            if not 0<=lo<hi<=sr/2:raise ValueError('Band outside Nyquist range')
            mask=(f>=lo)&(f<hi if hi<sr/2 else f<=hi)
            pa,pb,pd=(float(v[mask].sum()) for v in (p,q,s))
            rows.append({'band_hz':[lo,hi],'reference_power':pa,'candidate_power':pb,'residual_power':pd,
                         'candidate_to_reference_power_db':db(math.sqrt(pb/pa)) if pa else None,
                         'residual_to_reference_power_db':db(math.sqrt(pd/pa)) if pa else None,
                         'twice_mean_product_hann_band':pb-pa-pd})
        r['bands']=rows
    return r


def compare_audio_inputs(primary,reference,sr,ref_sr,spec):
    """Measure candidate and reference in equally long, explicitly paired windows."""
    if sr!=ref_sr:raise ValueError('Paired audio requires identical sample rates; no resampling inferred')
    if not spec:raise ValueError('Explicit paired audio windows required')
    result=[];ids=set()
    for item in spec:
        name=item['id']
        if name in ids:raise ValueError('Duplicate paired window ID')
        ids.add(name)
        a,b=bounds(item['candidate_seconds'],sr,len(primary));c,d=bounds(item['reference_seconds'],sr,len(reference))
        y=channels(primary,item.get('candidate_channel'))[a:b];x=channels(reference,item.get('reference_channel'))[c:d]
        row=paired_signal_relation(x,y,sr,item.get('bands_hz',[]),item.get('nfft'))
        if 'residual_gain_target_mean_square' in item:
            row['conditional_residual_gain']=support_gain_candidates(x,np.asarray(y,dtype=np.float64)-np.asarray(x,dtype=np.float64),
                    item['residual_gain_target_mean_square'])
        result.append(dict(row,id=name,candidate_samples=[a,b],reference_samples=[c,d],
                           candidate_channel=item.get('candidate_channel'),reference_channel=item.get('reference_channel')))
    return result


def project_midi_clock(features,x,sr,spec):
    """Exact SMF tick-to-sample projection under an explicitly declared offset.

    The before/after levels are measurements of the supplied mix, not attribution
    of a sound or detection of perceived attacks. There is no score following.
    """
    zero=Fraction(str(spec['audio_seconds_at_midi_tick_zero']))
    allowed=spec.get('layers')
    layers=None if allowed is None else {tuple(row) for row in allowed}
    present={(n['track'],n['channel']) for n in features['notes']}
    if layers is not None and not layers<=present:
        raise ValueError('Declared MIDI layers not present in source')
    z=channels(x,spec.get('channel'))
    before=round(Fraction(str(spec.get('before_ms',20)))*sr/1000)
    after=round(Fraction(str(spec.get('after_ms',20)))*sr/1000)
    if min(before,after)<=0:raise ValueError('Positive projection measurement windows required')
    tempos=defaultdict(set)
    for event in features['tempo_events']:tempos[event['tick']].add(event['microseconds_per_quarter'])
    if any(len(v)>1 for v in tempos.values()):
        return {'status':'conflicting_tempo_commands','groups':[],'contract':'No tempo conflict resolved automatically'}
    clock=TempoClock(features['ticks_per_quarter'],[(t,next(iter(v))) for t,v in tempos.items()])
    pairing_ok=not ({w['kind'] for w in features['warnings']}&{'unmatched_attack','unmatched_release','overlapping_same_key'})
    dates=defaultdict(list);outside=0;excluded=0;ids=[]
    for n in features['notes']:
        if layers is not None and (n['track'],n['channel']) not in layers:
            excluded+=1;continue
        coord=(zero+clock.at(n['onset_tick'])/1000000)*sr
        if not 0<=coord<len(z):outside+=1;continue
        release=(zero+clock.at(n['release_tick'])/1000000)*sr if pairing_ok and n['release_tick'] is not None else None
        entry={'note_id':n['id'],'track':n['track'],'channel':n['channel'],'key':n['midi_key'],
               'release_sample_rational':rational(release) if release is not None else None}
        if features['profile_declared']=='gm1' and n['channel']!=9:
            entry['nominal_equal_tempered_hz_a440']=440*2**((n['midi_key']-69)/12)
        dates[n['onset_tick']].append(entry);ids.append(n['id'])
    rows=[]
    for tick,notes in sorted(dates.items()):
        coord=(zero+clock.at(tick)/1000000)*sr;idx=round(coord)
        a,b,c=idx-before,idx,idx+after
        left=signal_level(z[a:b]) if 0<=a<b<=len(z) else None
        right=signal_level(z[b:c]) if 0<=b<c<=len(z) else None
        rows.append({'midi_tick':tick,'audio_sample_rational':rational(coord),'rounded_audio_sample':idx,
                     'notes':notes,'before_samples':[a,b],'after_samples':[b,c],
                     'before_level':left,'after_level':right,
                     'after_to_before_rms_db':db(right['rms']/left['rms']) if left and right and left['rms'] else None})
    return {'status':'projected_under_declared_offset','audio_seconds_at_midi_tick_zero':rational(zero),
            'midi_sha256':features['sha256'],'tempo_commands':features['tempo_events'],
            'default_tempo_used_before_first_command':0 not in tempos,'sample_rate':sr,
            'projected_attack_count':len(ids),'outside_audio_attack_count':outside,'excluded_attack_count':excluded,
            'release_pairing_available':pairing_ok,'groups':rows,'spec':spec,
            'contract':'Nominal SMF clock, exact rational sample coordinates, explicit offset/layers. No alignment estimation, acoustic onset or voice/source attribution.'}
