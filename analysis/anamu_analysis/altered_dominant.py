"""Distinguish dominant-shell alterations, their spelling alternatives and endpoints."""
from collections import defaultdict
from .harmonic_paths import dominant_edge

# Pitch-class labels are hypotheses, not notation or interchangeable functions.
ALTERATIONS = {1: ('flat_ninth',), 3: ('sharp_ninth', 'minor_third_enharmonic'),
               6: ('flat_fifth', 'sharp_eleventh'), 8: ('sharp_fifth', 'flat_thirteenth')}


def alteration_description(root, relative_pc, keys):
    if relative_pc not in ALTERATIONS:
        return None
    relative = {(key-root)%12 for key in keys}
    return {'relative_pc':relative_pc, 'pitch_class':(root+relative_pc)%12,
            'spelling_hypotheses':list(ALTERATIONS[relative_pc]),
            'natural_fifth_present':7 in relative,
            'natural_ninth_present':2 in relative,
            'major_third_present':4 in relative,
            'natural_thirteenth_present':9 in relative}


def _layer(note):
    return (note['track'],note['channel'])


def _parts(anchor, lookup):
    parts=defaultdict(list)
    for uid in anchor['note_ids']:
        n=lookup[uid]; parts[_layer(n)].append(n)
    return parts


def _endpoint(note, source_parts, following_parts):
    line=_layer(note)
    if len(source_parts[line])!=1 or len(following_parts.get(line,()))!=1:
        return None
    target=following_parts[line][0]
    return {'note_id':target['id'],'key':target['midi_key'],'tick':target['onset_tick'],
            'move_semitones':target['midi_key']-note['midi_key']}


def coattack_alterations(paths, features):
    if paths['status']!='observed':
        return []
    lookup={n['id']:n for n in features['notes']}
    anchors=paths['anchors']; horizon=paths['max_gap_quarters']*features['ticks_per_quarter']
    output=[]
    for i,a in enumerate(anchors):
        candidates=[c for c in a['coattack_candidates'] if c['quality']=='dominant7' and
                    set(c['extension_intervals']) & ALTERATIONS.keys()]
        if not candidates:
            continue
        following=anchors[i+1] if i+1<len(anchors) and anchors[i+1]['tick']-a['tick']<=horizon else None
        parts=_parts(a,lookup); next_parts=_parts(following,lookup) if following else {}
        rows=[]
        for c in candidates:
            root=c['root_pc']; descriptions=[]
            for pc in sorted(set(c['extension_intervals']) & ALTERATIONS.keys()):
                description=alteration_description(root,pc,a['keys'])
                evidence=[]
                for uid in a['note_ids']:
                    n=lookup[uid]
                    if (n['midi_key']-root)%12!=pc:
                        continue
                    evidence.append({'note_id':uid,'key':n['midi_key'],'line':list(_layer(n)),
                                     'next_anchor_endpoint':_endpoint(n,parts,next_parts)})
                descriptions.append(dict(description,note_evidence=evidence))
            rows.append({'chord':c,'alterations':descriptions,
                         'following_root_relation':dominant_edge(a,following) if following else None})
        output.append({'kind':'coattack_altered_dominant','span_ticks':[a['tick'],following['tick'] if following else a['tick']],
                       'source_anchor':a,'following_anchor':following,'readings':rows})
    return output


def melodic_alterations(melodic, lines):
    if melodic['status']!='observed':
        return []
    next_notes={a['id']:b for notes in lines.values() for a,b in zip(notes,notes[1:])}
    rows=[]
    for window in melodic['relations']:
        for comparison in window['comparisons']:
            c=comparison['reading']
            if c['quality']!='dominant7':
                continue
            root=c['root_pc']; roles={n['note_id']:n for n in comparison['notes']}
            for n in comparison['notes']:
                if n['role']!='modeled_extension' or n['relative_pc'] not in ALTERATIONS:
                    continue
                keys=window['background']['keys']+[n['key']]
                desc=alteration_description(root,n['relative_pc'],keys)
                following=next_notes.get(n['note_id']); after=roles.get(following['id']) if following else None
                transition=None
                if after is not None:
                    transition={'following_note':after,'move_semitones':after['key']-n['key'],
                                'gap_ticks':after['tick']-n['release_tick'],
                                'next_is_background_core':after['role']=='core_member'}
                rows.append({'kind':'melodic_dominant_alteration','span_ticks':window['span_ticks'],
                             'line':window['line'],'background':window['background'],'chord':c,
                             'note':n,'alteration':desc,'already_in_background':n['pitch_class_in_background'],
                             'next_within_same_background':transition,
                             'scales_covering_all_target_notes':comparison['scales_covering_all_target_notes']})
    return rows


def altered_dominant_context(features, paths, melodic, lines):
    return {'coattack_status':paths['status'],'melodic_status':melodic['status'],
            'relations':coattack_alterations(paths,features)+melodic_alterations(melodic,lines)}
