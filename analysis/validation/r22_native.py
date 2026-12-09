"""Native supra-measure analysis on unchanged pedagogical and repertoire MIDI."""
from pathlib import Path
from collections import Counter
import json
from anamu_analysis.midi_io import read_midi
from anamu_analysis.structural_rhythm import structural_rhythm_observations
root=Path("docs/courses")
paths=[root/"berklee-online/OCOMP-485/trois-mesures-ou-quatre.mid",
       root/"berklee-online/OCOMP-485/exemple.mid",
       root/"berklee-online/OMPRD-386/fills-meme-arrivee-trois-versions.mid",
       root/"berklee/COND-217/rubato-tempo-voix.mid",
       Path("corpus/opera/items/mutopia-1651-DavidEtJonathas-3/score.mid"),
       Path("corpus/opera/items/mutopia-2227-main/score.mid")]
# Prefer a local Beethoven Ninth witness if one is actually present.
beethoven=[p for p in sorted(Path("corpus").rglob("*.mid")) if
           ("beethoven" in str(p).lower() or "beeth" in str(p).lower()) and
           any(v in str(p).lower() for v in ("125","symphony9","symphony-9","scherzo"))]
print(json.dumps({"beethoven_candidates":[str(p) for p in beethoven[:10]]}),flush=True)
if beethoven: paths.append(beethoven[0])
for path in paths:
    f=read_midi(path,"gm1")
    rows=list(structural_rhythm_observations(f))
    counts=Counter(q["kind"] for q in rows)
    cats=Counter(); examples={}
    for q in rows:
        k=q["kind"]
        if k=="hypermetric_competing_groupings":
            cat=k+":"+str(sorted(q["periods_measures"])) if q["relation"]=="competing_periods" else "phase_displacement"
            brief={a:q[a] for a in ("span_ticks","periods_measures","phase_offsets_measures","phase_repeat_measures","observed_meetings","observed_overlap_indices")}
            brief["sources"]=[q["first"]["source_layer"],q["second"]["source_layer"]]
            brief["axes"]=[q["first"]["axis"],q["second"]["axis"]]
        elif k=="hypermetric_section_contrast":
            cat="section_period_change" if len(set(q["periods_measures"]))>1 else "section_phase_change"
            brief={a:q[a] for a in ("source_layer","span_ticks","periods_measures","section_relative_phases_measures","empty_attack_measure_indices")}
            brief["before_indices"]=q["before"]["measure_indices"]
            brief["after_indices"]=q["after"]["measure_indices"]
        elif k=="hypermetric_grouping_change":
            cat="sustained_change" if q["sustained_period_change"] else "irregular_gap"
            brief={a:q[a] for a in ("source_layer","span_ticks","measure_indices","successive_gaps_measures","runs")}
        elif k=="hypermetric_dynamic_recurrence":
            cat="strict_dynamic_support" if q["strictly_stronger_than_comparable"] else "dynamic_without_strict_strength"
            brief={a:q[a] for a in ("source_layer","span_ticks","profile","period_measures","measure_indices","other_boundary_vectors")}
        else: continue
        cats[cat]+=1
        if len(examples.setdefault(cat,[]))<2: examples[cat].append(brief)
    print(json.dumps({"case":str(path),"attacks":len(f["notes"]),"counts":dict(counts),"categories":dict(cats),"examples":examples},ensure_ascii=False,allow_nan=False),flush=True)
