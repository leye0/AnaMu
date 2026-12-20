"""Candidate USH partitions assembled from bounded functional-unit candidates.

Consumes the output of ``functional_units`` (candidate units and their
``boundary_relations``) and enumerates maximal compatible chains of units
over anchor indices. Compatibility allows at most one shared boundary
anchor between consecutive units; interior overlap, nesting and same-span
concurrence are conflicts, so concurrent readings yield distinct
partitions instead of a silent consolidation. Every partition keeps a
``candidate`` status: no phrase boundary, global segmentation, modulation
or perceived closure is established, and no complete Beaudet rules are
reproduced. Uncovered anchor zones and beyond-horizon edges are reported
explicitly per partition.
"""
from copy import deepcopy

CONFLICT_GEOMETRIES = ("overlapping", "nested", "same_span_concurrent_readings")
MAX_PARTITIONS_DEFAULT = 32
MAX_SEARCH_NODES_DEFAULT = 200000
MAX_UNITS_DEFAULT = 512


def _is_int(value):
    return isinstance(value, int) and not isinstance(value, bool)


def _shared_indices(a, b):
    lo = max(a["start_index"], b["start_index"])
    hi = min(a["end_index"], b["end_index"])
    return list(range(lo, hi + 1)) if lo <= hi else []


def _compatible(a, b, allow_shared_boundary=True):
    shared = _shared_indices(a, b)
    if not shared:
        return True
    same_span = (a["start_index"] == b["start_index"]
                 and a["end_index"] == b["end_index"])
    if same_span:
        return False
    if len(shared) == 1 and allow_shared_boundary and (
            a["end_index"] == b["start_index"]
            or b["end_index"] == a["start_index"]):
        return True
    return False


def _geometry(a, b):
    s1, e1 = a["start_index"], a["end_index"]
    s2, e2 = b["start_index"], b["end_index"]
    shared = _shared_indices(a, b)
    if (s1, e1) == (s2, e2):
        return "same_span_concurrent_readings"
    if (s1 <= s2 and e2 <= e1) or (s2 <= s1 and e1 <= e2):
        return "nested"
    if len(shared) == 1 and (e1 == s2 or e2 == s1):
        return "shared_anchor_adjacent"
    if shared:
        return "overlapping"
    if max(e1, e2) + 1 == min(s1, s2):
        return "adjacent_disjoint"
    return "disjoint"


def _compact_unit(unit_index, unit):
    span = unit.get("span_ticks")
    return {"unit_index": unit_index, "kind": unit.get("kind"),
            "tonic_pc": unit.get("tonic_pc"), "mode": unit.get("mode"),
            "start_index": unit.get("start_index"), "end_index": unit.get("end_index"),
            "span_ticks": list(span) if isinstance(span, (list, tuple)) else span}


