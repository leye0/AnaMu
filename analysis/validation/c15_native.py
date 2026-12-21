"""Native C15 walkthrough using the pinned written repertoire and theme reference."""
from collections import Counter
from hashlib import sha1
from pathlib import Path
from tempfile import TemporaryDirectory
from urllib.request import urlopen
import json
import subprocess
from anamu_analysis.run_workspace import run_tempdir as _run_tempdir
from anamu_analysis.score_counterpoint_report import analyse_counterpoint_score
from anamu_analysis.score_entries import analyse_score_entries

REV='5095752e0503c63663f28f4b8d21a5b6ea081a08'
CASES=[
    ('wtc1f01.krn','3070752d4acc73f654f21e44ce11b4c9831e07b9'),
    ('wtc1f02.krn','4d273662cf70443b94392e69cc95c5d731e1e507'),
    ('wtc1f03.krn','fc22a8a33080e381d1630f48778b61f9ce60df28'),
    ('wtc1f04.krn','3008416080f634bb983abc401035ebf6e4de98d8'),
]
def emit(value):
    print(json.dumps(value,ensure_ascii=False),flush=True)

def summarize(report,name,route):
    relation=next(o['candidate_interpretations'][0] for o in report['observations']
                  if o['kind']=='written_counterpoint_in_entry_context')
    h=relation['contrapuntal_hierarchy']
    if h['status']!='observed':
        emit({'case':name,'route':route,'status':h['status'],'graph':h['graph']})
        return
    counts=Counter(); examples={}
    for g in h['line_alternatives']:
        counts['reducible_runs']+=1
        for n in g['protected_note_ids']:
            for reason in n['reasons']:
                counts['protected_'+reason]+=1
        for v in g['variants']:
            prefix=v['policy']+'_'
            counts[prefix+'conflicts']+=len(v['contextual_anchor_conflicts'])
            counts[prefix+'level_two_relations']+=len(v['level_two_relations'])
            for e in v['level_two_relations']:
                if e['child_relations']:
                    counts[prefix+'composed_relations']+=1
                    examples.setdefault(prefix+'composed',{'line':g['line'],'edge':e})
            if v['contextual_anchor_conflicts']:
                examples.setdefault(prefix+'anchor_conflict',{'line':g['line'],'conflicts':v['contextual_anchor_conflicts'][:5],
                    'relations':[e for e in v['level_one_relations']+v['level_two_relations'] if any(c['note_id'] in e.get('surface_interior_ids',e['interior_ids']) for c in v['contextual_anchor_conflicts'][:5])][:3]})
        for x in g['comparisons']:
            counts['comparison_'+x['relation']]+=1
            if x['relation']=='non_nested':
                examples.setdefault('non_nested',{'line':g['line'],'comparison':{**x,'only_first_ids':x['only_first_ids'][:8],'only_second_ids':x['only_second_ids'][:8]}})
    counts['available_skip_relations']=sum(len(g['available_skip_relations']) for g in h['line_alternatives'])
    counts['polyphonic_local_returns']=sum(x['polyphonic_context'] for x in h['local_collection_returns'])
    counts['local_collection_returns']=len(h['local_collection_returns'])
    counts['harmonic_return_spans']=len(h['harmonic_return_spans'])
    counts['return_with_local_reduction']=sum(bool(x['contained_local_reductions']) for x in h['harmonic_return_spans'])
    counts['tonal_arrivals']=len(h['tonal_arrivals'])
    if h['local_collection_returns']:
        examples['local_return']=h['local_collection_returns'][0]
    if h['harmonic_return_spans']:
        r=next((r for r in h['harmonic_return_spans'] if r['contained_local_reductions']),h['harmonic_return_spans'][0])
        examples['harmonic_return']={k:r[k] for k in ('span_ticks','target_pc','target_mode','prior_anchor_indices','dominant_index','arrival_index','contained_local_reductions')}
    emit({'case':name,'route':route,'status':'observed',
          'events':sum(len(ns) for ns in report['score']['spines'].values()),
          'graph_summary':h['graph_summary'],'aggregate':h['aggregate'],
          'global_policies':[{'policy':p['policy'],'retained':len(p['retained_source_ids']),
            'omitted':len(p['omitted_in_candidate_ids']),'unchanged':p['unchanged_outside_reducible_runs']} for p in h['global_policies']],
          'counts':dict(counts),'global_comparisons':[{'policies':x['policies'],'relation':x['relation'],'only_first':len(x['only_first_ids']),'only_second':len(x['only_second_ids'])} for x in h['global_comparisons']], 'examples':examples})

emit({'checkout':subprocess.check_output(['git','rev-parse','HEAD'],text=True).strip(),'scope':'C15 contrapuntal hierarchy'})
with _run_tempdir('c15') as tmp:
    for name,digest in CASES:
        with urlopen('https://raw.githubusercontent.com/humdrum-tools/bach-wtc-fugues/'+REV+'/kern/'+name,timeout=30) as response:
            raw=response.read()
        if sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest()!=digest:
            raise ValueError('Source blob mismatch: '+name)
        path=Path(tmp)/name
        path.write_bytes(raw)
        summarize(analyse_counterpoint_score(path),name,'counterpoint')
        if name=='wtc1f01.krn':
            summarize(analyse_score_entries(path,'spine:3',14),name,'score_entries')
