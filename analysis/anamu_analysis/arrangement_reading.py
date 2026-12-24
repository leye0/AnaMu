"""Cross-layer, localized evidence for describing an arrangement.

Reuse the literal reader, metric grid and monophonic-line contract. No lead
voice is selected by register, instrument name, channel order or note count.
"""
from bisect import bisect_left, bisect_right
from collections import Counter, defaultdict

from .melodic_relations import interval_signature
from .percussion_relations import measure_grid
from .sonority_readings import PC_NAMES


def pitch_name(key):
    return PC_NAMES[key % 12] + str(key // 12 - 1)


def _lyric_phrases(features, clock):
    """Reconstruit les phrases des événements lyrics embarqués horodatés.

    Convention SMF (bornée, déclarée) : les événements se concatènent ;
    une phrase se termine sur une fin de ponctuation (. ! ?) ou au
    changement de ligne explicite (retour chariot / saut de ligne dans
    le texte de l'événement), qui est la frontière éditoriale du
    fichier. Aucun alignement inventé : le tick vient du fichier.
    """
    events = [e for e in features.get("text_events") or []
              if e.get("type") == "lyrics" and e.get("text") is not None]
    events.sort(key=lambda e: (e["tick"], e["track"]))
    phrases, current, start = [], "", None

    def flush(end_tick, source_track):
        nonlocal current, start
        text = " ".join(current.split())
        if text:
            phrases.append({"texte": text, "tick_debut": start,
                            "tick_fin": end_tick,
                            "secondes_debut": _seconds(clock, start),
                            "source_track": source_track})
        current, start = "", None

    for event in events:
        if start is None:
            start = event["tick"]
        text = event["text"]
        parts = text.replace("\r\n", "\n").replace("\r", "\n").split("\n")
        for index, part in enumerate(parts):
            current += part
            if index < len(parts) - 1:
                flush(event["tick"], event["track"])
                start = event["tick"]
            elif part.rstrip().endswith((".", "!", "?")):
                flush(event["tick"], event["track"])
    if current.strip() and events:
        flush(events[-1]["tick"], events[-1]["track"])
    return phrases


def _seconds(clock, tick):
    return round(float(clock.at(tick) / 1_000_000), 6) if clock else None


def _range(notes):
    keys = [note["midi_key"] for note in notes]
    return [min(keys), max(keys)] if keys else None


def _melodic_profile(notes, clock):
    """Describe a supplied monophonic line, without assigning a formal role."""
    signature = interval_signature(notes) if len(notes) > 1 else None
    intervals = (signature[0] if signature is not None else
                 tuple(b["midi_key"] - a["midi_key"] for a, b in zip(notes, notes[1:])))
    counts = Counter(intervals)
    low, high = _range(notes)
    return {"note_count": len(notes), "pitch_range": [low, high],
        "ambitus_semitones": high - low,
        "interval_histogram": [{"semitones": delta, "count": count} for delta, count in sorted(counts.items())],
        "repeated_note_intervals": counts[0],
        "step_intervals_1_2_semitones": sum(counts[delta] for delta in (-2, -1, 1, 2)),
        "larger_intervals": sum(count for delta, count in counts.items() if abs(delta) > 2),
        "interval_count": len(intervals),
        "highest_occurrences": [{"note_id": note["id"], "tick": note["onset_tick"],
            "seconds": _seconds(clock, note["onset_tick"])} for note in notes if note["midi_key"] == high],
        "source_note_ids": [note["id"] for note in notes],
        "basis": "successive_keys_of_an_eligible_monophonic_source_line",
        "limits": ["chromatic steps are not diatonic interval spellings",
                   "range and recurrence alone do not identify a singing voice or a hook"]}


def _motif_examples(features, observations, clock, maximum=8):
    notes = {note["id"]: note for note in features["notes"]}
    candidates = []
    for index, observation in enumerate(observations):
        if observation["kind"] != "autonomous_motif_families":
            continue
        for report in observation.get("candidate_interpretations", []):
            for family in report.get("families", []):
                candidates.append((index, report, family))
    candidates.sort(key=lambda row: (-row[2]["closed_within_search_bounds"],
        -row[2]["attack_count"], -row[2]["independent_occurrence_count"], row[2]["family_index"]))
    counts, selected, reference_spans = Counter(), [], defaultdict(list)
    for index, report, family in candidates:
        reference = family["occurrences"][family["reference_member_index"]]
        line = reference["line"]
        span = reference["span_ticks"]
        if counts[line] >= 2 or any(a < span[1] and span[0] < b for a, b in reference_spans[line]):
            continue
        reference_spans[line].append(span)
        occurrences = []
        for occurrence in family["occurrences"][:12]:
            occurrences.append({"source_line": occurrence["line"],
                "span_ticks": occurrence["span_ticks"],
                "span_seconds": [_seconds(clock, t) for t in occurrence["span_ticks"]] if clock else None,
                "note_ids": occurrence["note_ids"], "pitch_sign": occurrence["pitch_sign"],
                "chromatic_offset": occurrence["chromatic_offset"],
                "chromatic_residuals": occurrence["chromatic_residuals"],
                "time_scale": occurrence["time_scale"]})
        selected.append({"observation_index": index, "family_index": family["family_index"],
            "source_search_status": report["status"], "source_search_reason": report.get("reason"),
            "source_line": line, "attack_count": family["attack_count"],
            "reference_keys": [notes[uid]["midi_key"] for uid in reference["note_ids"]],
            "occurrences": occurrences, "total_occurrences": len(family["occurrences"]),
            "independent_occurrence_count": family["independent_occurrence_count"],
            "limits": observation.get("not_established", [])})
        counts[line] += 1
        if len(selected) >= maximum:
            break
    return {"examples": selected, "max_examples": maximum, "max_per_reference_line": 2,
        "eligible_families": len(candidates), "selection_is_exhaustive": len(selected) == len(candidates)}


def arrangement_reading(features, observations, clock):
    from .detectors import monophonic_source_lines

    gm = features["profile_declared"] == "gm1"
    layers = defaultdict(list)
    for note in features["notes"]:
        layers[(note["track"], note["channel"])].append(note)
    for notes in layers.values():
        notes.sort(key=lambda note: (note["onset_tick"], note["id"]))
    starts = {key: [note["onset_tick"] for note in notes] for key, notes in layers.items()}
    # A sweep projects held activity onto the already-declared measure grid.
    grid = measure_grid(features)
    grid_starts = [row["span_ticks"][0] for row in grid]
    grid_ends = [row["span_ticks"][1] for row in grid]
    activity = [set() for _ in grid]
    uncertain = [set() for _ in grid]
    for key, notes in layers.items():
        for note in notes:
            release = note["release_tick"]
            onset = note["onset_tick"]
            if release is None:
                for i in range(bisect_right(grid_ends, onset), len(grid)):
                    uncertain[i].add(key)
                continue
            if release <= onset:
                continue
            for i in range(bisect_right(grid_ends, onset), bisect_left(grid_starts, release)):
                activity[i].add(key)
    passages = []
    for index, measure in enumerate(grid):
        a, b = measure["span_ticks"]
        key = (tuple(sorted(activity[index])), tuple(sorted(uncertain[index])), tuple(measure["signature"]))
        if passages and passages[-1]["_key"] == key and passages[-1]["span_ticks"][1] == a:
            passages[-1]["span_ticks"][1] = b
            passages[-1]["measure_indices"].append(index)
        else:
            passages.append({"_key": key, "span_ticks": [a, b], "measure_indices": [index],
                "active_layers": [list(layer) for layer in key[0]],
                "unknown_gate_layers": [list(layer) for layer in key[1]],
                "signature": measure["signature"]})
    prior_states = {}
    for index, passage in enumerate(passages):
        state = passage.pop("_key")
        passage["previous_same_activity_passage"] = prior_states.get(state)
        prior_states[state] = index
        a, b = passage["span_ticks"]
        passage["span_seconds"] = [_seconds(clock, a), _seconds(clock, b)] if clock else None
        summaries = []
        for key in sorted(layers):
            dates = starts[key]
            ns = layers[key][bisect_left(dates, a):bisect_left(dates, b)]
            if not ns:
                continue
            summaries.append({"track": key[0], "channel_zero_based": key[1],
                "note_attacks": len(ns), "distinct_onset_count": len({n["onset_tick"] for n in ns}),
                "attacked_pitch_range": _range(ns) if gm and key[1] != 9 else None,
                "velocity_range": [min(n["velocity"] for n in ns), max(n["velocity"] for n in ns)],
                "source_note_ids": [n["id"] for n in ns]})
        passage["layer_attacks"] = summaries
        count = sum(row["note_attacks"] for row in summaries)
        passage["note_attacks"] = count
        passage["attacks_per_written_quarter"] = count * features["ticks_per_quarter"] / (b - a)
        if index:
            previous = {tuple(layer) for layer in passages[index - 1]["active_layers"]}
            current = {tuple(layer) for layer in passage["active_layers"]}
            passage["entered_layers"] = [list(layer) for layer in sorted(current - previous)]
            passage["exited_layers"] = [list(layer) for layer in sorted(previous - current)]
        else:
            passage["entered_layers"] = passage["active_layers"]
            passage["exited_layers"] = []
    inventory = []
    for key, ns in sorted(layers.items()):
        inventory.append({"track": key[0], "channel_zero_based": key[1],
            "note_attacks": len(ns), "distinct_onset_count": len({n["onset_tick"] for n in ns}),
            "pitch_range": _range(ns) if gm and key[1] != 9 else None,
            "programs_seen_zero_based": sorted({n["program_seen_in_source_track_zero_based"]
                for n in ns if n["program_seen_in_source_track_zero_based"] is not None}),
            "source_note_ids": [n["id"] for n in ns]})
    lines, excluded = monophonic_source_lines(features) if gm else ({}, [])
    melodic = [{"source_line": line, **_melodic_profile(ns, clock)} for line, ns in lines.items() if ns]
    rhythmic = [{"observation_index": index, "kind": observation["kind"],
        "span_ticks": observation["span_ticks"],
        "span_seconds": [_seconds(clock, t) for t in observation["span_ticks"]] if clock else None,
        "observed": observation["observed"]}
        for index, observation in enumerate(observations)
        if observation["kind"] in ("backbeat_placement_context", "pulse_level_backbeat_context")]
    pulse_levels = {}
    for evidence in rhythmic:
        if evidence['kind'] != 'pulse_level_backbeat_context':
            continue
        observed = evidence['observed']
        ratio = tuple(observed['beat_to_written_quarter_ratio'])
        level = pulse_levels.setdefault(ratio, {'beat_to_written_quarter_ratio': list(ratio),
            'eligible_source_windows': 0, 'backbeat_source_windows': 0, 'bpm_values': set(), 'examples': []})
        level['eligible_source_windows'] += 1
        if any(row['pattern'] == 'backbeat_2_4' for row in observed['candidates']):
            level['backbeat_source_windows'] += 1
            level['bpm_values'].update(observed['candidate_beat_bpm'] or [])
            level['examples'].append({'observation_index': evidence['observation_index'],
                'span_ticks': evidence['span_ticks'], 'span_seconds': evidence['span_seconds'],
                'snare_source': observed['snare_source']})
    for level in pulse_levels.values():
        level['bpm_values'] = sorted(level['bpm_values'])
    return {"tempo_events": features["tempo_events"], "meter_events": features["time_signature_events"],
        "inventory": inventory, "texture_passages": passages,
        "passage_basis": "changes_of_key_down_source_activity_on_declared_measure_grid",
        "monophonic_lines": melodic, "excluded_melodic_source_lines": excluded,
        "largest_inventory_drop_passages": [i for i, passage in enumerate(passages)
            if passage["exited_layers"] and len(passage["exited_layers"]) == max(len(row["exited_layers"]) for row in passages)],
        "largest_inventory_gain_passages": [i for i, passage in enumerate(passages)
            if passage["entered_layers"] and len(passage["entered_layers"]) == max(len(row["entered_layers"]) for row in passages)],
        "motifs": _motif_examples(features, observations, clock),
        "rhythmic_evidence": rhythmic, "pulse_level_backbeats": list(pulse_levels.values()),
        "lyric_event_count": sum(event["type"] == "lyrics" for event in features["text_events"]),
        "lyric_phrases": _lyric_phrases(features, clock),
        "limits": ["activity passages are not certified verse/chorus boundaries",
            "tempo is the written quarter, not a selected perceptual beat",
            "encoded velocity and attack density are not loudness or perceived climax",
            "declared programs and monophonic addresses do not establish instrument or vocal roles",
            "lyric-event absence does not establish absence of singing in an audio recording"]}
