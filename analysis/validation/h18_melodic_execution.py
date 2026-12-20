"""H18: variable background during a target gate, sliced per stable frame."""
import json
from pathlib import Path

from anamu_analysis.midi_io import read_midi
from anamu_analysis.detectors import monophonic_source_lines
from anamu_analysis.melodic_harmony import melodic_harmony

REPO = Path(__file__).resolve().parents[2]
CASES = [
    "docs/courses/berklee/HR-112/exemple.mid",
    "docs/courses/berklee/HR-215/exemple.mid",
    "docs/courses/berklee/HR-114/exemple.mid",
    "docs/courses/mcgill/MUTH-251/diminue-ornement-ou-dominante.mid",
]
results = []
for rel in CASES:
    features = read_midi(REPO / rel, "gm1")
    lines, excluded = monophonic_source_lines(features)
    melodic = melodic_harmony(features, lines)
    notes = {n["id"]: n for n in features["notes"]}
    # span must be the note-gate x background-frame intersection
    bad_span = 0
    for row in melodic["relations"]:
        for uid in row["target_note_ids"]:
            n = notes[uid]
            lo = max(n["onset_tick"], row["background_span_ticks"][0])
            hi = min(n["release_tick"], row["background_span_ticks"][1])
            if row["span_ticks"] != [lo, hi]:
                bad_span += 1
    covered = {uid for r in melodic["relations"] for uid in r["target_note_ids"]}
    probe = [n for seq in lines.values() for n in seq]
    assert melodic["status"] == "observed", rel
    assert "background_changes_within_gate" not in melodic["counts"], rel
    assert melodic["counts"]["target_notes"] == len(probe), rel
    assert bad_span == 0, (rel, bad_span)
    results.append({
        "file": rel,
        "counts": melodic["counts"],
        "relations": len(melodic["relations"]),
        "bad_span": bad_span,
        "distinct_covered_target_notes": len(covered),
        "excluded_source_lines": excluded,
    })
    print(json.dumps(results[-1], ensure_ascii=False), flush=True)
print(json.dumps({"h18_melodic_slices": results}, ensure_ascii=False))
