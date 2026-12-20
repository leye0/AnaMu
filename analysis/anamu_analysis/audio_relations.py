"""Signal observations, independent of instrument, musical role or listening verdict."""
from __future__ import annotations

import hashlib
import json
import math
from pathlib import Path
import subprocess

import numpy as np


def _run(args):
    try:
        result = subprocess.run(args, check=True, capture_output=True)
    except FileNotFoundError as exc:
        raise ValueError('Audio decoding requires ffmpeg and ffprobe') from exc
    except subprocess.CalledProcessError as exc:
        raise ValueError('Audio decode failed: '+exc.stderr.decode(errors='replace')[-2000:]) from exc
    return result.stdout


def decode_audio(path):
    """First audio stream at its original sample rate and channel count, float PCM."""
    path = Path(path).resolve()
    info = json.loads(_run(['ffprobe','-v','error','-select_streams','a:0','-show_streams','-of','json',str(path)]))
    if len(info['streams']) != 1:
        raise ValueError('One selected audio stream required')
    stream = info['streams'][0]
    sr, ch = int(stream['sample_rate']), int(stream['channels'])
    if sr <= 0 or ch <= 0:
        raise ValueError('Invalid audio format')
    raw = _run(['ffmpeg','-v','error','-xerror','-i',str(path),'-map','0:a:0','-vn','-sn','-dn','-c:a','pcm_f32le','-f','f32le','pipe:1'])
    samples = np.frombuffer(raw,dtype='<f4')
    if not len(samples) or len(samples)%ch or not np.isfinite(samples).all():
        raise ValueError('Empty, nonfinite or incomplete PCM')
    x = samples.reshape(-1,ch)
    digest = hashlib.sha256()
    with path.open('rb') as f:
        for block in iter(lambda:f.read(1024*1024),b''):
            digest.update(block)
    return x, sr, {'sha256':digest.hexdigest(),'sample_rate':sr,'channels':ch,'samples_per_channel':len(x),
        'duration_seconds':len(x)/sr,'stream_index':stream['index'],'codec':stream.get('codec_name'),
        'decoder':_run(['ffmpeg','-version']).decode().splitlines()[0],
        'time_basis':'decoded PCM sample index; no resampling, normalization or inferred MIDI offset'}


def db(value):
    return 20*math.log10(value) if value>0 else None


def bounds(seconds,sr,length):
    if len(seconds)!=2 or not all(math.isfinite(float(t)) for t in seconds):
        raise ValueError('Expected finite start and end seconds')
    a,b=(round(float(t)*sr) for t in seconds)
    if not 0<=a<b<=length:
        raise ValueError('Audio window outside decoded samples')
    return a,b


def channels(x,channel):
    if channel is None:
        return x
    if type(channel)!=int or not 0<=channel<x.shape[1]:
        raise ValueError('Channel index outside audio stream')
    return x[:,channel:channel+1]


def signal_level(x):
    y=np.asarray(x,dtype=np.float64)
    mean_square=float(np.mean(y*y));peak=float(np.max(np.abs(y)))
    return {'mean_square':mean_square,'rms':math.sqrt(mean_square),'rms_dbfs':db(math.sqrt(mean_square)),
            'sample_peak':peak,'sample_peak_dbfs':db(peak),'samples_at_or_above_full_scale':int(np.sum(np.abs(y)>=1)),
            'channel_rms':[float(v) for v in np.sqrt(np.mean(y*y,axis=0))]}


def rms_envelope(x,sr,start,end,window_ms=20,hop_ms=5):
    n,hop=(round(v*sr/1000) for v in (window_ms,hop_ms))
    if n<=0 or hop<=0 or end-start<n:
        raise ValueError('RMS frame does not fit window')
    z=np.asarray(x[start:end],dtype=np.float64)
    power=np.mean(z*z,axis=1)
    sums=np.r_[0.,np.cumsum(power)]
    starts=np.arange(0,len(z)-n+1,hop)
    rms=np.sqrt(np.maximum(0,(sums[starts+n]-sums[starts])/n))
    centers=start+starts+n/2
    return centers,rms,n,hop


