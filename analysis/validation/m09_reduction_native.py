"""Musical execution on the pinned BWV 848 score (complete source score)."""
from hashlib import sha1
from pathlib import Path
from tempfile import TemporaryDirectory
from urllib.request import urlopen
import json
import subprocess

from anamu_analysis.run_workspace import run_tempdir as _run_tempdir
from anamu_analysis.kern_io import read_kern, monophonic_runs
from anamu_analysis.score_entries import score_entry_context
from anamu_analysis.score_tonal_context import written_frames
from anamu_analysis.score_counterpoint import score_counterpoint_context
from anamu_analysis.score_counterpoint_report import _written_metric_signatures
from anamu_analysis.contrapuntal_relations import grid_position
from anamu_analysis.motif_reduction import reduction_graphs, summarize_reduction


def emit(x):
    print(json.dumps(x,ensure_ascii=False),flush=True)


def brief(report):
    return dict(summary=summarize_reduction(report),graphs=[
        dict(line=g['line'],attacks=len(g['nodes']),paths=g['path_count'],
             shortest=g['minimum_retained_attacks'],mandatory=len(g['mandatory_offsets']),
             matching_episode_edges=sum(any(m['matching_episodes'] for m in (e['counterpoint_role_agreement'] or ())) for e in g['skip_edges']))
        for g in report.get('graphs',())])


def annotated(report):
    cases=[('spine:3',18000),('spine:3',45840),('spine:2',83280),('spine:3',97680)]
    out=[]
    for line,tick in cases:
        matches=[]
        for g in report.get('graphs',()):
            if g['line']!=line:continue
            for e in g['skip_edges']:
                nodes=g['nodes'][e['from_offset']:e['to_offset']+1]
                if nodes[0]['onset_tick']==tick and nodes[-1]['onset_tick']==tick+240:
                    matches.append(dict(edge=e,notes=nodes))
        out.append(dict(line=line,tick=tick,matches=matches))
    return out


emit(dict(checkout=subprocess.check_output(['git','rev-parse','HEAD'],text=True).strip()))
with _run_tempdir('m09-reduction') as tmp:
    url='https://raw.githubusercontent.com/humdrum-tools/bach-wtc-fugues/5095752e0503c63663f28f4b8d21a5b6ea081a08/kern/wtc1f03.krn'
    with urlopen(url,timeout=30) as response:raw=response.read()
    digest=sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest()
    if digest!='fc22a8a33080e381d1630f48778b61f9ce60df28':
        raise ValueError('source blob mismatch')
    path=Path(tmp)/'bwv848.krn';path.write_bytes(raw)
    projection=None
    try:
        score=read_kern(path)
    except ValueError as exc:
        # The source changes spines near the end. Keep only the original
        # three-spine prefix at the preceding complete bar boundary.
        lines=raw.decode().splitlines()
        cut=next(i for i,l in enumerate(lines) if l.split('\t')[0].startswith('=54'))
        path.write_text('\n'.join(lines[:cut]+['*-\t*-\t*-'])+'\n')
        score=read_kern(path)
        projection=dict(reason=str(exc),omitted_from_measure=54)
    emit(dict(source_blob=digest,projection=projection,end_tick=score['end_tick'],
              spines={line:len(ns) for line,ns in score['spines'].items()}))
    signatures=_written_metric_signatures(score)
    metric=lambda tick:grid_position(tick,score['ticks_per_quarter'],signatures)
    frames=written_frames(score['spines'])
    runs=[(line,ns) for line,events in score['spines'].items() for ns in monophonic_runs(events)]
    cp=score_counterpoint_context(score['spines'],[],metric_at=metric,end_tick=score['end_tick'])
    for basis in ('chromatic','written'):
        report=reduction_graphs(runs,basis=basis,frames=frames,metric_at=metric,
                                ornament_episodes=cp['dissonance_episodes'] if basis=='written' else None)
        emit(dict(route='native_core',basis=basis,**brief(report),annotated=annotated(report)))
    score.update(reference_spine='spine:3',reference_start_attack=0,reference_attacks=17,
                 min_attacks=4,endpoint_variants=True,response_references=['spine:2@0'])
    observations=score_entry_context(score)
    for observation in observations:
        if observation['kind']=='notated_reference_reduction_alternatives':
            report=observation['candidate_interpretations'][0] if observation['candidate_interpretations'] else observation['observed']
            emit(dict(route='integrated_entry_context',**brief(report),annotated=annotated(report)))
