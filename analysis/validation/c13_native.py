"""Native C13 walkthrough on existing pinned Bach WTC corpus scores."""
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

def match_kind(m):
    if not m['written_target_compatible']:
        return 'enharmonic_target'
    if m['earlier_written_destination_note_id'] is not None:
        return 'return_after_destination'
    if m['register_displaced']:
        return 'register_displaced_delayed' if m['delayed_by_intervening_attacks'] else 'register_displaced_immediate'
    if m['written_step']:
        return 'delayed_step' if m['delayed_by_intervening_attacks'] else 'immediate_step'
    return 'other'

emit({'checkout':subprocess.check_output(['git','rev-parse','HEAD'],text=True).strip(),'scope':'C13 tonal tendencies'})
with _run_tempdir('c13') as tmp:
    for name,digest in CASES:
        url='https://raw.githubusercontent.com/humdrum-tools/bach-wtc-fugues/'+REV+'/kern/'+name
        with urlopen(url,timeout=30) as response:
            raw=response.read()
        if sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest()!=digest:
            raise ValueError('Source blob mismatch: '+name)
        path=Path(tmp)/name
        path.write_bytes(raw)
        report=analyse_counterpoint_score(path)
        relation=next(o['candidate_interpretations'][0] for o in report['observations']
                      if o['kind']=='written_counterpoint_in_entry_context')
        rows=relation['tonal_tendency_paths']['candidates']
        counts=Counter()
        examples={}
        for row in rows:
            counts['role_'+row['role']]+=1
            counts['contiguous_predecessor']+=bool(row['preparation'])
            if row['dominant_quality']=='diminished_seventh':
                counts['diminished_readings']+=1
                counts['diminished_written_shape']+=bool(row['diminished_written_shape_compatible'])
                examples.setdefault('diminished_written' if row['diminished_written_shape_compatible'] else 'diminished_alternative',row)
            counts['held_into_anchor']+=row['held_into_anchor']
            counts['competing_roles']+=row['competing_role_count']>1
            counts['role_spelling_mismatch']+=not row['written_role_compatible']
            if not row['path']['matches']:
                counts['no_target_in_bound']+=1
                examples.setdefault('no_target_in_bound',row)
            for m in row['path']['matches']:
                k=match_kind(m)
                counts[k]+=1
                counts['destination_triad_compatible']+=bool(m['target_triad_compatible_modes'])
                counts['deceptive_destination']+=m['major_key_deceptive_destination_compatible']
                if m['major_key_deceptive_destination_compatible']:
                    examples.setdefault('deceptive_destination',dict(row,path=dict(row['path'],matches=[m])))
                key=row['role']+'_'+k
                examples.setdefault(key,dict(row, path=dict(row['path'],matches=[m])))
                if m['target_triad_compatible_modes']:
                    examples.setdefault(key+'_with_target_harmony',dict(row,path=dict(row['path'],matches=[m])))
            if row['competing_role_count']>1:
                examples.setdefault('competing_roles',row)
        concurrent=relation['tonal_tendency_paths']['concurrent_guide_resolutions']
        counts['concurrent_guide_resolutions']=len(concurrent)
        counts['concurrent_literal_steps']=sum(x['both_literal_steps'] for x in concurrent)
        emit({'case':name,'source_blob':digest,
              'events':sum(len(ns) for ns in report['score']['spines'].values()),
              'candidates':len(rows),'counts':dict(counts),'examples':examples,'concurrent_examples':concurrent[:3],
              'bounds':relation['tonal_tendency_paths']['search_bounds']})
