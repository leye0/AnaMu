"""Tests du port d'operations : registre, decouverte, operations de reference."""

from __future__ import annotations

import pytest

from anamu.application.errors import ContractError, OperationNotFound
from anamu.application.model import Budget, RunStatus, Termination
from anamu.application.operations import (
    CancellationToken,
    OperationOutcome,
    OperationRegistry,
    OperationRequest,
    OperationSpec,
    default_registry,
)
from anamu.application.reference_ops import (
    DocumentSummaryOperation,
    ProposeVariantsOperation,
    TransposeFieldOperation,
    outcome_to_run_result,
    register_reference_operations,
)


def _payload():
    return {
        "document_id": "doc-1",
        "events": [
            {"id": "n1", "pitch": 60, "voice": "melody"},
            {"id": "n2", "pitch": 62, "voice": "melody"},
            {"id": "n3", "pitch": 64, "voice": "harmony"},
        ],
    }


def _request(operation_id="propose.variants", **params):
    return OperationRequest(
        run_id="run-1",
        project_id="p-1",
        revision_id="r-1",
        operation_id=operation_id,
        document_payload=_payload(),
        parameters=params,
        seed=42,
        budget=Budget(max_results=3, max_expansions=100),
    )


def test_registry_register_get_list_discover():
    registry = OperationRegistry()
    assert registry.list() == []
    register_reference_operations(registry)
    ids = [s.operation_id for s in registry.list()]
    assert "propose.variants" in ids
    assert "observe.document_summary" in ids
    only_propose = registry.list(mode="propose")
    assert [s.operation_id for s in only_propose] == ["propose.variants"]
    assert registry.list(domain="core")
    discovered = registry.discover()
    assert discovered["modes"]
    assert len(discovered["operations"]) == len(ids)
    with pytest.raises(OperationNotFound):
        registry.get("op.ghost")


def test_registry_rejects_bad_spec():
    registry = OperationRegistry()

    class Bad:
        spec = OperationSpec(
            operation_id="bad.op",
            version="1",
            domain="core",
            modes=("divertir",),
            summary="mode invalide",
        )

        def execute(self, request, token):
            return OperationOutcome()

    with pytest.raises(ContractError):
        registry.register(Bad())


def test_registry_rejects_unknown_mode_on_execute():
    registry = default_registry()
    request = OperationRequest(
        run_id="run-1",
        project_id="p-1",
        revision_id="r-1",
        operation_id="observe.document_summary",
        mode="propose",
        document_payload=_payload(),
    )
    with pytest.raises(ContractError):
        registry.execute("observe.document_summary", request, CancellationToken())


def test_document_summary_observation():
    outcome = DocumentSummaryOperation().execute(_request("observe.document_summary"), CancellationToken())
    assert outcome.termination is Termination.OBJECTIVE_SATISFIED
    obs = outcome.observations[0]
    assert obs.data["event_count"] == 3
    assert obs.data["voices"] == ["harmony", "melody"]
    assert obs.data["pitch_min"] == 60


def test_propose_variants_deterministic_with_seed():
    op = ProposeVariantsOperation()
    first = op.execute(_request(variant_count=3), CancellationToken())
    second = op.execute(_request(variant_count=3), CancellationToken())
    assert first.termination is Termination.OBJECTIVE_SATISFIED
    assert len(first.proposals) == 3
    deltas_a = [p.parameters["pitch_delta"] for p in first.proposals]
    deltas_b = [p.parameters["pitch_delta"] for p in second.proposals]
    assert deltas_a == deltas_b

    other = _request(variant_count=3)
    other = OperationRequest(
        run_id=other.run_id,
        project_id=other.project_id,
        revision_id=other.revision_id,
        operation_id=other.operation_id,
        document_payload=other.document_payload,
        parameters=other.parameters,
        seed=99,
        budget=other.budget,
    )
    deltas_c = [p.parameters["pitch_delta"] for p in op.execute(other, CancellationToken()).proposals]
    assert deltas_a != deltas_c


def test_propose_variants_respects_locks():
    request = OperationRequest(
        run_id="run-1",
        project_id="p-1",
        revision_id="r-1",
        operation_id="propose.variants",
        document_payload=_payload(),
        locks=({"target_ids": ["n1", "n2"], "effects": ["modify", "delete", "move"]},),
        parameters={"variant_count": 2},
        seed=7,
    )
    outcome = ProposeVariantsOperation().execute(request, CancellationToken())
    assert outcome.proposals
    for proposal in outcome.proposals:
        targets = [op.target_id for op in proposal.patch.ops]
        assert "n1" not in targets
        assert "n2" not in targets
        assert "n3" in targets


def test_propose_variants_budget_and_empty():
    request = OperationRequest(
        run_id="run-1",
        project_id="p-1",
        revision_id="r-1",
        operation_id="propose.variants",
        document_payload={"events": []},
        seed=1,
    )
    empty = ProposeVariantsOperation().execute(request, CancellationToken())
    assert empty.termination is Termination.MISSING_EVIDENCE
    assert "payload.events" in empty.missing_inputs

    tiny_budget = OperationRequest(
        run_id="run-2",
        project_id="p-1",
        revision_id="r-1",
        operation_id="propose.variants",
        document_payload=_payload(),
        parameters={"variant_count": 5},
        seed=3,
        budget=Budget(max_results=5, max_expansions=2),
    )
    out = ProposeVariantsOperation().execute(tiny_budget, CancellationToken())
    assert out.termination in (Termination.BUDGET_EXHAUSTED, Termination.OBJECTIVE_SATISFIED)
    assert out.expansions <= 2


def test_cancellation_keeps_partial_proposals():
    token = CancellationToken()
    token.cancel()
    outcome = ProposeVariantsOperation().execute(_request(variant_count=3), token)
    assert outcome.termination is Termination.CANCELLED
    assert outcome.proposals == ()


def test_transform_transpose_field_skips_locked():
    request = OperationRequest(
        run_id="run-1",
        project_id="p-1",
        revision_id="r-1",
        operation_id="transform.transpose_field",
        document_payload=_payload(),
        locks=({"target_ids": ["n1"], "effects": ["modify"]},),
        parameters={"field": "pitch", "delta": 5},
    )
    outcome = TransposeFieldOperation().execute(request, CancellationToken())
    assert outcome.proposals
    ops = outcome.proposals[0].patch.ops
    assert [op.target_id for op in ops] == ["n2", "n3"]
    assert all(op.fields["pitch"] in (67, 69) for op in ops)


def test_outcome_to_run_result_status_mapping():
    request = _request()
    completed = outcome_to_run_result(
        request, ProposeVariantsOperation().execute(request, CancellationToken()), run_id="run-9"
    )
    assert completed.status is RunStatus.COMPLETED
    assert completed.termination is Termination.OBJECTIVE_SATISFIED
    assert completed.reproducibility.seed == 42

    token = CancellationToken()
    token.cancel()
    cancelled = outcome_to_run_result(
        request, ProposeVariantsOperation().execute(request, token), run_id="run-10"
    )
    assert cancelled.status is RunStatus.CANCELLED
    assert cancelled.termination is Termination.CANCELLED
