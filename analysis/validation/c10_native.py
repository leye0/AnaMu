"""Native C10 musical walkthrough, reusing the pinned C09 corpus projection."""
from c09_native import CASES, REV, pitched_projection, emit
from pathlib import Path
from tempfile import TemporaryDirectory
from urllib.request import urlopen
from hashlib import sha1
from collections import Counter
import subprocess
from anamu_analysis.run_workspace import run_tempdir as _run_tempdir
from anamu_analysis.score_counterpoint_report import analyse_counterpoint_score

sources=[('josquin-research-project/jrp-scores',REV,n,h) for n,h in CASES]
sources.append(('humdrum-tools/bach-wtc-fugues','5095752e0503c63663f28f4b8d21a5b6ea081a08',
                'kern/wtc1f01.krn','3070752d4acc73f654f21e44ce11b4c9831e07b9'))
emit({'checkout':subprocess.check_output(['git','rev-parse','HEAD'],text=True).strip()})
with _run_tempdir('c10') as tmp:
    for repo,rev,name,expected in sources:
        try:
            with urlopen('https://raw.githubusercontent.com/'+repo+'/'+rev+'/'+name,timeout=30) as response:
                raw=response.read()
            digest=sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest()
            if digest!=expected:
                raise ValueError('Source blob mismatch')
            path=Path(tmp)/Path(name).name
            path.write_bytes(raw)
            projection=None
            try:
                report=analyse_counterpoint_score(path)
            except ValueError as exc:
                projected,cols=pitched_projection(raw)
                projection={'reason':str(exc),'original_kern_columns':cols}
                path.write_bytes(projected)
                report=analyse_counterpoint_score(path)
            relation=next(o['candidate_interpretations'][0] for o in report['observations'] if o['kind']=='written_four_phase_suspensions')
            net=relation['suspension_chain_network']
            links=net['links']
            def brief(i):
                r=links[i]
                return {k:r[k] for k in ('patient_line','agent_line','patient_note_id','initial_agent_note_id','preparation_span_ticks','initial_held_dissonance_span_ticks','initial_interval','initial_metric')}|{'targets':[{k:t[k] for k in ('resolution_note_id','resolution_agent_note_id','resolution_tick','patient_step_tick','consonance_delay_after_step_ticks','resolution_direction','elaboration','first_consonance_tick','agent_note_ids')} for t in r['targets']]}
            edges=net['resolution_to_preparation_edges']; relays=net['agent_to_patient_relays']
            components=sorted(net['chain_components'],key=lambda c:-c['max_directed_links'])
            delayed=[i for i,r in enumerate(links) if any(t['consonance_delay_after_step_ticks']>0 for t in r['targets'])]
            orn=[i for i,r in enumerate(links) if any(t['pre_target_ornament_count'] for t in r['targets'])]
            if 'De_beata_virgine' in name:
                selected=[i for i,r in enumerate(links) if 384000<=r['dissonance_start_tick']<401280 and r['patient_line'] in ('spine:2','spine:3') and r['agent_line'] in ('spine:2','spine:3')]
                emit({'passage':'De beata m83–85','links':[{ 'index':i,**brief(i)} for i in selected],
                      'edges':[e for e in [*edges,*relays] if e['from_link'] in selected and e['to_link'] in selected]})
            emit({'case':name,'blob':digest,'projection':projection,'status':'observed',
                'events':sum(len(ns) for ns in report['score']['spines'].values()),
                'four_phase_profiles':len(relation['profiles']),'links':len(links),
                'patients':net['distinct_patient_notes'],'resolved_links':sum(bool(r['targets']) for r in links),
                'multi_partner':len(net['multi_partner_patients']),'common_agents':len(net['common_agent_groups']),
                'aligned_common_agents':sum(g['status']=='shared_resolution_candidate' for g in net['common_agent_groups']),
                'components_with_unresolved_terminal':sum(bool(c['unresolved_terminal_indices']) for c in components),
                'edges':len(edges),'relays':len(relays),'components':len(components),
                'max_depth':max((c['max_directed_links'] for c in components),default=0),
                'attachments':len(net['four_phase_attachments']),'target_counts':net['target_counts'],
                'delayed_links':len(delayed),'ornamented_links':len(orn),
                'examples':{'chain':components[:1],
                    'chain_links':[brief(i) for i in components[0]['link_indices'][:8]] if components else [],
                    'common_agent':net['common_agent_groups'][:1],
                    'relay':relays[:1],
                    'delayed':[brief(i) for i in delayed[:1]],
                    'ornamented':[brief(i) for i in orn[:1]]}})
        except (OSError,ValueError) as exc:
            emit({'case':name,'status':'blocked','reason':str(exc)})
