"""C14 musical walkthrough on the existing pinned written repertoire."""
from collections import Counter
from hashlib import sha1
from pathlib import Path
from tempfile import TemporaryDirectory
from urllib.request import urlopen
import json
import subprocess
from anamu_analysis.run_workspace import run_tempdir as _run_tempdir
from anamu_analysis.score_counterpoint_report import analyse_counterpoint_score

REV='5095752e0503c63663f28f4b8d21a5b6ea081a08'
CASES=[
    ('wtc1f01.krn','3070752d4acc73f654f21e44ce11b4c9831e07b9'),
    ('wtc1f02.krn','4d273662cf70443b94392e69cc95c5d731e1e507'),
    ('wtc1f03.krn','fc22a8a33080e381d1630f48778b61f9ce60df28'),
    ('wtc1f04.krn','3008416080f634bb983abc401035ebf6e4de98d8'),
]
def emit(value):
    print(json.dumps(value,ensure_ascii=False),flush=True)

emit({'checkout':subprocess.check_output(['git','rev-parse','HEAD'],text=True).strip(),'scope':'C14 voice support'})
with _run_tempdir('c14') as tmp:
    for name,digest in CASES:
        with urlopen('https://raw.githubusercontent.com/humdrum-tools/bach-wtc-fugues/'+REV+'/kern/'+name,timeout=30) as response:
            raw=response.read()
        if sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest()!=digest:
            raise ValueError('Source blob mismatch: '+name)
        path=Path(tmp)/name
        path.write_bytes(raw)
        report=analyse_counterpoint_score(path)
        relation=next(o['candidate_interpretations'][0] for o in report['observations']
                      if o['kind']=='written_counterpoint_in_entry_context')
        support=relation['voice_support_context']
        counts=Counter(); examples={}
        for x in support['stationary_supports']:
            counts[x['support_type']]+=1
            for role in x['register_role_ticks']:
                counts['role_'+role]+=1
                key=role+'_'+x['support_type']
                if key not in examples or x['coactive_ticks']>examples[key]['coactive_ticks']:
                    examples[key]=x
            if len(x['harmonic_membership_states'])>1:
                counts['membership_changes']+=1
                examples.setdefault('membership_changes',x)
            if x['arrival_candidates']:
                counts['with_arrival']+=1
                examples.setdefault('with_arrival',x)
        for x in support['repeated_supports']:
            counts['repeated_cells']+=1
            counts['repeated_with_changing_context']+=x['other_collection_count']>1
            if 'repeat' not in examples or x['repetitions']>examples['repeat']['repetitions']:
                examples['repeat']=x
        for x in examples.values():
            x['phase_count']=len(x['phases'])
            phases=x['phases']
            selected=phases[:3]
            for p in phases:
                if p['other_harmonic_readings'] and p not in selected:
                    selected.append(p)
                    if len(selected)>=8:break
            x['phases']=selected
        emit({'case':name,'events':sum(len(ns) for ns in report['score']['spines'].values()),
              'counts':dict(counts),'examples':examples})
