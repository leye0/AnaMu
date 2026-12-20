"""Persistance projets/revisions/runs/artefacts/idempotence.

Memoire pour les parcours reproductibles ; SQLite pour les sessions
persistantes. Historique de revisions append-only ; aucune mutation d'une
revision enregistree.
"""

from __future__ import annotations

import json
import sqlite3
import threading
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Iterable, Mapping, Protocol, runtime_checkable

from anamu.application.errors import IdempotencyConflict, NotFound, RevisionConflict
from anamu.application.model import Artifact, Project, Revision, RunRecord, _freeze_mapping


def _now() -> str:
    return time.strftime("%Y-%m-%dT%H:%M:%S", time.gmtime()) + f".{int(time.time() * 1000) % 1000:03d}Z"


def _snapshot_revision(revision: Revision) -> Revision:
    """Copie profonde independante (aller-retour to_dict/from_dict).

    Le store ne conserve ni ne rend jamais l'objet fourni par l'appelant :
    muter l'original apres append, ou muter l'objet rendu par get, ne peut
    pas modifier la revision persistee — et inversement.
    """
    return Revision.from_dict(revision.to_dict())


def _snapshot_project(project: Project) -> Project:
    return Project.from_dict(project.to_dict())


def _snapshot_run(run: RunRecord) -> RunRecord:
    return RunRecord.from_dict(run.to_dict())


def _snapshot_artifact(artifact: Artifact) -> Artifact:
    return Artifact.from_dict(artifact.to_dict())


@dataclass(frozen=True, slots=True)
class IdempotencyRecord:
    key: str
    principal: str
    resource: str
    request_hash: str
    result: Mapping[str, Any]

    def __post_init__(self) -> None:
        object.__setattr__(self, "result", _freeze_mapping(self.result))

    def _snapshot(self) -> IdempotencyRecord:
        return IdempotencyRecord(
            key=self.key,
            principal=self.principal,
            resource=self.resource,
            request_hash=self.request_hash,
            result=self.result,
        )


@runtime_checkable
class Store(Protocol):
    def create_project(self, project: Project) -> Project: ...
    def get_project(self, project_id: str) -> Project: ...
    def list_projects(self) -> list[Project]: ...
    def compare_and_set_head(self, project_id: str, expected_head: str, new_head: str) -> bool: ...
    def adopt_revision(
        self,
        revision: Revision,
        *,
        expected_head_revision_id: str,
        idempotency_record: IdempotencyRecord | None = None,
    ) -> Revision: ...
    def append_revision(self, revision: Revision) -> Revision: ...
    def get_revision(self, revision_id: str) -> Revision: ...
    def list_revisions(self, project_id: str) -> list[Revision]: ...
    def save_run(self, run: RunRecord) -> RunRecord: ...
    def get_run(self, run_id: str) -> RunRecord: ...
    def list_runs(self, project_id: str | None = None) -> list[RunRecord]: ...
    def save_artifact_meta(self, artifact: Artifact) -> Artifact: ...
    def get_artifact_meta(self, artifact_id: str) -> Artifact: ...
    def put_idempotent(self, record: IdempotencyRecord) -> IdempotencyRecord: ...
    def get_idempotent(self, key: str) -> IdempotencyRecord | None: ...
    def close(self) -> None: ...


