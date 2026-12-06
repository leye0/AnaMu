"""Native C11 musical walkthrough, reusing the pinned C09 corpus projection."""
from c09_native import CASES, REV, pitched_projection, emit
from pathlib import Path
from tempfile import TemporaryDirectory
from urllib.request import urlopen
from hashlib import sha1
from collections import Counter
import subprocess
from anamu_analysis.score_counterpoint_report import analyse_counterpoint_score

sources=[('josquin-research-project/jrp-scores',REV,n,h) for n,h in CASES]
sources.append(('humdrum-tools/bach-wtc-fugues','5095752e0503c63663f28f4b8d21a5b6ea081a08',
                'kern/wtc1f01.krn','3070752d4acc73f654f21e44ce11b4c9831e07b9'))
emit({'checkout':subprocess.check_output(['git','rev-parse','HEAD'],text=True).strip()})
with TemporaryDirectory() as tmp:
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
            relation=next(o['candidate_interpretations'][0] for o in report['observations'] if o['kind']=='written_counterpoint_in_entry_context')
            net=relation['modal_cadence_context']; rows=net['arrivals']
            sequences=net['closure_sequences']; support=net['suspension_evidence']
            def brief(r):
                return {k:r[k] for k in ('tick','formulas','plagal_candidates','bass_leaps','terminal_arrival','encoded_section_end','releases','metric_evidence','arrival_bass_key')}
            emit({'case':name,'blob':digest,'projection':projection,'status':'observed',
                'events':sum(len(ns) for ns in report['score']['spines'].values()),
                'arrivals':len(rows),'supplements':sum(r['supplementum_candidate'] for r in sequences),
                'independent_boundaries':sum(r['independent_plagal_boundary_candidate'] for r in sequences),
                'matched_primary':support['matched_primary_profiles'],'chain_profiles':support['profiles_with_chain_components'],
                'supporting_fifths':support['supporting_fifths'],
                'closure_examples':[r for r in sequences if r['boundary']!='not_established'],'formula_counts':net['formula_counts'],'bassizans_counts':net['bassizans_counts'],
                'plagal_counts':net['plagal_counts'],'final_sounding_bass_pc':net['final_sounding_bass_pc'],
                'terminal_plagal':sum(len(r['plagal_candidates']) for r in rows if r['terminal_arrival']),
                'section_plagal':sum(len(r['plagal_candidates']) for r in rows if r['encoded_section_end']),
                'examples':{'regular':[brief(r) for r in rows if any(x['relation']=='regular_same_goal' for f in r['formulas'] for x in f['bassizans_candidates'])][:1],
                    'mi':[brief(r) for r in rows if any(x['relation']=='mi_fifth_below_goal' for f in r['formulas'] for x in f['bassizans_candidates'])][:1],
                    'boundary_plagal':[brief(r) for r in rows if r['plagal_candidates'] and (r['terminal_arrival'] or r['encoded_section_end'])][:3],
                    'internal_plagal':[brief(r) for r in rows if r['plagal_candidates'] and not r['terminal_arrival'] and not r['encoded_section_end']][:1]}})
        except (OSError,ValueError) as exc:
            emit({'case':name,'status':'blocked','reason':str(exc)})
