"""Musical execution of alternative opening extents, not a test suite."""
from collections import Counter
from fractions import Fraction
from hashlib import sha1
from pathlib import Path
from tempfile import TemporaryDirectory
from urllib.request import urlopen
import json
import sys

from anamu_analysis.run_workspace import run_tempdir as _run_tempdir
from anamu_analysis.detectors import formal_context
from anamu_analysis.midi_io import read_midi
from anamu_analysis.kern_io import read_kern
from anamu_analysis.grouped_entry_relations import attack_positions
from anamu_analysis.score_motifs import score_motif_context

def emit(**row):print(json.dumps(row,ensure_ascii=False),flush=True)

def inspect(piece,observations,notes):
    o=next(o for o in observations if o['kind'] in ('opening_model_extents','notated_opening_model_extents'))
    emit(piece=piece,summary=o['observed'])
    if not o['candidate_interpretations']:return
    r=o['candidate_interpretations'][0];mismatches=Counter();count=0;witness=[]
    for m in r['models']:
        a=[notes[u] for u in m['reference_note_ids']]
        for occ in m['occurrences']:
            for c in occ['comparisons']:
                b=[notes[u] for u in c['response_note_ids']];axis=c['axis'];scale=Fraction(*c['time_scale'])
                for i,(x,y) in enumerate(zip(a,b)):
                    d=c['adapted_degree_delta'] if i==c['adapted_attack_offset'] else 0
                    if y[axis]-x[axis]!=c['axis_shift']+d or y['onset_tick']-b[0]['onset_tick']!=scale*(x['onset_tick']-a[0]['onset_tick']):
                        mismatches['affine']+=1
                if c['reference_complete']!=(len(b)==len(a)) or (c['coverage']=='complete')!=(len(b)==len(a)):
                    mismatches['coverage']+=1
                for i in c['other_opening_model_indices']:
                    if r['models'][i]['reference_note_ids']!=c['response_note_ids']:mismatches['model_link']+=1
                count+=1
        if m['opening_attack_offset']==0 or (piece=='847' and len(a)>=20):
            starts=[dict(line=o['line'],tick=o['start_tick'],complete=any(c['coverage']=='complete' and c['event_disjoint'] for c in o['comparisons']),
                         matches=max(c['matched_attacks'] for c in o['comparisons'])) for o in m['occurrences']]
            witness.append(dict(line=m['line'],offset=m['opening_attack_offset'],length=len(a),context=m['reference_context'],
                  complete=m['complete_sites'],prefix=m['prefix_only_sites'],cross_line=m['complete_cross_line_sites'],
                  starts=starts[:30]))
    emit(piece=piece,examined=count,mismatches=dict(mismatches),witnesses=witness)

def verify(path,digest):
    raw=path.read_bytes();actual=sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest()
    if actual!=digest:raise ValueError('unexpected source blob')
    return actual

piece=sys.argv[1]
if piece in ('CP-311','MUTH-304','amorce'):
    name,digest={
        'CP-311':('docs/courses/berklee/CP-311/exemple.mid','ee84a47a5496a84d53dee6a844a0a54a215e3997'),
        'MUTH-304':('docs/courses/mcgill/MUTH-304/exemple.mid','afc57cb885991f2c02576dd97b927c193acc1d14'),
        'amorce':('docs/courses/mcgill/MUTH-304/sujet-complet-ou-amorce.mid','3b4ae2be764a5a3d0fc360dc18636e7481fc9ddd')}[piece]
    path=Path(name);verify(path,digest)
    features=read_midi(path,'gm1')
    inspect(piece,formal_context(features),{n['id']:n for n in features['notes']})
else:
    name,digest={'847':('wtc1f02','4d273662cf70443b94392e69cc95c5d731e1e507'),
                 '855':('wtc1f10','6ec5b778119d4689cde852dd43cfe7bbccb39fa6')}[piece]
    with _run_tempdir('m12-opening-models') as temp:
        path=Path(temp)/(name+'.krn')
        url='https://raw.githubusercontent.com/humdrum-tools/bach-wtc-fugues/5095752e0503c63663f28f4b8d21a5b6ea081a08/kern/'+name+'.krn'
        with urlopen(url,timeout=30) as stream:path.write_bytes(stream.read())
        verify(path,digest)
        score=read_kern(path)
        score.update(motif_min_attacks=4,motif_max_attacks=16,
            motif_rewrite_reference_slices={'midi_key':[0,1],'diatonic_index':[0,1]},
            motif_segmented_rewrite_reference_slices={'midi_key':[0,1],'diatonic_index':[0,1]})
        inspect(piece,score_motif_context(score),{n['id']:n for es in score['spines'].values() for p in attack_positions(es) for n in p})
