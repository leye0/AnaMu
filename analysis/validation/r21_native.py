"""Native musical evidence for articulation and local timing on existing MIDI."""
from pathlib import Path
from collections import Counter
import json
from anamu_analysis.midi_io import read_midi
from anamu_analysis.temporal_expression import temporal_expression_observations
from anamu_analysis.percussion_relations import gate_evidence_available
root=Path("docs/courses")
paths=[
 root/"berklee/COND-217/avant-apres-la-meme-attaque.mid",
 root/"berklee/COND-217/rubato-tempo-voix.mid",
 root/"berklee/CM-320/quatre-temps-deux-horloges.mid",
 root/"mcgill/MUSP-240/accelerer-quoi.mid",
 root/"berklee-online/OCOMP-250/retard-appoggiature.mid",
 root/"berklee/CM-221/exemple.mid",
 Path("corpus/opera/items/mutopia-2227-main/score.mid"),
 Path("corpus/opera/items/mutopia-1651-DavidEtJonathas-3/score.mid"),
]
for path in paths:
    f=read_midi(path,"gm1")
    rows=list(temporal_expression_observations(f))
    counts=Counter(q["kind"] for q in rows)
    selected=[]; categories=Counter()
    for q in rows:
        if q["kind"]=="local_spacing_contrast":
            if "avant-apres" in str(path) and q["pitch_triple"]==[72,74,72]:
                selected.append(q)
        elif q["kind"]=="agogic_context_contrast":
            ref=q["reference"]
            for c in q["contrasts"]:
                o=c["occurrence"]
                flags=[]
                if any(len(g)>1 for g in q["pitch_groups"]): flags.append("polyphonic_group")
                if ref["source_held_note_ids"] or o["source_held_note_ids"]: flags.append("held_source_keys")
                if any(g["signed_gap_ticks"]<0 for v in (ref,o) for g in v["target_gates"] if g["signed_gap_ticks"] is not None): flags.append("overlap")
                if c["clock_boundary_in_either_context"]: flags.append("internal_clock_boundary")
                if c["same_nominal_spacing"] and not c["same_elapsed_spacing"]: flags.append("clock_only_spacing")
                if "active_pitch_classes" in c["changed_axes"]: flags.append("different_pitch_context")
                for flag in flags:
                    categories[flag]+=1
                    if categories[flag]==1:
                        selected.append({"example_of":flag,"source":q["source_layer"],"pitches":q["pitch_groups"],"reference":ref,"contrast":c})
    print(json.dumps({"case":str(path),"attacks":len(f["notes"]),"gate_reliable":gate_evidence_available(f),
        "counts":dict(counts),"categories":dict(categories),"selected":selected},ensure_ascii=False,allow_nan=False),flush=True)
