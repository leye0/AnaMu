"""Native musical walkthrough of R20 on unchanged pedagogical and human MIDI."""
from pathlib import Path
from collections import Counter
import json
from anamu_analysis.midi_io import read_midi
from anamu_analysis.detectors import motif_development_context, pulse_context
from anamu_analysis.performance_timing import performance_timing_observations
root=Path("docs/courses")
paths=[
 root/"berklee-online/OCOMP-485/exemple.mid",
 root/"berklee-online/OCMUS-105/contre-rythme-3-2-trois-phases.mid",
 root/"berklee-online/OCMUS-105/quatre-quarts-contre-cycle-trois-temps.mid",
 root/"berklee-online/OPERC-160/shuffle-droit-inegal-demi-temps.mid",
 root/"berklee-online/OPERC-160/gmd-groove2-drummer7.mid",
 root/"berklee/CM-221/exemple.mid",
 root/"mcgill/MUCO-242/exemple.mid",
 root/"berklee/COND-217/rubato-tempo-voix.mid",
]
for path in paths:
    f=read_midi(path,"unknown" if "gmd-" in str(path) else "gm1")
    rows=[o["observed"] for o in motif_development_context(f) if o["kind"] in
          ("rhythmic_ostinato_run","relative_rhythmic_process","rhythmic_period_transition",
           "rhythmic_cycle_phase_motion","cyclic_motif_process")]
    counts=Counter(q.get("kind","cyclic_motif_process") for q in rows)
    selected=[]
    for q in rows:
        kind=q.get("kind","cyclic_motif_process")
        out={"kind":kind,"span":q["span_ticks"],"source":q.get("source_layers",q.get("source_layer"))}
        if kind=="relative_rhythmic_process":
            out.update(process=q["process"],coincidence_counts=[len(j["coincidences"]) for j in q["joint_cycles"]],
                       signed_steps=q["shortest_signed_phase_steps_ticks"], compatible=q["all_cycles_rotation_compatible"],
                       geometry_returned=q["initial_joint_geometry_returned"])
        elif kind=="rhythmic_period_transition":
            out.update(periods=q["periods_ticks"],before=q["before_dates"],after=q["after_dates"],
                       crosses=[q["before_crosses_bar"],q["after_crosses_bar"]])
        elif kind=="rhythmic_ostinato_run":
            out.update(cycle_count=q["cycle_count"],profile=q["attack_profile"],period=q["period_ticks"])
        elif kind=="rhythmic_cycle_phase_motion":
            out.update(trajectories=q["phase_trajectories"][:3],excluded=q["excluded_cycle_indices"])
        else:
            out.update(states=q["states"],returned=q["returned_to_initial_phase"])
        selected.append(out)
    cross=[o["observed"]["relation"] for o in pulse_context(f) if o["kind"]=="cross_boundary_pulse"]
    human=[]
    if "gmd-" in str(path):
        for row in performance_timing_observations(f):
            for key in row["raw_key_profiles"]:
                for phase in key["profile"]["phase_trajectories"]["phases"]:
                    for run in phase["runs"]:
                        if run["directional_segments"]:
                            human.append({"key":key["midi_key"],"phase":phase["phase_slot"],"shape":run["shape"],
                                          "segments":run["directional_segments"],"residuals":run["residuals_ticks"]})
    print(json.dumps({"case":str(path),"attacks":len(f["notes"]),"counts":dict(counts),
        "selected":selected[:35],"cross_boundary":cross[:4],"human_phase_runs":len(human),
        "human_examples":human[:3]},ensure_ascii=False,allow_nan=False),flush=True)