def _crossing(centers,values,level,above,run):
    flags=values>=level if above else values<=level
    hits=np.flatnonzero(np.convolve(flags.astype(int),np.ones(run,dtype=int),mode='valid')==run) if len(flags)>=run else []
    if not len(hits):return None
    i=int(hits[0]);return {'center_sample':float(centers[i]),'rms':float(values[i]),'run_frames':run,
                           'starts_at_first_frame':i==0}


def envelope_transition(x,sr,search,reference,direction='rise',window_ms=20,hop_ms=5,run=3):
    """Compare a sustained 10/90% crossing against an explicit RMS reference.

    A boundary-censored crossing is not a measured transition duration.
    """
    if direction not in ('rise','fall') or type(run)!=int or run<1:
        raise ValueError('Invalid transition direction or run')
    a,b=search;c,d=reference
    t,v,n,hop=rms_envelope(x,sr,a,b,window_ms,hop_ms)
    _,ref,_,_=rms_envelope(x,sr,c,d,window_ms,hop_ms)
    level=float(np.median(ref))
    result={'search_samples':[a,b],'reference_samples':[c,d],'reference_rms':level,'window_samples':n,'hop_samples':hop,
            'direction':direction,'thresholds':[0.1,0.9],'frames_required':run,
            'envelope':[{'center_sample':float(i),'rms':float(y)} for i,y in zip(t,v)]}
    if not level:
        return dict(result,status='silent_reference',crossings=None,duration_seconds=None)
    fractions=(.1,.9) if direction=='rise' else (.9,.1)
    first,second=(_crossing(t,v,level*f,direction=='rise',run) for f in fractions)
    duration=None;status='observed'
    if not first or not second:status='threshold_not_reached'
    elif first['starts_at_first_frame'] or second['starts_at_first_frame']:status='boundary_censored'
    elif second['center_sample']<first['center_sample']:status='inconsistent_crossings'
    else:duration=(second['center_sample']-first['center_sample'])/sr
    return dict(result,status=status,crossings=[first,second],duration_seconds=duration)


def power_spectrum(x,sr,nfft=None):
    """Hann-weighted, channel-mean one-sided power; no waveform downmix."""
    n=len(x)
    if n<8:raise ValueError('Spectrum needs at least eight samples')
    nfft=n if nfft is None else nfft
    if type(nfft)!=int or nfft<n or nfft>2**22:
        raise ValueError('Invalid FFT length')
    w=np.hanning(n)
    f=np.fft.rfft(np.asarray(x,dtype=np.float64)*w[:,None],n=nfft,axis=0)
    p=np.mean(np.abs(f)**2,axis=1)/(nfft*np.sum(w*w))
    p[1:-1 if nfft%2==0 else None]*=2
    return np.fft.rfftfreq(nfft,1/sr),p


def spectral_profile(x,sr,bands,nfft=None):
    f,p=power_spectrum(x,sr,nfft);total=float(p.sum())
    result=[]
    for low,high in bands:
        if not 0<=low<high<=sr/2:raise ValueError('Band outside Nyquist range')
        mask=(f>=low)&(f<high if high<sr/2 else f<=high)
        power=float(p[mask].sum())
        result.append({'band_hz':[low,high],'power':power,'fraction':power/total if total else None,
                       'power_dbfs':db(math.sqrt(power)),'fft_bin_count':int(mask.sum())})
    return {'sample_count':len(x),'fft_bin_spacing_hz':float(f[1]-f[0]),'window_inverse_seconds_hz':sr/len(x),
            'hann_weighted_power':total,'power_centroid_hz':float(np.dot(f,p)/total) if total else None,'bands':result}


