"""Inspect voice identity evidence on existing notation, doubling and chordal MIDI."""
from hashlib import sha1
from pathlib import Path
from tempfile import TemporaryDirectory
from urllib.request import urlopen
import json, subprocess
from anamu_analysis.run_workspace import run_tempdir as _run_tempdir
from anamu_analysis.score_counterpoint_report import analyse_counterpoint_score
from anamu_analysis.midi_io import read_midi
from anamu_analysis.detectors import orchestral_texture_context

def verify(p,digest):
    raw=p.read_bytes()
    actual=sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest()
    if actual!=digest:raise ValueError(f'Source blob mismatch: {p} expected {digest}, got {actual}')
def emit(x):print(json.dumps(x,ensure_ascii=False),flush=True)
def compact(h):
    rows=[]
    for r in h['layers']:
        covers=r['conditional_stream_covers']
        rows.append({'line':r['line'],'notes':r['note_count'],'status':r['status'],
            'overlaps':len(r['overlapping_event_pairs']),'same_pitch_overlaps':len(r['same_pitch_overlap_pairs']),
            'successive':len(r['successive_event_relations']),
            'same_pitch_reattacks':sum(x['same_pitch_reattack'] for x in r['successive_event_relations']),
            'covers':[{k:v for k,v in c.items() if k not in ('note_ids','representative_paths','optimal_edge_candidates')} for c in covers],
            'ambiguous_example':next((c for c in covers if c.get('ambiguous_edge_count')),None),
            'first_observed_cover':next((c for c in covers if c['status']=='observed'),None)})
    return {'summary':h['summary'],'layers':rows,'synchronized_runs':[
        {**{k:v for k,v in r.items() if k!='pairs'},'pairs':r['pairs'][:3]} for r in h['synchronized_runs']]}
emit({'checkout':subprocess.check_output(['git','rev-parse','HEAD'],text=True).strip()})
for name,digest in [('berklee-online/OCWPR-366/exemple.mid','9747c4bc404c3adcf9c82325c0dd89aaf2cfd416'),
                    ('berklee/CM-441/exemple.mid','61e594bbda967a297299090650904703e1020fd0'),
                    ('berklee/AR-201/grille-voicing-jazz.mid','5a549ee5fd57178a96ec76b8b88ae3b376b0535b')]:
    p=Path('docs/courses')/name
    # Bind repository examples to the actual checked-out tree, not an older report.
    checked=subprocess.check_output(['git','rev-parse',f'HEAD:{p.as_posix()}'],text=True).strip()
    verify(p,checked)
    emit({'source':name,'checked_blob':checked,'previous_blob':digest,'same_blob':checked==digest})
    f=read_midi(p,'gm1')
    h=next(o['observed'] for o in orchestral_texture_context(f) if o['kind']=='voice_identity_candidates')
    emit({'case':name,**compact(h)})
with _run_tempdir('c01') as tmp:
    p=Path(tmp)/'wtc1f01.krn'
    p.write_bytes(urlopen('https://raw.githubusercontent.com/humdrum-tools/bach-wtc-fugues/5095752e0503c63663f28f4b8d21a5b6ea081a08/kern/wtc1f01.krn',timeout=30).read())
    verify(p,'3070752d4acc73f654f21e44ce11b4c9831e07b9')
    r=analyse_counterpoint_score(p)
    h=next(o['candidate_interpretations'][0] for o in r['observations'] if o['kind']=='written_voice_identity_candidates')
    emit({'case':'BWV846',**compact(h)})
