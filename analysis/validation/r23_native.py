"""Native musical preparation and arrival walkthrough on existing MIDI."""
from pathlib import Path
from collections import Counter
import json
from anamu_analysis.midi_io import read_midi
from anamu_analysis.structural_rhythm import structural_rhythm_observations
root=Path("docs/courses")
paths=[root/"berklee-online/OMPRD-386/fills-meme-arrivee-trois-versions.mid",
       root/"berklee-online/OCOMP-485/trois-mesures-ou-quatre.mid",
       root/"berklee/COND-217/rubato-tempo-voix.mid",
       root/"berklee-online/OCMUS-105/quatre-quarts-contre-cycle-trois-temps.mid",
       root/"berklee-online/OMPRD-386/lineaire-versus-superpose.mid",
       root/"berklee/CM-441/exemple.mid",
       Path("corpus/opera/items/mutopia-1651-DavidEtJonathas-3/score.mid"),
       Path("corpus/opera/items/mutopia-2227-main/score.mid")]
for path in paths:
    f=read_midi(path,"gm1")
    rows=list(structural_rhythm_observations(f))
    counts=Counter(q["kind"] for q in rows)
    reasons=Counter(); examples={}
    for q in rows:
        k=q["kind"]
        if k=="rhythmic_preparation_contrast":
            label=k
            brief={"equal_measures":q["equal_continuation_measures"],
                   "occurrences":[{"arrival":o["arrival_tick"],"continuation_attacks":len(o["continuation_attack_ids"]),
                       "continuation_span":o["continuation_span_ticks"],"prep":{k:v for k,v in o["preparation"].items() if k!="attack_ids"}} for o in q["occurrences"]]}
        elif k=="rhythmic_arrival_context":
            brief={a:q[a] for a in ("arrival_tick","reasons","entering_source_layers","pickup_candidates")}
            brief["windows"]=[{a:v for a,v in w.items() if a not in ("note_ids","successive_attack_intervals_ticks")} for w in q["preparation_windows"]]
            for reason in q["reasons"]:
                reasons[reason]+=1
                if len(examples.setdefault(reason,[]))<1: examples[reason].append(brief)
            continue
        elif k=="rhythmic_transformed_preparation":
            label="transformed"
            brief={a:q[a] for a in ("arrival_ticks","same_pitch_commands","same_velocity_geometry","uniform_pitched_transposition")}
            brief["continuation_attacks"]=len(q["reference_note_ids"])
            brief["windows"]=[{a:v for a,v in w.items() if a not in ("note_ids","successive_attack_intervals_ticks")} for w in q["preparation_windows"]]
        else: continue
        if len(examples.setdefault(label,[]))<3: examples[label].append(brief)
    print(json.dumps({"case":str(path),"attacks":len(f["notes"]),"counts":dict(counts),"reasons":dict(reasons),"examples":examples},ensure_ascii=False,allow_nan=False),flush=True)
