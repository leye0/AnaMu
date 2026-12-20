"""Frequency, pitch grids and conditional spectral interactions, not listening verdicts."""
from math import exp, isfinite, log2, log10, fsum
from itertools import combinations


def positive(x):
    x=float(x)
    if not isfinite(x) or x<=0:raise ValueError('Positive finite value required')
    return x


def cents(frequency,reference):
    return 1200*log2(positive(frequency)/positive(reference))


def frequency_at_cents(reference,offset):
    return positive(positive(reference)*2**(float(offset)/1200))


def grid_projection(frequency,reference_hz=440,divisions=12):
    if type(divisions)!=int or not 1<=divisions<=1200:raise ValueError('Invalid equal divisions of octave')
    value=cents(frequency,reference_hz);step=1200/divisions
    lo=int(value//step);hi=lo+1
    rows=[{'degree_from_reference':i,'frequency_hz':frequency_at_cents(reference_hz,i*step),
           'residual_cents':value-i*step} for i in (lo,hi)]
    minimum=min(abs(r['residual_cents']) for r in rows)
    return {'divisions':divisions,'reference_hz':reference_hz,'cents_from_reference':value,
            'nearest':[r for r in rows if abs(abs(r['residual_cents'])-minimum)<1e-9]}


def erb_hz(frequency):
    return 24.7*(1+0.00437*positive(frequency))


def erb_rate(frequency):
    return 21.4*log10(1+0.00437*positive(frequency))


def partials_from_harmonic_profile(profile,min_relative_db=-50):
    """Read selected local peaks; search-edge peaks excluded, not certified sources."""
    if not isfinite(min_relative_db) or min_relative_db>0:raise ValueError('Invalid relative cutoff')
    rows=[];excluded=[]
    for r in profile.get('harmonics',[]):
        p=r.get('peak');level=r.get('relative_to_fundamental_db')
        if not p or level is None or level<min_relative_db or p['at_search_edge']:
            excluded.append(r['rank']);continue
        rows.append({'id':str(r['rank']),'frequency_hz':p['frequency_hz'],'amplitude':10**(level/20),'rank':r['rank']})
    return rows,excluded


def validate_partials(rows):
    if not 1<=len(rows)<=256:raise ValueError('Require 1..256 explicitly supplied components')
    ids=set();out=[]
    for r in rows:
        uid=r['id'];f=positive(r['frequency_hz']);a=float(r['amplitude'])
        if not isinstance(uid,str) or not uid or uid in ids or not isfinite(a) or a<0:raise ValueError('Invalid partial ID or amplitude')
        ids.add(uid);out.append(dict(r,frequency_hz=f,amplitude=a))
    return out


def spectral_grid(rows,reference_hz=440,divisions=(12,24,36,72),fundamental_hz=None):
    out=[]
    for r in validate_partials(rows):
        row={'partial_id':r['id'],'frequency_hz':r['frequency_hz'],'amplitude':r['amplitude'],
             'grids':[grid_projection(r['frequency_hz'],reference_hz,d) for d in divisions]}
        if fundamental_hz is not None and r.get('rank') is not None:
            target=positive(fundamental_hz)*positive(r['rank'])
            row.update(harmonic_target_hz=target,harmonic_residual_cents=cents(r['frequency_hz'],target))
        out.append(row)
    return out


def partial_pair(a,b):
    """Sethares-shaped kernel with explicit amplitude-product weighting."""
    f,g=sorted((positive(a['frequency_hz']),positive(b['frequency_hz'])))
    delta=g-f;s=.24/(.0207*f+18.96);x=s*delta
    w=a['amplitude']*b['amplitude'];kernel=exp(-3.5*x)-exp(-5.75*x)
    return {'ids':[a['id'],b['id']],'separation_hz':delta,'separation_cents':cents(g,f),
            'erb_rate_distance':erb_rate(g)-erb_rate(f),'erb_hz_at_geometric_center':erb_hz((f*g)**.5),
            'erb_model_frequency_scope':100<=f<=g<=10000,
            'amplitude_product':w,'kernel':kernel,'weighted_roughness':w*kernel}


def _aggregate(pairs):
    pairs=list(pairs);weight=fsum(r['amplitude_product'] for r in pairs)
    rough=fsum(r['weighted_roughness'] for r in pairs)
    return {'pair_count':len(pairs),'weighted_sum':rough,'amplitude_product_sum':weight,
            'weighted_mean':rough/weight if weight else None,'pairs':pairs}


def spectral_interactions(first,second=None):
    a=validate_partials(first);within_a=_aggregate(partial_pair(x,y) for x,y in combinations(a,2))
    result={'within_first':within_a,'model':'Sethares-shaped exponential kernel; amplitude product; arbitrary relative units',
            'limits':['No phase, level calibration, nonlinear auditory processing, temporal masking or listening judgment.',
                      'ERB distance is an approximate frequency-selectivity coordinate, not a masking threshold.']}
    if second is not None:
        b=validate_partials(second)
        result.update(within_second=_aggregate(partial_pair(x,y) for x,y in combinations(b,2)),
                      between=_aggregate(partial_pair(x,y) for x in a for y in b))
    return result


def transpose_partials(rows,offset_cents,gain=1):
    gain=float(gain)
    if not isfinite(gain) or gain<0:raise ValueError('Finite nonnegative gain required')
    return [dict(r,frequency_hz=frequency_at_cents(r['frequency_hz'],offset_cents),amplitude=r['amplitude']*gain) for r in validate_partials(rows)]


def interval_scan(rows,offsets_cents,second_gain=1):
    """Counterfactual scaling of the supplied spectrum, not a rendering or instrument model."""
    a=validate_partials(rows);offsets=sorted(set(float(v) for v in offsets_cents))
    if not offsets or len(offsets)>5000 or not all(isfinite(v) for v in offsets):raise ValueError('Invalid interval grid')
    if len(a)*len(a)*len(offsets)>2000000:raise ValueError('Interval grid exceeds pair budget')
    values=[]
    for offset in offsets:
        b=transpose_partials(a,offset,second_gain)
        score=_aggregate(partial_pair(x,y) for x in a for y in b)
        values.append({'offset_cents':offset,'ratio':2**(offset/1200),'between_weighted_sum':score['weighted_sum'],
                       'between_weighted_mean':score['weighted_mean']})
    minima=[r for i,r in enumerate(values[1:-1],1) if r['between_weighted_sum']<=values[i-1]['between_weighted_sum'] and r['between_weighted_sum']<=values[i+1]['between_weighted_sum'] and (r['between_weighted_sum']<values[i-1]['between_weighted_sum'] or r['between_weighted_sum']<values[i+1]['between_weighted_sum'])]
    return {'samples':values,'interior_grid_minima':minima,'second_gain':second_gain,
            'contract':'Discrete minima on supplied offsets only; no perceptual or compositional preference inferred.'}


def analyze_spectral_data(spec):
    rows=validate_partials(spec['partials']);reference=spec.get('reference_hz',440)
    result={'provenance':spec['provenance'],'partial_data':rows,'grid_projections':spectral_grid(rows,reference,spec.get('divisions',[12,24,36,72]),spec.get('fundamental_hz')),
            'interactions':spectral_interactions(rows,spec.get('second_partials'))}
    if spec.get('microtonal_evidence'):
        from .microtonal_pitch import harmonic_tuning_evidence
        result['microtonal_tuning']=harmonic_tuning_evidence(rows,reference,spec.get('divisions',[12,24,36,72]),spec.get('fundamental_hz'),spec.get('reference_semitones',69))
    if 'scan_offsets_cents' in spec:result['interval_scan']=interval_scan(rows,spec['scan_offsets_cents'],spec.get('second_gain',1))
    return result
