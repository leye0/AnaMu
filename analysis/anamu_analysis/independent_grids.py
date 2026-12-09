"""Explicit local metric grids, independent of the notes on their common clock."""
from collections import Counter
from fractions import Fraction
import xml.etree.ElementTree as ET
from .musicxml_io import read_musicxml
from .notation_relations import score_midi_alignment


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


def analyze_independent_grids(path,out,projection=None,midi=None):
    score=read_musicxml(path,allow_independent_grids=True)
    report={'summary':grid_summary(score),'score':score}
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
        'scope':'Representation projection on existing music; no assertion of intended polymeter.'}
    if midi is not None:
        align=score_midi_alignment(other,midi)
        report['projection']['midi_alignment_summary']={k:align[k] for k in ('matched_attack_events','score_mapped_attacks','midi_attacks','duration_equal_events_in_equal_groups')}
    return report
