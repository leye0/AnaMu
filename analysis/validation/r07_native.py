"""Native musical walkthrough of R07 on existing MIDI and audio."""
from pathlib import Path
from collections import Counter
from fractions import Fraction
import json
from anamu_analysis.midi_io import read_midi
from anamu_analysis.swing_relations import swing_contexts
from anamu_analysis.detectors import rhythmic_context
from anamu_analysis.audio_relations import decode_audio, signal_level
from anamu_analysis.tempo_relations import TempoClock

def emit(obj):
    print(json.dumps(obj,ensure_ascii=False,allow_nan=False),flush=True)

root=Path("docs/courses/berklee-online")
cases=[
    root/"OPERC-160/swing-croches-trois-rapports.mid",
    root/"OPERC-160/shuffle-droit-inegal-demi-temps.mid",
    root/"OMPRD-386/quantization-groove-quatre-variables.mid",
    root/"OMPRD-386/microtiming-snare-kick-tous-instruments.mid",
    root/"OCMUS-105/meme-groove-tempo-variable.mid",
    root/"OPERC-160/gmd-groove2-drummer7.mid",
    Path("docs/courses/mcgill/MUSP-240/accelerer-quoi.mid")
]
for path in cases:
    f=read_midi(path,"unknown" if "gmd-groove" in str(path) else "gm1")
    obs=rhythmic_context(f)
    contexts=[o["observed"] for o in obs if o["kind"]=="unequal_pair_context"]
    backbeats=[o["observed"] for o in obs if o["kind"]=="subdivision_backbeat_context"]
    summaries=[]
    for p in contexts:
        nominal=p["nominal_pairs"];runs=p["observed_pair_chains"]
        counts=Counter(tuple(n["ratio"]) for n in nominal)
        floating=[r for r in runs if r["repeated_pair_count"]>=2 and not r["anchored_pairs"]]
        variations=[r for r in runs if r["repeated_pair_count"]>=2 and r["ratio_changes"]]
        example=next((r for r in floating if r["exact_parent_pairs"]==r["repeated_pair_count"]),None)
        if example is None:example=next(iter(floating),None)
        summaries.append({"layer":p["source_layer"],"parent":p["parent_ticks"],"span":p["span_ticks"],
                          "nominal_ratios":[[list(k),v] for k,v in sorted(counts.items())],
                          "boundary_count":sum(bool(n["next_boundary_ids"]) for n in nominal),
                          "nominal_grid_examples":[{"ratio":list(k),"grids":next(n["compatible_grids"] for n in nominal if tuple(n["ratio"])==k)} for k in sorted(counts)],
                          "observed_chains":len(runs),"floating_chains":len(floating),
                          "variable_chains":len(variations),
                          "floating_example":example["pairs"][:3] if example else None,
                          "variable_example":variations[0]["pairs"][:3] if variations else None,
                          "clock_difference_examples":[q for r in runs for q in r["pairs"] if q["time_ratio"]!=q["ratio"]][:2]})
    # Avoid huge logs for human examples while retaining the actual partitions.
    emit({"case":str(path),"attacks":len(f["notes"]),"ppq":f["ticks_per_quarter"],"tempo":f["tempo_events"],
          "native_observations":len(obs),"contexts":summaries,
          "backbeat":[{"span":p["span_ticks"],"hat":p["subdivision_source"],"snare":p["snare_source"],
                       "ratios":p["ratios"],"patterns":[[v["pattern"],v["support"]] for v in p["snare_evidence"]["patterns"]],
                       "change":p["change_from_previous_bar"]} for p in backbeats]})
# Existing rendered audio: compare onset-window energy at declared phases
# (not isolated hi-hat, not listener salience; no synchronization inferred).
path=root/"OPERC-160/shuffle-droit-inegal-demi-temps.mid"
f=read_midi(path,"gm1")
clock=TempoClock(f["ticks_per_quarter"],[(e["tick"],e["microseconds_per_quarter"]) for e in f["tempo_events"]])
x,sr,info=decode_audio(path.with_suffix(".mp3"))
rows=[]
ppq=f["ticks_per_quarter"]
for block in range(3):
    for offset in (-.01,0,.01):
        values={}
        for phase in (Fraction(1,2),Fraction(2,3)):
            levels=[]
            for bar in range(block*4,(block+1)*4):
                for beat in range(4):
                    t=float(clock.at((bar*4+beat+phase)*ppq))/1e6+offset
                    a,z=round(t*sr),round((t+.04)*sr)
                    if 0<=a<z<=len(x):
                        levels.append(signal_level(x[a:z])["mean_square"])
            values[str(phase)]={"windows":len(levels),"mean_square":sum(levels)/len(levels) if levels else None}
        rows.append({"block":block,"assumed_offset_seconds":offset,"phases":values})
emit({"audio":info,"phase_energy":rows})
