"""Native R12 musical walkthrough on existing backbeat witnesses."""
from pathlib import Path
from collections import Counter
import json
from anamu_analysis.midi_io import read_midi
from anamu_analysis.detectors import rhythmic_context

root=Path("docs/courses/berklee-online")
paths=[
 root/"OMPRD-386/backbeat-deplacement-tension-retour.mid",
 root/"OPERC-160/deplacement-backbeat-ab.mid",
 root/"OPERC-160/shuffle-droit-inegal-demi-temps.mid",
 root/"OPERC-160/ghost-notes-ab.mid",
 root/"OPERC-160/ghost-note-contraste-faible-moyen-backbeat.mid",
 root/"OPERC-160/charleston-pedale-avant-avec-apres-backbeat.mid",
 root/"OMPRD-386/microtiming-snare-kick-tous-instruments.mid",
 root/"OMPRD-386/microtiming-avec-basse-fixe.mid",
 root/"OMPRD-386/quantization-groove-quatre-variables.mid",
 root/"OCMUS-105/meme-groove-tempo-variable.mid",
 root/"OPERC-160/gmd-groove2-drummer7.mid",
 root/"OMPRD-386/lineaire-versus-superpose.mid",
 root/"OPERC-160/paradiddle-orchestration-mains.mid"
]
for path in paths:
    f=read_midi(path,"unknown" if "gmd-" in str(path) else "gm1")
    obs=rhythmic_context(f)
    rows=[o["observed"] for o in obs if o["kind"]=="backbeat_placement_context"]
    counts=Counter()
    selected=[]
    for q in rows:
        e=q["evidence"]
        counts["unresolved"]+=e["unresolved"]
        counts["multiple_candidates"]+=len(e["candidates"])>1
        for c in e["candidates"]:
            counts[c["pattern"]]+=1
            counts[c["support"]]+=1
        changes=[]
        for c in q["comparisons"]:
            counts[c["reference_kind"]]+=1
            if c["reference_kind"]=="previous_measure":
                for field in ("snare_attack_geometry_preserved","snare_velocity_layout_preserved","kick_commands_preserved","subdivision_ratios_preserved","other_layer_commands_preserved","quarter_durations_preserved"):
                    if c[field] is False:counts[field.replace("_preserved","_changed")]+=1
            if c["reference_kind"]!="previous_measure" or any(c[k] is False for k in ("snare_attack_geometry_preserved","snare_velocity_layout_preserved","kick_commands_preserved","subdivision_ratios_preserved","other_layer_commands_preserved","quarter_durations_preserved")):
                changes.append(c)
        if changes or not selected:
            selected.append({"span":q["span_ticks"],"source":q["snare_source"],
                "candidates":e["candidates"],"attack_layout":e["attack_layout"],
                "subdivision_sources":q["subdivision_sources"],"comparisons":changes})
    print(json.dumps({"case":str(path),"attacks":len(f["notes"]),"observations":len(obs),"contexts":len(rows),"counts":dict(counts),"selected":selected},ensure_ascii=False,allow_nan=False),flush=True)
