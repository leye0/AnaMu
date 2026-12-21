"""Musical execution of registered exchanges on existing Bach fugues."""
from hashlib import sha1
from pathlib import Path
from tempfile import TemporaryDirectory
from urllib.request import urlopen
from collections import Counter
import json, subprocess
from anamu_analysis.run_workspace import run_tempdir as _run_tempdir
from anamu_analysis.score_entries import analyse_score_entries
CASES=[
 ('wtc1f01','3070752d4acc73f654f21e44ce11b4c9831e07b9','spine:3',14,('spine:2@0',)),
 ('wtc1f02','4d273662cf70443b94392e69cc95c5d731e1e507','spine:2',20,('spine:3@0',)),
 ('wtc1f06','573e2113a30397d17acc760ec4b8b8ed22705d6e','spine:3',12,())]
def emit(x):print(json.dumps(x,ensure_ascii=False),flush=True)
emit({'checkout':subprocess.check_output(['git','rev-parse','HEAD'],text=True).strip()})
with _run_tempdir('c20') as tmp:
    for name,digest,line,length,responses in CASES:
        raw=urlopen('https://raw.githubusercontent.com/humdrum-tools/bach-wtc-fugues/5095752e0503c63663f28f4b8d21a5b6ea081a08/kern/'+name+'.krn',timeout=30).read()
        if sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest()!=digest:raise ValueError('Source blob mismatch')
        p=Path(tmp)/(name+'.krn');p.write_bytes(raw)
        report=analyse_score_entries(p,line,length,grouped_attacks=name!='wtc1f06',
            endpoint_variants=name!='wtc1f06',thematic_variants=True,response_references=responses)
        obs=report['observations']
        cp=next(o['candidate_interpretations'][0] for o in obs if o['kind']=='written_counterpoint_in_entry_context')
        h=cp['conditional_registered_exchanges']
        a=next(o['candidate_interpretations'][0] for o in obs if o['kind']=='written_registered_exchange_context')
        def compact(r):
            out={k:v for k,v in r.items() if k!='frames'}
            out['sample_frames']=[r['frames'][0]]
            changed=next((f for f in r['frames'] if f['other_pair_status_change_count']),None)
            if changed:out['sample_frames'].append(changed)
            return out
        longest={}
        for r in h.get('runs',[]):
            k=str(r['exchange_generic_number'])+'_'+str(r['shift_semitones'])
            if k not in longest or r['source_attack_count']>longest[k]['source_attack_count']:longest[k]=r
        observed={}
        for r in a.get('relations',[]):
            k=str(r['generic_exchange_number'])
            if k not in observed or r['matched_attacks']>observed[k]['matched_attacks']:observed[k]=r
        emit({'case':name,'projection_status':h['status'],'frame_projections':h.get('frame_projections'),
            'run_counts':h.get('run_counts'),'runs_with_third_voice_changes':sum(bool(r['other_pair_status_changes']) for r in h.get('runs',[])),
            'longest':{k:compact(v) for k,v in longest.items()},
            'observed_status':a['status'],'observed_counts':a.get('generic_counts'),
            'observed_examples':{k:{**{x:y for x,y in r.items() if x!='common_phases'},'sample_phases':r['common_phases'][:2]} for k,r in observed.items()}})
