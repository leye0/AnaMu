"""Native musical evidence for free motif cycles on existing course inputs."""
from collections import Counter
from fractions import Fraction
from hashlib import sha1
from pathlib import Path
from tempfile import TemporaryDirectory
from urllib.request import urlopen
import json
import sys

from anamu_analysis.run_workspace import run_tempdir as _run_tempdir
from anamu_analysis.detectors import motif_development_context
from anamu_analysis.midi_io import read_midi
from anamu_analysis.kern_io import read_kern
from anamu_analysis.score_motifs import score_motif_context
from anamu_analysis.grouped_entry_relations import attack_positions

def emit(**row):print(json.dumps(row,ensure_ascii=False,allow_nan=False),flush=True)

def verify(raw,digest):
    actual=sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest()
    if actual!=digest:raise ValueError('source blob mismatch')

def inspect(label,obs,notes):
    for o in obs:
        if o['kind'] in ('cyclic_motif_process','relative_rhythmic_process'):
            q=o['observed'];p=q.get('process',q)
            emit(piece=label,kind=o['kind'],steps=p['steps_ticks_mod_period'],
                 states=p['states'],returned=p['returned_to_initial_phase'],
                 coincidences=[len(j['coincidences']) for j in q.get('joint_cycles',[])])
        if o['kind'] not in ('free_motif_cycles','notated_free_motif_cycles'):continue
        emit(piece=label,kind=o['kind'],summary=o['observed'])
        if not o['candidate_interpretations']:continue
        r=o['candidate_interpretations'][0];axis=r['axis']
        mismatch=Counter();count=0;examples={};pairs=[]
        for s in r['series']:
            a=s['cycles'][0]['pitch_values'];k=len(a)
            for c in s['cycles']:
                ns=[notes[u] for u in c['note_ids']]
                b=[n[axis] for n in ns]
                expected=[]
                for shift in range(k):
                    v=a[shift:]+a[:shift]
                    ds={y-x for x,y in zip(v,b)}
                    if len(ds)==1:expected.append(dict(rotation_attacks=shift,pitch_offset=next(iter(ds))))
                if expected!=c['pitch_rotation_candidates']:mismatch['pitch_rotations']+=1
                if c['attack_offsets_ticks']!=[n['onset_tick']-ns[0]['onset_tick'] for n in ns]:mismatch['attack_offsets']+=1
                count+=1
            if s['attacks_per_cycle']>1:
                key=(s['pitch_process'],s['fixed_relative_attack_profile'])
                if key not in examples or s['cycle_count']>examples[key]['cycle_count']:
                    examples[key]={k:s[k] for k in ('line','span_ticks','attacks_per_cycle','cycle_count',
                        'start_intervals_ticks','pitch_process','direct_pitch_offsets','fixed_relative_attack_profile',
                        'returned_to_initial_pitch_order','constant_start_period_ticks')}
                    examples[key]['pitches']=[c['pitch_values'] for c in s['cycles'][:8]]
                    examples[key]['rotation_candidates']=[c['pitch_rotation_candidates'] for c in s['cycles'][:8]]
        for p in r['relative_pairs']:
            a,b=[r['series'][i] for i in p['series_indices']]
            dates=[notes[y]['onset_tick']-notes[x]['onset_tick'] for x,y in p['ordinal_start_note_ids']]
            if dates!=p['relative_start_offsets_ticks'] or any(y-x!=p['relative_step_ticks'] for x,y in zip(dates,dates[1:])):
                mismatch['relative_phase']+=1
            pairs.append(dict(lines=[a['line'],b['line']],sizes=[a['attacks_per_cycle'],b['attacks_per_cycle']],**p))
        pair_examples={}
        for p in pairs:
            key=tuple(p['periods_ticks'])
            if key not in pair_examples or len(p['observed_common_starts_ticks'])>len(pair_examples[key]['observed_common_starts_ticks']):
                pair_examples[key]=p
        emit(piece=label,axis=axis,cycles_verified=count,relative_pairs_verified=len(pairs),mismatches=dict(mismatch),
             examples=list(examples.values()),relative_examples=list(pair_examples.values())[:12])

if sys.argv[1]=='score':
    with _run_tempdir('m11-free-cycles') as temp:
        path=Path(temp)/'wtc1f06.krn'
        with urlopen('https://raw.githubusercontent.com/humdrum-tools/bach-wtc-fugues/5095752e0503c63663f28f4b8d21a5b6ea081a08/kern/wtc1f06.krn',timeout=30) as stream:raw=stream.read()
        verify(raw,'573e2113a30397d17acc760ec4b8b8ed22705d6e');path.write_bytes(raw)
        score=read_kern(path)
        score.update(motif_min_attacks=4,motif_max_attacks=16,
            motif_rewrite_reference_slices={'midi_key':[0,1],'diatonic_index':[0,1]},
            motif_segmented_rewrite_reference_slices={'midi_key':[0,1],'diatonic_index':[0,1]})
        inspect('BWV 851',score_motif_context(score),{n['id']:n for es in score['spines'].values() for g in attack_positions(es) for n in g})
else:
    root=Path('docs/courses')
    for name,digest in [
        ('berklee-online/OCOMP-485/exemple.mid','3bc14a95fc7103f59aeabdbbd6d437f3cde5306a'),
        ('berklee-online/OCMUS-105/quatre-quarts-contre-cycle-trois-temps.mid','e46bb45374694d076a10cee0f20dba5e5fe0022d'),
        ('berklee-online/OCMUS-105/contre-rythme-3-2-trois-phases.mid','4c7a516e6734ab3d1c4dd1e03fa18eca470ec608'),
        ('mcgill/MUCO-242/exemple.mid','d5fc583485675ca0bf23499b830d9782dbc78ce3'),
        ('berklee-online/OCOMP-367/retours-decales.mid','0e9758a70a7515d9b6da0010cb777ef633db0555'),
        ('berklee-online/OPERC-160/gmd-groove2-drummer7.mid','1c5b9437e3b4c159d533922f4d882da21db104d2')]:
        path=root/name;verify(path.read_bytes(),digest)
        f=read_midi(path,'unknown' if 'gmd-' in name else 'gm1')
        emit(piece=name,attacks=len(f['notes']),blob=digest)
        inspect(name,motif_development_context(f),{n['id']:n for n in f['notes']})
