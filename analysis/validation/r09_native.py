"""Native R09 musical walkthrough on existing complete human takes and clock studies."""
from collections import Counter
from fractions import Fraction
from itertools import combinations
from pathlib import Path
import json
from anamu_analysis.midi_io import read_midi
from anamu_analysis.performance_timing import performance_timing_observations
from anamu_analysis.local_performance import compare_windows,clock_for

def emit(d):
    print(json.dumps(d,ensure_ascii=False,allow_nan=False),flush=True)

root=Path("docs/courses/berklee-online")
paths=[root/f"OPERC-160/gmd-groove2-drummer{i}.mid" for i in (1,5,7)]
paths += [root/"OCMUS-105/meme-groove-tempo-variable.mid",
          root/"OMPRD-386/microtiming-snare-kick-tous-instruments.mid",
          Path("docs/courses/berklee/COND-217/rubato-tempo-voix.mid"),
          Path("docs/courses/mcgill/MUSP-240/accelerer-quoi.mid")]
takes=[]
for path in paths:
    f=read_midi(path,"unknown" if "gmd-" in str(path) else "gm1")
    profiles=list(performance_timing_observations(f))
    ppq=f["ticks_per_quarter"]
    clock=clock_for(f)
    if "gmd-" in str(path):
        takes.append((str(path),f,profiles[0]))
    rows=[]
    for p in profiles:
        for key,prof in [(None,p["profile"])]+[(k["midi_key"],k["profile"]) for k in p["raw_key_profiles"]]:
            local=prof["local_dispersion"]
            rows.append({"layer":p["source_layer"],"key":key,"span":p["span_ticks"],
                         "attacks":prof["attack_count"],"assigned":len(prof["assigned"]),
                         "ties":len(prof["ambiguous"]),"collisions":len(prof["same_key_slot_collisions"]),
                         "overall":local["all_attack_weighted"],
                         "outside":local["out_of_region_assigned_ids"],"outside_ties":local["out_of_region_tied_ids"],
                         "cross_tempo":local["cross_tempo_residuals"],
                         "windows":[{"span":w["slot_span"],"complete":w["complete_window"],
                                     "exclusive":w["exclusive_count"],"attack_count":w["attack_count"],
                                     "statistics":w["exclusive"]} for w in local["windows"]],
                         "phases":[q for q in local["exclusive_global_phases"] if q["phase"] in (4,12)],
                         "adjacent":[{"first":q["first_slot_span"],"second":q["second_slot_span"],
                                      "status":q["status"],"common":q.get("common_count")} for q in local["adjacent_equal_support"]]})
    emit({"case":str(path),"attacks":len(f["notes"]),"ppq":ppq,"end_tick":f["end_tick"],
          "tempo_count":len(f["tempo_events"]),"profiles":rows})

# Common support is defined per raw key, not per aggregate drum chord.
for (name_a,fa,pa),(name_b,fb,pb) in combinations(takes,2):
    keys_a={k["midi_key"]:k["profile"] for k in pa["raw_key_profiles"]}
    keys_b={k["midi_key"]:k["profile"] for k in pb["raw_key_profiles"]}
    comparisons=[]
    for key in sorted(keys_a.keys()&keys_b.keys()):
        a=keys_a[key]["local_dispersion"]["windows"]
        b=keys_b[key]["local_dispersion"]["windows"]
        for wa,wb in zip(a,b):
            q=compare_windows(wa,wb,pa["grid_origin_tick"],pb["grid_origin_tick"],
                              Fraction(*pa["grid_step_ticks"]),Fraction(*pb["grid_step_ticks"]),
                              fa["ticks_per_quarter"],fb["ticks_per_quarter"],clock_for(fa),clock_for(fb),16)
            if q["status"]!="common_support":continue
            comparisons.append({"key":key,"slot_span":wa["slot_span"],"common":q["common_count"],
                                "first_count":q["first_exclusive_count"],"second_count":q["second_exclusive_count"],
                                "first":q["first"],"second":q["second"],"phase_key_counts":q["phase_key_counts"],
                                "example":q["pairs"][:1]})
    emit({"comparison":[name_a,name_b],"rows":comparisons})

# Find actual residual intervals that cross a tempo event, not synthetic notes.
# Restrict to explicit quarter-meter regions and unique nearest slots.
from bisect import bisect_right
from anamu_analysis.rhythmic_relations import nearest_grid
from anamu_analysis.local_performance import physical_offset
from anamu_analysis.tempo_observations import event_groups
from anamu_analysis.subdivision_relations import rational
scan=Counter()
cross=[]
same_offset=[]
paths=list(Path("docs/courses").rglob("*.mid"))+list(Path("corpus/opera/items").rglob("score.mid"))
for path in sorted(paths):
    scan["files_examined"]+=1
    try:f=read_midi(path,"unknown")
    except (ValueError,OSError,EOFError,TypeError,KeyError):
        scan["unreadable"]+=1
        continue
    if len({e["microseconds_per_quarter"] for e in f["tempo_events"]})<2:continue
    clock=clock_for(f)
    meters=event_groups(f["time_signature_events"],("numerator","denominator"))
    if clock is None or not meters:continue
    scan["variable_clock_files"]+=1
    anchors=sorted(meters)
    step=Fraction(f["ticks_per_quarter"],4)
    samples={}
    for n in f["notes"]:
        t=n["onset_tick"];i=bisect_right(anchors,t)-1
        if i<0 or meters[anchors[i]][0]["denominator"]!=4:continue
        origin=anchors[i]
        choices=nearest_grid(t,origin,step)
        if len(choices)!=1:continue
        slot,delta=choices[0]
        if not delta:continue
        nominal=origin+slot*step
        if nominal<origin or (i+1<len(anchors) and nominal>=anchors[i+1]):continue
        e={"slot":slot,"onset_tick":t}
        us=physical_offset(e,origin,step,clock)
        if us is None:continue
        a,z=sorted((nominal,t))
        boundaries=[q for q in clock.ticks if a<q<z]
        item={"path":str(path),"ppq":f["ticks_per_quarter"],"id":n["id"],
              "nominal":rational(nominal),"actual":t,"ticks":rational(delta),
              "us":rational(us),"boundaries":boundaries,
              "clock":[[q,clock.tempos[j]] for j,q in enumerate(clock.ticks)
                       if a<q<z or j==bisect_right(clock.ticks,a)-1]}
        if boundaries:
            scan["crossing_residuals"]+=1
            if len(cross)<4:cross.append(item)
        elif len(same_offset)<4:
            k=(n["track"],n["channel"],n["midi_key"],delta)
            old=samples.get(k)
            if old and old["us"]!=item["us"]:
                same_offset.append({"first":old,"second":item})
            samples.setdefault(k,item)
emit({"clock_scan":dict(scan),"crossing_examples":cross,"equal_tick_different_time_examples":same_offset})
