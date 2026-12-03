"""Musical walkthrough: native MIDI/score readers and subdivision relations."""
from pathlib import Path
from collections import Counter, defaultdict
from fractions import Fraction
import json
from anamu_analysis.midi_io import read_midi
from anamu_analysis.musicxml_io import read_musicxml
from anamu_analysis.written_subdivision import written_subdivision
from anamu_analysis.subdivision_relations import subdivision_contexts, cell_grid_evidence, rational_cell_profile
from anamu_analysis.percussion_relations import measure_grid

def emit(obj):
    print(json.dumps(obj,ensure_ascii=False,allow_nan=False),flush=True)

root=Path("docs/courses/berklee-online")
cases=[
    root/"OPERC-160/swing-croches-trois-rapports.mid",
    root/"OMPRD-386/quantization-groove-quatre-variables.mid",
    root/"OCMUS-105/six-croches-6-8-vers-3-4.mid",
    root/"OCMUS-105/sept-huit-trois-groupements-identiques.mid",
    root/"OCMUS-105/neuf-huit-trois-hierarchies.mid",
    root/"OPERC-160/douze-pulsations-12-8-vers-6-4.mid",
    root/"OPERC-160/gmd-groove2-drummer7.mid",
    Path("docs/courses/mcgill/MUSP-240/accelerer-quoi.mid")
]
for path in cases:
    f=read_midi(path,"unknown" if "gmd-groove" in str(path) else "gm1")
    rows=list(subdivision_contexts(f))
    counts=Counter()
    examples={}
    for p in rows:
        for c in p["cells"]:
            for e in c["candidates"]:
                if e["complete_exact"]:counts[("exact",e["divisions"])]+=1
                if e["complete_half_tick"] and not e["complete_exact"]:counts[("rounded_only",e["divisions"])]+=1
            if c["anchored_pair"]:
                counts[("pair_with_boundary" if c["anchored_pair"]["next_boundary_ids"] else "pair_without_boundary",tuple(c["anchored_pair"]["ratio"]))]+=1
            if c["nested_cell_candidates"]:
                counts[("nested",0)]+=1
                examples.setdefault("nested",{"span":c["span_ticks"],"children":c["nested_cell_candidates"],"source":p["source_layer"]})
        if p["parent_readings"]==["observed_additive_grouping"]:
            counts[("additive",tuple(p["parent_grouping"]["groups"]))]+=1
            examples.setdefault("additive",{"span":p["span_ticks"],"groups":p["parent_grouping"]["groups"],"cells":[c["span_ticks"] for c in p["cells"]]})
        if "compound_conventional" in p["parent_readings"]:
            counts[("compound",0)]+=1
    emit({"case":str(path),"ppq":f["ticks_per_quarter"],"attacks":len(f["notes"]),"profiles":len(rows),"counts":[[str(k),v] for k,v in sorted(counts.items(),key=lambda x:str(x[0]))],"examples":examples})

# Read every available written score through the actual parser.
for path in sorted(Path("docs/courses").rglob("*.musicxml")):
    try:
        f=read_musicxml(path)
        s=written_subdivision(f)
        emit({"score":str(path),"notes":len(f["notes"]),"marked":len(s["marked_notes"]),
              "groups":len(s["explicit_groups"]),"nested":len(s["strictly_nested_group_spans"]),
              "unresolved":len(s["unresolved_marks"]),"examples":s["marked_notes"][:2]})
    except (ValueError,KeyError,TypeError) as e:
        emit({"score":str(path),"blocked":str(e)})

# Corpus scan: only complete explicit quarter and compound cells with 7 dates;
# no inference from a septuplet-compatible single onset or a sparse grid.
stats=Counter()
witnesses=[]
partial_witnesses=[]
mixed_witnesses=[]
paths=list(Path("docs/courses").rglob("*.mid"))+list(Path("corpus/opera/items").rglob("score.mid"))
for path in sorted(paths):
    stats["files_examined"]+=1
    try:
        f=read_midi(path,"unknown")
    except (ValueError,KeyError,TypeError,EOFError,OSError):
        stats["unreadable"]+=1
        continue
    ppq=f["ticks_per_quarter"]
    stats["readable"]+=1
    spans=measure_grid(f)
    if not spans:
        stats["no_explicit_grid"]+=1
        continue
    dates=defaultdict(set)
    for n in f["notes"]:
        dates[(n["track"],n["channel"])].add(n["onset_tick"])
    from bisect import bisect_left
    for layer,ts in dates.items():
        ticks=sorted(ts)
        for span in spans:
            if span["partial"]:continue
            start,end=span["span_ticks"]
            num,den=span["signature"]
            units={Fraction(ppq)}
            if num>=6 and num%3==0 and den>=8:units.add(Fraction(12*ppq,den))
            for unit in units:
                count=Fraction(end-start)/unit
                if count.denominator!=1:continue
                for i in range(int(count)):
                    a=start+i*unit;z=a+unit
                    ds=ticks[bisect_left(ticks,a):bisect_left(ticks,z)]
                    if 2<=len(ds)<7 and len(partial_witnesses)<3:
                        ev7=cell_grid_evidence(ds,a,z,7)
                        if ev7['nonintegral_step'] and ev7['informative_half_tick'] and not ev7['informative_exact']:
                            partial_witnesses.append({'path':str(path),'ppq':ppq,'layer':layer,'span':[str(a),str(z)],'evidence':ev7})
                    if 5<=len(ds)<=15 and len(mixed_witnesses)<3:
                        row=next(rational_cell_profile([{'onset_tick':t,'note_id':str(t)} for t in ds],[a,z],(2,)))
                        for e in row['nested_cell_candidates']:
                            if len({tuple(ch['complete_child_divisions']) for ch in e['children']})>1:
                                mixed_witnesses.append({'path':str(path),'ppq':ppq,'layer':layer,'span':[str(a),str(z)],'dates':ds,'nested':e})
                                break
                    if len(ds) not in (3,5,7):continue
                    d=len(ds)
                    stats[f"candidate_{d}"]+=1
                    ev=cell_grid_evidence(ds,a,z,d)
                    if not ev["complete_half_tick"]:continue
                    typ="exact" if ev["complete_exact"] else "rounded"
                    stats[f"{typ}_{d}"]+=1
                    if (d==7 or typ=="rounded") and sum(w["division"]==d and w["type"]==typ for w in witnesses)<3:
                        witnesses.append({"path":str(path),"ppq":ppq,"layer":layer,"division":d,"type":typ,
                                          "span":[str(a),str(z)],"evidence":ev})
emit({"scan":dict(stats),"witnesses":witnesses,"partial_sevenths":partial_witnesses,"mixed_nested":mixed_witnesses})
