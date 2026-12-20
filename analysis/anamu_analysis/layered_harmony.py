"""Co-gated chord blocks, constant geometry and simultaneous layer readings."""
from bisect import bisect_right
from collections import defaultdict, Counter
from itertools import combinations
from .jazz_voicings import chord_candidates, voicing_geometry
from .melodic_harmony import stable_background
from .tonal_relations import collection

MAX_NOTES=4096
MAX_BLOCK_SLICES=20000
MAX_PAIR_CHECKS=20000
TRIADS={'major':(0,4,7),'minor':(0,3,7),'augmented':(0,4,8),'diminished':(0,3,6)}


def _layer(n):
    return f"track:{n['track']}:channel:{n['channel']}"


def triad_readings(keys):
    pcs={k%12 for k in keys}
    return [{'root_pc':root,'quality':name,'bass_is_root':min(keys)%12==root}
            for root in sorted(pcs) for name,template in TRIADS.items() if pcs==collection(root,template)]


def _block(notes, basis):
    keys=sorted(n['midi_key'] for n in notes)
    return {'span_ticks':[notes[0]['onset_tick'],notes[0]['release_tick']],
            'note_ids':sorted(n['id'] for n in notes),'keys':keys,
            'source_layers':sorted({_layer(n) for n in notes}),'basis':basis,
            'geometry':voicing_geometry(keys),'triad_readings':triad_readings(keys),
            'chord_candidates':chord_candidates(keys)}


def _register(a,b):
    if not b:
        return 'no_background'
    if min(a)>max(b):
        return 'above'
    if max(a)<min(b):
        return 'below'
    return 'overlapping_or_interleaved'


def _slice(frame,block,lookup):
    ids=set(block['note_ids'])
    outside=[lookup[i] for i in frame['note_ids'] if i not in ids]
    keys=sorted(n['midi_key'] for n in outside)
    full=frame['keys']
    roles=[]
    if keys:
        for c in chord_candidates(full):
            if not c['root_present']:
                continue
            rel={(k-c['root_pc'])%12 for k in block['keys']}
            roles.append({'reading':c,'block_relative_pitch_classes':sorted(rel),
                          'block_extension_intervals':sorted(rel & set(c['extension_intervals']))})
    a,b=block['span_ticks'];u,v=frame['span_ticks']
    return {'span_ticks':[max(a,u),min(b,v)],'background_note_ids':[n['id'] for n in outside],
            'background_keys':keys,'background_bass_key':min(keys) if keys else None,
            'register_relation':_register(block['keys'],keys),'full_keys':full,
            'full_root_present_readings':roles}


def _background_side(block,lookup):
    """Pooled background of one constant-geometry block, from its slices.

    Keys are pooled over the whole gate (a slice after slice union to obtain
    the keys heard during the block). The bass is the lowest pooled key. A
    block whose slices carry no background key is an explicit absence: the
    bass and its pitch class stay None, never invented from block notes.
    """
    keys=sorted({k for s in block.get('background_slices',[]) for k in s['background_keys']})
    ids=sorted({i for s in block.get('background_slices',[]) for i in s['background_note_ids']})
    if not keys:
        return {'present':False,'bass_key':None,'bass_pitch_class':None,
                'pitch_classes':[],'keys':[],'note_ids':[],'bass_note_ids':[]}
    bass=min(keys)
    bass_ids=sorted(uid for uid in ids if lookup.get(uid,{}).get('midi_key')==bass)
    return {'present':True,'bass_key':bass,'bass_pitch_class':bass%12,
            'pitch_classes':sorted({k%12 for k in keys}),'keys':keys,
            'note_ids':ids,'bass_note_ids':bass_ids}


