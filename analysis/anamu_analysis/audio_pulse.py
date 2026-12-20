"""Conditional recurrence and accent relief, not an inferred beat or meter."""
from math import ceil, isfinite, log10
from numbers import Integral

import numpy as np


def _correlation(x, y):
    x = np.asarray(x, dtype=np.float64)
    y = np.asarray(y, dtype=np.float64)
    a, b = x - x.mean(), y - y.mean()
    na, nb = np.linalg.norm(a), np.linalg.norm(b)
    if na == 0 or nb == 0:
        return None
    return float(np.clip(np.dot(a / na, b / nb), -1, 1))


def _finite(value, label):
    value = float(value)
    if not isfinite(value):
        raise ValueError(f'Nonfinite {label}')
    return value


def _sample_count(seconds, sr, label):
    n = round(_finite(seconds, label) * sr)
    if n < 1:
        raise ValueError(f'{label} must span at least one sample')
    return n


def temporal_features(x, sr, start, end, window_seconds=.02, hop_seconds=.01,
                      flux_log_scale=1000):
    """Finite windows, channel-energy RMS and positive log spectral flux.

    No mono summation or padding across a selected window's boundary.
    Flux compares successive complete frames; its first value is unavailable.
    """
    x = np.asarray(x)
    if x.ndim != 2 or not 0 <= start < end <= len(x) or sr <= 0:
        raise ValueError('Expected valid sample span of samples-by-channels audio')
    n = _sample_count(window_seconds, sr, 'window')
    hop = _sample_count(hop_seconds, sr, 'hop')
    scale = _finite(flux_log_scale, 'flux scale')
    if n < 4 or n > 65536 or scale <= 0 or hop > n:
        raise ValueError('Invalid frame geometry or flux scale')
    count = 1 + (end-start-n)//hop
    if count < 3 or count > 200000:
        raise ValueError('Require 3 to 200000 complete frames')
    taper = np.hanning(n)
    norm = float(taper.sum())
    rows = []
    previous = None
    for a in range(start, end-n+1, hop):
        frame = np.asarray(x[a:a+n], dtype=np.float64)
        if not np.all(np.isfinite(frame)):
            raise ValueError('Nonfinite audio samples')
        power = float(np.mean(frame*frame))
        # Channel-mean magnitude-squared, then magnitude; no phase cancellation.
        z = np.fft.rfft(frame*taper[:, None], axis=0)
        mag = np.sqrt(np.mean(np.abs(z)**2, axis=1))/norm
        compressed = np.log1p(scale*mag)
        flux = None if previous is None else float(np.maximum(compressed-previous, 0).mean())
        previous = compressed
        rows.append({'sample_span': [a, a+n], 'center_sample': a+(n-1)/2,
                     'rms': power**.5, 'positive_log_spectral_flux': flux})
    return {'window_samples': n, 'hop_samples': hop, 'flux_log_scale': scale,
            'frames': rows}


def recurrence_profile(features, sr, periods_seconds, min_overlap_fraction=.4):
    """Lag correlation of two feature series, with explicit support and resolution."""
    fraction = _finite(min_overlap_fraction, 'minimum overlap fraction')
    if not 0 < fraction <= 1:
        raise ValueError('Minimum overlap fraction must be in (0, 1]')
    if not periods_seconds or len(periods_seconds) > 1024:
        raise ValueError('Provide 1 to 1024 candidate periods')
    hop = features['hop_samples']
    frames = features['frames']
    rows = []
    for seconds in periods_seconds:
        seconds = _finite(seconds, 'candidate period')
        lag = round(seconds*sr/hop)
        if lag < 1:
            raise ValueError('Candidate period shorter than one rounded hop')
        row = {'candidate_seconds': seconds, 'lag_frames': lag,
               'evaluated_seconds': lag*hop/sr, 'series': {}}
        for name in ('rms', 'positive_log_spectral_flux'):
            vals = np.array([r[name] for r in frames if r[name] is not None])
            overlap = max(0, len(vals)-lag)
            status = 'insufficient_overlap'
            corr = None
            if overlap >= max(3, ceil(fraction*len(vals))):
                corr = _correlation(vals[:-lag], vals[lag:])
                status = 'measured' if corr is not None else 'constant_overlap'
            row['series'][name] = {'status': status, 'overlap_frames': overlap,
                'available_frames': len(vals), 'observed_periods_in_center_span': (len(vals)-1)/lag,
                'correlation': corr}
        rows.append(row)
    return rows


