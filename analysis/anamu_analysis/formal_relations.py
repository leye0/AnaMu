"""Relations between independent descriptions of musical spans."""
from collections import defaultdict
from .pitch_class_relations import collection_memberships


def attack_profile(attacks, origin):
    """Relative attack groups with literal pitch multiplicity, without note pairing."""
    groups = defaultdict(list)
    for tick, key in attacks:
        groups[tick-origin].append(key)
    return tuple((tick, tuple(sorted(keys))) for tick, keys in sorted(groups.items()))


def collection_labels(pcs):
    return [{"family": m["family"], "pitch_classes": m["collection"]}
            for m in collection_memberships(pcs)
            if m["complete"] and m["family"] in ("whole_tone", "major_pentatonic")]


def runs(values):
    result = []
    for i, value in enumerate(values):
        if result and result[-1]["value"] == value:
            result[-1]["end_index_exclusive"] = i+1
        else:
            result.append({"start_index": i, "end_index_exclusive": i+1, "value": value})
    return result


def describe_spans(profiles):
    """Compare collections, exact pitch/attack patterns and attack rhythms separately."""
    collections = [tuple(sorted({k%12 for _, keys in p for k in keys})) for p in profiles]
    rhythms = [tuple(tick for tick, _ in p) for p in profiles]
    bass_attacks = [min(p[0][1]) if p and p[0][0] == 0 else None for p in profiles]
    axes = {"collection": runs(collections), "attack_pattern": runs(profiles),
            "attack_rhythm": runs(rhythms), "lowest_initial_attack": runs(bass_attacks)}
    collection_at = {i: run for run in axes["collection"]
                     for i in range(run["start_index"], run["end_index_exclusive"])}
    past = defaultdict(list)
    returns = []
    for pattern in axes["attack_pattern"]:
        i, value = pattern["start_index"], pattern["value"]
        prior = past[value]
        if prior and len(value) >= 3 and len(collections[i]) > 1:
            j = prior[-1]["start_index"]
            old, new = collection_at[j], collection_at[i]
            if old["start_index"] != new["start_index"] and old["value"] == new["value"]:
                return_at = new["start_index"]
                returns.append({"relation": "staggered_collection_and_pattern_return" if return_at < i else "coincident_collection_and_pattern_return",
                                "reference_pattern_index": j, "reference_collection_index": old["start_index"],
                                "collection_return_index": return_at, "pattern_return_index": i,
                                "delay_in_spans": i-return_at,
                                "pitch_classes": list(new["value"]),
                                "collection_labels": collection_labels(new["value"])})
        past[value].append(pattern)
    return axes, returns


def _canonical_axis_value(axis, value):
    if axis == "collection":
        return tuple(sorted(value))
    if axis == "attack_rhythm":
        return tuple(value)
    if axis == "attack_pattern":
        return tuple((tick, tuple(sorted(keys))) for tick, keys in value)
    return value


def _plain_axis_value(axis, value):
    if axis == "attack_pattern":
        return [[tick, list(keys)] for tick, keys in value]
    if isinstance(value, tuple):
        return list(value)
    return value


def confront_development_plan(axes, returns, hypotheses=None, *, span_ticks=None):
    """Test caller-declared analytic hypotheses against observed formal axes.

    ``hypotheses`` is a caller intention to be tested, never a boundary and
    never evidence about the piece: it may declare per-span axis expectations
    (``{"axes": {"collection": [{"span_index": i, "value": [...]}, ...], ...}}``
    over the ``collection``/``attack_pattern``/``attack_rhythm``/
    ``lowest_initial_attack`` axes produced by :func:`describe_spans`) and
    expected pattern returns (``pattern_return_span_indices`` to keep present,
    ``forbidden_pattern_return_span_indices`` to keep absent). Each
    contradiction yields one contextualized objection naming the axis or
    return, the span index and ticks, the hypothesized value, the observed
    value and the covering run or return relation. Absence of hypotheses
    contradicts nothing. No form is asserted: ``asserted_form`` stays None,
    because motif material alone does not prove a section or a return's
    formal role.
    """
    if hypotheses is None:
        hypotheses = {}
    if not isinstance(hypotheses, dict):
        return {"status": "contradiction",
                "objections": [{"kind": "invalid_hypotheses", "source": "analytic_hypothesis",
                                "message": f"hypotheses {hypotheses!r} are not a mapping",
                                "axis": None, "span_index": None, "span_ticks": None,
                                "expected_hypothesis": hypotheses, "observed": None}],
                "asserted_form": None, "hypotheses_status": "tested_not_assumed"}
    objections = []

    def span_tick(index):
        return list(span_ticks[index]) if span_ticks and 0 <= index < len(span_ticks) else None

    def objection(kind, message, **context):
        objections.append(dict(kind=kind, source="analytic_hypothesis", message=message, **context))

    for axis, expectations in (hypotheses.get("axes") or {}).items():
        if axis not in axes:
            objection("unknown_axis_hypothesis",
                      f"hypothesis axis {axis!r} is not an observed formal axis",
                      axis=axis, expected_hypothesis=expectations, observed=None)
            continue
        for expectation in expectations or ():
            if not isinstance(expectation, dict) or not isinstance(expectation.get("span_index"), int) \
                    or "value" not in expectation:
                objection("invalid_axis_hypothesis",
                          f"malformed {axis} expectation {expectation!r}",
                          axis=axis, span_index=None, span_ticks=None,
                          expected_hypothesis=expectation, observed=None)
                continue
            index = expectation["span_index"]
            run = next((r for r in axes[axis]
                        if r["start_index"] <= index < r["end_index_exclusive"]), None)
            if run is None:
                objection("hypothesis_span_out_of_range",
                          f"{axis} hypothesis targets span {index}, outside the observed spans",
                          axis=axis, span_index=index, span_ticks=span_tick(index),
                          expected_hypothesis=_plain_axis_value(
                              axis, _canonical_axis_value(axis, expectation["value"])),
                          observed=None)
                continue
            expected = _canonical_axis_value(axis, expectation["value"])
            observed = _canonical_axis_value(axis, run["value"])
            if observed != expected:
                objection("axis_expectation_contradicted",
                          f"{axis} at span {index} is {_plain_axis_value(axis, observed)}, "
                          f"not the hypothesized {_plain_axis_value(axis, expected)}",
                          axis=axis, span_index=index, span_ticks=span_tick(index),
                          expected_hypothesis=_plain_axis_value(axis, expected),
                          observed=_plain_axis_value(axis, observed),
                          run={"start_index": run["start_index"],
                               "end_index_exclusive": run["end_index_exclusive"]})
    present = {r["pattern_return_index"] for r in returns}
    for index in hypotheses.get("pattern_return_span_indices") or ():
        if index not in present:
            objection("pattern_return_absent",
                      f"hypothesized pattern return at span {index} is absent from the formal observations",
                      axis="pattern_return", span_index=index, span_ticks=span_tick(index),
                      expected_hypothesis=index, observed=sorted(present))
    for index in hypotheses.get("forbidden_pattern_return_span_indices") or ():
        if index in present:
            found = next(r for r in returns if r["pattern_return_index"] == index)
            objection("pattern_return_present_forbidden",
                      f"pattern return at span {index} occurs although the hypothesis forbids it there",
                      axis="pattern_return", span_index=index, span_ticks=span_tick(index),
                      expected_hypothesis=None, observed=found.get("relation"))
    return {"status": "contradiction" if objections else "no_contradiction",
            "objections": objections, "asserted_form": None,
            "hypotheses_status": "tested_not_assumed"}