def _segment_view(unit_index, unit, nested_competing, same_span_competing):
    structural = unit.get("structural_slot_options")
    if isinstance(structural, list) and structural:
        observed = [{"anchor_index": row.get("anchor_index"),
                     "observed_degree_options": list(row.get("observed_degree_options") or [])}
                    for row in structural if isinstance(row, dict)]
        slots = [{"anchor_index": row.get("anchor_index"),
                  "substitution_slot_options": list(row.get("substitution_slot_options") or []),
                  "interpolation_candidate": bool(row.get("interpolation_candidate", False))}
                 for row in structural if isinstance(row, dict)]
        observed_source = "unit.structural_slot_options[].observed_degree_options"
        slot_source = "unit.structural_slot_options[].substitution_slot_options"
    else:
        prep_anchor = unit.get("preparation_anchor_index")
        prep_degrees = list(unit.get("preparation_degrees") or [])
        observed = [{"anchor_index": i,
                     "observed_degree_options": list(prep_degrees) if i == prep_anchor else []}
                    for i in range(unit["start_index"], unit["end_index"] + 1)]
        slots = [{"anchor_index": i, "substitution_slot_options": [],
                  "interpolation_candidate": False}
                 for i in range(unit["start_index"], unit["end_index"] + 1)]
        observed_source = "unit.preparation_degrees_at_preparation_anchor_only"
        slot_source = "none_recorded_by_kernel_for_this_unit_kind"
    nested = unit.get("nested_local_arrivals")
    segment = {"unit_index": unit_index, "kind": unit.get("kind"),
               "tonic_pc": unit.get("tonic_pc"), "mode": unit.get("mode"),
               "start_index": unit.get("start_index"), "end_index": unit.get("end_index"),
               "span_ticks": list(unit["span_ticks"]) if isinstance(unit.get("span_ticks"), (list, tuple)) else unit.get("span_ticks"),
               "principal_dominant_index": unit.get("principal_dominant_index"),
               "boundary_candidates": deepcopy(unit.get("boundary_candidates")),
               "terminal_arrival_evidence": deepcopy(unit.get("terminal_arrival_evidence")),
               "observed_degree_options_per_anchor": observed,
               "observed_degrees_source": observed_source,
               "substitution_slot_options_per_anchor": slots,
               "substitution_slots_source": slot_source,
               "nested_local_arrivals": deepcopy(nested) if isinstance(nested, list) else [],
               "nested_local_arrivals_present_in_source": isinstance(nested, list),
               "nested_competing_unit_indices": list(nested_competing),
               "same_span_competing_unit_indices": list(same_span_competing),
               "status": "candidate",
               "phrase_boundary": "not_established",
               "global_segmentation": "not_established",
               "closure": "not_established"}
    for field in ("terminal", "anchor_shape", "target_pc",
                  "preparation_anchor_index", "arrival_anchor_index",
                  "preparation_degrees"):
        if field in unit:
            segment[field] = deepcopy(unit[field])
    if "preparation_degree_readings" in unit:
        segment["preparation_degree_readings"] = deepcopy(unit["preparation_degree_readings"])
    return segment


