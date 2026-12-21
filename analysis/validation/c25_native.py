"""Run actual CLI score-notation and kern counterpoint on existing musical sources."""
from hashlib import sha1
from pathlib import Path
from tempfile import TemporaryDirectory
from urllib.request import urlopen
import json, subprocess, sys
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from anamu_analysis.compact_report import read_report_value
from anamu_analysis.run_workspace import run_tempdir as _run_tempdir

def emit(x):print(json.dumps(x,ensure_ascii=False),flush=True)
def verify(path,digest):
    raw=path.read_bytes()
    if sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest()!=digest:raise ValueError('Source blob mismatch '+str(path))
def run(args,out):
    p=subprocess.run(['anamu-analyze',*args,'--out',str(out)],check=True,capture_output=True,text=True)
    return read_report_value(out/'report.json'),json.loads(p.stdout)
emit({'checkout':subprocess.check_output(['git','rev-parse','HEAD'],text=True).strip()})
with _run_tempdir('c25') as tmp:
    folder=Path(tmp)
    for case,xml,mid,xdigest,mdigest in [
      ('enharmonic','udem/MTE-1221/partition-meme-touche-fa-diese-sol-bemol.musicxml','udem/MTE-1221/meme-touche-fa-diese-sol-bemol.mid','4f35db49cfa37d3c62e23a52f6a9c35d7d7fd094','17700a57c7d95f4dfb825c63042113fa8970d928'),
      ('percussion','berklee/CM-343/partition-peaux-trois-interpretes.musicxml','berklee/CM-343/peaux-en-relais.mid','239c47e03e46dfe7de1ef46c763ad57cab7f3d19','1161aa80490d41bee0997a96032a3dc73cf59350')]:
        xp=Path('docs/courses')/xml;mp=Path('docs/courses')/mid
        verify(xp,xdigest);verify(mp,mdigest)
        r,cli=run(['score-notation',str(xp),'--midi',str(mp),'--midi-profile','gm1'],folder/case)
        h=r['counterpoint_correspondence'];m=h['midi_correspondence']
        emit({'case':case,'cli':cli,'status':h['status'],'written_events':h['written_event_count'],
            'written_pair_states':h['written_pair_states'],'disagreement_count':len(h['written_chromatic_disagreements']),
            'disagreements':h['written_chromatic_disagreements'][:5],
            'midi_counts':m['counts'],'singleton_links':len(m['singleton_attack_links']),
            'quarter_totals':m['quarter_totals'],'changed_example':next((x for x in m['pair_comparisons'] if any(y['status_difference'] for y in x['phases'])),None),
            'attack_alignment':r['midi_alignment']['correspondence_summary']})
    for repo,rev,name,digest in [
        ('humdrum-tools/bach-wtc-fugues','5095752e0503c63663f28f4b8d21a5b6ea081a08','kern/wtc1f01.krn','3070752d4acc73f654f21e44ce11b4c9831e07b9'),
        ('josquin-research-project/jrp-scores','6f362fbd4af3fb91e158f186957bb83a50961e97','Jos/Jos0603e-Missa_Lhomme_arme_super_voces_musicales-Agnus.krn','fb3fec13bbe9a797aced92863412eef79d97b70e')]:
        p=folder/Path(name).name;p.write_bytes(urlopen('https://raw.githubusercontent.com/'+repo+'/'+rev+'/'+name,timeout=30).read());verify(p,digest)
        r,cli=run(['score-counterpoint',str(p)],folder/(p.stem+'-report'))
        score=r['score'];cp=next(o['candidate_interpretations'][0] for o in r['observations'] if o['kind']=='written_counterpoint_in_entry_context')
        emit({'case':name,'cli':cli,'events':sum(len(x) for x in score['spines'].values()),
            'written_segments':len(score['written_events']),
            'tie_continuations':sum(n['kind']=='pitched' and not n['attack'] for n in score['written_events']),
            'chord_barriers':sum(n['kind']!='note' for x in score['spines'].values() for n in x),
            'sections':score['section_markers'],'barlines':len(score['barlines']),
            'written_pair_states':cp['vertical_consonance_context']['pair_state_count']})
