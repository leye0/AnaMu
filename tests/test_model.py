"""Tests du contrat externe : identites, temps, documents, objets metier."""

from __future__ import annotations

import json

import pytest

from anamu.application.errors import ContractError, RevisionConflict, error_envelope
from anamu.application.ids import is_valid_id, new_id, require_id
from anamu.application.model import (
    SCHEMA_VERSION,
    Artifact,
    Budget,
    Evaluation,
    EvaluationStatus,
    Feasibility,
    Intent,
    Lock,
    LockEffect,
    LockKind,
    MusicalDocument,
    Observation,
    Patch,
    PatchOp,
    Project,
    Proposal,
    Rational,
    Reproducibility,
    Revision,
    RevisionCommand,
    RunRecord,
    RunResult,
    RunStatus,
    Span,
    Termination,
    apply_patch_to_payload,
    parse_commands,
    patch_targets,
)


def test_new_id_kinds_and_format():
    pid = new_id("project")
    rid = new_id("revision")
    assert pid.startswith("p-")
    assert rid.startswith("r-")
    assert is_valid_id(pid, "project")
    assert not is_valid_id(pid, "revision")
    assert is_valid_id(new_id("proposal"))
    with pytest.raises(ValueError):
        new_id("inconnu")
    with pytest.raises(ValueError):
        require_id("pas-un-id", "project")


def test_rational_exact_and_json():
    a = Rational(1, 2)
    b = Rational.from_any([3, 4])
    assert (a + b).to_list() == [5, 4]
    assert Rational.from_any(2).to_list() == [2, 1]
    assert float(Rational(1, 4)) == 0.25
    assert a < b
    assert Rational.from_any([6, 8]).to_list() == [3, 4]
    with pytest.raises(ValueError):
        Rational(1, 0)


def test_span_half_open_and_validation():
    span = Span(clock_id="score-qn", start=Rational(0), end=Rational(8, 1), scope="melody")
    d = span.to_dict()
    assert Span.from_dict(d) == span
    with pytest.raises(ValueError):
        Span(clock_id="c", start=Rational(2), end=Rational(1))


def test_document_round_trip_and_depth_limit():
    doc = MusicalDocument.from_dict(
        {
            "document_id": "doc-1",
            "events": [{"id": "n1", "pitch": 60, "start": [0, 1], "dur": [1, 2]}],
            "voices": ["melody"],
        }
    )
    again = MusicalDocument.from_json(doc.to_json())
    assert again == doc
    assert again.schema_version == SCHEMA_VERSION
    assert again.document_id == "doc-1"
    raw = json.loads(doc.to_json())
    assert raw["schema_version"] == SCHEMA_VERSION
    assert raw["payload"]["events"][0]["id"] == "n1"


def test_document_rejects_bad_schema_and_oversize():
    with pytest.raises(ValueError):
        MusicalDocument.from_dict({"schema_version": 99, "document_id": "x"})
    big = {"document_id": "big", "blob": "x" * 5_000_000}
    with pytest.raises(ValueError):
        MusicalDocument.from_dict(big)


def test_intent_lock_constraint_round_trip():
    intent = Intent(
        intent_id=new_id("intent"),
        objective="tension",
        span=Span("score-qn", Rational(0), Rational(4)),
        priority=80,
        params={"mode": "strict"},
    )
    lock = Lock(
        lock_id=new_id("lock"),
        target_ids=("n1", "n2"),
        kind=LockKind.CONTENT,
        effects=(LockEffect.MODIFY, LockEffect.DELETE, LockEffect.MOVE),
        fields=("pitch",),
        origin_revision_id="r-0",
    )
    assert Intent.from_dict(intent.to_dict()) == intent
    assert Lock.from_dict(lock.to_dict()) == lock
    assert lock.covers("n1", LockEffect.MODIFY)
    assert not lock.covers("n3", LockEffect.MODIFY)
    assert not lock.covers("n1", LockEffect.INSERT)


