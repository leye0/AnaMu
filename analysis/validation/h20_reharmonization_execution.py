"""H20: native reharmonization execution on the five verified MIDI witnesses.

Read-only over the repository MIDI files. Each file is checked against its
git blob SHA before the native engine runs. The script fails (non-zero exit)
if a blob differs or if any structural invariant of the emitted
reharmonization relations is violated:

- slices cover each paired gate exactly (contiguous relative spans from 0
  to the shared gate duration, no gap/overlap);
- slice axes (collection, bass class / bass_pc, registered bass, presence)
  are coherent with the derived slice ``kind`` and with the relation-level
  ``slice_counts`` / ``slice_axis_counts`` and global counters;
- a ``revoicing`` field is present only on
  ``revoicing_same_collection_and_bass_class`` slices, i.e. only when the
  pitch-class collection and the bass class are constant and the registered
  backgrounds differ beyond a pure bass octave displacement;
- ``entire_segment`` relations cover exactly both
  ``split_at_extended_silences`` segment bounds, ``partial_window``
  relations are strict sub-windows, and no (source ids, response ids)
  pairing is emitted twice;
- paired-note role readings are never elected: source/response reading
  lists are deduplicated strict duplicates only, ``pair_reading_state`` is
  recomputed from the two complete lists, and every paired note is covered
  by exactly one ``paired_note_*`` counter.

Historical exact counts are asserted for the five witnesses (MTE-2316:
24 paired notes / 5 pairs; OLART-233: 7 / 1; HR-211: 29 / 4; HR-112 and
HR-213: zero pairs under the four-attack seed). A transposed probe built
in memory from the verified MTE-2316 line (declared constructed, never a
corpus witness) must additionally yield a constant-offset transposed pair
and an ``entire_segment`` pair in the same run.
"""
import copy
import hashlib
import json
from collections import Counter
from pathlib import Path

from anamu_analysis.midi_io import read_midi
from anamu_analysis.detectors import monophonic_source_lines
from anamu_analysis.melodic_harmony import melodic_harmony
from anamu_analysis.reharmonization import reharmonization
from anamu_analysis.melodic_relations import split_at_extended_silences

REPO = Path(__file__).resolve().parents[2]

# (relative path, git blob SHA-1, historical attacks, historical pairs,
#  historical paired notes, historical slice counts summary)
CASES = [
    ("docs/courses/udem/MTE-2316/exemple.mid",
     "af04e2bafd3dd32f1d5ee0db6fa6b796bf95468b", 36, 5, 24),
    ("docs/courses/berklee-online/OLART-233/meme-motif-nouvelle-basse.mid",
     "68e942a5e40648e312643fb87a32c3deeb45840e", 42, 1, 7),
    ("docs/courses/berklee/HR-211/une-note-change-iv-majeur-mineur.mid",
     "7405cb89eddbeda05c0d6949ac268de12a81110c", 64, 4, 29),
    ("docs/courses/berklee/HR-112/exemple.mid",
     "d4f4ce1055ef66ef67c9257e08d7284de273464b", 35, 0, 0),
    ("docs/courses/berklee/HR-213/exemple.mid",
     "3d8f53e6a5205a34146cbeb06063894123bdc506", 30, 0, 0),
]

AXIS_NAMES = ("pitch_class_collection_changed", "bass_class_changed",
              "registered_bass_changed", "background_presence_changed")
SLICE_KINDS = {"background_presence_change", "both_silent",
               "pitch_class_or_bass_class_change",
               "revoicing_same_collection_and_bass_class",
               "registered_background_change_only", "same_registered_background"}
READING_STATES = {"identical_hypotheses", "overlapping_hypotheses",
                  "disjoint_hypotheses", "readings_only_on_source",
                  "readings_only_on_response", "absent_on_both_sides"}


def blob_sha(raw):
    return hashlib.sha1(b"blob " + str(len(raw)).encode() + b"\0" + raw).hexdigest()


