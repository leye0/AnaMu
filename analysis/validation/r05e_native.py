"""Native musical walkthrough for R05.e (not a test suite)."""
import json
from pathlib import Path
from anamu_analysis.midi_io import read_midi
from anamu_analysis.detectors import rhythmic_context

paths = [
    "docs/courses/berklee-online/OCOMP-250/retard-appoggiature.mid",
    "docs/courses/berklee/CM-221/exemple.mid",
]
for path in paths:
    features=read_midi(Path(path), "gm1")
    observations=rhythmic_context(features)
    print(json.dumps({"path":path,"attacks":len(features["notes"]),
                      "warnings":features["warnings"],"observation_count":len(observations),
                      "ornaments":[{"candidate":o["observed"]["candidate"],
                                    "accent_evidence":o["observed"]["accent_evidence"]}
                                   for o in observations if o["kind"]=="ornament_metric_context"]},
                     ensure_ascii=False,allow_nan=False),flush=True)
