"""H29 task t_1e88136a: motif harmonic pairs localised against partitions/regions.

Native read-only validation: runs ``analyse`` (the real engine, hence the real
detectors and ``harmonic_overview``) on real MIDI witnesses, then re-reads the
emitted ``motif_pair_localizations`` and recomputes every localisation status
independently from the source spans, candidate boundary ticks and region
support spans. Asserts the three acceptance criteria without inventing counts:

- every observed motif pair is localised, side by side, against every
  partition alternative and every region comparison, citing its source notes,
  context slices and pair slices;
- a real occurrence crossing a candidate boundary (OCWPR-366) is reported as
  crossing, invalidating neither the partition nor the motif, and the motif
  attachment leaves arrivals/partitions identical to a motif-stripped run;
- a no-pair witness (OLART-234) and a budget-blocked observation shape abstain
  explicitly (``no_motif_pair`` / ``budget_exceeded``), never as a silent zero,
  with the same distinctions carried in the summary counts.

Run from the repository root:
``python analysis/validation/h29_motif_overview_execution.py``
On success prints one JSON line per file plus a final summary line
(``status: complete``); on failure names the divergences and exits non-zero.
"""
from __future__ import annotations

import hashlib
import json
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
ANALYSIS = ROOT / "analysis"
if str(ANALYSIS) not in sys.path:
    sys.path.insert(0, str(ANALYSIS))

from anamu_analysis.engine import analyse
from anamu_analysis.harmonic_overview import harmonic_overview

FAILURES: list[str] = []
MOTIF_KINDS = ("motif_harmonic_context", "notated_motif_harmonic_context")


def fail(reason: str) -> None:
    FAILURES.append(reason)


def emit(obj: dict) -> None:
    print(json.dumps(obj, ensure_ascii=False, allow_nan=False, default=str), flush=True)


def verify_blob(rel_path: str, expected_sha: str) -> bool:
    raw = (ROOT / rel_path).read_bytes()
    actual = hashlib.sha1(b"blob " + str(len(raw)).encode() + b"\0" + raw).hexdigest()
    if actual != expected_sha:
        fail(f"blob_mismatch:{rel_path}:{actual}!={expected_sha}")
        return False
    return True


def partition_signature(overview: dict):
    # Boundary ticks and policies only: stripping motif observations shifts
    # the observation indices of later observations, which is expected.
    return [tuple((tuple(a["boundary_ticks"]), tuple(a["policies"]))
                  for a in p["alternatives"])
            for p in overview["partition_alternatives"]]


def arrival_signature(overview: dict):
    return [(a["tick"], a["status"],
             tuple((c["pc"], c["mode"], tuple(c["bases"]))
                   for c in a["center_candidates"]))
            for a in overview["arrivals"]]


def expected_partition_status(span, bounds):
    s, e = span
    crossed = [b for b in sorted(set(bounds)) if s < b < e]
    return ("crossing" if crossed else "contained"), crossed


def expected_region_status(span, support):
    s, e = span
    rs, re_ = support
    if rs <= s and e <= re_:
        return "contained"
    if s < re_ and rs < e:
        return "crossing_region_boundary"
    return "absent"