def reading_key(r):
    return (r["root_pc"], r["quality"], r["relative_pc"], r["role"],
            tuple(r["compatible_scales_at_note"]))


def expected_state(source, response):
    if not source and not response:
        return "absent_on_both_sides"
    if not source:
        return "readings_only_on_response"
    if not response:
        return "readings_only_on_source"
    sk = {reading_key(r) for r in source}
    rk = {reading_key(r) for r in response}
    if sk == rk:
        return "identical_hypotheses"
    if sk & rk:
        return "overlapping_hypotheses"
    return "disjoint_hypotheses"


def check_slice(s):
    """Return list of invariant violations for one background slice."""
    bad = []
    src, resp = s["source"], s["response"]
    both = bool(src["keys"] and resp["keys"])
    presence = bool(src["keys"]) != bool(resp["keys"])
    coll = both and src["pitch_classes"] != resp["pitch_classes"]
    bass_class = both and src["bass_pc"] != resp["bass_pc"]
    reg_bass = both and src["bass_key"] != resp["bass_key"]
    if s["pitch_class_collection_changed"] != coll:
        bad.append("collection_axis")
    if s["bass_class_changed"] != bass_class:
        bad.append("bass_class_axis")
    if s["registered_bass_changed"] != reg_bass:
        bad.append("registered_bass_axis")
    if s["background_presence_changed"] != presence:
        bad.append("presence_axis")
    # pitch_classes / bass_pc recomputed from keys
    for side in (src, resp):
        if side["pitch_classes"] != sorted({k % 12 for k in side["keys"]}):
            bad.append("pitch_classes_recompute")
        if side["keys"]:
            if side["bass_key"] != min(side["keys"]) or side["bass_pc"] != min(side["keys"]) % 12:
                bad.append("bass_recompute")
        elif side["bass_key"] is not None or side["bass_pc"] is not None:
            bad.append("bass_absent")
    kind = s["kind"]
    if kind not in SLICE_KINDS:
        bad.append("unknown_kind")
    elif presence:
        if kind != "background_presence_change":
            bad.append("kind_presence")
    elif not both:
        if kind != "both_silent":
            bad.append("kind_both_silent")
    elif coll or bass_class:
        if kind != "pitch_class_or_bass_class_change":
            bad.append("kind_collection_or_bass_class")
    elif src["keys"] != resp["keys"]:
        if kind not in ("revoicing_same_collection_and_bass_class",
                        "registered_background_change_only"):
            bad.append("kind_registered_change")
    else:
        if kind != "same_registered_background":
            bad.append("kind_same_background")
    # revoicing discipline: field only on the dedicated kind, and only
    # under constant collection + bass class with differing registered keys
    if kind == "revoicing_same_collection_and_bass_class":
        if "revoicing" not in s:
            bad.append("revoicing_field_missing")
        elif (coll or bass_class or src["keys"] == resp["keys"]
              or src["pitch_classes"] != resp["pitch_classes"]
              or src["bass_pc"] != resp["bass_pc"]):
            bad.append("revoicing_scope")
        else:
            rev = s["revoicing"]
            sc = sorted(Counter(k % 12 for k in src["keys"]).items())
            rc = sorted(Counter(k % 12 for k in resp["keys"]).items())
            if [list(x) for x in sc] != [list(x) for x in rev["source_pitch_class_multiplicity"]] \
                    or [list(x) for x in rc] != [list(x) for x in rev["response_pitch_class_multiplicity"]]:
                bad.append("revoicing_multiplicity")
            if rev["registered_bass_delta_semitones"] != resp["bass_key"] - src["bass_key"]:
                bad.append("revoicing_bass_delta")
    elif "revoicing" in s:
        bad.append("revoicing_field_on_wrong_kind")
    return bad


