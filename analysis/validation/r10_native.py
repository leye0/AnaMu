"""Native musical walkthrough of partial layer correspondence."""
from pathlib import Path
from collections import Counter
import json
from anamu_analysis.midi_io import read_midi
from anamu_analysis.detectors import rhythmic_context

root=Path("docs/courses/berklee-online")
paths=[
 root/"OMPRD-386/basse-kick-alignement-anticipation-retard.mid",
 root/"OCMUS-105/contre-rythme-3-2-trois-phases.mid",
 root/"OCMUS-105/contre-rythme-3-contre-2-linearise.mid",
 root/"OMPRD-386/microtiming-avec-basse-fixe.mid",
 root/"OPERC-160/gmd-groove2-drummer1.mid",
 root/"OPERC-160/gmd-groove2-drummer5.mid",
 root/"OPERC-160/gmd-groove2-drummer7.mid",
 root/"OCOMP-250/retard-appoggiature.mid",
 Path("docs/courses/berklee/CM-221/trois-voix-une-descente.mid"),
 Path("docs/courses/mcgill/MUTH-304/sujet-complet-ou-amorce.mid"),
 Path("docs/courses/berklee/CM-343/deux-percussionnistes-hocket-vers-simultaneite.mid")
]
for path in paths:
    f=read_midi(path,"unknown" if "gmd-" in str(path) else "gm1")
    obs=rhythmic_context(f)
    rows=[o["observed"] for o in obs if o["kind"]=="partial_layer_correspondence"]
    counts=Counter()
    examples={}
    for p in rows:
        ex=p["exact_date_relation"]
        counts["shared_dates"]+=len(ex["shared"])
        counts["exclusive_dates"]+=len(ex["first_only"])+len(ex["second_only"])
        counts["shared_slots"]+=len(p["shared_sixteenth_slots"]["pairs"])
        counts["excluded_slots"]+=len(p["shared_sixteenth_slots"]["excluded"])
        q=p["ordered_alternatives"][-1]
        if q["status"]!="optimal_edges":
            counts["too_dense"]+=1
            continue
        counts["max_pairs"]+=q["max_pairs"]
        counts["forced_pairs"]+=q["forced_pair_count"]
        counts["possible_edges"]+=len(q["possible_pairs"])
        counts["ambiguous_dates"]+=sum(s["status"]=="ambiguous" for s in q["first_states"]+q["second_states"])
        counts["unmatched_min"]+=q["first_unmatched_min"]+q["second_unmatched_min"]
        if q["first_count"]!=q["second_count"]:
            counts["unequal_density"]+=1
        if q["forced_pair_count"]<q["max_pairs"]:
            counts["ambiguous_optima"]+=1
            examples.setdefault("ambiguous",{"span":p["span_ticks"],"layers":p["source_layers"],"alternatives":p["ordered_alternatives"]})
        if p["ordered_alternatives"][-2].get("forced_pair_count")!=q["forced_pair_count"]:
            counts["cost_changes_forced"]+=1
            examples.setdefault("cost",{"span":p["span_ticks"],"layers":p["source_layers"],"alternatives":p["ordered_alternatives"][-2:]})
        if p["ordered_alternatives"][1].get("max_pairs")!=q["max_pairs"]:
            counts["bound_changes_pairs"]+=1
            examples.setdefault("bound",{"span":p["span_ticks"],"layers":p["source_layers"],"alternatives":[p["ordered_alternatives"][1],q]})
        holds=p.get("independent_held_relations")
        if holds:
            for direction,relations in holds.items():
                counts["attack_against_hold"]+=len(relations)
                if relations:
                    examples.setdefault("independent_hold",{"span":p["span_ticks"],"layers":p["source_layers"],
                                                           "direction":direction,"relation":relations[0]})
                    if q["max_pairs"]==0:
                        examples.setdefault("hold_without_pair",{"span":p["span_ticks"],"layers":p["source_layers"],
                                                               "direction":direction,"relation":relations[0]})
        for x in p["polyphonic_contexts"]:
            counts["polyphonic_contexts"]+=1
            if x["local_motion_relation"]:
                counts[x["local_motion_relation"]]+=1
                examples.setdefault(x["local_motion_relation"],{"span":p["span_ticks"],"layers":p["source_layers"],"context":x})
            if x["first"]["held_ids_at_other_attack"] or x["second"]["held_ids_at_other_attack"]:
                counts["held_contexts"]+=1
                examples.setdefault("held",{"span":p["span_ticks"],"layers":p["source_layers"],"context":x})
        if p["shared_sixteenth_slots"]["excluded"]:
            examples.setdefault("slot_exclusions",{"span":p["span_ticks"],"layers":p["source_layers"],"excluded":p["shared_sixteenth_slots"]["excluded"][:2]})
    if "retard-appoggiature" in str(path):
        examples["dissonance_holds"]=[{"span":p["span_ticks"],"layers":p["source_layers"],
                                        "holds":p["independent_held_relations"]}
                                      for p in rows if p["independent_held_relations"] and
                                      any(q["attack_tick"]==1920 for v in p["independent_held_relations"].values() for q in v)]
    if "basse-kick" in str(path) or "trois-phases" in str(path):
        target=([1,9,36],[2,0,-1]) if "basse-kick" in str(path) else ([1,9,76],[2,9,77])
        selected=[p for p in rows if p["source_layers"]==list(target)]
        if not selected and "trois-phases" in str(path):
            selected=[p for p in rows if {k[2] for k in p["source_layers"]}=={76,77}]
        examples["target_blocks"]=[{"span":p["span_ticks"],"layers":p["source_layers"],"shared":len(p["exact_date_relation"]["shared"]),
                                    "first_only":len(p["exact_date_relation"]["first_only"]),"second_only":len(p["exact_date_relation"]["second_only"]),
                                    "forced_lags":[q["lag_ticks"] for q in p["ordered_alternatives"][-1].get("possible_pairs",[]) if q["forced_in_all_optima"]],
                                    "max_pairs_by_bound":[q["max_pairs"] for q in p["ordered_alternatives"] if q["objective"]=="max_pairs_then_min_absolute_lag"]} for p in selected[::4]]
    print(json.dumps({"case":str(path),"attacks":len(f["notes"]),"native_observations":len(obs),
                      "contexts":len(rows),"counts":dict(counts),"examples":examples},ensure_ascii=False,allow_nan=False),flush=True)
