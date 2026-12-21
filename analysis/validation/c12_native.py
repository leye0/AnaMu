"""Native C12 musical walkthrough, reusing the pinned C09 corpus projection."""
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
sources.extend([('josquin-research-project/jrp-scores',REV,'Jos/Jos0902e-Missa_Mon_seul_plaisir-Agnus.krn','b114a2557181b68ffdce490177f32fb30381be9c'),
                ('josquin-research-project/jrp-scores',REV,'Jos/Jos0403e-Missa_Pange_lingua-Agnus.krn','055a6ee029cef613f14effa72a9bc333e007eb6b')])
emit({'checkout':subprocess.check_output(['git','rev-parse','HEAD'],text=True).strip(),'scope':'C12 modal walkthrough'})
with _run_tempdir('c12') as tmp:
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
            sections=[]
            for o in report['observations']:
                if o['kind']!='written_section_proportional_and_modal_evidence':continue
                p=o['candidate_interpretations'][0]; h=p['historical_modal_evidence']
                if not h:
                    sections.append({'span':p['span_ticks'],'status':p['status'],'excluded':p['excluded_lines']})
                    continue
                def compact(c):
                    return {k:c[k] for k in ('center_pc','rotation','historical_family','outside_attack_count','outside_note_ticks','endpoint_note_ids','boundary_endpoint_note_ids','goal_hierarchy_relative_to_center')}|{'cadence_count':len(c['cadential_goals']),
                        'outside_cadential_approaches':len(c['outside_cadential_approach_note_ids']),
                        'ranges':[{ 'line':r['line'],'declared_tenor':r['declared_tenor'],'fits':[{k:x[k] for k in ('form','final_key','outside_attack_count','outside_note_ticks')} for x in r['best_range_hypotheses']]} for r in c['line_ranges']]}
                sections.append({'span':p['span_ticks'],'marker':p['source_marker'],'excluded':p['excluded_lines'],'events':sum(p['eligible_attack_counts'].values()),
                    'lines':h['line_profiles'],'tenor':h['declared_tenor'],'tenor_selection_basis':h['tenor_selection_basis'],'part_declarations':h['source_part_declarations'],'goals':h['observed_cadential_goal_counts'],
                    'inflections':len(h['written_inflections']),
                    'signature_counts':dict(Counter(x['signature_context']['status'] for x in h['written_inflections'])),
                    'signature_examples':{status:next((x for x in h['written_inflections'] if x['signature_context']['status']==status),None) for status in ('matches_signature','differs_from_signature','not_declared')},
                    'species_summary':[{'center_pc':c['center_pc'],'line':r['line'],'form':x['form'],'final_key':x['final_key'],
                        'segments':[{'interval':z['interval'],'pattern':z['expected_step_pattern'],'missing':z['missing_degrees'],'inflexions':len(z['inflexion_note_ids']),'traversal_count':len(z['contiguous_scalar_traversals']),'example':next(iter(z['contiguous_scalar_traversals']),None)} for z in x['octave_species']]}
                        for c in h['candidates'] if c['boundary_endpoint_note_ids'] for r in c['line_ranges'] if r['declared_tenor'] for x in r['best_range_hypotheses']],
                    'variable_letter_events':sum(bool(x['scope_alternatives']) for x in h['written_inflections']),
                    'cadential_inflections':sum(bool(x['cadential_roles']) for x in h['written_inflections']),
                    'examples':[x for x in h['written_inflections'] if x['written_alteration'] and x['cadential_roles']][:3],
                    'candidates':len(h['candidates']),
                    'endpoint_candidates':[compact(c) for c in h['candidates'] if c['boundary_endpoint_note_ids']]})
            emit({'case':name,'status':'observed','projection':projection,'events':sum(len(ns) for ns in report['score']['spines'].values()),'sections':sections})
        except (OSError,ValueError) as exc:
            emit({'case':name,'status':'blocked','reason':str(exc)})