def _background_delta(a,b,lookup):
    """Background movement between the two blocks of a constant transition.

    Only the pooled backgrounds of the two already-computed block slices are
    compared; the layer geometry contract is untouched. The classification
    is explicit: 'absent' when either side has no background, 'held' when
    both sides share the same registered bass key (the same pitch class at
    the same octave) and 'changed' otherwise (different bass key or pitch
    class). The union describes the pooled background pitch classes of the
    two sides combined; it is reported even when one side is absent.
    """
    src=_background_side(a,lookup)
    rsp=_background_side(b,lookup)
    if not (src['present'] and rsp['present']):
        status='absent'
    elif src['bass_key']==rsp['bass_key']:
        status='held'
    else:
        status='changed'
    return {'background_status':status,
            'source_background':src,'response_background':rsp,
            'union_pitch_classes':sorted(set(src['pitch_classes'])|set(rsp['pitch_classes'])),
            'union_keys':sorted(set(src['keys'])|set(rsp['keys'])),
            'source_only_pitch_classes':sorted(set(src['pitch_classes'])-set(rsp['pitch_classes'])),
            'response_only_pitch_classes':sorted(set(rsp['pitch_classes'])-set(src['pitch_classes'])),
            'retained_note_ids':sorted(set(src['note_ids'])&set(rsp['note_ids']))}


def _colour_function_fields(geometric_description, alternatives):
    return {'geometric_description':geometric_description,
            'compatible_chord_reading_alternatives':alternatives,
            'function_status':'not_established',
            'tonal_function_established':False,
            'elected_fundamental_pc':None,
            'fundamental_elected':False}


def _block_alternative(scope, block):
    return {'scope':scope,'keys':block['keys'],'note_ids':block['note_ids'],
            'chord_candidates':block.get('chord_candidates', chord_candidates(block['keys']))}


