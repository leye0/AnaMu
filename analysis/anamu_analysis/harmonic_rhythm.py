"""Harmonic rhythm on literal collections and supported reduction windows.

Attack rhythm, collection persistence, bass motion and harmonic function
are different observations. Never fill a silence or unsupported window.
The same profile may evaluate an existing proposed realization.
"""
from bisect import bisect_left,bisect_right
from collections import Counter
from fractions import Fraction
from .tonal_relations import dominant_relation
from .dominant_paths import linked_anchors, gap_between, rooted_dominant, tonic_shapes

def _fraction(n,d):
    f=Fraction(n,d)
    return [f.numerator,f.denominator]

def harmonic_rhythm(frames,reduction,attacks,grid,templates,ppq):
    if ppq<=0:raise ValueError('positive PPQ required')
    dates=sorted(set(t for t,_,_ in attacks))
    bars=sorted(set(tuple(g) for g in grid))
    starts=[a for a,b in bars]
    def position(t):
        i=bisect_right(starts,t)-1
        if i<0 or not bars[i][0]<=t<bars[i][1]:return {'basis':'outside_grid'}
        a,b=bars[i]
        return {'basis':'declared_bar_geometry','bar_index':i,'bar_fraction':_fraction(t-a,b-a),
                'position':'bar_start' if t==a else 'bar_midpoint' if 2*(t-a)==b-a else 'other'}
    def readings(keys):
        pcs={k%12 for k in keys}
        return [{'root_pc':r,'template':name} for r in sorted(pcs) for name,shape in templates.items()
                if pcs=={(r+x)%12 for x in shape}]
    literal=[{'span_ticks':f['span'],'keys':f['keys'],'note_ids':f['ids'],
              'readings':readings(f['keys']),'basis':'literal_collection','source_index':i,
              'stable_bass':True} for i,f in enumerate(frames) if f['keys']]
    projected=[{'span_ticks':w['span_ticks'],'keys':w['keys'],'note_ids':w['active_note_ids'],
                'readings':w['exact_collection_readings'] if w['support']!='unresolved' else [],
                'basis':w['support'],'source_index':w['window_index'],
                'stable_bass':w['stable_registered_bass']} for i in reduction['coarsest_supported_partition']
               for w in [reduction['windows'][i]]]
    def profile(atoms,policy):
        runs=[]
        for a in atoms:
            start,end=a['span_ticks']
            if start>=end:continue
            if runs and runs[-1]['span_ticks'][1]<start:
                runs.append({'span_ticks':[runs[-1]['span_ticks'][1],start],'kind':'uncovered_gap','atoms':[],'pitch_classes':[]})
            pcs=sorted({k%12 for k in a['keys']})
            kind='supported_collection' if a['readings'] else 'unresolved_collection'
            # Unknown collections remain separate; identical supported
            # pitch classes can persist while inversion/registration changes.
            prev=runs[-1] if runs else None
            if prev and prev['kind']==kind=='supported_collection' and prev['span_ticks'][1]==start and prev['pitch_classes']==pcs:
                prev['span_ticks'][1]=end;prev['atoms'].append(a)
            else:runs.append({'span_ticks':[start,end],'kind':kind,'atoms':[a],'pitch_classes':pcs})
        transitions=[];arrivals=[]
        for i,r in enumerate(runs):
            a,b=r['span_ticks']
            r['duration_quarters']=_fraction(b-a,ppq)
            r['onset_position']=position(a)
            r['internal_attack_ticks']=dates[bisect_right(dates,a):bisect_left(dates,b)]
            r['internal_attack_count']=len(r['internal_attack_ticks'])
            r['bass_keys']=sorted({min(x['keys']) for x in r['atoms'] if x['keys']})
            r['bass_change_count']=sum(min(x['keys'])!=min(y['keys']) for x,y in zip(r['atoms'],r['atoms'][1:]) if x['keys'] and y['keys'])
            r['readings']=r['atoms'][0]['readings'] if r['atoms'] else []
            if i==0:continue
            p=runs[i-1]
            if p['span_ticks'][1]!=a or p['kind']!='supported_collection' or r['kind']!='supported_collection':continue
            x,y=p['atoms'][-1],r['atoms'][0]
            transitions.append({'run_indices':[i-1,i],'tick':a,'position':position(a),
                'pitch_classes_removed':sorted(set(p['pitch_classes'])-set(r['pitch_classes'])),
                'pitch_classes_added':sorted(set(r['pitch_classes'])-set(p['pitch_classes'])),
                'duration_ratio_destination_to_source':_fraction(b-a,p['span_ticks'][1]-p['span_ticks'][0])})
            if not x['stable_bass'] or not y['stable_bass']:continue
            for rel in dominant_relation(x,y):
                if not rel['arrival_modes'] and not rel['major_key_deceptive_compatible']:continue
                arrivals.append({'run_indices':[i-1,i],'arrival_tick':a,'arrival_position':position(a),
                    'dominant_collection_duration_quarters':p['duration_quarters'],
                    'destination_collection_duration_quarters':r['duration_quarters'],
                    'dominant_span_ticks':p['span_ticks'],'destination_span_ticks':r['span_ticks'],
                    'dominant_root_pc':rel['dominant_root_pc'],'target_pc':rel['expected_target_pc'],
                    'arrival_modes':rel['arrival_modes'],'deceptive_compatible':rel['major_key_deceptive_compatible'],
                    'basis':'collection_duration_not_certified_function_duration'})
        articulated=[]
        if policy=='literal':
            # Same gap/release-tail evidence as the existing dominant paths.
            # Compare attacks across short articulation only, without filling
            # gaps or skipping an intervening supported harmonic collection.
            groups=linked_anchors(frames)
            owner={x['source_index']:i for i,r in enumerate(runs) for x in r['atoms']}
            for left,right in zip(groups,groups[1:]):
                i,j=owner.get(left[0]),owner.get(right[0])
                if i is None or j is None or i>=j:continue
                p,r=runs[i],runs[j]
                if p['kind']!='supported_collection' or r['kind']!='supported_collection':continue
                if any(z['kind']=='supported_collection' for z in runs[i+1:j]):continue
                gap=gap_between(frames,left,right)
                if gap is None or p['span_ticks'][1]>=r['span_ticks'][0]:continue
                a,b=frames[left[0]],frames[right[0]]
                if any(x['source_index'] not in left for z in runs[i+1:j] for x in z['atoms']):continue
                rels=[]
                for root,quality in rooted_dominant(a):
                    target=(root+5)%12
                    shapes=tonic_shapes(b,target)
                    next_dominant=any(r==target and q=='seventh' for r,q in rooted_dominant(b))
                    if shapes or next_dominant:
                        rels.append({'dominant_root_pc':root,'quality':quality,'target_pc':target,
                                     'tonic_shapes':shapes,'next_dominant':next_dominant})
                articulated.append({'run_indices':[i,j],'tick':r['span_ticks'][0],
                    'position':position(r['span_ticks'][0]),'gap_ticks':gap,
                    'release_tail_frame_indices':left[1:],
                    'intervening_run_indices':list(range(i+1,j)),
                    'source_collection_duration_quarters':p['duration_quarters'],
                    'destination_collection_duration_quarters':r['duration_quarters'],
                    'collection_changed':p['pitch_classes']!=r['pitch_classes'],
                    'dominant_candidates':rels,'basis':'release_tail_and_short_gap_comparison_not_continuity'})
        return {'policy':policy,'runs':runs,'transitions':transitions,'arrivals':arrivals,
                'articulated_comparisons':articulated}
    return {'policies':[profile(literal,'literal'),profile(projected,'metric_projection')],
            'ticks_per_quarter':ppq,'perceived_accent_or_function':'not_established'}

