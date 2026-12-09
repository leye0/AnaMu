"""Explicit local metric grids, independent of the notes on their common clock."""
from collections import Counter
from fractions import Fraction
import xml.etree.ElementTree as ET
from .musicxml_io import read_musicxml
from .notation_relations import score_midi_alignment, score_frames, spelling_contexts, enharmonic_groups


def grid_summary(score):
    grids=score['part_measures']
    boundaries={p:{t for m in ms for t in m['span_ticks']} for p,ms in grids.items()}
    common=set.intersection(*boundaries.values())
    def q(t):return str(Fraction(t,score['ticks_per_quarter']))
    return {'shared_measure_grid':score['shared_measure_grid'],
            'part_measure_counts':{p:len(ms) for p,ms in grids.items()},
            'part_ends_quarters':{p:q(ms[-1]['span_ticks'][1]) for p,ms in grids.items()},
            'common_container_boundaries_quarters':[q(t) for t in sorted(common)],
            'noncommon_container_boundaries_quarters':{p:[q(t) for t in sorted(ts-common)] for p,ts in boundaries.items()},
            'unmeasured_container_count':sum(any(r['signature'] is None for r in m.get('meter_regions',[])) or any(r['signature'] is None for rr in m.get('staff_meter_regions',{}).values() for r in rr) for ms in grids.values() for m in ms),
            'explicit_middle_barlines':[{**b,'quarter':q(b['tick'])} for b in score['explicit_barlines'] if b['location']=='middle'],
            'staff_scoped_container_count':sum(bool(m.get('staff_meter_regions')) for ms in grids.values() for m in ms),
            'written_events':len(score['notes']),
            'written_attacks':sum(n['attack'] for n in score['notes']),
            'grace_events':len(score['grace_notes']),
            'limit':'Container boundaries are not inferred accents or independent staff barlines.'}


def _event_key(n,ppq):
    return (n['part'],n['staff'],n['voice'],n['kind'],str(Fraction(n['onset_tick'],ppq)),
            str(Fraction(n['release_tick'],ppq)) if n['release_tick'] is not None else None,
            repr(n.get('written_pitch')),repr(n.get('concert_pitch')),n.get('instrument_id'),
            n.get('nominal_midi_key'),n['attack'],tuple(n['tie_types']),repr(n.get('grace')))


def _time(attributes,beats,unit,staff=None):
    t=ET.Element('time',{} if staff is None else {'number':staff})
    ET.SubElement(t,'beats').text=beats
    ET.SubElement(t,'beat-type').text=str(unit)
    following={'staves','part-symbol','instruments','clef','staff-details','transpose','for-part','directive','measure-style'}
    index=next((i for i,node in enumerate(attributes) if node.tag in following),len(attributes))
    attributes.insert(index,t)


def _projection(path,out,mode):
    """Only change metric representation of existing music, never note content."""
    root=ET.parse(path);parts=root.findall('part')
    if mode=='staff':
        part=parts[0];attrs=part.find('measure/attributes')
        if attrs is None or int(attrs.findtext('staves','1'))<2:raise ValueError('Projection requires two declared staves')
        time=attrs.find('time')
        if time is None or time.findtext('beats')!='4' or time.findtext('beat-type')!='4':raise ValueError('Projection expects 4/4 source')
        attrs.remove(time)
        _time(attrs,'3+1',4,'1');_time(attrs,'2+2',4,'2')
    elif mode=='unmeasured':
        if len(parts)!=1:raise ValueError('Projection requires one part')
        first,second=parts[0].findall('measure')[:2]
        attrs=first.find('attributes');time=attrs.find('time')
        if time is None or time.findtext('beats')!='4' or time.findtext('beat-type')!='4':raise ValueError('Projection expects 4/4 source')
        time.clear();ET.SubElement(time,'senza-misura')
        restore=second.find('attributes')
        if restore is None:restore=ET.Element('attributes');second.insert(0,restore)
        if restore.find('time') is not None:raise ValueError('Unexpected restoration signature')
        _time(restore,'4',4)
        if first.findall('backup') or first.findall('forward'):raise ValueError('Projection expects linear note stream')
        divisions=int(attrs.findtext('divisions'));cursor=0
        for node in list(first):
            if node.tag=='note' and node.find('chord') is None:
                if cursor==2*divisions:
                    bar=ET.Element('barline',location='middle');ET.SubElement(bar,'bar-style').text='dotted'
                    first.insert(list(first).index(node),bar);break
                cursor+=int(node.findtext('duration'))
        else:raise ValueError('No existing event at middle barline')
    elif mode=='part':
        if len(parts)<2:raise ValueError('Projection requires multiple parts')
        part=parts[0];first,second,third=part.findall('measure')[:3]
        attrs=first.find('attributes');time=attrs.find('time')
        if time is None or time.findtext('beats')!='4' or time.findtext('beat-type')!='4':raise ValueError('Projection expects 4/4 source')
        if any(m.findall('backup') or m.findall('barline') for m in (first,second)) or second.find('attributes') is not None:
            raise ValueError('Projection requires simple consecutive measures')
        time.find('beats').text='8'
        for node in list(second):first.append(node)
        part.remove(second)
        restore=third.find('attributes')
        if restore is None:restore=ET.Element('attributes');third.insert(0,restore)
        if restore.find('time') is not None:raise ValueError('Unexpected existing restoration signature')
        _time(restore,'4',4)
    else:raise ValueError('Unknown projection')
    target=out/'grid-projection.musicxml';root.write(target,encoding='utf-8',xml_declaration=True)
    return target


