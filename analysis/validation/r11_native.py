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
        if q["all_comparable_tick_dates_unchanged"] and q["any_comparable_physical_date_changed"]:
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

# Existing two full renders, explicit equal windows, no inferred alignment.
# Compare middle two measures of block A and D to reduce edge effects.
from fractions import Fraction
from anamu_analysis.audio_relations import decode_audio
from anamu_analysis.audio_comparison import paired_signal_relation
from anamu_analysis.local_performance import clock_for
for name in ("microtiming-snare-kick-tous-instruments","microtiming-avec-basse-fixe"):
    path=root/"OMPRD-386"/(name+".mid")
    f=read_midi(path,"gm1")
    clock=clock_for(f);ppq=f["ticks_per_quarter"]
    audio,sr,info=decode_audio(path.with_suffix(".mp3"))
    start_a=round(clock.at(4*ppq)*sr/1000000)
    start_d=round(clock.at(52*ppq)*sr/1000000)
    size=round(clock.between(4*ppq,12*ppq)*sr/1000000)
    shift=round(clock.between(0,16)*sr/1000000)
    rows=[]
    for lag in (-shift,0,shift):
        a=audio[start_a:start_a+size];d=audio[start_d+lag:start_d+lag+size]
        relation=paired_signal_relation(a,d,sr,[(40,200),(200,2000),(2000,12000)])
        rows.append({"lag_samples":lag,"lag_ms":lag*1000/sr,"cosine":relation["uncentered_cosine"],
                     "residual_db":relation["residual_to_reference_rms_db"],
                     "bands":[{"hz":b["band_hz"],"residual_db":b["residual_to_reference_power_db"]} for b in relation["bands"]]})
    print(json.dumps({"audio":name,"info":info,"reference_samples":[start_a,start_a+size],
                      "nominal_candidate_samples":[start_d,start_d+size],"candidate_lags":rows},
                     ensure_ascii=False,allow_nan=False),flush=True)
