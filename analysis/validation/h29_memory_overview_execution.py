"""H29 task t_32a76a3f: memory destinations linked to the harmonic overview.

Native read-only validation: runs ``analyse`` (the real engine, hence the real
detectors and ``harmonic_overview``) on the OLART-234 witnesses and on one
MIDI with no memory witness, then re-reads the emitted links. Asserts the
three acceptance criteria of the task without inventing counts:

- every supported memory query cites co-localised arrivals/regions or
  declares their absence, with distinct bases preserved;
- a historical memory witness is never an independent arrival (arrival
  chronology identical with/without the memory attachment);
- unsupported, right-censored and no-realizable-destination queries stay
  distinct in the summary.

Run from the repository root:
``python analysis/validation/h29_memory_overview_execution.py``
On success prints one JSON line per file plus a final summary line
(``status: complete``); on failure names the divergences and exits non-zero.
"""
from __future__ import annotations

import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
ANALYSIS = ROOT / "analysis"
if str(ANALYSIS) not in sys.path:
    sys.path.insert(0, str(ANALYSIS))

from anamu_analysis.engine import analyse
from anamu_analysis.harmonic_overview import harmonic_overview

FAILURES: list[str] = []


def fail(reason: str) -> None:
    FAILURES.append(reason)


def emit(obj: dict) -> None:
    print(json.dumps(obj, ensure_ascii=False, allow_nan=False, default=str), flush=True)


def blob_sha(raw: bytes) -> str:
    return hashlib.sha1(b"blob " + str(len(raw)).encode() + b"\0" + raw).hexdigest()


def verify_blob(rel_path: str, expected_sha: str) -> bool:
    raw = (ROOT / rel_path).read_bytes()
    actual = blob_sha(raw)
    if actual != expected_sha:
        fail(f"blob_mismatch:{rel_path}:{actual}!={expected_sha}")
        return False
    return True


def arrival_signature(overview: dict):
    """Chronology signature that must be untouched by the memory attachment."""
    return [(a["tick"], a["status"],
             tuple((c["pc"], c["mode"], tuple(c["bases"]),
                    tuple(c["formula_indices"]), tuple(c["region_indices"]))
                   for c in a["center_candidates"]))
            for a in overview["arrivals"]]


def check_file(rel_path: str, expected_blob: str | None,
               expected_queries: dict | None) -> dict:
    if expected_blob and not verify_blob(rel_path, expected_blob):
        return {"file": rel_path, "status": "echec", "reason": "blob_mismatch"}
    report = analyse(ROOT / rel_path, "gm1")
    overview = report["harmonic_overviews"][0]
    summary = report["summary"]["harmonic_overviews"][0]
    observations = report["observations"]
    memory_obs = [o for o in observations if o["kind"] == "memory_harmonic_destination"]
    links = overview.get("memory_destination_links") or []

    # Criterion 2: the memory attachment must not alter the chronology.
    stripped = harmonic_overview(
        [o for o in observations if o["kind"] != "memory_harmonic_destination"],
        report["features"]["end_tick"], report["features"]["ticks_per_quarter"])
    if arrival_signature(overview) != arrival_signature(stripped):
        fail(f"memory_attachment_changed_arrivals:{rel_path}")
    if len(overview["arrivals"]) != len({a["tick"] for a in overview["arrivals"]}):
        fail(f"duplicate_arrival_dates:{rel_path}")
    for link in links:
        if link.get("creates_arrival"):
            fail(f"link_creates_arrival:{rel_path}:{link['query_tick']}")
        for wit in link["historical_witnesses"]:
            if wit.get("creates_arrival"):
                fail(f"witness_creates_arrival:{rel_path}:{link['query_tick']}")
            if wit["link"] == "concordant_target_mode" and wit["arrival_index"] is None:
                fail(f"concordant_without_arrival:{rel_path}:{link['query_tick']}:{wit['tick']}")

    # Criterion 1: every supported query cites arrivals/regions or absence.
    for link in links:
        if not link["supported"]:
            continue
        if not link["historical_witnesses"]:
            fail(f"supported_without_witness:{rel_path}:{link['query_tick']}")
        for wit in link["historical_witnesses"] + ([link["retrospective_actual"]] if link["retrospective_actual"] else []):
            tick = wit["tick"]
            at_tick = [a for a in overview["arrivals"] if a["tick"] == tick]
            if wit["link"] == "absent_arrival_at_tick":
                if at_tick:
                    fail(f"absent_declared_but_arrival_exists:{rel_path}:{tick}")
            elif not at_tick:
                fail(f"link_without_co_localised_arrival:{rel_path}:{tick}:{wit['link']}")
            # Region indices cited must really point at this tick.
            for j in wit["region_indices_at_tick"]:
                if tick not in overview["region_comparisons"][j]["destination_ticks"]:
                    fail(f"region_link_wrong_tick:{rel_path}:{tick}:{j}")

    # Criterion 3: summary distinctions.
    counts = summary.get("memory_query_status_counts") or {}
    if summary.get("memory_query_count") != len(links):
        fail(f"summary_memory_query_count:{rel_path}")
    for key, status in (
            ("memory_supported_query_count", "supported"),
            ("memory_unsupported_query_count", "unsupported_no_memory_scope"),
            ("memory_right_censored_query_count", "right_censored"),
            ("memory_no_realizable_destination_query_count", "no_realizable_destination")):
        if summary.get(key) != counts.get(status, 0):
            fail(f"summary_{key}:{rel_path}:{summary.get(key)}!={counts.get(status, 0)}")
    if sum(counts.values()) != len(links):
        fail(f"summary_status_counts_sum:{rel_path}")

    row = {
        "file": rel_path,
        "memory_observations": len(memory_obs),
        "memory_links": len(links),
        "memory_status_counts": counts,
        "arrival_dates": len(overview["arrivals"]),
        "region_comparisons": len(overview["region_comparisons"]),
        "links": [{
            "query_tick": m["query_tick"], "context_groups": m["context_groups"],
            "dominant_root_pc": m["dominant_root_pc"],
            "expected_target_pc": m["expected_target_pc"], "status": m["status"],
            "historical": [{"tick": w["tick"], "modes": w["arrival_modes"], "link": w["link"],
                            "bases": w["bases"], "regions": w["region_indices_at_tick"]}
                           for w in m["historical_witnesses"]],
            "retrospective": ({"tick": m["retrospective_actual"]["tick"],
                               "modes": m["retrospective_actual"]["arrival_modes"],
                               "link": m["retrospective_actual"]["link"],
                               "bases": m["retrospective_actual"]["bases"],
                               "regions": m["retrospective_actual"]["region_indices_at_tick"]}
                              if m["retrospective_actual"] else None),
            "not_comparable": m["not_comparable_witness_count"],
            "target_arrivals": [(t["tick"], t["mode"]) for t in m["target_arrivals"]],
            "target_regions": m["target_region_indices"],
        } for m in links],
    }

    if expected_queries is not None:
        got = {(m["query_tick"], m["context_groups"]): m["status"] for m in links}
        if got != expected_queries:
            fail(f"expected_query_statuses:{rel_path}:{sorted(got.items())}"
                 f"!={sorted(expected_queries.items())}")
        row["expected_query_statuses"] = {f"{k[0]}@{k[1]}": v for k, v in sorted(expected_queries.items())}
    return row


