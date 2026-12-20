"""Literal MusicXML harmony declarations versus sounding written evidence.

A symbol is a claim made by an annotator, not a generated voicing or a
certified harmonic function. MusicXML 4.0 degree-alter is relative to the dominant scale for add,
and to the existing kind for alter/subtract.
"""
from collections import Counter, defaultdict
from bisect import bisect_right
from fractions import Fraction
import xml.etree.ElementTree as ET
from .pitch_coordinates import NATURAL, STEPS, pitch_coordinates, spelled_interval
from .written_harmony_evidence import root_relative_role
from .jazz_voicings import chord_candidates

# MusicXML kind semantics, not a second voicing classifier. Each value
# is (declared numbered degree, semitone alteration from major/perfect).
KINDS = {
    'major': [(1,0),(3,0),(5,0)],
    'minor': [(1,0),(3,-1),(5,0)],
    'augmented': [(1,0),(3,0),(5,1)],
    'diminished': [(1,0),(3,-1),(5,-1)],
    'dominant': [(1,0),(3,0),(5,0),(7,-1)],
    'major-seventh': [(1,0),(3,0),(5,0),(7,0)],
    'minor-seventh': [(1,0),(3,-1),(5,0),(7,-1)],
    'diminished-seventh': [(1,0),(3,-1),(5,-1),(7,-2)],
    'half-diminished': [(1,0),(3,-1),(5,-1),(7,-1)],
    'major-minor': [(1,0),(3,-1),(5,0),(7,0)],
    'augmented-seventh': [(1,0),(3,0),(5,1),(7,-1)],
    'major-sixth': [(1,0),(3,0),(5,0),(6,0)],
    'minor-sixth': [(1,0),(3,-1),(5,0),(6,0)],
    'suspended-second': [(1,0),(2,0),(5,0)],
    'suspended-fourth': [(1,0),(4,0),(5,0)],
    'power': [(1,0),(5,0)], 'other': [],
}
for prefix,base in [('dominant','dominant'),('major','major-seventh'),('minor','minor-seventh')]:
    for label,degree in [('ninth',9),('11th',11),('13th',13)]:
        KINDS[prefix+'-'+label]=KINDS[base]+[(d,0) for d in (9,11,13) if d<=degree]


def _integer(text):
    f=Fraction(text)
    if f.denominator!=1:raise ValueError('noninteger degree or alteration')
    return int(f)


def _declared_pitch(node, prefix):
    step=node.findtext(prefix+'-step')
    alter=_integer(node.findtext(prefix+'-alter','0'))
    if step not in STEPS or len(step)!=1:raise ValueError('invalid step')
    i=STEPS.index(step)
    return pitch_coordinates(28+i,60+NATURAL[i]+alter)


def _coords(degree,alter):
    return ((degree-1)%7,(NATURAL[(degree-1)%7]+alter)%12)


def decode_harmony(xml):
    """Supported subset of literal root/kind/bass/degree grammar.

    Unhandled text-only, numeral and multi-component symbols remain literal.
    Degree add/alter/subtract preserve distinct semantics and order.
    """
    x=ET.fromstring(xml)
    root=x.find('root');kind=x.find('kind')
    row={'literal_xml':xml,'kind':kind.text if kind is not None else None,
         'printed_kind':kind.get('text') if kind is not None else None,
         'staff':x.findtext('staff'),'status':'unsupported_symbol'}
    if len(x.findall('kind'))==1 and kind.text=='none':
        return dict(row,status='no_chord_declared')
    if len(x.findall('root'))!=1 or len(x.findall('kind'))!=1 or x.find('function') is not None or x.find('numeral') is not None:
        return dict(row,reason='nonliteral_or_multiple_harmony_components')
    if kind.text not in KINDS:
        return dict(row,reason='unmodeled_kind')
    try:
        p=_declared_pitch(root,'root')
        bass=_declared_pitch(x.find('bass'),'bass') if x.find('bass') is not None else None
        degrees=set(KINDS[kind.text]);operations=[]
        for d in x.findall('degree'):
            if d.findtext('degree-value') is None:raise ValueError('missing_degree_value')
            if d.findtext('degree-alter') is None:raise ValueError('missing_degree_alter')
            value=_integer(d.findtext('degree-value'));alter=_integer(d.findtext('degree-alter'))
            op=d.findtext('degree-type')
            if value<1 or value>13 or op not in ('add','alter','subtract'):
                raise ValueError('unmodeled_degree')
            prior=sorted(t for t in degrees if t[0]==value)
            resulting=None
            if op=='subtract':
                if len(prior)!=1 or alter!=0:raise ValueError('nonzero_or_ambiguous_subtraction')
                degrees.remove(prior[0])
            elif op=='alter':
                if len(prior)!=1:raise ValueError('alter_without_unique_existing_degree')
                resulting=(value,prior[0][1]+alter)
                degrees.difference_update(prior)
                degrees.add(resulting)
            else:
                resulting=(value,alter-(1 if (value-1)%7==6 else 0))
                degrees.add(resulting)
            operations.append({'degree':value,'alteration':alter,'type':op,'prior_degrees':prior,
                'resulting_degree':resulting})
    except (TypeError,ValueError,AttributeError,ZeroDivisionError) as e:
        return dict(row,reason=str(e))
    if not degrees:return dict(row,reason='empty_degree_collection')
    return dict(row,status='interpreted_declared_symbol',root=p,bass=bass,degree_operations=operations,
        degrees=[{'degree':d,'alteration':a,'relative_coordinates':list(_coords(d,a))}
                 for d,a in sorted(degrees)])


