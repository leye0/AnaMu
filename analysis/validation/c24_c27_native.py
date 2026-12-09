"""Musical execution on Schoenberg, Bartok, Renaissance and Bach sources."""
from pathlib import Path
from tempfile import TemporaryDirectory
from urllib.request import urlopen
from hashlib import sha1
from zipfile import ZipFile
import xml.etree.ElementTree as ET
import json,subprocess

def emit(x):print(json.dumps(x,ensure_ascii=False),flush=True)
def verify(path,sha):
    data=path.read_bytes()
    if sha1(f'blob {len(data)}\0'.encode()+data).hexdigest()!=sha:raise ValueError(f'Blob mismatch: {path}')
def fetch(root,repo,rev,name,sha):
    path=root/Path(name).name
    path.write_bytes(urlopen(f'https://raw.githubusercontent.com/{repo}/{rev}/{name}',timeout=45).read())
    verify(path,sha);return path
def run(root,label,args,required=True):
    out=root/label
    p=subprocess.run(['anamu-analyze',*map(str,args),'--out',str(out)],capture_output=True,text=True)
    emit(dict(case=label,returncode=p.returncode,stderr=p.stderr[-2200:]))
    if p.returncode:
        if required:raise RuntimeError(p.stderr)
        return None
    return json.loads((out/'report.json').read_text())
def summarize(label,h):
    if h['status']!='observed':emit(dict(case=label,status=h['status'],reason=h.get('reason')));return
    im=h['imitation'];mobile=h.get('mobile_clock_comparison')
    emit(dict(case=label,status=h['status'],summary=h['summary'],layers=h['layer_count'],
        max_layers=h['maximum_active_layers'],max_cluster=h['maximum_registered_cluster'],
        micropolyphony=h['micropolyphony_verdict'],imitation={k:v for k,v in im.items() if k!='relations'},
        mobile=[{k:v for k,v in a.items() if k!='conflicts'} for a in mobile['alternatives']] if mobile else None,
        cluster_example=next((x for x in h['frames'] if x['contiguous_registered_clusters']),None),
        nonunit_example=next((x for x in im.get('relations',[]) if x['time_scale']!=[1,1]),None)))
