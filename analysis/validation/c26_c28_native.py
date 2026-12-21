"""Execute the native realization comparator on extant MIDI and written music."""
from pathlib import Path
from hashlib import sha1
from urllib.request import urlopen
from tempfile import TemporaryDirectory
import json,subprocess
from anamu_analysis.compact_report import read_report_value
from anamu_analysis.run_workspace import run_tempdir as _run_tempdir
from anamu_analysis.midi_io import read_midi
from anamu_analysis.texture_relations import layer_id

def verify(path,digest):
    data=path.read_bytes()
    if sha1(b'blob '+str(len(data)).encode()+b'\0'+data).hexdigest()!=digest:
        raise ValueError('source blob mismatch: '+str(path))
def emit(x):print(json.dumps(x,ensure_ascii=False),flush=True)
def compact(g):
    r={k:v for k,v in g.items() if k not in ('evidence','other_readings','other_arrivals','matching_nonqualifying')}
    e=g['evidence'];kind=g['kind']
    if kind=='motif' and isinstance(e,dict):
        rw=e['non_strict'];r.update(exact_count=len(e['exact_affine']),
            rewrite_status=rw.get('status') if rw else None,
            rewrite_counts=rw.get('relation_counts') if rw else None,
            accepted_exact_count=e['accepted_exact_count'],accepted_rewrite_count=e['accepted_rewrite_count'],
            exact_example=e['exact_affine'][0] if e['exact_affine'] else None,
            rewrite_example=next(({'kind':x['kind'],'anchor_count':x['anchor_count'],
                 'reference_ids':x['reference_note_ids'],'response_ids':x['response_note_ids'],
                 'pitch_jointures':x['pitch_jointure_count'],'edit_count':x['date_grid_edit_count']}
                 for x in rw.get('relations',[]) if x['date_grid_edit_count'] or x['pitch_jointure_count']),None) if rw else None)
    elif kind=='modal_rotation':
        r['evidence']=[{k:x[k] for k in ('center_pc','mode_rotation','outside_attack_count','terminal_support_note_ids')} for x in e]
        r['other_rotations']=[{'pc':x['center_pc'],'mode':x['mode_rotation'],'terminal':len(x['terminal_support_note_ids'])} for x in g['other_readings']]
    elif kind=='proportional_prefix':
        r['evidence']=[{k:x[k] for k in ('duration_scale','matched_ranks','total_attacks','terminal_duration_exception_only','duration_deviations')} for x in e]
        r['other_ratios']=[x['duration_scale'] for x in g['other_readings']]
    elif kind=='tonal_arrival':
        r['matches']=len(e);r['other_arrivals']=len(g['other_arrivals'])
    elif kind=='style_rule':
        r['checks']=[{k:v for k,v in x.items() if k!='witness'} for x in e][:8]
    else:r['evidence']=e
    return r
def run(case,spec,root):
    p=root/(case+'.json');p.write_text(json.dumps(spec))
    out=root/case
    proc=subprocess.run(['anamu-analyze','counterpoint-compare',str(p),'--out',str(out)],capture_output=True,text=True)
    if proc.returncode:raise RuntimeError(proc.stderr)
    r=read_report_value(out/'report.json')
    emit({'case':case,'cli':json.loads(proc.stdout),'realizations':[
        {'id':x['id'],'status':x['status'],'reason':x.get('reason'),'goals':[compact(g) for g in x['goals']]}
        for x in r['realizations']],'comparisons':r['comparisons']})
def candidate(id,path,form,span,c,m,texture=None):
    return dict(id=id,path=str(path),format=form,span_ticks=span,cantus=c,mobile=m,
        **({'texture_lines':texture} if texture else {}))
