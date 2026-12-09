"""Representation audit of an existing linear percussion score.

The added meter groupings are explicitly proposed notations, not evidence of
the original composer's meter. The note events and written durations are not
changed; a temporary XML is read through the actual score analysis route.
"""
from collections import Counter
from fractions import Fraction
from pathlib import Path
import xml.etree.ElementTree as ET

from .notation_relations import analyze_score_notation


def _child(parent, tag, text=None):
    child = ET.SubElement(parent, tag)
    if text is not None:
        child.text = str(text)
    return child


def _time(attributes, pairs):
    t = _child(attributes, 'time')
    for beats, unit in pairs:
        _child(t, 'beats', beats)
        _child(t, 'beat-type', unit)


def _events(score):
    ppq = score['ticks_per_quarter']
    return Counter((n['id'], n['line'], n['kind'], n['instrument_id'],
                    n.get('nominal_midi_key'),
                    str(n.get('written_pitch')), str(n.get('concert_pitch')),
                    Fraction(n['onset_tick'], ppq), Fraction(n['release_tick'], ppq),
                    n['attack']) for n in score['notes'])


def audit_timed_attributes(source, original, midi, out):
    """Re-encode a selected existing 4/4 percussion bar without new events."""
    root = ET.parse(source).getroot()
    parts = root.findall('part')
    if len(parts) != 1:
        raise ValueError('Projection requires one linear percussion part')
    measures = parts[0].findall('measure')
    if len(measures) < 2:
        raise ValueError('Projection requires two existing measures')
    first, following = measures[:2]
    attributes = first.find('attributes')
    if attributes is None or len(first.findall('attributes')) != 1:
        raise ValueError('Projection requires one initial attribute block')
    div = int(attributes.findtext('divisions'))
    old_time = attributes.find('time')
    if old_time is None or (old_time.findtext('beats'), old_time.findtext('beat-type')) != ('4', '4'):
        raise ValueError('Projection requires source 4/4')
    if first.findall('backup') or first.findall('forward') or first.findall('.//grace'):
        raise ValueError('Projection requires a linear note/chord stream')
    if any(n['kind'] == 'pitched' for n in original['score']['notes']):
        raise ValueError('Projection limited to unpitched notation')
    pos = list(attributes).index(old_time)
    attributes.remove(old_time)
    _time(attributes, [('2+2', 4)])
    new_time = attributes.find('time')
    attributes.remove(new_time)
    attributes.insert(pos, new_time)
    cursor = Fraction(0)
    changed = False
    for node in list(first):
        if node.tag == 'note' and node.find('chord') is None and cursor == 2 and not changed:
            change = ET.Element('attributes')
            _child(change, 'divisions', div * 2)
            _time(change, [(1, 4), (2, 8)])
            first.insert(list(first).index(node), change)
            changed = True
        if node.tag == 'note':
            duration = node.find('duration')
            value = int(duration.text)
            if node.find('chord') is None:
                cursor += Fraction(value, div)
            if changed:
                duration.text = str(value * 2)
        elif changed and node.tag in ('direction', 'sound', 'harmony'):
            for offset in node.iter('offset'):
                offset.text = str(Fraction(offset.text) * 2)
    if not changed or cursor != 4:
        raise ValueError('No suitable exact midpoint in source bar')
    restore = ET.Element('attributes')
    _child(restore, 'divisions', div)
    _time(restore, [(4, 4)])
    following.insert(0, restore)
    path = Path(out) / 'timed-attributes-projection.musicxml'
    ET.ElementTree(root).write(path, encoding='utf-8', xml_declaration=True)
    projected = analyze_score_notation(path, midi)
    a, b = _events(original['score']), _events(projected['score'])
    def alignment(report):
        x = report['midi_alignment']
        return x['correspondence_summary'] if x else None
    return {
        'contract': 'Temporary re-encoding of existing note events; additive groups and mixed meter are proposed representation only, not source meter or perceived accent.',
        'source_sha256': original['score']['sha256'],
        'projection_sha256': projected['score']['sha256'],
        'summary': {'source_events': sum(a.values()), 'projected_events': sum(b.values()),
                    'identical_event_multiset': a == b,
                    'preserved_events': sum((a & b).values()),
                    'source_ppq': original['score']['ticks_per_quarter'],
                    'projected_ppq': projected['score']['ticks_per_quarter']},
        'source_first_measure': original['score']['measures'][0],
        'projected_first_measure': projected['score']['measures'][0],
        'restored_second_measure': projected['score']['measures'][1],
        'timed_attributes': [x for x in projected['score']['attribute_changes'] if x['measure_index'] <= 2],
        'source_midi_alignment': alignment(original),
        'projected_midi_alignment': alignment(projected),
    }
