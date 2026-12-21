"""Inspect multiscale layer texture on pinned scores and existing MIDI studies."""
from hashlib import sha1
from pathlib import Path
from tempfile import TemporaryDirectory
from urllib.request import urlopen
import json, subprocess
from anamu_analysis.run_workspace import run_tempdir as _run_tempdir
from anamu_analysis.score_counterpoint_report import analyse_counterpoint_score
from anamu_analysis.midi_io import read_midi
from anamu_analysis.detectors import orchestral_texture_context

def verify(raw,digest):
    if sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest()!=digest:raise ValueError('Source blob mismatch')
def emit(x):print(json.dumps(x,ensure_ascii=False),flush=True)
def summary(h):
    if h['status']!='observed':return h
    p=h['continuous_profile'];pairs=h['whole_span_rhythm_pairs']
    return {'status':h['status'],'span_ticks':h['span_ticks'],'coordinate_system':h['coordinate_system'],
        'continuous_density':p['density_ticks'],'attack_sampled_density':h['attack_sampled_layer_counts'],
        'ambitus_ticks':h['continuous_ambitus_ticks'],'transitions':h['transition_counts'],
        'attack_transitions':h['attack_transition_counts'],'attack_silence_ticks':sum(x['silence_between_ticks'] for x in h['attack_transitions']),
        'attack_transition_example':next((x for x in h['attack_transitions'] if x['silence_between_ticks']),None),
        'layer_registers':[{k:v for k,v in n.items() if k in ('layer','active_ticks','note_ticks','polyphonic_ticks','register','lowest_ticks','highest_ticks')} for n in p['layers']],
        'pairs':[{k:v for k,v in n.items() if k in ('layers','coactive_ticks','shared_registered_key_ticks','octave_separated_pair_ticks','range_overlap_ticks')} for n in p['layer_pairs']],
        'rhythm':[{**{k:v for k,v in x.items() if k not in ('simultaneous_attack_dates','exclusive_attack_dates')},
                    'exact_shared':len(x['simultaneous_attack_dates']),'exclusive':[len(y) for y in x['exclusive_attack_dates']]} for x in pairs],
        'local_window_count':len(h['local_rhythm_windows']),
        'example_local':h['local_rhythm_windows'][:1],
        'synchronized_count':len(h['synchronized_runs']),
        'synchronized_example':max(h['synchronized_runs'],key=lambda x:x['attacks'],default=None),
        'internal_change':next((r for r in h['transitions'] if r['kind']=='internal_collection_change'),None)}
emit({'checkout':subprocess.check_output(['git','rev-parse','HEAD'],text=True).strip()})
with _run_tempdir('c23') as tmp:
    for repo,rev,name,digest in [
        ('humdrum-tools/bach-wtc-fugues','5095752e0503c63663f28f4b8d21a5b6ea081a08','kern/wtc1f01.krn','3070752d4acc73f654f21e44ce11b4c9831e07b9'),
        ('josquin-research-project/jrp-scores','6f362fbd4af3fb91e158f186957bb83a50961e97','Jos/Jos0603e-Missa_Lhomme_arme_super_voces_musicales-Agnus.krn','fb3fec13bbe9a797aced92863412eef79d97b70e')]:
        raw=urlopen('https://raw.githubusercontent.com/'+repo+'/'+rev+'/'+name,timeout=30).read()
        verify(raw,digest);path=Path(tmp)/Path(name).name;path.write_bytes(raw)
        r=analyse_counterpoint_score(path)
        h=next(o['candidate_interpretations'][0] for o in r['observations'] if o['kind']=='written_multiscale_texture')
        emit({'case':name,**summary(h)})
for name,digest in [('berklee/CP-350/exemple.mid','44963f3d1cfd84cec99b393028b1d1c67383dda8'),
                    ('berklee/CP-210/exemple.mid','55f54ca500c3b28ce9813bb41a83b3a24061d54b'),
                    ('udem/MTE-1110/exemple.mid','8e07e4ac0b1c09bfa857c202b2a53c4d63e6b137')]:
    p=Path('docs/courses')/name;verify(p.read_bytes(),digest)
    features=read_midi(p,'gm1')
    h=next(o['observed'] for o in orchestral_texture_context(features) if o['kind']=='multiscale_layer_texture')
    emit({'case':name,**summary(h)})