def check_file(rel_path: str, expected_blob: str) -> dict:
    if not verify_blob(rel_path, expected_blob):
        return {"file": rel_path, "status": "echec", "reason": "blob_mismatch"}
    report = analyse(ROOT / rel_path, "gm1")
    overview = report["harmonic_overviews"][0]
    summary = report["summary"]["harmonic_overviews"][0]
    observations = report["observations"]
    motif_obs = [o for o in observations if o["kind"] in MOTIF_KINDS]
    links = overview.get("motif_pair_localizations") or []
    partitions = overview["partition_alternatives"]
    flat = [(pi, ai, a) for pi, p in enumerate(partitions)
            for ai, a in enumerate(p["alternatives"])]
    regions = overview["region_comparisons"]

    # The read-only attachment must not alter arrivals or partitions.
    stripped = harmonic_overview(
        [o for o in observations if o["kind"] not in MOTIF_KINDS],
        report["features"]["end_tick"], report["features"]["ticks_per_quarter"])
    if arrival_signature(overview) != arrival_signature(stripped):
        fail(f"motif_attachment_changed_arrivals:{rel_path}")
    if partition_signature(overview) != partition_signature(stripped):
        fail(f"motif_attachment_changed_partitions:{rel_path}")

    by_obs_index = {m["observation_index"]: m for m in links}
    crossing_examples = []
    region_examples = []
    for idx, obs in enumerate(observations):
        if obs["kind"] not in MOTIF_KINDS:
            continue
        link = by_obs_index.get(idx)
        if link is None:
            fail(f"motif_observation_without_link:{rel_path}:{idx}")
            continue
        if link.get("creates_arrival") or link.get("asserts_phrase_function"):
            fail(f"motif_link_promotes:{rel_path}:{idx}")
        observed = obs["observed"]
        if observed.get("status") == "blocked":
            if link["status"] != "budget_exceeded" or link.get("pair_count") is not None:
                fail(f"blocked_not_abstained:{rel_path}:{idx}:{link['status']}")
            continue
        source_pairs = []
        source_contexts = {}
        for cand in obs.get("candidate_interpretations") or []:
            source_pairs.extend(cand.get("pairs") or [])
            for ctx in cand.get("contexts") or []:
                source_contexts[ctx["context_index"]] = ctx
        if not source_pairs:
            # No observed pair: explicit abstention, never a silent zero.
            if link["status"] != "no_motif_pair" or link["pairs"] or link["occurrences"]:
                fail(f"no_pair_not_abstained:{rel_path}:{idx}:{link['status']}")
            continue
        if link["status"] != "observed":
            fail(f"observed_pairs_not_localised:{rel_path}:{idx}:{link['status']}")
            continue
        if len(link["pairs"]) != len(source_pairs):
            fail(f"pair_count_mismatch:{rel_path}:{idx}:{len(link['pairs'])}!={len(source_pairs)}")
        occ_by_context = {o["context_index"]: o for o in link["occurrences"]}
        if set(occ_by_context) != set(source_contexts):
            fail(f"occurrence_contexts_mismatch:{rel_path}:{idx}")
        # Criterion 1+2: recompute every localisation from the source spans.
        for occ in link["occurrences"]:
            ctx = source_contexts.get(occ["context_index"]) or {}
            if occ["note_id"] != ctx.get("note_id") or occ["span_ticks"] != ctx.get("span_ticks"):
                fail(f"occurrence_ref_mismatch:{rel_path}:{idx}:{occ['context_index']}")
            if len(occ["slices"]) != len(ctx.get("slices") or []):
                fail(f"occurrence_slice_refs_missing:{rel_path}:{idx}:{occ['context_index']}")
            for si, sl in enumerate(occ["slices"]):
                src = (ctx.get("slices") or [])[si]
                if (sl["span_ticks"] != src.get("span_ticks")
                        or sl["status"] != src.get("status")
                        or sl["frame_index"] != src.get("frame_index")):
                    fail(f"occurrence_slice_mismatch:{rel_path}:{idx}:{occ['context_index']}:{si}")
                if src.get("status") == "observed" and sl["background_note_ids"] != src.get("background_note_ids"):
                    fail(f"occurrence_background_missing:{rel_path}:{idx}:{occ['context_index']}:{si}")
            if len(occ["partition_localisations"]) != len(flat):
                fail(f"partition_localisation_count:{rel_path}:{idx}:{occ['context_index']}")
            for loc in occ["partition_localisations"]:
                alt = partitions[loc["partition_index"]]["alternatives"][loc["alternative_index"]]
                want, crossed = expected_partition_status(occ["span_ticks"], alt["boundary_ticks"])
                if loc["status"] != want or loc["crossed_boundary_ticks"] != crossed:
                    fail(f"partition_status_wrong:{rel_path}:{idx}:{occ['context_index']}:"
                         f"{loc['status']}!={want}")
                if loc["invalidates_partition"] or loc["invalidates_motif"]:
                    fail(f"partition_crossing_invalidates:{rel_path}:{idx}:{occ['context_index']}")
                if want == "crossing" and len(crossing_examples) < 3:
                    crossing_examples.append({"span_ticks": occ["span_ticks"],
                                              "crossed_boundary_ticks": crossed,
                                              "note_id": occ["note_id"]})
            if len(occ["region_localisations"]) != len(regions):
                fail(f"region_localisation_count:{rel_path}:{idx}:{occ['context_index']}")
            for loc in occ["region_localisations"]:
                want = expected_region_status(occ["span_ticks"],
                                              regions[loc["region_index"]]["support_span_ticks"])
                if loc["status"] != want:
                    fail(f"region_status_wrong:{rel_path}:{idx}:{occ['context_index']}:"
                         f"{loc['status']}!={want}")
                if want == "contained" and len(region_examples) < 3:
                    region_examples.append({"span_ticks": occ["span_ticks"],
                                            "region_index": loc["region_index"],
                                            "support_span_ticks": loc["support_span_ticks"]})
        source_by_index = {p["pair_index"]: p for p in source_pairs}
        for pair in link["pairs"]:
            src = source_by_index.get(pair["pair_index"])
            if src is None or pair["note_ids"] != src["note_ids"] \
                    or pair["context_indices"] != src["context_indices"] \
                    or pair["slices"] != src["slices"] \
                    or pair["destination_state"] != src["destination_state"]:
                fail(f"pair_ref_mismatch:{rel_path}:{idx}:{pair['pair_index']}")
            if pair["invalidates_partition"] or pair["invalidates_motif"] \
                    or pair["asserts_phrase_function"]:
                fail(f"pair_promotes_or_invalidates:{rel_path}:{idx}:{pair['pair_index']}")
            for side, ci in enumerate(pair["context_indices"]):
                if pair["span_ticks"][side] != occ_by_context[ci]["span_ticks"]:
                    fail(f"pair_span_mismatch:{rel_path}:{idx}:{pair['pair_index']}:{side}")

    # Criterion 3: summary distinctions, complementary with the links.
    counts = summary.get("motif_query_status_counts") or {}
    if summary.get("motif_query_count") != len(links):
        fail(f"summary_motif_query_count:{rel_path}")
    if dict(Counter(m["status"] for m in links)) != counts:
        fail(f"summary_motif_status_counts:{rel_path}:{counts}")
    all_pairs = [p for m in links for p in m["pairs"]]
    all_occs = [o for m in links for o in m["occurrences"]]
    if summary.get("motif_pair_count") != len(all_pairs):
        fail(f"summary_motif_pair_count:{rel_path}")
    if summary.get("motif_occurrence_count") != len(all_occs):
        fail(f"summary_motif_occurrence_count:{rel_path}")

    return {
        "file": rel_path,
        "motif_observations": len(motif_obs),
        "motif_status_counts": counts,
        "motif_pairs": len(all_pairs),
        "motif_occurrences": len(all_occs),
        "partitions": [(sorted(a["boundary_ticks"])) for _, _, a in flat],
        "region_supports": [r["support_span_ticks"] for r in regions],
        "crossing_partition_occurrences": sum(
            1 for o in all_occs if o["partition_status"] == "crossing_some_alternative"),
        "crossing_examples": crossing_examples,
        "contained_region_occurrences": sum(
            1 for o in all_occs if o["region_status"] == "contained_in_some_region"),
        "absent_region_occurrences": sum(
            1 for o in all_occs if o["region_status"] == "absent_from_all_regions"),
        "region_examples": region_examples,
        "unavailable_slices": sum(o["unavailable_slice_count"] for o in all_occs),
    }


