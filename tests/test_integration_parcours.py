"""Integration verticale C09 : parcours J1 (projet, verrou, run, adoption)."""

from __future__ import annotations

import pytest

from anamu.application.errors import (
    IdempotencyConflict,
    LockViolation,
    NotFound,
    OperationNotFound,
    RevisionConflict,
)
from anamu.application.ids import new_id
from anamu.application.model import (
    Authority,
    Budget,
    Feasibility,
    Intent,
    Lock,
    LockEffect,
    LockKind,
    MusicalDocument,
    Patch,
    PatchOp,
    Proposal,
    Revision,
    RunResult,
    RunStatus,
    Termination,
)
from anamu.application.store import InMemoryStore
from anamu.integration.operations import register_reference_operations
from anamu.integration.ports import OperationContext, OperationRegistry, OperationSpec
from anamu.integration.parcours import ParcoursVertical, verifier_verrous


def _document(events: list[dict] | None = None) -> MusicalDocument:
    return MusicalDocument(
        payload={
            "document_id": new_id("command"),
            "events": events
            or [
                {"id": "e1", "pitch": 60, "start": [0, 1], "duration": [1, 4], "voice": "melody"},
                {"id": "e2", "pitch": 64, "start": [1, 4], "duration": [1, 4], "voice": "melody"},
            ],
        }
    )


def _parcours(**kwargs) -> ParcoursVertical:
    registry = register_reference_operations(OperationRegistry())
    return ParcoursVertical(InMemoryStore(), registry, **kwargs)


def _spec_update_locked() -> OperationSpec:
    """Operation de domaine (simulee) : tente de modifier un evenement verrouille."""

    def handler(ctx: OperationContext) -> RunResult:
        patch = Patch(
            patch_id=new_id("patch"),
            base_revision_id=ctx.revision.revision_id,
            ops=(PatchOp(action="update", target_id="e1", fields={"pitch": 61}),),
        )
        proposal = Proposal(
            proposal_id=new_id("proposal"),
            run_id=new_id("run"),
            base_revision_id=ctx.revision.revision_id,
            patch=patch,
            feasibility=Feasibility.VIOLATED,
        )
        return RunResult(
            run_id=proposal.run_id,
            base_revision_id=ctx.revision.revision_id,
            status=RunStatus.COMPLETED,
            termination=Termination.OBJECTIVE_SATISFIED,
            operation_id="c03.test_update",
            proposals=(proposal,),
        )

    return OperationSpec(
        operation_id="c03.test_update",
        version="1.0.0",
        objective="tente une modification d'une note verrouillee",
        handler=handler,
        domains=("harmony",),
        capabilities=("correct",),
        family="correct",
        owner="C03-test",
    )


# --------------------------------------------------------------------------- #
# Creation et edition
# --------------------------------------------------------------------------- #


def test_creer_projet_ecrit_projet_et_revision():
    parcours = _parcours()
    project, revision = parcours.creer_projet("oeuvre", _document())
    assert project.head_revision_id == revision.revision_id
    assert parcours.head(project.project_id).revision_id == revision.revision_id
    assert parcours.etat_projet(project.project_id)["revision_count"] == 1
    assert parcours.trace[0].action == "creer_projet"


def test_intention_et_verrouillage_creent_une_chaine_append_only():
    parcours = _parcours()
    project, r0 = parcours.creer_projet("oeuvre", _document())
    r1 = parcours.declarer_intention(
        Intent(intent_id=new_id("intent"), objective="melodie verrouillee", authority=Authority.HUMAN),
        project_id=project.project_id,
    )
    r2 = parcours.verrouiller(
        Lock(
            lock_id=new_id("lock"),
            target_ids=("e1",),
            kind=LockKind.IDENTITY,
            effects=(LockEffect.MODIFY, LockEffect.DELETE),
        ),
        project_id=project.project_id,
    )

    assert r1.parent_id == r0.revision_id
    assert r2.parent_id == r1.revision_id
    assert r2.project_id == project.project_id

    # l'historique est immuable : la revision initiale n'a pas change
    head = parcours.head(project.project_id)
    assert head.intents and head.locks
    assert parcours.etat_projet(project.project_id)["revision_count"] == 3
    assert [e.action for e in parcours.trace] == ["creer_projet", "appliquer_commandes", "appliquer_commandes"]


def test_conflit_de_revision_sans_rebase():
    parcours = _parcours()
    project, r0 = parcours.creer_projet("oeuvre", _document())
    # un autre ecrivain deplace legitimement la tete
    r1 = parcours.declarer_intention(
        Intent(intent_id=new_id("intent"), objective="intention d'un autre ecrivain"),
        project_id=project.project_id,
    )
    with pytest.raises(RevisionConflict) as excinfo:
        parcours.appliquer_commandes(
            project.project_id,
            [{"op": "set_meta", "data": {"a": 1}}],
            expected_revision_id=r0.revision_id,
        )
    assert excinfo.value.expected_revision_id == r0.revision_id
    assert excinfo.value.current_revision_id == r1.revision_id
    assert excinfo.value.http_status == 409
    assert excinfo.value.recoverable is True