def test_patch_and_commands_validation():
    patch = Patch(
        patch_id=new_id("patch"),
        base_revision_id="r-0",
        ops=(PatchOp(action="update", target_id="n1", fields={"pitch": 62}),),
    )
    assert Patch.from_dict(patch.to_dict()) == patch
    assert patch_targets(patch) == [("update", "n1")]
    with pytest.raises(ValueError):
        PatchOp(action="explode", target_id="n1")
    cmd = RevisionCommand(op="add_lock", data={"lock_id": "lk-1"})
    assert RevisionCommand.from_dict(cmd.to_dict()) == cmd
    with pytest.raises(ValueError):
        RevisionCommand(op="unknown_op")
    assert len(parse_commands([cmd.to_dict()])) == 1


def test_apply_patch_atomic_and_target_tracking():
    payload = {"document_id": "d", "events": [{"id": "n1", "pitch": 60}]}
    ok = Patch(
        patch_id="pat-1",
        base_revision_id="r-0",
        ops=(
            PatchOp("update", "n1", {"pitch": 62}),
            PatchOp("create", "n2", {"pitch": 64}),
        ),
    )
    new_payload, violations = apply_patch_to_payload(payload, ok)
    assert violations == []
    ids = [e["id"] for e in new_payload["events"]]
    assert ids == ["n1", "n2"]
    assert new_payload["events"][0]["pitch"] == 62

    bad = Patch(
        patch_id="pat-2",
        base_revision_id="r-0",
        ops=(
            PatchOp("update", "n1", {"pitch": 70}),
            PatchOp("update", "ghost", {"pitch": 71}),
        ),
    )
    unchanged, violations = apply_patch_to_payload(payload, bad)
    assert unchanged == payload
    assert violations and violations[0]["target_id"] == "ghost"


def test_run_result_round_trip_separates_statuses():
    result = RunResult(
        run_id="run-1",
        base_revision_id="r-1",
        status=RunStatus.PARTIAL,
        termination=Termination.BUDGET_EXHAUSTED,
        operation_id="propose.variants",
        proposals=(
            Proposal(
                proposal_id="prop-1",
                run_id="run-1",
                base_revision_id="r-1",
                feasibility=Feasibility.SATISFIED,
                patch=Patch(patch_id="pat-9", base_revision_id="r-1"),
                limits=("Alternatives non exhaustives",),
            ),
        ),
        observations=(Observation(observation_id="obs-1", summary="intervalles"),),
        evaluations=(
            Evaluation(evaluation_id="eval-1", status=EvaluationStatus.SATISFIED),
        ),
        limits=("Alternatives non exhaustives",),
        reproducibility=Reproducibility(seed=42, engine_version="0.1.0"),
    )
    data = result.to_dict()
    assert data["status"] == "partial"
    assert data["termination"] == "budget_exhausted"
    again = RunResult.from_dict(data)
    assert again.status is RunStatus.PARTIAL
    assert again.termination is Termination.BUDGET_EXHAUSTED
    assert again.proposals[0].feasibility is Feasibility.SATISFIED
    assert again.reproducibility.seed == 42


def test_run_record_and_project_round_trip():
    record = RunRecord(
        run_id="run-2",
        project_id="p-1",
        revision_id="r-1",
        operation_id="observe.intervals",
        status=RunStatus.QUEUED,
        request={"seed": 1},
    )
    assert RunRecord.from_dict(record.to_dict()) == record
    project = Project(project_id="p-1", head_revision_id="r-1", name="demo")
    assert Project.from_dict(project.to_dict()) == project
    rev = Revision(revision_id="r-1", project_id="p-1", document=None, locks=())
    assert Revision.from_dict(rev.to_dict()) == rev


def test_artifact_and_budget():
    art = Artifact(
        artifact_id="art-1",
        name="score.json",
        mime="application/json",
        size=12,
        sha256="ab",
    )
    assert Artifact.from_dict(art.to_dict()) == art
    assert Budget.from_dict(None).max_expansions == 5000
    assert Budget.from_dict({"max_results": 2}).max_results == 2


def test_error_envelope_serialisable():
    err = RevisionConflict("tete changee", expected_revision_id="r-1", current_revision_id="r-2")
    env = error_envelope(err)
    assert env["error"]["code"] == "revision_conflict"
    assert env["error"]["details"]["current_revision_id"] == "r-2"
    assert env["error"]["recoverable"] is True
    assert isinstance(json.dumps(env), str)
    assert ContractError("x").http_status == 422
