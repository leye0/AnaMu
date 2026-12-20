"""Native musical evidence on existing clock, rate and rubato witnesses."""
from collections import Counter
from pathlib import Path
import json
import mido
from anamu_analysis.midi_io import read_midi
from anamu_analysis.detectors import clock_context, rhythmic_context

root=Path("docs/courses")
paths=[
 root/"berklee/CM-320/quatre-temps-deux-horloges.mid",
 root/"berklee/COND-217/rubato-tempo-voix.mid",
 root/"berklee/COND-217/exemple.mid",
 root/"mcgill/MUSP-240/accelerer-quoi.mid",
 root/"berklee-online/OCMUS-105/meme-groove-tempo-variable.mid",
 root/"berklee-online/OCOMP-485/exemple.mid",
]
# Discover actual repertoire examples of successive directional tempo changes,
# without treating a catalog hit as an executed result.
extra=[]
for path in sorted(Path("corpus").rglob("*.mid")):
    if len(extra)>=3: break
    try:
        midi=mido.MidiFile(path)
        t=0; changes=[]
        for msg in mido.merge_tracks(midi.tracks):
            t+=msg.time
            if msg.type=="set_tempo" and (not changes or changes[-1][1]!=msg.tempo):
                changes.append((t,msg.tempo))
        if not any((b[1]-a[1])*(c[1]-b[1])>0 for a,b,c in zip(changes,changes[1:],changes[2:])):
            continue
        if sum(msg.type=="note_on" and msg.velocity>0 for tr in midi.tracks for msg in tr)>3000:
            continue
        extra.append(path)
    except (OSError,ValueError,EOFError): continue
# Find one positive example of an internal bar clock change and, if available,
# a return with exact compensation. Select metadata only, then run the real engine.
from fractions import Fraction
intra_witness = compensated_witness = None
scanned = 0
for path in sorted(root.rglob("*.mid")) + sorted(Path("corpus").rglob("*.mid")):
    if intra_witness and compensated_witness: break
    try:
        midi=mido.MidiFile(path)
        if midi.ticks_per_beat<=0 or sum(msg.type=="note_on" and msg.velocity>0 for tr in midi.tracks for msg in tr)>3000:
            continue
        t=0; tempos={0:500000}; meters={}
        for msg in mido.merge_tracks(midi.tracks):
            t+=msg.time
            if msg.type=="set_tempo": tempos[t]=msg.tempo
            elif msg.type=="time_signature": meters[t]=(msg.numerator,msg.denominator)
        scanned+=1
        if not intra_witness:
            for tick in sorted(tempos):
                if not 0<tick<t or tick in meters: continue
                starts=[s for s in meters if s<tick]
                if not starts: continue
                anchor=max(starts); n,d=meters[anchor]
                length=Fraction(4*n*midi.ticks_per_beat,d)
                if length.denominator==1 and (tick-anchor)%length:
                    intra_witness=path
                    break
        if not compensated_witness:
            points=[]
            for tick,value in sorted(tempos.items()):
                if not points or points[-1][1]!=value: points.append((tick,value))
            seen={}
            for i,(tick,value) in enumerate(points):
                if value in seen:
                    j=seen[value]
                    deltas=[(b[0]-a[0])*(a[1]-value) for a,b in zip(points[j:i],points[j+1:i+1])]
                    if any(deltas) and not sum(deltas):
                        compensated_witness=path
                        break
                seen[value]=i
    except (OSError,ValueError,EOFError): continue
print(json.dumps({"metadata_scan":scanned,"intra_witness":str(intra_witness),"compensated_witness":str(compensated_witness)}),flush=True)
for path in dict.fromkeys(paths+extra+[p for p in (intra_witness,compensated_witness) if p]):
    f=read_midi(path,"gm1")
    clocks=[o["observed"] for o in clock_context(f)]
    rhythms=[o["observed"] for o in rhythmic_context(f) if o["kind"] in
             ("local_clock_placement_contrast","declared_clock_trajectory","attack_rate_contrast")]
    pivots=[]; returns=[]; intra=[]
    for q in clocks:
        for layer in q["layer_evidence"]:
            for p in layer["pivot_evidence"]:
                if p["status"]=="observed_both_sides":
                    pivots.append({"tick":q["tick"],"source":layer["source_layer"],
                        "values":[p["before_value"],p["after_value"]],"us":p["duration_us"],
                        "before_count":len(p["before_matches"]),"after_count":len(p["after_matches"]),
                        "touches_boundary":p["touches_boundary"]})
        if q["tempo_return"]:
            z=q["tempo_return"]
            returns.append({k:z[k] for k in ("span_ticks","net_departure_us","compensated","opposing_departures","transitions")})
        if q["containing_measure_clock"]:
            intra.append(q["containing_measure_clock"])
    local=[]; trends=[]
    for q in rhythms:
        if q["kind"]=="local_clock_placement_contrast":
            local.append({"reference":q["reference_span_ticks"],"current":q["current_span_ticks"],
                "duration_delta_us":q["duration_delta_us"],
                "layers":[{"source":l["source_layer"],"placement":l["placement_changed"],"clock":l["clock_changed_at_attacks"],
                    "tick_shifts":sorted({m["placement_delta_ticks"] for m in l["matches"]}),
                    "clock_shifts":sorted({tuple(m["clock_delta_us"]) for m in l["matches"]})} for l in q["layers"]]})
        elif q["kind"]=="declared_clock_trajectory":
            trends.append({k:q[k] for k in ("span_ticks","direction","tempo_points","net_departure_us")})
    print(json.dumps({"case":str(path),"attacks":len(f["notes"]),"clock_changes":len(clocks),
        "pivot_count":len(pivots),"pivots":pivots[:12],"return_count":len(returns),"returns":returns[:5],
        "intra_count":len(intra),"intra":intra[:2],"counts":dict(Counter(q["kind"] for q in rhythms)),
        "local":local[:20],"trends":trends[:4]},ensure_ascii=False,allow_nan=False),flush=True)
