"""Contrat d'integration des operations de domaine (C09).

C09 ne possede aucun savoir musical : les chantiers C01-C07 enregistrent leurs
operations ici via `OperationRegistry`, et le parcours vertical les execute par
identifiant. Le registre est le point de composition explicite du projet
(pas d'effet de bord a l'import, pas d'import prive vers un module d'un autre
chantier).

Contrat minimal (architecture.md §2) : identifiant stable, version, objectif,
domaines, capacites, fonction d'execution. Les metadonnees restent proportionnees
au mecanisme.
"""

from __future__ import annotations

import re
import time
from collections.abc import Callable, Mapping
from dataclasses import dataclass, field, replace
from typing import Any

from anamu.application.errors import AnaMuError, OperationNotFound, ValidationFailed
from anamu.application.ids import new_id
from anamu.application.model import (
    Budget,
    Reproducibility,
    Revision,
    RunResult,
    RunStatus,
    Termination,
)

ENGINE_VERSION = "0.1.0"

_OPERATION_ID_RE = re.compile(r"^[a-z][a-z0-9_]*(\.[a-z][a-z0-9_]*)+$")

#: familles d'operations attendues par les parcours transversaux
OPERATION_FAMILIES = ("observe", "interpret", "build", "transform", "evaluate", "correct")


@dataclass(frozen=True, slots=True)
class OperationContext:
    """Entree immuable d'une execution : snapshot de revision, jamais l'objet projet."""

    revision: Revision
    params: Mapping[str, Any] = field(default_factory=dict)
    budget: Budget = field(default_factory=Budget)
    seed: int | None = None
    knowledge_fingerprint: str = ""
    principal: str = "c09"

    def to_dict(self) -> dict[str, Any]:
        return {
            "revision_id": self.revision.revision_id,
            "params": dict(self.params),
            "budget": self.budget.to_dict(),
            "seed": self.seed,
            "knowledge_fingerprint": self.knowledge_fingerprint,
            "principal": self.principal,
        }


Handler = Callable[[OperationContext], RunResult]


@dataclass(frozen=True, slots=True)
class OperationSpec:
    """Declaration publique d'une operation de domaine."""

    operation_id: str
    version: str
    objective: str
    handler: Handler
    domains: tuple[str, ...] = ()
    capabilities: tuple[str, ...] = ()
    family: str = ""
    owner: str = ""
    placeholder: bool = False
    limitations: tuple[str, ...] = ()

    def __post_init__(self) -> None:
        if not _OPERATION_ID_RE.match(self.operation_id):
            raise ValidationFailed(
                "identifiant d'operation attendu sous forme domaine.nom",
                details={"operation_id": self.operation_id},
            )
        if not self.version:
            raise ValidationFailed("version d'operation absente", details={"operation_id": self.operation_id})
        if not self.objective:
            raise ValidationFailed("objectif d'operation absent", details={"operation_id": self.operation_id})
        if not callable(self.handler):
            raise ValidationFailed("handler non callable", details={"operation_id": self.operation_id})
        if not self.domains:
            raise ValidationFailed(
                "au moins un domaine requis", details={"operation_id": self.operation_id}
            )
        if self.family and self.family not in OPERATION_FAMILIES:
            raise ValidationFailed(
                f"famille d'operation inconnue: {self.family!r}",
                details={"operation_id": self.operation_id},
            )

    def to_dict(self) -> dict[str, Any]:
        return {
            "operation_id": self.operation_id,
            "version": self.version,
            "objective": self.objective,
            "family": self.family,
            "domains": list(self.domains),
            "capabilities": list(self.capabilities),
            "owner": self.owner,
            "placeholder": self.placeholder,
            "limitations": list(self.limitations),
        }


