"""Native C22 execution on the pinned Josquin and Bach repertoire."""
from collections import Counter
from hashlib import sha1
from pathlib import Path
from tempfile import TemporaryDirectory
from urllib.request import urlopen
import json, subprocess
from anamu_analysis.run_workspace import run_tempdir as _run_tempdir
from anamu_analysis.score_counterpoint_report import analyse_counterpoint_score
from anamu_analysis.score_entries import analyse_score_entries

cases=[
 ('josquin-research-project/jrp-scores','6f362fbd4af3fb91e158f186957bb83a50961e97','Jos/Jos0603e-Missa_Lhomme_arme_super_voces_musicales-Agnus.krn','fb3fec13bbe9a797aced92863412eef79d97b70e'),
 ('josquin-research-project/jrp-scores','6f362fbd4af3fb91e158f186957bb83a50961e97','Jos/Jos1201a-Missa_Ad_fugam-Kyrie.krn','3ae8b892b32fbc6029432f7ce3944d4c7166709e'),
 ('humdrum-tools/bach-wtc-fugues','5095752e0503c63663f28f4b8d21a5b6ea081a08','kern/wtc1f01.krn','3070752d4acc73f654f21e44ce11b4c9831e07b9'),
 ('humdrum-tools/bach-wtc-fugues','5095752e0503c63663f28f4b8d21a5b6ea081a08','kern/wtc1f02.krn','4d273662cf70443b94392e69cc95c5d731e1e507')]
def emit(x):print(json.dumps(x,ensure_ascii=False),flush=True)
def summarize(report,case,route):
    h=next(o['candidate_interpretations'][0] for o in report['observations'] if o['kind']=='written_polyphonic_articulation')
    b=h['boundaries'];a=h['cadential_release_links']
    def one(xs,p):return next((x for x in xs if p(x)),None)
    emit({'case':case,'route':route,'summary':h['summary'],
        'gap_counts':dict(Counter('full_explicit_rest' if r['gap_ticks'] and not r['uncovered_ticks'] else 'zero_at_endpoint' if not r['gap_ticks'] else 'not_fully_explicit' for x in b for r in x['breaks'])),
        'sections':h['section_boundaries'],
        'examples':{
            'held_break':one(b,lambda x:x['breaks'] and x['held_chain_ids']),
            'attack_break':one(b,lambda x:x['breaks'] and x['attacked_segment_ids']),
            'collective_rest':one(b,lambda x:x['collective_state_after']=='all_observed_lines_rest'),
            'synchronous_formula':one(a,lambda x:x['synchronous_pair_release']),
            'staggered_formula':one(a,lambda x:not x['synchronous_pair_release']),
            'formula_with_break':one(a,lambda x:any(w['has_break'] for w in x['witnesses'])),
            'literal_mark':one(b,lambda x:x['literal_marks']),
            'formula_with_literal_mark':one(a,lambda x:any(w['literal_closure_marks'] for w in x['witnesses']))}})
emit({'checkout':subprocess.check_output(['git','rev-parse','HEAD'],text=True).strip()})
with _run_tempdir('c22') as tmp:
    for repo,rev,name,digest in cases:
        raw=urlopen('https://raw.githubusercontent.com/'+repo+'/'+rev+'/'+name,timeout=30).read()
        if sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest()!=digest:raise ValueError('Source blob mismatch')
        path=Path(tmp)/Path(name).name;path.write_bytes(raw)
        summarize(analyse_counterpoint_score(path),name,'counterpoint')
        if name.endswith('wtc1f01.krn'):
            summarize(analyse_score_entries(path,'spine:3',14),name,'entries')