def subdivision_relief(x, sr, start, end, spec):
    """Compare declared phase accent patterns on equal-duration sample windows.

    An origin, subdivision duration and phase count are supplied, not inferred.
    Every cycle must be complete in the chosen audio scope.
    """
    x = np.asarray(x)
    if x.ndim != 2 or not 0 <= start < end <= len(x) or sr <= 0:
        raise ValueError('Expected valid sample span of samples-by-channels audio')
    origin = _finite(spec['origin_seconds'], 'origin')*sr
    period = _finite(spec['period_seconds'], 'subdivision period')*sr
    count = spec['cycle_subdivisions']
    cycles = spec.get('cycles', 1)
    if (not isinstance(count, Integral) or isinstance(count, bool) or
        not isinstance(cycles, Integral) or isinstance(cycles, bool) or
        not 2 <= count <= 256 or not 1 <= cycles <= 10000 or count*cycles > 100000):
        raise ValueError('Invalid cycle geometry')
    lo, hi = [_finite(v, 'relative window')*sr for v in spec['relative_window_seconds']]
    width = round(hi-lo)
    if not 0 <= lo < hi <= period or width < 1:
        raise ValueError('Require nonempty measurement window inside one subdivision')
    if round(origin) < start or round(origin+cycles*count*period) > end:
        raise ValueError('Incomplete declared subdivision cycles')
    rows = []
    powers = np.zeros(count)
    for j in range(cycles*count):
        a = round(origin+j*period+lo)
        b = a+width
        if not start <= a < b <= end or b > round(origin+(j+1)*period):
            raise ValueError('Subdivision window outside declared scope or subdivision')
        segment = np.asarray(x[a:b], dtype=np.float64)
        if not np.all(np.isfinite(segment)):
            raise ValueError('Nonfinite audio samples')
        power = float(np.mean(segment*segment))
        phase = j % count
        powers[phase] += power
        rows.append({'cycle': j//count, 'phase': phase, 'sample_span': [a,b],
                     'mean_square': power, 'rms': power**.5})
    powers /= cycles
    rms = np.sqrt(powers)
    hypotheses = []
    ids = set()
    for h in spec.get('hypotheses', []):
        name, accents = h['id'], h['accent_phases']
        if not isinstance(name, str) or not name or name in ids:
            raise ValueError('Unique nonempty hypothesis IDs required')
        ids.add(name)
        if (any(not isinstance(v, Integral) or isinstance(v, bool) for v in accents)
            or not 0 < len(accents) < count or len(set(accents)) != len(accents)
            or any(not 0 <= v < count for v in accents)):
            raise ValueError('Hypothesis must specify unique accented and unaccented phases')
        mask = np.array([i in accents for i in range(count)])
        strong, weak = float(powers[mask].mean()), float(powers[~mask].mean())
        hypotheses.append({'id': name, 'accent_phases': accents,
            'accent_mean_square': strong, 'other_mean_square': weak,
            'accent_to_other_db': 10*log10(strong/weak) if strong>0 and weak>0 else None,
            'rms_pattern_correlation': _correlation(rms, mask.astype(float))})
    return {'origin_seconds': origin/sr, 'period_seconds': period/sr,
            'cycle_subdivisions': count, 'cycles': cycles, 'window_samples': width,
            'relative_window_seconds': spec['relative_window_seconds'],
            'subdivisions': rows, 'phase_mean_square': powers.tolist(),
            'phase_rms': rms.tolist(), 'hypotheses': hypotheses}