def summarize_harmonic_rhythm(report):
    result={}
    for p in report['policies']:
        runs=p['runs'];supported=[r for r in runs if r['kind']=='supported_collection']
        arr=p['arrivals']
        result[p['policy']]={'run_counts':dict(Counter(r['kind'] for r in runs)),
            'supported_ticks':sum(r['span_ticks'][1]-r['span_ticks'][0] for r in supported),
            'supported_runs_with_internal_attacks':sum(bool(r['internal_attack_count']) for r in supported),
            'internal_attack_positions':sum(r['internal_attack_count'] for r in supported),
            'supported_runs_with_bass_changes':sum(bool(r['bass_change_count']) for r in supported),
            'collection_changes':len(p['transitions']),
            'change_positions':dict(Counter(t['position'].get('position','outside_grid') for t in p['transitions'])),
            'arrival_count':len(arr),
            'articulated_comparisons':len(p['articulated_comparisons']),
            'articulated_changes':sum(a['collection_changed'] for a in p['articulated_comparisons']),
            'articulated_dominant_comparisons':sum(bool(a['dominant_candidates']) for a in p['articulated_comparisons']),
            'articulated_examples':p['articulated_comparisons'][:3],
            'arrival_examples':arr[:3],
            'persistence_examples':[{k:r[k] for k in ('span_ticks','duration_quarters','pitch_classes','internal_attack_count','bass_change_count')}
                for r in sorted(supported,key=lambda r:-r['internal_attack_count'])[:2]]}
    return result