def test_commandes_inconnues_et_cibles_absentes():
    parcours = _parcours()
    project, _ = parcours.creer_projet("oeuvre", _document())
    with pytest.raises(NotFound):
        parcours.appliquer_commandes(
            project.project_id,
            [{"op": "remove_intent", "data": {"intent_id": "int-absent"}}],
        )
    with pytest.raises(LockViolation):
        parcours.appliquer_commandes(
            project.project_id,
            [
                {
                    "op": "apply_patch",
                    "data": {"ops": [{"action": "delete", "target_id": "inexistant"}]},
                }
            ],
        )


def test_patch_respecte_les_verrouillages():
    parcours = _parcours()
    project, _ = parcours.creer_projet("oeuvre", _document())
    parcours.verrouiller(
        Lock(
            lock_id=new_id("lock"),
            target_ids=("e1",),
            kind=LockKind.CONTENT,
            effects=(LockEffect.MODIFY, LockEffect.DELETE),
        ),
        project_id=project.project_id,
    )
    with pytest.raises(LockViolation) as excinfo:
        parcours.appliquer_commandes(
            project.project_id,
            [
                {
                    "op": "apply_patch",
                    "data": {"ops": [{"action": "update", "target_id": "e1", "fields": {"pitch": 90}}]},
                }
            ],
        )
    details = excinfo.value.details
    assert details["violations"][0]["target_id"] == "e1"
    assert details["violations"][0]["lock_id"]

    # une insertion hors de la portee verrouillee reste possible
    revision = parcours.appliquer_commandes(
        project.project_id,
        [
            {
                "op": "apply_patch",
                "data": {"ops": [{"action": "create", "target_id": "e9", "fields": {"pitch": 70}}]},
            }
        ],
    )
    assert any(e.get("id") == "e9" for e in revision.document.payload["events"])


def test_verifier_verrous_couvre_tous_les_effets():
    base = Revision(
        revision_id=new_id("revision"),
        project_id=new_id("project"),
        locks=(
            Lock(
                lock_id="lk-1",
                target_ids=("e1",),
                kind=LockKind.STRUCTURE,
                effects=(LockEffect.MODIFY, LockEffect.DELETE, LockEffect.INSERT, LockEffect.MOVE),
            ),
        ),
    )
    patch = Patch(
        patch_id=new_id("patch"),
        base_revision_id=base.revision_id,
        ops=(
            PatchOp(action="update", target_id="e1"),
            PatchOp(action="delete", target_id="e1"),
            PatchOp(action="move", target_id="e1"),
            PatchOp(action="create", target_id="e1"),
            PatchOp(action="create", target_id="autre"),
        ),
    )
    violations = verifier_verrous(base, patch)
    assert [(v["target_id"], v["effect"]) for v in violations] == [
        ("e1", "modify"),
        ("e1", "delete"),
        ("e1", "move"),
        ("e1", "insert"),
    ]


# --------------------------------------------------------------------------- #
# Execution
# --------------------------------------------------------------------------- #


def test_executer_enregistre_un_run_reproductible():
    parcours = _parcours()
    project, revision = parcours.creer_projet("oeuvre", _document())
    record = parcours.executer(
        "c09.observe_document",
        project_id=project.project_id,
        seed=42,
        budget=Budget(max_results=4),
    )
    assert record.status is RunStatus.COMPLETED
    assert record.project_id == project.project_id
    assert record.revision_id == revision.revision_id
    assert record.result is not None
    assert record.result.reproducibility.seed == 42
    assert record.result.reproducibility.operation_version == "c09.observe_document@0.1.0"
    assert record.domain == "integration"
    assert parcours.etat_projet(project.project_id)["run_count"] == 1


def test_executer_operation_absente():
    parcours = _parcours()
    project, _ = parcours.creer_projet("oeuvre", _document())
    with pytest.raises(OperationNotFound):
        parcours.executer("c03.inexistante", project_id=project.project_id)


def test_executer_est_idempotent():
    parcours = _parcours()
    project, _ = parcours.creer_projet("oeuvre", _document())
    premier = parcours.executer(
        "c09.propose_event",
        project_id=project.project_id,
        params={"pitch": 67, "start": [1, 2], "duration": [1, 4], "voice": "melody"},
        idempotency_key="cle-1",
    )
    second = parcours.executer(
        "c09.propose_event",
        project_id=project.project_id,
        params={"pitch": 67, "start": [1, 2], "duration": [1, 4], "voice": "melody"},
        idempotency_key="cle-1",
    )
    assert second.run_id == premier.run_id
    with pytest.raises(IdempotencyConflict):
        parcours.executer(
            "c09.propose_event",
            project_id=project.project_id,
            params={"pitch": 68, "start": [1, 2], "duration": [1, 4], "voice": "melody"},
            idempotency_key="cle-1",
        )


# --------------------------------------------------------------------------- #
# Adoption
# --------------------------------------------------------------------------- #