def analyze_rhythm_window(x, sr, start, end, spec):
    """One shared evaluator for recurrence and conditional accent hypotheses."""
    result = {'sample_span': [start,end], 'sample_rate': sr,
              'limits': ['Acoustic feature recurrence is not an identified tactus or tempo.',
                         'Declared grid and phase hypotheses do not identify perceived meter.',
                         'RMS is signal level, not calibrated loudness; flux is not an onset detector.']}
    if 'periods_seconds' in spec:
        features = temporal_features(x,sr,start,end,spec.get('window_seconds',.02),
                                    spec.get('hop_seconds',.01),spec.get('flux_log_scale',1000))
        result['temporal_features'] = features
        result['min_overlap_fraction'] = spec.get('min_overlap_fraction',.4)
        result['recurrence'] = recurrence_profile(features,sr,spec['periods_seconds'],
                                                   spec.get('min_overlap_fraction',.4))
    if 'subdivision' in spec:
        result['subdivision_relief'] = subdivision_relief(x,sr,start,end,spec['subdivision'])
    if 'recurrence' not in result and 'subdivision_relief' not in result:
        raise ValueError('Specify recurrence periods or a subdivision grid')
    return result


def rhythm_sensitivity(windows, window_ids):
    """Confront fixed hypotheses across explicitly declared channel/origin variants."""
    if len(window_ids)<2 or len(set(window_ids))!=len(window_ids):
        raise ValueError('Require at least two distinct rhythm windows')
    rows=[windows[name]['rhythm'] for name in window_ids]
    def contract(row):
        relief=row.get('subdivision_relief')
        grid=None if relief is None else (relief['period_seconds'],relief['cycle_subdivisions'],
            relief['cycles'],relief['window_samples'],relief['relative_window_seconds'],[(h['id'],h['accent_phases']) for h in relief['hypotheses']])
        feat=row.get('temporal_features')
        recurrence=None if feat is None else (feat['window_samples'],feat['hop_samples'],feat['flux_log_scale'],row['min_overlap_fraction'],
            [(p['candidate_seconds'],p['lag_frames']) for p in row['recurrence']])
        return row['sample_rate'],row['sample_span'][1]-row['sample_span'][0],grid,recurrence
    if any(contract(row)!=contract(rows[0]) for row in rows[1:]):
        raise ValueError('Rhythm variants must share periods, frame geometry and accent hypotheses')
    def summarize(keys, values):
        # Do not rank incomplete variants as if missing evidence were zero.
        winners=[]
        for vals in values:
            if any(v is None for v in vals):winners.append(None);continue
            best=max(vals)
            winners.append([k for k,v in zip(keys,vals) if abs(v-best)<=1e-9])
        complete=all(w is not None for w in winners)
        ranges=[]
        for i,k in enumerate(keys):
            known=[v[i] for v in values if v[i] is not None]
            ranges.append({'candidate':k,'measured_variants':len(known),
                           'min':min(known) if known else None,'max':max(known) if known else None})
        return {'ranges':ranges,'winners_by_window':dict(zip(window_ids,winners)),
                'common_maximizers':([k for k in keys if all(k in w for w in winners)] if complete else None)}
    result={'window_ids':window_ids,'limits':['Descriptive sensitivity only within supplied variants; no estimated alignment or perceptual verdict.']}
    if 'recurrence' in rows[0]:
        keys=[p['candidate_seconds'] for p in rows[0]['recurrence']]
        result['recurrence']={name:summarize(keys,[[p['series'][name]['correlation'] for p in r['recurrence']] for r in rows])
                              for name in ('rms','positive_log_spectral_flux')}
    if 'subdivision_relief' in rows[0] and rows[0]['subdivision_relief']['hypotheses']:
        keys=[h['id'] for h in rows[0]['subdivision_relief']['hypotheses']]
        result['accent_relief']={name:summarize(keys,[[h[name] for h in r['subdivision_relief']['hypotheses']] for r in rows])
                                  for name in ('accent_to_other_db','rms_pattern_correlation')}
    return result