def _peak(f,p,low,high):
    ids=np.flatnonzero((f>=low)&(f<=high))
    if not len(ids):return None
    i=int(ids[np.argmax(p[ids])]);freq=float(f[i]);power=float(p[i])
    # Interpolation refines the sampled peak, not resolving power.
    if 0<i<len(p)-1 and min(p[i-1:i+2])>0 and p[i]>=max(p[i-1],p[i+1]):
        a,b,c=np.log(p[i-1:i+2]);den=a-2*b+c
        if den<0:
            delta=float(.5*(a-c)/den)
            if abs(delta)<=.5:
                freq+=delta*float(f[1]-f[0]);power=float(np.exp(b-.25*(a-c)*delta))
    return {'frequency_hz':freq,'peak_power':power,'at_search_edge':i in (int(ids[0]),int(ids[-1]))}


def harmonic_profile(x,sr,fundamental_hz,search_hz=10,harmonics=10,nfft=None):
    """Inspect peaks near declared harmonic targets; not blind pitch or instrument recognition."""
    if not 0<search_hz<fundamental_hz/2 or not 1<=harmonics<=128:
        raise ValueError('Invalid harmonic search parameters')
    f,p=power_spectrum(x,sr,nfft)
    first=_peak(f,p,fundamental_hz-search_hz,fundamental_hz+search_hz)
    if not first or not first['peak_power']:
        return {'status':'no_reference_peak','harmonics':[]}
    f0=first['frequency_hz'];rows=[]
    for k in range(1,harmonics+1):
        target=k*f0
        if target+search_hz>sr/2:break
        peak=first if k==1 else _peak(f,p,target-search_hz,target+search_hz)
        rows.append({'rank':k,'target_hz':target,'peak':peak,
            'relative_to_fundamental_db':db(math.sqrt(peak['peak_power']/first['peak_power'])) if peak else None})
    return {'status':'observed_peaks','declared_fundamental_hz':fundamental_hz,'fundamental_peak_hz':f0,
            'search_halfwidth_hz':search_hz,'window_inverse_seconds_hz':sr/len(x),'fft_bin_spacing_hz':float(f[1]-f[0]),'harmonics':rows}


def compare_profiles(a,b):
    """Level and spectral-shape contrasts without interpreting audibility."""
    result={'rms_ratio_db':db(b['level']['rms']/a['level']['rms']) if a['level']['rms'] else None}
    p,q=a.get('spectrum'),b.get('spectrum')
    if p and q and [r['band_hz'] for r in p['bands']]==[r['band_hz'] for r in q['bands']]:
        result['band_contrasts']=[{'band_hz':x['band_hz'],'power_ratio_db':db(math.sqrt(y['power']/x['power'])) if x['power'] else None,
            'fraction_difference':y['fraction']-x['fraction'] if x['fraction'] is not None and y['fraction'] is not None else None} for x,y in zip(p['bands'],q['bands'])]
    p,q=a.get('harmonics'),b.get('harmonics')
    if p and q:
        y={r['rank']:r for r in q['harmonics']}
        result['harmonic_relative_level_differences_db']=[{'rank':r['rank'],'difference_db':y[r['rank']]['relative_to_fundamental_db']-r['relative_to_fundamental_db']} for r in p['harmonics'] if r['rank'] in y and r['relative_to_fundamental_db'] is not None and y[r['rank']]['relative_to_fundamental_db'] is not None]
    return result


