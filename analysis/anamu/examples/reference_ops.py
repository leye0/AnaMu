"""Operations de reference du service C08.

Adaptateurs mecaniques (sans theorie musicale) qui permettent de demontrer le
parcours complet : soumission, verrouillage, variantes, adoption, preuve et
artefact. Les operateurs musicaux reels (C01-C07) s'enregistrent derriere le
meme port `Operation` et remplacent progressivement ces implementations de
demonstration sans changer le contrat externe.
"""

from __future__ import annotations

import hashlib
import json
import random
from dataclasses import replace
from typing import Any, Mapping

from anamu.application.ids import new_id
from anamu.application.model import (
    Evaluation,
    EvaluationStatus,
    Feasibility,
    Observation,
    Patch,
    PatchOp,
    Proposal,
    RunResult,
    RunStatus,
    Termination,
)
from anamu.application.operations import (
    CancellationToken,
    OperationOutcome,
    OperationRegistry,
    OperationRequest,
    OperationSpec,
)

ENGINE_VERSION = "0.1.0"


def _events(payload: Mapping[str, Any]) -> list[dict[str, Any]]:
    raw = payload.get("events") or ()
    if isinstance(raw, (list, tuple)):
        return [dict(e) for e in raw if isinstance(e, Mapping)]
    return []


def _result_hash(payload: Mapping[str, Any]) -> str:
    blob = json.dumps(payload, sort_keys=True, separators=(",", ":"), default=str).encode("utf-8")
    return hashlib.sha256(blob).hexdigest()


def _locked_ids(locks: tuple[Mapping[str, Any], ...]) -> dict[str, set[str]]:
    out: dict[str, set[str]] = {"modify": set(), "delete": set(), "move": set(), "insert": set()}
    for lock in locks:
        effects = lock.get("effects") or ["modify", "delete"]
        for effect in effects:
            key = str(effect)
            out.setdefault(key, set()).update(str(x) for x in lock.get("target_ids") or ())
    return out


class DocumentSummaryOperation:
    """Observation mecanique : inventaire des evenements, voix, registre de champs."""

    spec = OperationSpec(
        operation_id="observe.document_summary",
        version=ENGINE_VERSION,
        domain="core",
        modes=("observe",),
        summary="Inventaire mecanique d'un document musical JSON (evenements, voix, etendues).",
        input_schema={"type": "object", "required": ["payload"]},
        params_schema={"type": "object"},
        limits=("Aucune interpretation harmonique, rythmique ou formelle.",),
    )

    def execute(self, request: OperationRequest, token: CancellationToken) -> OperationOutcome:
        events = _events(request.document_payload)
        if token.cancelled:
            return OperationOutcome(termination=Termination.CANCELLED)
        voices = sorted({str(e.get("voice", "")) for e in events if e.get("voice") is not None})
        pitches = [e.get("pitch") for e in events if isinstance(e.get("pitch"), (int, float))]
        summary = {
            "event_count": len(events),
            "voices": voices,
            "pitch_min": min(pitches) if pitches else None,
            "pitch_max": max(pitches) if pitches else None,
            "fields": sorted({k for e in events for k in e}),
        }
        obs = Observation(
            observation_id=new_id("observation"),
            summary=f"{len(events)} evenements, {len(voices)} voix",
            data=summary,
            algorithm=self.spec.operation_id,
            algorithm_version=self.spec.version,
            input_revision_id=request.revision_id,
            limitations=("Inventaire seulement, pas de theorie musicale.",),
        )
        return OperationOutcome(
            termination=Termination.OBJECTIVE_SATISFIED,
            observations=(obs,),
            steps_done=1,
        )


class EvaluateLocksOperation:
    """Evaluation mecanique : quelles cibles sont verrouillees pour une edition."""

    spec = OperationSpec(
        operation_id="evaluate.locks",
        version=ENGINE_VERSION,
        domain="core",
        modes=("evaluate",),
        summary="Rapport de couverture des verrouillages pour une liste d'editions.",
        input_schema={"type": "object", "required": ["payload"]},
        params_schema={"type": "object", "properties": {"actions": {"type": "array"}}},
        limits=("La semantique indirecte avancee depend des operateurs de domaine.",),
    )

    def execute(self, request: OperationRequest, token: CancellationToken) -> OperationOutcome:
        locks = _locked_ids(request.locks)
        actions = request.parameters.get("actions") or []
        violations = []
        evaluations = []
        for item in actions:
            action = str(item.get("action", ""))
            target = str(item.get("target_id", ""))
            effect = {"update": "modify", "delete": "delete", "move": "move", "create": "insert"}.get(action, "modify")
            blocked = target in locks.get(effect, set())
            evaluations.append(
                Evaluation(
                    evaluation_id=new_id("evaluation"),
                    status=EvaluationStatus.VIOLATED if blocked else EvaluationStatus.SATISFIED,
                    level="lock",
                    summary=f"{action} {target} {'bloque' if blocked else 'libre'}",
                    measures={"blocked": blocked},
                    subject_id=target,
                )
            )
            if blocked:
                violations.append({"action": action, "target_id": target, "reason": "lock_violation"})
        return OperationOutcome(
            termination=Termination.OBJECTIVE_SATISFIED if not violations else Termination.PROVEN_INFEASIBLE,
            evaluations=tuple(evaluations),
            conflicts=tuple(violations),
            steps_done=max(1, len(actions)),
        )


