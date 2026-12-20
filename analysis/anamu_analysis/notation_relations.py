"""Spelled intervals, written sonorities and context on the shared tonal kernel."""
from collections import Counter, defaultdict
from fractions import Fraction
from itertools import combinations
from .tonal_relations import dominant_relation
from .tonal_context import tritone_substitution
from .chromatic_relations import diminished_relations, augmented_sixth_relations
from .percussion_relations import attack_layout, gate_evidence_available
from .musicxml_io import NATURAL, read_musicxml
from .score_event_correspondence import (attack_group_evidence, summarize_attack_groups,
    temporal_correspondence, offset_hypotheses)
from .written_continuity import written_continuity
from .written_layout import musicxml_layout
from .instrument_transposition import transposition_report
from .written_ornaments import written_ornaments
from .written_subdivision import written_subdivision


def spelled_interval(a,b):
    from .pitch_coordinates import spelled_interval as relation
    return relation(a,b)


SHAPES={'diminished7':((0,0),(2,3),(4,6),(6,9)),
        'dominant7':((0,0),(2,4),(4,7),(6,10)),
        'dominant7_without_fifth':((0,0),(2,4),(6,10)),
        'german_sixth':((0,0),(2,4),(4,7),(5,10)),
        'major_triad':((0,0),(2,4),(4,7)),
        'minor_triad':((0,0),(2,3),(4,7))}


def spelled_shapes(notes):
    """Exact spelling templates, retaining inversions and all root candidates."""
    if not notes or any(n['concert_pitch']['diatonic'] is None for n in notes):return None
    def cls(n):
        p=n['concert_pitch'];return p['diatonic']%7,p['key']%12
    groups=defaultdict(list)
    for n in notes:groups[cls(n)].append(n)
    lowest=min(n['concert_pitch']['key'] for n in notes)
    bass_classes={cls(n) for n in notes if n['concert_pitch']['key']==lowest}
    results=[]
    for (step,pc),roots in sorted(groups.items()):
        relative={((d-step)%7,(p-pc)%12) for d,p in groups}
        for name,shape in SHAPES.items():
            if relative!=set(shape) or name=='german_sixth' and bass_classes!={(step,pc)}:continue
            results.append({'shape':name,'anchor_pc':pc,'anchor_spelling':roots[0]['concert_pitch'],
                            'anchor_ids':[n['id'] for n in roots], 'anchor_at_bass':bass_classes=={(step,pc)}})
    return results


def _singletons(notes):
    groups=defaultdict(list)
    for n in notes:groups[n['line']].append(n)
    return {k:v[0] for k,v in groups.items() if len(v)==1}


def score_frames(score):
    changes=defaultdict(lambda:{'start':[],'end':[]})
    for n in score['notes']:
        if n['kind']=='pitched':
            changes[n['onset_tick']]['start'].append(n);changes[n['release_tick']]['end'].append(n)
    ticks=sorted(changes);active={}
    for i,t in enumerate(ticks[:-1]):
        for n in changes[t]['end']:active.pop(n['id'],None)
        for n in changes[t]['start']:active[n['id']]=n
        if not active:continue
        notes=sorted(active.values(),key=lambda n:(n['concert_pitch']['key'],n['id']))
        lines=_singletons(notes);keys=[n['concert_pitch']['key'] for n in notes]
        yield {'span':[t,ticks[i+1]],'keys':sorted(set(keys)),'registered_multiset':keys,
               'lines':{k:n['concert_pitch']['key'] for k,n in lines.items()} if len(lines)==len(notes) else None,
               'note_ids':[n['id'] for n in notes],'spelled_shapes':spelled_shapes(notes)}


def _motions(a,b,lookup):
    x,y=(_singletons([lookup[i] for i in f['note_ids']]) for f in (a,b))
    return [{'line':k,'source_id':x[k]['id'],'target_id':y[k]['id'],
             'written':spelled_interval(x[k]['written_pitch'],y[k]['written_pitch']),
             'concert':spelled_interval(x[k]['concert_pitch'],y[k]['concert_pitch']),
             'same_tie_chain':x[k]['tie_chain_id']==y[k]['tie_chain_id']} for k in sorted(x.keys()&y.keys())]


def _annotate(hypothesis,shapes,name,pc):
    supported=None if shapes is None else any(s['shape'] in name and s['anchor_pc']==pc for s in shapes)
    return dict(hypothesis,spelled_shape_compatible=supported)


