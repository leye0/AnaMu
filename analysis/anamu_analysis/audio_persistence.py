"""Energy after a nominal release is a signal observation, not a note duration."""
from fractions import Fraction
import math

import numpy as np

from .audio_relations import channels, db, rms_envelope, signal_level


def gate_energy_profile(x,sr,onset,release,end,reference,thresholds_db=(-25,-40),window_ms=10,hop_ms=2,run=3):
    """Compare disjoint sample spans and terminal RMS runs at declared thresholds.

    All indices are in the decoded signal; no source attribution is made.
    The final below-threshold run is finite-window evidence, not a sound end.
    """
    if not 0<=onset<release<end<=len(x):
        raise ValueError('Require onset, release and nonempty post-release samples in order')
    a,b=reference
    if not onset<=a<b<=end or type(run)!=int or run<1:
        raise ValueError('Invalid peak-reference span or consecutive-frame count')
    if not thresholds_db or any(not math.isfinite(float(t)) or t>=0 for t in thresholds_db):
        raise ValueError('Relative thresholds must be finite negative dB values')
    before=signal_level(x[onset:release]);after=signal_level(x[release:end])
    e1=before['mean_square']*(release-onset)/sr
    e2=after['mean_square']*(end-release)/sr
    _,v,n,hop=rms_envelope(x,sr,a,b,window_ms,hop_ms)
    peak=float(v.max())
    result={'onset_sample':onset,'release_sample':release,'end_sample':end,
            'observed_keydown_seconds':(release-onset)/sr,'observed_post_release_seconds':(end-release)/sr,
            'keydown_level':before,'post_release_level':after,'keydown_mean_square_seconds':e1,
            'post_release_mean_square_seconds':e2,'post_release_observed_energy_fraction':e2/(e1+e2) if e1+e2 else None,
            'reference_samples':[a,b],'reference_peak_rms':peak,'window_samples':n,'hop_samples':hop,
            'frames_required':run,'threshold_runs':[],
            'contract':'Observed energy in finite mixed-signal spans; no audibility, source decay or gesture inferred.'}
    if end-release<n or not peak:
        result['status']='insufficient_post_release_frames' if peak else 'silent_reference'
        return result
    t,v,_,_=rms_envelope(x,sr,release,end,window_ms,hop_ms)
    result['post_release_envelope']=[{'center_sample':float(i),'rms':float(y),'relative_db':db(float(y)/peak)} for i,y in zip(t,v)]
    for threshold in thresholds_db:
        limit=peak*10**(threshold/20)
        above=np.flatnonzero(v>limit)
        last=int(above[-1]) if len(above) else None
        start=0 if last is None else last+1
        count=len(v)-start
        status=('below_threshold_throughout_observed_frames' if last is None else 'terminal_below_run_observed') if count>=run else 'terminal_below_run_not_established'
        row={'threshold_db_relative_to_reference':threshold,'threshold_rms':limit,'status':status,
             'terminal_below_frame_count':count,'last_above_center_sample':float(t[last]) if last is not None else None,
             'first_terminal_below_center_sample':float(t[start]) if count>=run else None,
             'first_terminal_below_seconds_after_release':float(t[start]-release)/sr if count>=run else None,
             'last_observed_frame_center_sample':float(t[-1])}
        result['threshold_runs'].append(row)
    result['status']='observed'
    return result


def projected_gate_profiles(x,sr,projection,spec):
    """Measure explicitly chosen note IDs on the nominal MIDI projection.

    Stop at the next projected attack group, requested horizon or audio end.
    Other (unselected) voices and existing tails are not excluded acoustically.
    """
    if projection is None or projection.get('status')!='projected_under_declared_offset':
        raise ValueError('Gate profiles require a valid explicit MIDI clock projection')
    groups=projection['groups'];by_id={note['note_id']:(i,note) for i,g in enumerate(groups) for note in g['notes']}
    rows=[];ids=set()
    for item in spec:
        name=item['id'];note_id=item['note_id']
        if name in ids:raise ValueError('Duplicate gate profile ID')
        ids.add(name)
        if note_id not in by_id:raise ValueError('Gate note ID outside projected attack scope')
        i,note=by_id[note_id];g=groups[i]
        onset=Fraction(*g['audio_sample_rational']);a=round(onset)
        rel=note['release_sample_rational']
        horizon=Fraction(str(item['horizon_seconds_after_attack']))
        if horizon<=0:raise ValueError('Positive gate-profile horizon required')
        requested=round(onset+horizon*sr)
        limits={'declared_horizon':requested,'audio_end':len(x)}
        if i+1<len(groups):limits['next_projected_attack_group']=groups[i+1]['rounded_audio_sample']
        end=min(limits.values())
        row={'id':name,'note_id':note_id,'midi_tick':g['midi_tick'],'midi_sha256':projection['midi_sha256'],
             'projected_onset_sample_rational':g['audio_sample_rational'],'projected_release_sample_rational':rel,
             'projection_layers':projection['spec'].get('layers'),'projected_attack_group_note_count':len(g['notes']),
             'channel':item.get('channel'),'window_end_reasons':[k for k,v in limits.items() if v==end],
             'nominal_end_sample':end}
        if rel is None or not 0<=a<round(Fraction(*rel))<end:
            rows.append(dict(row,status='release_unavailable_or_outside_observation'));continue
        reference=[round(onset+Fraction(str(t))*sr) for t in item['reference_seconds_after_attack']]
        z=channels(x,item.get('channel'))
        rows.append(dict(row,**gate_energy_profile(z,sr,a,round(Fraction(*rel)),end,reference,
                         item.get('thresholds_db',[-25,-40]),item.get('window_ms',10),item.get('hop_ms',2),item.get('run',3))))
    return rows
