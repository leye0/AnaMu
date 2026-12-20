"""Port des operations musicales : spec, registre, decouverte, execution.

Le service C08 ne contient pas de regles de musique : il orchestre des
operations dont les implementations vivent dans les domaines C01-C07.
Un port `Operation` + un `OperationRegistry` permettent la decouverte
(/capabilities, /operations) et l'execution en travail borne.
"""

from __future__ import annotations

import threading
from dataclasses import dataclass, field
from typing import Any, Callable, Iterable, Mapping, Protocol, runtime_checkable

from anamu.application.errors import ContractError, OperationNotFound
from anamu.application.model import (
    Budget,
    Evaluation,
    Observation,
    Proposal,
    Rational,
    Span,
    Termination,
)

OPERATION_MODES = ("observe", "interpret", "propose", "transform", "evaluate", "correct")


@dataclass(frozen=True, slots=True)
class OperationSpec:
    operation_id: str
    version: str
    domain: str
    modes: tuple[str, ...]
    summary: str
    input_schema: Mapping[str, Any] = field(default_factory=dict)
    params_schema: Mapping[str, Any] = field(default_factory=dict)
    limits: tuple[str, ...] = ()
    knowledge_ref: str = ""
    required_modalities: tuple[str, ...] = ()
    optional_modalities: tuple[str, ...] = ()

    def to_dict(self) -> dict[str, Any]:
        return {
            "id": self.operation_id,
            "version": self.version,
            "domain": self.domain,
            "modes": list(self.modes),
            "summary": self.summary,
            "input_schema": dict(self.input_schema),
            "params_schema": dict(self.params_schema),
            "limits": list(self.limits),
            "knowledge_ref": self.knowledge_ref,
            "required_modalities": list(self.required_modalities),
            "optional_modalities": list(self.optional_modalities),
        }


class CancellationToken:
    """Annulation cooperative : le client peut demander l'arret ; le run
    n'est jamais abandonne silencieusement."""

    def __init__(self) -> None:
        self._event = threading.Event()

    def cancel(self) -> None:
        self._event.set()

    @property
    def cancelled(self) -> bool:
        return self._event.is_set()


@dataclass(frozen=True, slots=True)
class OperationRequest:
    """Demande d'execution sur un snapshot de revision (lecture seule)."""

    run_id: str
    project_id: str
    revision_id: str
    operation_id: str
    mode: str = "propose"
    scope: Span | None = None
    intent_ids: tuple[str, ...] = ()
    document_payload: Mapping[str, Any] = field(default_factory=dict)
    locks: tuple[Mapping[str, Any], ...] = ()
    intents: tuple[Mapping[str, Any], ...] = ()
    parameters: Mapping[str, Any] = field(default_factory=dict)
    seed: int | None = None
    budget: Budget = field(default_factory=Budget)


@dataclass(frozen=True, slots=True)
class OperationOutcome:
    """Sortie d'operation : observations, propositions, evaluations.

    `termination` distingue objectif satisfait, frontiere epuisee, budget
    epuise, donnees manquantes, annulation. Un resultat partiel est valide.
    """

    termination: Termination = Termination.OBJECTIVE_SATISFIED
    observations: tuple[Observation, ...] = ()
    proposals: tuple[Proposal, ...] = ()
    evaluations: tuple[Evaluation, ...] = ()
    conflicts: tuple[dict[str, Any], ...] = ()
    missing_inputs: tuple[str, ...] = ()
    limits: tuple[str, ...] = ()
    errors: tuple[str, ...] = ()
    artifact_payloads: tuple[dict[str, Any], ...] = ()
    steps_done: int = 0
    expansions: int = 0


@runtime_checkable
class Operation(Protocol):
    spec: OperationSpec

    def execute(
        self,
        request: OperationRequest,
        token: CancellationToken,
    ) -> OperationOutcome: ...


class OperationRegistry:
    """Catalogue d'operations : enregistrement, decouverte, execution."""

    def __init__(self) -> None:
        self._ops: dict[str, Operation] = {}

    def register(self, operation: Operation) -> None:
        spec = operation.spec
        if not spec.operation_id:
            raise ContractError("operation sans identifiant")
        for mode in spec.modes:
            if mode not in OPERATION_MODES:
                raise ContractError(f"mode d'operation inconnu: {mode}", details={"operation_id": spec.operation_id})
        self._ops[spec.operation_id] = operation

    def get(self, operation_id: str) -> Operation:
        try:
            return self._ops[operation_id]
        except KeyError:
            raise OperationNotFound(
                f"operation inconnue: {operation_id}", details={"operation_id": operation_id}
            ) from None

    def list(self, domain: str = "", mode: str = "") -> list[OperationSpec]:
        specs = [op.spec for op in self._ops.values()]
        if domain:
            specs = [s for s in specs if s.domain == domain]
        if mode:
            specs = [s for s in specs if mode in s.modes]
        return sorted(specs, key=lambda s: s.operation_id)

    def discover(self) -> dict[str, Any]:
        return {
            "operations": [s.to_dict() for s in self.list()],
            "modes": list(OPERATION_MODES),
        }

    def execute(
        self,
        operation_id: str,
        request: OperationRequest,
        token: CancellationToken,
    ) -> OperationOutcome:
        operation = self.get(operation_id)
        if request.mode and request.mode not in operation.spec.modes:
            raise ContractError(
                f"mode {request.mode!r} non disponible pour {operation_id}",
                details={"operation_id": operation_id, "available_modes": list(operation.spec.modes)},
            )
        return operation.execute(request, token)


def default_registry() -> OperationRegistry:
    """Catalogue de production vide : enregistrer explicitement les opérations réelles.

    Le port unique consommé par la façade verticale est
    `anamu.integration.ports` (voir `ParcoursVertical`) ; son catalogue par
    défaut n'expose que l'évaluateur réel enregistré là, jamais de
    placeholder. Ce registre applicatif reste vide par construction : aucun
    adaptateur de démonstration ne s'y enregistre implicitement. Pour la
    démonstration, utiliser `anamu.examples.reference_ops.demo_registry()`.
    """
    return OperationRegistry()


__all__ = [
    "OPERATION_MODES",
    "CancellationToken",
    "Operation",
    "OperationOutcome",
    "OperationRegistry",
    "OperationRequest",
    "OperationSpec",
    "default_registry",
]