def compare_symbol(declaration,notes):
    """Compare in the written part's coordinates, never infer missing notes."""
    if declaration['status']!='interpreted_declared_symbol':return None
    root=declaration['root']
    deg=defaultdict(list)
    for d in declaration['degrees']:deg[tuple(d['relative_coordinates'])].append(d)
    expected_pcs={c[1] for c in deg}
    observed=set();exact=set();rows=[]
    for n in notes:
        p=n['written_pitch'];rel=spelled_interval(root,p)
        pc=rel['semitones']%12;observed.add(pc)
        c=None if rel['diatonic_steps'] is None else (rel['diatonic_steps']%7,pc)
        matches=deg.get(c,[])
        if matches:exact.add(c)
        rows.append({'note_id':n['id'],'written_pitch':p,'concert_pitch':n['concert_pitch'],
            'relative_interval':rel,'declared_degree_matches':matches,
            'dominant_relative_role':root_relative_role(root,p) if declaration['kind'].startswith('dominant') else None,
            'status':'written_member' if matches else 'pitch_class_member_other_spelling' if pc in expected_pcs and c is not None
                else 'pitch_class_member_unknown_spelling' if pc in expected_pcs else 'outside_declared_collection'})
    low=min((n['written_pitch']['key'] for n in notes),default=None)
    bass=declaration['bass']
    bass_status=None
    if bass is not None and low is not None:
        bass_notes=[n['written_pitch'] for n in notes if n['written_pitch']['key']==low]
        bass_status={'lowest_written_keys_match_declared_bass_pc':low%12==bass['key']%12,
            'lowest_written_spelling_matches_declared_bass':any(p['diatonic'] is not None and
                (p['diatonic']%7,p['key']%12)==(bass['diatonic']%7,bass['key']%12) for p in bass_notes)}
    # A declared dominant can support two simultaneous guide notes even
    # when the independent classifier intentionally requires three classes.
    # Never equate a missing root in a single melodic note with a voicing.
    shell=None
    if declaration['kind'].startswith('dominant'):
        expected_guides={(2,4),(6,10)}
        if expected_guides<=set(deg):
            guide_pcs={4,10}
            outside=observed-expected_pcs
            shell={'guide_pitch_classes_present':guide_pcs<=observed,
                'written_guides_present':expected_guides<=exact,
                'written_guide_note_ids':sorted({r['note_id'] for r in rows
                    if any(tuple(m['relative_coordinates']) in expected_guides
                           for m in r['declared_degree_matches'])}),
                'chromatic_guide_note_ids':sorted({r['note_id'] for r in rows
                    if (r['written_pitch']['key']-root['key'])%12 in guide_pcs}),
                'root_present':0 in observed,'distinct_pitch_classes':len(observed),
                'outside_declared_relative_pcs':sorted(outside),
                'status':('simultaneous_written_guides' if expected_guides<=exact else
                    'simultaneous_chromatic_guides' if guide_pcs<=observed else
                    'insufficient_simultaneous_guides'),
                'voicing_or_function_certified':False}
    return {'notes':rows,'observed_relative_pcs':sorted(observed),
        'written_core_coordinates_present':sorted([list(c) for c in exact & {(0,0),(2,4),(6,10)}]),
        'simultaneous_written_core_present':{(0,0),(2,4),(6,10)}<=exact,
        'declared_dominant_shell_evidence':shell,
        'unobserved_declared_relative_pcs':sorted(expected_pcs-observed),
        'unobserved_written_degrees':[d for c,ds in deg.items() if c not in exact for d in ds],
        'declared_root_sounding':0 in observed,
        'declared_bass_comparison':bass_status,
        'declared_voicing_realized':'not_established',
        'harmonic_function':'not_established',
        'independent_voicing_candidates':[c for c in chord_candidates([n['written_pitch']['key'] for n in notes])
            if c['root_pc']==root['key']%12]}


