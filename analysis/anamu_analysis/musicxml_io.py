"""Restricted linear score-partwise MusicXML reader, with explicit written evidence."""
from collections import defaultdict
from fractions import Fraction
from math import lcm
from re import fullmatch
from pathlib import Path
import hashlib
import xml.etree.ElementTree as ET

from .pitch_coordinates import STEPS, NATURAL, pitch_coordinates
from .instrument_transposition import transposition, project_instrument_pitch, recover_written_pitch
from .written_ornaments import ornament_marks, grace_attributes


def _int(value):
    f=Fraction(value)
    if f.denominator!=1:raise ValueError('Noninteger notation value: '+str(value))
    return int(f)


def _pitch(node):
    step=STEPS.index(node.findtext('step'));octave=_int(node.findtext('octave'))
    alter=_int(node.findtext('alter','0'))
    return pitch_coordinates(7*octave+step,12*(octave+1)+NATURAL[step]+alter)


def _transpose(node):
    if node.find('double') is not None:raise ValueError('Transposition doubling is unsupported')
    chromatic=_int(node.findtext('chromatic'))
    octave=_int(node.findtext('octave-change','0'))
    diatonic=node.findtext('diatonic')
    return transposition(chromatic,_int(diatonic) if diatonic is not None else None,octave)