def check_relation(rel, lines):
    bad = Counter()
    kind_counts = Counter()
    axis_counts = Counter()
    total_slices = 0
    # segment bounds recomputed from the source line partition
    seq = lines.get(rel["line"], [])
    segments = split_at_extended_silences(seq)
    si, ri = rel["source_segment_index"], rel["response_segment_index"]
    if not (0 <= si < len(segments) and 0 <= ri < len(segments)):
        bad["segment_index_out_of_range"] += 1
        return bad, kind_counts, axis_counts
    sseg, rseg = segments[si], segments[ri]
    if rel["source_segment_span_ticks"] != [sseg[0]["onset_tick"], sseg[-1]["release_tick"]]:
        bad["source_segment_span"] += 1
    if rel["response_segment_span_ticks"] != [rseg[0]["onset_tick"], rseg[-1]["release_tick"]]:
        bad["response_segment_span"] += 1
    if rel["source_segment_attack_count"] != len(sseg) or rel["response_segment_attack_count"] != len(rseg):
        bad["segment_attack_count"] += 1
    if rel["coverage"] == "entire_segment":
        if not rel["entire_segment"]:
            bad["entire_segment_flag"] += 1
        if rel["source_span_ticks"] != rel["source_segment_span_ticks"] \
                or rel["response_span_ticks"] != rel["response_segment_span_ticks"]:
            bad["entire_segment_bounds"] += 1
        if len(rel["notes"]) != len(sseg) or len(rel["notes"]) != len(rseg):
            bad["entire_segment_note_count"] += 1
    elif rel["coverage"] == "partial_window":
        if rel["entire_segment"]:
            bad["partial_window_flag"] += 1
        contained = (sseg[0]["onset_tick"] <= rel["source_span_ticks"][0]
                     and rel["source_span_ticks"][1] <= sseg[-1]["release_tick"]
                     and rseg[0]["onset_tick"] <= rel["response_span_ticks"][0]
                     and rel["response_span_ticks"][1] <= rseg[-1]["release_tick"])
        strict = (rel["source_span_ticks"] != rel["source_segment_span_ticks"]
                  or rel["response_span_ticks"] != rel["response_segment_span_ticks"])
        if not contained or not strict:
            bad["partial_window_bounds"] += 1
    else:
        bad["unknown_coverage"] += 1
    # exact-line relation gates for every emitted pair
    er = rel["exact_line_relation"]
    if er["time_scale"] != [1, 1] or not er["all_key_durations_scale"] \
            or er["pitch_affine_sign"] != 1:
        bad["exact_line_gates"] += 1
    offset = er["pitch_affine_offset"]
    for n in rel["notes"]:
        if n["response_key"] - n["source_key"] != offset:
            bad["constant_pitch_offset"] += 1
        if n["response_tick"] - n["source_tick"] != rel["delay_ticks"]:
            bad["constant_delay"] += 1
        # slices cover the whole shared gate contiguously
        spans = [s["relative_gate_span"] for s in n["background_slices"]]
        if not spans or spans[0][0] != 0 or spans[-1][1] != n["duration_ticks"]:
            bad["gate_coverage_bounds"] += 1
        for a, b in zip(spans, spans[1:]):
            if a[1] != b[0] or b[1] <= b[0]:
                bad["gate_coverage_contiguity"] += 1
        for s in n["background_slices"]:
            for v in check_slice(s):
                bad["slice:" + v] += 1
            kind_counts[s["kind"]] += 1
            total_slices += 1
            for name in AXIS_NAMES:
                if s[name]:
                    axis_counts[name] += 1
        # role readings: deduplicated, never elected, state recomputed
        for side in ("source_stable_chord_roles", "response_stable_chord_roles"):
            keys = [reading_key(r) for r in n[side]]
            if len(keys) != len(set(keys)):
                bad["role_readings_not_deduplicated"] += 1
        if n["pair_reading_state"] not in READING_STATES:
            bad["pair_reading_state_unknown"] += 1
        elif n["pair_reading_state"] != expected_state(
                n["source_stable_chord_roles"], n["response_stable_chord_roles"]):
            bad["pair_reading_state_mismatch"] += 1
    if dict(kind_counts) != rel["slice_counts"]:
        bad["slice_counts_mismatch"] += 1
    if {k: axis_counts.get(k, 0) for k in AXIS_NAMES} != {k: rel["slice_axis_counts"].get(k, 0) for k in AXIS_NAMES}:
        bad["slice_axis_counts_mismatch"] += 1
    # relation kind derived from slice kinds (historical rule)
    derived = ("changed_pitch_class_or_bass_context" if kind_counts["pitch_class_or_bass_class_change"]
               else "changed_background_presence" if kind_counts["background_presence_change"]
               else "registered_change_only" if (kind_counts["registered_background_change_only"]
                                                  or kind_counts["revoicing_same_collection_and_bass_class"])
               else "same_registered_background" if kind_counts["same_registered_background"]
               else "no_background")
    if rel["kind"] != derived:
        bad["relation_kind_mismatch"] += 1
    return bad, kind_counts, axis_counts


