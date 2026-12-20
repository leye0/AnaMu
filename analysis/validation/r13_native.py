"""Musical walkthrough on unchanged OCMUS-105 and percussion MIDI examples."""
from collections import Counter
import json
from pathlib import Path
from anamu_analysis.midi_io import read_midi
from anamu_analysis.detectors import pulse_context

root = Path("docs/courses/berklee-online")
paths = [
    root/"OCMUS-105/contre-rythme-3-contre-2-linearise.mid",
    root/"OCMUS-105/contre-rythme-3-2-trois-phases.mid",
    root/"OCMUS-105/quatre-quarts-contre-cycle-trois-temps.mid",
    root/"OMPRD-386/lineaire-versus-superpose.mid",
    root/"OPERC-160/shuffle-droit-inegal-demi-temps.mid",
]
for path in paths:
    features = read_midi(path, "gm1")
    rows = [x["observed"] for x in pulse_context(features)]
    counts = Counter(row["relation"]["relation"] for row in rows)
    selected = []
    for row in rows:
        rel = row["relation"]
        if rel["relation"] == "non_nested_pulse_candidate":
            detail = {k: rel[k] for k in ("count_ratio", "first_pulse", "second_pulse", "coincidences", "grid_evidence")}
        else:
            detail = rel
        selected.append({"span_ticks": row.get("current_span_ticks", row["span_ticks"]),
                         "sources": row.get("source_layers", row.get("source_layer")),
                         "relation": rel["relation"], "details": detail})
    print(json.dumps({"case": str(path), "attacks": len(features["notes"]),
                      "counts": dict(counts), "observations": selected}, ensure_ascii=False, allow_nan=False), flush=True)
