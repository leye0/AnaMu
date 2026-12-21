"""Native musical observations for thematic concordance on annotated fugues."""
from hashlib import sha1
from pathlib import Path
from tempfile import TemporaryDirectory
from urllib.request import urlopen
from collections import Counter
import json
import sys

from anamu_analysis.run_workspace import run_tempdir as _run_tempdir
from anamu_analysis.score_entries import analyse_score_entries

SCORES = {
    '851': ('wtc1f06','573e2113a30397d17acc760ec4b8b8ed22705d6e','spine:3',12,()),
    '850': ('wtc1f05','6601028e786bf099442f79b54ab49c1b19675361','spine:1',13,()),
    '855': ('wtc1f10','6ec5b778119d4689cde852dd43cfe7bbccb39fa6','spine:2',25,('spine:1@0',)),
}

def emit(**row):
    print(json.dumps(row,ensure_ascii=False),flush=True)

piece, fraction = sys.argv[1:]
name, digest, spine, length, responses = SCORES[piece]
with _run_tempdir('m14-thematic-concordance') as temp:
    path = Path(temp)/(name+'.krn')
    url = 'https://raw.githubusercontent.com/humdrum-tools/bach-wtc-fugues/5095752e0503c63663f28f4b8d21a5b6ea081a08/kern/'+name+'.krn'
    with urlopen(url, timeout=30) as stream:
        raw=stream.read()
    actual=sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest()
    if actual!=digest:
        raise ValueError('unexpected source blob')
    path.write_bytes(raw)
    result=analyse_score_entries(path,spine,length,min_attacks=4,grouped_attacks=piece!='851',
        endpoint_variants=piece!='851',thematic_variants=True,response_references=responses,
        thematic_prefix_fraction=fraction)
obs=result['observations']
vo=next(o for o in obs if o['kind']=='notated_thematic_variants')
co=next(o for o in obs if o['kind']=='notated_thematic_rewrite_concordance')
variants=vo['candidate_interpretations']
emit(piece=piece,fraction=fraction,source_blob=actual,complete=result['summary']['complete_entries'],
     starts=len(variants),arrival_count=result['summary']['written_arrival_candidates'],
     concordance=co['observed'])
if co['candidate_interpretations']:
    report=co['candidate_interpretations'][0]
    mismatches=Counter()
    for row in report['comparisons']:
        v=variants[row['variant_index']]
        c=v['comparisons'][row['comparison_index']]
        cp=list(zip(c['reference_note_ids'],c['note_ids']))
        for link in row['links']:
            rw=obs[link['observation_index']]['candidate_interpretations'][0]['relations'][link['relation_index']]
            ap=[(a['reference_id'],a['response_id']) for a in rw['anchors']]
            expected=[[i,j] for i,p in enumerate(cp) for j,q in enumerate(ap) if p==q]
            if expected!=link['shared_pair_offsets']: mismatches['shared_pairs']+=1
            if rw['response_line']!=v['line'] or rw['reference_id']!=c['template_id'] or rw['pitch_sign']!=c['pitch_affine_sign']:
                mismatches['identity_scope']+=1
            if not expected and rw['response_span_ticks'][0]!=v['start_tick']:
                mismatches['nonlocal_empty_link']+=1
        cats=Counter(l['classification'] for l in row['links'])
        best=sorted(row['links'],key=lambda l:(-len(l['shared_pair_offsets']),not l['same_start'],not l['same_span'],l['observation_index'],l['relation_index']))[:2]
        emit(piece=piece,fraction=fraction,line=v['line'],tick=v['start_tick'],template=c['template_id'],
             relation=c['relation'],sign=c['pitch_affine_sign'],matched=c['matched_attacks'],
             affine_prefix=c['affine_prefix_attacks'],jointure=c['internal_jointure_attack_offset'],
             overlap=c['concurrent_other_spine_complete_entry_indices'],
             arrivals=c['arrival_indices_in_recognized_span'],state=row['state'],links=dict(cats),examples=best)
    emit(piece=piece,fraction=fraction,examined_links=report['link_count'],pair_index_mismatches=dict(mismatches))
