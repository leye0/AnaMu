"""Read-only musical execution on pinned public Music21 score archives.

No corpus is committed or exported. Prefer native reader. If it rejects
playback navigation, use a literal written pass (strip navigation only,
preserve every pitch, duration, tie and harmony). Unsupported scores abstain.
"""
import hashlib
import io
import json
import os
from pathlib import Path
import tempfile
import urllib.request
import xml.etree.ElementTree as ET
import zipfile
from collections import Counter
from anamu_analysis.notation_relations import analyze_score_notation
from anamu_analysis.harmony_symbols import symbol_contexts, summarize_symbols
from anamu_analysis.jazz_idioms import jazz_idiom_context, summarize_jazz_idioms
from anamu_analysis.written_harmony_evidence import written_harmonic_evidence, summarize_written_harmony
from anamu_analysis.detectors import score_notation_context

REV='40e95ae567fe8b8e35317447dc74d5cdbb2fb83d'
SOURCES=[
    ('berlin','leadSheet/berlinAlexandersRagtime.mxl','1d948e8af0b0ebe608ebfb3a5112f52b176f2e12'),
    ('foster','leadSheet/fosterBrownHair.mxl','3a04c91d61fb89f42557d5cf50681efe3c11082d'),
    ('bach66','bach/bwv66.6.mxl','051b44200b1507b432d8944314edac082997a4bc'),
    ('mozart545','mozart/k545/movement1_exposition.mxl','457f1b63aca0b11ae8ba08d6c6ac7d7333201a1c'),
    ('beethoven18-2','beethoven/opus18no1/movement2.mxl','8ddefece3120491d9c8ceb3ed1746c3b74afeb4e'),
    ('mozart458-2','mozart/k458/movement2.mxl','7de706316ae89a456d9043b06773c31d7e24149c'),
    ('schubert-lindenbaum','schubert/Lindenbaum.xml','217bdd09f9c05dcdfff86f1e297edc239bfb55e5'),
    ('schumann-dichterliebe2','schumann_robert/dichterliebe_no2.xml','be413e86e8d6cacf1ffd3e2e077839fb1480b385'),
    ('joplin-maple-leaf','joplin/maple_leaf_rag.mxl','4318d052903e1144c678c77e7f5e05bd0578ffb2'),
    ('beach-prayer','beach/prayer_of_a_tired_child.musicxml','e603f3b3d3321281c47c069e0f6ec5657e802b97'),
]
EWLD_REV='ec03cbd809ca5296ee708591b970d0423dcbe31c'
EWLD=[
    ('sweet-georgia-brown','dataset/Ben_Bernie-Kenneth_Casey-Maceo_Pinkard/Sweet_Georgia_Brown/Sweet_Georgia_Brown.mxl','b25c4619574e37e0e19ac03293dbe16c0880e76a'),
    ('west-end-blues','dataset/Clarence_Williams-King_Oliver/West_End_Blues/West_End_Blues.mxl','2645c9afbdcb953744d49f5040a6c0c903f35924'),
    ('limehouse-blues','dataset/Douglas_Furber-Philip_Braham/Limehouse_Blues/Limehouse_Blues.mxl','ba48285af3cb378a108aa745de8c33cb648f986f'),
    ('honeysuckle-rose','dataset/Andy_Razaf-Fats_Waller/Honeysuckle_Rose/Honeysuckle_Rose.mxl','4acf45d26da4b1ec38e6808c62de4a9c9ff5d497'),
    ('after-youve-gone',"dataset/Henry_Creamer-Turner_Layton/After_You've_Gone/After_You've_Gone.mxl",'9b32bd1281d516694fc084321aa68ba76173074b'),
    ('misbehavin',"dataset/Andy_Razaf-Fats_Waller-Harry_Brooks/Ain't_Misbehavin'/Ain't_Misbehavin'.mxl",'8ec9e9bc757110ef5796c2261a554d23e5996b56'),
    ('i-got-rhythm','dataset/George_Gershwin-Ira_Gershwin/I_Got_Rhythm/I_Got_Rhythm.mxl','8c4c5380dcda75be54ab6a51dfb3cd178b622b54'),
    ("tin-roof-blues","dataset/Ben_Pollack-George_Brunies-Leon_Roppolo-Mel_Stitzel-Paul_Mares-Walter_Melrose/Tin_Roof_Blues/Tin_Roof_Blues.mxl","b8d1bd39a440b5de81df5fbce4a74a821d533bff"),
    ("see-see-rider","dataset/Lena_Arent-Ma_Rainey/See_See_Rider_Blues/See_See_Rider_Blues.mxl","df6ddb9b57051786524d1b45cb0ac8a204ea58e0"),
    ("trouble-in-mind","dataset/Richard_M._Jones/Trouble_in_Mind_Blues/Trouble_in_Mind_Blues.mxl","a4bedb23c5420f26b143cfa5b6f134a51e250bfa"),
    ("lady-be-good","dataset/George_Gershwin-Ira_Gershwin/Oh,_Lady_Be_Good!/Oh,_Lady_Be_Good!.mxl","58319dc1bda1e9bd311e04e7b4101f036e94bd75"),
    ("dinah","dataset/Harry_Akst-Joe_Young-Sam_Lewis/Dinah/Dinah.mxl","9edadcf9a1f844877b3ad9c4dbea1c85ded4badb"),
    ("squeeze-me","dataset/Clarence_Williams-Fats_Waller/Squeeze_Me/Squeeze_Me.mxl","df6860936a91f37ac5104b583a5eff359a8d581f"),
    ("nobody-knows","dataset/Jimmie_Cox/Nobody_Knows_You_When_You're_down_and_Out/Nobody_Knows_You_When_You're_down_and_Out.mxl","5bfa2879e88620fb7a912c01a1a1691d5b6aedd9"),
    ("fascinating-rhythm","dataset/George_Gershwin-Ira_Gershwin/Fascinating_Rhythm/Fascinating_Rhythm.mxl","7ab3a11da07606d70cafff6a0fb40f99d6b98864"),
    ("black-and-blue","dataset/Andy_Razaf-Fats_Waller-Harry_Brooks/(What_Did_I_Do_to_Be_So)_Black_and_Blue?/(What_Did_I_Do_to_Be_So)_Black_and_Blue?.mxl","14a70f4adb91ecedf97de8b7fec0c07282f489c0"),
]
from urllib.parse import quote
def load(path,blob,repo,revision):
    url=f'https://raw.githubusercontent.com/{repo}/{revision}/{quote(path)}'
    with urllib.request.urlopen(url,timeout=25) as r:raw=r.read(3_000_001)
    if len(raw)>3_000_000:raise ValueError('archive exceeds budget')
    if hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest()!=blob:
        raise ValueError('source blob mismatch')
    if not path.endswith('.mxl'):return raw,url
    with zipfile.ZipFile(io.BytesIO(raw)) as z:
        manifest=ET.fromstring(z.read('META-INF/container.xml'))
        name=manifest.find('.//rootfile').get('full-path')
        if z.getinfo(name).file_size>12_000_000:raise ValueError('score exceeds budget')
        xml=z.read(name)
    return xml,url

