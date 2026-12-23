"""Registered voicings and conditional chord/scale readings, not chord labels."""
from collections import Counter, defaultdict
from copy import deepcopy
from functools import lru_cache
from .pitch_class_relations import pitch_classes, collection_relation, transform
from .tonal_relations import tendency_motion
from .tonal_context import TONAL_SCALE_VARIANTS
from .formal_observations import formal_observations
from anamu.sonority.qualities import SPECS, Quality

# Required shell, optional fifth, possible extensions (pitch classes, not spelling).
# Historical names map onto SPECS qualities dom7, maj7, min7, minmaj7,
# halfdim7, maj6, min6, maj and min; those entries already carry the SPECS
# extensions. Remaining differences from SPECS: SPECS shells always include
# the root (0), historical seventh shells omit it so rootless candidates
# remain possible, and historical triad shells include it. For diminished
# sevenths the diminished fifth (the SPECS fifth) belongs to the required
# historical shell, as in half_diminished7, so the bare SPECS shell without
# interval 6 is not read as dim7 here. The diminished triad entry below
# matches the SPECS dim shell/fifth directly.
_dim7_spec = SPECS[Quality.DIM7]
_augmented_spec = SPECS[Quality.AUG]
QUALITIES = {
    'dominant7': ((4,10),7,(1,2,3,5,6,8,9)),
    'major7': ((4,11),7,(2,5,6,9)),
    'minor7': ((3,10),7,(2,5,8,9)),
    'minor_major7': ((3,11),7,(2,5,8,9)),
    'half_diminished7': ((3,6,10),6,(1,2,5,8)),
    'major6': ((4,9),7,(2,5,6)),
    'minor6': ((3,9),7,(2,5)),
    'major_triad': ((0,4),7,()),
    'minor_triad': ((0,3),7,()),
    'dim7': (tuple(sorted((set(_dim7_spec.shell)-{0})|{_dim7_spec.fifth})),_dim7_spec.fifth,_dim7_spec.extensions),
    'augmented_triad': (_augmented_spec.shell,_augmented_spec.fifth,_augmented_spec.extensions),
    'diminished_triad': ((0,3),6,()),
}
SCALES = {
    'ionian': TONAL_SCALE_VARIANTS['major'], 'dorian': (0,2,3,5,7,9,10),
    'phrygian': (0,1,3,5,7,8,10), 'lydian': (0,2,4,6,7,9,11),
    'mixolydian': (0,2,4,5,7,9,10), 'aeolian': TONAL_SCALE_VARIANTS['natural_minor'],
    'locrian': (0,1,3,5,6,8,10), 'melodic_minor': TONAL_SCALE_VARIANTS['melodic_minor'],
    'lydian_dominant': (0,2,4,6,7,9,10), 'altered': (0,1,3,4,6,8,10),
    'harmonic_minor': TONAL_SCALE_VARIANTS['harmonic_minor'], 'whole_tone': (0,2,4,6,8,10),
    'octatonic_half_whole': (0,1,3,4,6,7,9,10),
    'octatonic_whole_half': (0,2,3,5,6,8,9,11),
}


def _adjacent_interval_family(gap):
    if gap in (1, 2):
        return 'second'
    if gap in (3, 4):
        return 'third'
    if gap == 5:
        return 'fourth'
    if gap == 7:
        return 'fifth'
    return 'other'


def _stacking_regime(gaps):
    if len(gaps) < 2:
        return 'insufficient'
    if all(g == 5 for g in gaps):
        return 'pure_fourth'
    if all(g == 1 for g in gaps):
        return 'pure_chromatic_cluster'
    if all(g in (1, 2) for g in gaps):
        return 'pure_second'
    if all(g in (3, 4) for g in gaps):
        return 'pure_third'
    if all(g == 7 for g in gaps):
        return 'pure_fifth'
    return 'mixed'


def voicing_geometry(keys):
    keys = list(keys)
    unique = sorted(set(keys))
    gaps = [b-a for a,b in zip(unique,unique[1:])]
    return {'registered_keys':unique, 'adjacent_semitones':gaps,
            'adjacent_interval_families':[_adjacent_interval_family(g) for g in gaps],
            'stacking_regime':_stacking_regime(gaps),
            'span_semitones':unique[-1]-unique[0] if unique else 0,
            'pitch_class_multiplicity':sorted(Counter(k%12 for k in keys).items()),
            'quartal_perfect_stack':len(gaps)>=2 and all(g==5 for g in gaps),
            'second_stack':len(gaps)>=2 and all(g in (1,2) for g in gaps),
            'third_stack':len(gaps)>=2 and all(g in (3,4) for g in gaps)}


