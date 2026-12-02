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
            'geometry':voicing_geometry(keys),'triad_readings':triad_readings(keys)}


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
        if block['triad_readings'] and any(s['background_keys'] for s in slices):
            counts['triad_against_background_blocks']+=1
            counts['strictly_upper_triad_blocks']+=all(s['register_relation']=='above' for s in slices)
            rows.append({'kind':'triad_layer_background','span_ticks':block['span_ticks'],'block':block})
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
            counts['constant_structure_transitions']+=1
            counts['quartal_constant_transitions']+=x['quartal_perfect_stack']
            rows.append({'kind':'constant_layer_structure','span_ticks':[a['span_ticks'][0],b['span_ticks'][1]],
                         'line':line,'registered_shift_semitones':delta,'silence_ticks':gap,'source_block':a,'response_block':b})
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