class ProposeVariantsOperation:
    """Generation mecanique de variantes deterministes, soumises aux verrouillages.

    Chaque variante est un patch : deplacement de champ numerique `pitch` sur
    les evenements non verrouilles. Ceci est un generateur de demonstration
    pour exercer le contrat de proposition, pas un harmoniseur.
    """

    spec = OperationSpec(
        operation_id="propose.variants",
        version=ENGINE_VERSION,
        domain="core",
        modes=("propose",),
        summary="Variantes mecaniques deterministes (champ pitch) respectant les verrouillages.",
        input_schema={"type": "object", "required": ["payload"]},
        params_schema={"type": "object", "properties": {"variant_count": {"type": "integer"}}},
        limits=("Pas de theorie harmonique ; les variantes sont des perturbations de champ.",),
    )

    def execute(self, request: OperationRequest, token: CancellationToken) -> OperationOutcome:
        events = _events(request.document_payload)
        if not events:
            return OperationOutcome(
                termination=Termination.MISSING_EVIDENCE,
                missing_inputs=("payload.events",),
            )
        locks = _locked_ids(request.locks)
        locked = locks.get("modify", set()) | locks.get("move", set())
        rng = random.Random(request.seed)
        count = int(request.parameters.get("variant_count") or request.budget.max_results or 3)
        count = max(1, min(count, request.budget.max_results or 8))
        proposals = []
        limits: list[str] = []
        expansions = 0
        for i in range(count):
            if token.cancelled:
                return OperationOutcome(
                    termination=Termination.CANCELLED,
                    proposals=tuple(proposals),
                    limits=tuple(limits + ["Annulation demandee ; variantes partielles conservees."]),
                    expansions=expansions,
                    steps_done=i,
                )
            delta = rng.choice([-2, -1, 1, 2, 3])
            ops = []
            for event in events:
                target = str(event.get("id", ""))
                if not target or target in locked:
                    continue
                if "pitch" not in event:
                    continue
                try:
                    pitch = int(event.get("pitch"))
                except (TypeError, ValueError):
                    continue
                ops.append(PatchOp(action="update", target_id=target, fields={"pitch": pitch + delta}))
                expansions += 1
                if expansions >= request.budget.max_expansions:
                    limits.append("Budget d'expansions atteint.")
                    break
            if not ops:
                limits.append("Aucune cible libre pour une variante ; verrouillages ou champs absents.")
                break
            patch = Patch(
                patch_id=new_id("patch"),
                base_revision_id=request.revision_id,
                ops=tuple(ops),
                preconditions=("locks_intact",),
                expected_effects=(f"pitch_delta:{delta}",),
            )
            proposals.append(
                Proposal(
                    proposal_id=new_id("proposal"),
                    run_id=request.run_id,
                    base_revision_id=request.revision_id,
                    feasibility=Feasibility.SATISFIED,
                    patch=patch,
                    explanation_id=new_id("explanation"),
                    limits=("Variante de demonstration, pas d'evaluation harmonique.",),
                    parameters={"variant_index": i, "pitch_delta": delta},
                )
            )
            if expansions >= request.budget.max_expansions:
                break
        termination = (
            Termination.OBJECTIVE_SATISFIED
            if proposals
            else (Termination.CANCELLED if token.cancelled else Termination.FRONTIER_EXHAUSTED)
        )
        if proposals and expansions >= request.budget.max_expansions and len(proposals) < count:
            termination = Termination.BUDGET_EXHAUSTED
        return OperationOutcome(
            termination=termination,
            proposals=tuple(proposals),
            limits=tuple(limits),
            expansions=expansions,
            steps_done=len(proposals),
        )


