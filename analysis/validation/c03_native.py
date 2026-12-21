"""C03 real music walkthrough: Renaissance, Bach, and existing post-tonal study."""
from pathlib import Path
from tempfile import TemporaryDirectory
from urllib.request import urlopen
from hashlib import sha1
from collections import Counter
import json
import subprocess
from c09_native import REV, CASES, pitched_projection
from anamu_analysis.run_workspace import run_tempdir as _run_tempdir
from anamu_analysis.score_counterpoint_report import analyse_counterpoint_score
from anamu_analysis.midi_io import read_midi
from anamu_analysis.detectors import contrapuntal_context

def emit(x):
    print(json.dumps(x,ensure_ascii=False),flush=True)

def verify(raw,digest):
    if sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest()!=digest:
        raise ValueError('Source blob mismatch')

def describe(parts):
    counts=Counter();examples={};frames=0;pair_states=0
    for h in parts:
        if h['status']!='observed':
            return {'status':h['status']}
        frames+=h['frame_count'];pair_states+=h['pair_state_count']
        for profile,cs in h['pair_counts'].items():
            for k,v in cs.items():counts[profile+'_'+k]+=v
        for e in h['fourth_encounters']:
            counts['fourth_encounters']+=1
            counts['mixed_bass_context']+=e['bass_context_changes']
            counts['changing_profile_status']+=e['profile_status_changes']
            if e['bass_context_changes']:
                examples.setdefault('mixed_fourth',e)
            elif e['profile_status_changes']:
                examples.setdefault('upper_context_change',e)
        for f in h['frames']:
            for profile,r in f['profiles'].items():
                counts[profile+'_texture_'+r['texture_status']]+=1
            for p in f['pairs']:
                k=p['statuses']['bass_relative']
                if k in ('upper_fourth_supported','upper_fourth_unresolved'):
                    examples.setdefault(k,{'frame':f['frame_index'],'span_ticks':f['span_ticks'],
                        'keys':f['keys'],'pair':p,'profiles':f['profiles']})
                if p['geometry']['written_interval'] and p['geometry']['category']!=p['geometry']['chromatic_category']:
                    counts['written_chromatic_category_difference']+=1
                    examples.setdefault('written_chromatic_difference',{'frame':f['frame_index'],'span_ticks':f['span_ticks'],'pair':p})
            if len(f['keys'])>=3:
                examples.setdefault('multi_part_descriptive',{'span_ticks':f['span_ticks'],'keys':f['keys'],
                    'interval_class_vector':f['interval_class_vector'],'profiles':f['profiles']})
    return {'status':'observed','frame_count':frames,'pair_states':pair_states,'counts':dict(counts),'examples':examples}

emit({'checkout':subprocess.check_output(['git','rev-parse','HEAD'],text=True).strip(),'scope':'C03'})
sources=[('josquin-research-project/jrp-scores',REV,n,h) for n,h in CASES[:3]]
sources += [('humdrum-tools/bach-wtc-fugues','5095752e0503c63663f28f4b8d21a5b6ea081a08',n,h) for n,h in [
    ('kern/wtc1f01.krn','3070752d4acc73f654f21e44ce11b4c9831e07b9'),
    ('kern/wtc1f04.krn','3008416080f634bb983abc401035ebf6e4de98d8')]]
with _run_tempdir('c03') as tmp:
    for repo,rev,name,digest in sources:
        with urlopen('https://raw.githubusercontent.com/'+repo+'/'+rev+'/'+name,timeout=30) as response:
            raw=response.read()
        verify(raw,digest)
        path=Path(tmp)/Path(name).name
        path.write_bytes(raw)
        projection=None
        try:
            report=analyse_counterpoint_score(path)
        except ValueError as exc:
            projected,cols=pitched_projection(raw)
            projection={'reason':str(exc),'columns':cols}
            path.write_bytes(projected)
            report=analyse_counterpoint_score(path)
        relation=next(o['candidate_interpretations'][0] for o in report['observations']
                      if o['kind']=='written_counterpoint_in_entry_context')
        emit({'case':name,'route':'written','projection':projection,'events':sum(len(ns) for ns in report['score']['spines'].values()),
              **describe([relation['vertical_consonance_context']])})
path=Path('docs/courses/berklee/CP-350/exemple.mid')
verify(path.read_bytes(),'44963f3d1cfd84cec99b393028b1d1c67383dda8')
midi=read_midi(path,'gm1')
rows=contrapuntal_context(midi)
parts=[r['observed'] for r in rows if r['kind']=='vertical_consonance_profiles']
emit({'case':str(path),'route':'midi','events':len(midi['notes']),**describe(parts)})