emit(dict(checkout=subprocess.check_output(['git','rev-parse','HEAD'],text=True).strip()))
with TemporaryDirectory() as tmp:
    root=Path(tmp)
    for n,sha in [('movement2.mxl','8aabc018baf008a81231aad3ebfb2d67548d6857'),
                  ('movement6.mxl','93155fec1dc93d38b232682c6d82394c95782267')]:
        mxl=fetch(root,'cuthbertLab/music21','40e95ae567fe8b8e35317447dc74d5cdbb2fb83d',
                  'music21/corpus/schoenberg/opus19/'+n,sha)
        with ZipFile(mxl) as z:
            manifest=ET.fromstring(z.read('META-INF/container.xml'))
            entry=next(e for e in manifest.iter() if e.tag.split('}')[-1]=='rootfile').attrib['full-path']
            xml=root/(n+'.musicxml');xml.write_bytes(z.read(entry))
        doc=ET.parse(xml).getroot()
        for part in doc.findall('part'):
            for m in part.findall('measure'):
                cursor=0;extent=0;div=None;mid=[]
                for el in m:
                    if el.tag=='attributes':
                        if cursor or extent:mid.append(dict(cursor=cursor,extent=extent,children=[c.tag for c in el],xml=ET.tostring(el,encoding='unicode')[:1000]))
                        if el.find('divisions') is not None:div=el.findtext('divisions')
                    elif el.tag in ('backup','forward','note'):
                        d=int(el.findtext('duration','0'))
                        if el.tag=='backup':cursor-=d
                        elif el.tag=='forward' or el.find('chord') is None:cursor+=d;extent=max(extent,cursor)
                if mid or m.attrib.get('number')=='1':emit(dict(case='xml_diagnostic_'+n,part=part.attrib['id'],measure=m.attrib,extent=extent,divisions=div,mid=mid))
        label='schoenberg19_'+n
        r=run(root,label,['score-notation',xml],required=False)
        if r:
            summarize(label,r['posttonal_counterpoint'])
            emit(dict(case=label,written_notes=len(r['score']['notes']),counterpoint=r['counterpoint_correspondence']['status']))
    path=fetch(root,'timburgess/bartok-mikrokosmos','1cd0ee500b4c43d73f0573a0d0de1300bd5c2e0e',
        'Mikrokosmos-22-Imitation_and_Counterpoint/Mikrokosmos-22.midi','3f67f5a557fbf222372bd418c9bbfb1727f861ba')
    r=run(root,'bartok22',['posttonal-study',path,'--format','midi']);summarize('bartok22',r)
    from anamu_analysis.midi_io import read_midi
    for label,path,sha in [
        ('CP350',Path('docs/courses/berklee/CP-350/exemple.mid'),'44963f3d1cfd84cec99b393028b1d1c67383dda8'),
        ('CP210',Path('docs/courses/berklee/CP-210/exemple.mid'),'55f54ca500c3b28ce9813bb41a83b3a24061d54b'),
        ('percussion',Path('docs/courses/berklee/CM-343/peaux-en-relais.mid'),'1161aa80490d41bee0997a96032a3dc73cf59350')]:
        verify(path,sha)
        args=['posttonal-study',path,'--format','midi']
        if label=='CP350':
            data=read_midi(path,'gm1')
            lines=sorted({f"track:{n['track']}:channel:{n['channel']}" for n in data['notes'] if n['channel']!=9})
            spec=root/'mobile.json';spec.write_text(json.dumps(dict(offsets_ticks_by_line={lines[1]:[0,120,240,480]},forbidden_interval_classes=[1,6])))
            args+=['--mobile-spec',spec]
        r=run(root,label,args);summarize(label,r)
    # Audit complete historical scores, not merely extracted favorable excerpts.
    for label,repo,rev,name,sha in [
      ('obrecht','josquin-research-project/jrp-scores','6f362fbd4af3fb91e158f186957bb83a50961e97','Obr/Obr2018-Mille_quingentis__Requiem.krn','3aaa63b9544f0adbe9eb04b8f48636fba765d0c8'),
      ('josquin','josquin-research-project/jrp-scores','6f362fbd4af3fb91e158f186957bb83a50961e97','Jos/Jos0603e-Missa_Lhomme_arme_super_voces_musicales-Agnus.krn','fb3fec13bbe9a797aced92863412eef79d97b70e'),
      ('bach846','humdrum-tools/bach-wtc-fugues','5095752e0503c63663f28f4b8d21a5b6ea081a08','kern/wtc1f01.krn','3070752d4acc73f654f21e44ce11b4c9831e07b9')]:
        path=fetch(root,repo,rev,name,sha)
        r=run(root,label,['score-counterpoint',path]);s=r['summary']
        emit(dict(case=label,attacks=sum(len(ns) for ns in r['score']['spines'].values()),end_tick=r['score']['end_tick'],
                  summary={k:s[k] for k in ('pair_states','dissonance_episodes','complete_piece_analysis')},
                  observed=[dict(kind=o['kind'],summary=o['observed']) for o in r['observations']
                            if o['kind'] in ('written_four_phase_suspensions','written_section_proportional_and_modal_evidence')]))
    # Full MIDI engine includes its curated concept plan and detector abstentions.
    r=run(root,'full_CP350',['analyse','docs/courses/berklee/CP-350/exemple.mid','--midi-profile','gm1'])
    emit(dict(case='full_CP350',concept_states=r['summary']['concept_states'],observations=r['summary']['observations'],
        complete_piece_analysis=r['summary']['complete_piece_analysis'],posttonal_count=sum(o['kind']=='posttonal_layer_context' for o in r['observations']),
        detector_states={k:sum(x['status']==k for x in r['detector_execution']) for k in set(x['status'] for x in r['detector_execution'])}))
