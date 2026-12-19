"""Adaptateurs de parcours C09 : operations contractuelles, sans savoir musical.

Ces operations servent a **demontrer le contrat** (registre, contexte immuable,
RunResult, bornes, propositions, preuves) tant que les chantiers de domaine
n'ont pas enregistre leurs operations reelles. Elles sont marquee
`placeholder=True` : aucun verdict musical n'en est tiré, aucune regle
d'harmonie, de prosodie ou de synthese n'est implementee ici.

Remplacement attendu : C02 enregistre le catalogue fin, C03 les operations
harmoniques/contrapuntiques, C04 le materiau et la forme, C05 l'arrangement,
C06 la realisation. A la disparition de ces adaptateurs, le registre ne doit
plus exposer que des operations de domaine authentiques.
"""

from __future__ import annotations

from collections.abc import Mapping
from typing import Any

from anamu.application.ids import new_id
from anamu.application.model import (
    Evaluation,
    EvaluationStatus,
    Feasibility,
    Observation,
    Patch,
    PatchOp,
    Proposal,
    Revision,
    RunResult,
    RunStatus,
    Termination,
)
from anamu.integration.ports import OperationContext, OperationRegistry, OperationSpec

CLOCK_DEFAULT = "score-qn"


def _events(revision: Revision) -> list[dict[str, Any]]:
    payload = revision.document.payload if revision.document is not None else {}
    raw = payload.get("events") or ()
    return [dict(item) for item in raw if isinstance(item, Mapping)]


def observe_document(context: OperationContext) -> RunResult:
    """Observation structurelle (comptages, voix, horloges) : aucune lecture musicale."""
    revision = context.revision
    if revision.document is None:
        return RunResult(
            run_id=new_id("run"),
            base_revision_id=revision.revision_id,
            status=RunStatus.BLOCKED,
            termination=Termination.MISSING_EVIDENCE,
            operation_id="c09.observe_document",
            missing_inputs=("document",),
            limits=("adaptateur de parcours C09 : aucune operation de domaine enregistree",),
        )

    events = _events(revision)
    voices = sorted({str(e.get("voice", "")) for e in events})
    clocks = sorted({str(e.get("clock_id", CLOCK_DEFAULT)) for e in events})
    pitches = [int(e["pitch"]) for e in events if isinstance(e.get("pitch"), int)]

    observation = Observation(
        observation_id=new_id("observation"),
        summary=f"{len(events)} evenement(s), {len(voices)} voix, {len(clocks)} horloge(s)",
        data={
            "event_count": len(events),
            "voices": voices,
            "clocks": clocks,
            "pitch_min": min(pitches) if pitches else None,
            "pitch_max": max(pitches) if pitches else None,
        },
        algorithm="c09.observe_document",
        algorithm_version="0.1.0",
        limitations=("observation structurelle : aucune capacite musicale revendiquee",),
        input_revision_id=revision.revision_id,
    )
    return RunResult(
        run_id=new_id("run"),
        base_revision_id=revision.revision_id,
        status=RunStatus.COMPLETED,
        termination=Termination.OBJECTIVE_SATISFIED,
        operation_id="c09.observe_document",
        observations=(observation,),
        limits=("adaptateur de parcours C09 : remplace par les operations C01-C07",),
    )


def propose_event(context: OperationContext) -> RunResult:
    """Proposition contractuelle : ajoute un evenement decrit par les parametres.

    Aucune validation musicale : structure uniquement (presence et forme des champs).
    """
    revision = context.revision
    params = dict(context.params)
    missing = [name for name in ("pitch", "start", "duration", "voice") if name not in params]
    if missing:
        return RunResult(
            run_id=new_id("run"),
            base_revision_id=revision.revision_id,
            status=RunStatus.BLOCKED,
            termination=Termination.MISSING_EVIDENCE,
            operation_id="c09.propose_event",
            missing_inputs=tuple(missing),
            limits=("adaptateur de parcours C09 : aucune regle musicale appliquee",),
        )

    target_id = str(params.get("event_id") or new_id("command"))
    fields: dict[str, Any] = {
        "pitch": int(params["pitch"]),
        "start": list(params["start"]) if isinstance(params["start"], (list, tuple)) else params["start"],
        "duration": list(params["duration"])
        if isinstance(params["duration"], (list, tuple))
        else params["duration"],
        "voice": str(params["voice"]),
        "clock_id": str(params.get("clock_id", CLOCK_DEFAULT)),
    }
    if "velocity" in params:
        fields["velocity"] = int(params["velocity"])
    derived_from = str(params.get("intent_id") or "")

    patch = Patch(
        patch_id=new_id("patch"),
        base_revision_id=revision.revision_id,
        ops=(PatchOp(action="create", target_id=target_id, fields=fields, derived_from=derived_from),),
    )
    evaluation = Evaluation(
        evaluation_id=new_id("evaluation"),
        status=EvaluationStatus.NO_MATCHING_OBSERVATION,
        level="structurel",
        summary="aucune evaluation musicale disponible : adaptateur de parcours",
        subject_id=target_id,
    )
    proposal = Proposal(
        proposal_id=new_id("proposal"),
        run_id=new_id("run"),
        base_revision_id=revision.revision_id,
        feasibility=Feasibility.SATISFIED,
        patch=patch,
        evaluation_ids=(evaluation.evaluation_id,),
        limits=("adaptateur de parcours C09 : faisabilite structurelle uniquement",),
        parameters={k: params[k] for k in sorted(params)},
    )
    return RunResult(
        run_id=proposal.run_id,
        base_revision_id=revision.revision_id,
        status=RunStatus.COMPLETED,
        termination=Termination.OBJECTIVE_SATISFIED,
        operation_id="c09.propose_event",
        proposals=(proposal,),
        evaluations=(evaluation,),
        limits=("adaptateur de parcours C09 : a remplacer par une operation de domaine",),
    )