def run_case(rel_path, expected_sha):
    raw = (REPO / rel_path).read_bytes()
    actual_sha = blob_sha(raw)
    assert actual_sha == expected_sha, f"blob mismatch {rel_path}: {actual_sha} != {expected_sha}"
    features = read_midi(REPO / rel_path, "gm1")
    lines, excluded = monophonic_source_lines(features)
    melodic = melodic_harmony(features, lines)
    reh = reharmonization(features, lines, melodic)
    assert reh["status"] == "observed", (rel_path, reh["status"])
    counts = reh["counts"]
    violations = Counter()
    seen_pairs = set()
    total_slices = 0
    for rel in reh["relations"]:
        key = (tuple(n["source_note_id"] for n in rel["notes"]),
               tuple(n["response_note_id"] for n in rel["notes"]))
        if key in seen_pairs:
            violations["duplicate_pairing"] += 1
        seen_pairs.add(key)
        bad, kc, ac = check_relation(rel, lines)
        violations.update(bad)
        total_slices += sum(kc.values())
    # global counters recomputed from emitted relations
    paired = sum(len(r["notes"]) for r in reh["relations"])
    if counts.get("pairs", 0) != len(reh["relations"]):
        violations["global_pairs"] += 1
    if counts.get("paired_notes", 0) != paired:
        violations["global_paired_notes"] += 1
    state_counts = Counter(n["pair_reading_state"] for r in reh["relations"] for n in r["notes"])
    for state in READING_STATES:
        if counts.get("paired_note_" + state, 0) != state_counts.get(state, 0):
            violations["global_paired_note_" + state] += 1
    if sum(state_counts.values()) != paired:
        violations["paired_note_counter_coverage"] += 1
    both_sides = sum(1 for r in reh["relations"] for n in r["notes"]
                     if n["pair_reading_state"] in ("identical_hypotheses", "overlapping_hypotheses",
                                                    "disjoint_hypotheses"))
    if counts.get("paired_notes_with_stable_roles_on_both_sides", 0) != both_sides:
        violations["global_both_sides"] += 1
    for kind in SLICE_KINDS:
        emitted = sum(r["slice_counts"].get(kind, 0) for r in reh["relations"])
        if counts.get(kind, 0) != emitted:
            violations["global_slice_kind_" + kind] += 1
    for name in AXIS_NAMES:
        emitted = sum(r["slice_axis_counts"].get(name, 0) for r in reh["relations"])
        if counts.get(name, 0) != emitted:
            violations["global_axis_" + name] += 1
    coverage_counts = Counter(r["coverage"] for r in reh["relations"])
    for cov in ("partial_window", "entire_segment"):
        if counts.get(cov + "_pairs", 0) != coverage_counts.get(cov, 0):
            violations["global_coverage_" + cov] += 1
    kind_pair_counts = Counter(r["kind"] for r in reh["relations"])
    for k in ("changed_pitch_class_or_bass_context", "changed_background_presence",
              "registered_change_only", "same_registered_background", "no_background"):
        if counts.get(k + "_pairs", 0) != kind_pair_counts.get(k, 0):
            violations["global_relation_kind_" + k] += 1
    assert not violations, (rel_path, dict(violations))
    attacks = len([n for n in features["notes"]
                   if n["channel"] != 9 and n["release_tick"] is not None
                   and n["release_tick"] > n["onset_tick"]])
    return {
        "file": rel_path,
        "blob_sha1": actual_sha,
        "attacks": attacks,
        "status": reh["status"],
        "pairs": len(reh["relations"]),
        "paired_notes": paired,
        "slices": total_slices,
        "counts": counts,
        "coverages": dict(coverage_counts),
        "pair_reading_states": {k: state_counts.get(k, 0) for k in sorted(READING_STATES)},
        "violations": dict(violations),
        "excluded_source_lines": excluded,
    }