def layered_harmony(features):
    notes=[n for n in features['notes'] if n['channel']!=9 and n['release_tick'] is not None and n['release_tick']>n['onset_tick']]
    if len(notes)>MAX_NOTES:
        return {'status':'blocked_note_budget','relations':[]}
    lookup={n['id']:n for n in notes}
    layer_groups=defaultdict(list); gate_groups=defaultdict(list)
    for n in notes:
        gate=(n['onset_tick'],n['release_tick'])
        layer_groups[(_layer(n),*gate)].append(n); gate_groups[gate].append(n)
    blocks={}; layer_sequences=defaultdict(list)
    for (line,a,b),ns in sorted(layer_groups.items()):
        # Retain all layer groups (including single notes) to stop sequences at other events.
        block=_block(ns,'source_partition_cogate')
        layer_sequences[line].append(block)
        if len(set(block['keys']))>=3:
            blocks[tuple(block['note_ids'])]=block
    for (a,b),ns in sorted(gate_groups.items()):
        if len({n['midi_key'] for n in ns})>=3:
            block=_block(ns,'ensemble_cogate')
            blocks.setdefault(tuple(block['note_ids']),block)
    frames=list(stable_background(notes)); starts=[f['span_ticks'][0] for f in frames]
    rows=[]; slice_count=0; counts=Counter()
    for block in blocks.values():
        a,b=block['span_ticks'];i=max(0,bisect_right(starts,a)-1);slices=[]
        while i<len(frames) and frames[i]['span_ticks'][0]<b:
            f=frames[i]
            if f['span_ticks'][1]>a:
                slice_count+=1
                if slice_count>MAX_BLOCK_SLICES:
                    return {'status':'blocked_slice_budget','relations':[]}
                slices.append(_slice(f,block,lookup))
            i+=1
        block['background_slices']=slices
        counts['cogate_blocks']+=1
        is_triadic=bool(block['triad_readings'])
        is_nontertiary=not is_triadic and block['geometry']['stacking_regime']!='insufficient'
        has_background=any(s['background_keys'] for s in slices)
        if is_triadic and has_background:
            counts['triad_against_background_blocks']+=1
            counts['strictly_upper_triad_blocks']+=all(s['register_relation']=='above' for s in slices)
            rows.append({'kind':'triad_layer_background','span_ticks':block['span_ticks'],'block':block})
        elif is_nontertiary and has_background:
            counts['nontertiary_layer_against_background_blocks']+=1
            counts[f'nontertiary_against_background:{block["geometry"]["stacking_regime"]}']+=1
            counts['strictly_upper_nontertiary_blocks']+=all(s['register_relation']=='above' for s in slices)
            alternatives=[_block_alternative('block',block)]
            alternatives += [{'scope':'full_sonority_slice','span_ticks':s['span_ticks'],
                              'full_keys':s['full_keys'],'background_keys':s['background_keys'],
                              'chord_candidates':[r['reading'] for r in s['full_root_present_readings']]}
                             for s in block.get('background_slices',[])]
            rows.append({'kind':'nontertiary_layer_background','span_ticks':block['span_ticks'],'block':block,
                         **_colour_function_fields(block['geometry'],alternatives)})
    horizon=4*features['ticks_per_quarter']
    for line,seq in sorted(layer_sequences.items()):
        for a,b in zip(seq,seq[1:]):
            x,y=a['geometry'],b['geometry']
            if len(x['registered_keys'])<3 or len(x['registered_keys'])!=len(y['registered_keys']):
                continue
            gap=b['span_ticks'][0]-a['span_ticks'][1]
            if not 0<=gap<=horizon or x['adjacent_semitones']!=y['adjacent_semitones']:
                continue
            delta=y['registered_keys'][0]-x['registered_keys'][0]
            if not delta:
                continue
            # Geometry remains equal, while the surrounding bass and union can change.
            regime = x['stacking_regime']
            background = _background_delta(a,b,lookup)
            counts['constant_structure_transitions'] += 1
            counts['quartal_constant_transitions'] += x['quartal_perfect_stack']
            counts[f'constant_transitions:{regime}'] += 1
            counts[f'constant_background:{background["background_status"]}'] += 1
            counts[f'constant_background:{regime}:{background["background_status"]}'] += 1
            alternatives=[_block_alternative('source_block',a),_block_alternative('response_block',b)]
            for scope,side,blk in (('source_block_plus_background',background['source_background'],a),
                                   ('response_block_plus_background',background['response_background'],b)):
                if side['present']:
                    union_keys=sorted(set(blk['keys'])|set(side['keys']))
                    alternatives.append({'scope':scope,'keys':union_keys,
                                         'block_keys':blk['keys'],'background_keys':side['keys'],
                                         'background':side,'chord_candidates':chord_candidates(union_keys)})
            geometric_description={'source_geometry':x,'response_geometry':y,
                                   'common_stacking_regime':regime,
                                   'common_adjacent_semitones':x['adjacent_semitones'],
                                   'common_adjacent_interval_families':x['adjacent_interval_families'],
                                   'quartal_perfect_stack':x['quartal_perfect_stack'],
                                   'second_stack':x['second_stack'],'third_stack':x['third_stack']}
            rows.append({'kind': 'constant_layer_structure', 'span_ticks': [a['span_ticks'][0], b['span_ticks'][1]],
                         'line': line, 'registered_shift_semitones': delta, 'silence_ticks': gap,
                         'stacking_regime': regime,
                         'adjacent_interval_families': x['adjacent_interval_families'],
                         'background_status': background['background_status'],
                         'background': background,
                         'total_sonority_constant': False,
                         'source_block': a, 'response_block': b,
                         **_colour_function_fields(geometric_description,alternatives)})
    triadic=sorted((b for b in blocks.values() if b['triad_readings']),key=lambda b:b['span_ticks'])
    checked=0
    for i,a in enumerate(triadic):
        for b in triadic[i+1:]:
            if b['span_ticks'][0]>=a['span_ticks'][1]:
                break
            checked+=1
            if checked>MAX_PAIR_CHECKS:
                return {'status':'blocked_pair_budget','relations':[]}
            if set(a['note_ids']) & set(b['note_ids']) or set(a['source_layers']) & set(b['source_layers']):
                continue
            lo=max(a['span_ticks'][0],b['span_ticks'][0]); hi=min(a['span_ticks'][1],b['span_ticks'][1])
            keys=a['keys']+b['keys']
            counts['independent_triad_overlap_pairs']+=1
            rows.append({'kind':'independent_triad_overlap','span_ticks':[lo,hi],'first_block':a,'second_block':b,
                         'register_relation':_register(a['keys'],b['keys']),
                         'combined_pitch_classes':sorted({k%12 for k in keys}),
                         'combined_block_chord_candidates':chord_candidates(keys)})
    return {'status':'observed','counts':dict(counts),'block_slice_count':slice_count,'relations':rows}

