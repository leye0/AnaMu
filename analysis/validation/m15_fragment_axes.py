"""Native musical fragment observations and reconstructed written/temporal witnesses."""
from collections import Counter
from fractions import Fraction
from hashlib import sha1
from pathlib import Path
from tempfile import TemporaryDirectory
from urllib.request import urlopen
import json
import sys

from anamu_analysis.run_workspace import run_tempdir as _run_tempdir
from anamu_analysis.score_entries import analyse_score_entries
from anamu_analysis.grouped_entry_relations import attack_positions

SCORES={
    '846':('wtc1f01','3070752d4acc73f654f21e44ce11b4c9831e07b9','spine:3',14,('spine:2@0',)),
    '851':('wtc1f06','573e2113a30397d17acc760ec4b8b8ed22705d6e','spine:3',12,()),
    '855':('wtc1f10','6ec5b778119d4689cde852dd43cfe7bbccb39fa6','spine:2',25,('spine:1@0',)),
}
def emit(**row):print(json.dumps(row,ensure_ascii=False),flush=True)

piece=sys.argv[1]
name,digest,spine,length,responses=SCORES[piece]
with _run_tempdir('m15-fragment-axes') as temp:
    path=Path(temp)/(name+'.krn')
    url='https://raw.githubusercontent.com/humdrum-tools/bach-wtc-fugues/5095752e0503c63663f28f4b8d21a5b6ea081a08/kern/'+name+'.krn'
    with urlopen(url,timeout=30) as stream:raw=stream.read()
    actual=sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest()
    if actual!=digest:raise ValueError('unexpected source blob')
    path.write_bytes(raw)
    result=analyse_score_entries(path,spine,length,min_attacks=4,grouped_attacks=piece!='851',
        endpoint_variants=piece!='851',thematic_variants=True,response_references=responses)
obs=result['observations']
notes={n['id']:n for events in result['score']['spines'].values() for g in attack_positions(events) for n in g}
emit(piece=piece,source_blob=actual,entries=result['summary']['complete_entries'],
     attacks=result['summary']['monophonic_attacks'])
for kind in ('notated_fragment_lineage','notated_written_fragment_lineage','notated_fragment_rewrite_cores'):
    o=next(o for o in obs if o['kind']==kind)
    if not o['candidate_interpretations']:
        emit(piece=piece,kind=kind,summary=o['observed'])
        continue
    r=o['candidate_interpretations'][0]
    emit(piece=piece,kind=kind,summary={k:v for k,v in r.items() if k not in ('fragments','shared_core_edges','start_groups','cores')},
         fragments=len(r.get('fragments',[])),starts=len(r.get('start_groups',[])),edges=len(r.get('shared_core_edges',[])))
    mismatches=Counter();count=0;examples={}
    if 'fragments' in r:
        axis=r['axis']
        for f in r['fragments']:
            for c in f['comparisons']:
                a=[notes[i] for i in c['reference_note_ids']];b=[notes[i] for i in f['note_ids']]
                sign=c['pitch_affine_sign'];scale=Fraction(*c['time_scale'])
                count+=1
                if len(a)!=len(b) or any(y[axis]-sign*x[axis]!=c['pitch_affine_offset'] or
                    y['onset_tick']-b[0]['onset_tick']!=scale*(x['onset_tick']-a[0]['onset_tick']) for x,y in zip(a,b)):
                    mismatches['affine']+=1
                if axis=='diatonic_index':
                    residual=[y['midi_key']-sign*x['midi_key'] for x,y in zip(a,b)]
                    if c['chromatic_residuals_from_first_anchor']!=[v-residual[0] for v in residual]:
                        mismatches['chromatic_residual']+=1
                emit(piece=piece,kind=kind,line=f['line'],span=f['span_ticks'],position=c['fragment_position'],
                     template=c['template_id'],offsets=c['reference_attack_offsets'],sign=sign,scale=c['time_scale'],
                     residual=c.get('chromatic_residuals_from_first_anchor'),other_entries=f['concurrent_other_spine_complete_entry_indices'],
                     arrivals=f['arrival_indices_in_recognized_span'])
        for e in r['shared_core_edges']:
            for a in e['shared_core_alternatives']:
                left,right=[[notes[i] for i in ids] for ids in a['core_note_ids']]
                sign=a['relative_pitch_sign'];scale=Fraction(*a['relative_time_scale'])
                count+=1
                if any(y[axis]-sign*x[axis]!=a['relative_pitch_offset'] or
                       y['onset_tick']-right[0]['onset_tick']!=scale*(x['onset_tick']-left[0]['onset_tick'])
                       for x,y in zip(left,right)):
                    mismatches['edge_affine']+=1
    for c in r.get('cores',[]):
        for l in c['alternatives']:
            rw=obs[l['observation_index']]['candidate_interpretations'][0]['relations'][l['relation_index']]
            pairs=[(a['reference_id'],a['response_id']) for a in rw['anchors']]
            reconstructed=[(c['reference_note_ids'][i],c['response_note_ids'][j]) for i,j in l['anchor_offsets']]
            count+=1
            if pairs!=reconstructed:mismatches['core_pairs']+=1
            if 'blocks' in rw:
                for b in rw['blocks']:
                    anchor_notes=[(notes[rw['reference_note_ids'][i]],notes[rw['response_note_ids'][j]]) for i,j in b['anchors']]
                    x0,y0=anchor_notes[0];scale=Fraction(*b['scale']);axis=l['axis']
                    if any(y['onset_tick']-y0['onset_tick']!=scale*(x['onset_tick']-x0['onset_tick']) or
                           y[axis]-l['pitch_sign']*x[axis]!=b['axis_offset'] for x,y in anchor_notes):
                        mismatches['block_affine']+=1
            key=(c['reference_position'],l['time_relation'])
            if key not in examples or l['anchor_count']>examples[key]['anchor_count']:
                examples[key]=dict(line=c['line'],span=c['response_span_ticks'],position=c['reference_position'],
                    reference_offsets=c['reference_offsets'],axis=l['axis'],time_scales=l['time_scales'],anchor_count=l['anchor_count'],
                    outer_reference_counts=[len(s) for s in l['unresolved_reference_boundary_ids']],
                    other_entries=c['concurrent_other_spine_complete_entry_indices'],arrivals=c['arrival_indices_in_recognized_span'])
    emit(piece=piece,kind=kind,examined=count,mismatches=dict(mismatches),core_examples=list(examples.values()))