def _covering_collections(interval, compatible_scales):
    return [name for name in compatible_scales if interval in SCALES[name]]


def tension_classification(interval, quality, compatible_scales):
    """Separate collection coverage from declared-extension availability.

    ``compatible_scales`` are the collections (from ``SCALES``, intervals
    relative to the candidate root) already known to contain every pitch
    class of the background/chord classes.  A note outside the core is
    covered when at least one of those collections also contains its
    interval; it is available as a tension only when the quality declares
    that interval as an extension (``QUALITIES[quality][2]``).  The
    returned status names exactly which of the two facts hold, so
    coverage alone never reads as availability and a declared extension
    outside every covering collection stays visible as such.  No scale
    is elected.
    """
    covered_by = _covering_collections(interval, compatible_scales)
    declared = interval in QUALITIES[quality][2]
    if covered_by and declared:
        status = 'covered_and_declared_available'
    elif covered_by:
        status = 'covered_not_declared_available'
    elif declared:
        status = 'declared_available_not_covered'
    else:
        status = 'neither_covered_nor_declared_available'
    return {'relative_pc': interval,
            'covered_by_collections': covered_by,
            'collection_covered': bool(covered_by),
            'declared_extension_available': declared,
            'status': status}


def chord_tension_classifications(candidate):
    """Classify every present non-core interval of an existing candidate.

    Pure addition over ``chord_candidates`` output: generation and
    ``compatible_scales`` are untouched.  Existing fields keep their
    meaning (``extension_intervals`` lists the present intervals beyond
    the core, each of which is by construction a declared extension of
    the quality, so their coverage status is what this adds);
    ``non_core_tensions`` therefore also carries ``extension_intervals``
    with an explicit per-interval record rather than a bare list.
    """
    return [dict(tension_classification(interval, candidate['quality'],
                                        candidate['compatible_scales']),
                 pitch_class=(candidate['root_pc']+interval)%12)
            for interval in candidate['extension_intervals']]


def chord_candidates(keys):
    """Retain each compatible shell, including omitted root/fifth hypotheses.

    A complete two-class guide shell (e.g. dominant7 tierce+septième) is
    admitted as a rootless candidate; a single pitch class never yields a
    candidate. Non-triad shells therefore require at least two distinct
    pitch classes, triads keep their root-in-shell requirement.
    """
    keys = list(keys)
    if not keys:
        return []
    # Callers attach passage-specific note evidence to these candidates.
    # Never expose the cached mutable template or retain source-event IDs.
    return deepcopy(_chord_geometry(pitch_classes(keys), min(keys)%12))


@lru_cache(maxsize=4096)
def _chord_geometry(pitch_set, bass_pc):
    pcs = set(pitch_set)
    if len(pcs)<2:
        return []
    out = []
    for root in range(12):
        rel = {(p-root)%12 for p in pcs}
        for quality,(shell,fifth,extensions) in QUALITIES.items():
            if not set(shell)<=rel<=set(shell)|{0,fifth}|set(extensions):
                continue
            if not quality.endswith('_triad') and len(pcs)<2:
                continue
            core = set(shell)|{0,fifth}
            compatible = [name for name,scale in SCALES.items()
                          if pcs<=set(transform(scale,1,root))]
            present = sorted(rel-core)
            out.append({'root_pc':root,'quality':quality,'root_present':0 in rel,
                        'bass_is_root':bass_pc==root,'fifth_interval':fifth,
                        'missing_core_intervals':sorted(core-rel),
                        'shell_intervals':list(shell),'extension_intervals':present,
                        'compatible_scales':compatible,
                        'non_core_tensions':[tension_classification(interval,quality,compatible)
                                             for interval in present]})
    return out


def _layer(n):
    return f"track:{n['track']}:channel:{n['channel']}"


def _singletons(notes):
    groups = defaultdict(list)
    for n in notes:
        groups[_layer(n)].append(n)
    return {k:v[0]['midi_key'] for k,v in groups.items() if len(v)==1}


