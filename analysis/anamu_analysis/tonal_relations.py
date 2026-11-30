"""Common-practice tonal relations on pitch-class sets and corresponding lines.

No MIDI, segmentation, key declaration, or generation strategy is assumed.
"""
from __future__ import annotations


def collection(root, intervals):
    return {(root + i) % 12 for i in intervals}


def tonic_modes(keys, root, bass):
    pcs = {k % 12 for k in keys}
    if bass % 12 != root:
        return []
    return [mode for mode, third in (("major", 4), ("minor", 3))
            if collection(root, (0, third)) <= pcs <= collection(root, (0, third, 7))]


def dominant_roots(keys):
    pcs = {k % 12 for k in keys}
    return [(r, "seventh" if (r+10)%12 in pcs else "triad") for r in range(12)
            if pcs in (collection(r, (0, 4, 7)), collection(r, (0, 4, 7, 10)),
                       collection(r, (0, 4, 10)))]


def tendency_motion(before, after, root):
    if before is None or after is None:
        return None
    return {"leading_tone_up": [line for line, pitch in before.items()
                if line in after and pitch % 12 == (root+4)%12 and after[line]-pitch == 1],
            "seventh_down": [line for line, pitch in before.items()
                if line in after and pitch % 12 == (root+10)%12 and after[line]-pitch in (-1, -2)]}


def dominant_relation(before, after):
    """Immediate destination and tendency evidence, not a cadence verdict."""
    result = []
    for root, quality in dominant_roots(before["keys"]):
        target = (root+5)%12
        modes = tonic_modes(after["keys"], target, min(after["keys"]))
        tendencies = tendency_motion(before.get("lines"), after.get("lines"), root)
        if quality == "triad" and not (modes or (tendencies and tendencies["leading_tone_up"])):
            continue
        actual = {k%12 for k in after["keys"]}
        vi = (target+9)%12
        deceptive = (min(after["keys"])%12 == vi and actual in
                     (collection(vi, (0,3,7)), collection(vi, (0,3,7,10))))
        lines1, lines2 = before.get("lines"), after.get("lines")
        shift = None
        if lines1 and lines2 and lines1.keys() == lines2.keys():
            moves = {lines2[k]-v for k,v in lines1.items()}
            if len(moves)==1 and next(iter(moves)) != 0:
                shift = next(iter(moves))
        result.append({"dominant_root_pc":root,"quality":quality,"expected_target_pc":target,
                       "arrival_modes":modes,"major_key_deceptive_compatible":deceptive,
                       "uniform_line_transposition_semitones":shift,"tendency_motion":tendencies})
    return result


def contextual_relations(frames):
    """A contiguous harmonic segment; compare prior and subsequent arrivals.

    Reference is provisional, supported by seventh-to-tonic arrivals; triadic
    fifth motion alone is not used to change it.
    No length threshold converts tonicization into modulation.
    """
    edges = [dominant_relation(a,b) for a,b in zip(frames,frames[1:])]
    arrivals = [(i, e["expected_target_pc"], e["arrival_modes"]) for i, es in enumerate(edges)
                for e in es if e["arrival_modes"] and e["quality"] == "seventh"]
    home = None
    pending = None
    for i, es in enumerate(edges):
        for e in es:
            target=e["expected_target_pc"]
            relation = dict(e, edge_index=i, reference_arrival_edge=home[0] if home else None,
                            reference_center_pc=home[1] if home else None)
            if e["arrival_modes"]:
                relation["relation"]="dominant_target_arrival_candidate"
                if home and home[1] != target and e["quality"] == "seventh":
                    later=[a for a in arrivals if a[0]>i and a[1] in (home[1],target)]
                    relation["later_reference_or_target_arrivals"]=[{"edge_index":j,"center_pc":p,"modes":m} for j,p,m in later]
                    if later and later[0][1]==home[1]:
                        relation["relation"]="local_tonicization_return_candidate"
                    elif later and later[0][1]==target:
                        relation["relation"]="new_region_supported_candidate"
                    else:
                        relation["relation"]="local_target_or_new_region_unresolved"
            elif home and home[1]==target and "major" in home[2] and e["major_key_deceptive_compatible"]:
                relation["relation"]="deceptive_motion_candidate"
            elif e["uniform_line_transposition_semitones"] is not None and e["quality"]=="seventh":
                relation["relation"]="constant_structure_candidate"
            else:
                relation["relation"]="expected_target_not_observed"
            yield relation
        for a in (a for a in arrivals if a[0] == i):
            if home is None or a[1] == home[1]:
                home, pending = a, None
            elif pending == a[1]:
                home, pending = a, None
            else:
                pending = a[1]
