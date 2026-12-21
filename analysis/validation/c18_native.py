"""Native musical execution on pinned Bach inventions and sinfonias."""
import hashlib,json,subprocess,tempfile,urllib.request
from pathlib import Path
import sys
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from anamu_analysis.run_workspace import run_tempdir as _run_tempdir
from anamu_analysis.compact_report import read_report_value
REV='93183f6fdb9ab7aa1fa601e3aa200b40763469cf'
CASES=[('inven01.krn','917eb097dc6f87b976487142c741d90a44de7134','spine:2',7),
       ('inven08.krn','1105ae4b155bf665a56307a021886080034bdadf','spine:2',5),
       ('sinfo01.krn','5ea88e0cc3653ffce4fc8c5e7f9860b124c6c814','spine:3',7),
       ('sinfo08.krn','810065ad28a78c8cd3918291a1327113c733a755','spine:2',6)]
with _run_tempdir('c18') as tmp:
    root=Path(tmp)
    for name,sha,spine,count in CASES:
        path=root/name
        data=urllib.request.urlopen(f'https://raw.githubusercontent.com/humdrum-tools/inventions/{REV}/kern/{name}',timeout=45).read()
        assert hashlib.sha1(f'blob {len(data)}\0'.encode()+data).hexdigest()==sha
        path.write_bytes(data);out=root/(name+'.out')
        p=subprocess.run(['anamu-analyze','score-entries',str(path),'--reference-spine',spine,
            '--reference-attacks',str(count),'--min-attacks','3','--thematic-variants','--out',str(out)],capture_output=True,text=True)
        print(json.dumps(dict(piece=name,returncode=p.returncode,stderr=p.stderr[-2500:])),flush=True)
        if p.returncode:raise RuntimeError(p.stderr)
        files=list(out.rglob('*.json'))
        report=read_report_value(files[0])
        obs=next(o for o in report['observations'] if o['kind']=='notated_motif_dialogue')
        d=obs['candidate_interpretations'][0] if obs['candidate_interpretations'] else obs['observed']
        print(json.dumps(dict(piece=name,summary=obs['observed'],attacks=report['summary'].get('monophonic_attacks'),
            complete=report['summary'].get('complete_by_spine'),
            relay=next((x for x in d.get('transfers',[]) if x['kind']=='successive_relay'),None),
            swap=next((x for x in d.get('transfers',[]) if x['reciprocal_companion_evidence']),None),
            sequence=next(iter(d.get('sequences',[])),None))),flush=True)