def event_metric_addresses(score):
    """Local coordinates, not an inferred beat/group assignment."""
    ppq=score['ticks_per_quarter']
    containers={(p,m['measure_index']):m for p,ms in score['part_measures'].items() for m in ms}
    for n in score['notes']+score['grace_notes']:
        m=containers[n['part'],n['measure_index']];t=n['onset_tick']
        regions=m.get('staff_meter_regions',{}).get(n['staff'],m.get('meter_regions',[]))
        region=next((r for r in regions if r['span_ticks'][0]<=t<r['span_ticks'][1]),None)
        if region is None and not regions:region={'span_ticks':m['span_ticks'],'signature':m['signature'],'groups':None}
        yield {'note_id':n['id'],'part':n['part'],'staff':n['staff'],'measure_index':m['measure_index'],
               'measure_label':m['measure_label'],'container_offset_quarters':str(Fraction(t-m['span_ticks'][0],ppq)),
               'metric_region':region,'region_offset_quarters':str(Fraction(t-region['span_ticks'][0],ppq)) if region else None,
               'metric_status':'outside_region' if region is None else 'unmeasured' if region['signature'] is None else 'declared_meter'}


def analyze_independent_grids(path,out,projection=None,midi=None):
    score=read_musicxml(path,allow_independent_grids=True)
    frames=list(score_frames(score));lookup={n['id']:n for n in score['notes']}
    report={'summary':grid_summary(score),'score':score,'event_metric_addresses':list(event_metric_addresses(score)),
            'pitched_frames':frames,'spelling_contexts':list(spelling_contexts(frames,lookup)),
            'enharmonic_groups':list(enharmonic_groups(frames,lookup))}
    if midi is not None:
        report['midi_alignment']=score_midi_alignment(score,midi)
    if projection is None:return report
    target=_projection(path,out,projection)
    other=read_musicxml(target,allow_independent_grids=True)
    left=Counter(_event_key(n,score['ticks_per_quarter']) for n in score['notes']+score['grace_notes'])
    right=Counter(_event_key(n,other['ticks_per_quarter']) for n in other['notes']+other['grace_notes'])
    report['projection']={'mode':projection,'summary':grid_summary(other),
        'event_multiset':{'source':sum(left.values()),'projected':sum(right.values()),'preserved':sum((left&right).values()),
                          'missing':sum((left-right).values()),'additional':sum((right-left).values())},
        'first_containers':{p:ms[:3] for p,ms in other['part_measures'].items()},
        'time_declarations':other['time_declarations'],
        'metric_address_status_counts':dict(Counter(r['metric_status'] for r in event_metric_addresses(other))),
        'scope':'Representation projection on existing music; no assertion of intended polymeter.'}
    if midi is not None:
        align=score_midi_alignment(other,midi)
        report['projection']['midi_alignment_summary']={k:align[k] for k in ('matched_attack_events','score_mapped_attacks','midi_attacks','duration_equal_events_in_equal_groups')}
    return report