class InMemoryStore:
    """Adaptateur memoire : reference pour tests et parcours sans session."""

    def __init__(self) -> None:
        self._projects: dict[str, Project] = {}
        self._revisions: dict[str, Revision] = {}
        self._revision_order: list[str] = []
        self._runs: dict[str, RunRecord] = {}
        self._run_order: list[str] = []
        self._artifacts: dict[str, Artifact] = {}
        self._idem: dict[str, IdempotencyRecord] = {}
        self._lock = threading.RLock()

    def create_project(self, project: Project) -> Project:
        with self._lock:
            if project.project_id in self._projects:
                raise ValueError(f"projet existant: {project.project_id}")
            stored = _snapshot_project(project)
            self._projects[project.project_id] = stored
            return _snapshot_project(stored)

    def get_project(self, project_id: str) -> Project:
        with self._lock:
            try:
                stored = self._projects[project_id]
            except KeyError:
                raise NotFound(f"projet absent: {project_id}", details={"project_id": project_id}) from None
            return _snapshot_project(stored)

    def list_projects(self) -> list[Project]:
        with self._lock:
            items = sorted(self._projects.values(), key=lambda p: (p.created_at or "", p.project_id))
            return [_snapshot_project(p) for p in items]

    def compare_and_set_head(self, project_id: str, expected_head: str, new_head: str) -> bool:
        with self._lock:
            project = self._projects.get(project_id)
            if project is None:
                return False
            if project.head_revision_id != expected_head:
                return False
            self._projects[project_id] = Project(
                project_id=project.project_id,
                head_revision_id=new_head,
                created_at=project.created_at,
                name=project.name,
                engine_version=project.engine_version,
                knowledge_fingerprint=project.knowledge_fingerprint,
                meta=project.meta,
            )
            return True

    def adopt_revision(
        self,
        revision: Revision,
        *,
        expected_head_revision_id: str,
        idempotency_record: IdempotencyRecord | None = None,
    ) -> Revision:
        """Adoption atomique : append + deplacement de tete + idempotence.

        Une seule prise du verrou, validation complete avant toute mutation :
        repetition idempotente (meme cle, meme empreinte) -> revision deja
        creee retournee sans rien ajouter ; meme cle, empreinte differente
        -> `IdempotencyConflict` ; tete differente de l'attendue ->
        `RevisionConflict` sans revision orpheline.
        """
        with self._lock:
            if idempotency_record is not None:
                existing = self._idem.get(idempotency_record.key)
                if existing is not None:
                    if existing.request_hash != idempotency_record.request_hash:
                        raise IdempotencyConflict(
                            "cle d'idempotence reutilisee avec un payload different",
                            details={"key": idempotency_record.key, "resource": existing.resource},
                        )
                    deja_id = str(existing.result.get("revision_id", ""))
                    if not deja_id or deja_id not in self._revisions:
                        raise IdempotencyConflict(
                            "enregistrement d'idempotence sans revision adoptee",
                            details={"key": idempotency_record.key, "resource": existing.resource},
                        )
                    return _snapshot_revision(self._revisions[deja_id])
            project = self._projects.get(revision.project_id)
            if project is None:
                raise NotFound(
                    f"projet absent: {revision.project_id}", details={"project_id": revision.project_id}
                )
            if project.head_revision_id != expected_head_revision_id:
                raise RevisionConflict(
                    "tete du projet modifiee : adoption refusee sans rebasement",
                    expected_revision_id=expected_head_revision_id,
                    current_revision_id=project.head_revision_id,
                )
            if revision.revision_id in self._revisions:
                raise ValueError(f"revision existante: {revision.revision_id}")
            stored = _snapshot_revision(revision)
            self._revisions[stored.revision_id] = stored
            self._revision_order.append(stored.revision_id)
            self._projects[project.project_id] = Project(
                project_id=project.project_id,
                head_revision_id=stored.revision_id,
                created_at=project.created_at,
                name=project.name,
                engine_version=project.engine_version,
                knowledge_fingerprint=project.knowledge_fingerprint,
                meta=project.meta,
            )
            if idempotency_record is not None:
                self._idem[idempotency_record.key] = idempotency_record._snapshot()
            return _snapshot_revision(stored)

    def append_revision(self, revision: Revision) -> Revision:
        with self._lock:
            if revision.revision_id in self._revisions:
                raise ValueError(f"revision existante: {revision.revision_id}")
            stored = _snapshot_revision(revision)
            self._revisions[stored.revision_id] = stored
            self._revision_order.append(stored.revision_id)
            return _snapshot_revision(stored)

    def get_revision(self, revision_id: str) -> Revision:
        with self._lock:
            try:
                stored = self._revisions[revision_id]
            except KeyError:
                raise NotFound(
                    f"revision absente: {revision_id}", details={"revision_id": revision_id}
                ) from None
            return _snapshot_revision(stored)

    def list_revisions(self, project_id: str) -> list[Revision]:
        with self._lock:
            return [
                _snapshot_revision(self._revisions[rid])
                for rid in self._revision_order
                if self._revisions[rid].project_id == project_id
            ]

    def save_run(self, run: RunRecord) -> RunRecord:
        with self._lock:
            stored = _snapshot_run(run)
            if stored.run_id not in self._runs:
                self._run_order.append(stored.run_id)
            self._runs[stored.run_id] = stored
            return _snapshot_run(stored)

    def get_run(self, run_id: str) -> RunRecord:
        with self._lock:
            try:
                stored = self._runs[run_id]
            except KeyError:
                raise NotFound(f"run absent: {run_id}", details={"run_id": run_id}) from None
            return _snapshot_run(stored)

    def list_runs(self, project_id: str | None = None) -> list[RunRecord]:
        with self._lock:
            items = [self._runs[rid] for rid in self._run_order]
            return [
                _snapshot_run(r)
                for r in items
                if project_id is None or r.project_id == project_id
            ]

    def save_artifact_meta(self, artifact: Artifact) -> Artifact:
        with self._lock:
            stored = _snapshot_artifact(artifact)
            self._artifacts[stored.artifact_id] = stored
            return _snapshot_artifact(stored)

    def get_artifact_meta(self, artifact_id: str) -> Artifact:
        with self._lock:
            try:
                stored = self._artifacts[artifact_id]
            except KeyError:
                raise NotFound(
                    f"artefact absent: {artifact_id}", details={"artifact_id": artifact_id}
                ) from None
            return _snapshot_artifact(stored)

    def put_idempotent(self, record: IdempotencyRecord) -> IdempotencyRecord:
        with self._lock:
            existing = self._idem.get(record.key)
            if existing is not None:
                if existing.request_hash != record.request_hash:
                    raise IdempotencyConflict(
                        "cle d'idempotence reutilisee avec un payload different",
                        details={"key": record.key, "resource": existing.resource},
                    )
                return existing._snapshot()
            stored = record._snapshot()
            self._idem[stored.key] = stored
            return stored._snapshot()

    def get_idempotent(self, key: str) -> IdempotencyRecord | None:
        with self._lock:
            existing = self._idem.get(key)
            return existing._snapshot() if existing is not None else None

    def close(self) -> None:
        return None