def written_pass(raw):
    root=ET.fromstring(raw)
    removed=Counter()
    for parent in root.iter():
        for child in list(parent):
            if child.tag in ('repeat','ending'):
                parent.remove(child);removed[child.tag]+=1
        if parent.tag=='sound':
            for attr in ('dacapo','dalsegno','tocoda','fine','segno','coda'):
                if attr in parent.attrib:del parent.attrib[attr];removed['sound:'+attr]+=1
    return ET.tostring(root,encoding='utf-8'),dict(removed)

def main():
    out=Path(os.environ['RUNNER_TEMP'])/'h27-external'
    out.mkdir(parents=True,exist_ok=True)
    results=[]
    sources=[(label,'music21/corpus/'+path,blob,'cuthbertLab/music21',REV) for label,path,blob in SOURCES]
    sources += [(label,path,blob,'00sapo/OpenEWLD',EWLD_REV) for label,path,blob in EWLD]
    for label,path,blob,repo,revision in sources:
        row={'id':label,'source_blob':blob,'source_revision':revision,'source_path':path,'source_repository':repo}
        try:
            raw,url=load(path,blob,repo,revision)
            row['source_url']=url;row['xml_sha256']=hashlib.sha256(raw).hexdigest()
            row['raw_symbol_count']=len(ET.fromstring(raw).findall('.//harmony'))
            with tempfile.TemporaryDirectory() as tmp:
                p=Path(tmp)/'score.musicxml';p.write_bytes(raw)
                try:
                    report=analyze_score_notation(p)
                    row['read_mode']='native_original_xml'
                except ValueError as e:
                    row['native_abstention']=str(e)
                    if 'Nonlinear playback navigation' not in str(e):raise
                    linear,removed=written_pass(raw)
                    p.write_bytes(linear);report=analyze_score_notation(p)
                    row.update(read_mode='linear_written_pass_no_repeat_expansion',removed_navigation=removed)
                # The same operators used by the integrated score route; no MIDI
                # is fabricated. Capture the detector output, not corpus bytes.
                symbols=symbol_contexts(report)
                written=written_harmonic_evidence(report)
                row['score_ticks_per_quarter']=report['score']['ticks_per_quarter']
                row['written_attacks']=sum(n['attack'] for n in report['score']['notes'])
                row['frames']=len(report['pitched_frames'])
                row['symbols']=summarize_symbols(symbols)
                row['jazz_idioms']=summarize_jazz_idioms(jazz_idiom_context(report['score'],symbols))
                # Preserve written phase and turnaround alternatives in the existing musical run.
                row['written_harmony']=summarize_written_harmony(written)
                ds=[]
                for d in written['dominant_readings']:
                    if d['written_core_status']!='compatible_written_core':continue
                    for n in d['notes']:
                        if 'alteration_hypotheses' not in n:continue
                        ds.append({'span_ticks':d['span_ticks'],'frame_index':d['frame_index'],
                          'root':d['root_concert_pitch'],'note':n['concert_pitch'],'role':n['role'],
                          'motion':n['next_contiguous_line_motion']['concert_interval'] if n['next_contiguous_line_motion'] else None})
                row['compatible_core_alteration_counts']=dict(Counter(d['role'] or 'unrecognized' for d in ds))
                # Keep a concrete witness for each distinct observed spelling role.
                by_role={}
                for d in ds:by_role.setdefault(d['role'],d)
                row['alteration_examples']=list(by_role.values())[:8]
                # Exercise full written detector on modest source scores.
                if len(report['pitched_frames'])<=500:
                    findings=score_notation_context(report)
                    row['hierarchies']=[f['observed'] for f in findings if f['kind']=='declared_harmonic_hierarchy']
                    row['declared_resolutions']=[f['observed'] for f in findings if f['kind']=='declared_resolution_evidence']
                    row['phrase_hierarchy_links']=[link for f in findings if f['kind']=='declared_harmonic_hierarchy' for h in f['candidate_interpretations'] for link in h.get('phrase_comparison',{}).get('arrival_links',[])][:5]
                    row['integrated_kinds']=[f['kind'] for f in findings if f['kind'] in
                      ('declared_harmony_symbols','written_harmonic_evidence','declared_jazz_idioms','declared_harmonic_hierarchy','declared_resolution_evidence')]
                row['status']='executed'
        except Exception as e:
            row.update(status='abstained',reason=type(e).__name__+': '+str(e))
        print(json.dumps(row,ensure_ascii=False),flush=True);results.append(row)
    # Re-examine written and annotated-grid routes with independent metric policy.
    from jht_repertoire import run_jht
    try:
        jht=run_jht()
        print('JHT_SUMMARY '+json.dumps(jht,ensure_ascii=False),flush=True)
        (out/'jht-summary.json').write_text(json.dumps(jht,ensure_ascii=False,indent=2))
    except Exception as e:
        print('JHT_ABSTENTION '+type(e).__name__+': '+str(e),flush=True)
    (out/'execution.json').write_text(json.dumps(results,ensure_ascii=False,indent=2))
    if not any(r['status']=='executed' and r['symbols']['declaration_count'] for r in results):
        raise SystemExit('No musical symbol witness available')
    # Original pedagogical eight-bar realization through the declared-symbol
    # decoder and the common jazz_idioms core. Declared original: it proves
    # the contract mechanics only, not a historical chorus. Counter-cases
    # below must abstain (no candidate), never a blues from a title.
    from anamu_analysis.jazz_grid_io import jht_grid
    def grid(chords,measures=None):
        n=len(chords)
        entry={'meter':{'numerator':4,'denominator':4},
               'measures':measures or list(range(1,n+1)),'beats':[1]*n,'chords':chords}
        score,symbols=jht_grid(entry)
        return summarize_jazz_idioms(jazz_idiom_context(score,symbols,source='original_pedagogical_grid'))
    pedagogical=[]
    cases=[
      ('original_eight_bar_worried_life_shape',['C','C','F','F','F','C','G7','G7']),
      ('original_eight_bar_ii_route',['C','C','F','F','F','C','Dm7','G7']),
      ('original_eight_bar_minor_bvI',['Cm','Cm','Fm','Fm','Fm','Cm','Ab7','G7']),
      # Counter: bar 7 carries no supported dominant route.
      ('counter_eight_no_dominant_route',['C','C','F','F','F','C','Am','G7']),
      # Counter: title-bearing shape without any IV entry.
      ('counter_eight_no_fourth',['C','C','C','C','C','C','G7','G7']),
      # Counter: ending tonic in bar 8, no ending dominant.
      ('counter_eight_no_ending_dominant',['C','C','F','F','F','C','G7','C']),
    ]
    for label,chords in cases:
        try:
            summary=grid(chords)
            pedagogical.append({'id':label,'status':'executed',
              'eight_bar_candidates':summary['kind_counts'].get('eight_bar_blues_backbone_candidate',0),
              'twelve_bar_candidates':summary['kind_counts'].get('twelve_bar_blues_backbone_candidate',0),
              'kind_counts':summary['kind_counts'],
              'examples':[e for e in summary['examples'] if e['kind']=='eight_bar_blues_backbone_candidate']})
        except Exception as e:
            pedagogical.append({'id':label,'status':'abstained','reason':type(e).__name__+': '+str(e)})
    print('ORIGINAL_PEDAGOGICAL '+json.dumps(pedagogical,ensure_ascii=False),flush=True)
    (out/'original-pedagogical.json').write_text(json.dumps(pedagogical,ensure_ascii=False,indent=2))
    positives=[p for p in pedagogical if p['id'].startswith('original_')]
    counters=[p for p in pedagogical if p['id'].startswith('counter_')]
    if not all(p.get('eight_bar_candidates') for p in positives):
        raise SystemExit('Original eight-bar witnesses missing')
    if any(p.get('eight_bar_candidates') for p in counters):
        raise SystemExit('Eight-bar counter-case produced a candidate')
if __name__=='__main__':main()
