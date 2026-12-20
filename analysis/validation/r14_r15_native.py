"""Native comparison of existing hocket, reduction and cross-cycle witnesses."""
from pathlib import Path
from collections import Counter
import json
from anamu_analysis.midi_io import read_midi
from anamu_analysis.detectors import pulse_context
from anamu_analysis.percussion_relations import percussion_observations

root=Path("docs/courses")
paths=[
 root/"berklee-online/OCMUS-105/contre-rythme-3-contre-2-linearise.mid",
 root/"berklee-online/OCMUS-105/contre-rythme-3-2-trois-phases.mid",
 root/"berklee-online/OCMUS-105/quatre-quarts-contre-cycle-trois-temps.mid",
 root/"berklee/CM-343/deux-percussionnistes-hocket-vers-simultaneite.mid",
 root/"berklee/CM-343/deux-interpretes-ou-un-meme-motif.mid",
 root/"berklee-online/OMPRD-386/lineaire-versus-superpose.mid",
 root/"berklee-online/OPERC-160/shuffle-droit-inegal-demi-temps.mid",
]
for path in paths:
    f=read_midi(path,"gm1")
    rows=[o["observed"] for o in pulse_context(f)]
    counts=Counter(row["relation"]["relation"] for row in rows)
    selected=[]
    for row in rows:
        q=row["relation"]
        d=q.get("distribution_change",q if q["relation"]=="layer_distribution_change_candidate" else None)
        if d:
            counts["distribution_changes"]+=1
            selected.append({"span":row["span_ticks"],"distribution":d})
        if q["relation"]=="concurrent_cycle_candidate":
            selected.append({"span":row["span_ticks"],"sources":row["source_layers"],"cycles":q})
    blocks=[]
    for row in percussion_observations(f):
        if row["kind"]=="percussion_block_contrast":
            blocks.append({"span":row["span_ticks"],"counts":[row["source"]["attack_count"],row["target"]["attack_count"]],
                "dates":[row["source"]["distinct_dates"],row["target"]["distinct_dates"]],
                "assignment_groups":len(row["changed_assignment_groups"])})
    print(json.dumps({"case":str(path),"attacks":len(f["notes"]),"counts":dict(counts),
                      "selected":selected,"percussion_blocks":blocks},ensure_ascii=False,allow_nan=False),flush=True)
