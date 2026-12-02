"""Directional spectral proximity of declared layers, not a masking or fusion verdict."""
from collections import Counter, defaultdict
from math import fsum, isfinite

from .spectral_pitch import erb_rate, positive


def exposure_pairs(spec, scope):
    """Ordered pairs: target first, competing layer second. No role inferred."""
    config = spec.get('layer_exposure')
    if config is None:
        return []
    pairs = [(tuple(p['target']), tuple(p['competitor'])) for p in config['pairs']]
    if not 1 <= len(pairs) <= 12 or len(set(pairs)) != len(pairs):
        raise ValueError('Require 1..12 distinct directed layer pairs')
    if any(a == b or a not in scope or b not in scope for a, b in pairs):
        raise ValueError('Exposure pairs must refer to distinct selected layers')
    return pairs


def directional_proximity(target, competitor, threshold):
    """Components have note_id, id, frequency_hz, amplitude in common relative units.

    Sum squared component amplitudes in a declared ERB-rate neighborhood.
    This is not a filterbank or acoustic power sum; no phase or hearing model.
    """
    threshold = positive(threshold)
    def prepare(rows):
        out = []
        for r in rows:
            f = positive(r['frequency_hz']); a = float(r['amplitude'])
            if not isfinite(a) or a < 0:
                raise ValueError('Finite nonnegative component amplitude required')
            if a:
                power = a*a
                if not isfinite(power) or not power:
                    raise ValueError('Component squared amplitude outside numerical range')
                out.append((r, power, erb_rate(f), 100 <= f <= 10000))
        return out
    first, second = prepare(target), prepare(competitor)
    total = fsum(p for _, p, _, _ in first)
    in_scope = [(r,p,e) for r,p,e,inside in first if inside]
    others = [(r,p,e) for r,p,e,inside in second if inside]
    power = fsum(p for _,p,_ in in_scope)
    exposed = []; indices = []; evidence = []
    for r,p,e in in_scope:
        near = [(s,q,abs(d-e)) for s,q,d in others if abs(d-e) <= threshold]
        q = fsum(q for _,q,_ in near)
        if near:
            exposed.append(p)
            best = max(near, key=lambda x:x[1])
            evidence.append({'target_note_id':r['note_id'],'target_partial_id':r['id'],
                'target_frequency_hz':r['frequency_hz'],'target_squared_amplitude':p,
                'near_competitor_squared_amplitude':q,'near_component_count':len(near),
                'strongest_near':{'note_id':best[0]['note_id'],'partial_id':best[0]['id'],
                    'frequency_hz':best[0]['frequency_hz'],'erb_rate_distance':best[2]}})
        fraction = (1/(1+p/q)) if q>p else (q/p)/(1+q/p)
        indices.append(p*fraction)
    covered = fsum(exposed); weighted = fsum(indices)
    return {'target_squared_amplitude':total,'in_scope_target_squared_amplitude':power,
        'out_of_scope_competitor_squared_amplitude':fsum(p for _,p,_,inside in second if not inside),
        'covered_target_squared_amplitude':covered,'weighted_local_competition_sum':weighted,
        'covered_target_fraction':covered/power if power else None,
        'local_competition_index':weighted/power if power else None,
        'near_component_evidence':evidence}


def exposure_frame(active, mapping, realized, pairs, threshold, span):
    """Reuse the exact scenario realization of spectral_voicing, including gains."""
    grouped = defaultdict(list)
    for n in active:
        grouped[(n['track'],n['channel'])].append(n)
    spectra = {}
    def components(layer):
        if layer not in spectra:
            name,gain,offset = mapping[layer]
            spectra[layer] = [dict(r,note_id=n['id']) for n in grouped[layer]
                for r in realized(name,n['midi_key'],gain,offset)]
        return spectra[layer]
    result = []
    for a,b in pairs:
        if not grouped[a]:
            continue
        row = {'target':list(a),'competitor':list(b),'span_ticks':list(span),
            'target_note_ids':[n['id'] for n in grouped[a]],
            'competitor_note_ids':[n['id'] for n in grouped[b]]}
        if len(active)>32 or a not in mapping or (grouped[b] and b not in mapping):
            result.append(dict(row,status='blocked'));continue
        values = directional_proximity(components(a),components(b) if grouped[b] else [],threshold)
        result.append(dict(row,status='conditional_model' if values['in_scope_target_squared_amplitude'] else 'no_positive_in_scope_target',**values))
    return result


def written_pair_context(notes, a, b, span):
    """Exact coattacks and registered intervals, not inferred melodic voices."""
    lo,hi = span
    groups = {a:defaultdict(list), b:defaultdict(list)}
    for n in notes:
        layer = (n['track'],n['channel'])
        if layer in groups and lo <= n['onset_tick'] < hi:
            groups[layer][n['onset_tick']].append(n)
    x,y = groups[a],groups[b]; common = sorted(x.keys() & y.keys())
    intervals = Counter(); evidence = []
    for tick in common:
        if len(x[tick])==len(y[tick])==1:
            n,m=x[tick][0],y[tick][0]; delta=m['midi_key']-n['midi_key']
            intervals[delta]+=1
            evidence.append({'tick':tick,'note_ids':[n['id'],m['id']], 'competitor_minus_target_semitones':delta})
    return {'target_attack_dates':len(x),'competitor_attack_dates':len(y),
        'common_attack_dates':len(common),'one_to_one_coattack_dates':len(evidence),
        'coattack_interval_counts':sorted(intervals.items()),'coattack_evidence':evidence}


def exposure_summaries(rows, pairs, spans, notes):
    """Keep absent target, missing assignments, and measured zero distinct."""
    out=[]
    for span in spans:
        lo,hi=span['span_ticks']
        for a,b in pairs:
            measured=blocked=unmeasurable=coactive=0; totals=[]; powers=[]; covered=[]; competition=[]
            for r in rows:
                if r['target']!=list(a) or r['competitor']!=list(b):continue
                x,y=r['span_ticks'];dt=max(0,min(hi,y)-max(lo,x))
                if not dt:continue
                if r['status']=='blocked':blocked+=dt;continue
                if r['status']!='conditional_model':unmeasurable+=dt;continue
                measured+=dt;coactive+=dt*bool(r['competitor_note_ids'])
                totals.append(dt*r['target_squared_amplitude']);powers.append(dt*r['in_scope_target_squared_amplitude'])
                covered.append(dt*r['covered_target_squared_amplitude']);competition.append(dt*r['weighted_local_competition_sum'])
            p=fsum(powers);total=fsum(totals)
            out.append({'id':span['id'],'span_ticks':[lo,hi],'target':list(a),'competitor':list(b),
                'measured_target_ticks':measured,'blocked_target_ticks':blocked,'unmeasurable_target_ticks':unmeasurable,
                'absent_target_ticks':hi-lo-measured-blocked-unmeasurable,'measured_coactive_ticks':coactive,
                'in_scope_target_mass_ticks':p,'in_scope_target_mass_fraction':p/total if total else None,
                'covered_target_fraction':fsum(covered)/p if p else None,
                'local_competition_index':fsum(competition)/p if p else None,
                'written_context':written_pair_context(notes,a,b,(lo,hi))})
    return out