# Active layer partitions complement the stricter co-gate route above.
# A register cut is an alternative decomposition, not a source partition.
MAX_ACTIVE_PARTITIONS=8
MAX_COMPOSITE_CHECKS=40000

def _pitch_classes(notes):
    return {n['midi_key']%12 for n in notes}


def _component(notes,labels):
    keys=sorted(n['midi_key'] for n in notes)
    return {'source_layers':list(labels),'keys':keys,'note_ids':sorted(n['id'] for n in notes),
            'pitch_classes':sorted(_pitch_classes(notes)), 'triad_readings':triad_readings(keys)}


def _composite_reading(a,b,whole,basis):
    x,y=set(a['pitch_classes']),set(b['pitch_classes'])
    if not (a['triad_readings'] or b['triad_readings']):return None
    # Require both components to contribute something distinct for a
    # two-triad composite; embedded triads remain extension alternatives.
    both=bool(a['triad_readings'] and b['triad_readings'])
    mutual=bool(x-y and y-x)
    if not both and basis=='registered_cut':return None
    if not mutual and not both:return None
    kind=('distinct_triads' if both and mutual else 'same_triad_doubling' if both
          else 'triad_against_other_collection')
    readings=[]
    for c in whole:
        root=c['root_pc']
        if not c['root_present']:continue
        ext={(root+i)%12 for i in c['extension_intervals']}
        core={root}|{(root+i)%12 for i in c['shell_intervals']}
        a_core=core<=x
        b_core=core<=y
        readings.append({'reading':c,'first_only_extensions':sorted((x-y)&ext),
                         'second_only_extensions':sorted((y-x)&ext),
                         'first_supplies_root_and_shell':a_core,'second_supplies_root_and_shell':b_core,
                         'enrichment_of_first_supported':a_core and bool((y-x)&ext) and y-x<=ext,
                         'enrichment_of_second_supported':b_core and bool((x-y)&ext) and x-y<=ext})
    return {'kind':kind,'basis':basis,'first':a,'second':b,
            'register_relation':_register(a['keys'],b['keys']),
            'common_pitch_classes':sorted(x&y),'first_only_pitch_classes':sorted(x-y),
            'second_only_pitch_classes':sorted(y-x),'single_chord_alternatives':readings,
            'single_chord_model_status':'compatible' if readings else 'no_compatible_root_present_model',
            'functional_independence':'not_established'}