def check_budget_shape() -> dict:
    """Exact blocked shape emitted by motif_harmonic_context.blocked()."""
    blocked_obs = {
        "detector": "motif_family_context", "kind": "motif_harmonic_context",
        "observed": {"status": "blocked", "reason": "pair_budget",
                     "source": "family", "source_status": "observed",
                     "max_pairs": 60000, "max_links": 120000, "max_slices": 200000},
        "candidate_interpretations": [],
    }
    overview = harmonic_overview([blocked_obs], 4800, 480)
    link = (overview.get("motif_pair_localizations") or [{}])[0]
    summary_counts = dict(overview.get("motif_query_status_counts") or {})
    if link.get("status") != "budget_exceeded" or link.get("reason") != "pair_budget" \
            or link.get("pair_count") is not None or link.get("pairs"):
        fail(f"budget_shape_not_abstained:{link}")
    if summary_counts != {"budget_exceeded": 1}:
        fail(f"budget_shape_summary_counts:{summary_counts}")
    unavailable_obs = {
        "detector": "motif_family_context", "kind": "motif_harmonic_context",
        "observed": {"status": "unavailable_source", "source": "family"},
        "candidate_interpretations": [],
    }
    overview2 = harmonic_overview([unavailable_obs], 4800, 480)
    link2 = (overview2.get("motif_pair_localizations") or [{}])[0]
    if link2.get("status") != "context_unavailable":
        fail(f"unavailable_shape_not_abstained:{link2}")
    return {"status_counts": summary_counts,
            "budget_status": link.get("status"), "budget_reason": link.get("reason"),
            "unavailable_status": link2.get("status")}


