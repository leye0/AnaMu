"""Native C17 score and existing MIDI study execution."""
from pathlib import Path
from tempfile import TemporaryDirectory
from urllib.request import urlopen
from hashlib import sha1
from collections import Counter
import json
import subprocess
from c09_native import pitched_projection
from anamu_analysis.run_workspace import run_tempdir as _run_tempdir
from anamu_analysis.score_counterpoint_report import analyse_counterpoint_score
from anamu_analysis.canon_context import internal_canon_windows
from anamu_analysis.midi_io import read_midi
from anamu_analysis.detectors import monophonic_source_lines

REV='6f362fbd4af3fb91e158f186957bb83a50961e97'
CASES=[
 ('Jos/Jos0603e-Missa_Lhomme_arme_super_voces_musicales-Agnus.krn','fb3fec13bbe9a797aced92863412eef79d97b70e'),
 ('Jos/Jos1201a-Missa_Ad_fugam-Kyrie.krn','3ae8b892b32fbc6029432f7ce3944d4c7166709e')]
def emit(x): print(json.dumps(x,ensure_ascii=False),flush=True)
def verify(raw,digest):
    if sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest()!=digest: raise ValueError('Source blob mismatch')
def summarize(h):
    counts=Counter();examples={}
    for r in h['windows']:
        counts[r['axis']]+=1
        counts[r['pitch_transform']]+=1
        counts[r['temporal_class']]+=1
        counts['internal_start']+=any(r['internal_start_flags'])
        counts['proportional']+=r['duration_scale']!=[1,1]
        counts['written_chromatic_variation']+=not r['chromatic_affine_constant']
        counts['with_dissonance']+=bool(r['vertical_evidence']['dissonance_episode_indices'])
        keys=[r['axis'],r['pitch_transform']]
        if not r['chromatic_affine_constant']: keys.append('written_chromatic_variation')
        if r['duration_scale']!=[1,1]: keys.append('proportional')
        for k in keys:
            if k not in examples or r['matched_ranks']>examples[k]['matched_ranks']:
                v=dict(r); v['vertical_evidence']={**r['vertical_evidence'],'encounters':r['vertical_evidence']['encounters'][:3]}
                examples[k]=v
    return {**{k:v for k,v in h.items() if k!='windows'},'counts':dict(counts),'examples':examples}
emit({'checkout':subprocess.check_output(['git','rev-parse','HEAD'],text=True).strip()})
with _run_tempdir('c17') as tmp:
    for name,digest in CASES:
        raw=urlopen('https://raw.githubusercontent.com/josquin-research-project/jrp-scores/'+REV+'/'+name,timeout=30).read()
        verify(raw,digest)
        path=Path(tmp)/Path(name).name
        path.write_bytes(raw);projection=None
        try: report=analyse_counterpoint_score(path)
        except ValueError as exc:
            projected,cols=pitched_projection(raw);path.write_bytes(projected)
            projection={'reason':str(exc),'columns':cols}
            report=analyse_counterpoint_score(path)
        for o in report['observations']:
            if o['kind']!='written_section_proportional_and_modal_evidence':continue
            p=o['candidate_interpretations'][0];c=p['canon_context']
            if c is None: emit({'case':name,'observed':o['observed'],'status':p['status']});continue
            prefixes=[{**r,'vertical_evidence':{**r['vertical_evidence'],'encounters':r['vertical_evidence']['encounters'][:3]}} for r in p['proportional_pairs']]
            emit({'case':name,'projection':projection,'span':p['span_ticks'],'observed':o['observed'],'prefixes':prefixes,
                  'triples':p['coherent_triples'],'declarations':c['declarations'],'internal':summarize(c['internal_relations']), 'omitted_rest':{'status':c['omitted_rest_relations']['status'],'count':len(c['omitted_rest_relations']['windows']), 'examples':[{**v,'vertical_evidence':{**v['vertical_evidence'],'encounters':v['vertical_evidence']['encounters'][:2]}} for v in sorted(c['omitted_rest_relations']['windows'],key=lambda v:-v['matched_ranks'])[:2]]}})
path=Path('docs/courses/berklee-online/OCOMP-250/exemple.mid')
verify(path.read_bytes(),'82fe0ad301e5d1a49cc4a3612e8971419e8ed39c')
midi=read_midi(path,'gm1');lines,excluded=monophonic_source_lines(midi)
emit({'case':str(path),'excluded':excluded,'events':len(midi['notes']),'internal':summarize(internal_canon_windows(lines,(),minimum=8))})