def composite_harmony(notes,coordinate_system,ticks_per_quarter):
    """Input notes have explicit source_layer, midi_key and half-open intervals.

    The source grouping is retained without claiming independent voices.
    Compare binary source partitions and strict register cuts; observe
    adjacent changes of one component while the other is retained.
    """
    notes=[n for n in notes if n['release_tick'] is not None and n['release_tick']>n['onset_tick']]
    if len(notes)>MAX_NOTES:
        return {'status':'blocked_note_budget','coordinate_system':coordinate_system,
                'ticks_per_quarter':ticks_per_quarter,'relations':[],'counts':{}}
    lookup={n['id']:n for n in notes}
    relations=[];counts=Counter();checks=0;previous={};recent_distinct={};previous_end=None
    def finish(status):
        return {'status':status,'coordinate_system':coordinate_system,'ticks_per_quarter':ticks_per_quarter,
                'counts':dict(counts),'partition_checks':checks,'relations':relations,
                'limits':['no inferred functional independence or polytonality',
                          'register cuts do not imply source-layer assignment',
                          'single-chord alternatives are bounded by the shared chord model']}
    for frame in stable_background(notes):
        a,b=frame['span_ticks']
        if a!=previous_end:previous={}
        current={}
        recent_distinct={k:v for k,v in recent_distinct.items() if a-v['span_ticks'][1]<=ticks_per_quarter}
        ns=[lookup[uid] for uid in frame['note_ids']]
        groups=defaultdict(list)
        for n in ns:groups[n['source_layer']].append(n)
        labels=sorted(groups)
        if len(ns)<6:
            previous={};previous_end=b;continue
        counts['eligible_frames']+=1
        whole=chord_candidates(frame['keys'])
        partitions=[]
        if 2<=len(labels)<=MAX_ACTIVE_PARTITIONS:
            # Each unordered bipartition once; the first label is canonical.
            for size in range(1,len(labels)):
                for tail in combinations(labels[1:],size-1):
                    left=(labels[0],)+tail
                    right=tuple(k for k in labels if k not in left)
                    if right:
                        partitions.append(('source_partition',left,right,
                            [n for k in left for n in groups[k]],[n for k in right for n in groups[k]]))
        elif len(labels)>MAX_ACTIVE_PARTITIONS:
            counts['frames_over_partition_budget']+=1
        keys=sorted(set(frame['keys']))
        for cut in keys[2:-2]:
            left=[n for n in ns if n['midi_key']<cut]
            right=[n for n in ns if n['midi_key']>=cut]
            partitions.append(('registered_cut',tuple(sorted({n['source_layer'] for n in left})),
                tuple(sorted({n['source_layer'] for n in right})),left,right))
        seen=set()
        for basis,l,r,x,y in partitions:
            checks+=1
            if checks>MAX_COMPOSITE_CHECKS:return finish('partial_partition_budget')
            if len(_pitch_classes(x))<3 or len(_pitch_classes(y))<3:continue
            sig=(basis,tuple(sorted(n['id'] for n in x)),tuple(sorted(n['id'] for n in y)))
            if sig in seen:continue
            seen.add(sig)
            row=_composite_reading(_component(x,l),_component(y,r),whole,basis)
            if row is None:continue
            row['span_ticks']=[a,b]
            counts[basis+':'+row['kind']]+=1
            if row['kind']=='distinct_triads':
                counts[basis+':distinct_triads:'+row['single_chord_model_status']]+=1
            if any(c['enrichment_of_first_supported'] or c['enrichment_of_second_supported'] for c in row['single_chord_alternatives']):
                counts['single_chord_enrichment_witnesses']+=1
            if basis=='source_partition':
                key=(l,r)
                old=previous.get(key)
                if old and old['kind']==row['kind']=='distinct_triads':
                    for stable,moving in (('first','second'),('second','first')):
                        if (old[stable]['pitch_classes']==row[stable]['pitch_classes']
                            and old[moving]['pitch_classes']!=row[moving]['pitch_classes']):
                            held=sorted(set(old[stable]['note_ids'])&set(row[stable]['note_ids']))
                            row.setdefault('layer_continuation_candidates',[]).append({
                                'previous_span_ticks':old['span_ticks'],'stable_component':stable,
                                'moving_component':moving,'retained_note_ids':held,
                                'stable_classes':row[stable]['pitch_classes'],
                                'previous_moving_classes':old[moving]['pitch_classes'],
                                'current_moving_classes':row[moving]['pitch_classes'],
                                'basis':'same_source_partition_contiguous_frames'})
                            counts['asymmetric_layer_continuations']+=1
                if row['kind']=='distinct_triads':
                    # A sustained component may outlive short articulated
                    # gaps in the other. Require the same stable note IDs
                    # (not merely a repeated class set) across the gap.
                    prior=recent_distinct.get(key)
                    if prior and prior['span_ticks'][1]<a and a-prior['span_ticks'][1]<=ticks_per_quarter:
                        for stable,moving in (('first','second'),('second','first')):
                            held=sorted(set(prior[stable]['note_ids'])&set(row[stable]['note_ids']))
                            if (held==prior[stable]['note_ids']==row[stable]['note_ids']
                                and prior[moving]['pitch_classes']!=row[moving]['pitch_classes']):
                                row.setdefault('layer_continuation_candidates',[]).append({
                                    'previous_span_ticks':prior['span_ticks'],'stable_component':stable,
                                    'moving_component':moving,'retained_note_ids':held,
                                    'stable_classes':row[stable]['pitch_classes'],
                                    'previous_moving_classes':prior[moving]['pitch_classes'],
                                    'current_moving_classes':row[moving]['pitch_classes'],
                                    'intervening_ticks':[prior['span_ticks'][1],a],
                                    'basis':'held_component_across_short_intervening_interval'})
                                counts['asymmetric_layer_continuations']+=1
                                counts['held_component_intervening_continuations']+=1
                    # Rearticulated stable component (chantier 22 extension):
                    # same source partition and same registered keys on the
                    # stable side, no retained note id, moving classes
                    # changed, gap bounded by one quarter note after a
                    # distinct reading. Registered-key equality is required,
                    # never class equality alone; functional independence
                    # stays not_established.
                    if prior and prior['span_ticks'][1]<a and a-prior['span_ticks'][1]<=ticks_per_quarter:
                        for stable,moving in (('first','second'),('second','first')):
                            if prior[stable]['keys']!=row[stable]['keys']:
                                continue
                            held=sorted(set(prior[stable]['note_ids'])&set(row[stable]['note_ids']))
                            if held or prior[moving]['pitch_classes']==row[moving]['pitch_classes']:
                                continue
                            row.setdefault('layer_continuation_candidates',[]).append({
                                'previous_span_ticks':prior['span_ticks'],'stable_component':stable,
                                'moving_component':moving,'retained_note_ids':held,
                                'rearticulated_note_ids':row[stable]['note_ids'],
                                'stable_classes':row[stable]['pitch_classes'],
                                'stable_keys':row[stable]['keys'],
                                'previous_moving_classes':prior[moving]['pitch_classes'],
                                'current_moving_classes':row[moving]['pitch_classes'],
                                'intervening_ticks':[prior['span_ticks'][1],a],
                                'basis':'rearticulated_stable_component_across_intervening_interval'})
                            counts['asymmetric_layer_continuations']+=1
                            counts['rearticulated_stable_continuations']+=1
                    recent_distinct[key]=row
                current[key]=row
            relations.append(row)
        previous=current;previous_end=b
    return finish('observed_with_partition_abstentions' if counts['frames_over_partition_budget'] else 'observed')


