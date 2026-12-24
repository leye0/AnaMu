"""Localized musical reading assembled from the engine's literal evidence.

No secondary MIDI parser or external model. Collections and source partitions
remain distinct from harmonic functions, sounding instruments and formal roles.
"""
from bisect import bisect_left, bisect_right
from collections import Counter, defaultdict

from .percussion_relations import measure_grid
from .knowledge import MODULE_ROOT, sha256
from .sonority_readings import PC_NAMES, named_readings, observed_core_readings
from .tempo_relations import TempoClock


SOURCES = [
    {"path": "docs/courses/berklee/HR-112.md",
     "heading": "Apprentissage 2 — Tierces et septièmes : notes guides"},
    {"path": "docs/courses/berklee-online/OCOMP-367.md",
     "heading": "Q1 — Une suite de sonorités n'implique pas une progression fonctionnelle"},
    {"path": "docs/courses/berklee/AR-111.md",
     "heading": "Q3 — Transition et fin : une fonction de section dépend de ce qui précède **et** suit"},
]


def clock_for(features):
    """Do not silently resolve simultaneous contradictory tempo declarations."""
    tempos = defaultdict(set)
    for event in features["tempo_events"]:
        tempos[event["tick"]].add(event["microseconds_per_quarter"])
    if any(len(values) > 1 for values in tempos.values()):
        return None, "conflicting_tempo_events"
    changes = [(tick, next(iter(values))) for tick, values in sorted(tempos.items())]
    return (TempoClock(features["ticks_per_quarter"], changes),
            "tempo_map_with_smf_default" if not tempos or min(tempos) > 0 else "declared_tempo_map")


def _seconds(clock, span):
    return [round(float(clock.at(t) / 1_000_000), 6) for t in span] if clock else None


def _collection_runs(rows, clock):
    runs = []
    for index, observation, source in rows:
        observed = observation["observed"]
        keys = source["midi_keys"] if source is not None else observed["midi_keys"]
        pcs = sorted({key % 12 for key in keys})
        span = observation["span_ticks"]
        readings = source["readings"] if source is not None else named_readings(keys)
        cores = source.get("core_candidates", []) if source is not None else observed.get("harmonic_core_candidates", [])
        bass = min(keys)
        if (runs and runs[-1]["span_ticks"][1] == span[0]
                and runs[-1]["pitch_classes"] == pcs
                and runs[-1]["lowest_key_pc"] == bass % 12):
            row = runs[-1]
            row["span_ticks"][1] = span[1]
            row["observation_indices"].append(index)
            row["source_note_ids"].update(source["active_note_ids"] if source is not None else observed["active_note_ids"])
            row["lowest_keys"] = sorted(set(row["lowest_keys"]) | {bass})
        else:
            runs.append({"span_ticks": list(span), "pitch_classes": pcs,
                         "lowest_key_pc": bass % 12, "lowest_keys": [bass],
                         "readings": readings, "core_candidates": cores, "observation_indices": [index],
                         "source_note_ids": set(source["active_note_ids"] if source is not None else observed["active_note_ids"]),
                         "status": "named_literal_collection" if readings else "unclassified_literal_collection"})
    for run in runs:
        run["source_note_ids"] = sorted(run["source_note_ids"])
        run["span_seconds"] = _seconds(clock, run["span_ticks"])
    return runs


def _collection_names(pcs):
    # An unregistered pitch-class collection has no observed lowest key.
    return [{k: value for k, value in row.items()
             if k != "lowest_key_interval_from_candidate_root"} for row in named_readings(pcs)]


def _measure_profiles(runs, grid, clock, observation_spans=None):
    starts = [run["span_ticks"][0] for run in runs]
    ends = [run["span_ticks"][1] for run in runs]
    profiles = []
    for i, measure in enumerate(grid):
        a, b = measure["span_ticks"]
        support = {}
        active_ticks = 0
        for run in runs[bisect_right(ends, a):bisect_left(starts, b)]:
            overlap = min(b, run["span_ticks"][1]) - max(a, run["span_ticks"][0])
            if overlap <= 0:
                continue
            active_ticks += overlap
            key = tuple(run["pitch_classes"])
            row = support.setdefault(key, {"pitch_classes": list(key),
                "readings": _collection_names(key), "support_ticks": 0, "observation_indices": set()})
            row["support_ticks"] += overlap
            row["observation_indices"].update(index for index in run["observation_indices"]
                if observation_spans is None or (observation_spans[index][0] < b and a < observation_spans[index][1]))
        collections = sorted(support.values(), key=lambda row: (-row["support_ticks"], row["pitch_classes"]))
        for row in collections:
            row["observation_indices"] = sorted(row["observation_indices"])
        core_support = {}
        for row in collections:
            for core in observed_core_readings(row["pitch_classes"]):
                key = core["candidate_root_pitch_class"], core["quality"]
                state = core_support.setdefault(key, {"candidate_root_pitch_class": key[0],
                    "quality": key[1], "label_fr": core["label_fr"],
                    "core_pitch_classes": core["core_pitch_classes"], "complete_core_support_ticks": 0,
                    "witness_observation_indices": set(), "other_pitch_classes": set()})
                state["complete_core_support_ticks"] += row["support_ticks"]
                state["witness_observation_indices"].update(row["observation_indices"])
                state["other_pitch_classes"].update(core["additional_pitch_classes"])
        for state in core_support.values():
            state["witness_observation_indices"] = sorted(state["witness_observation_indices"])
            state["other_pitch_classes"] = sorted(state["other_pitch_classes"])
            state["class_presence_ticks"] = [{"pitch_class": pc,
                "support_ticks": sum(row["support_ticks"] for row in collections if pc in row["pitch_classes"])}
                for pc in state["core_pitch_classes"]]
        top = [row for row in collections if row["support_ticks"] == collections[0]["support_ticks"]]
        profiles.append({"measure_index": i, **measure, "span_seconds": _seconds(clock, [a, b]),
            "active_ticks": active_ticks, "silence_ticks": b - a - active_ticks,
            "collections": collections, "observed_core_support": list(core_support.values()),
            "longest_supported_collections": [row["pitch_classes"] for row in top],
            "basis": "duration_of_literal_collections_not_union_of_successive_notes"})
    return profiles