def spelling_contexts(frames,lookup):
    for i,current in enumerate(frames):
        prior=frames[i-1] if i and frames[i-1]['span'][1]==current['span'][0] else None
        following=frames[i+1] if i+1<len(frames) and current['span'][1]==frames[i+1]['span'][0] else None
        later=frames[i+2] if following and i+2<len(frames) and following['span'][1]==frames[i+2]['span'][0] else None
        shapes=current['spelled_shapes'];candidates=[]
        for h in diminished_relations(prior,current,following):
            if h['relation']=='diminished_leading_tone_reading':
                h=_annotate(h,shapes,('diminished7',),h['leading_tone_pc'])
                # A later root-position arrival is an additional local witness, not modulation.
                witnesses=[]
                for j in range(i+1,min(i+7,len(frames)-1)):
                    if frames[j-1]['span'][1]!=frames[j]['span'][0] or frames[j]['span'][1]!=frames[j+1]['span'][0]:break
                    for d in dominant_relation(frames[j],frames[j+1]):
                        if d['quality']=='seventh' and d['expected_target_pc']==h['target_pc'] and d['arrival_modes']:
                            witnesses.append({'from_frame':j,'to_frame':j+1,'relation':d})
                    h['later_compatible_dominant_arrivals']=witnesses
            elif h['relation']=='common_tone_diminished_neighbor_candidate':
                # Whole-collection neighbor pattern: no single anchor pc.
                # Compatibility is the existence of a diminished7 spelling
                # at this frame, not a certified root or function.
                h=dict(h,spelled_shape_compatible=(None if shapes is None else
                    any(s['shape']=='diminished7' for s in shapes)))
            candidates.append(h)
        if following:
            enharmonic_roots=set()
            for h in augmented_sixth_relations(current,following,later):
                if h['relation']=='german_sixth_preparation_candidate':
                    candidates.append(_annotate(h,shapes,('german_sixth',),h['enharmonic_dominant_root_pc']))
                elif h['relation']=='enharmonic_dominant_seventh_reading':
                    # Same keys, same root class as the german preparation:
                    # keep both readings side by side. The enharmonic
                    # equivalence alone certifies no spelling or function;
                    # spelled_shape_compatible is checked against the
                    # actually written dominant7 shape, separately from
                    # the german_sixth shape above.
                    enharmonic_roots.add(h['dominant_root_pc'])
                    candidates.append(_annotate(h,shapes,
                        ('dominant7','dominant7_without_fifth'),h['dominant_root_pc']))
            for h in dominant_relation(current,following):
                # A root already represented by its enharmonic reading at
                # this frame is not duplicated as an ordinary dominant.
                if h['quality']=='seventh' and h['dominant_root_pc'] not in enharmonic_roots:
                    candidates.append(_annotate(dict(h,relation='dominant_seventh_candidate'),shapes,
                        ('dominant7','dominant7_without_fifth'),h['dominant_root_pc']))
            for h in tritone_substitution(current,following):
                candidates.append(_annotate(h,shapes,('dominant7',),h['substitute_root_pc']))
        if candidates or shapes and any(s['shape'] in ('german_sixth','diminished7','dominant7','dominant7_without_fifth') for s in shapes):
            notes=[lookup[uid] for uid in current['note_ids']]
            intervals=[{'ids':[a['id'],b['id']],'interval':spelled_interval(a['concert_pitch'],b['concert_pitch'])} for a,b in combinations(notes,2)]
            yield {'frame_index':i,'span_ticks':current['span'],'spelled_shapes':shapes,'spelled_intervals':intervals,
                   'prior_frame_index':i-1 if prior else None,'following_frame_index':i+1 if following else None,
                   'line_motions':_motions(current,following,lookup) if following else [],'candidates':candidates}


def enharmonic_groups(frames,lookup):
    groups=defaultdict(lambda:defaultdict(list))
    for i,f in enumerate(frames):
        notes=[lookup[uid] for uid in f['note_ids']]
        if len(f['keys'])<3 or any(n['concert_pitch']['diatonic'] is None for n in notes):continue
        spelling=tuple(sorted((n['concert_pitch']['key'],n['concert_pitch']['diatonic']) for n in notes))
        groups[tuple(f['registered_multiset'])][spelling].append(i)
    for keys,variants in sorted(groups.items()):
        if len(variants)>1:
            yield {'registered_multiset':keys,'variants':[{'spelling_coordinates':s,'frame_indices':indices,
                        'representative_note_ids':frames[indices[0]]['note_ids']} for s,indices in sorted(variants.items(),key=lambda row:row[1][0])]}


def score_percussion_layouts(score):
    notes=[n for n in score['notes'] if n['kind']=='unpitched' and n['attack']]
    track={part:i for i,part in enumerate(score['parts'])}
    mapped=[dict(n,track=track[n['part']],channel=n['nominal_midi_channel'],midi_key=n['nominal_midi_key'],velocity=None) for n in notes
            if n['nominal_midi_key'] is not None and n['nominal_midi_channel'] is not None]
    for m in score['measures']:
        a,b=m['span_ticks'];events=[n for n in notes if a<=n['onset_tick']<b]
        if not events:continue
        row=attack_layout(mapped,a,b,False)
        yield dict(row,measure_index=m['measure_index'],part_by_track=list(score['parts']),
            all_unpitched_attacks=len(events),unmapped_ids=[n['id'] for n in events if n['nominal_midi_key'] is None or n['nominal_midi_channel'] is None],
            written_part_counts=sorted(Counter(n['part'] for n in events).items()),
            instrument_counts=sorted(Counter(n['instrument_id'] or 'unassigned' for n in events).items()),
            time_basis='written attacks; nominal percussion keys from declarations; no velocity or sound duration inferred')