def test_adoption_d_une_proposition_valide():
    parcours = _parcours()
    project, _ = parcours.creer_projet("oeuvre", _document())
    record = parcours.executer(
        "c09.propose_event",
        project_id=project.project_id,
        params={"pitch": 67, "start": [1, 2], "duration": [1, 4], "voice": "melody"},
    )
    proposal = record.result.proposals[0]
    nouvelle = parcours.adopter(record.run_id, proposal.proposal_id)

    head = parcours.head(project.project_id)
    assert head.revision_id == nouvelle.revision_id
    assert head.parent_id == record.revision_id
    assert head.meta["adopted_proposal_id"] == proposal.proposal_id
    assert any(e.get("pitch") == 67 for e in head.document.payload["events"])
    etat = parcours.etat_projet(project.project_id)
    assert etat["revision_count"] == 2


def test_adoption_refusee_sur_note_verrouillee():
    parcours = _parcours()
    parcours._registry.register(_spec_update_locked())
    project, _ = parcours.creer_projet("oeuvre", _document())
    parcours.verrouiller(
        Lock(
            lock_id=new_id("lock"),
            target_ids=("e1",),
            kind=LockKind.IDENTITY,
            effects=(LockEffect.MODIFY, LockEffect.DELETE),
        ),
        project_id=project.project_id,
    )
    record = parcours.executer("c03.test_update", project_id=project.project_id)
    proposal = record.result.proposals[0]

    with pytest.raises(LockViolation) as excinfo:
        parcours.adopter(record.run_id, proposal.proposal_id)
    assert excinfo.value.http_status == 409
    assert excinfo.value.details["violations"][0]["target_id"] == "e1"
    # la tete n'a pas bouge
    head = parcours.head(project.project_id)
    assert head.meta.get("adopted_proposal_id") is None
    assert any(e["id"] == "e1" and e["pitch"] == 60 for e in head.document.payload["events"])


def test_adoption_reverifie_la_base():
    parcours = _parcours()
    project, _ = parcours.creer_projet("oeuvre", _document())
    r1 = parcours.executer(
        "c09.propose_event",
        project_id=project.project_id,
        params={"pitch": 67, "start": [1, 2], "duration": [1, 4], "voice": "melody"},
    )
    r2 = parcours.executer(
        "c09.propose_event",
        project_id=project.project_id,
        params={"pitch": 68, "start": [3, 4], "duration": [1, 4], "voice": "melody"},
    )
    parcours.adopter(r1.run_id, r1.result.proposals[0].proposal_id)
    with pytest.raises(RevisionConflict):
        parcours.adopter(r2.run_id, r2.result.proposals[0].proposal_id)


def test_adoption_avec_verrou_sur_une_autre_cible_reussit():
    parcours = _parcours()
    project, _ = parcours.creer_projet("oeuvre", _document())
    parcours.verrouiller(
        Lock(
            lock_id=new_id("lock"),
            target_ids=("e1",),
            kind=LockKind.IDENTITY,
            effects=(LockEffect.MODIFY, LockEffect.DELETE),
        ),
        project_id=project.project_id,
    )
    record = parcours.executer(
        "c09.propose_event",
        project_id=project.project_id,
        params={"pitch": 72, "start": [2, 1], "duration": [1, 2], "voice": "bass"},
    )
    revision = parcours.adopter(record.run_id, record.result.proposals[0].proposal_id)
    assert any(e.get("pitch") == 72 for e in revision.document.payload["events"])
    # la note verrouillee est intacte
    assert any(e["id"] == "e1" and e["pitch"] == 60 for e in revision.document.payload["events"])


def test_adopter_proposition_absente_ou_run_sans_resultat():
    parcours = _parcours()
    project, _ = parcours.creer_projet("oeuvre", _document())
    record = parcours.executer(
        "c09.propose_event",
        project_id=project.project_id,
        params={"pitch": 67, "start": [1, 2], "duration": [1, 4], "voice": "melody"},
    )
    with pytest.raises(NotFound):
        parcours.adopter(record.run_id, "prop-absente")


def test_rejeter_trace_le_refus():
    parcours = _parcours()
    project, _ = parcours.creer_projet("oeuvre", _document())
    record = parcours.executer(
        "c09.propose_event",
        project_id=project.project_id,
        params={"pitch": 67, "start": [1, 2], "duration": [1, 4], "voice": "melody"},
    )
    updated = parcours.rejeter(record.run_id, raison="non conforme a l'intention")
    assert updated.progress["rejected"] is True
    assert updated.progress["rejection_reason"] == "non conforme a l'intention"
    assert parcours.trace[-1].action == "rejeter"


def test_etat_projet_compte_les_runs():
    parcours = _parcours()
    project, _ = parcours.creer_projet("oeuvre", _document())
    parcours.executer("c09.observe_document", project_id=project.project_id)
    parcours.executer("c09.observe_document", project_id=project.project_id)
    etat = parcours.etat_projet(project.project_id)
    assert etat["run_count"] == 2
    assert etat["run_statuses"] == ["completed", "completed"]
    assert etat["revision_count"] == 1