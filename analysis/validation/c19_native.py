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
with _run_tempdir('c19') as tmp:
    for name,digest,spine,length,responses in CASES:
        raw=urlopen('https://raw.githubusercontent.com/humdrum-tools/bach-wtc-fugues/5095752e0503c63663f28f4b8d21a5b6ea081a08/kern/'+name+'.krn',timeout=30).read()
        if sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest()!=digest:raise ValueError('Source blob mismatch')
        path=Path(tmp)/(name+'.krn');path.write_bytes(raw)
        report=analyse_score_entries(path,spine,length,min_attacks=3,grouped_attacks=name!='wtc1f06',endpoint_variants=name!='wtc1f06',thematic_variants=True,response_references=responses)
        obs=report['observations']; entries=obs[0]['candidate_interpretations'][0]['entries']
        a=next(o['candidate_interpretations'][0] for o in obs if o['kind']=='written_companion_associations')
        row=next(o for o in obs if o['kind']=='written_companion_extent_and_variants')
        h=row['candidate_interpretations'][0] if row['candidate_interpretations'] else {}
        def summarize_exact(r):
            return {'entry_starts':[entries[i]['start_tick'] for i in r['entry_indices']],'subject_lines':[entries[i]['line'] for i in r['entry_indices']],
                    'companion_lines':r['companion_lines'],'matched_attacks':r['matched_attacks'],'axes':r['matching_axes'],
                    'fragment_coverage':r['companion_fragment_coverage'],'complete_membership':r['companion_ids_in_complete_entries'],
                    'ids':r['companion_note_ids'],'extents':[next(x for x in h['occurrences'] if x['entry_index']==i and x['line']==l and x['note_ids']==ids) for i,l,ids in zip(r['entry_indices'],r['companion_lines'],r['companion_note_ids'])]}
        # The expected exposition role assignment is used solely to inspect the
        # actual unrestricted search, never as an input to recognition.
        documented=[r for r in a['associations'] if name=='wtc1f02' and [entries[i]['start_tick'] for i in r['entry_indices']]==[4080,11760] and r['companion_lines']==['spine:2','spine:3']]
        best=sorted(h.get('variants',[]),key=lambda r:-r['matched_retained_attacks'])
        variant_examples={}
        for v in best:
            key=v['reduction_edge']['role']
            if key not in variant_examples:
                variant_examples[key]={k:x for k,x in v.items() if k!='encounters'}
                variant_examples[key]['encounter_counts']=[len(x) for x in v['encounters']]
        emit({'case':name,'summary':row['observed'],'exact_associations':len(a['associations']),
              'documented_role_pair_matches':len(documented),
              'documented_role_pair_examples':[summarize_exact(r) for r in sorted(documented,key=lambda x:-x['matched_attacks'])[:2]],
              'unexplained_occurrences':sum(x['reference_fragment_attack_offsets']==[] and not x['other_complete_entry_note_ids'] for x in h.get('occurrences',[])),
              'examples':variant_examples})
