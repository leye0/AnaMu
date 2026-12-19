"""Integration verticale C09 : contrat d'operations et adaptateurs de parcours."""

from __future__ import annotations

import pytest

from anamu.application.errors import OperationNotFound, ValidationFailed
from anamu.application.ids import new_id
from anamu.application.model import (
    Budget,
    MusicalDocument,
    Revision,
    RunResult,
    RunStatus,
    Termination,
)
from anamu.integration.operations import register_reference_operations
from anamu.integration.ports import (
    OperationContext,
    OperationRegistry,
    OperationSpec,
    default_registry,
)


def _revision(events: list[dict] | None = None) -> Revision:
    payload = {"document_id": new_id("command"), "events": events or []}
    return Revision(
        revision_id=new_id("revision"),
        project_id=new_id("project"),
        document=MusicalDocument(payload=payload),
    )


def _spec(operation_id: str = "c03.test_op", **kwargs) -> OperationSpec:
    defaults = {
        "operation_id": operation_id,
        "version": "1.0.0",
        "objective": "operation de test",
        "handler": lambda ctx: RunResult(
            run_id=new_id("run"),
            base_revision_id=ctx.revision.revision_id,
            status=RunStatus.COMPLETED,
            termination=Termination.OBJECTIVE_SATISFIED,
            operation_id=operation_id,
        ),
        "domains": ("harmony",),
        "capabilities": ("evaluate",),
        "family": "evaluate",
        "owner": "C03",
    }
    defaults.update(kwargs)
    return OperationSpec(**defaults)


# --------------------------------------------------------------------------- #
# Specification
# --------------------------------------------------------------------------- #


def test_spec_rejects_bad_identifiers_and_missing_fields():
    with pytest.raises(ValidationFailed):
        _spec(operation_id="sans-domaine")
    with pytest.raises(ValidationFailed):
        _spec(version="")
    with pytest.raises(ValidationFailed):
        _spec(objective="")
    with pytest.raises(ValidationFailed):
        _spec(domains=())
    with pytest.raises(ValidationFailed):
        _spec(family="inconnue")
    with pytest.raises(ValidationFailed):
        _spec(handler="pas-une-fonction")


def test_spec_is_serialisable():
    spec = _spec()
    data = spec.to_dict()
    assert data["operation_id"] == "c03.test_op"
    assert data["owner"] == "C03"
    assert data["placeholder"] is False
    assert data["domains"] == ["harmony"]


# --------------------------------------------------------------------------- #
# Registre
# --------------------------------------------------------------------------- #


def test_register_get_and_duplicate():
    registry = default_registry()
    registry.register(_spec())
    assert registry.has("c03.test_op")
    assert registry.get("c03.test_op").version == "1.0.0"
    with pytest.raises(ValidationFailed):
        registry.register(_spec())
    registry.register(_spec(version="2.0.0"), replace=True)
    assert registry.get("c03.test_op").version == "2.0.0"


def test_operation_absente_leve_operation_not_found():
    registry = default_registry()
    with pytest.raises(OperationNotFound) as excinfo:
        registry.get("c03.absente")
    assert excinfo.value.code == "operation_not_found"
    assert excinfo.value.http_status == 404


def test_unregister_et_decouverte_par_domaine_capacite():
    registry = default_registry()
    registry.register(_spec())
    registry.register(
        _spec(
            operation_id="c04.motif",
            domains=("material",),
            capabilities=("transform",),
            family="transform",
            owner="C04",
            placeholder=True,
        )
    )
    assert [s.operation_id for s in registry.list(domain="material")] == ["c04.motif"]
    assert [s.operation_id for s in registry.list(capability="evaluate")] == ["c03.test_op"]
    assert [s.operation_id for s in registry.list(include_placeholders=False)] == ["c03.test_op"]
    assert registry.domains() == ["harmony", "material"]
    assert registry.capabilities() == ["evaluate", "transform"]
    registry.unregister("c04.motif")
    assert not registry.has("c04.motif")
    with pytest.raises(OperationNotFound):
        registry.unregister("c04.motif")


def test_describe_public_catalogue():
    registry = OperationRegistry(engine_version="9.9.9")
    registry.register(_spec())
    data = registry.describe()
    assert data["engine_version"] == "9.9.9"
    assert data["count"] == 1
    assert data["operations"][0]["operation_id"] == "c03.test_op"
    assert data["domains"] == ["harmony"]


# --------------------------------------------------------------------------- #
# Execution et bornes
# --------------------------------------------------------------------------- #


def test_run_remplit_les_champs_de_reproductibilite():
    registry = default_registry()
    registry.register(_spec())
    revision = _revision()
    context = OperationContext(
        revision=revision, seed=7, knowledge_fingerprint="fp-1", principal="test"
    )
    result = registry.run("c03.test_op", context)
    assert result.status is RunStatus.COMPLETED
    assert result.operation_id == "c03.test_op"
    assert result.base_revision_id == revision.revision_id
    assert result.run_id.startswith("run-")
    assert result.reproducibility.seed == 7
    assert result.reproducibility.knowledge_fingerprint == "fp-1"
    assert result.reproducibility.operation_version == "c03.test_op@1.0.0"
    assert result.created_at and result.updated_at


def test_run_converted_les_erreurs_systeme_en_run_result():
    def boom(ctx: OperationContext) -> RunResult:
        raise RuntimeError("panne")

    registry = default_registry()
    registry.register(_spec(handler=boom))
    result = registry.run("c03.test_op", OperationContext(revision=_revision()))
    assert result.status is RunStatus.FAILED
    assert result.termination is Termination.ERROR
    assert "RuntimeError: panne" in result.errors[0]