def propose_update(context: OperationContext) -> RunResult:
    """Proposition contractuelle de modification d'un evenement existant.

    Sert a exercer le garde-fou des verrouillages a l'adoption : aucune regle
    musicale n'est appliquee, seuls les champs fournis sont proposes.
    """
    revision = context.revision
    params = dict(context.params)
    target_id = str(params.get("target_id") or "")
    fields = dict(params.get("fields") or {})
    if not target_id or not fields:
        return RunResult(
            run_id=new_id("run"),
            base_revision_id=revision.revision_id,
            status=RunStatus.BLOCKED,
            termination=Termination.MISSING_EVIDENCE,
            operation_id="c09.propose_update",
            missing_inputs=tuple(k for k in ("target_id", "fields") if k not in params or not params[k]),
            limits=("adaptateur de parcours C09 : aucune regle musicale appliquee",),
        )

    patch = Patch(
        patch_id=new_id("patch"),
        base_revision_id=revision.revision_id,
        ops=(PatchOp(action="update", target_id=target_id, fields=fields),),
    )
    proposal = Proposal(
        proposal_id=new_id("proposal"),
        run_id=new_id("run"),
        base_revision_id=revision.revision_id,
        feasibility=Feasibility.SATISFIED,
        patch=patch,
        limits=("adaptateur de parcours C09 : faisabilite structurelle uniquement",),
        parameters={k: params[k] for k in sorted(params)},
    )
    return RunResult(
        run_id=proposal.run_id,
        base_revision_id=revision.revision_id,
        status=RunStatus.COMPLETED,
        termination=Termination.OBJECTIVE_SATISFIED,
        operation_id="c09.propose_update",
        proposals=(proposal,),
        limits=("adaptateur de parcours C09 : a remplacer par une operation de domaine",),
    )


def register_reference_operations(registry: OperationRegistry) -> OperationRegistry:
    """Enregistre les adaptateurs de parcours (a retirer quand les domaines arrivent)."""
    registry.register(
        OperationSpec(
            operation_id="c09.observe_document",
            version="0.1.0",
            objective="Compter evenements, voix et horloges d'un document (structurel)",
            handler=observe_document,
            domains=("integration",),
            capabilities=("observe", "structure"),
            family="observe",
            owner="C09",
            placeholder=True,
            limitations=("aucun savoir musical : adaptateur de parcours",),
        )
    )
    registry.register(
        OperationSpec(
            operation_id="c09.propose_update",
            version="0.1.0",
            objective="Proposer la modification d'un evenement (contrat uniquement)",
            handler=propose_update,
            domains=("integration",),
            capabilities=("correct", "transform"),
            family="correct",
            owner="C09",
            placeholder=True,
            limitations=("aucune regle musicale : contrat de proposition seulement",),
        )
    )
    registry.register(
        OperationSpec(
            operation_id="c09.propose_event",
            version="0.1.0",
            objective="Proposer un evenement decrit par parametres (contrat uniquement)",
            handler=propose_event,
            domains=("integration",),
            capabilities=("build", "propose"),
            family="build",
            owner="C09",
            placeholder=True,
            limitations=("aucune regle musicale : contrat de proposition seulement",),
        )
    )
    return registry


__all__ = [
    "observe_document",
    "propose_event",
    "propose_update",
    "register_reference_operations",
]