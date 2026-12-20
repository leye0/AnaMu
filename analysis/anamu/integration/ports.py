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

import hashlib
import json
import re
import time
from collections.abc import Callable, Mapping
from dataclasses import dataclass, field, replace
from typing import Any

from anamu.application.errors import AnaMuError, OperationNotFound, ValidationFailed
from anamu.application.ids import new_id
from anamu.application.model import (
    Budget,
    Evaluation,
    EvaluationStatus,
    Observation,
    Rational,
    Reproducibility,
    Revision,
    RunResult,
    RunStatus,
    Span,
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


#: evaluateur musical existant expose par ce port (provenance, jamais reinvente ici)
HARMONIC_INTENT_EVALUATOR = "anamu_analysis.harmonic_intent.evaluate_harmonic_intent"
HARMONIC_INTENT_OPERATION_ID = "harmony.evaluate_harmonic_intent"
HARMONIC_INTENT_LIMITATIONS = (
    "exact scoped candidate evidence only; absence is not musical impossibility",
    "no certified function, key, style, or aesthetic score",
    "coordonnee midi_ticks uniquement (PPQ du document pour les portees projetees)",
    "les observations sont celles fournies (revue ou contexte params) : aucun detecteur n'est relance ici",
)

_HARMONIC_EVALUATION_STATUS = {
    "supported": EvaluationStatus.SATISFIED,
    "avoidance_conflict": EvaluationStatus.VIOLATED,
    "not_demonstrated": EvaluationStatus.UNKNOWN,
    "blocked_input_or_detector": EvaluationStatus.UNKNOWN,
}


def _harmonic_rows(value: Any) -> tuple[tuple[Mapping[str, Any], ...], tuple[str, ...]]:
    """Lignes (observations, execution) JSON uniquement ; rien n'est fabrique."""
    if not isinstance(value, Mapping):
        return ((), ()), ("params.harmonic_observations",)
    observations = value.get("observations")
    execution = value.get("execution")
    missing = []
    if not isinstance(observations, (list, tuple)):
        missing.append("params.harmonic_observations.observations")
        observations = ()
    if not isinstance(execution, (list, tuple)):
        missing.append("params.harmonic_observations.execution")
        execution = ()
    return (
        tuple(row for row in observations if isinstance(row, Mapping)),
        tuple(row for row in execution if isinstance(row, Mapping)),
    ), tuple(missing)


def _declared_end_tick(document_payload: Mapping[str, Any], observations: Any) -> int | None:
    """Fin declaree preference : end_tick explicite, sinon source_features.

    Jamais la projections des portees observees : une absence au-dela de la
    derniere observation ne doit pas etre confondue avec une absence prouvee.
    """
    for candidate in (document_payload.get("end_tick"), document_payload.get("source_features")):
        if isinstance(candidate, int) and not isinstance(candidate, bool) and candidate > 0:
            return candidate
        if isinstance(candidate, Mapping):
            value = candidate.get("end_tick")
            if isinstance(value, int) and not isinstance(value, bool) and value > 0:
                return value
    return None


def evaluate_harmonic_intent_operation(context: OperationContext) -> RunResult:
    """Evalue les intentions harmoniques explicites d'une revision.

    Adaptateur mince du port unique `integration.ports` vers l'evaluateur
    historique `anamu_analysis.harmonic_intent.evaluate_harmonic_intent`
    (import paresseux : ``anamu`` ne depend pas de ``anamu_analysis`` a
    l'import, et le module historique ne connait pas ce port). Aucune regle
    musicale n'est ajoutee : les contraintes, les observations de detecteurs
    et la portee midi_ticks restent ceux de l'evaluateur.

    Entrees (params, snapshot de revision immuable) :
    - ``harmonic_intent_spec`` : mapping ``{coordinate_system, constraints}``
      au format de l'evaluateur (requis) ;
    - ``harmonic_observations`` : ``{observations, execution}`` produits par
      le moteur historique, ou reutilises depuis le payload du document sous
      ``harmonic_observations`` quand aucun parametre n'est fourni ;
    - ``profile`` : profil declare (defaut ``"unknown"``) ;
    - ``end_tick`` : fin explicite, sinon ``end_tick`` du payload ou de
      ``source_features``, sinon refuse (voir ``missing_inputs``).

    Observations (provenance moteur) et interpretations (lectures des
    contraintes) restent separees : chaque evaluation cite les indices
    d'observations temoins, les lectures substitutives sont conservees a
    part avec leur base, et un statut ``blocked_input_or_detector`` ou une
    absence de temoin ne sont jamais promus en refutation.
    """
    revision = context.revision
    params = dict(context.params)
    payload = dict(revision.document.payload) if revision.document is not None else {}

    missing: list[str] = []
    spec = params.get("harmonic_intent_spec")
    if not isinstance(spec, Mapping):
        missing.append("params.harmonic_intent_spec")

    declared = params.get("harmonic_observations")
    if declared is None:
        declared = payload.get("harmonic_observations")
    (observations, execution), rows_missing = _harmonic_rows(declared)
    missing.extend(rows_missing)

    profile = str(params.get("profile") or "unknown")
    end_tick = params.get("end_tick")
    if not (isinstance(end_tick, int) and not isinstance(end_tick, bool) and end_tick > 0):
        end_tick = _declared_end_tick(payload, observations)
    if end_tick is None:
        missing.append("end_tick")

    if missing:
        return RunResult(
            run_id=new_id("run"),
            base_revision_id=revision.revision_id,
            status=RunStatus.BLOCKED,
            termination=Termination.MISSING_EVIDENCE,
            operation_id=HARMONIC_INTENT_OPERATION_ID,
            missing_inputs=tuple(missing),
            limits=HARMONIC_INTENT_LIMITATIONS,
        )

    from anamu_analysis.harmonic_intent import evaluate_harmonic_intent

    try:
        report = evaluate_harmonic_intent(list(observations), list(execution), dict(spec), int(end_tick), profile)
    except (KeyError, TypeError, ValueError) as exc:
        return RunResult(
            run_id=new_id("run"),
            base_revision_id=revision.revision_id,
            status=RunStatus.BLOCKED,
            termination=Termination.MISSING_EVIDENCE,
            operation_id=HARMONIC_INTENT_OPERATION_ID,
            errors=(f"specification d'intention invalide: {exc}",),
            limits=HARMONIC_INTENT_LIMITATIONS,
        )

    spec_sha256 = hashlib.sha256(
        json.dumps(dict(spec), sort_keys=True, separators=(",", ":"), default=str).encode("utf-8")
    ).hexdigest()
    provenance = {
        "evaluator": HARMONIC_INTENT_EVALUATOR,
        "operation_id": HARMONIC_INTENT_OPERATION_ID,
        "spec_sha256": spec_sha256,
        "profile": profile,
        "end_tick": int(end_tick),
        "coordinate_system": "midi_ticks",
        "observation_count": len(observations),
        "execution_count": len(execution),
        "input_revision_id": revision.revision_id,
    }
    ppq = payload.get("ticks_per_quarter")
    ppq = ppq if isinstance(ppq, int) and ppq > 0 else None

    def span_for(span_ticks: Any) -> Span | None:
        if ppq is None or not isinstance(span_ticks, (list, tuple)) or len(span_ticks) != 2:
            return None
        return Span(
            clock_id="midi_ticks",
            start=Rational(int(span_ticks[0]), ppq),
            end=Rational(int(span_ticks[1]), ppq),
            scope="midi_ticks",
        )

    evaluations: list[Evaluation] = []
    conflicts: list[dict[str, Any]] = []
    for row in report["constraints"]:
        status = str(row["status"])
        measures: dict[str, Any] = {
            "harmonic_intent_status": status,
            "expect": row["expect"],
            "match": dict(row["match"]),
            "matching_witnesses": list(row["matching_witnesses"]),
            "substitution_only_witnesses": list(row["substitution_only_witnesses"]),
            "other_readings": list(row["other_readings"]),
            "provenance": provenance,
        }
        evaluation = Evaluation(
            evaluation_id=new_id("evaluation"),
            status=_HARMONIC_EVALUATION_STATUS.get(status, EvaluationStatus.UNKNOWN),
            level=f"harmonic_intent:{row['kind']}",
            span=span_for(row.get("span_ticks")),
            summary=f"{row['id']} ({row['kind']}, expect={row['expect']}): {status}",
            measures=measures,
            constraint_id=str(row["id"]),
        )
        evaluations.append(evaluation)
        if status == "avoidance_conflict":
            conflicts.append(
                {
                    "constraint_id": str(row["id"]),
                    "kind": row["kind"],
                    "expect": row["expect"],
                    "status": status,
                    "evaluation_id": evaluation.evaluation_id,
                    "matching_witnesses": list(row["matching_witnesses"]),
                    "reason": "avoided relation observed; conditional conflict, not impossibility",
                }
            )

    def _counts(rows: Any, key: str) -> dict[str, int]:
        out: dict[str, int] = {}
        for row in rows:
            if isinstance(row, Mapping):
                name = str(row.get(key) or "")
                if name:
                    out[name] = out.get(name, 0) + 1
        return dict(sorted(out.items()))

    rows_fingerprint = hashlib.sha256(
        json.dumps([dict(row) for row in observations], default=str, separators=(",", ":")).encode("utf-8")
        + json.dumps([dict(row) for row in execution], default=str, separators=(",", ":")).encode("utf-8")
    ).hexdigest()
    observed_rows = Observation(
        observation_id=new_id("observation"),
        summary=f"{len(observations)} observation(s) moteur, {len(execution)} execution(s): provenance de l'evaluateur, interpretations separees en evaluations",
        data={
            **provenance,
            "rows_fingerprint": rows_fingerprint,
            "observation_kinds": _counts(observations, "kind"),
            "observation_detectors": _counts(observations, "detector"),
            "execution_statuses": _counts(execution, "status"),
            "rows_location": "params.harmonic_observations ou payload.harmonic_observations (lignes moteur citees par indice dans les evaluations ; non recopies ici : cles entieres hors codec C08)",
            "interpretations_location": "evaluations[].measures (lecture par contrainte, temoins et lectures substitutives separees)",
        },
        algorithm=HARMONIC_INTENT_EVALUATOR,
        input_revision_id=revision.revision_id,
        limitations=HARMONIC_INTENT_LIMITATIONS,
    )
    unknown = any(
        row["status"] in ("blocked_input_or_detector", "not_demonstrated") for row in report["constraints"]
    )
    return RunResult(
        run_id=new_id("run"),
        base_revision_id=revision.revision_id,
        status=RunStatus.PARTIAL if unknown else RunStatus.COMPLETED,
        termination=Termination.MISSING_EVIDENCE if unknown else Termination.OBJECTIVE_SATISFIED,
        operation_id=HARMONIC_INTENT_OPERATION_ID,
        observations=(observed_rows,),
        evaluations=tuple(evaluations),
        conflicts=tuple(conflicts),
        limits=HARMONIC_INTENT_LIMITATIONS,
        reproducibility=Reproducibility(
            engine_version=ENGINE_VERSION,
            operation_version=f"{HARMONIC_INTENT_OPERATION_ID}@1.0.0",
        ),
    )


HARMONIC_INTENT_SPEC = OperationSpec(
    operation_id=HARMONIC_INTENT_OPERATION_ID,
    version="1.0.0",
    objective=(
        "Evaluer des intentions harmoniques explicites (require/avoid) sur les "
        "observations du moteur via evaluate_harmonic_intent ; absence ≠ refutation"
    ),
    handler=evaluate_harmonic_intent_operation,
    domains=("harmony",),
    capabilities=("evaluate", "interpret"),
    family="evaluate",
    owner="C02",
    placeholder=False,
    limitations=HARMONIC_INTENT_LIMITATIONS,
)


def _register_harmonic_evaluator(registry: OperationRegistry) -> OperationRegistry:
    if not registry.has(HARMONIC_INTENT_SPEC.operation_id):
        registry.register(HARMONIC_INTENT_SPEC)
    return registry


def default_registry() -> OperationRegistry:
    """Catalogue de production : uniquement l'evaluateur reel enregistre.

    Aucune operation placeholder n'est proposee par defaut : les adaptateurs
    de demonstration restent explicites (`anamu.examples.integration_ops`).
    """
    return _register_harmonic_evaluator(OperationRegistry())


__all__ = [
    "ENGINE_VERSION",
    "HARMONIC_INTENT_EVALUATOR",
    "HARMONIC_INTENT_LIMITATIONS",
    "HARMONIC_INTENT_OPERATION_ID",
    "HARMONIC_INTENT_SPEC",
    "OPERATION_FAMILIES",
    "OperationContext",
    "OperationRegistry",
    "OperationSpec",
    "default_registry",
    "evaluate_harmonic_intent_operation",
]