def main() -> int:
    cases = [
        ("docs/courses/berklee-online/OLART-234/exemple.mid",
         "b09c0a7f89583904efbe81279de9be170f622ad0",
         {(12960, 2): "supported", (12960, 4): "supported",
          (20640, 2): "supported", (20640, 4): "supported"}),
        ("docs/courses/berklee-online/OLART-234/double-retour-chez-haydn.mid",
         "5bd0835d0a12fe51f9fc2e52a1548368dc42cccb", None),
        ("docs/courses/berklee-online/OLART-234/cadencer-sans-conclure.mid",
         "87448c2edcdd58508b2e5c509a8155a259decf68", None),
        # MIDI without any memory witness: no links, chronology unchanged.
        ("docs/courses/berklee-online/OLART-234/la-meme-ligne-devient-la-basse.mid",
         None, {}),
        # Right-censored + no realizable destination (all witnesses
        # not_comparable): the two statuses must stay distinct.
        ("docs/courses/udem/MTE-2316/exemple.mid",
         None, {(7200, 2): "no_realizable_destination"}),
    ]
    rows = []
    for rel_path, blob, expected in cases:
        row = check_file(rel_path, blob, expected)
        rows.append(row)
        emit(row)

    no_memory = rows[3] if len(rows) > 3 else {}
    if no_memory.get("memory_links") != 0 or no_memory.get("memory_observations") != 0:
        fail("no_memory_midi_produced_links")
    censored = rows[4] if len(rows) > 4 else {}
    if censored.get("memory_status_counts") != {"no_realizable_destination": 1}:
        fail(f"censored_case_statuses:{censored.get('memory_status_counts')}")

    ok = not FAILURES
    emit({
        "h29_memory_overview": {
            "status": "complete" if ok else "echec",
            "promoted_status": bool(ok),
            "files": [r["file"] for r in rows],
            "failures": FAILURES,
            "limits": [
                "Links are read-only co-locations by tick and expected target; "
                "historical witnesses and retrospective destinations never create "
                "arrivals, votes, or a global key.",
                "Concordance requires the same tick, the expected target pc and a "
                "shared arrival mode; same-target/other-mode and competing targets "
                "stay contested, and ticks absent from the chronology stay absent.",
                "Recent/long scopes and context lengths 2/4/8 repeat the same "
                "events; witnesses are deduplicated per query by (tick, keys).",
                "Metric declared policy is untouched; no centre is elected.",
                "Validation is a native musical run (analyse) on real MIDI, not a "
                "test suite.",
            ],
        }
    })
    if not ok:
        print("H29 memory-overview validation FAILED: " + "; ".join(FAILURES), file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