def test_run_rejet_du_type_de_retour():
    registry = default_registry()
    registry.register(_spec(handler=lambda ctx: {"pas": "un RunResult"}))
    result = registry.run("c03.test_op", OperationContext(revision=_revision()))
    assert result.status is RunStatus.FAILED
    assert "RunResult" in result.errors[0]


def test_run_laisse_passer_les_erreurs_de_contrat():
    def contract(ctx: OperationContext) -> RunResult:
        raise ValidationFailed("contrat invalide")

    registry = default_registry()
    registry.register(_spec(handler=contract))
    with pytest.raises(ValidationFailed):
        registry.run("c03.test_op", OperationContext(revision=_revision()))


def test_budget_max_results_tronque_en_partiel():
    proposals = _proposals(3, _revision())
    registry = default_registry()
    registry.register(_spec(handler=lambda ctx: _completed_with(proposals)))
    result = registry.run(
        "c03.test_op",
        OperationContext(revision=_revision(), budget=Budget(max_results=2)),
    )
    assert len(result.proposals) == 2
    assert result.status is RunStatus.PARTIAL
    assert any("max_results" in limit for limit in result.limits)


def test_budget_duree_force_timeout_partiel():
    import time

    registry = default_registry()
    registry.register(_spec(handler=lambda ctx: (time.sleep(0.01), _completed_with(()))[1]))
    result = registry.run(
        "c03.test_op",
        OperationContext(revision=_revision(), budget=Budget(max_duration_ms=0)),
    )
    assert result.status is RunStatus.PARTIAL
    assert result.termination is Termination.TIMEOUT
    assert any("max_duration_ms" in limit for limit in result.limits)


# --------------------------------------------------------------------------- #
# Adaptateurs de parcours
# --------------------------------------------------------------------------- #


def test_propose_update_contractuel():
    registry = register_reference_operations(default_registry())
    revision = _revision([{"id": "e1", "pitch": 60, "voice": "melody"}])
    bloquee = registry.run(
        "c09.propose_update", OperationContext(revision=revision, params={})
    )
    assert bloquee.status is RunStatus.BLOCKED
    assert bloquee.termination is Termination.MISSING_EVIDENCE
    assert bloquee.missing_inputs == ("target_id", "fields")

    result = registry.run(
        "c09.propose_update",
        OperationContext(revision=revision, params={"target_id": "e1", "fields": {"pitch": 61}}),
    )
    assert result.status is RunStatus.COMPLETED
    op = result.proposals[0].patch.ops[0]
    assert op.action == "update"
    assert op.target_id == "e1"
    assert op.to_dict()["fields"]["pitch"] == 61


def test_adaptateurs_enregistres_et_marques_placeholder():
    registry = register_reference_operations(default_registry())
    specs = registry.list(domain="integration")
    assert {s.operation_id for s in specs} == {
        "c09.observe_document",
        "c09.propose_event",
        "c09.propose_update",
    }
    assert all(s.placeholder for s in specs)
    assert all(s.owner == "C09" for s in specs)


def test_observe_document_structurel():
    registry = register_reference_operations(default_registry())
    revision = _revision(
        [
            {"id": "e1", "pitch": 60, "voice": "melody"},
            {"id": "e2", "pitch": 64, "voice": "bass"},
        ]
    )
    result = registry.run("c09.observe_document", OperationContext(revision=revision))
    assert result.status is RunStatus.COMPLETED
    assert len(result.observations) == 1
    data = result.observations[0].data
    assert data["event_count"] == 2
    assert data["voices"] == ["bass", "melody"]
    assert data["pitch_min"] == 60 and data["pitch_max"] == 64


def test_observe_document_sans_document_bloque():
    registry = register_reference_operations(default_registry())
    revision = Revision(revision_id=new_id("revision"), project_id=new_id("project"))
    result = registry.run("c09.observe_document", OperationContext(revision=revision))
    assert result.status is RunStatus.BLOCKED
    assert result.termination is Termination.MISSING_EVIDENCE
    assert result.missing_inputs == ("document",)


def test_propose_event_champs_manquants_puis_proposition():
    registry = register_reference_operations(default_registry())
    revision = _revision()
    blocked = registry.run("c09.propose_event", OperationContext(revision=revision, params={}))
    assert blocked.status is RunStatus.BLOCKED
    assert blocked.termination is Termination.MISSING_EVIDENCE
    assert blocked.missing_inputs == ("pitch", "start", "duration", "voice")

    result = registry.run(
        "c09.propose_event",
        OperationContext(
            revision=revision,
            params={"pitch": 60, "start": [0, 1], "duration": [1, 4], "voice": "melody"},
        ),
    )
    assert result.status is RunStatus.COMPLETED
    proposal = result.proposals[0]
    assert proposal.patch is not None
    op = proposal.patch.ops[0]
    assert op.action == "create"
    fields = op.to_dict()["fields"]
    assert fields["pitch"] == 60
    assert fields["clock_id"] == "score-qn"
    assert proposal.feasibility.value == "satisfied"


# --------------------------------------------------------------------------- #
# Helpers
# --------------------------------------------------------------------------- #


def _proposals(count: int, revision: Revision) -> tuple:
    from anamu.application.model import Proposal

    return tuple(
        Proposal(
            proposal_id=new_id("proposal"),
            run_id=new_id("run"),
            base_revision_id=revision.revision_id,
        )
        for _ in range(count)
    )


def _completed_with(proposals) -> RunResult:
    return RunResult(
        run_id=new_id("run"),
        base_revision_id="r-x",
        status=RunStatus.COMPLETED,
        termination=Termination.OBJECTIVE_SATISFIED,
        operation_id="c03.test_op",
        proposals=proposals,
    )