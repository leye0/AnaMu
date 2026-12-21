"""Musical walkthrough of M17 on complete fugues and existing MIDI examples."""
from collections import Counter
from hashlib import sha1
from pathlib import Path
from tempfile import TemporaryDirectory
from urllib.request import urlopen
import json
import sys
from anamu_analysis.run_workspace import run_tempdir as _run_tempdir
from anamu_analysis.score_entries import analyse_score_entries
from anamu_analysis.grouped_entry_relations import attack_positions
from anamu_analysis.midi_io import read_midi
from anamu_analysis.detectors import formal_context

def emit(**row):print(json.dumps(row,ensure_ascii=False),flush=True)
def verify(raw,digest):
    if sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest()!=digest:
        raise ValueError('source blob mismatch')

def overlap(a,b):
    # Independently intersect actual key intervals, not outer spans.
    cuts=sorted({t for n in a+b for t in (n['onset_tick'],n['release_tick'])})
    return sum(y-x for x,y in zip(cuts,cuts[1:]) if any(n['onset_tick']<=x<n['release_tick'] for n in a)
               and any(n['onset_tick']<=x<n['release_tick'] for n in b))

case=sys.argv[1]
if case=='midi':
    for name,digest in [
        ('berklee/CP-311/exemple.mid','ee84a47a5496a84d53dee6a844a0a54a215e3997'),
        ('mcgill/MUTH-304/exemple.mid','afc57cb885991f2c02576dd97b927c193acc1d14'),
        ('mcgill/MUTH-304/sujet-complet-ou-amorce.mid','3b4ae2be764a5a3d0fc360dc18636e7481fc9ddd')]:
        path=Path('docs/courses')/name
        verify(path.read_bytes(),digest);f=read_midi(path,'gm1')
        obs=formal_context(f)
        rows=[a for o in obs if o['kind']=='entry_companion_associations' for a in o['candidate_interpretations']]
        openings=[a for o in obs if o['kind']=='opening_extent_alternatives' for a in o['observed']['alternatives']]
        mismatch=Counter()
        for a in rows:
            x,y=a['first'],a['second']
            if a['reciprocal_voice_assignment']!=(x['subject_line']==y['companion_line'] and y['subject_line']==x['companion_line']):
                mismatch['roles']+=1
        emit(piece=name,attacks=len(f['notes']),associations=len(rows),
             classes=dict(Counter(a['classification'] for a in rows)),derivations=dict(Counter(a['companion_kind'] for a in rows)),
             transfers=sum(a['companion_transfer'] for a in rows),swaps=sum(a['reciprocal_voice_assignment'] for a in rows),
             openings=[dict(length=a['reference_attacks'],continuations=len(a['continuations']),
                recurring=len(a['recurring_accompaniments']),relations=[p['relation'] for p in a['recurring_accompaniments']]) for a in openings],
             mismatches=dict(mismatch))
else:
    name,digest,spine,length,responses={
        '846':('wtc1f01','3070752d4acc73f654f21e44ce11b4c9831e07b9','spine:3',14,('spine:2@0',)),
        '847':('wtc1f02','4d273662cf70443b94392e69cc95c5d731e1e507','spine:2',20,('spine:3@0',)),
        '851':('wtc1f06','573e2113a30397d17acc760ec4b8b8ed22705d6e','spine:3',12,())}[case]
    with _run_tempdir('m17-companion-roles') as tmp:
        path=Path(tmp)/(name+'.krn')
        url='https://raw.githubusercontent.com/humdrum-tools/bach-wtc-fugues/5095752e0503c63663f28f4b8d21a5b6ea081a08/kern/'+name+'.krn'
        with urlopen(url,timeout=30) as stream:raw=stream.read()
        verify(raw,digest);path.write_bytes(raw)
        result=analyse_score_entries(path,spine,length,min_attacks=3,grouped_attacks=case!='851',
            endpoint_variants=case!='851',thematic_variants=True,response_references=responses)
    obs=result['observations'];notes={n['id']:n for es in result['score']['spines'].values() for g in attack_positions(es) for n in g}
    entries=obs[0]['candidate_interpretations'][0]['entries']
    o=next(o for o in obs if o['kind']=='notated_companion_role_network')
    emit(piece=case,complete=result['summary']['complete_entries'],summary=o['observed'])
    if not o['candidate_interpretations']:sys.exit(0)
    r=o['candidate_interpretations'][0];nodes=r['occurrences'];mismatch=Counter()
    companion=obs[o['observed']['companion_observation_index']]['candidate_interpretations'][0]
    cp=obs[o['observed']['counterpoint_observation_index']]['candidate_interpretations'][0]
    evidence=0
    for edge in r['association_edges']:
        a=companion['associations'][edge['association_index']]
        x,y=[nodes[i] for i in edge['occurrence_indices']]
        if [x['note_ids'],y['note_ids']]!=a['companion_note_ids'] or [x['entry_index'],y['entry_index']]!=a['entry_indices']:
            mismatch['identity']+=1
        if edge['reciprocal_voice_assignment']!=(x['subject_line']==y['companion_line'] and y['subject_line']==x['companion_line']):
            mismatch['roles']+=1
        for n,vs in zip((x,y),a['encounters']):
            start=entries[n['entry_index']]['start_tick']
            expected=[]
            for k,ep in enumerate(cp['dissonance_episodes']):
                if any(set(p['note_ids'])=={v['subject_note_id'],v['companion_note_id']} and
                       max(p['span_ticks'][0],start+v['relative_span_ticks'][0])<min(p['span_ticks'][1],start+v['relative_span_ticks'][1])
                       for p in ep['dissonant_phases'] for v in vs):expected.append(k)
            if expected!=n['dissonance_episode_indices']:mismatch['episode']+=1
            evidence+=len(expected)
    for d in r['dialogues']:
        if d['kind']=='entry_overlap':
            ids=[entries[i]['best'].get('realization_note_ids',entries[i]['best']['note_ids']) for i in d['entry_indices']]
        else:ids=d['core_note_ids']
        if overlap(*[[notes[u] for u in s] for s in ids])!=d['key_overlap_ticks']:mismatch['overlap']+=1
    selected=sorted(r['association_edges'],key=lambda e:(not e['reciprocal_voice_assignment'],not e['strict_register_reversal'],
                -companion['associations'][e['association_index']]['matched_attacks']))[:8]
    witnesses=[]
    for edge in selected:
        a=companion['associations'][edge['association_index']]
        ns=[nodes[i] for i in edge['occurrence_indices']]
        witnesses.append(dict(edge=edge,attacks=a['matched_attacks'],axes=a['matching_axes'],
            entry_starts=[entries[n['entry_index']]['start_tick'] for n in ns],
            occurrences=[dict(line=n['companion_line'],subject=n['subject_line'],span=n['span_ticks'],
                prior=n['preceding_same_line_complete_entry_indices'],derivation=n['reference_fragment_status'],
                pitches=[notes[u]['midi_key'] for u in n['note_ids']]) for n in ns]))
    emit(piece=case,verified_edges=len(r['association_edges']),verified_dialogues=len(r['dialogues']),
         episode_uses=evidence,classes=dict(Counter(e['classification'] for e in r['association_edges'])),
         mismatches=dict(mismatch),witnesses=witnesses,
         overlaps=[d for d in r['dialogues'] if d['kind']=='entry_overlap' and not all(d['complete']) and d['key_overlap_ticks']>0][:8],
         fragments=[d for d in r['dialogues'] if d['kind']=='fragment_core_exchange'][:4])
