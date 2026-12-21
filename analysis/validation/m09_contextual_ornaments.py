"""Musical witnesses for contextual reduction, not a software test suite."""
from collections import Counter
from hashlib import sha1
from pathlib import Path
from tempfile import TemporaryDirectory
from urllib.request import urlopen
import json
import subprocess

from anamu_analysis.run_workspace import run_tempdir as _run_tempdir
from anamu_analysis.detectors import motif_family_context, monophonic_source_lines
from anamu_analysis.midi_io import read_midi
from anamu_analysis.motif_discovery import midi_family_runs
from anamu_analysis.score_entries import analyse_score_entries
from anamu_analysis.score_motifs import score_motif_context
from anamu_analysis.kern_io import read_kern

def emit(**row):
    print(json.dumps(row,ensure_ascii=False),flush=True)

def inspect(piece,route,observations):
    for obs in observations:
        if obs['kind'] not in ('motif_reduction_alternatives','notated_reference_reduction_alternatives',
             'notated_motif_reduction_alternatives','motif_combined_rewrites','motif_segmented_rewrites',
             'notated_combined_rewrites','notated_segmented_rewrites',
             'notated_reference_combined_rewrites','notated_reference_segmented_rewrites'):
            continue
        summary=obs['observed']
        emit(piece=piece,route=route,kind=obs['kind'],summary=summary)
        for report in obs['candidate_interpretations']:
            if not report.get('graphs'):
                continue
            witnesses=[]; held=[]; counts=Counter()
            for graph in report['graphs']:
                nodes=graph['nodes']
                for node in nodes:
                    roles=[x for x in node['counterpoint_role_candidates'] or ()
                           if x['role'] in ('suspension','retardation','anticipation_held')]
                    if roles:held.append(dict(note=node['id'],tick=node['onset_tick'],roles=roles,
                            contextual_skip=any(e.get('role_source')=='counterpoint_episode' and
                                node['id'] in e['interior_ids'] for e in graph['skip_edges'])))
                for edge in graph['skip_edges']:
                    if edge.get('role_source')!='counterpoint_episode':continue
                    counts[edge['role']]+=1
                    if len(witnesses)<18:
                        seq=nodes[edge['from_offset']:edge['to_offset']+1]
                        witnesses.append(dict(line=graph['line'],ticks=[n['onset_tick'] for n in seq],
                            pitches=[n['midi_key'] for n in seq],edge=edge))
            emit(piece=piece,route=route,basis=report.get('basis'),contextual_edges=dict(counts),
                 held_role_notes=len(held),held_role_examples=held[:5],witnesses=witnesses)

def verify_blob(path,digest):
    raw=path.read_bytes()
    actual=sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest()
    if actual!=digest:raise ValueError('unexpected source blob '+str(path))
    return actual

emit(checkout=subprocess.check_output(['git','rev-parse','HEAD'],text=True).strip())
for label,name,digest in [
    ('OCOMP-250','docs/courses/berklee-online/OCOMP-250/retard-appoggiature.mid',
     'e6955a21c7dee51582470efc1f41e172a250270f'),
    ('MUCO-242','docs/courses/mcgill/MUCO-242/exemple.mid','d5fc583485675ca0bf23499b830d9782dbc78ce3')]:
    path=Path(name)
    verify_blob(path,digest)
    features=read_midi(path,'gm1')
    lines,_=monophonic_source_lines(features)
    refs=[]
    for line,run in midi_family_runs(lines):
        if len(run)<8:continue
        length=min(12,len(run))
        refs.append(dict(id='opening:'+str(len(refs)),note_ids=[n['id'] for n in run[:length]]))
    if refs:features['motif_rewrite_references']=refs
    emit(piece=label,attacks=len(features['notes']),source_blob=digest,reference_count=len(refs))
    inspect(label,'native_midi_detector',motif_family_context(features))

with _run_tempdir('m09-contextual-ornaments') as temp:
    for label,name,digest in [
        ('BWV 848','wtc1f03','fc22a8a33080e381d1630f48778b61f9ce60df28'),
        ('BWV 851','wtc1f06','573e2113a30397d17acc760ec4b8b8ed22705d6e')]:
        path=Path(temp)/(name+'.krn')
        url='https://raw.githubusercontent.com/humdrum-tools/bach-wtc-fugues/5095752e0503c63663f28f4b8d21a5b6ea081a08/kern/'+name+'.krn'
        with urlopen(url,timeout=30) as stream:path.write_bytes(stream.read())
        verify_blob(path,digest)
        if label=='BWV 848':
            report=analyse_score_entries(path,'spine:3',17,min_attacks=4,endpoint_variants=True,
                thematic_variants=True,response_references=('spine:2@0',))
            inspect(label,'native_score_entries',report['observations'])
        else:
            score=read_kern(path)
            score.update(motif_min_attacks=4,motif_max_attacks=16,
                motif_rewrite_reference_slices={'midi_key':[0,1],'diatonic_index':[0,1]},
                motif_segmented_rewrite_reference_slices={'midi_key':[0,1],'diatonic_index':[0,1]})
            inspect(label,'native_score_motifs',score_motif_context(score))
