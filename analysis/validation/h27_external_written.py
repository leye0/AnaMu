"""Read-only musical execution on pinned public Music21 score archives.

No corpus is committed or exported. Prefer native reader. If it rejects
playback navigation, use a literal written pass (strip navigation only,
preserve every pitch, duration, tie and harmony). Cue and grace notes are
kept in separate non-metric collections with distinct counts and are never
pitched-frame members; an unverifiable chord anchor abstains. Unsupported
scores abstain.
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
from anamu_analysis.run_workspace import resolve_run_root as _resolve_run_root, run_tempdir as _run_tempdir
from anamu_analysis.notation_relations import analyze_score_notation
from anamu_analysis.harmony_symbols import symbol_contexts, summarize_symbols
from anamu_analysis.jazz_idioms import jazz_idiom_context, summarize_jazz_idioms, compare_blues_windows
from anamu_analysis.written_harmony_evidence import (written_harmonic_evidence, summarize_written_harmony,
    confront_declared_shells, summarize_declared_shell_confrontation,
    written_alteration_witnesses, summarize_alteration_witnesses)
from anamu_analysis.harmonic_hierarchy import hierarchy_context, summarize_hierarchies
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
    # Polyphonic demonstration file with declared symbols in P1 and
    # chorded notes in P2: the scoped confrontation must NOT borrow
    # P2 notes into P1 declared tranches.  It is a scope counter-case,
    # never a witness of a simultaneous shell in the declared part.
    ('chord-realization-exercise','demos/chord_realization_exercise.mxl','b86db450e217b00b7d582970ff9d979abd2d3537'),
    # Polyphonic pinned sources under declared symbols (5-6 parts,
    # symbols scoped to P1): readable subset only.  Symbols here are
    # major/minor and the declared P1 slices stay monophonic, so the
    # scoped confrontation must stay empty instead of borrowing the
    # other voices.  Most Monteverdi files abstain in the native
    # reader (unaligned measures / open ties); only the readable
    # six are pinned here, the rest are not repaired.
    ('monteverdi-3-1','monteverdi/madrigal.3.1.mxl','cbfeafedc7f9a54c4b1e883729aa5fb41d4b9dd7'),
    ('monteverdi-3-5','monteverdi/madrigal.3.5.mxl','a539662339620d5bb694539f876622bcb50e5388'),
    ('monteverdi-3-7','monteverdi/madrigal.3.7.mxl','21ead57896834e899166cbf2d1d8ddefbeba1778'),
    ('monteverdi-3-8','monteverdi/madrigal.3.8.mxl','b5a1881f580b9de43c3cf85de9e83c1f4a6c0630'),
    ('monteverdi-3-15','monteverdi/madrigal.3.15.mxl','ce1be72565b75550fae4dbe132173a78f09d8406'),
    ('monteverdi-3-16','monteverdi/madrigal.3.16.mxl','753ba4ca7233eaa15f995e49f172155e145859f8'),
    # Music21 chord-symbol demo at the same pinned revision: a wider raw
    # scan of this corpus found subtract only here, in degrees omitting the
    # required degree-alter (off the bounded grammar), and the reader
    # abstains on its MIDI declaration. Pinned as an abstention/literal
    # witness, never as repertoire evidence of a written subtract.
    ('comprehensive-chord-symbols-test','demos/ComprehensiveChordSymbolsTestFile.mxl','57f8e5c4f4953cc8a91732bdc6a18f9b730f92cb'),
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
# Added for written flat-fifth tensions: the sources above produce no
# complete (4,6) witness on a simultaneous compatible written core
# (see written-harmony-evidence-execution.md). MIT-licensed dataset
# collected from MuseScore; pinned revision and blob are checked by load().
CHOPIN_REV='e9aae6e57c3aca110d3e5f4eaeae6d4a307821ad'
CHOPIN=[
    ('chopin-etude-op10-4','scores_xml/Chopin_Etude_op_10_4.musicxml','36d936c14139130839cad17dffa68fd7942e16e8'),
]
# Pinned validity refusals named explicitly in the report. The native
# error stays in 'reason'; a code is attached only when that preserved
# error matches the refusal it names. Classification never repairs a
# channel, program or tag, and never accepts the source as read.
PINNED_VALIDITY_REASON_CODES={
    'sweet-georgia-brown':'invalid_midi_declaration',
    'i-got-rhythm':'invalid_midi_declaration',
    'after-youve-gone':'malformed_musicxml',
    'misbehavin':'malformed_musicxml',
}
from urllib.parse import quote
def load(path,blob,repo,revision):
    url=f'https://raw.githubusercontent.com/{repo}/{revision}/{quote(path)}'
    with urllib.request.urlopen(url,timeout=25) as r:raw=r.read(3_000_001)
    if len(raw)>3_000_000:raise ValueError('archive exceeds budget')
    if hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest()!=blob:
        raise ValueError('source blob mismatch')
    archive_sha256=hashlib.sha256(raw).hexdigest()
    if not path.endswith('.mxl'):return raw,url
    with zipfile.ZipFile(io.BytesIO(raw)) as z:
        try:
            manifest=ET.fromstring(z.read('META-INF/container.xml'))
        except ET.ParseError as e:
            e.source_archive_sha256=archive_sha256;e.source_url=url;raise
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

TARGETED_GRID_CASES={'mozart545','beach-prayer','schumann-dichterliebe2'}

def refusal_family(reason):
    text=str(reason)
    rules=[
        ('Open tie before reattack','inconsistent_tie_chain'),
        ('Missing or noncontiguous tie predecessor','inconsistent_tie_chain'),
        ('Unclosed sound ties','inconsistent_tie_chain'),
        ('Unpitched ties are unsupported','inconsistent_tie_chain'),
        ('Nonaligned measure','non_aligned_measure_extent'),
        ('Invalid explicit extent','invalid_explicit_extent'),
        ('Explicit meter required','explicit_meter_required'),
        ('Explicit divisions required','divisions_declaration_order'),
        ('Duration read before applicable divisions','divisions_declaration_order'),
        ('Backup/forward crosses divisions change','divisions_declaration_order'),
        ('Independent staff meter requires','independent_staff_meter_requires_separate_contract'),
        ('Parts must have identical explicit measure grids','divergent_part_measure_grids'),
        ('Unsupported chord anchor','unsupported_chord_anchor'),
        ('unsupported chord anchor','unsupported_chord_anchor'),
        ('Unsupported grace chord anchor','unsupported_grace_chord_anchor'),
        ('unsupported grace chord anchor','unsupported_grace_chord_anchor'),
        ('unsupported cue chord anchor','unsupported_chord_anchor'),
        ('Cue notes unsupported','unsupported_cue_notes'),
        ('cue: combined cue and grace','unsupported_cue_notes'),
        ('cue: cue note without declared written duration','unsupported_cue_notes'),
        ('Invalid MusicXML MIDI declaration','invalid_midi_declaration'),
        ('Malformed MusicXML','malformed_musicxml'),
        ('not well-formed','malformed_musicxml'),
        ('Nonlinear playback navigation','nonlinear_playback_navigation'),
        ('XML entities are unsupported','xml_entities_unsupported'),
        ('Only uncompressed score-partwise','unsupported_musicxml_document'),
    ]
    for needle,family in rules:
        if needle in text:return family
    return 'reader_abstention_other'

def measure_grid_summary(score):
    measures=score.get('measures') or []
    span_by_index={m['measure_index']:m['span_ticks'] for m in measures}
    def intra(declarations):
        found=[]
        for d in declarations:
            span=span_by_index.get(d.get('measure_index'))
            if span is None or not span[0] < d['tick'] < span[1]:continue
            entry={'part':d['part'],'measure_index':d['measure_index'],'tick':d['tick']}
            for key in ('staff','sign','line','signature','groups'):
                if key in d:entry[key]=d[key]
            if 'xml' in d:entry['xml_truncated']=d['xml'][:240]
            found.append(entry)
        return found
    attributes=intra(score.get('attribute_changes',[]))
    times=intra(score.get('time_declarations',[]))
    clefs=intra(score.get('clef_declarations',[]))
    nonaligned=[]
    for m in measures:
        if m.get('meter_extent_status')!='explicit_extent_non_aligned_nominal':continue
        nonaligned.append({'measure_index':m['measure_index'],'measure_label':m['measure_label'],
            'span_ticks':m['span_ticks'],'explicit_extent_ticks':m['span_ticks'][1]-m['span_ticks'][0],
            'nominal_extent_ticks':m.get('nominal_extent_ticks'),'signature':m['signature'],
            'implicit':m['implicit'],'meter_extent_status':m['meter_extent_status']})
    return {
        'measure_count':len(measures),
        'meter_extent_status_counts':dict(Counter(
            m.get('meter_extent_status') or 'no_explicit_extent_status' for m in measures)),
        'explicit_nonaligned_measures':nonaligned,
        'implicit_measure_indices':[m['measure_index'] for m in measures if m.get('implicit')],
        'meter_region_measure_count':sum(1 for m in measures if m.get('meter_regions')),
        'staff_meter_region_measure_count':sum(1 for m in measures if m.get('staff_meter_regions')),
        'intra_measure_attribute_change_count':len(attributes),
        'intra_measure_attribute_changes':attributes[:5],
        'intra_measure_time_declaration_count':len(times),
        'intra_measure_time_declarations':times[:5],
        'intra_measure_clef_declaration_count':len(clefs),
        'intra_measure_clef_declarations':clefs[:5],
        'cue_note_count':len(score.get('cue_notes',[])),
    }

def main():
    _rt=os.environ.get('RUNNER_TEMP','').strip()
    out=(Path(_rt) if _rt else _resolve_run_root()/'anamu-runs')/'h27-external'
    out.mkdir(parents=True,exist_ok=True)
    results=[]
    sources=[(label,'music21/corpus/'+path,blob,'cuthbertLab/music21',REV) for label,path,blob in SOURCES]
    sources += [(label,path,blob,'00sapo/OpenEWLD',EWLD_REV) for label,path,blob in EWLD]
    sources += [(label,path,blob,'mac-marg-pianist/chopin_piano_score_dataset',CHOPIN_REV) for label,path,blob in CHOPIN]
    for label,path,blob,repo,revision in sources:
        row={'id':label,'source_blob':blob,'source_revision':revision,'source_path':path,'source_repository':repo}
        raw=None
        try:
            raw,url=load(path,blob,repo,revision)
            row['source_url']=url;row['xml_sha256']=hashlib.sha256(raw).hexdigest()
            row['raw_symbol_count']=len(ET.fromstring(raw).findall('.//harmony'))
            with _run_tempdir('h27-external-written') as tmp:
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
                row['measure_grid']=measure_grid_summary(report['score'])
                if label in TARGETED_GRID_CASES:row['targeted_measure_grid_case']=True
                row['frames']=len(report['pitched_frames'])
                # Cue and grace notes live in separate non-metric collections:
                # distinct counts, ids/spellings kept there, never a pitched
                # frame member and never an invented performed onset/release.
                _cue=report['score'].get('cue_notes',[]);_grace=report['score'].get('grace_notes',[])
                row['cue_notes']=len(_cue);row['grace_notes']=len(_grace)
                row['non_metric_counts']={'cue':len(_cue),'grace':len(_grace)}
                _root=ET.fromstring(raw)
                row['raw_cue_elements']=len(_root.findall('.//cue'));row['raw_grace_elements']=len(_root.findall('.//grace'))
                _frame_ids={nid for f in report['pitched_frames'] for nid in f['note_ids']}
                row['frame_non_metric_overlap']=len(_frame_ids & {n['id'] for n in _cue+_grace})
                row['non_metric_performance_onsets_invented']=sum(
                    n.get('performance_onset_tick') is not None for n in _cue+_grace)
                row['non_metric_release_ticks_present']=sum(n.get('release_tick') is not None for n in _cue+_grace)
                row['written_ornaments_summary']=report['written_ornaments']['summary']
                if row['frame_non_metric_overlap'] or row['non_metric_performance_onsets_invented'] or row['non_metric_release_ticks_present']:
                    raise SystemExit(f"Non-metric cue/grace leak in {label}: "
                        f"frames={row['frame_non_metric_overlap']} invented_performance="
                        f"{row['non_metric_performance_onsets_invented']} releases={row['non_metric_release_ticks_present']}")
                row['symbols']=summarize_symbols(symbols)
                row['jazz_idioms']=summarize_jazz_idioms(jazz_idiom_context(report['score'],symbols))
                # Preserve written phase and turnaround alternatives in the existing musical run.
                row['written_harmony']=summarize_written_harmony(written)
                # Adjacent written respellings: same key, singleton line,
                # distinct contiguous attacks (tied continuations and
                # same-event reattacks excluded upstream). The per-source
                # summary and bounded examples are copied verbatim so a
                # zero is visible here, never inferred from absence.
                row['adjacent_respelling']={
                  'evidence_status':'executed',
                  'count':written['adjacent_respelling_summary']['count'],
                  'same_registered_multiset_count':
                      written['adjacent_respelling_summary']['same_registered_multiset_count'],
                  'examples':written['adjacent_respelling_summary']['examples'],
                  'functional_reinterpretation':'not_established'}
                # Chromatic candidates followed in writing (H27 follow-up):
                # german/enharmonic coexistence on the same keys and the
                # common-tone diminished neighbor three-frame evidence.
                # Enharmonic equivalence never certifies a spelling or a
                # function; unavailable neighbor legs stay explicit.
                wsum=row['written_harmony']
                row['german_enharmonic_coexistence']={
                  'evidence_status':'executed',
                  'count':wsum.get('german_enharmonic_coexistence_count',0),
                  'examples':wsum.get('german_enharmonic_coexistence_examples',[]),
                  'written_spelling_certified':False,
                  'harmonic_function':'not_established'}
                row['common_tone_diminished_neighbor']={
                  'evidence_status':'executed',
                  'count':wsum.get('common_tone_diminished_neighbor_count',0),
                  'line_leg_status_counts':
                      wsum.get('common_tone_diminished_neighbor_line_leg_status_counts',{}),
                  'examples':wsum.get('common_tone_diminished_neighbor_examples',[]),
                  'written_spelling_certified':False,
                  'harmonic_function':'not_established'}
                deferred_rootless=[]
                for rd in written['rootless_dominant_readings']:
                    for g in rd['guide_motion']:
                        dm=g.get('deferred_motion') or {}
                        if dm.get('status')!='deferred':continue
                        deferred_rootless.append({'span_ticks':rd['span_ticks'],'frame_index':rd['frame_index'],
                          'candidate_root_pc':rd['candidate']['root_pc'],'relative_pc':g['relative_pc'],
                          'source_note_id':dm['source_note_id'],'destination_note_id':dm['destination_note_id'],
                          'source_span_ticks':dm['source_span_ticks'],'destination_span_ticks':dm['destination_span_ticks'],
                          'intermediate_frame_indices':dm['intermediate_frame_indices'],
                          'written_interval':dm['written_interval'],'concert_interval':dm['concert_interval']})
                row['deferred_rootless_examples']=deferred_rootless[:3]
                # Declared-shell confrontation: same-part/staff written
                # slices only; insufficient melodic tranches are cited
                # as insufficient, never as certified rootless shells.
                idiom_rows=jazz_idiom_context(report['score'],symbols)
                hierarchy_rows=hierarchy_context(report['score'],symbols)
                shell_rows=confront_declared_shells(
                    symbols,{n['id']:n for n in report['score']['notes']},
                    idiom_rows=idiom_rows,hierarchy_rows=hierarchy_rows)
                shell_summary=summarize_declared_shell_confrontation(shell_rows)
                row['declared_shell_confrontation']={
                    k:shell_summary[k] for k in (
                        'tranche_count','simultaneous_written_guide_tranche_count',
                        'insufficient_guide_tranche_count',
                        'insufficient_tranches_are_certified_rootless_shells',
                        'hypothesis_guide_status_counts',
                        'hypothesis_tranches_with_contradiction',
                        'hypothesis_tranches_fully_compatible',
                        'idiom_link_count','hierarchy_link_count',
                        'readings_with_idiom_link','readings_with_hierarchy_link',
                        'all_root_sounding_false',
                        'all_harmonic_function_not_established','midi_spelling_inferred')}
                row['declared_shell_examples']=shell_summary['examples']
                ds=[]
                for d in written['dominant_readings']:
                    if d['written_core_status']!='compatible_written_core':continue
                    for n in d['notes']:
                        if 'alteration_hypotheses' not in n:continue
                        ds.append({'span_ticks':d['span_ticks'],'frame_index':d['frame_index'],
                          'root':d['root_concert_pitch'],'note':n['concert_pitch'],'role':n['role'],
                          'motion':n['next_contiguous_line_motion']['concert_interval'] if n['next_contiguous_line_motion'] else None})
                row['compatible_core_alteration_counts']=dict(Counter(d['role'] or 'unrecognized' for d in ds))
                # Written altered tensions on a simultaneous compatible
                # written core, any bass position. (4,6) flat_fifth and
                # (3,6) sharp_eleventh are separate roles and coordinates;
                # a witness is complete only with its following interval.
                wsummary=summarize_alteration_witnesses(written_alteration_witnesses(report))
                row['written_alteration_witnesses']=wsummary
                for key,prefix in [('flat_fifth_written','flat_fifth'),('sharp_eleventh_written','sharp_eleventh')]:
                    row[key]={'evidence_status':'executed',
                      'count':wsummary[prefix+'_written_count'],
                      'complete_count':wsummary[prefix+'_complete_count'],
                      'witnesses':wsummary[prefix+'_witnesses'],
                      'complete_witnesses':wsummary[prefix+'_complete_witnesses']}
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
                      ('declared_harmony_symbols','written_harmonic_evidence','declared_jazz_idioms','declared_harmonic_hierarchy','declared_resolution_evidence','declared_rootless_shell_confrontation')]
                row['status']='executed'
        except Exception as e:
            row.update(status='abstained',reason=type(e).__name__+': '+str(e),refusal_family=refusal_family(e))
            if label in TARGETED_GRID_CASES:row['targeted_measure_grid_case']=True
            _reason=str(e)
            row['abstention_motif']=('non_aligned_measure_extent' if row.get('refusal_family')=='non_aligned_measure_extent' else
                'chord_anchor' if 'chord_anchor' in _reason else
                'cue' if 'cue' in _reason.lower() else 'other')
            row['cue_notes']=None;row['grace_notes']=None
            row['non_metric_counts']={'cue':None,'grace':None,'status':'not_read_abstained'}
            if raw is not None:
                try:
                    _root=ET.fromstring(raw)
                    row['raw_cue_elements']=len(_root.findall('.//cue'));row['raw_grace_elements']=len(_root.findall('.//grace'))
                except Exception:
                    row['raw_cue_elements']=None;row['raw_grace_elements']=None
            else:
                row['raw_cue_elements']=None;row['raw_grace_elements']=None
            validity_code=PINNED_VALIDITY_REASON_CODES.get(label)
            if validity_code=='invalid_midi_declaration' and 'Invalid MusicXML MIDI declaration' not in str(e):
                validity_code=None
            if validity_code=='malformed_musicxml' and not isinstance(e,ET.ParseError):
                validity_code=None
            if validity_code:
                row['reason_code']=validity_code
                row.setdefault('source_url',getattr(e,'source_url',
                    f'https://raw.githubusercontent.com/{repo}/{revision}/{quote(path)}'))
                if getattr(e,'source_archive_sha256',None):
                    row['source_archive_sha256']=e.source_archive_sha256
                for key in ('raw_symbol_count','symbols','written_attacks'):
                    row.pop(key,None)
            # Explicit zero per source, without claiming an established
            # absence: no witness could be read from an abstained source.
            for key in ('flat_fifth_written','sharp_eleventh_written'):
                row[key]={'evidence_status':'abstained_no_witness_established','count':0,
                  'complete_count':0,'witnesses':[],'complete_witnesses':[]}
            row['written_alteration_witnesses']={'witness_count':0,
              'role_coordinate_counts':{'flat_fifth@(4,6)':0,'sharp_eleventh@(3,6)':0},
              'flat_fifth_written_count':0,'flat_fifth_complete_count':0,
              'flat_fifth_witnesses':[],'flat_fifth_complete_witnesses':[],
              'sharp_eleventh_written_count':0,'sharp_eleventh_complete_count':0,
              'sharp_eleventh_witnesses':[],'sharp_eleventh_complete_witnesses':[],
              'complete_voicing_without_simultaneous_written_core':0}
            # Explicit zero for a source that could not be read: no
            # witness established, never an established absence.
            row['adjacent_respelling']={'evidence_status':'abstained_no_witness_established',
              'count':0,'same_registered_multiset_count':0,'examples':[],
              'functional_reinterpretation':'not_established'}
            row['german_enharmonic_coexistence']={
              'evidence_status':'abstained_no_witness_established','count':0,
              'examples':[],'written_spelling_certified':False,
              'harmonic_function':'not_established'}
            row['common_tone_diminished_neighbor']={
              'evidence_status':'abstained_no_witness_established','count':0,
              'line_leg_status_counts':{},'examples':[],
              'written_spelling_certified':False,
              'harmonic_function':'not_established'}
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
    # Cross-source degree-operation attestation: add/alter/subtract kept
    # distinct, with the pinned fingerprints named. An empty operation
    # type is published as an explicit absence, never filled from a
    # declaration alone; unsupported symbols stay literal with reasons.
    executed=[r for r in results if r['status']=='executed']
    attestation={'pinned_sources':[{'id':r['id'],'status':r['status'],'source_blob':r['source_blob'],
        'source_revision':r['source_revision'],'source_path':r['source_path'],'source_repository':r['source_repository'],
        **({'reason_code':r['reason_code']} if r.get('reason_code') else {})}
        for r in results],
      'pinned_source_count':len(results),'executed_source_count':len(executed),
      'abstained_source_ids':[r['id'] for r in results if r['status']!='executed'],
      'declaration_status_totals':dict(Counter(s for r in executed
        for s,c in r['symbols']['declaration_status_counts'].items() for _ in range(c))),
      'degree_operation_counts':{t:sum(r['symbols']['degree_operation_counts'].get(t,0) for r in executed)
        for t in ('add','alter','subtract')},
      'operation_example_source_ids_by_type':{t:[r['id'] for r in executed
        if r['symbols']['operation_examples_by_type'].get(t)] for t in ('add','alter','subtract')},
      'unsupported_reason_totals':dict(Counter(reason for r in executed
        for reason,c in r['symbols']['unsupported_reason_counts'].items() for _ in range(c))),
      'cue_note_count_executed':sum(r.get('cue_notes') or 0 for r in executed),
      'grace_note_count_executed':sum(r.get('grace_notes') or 0 for r in executed),
      'frame_non_metric_overlap_total':sum(r.get('frame_non_metric_overlap') or 0 for r in executed),
      'non_metric_performance_onsets_invented_total':sum(r.get('non_metric_performance_onsets_invented') or 0 for r in executed),
      'abstention_motif_counts':dict(Counter(r.get('abstention_motif','other') for r in results if r['status']!='executed')),
      'abstained_by_motif':{m:[r['id'] for r in results if r['status']!='executed' and r.get('abstention_motif')==m]
        for m in ('cue','chord_anchor','non_aligned_measure_extent','other')},
      'cue_grace_chord_anchor_sources':[{'id':r['id'],'status':r['status'],
        'abstention_motif':r.get('abstention_motif'),'refusal_family':r.get('refusal_family'),'reason':r.get('reason'),
        'cue_notes':r.get('cue_notes'),'grace_notes':r.get('grace_notes'),
        'raw_cue_elements':r.get('raw_cue_elements'),'raw_grace_elements':r.get('raw_grace_elements'),
        'frames':r.get('frames'),'frame_non_metric_overlap':r.get('frame_non_metric_overlap')}
        for r in results if r['id'] in ('beethoven18-2','mozart458-2','schubert-lindenbaum')],
      'pitch_deduced_from_declaration_only':False,'midi_spelling_inferred':False,
      'refusal_family_counts':dict(Counter(r.get('refusal_family') for r in results if r['status']!='executed')),
      'measure_grid_cases':[{'id':r['id'],'status':r['status'],'refusal_family':r.get('refusal_family'),
          'reason':r.get('reason'),
          'measure_count':(r.get('measure_grid') or {}).get('measure_count'),
          'meter_extent_status_counts':(r.get('measure_grid') or {}).get('meter_extent_status_counts'),
          'explicit_nonaligned_measures':(r.get('measure_grid') or {}).get('explicit_nonaligned_measures'),
          'intra_measure_attribute_change_count':(r.get('measure_grid') or {}).get('intra_measure_attribute_change_count'),
          'intra_measure_clef_declaration_count':(r.get('measure_grid') or {}).get('intra_measure_clef_declaration_count'),
          'intra_measure_time_declaration_count':(r.get('measure_grid') or {}).get('intra_measure_time_declaration_count'),
          'cue_note_count':(r.get('measure_grid') or {}).get('cue_note_count')}
        for r in results if r['id'] in TARGETED_GRID_CASES]}
    print('DEGREE_OPERATION_ATTESTATION '+json.dumps(attestation,ensure_ascii=False),flush=True)
    (out/'degree-operation-attestation.json').write_text(json.dumps(attestation,ensure_ascii=False,indent=2))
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
    # Original pedagogical paired versions (declared originals in memory,
    # never a work reproduced): two independently sourced grids explicitly
    # paired by the caller and transposed relative to the first.  Version A
    # (C) vs version B (G, +7): bars 2 and 10 are reharmonized in root
    # (C7->F7 in bar 2; G7->C7 in bar 10, both whole-bar).  A shortened
    # second version must abstain as a named partial comparison, never as an
    # assumed identity.  The common compositional intent stays
    # not_established in every comparison.
    def contexts(chords, measures=None, beats=None):
        n=len(chords)
        entry={'meter':{'numerator':4,'denominator':4},
               'measures':measures or list(range(1,n+1)),
               'beats':beats or [1]*n,'chords':chords}
        score,symbols=jht_grid(entry)
        return jazz_idiom_context(score,symbols,source='original_pedagogical_paired_versions')
    def window(rows,kind):
        found=[r for r in rows if r['kind']==kind]
        return found[0] if found else None
    grid_a=['C7','C7','C7','C7','F7','F7','C7','C7','G7','G7','C7','G7']
    grid_b=['G7','D7','G7','G7','C7','C7','G7','G7','D7','G7','G7','D7']
    rows_a=contexts(grid_a); rows_b=contexts(grid_b)
    wa=window(rows_a,'twelve_bar_blues_backbone_candidate')
    wb=window(rows_b,'twelve_bar_blues_backbone_candidate')
    paired_cases=[]
    if wa is not None and wb is not None:
        comp=compare_blues_windows(wa,wb,pairing={
            'pairing_mode':'independent_paired_versions',
            'pairing_id':'original-pedagogical-twelve-bar-pair',
            'basis':'caller-declared same twelve-bar grid, second version transposed +7 pc'})
        paired_cases.append({'id':'original_paired_twelve_bar','status':'executed',
            'tonic_displacement_pc':comp['tonic_displacement_pc'],
            'counts':comp['counts'],'comparison_scope':comp['comparison_scope'],
            'changed_bars':[{'bar':c['bar'],'classification':c['classification']}
                             for c in comp['changed_bars']],
            'same_compositional_intent':comp['same_compositional_intent']})
    else:
        paired_cases.append({'id':'original_paired_twelve_bar','status':'abstained',
            'reason':'twelve-bar window missing in a declared original grid'})
    # Rhythm-only neighbour: same anchor sequence in bar 10, moved internal
    # boundary only (A: F7@1->G7@2; B: C7@1->D7@3, transposed +7).  Entry lists
    # are (chord, measure, beat); every measure keeps a beat-1 chord.
    grid_a_rhythm=[('C7',1,1),('C7',2,1),('C7',3,1),('C7',4,1),('F7',5,1),('F7',6,1),
                   ('C7',7,1),('C7',8,1),('G7',9,1),('F7',10,1),('G7',10,2),
                   ('C7',11,1),('G7',12,1)]
    grid_b_rhythm=[('G7',1,1),('G7',2,1),('G7',3,1),('G7',4,1),('C7',5,1),('C7',6,1),
                   ('G7',7,1),('G7',8,1),('D7',9,1),('C7',10,1),('D7',10,3),
                   ('G7',11,1),('D7',12,1)]
    def context_entries(entries):
        entry={'meter':{'numerator':4,'denominator':4},
               'measures':[m for _,m,_ in entries],'beats':[b for _,_,b in entries],
               'chords':[c for c,_,_ in entries]}
        score,symbols=jht_grid(entry)
        return jazz_idiom_context(score,symbols,source='original_pedagogical_paired_versions')
    wra=window(context_entries(grid_a_rhythm),'twelve_bar_blues_backbone_candidate')
    wbr=window(context_entries(grid_b_rhythm),'twelve_bar_blues_backbone_candidate')
    if wra is not None and wbr is not None:
        comp_r=compare_blues_windows(wra,wbr,pairing={
            'pairing_mode':'independent_paired_versions',
            'pairing_id':'original-pedagogical-twelve-bar-rhythm-pair',
            'basis':'caller-declared same grid, bar 10 boundary moved only'})
        paired_cases.append({'id':'original_paired_twelve_bar_rhythm_only','status':'executed',
            'counts':comp_r['counts'],
            'changed_bars':[{'bar':c['bar'],'classification':c['classification']}
                             for c in comp_r['changed_bars']]})
    else:
        paired_cases.append({'id':'original_paired_twelve_bar_rhythm_only',
            'status':'abstained','reason':'twelve-bar window missing'})
    # Partial: the second version is named one bar short; the comparison must
    # abstain as partial_missing_bar, not assume the missing bar is unchanged.
    if wa is not None and wb is not None:
        wb_short=dict(wb,bars=wb['bars'][:-1],
                      measure_indices=wb['measure_indices'][:-1])
        comp_p=compare_blues_windows(wa,wb_short,pairing={
            'pairing_mode':'independent_paired_versions',
            'pairing_id':'original-pedagogical-twelve-bar-partial',
            'basis':'caller-declared pair, second version one bar short'})
        paired_cases.append({'id':'original_paired_twelve_bar_partial','status':'executed',
            'comparison_scope':comp_p['comparison_scope'],
            'comparison_complete':comp_p['comparison_complete'],
            'missing_bars':comp_p['missing_bars'],
            'counts':comp_p['counts'],
            'unchanged_bar_count':comp_p['unchanged_bar_count']})
    else:
        paired_cases.append({'id':'original_paired_twelve_bar_partial',
            'status':'abstained','reason':'twelve-bar window missing'})
    print('ORIGINAL_PAIRED_VERSIONS '+json.dumps(paired_cases,ensure_ascii=False),flush=True)
    (out/'original-paired-versions.json').write_text(json.dumps(paired_cases,ensure_ascii=False,indent=2))
    by_id={p['id']:p for p in paired_cases}
    main_pair=by_id.get('original_paired_twelve_bar',{})
    if main_pair.get('status')!='executed' or main_pair.get('counts',{}).get('transformed_root_or_quality')!=2:
        raise SystemExit('Paired twelve-bar classifications missing')
    rhythm_pair=by_id.get('original_paired_twelve_bar_rhythm_only',{})
    if rhythm_pair.get('status')!='executed' or rhythm_pair.get('counts',{}).get('transformed_harmonic_rhythm_only')!=1:
        raise SystemExit('Paired rhythm-only classification missing')
    partial_pair=by_id.get('original_paired_twelve_bar_partial',{})
    if partial_pair.get('comparison_scope')!='partial_missing_bar' or partial_pair.get('comparison_complete') is not False:
        raise SystemExit('Partial comparison not named')
    # Original pedagogical declared deferred trajectories (in-memory original,
    # never a reproduced work): G7 -> C with the leading tone B4 retained in
    # the first C frame, then resolving to C5 in the next contiguous frame
    # on the same singleton line. Counters must abstain explicitly: another
    # pitch change is other_motion, a destination symbol ending on the
    # retained pitch is constant_pitch, and a non-singleton destination
    # frame is unavailable_line. Immediate status stays retained_pitch.
    from anamu_analysis.declared_resolution import declared_resolution_context, summarize_declared_resolutions
    from anamu_analysis.jazz_grid_io import decode_jht_symbol
    from anamu_analysis.pitch_coordinates import pitch_coordinates
    def declared_case(dest_note, dest_member, c_end=5760, extra_dest_note=None):
        line='part:P1:staff:1:voice:1'
        def note(nid,diatonic,key):
            p=pitch_coordinates(diatonic,key)
            return {'id':nid,'line':line,'written_pitch':p,'concert_pitch':p}
        def cmp(nid,diatonic,key,status):
            p=pitch_coordinates(diatonic,key)
            return {'note_id':nid,'written_pitch':p,'concert_pitch':p,'status':status}
        notes=[note('orig:n0',34,71),note('orig:n1',34,71),dest_note]
        extra=None
        if extra_dest_note is not None:
            notes.append(extra_dest_note);extra=cmp(extra_dest_note['id'],extra_dest_note['written_pitch']['diatonic'],
                extra_dest_note['written_pitch']['key'],'outside_declared_collection')
        f1_notes=[cmp('orig:n1',34,71,'outside_declared_collection')]
        if extra is not None:f1_notes.append(extra)
        score={'notes':notes,'end_tick':5760}
        c_frames=[{'frame_index':1,'span_ticks':[1920,2880],'notes':f1_notes}]
        if c_end>2880:
            c_frames.append({'frame_index':2,'span_ticks':[2880,min(c_end,3840)],
              'notes':[cmp(dest_note['id'],dest_note['written_pitch']['diatonic'],
                dest_note['written_pitch']['key'],dest_member)]})
        symbols=[
          {'direction_index':0,'part':'P1','staff':'1','span_ticks':[0,1920],
           'simultaneous_declaration_alternatives':1,'declaration':decode_jht_symbol('G7'),
           'frame_comparisons':[{'frame_index':0,'span_ticks':[0,1920],
             'notes':[cmp('orig:n0',34,71,'written_member')]}]},
          {'direction_index':1,'part':'P1','staff':'1','span_ticks':[1920,c_end],
           'simultaneous_declaration_alternatives':1,'declaration':decode_jht_symbol('C'),
           'frame_comparisons':c_frames}]
        rows=declared_resolution_context(score,symbols)
        motions=[m for r in rows for m in r['motions']]
        return rows,motions
    def pitch_note(nid,diatonic,key):
        p=pitch_coordinates(diatonic,key)
        return {'id':nid,'line':'part:P1:staff:1:voice:1','written_pitch':p,'concert_pitch':p}
    deferred_cases=[]
    def record_case(cid,rows,motions):
        summary=summarize_declared_resolutions(rows)
        dm=motions[0].get('deferred_motion') if motions else None
        deferred_cases.append({'id':cid,'status':'executed' if motions else 'abstained',
          'immediate_status':motions[0]['status'] if motions else None,
          'deferred_status':dm['status'] if dm else None,'deferred_reason':dm['reason'] if dm else None,
          'timing':dm['timing'] if dm else None,
          'source_note_id':dm['source_note_id'] if dm else None,
          'destination_note_id':dm['destination_note_id'] if dm else None,
          'source_span_ticks':dm['source_span_ticks'] if dm else None,
          'destination_span_ticks':dm['destination_span_ticks'] if dm else None,
          'intermediate_frame_indices':dm['intermediate_frame_indices'] if dm else None,
          'written_interval':dm['written_interval'] if dm else None,
          'concert_interval':dm['concert_interval'] if dm else None,
          'motion_status_counts':summary['motion_status_counts'],
          'deferred_motion_status_counts':summary['deferred_motion_status_counts']})
    rows,motions=declared_case(pitch_note('orig:n2',35,72),'written_member')
    record_case('original_declared_deferred_leading_tone',rows,motions)
    rows,motions=declared_case(pitch_note('orig:n2',37,76),'written_member')
    record_case('counter_declared_deferred_other_motion',rows,motions)
    rows,motions=declared_case(pitch_note('orig:n2',35,72),'written_member',c_end=2880)
    record_case('counter_declared_deferred_symbol_end_constant',rows,motions)
    rows,motions=declared_case(pitch_note('orig:n2',35,72),'written_member',
        extra_dest_note=pitch_note('orig:nx',36,74))
    record_case('counter_declared_deferred_non_singleton',rows,motions)
    print('ORIGINAL_DEFERRED_DECLARED '+json.dumps(deferred_cases,ensure_ascii=False),flush=True)
    (out/'original-deferred-declared.json').write_text(json.dumps(deferred_cases,ensure_ascii=False,indent=2))
    by_def={d['id']:d for d in deferred_cases}
    pos=by_def.get('original_declared_deferred_leading_tone',{})
    if pos.get('deferred_status')!='deferred' or pos.get('intermediate_frame_indices')!=[1] \
            or pos.get('immediate_status')!='retained_pitch':
        raise SystemExit('Original declared deferred witness missing: '+json.dumps(pos,ensure_ascii=False))
    for cid in ('counter_declared_deferred_other_motion','counter_declared_deferred_symbol_end_constant',
                'counter_declared_deferred_non_singleton'):
        if by_def.get(cid,{}).get('deferred_status')=='deferred':
            raise SystemExit('Declared deferred counter-case produced a deferred tendency: '+cid)
    # Original pedagogical declared rootless shells (generated MusicXML
    # written in memory, never a reproduced work): G7 slices whose
    # written guides sound together in the declared part, plus a
    # melodic single-guide counter-case that must stay insufficient
    # and a root-sounding slice that must stay out of the confrontation.
    # Proves the contract mechanics only; pinned repertoire above
    # produced no simultaneous witness, and none is claimed there.
    def shell_note_xml(step,alter,octave,chord=False):
        a=f'<alter>{alter}</alter>' if alter else ''
        ch='<chord/>' if chord else ''
        return (f'<note>{ch}<pitch><step>{step}</step>{a}<octave>{octave}</octave></pitch>'
                f'<duration>1920</duration><voice>1</voice><type>whole</type><staff>1</staff></note>')
    def shell_score(cases):
        measures=[]
        for i,(kind,rstep,ralt,notes) in enumerate(cases,1):
            harm=(f'<harmony><root><root-step>{rstep}</root-step>'
                  +(f'<root-alter>{ralt}</root-alter>' if ralt else '')
                  +f'</root><kind>{kind}</kind></harmony>')
            body=''.join(shell_note_xml(s,a,o,chord=(j>0)) for j,(s,a,o) in enumerate(notes))
            measures.append(f'<measure number="{i}">{harm}{body}</measure>')
        attrs=('<attributes><divisions>480</divisions><key><fifths>0</fifths></key>'
               '<time><beats>4</beats><beat-type>4</beat-type></time><staves>1</staves>'
               '<clef number="1"><sign>G</sign><line>2</line></clef></attributes>')
        measures[0]=measures[0].replace('<harmony>',attrs+'<harmony>',1)
        return ('<?xml version="1.0" encoding="UTF-8"?>\n<score-partwise version="4.0">'
                '<part-list><score-part id="P1"><part-name>Piano</part-name>'
                '<score-instrument id="P1I1"><instrument-name>Piano</instrument-name></score-instrument>'
                '<midi-instrument id="P1I1"><midi-channel>1</midi-channel><midi-program>1</midi-program></midi-instrument>'
                '</score-part></part-list><part id="P1">'+''.join(measures)+'</part></score-partwise>')
    shell_cases_spec=[
      ('original_declared_shell_compatible',['dominant','G',0,[('B',0,3),('F',0,4)]]),
      ('original_declared_shell_contradicted',['dominant','G',0,[('B',0,3),('F',0,4),('E',1,4)]]),
      ('counter_declared_shell_melodic_insufficient',['dominant','G',0,[('B',0,3)]]),
      ('counter_declared_shell_root_sounding',['dominant','G',0,[('G',0,3),('B',0,3),('F',0,4)]]),
      ('original_declared_shell_with_fifth',['dominant','G',0,[('B',0,3),('F',0,4),('D',0,5)]]),
      ('counter_declared_shell_major_control',['major','C',0,[('C',0,4),('E',0,4),('G',0,4)]]),
    ]
    with _run_tempdir('h27-external-written') as _tmp:
        _p=Path(_tmp)/'shell.musicxml'
        _p.write_text(shell_score([c for _,c in shell_cases_spec]),encoding='utf-8')
        _rep=analyze_score_notation(_p)
    _syms=symbol_contexts(_rep)
    _lookup={n['id']:n for n in _rep['score']['notes']}
    _idioms=jazz_idiom_context(_rep['score'],_syms)
    _hier=hierarchy_context(_rep['score'],_syms)
    _shell_rows=confront_declared_shells(_syms,_lookup,idiom_rows=_idioms,hierarchy_rows=_hier)
    _shell_summary=summarize_declared_shell_confrontation(_shell_rows)
    def _pitch_label(p):
        return [p.get('step'),p.get('alter'),p.get('octave'),p.get('key')]
    shell_cases=[]
    # Map confrontation rows back to cases by span: each generated case
    # occupies exactly one 1920-tick measure.  Non-dominant and
    # root-sounding cases emit no row by design (noted below).
    _dominant_spans=[s['span_ticks'] for s in _syms if s['declaration'].get('kind','').startswith('dominant')]
    _by_span={tuple(r['span_ticks']):r for r in _shell_rows}
    for _cid,_spec in shell_cases_spec:
        _idx=[c[0] for c in shell_cases_spec].index(_cid)
        _span=[_idx*1920,(_idx+1)*1920]
        _r=_by_span.get(tuple(_span))
        shell_cases.append({'id':_cid,'status':'executed' if _r is not None else 'not_in_confrontation',
          'span_ticks':_span,
          'shell_status':_r['shell_status'] if _r else None,
          'declared_shell_status':_r['declared_shell_status'] if _r else None,
          'hypothesis_guide_statuses':_r['hypothesis_guide_statuses'] if _r else [],
          'hypotheses':[{'root':_pitch_label(h['hypothetical_root']),'guide_status':h['guide_status'],
                         'matched':h['matched_guide_intervals'],'contradicting':h['contradicting_indices'],
                         'root_sounding':h['root_sounding']}
                        for h in (_r['root_spelling_hypotheses'] if _r else [])],
          'written_guide_note_ids':_r['written_guide_note_ids'] if _r else [],
          'idiom_link_count':len(_r['idiom_links']) if _r else 0,
          'hierarchy_link_count':len(_r['hierarchy_links']) if _r else 0,
          'root_sounding':_r['root_sounding'] if _r else None,
          'harmonic_function':_r['harmonic_function'] if _r else None,
          'classification':_r.get('classification') if _r else None})
    shell_row={'id':'original_declared_rootless_shells','status':'executed',
      'scope':'declared original generated MusicXML in memory; contract mechanics only, never repertoire evidence',
      'summary':{k:_shell_summary[k] for k in (
        'tranche_count','simultaneous_written_guide_tranche_count','insufficient_guide_tranche_count',
        'insufficient_tranches_are_certified_rootless_shells','hypothesis_guide_status_counts',
        'hypothesis_tranches_with_contradiction','hypothesis_tranches_fully_compatible',
        'all_root_sounding_false','all_harmonic_function_not_established','midi_spelling_inferred')},
      'cases':shell_cases,'rows':_shell_rows}
    print('ORIGINAL_DECLARED_SHELLS '+json.dumps(
        {k:shell_row[k] for k in ('id','status','summary','cases')},ensure_ascii=False),flush=True)
    (out/'original-declared-shells.json').write_text(json.dumps(shell_row,ensure_ascii=False,indent=2))
    _by_shell={c['id']:c for c in shell_cases}
    if _by_shell['original_declared_shell_compatible'].get('hypothesis_guide_statuses')!=['compatible_written_guides']:
        raise SystemExit('Declared shell compatible witness missing: '+json.dumps(_by_shell['original_declared_shell_compatible'],ensure_ascii=False))
    if 'contradicted_guide_spelling' not in _by_shell['original_declared_shell_contradicted'].get('hypothesis_guide_statuses',[]):
        raise SystemExit('Declared shell contradicted witness missing: '+json.dumps(_by_shell['original_declared_shell_contradicted'],ensure_ascii=False))
    if _by_shell['counter_declared_shell_melodic_insufficient'].get('shell_status')!='insufficient_simultaneous_guides':
        raise SystemExit('Melodic counter-case not cited insufficient: '+json.dumps(_by_shell['counter_declared_shell_melodic_insufficient'],ensure_ascii=False))
    if _by_shell['counter_declared_shell_root_sounding'].get('status')!='not_in_confrontation':
        raise SystemExit('Root-sounding slice entered the rootless confrontation')
    if _shell_summary['insufficient_tranches_are_certified_rootless_shells'] is not False \
            or not _shell_summary['all_root_sounding_false'] \
            or not _shell_summary['all_harmonic_function_not_established']:
        raise SystemExit('Declared shell invariants violated')
if __name__=='__main__':main()
