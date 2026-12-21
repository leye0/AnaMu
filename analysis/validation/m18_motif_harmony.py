"""Native musical evidence for motif-harmony concordance on existing inputs."""
from collections import Counter
from fractions import Fraction
from hashlib import sha1
from pathlib import Path
from tempfile import TemporaryDirectory
from urllib.request import urlopen
import json
import sys
from anamu_analysis.run_workspace import run_tempdir as _run_tempdir
from anamu_analysis.detectors import motif_family_context
from anamu_analysis.midi_io import read_midi
from anamu_analysis.kern_io import read_kern
from anamu_analysis.score_entries import analyse_score_entries
from anamu_analysis.score_motifs import score_motif_context
from anamu_analysis.motif_harmonic_context import written_harmonic_inputs

def emit(**row):print(json.dumps(row,ensure_ascii=False),flush=True)
def verify(raw,digest):
    if sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest()!=digest:
        raise ValueError('source blob mismatch')

def inspect(piece,observations,notes,lines):
    by_id={n['id']:n for n in notes}
    for o in observations:
        if o['kind'] not in ('motif_harmonic_context','notated_motif_harmonic_context'):continue
        emit(piece=piece,summary=o['observed'])
        if not o['candidate_interpretations']:continue
        r=o['candidate_interpretations'][0];mismatch=Counter();examples={};roles=Counter()
        for c in r['contexts']:
            n=by_id[c['note_id']]
            for s in c['slices']:
                if s['status']!='observed':continue
                tick=s['span_ticks'][0]
                ids=[u for u in s['background_note_ids'] if lines[u]!=c['line'] and
                      by_id[u]['onset_tick']<=tick<by_id[u]['release_tick']]
                keys=sorted(k for u in ids for k in ([by_id[u]['midi_key']] if 'midi_key' in by_id[u] else by_id[u]['midi_keys']))
                if ids!=s['background_note_ids'] or keys!=s['background_keys']:mismatch['background']+=1
                if sorted({(k-n['midi_key'])%12 for k in keys})!=s['relative_background_pcs']:mismatch['relative_pcs']+=1
                if s['bass_key']!=(min(keys) if keys else None):mismatch['bass']+=1
                for role in s['chord_roles']:
                    if role['relative_pc']!=(n['midi_key']-role['root_pc'])%12:mismatch['role_coordinate']+=1
                    roles[(role['quality'],role['role'])]+=1
        for p in r['pairs']:
            a,b=[r['contexts'][i] for i in p['context_indices']]
            prev=Fraction(0)
            for s in p['slices']:
                x,y=map(lambda z:Fraction(*z),s['gate_fraction'])
                if x!=prev or y<=x:mismatch['fraction_partition']+=1
                prev=y
                left,right=[c['slices'][i] for c,i in zip((a,b),s['context_slice_indices'])]
                key=(s['kind'],s['role_state'],p['same_registered_pitch'])
                if key not in examples:
                    examples[key]=dict(note_ids=p['note_ids'],pitches=[a['pitch'],b['pitch']],
                        spans=[a['span_ticks'],b['span_ticks']],kind=s['kind'],role_state=s['role_state'],
                        backgrounds=[left.get('background_keys'),right.get('background_keys')],
                        bass=[left.get('bass_key'),right.get('bass_key')],
                        roles=[left.get('chord_roles'),right.get('chord_roles')],
                        arrivals=[a['arrival_candidates'],b['arrival_candidates']],
                        ornaments=[a['ornament_candidates'],b['ornament_candidates']],
                        pair_arrivals=[a['contrapuntal_arrival_candidates'],b['contrapuntal_arrival_candidates']])
            if prev!=1:mismatch['fraction_partition']+=1
        emit(piece=piece,source=o['observed']['source'],axis=o['observed'].get('axis'),
             pairs=r['pair_count'],contexts=r['context_count'],slices=r['slice_count'],mismatches=dict(mismatch),
             context_notes_with_ornaments=sum(bool(c['ornament_candidates']) for c in r['contexts']),
             context_notes_with_arrivals=sum(bool(c['arrival_candidates']) for c in r['contexts']),
             context_notes_with_pair_arrivals=sum(bool(c['contrapuntal_arrival_candidates']) for c in r['contexts']),
             pair_arrival_examples=[dict(note_id=c['note_id'],pitch=c['pitch'],span=c['span_ticks'],candidates=c['contrapuntal_arrival_candidates']) for c in r['contexts'] if c['contrapuntal_arrival_candidates']][:3],
             role_counts={str(k):v for k,v in roles.items()},
             examples=sorted(examples.values(),key=lambda x:(x['role_state']!='different_role_candidates',x['kind']!='relative_pitch_class_or_bass_change',not bool(x['arrivals'][0] and x['arrivals'][1])))[:8])

case=sys.argv[1]
if case=='midi':
    for name,digest in [
      ('udem/MTE-2316/exemple.mid','af04e2bafd3dd32f1d5ee0db6fa6b796bf95468b'),
      ('berklee-online/OLART-233/meme-motif-nouvelle-basse.mid','68e942a5e40648e312643fb87a32c3deeb45840e'),
      ('berklee/HR-211/une-note-change-iv-majeur-mineur.mid','7405cb89eddbeda05c0d6949ac268de12a81110c'),
      ('mcgill/MUCO-242/exemple.mid','d5fc583485675ca0bf23499b830d9782dbc78ce3')]:
        path=Path('docs/courses')/name;verify(path.read_bytes(),digest)
        f=read_midi(path,'gm1');notes=f['notes'];lines={n['id']:f"track:{n['track']}:channel:{n['channel']}" for n in notes}
        inspect(name,motif_family_context(f),notes,lines)
else:
    name,digest,spine,length,responses={
      '848':('wtc1f03','fc22a8a33080e381d1630f48778b61f9ce60df28','spine:3',17,('spine:2@0',)),
      '851':('wtc1f06','573e2113a30397d17acc760ec4b8b8ed22705d6e','spine:3',12,()),
      '855':('wtc1f10','6ec5b778119d4689cde852dd43cfe7bbccb39fa6','spine:2',25,('spine:1@0',)),
      'family':('wtc1f06','573e2113a30397d17acc760ec4b8b8ed22705d6e','spine:3',12,())}[case]
    with _run_tempdir('m18-motif-harmony') as tmp:
        path=Path(tmp)/(name+'.krn')
        url='https://raw.githubusercontent.com/humdrum-tools/bach-wtc-fugues/5095752e0503c63663f28f4b8d21a5b6ea081a08/kern/'+name+'.krn'
        with urlopen(url,timeout=30) as stream:raw=stream.read()
        verify(raw,digest);path.write_bytes(raw)
        if case=='family':
            score=read_kern(path);score.update(motif_min_attacks=4,motif_max_attacks=16,
                motif_rewrite_reference_slices={'midi_key':[0,1],'diatonic_index':[0,1]},
                motif_segmented_rewrite_reference_slices={'midi_key':[0,1],'diatonic_index':[0,1]})
            obs=score_motif_context(score)
        else:
            result=analyse_score_entries(path,spine,length,min_attacks=4,endpoint_variants=case!='851',
                grouped_attacks=case=='855',thematic_variants=True,response_references=responses)
            score=result['score'];obs=result['observations']
        notes,lines=written_harmonic_inputs(score['spines'])
        inspect(case,obs,notes,lines)