def jazz_observations(segments,features):
    """Describe actual half-open active-key spans; keep source-layer evidence."""
    lookup = {n['id']:n for n in features['notes']}
    previous = None
    for segment in segments:
        for frame in segment:
            notes = [lookup[i] for i in frame['ids']]
            keys = [n['midi_key'] for n in notes]
            geometry = voicing_geometry(keys)
            candidates = chord_candidates(keys)
            for c in candidates:
                c['notes'] = [{'id':n['id'],'layer':_layer(n),'key':n['midi_key'],
                               'relative_pc':(n['midi_key']-c['root_pc'])%12} for n in notes]
            if len(geometry['registered_keys'])>=3:
                yield {'kind':'voicing_geometry','span_ticks':frame['span'],'geometry':geometry,
                       'note_ids':frame['ids'],'chord_candidates':candidates}
            if previous:
                before,bnotes,bgeometry,bcandidates = previous
                gap = frame['span'][0]-before['span'][1]
                if 0<=gap<=min(before['span'][1]-before['span'][0],frame['span'][1]-frame['span'][0]):
                    x,y = bgeometry['registered_keys'],geometry['registered_keys']
                    shifts = {b-a for a,b in zip(x,y)} if len(x)==len(y) else set()
                    parallel = next(iter(shifts)) if len(x)>=3 and len(shifts)==1 else None
                    arrivals = []
                    for a in bcandidates:
                        if a['quality']!='dominant7' or not a['bass_is_root']:
                            continue
                        for b in candidates:
                            if not b['bass_is_root'] or b['quality'] not in ('major_triad','minor_triad','major7','minor7','major6','minor6','minor_major7'):
                                continue
                            delta = (b['root_pc']-a['root_pc'])%12
                            if delta not in (5,11):
                                continue
                            ordinary = (b['root_pc']-5)%12
                            arrivals.append({'source_root_pc':a['root_pc'],'target_root_pc':b['root_pc'],
                                'target_quality':b['quality'],'relation':'fifth_arrival_candidate' if delta==5 else 'tritone_substitution_arrival_candidate',
                                'shared_guide_pitch_classes':sorted({(a['root_pc']+i)%12 for i in (4,10)} & {(ordinary+i)%12 for i in (4,10)}),
                                'guide_motion':tendency_motion(_singletons(bnotes),_singletons(notes),ordinary)})
                    if arrivals or (parallel is not None and parallel!=0):
                        yield {'kind':'voicing_transition','span_ticks':[before['span'][0],frame['span'][1]],
                               'source_note_ids':before['ids'],'target_note_ids':frame['ids'],
                               'silence_ticks':gap,'registered_parallel_shift':parallel,
                               'collection_relation':collection_relation(x,y),'held_note_ids':sorted(set(before['ids'])&set(frame['ids'])),
                               'arrival_candidates':arrivals}
            previous = frame,notes,geometry,candidates


def _event_signature(n,start):
    return (n['onset_tick']-start,n['release_tick']-start,n['midi_key'],n['velocity'])


def compare_reallocation(a,b,start_a,start_b):
    """Exact registered event multiset, with different source-layer assignments."""
    groups = []
    for notes,start in ((a,start_a),(b,start_b)):
        group = defaultdict(list)
        for n in notes:
            group[_event_signature(n,start)].append(n)
        groups.append(group)
    x,y = groups
    if Counter({k:len(v) for k,v in x.items()}) != Counter({k:len(v) for k,v in y.items()}):
        return None
    changes = []
    for k in sorted(x):
        if Counter(map(_layer,x[k]))!=Counter(map(_layer,y[k])):
            changes.append({'relative_event':k,'source':[{'id':n['id'],'layer':_layer(n)} for n in x[k]],
                            'target':[{'id':n['id'],'layer':_layer(n)} for n in y[k]]})
    return {'event_count':sum(map(len,x.values())),'changed_event_groups':changes} if changes else None


def reallocation_observations(features):
    """Compare adjacent equal-length blocks of 2–4 complete explicit measures."""
    measures = sorted({tuple(s['span_ticks']) for r in formal_observations(features)
                       for s in r['spans']})
    notes = [n for n in features['notes'] if n['channel']!=9]
    by_measure = [[n for n in notes if n['onset_tick']<b and n['release_tick']>a] for a,b in measures]
    for size in (4,3,2):
        for i in range(len(measures)-2*size+1):
            block = measures[i:i+2*size]
            if any(a[1]!=b[0] for a,b in zip(block,block[1:])):
                continue
            if [b-a for a,b in block[:size]]!=[b-a for a,b in block[size:]]:
                continue
            a,m,b = block[0][0],block[size][0],block[-1][1]
            left = {n['id']:n for group in by_measure[i:i+size] for n in group}
            right = {n['id']:n for group in by_measure[i+size:i+2*size] for n in group}
            if any(n['onset_tick']<a or n['release_tick']>m for n in left.values()) or any(n['onset_tick']<m or n['release_tick']>b for n in right.values()):
                continue
            rel = compare_reallocation(left.values(),right.values(),a,m)
            if rel:
                yield dict(rel,kind='voicing_reallocation',span_ticks=[a,b],block_spans=[[a,m],[m,b]],measures_per_block=size)