emit({'checkout':subprocess.check_output(['git','rev-parse','HEAD'],text=True).strip()})
with _run_tempdir('c26-c28') as tmp:
    root=Path(tmp)
    path=Path('docs/courses/mcgill/MUTH-150/exemple.mid').resolve()
    verify(path,'10b92adfd8f3dbf41b134e7ac860c9526e2f4627')
    f=read_midi(path,'gm1')
    by={n['channel']:layer_id(n) for n in f['notes']}
    span=[0,max(n['release_tick'] for n in f['notes'])]
    run('fixed_cantus_midi',{'candidates':[candidate('voice_'+str(i),path,'midi',span,by[3],by[i]) for i in (0,1,2)],
      'intent':{'profile':'first_species','profile_options':{'require_equal_releases':True,'require_contiguous':True,'max_ambitus':12,'max_leap':7,
                'motion_constraints':['avoid_exact_fifths','avoid_exact_octaves'],'require_clausula':True},
        'goals':[{'id':'closing','kind':'style_rule','rule':'closing'},
                 {'id':'consonance','kind':'style_rule','rule':'vertical_consonance'},
                 {'id':'clausula','kind':'style_rule','rule':'terminal_clausula'},
                 {'id':'closure','kind':'scope_closure','lines':'pair'}]}},root)
    run('harmonic_context_midi',{'candidates':[candidate('pair_only',path,'midi',span,by[3],by[1]),
       candidate('full_texture',path,'midi',span,by[3],by[1],list(by.values()))],
       'intent':{'profile':'first_species','profile_options':{'require_clausula':True},
        'goals':[{'id':'clausula','kind':'style_rule','rule':'terminal_clausula'},
                 {'id':'cadence_C','kind':'tonal_arrival','pc':0,'terminal':True},
                 {'id':'bass_C','kind':'terminal_bass','pc':0},
                 {'id':'closure','kind':'scope_closure'}]}},root)
    path=root/'agnus.krn'
    path.write_bytes(urlopen('https://raw.githubusercontent.com/josquin-research-project/jrp-scores/6f362fbd4af3fb91e158f186957bb83a50961e97/Jos/Jos0603e-Missa_Lhomme_arme_super_voces_musicales-Agnus.krn',timeout=30).read())
    verify(path,'fb3fec13bbe9a797aced92863412eef79d97b70e')
    texture=['spine:1','spine:3','spine:4']
    run('canon_written',{'candidates':[candidate('altus',path,'kern',[201600,297600],'spine:4','spine:3',texture),
        candidate('bassus',path,'kern',[201600,297600],'spine:4','spine:1',texture)],
      'intent':{'profile':'florid','profile_options':{'max_leap':7,'motion_constraints':['avoid_exact_fifths']},
       'goals':[{'id':'ratio_three','kind':'proportional_prefix','duration_scale':[3,1],'minimum_attacks':4},
         {'id':'ratio_three_halves','kind':'proportional_prefix','duration_scale':[3,2],'allow_terminal_duration_exception':True},
         {'id':'dorien','kind':'modal_rotation','center_pc':2,'rotation':'dorian'},
         {'id':'lydien','kind':'modal_rotation','center_pc':5,'rotation':'lydian'},
         {'id':'bass_D','kind':'terminal_bass','pc':2},{'id':'closure','kind':'scope_closure'},
         {'id':'motif','kind':'motif','reference_attacks':8,'allow_rewrite':True},
         {'id':'tonal_D','kind':'tonal_arrival','pc':2,'terminal':True}]}},root)
    path=root/'wtc1f01.krn'
    path.write_bytes(urlopen('https://raw.githubusercontent.com/humdrum-tools/bach-wtc-fugues/5095752e0503c63663f28f4b8d21a5b6ea081a08/kern/wtc1f01.krn',timeout=30).read())
    verify(path,'3070752d4acc73f654f21e44ce11b4c9831e07b9')
    run('bach_written',{'candidates':[candidate('tenor',path,'kern',[0,51840],'spine:1','spine:2',['spine:1','spine:2','spine:4']),
       candidate('soprano',path,'kern',[0,51840],'spine:1','spine:4',['spine:1','spine:2','spine:4']),
       candidate('changed_reference',path,'kern',[0,51840],'spine:2','spine:4',['spine:1','spine:2','spine:4'])],
      'intent':{'profile':'florid','profile_options':{'max_leap':7},
       'goals':[{'id':'motif','kind':'motif','reference_attacks':14,'allow_rewrite':True,'minimum_anchors':5},
                {'id':'cadence','kind':'tonal_arrival','pc':0,'terminal':True},
                {'id':'closure','kind':'scope_closure'}]}},root)
