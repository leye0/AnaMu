"""Native R11 translation walkthrough on existing musical entries."""
from pathlib import Path
from collections import Counter
import json
from anamu_analysis.midi_io import read_midi
from anamu_analysis.detectors import rhythmic_context

root=Path("docs/courses/berklee-online")
cases=[
 root/"OMPRD-386/microtiming-snare-kick-tous-instruments.mid",
 root/"OMPRD-386/microtiming-avec-basse-fixe.mid",
 root/"OMPRD-386/basse-kick-alignement-anticipation-retard.mid",
 root/"OMPRD-386/backbeat-deplacement-tension-retour.mid",
 root/"OMPRD-386/quantization-groove-quatre-variables.mid",
 root/"OCMUS-105/meme-groove-tempo-variable.mid",
 root/"OCMUS-105/contre-rythme-3-2-trois-phases.mid",
 root/"OPERC-160/ghost-note-contraste-faible-moyen-backbeat.mid",
 root/"OPERC-160/gmd-groove2-drummer7.mid",
 root/"OCMUS-105/contre-rythme-3-contre-2-linearise.mid",
 Path("docs/courses/berklee/CM-221/trois-voix-une-descente.mid")
]
for path in cases:
    f=read_midi(path,"unknown" if "gmd-" in str(path) else "gm1")
    obs=rhythmic_context(f)
    rows=[o["observed"] for o in obs if o["kind"]=="layer_translation_context"]
    counts=Counter(); examples={}
    for q in rows:
        counts[q["relation"]]+=1
        counts[q["reference_kind"]]+=1
        for row in q["layer_evidence"]:
            counts["layer_"+row["status"]]+=1
            if row["status"]=="unequal_date_support":
                partial=row["partial"]
                counts["partial_tied_maxima"]+=len(partial.get("candidates",[]))>1
                examples.setdefault("partial",{"span":q["current_span_ticks"],"reference":q["reference_span_ticks"],"layer":row})
        if any(len(c["layers"])>1 and c["shift_ticks"]!=0 for c in q["translation_classes"]):
            counts["moving_multilayer_classes"]+=1
            examples.setdefault("moving_class",q)
        if q["relation"]=="unchanged" and any(r.get("physical_available") and r.get("uniform_relative_time_change_us")!=[0,1] for r in q["layer_evidence"]):
            counts["unchanged_ticks_clock_changed"]+=1
            examples.setdefault("clock",q)
        if any(r.get("attributes",{}).get("key_velocity_preserved") is False for r in q["layer_evidence"]):
            counts["key_velocity_changed"]+=1
        examples.setdefault(q["relation"],q)
        if q["reference_kind"]=="exact_geometry_return":examples.setdefault("return",q)
    selected=[]
    if "gmd-" not in str(path) and "trois-voix" not in str(path):
        selected=[{"reference_kind":q["reference_kind"],"reference":q["reference_span_ticks"],"current":q["current_span_ticks"],
                   "relation":q["relation"],"classes":q["translation_classes"],"physical_classes":q["physical_translation_classes"],
                   "layers":[{"layer":r["source_layer"],"status":r["status"],"uniform":r.get("uniform_shift_ticks"),
                              "range":r.get("shift_range_ticks"),"interval_changes":r.get("adjacent_interval_changes_ticks"),
                              "attributes":r.get("attributes")} for r in q["layer_evidence"]]} for q in rows]
    print(json.dumps({"case":str(path),"attacks":len(f["notes"]),"observations":len(obs),"contexts":len(rows),
                      "counts":dict(counts),"examples":examples,"selected":selected},ensure_ascii=False,allow_nan=False),flush=True)