def analyze_audio(path,spec=None,reference_path=None,midi_features=None):
    x,sr,metadata=decode_audio(path);spec=spec or {};windows={};transitions={}
    for item in spec.get('windows',[]):
        name=item['id'];a,b=bounds(item['seconds'],sr,len(x));z=channels(x,item.get('channel'))[a:b]
        if name in windows:raise ValueError('Duplicate audio window ID')
        row={'sample_span':[a,b],'channel':item.get('channel'),'level':signal_level(z)}
        if 'bands_hz' in item:row['spectrum']=spectral_profile(z,sr,item['bands_hz'],item.get('nfft'))
        if 'fundamental_hz' in item:row['harmonics']=harmonic_profile(z,sr,item['fundamental_hz'],item.get('search_hz',10),item.get('harmonics',10),item.get('nfft'))
        if 'spectral_model' in item:
            from .spectral_pitch import partials_from_harmonic_profile, analyze_spectral_data
            if 'harmonics' not in row:raise ValueError('Spectral model requires targeted harmonic peaks')
            model=item['spectral_model']
            partials,excluded=partials_from_harmonic_profile(row['harmonics'],model.get('min_relative_db',-50))
            row['spectral_model']={'status':'no_selected_peaks','excluded_ranks':excluded}
            if partials:
                model_spec={k:model[k] for k in ('reference_hz','divisions','scan_offsets_cents','second_gain','microtonal_evidence','reference_semitones') if k in model}
                model_spec.update(partials=partials,fundamental_hz=row['harmonics']['fundamental_peak_hz'],
                    provenance={'audio_sha256':metadata['sha256'],'sample_span':[a,b],'channel':item.get('channel'),
                                'kind':'selected local peaks, amplitude relative to targeted fundamental'})
                row['spectral_model']=dict(analyze_spectral_data(model_spec),status='conditional_model',excluded_ranks=excluded)
        if 'rhythm' in item:
            from .audio_pulse import analyze_rhythm_window
            row['rhythm']=analyze_rhythm_window(channels(x,item.get('channel')),sr,a,b,item['rhythm'])
        windows[name]=row
    for item in spec.get('transitions',[]):
        name=item['id'];z=channels(x,item.get('channel'))
        if name in transitions:raise ValueError('Duplicate transition ID')
        transitions[name]=dict(envelope_transition(z,sr,bounds(item['search_seconds'],sr,len(x)),bounds(item['reference_seconds'],sr,len(x)),
            item.get('direction','rise'),item.get('window_ms',20),item.get('hop_ms',5),item.get('run',3)),channel=item.get('channel'))
    comparisons=[{'windows':[a,b],'relations':compare_profiles(windows[a],windows[b])} for a,b in spec.get('compare_windows',[])]
    # Fixed non-overlapping one-second overview; last segment explicitly shorter.
    overview=[{'sample_span':[a,min(a+sr,len(x))],'level':signal_level(x[a:a+sr])} for a in range(0,len(x),sr)]
    paired=[];reference_metadata=None;projection=None
    if reference_path is not None:
        from .audio_comparison import compare_audio_inputs
        ref,ref_sr,reference_metadata=decode_audio(reference_path)
        paired=compare_audio_inputs(x,ref,sr,ref_sr,spec.get('paired_windows',[]))
    elif spec.get('paired_windows'):
        raise ValueError('Paired windows require a reference audio input')
    if 'midi_clock' in spec:
        from .audio_comparison import project_midi_clock
        if midi_features is None:raise ValueError('MIDI clock projection requires a MIDI input')
        projection=project_midi_clock(midi_features,x,sr,spec['midi_clock'])
    gates=[]
    if spec.get('gate_profiles'):
        from .audio_persistence import projected_gate_profiles
        gates=projected_gate_profiles(x,sr,projection,spec['gate_profiles'])
    sensitivity=[]
    if spec.get('rhythm_sensitivity'):
        from .audio_pulse import rhythm_sensitivity
        sensitivity=[dict(rhythm_sensitivity(windows,item['windows']),id=item['id']) for item in spec['rhythm_sensitivity']]
    return {'rhythm_sensitivity':sensitivity,'audio':metadata,'overall_level':signal_level(x),'overview':overview,'windows':windows,'transitions':transitions,
            'reference_audio':reference_metadata,'paired_windows':paired,'midi_clock_projection':projection,'gate_profiles':gates,
            'comparisons':comparisons,'spec':spec,'limits':['No SPL calibration, loudness, auditory masking, fusion, instrument identity or acoustic onset inferred.',
                'A harmonic search uses supplied target and local spectral peaks, not isolated-source proof.',
                'Sample windows refer to decoded input, not implicitly to MIDI or original recording time.']}
