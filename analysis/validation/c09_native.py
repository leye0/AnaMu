"""Native musical walkthrough of C09 on pinned JRP scores (read-only)."""
from pathlib import Path
from tempfile import TemporaryDirectory
from urllib.request import urlopen
from hashlib import sha1
from collections import Counter
import json
import subprocess
from anamu_analysis.run_workspace import run_tempdir as _run_tempdir
from anamu_analysis.score_counterpoint_report import analyse_counterpoint_score

REV='6f362fbd4af3fb91e158f186957bb83a50961e97'
CASES=[
('Obr/Obr2018-Mille_quingentis__Requiem.krn','3aaa63b9544f0adbe9eb04b8f48636fba765d0c8'),
('Jos/Jos0302b-Missa_Da_pacem-Gloria.krn','410f3f10f3fc3003c259ca1d4710eaec1cfa18d7'),
('Jos/Jos0303d-Missa_De_beata_virgine-Sanctus.krn','69f54efb4f294f08fc600deaaaf15f087ab8a99f'),
('Bus/Bus1001d-Missa_Lhomme_arme-Sanctus.krn','2d6238eb549ae829ee2fe2d08e562c60935b9841'),
('Jos/Jos0301d-Missa_Ave_maris_stella-Sanctus.krn','cfd98def0ea2621fea05658caf65d23be83aefb5'),
('Jos/Jos0403d-Missa_Pange_lingua-Sanctus.krn','cfa1b28f56c75c79ad9200c5a2673f2249d48e9f'),
('Jos/Jos1202d-Missa_Sine_nomine-Sanctus.krn','00991577a7fab7732d94de2b61b25d9c8a1e2f1c'),
('Jos/Jos0603d-Missa_Lhomme_arme_super_voces_musicales-Sanctus.krn','f4275de22fa4e80bb41f2a7a290d94cce2072e7e'),
('Jos/Jos1101d-Missa_Hercules_dux_Ferrarie-Sanctus.krn','80e62a833c83d3688cbc73454baa29b8eb9ef028')]
def emit(obj):
    print(json.dumps(obj,ensure_ascii=False,allow_nan=False),flush=True)
def pitched_projection(raw):
    """Fixed **kern column projection; preserve every original row number."""
    lines=raw.decode('utf-8').splitlines()
    header=next(i for i,l in enumerate(lines) if l.startswith('**'))
    fields=lines[header].split('\t')
    cols=[i for i,v in enumerate(fields) if v=='**kern']
    if not cols or any(v not in ('**kern','**text') for v in fields):
        raise ValueError('Unsupported projection')
    result=lines[:header]
    for l in lines[header:]:
        if not l or l.startswith('!!'):
            result.append(l)
            continue
        fs=l.split('\t')
        if len(fs)!=len(fields) or any(v in ('*^','*v','*x','*+') for v in fs):
            raise ValueError('Nonfixed source columns')
        selected=[fs[i] for i in cols]
        if all(v in ('=','=-') for v in selected) and len(set(selected))>1:
            # Anonymous partially hidden bar: no invented common printed bar.
            result.append('!! anonymous mixed-visibility boundary omitted from metric projection')
        else:
            result.append('\t'.join(selected))
    return ('\n'.join(result)+'\n').encode(),[i+1 for i in cols]

if __name__=='__main__':
    emit({'checkout':subprocess.check_output(['git','rev-parse','HEAD'],text=True).strip()})
    with _run_tempdir('c09') as tmp:
        for name,expected in CASES:
            try:
                with urlopen('https://raw.githubusercontent.com/josquin-research-project/jrp-scores/'+REV+'/'+name,timeout=30) as response:
                    raw=response.read()
                digest=sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest()
                if digest!=expected:
                    raise ValueError('JRP blob mismatch: '+digest)
                path=Path(tmp)/Path(name).name
                path.write_bytes(raw)
                projection=None
                try:
                    report=analyse_counterpoint_score(path)
                except ValueError as original:
                    projected,cols=pitched_projection(raw)
                    projection={'reason':str(original),'original_kern_columns':cols,'row_numbers_preserved':True,'anonymous_bar_metadata_omitted':True}
                    path.write_bytes(projected)
                    report=analyse_counterpoint_score(path)
                relation=next(o['candidate_interpretations'][0] for o in report['observations'] if o['kind']=='written_four_phase_suspensions')
                profiles=relation['profiles']
                counts=Counter()
                for p in profiles:
                    el=p['patient_elaboration']
                    counts.update(x['relation'] for x in el['before_structural_resolution'])
                    counts.update(x['relation'] for x in el['during_structural_resolution'])
                    counts.update([p['agent_trajectory']['kind']])
                emit({'case':name,'blob':digest,'status':'observed','projection':projection,'attacks':sum(len(ns) for ns in report['score']['spines'].values()),
                      'end_tick':report['score']['end_tick'],'profiles':len(profiles),'counts':dict(counts),
                      'groupings':relation['grouping_counts'],
                      'comparisons':[{k:v for k,v in c.items() if k!='witnesses'}|{'dates':[w['perfection_tick'] for w in c['witnesses']]} for c in relation['grouping_comparisons']],
                      'examples':[{'agent':p['agent_line'],'patient':p['patient_line'],'unit':p['unit_ticks'],
                         'preparation':p['preparation'],'dissonance':p['dissonance'],'resolution':p['resolution'],'perfection':p['perfection'],
                         'elaboration':p['patient_elaboration'],'trajectory':p['agent_trajectory'],'actual':p['actual_encounters']}
                        for p in profiles if p['patient_elaboration']['before_structural_resolution'] or p['patient_elaboration']['during_structural_resolution'] or p['agent_trajectory']['kind']!='stable_event'][:8]})
            except (ValueError, OSError) as exc:
                emit({'case':name,'status':'blocked','reason':str(exc)})
