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


def _pitch(node, *, allow_microtonal=False):
    if allow_microtonal:
        from .microtonal_pitch import written_coordinate
        return written_coordinate(node.findtext('step'),_int(node.findtext('octave')),node.findtext('alter','0'))
    step=STEPS.index(node.findtext('step'));octave=_int(node.findtext('octave'))
    alter=_int(node.findtext('alter','0'))
    return pitch_coordinates(7*octave+step,12*(octave+1)+NATURAL[step]+alter)


def _transpose(node, *, allow_microtonal=False):
    if node.find('double') is not None:raise ValueError('Transposition doubling is unsupported')
    octave=_int(node.findtext('octave-change','0'))
    diatonic=node.findtext('diatonic')
    dia=_int(diatonic) if diatonic is not None else None
    if allow_microtonal:
        from .microtonal_pitch import transposition_relation
        return transposition_relation(node.findtext('chromatic'),dia,octave)
    return transposition(_int(node.findtext('chromatic')),dia,octave)


def _meter(node, *, allow_unmeasured=False):
    """Keep the declared additive groups and their units, not inferred accents."""
    if node.find('senza-misura') is not None:
        if not allow_unmeasured:raise ValueError('Unmeasured notation requires a separate grid contract')
        if node.findall('beats') or node.findall('beat-type'):raise ValueError('Contradictory unmeasured signature')
        return None,()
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


def _apply_pitch_declarations(notes, transpositions, extractions, *, allow_microtonal=False):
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
        if allow_microtonal:
            from .microtonal_pitch import transpose_coordinate
            concert=transpose_coordinate(w,tr['chromatic'],tr['diatonic'])
        else:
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
            if allow_microtonal:
                from .microtonal_pitch import recover_coordinate
                extracted=recover_coordinate(concert,relation)
            else:extracted=recover_written_pitch(concert,relation)
            n.update(part_extraction_relation=relation,part_extracted_pitch=extracted)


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
        identity=(n['line'],n['written_pitch']['diatonic'],n['written_pitch'].get('nominal_semitones',n['written_pitch']['key']),n['concert_pitch'].get('nominal_semitones',n['concert_pitch']['key']))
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