class TransposeFieldOperation:
    """Transformation mecanique : decalage uniforme d'un champ numerique."""

    spec = OperationSpec(
        operation_id="transform.transpose_field",
        version=ENGINE_VERSION,
        domain="core",
        modes=("transform",),
        summary="Decalage uniforme d'un champ numerique sur les evenements non verrouilles.",
        input_schema={"type": "object", "required": ["payload"]},
        params_schema={
            "type": "object",
            "properties": {"field": {"type": "string"}, "delta": {"type": "integer"}},
        },
        limits=("Transformation de champ, sans contexte tonal ou modal.",),
    )

    def execute(self, request: OperationRequest, token: CancellationToken) -> OperationOutcome:
        events = _events(request.document_payload)
        field_name = str(request.parameters.get("field") or "pitch")
        delta = int(request.parameters.get("delta") or 0)
        locks = _locked_ids(request.locks)
        locked = locks.get("modify", set())
        if token.cancelled:
            return OperationOutcome(termination=Termination.CANCELLED)
        ops = []
        for event in events:
            target = str(event.get("id", ""))
            if not target or target in locked:
                continue
            if field_name not in event:
                continue
            try:
                value = int(event.get(field_name))
            except (TypeError, ValueError):
                continue
            ops.append(PatchOp(action="update", target_id=target, fields={field_name: value + delta}))
        if not ops:
            return OperationOutcome(
                termination=Termination.MISSING_EVIDENCE,
                missing_inputs=(f"payload.events.{field_name}",),
                limits=("Aucun evenement editable ou champ absent.",),
            )
        patch = Patch(
            patch_id=new_id("patch"),
            base_revision_id=request.revision_id,
            ops=tuple(ops),
            preconditions=("locks_intact",),
            expected_effects=(f"{field_name}_delta:{delta}",),
        )
        proposal = Proposal(
            proposal_id=new_id("proposal"),
            run_id=request.run_id,
            base_revision_id=request.revision_id,
            feasibility=Feasibility.SATISFIED,
            patch=patch,
            explanation_id=new_id("explanation"),
            parameters={"field": field_name, "delta": delta},
        )
        return OperationOutcome(
            termination=Termination.OBJECTIVE_SATISFIED,
            proposals=(proposal,),
            steps_done=1,
        )


REFERENCE_OPERATIONS = (
    DocumentSummaryOperation,
    EvaluateLocksOperation,
    ProposeVariantsOperation,
    TransposeFieldOperation,
)


def register_reference_operations(registry: OperationRegistry) -> None:
    for cls in REFERENCE_OPERATIONS:
        registry.register(cls())


def outcome_to_run_result(
    request: OperationRequest,
    outcome: OperationOutcome,
    *,
    run_id: str,
    status: RunStatus | None = None,
) -> RunResult:
    if status is None:
        if outcome.termination is Termination.CANCELLED:
            status = RunStatus.CANCELLED
        elif outcome.termination in (Termination.OBJECTIVE_SATISFIED, Termination.FRONTIER_EXHAUSTED):
            status = RunStatus.COMPLETED
        elif outcome.termination in (Termination.BUDGET_EXHAUSTED, Termination.MISSING_EVIDENCE):
            status = RunStatus.PARTIAL
        elif outcome.termination is Termination.PROVEN_INFEASIBLE:
            status = RunStatus.BLOCKED
        else:
            status = RunStatus.FAILED
    return RunResult(
        run_id=run_id,
        base_revision_id=request.revision_id,
        status=status,
        termination=outcome.termination,
        operation_id=request.operation_id,
        proposals=outcome.proposals,
        observations=outcome.observations,
        evaluations=outcome.evaluations,
        conflicts=outcome.conflicts,
        missing_inputs=outcome.missing_inputs,
        limits=outcome.limits,
        errors=outcome.errors,
        reproducibility=_repro(request),
    )


def _repro(request: OperationRequest):
    from anamu.application.model import Reproducibility

    return Reproducibility(
        seed=request.seed,
        engine_version=ENGINE_VERSION,
        knowledge_fingerprint=_result_hash({"op": request.operation_id, "v": ENGINE_VERSION})[:16],
        operation_version=ENGINE_VERSION,
    )


__all__ = [
    "DocumentSummaryOperation",
    "EvaluateLocksOperation",
    "ProposeVariantsOperation",
    "REFERENCE_OPERATIONS",
    "TransposeFieldOperation",
    "demo_registry",
    "outcome_to_run_result",
    "register_reference_operations",
]


def demo_registry() -> OperationRegistry:
    registry = OperationRegistry()
    register_reference_operations(registry)
    return registry
