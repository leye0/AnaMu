"""Read-only comparison with expert-annotated JHT; no third-party code executed.

Harasim et al. 2020, DOI 10.5281/zenodo.4245406.
JHT CC BY-NC-SA 4.0: research-only comparison, no source corpus exported.
"""
import hashlib
import json
import urllib.request
from collections import Counter
from anamu_analysis.jazz_grid_io import jht_grid
from anamu_analysis.jazz_idioms import jazz_idiom_context
from jht_hierarchy import HierarchyComparison

REV='26ec6170939054f08ba1b63db44712636d0d1db3'
BLOB='be331f050cdbaf87c18fa900ad0d7ec2cfa84327'
URL=f'https://raw.githubusercontent.com/DCMLab/JazzHarmonyTreebank/{REV}/treebank.json'

def run_jht():
    with urllib.request.urlopen(URL,timeout=35) as response:
        raw=response.read(6_000_001)
    if len(raw)>6_000_000 or hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest()!=BLOB:
        raise ValueError('JHT source size/hash mismatch')
    data=json.loads(raw)
    if not isinstance(data,list):
        raise ValueError('unexpected JHT container')
    counts=Counter();rejected=Counter();unsupported=Counter();witnesses={}
    hierarchy=HierarchyComparison()
    routes=Counter();boundary=Counter();accepted=0;chords=0
    def witness(tag,e,row):
        if tag in witnesses:return
        witnesses[tag]={'title':e['title'],'annotated_key':e.get('key'),
            'kind':row['kind'],'span':row['span_ticks'],
            'roots':[r['root_pc'] for r in row.get('positions',[])],
            'qualities':[r['quality'] for r in row.get('positions',[])],
            'direction_indices':[r['direction_indices'] for r in row.get('positions',[])],
            'target_pc':row.get('target_pc',row.get('tonic_pc')),
            'measure_indices':row.get('measure_indices'),
            'ninth_routes':row.get('ninth_bar_routes'),
            'dominant_bar_routes':row.get('dominant_bar_routes'),
            'dominant_bar_route_witnesses':row.get('dominant_bar_route_witnesses'),
            'ending_dominant_route':row.get('ending_dominant_route'),
            'ending_dominant_route_witness':row.get('ending_dominant_route_witness'),
            'repeat_target_pc':(row.get('conditional_repeat_target') or {}).get('root_pc'),
            'annotated_turnaround':e.get('turnaround'),'tail_length':row.get('tail_length')}
    for e in data:
        try:score,symbols=jht_grid(e)
        except (KeyError,TypeError,ValueError) as ex:
            rejected[str(ex)]+=1;continue
        accepted+=1;chords+=len(symbols)
        rows=jazz_idiom_context(score,symbols,source='JHT_annotated_grid')
        # Idiom spans are confronted with the trees inside the comparison;
        # they are computed once here and never feed hierarchy scores.
        hierarchy.add(e,score,symbols,idiom_rows=rows)
        unsupported.update(s['declaration']['source_symbol'] for s in symbols if s['declaration']['status']!='interpreted_declared_symbol')
        counts.update(r['kind'] for r in rows)
        for r in rows:
            k=r['kind']
            if k=='twelve_bar_blues_backbone_candidate':
                for route in r['ninth_bar_routes']:
                    tag='blues:'+r['tonic_quality_family']+':'+route
                    routes[tag]+=1;witness(tag,e,r)
            if k=='eight_bar_blues_backbone_candidate':
                for route in r['dominant_bar_routes']:
                    tag='eight_bar_blues:'+r['tonic_quality_family']+':'+route
                    routes[tag]+=1;witness(tag,e,r)
            if k in ('turnaround_candidate','cyclic_turnaround_candidate','ii_V_arrival','cyclic_ii_V_arrival'):
                tag=k+':'+r['dominant_route']+':'+r['preparation_quality']+':'+str(r.get('submediant_route'))
                routes[tag]+=1;witness(tag,e,r)
            if k=='cyclic_terminal_tail_candidate':
                tag=k+':'+str(r['tail_length'])+':'+r['dominant_route']
                routes[tag]+=1;witness(tag,e,r)
        # Human turnaround annotation is an independent comparator, not input.
        # Positive value is number of chords after the annotated terminal tonic.
        t=e.get('turnaround')
        cyc=[r for r in rows if r['kind']=='cyclic_turnaround_candidate']
        tails=[r for r in rows if r['kind']=='cyclic_terminal_tail_candidate']
        if type(t)==int and 0<t<len(symbols):
            boundary['positive_annotated_tail']+=1
            terminal=len(symbols)-1-t
            if tails:boundary['short_tail_candidate_in_positive_tail_chart']+=1
            if any(terminal in r['positions'][0]['direction_indices'] for r in tails):
                boundary['short_tail_start_contains_annotated_terminal']+=1
            for r in cyc:
                first_indices=r['positions'][0]['direction_indices']
                boundary['cyclic_candidate_in_positive_tail_chart']+=1
                if terminal in first_indices:boundary['candidate_start_contains_annotated_terminal']+=1
        elif type(t)==int and t==0:
            boundary['zero_annotated_tail']+=1
            boundary['cyclic_candidate_in_zero_tail_chart']+=len(cyc)
            if tails:boundary['short_tail_candidate_in_zero_tail_chart']+=1
    return {'source':'Jazz Harmony Treebank','revision':REV,'blob':BLOB,
            'entries':len(data),'accepted':accepted,'rejected':dict(rejected),
            'chord_annotations':chords,'unsupported_symbols':dict(unsupported),
            'kind_counts':dict(counts),'route_counts':dict(routes),
            'boundary_comparison':dict(boundary),'witnesses':witnesses,
            'hierarchy_comparison':hierarchy.summary(),
            'scope':'symbolic grid only; no melody, audio or independent voicing evidence'}