def read_musicxml(path, *, allow_navigation=False, allow_independent_grids=False, allow_microtonal=False):
    raw=Path(path).read_bytes()
    if b'<!ENTITY' in raw.upper():raise ValueError('XML entities are unsupported')
    try:
        root=ET.fromstring(raw)
    except ET.ParseError as exc:
        raise ValueError('Malformed MusicXML: '+str(exc)) from exc
    if root.tag!='score-partwise':raise ValueError('Only uncompressed score-partwise MusicXML is supported')
    if not allow_navigation and (root.findall('.//repeat') or root.findall('.//ending') or any(set(s.attrib)&{'dacapo','dalsegno','tocoda','fine','segno','coda'} for s in root.findall('.//sound'))):
        raise ValueError('Nonlinear playback navigation is unsupported')
    parts=_parts(root);notes=[];grace_notes=[];cue_notes=[];directions=[];grids=[];divs=[];seen=set();grid_parts=[];staff_declarations=[];transposition_declarations=[];clef_declarations=[];part_extraction_metadata=[];sound_declarations=[];attribute_changes=[];time_declarations=[];barline_events=[]
    concert_score_declared=root.find('defaults/concert-score') is not None
    for part in root.findall('part'):
        pid=part.attrib['id']
        if pid not in parts or pid in seen:raise ValueError('Unknown or duplicate part '+pid)
        seen.add(pid);info=parts[pid];grid=[];origin=Fraction(0);divisions=None;meter=None;staff_meters={}
        part_note_start=len(notes);part_grace_start=len(grace_notes);part_cue_start=len(cue_notes);part_tr_start=len(transposition_declarations);part_ex_start=len(part_extraction_metadata)
        part_measures=part.findall('measure')
        for index,measure in enumerate(part_measures,1):
            cursor=extent=Fraction(0);anchor=None;grace_anchor=None;cue_anchor=None;ordinal=0;local_barlines=[]
            label=measure.attrib.get('number',str(index))
            inherited_divisions=divisions;inherited_meter=meter;division_changes={};meter_changes={};duration_records=[];scoped_changes={};inherited_staff_meters=dict(staff_meters)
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
                        if not allow_independent_grids and (len(times)!=1 or times[0].get('number') is not None):
                            raise ValueError('Independent staff meter requires a separate grid contract')
                        block=set()
                        for time in times:
                            scope=time.get('number')
                            if scope is not None:
                                scope=str(_int(scope))
                                if int(scope)<=0:raise ValueError('Invalid staff meter scope')
                            if scope in block:raise ValueError('Duplicate time signature scope')
                            block.add(scope)
                            value=_meter(time,allow_unmeasured=allow_independent_grids)
                            changes=meter_changes if scope is None else scoped_changes.setdefault(scope,{})
                            if cursor in changes and changes[cursor]!=value:raise ValueError('Conflicting time signatures at one position')
                            changes[cursor]=value
                            declaration={'part':pid,'measure_index':index,'tick':at,
                                'signature':list(value[0]) if value[0] is not None else None,'groups':[{'beats':list(b),'beat_type':u} for b,u in value[1]],
                                'xml':ET.tostring(time,encoding='unicode')}
                            if allow_independent_grids:declaration['staff']=scope
                            time_declarations.append(declaration)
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
                        relation=_transpose(tr,allow_microtonal=allow_microtonal)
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
                        value=_transpose(tr,allow_microtonal=allow_microtonal)
                        if concert_score_declared and (value['declared_chromatic'] or value['declared_diatonic'] not in (None,0)):
                            raise ValueError('Non-octave transpose in declared concert score')
                        value.update(origin='staff_declaration' if staff_scope is not None else 'part_declaration',
                                     declaration_id=f'{pid}:measure:{index}:transpose:{staff_scope or "all"}:{len(transposition_declarations)+1}')
                        record=dict(value,part=pid,staff=staff_scope,measure_index=index,tick=at)
                        block_transpositions.append(record)
                    transposition_declarations.extend(sorted(block_transpositions,key=lambda v:v['staff'] is not None))
                    anchor=None;grace_anchor=None;cue_anchor=None
                elif tag in ('backup','forward','note','direction','sound'):
                    # A chord member uses its anchor's onset, not the advanced cursor.
                    position=(anchor[0] if anchor is not None else cue_anchor[0]) if tag=='note' and node.find('chord') is not None and (anchor is not None or cue_anchor is not None) else cursor
                    divisions=_at(division_changes,inherited_divisions,position,before=tag=='backup' and cursor>0)
                    if divisions is None:raise ValueError('Explicit divisions required')
                    if tag in ('direction','sound'):
                        offset=Fraction(node.findtext('offset','0'))/divisions
                        for sound in ([node] if tag=='sound' else node.findall('sound')):
                            at=origin+cursor+(Fraction(sound.findtext('offset'))/divisions if sound.find('offset') is not None else offset)
                            sound_declarations.append({'part':pid,'measure_index':index,'tick':at,'staff':node.findtext('staff'),
                                'attributes':dict(sound.attrib),'instrument_changes':[{'id':change.get('id'),'xml':ET.tostring(change,encoding='unicode')} for change in sound.findall('instrument-change')],
                                'xml':ET.tostring(sound,encoding='unicode')})
                        if tag=='sound':anchor=None;cue_anchor=None;continue
                        directions.append({'part':pid,'measure_index':index,'tick':origin+cursor+offset,
                            'staff':node.findtext('staff'),'voice':node.findtext('voice'),
                            'words':[x.text for x in node.findall('direction-type/words')],
                            'rehearsals':[x.text for x in node.findall('direction-type/rehearsal')],
                            'dynamics':[x.tag for x in node.findall('direction-type/dynamics/*')],
                            'sound_commands':[dict(x.attrib) for x in node.findall('sound')]})
                        anchor=None;cue_anchor=None;continue
                    grace=node.find('grace') if tag=='note' else None
                    cue=node.find('cue') if tag=='note' else None
                    is_cue=cue is not None
                    if cue is not None and grace is not None:raise ValueError('cue: combined cue and grace declarations unsupported')
                    if grace is not None:
                        if node.find('duration') is not None or node.find('rest') is not None:raise ValueError('Unsupported grace duration/rest')
                        duration=Fraction(0)
                    elif cue is not None and node.find('duration') is None:
                        raise ValueError('cue: cue note without declared written duration unsupported')
                    else:
                        duration=Fraction(node.findtext('duration'))/divisions
                        if duration<=0:raise ValueError('Nonpositive written duration')
                    if tag in ('backup','forward'):
                        previous=cursor;cursor+=duration if tag=='forward' else -duration
                        duration_records.append((min(previous,cursor),max(previous,cursor),divisions,tag))
                        if cursor<0:raise ValueError('Backup precedes measure start')
                        extent=max(extent,cursor);anchor=None;grace_anchor=None;cue_anchor=None;continue
                    ordinal+=1;staff=node.findtext('staff','1');voice=node.findtext('voice','1')
                    line=f'part:{pid}:staff:{staff}:voice:{voice}'
                    is_chord=node.find('chord') is not None
                    if grace is not None:
                        if is_chord and (grace_anchor is None or grace_anchor[1]!=line):raise ValueError('chord_anchor: unsupported grace chord anchor (line or anchor unverifiable)')
                        onset=grace_anchor[0] if is_chord else cursor
                        if not is_chord:grace_anchor=(onset,line)
                        anchor=None;cue_anchor=None
                    elif cue is not None:
                        if is_chord:
                            host=anchor if anchor is not None else cue_anchor
                            if host is None or host[1]!=line or duration>host[2] or host[3]:raise ValueError('chord_anchor: unsupported cue chord anchor (line or anchor unverifiable)')
                            onset=host[0]
                        else:
                            onset=cursor;cursor+=duration;cue_anchor=(onset,line,duration,node.find('rest') is not None);anchor=None
                        grace_anchor=None
                    elif is_chord:
                        if anchor is None or anchor[1]!=line or duration>anchor[2] or anchor[3]:raise ValueError('chord_anchor: unsupported chord anchor (line or anchor unverifiable)')
                        onset=anchor[0];grace_anchor=None;cue_anchor=None
                    else:
                        onset=cursor;cursor+=duration;anchor=(onset,line,duration,node.find('rest') is not None);grace_anchor=None;cue_anchor=None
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
                       'kind':kind,'chord_member':is_chord,'cue':is_cue,'instrument_id':instrument,'attack':False,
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
                        n['written_pitch']=_pitch(node.find('pitch'),allow_microtonal=allow_microtonal)
                    elif kind=='unpitched':
                        u=node.find('unpitched');n.update(display_step=u.findtext('display-step'),display_octave=u.findtext('display-octave'),
                            nominal_midi_key=inst.get('midi-unpitched_zero_based'),nominal_midi_channel=inst.get('midi-channel_zero_based'))
                    if grace is not None:
                        n['grace']=grace_attributes(grace);n['release_tick']=None;n['written_duration_ticks']=None
                        n['performance_onset_tick']=None;n['performance_release_tick']=None
                        grace_notes.append(n)
                    elif cue is not None:
                        # Declared written duration above advanced the cursor and
                        # is kept below as written_duration_ticks, but a cue is
                        # not performed by this part: no performed onset/release,
                        # no metric attack, and no entry in notes/pitched_frames.
                        n['cue']={'attributes':dict(cue.attrib),'xml':ET.tostring(cue,encoding='unicode')}
                        n['performance_onset_tick']=None;n['performance_release_tick']=None
                        n['attack']=False;n['tie_chain_id']=n['id']
                        cue_notes.append(n)
                    else:notes.append(n)
                elif tag=='harmony':
                    # Keep literal harmony annotation separate from derived candidates.
                    divisions=_at(division_changes,inherited_divisions,cursor)
                    if divisions is None:raise ValueError('Explicit divisions required')
                    directions.append({'part':pid,'measure_index':index,'tick':origin+cursor+Fraction(node.findtext('offset','0'))/divisions,
                        'harmony_xml':ET.tostring(node,encoding='unicode')})
                    anchor=None;cue_anchor=None
                elif tag=='barline' and allow_independent_grids:
                    loc=node.get('location','right')
                    if loc not in ('left','middle','right'):raise ValueError('Unsupported barline location')
                    local_barlines.append({'part':pid,'measure_index':index,'location':loc,
                        'tick':cursor if loc=='middle' else None,'bar_style':node.findtext('bar-style'),
                        'xml':ET.tostring(node,encoding='unicode')})
                elif tag not in ('print','barline','sound','grouping','link','bookmark'):
                    raise ValueError('Unsupported measure child '+tag)
            for lo,hi,used,kind in duration_records:
                if _at(division_changes,inherited_divisions,lo)!=used:
                    raise ValueError('Duration read before applicable divisions declaration')
                if kind in ('backup','forward') and any(lo<t<hi for t in division_changes):
                    raise ValueError('Backup/forward crosses divisions change')
            divisions=_at(division_changes,inherited_divisions,extent)
            start_meter=_at(meter_changes,inherited_meter,Fraction(0))
            meter=_at(meter_changes,inherited_meter,extent)
            implicit=measure.get('implicit')=='yes'
            internal=sorted(t for t in meter_changes if 0<t<extent)
            scopes=set(inherited_staff_meters)|set(scoped_changes)
            if extent<=0 or any(t>=extent for changes in [meter_changes,*scoped_changes.values()] for t in changes):
                raise ValueError(f'Invalid explicit extent {pid}:{label}')
            if start_meter is None and not scopes:raise ValueError('Explicit meter required at measure start')
            signature,groups=start_meter if start_meter is not None else (None,())
            nominal=Fraction(4*signature[0],signature[1]) if signature is not None else None
            boundary_measure=index==1 or index==len(part_measures)
            nonaligned_explicit=(nominal is not None and not scopes and not internal and not implicit
                and extent!=nominal and boundary_measure)
            if nominal is not None and extent!=nominal and nonaligned_explicit:
                row_status=('explicit_extent_non_aligned_nominal',nominal)
            elif nominal is not None and not scopes and not internal and (extent>nominal or (extent!=nominal and not implicit)):
                raise ValueError(f'Nonaligned measure {pid}:{label}: {extent} vs {nominal}')
            else:row_status=None
            row={'measure_index':index,'measure_label':label,'span_ticks':[origin,origin+extent],
                 'signature':list(signature) if signature is not None else None,'implicit':implicit}
            def region(lo,hi,value):
                sig,group=value
                return {'span_ticks':[origin+lo,origin+hi],'signature':list(sig) if sig is not None else None,
                    'groups':[{'beats':list(b),'beat_type':u} for b,u in group]}
            if start_meter is not None and (signature is None or internal or len(groups)>1 or len(groups[0][0])>1):
                cuts=[Fraction(0),*internal,extent]
                row['meter_regions']=[region(lo,hi,_at(meter_changes,inherited_meter,lo)) for lo,hi in zip(cuts,cuts[1:])]
                row['meter_extent_status']='explicit_extent_with_internal_change' if internal else 'unmeasured_explicit_extent' if signature is None else 'checked_nominal_extent'
            if scopes:
                def state_at(t):
                    default=inherited_meter;overrides=dict(inherited_staff_meters)
                    for date in sorted({d for d in meter_changes if d<=t}|{d for changes in scoped_changes.values() for d in changes if d<=t}):
                        if date in meter_changes:default=meter_changes[date];overrides={}
                        for staff,changes in scoped_changes.items():
                            if date in changes:overrides[staff]=changes[date]
                    return default,overrides
                local_notes=notes[part_note_start:]+grace_notes[part_grace_start:]+cue_notes[part_cue_start:]
                used={n['staff'] for n in local_notes if n['measure_index']==index}
                declared_counts=[d['staff_count'] for d in staff_declarations if d['part']==pid and d['tick']<=origin]
                known=used|scopes|({str(i) for i in range(1,declared_counts[-1]+1)} if declared_counts else set())
                cuts=sorted({Fraction(0),extent,*meter_changes,*(t for changes in scoped_changes.values() for t in changes)})
                row['staff_meter_regions']={}
                for staff in sorted(known,key=int):
                    regions=[]
                    for lo,hi in zip(cuts,cuts[1:]):
                        default,overrides=state_at(lo);value=overrides.get(staff,default)
                        if value is None:raise ValueError(f'Missing meter for staff {pid}:{staff} at {origin+lo}')
                        r=region(lo,hi,value);r['scope']='staff' if staff in overrides else 'part'
                        if regions and all(regions[-1][k]==r[k] for k in ('signature','groups','scope')):
                            regions[-1]['span_ticks'][1]=r['span_ticks'][1]
                        else:regions.append(r)
                    row['staff_meter_regions'][staff]=regions
                _,staff_meters=state_at(extent)
                row['meter_extent_status']='explicit_container_extent_not_staff_bar_proof'
            if row_status is not None:
                row['meter_extent_status'],row['nominal_extent_ticks']=row_status
            for bar in local_barlines:
                loc=bar['location'];local=Fraction(0) if loc=='left' else extent if loc=='right' else bar['tick']
                if not 0<=local<=extent:raise ValueError('Barline outside container')
                bar['tick']=origin+local
                barline_events.append(bar)
            grid.append(row)
            origin+=extent
        _apply_pitch_declarations(notes[part_note_start:]+grace_notes[part_grace_start:]+cue_notes[part_cue_start:],
            sorted(transposition_declarations[part_tr_start:],key=lambda v:v['tick']),
            sorted(part_extraction_metadata[part_ex_start:],key=lambda v:v['tick']),allow_microtonal=allow_microtonal)
        grids.append(grid);grid_parts.append(pid)
    if seen!=set(parts) or not grids or any(not g for g in grids):raise ValueError('Missing explicit part measure grid')
    shared=all(g==grids[0] for g in grids) and not any(m.get('staff_meter_regions') or m['signature'] is None or any(r['signature'] is None for r in m.get('meter_regions',[])) for g in grids for m in g)
    if not shared and not allow_independent_grids:raise ValueError('Parts must have identical explicit measure grids')
    ppq=lcm(*divs,*(d['tick'].denominator for d in directions+sound_declarations+clef_declarations),
            *(n[k].denominator for n in notes for k in ('onset_tick','release_tick')),
            *(n[k].denominator for n in cue_notes for k in ('onset_tick','release_tick')),
            *(n['onset_tick'].denominator for n in grace_notes),
            *(t.denominator for g in grids for m in g for t in m['span_ticks']),
            *(m['nominal_extent_ticks'].denominator for g in grids for m in g if 'nominal_extent_ticks' in m),
            *(d['tick'].denominator for d in attribute_changes+time_declarations+barline_events))
    for grid in grids:
        for m in grid:
            m['span_ticks']=[int(t*ppq) for t in m['span_ticks']]
            if 'nominal_extent_ticks' in m:m['nominal_extent_ticks']=int(m['nominal_extent_ticks']*ppq)
            for r in m.get('meter_regions',[])+[r for rr in m.get('staff_meter_regions',{}).values() for r in rr]:
                r['span_ticks']=[int(t*ppq) for t in r['span_ticks']]
    for n in notes:
        for key in ('onset_tick','release_tick'):n[key]=int(n[key]*ppq)
        n['written_duration_ticks']=n['release_tick']-n['onset_tick']
    for g in grace_notes:g['onset_tick']=int(g['onset_tick']*ppq)
    for c in cue_notes:
        c['written_duration_ticks']=int((c['release_tick']-c['onset_tick'])*ppq)
        c['onset_tick']=int(c['onset_tick']*ppq);c['release_tick']=None
    for d in directions:d['tick']=int(d['tick']*ppq)
    for d in staff_declarations+transposition_declarations+clef_declarations+part_extraction_metadata+sound_declarations+attribute_changes+time_declarations+barline_events:d['tick']=int(d['tick']*ppq)
    _ties(notes)
    result={'sha256':hashlib.sha256(raw).hexdigest(),'source_format':'linear score-partwise MusicXML',
            'ticks_per_quarter':ppq,'parts':parts,'measures':grids[0] if shared else [],'notes':notes,'grace_notes':grace_notes,'cue_notes':cue_notes,'directions':directions,
            'end_tick':max(g[-1]['span_ticks'][1] for g in grids),'staff_declarations':staff_declarations,'transposition_declarations':transposition_declarations,
            'clef_declarations':clef_declarations,'part_extraction_metadata':part_extraction_metadata,'concert_score_declared':concert_score_declared,'sound_declarations':sound_declarations,'attribute_changes':attribute_changes,'time_declarations':time_declarations}

    if allow_independent_grids:
        result.update(part_measures=dict(zip(grid_parts,grids)), shared_measure_grid=shared, explicit_barlines=barline_events,
                      grid_contract='part-local explicit containers and barlines on common quarter clock; unmeasured spans have no nominal meter; no inferred staff barlines or perceptual accents')
    return result