def score_midi_alignment(score,midi, *, tolerance=Fraction(1,16), offset=0, offset_radius=Fraction(1,2), anchors=None, discovery=None):
    """Exact attack multiset comparison in quarter-note coordinates, not voice assignment."""
    if midi['profile_declared']!='gm1':raise ValueError('Explicit GM1 profile required for alignment')
    a,b=defaultdict(list),defaultdict(list);unmapped=[];ends={}
    for n in score['notes']:
        if n['kind']!='rest':ends[n['tie_chain_id']]=max(ends.get(n['tie_chain_id'],0),n['release_tick'])
    for n in score['notes']:
        if not n['attack']:continue
        key=n['concert_pitch']['key'] if n['kind']=='pitched' else n['nominal_midi_key']
        if key is None or (n['kind']=='unpitched' and n['nominal_midi_channel']!=9):
            unmapped.append(n['id']);continue
        t=Fraction(n['onset_tick'],score['ticks_per_quarter'])
        a[n['kind'],t,key].append((n['id'],Fraction(ends[n['tie_chain_id']]-n['onset_tick'],score['ticks_per_quarter'])))
    for n in midi['notes']:
        kind='unpitched' if n['channel']==9 else 'pitched';t=Fraction(n['onset_tick'],midi['ticks_per_quarter'])
        duration=Fraction(n['key_duration_ticks'],midi['ticks_per_quarter']) if n['key_duration_ticks'] is not None else None
        b[kind,t,n['midi_key']].append((n['id'],duration))
    gates=gate_evidence_available(midi);matched=0;different=[];duration_matches=0;groups=[]
    for key in sorted(a.keys()|b.keys()):
        x,y=a[key],b[key];matched+=min(len(x),len(y))
        groups.append(attack_group_evidence(*key,x,y,gates))
        equal_duration=gates and len(x)==len(y) and Counter(d for _,d in x)==Counter(d for _,d in y)
        if equal_duration:duration_matches+=len(x)
        if len(x)!=len(y) or gates and not equal_duration:
            different.append({'kind':key[0],'quarter_onset':str(key[1]),'key':key[2],
                'score':[(uid,str(d)) for uid,d in x],'midi':[(uid,str(d) if gates and d is not None else None) for uid,d in y],
                'attack_count_equal':len(x)==len(y)})
    na,nb=sum(map(len,a.values())),sum(map(len,b.values()))
    from .anchored_correspondence import anchored_correspondence
    anchored = anchored_correspondence(a,b,anchors,tolerance) if anchors is not None else None
    from .clock_discovery import discover_clock_maps
    discovered = discover_clock_maps(a,b,discovery[0],discovery[1],tolerance,auto_segments=bool(discovery[2]) if len(discovery)>2 else False) if discovery is not None else None
    return {'midi_sha256':midi['sha256'],'score_mapped_attacks':na,'score_unmapped_note_ids':unmapped,'midi_attacks':nb,
            'matched_attack_events':matched,'all_attacks_match':matched==na==nb and not unmapped,
            'duration_equal_events_in_equal_groups':duration_matches if gates else None,'differences':different,
            'attack_groups':groups,'correspondence_summary':summarize_attack_groups(groups,gates),
            'temporal_candidates':temporal_correspondence(a,b,tolerance,offset),
            'offset_hypotheses':offset_hypotheses(a,b,offset_radius),
            'anchored_candidates':anchored,
            'discovered_clock_maps':discovered,
            'contract':'exact unshifted quarter-date and registered key multiset; no alignment of voices, ornaments, performance or spelling from MIDI'}


def analyze_score_notation(path,midi=None, *, tolerance=Fraction(1,16), offset=0, offset_radius=Fraction(1,2), anchors=None, discovery=None):
    from .notated_six_four import notated_six_four
    score=read_musicxml(path);lookup={n['id']:n for n in score['notes']};frames=list(score_frames(score))
    from .notation_counterpoint import notation_counterpoint_context
    from .posttonal_counterpoint import musicxml_posttonal
    alignment=score_midi_alignment(score,midi,tolerance=tolerance,offset=offset,offset_radius=offset_radius,anchors=anchors,discovery=discovery) if midi is not None else None
    return {'score':score,'written_ornaments':written_ornaments(score),'instrument_transposition':transposition_report(score),'written_subdivision':written_subdivision(score),'written_continuity':written_continuity(score),'written_layout':musicxml_layout(score),'pitched_frames':frames,'six_four_contexts':list(notated_six_four(score,frames)),'spelling_contexts':list(spelling_contexts(frames,lookup)),
            'enharmonic_groups':list(enharmonic_groups(frames,lookup)),
            'percussion_layouts':list(score_percussion_layouts(score)),
            'midi_alignment':alignment,'counterpoint_correspondence':notation_counterpoint_context(score,midi,alignment),
            'posttonal_counterpoint':musicxml_posttonal(score)}