def _returns(profiles, clock, max_measures=8, max_patterns=24):
    """Bounded navigation over literal measure profiles, never verse/chorus labels."""
    tokens = []
    for profile in profiles:
        top = profile["longest_supported_collections"]
        tokens.append(tuple(top[0]) if len(top) == 1 and named_readings(top[0])
                      and not profile["partial"] else None)
    candidates = []
    for length in range(2, min(max_measures, len(tokens)) + 1):
        occurrences = defaultdict(list)
        for start in range(len(tokens) - length + 1):
            pattern = tuple(tokens[start:start + length])
            if None in pattern or len(set(pattern)) < 2:
                continue
            if any(length % d == 0 and pattern == pattern[:d] * (length // d)
                   for d in range(1, length)):
                continue  # The primitive cycle already describes this return.
            if not occurrences[pattern] or start >= occurrences[pattern][-1] + length:
                occurrences[pattern].append(start)
        for pattern, starts in occurrences.items():
            if len(starts) < 2:
                continue
            spans = [[profiles[i]["span_ticks"][0], profiles[i + length - 1]["span_ticks"][1]]
                     for i in starts]
            candidates.append({"length_measures": length,
                "collections": [list(pcs) for pcs in pattern],
                "readings_by_position": [_collection_names(pcs) for pcs in pattern],
                "measure_start_indices": starts, "spans_ticks": spans,
                "spans_seconds": [_seconds(clock, span) for span in spans],
                "basis": "repeated_longest_supported_literal_collections_per_measure",
                "formal_role": "not_assigned"})
    candidates.sort(key=lambda row: (-len(row["spans_ticks"]) * row["length_measures"],
                                     row["length_measures"], row["measure_start_indices"][0]))
    return {"patterns": candidates[:max_patterns], "eligible_patterns": len(candidates),
            "omitted_patterns": max(0, len(candidates) - max_patterns),
            "max_measures": max_measures, "max_patterns": max_patterns,
            "limits": ["duration prominence is not a harmonic reduction or a section boundary",
                       "unclassified, tied or partial measures interrupt the search"]}


def _supported_harmony(observations, clock):
    """Expose supported windows from the existing reduction, never re-reduce."""
    reports = []
    for index, observation in enumerate(observations):
        if observation['kind'] != 'metric_harmonic_reduction':
            continue
        observed = observation['observed']
        if observed.get('coordinate_system') != 'midi_ticks':
            continue
        windows = observed['windows']
        selected = [windows[i] for i in observed['coarsest_supported_partition']]
        supported = []
        for window in selected:
            if window['support'] == 'unresolved':
                continue
            supported.append({'window_index': window['window_index'],
                'span_ticks': window['span_ticks'], 'span_seconds': _seconds(clock, window['span_ticks']),
                'support': window['support'], 'readings': named_readings(window['keys']),
                'pitch_classes': window['pitch_classes'], 'source_note_ids': window['active_note_ids'],
                'stable_registered_bass': window['stable_registered_bass'],
                'lowest_registered_keys': window['lowest_registered_keys'],
                'silence_ticks': window['silence_ticks'],
                'repeated_registered_attack_pattern': window['repeated_registered_attack_pattern']})
        reports.append({'observation_index': index, 'supported_windows': supported,
            'selected_window_count': len(selected),
            'unresolved_window_count': sum(window['support'] == 'unresolved' for window in selected),
            'limits': observation['not_established']})
    return reports


def musical_reading(features, observations, execution, knowledge=None, harmonic_overviews=()):
    """Assemble named evidence while retaining competing readings and source IDs."""
    clock, clock_status = clock_for(features)
    rows = [(i, observation, None) for i, observation in enumerate(observations)
            if observation["kind"] == "active_key_sonority"]
    sources = defaultdict(list)
    for i, observation, _ in rows:
        for source in observation["observed"].get("source_partition_readings", []):
            sources[(source["track"], source["channel_zero_based"])].append((i, observation, source))
    grid = measure_grid(features)
    partitions = []
    observation_spans = {index: observation["span_ticks"] for index, observation, _ in rows}
    for (track, channel), source_rows in sorted(sources.items()):
        runs = _collection_runs(source_rows, clock)
        profiles = _measure_profiles(runs, grid, clock, observation_spans)
        partitions.append({"track": track, "channel_zero_based": channel,
            "identity": "declared_source_partition_not_a_voice", "runs": runs,
            "measure_profiles": profiles, "returns": _returns(profiles, clock)})
    state = next((row for row in execution if row["id"] == "sonority_candidates"), None)
    from .arrangement_reading import arrangement_reading
    from .piece_context import piece_context
    from .groove_reading import groove_reading
    from .melodic_harmony_reading import melodic_harmony_reading
    arrangement = arrangement_reading(features, observations, clock)
    context = piece_context(features, clock)
    groove = groove_reading(features, context, arrangement, clock)
    melody_harmony = melodic_harmony_reading(features, partitions, clock)
    used_concepts = {"harmony.sonority", "harmony.lowest_pitch", "motif.autonomous_families",
                     "orchestration.active_texture_density", "form.independent_returns",
                     "form.harmonic_reduction_metric", "rhythm.subdivision_alternatives",
                     "rhythm.interlayer_timing"}
    bindings = [{"concept_id": concept["id"], "definition": concept["definition"],
                 "source_refs": concept["sources"], "limits": concept["limits"]}
                for concept in (knowledge or {}).get("concepts", []) if concept["id"] in used_concepts]
    source_refs = list(SOURCES)
    source_refs.extend(context['source_refs'])
    source_refs.extend(groove['source_refs'])
    source_refs.extend(melody_harmony['source_refs'])
    for binding in bindings:
        for source in binding["source_refs"]:
            if not any((row["path"], row["heading"]) == (source["path"], source["heading"]) for row in source_refs):
                source_refs.append(source)
    reading = {"schema_version": "anamu.musical-reading/1", "input_sha256": features["sha256"],
        "complete_piece_analysis": False, "verification_independante": False,
        "coordinate_system": "midi_ticks", "ticks_per_quarter": features["ticks_per_quarter"],
        "clock_status": clock_status, "span_ticks": [0, features["end_tick"]],
        "span_seconds": _seconds(clock, [0, features["end_tick"]]),
        "source_refs": source_refs, "knowledge_bindings": bindings, "sonority_execution": state,
        "common_sonority_implementation_sha256": {"anamu/sonority/" + name + ".py":
            sha256((MODULE_ROOT / "anamu" / "sonority" / (name + ".py")).read_bytes())
            for name in ("models", "qualities", "incomplete")},
        "common_percussion_map_sha256": sha256((MODULE_ROOT / "anamu" / "midi_programs.py").read_bytes()),
        "whole_ensemble": {"runs": _collection_runs(rows, clock)},
        "source_partitions": partitions, "arrangement": arrangement, "piece_context": context,
        "groove": groove,
        "melodic_harmonic_context": melody_harmony,
        "harmonic_reductions": _supported_harmony(observations, clock),
        "harmonic_arrivals": [dict(row, seconds=_seconds(clock, [row['tick'], row['tick']])[0] if clock else None)
            for overview in harmonic_overviews if overview['coordinate_system'] == 'midi_ticks'
            for row in overview['arrivals']],
        "limits": ["key-down collections, not acoustic sustain or perceived chords",
            "enharmonic names are display alternatives, not recovered score spelling",
            "lowest active key is not an identified bass voice; root alternatives are retained",
            "open fifths do not establish a major/minor third",
            "a complete core inside a larger collection is a candidate; other notes retain an unassigned function",
            "returns do not establish verse, chorus, bridge, tonic or cadence",
            "source-event IDs retain the reader's explicit FIFO convention"]}
    try:
        from .l1_backbeat import backbeat_trait_result
        reading['l1_trait_results'] = [backbeat_trait_result(
            features, observations, clock, clock_status)]
    except Exception as exc:  # projection is additive: the reading survives
        reading['l1_trait_results'] = [{
            'type_document': 'resultat_trait',
            'trait_id': 'rythme.backbeat_caisse_claire',
            'statut': 'indetermine', 'motif': 'autre_motif_nomme',
            'motif_detail': f'projection L1 indisponible: {type(exc).__name__}: {exc}',
            'chanson': {'identifiant': features.get('name') or 'sans_nom',
                        'midi_sha256': features['sha256']}}]
    def _structure_projection():
        wanted = {
            "formal_context": ("axes_formels_independants", 40),
            "exact_recurrence": ("recurrences_exactes", 40),
            "maximal_recurrence_context": ("recurrences_maximales", 40),
            "orchestral_texture_context": ("texture_orchestrale", 60),
            "percussion_context": ("disposition_percussion", 60),
        }
        out = {}
        for detector, (key, cap) in wanted.items():
            rows = []
            for obs in observations:
                if obs.get("detector") != detector:
                    continue
                rows.append({"kind": obs.get("kind"),
                             "span_ticks": obs.get("span_ticks"),
                             "span_secondes": _seconds(clock, obs["span_ticks"]) if obs.get("span_ticks") else None,
                             "concepts": obs.get("concept_ids") or [],
                             "claim_level": obs.get("claim_level")})
                if len(rows) >= cap:
                    break
            out[key] = {"bornes": cap, "trou": not rows,
                        "observations": rows}
        return out

    try:
        from .functional_inference import infer_functional_reading
        reading['functional_inference'] = infer_functional_reading(reading)
    except Exception as exc:  # additive: the reading survives an inference failure
        reading['functional_inference'] = {
            'schema_version': 'anamu.functional-inference/1', 'cycles': [],
            'limites': [f'inférence fonctionnelle indisponible: {type(exc).__name__}: {exc}']}
    reading['structure_findings'] = _structure_projection()
    from .musical_discourse import musical_discourse
    reading['musical_discourse'] = musical_discourse(reading)
    return reading


def _time(seconds):
    if seconds is None:
        return "temps en secondes indéterminé"
    minutes, remainder = divmod(round(seconds, 1), 60)
    return f"{int(minutes):02d}:{remainder:04.1f}"


def _span_text(row):
    span = row.get("span_seconds")
    return (f"{_time(span[0])}–{_time(span[1])}" if span else
            f"ticks {row['span_ticks'][0]}–{row['span_ticks'][1]}")


def _percussion_text(row):
    name = row.get('gm_nominal_name')
    if name is None:
        return f"touche {row['raw_midi_key']} hors carte GM1 déclarée"
    return f"{name.replace('_', ' ')} (GM{row['raw_midi_key']})"


def _render_groove(groove):
    """Describe nominal surfaces and regional changes from stored evidence."""
    if groove.get('status') != 'observed':
        return []
    regions = groove['regions']
    whole_index = groove['whole_piece_region_index']
    whole = regions[whole_index] if whole_index is not None else {'surfaces': []}
    lines = ['', '### Surfaces de percussion et changements par région', '',
        "Les noms ci-dessous sont ceux des commandes GM1, avec les touches non cartographiées conservées. "
        "Ils ne déterminent ni le timbre acoustique ni le style du groove.", '',
        '| Surface nominale | Piste/canal | Attaques | Première attaque |',
        '|---|---|---|---|']
    for row in whole['surfaces']:
        track, channel = row['source']
        lines.append(f"| {_percussion_text(row)} | {track}/{channel + 1} | "
                     f"{row['note_attack_count']} | {_time(row['first_attack_seconds'])} |")
    counts = '; '.join(f"GM{row['raw_midi_key']} : {row['note_attack_count']}"
                       for row in groove['nominal_hi_hat_attack_counts'])
    lines.append(f"\nCommandes nominales de charleston fermé, à la pédale et ouvert : {counts}.")
    for transition in groove['prepared_return_comparisons']:
        before = regions[transition['preparation_region_index']]
        after = regions[transition['destination_region_index']]
        changes = transition['comparison']['surface_changes']
        entered = ', '.join(_percussion_text(row) for row in changes if row['presence'] == 'entered') or 'aucune'
        exited = ', '.join(_percussion_text(row) for row in changes if row['presence'] == 'exited') or 'aucune'
        rates = '; '.join(f"{_percussion_text(row)} : "
            f"{row['before_attacks_per_written_quarter']:.2f} → {row['after_attacks_per_written_quarter']:.2f}"
            for row in changes if row['presence'] == 'shared' and
            abs(row['before_attacks_per_written_quarter'] - row['after_attacks_per_written_quarter']) > 1e-9)
        lines.append(f"\nDe la préparation {_span_text(before)} au retour {_span_text(after)}, "
            f"surfaces avec attaques ajoutées : {entered} ; retirées : {exited}. "
            + (f"Densités par noire écrite : {rates}. " if rates else '') +
            "Ces changements décrivent l'accompagnement encodé ; ils ne mesurent pas le volume sonore.")
    first_dates = {(tuple(row['source']), row['raw_midi_key']): row['first_attack_tick'] for row in whole['surfaces']}
    for region in regions:
        if not any(binding['kind'] == 'intervening_region' for binding in region['bindings']):
            continue
        a, b = region['span_ticks']
        introduced = [row for row in region['surfaces']
                      if a <= first_dates[(tuple(row['source']), row['raw_midi_key'])] < b]
        if introduced:
            labels = '; '.join(f"{_percussion_text(row)} à {_time(row['first_attack_seconds'])}" for row in introduced)
            lines.append(f"\nDans la région intermédiaire {_span_text(region)}, premières apparitions : {labels}. "
                "Ce changement de palette ne suffit pas à attribuer une tradition rythmique.")
    return lines


def _render_melodic_harmony(context):
    from .arrangement_reading import pitch_name

    if context.get('status') != 'observed':
        return []
    labels = {'neighbor_elaboration_candidate': 'broderie candidate',
        'passing_elaboration_candidate': 'passage conjoint candidat',
        'chord_tone_arpeggiation_candidate': "arpégiation candidate de sons d'accord"}
    grouped = defaultdict(list)
    for cell in context['local_cells']:
        comparison = context['comparisons'][cell['comparison_index']]
        key = (tuple(comparison['harmonic_source']), tuple(comparison['target_source']),
               cell['relation'], tuple(cell['midi_keys']))
        grouped[key].append((cell, comparison))
    lines = ['', '### Lignes et accords réellement actifs', '',
        "Les trajectoires sont comparées aux collections actives d'une autre source. "
        "Les lectures d'accord concurrentes restent conditionnelles, et une note hors noyau n'est pas automatiquement un ornement.", '']
    shown = Counter()
    examples = 0
    for (background, target, relation, keys), rows in sorted(grouped.items(),
            key=lambda item: (-len({tuple(c['source_note_ids']) for c, _ in item[1]}),
                              item[1][0][0]['span_ticks'][0], item[0])):
        pair = (background, target, relation)
        if shown[pair] >= 2 or examples >= 12:
            continue
        shown[pair] += 1
        examples += 1
        unique = {tuple(cell['source_note_ids']): cell for cell, _ in rows}
        occurrences = sorted(unique.values(), key=lambda cell: cell['span_ticks'])
        dates = '; '.join(_span_text(cell) for cell in occurrences[:4])
        options = ', '.join(sorted({comparison['chord_option']['label_fr'] for _, comparison in rows}))
        continuous = sum(cell['continuous_core_support'] for cell in unique.values())
        description = ' → '.join(pitch_name(key) for key in keys)
        lines.append(f"- Piste {target[0]}, canal {target[1] + 1}, contre la source "
            f"{background[0]}/{background[1] + 1} : **{description}**, {labels[relation]} "
            f"sous {options}. {len(unique)} cellules localisées, notamment {dates} ; "
            f"{continuous} avec support de touches continu entre les attaques.")
    if grouped:
        lines.append('')
        lines.append(f"{context['distinct_cell_count']} cellules distinctes sont détaillées dans le JSON. "
            "Les noms d'accord concurrents ne multiplient pas les occurrences d'une cellule. "
            "Ces cellules peuvent se chevaucher ; durée, métrique, graphie et contexte de phrase restent nécessaires "
            "pour confirmer une fonction d'ornement.")
    else:
        lines.append("Aucune cellule n'est nommée par ce critère local. Les appartenances aux noyaux "
                     "et les causes d'absence de comparaison restent détaillées dans le JSON.")
    return lines


def _render_l1_traits(reading):
    """L1 trait results (declarative definitions) above the groove evidence."""
    rows = reading.get('l1_trait_results') or []
    if not rows:
        return []
    lines = ['', '### Traits déclaratifs L1 (définitions en données)', '',
             "Chaque trait est défini en données dans "
             "`analysis/knowledge/language/traits/` ; le résultat ci-dessous "
             "est projeté des findings déjà émis, sans calcul supplémentaire, "
             "et cite la version exacte de la définition.", '']
    for row in rows:
        phrase = (row.get('rendu_fr') or {}).get('phrase')
        if phrase:
            lines.append(f"- **{row['trait_id']}** (v{row.get('version', '?')}, "
                         f"statut {row['statut']}) : {phrase}")
        else:
            lines.append(f"- **{row['trait_id']}** : statut {row['statut']} "
                         f"({row.get('motif_detail', '')})")
        if row.get('motif_detail'):
            lines.append(f"  Motif : {row['motif_detail']}")
    return lines


def render_evidence_reading(reading):
    """French account from stored evidence only, with a localized machine twin."""
    from .arrangement_reading import pitch_name
    arrangement = reading.get("arrangement", {})
    duration = reading["span_seconds"]
    lines = ["# AnaMu — lecture musicale", "", "## 1. Identification", "",
        f"Durée de séquence : {_time(duration[1]) if duration else 'indéterminée'}. "
        "Les secondes suivent la carte de tempo du MIDI."]
    if reading["clock_status"] == "tempo_map_with_smf_default":
        lines.append("Avant le premier tempo déclaré, les secondes utilisent la convention SMF de 120 noires/min.")
    if reading.get('execution_scope', {}).get('name') == 'reading':
        lines.append("Portée : fournisseurs de cette lecture musicale. Les recherches détaillées non demandées "
                     "restent disponibles avec `--complete-analysis` ; elles ne constituent pas des résultats négatifs.")
    tempos = sorted({round(60_000_000 / event["microseconds_per_quarter"], 2)
                     for event in arrangement.get("tempo_events", [])})
    if tempos:
        lines.append("Tempo de la noire écrite : " + ", ".join(str(value) for value in tempos) +
                     " BPM. La pulsation perçue peut suivre un autre niveau métrique.")
    meters = sorted({(event["numerator"], event["denominator"])
                     for event in arrangement.get("meter_events", [])})
    lines.append("Métriques déclarées : " + (", ".join(f"{a}/{b}" for a,b in meters) if meters else "non fournies") + ".")
    lines += ["", "## 2. Parcours et changements de texture", "",
        "Les passages suivent les changements de couches actives sur la grille de mesures écrite. "
        "Leurs fonctions de couplet, refrain ou pont restent à interpréter.", "",
        "| Passage | Couches actives (piste/canal, canaux numérotés dès 1) | Entrées et sorties |",
        "|---|---|---|"]
    def layer_names(rows):
        return ", ".join(f"{track}/{channel + 1}" for track, channel in rows) or "aucune"
    for passage in arrangement.get("texture_passages", []):
        change = "+ " + layer_names(passage["entered_layers"]) + "; − " + layer_names(passage["exited_layers"])
        if passage["unknown_gate_layers"]:
            change += "; tenues indéterminées : " + layer_names(passage["unknown_gate_layers"])
        lines.append(f"| {_span_text(passage)} | {layer_names(passage['active_layers'])} | {change} |")
    context = reading.get('piece_context', {})
    lines += ['', '### Préparations récurrentes et régions intermédiaires', '']
    section_context = context.get('section_context', {})
    for preparation in section_context.get('preparations', []):
        occurrences = preparation['occurrences']
        dates = '; '.join(_span_text(row) for row in occurrences)
        lines.append(f"Une préparation candidate revient à {dates}. "
            "Des séquences de hauteurs et d'attaques se répètent exactement avant les mêmes retours, "
            "après des contextes antérieurs différents. Une fin de section précédente reste une autre lecture ; "
            "la frontière proposée suit les mesures, sans déplacer les attaques de destination.")
        profiles = {tuple(row['source']): row for row in occurrences[0]['regional_axes']}
        for witness in preparation['witnesses']:
            source = tuple(witness['source'])
            profile = profiles[source]['linear_attack_profile']
            counts = profile['pitch_attack_counts']
            if profile['single_pitch_attack_count'] < 2:
                continue
            dominant, count = max(counts, key=lambda pair: pair[1])
            keys = profile['longest_fragment']['midi_keys']
            reduced = [key for i, key in enumerate(keys) if i == 0 or keys[i - 1] != key]
            ending = ' → '.join(pitch_name(key) for key in reduced[-8:])
            lines.append(f"- {layer_names([source])} : correspondance exacte sur les "
                f"{witness['shared_measure_count']} dernières mesures. Dans la première préparation, "
                f"{pitch_name(dominant)} revient {count} fois sur {profile['single_pitch_attack_count']} "
                f"attaques à hauteur unique ; {profile['repeated_intervals']} intervalles répétés, "
                f"{profile['step_intervals']} mouvements de 1–2 demi-tons et {profile['larger_intervals']} sauts plus grands. "
                f"Fin du plus long fragment, répétitions contiguës condensées : {ending}. "
                f"{profile['polyphonic_barrier_count']} barrières polyphoniques conservées ; aucune voix principale choisie.")
        first = occurrences[0]
        if first['terminal_source_key_down_gaps']:
            descriptions = '; '.join(f"{layer_names([gap['source']])} : "
                f"{gap['duration_written_quarters']:.3f} noires écrites"
                for gap in first['terminal_source_key_down_gaps'])
            lines.append(f"Avant la première destination, interruptions terminales des touches par source : "
                f"{descriptions}. Les autres sources peuvent continuer pendant ces coupures.")
        if first['key_down_gap_status'] == 'literal_known_key_gates':
            maximum = max((row['duration_written_quarters'] for row in first['key_down_gaps']), default=0)
            lines.append(f"Dans la première préparation, le plus long intervalle sans aucune touche maintenue, "
                f"batterie comprise, dure {maximum:.3f} noire écrite. Les coupures par source sont conservées "
                "séparément dans le JSON ; une coupure d'accompagnement ne prouve pas un silence global ou acoustique.")
    for region in section_context.get('intervening_regions', []):
        if not region['first_appearance_sources']:
            continue
        lines.append(f"Entre deux retours, {_span_text(region)}, les sources "
            f"{layer_names(region['first_appearance_sources'])} attaquent pour la première fois dans la pièce. "
            "Ce renouvellement d'effectif permet d'examiner une hypothèse de passage contrastant ou de pont, "
            "avant la préparation suivante ; la seule nouveauté instrumentale ne fixe pas sa fonction.")
    lines += ["", "## 3. Lignes mélodiques et registres", "",
        "Les lignes ci-dessous sont monophoniques dans leurs adresses source ; aucune n'est automatiquement attribuée au chant."]
    for line in arrangement.get("monophonic_lines", []):
        low, high = line["pitch_range"]
        peaks = ", ".join(_time(row["seconds"]) for row in line["highest_occurrences"][:6])
        lines.append(f"- {line['source_line']} : **{pitch_name(low)}–{pitch_name(high)}**, "
            f"ambitus {line['ambitus_semitones']} demi-tons ; {line['repeated_note_intervals']} notes répétées, "
            f"{line['step_intervals_1_2_semitones']} mouvements de 1–2 demi-tons et "
            f"{line['larger_intervals']} mouvements plus larges sur {line['interval_count']} intervalles. "
            f"Extrême aigu à {peaks}. Les événements sources sont conservés dans le JSON.")
    if any(row["source_search_status"] == "blocked" for row in arrangement.get("motifs", {}).get("examples", [])):
        lines.append("La recherche motivique a atteint une borne : les occurrences ci-dessous sont produites, "
                     "mais leur inventaire reste partiel.")
    for motif in arrangement.get("motifs", {}).get("examples", []):
        pitches = "–".join(pitch_name(key) for key in motif["reference_keys"][:12])
        if len(motif["reference_keys"]) > 12:
            pitches += "…"
        dates = ", ".join(_time(row["span_seconds"][0]) for row in motif["occurrences"] if row["span_seconds"])
        lines.append(f"- Famille motivique de {motif['attack_count']} attaques, référence {pitches} "
                     f"({motif['source_line']}) : occurrences candidates à {dates}. "
                     f"Les transpositions, inversions et échelles de temps restent distinguées dans le JSON "
                     f"(observation {motif['observation_index']}, famille {motif['family_index']}).")
    lines.extend(_render_melodic_harmony(reading.get('melodic_harmonic_context', {})))
    lines += ["", "## 4. Harmonie et retours de matériau", "",
        "Les noms décrivent les collections simultanées. Une quinte sans tierce reste telle quelle ; "
        "plusieurs noms compatibles sont conservés."]
    status = reading.get("sonority_execution") or {}
    if status.get("status") == "blocked":
        lines.append("Lecture des sonorités bloquée : " + status.get("reason", "contrat non satisfait") + ".")
    for partition in reading["source_partitions"]:
        named = [row for row in partition["runs"] if row["readings"]]
        if not named:
            continue
        name = f"piste {partition['track']}, canal {partition['channel_zero_based'] + 1}"
        lines += [f"", f"### Couche déclarée : {name}", ""]
        by_label = defaultdict(list)
        for row in named:
            label = " / ".join(candidate["label_fr"] for candidate in row["readings"])
            by_label[label].append(row)
        lines.append("Collections nommées rencontrées : " + "; ".join(by_label) + ".")
        # Show each different collection at its first and last occurrence,
        # rather than filling the table with the first repeated accompaniment.
        examples = {id(row): row for group in by_label.values() for row in (group[0], group[-1])}
        lines += ["", "| Passage | Collection et grave observés | Preuve |", "|---|---|---|"]
        for row in sorted(examples.values(), key=lambda row: row["span_ticks"][0]):
            labels = " / ".join(candidate["label_fr"] for candidate in row["readings"])
            bass = PC_NAMES[row["lowest_key_pc"]]
            refs = ", ".join(str(index) for index in row["observation_indices"][:4])
            lines.append(f"| {_span_text(row)} | {labels} ; grave {bass} | observations {refs} |")
        shown = set()
        for pattern in partition["returns"]["patterns"]:
            tokens = tuple(tuple(pcs) for pcs in pattern["collections"])
            period = next((size for size in range(1, len(tokens) + 1)
                           if all(tokens[i] == tokens[i % size] for i in range(len(tokens)))), len(tokens))
            primitive = tokens[:period]
            rotation = min(primitive[i:] + primitive[:i] for i in range(len(primitive)))
            if rotation in shown or len(shown) >= 4:
                continue
            shown.add(rotation)
            labels = " → ".join(" / ".join(row["label_fr"] for row in options)
                                for options in pattern["readings_by_position"])
            starts = ", ".join(_time(span[0]) for span in pattern["spans_seconds"] if span)
            lines.append(f"\nRetour de la suite sur {pattern['length_measures']} mesures : **{labels}**, "
                         f"aux départs {starts}. Il s'agit des collections de plus longue durée métrique "
                         "de chaque mesure ; leur retour ne nomme pas encore une section.")
    for partition in reading["source_partitions"]:
        examples = defaultdict(list)
        for row in partition["runs"]:
            for candidate in row.get("core_candidates", []):
                examples[candidate["label_fr"]].append((row, candidate))
        if not examples:
            continue
        lines += ["", f"### Noyaux présents avec d'autres notes — piste {partition['track']}, canal {partition['channel_zero_based'] + 1}", "",
            "Chaque noyau ci-dessous est complet dans les touches observées. Les autres notes "
            "restent explicites ; elles ne sont pas automatiquement des ornements. "
            "Les lectures compatibles sont conservées ensemble.", "",
            "| Passage | Noyau observé | Autres classes présentes | Preuve |", "|---|---|---|---|"]
        for label, occurrences in examples.items():
            chosen = [occurrences[0]]
            if occurrences[-1][0] is not occurrences[0][0]:
                chosen.append(occurrences[-1])
            for row, candidate in chosen:
                others = ", ".join(PC_NAMES[pc] for pc in candidate["additional_pitch_classes"]) or "aucune"
                refs = ", ".join(str(index) for index in row["observation_indices"][:4])
                lines.append(f"| {_span_text(row)} | {label} | {others} | observations {refs} |")
    for reduction in reading.get("harmonic_reductions", []):
        windows = reduction["supported_windows"]
        lines.append(f"\nRéduction harmonique du moteur : {len(windows)} fenêtres soutenues, "
                     f"{reduction['unresolved_window_count']} encore non départagées "
                     f"(observation {reduction['observation_index']}). Les fenêtres accumulées "
                     "restent des projections métriques, distinctes des accords simultanés ci-dessus.")
        by_name = defaultdict(list)
        for window in windows:
            labels = " / ".join(row["label_fr"] for row in window["readings"])
            if labels:
                by_name[labels].append(window)
        for label, examples in by_name.items():
            first, last = examples[0], examples[-1]
            lines.append(f"- {label} : {_span_text(first)}" +
                         (f", puis {_span_text(last)}" if last is not first else "") +
                         "; appui : " + first["support"] + ".")
    arrivals = reading.get("harmonic_arrivals", [])
    centers = defaultdict(list)
    for arrival in arrivals:
        for candidate in arrival["center_candidates"]:
            centers[candidate["pc"], candidate["mode"]].append(arrival)
    if centers:
        lines.append("\nCentres d'arrivée candidats du raisonnement existant (sans choisir une tonalité globale) :")
        for (pc, mode), examples in sorted(centers.items()):
            mode_fr = {"major": "majeur", "minor": "mineur"}.get(mode, mode)
            dates = ", ".join(_time(row["seconds"]) for row in examples[:4])
            lines.append(f"- {PC_NAMES[pc]} {mode_fr}, aux dates {dates} ; lectures concurrentes conservées.")
    lines += ["", "## 5. Rythme et groove", ""]
    rhythmic = arrangement.get("rhythmic_evidence", [])
    counts = Counter(candidate["pattern"] for row in rhythmic
                     for candidate in row["observed"].get("evidence", {}).get("candidates", []))
    if counts:
        lines.append("Géométries de caisse claire sur la métrique écrite : " +
                     "; ".join(f"{name} dans {count} fenêtres" for name, count in counts.items()) +
                     ". Les observations, placements et alternatives restent localisés dans le JSON.")
    else:
        lines.append("Aucune géométrie de backbeat nommée n'est établie sur la métrique écrite par ce mécanisme. "
                     "Les attaques de batterie restent disponibles ; cela ne tranche pas le groove entendu.")
    for level in arrangement.get("pulse_level_backbeats", []):
        if not level["backbeat_source_windows"]:
            continue
        ratio = level["beat_to_written_quarter_ratio"]
        unit = { (1, 2): "demi-noire écrite", (1, 1): "noire écrite", (2, 1): "deux noires écrites" }.get(tuple(ratio), str(ratio))
        bpm = level["bpm_values"]
        tempo = (f"{min(bpm):.2f}–{max(bpm):.2f} BPM" if len(bpm) > 1 else f"{bpm[0]:.2f} BPM") if bpm else "tempo indéterminé"
        examples = ", ".join(_span_text(row) for row in level["examples"][:3])
        lines.append(f"\nLe placement de caisse claire sur 2 et 4 est soutenu au niveau d'une {unit} "
                     f"({tempo}) dans {level['backbeat_source_windows']} fenêtres-source sur "
                     f"{level['eligible_source_windows']} examinées, notamment {examples}. "
                     "Cette hypothèse de pulsation conserve le tempo écrit et ne choisit pas à elle seule le tempo perçu.")
    lines.extend(_render_l1_traits(reading))
    lines.extend(_render_groove(reading.get('groove', {})))
    lines += ["", "## 6. Orchestration déclarée", ""]
    for layer in arrangement.get("inventory", []):
        programs = ", ".join(str(program) for program in layer["programs_seen_zero_based"]) or "non déclaré dans la piste"
        lines.append(f"- Piste {layer['track']}, canal {layer['channel_zero_based'] + 1} : "
                     f"{layer['distinct_onset_count']} dates d'attaque ; programme(s) GM indexés dès 0 : {programs}.")
    lines += ["", "## 7. Densité, registre et culmination", ""]
    passages = arrangement.get("texture_passages", [])
    if passages:
        peak = max(passages, key=lambda row: row["attacks_per_written_quarter"])
        lines.append(f"Le passage le plus dense parmi ces passages d'activité est {_span_text(peak)} : "
                     f"{peak['attacks_per_written_quarter']:.2f} commandes de notes par noire écrite. "
                     "Il s'agit de densité encodée ; le climax musical demande de croiser ce parcours avec les registres et les retours.")
    context = reading.get('piece_context', {})
    lines += ['', '### Cycles harmoniques et retours comparés', '']
    families = context.get('harmonic_cycle_families', [])
    ranked = sorted(families, key=lambda family: -sum(
        block['span_ticks'][1] - block['span_ticks'][0] for block in family['blocks']))
    for family in ranked[:6]:
        track, channel = family['source']
        first = family['blocks'][0]
        progression = ' → '.join('/'.join(option['label_fr'] for option in options)
                                  for options in first['pattern'])
        dates = '; '.join(f"{_span_text(block)} ({block['repetitions']} cycles)" for block in family['blocks'])
        lines.append(f"Piste {track}, canal {channel + 1} : **{progression}** ; {dates}. "
            "Les fins indiquées prolongent la grille répétée ; les dernières attaques et leurs relâchements "
            "restent distincts dans le JSON. Ces retours ne suffisent pas à nommer couplet ou refrain.")
        for center in family['conditional_centers']:
            mode = 'majeur' if center['mode'] == 'major' else 'mineur naturel'
            degrees = '–'.join('/'.join(row['label'] for row in options) for options in center['degrees'])
            lines.append(f"Si le centre est {PC_NAMES[center['tonic_pc']]} {mode}, la lecture des racines/qualités est "
                         f"{degrees}. Compatibilité conditionnelle, sans preuve de tonique ni de cadence.")
        for comparison in family['return_comparisons']:
            index = comparison['compared_block_index']
            density_up = [row['source'] for row in comparison['shared_source_axes'] if row['attack_density_delta'] > 1e-9]
            density_down = [row['source'] for row in comparison['shared_source_axes'] if row['attack_density_delta'] < -1e-9]
            register_up = [row['source'] for row in comparison['shared_source_axes'] if row['upper_register_delta_semitones'] > 0]
            register_down = [row['source'] for row in comparison['shared_source_axes'] if row['upper_register_delta_semitones'] < 0]
            floor_up = [row['source'] for row in comparison['shared_source_axes'] if row['lower_register_delta_semitones'] > 0]
            floor_down = [row['source'] for row in comparison['shared_source_axes'] if row['lower_register_delta_semitones'] < 0]
            lines.append(f"Retour {_span_text(family['blocks'][index])}, comparé au premier bloc de cette famille : "
                f"densité d'attaques en hausse sur {layer_names(density_up)}, en baisse sur {layer_names(density_down)} ; "
                f"plafond de registre en hausse sur {layer_names(register_up)}, en baisse sur {layer_names(register_down)}. "
                f"Borne grave relevée sur {layer_names(floor_up)}, abaissée sur {layer_names(floor_down)}. "
                f"Couches avec attaques ajoutées : {layer_names(comparison['entered_attacking_sources'])} ; "
                f"retirées : {layer_names(comparison['exited_attacking_sources'])}. "
                "Ces axes indépendants ne sont pas additionnés en un score de climax ou de volume sonore.")
    if len(ranked) > 6:
        lines.append(f"{len(ranked) - 6} autres familles de cycles sont détaillées dans le JSON.")
    for section in context.get('recurring_section_hypotheses', []):
        family = families[section['family_index']]
        melodic_sources = sorted({tuple(row['source']) for row in section['melodic_material_matches']})
        lines.append("\nUne hypothèse de refrain peut être examinée pour les blocs " +
            '; '.join(_span_text(block) for block in family['blocks']) +
            f". Le retour du cycle harmonique, les contrastes de contexte et des cellules linéaires "
            f"identiques sur {layer_names(melodic_sources)} soutiennent l'identité du matériau. "
            f"Autres pistes harmoniques concordantes : {len(section['synchronized_harmonic_family_indices'])}. "
            "Ces cellules peuvent appartenir à l'accompagnement ; elles ne désignent pas une mélodie principale. "
            "Une section instrumentale récurrente ou un couplet répété restent des lectures concurrentes ; "
            "l'identité du chant et la fonction formelle ne sont pas établies.")
        tail = section['post_final_return']
        if tail['span_ticks'][1] > tail['span_ticks'][0]:
            ending = ("Ce contraste est compatible avec une fin dépouillée" if tail['reaches_piece_end'] and
                      tail['comparison']['exited_attacking_sources'] else
                      "Cette région intermédiaire ne reçoit pas automatiquement une fonction de fin")
            lines.append(f"Après le dernier bloc de cette famille, {_span_text(tail)}, les couches qui n'attaquent plus sont "
                f"{layer_names(tail['comparison']['exited_attacking_sources'])}. "
                "Celles qui attaquent encore : " + layer_names([row['source'] for row in tail['regional_axes']]) +
                f". {ending} ; les queues de notes et le son ne sont pas mesurés ici.")
    lines += ['', '### Trajectoires conservées malgré des attaques polyphoniques', '']
    for source in context.get('sources', []):
        if not source['polyphonic_barriers'] or source['single_pitch_attack_count'] < 2:
            continue
        track, channel = source['source']
        fragments = source['single_pitch_fragments']
        longest = max(fragments, key=lambda fragment: fragment['attack_count'])
        lines.append(f"Piste {track}, canal {channel + 1} : {source['single_pitch_attack_count']} attaques à hauteur unique "
            f"conservées en {len(fragments)} fragments ; {len(source['polyphonic_barriers'])} attaques polyphoniques "
            f"servent de barrières. Le plus long fragment va de {_span_text(longest)}, "
            f"avec {longest['attack_count']} attaques et une étendue de {pitch_name(longest['pitch_range'][0])} "
            f"à {pitch_name(longest['pitch_range'][1])}. Aucun rôle chanté ni phrasé perceptif n'est attribué.")
    lines += ["", "## 8. Paroles", "",
        f"{arrangement.get('lyric_event_count', 0)} événements de paroles lus. "
        "Cette lecture symbolique ne détermine pas la présence d'une voix intelligible dans un rendu audio.", "",
        "## 9. Synthèse", ""]
    for index in arrangement.get("largest_inventory_drop_passages", [])[:2]:
        passage = passages[index]
        lines.append(f"À l'entrée du passage {_span_text(passage)}, la texture se réduit par la sortie "
                     f"des couches {layer_names(passage['exited_layers'])}. "
                     f"Les couches encore actives sont {layer_names(passage['active_layers'])}.")
    for index in arrangement.get("largest_inventory_gain_passages", [])[:2]:
        passage = passages[index]
        lines.append(f"À {_span_text(passage)}, l'entrée des couches {layer_names(passage['entered_layers'])} "
                     "produit l'une des plus fortes expansions d'effectif observées.")
    melodic = arrangement.get("monophonic_lines", [])
    if melodic:
        highest = max(line["pitch_range"][1] for line in melodic)
        for line in melodic:
            if line["pitch_range"][1] != highest:
                continue
            dates = ", ".join(_time(row["seconds"]) for row in line["highest_occurrences"][:6])
            lines.append(f"La ligne {line['source_line']} atteint {pitch_name(highest)} à {dates}. "
                         "Cette culmination de registre est distincte du maximum de densité indiqué plus haut.")
    lines += ["",
        "## 10. Portée et sources", "",
        "Les notes isolées et les collections non classées restent dans le JSON. Les secondes sont celles "
        "de la séquence MIDI, sans alignement présumé avec un autre rendu. Convention d'octave : Do4 = touche 60.", ""]
    lines.extend(f"- `{source['path']}` — {source['heading']}" for source in reading["source_refs"])
    for limit in reading.get("limits", []):
        lines.append("- " + limit)
    return "\n".join(lines) + "\n"


def render_reading(reading):
    """Put the contextual interpretation first, with the detailed reading folded."""
    from .musical_discourse import musical_discourse

    discourse = reading.get('musical_discourse') or musical_discourse(reading)
    lines = ['# AnaMu — lecture musicale', '',
        "Voici une proposition de lecture du MIDI. Les noms de refrain, pré-refrain ou pont restent à confirmer. "
        "Les observations et leurs limites sont accessibles en fin de texte.", '']
    for paragraph in discourse['paragraphs']:
        lines.extend([paragraph['text'], ''])
    if not discourse['paragraphs']:
        lines.extend(["Les observations disponibles ne suffisent pas encore à construire un parcours interprété. "
            "Le relevé détaillé ci-dessous conserve les phénomènes observés et leurs limites.", ''])
    lines.extend(['<details>', '<summary>Consulter les observations, les mesures et les sources</summary>', '',
        render_evidence_reading(reading).removeprefix('# AnaMu — lecture musicale\n'), '', '</details>', ''])
    return '\n'.join(lines)
