"""Tests des adaptateurs de persistance : memoire + SQLite, idempotence."""

from __future__ import annotations

import pytest

from anamu.application.errors import IdempotencyConflict, NotFound
from anamu.application.ids import new_id
from anamu.application.model import Artifact, Project, Revision, RunRecord, RunStatus
from anamu.application.store import IdempotencyRecord, InMemoryStore, SQLiteStore, open_store


@pytest.fixture(params=["memory", "sqlite"])
def store(request, tmp_path):
    if request.param == "memory":
        s = InMemoryStore()
    else:
        s = SQLiteStore(tmp_path / "anamu.sqlite")
    yield s
    s.close()


def _project(head: str = "") -> Project:
    return Project(project_id=new_id("project"), head_revision_id=head or new_id("revision"), name="demo")


def test_project_crud_and_head_cas(store):
    project = _project()
    store.create_project(project)
    assert store.get_project(project.project_id).project_id == project.project_id
    assert [p.project_id for p in store.list_projects()] == [project.project_id]

    expected = project.head_revision_id
    new_head = new_id("revision")
    assert store.compare_and_set_head(project.project_id, expected, new_head) is True
    assert store.get_project(project.project_id).head_revision_id == new_head
    assert store.compare_and_set_head(project.project_id, expected, new_id("revision")) is False
    assert store.get_project(project.project_id).head_revision_id == new_head


def test_revision_append_only(store):
    project = _project()
    store.create_project(project)
    r1 = Revision(revision_id=new_id("revision"), project_id=project.project_id, message="init")
    r2 = Revision(
        revision_id=new_id("revision"),
        project_id=project.project_id,
        parent_id=r1.revision_id,
        message="suite",
    )
    store.append_revision(r1)
    store.append_revision(r2)
    assert store.get_revision(r1.revision_id).message == "init"
    listed = store.list_revisions(project.project_id)
    assert [r.revision_id for r in listed] == [r1.revision_id, r2.revision_id]
    with pytest.raises(ValueError):
        store.append_revision(r1)
    with pytest.raises(NotFound):
        store.get_revision("r-absent")


def test_runs_persist_and_list(store):
    project = _project()
    store.create_project(project)
    run = RunRecord(
        run_id=new_id("run"),
        project_id=project.project_id,
        revision_id=project.head_revision_id,
        operation_id="propose.variants",
        status=RunStatus.QUEUED,
    )
    store.save_run(run)
    loaded = store.get_run(run.run_id)
    assert loaded.status is RunStatus.QUEUED
    updated = RunRecord(
        run_id=run.run_id,
        project_id=run.project_id,
        revision_id=run.revision_id,
        operation_id=run.operation_id,
        status=RunStatus.COMPLETED,
    )
    store.save_run(updated)
    assert store.get_run(run.run_id).status is RunStatus.COMPLETED
    assert [r.run_id for r in store.list_runs(project.project_id)] == [run.run_id]
    assert store.list_runs("p-autre") == []


def test_artifact_meta(store):
    art = Artifact(
        artifact_id=new_id("artifact"),
        name="score.json",
        mime="application/json",
        size=3,
        sha256="abc",
    )
    store.save_artifact_meta(art)
    assert store.get_artifact_meta(art.artifact_id).sha256 == "abc"
    with pytest.raises(NotFound):
        store.get_artifact_meta("art-absent")


def test_idempotency_same_key_same_payload(store):
    rec = IdempotencyRecord(
        key="idem-1",
        principal="client-a",
        resource="runs",
        request_hash="hash-a",
        result={"run_id": "run-1"},
    )
    first = store.put_idempotent(rec)
    second = store.put_idempotent(rec)
    assert first.result == second.result == {"run_id": "run-1"}
    loaded = store.get_idempotent("idem-1")
    assert loaded is not None and loaded.request_hash == "hash-a"
    assert store.get_idempotent("idem-absent") is None


def test_idempotency_conflict_on_different_payload(store):
    store.put_idempotent(
        IdempotencyRecord(key="idem-2", principal="c", resource="runs", request_hash="h1", result={"n": 1})
    )
    with pytest.raises(IdempotencyConflict):
        store.put_idempotent(
            IdempotencyRecord(key="idem-2", principal="c", resource="runs", request_hash="h2", result={"n": 2})
        )


def test_sqlite_reopen_preserves_state(tmp_path):
    path = tmp_path / "persist.sqlite"
    project = _project()
    rev = Revision(revision_id=project.head_revision_id, project_id=project.project_id)
    s1 = SQLiteStore(path)
    s1.create_project(project)
    s1.append_revision(rev)
    s1.close()

    s2 = SQLiteStore(path)
    assert s2.get_project(project.project_id).head_revision_id == rev.revision_id
    assert s2.get_revision(rev.revision_id).project_id == project.project_id
    s2.close()


def test_open_store_factory(tmp_path):
    mem = open_store(None)
    assert isinstance(mem, InMemoryStore)
    mem.close()
    disk = open_store(tmp_path / "x.sqlite")
    assert isinstance(disk, SQLiteStore)
    disk.close()
