"""Native musical examination of rewritten subjects and reduction evidence."""
from hashlib import sha1
from pathlib import Path
from tempfile import TemporaryDirectory
from urllib.request import urlopen
from collections import Counter
import json
import subprocess
from anamu_analysis.run_workspace import run_tempdir as _run_tempdir
from anamu_analysis.score_entries import analyse_score_entries
from anamu_analysis.score_motifs import score_motif_context
from anamu_analysis.kern_io import read_kern

def emit(**row):
    print(json.dumps(row, ensure_ascii=False), flush=True)

def examine(path, label, spine, length, expected, responses=()):
    report = analyse_score_entries(path, spine, length, min_attacks=4,
                 endpoint_variants=True, thematic_variants=True, response_references=responses)
    score = report['score']
    notes = {n['id']:n for ns in score['spines'].values() for n in ns if n['kind']=='note'}
    emit(piece=label, route='native_score_entries', end_tick=score['end_tick'],
         attacks=report['summary']['monophonic_attacks'],
         entries=report['summary']['complete_entries'])
    for observation in report['observations']:
        kind = observation['kind']
        if kind not in ('notated_reference_combined_rewrites','notated_reference_segmented_rewrites'):
            continue
        summary=observation['observed']
        emit(piece=label, kind=kind, summary=summary)
        if not observation['candidate_interpretations']:
            continue
        rows=observation['candidate_interpretations'][0]['relations']
        def brief(row):
            a,b=row['reference_note_ids'],row['response_note_ids']
            support=row.get('reduction_support',{})
            return dict(reference=row['reference_id'], response_line=row['response_line'],
                span=row['response_span_ticks'], anchor_count=row['anchor_count'],
                reference_pitches=[notes[u]['midi_key'] for u in a],
                response_pitches=[notes[u]['midi_key'] for u in b],
                omitted=row['omitted_reference_offsets'], added=row['added_response_offsets'],
                substitution_count=row.get('substitution_count',len(row.get('same_date_nonanchor_pairs',[]))),
                pitch_sign=row['pitch_sign'], pitch_segments=row.get('pitch_segments'),
                blocks=row.get('blocks'), support=support)
        for tick,line in expected:
            matches=[x for x in rows if x['response_line']==line and x['response_span_ticks'][0]==tick]
            ranked=sorted(matches,key=lambda x:(-x['anchor_count'],abs(len(x['reference_note_ids'])-len(x['response_note_ids'])),x['ordinal_minimum_unit_cost']))
            emit(piece=label,kind=kind,axis=summary['axis'],annotated_start=[tick,line],
                 match_count=len(matches),best=brief(ranked[0]) if ranked else None)
        # Contrast independently supported reductions with rejected gaps.
        for state in ('all_internal_gaps_supported','some_internal_gaps_supported','no_internal_gap_supported'):
            matches=[x for x in rows if x.get('reduction_support',{}).get('state')==state]
            ranked=sorted(matches,key=lambda x:(-x['anchor_count'],x['ordinal_minimum_unit_cost']))
            emit(piece=label,kind=kind,axis=summary['axis'],reduction_state=state,
                 count=len(matches),witness=brief(ranked[0]) if ranked else None)

emit(checkout=subprocess.check_output(['git','rev-parse','HEAD'],text=True).strip())
cases=[
    ('BWV 851','wtc1f06','573e2113a30397d17acc760ec4b8b8ed22705d6e','spine:3',12,
     [(10320,'spine:3'),(18960,'spine:2'),(29040,'spine:1'),(30480,'spine:3'),(31920,'spine:1'),(37680,'spine:3'),(40560,'spine:1'),(47760,'spine:1')],()),
    ('BWV 848','wtc1f03','fc22a8a33080e381d1630f48778b61f9ce60df28','spine:3',17,
     [(18000,'spine:3'),(45840,'spine:3'),(83280,'spine:2'),(97680,'spine:3'),(49680,'spine:2')],('spine:2@0',)),
]
with _run_tempdir('m07-m09') as tmp:
    for label,name,expected_hash,spine,length,expected,responses in cases:
        url='https://raw.githubusercontent.com/humdrum-tools/bach-wtc-fugues/5095752e0503c63663f28f4b8d21a5b6ea081a08/kern/'+name+'.krn'
        with urlopen(url,timeout=30) as response:raw=response.read()
        digest=sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest()
        if digest!=expected_hash:raise ValueError('source blob mismatch: '+label)
        path=Path(tmp)/(name+'.krn');path.write_bytes(raw)
        emit(piece=label,source_blob=digest)
        examine(path,label,spine,length,expected,responses)

    # The autonomous family path is bounded by explicit member ranges, not by
    # inferred subject labels. Other families remain outside this examination.
    path=Path(tmp)/'wtc1f06.krn'
    score=read_kern(path)
    score.update(motif_min_attacks=4,motif_max_attacks=16,
        motif_rewrite_reference_slices={'midi_key':[0,1],'diatonic_index':[0,1]},
        motif_segmented_rewrite_reference_slices={'midi_key':[0,1],'diatonic_index':[0,1]})
    for observation in score_motif_context(score):
        if observation['kind'] in ('notated_combined_rewrites','notated_segmented_rewrites'):
            emit(piece='BWV 851',route='native_autonomous_family_slice',
                 kind=observation['kind'],summary=observation['observed'])