def symbol_contexts(report):
    score=report['score'];lookup={n['id']:n for n in score['notes']}
    declarations=defaultdict(list)
    for i,d in enumerate(score['directions']):
        if 'harmony_xml' not in d:continue
        decoded=decode_harmony(d['harmony_xml'])
        declarations[(d['part'],decoded['staff'])].append((d['tick'],i,decoded))
    rows=[]
    for (part,staff),decls in sorted(declarations.items(),key=lambda x:str(x[0])):
        ticks=sorted(set(t for t,i,d in decls))
        for t,i,d in sorted(decls,key=lambda x:(x[0],x[1])):
            next_index=bisect_right(ticks,t)
            end=ticks[next_index] if next_index<len(ticks) else score['end_tick']
            row={'direction_index':i,'part':part,'staff':staff,'span_ticks':[t,end],
                'simultaneous_declaration_alternatives':sum(u==t for u,_,_ in decls),
                'declaration':d,'frame_comparisons':[],
                'comparison_scope':'written pitches in declared part and, if present, staff; not ensemble bass'}
            if t<0 or t>=end or end>score['end_tick']:
                row['scope_status']='outside_encoded_extent'
            elif d['status']=='interpreted_declared_symbol':
                for j,f in enumerate(report['pitched_frames']):
                    a,b=f['span']
                    if b<=t:continue
                    if a>=end:break
                    notes=[lookup[uid] for uid in f['note_ids'] if lookup[uid]['part']==part and
                        (staff is None or lookup[uid]['staff']==staff)]
                    if not notes:continue
                    row['frame_comparisons'].append({'frame_index':j,'span_ticks':[max(t,a),min(end,b)],
                        **compare_symbol(d,notes)})
                row['scope_status']='observed_written_notes' if row['frame_comparisons'] else 'no_pitched_notes_in_scope'
            else:row['scope_status']='no_interpreted_symbol'
            rows.append(row)
    return sorted(rows,key=lambda x:x['direction_index'])