def _meter(node):
    """Keep the declared additive groups and their units, not inferred accents."""
    if node.find('senza-misura') is not None:
        raise ValueError('Unmeasured notation requires a separate grid contract')
    children=[c for c in node if c.tag in ('beats','beat-type')]
    if not children or len(children)%2:
        raise ValueError('Incomplete time signature')
    groups=[]
    for a,b in zip(children[::2],children[1::2]):
        if a.tag!='beats' or b.tag!='beat-type' or not fullmatch(r'\s*\d+(?:\s*\+\s*\d+)*\s*',a.text or ''):
            raise ValueError('Unsupported time signature')
        beats=[int(x) for x in a.text.split('+')];unit=_int(b.text)
        if min(beats)<=0 or unit<=0:raise ValueError('Invalid meter')
        groups.append((tuple(beats),unit))
    unit=lcm(*(u for _,u in groups))
    signature=(sum(sum(beats)*(unit//u) for beats,u in groups),unit)
    return signature,tuple(groups)


def _at(changes, inherited, cursor, *, before=False):
    eligible=[t for t in changes if t<cursor or (t==cursor and not before)]
    return changes[max(eligible)] if eligible else inherited


def _apply_pitch_declarations(notes, transpositions, extractions):
    """Resolve pitch declarations in score time, including backed-up voices."""
    for n in notes:
        if n['kind']!='pitched':continue
        default=transposition(0,0,origin='format_default');staff_values={}
        for value in transpositions:
            if value['tick']>n['onset_tick']:break
            relation={k:v for k,v in value.items() if k not in ('part','staff','measure_index','tick')}
            if value['staff'] is None:default=relation;staff_values={}
            else:staff_values[value['staff']]=relation
        tr=staff_values.get(n['staff'],default);w=n['written_pitch']
        if not 0<=w['key']+tr['chromatic']<=127:raise ValueError('Concert pitch outside MIDI range')
        concert=project_instrument_pitch(w,tr)
        n.update(transposition=tr,concert_pitch=concert)
        default=None;staff_values={}
        for value in extractions:
            if value['tick']>n['onset_tick']:break
            if value['staff'] is None:default=value['relation'];staff_values={}
            else:staff_values[value['staff']]=value['relation']
        relation=staff_values.get(n['staff'],default)
        if relation is not None:
            n.update(part_extraction_relation=relation,part_extracted_pitch=recover_written_pitch(concert,relation))


def _parts(root):
    parts={}
    for p in root.findall('part-list/score-part'):
        pid=p.attrib['id']
        if pid in parts:raise ValueError('Duplicate score-part '+pid)
        instruments={x.attrib['id']:{'name':x.findtext('instrument-name')} for x in p.findall('score-instrument')}
        for node in p.findall('midi-instrument'):
            info=instruments.setdefault(node.attrib['id'],{})
            for tag in ('midi-channel','midi-program','midi-unpitched'):
                value=node.findtext(tag)
                if value is not None:
                    n=_int(value)
                    if not 1<=n<=(16 if tag=='midi-channel' else 128):raise ValueError('Invalid MusicXML MIDI declaration')
                    info[tag+'_zero_based']=n-1
        parts[pid]={'name':p.findtext('part-name'),'instruments':instruments}
    return parts


def _ties(notes):
    pending={}
    for n in sorted(notes,key=lambda n:(n['onset_tick'],n['id'])):
        if n['kind']=='rest':continue
        flags=set(n['tie_types'])
        if not flags<={'start','stop'}:raise ValueError('Unsupported tie type')
        if n['kind']!='pitched':
            if flags:raise ValueError('Unpitched ties are unsupported')
            n['attack']=True;n['tie_chain_id']=n['id'];continue
        identity=(n['line'],n['written_pitch']['diatonic'],n['written_pitch']['key'],n['concert_pitch']['key'])
        previous=pending.pop(identity,None)
        if 'stop' in flags:
            if previous is None or previous['release_tick']!=n['onset_tick']:
                raise ValueError('Missing or noncontiguous tie predecessor: '+n['id'])
            n['attack']=False;n['tie_chain_id']=previous['tie_chain_id']
        else:
            if previous is not None:raise ValueError('Open tie before reattack: '+n['id'])
            n['attack']=True;n['tie_chain_id']=n['id']
        if 'start' in flags:pending[identity]=n
    if pending:raise ValueError('Unclosed sound ties')


def read_musicxml(path, *, allow_navigation=False):
    raw=Path(path).read_bytes()
    if b'<!ENTITY' in raw.upper():raise ValueError('XML entities are unsupported')
    try:
        root=ET.fromstring(raw)
    except ET.ParseError as exc:
        raise ValueError('Malformed MusicXML: '+str(exc)) from exc
    if root.tag!='score-partwise':raise ValueError('Only uncompressed score-partwise MusicXML is supported')
    if not allow_navigation and (root.findall('.//repeat') or root.findall('.//ending') or any(set(s.attrib)&{'dacapo','dalsegno','tocoda','fine','segno','coda'} for s in root.findall('.//sound'))):
        raise ValueError('Nonlinear playback navigation is unsupported')
    parts=_parts(root);notes=[];grace_notes=[];directions=[];grids=[];divs=[];seen=set();staff_declarations=[];transposition_declarations=[];clef_declarations=[];part_extraction_metadata=[];sound_declarations=[];attribute_changes=[];time_declarations=[]
    concert_score_declared=root.find('defaults/concert-score') is not None
    for part in root.findall('part'):
        pid=part.attrib['id']
        if pid not in parts or pid in seen:raise ValueError('Unknown or duplicate part '+pid)
        seen.add(pid);info=parts[pid];grid=[];origin=Fraction(0);divisions=None;meter=None
        part_note_start=len(notes);part_grace_start=len(grace_notes);part_tr_start=len(transposition_declarations);part_ex_start=len(part_extraction_metadata)
        for index,measure in enumerate(part.findall('measure'),1):
            cursor=extent=Fraction(0);anchor=None;grace_anchor=None;ordinal=0
            label=measure.attrib.get('number',str(index))
            inherited_divisions=divisions;inherited_meter=meter;division_changes={};meter_changes={};duration_records=[]
            for node in measure:
                tag=node.tag
                if tag=='attributes':
                    at=origin+cursor
                    attribute_changes.append({'part':pid,'measure_index':index,'tick':at,'xml':ET.tostring(node,encoding='unicode')})
                    if node.find('divisions') is not None:
                        divisions=_int(node.findtext('divisions'))
                        if divisions<=0:raise ValueError('Nonpositive divisions')
                        if cursor in division_changes and division_changes[cursor]!=divisions:raise ValueError('Conflicting divisions at one position')
                        division_changes[cursor]=divisions;divs.append(divisions)
                    if node.find('staves') is not None:
                        count=_int(node.findtext('staves'))
                        if count<=0:raise ValueError('Nonpositive staff count')
                        staff_declarations.append({'kind':'staff_count_declaration','part':pid,
                            'measure_index':index,'tick':at,'staff_count':count})
                    times=node.findall('time')
                    if times:
                        if len(times)!=1 or times[0].get('number') is not None:
                            raise ValueError('Independent staff meter requires a separate grid contract')
                        time=times[0];meter=_meter(time)
                        if cursor in meter_changes and meter_changes[cursor]!=meter:raise ValueError('Conflicting time signatures at one position')
                        meter_changes[cursor]=meter
                        time_declarations.append({'part':pid,'measure_index':index,'tick':at,
                            'signature':list(meter[0]),'groups':[{'beats':list(b),'beat_type':u} for b,u in meter[1]],
                            'xml':ET.tostring(time,encoding='unicode')})
                    for clef in node.findall('clef'):
                        clef_declarations.append({'part':pid,'staff':clef.get('number','1'),'measure_index':index,'tick':at,
                            'sign':clef.findtext('sign'),'line':clef.findtext('line'),'clef_octave_change':clef.findtext('clef-octave-change')})
                    extraction_block={}
                    for extraction in node.findall('for-part'):
                        if not concert_score_declared:raise ValueError('for-part requires a declared concert score')
                        tr=extraction.find('part-transpose')
                        if tr is None:raise ValueError('Missing part-transpose')
                        scope=extraction.get('number')
                        if scope is not None:
                            scope=str(_int(scope))
                            if int(scope)<=0:raise ValueError('Invalid part extraction scope')
                        if scope in extraction_block:raise ValueError('Duplicate part extraction scope')
                        relation=_transpose(tr)
                        relation.update(origin='part_extraction_declaration',
                            declaration_id=f'{pid}:measure:{index}:for-part:{scope or "all"}:{len(part_extraction_metadata)+1}')
                        part_extraction_metadata.append({'part':pid,'staff':scope,'measure_index':index,'tick':at,
                            'relation':relation,'xml':ET.tostring(extraction,encoding='unicode')})
                        extraction_block[scope]=relation
                    # A part-wide declaration precedes staff overrides at the same date.
                    if None in extraction_block:
                        block=part_extraction_metadata[-len(extraction_block):]
                        part_extraction_metadata[-len(extraction_block):]=sorted(block,key=lambda v:v['staff'] is not None)
                    seen_scopes=set();block_transpositions=[]
                    for tr in node.findall('transpose'):
                        staff_scope=tr.get('number')
                        if staff_scope is not None:
                            staff_scope=str(_int(staff_scope))
                            if int(staff_scope)<=0:raise ValueError('Invalid transposition staff scope')
                        if staff_scope in seen_scopes:raise ValueError('Duplicate transposition scope')
                        seen_scopes.add(staff_scope)
                        value=_transpose(tr)
                        if concert_score_declared and (value['declared_chromatic'] or value['declared_diatonic'] not in (None,0)):
                            raise ValueError('Non-octave transpose in declared concert score')
                        value.update(origin='staff_declaration' if staff_scope is not None else 'part_declaration',
                                     declaration_id=f'{pid}:measure:{index}:transpose:{staff_scope or "all"}:{len(transposition_declarations)+1}')
                        record=dict(value,part=pid,staff=staff_scope,measure_index=index,tick=at)
                        block_transpositions.append(record)
                    transposition_declarations.extend(sorted(block_transpositions,key=lambda v:v['staff'] is not None))
                    anchor=None;grace_anchor=None
                elif tag in ('backup','forward','note','direction','sound'):
                    # A chord member uses its anchor's onset, not the advanced cursor.
                    position=anchor[0] if tag=='note' and node.find('chord') is not None and anchor is not None else cursor
                    divisions=_at(division_changes,inherited_divisions,position,before=tag=='backup' and cursor>0)
                    if divisions is None:raise ValueError('Explicit divisions required')
                    if tag in ('direction','sound'):
                        offset=Fraction(node.findtext('offset','0'))/divisions
                        for sound in ([node] if tag=='sound' else node.findall('sound')):
                            at=origin+cursor+(Fraction(sound.findtext('offset'))/divisions if sound.find('offset') is not None else offset)
                            sound_declarations.append({'part':pid,'measure_index':index,'tick':at,'staff':node.findtext('staff'),
                                'attributes':dict(sound.attrib),'instrument_changes':[{'id':change.get('id'),'xml':ET.tostring(change,encoding='unicode')} for change in sound.findall('instrument-change')],
                                'xml':ET.tostring(sound,encoding='unicode')})
                        if tag=='sound':anchor=None;continue
                        directions.append({'part':pid,'measure_index':index,'tick':origin+cursor+offset,
                            'staff':node.findtext('staff'),'voice':node.findtext('voice'),
                            'words':[x.text for x in node.findall('direction-type/words')],
                            'rehearsals':[x.text for x in node.findall('direction-type/rehearsal')],
                            'dynamics':[x.tag for x in node.findall('direction-type/dynamics/*')],
                            'sound_commands':[dict(x.attrib) for x in node.findall('sound')]})
                        anchor=None;continue
                    grace=node.find('grace') if tag=='note' else None
                    if node.find('cue') is not None:raise ValueError('Cue notes unsupported')
                    if grace is not None:
                        if node.find('duration') is not None or node.find('rest') is not None:raise ValueError('Unsupported grace duration/rest')
                        duration=Fraction(0)
                    else:
                        duration=Fraction(node.findtext('duration'))/divisions
                        if duration<=0:raise ValueError('Nonpositive written duration')
                    if tag in ('backup','forward'):
                        previous=cursor;cursor+=duration if tag=='forward' else -duration
                        duration_records.append((min(previous,cursor),max(previous,cursor),divisions,tag))
                        if cursor<0:raise ValueError('Backup precedes measure start')
                        extent=max(extent,cursor);anchor=None;grace_anchor=None;continue
                    ordinal+=1;staff=node.findtext('staff','1');voice=node.findtext('voice','1')
                    line=f'part:{pid}:staff:{staff}:voice:{voice}'
                    is_chord=node.find('chord') is not None
                    if grace is not None:
                        if is_chord and (grace_anchor is None or grace_anchor[1]!=line):raise ValueError('Unsupported grace chord anchor')
                        onset=grace_anchor[0] if is_chord else cursor
                        if not is_chord:grace_anchor=(onset,line)
                        anchor=None
                    elif is_chord:
                        if anchor is None or anchor[1]!=line or duration>anchor[2] or anchor[3]:raise ValueError('Unsupported chord anchor')
                        onset=anchor[0];grace_anchor=None
                    else:
                        onset=cursor;cursor+=duration;anchor=(onset,line,duration,node.find('rest') is not None);grace_anchor=None
                    if grace is None:duration_records.append((onset,onset+duration,divisions,'note'))
                    extent=max(extent,onset+duration,cursor)
                    kind='rest' if node.find('rest') is not None else 'pitched' if node.find('pitch') is not None else 'unpitched' if node.find('unpitched') is not None else None
                    if kind is None or (kind=='rest' and is_chord):raise ValueError('Unsupported note content')
                    ids=[x.attrib['id'] for x in node.findall('instrument')]
                    instrument_origin='explicit_note' if ids else 'sole_part_declaration' if len(info['instruments'])==1 else 'unassigned'
                    if not ids and len(info['instruments'])==1:ids=list(info['instruments'])
                    if len(ids)>1 or any(i not in info['instruments'] for i in ids):raise ValueError('Unsupported instrument assignment')
                    instrument=ids[0] if ids else None;inst=info['instruments'].get(instrument,{})
                    n={'id':f'{pid}:measure:{index}:note:{ordinal}','part':pid,'staff':staff,'voice':voice,'line':line,
                       'measure_index':index,'measure_label':label,'source_ordinal':ordinal,'onset_tick':origin+onset,'release_tick':origin+onset+duration,
                       'kind':kind,'chord_member':is_chord,'instrument_id':instrument,'attack':False,
                       'staff_origin':'explicit' if node.find('staff') is not None else 'reader_default',
                       'voice_origin':'explicit' if node.find('voice') is not None else 'reader_default',
                       'instrument_origin':instrument_origin,
                       'tie_types':[x.attrib['type'] for x in node.findall('tie')],
                       'notation_ties':[dict(x.attrib) for x in node.findall('notations/tied')],
                       'articulations':[x.tag for x in node.findall('notations/articulations/*')],
                       'ornaments':ornament_marks(node),
                       'notehead':node.findtext('notehead'),'printed_accidental':node.findtext('accidental'),
                       'written_note_type':node.findtext('type'),
                       'written_dot_count':len(node.findall('dot')),
                       'time_modification':None,
                       'tuplet_marks':[{'attributes':dict(t.attrib),
                           'actual':{'number':t.findtext('tuplet-actual/tuplet-number'),
                                     'type':t.findtext('tuplet-actual/tuplet-type'),
                                     'dots':len(t.findall('tuplet-actual/tuplet-dot'))},
                           'normal':{'number':t.findtext('tuplet-normal/tuplet-number'),
                                     'type':t.findtext('tuplet-normal/tuplet-type'),
                                     'dots':len(t.findall('tuplet-normal/tuplet-dot'))}}
                           for t in node.findall('notations/tuplet')]}
                    tm=node.find('time-modification')
                    if tm is not None:
                        n['time_modification']={'actual_notes':tm.findtext('actual-notes'),
                            'normal_notes':tm.findtext('normal-notes'),
                            'normal_type':tm.findtext('normal-type'),
                            'normal_dots':len(tm.findall('normal-dot'))}
                    if kind=='pitched':
                        n['written_pitch']=_pitch(node.find('pitch'))
                    elif kind=='unpitched':
                        u=node.find('unpitched');n.update(display_step=u.findtext('display-step'),display_octave=u.findtext('display-octave'),
                            nominal_midi_key=inst.get('midi-unpitched_zero_based'),nominal_midi_channel=inst.get('midi-channel_zero_based'))
                    if grace is not None:
                        n['grace']=grace_attributes(grace);n['release_tick']=None;n['written_duration_ticks']=None
                        n['performance_onset_tick']=None;n['performance_release_tick']=None
                        grace_notes.append(n)
                    else:notes.append(n)
                elif tag=='harmony':
                    # Keep literal harmony annotation separate from derived candidates.
                    divisions=_at(division_changes,inherited_divisions,cursor)
                    if divisions is None:raise ValueError('Explicit divisions required')
                    directions.append({'part':pid,'measure_index':index,'tick':origin+cursor+Fraction(node.findtext('offset','0'))/divisions,
                        'harmony_xml':ET.tostring(node,encoding='unicode')})
                    anchor=None
                elif tag not in ('print','barline','sound','grouping','link','bookmark'):
                    raise ValueError('Unsupported measure child '+tag)
            for lo,hi,used,kind in duration_records:
                if _at(division_changes,inherited_divisions,lo)!=used:
                    raise ValueError('Duration read before applicable divisions declaration')
                if kind in ('backup','forward') and any(lo<t<hi for t in division_changes):
                    raise ValueError('Backup/forward crosses divisions change')
            divisions=_at(division_changes,inherited_divisions,extent)
            start_meter=_at(meter_changes,inherited_meter,Fraction(0))
            if start_meter is None:raise ValueError('Explicit meter required at measure start')
            meter=_at(meter_changes,inherited_meter,extent)
            signature,groups=start_meter
            nominal=Fraction(4*signature[0],signature[1]);implicit=measure.get('implicit')=='yes'
            internal=sorted(t for t in meter_changes if 0<t<extent)
            if extent<=0 or any(t>=extent for t in meter_changes) or (not internal and (extent>nominal or (extent!=nominal and not implicit))):
                raise ValueError(f'Nonaligned measure {pid}:{label}: {extent} vs {nominal}')
            row={'measure_index':index,'measure_label':label,'span_ticks':[origin,origin+extent],
                 'signature':list(signature),'implicit':implicit}
            if internal or len(groups)>1 or len(groups[0][0])>1:
                row['meter_regions']=[]
                cuts=[Fraction(0),*internal,extent]
                for lo,hi in zip(cuts,cuts[1:]):
                    sig,group=_at(meter_changes,inherited_meter,lo)
                    row['meter_regions'].append({'span_ticks':[origin+lo,origin+hi],'signature':list(sig),
                        'groups':[{'beats':list(b),'beat_type':u} for b,u in group]})
                row['meter_extent_status']='explicit_extent_with_internal_change' if internal else 'checked_nominal_extent'
            grid.append(row)
            origin+=extent
        _apply_pitch_declarations(notes[part_note_start:]+grace_notes[part_grace_start:],
            sorted(transposition_declarations[part_tr_start:],key=lambda v:v['tick']),
            sorted(part_extraction_metadata[part_ex_start:],key=lambda v:v['tick']))
        grids.append(grid)
    if seen!=set(parts) or not grids or not grids[0] or any(g!=grids[0] for g in grids):raise ValueError('Parts must have identical explicit measure grids')
    ppq=lcm(*divs,*(d['tick'].denominator for d in directions+sound_declarations),
            *(n[k].denominator for n in notes for k in ('onset_tick','release_tick')),
            *(n['onset_tick'].denominator for n in grace_notes),
            *(t.denominator for m in grids[0] for t in m['span_ticks']),
            *(d['tick'].denominator for d in attribute_changes+time_declarations))
    for m in grids[0]:
        m['span_ticks']=[int(t*ppq) for t in m['span_ticks']]
        for region in m.get('meter_regions',[]):region['span_ticks']=[int(t*ppq) for t in region['span_ticks']]
    for n in notes:
        for key in ('onset_tick','release_tick'):n[key]=int(n[key]*ppq)
        n['written_duration_ticks']=n['release_tick']-n['onset_tick']
    for g in grace_notes:g['onset_tick']=int(g['onset_tick']*ppq)
    for d in directions:d['tick']=int(d['tick']*ppq)
    for d in staff_declarations+transposition_declarations+clef_declarations+part_extraction_metadata+sound_declarations+attribute_changes+time_declarations:d['tick']=int(d['tick']*ppq)
    _ties(notes)
    return {'sha256':hashlib.sha256(raw).hexdigest(),'source_format':'linear score-partwise MusicXML',
            'ticks_per_quarter':ppq,'parts':parts,'measures':grids[0],'notes':notes,'grace_notes':grace_notes,'directions':directions,
            'end_tick':grids[0][-1]['span_ticks'][1],'staff_declarations':staff_declarations,'transposition_declarations':transposition_declarations,
            'clef_declarations':clef_declarations,'part_extraction_metadata':part_extraction_metadata,'concert_score_declared':concert_score_declared,'sound_declarations':sound_declarations,'attribute_changes':attribute_changes,'time_declarations':time_declarations}