def main() -> int:
    cases = [
        # Motif witness: partitions with candidate boundaries, no region.
        ("docs/courses/berklee-online/OLART-233/exemple.mid",
         "0bd4530a22fa13ff8389145f37cc38eff250952c"),
        # Motif witness: a real occurrence gate crosses boundary tick 14400.
        ("docs/courses/berklee-online/OCWPR-366/exemple.mid",
         "9747c4bc404c3adcf9c82325c0dd89aaf2cfd416"),
        # Motif witness with region comparisons (contained + absent sides).
        ("docs/courses/berklee-online/OCOMP-367/exemple.mid",
         "5697111c8b7630c99530f61c8b3738b22d123e59"),
        # No motif pair at all: every query abstains as no_motif_pair.
        ("docs/courses/berklee-online/OLART-234/la-meme-ligne-devient-la-basse.mid",
         "42e1d68190c190207efd08cd021e731f5e4af91e"),
    ]
    rows = []
    for rel_path, blob in cases:
        row = check_file(rel_path, blob)
        rows.append(row)
        emit(row)
    budget = check_budget_shape()
    emit({"budget_shape": budget})

    olart233 = rows[0] if len(rows) > 0 else {}
    if not olart233.get("motif_pairs"):
        fail("olart233_without_motif_pairs")
    crossing = rows[1] if len(rows) > 1 else {}
    if not crossing.get("crossing_partition_occurrences"):
        fail(f"ocwpr366_without_crossing:{crossing}")
    if not any(14400 in ex["crossed_boundary_ticks"] for ex in crossing.get("crossing_examples", [])):
        fail(f"ocwpr366_crossing_boundary_not_14400:{crossing.get('crossing_examples')}")
    regions_row = rows[2] if len(rows) > 2 else {}
    if not regions_row.get("contained_region_occurrences"):
        fail(f"ocomp367_without_contained_region:{regions_row}")
    if not regions_row.get("absent_region_occurrences"):
        fail(f"ocomp367_without_absent_region:{regions_row}")
    no_pair = rows[3] if len(rows) > 3 else {}
    if no_pair.get("motif_pairs") != 0 or no_pair.get("motif_status_counts") != {"no_motif_pair": 3}:
        fail(f"no_pair_witness_statuses:{no_pair.get('motif_status_counts')}")

    ok = not FAILURES
    emit({
        "h29_motif_overview": {
            "status": "complete" if ok else "echec",
            "promoted_status": bool(ok),
            "files": [r["file"] for r in rows],
            "failures": FAILURES,
            "limits": [
                "Localisations are read-only temporal co-locations against "
                "candidate boundary ticks and region support spans already "
                "observed; segment indices assert no phrase function.",
                "Crossing a candidate boundary is reported as crossing and "
                "invalidates neither the partition alternative nor the motif pair.",
                "Arrival candidates and contrapuntal candidates inside motif "
                "contexts are preserved references, never promoted to arrivals.",
                "Budget-blocked, unavailable and no-pair motif queries stay "
                "distinct (budget_exceeded/context_unavailable/no_motif_pair) "
                "and are never emitted as a silent zero.",
                "Validation is a native musical run (analyse) on real MIDI, "
                "plus the exact blocked observation shape emitted by "
                "compare_motif_harmony; not a test suite.",
            ],
        }
    })
    if not ok:
        print("H29 motif-overview validation FAILED: " + "; ".join(FAILURES), file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