def transposed_probe(base_features, base_lines):
    """In-memory transposed copy of the verified MTE-2316 whole segment.

    Declared constructed (never a corpus witness): the first extended-
    silence segment of track:0:channel:1 is copied with a constant +5
    semitone offset after a long rest, so the run must emit both a
    transposed partial window and an entire_segment pair at offset 5.
    """
    line = "track:0:channel:1"
    segment = split_at_extended_silences(base_lines[line])[0]
    shift = segment[-1]["release_tick"] + 20000 - segment[0]["onset_tick"]
    extra = []
    for k, n in enumerate(segment):
        m = copy.deepcopy(n)
        m["id"] = f"sonde:event:{k}"
        m["midi_key"] = n["midi_key"] + 5
        m["onset_tick"] = n["onset_tick"] + shift
        m["release_tick"] = n["release_tick"] + shift
        extra.append(m)
    probe_features = dict(base_features)
    probe_features["notes"] = list(base_features["notes"]) + extra
    probe_lines, _ = monophonic_source_lines(probe_features)
    probe_melodic = melodic_harmony(probe_features, probe_lines)
    reh = reharmonization(probe_features, probe_lines, probe_melodic)
    assert reh["status"] == "observed", reh["status"]
    transposed = [r for r in reh["relations"]
                  if r["exact_line_relation"]["pitch_affine_offset"] == 5]
    entire = [r for r in reh["relations"]
              if r["coverage"] == "entire_segment"
              and r["exact_line_relation"]["pitch_affine_offset"] == 5]
    assert transposed, "transposed probe (offset +5) produced no pair"
    assert entire, "transposed probe produced no entire_segment pair"
    violations = Counter()
    for rel in reh["relations"]:
        bad, _, _ = check_relation(rel, probe_lines)
        violations.update(bad)
    assert not violations, dict(violations)
    return {
        "probe": "constructed_in_memory_from_MTE-2316_segment_offset_+5_semis",
        "declared_constructed_not_corpus": True,
        "transposed_pairs_offset5": len(transposed),
        "entire_segment_pairs_offset5": len(entire),
        "entire_segment_notes": len(entire[0]["notes"]),
        "counts": reh["counts"],
        "violations": dict(violations),
    }


results = []
for rel_path, sha, exp_attacks, exp_pairs, exp_paired in CASES:
    row = run_case(rel_path, sha)
    assert row["attacks"] == exp_attacks, (rel_path, row["attacks"], exp_attacks)
    assert row["pairs"] == exp_pairs, (rel_path, row["pairs"], exp_pairs)
    assert row["paired_notes"] == exp_paired, (rel_path, row["paired_notes"], exp_paired)
    results.append(row)
    print(json.dumps(row, ensure_ascii=False), flush=True)

mte_features = read_midi(REPO / CASES[0][0], "gm1")
mte_lines, _ = monophonic_source_lines(mte_features)
probe = transposed_probe(mte_features, mte_lines)
print(json.dumps(probe, ensure_ascii=False), flush=True)
print(json.dumps({"h20_reharmonization": results,
                  "transposed_probe": probe}, ensure_ascii=False))
