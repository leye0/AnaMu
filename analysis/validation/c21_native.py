"""C19 native companion extent and variant execution."""
from hashlib import sha1
from pathlib import Path
from tempfile import TemporaryDirectory
from urllib.request import urlopen
import json, subprocess
from anamu_analysis.run_workspace import run_tempdir as _run_tempdir
from anamu_analysis.score_entries import analyse_score_entries
CASES=[
 ('wtc1f01','3070752d4acc73f654f21e44ce11b4c9831e07b9','spine:3',14,('spine:2@0',)),
 ('wtc1f02','4d273662cf70443b94392e69cc95c5d731e1e507','spine:2',20,('spine:3@0',)),
 ('wtc1f06','573e2113a30397d17acc760ec4b8b8ed22705d6e','spine:3',12,())]
def emit(x):print(json.dumps(x,ensure_ascii=False),flush=True)
emit({'checkout':subprocess.check_output(['git','rev-parse','HEAD'],text=True).strip()})
with _run_tempdir('c21') as tmp:
    for name,digest,spine,length,responses in CASES:
        raw=urlopen('https://raw.githubusercontent.com/humdrum-tools/bach-wtc-fugues/5095752e0503c63663f28f4b8d21a5b6ea081a08/kern/'+name+'.krn',timeout=30).read()
        if sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest()!=digest:raise ValueError('Source blob mismatch')
        path=Path(tmp)/(name+'.krn');path.write_bytes(raw)
        report=analyse_score_entries(path,spine,length,min_attacks=3,grouped_attacks=name!='wtc1f06',endpoint_variants=name!='wtc1f06',thematic_variants=True,response_references=responses)
        obs=report['observations']
        row=next(o for o in obs if o['kind']=='notated_fugal_coordination')
        h=row['candidate_interpretations'][0] if row['candidate_interpretations'] else {}
        arch=next(o['candidate_interpretations'][0] for o in obs if o['kind']=='notated_entry_architecture')
        entries=obs[0]['candidate_interpretations'][0]['entries']
        def compact(r):return {k:v for k,v in r.items() if k!='written_activity'}
        emit({'case':name,'summary':row['observed'],'actual_density':h.get('ticks_by_actual_active_entries'),
              'span_density':arch['ticks_by_simultaneous_complete_entry_spans'],
              'first_entries':[dict(index=i,line=entries[i]['line'],span=entries[i]['best']['span_ticks']) for i in arch['first_entry_per_spine_scope']['first_complete_entry_indices']],
              'gaps':[compact(r) for r in h.get('complete_entry_gaps',[])],
              'strongest_overlaps':sorted(h.get('complete_cross_line_overlaps',[]),key=lambda r:-r['key_overlap_ticks'])[:3],
              'companion_cadence_examples':[r for r in h.get('placements',[]) if r['companion_occurrence_indices'] and r['cadential_formula_indices_with_entry_note']][:2]})
