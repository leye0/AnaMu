"""C16 native score walkthrough on two-, three- and four-part fugues."""
from collections import Counter
from hashlib import sha1
from pathlib import Path
from tempfile import TemporaryDirectory
from urllib.request import urlopen
import json
import subprocess
from anamu_analysis.run_workspace import run_tempdir as _run_tempdir
from anamu_analysis.score_entries import analyse_score_entries
from anamu_analysis.score_motifs import analyse_score_motifs

REV='5095752e0503c63663f28f4b8d21a5b6ea081a08'
CASES=[
    ('wtc1f01.krn','3070752d4acc73f654f21e44ce11b4c9831e07b9','spine:3',14,False),
    ('wtc1f02.krn','4d273662cf70443b94392e69cc95c5d731e1e507','spine:2',20,True),
    ('wtc1f10.krn','6ec5b778119d4689cde852dd43cfe7bbccb39fa6','spine:2',24,False),
]
def emit(x):
    print(json.dumps(x,ensure_ascii=False),flush=True)

def summarize(report,name,kind):
    row=next(o for o in report['observations'] if o['kind']==kind)
    h=row['candidate_interpretations'][0] if row['candidate_interpretations'] else {}
    affine=h.get('affine',{})
    examples={}
    for c in h.get('comparisons',[]):
        hypothesis=c['functional_hypothesis']
        if hypothesis and hypothesis.get('status')=='conditional':
            key='head_'+str(hypothesis['paired_head_exchange'])+'_arrival_'+str(hypothesis['within_span_tonic_corroboration'])+'_dominant_'+str(hypothesis['within_span_dominant_corroboration'])+'_key_'+str(hypothesis['encoded_key_context']['source']['matches_hypothetical_tonic'])
            if kind=='written_imitative_voice_context':
                key+='_'+str(c['response_span_ticks'][0])
            examples.setdefault(key,{'lines':[c['source_line'],c['response_line']],
                'spans':[c['source_span_ticks'],c['response_span_ticks']],
                'hypothesis':hypothesis,'response_dissonance_indices':c['response_dissonance_episode_indices']})
        if c['direct_source_response_dissonance_episode_indices']:
            examples.setdefault('direct_dissonance',c)
    for r in affine.get('relations',[]):
        examples.setdefault(r['pitch_transform'],r)
    companions=h.get('companion_links',[])
    for c in companions:
        if c['unexplained_by_reference_or_entry'] and any(c['dissonance_episode_indices_by_occurrence']):
            examples.setdefault('unexplained_companion_with_dissonance',c)
    emit({'case':name,'route':kind,'source_lines':len(report['score']['spines']),
        'observed':row['observed'],'status':h.get('status'),
        'complete_entries':len(h.get('complete_entries',[])),
        'entries_with_dissonance':sum(bool(e['dissonance_episode_indices']) for e in h.get('complete_entries',[])),
        'companions':len(companions),'companion_search_complete':h.get('companion_search_complete'),
        'companions_with_dissonance':sum(any(c['dissonance_episode_indices_by_occurrence']) for c in companions),
        'unexplained_companions':sum(c['unexplained_by_reference_or_entry'] for c in companions),
        'affine_pair_upper_bound':affine.get('pair_upper_bound'),'examples':examples})

emit({'checkout':subprocess.check_output(['git','rev-parse','HEAD'],text=True).strip(),'scope':'C16'})
with _run_tempdir('c16') as tmp:
    for name,digest,line,n,grouped in CASES:
        raw=urlopen('https://raw.githubusercontent.com/humdrum-tools/bach-wtc-fugues/'+REV+'/kern/'+name,timeout=30).read()
        if sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest()!=digest:
            raise ValueError('Source blob mismatch')
        path=Path(tmp)/name
        path.write_bytes(raw)
        report=analyse_score_entries(path,line,n,grouped_attacks=grouped)
        summarize(report,name,'written_imitative_voice_context')
        if name=='wtc1f10.krn':
            summarize(analyse_score_motifs(path),name,'written_autonomous_imitative_voice_context')