class OperationRegistry:
    """Catalogue d'operations enregistrees, executeur borne, decouverte par critere."""

    def __init__(self, *, engine_version: str = ENGINE_VERSION) -> None:
        self._engine_version = engine_version
        self._specs: dict[str, OperationSpec] = {}
        self._order: list[str] = []

    # -- enregistrement -------------------------------------------------- #

    def register(self, spec: OperationSpec, *, replace: bool = False) -> OperationSpec:
        existing = self._specs.get(spec.operation_id)
        if existing is not None:
            if not replace:
                raise ValidationFailed(
                    "operation deja enregistree",
                    details={"operation_id": spec.operation_id, "owner": existing.owner},
                )
        else:
            self._order.append(spec.operation_id)
        self._specs[spec.operation_id] = spec
        return spec

    def unregister(self, operation_id: str) -> None:
        if operation_id not in self._specs:
            raise OperationNotFound(
                f"operation absente: {operation_id}", details={"operation_id": operation_id}
            )
        del self._specs[operation_id]
        self._order = [item for item in self._order if item != operation_id]

    # -- decouverte ------------------------------------------------------ #

    def has(self, operation_id: str) -> bool:
        return operation_id in self._specs

    def get(self, operation_id: str) -> OperationSpec:
        spec = self._specs.get(operation_id)
        if spec is None:
            raise OperationNotFound(
                f"operation absente: {operation_id}", details={"operation_id": operation_id}
            )
        return spec

    def list(
        self,
        *,
        domain: str | None = None,
        capability: str | None = None,
        include_placeholders: bool = True,
    ) -> list[OperationSpec]:
        specs = [self._specs[oid] for oid in self._order]
        if domain is not None:
            specs = [s for s in specs if domain in s.domains]
        if capability is not None:
            specs = [s for s in specs if capability in s.capabilities]
        if not include_placeholders:
            specs = [s for s in specs if not s.placeholder]
        return specs

    def domains(self) -> list[str]:
        found: set[str] = set()
        for spec in self._specs.values():
            found.update(spec.domains)
        return sorted(found)

    def capabilities(self) -> list[str]:
        found: set[str] = set()
        for spec in self._specs.values():
            found.update(spec.capabilities)
        return sorted(found)

    def describe(self) -> dict[str, Any]:
        return {
            "engine_version": self._engine_version,
            "count": len(self._specs),
            "domains": self.domains(),
            "capabilities": self.capabilities(),
            "operations": [self._specs[oid].to_dict() for oid in self._order],
        }

    # -- execution ------------------------------------------------------- #

    def run(self, operation_id: str, context: OperationContext) -> RunResult:
        """Execute une operation et applique les bornes du contrat de resultat."""
        spec = self.get(operation_id)
        started = time.monotonic()
        try:
            result = spec.handler(context)
        except AnaMuError:
            raise
        except Exception as exc:  # noqa: BLE001 - systeme, pas musique : RunResult d'erreur
            return RunResult(
                run_id=new_id("run"),
                base_revision_id=context.revision.revision_id,
                status=RunStatus.FAILED,
                termination=Termination.ERROR,
                operation_id=operation_id,
                errors=(f"{type(exc).__name__}: {exc}",),
                reproducibility=self._reproducibility(context, spec),
                created_at=_stamp(),
                updated_at=_stamp(),
            )
        if not isinstance(result, RunResult):
            return RunResult(
                run_id=new_id("run"),
                base_revision_id=context.revision.revision_id,
                status=RunStatus.FAILED,
                termination=Termination.ERROR,
                operation_id=operation_id,
                errors=("handler n'a pas retourne un RunResult",),
                reproducibility=self._reproducibility(context, spec),
                created_at=_stamp(),
                updated_at=_stamp(),
            )
        return self._apply_budget(result, context, spec, elapsed_ms=int((time.monotonic() - started) * 1000))

    def _reproducibility(self, context: OperationContext, spec: OperationSpec) -> Reproducibility:
        return Reproducibility(
            seed=context.seed,
            engine_version=self._engine_version,
            knowledge_fingerprint=context.knowledge_fingerprint,
            operation_version=f"{spec.operation_id}@{spec.version}",
        )

    def _apply_budget(
        self,
        result: RunResult,
        context: OperationContext,
        spec: OperationSpec,
        *,
        elapsed_ms: int,
    ) -> RunResult:
        budget = context.budget
        limits = list(result.limits)
        proposals = result.proposals
        status = result.status
        termination = result.termination

        if len(proposals) > budget.max_results:
            proposals = proposals[: budget.max_results]
            limits.append(f"budget.max_results atteint ({budget.max_results})")
            if status is RunStatus.COMPLETED:
                status = RunStatus.PARTIAL

        if elapsed_ms > budget.max_duration_ms:
            limits.append(f"budget.max_duration_ms depasse ({elapsed_ms} ms > {budget.max_duration_ms} ms)")
            if status is RunStatus.COMPLETED:
                status = RunStatus.PARTIAL
                termination = Termination.TIMEOUT

        reproducibility = (
            result.reproducibility
            if result.reproducibility.engine_version
            else self._reproducibility(context, spec)
        )
        return replace(
            result,
            run_id=result.run_id or new_id("run"),
            operation_id=spec.operation_id,
            base_revision_id=result.base_revision_id or context.revision.revision_id,
            status=status,
            termination=termination,
            proposals=tuple(proposals),
            limits=tuple(limits),
            reproducibility=reproducibility,
            created_at=result.created_at or _stamp(),
            updated_at=_stamp(),
        )


def _stamp() -> str:
    return time.strftime("%Y-%m-%dT%H:%M:%S", time.gmtime()) + f".{int(time.time() * 1000) % 1000:03d}Z"


def default_registry() -> OperationRegistry:
    """Registre vide : les chantiers de domaine enregistrent eux-memes leurs operations."""
    return OperationRegistry()


__all__ = [
    "ENGINE_VERSION",
    "OPERATION_FAMILIES",
    "OperationContext",
    "OperationRegistry",
    "OperationSpec",
    "default_registry",
]