def ush_candidate_partitions(units_report=None, relations=None, boundary_relations=None,
                             anchor_count=None, anchors=None, anchor_ticks=None,
                             unlinked_edges=None, ppq=None, max_gap_quarters=4,
                             max_partitions=MAX_PARTITIONS_DEFAULT,
                             max_search_nodes=MAX_SEARCH_NODES_DEFAULT,
                             max_units=MAX_UNITS_DEFAULT,
                             allow_shared_boundary_anchor=True):
    """Enumerate bounded candidate partitions from candidate units.

    ``units_report`` is normally the dict returned by ``functional_units``.
    ``anchors`` (kernel anchor dicts with ``tick``) plus ``ppq`` recompute
    the beyond-horizon edges with the same ``max_gap_quarters`` horizon as
    the kernel; explicit ``unlinked_edges`` take precedence. The input is
    never mutated. Enumeration returns maximal compatible chains only:
    every non-chosen valid unit conflicts with a chosen one.
    """
    if not _is_int(max_partitions) or max_partitions < 1:
        raise ValueError("max_partitions must be a positive integer")
    if not _is_int(max_search_nodes) or max_search_nodes < 1:
        raise ValueError("max_search_nodes must be a positive integer")
    boundary_status = None
    source_status = None
    if relations is None and isinstance(units_report, dict):
        relations = units_report.get("relations") or []
        if boundary_relations is None:
            boundary_relations = units_report.get("boundary_relations") or []
        if anchor_count is None:
            anchor_count = units_report.get("anchor_count")
        boundary_status = units_report.get("boundary_relation_status")
        source_status = units_report.get("status")
    relations = relations or []
    boundary_relations = boundary_relations or []
    limits = [
        "Candidate partitions are maximal compatible chains of candidate units over anchor indices; compatibility allows at most one shared boundary anchor and excludes interior overlap, nesting and same-span concurrence within one partition.",
        "Several partitions are preserved when maximal chains differ; excluded conflicting units remain listed per partition and in unresolved_overlap_zones, never silently merged into a chosen segment.",
        "A nested competing unit inside a chosen segment is recorded as nested competing, not absorbed; its observed degrees, substitution slots and local arrivals stay distinct in its own segment view.",
        "A shared boundary anchor between consecutive segments is an anchor-index junction only; phrase_boundary, global_segmentation, modulation and closure remain not_established.",
        "Uncovered anchor zones list anchors not covered by any segment of the partition; they signal absence of a candidate unit in this partition, not absence of musical structure.",
        "Beyond-search-horizon edges are reported only when anchor ticks/PPQ or explicit unlinked edges are supplied; otherwise their status is unknown unless a boundary relation states outside_search_horizon for the bounding pair.",
        "No complete Beaudet USH rules are reproduced and no unique segmentation is selected; enumeration is bounded and truncation is explicit, never a negative result.",
        "Plagal segments expose only kernel-recorded preparation degrees; anchors without a kernel degree reading carry empty observed-degree lists in this condensed view.",
    ]
    base = {"kind": "ush_candidate_partitions", "status": "observed",
            "partition_status": "candidate",
            "unit_count": len(relations), "max_partitions": max_partitions,
            "max_search_nodes": max_search_nodes, "max_units": max_units,
            "allow_shared_boundary_anchor": bool(allow_shared_boundary_anchor),
            "boundary_relation_status": boundary_status,
            "phrase_boundary": "not_established",
            "global_segmentation": "not_established",
            "modulation": "not_established", "closure": "not_established",
            "limits": limits}
    if source_status is not None and source_status != "observed":
        return {**base, "status": source_status, "anchor_count": anchor_count,
                "anchor_count_source": "source_report", "partitions": [],
                "partition_count": 0, "enumeration_status": "not_run_source_blocked",
                "unresolved_overlap_zones": [], "conflicting_unit_pairs": [],
                "invalid_unit_indices": []}
    if len(relations) > max_units:
        return {**base, "status": "blocked_unit_budget", "anchor_count": anchor_count,
                "anchor_count_source": "source_report", "partitions": [],
                "partition_count": 0, "enumeration_status": "blocked_unit_budget",
                "unresolved_overlap_zones": [], "conflicting_unit_pairs": [],
                "invalid_unit_indices": []}
    valid = {}
    invalid = []
    for i, unit in enumerate(relations):
        if (isinstance(unit, dict) and _is_int(unit.get("start_index"))
                and _is_int(unit.get("end_index"))
                and unit["start_index"] <= unit["end_index"]):
            valid[i] = unit
        else:
            invalid.append(i)
    if _is_int(anchor_count) and anchor_count >= 0:
        horizon_count, horizon_source = anchor_count, "explicit_or_source_report"
    elif anchors is not None:
        horizon_count, horizon_source = len(anchors), "anchors"
    elif anchor_ticks is not None:
        horizon_count, horizon_source = len(anchor_ticks), "anchor_ticks"
    elif valid:
        horizon_count = max(u["end_index"] for u in valid.values()) + 1
        horizon_source = "derived_from_max_unit_end_plus_one"
    else:
        horizon_count, horizon_source = 0, "no_valid_units"
    ticks = [None] * horizon_count
    if anchor_ticks is not None:
        for i, tick in enumerate(anchor_ticks[:horizon_count]):
            ticks[i] = tick if _is_int(tick) else None
    elif anchors is not None:
        for i, anchor in enumerate(anchors[:horizon_count]):
            tick = anchor.get("tick") if isinstance(anchor, dict) else None
            ticks[i] = tick if _is_int(tick) else None
    known_unlinked = None
    if unlinked_edges is not None:
        known_unlinked = {k for k in unlinked_edges if _is_int(k)}
    boundary_by_pair = {}
    for row in boundary_relations:
        if not isinstance(row, dict):
            continue
        i, j = row.get("first_unit_index"), row.get("second_unit_index")
        if _is_int(i) and _is_int(j):
            boundary_by_pair[tuple(sorted((i, j)))] = row

    def edge_view(k):
        gap = None
        if 0 <= k < horizon_count - 1 and _is_int(ticks[k]) and _is_int(ticks[k + 1]):
            gap = ticks[k + 1] - ticks[k]
        if known_unlinked is not None:
            status = "beyond_search_horizon" if k in known_unlinked else "within_search_horizon"
        elif ppq is not None and gap is not None:
            status = ("within_search_horizon" if 0 < gap <= ppq * max_gap_quarters
                      else "beyond_search_horizon")
        else:
            status = "unknown"
        return {"edge_index": k, "from_anchor_index": k, "to_anchor_index": k + 1,
                "tick_gap": gap, "status": status}

    def beyond_status(edges, bounding_pair=None):
        if any(e["status"] == "beyond_search_horizon" for e in edges):
            return True
        if edges and all(e["status"] == "within_search_horizon" for e in edges):
            return False
        if bounding_pair is not None:
            row = boundary_by_pair.get(tuple(sorted(bounding_pair)))
            if row is not None and isinstance(row.get("outside_search_horizon"), bool):
                return row["outside_search_horizon"]
        if edges and all(e["status"] == "within_search_horizon" for e in edges if e["status"] != "unknown") and any(
                e["status"] == "within_search_horizon" for e in edges):
            return False
        return None if edges else False

    conflict_with = {i: set() for i in valid}
    conflicting_pairs = []
    for i in sorted(valid):
        for j in sorted(valid):
            if j <= i:
                continue
            if not _compatible(valid[i], valid[j], allow_shared_boundary_anchor):
                conflict_with[i].add(j)
                conflict_with[j].add(i)
                conflicting_pairs.append((i, j))
    unresolved_zones = []
    seen_pairs = set()
    for row in boundary_relations:
        if not isinstance(row, dict) or row.get("geometry") not in CONFLICT_GEOMETRIES:
            continue
        i, j = row.get("first_unit_index"), row.get("second_unit_index")
        if not (_is_int(i) and _is_int(j)) or i == j:
            continue
        pair = tuple(sorted((i, j)))
        seen_pairs.add(pair)
        shared = list(row.get("shared_anchor_indices") or [])
        unresolved_zones.append({
            "kind": "unresolved_overlap_zone", "geometry": row.get("geometry"),
            "unit_indices": [i, j], "anchor_indices": shared,
            "anchor_range": [shared[0], shared[-1]] if shared else None,
            "span_ticks": deepcopy(row.get("span_ticks")),
            "boundary_candidate_disagreement": deepcopy(row.get("boundary_candidate_disagreement")),
            "nested_arrival_confrontations": deepcopy(row.get("nested_arrival_confrontations") or []),
            "source": "boundary_relations",
            "readings_preserved": True,
            "phrase_boundary": "not_established",
            "global_segmentation": "not_established"})
    for i, j in conflicting_pairs:
        if (i, j) in seen_pairs:
            continue
        shared = _shared_indices(valid[i], valid[j])
        unresolved_zones.append({
            "kind": "unresolved_overlap_zone", "geometry": _geometry(valid[i], valid[j]),
            "unit_indices": [i, j], "anchor_indices": shared,
            "anchor_range": [shared[0], shared[-1]] if shared else None,
            "span_ticks": None, "boundary_candidate_disagreement": None,
            "nested_arrival_confrontations": [], "source": "computed_from_spans",
            "readings_preserved": True,
            "phrase_boundary": "not_established",
            "global_segmentation": "not_established"})
    unresolved_zones.sort(key=lambda z: (z["anchor_range"][0] if z["anchor_range"] else -1,
                                         z["unit_indices"]))

    sorted_indices = sorted(valid, key=lambda i: (valid[i]["start_index"],
                                                  valid[i]["end_index"], i))
    chains = []
    search = {"nodes": 0, "truncated_reason": None, "stop": False}

    def dfs(pos, chosen):
        if search["stop"]:
            return
        search["nodes"] += 1
        if search["nodes"] > max_search_nodes:
            search["truncated_reason"] = "truncated_search_budget"
            search["stop"] = True
            return
        if pos == len(sorted_indices):
            chosen_set = set(chosen)
            if all(u in chosen_set or any(u in conflict_with[c] for c in chosen)
                   for u in valid):
                chains.append(tuple(chosen))
                if len(chains) > max_partitions:
                    search["truncated_reason"] = "truncated_partition_budget"
                    search["stop"] = True
            return
        unit_index = sorted_indices[pos]
        can_include = all(unit_index not in conflict_with[c] for c in chosen)
        future_conflict = any(unit_index in conflict_with[f]
                              for f in sorted_indices[pos + 1:])
        if can_include:
            dfs(pos + 1, chosen + [unit_index])
            if search["stop"]:
                return
        can_exclude = (not can_include) or future_conflict
        if can_exclude:
            dfs(pos + 1, chosen)

    if valid:
        dfs(0, [])
    truncated_reason = search["truncated_reason"]
    chains = chains[:max_partitions]
    enumeration_status = "complete" if truncated_reason is None else truncated_reason

    def tick_at(index):
        tick = ticks[index] if 0 <= index < len(ticks) else None
        return tick

    def build_partition(partition_index, chain):
        segments_units = [valid[i] for i in chain]
        covered = sorted({k for u in segments_units
                          for k in range(u["start_index"], u["end_index"] + 1)})
        covered_set = set(covered)
        nested_competing = []
        segments = []
        for unit_index in chain:
            unit = valid[unit_index]
            nested_here, same_span_here = [], []
            for other_index, other in valid.items():
                if other_index == unit_index or other_index in chain:
                    continue
                if (other["start_index"] == unit["start_index"]
                        and other["end_index"] == unit["end_index"]):
                    same_span_here.append(other_index)
                    nested_competing.append({
                        "unit_index": other_index, "enclosing_unit_index": unit_index,
                        "relation": "same_span_competing",
                        "anchor_range": [other["start_index"], other["end_index"]],
                        "unit": _compact_unit(other_index, other)})
                elif unit["start_index"] <= other["start_index"] and other["end_index"] <= unit["end_index"]:
                    nested_here.append(other_index)
                    nested_competing.append({
                        "unit_index": other_index, "enclosing_unit_index": unit_index,
                        "relation": "strictly_nested_inside_segment",
                        "anchor_range": [other["start_index"], other["end_index"]],
                        "unit": _compact_unit(other_index, other)})
            segments.append(_segment_view(unit_index, unit, sorted(nested_here),
                                          sorted(same_span_here)))
        transitions = []
        shared_boundaries = []
        for left, right in zip(chain, chain[1:]):
            a, b = valid[left], valid[right]
            shared_anchor = a["end_index"] if a["end_index"] == b["start_index"] else None
            if shared_anchor is not None:
                shared_boundaries.append(shared_anchor)
            edges = [edge_view(k) for k in range(a["end_index"], b["start_index"])]
            beyond = beyond_status(edges, (left, right))
            tick_gap = None
            if _is_int(tick_at(a["end_index"])) and _is_int(tick_at(b["start_index"])):
                tick_gap = tick_at(b["start_index"]) - tick_at(a["end_index"])
            transitions.append({
                "from_unit_index": left, "to_unit_index": right,
                "shared_boundary_anchor_index": shared_anchor,
                "anchor_indices_between": list(range(a["end_index"] + 1, b["start_index"])),
                "anchor_gap_between_spans": (None if shared_anchor is not None
                                             else b["start_index"] - a["end_index"] - 1),
                "tick_gap_between_segment_anchors": tick_gap,
                "horizon_edges": edges,
                "temporal_ruptures_beyond_search_horizon": [
                    e for e in edges if e["status"] == "beyond_search_horizon"],
                "beyond_search_horizon": beyond,
                "phrase_boundary": "not_established",
                "global_segmentation": "not_established"})
        uncovered = []
        if horizon_count > 0:
            ranges = []
            for anchor in range(horizon_count):
                if anchor in covered_set:
                    continue
                if ranges and ranges[-1][1] == anchor - 1:
                    ranges[-1][1] = anchor
                else:
                    ranges.append([anchor, anchor])
            for lo, hi in ranges:
                prev_unit = next((i for i in reversed(chain)
                                  if valid[i]["end_index"] < lo), None)
                next_unit = next((i for i in chain
                                  if valid[i]["start_index"] > hi), None)
                if prev_unit is None:
                    position = "before_first_unit"
                elif next_unit is None:
                    position = "after_last_unit"
                else:
                    position = "between_units"
                edge_indices = []
                if lo > 0:
                    edge_indices.append(lo - 1)
                edge_indices.extend(range(lo, hi))
                if hi + 1 < horizon_count:
                    edge_indices.append(hi)
                edges = [edge_view(k) for k in sorted(set(edge_indices))]
                bounding = tuple(x for x in (prev_unit, next_unit) if x is not None)
                beyond = beyond_status(edges, bounding if len(bounding) == 2 else None)
                uncovered.append({
                    "kind": "uncovered_anchor_zone", "position": position,
                    "anchor_indices": list(range(lo, hi + 1)),
                    "anchor_range": [lo, hi],
                    "tick_range": ([tick_at(lo), tick_at(hi)]
                                   if _is_int(tick_at(lo)) and _is_int(tick_at(hi)) else None),
                    "bounding_unit_indices": [prev_unit, next_unit],
                    "horizon_edges": edges,
                    "temporal_ruptures_beyond_search_horizon": [
                        e for e in edges if e["status"] == "beyond_search_horizon"],
                    "beyond_search_horizon": beyond})
        excluded = []
        insertable = []
        for other_index in sorted(valid):
            if other_index in chain:
                continue
            conflicts = sorted(c for c in chain if other_index in conflict_with[c])
            if conflicts:
                geometries = []
                for c in conflicts:
                    pair = tuple(sorted((other_index, c)))
                    row = boundary_by_pair.get(pair)
                    geometries.append(row.get("geometry") if row else _geometry(valid[other_index], valid[c]))
                excluded.append({**_compact_unit(other_index, valid[other_index]),
                                 "conflicts_with_unit_indices": conflicts,
                                 "geometries": geometries})
            else:
                insertable.append(other_index)
        partition_unresolved = [
            deepcopy(z) for z in unresolved_zones
            if z["unit_indices"][0] in chain or z["unit_indices"][1] in chain]
        partition_span = None
        if segments_units and isinstance(segments_units[0].get("span_ticks"), (list, tuple)) \
                and isinstance(segments_units[-1].get("span_ticks"), (list, tuple)) \
                and len(segments_units[0]["span_ticks"]) == 2 \
                and len(segments_units[-1]["span_ticks"]) == 2:
            partition_span = [segments_units[0]["span_ticks"][0],
                              segments_units[-1]["span_ticks"][1]]
        return {"kind": "ush_candidate_partition", "partition_index": partition_index,
                "status": "candidate", "span_ticks": partition_span,
                "unit_indices": list(chain),
                "segments": segments,
                "covered_anchor_indices": covered,
                "uncovered_anchor_indices": sorted(set(range(horizon_count)) - covered_set)
                if horizon_count else [],
                "uncovered_anchor_zones": uncovered,
                "shared_boundary_anchor_indices": shared_boundaries,
                "segment_transitions": transitions,
                "excluded_conflicting_unit_indices": [e["unit_index"] for e in excluded],
                "excluded_conflicting_units": excluded,
                "insertable_not_included_unit_indices": insertable,
                "nested_competing_units": nested_competing,
                "unresolved_overlap_zones": partition_unresolved,
                "phrase_boundary": "not_established",
                "global_segmentation": "not_established",
                "modulation": "not_established", "closure": "not_established"}

    partitions = [build_partition(i, chain) for i, chain in enumerate(chains)]
    report = {**base, "anchor_count": horizon_count,
              "anchor_count_source": horizon_source,
              "anchor_ticks_known": sum(t is not None for t in ticks),
              "unlinked_edges_known": known_unlinked is not None or ppq is not None,
              "invalid_unit_indices": invalid,
              "search_nodes": search["nodes"],
              "enumeration_status": enumeration_status,
              "partitions": partitions, "partition_count": len(partitions),
              "unresolved_overlap_zones": unresolved_zones,
              "conflicting_unit_pairs": [
                  {"unit_indices": [i, j], "geometry": _geometry(valid[i], valid[j]),
                   "shared_anchor_indices": _shared_indices(valid[i], valid[j])}
                  for i, j in conflicting_pairs]}
    if not valid and horizon_count > 0:
        report["report_level_uncovered_anchor_zone"] = {
            "kind": "uncovered_anchor_zone", "position": "whole_report_horizon",
            "anchor_indices": list(range(horizon_count)),
            "anchor_range": [0, horizon_count - 1],
            "tick_range": ([tick_at(0), tick_at(horizon_count - 1)]
                           if _is_int(tick_at(0)) and _is_int(tick_at(horizon_count - 1)) else None),
            "beyond_search_horizon": beyond_status(
                [edge_view(k) for k in range(horizon_count - 1)])}
    return report
