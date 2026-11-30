"""Temporal displacement of one exact layer against an invariant background."""
from collections import Counter
from .tonal_relations import collection


def layer_placement(first, second):
    """Compare selected realizations in a common relative time coordinate.

    Each layer is a sequence of (onset, key, duration, velocity) commands.
    The displaced layer must preserve all commands except for one translation
    of onset; all other layers must preserve their complete event profiles.
    """
    changed = [layer for layer in sorted(first.keys() | second.keys())
               if Counter(first.get(layer, ())) != Counter(second.get(layer, ()))]
    if len(changed) != 1:
        return None
    layer = changed[0]
    a,b = first.get(layer, ()),second.get(layer, ())
    if not a or not b or len({n[0] for n in a}) < 2:
        return None
    shift = min(n[0] for n in b)-min(n[0] for n in a)
    if not shift or Counter((t+shift,k,d,v) for t,k,d,v in a) != Counter(b):
        return None
    background = sorted(k for k in first if k != layer and first[k])
    if not background:
        return None
    return {'relation':'single_layer_displacement_against_fixed_background',
            'displaced_layer':layer,'unchanged_background_layers':background,
            'onset_shift_ticks':shift,'first_entry_offset_ticks':min(n[0] for n in a),
            'second_entry_offset_ticks':min(n[0] for n in b),
            'displaced_attack_count':len(a),
            'background_attack_count':sum(len(first[k]) for k in background)}


def background_sonority(keys):
    """Literal pitch classes and full root-position major/minor triad matches."""
    pcs = {k%12 for k in keys}
    root = min(keys)%12 if keys else None
    matches = [{'root_pc':root,'mode':mode} for mode, third in [('major',4),('minor',3)]
               if root is not None and pcs == collection(root,(0,third,7))]
    return {'midi_keys':sorted(keys),'pitch_classes':sorted(pcs),
            'root_position_triad_candidates':matches}
