"""Native density walkthrough: literal events, dates, clocks and source distribution."""
from pathlib import Path
from collections import Counter
from anamu_analysis.midi_io import read_midi
from anamu_analysis.temporal_expression import temporal_expression_observations
import json
root=Path("docs/courses")
paths=[root/"mcgill/MUSP-240/accelerer-quoi.mid",
       root/"berklee-online/OMPRD-386/lineaire-versus-superpose.mid",
       root/"berklee/CM-343/deux-percussionnistes-hocket-vers-simultaneite.mid",
       root/"berklee/CM-343/deux-interpretes-ou-un-meme-motif.mid",
       root/"berklee-online/OMPRD-386/fills-meme-arrivee-trois-versions.mid",
       root/"berklee-online/OCMUS-105/meme-groove-tempo-variable.mid",
       root/"berklee/CM-441/exemple.mid",
       Path("corpus/opera/items/mutopia-2227-main/score.mid")]
def brief(w):
    return {k:w[k] for k in ("span_ticks","attack_count","distinct_dates","simultaneous_dates","attacks_per_quarter","dates_per_quarter","attacks_per_second","dates_per_second","compatible_quarter_grid_ticks","key_occupancy")}
for path in paths:
    f=read_midi(path,"gm1")
    rows=[r for r in temporal_expression_observations(f) if r["kind"]=="multiscale_density_profile"]
    totals=Counter(); flags=Counter(); examples={}; measures=[]
    for row in rows:
        for scale,curve in row["scales"].items():
            ws=curve["windows"]
            totals[scale]+=len(ws)
            if scale=="measure":
                measures.extend(brief(w) for w in ws)
            for c in curve["adjacent_changes"]:
                for flag in c["flags"]:
                    flags[scale+":"+flag]+=1
                    if flag not in examples and scale=="measure":
                        examples[flag]={"before":brief(ws[c["before_index"]]),"after":brief(ws[c["after_index"]]),"layer_deltas":c["layer_attack_deltas"]}
    print(json.dumps({"case":str(path),"attacks":len(f["notes"]),"regions":len(rows),"windows":dict(totals),"flags":dict(flags),"examples":examples,
        "measures":measures[:28] if "accelerer-quoi" in str(path) else measures[:8]},ensure_ascii=False,allow_nan=False),flush=True)