def midi_composite_harmony(features):
    return composite_harmony([dict(n,source_layer=_layer(n)) for n in features['notes'] if n['channel']!=9],
                             'midi_ticks',features['ticks_per_quarter'])


def written_composite_harmony(score):
    notes=[dict(n,midi_key=n['concert_pitch']['key'],source_layer=f"{n['part']}:{n['staff']}")
           for n in score['notes'] if n['kind']=='pitched']
    return composite_harmony(notes,'score_ticks',score['ticks_per_quarter'])


def summarize_composite_harmony(report):
    rows=report['relations']
    def compact(r):
        return {k:r[k] for k in ('span_ticks','basis','kind','first','second','register_relation',
            'common_pitch_classes','single_chord_model_status')}|{'single_chord_alternatives':[
                {k:c[k] for k in ('reading','first_only_extensions','second_only_extensions',
                    'enrichment_of_first_supported','enrichment_of_second_supported')}
                for c in sorted(r['single_chord_alternatives'],key=lambda c:not(c['enrichment_of_first_supported'] or c['enrichment_of_second_supported']))[:2]],
                'layer_continuation_candidates':r.get('layer_continuation_candidates',[])}
    examples={}
    for r in rows:
        tag=r['basis']+':'+r['kind']
        if r['kind']=='distinct_triads':tag+=':'+r['single_chord_model_status']
        if r.get('layer_continuation_candidates'):tag+=':asymmetric'
        if tag not in examples:examples[tag]=compact(r)
        if 'enrichment' not in examples and any(c['enrichment_of_first_supported'] or c['enrichment_of_second_supported'] for c in r['single_chord_alternatives']):
            examples['enrichment']=compact(r)
    return {k:v for k,v in report.items() if k!='relations'}|{'examples':examples}