def summarize_symbols(rows):
    frames=[f for r in rows for f in r['frame_comparisons']]
    notes=[n for f in frames for n in f['notes']]
    examples=[]
    for r in rows:
        d=r['declaration']
        if d['status']!='interpreted_declared_symbol':continue
        for f in r['frame_comparisons']:
            if f['declared_root_sounding'] and not any(n['status']!='written_member' for n in f['notes']):continue
            examples.append({'direction_index':r['direction_index'],'kind':d['kind'],'root':d['root'],
                'span_ticks':f['span_ticks'],'root_sounding':f['declared_root_sounding'],
                'unobserved_pcs':f['unobserved_declared_relative_pcs'],
                'notes':[{'pitch':n['written_pitch'],'status':n['status']} for n in f['notes']]})
            break
    operations=[]
    alterations=[]
    rootless=[]
    unsupported=[]
    for r in rows:
        d=r['declaration']
        if d['status']!='interpreted_declared_symbol':
            unsupported.append({'direction_index':r['direction_index'],'part':r['part'],'staff':r['staff'],
                'span_ticks':r['span_ticks'],'scope_status':r['scope_status'],'status':d['status'],
                'kind':d.get('kind'),'printed_kind':d.get('printed_kind'),'reason':d.get('reason'),
                'literal_xml':d.get('literal_xml')})
            continue
        if d['degree_operations']:
            confronted=[{'frame_index':f['frame_index'],'span_ticks':f['span_ticks'],
                'declared_root_sounding':f['declared_root_sounding'],
                'unobserved_written_degrees':f['unobserved_written_degrees'],
                'notes':[{'note_id':n['note_id'],'written_pitch':n['written_pitch'],'status':n['status'],
                    'declared_degree_matches':n['declared_degree_matches']} for n in f['notes']]}
                for f in r['frame_comparisons'][:6]]
            operations.append({'direction_index':r['direction_index'],'part':r['part'],'staff':r['staff'],
                'root':d['root'],'kind':d['kind'],'printed_kind':d.get('printed_kind'),
                'span_ticks':r['span_ticks'],'operation_types':sorted({o['type'] for o in d['degree_operations']}),
                'operations':d['degree_operations'],
                'degrees_before':[{'degree':dd,'alteration':aa,'relative_coordinates':list(_coords(dd,aa))}
                    for dd,aa in KINDS[d['kind']]] if d['kind'] in KINDS else [],
                'resulting_degrees':d['degrees'],'confronted_frame_count':len(r['frame_comparisons']),
                'confronted_frames':confronted,
                'pitch_source':'written_notes_in_declared_part_and_staff_only'})
        for f in r['frame_comparisons']:
            for n in f['notes']:
                role=(n['dominant_relative_role'] or {}).get('role')
                if role in ('flat_ninth','sharp_ninth','minor_third_enharmonic','flat_fifth',
                            'sharp_eleventh','sharp_fifth','flat_thirteenth'):
                    alterations.append({'direction_index':r['direction_index'],'span_ticks':f['span_ticks'],
                        'root':d['root'],'kind':d['kind'],'note':n['written_pitch'],'role':role,
                        'relative_coordinates':(n['dominant_relative_role'] or {}).get('relative_coordinates'),
                        'simultaneous_written_core_present':bool(f.get('simultaneous_written_core_present')),
                        'status':n['status'],'declared_degree_matches':n['declared_degree_matches']})
            if not f['declared_root_sounding'] and f['independent_voicing_candidates']:
                rootless.append({'direction_index':r['direction_index'],'span_ticks':f['span_ticks'],
                    'root':d['root'],'independent_voicing_candidates':f['independent_voicing_candidates']})
    # Prefer one witness for each spelling/status combination, so common
    # reiterations do not hide the less frequent enharmonic contrast.
    distinct={}
    for a in alterations:distinct.setdefault((a['role'],a['status']),a)
    shells=[f['declared_dominant_shell_evidence'] for f in frames
            if f.get('declared_dominant_shell_evidence') is not None]
    pc6_roles=Counter(a['role'] for a in alterations if a['role'] in ('flat_fifth','sharp_eleventh'))
    flat_members=[a for a in alterations if a['role']=='flat_fifth' and a['status']=='written_member']
    operation_counts=Counter(o['type'] for r in rows
        for o in r['declaration'].get('degree_operations',[]))
    return {'declaration_count':len(rows),
        'declared_dominant_shell_status_counts':dict(Counter(s['status'] for s in shells)),
        'declared_rootless_simultaneous_written_guide_count':sum(
            s['written_guides_present'] and not s['root_present'] for s in shells),
        'operation_examples':operations[:6],
        'operation_examples_by_type':{t:[o for o in operations if t in o['operation_types']][:3]
            for t in ('add','alter','subtract')},
        'unsupported_symbol_count':len(unsupported),
        'unsupported_reason_counts':dict(Counter(u['reason'] or 'unspecified' for u in unsupported)),
        'unsupported_symbol_examples':unsupported[:3],
        'pitch_deduced_from_declaration_only':False,
        'dominant_alteration_role_counts':dict(Counter(a['role'] for a in alterations)),
        'dominant_relative_pc6_role_counts':{'flat_fifth@(4,6)':pc6_roles.get('flat_fifth',0),'sharp_eleventh@(3,6)':pc6_roles.get('sharp_eleventh',0)},
        'dominant_flat_fifth_written_member_count':len(flat_members),
        'dominant_flat_fifth_written_member_simultaneous_core_count':sum(
            bool(a['simultaneous_written_core_present']) for a in flat_members),
        'dominant_flat_fifth_written_member_examples':flat_members[:6],
        'declared_alteration_matches':dict(Counter(a['role'] for a in alterations if a['status']=='written_member')),
        'alteration_examples':list(distinct.values())[:12],
        'rootless_independent_shell_count':len(rootless),
        'rootless_independent_shell_examples':rootless[:3],'declaration_status_counts':dict(Counter(r['declaration']['status'] for r in rows)),
        'kind_counts':dict(Counter(r['declaration']['kind'] or 'unspecified' for r in rows)),
        'degree_operation_counts':{t:operation_counts.get(t,0) for t in ('add','alter','subtract')},
        'compared_frame_count':len(frames),'note_status_counts':dict(Counter(n['status'] for n in notes)),
        'frames_without_sounding_declared_root':sum(not f['declared_root_sounding'] for f in frames),
        'examples':examples[:5],'midi_spelling_inferred':False}