class SQLiteStore:
    """Adaptateur SQLite : sessions persistantes, journal append-only."""

    def __init__(self, path: str | Path) -> None:
        self._path = str(path)
        self._lock = threading.RLock()
        self._conn = sqlite3.connect(self._path, check_same_thread=False)
        self._conn.row_factory = sqlite3.Row
        self._conn.execute("PRAGMA journal_mode=WAL")
        self._conn.execute("PRAGMA foreign_keys=ON")
        self._init_schema()

    def _init_schema(self) -> None:
        self._conn.executescript(
            """
            CREATE TABLE IF NOT EXISTS projects (
                project_id TEXT PRIMARY KEY,
                head_revision_id TEXT NOT NULL,
                created_at TEXT NOT NULL,
                body TEXT NOT NULL
            );
            CREATE TABLE IF NOT EXISTS revisions (
                revision_id TEXT PRIMARY KEY,
                project_id TEXT NOT NULL,
                parent_id TEXT NOT NULL,
                created_at TEXT NOT NULL,
                body TEXT NOT NULL
            );
            CREATE INDEX IF NOT EXISTS idx_revisions_project ON revisions(project_id, created_at);
            CREATE TABLE IF NOT EXISTS runs (
                run_id TEXT PRIMARY KEY,
                project_id TEXT NOT NULL,
                revision_id TEXT NOT NULL,
                status TEXT NOT NULL,
                created_at TEXT NOT NULL,
                body TEXT NOT NULL
            );
            CREATE INDEX IF NOT EXISTS idx_runs_project ON runs(project_id, created_at);
            CREATE TABLE IF NOT EXISTS artifacts (
                artifact_id TEXT PRIMARY KEY,
                name TEXT NOT NULL,
                sha256 TEXT NOT NULL,
                body TEXT NOT NULL
            );
            CREATE TABLE IF NOT EXISTS idempotency (
                key TEXT PRIMARY KEY,
                principal TEXT NOT NULL,
                resource TEXT NOT NULL,
                request_hash TEXT NOT NULL,
                result TEXT NOT NULL
            );
            """
        )
        self._conn.commit()

    def create_project(self, project: Project) -> Project:
        with self._lock:
            try:
                self._conn.execute(
                    "INSERT INTO projects(project_id, head_revision_id, created_at, body) VALUES (?,?,?,?)",
                    (
                        project.project_id,
                        project.head_revision_id,
                        project.created_at or _now(),
                        json.dumps(project.to_dict(), sort_keys=True),
                    ),
                )
            except sqlite3.IntegrityError:
                raise ValueError(f"projet existant: {project.project_id}") from None
            self._conn.commit()
            return _snapshot_project(project)

    def get_project(self, project_id: str) -> Project:
        with self._lock:
            row = self._conn.execute(
                "SELECT body FROM projects WHERE project_id = ?", (project_id,)
            ).fetchone()
        if row is None:
            raise NotFound(f"projet absent: {project_id}", details={"project_id": project_id})
        return Project.from_dict(json.loads(row["body"]))

    def list_projects(self) -> list[Project]:
        with self._lock:
            rows = self._conn.execute("SELECT body FROM projects ORDER BY created_at, project_id").fetchall()
        return [Project.from_dict(json.loads(r["body"])) for r in rows]

    def compare_and_set_head(self, project_id: str, expected_head: str, new_head: str) -> bool:
        with self._lock:
            row = self._conn.execute(
                "SELECT body FROM projects WHERE project_id = ? AND head_revision_id = ?",
                (project_id, expected_head),
            ).fetchone()
            if row is None:
                return False
            body = json.loads(row["body"])
            body["head_revision_id"] = new_head
            self._conn.execute(
                "UPDATE projects SET head_revision_id = ?, body = ? WHERE project_id = ? AND head_revision_id = ?",
                (new_head, json.dumps(body, sort_keys=True), project_id, expected_head),
            )
            self._conn.commit()
            return True

    def adopt_revision(
        self,
        revision: Revision,
        *,
        expected_head_revision_id: str,
        idempotency_record: IdempotencyRecord | None = None,
    ) -> Revision:
        """Adoption atomique : append + deplacement de tete + idempotence.

        Meme contrat que l'adaptateur memoire, en une seule transaction
        SQLite : tout echec (conflit de revision, d'idempotence, integrite)
        annule l'insertion de la revision — aucune revision orpheline.
        """
        with self._lock:
            try:
                if idempotency_record is not None:
                    row = self._conn.execute(
                        "SELECT request_hash, result FROM idempotency WHERE key = ?",
                        (idempotency_record.key,),
                    ).fetchone()
                    if row is not None:
                        if row["request_hash"] != idempotency_record.request_hash:
                            raise IdempotencyConflict(
                                "cle d'idempotence reutilisee avec un payload different",
                                details={"key": idempotency_record.key, "resource": idempotency_record.resource},
                            )
                        deja = json.loads(row["result"])
                        deja_id = str(deja.get("revision_id", ""))
                        rev_row = (
                            self._conn.execute(
                                "SELECT body FROM revisions WHERE revision_id = ?", (deja_id,)
                            ).fetchone()
                            if deja_id
                            else None
                        )
                        if rev_row is None:
                            raise IdempotencyConflict(
                                "enregistrement d'idempotence sans revision adoptee",
                                details={"key": idempotency_record.key, "resource": idempotency_record.resource},
                            )
                        return Revision.from_dict(json.loads(rev_row["body"]))
                proj_row = self._conn.execute(
                    "SELECT head_revision_id, body FROM projects WHERE project_id = ?",
                    (revision.project_id,),
                ).fetchone()
                if proj_row is None:
                    raise NotFound(
                        f"projet absent: {revision.project_id}",
                        details={"project_id": revision.project_id},
                    )
                if proj_row["head_revision_id"] != expected_head_revision_id:
                    raise RevisionConflict(
                        "tete du projet modifiee : adoption refusee sans rebasement",
                        expected_revision_id=expected_head_revision_id,
                        current_revision_id=proj_row["head_revision_id"],
                    )
                self._conn.execute(
                    "INSERT INTO revisions(revision_id, project_id, parent_id, created_at, body) VALUES (?,?,?,?,?)",
                    (
                        revision.revision_id,
                        revision.project_id,
                        revision.parent_id,
                        revision.created_at or _now(),
                        json.dumps(revision.to_dict(), sort_keys=True),
                    ),
                )
                body = json.loads(proj_row["body"])
                body["head_revision_id"] = revision.revision_id
                cursor = self._conn.execute(
                    "UPDATE projects SET head_revision_id = ?, body = ? WHERE project_id = ? AND head_revision_id = ?",
                    (
                        revision.revision_id,
                        json.dumps(body, sort_keys=True),
                        revision.project_id,
                        expected_head_revision_id,
                    ),
                )
                if cursor.rowcount != 1:  # pragma: no cover - verrou + controle ci-dessus
                    raise RevisionConflict(
                        "course sur la tete du projet pendant l'adoption",
                        expected_revision_id=expected_head_revision_id,
                        current_revision_id=expected_head_revision_id,
                    )
                if idempotency_record is not None:
                    self._conn.execute(
                        "INSERT INTO idempotency(key, principal, resource, request_hash, result) VALUES (?,?,?,?,?)",
                        (
                            idempotency_record.key,
                            idempotency_record.principal,
                            idempotency_record.resource,
                            idempotency_record.request_hash,
                            json.dumps(dict(idempotency_record.result), sort_keys=True),
                        ),
                    )
                self._conn.commit()
            except sqlite3.IntegrityError:
                self._conn.rollback()
                raise ValueError(f"revision existante: {revision.revision_id}") from None
            except BaseException:
                self._conn.rollback()
                raise
            return _snapshot_revision(revision)

    def append_revision(self, revision: Revision) -> Revision:
        with self._lock:
            try:
                self._conn.execute(
                    "INSERT INTO revisions(revision_id, project_id, parent_id, created_at, body) VALUES (?,?,?,?,?)",
                    (
                        revision.revision_id,
                        revision.project_id,
                        revision.parent_id,
                        revision.created_at or _now(),
                        json.dumps(revision.to_dict(), sort_keys=True),
                    ),
                )
            except sqlite3.IntegrityError:
                raise ValueError(f"revision existante: {revision.revision_id}") from None
            self._conn.commit()
            return _snapshot_revision(revision)

    def get_revision(self, revision_id: str) -> Revision:
        with self._lock:
            row = self._conn.execute(
                "SELECT body FROM revisions WHERE revision_id = ?", (revision_id,)
            ).fetchone()
        if row is None:
            raise NotFound(f"revision absente: {revision_id}", details={"revision_id": revision_id})
        return Revision.from_dict(json.loads(row["body"]))

    def list_revisions(self, project_id: str) -> list[Revision]:
        with self._lock:
            rows = self._conn.execute(
                "SELECT body FROM revisions WHERE project_id = ? ORDER BY rowid",
                (project_id,),
            ).fetchall()
        return [Revision.from_dict(json.loads(r["body"])) for r in rows]

    def save_run(self, run: RunRecord) -> RunRecord:
        with self._lock:
            self._conn.execute(
                "INSERT INTO runs(run_id, project_id, revision_id, status, created_at, body) VALUES (?,?,?,?,?,?)"
                " ON CONFLICT(run_id) DO UPDATE SET status=excluded.status, body=excluded.body",
                (
                    run.run_id,
                    run.project_id,
                    run.revision_id,
                    run.status.value,
                    run.created_at or _now(),
                    json.dumps(run.to_dict(), sort_keys=True),
                ),
            )
            self._conn.commit()
            return _snapshot_run(run)

    def get_run(self, run_id: str) -> RunRecord:
        with self._lock:
            row = self._conn.execute("SELECT body FROM runs WHERE run_id = ?", (run_id,)).fetchone()
        if row is None:
            raise NotFound(f"run absent: {run_id}", details={"run_id": run_id})
        return RunRecord.from_dict(json.loads(row["body"]))

    def list_runs(self, project_id: str | None = None) -> list[RunRecord]:
        with self._lock:
            if project_id is None:
                rows = self._conn.execute("SELECT body FROM runs ORDER BY rowid").fetchall()
            else:
                rows = self._conn.execute(
                    "SELECT body FROM runs WHERE project_id = ? ORDER BY rowid",
                    (project_id,),
                ).fetchall()
        return [RunRecord.from_dict(json.loads(r["body"])) for r in rows]

    def save_artifact_meta(self, artifact: Artifact) -> Artifact:
        with self._lock:
            self._conn.execute(
                "INSERT INTO artifacts(artifact_id, name, sha256, body) VALUES (?,?,?,?)"
                " ON CONFLICT(artifact_id) DO UPDATE SET body=excluded.body",
                (artifact.artifact_id, artifact.name, artifact.sha256, json.dumps(artifact.to_dict(), sort_keys=True)),
            )
            self._conn.commit()
            return _snapshot_artifact(artifact)

    def get_artifact_meta(self, artifact_id: str) -> Artifact:
        with self._lock:
            row = self._conn.execute(
                "SELECT body FROM artifacts WHERE artifact_id = ?", (artifact_id,)
            ).fetchone()
        if row is None:
            raise NotFound(f"artefact absent: {artifact_id}", details={"artifact_id": artifact_id})
        return Artifact.from_dict(json.loads(row["body"]))

    def put_idempotent(self, record: IdempotencyRecord) -> IdempotencyRecord:
        with self._lock:
            row = self._conn.execute(
                "SELECT request_hash, result FROM idempotency WHERE key = ?", (record.key,)
            ).fetchone()
            if row is not None:
                if row["request_hash"] != record.request_hash:
                    raise IdempotencyConflict(
                        "cle d'idempotence reutilisee avec un payload different",
                        details={"key": record.key, "resource": record.resource},
                    )
                return IdempotencyRecord(
                    key=record.key,
                    principal=record.principal,
                    resource=record.resource,
                    request_hash=row["request_hash"],
                    result=json.loads(row["result"]),
                )
            self._conn.execute(
                "INSERT INTO idempotency(key, principal, resource, request_hash, result) VALUES (?,?,?,?,?)",
                (
                    record.key,
                    record.principal,
                    record.resource,
                    record.request_hash,
                    json.dumps(dict(record.result), sort_keys=True),
                ),
            )
            self._conn.commit()
            return record._snapshot()

    def get_idempotent(self, key: str) -> IdempotencyRecord | None:
        with self._lock:
            row = self._conn.execute(
                "SELECT key, principal, resource, request_hash, result FROM idempotency WHERE key = ?",
                (key,),
            ).fetchone()
        if row is None:
            return None
        return IdempotencyRecord(
            key=row["key"],
            principal=row["principal"],
            resource=row["resource"],
            request_hash=row["request_hash"],
            result=json.loads(row["result"]),
        )

    def close(self) -> None:
        with self._lock:
            self._conn.close()


def open_store(path: str | Path | None = None) -> Store:
    if path is None:
        return InMemoryStore()
    return SQLiteStore(path)


__all__ = [
    "IdempotencyRecord",
    "InMemoryStore",
    "SQLiteStore",
    "Store",
    "open_store",
]
