"""Parcours vertical J1 : projet -> intention -> verrouillage -> run -> adoption.

C09 orchestre les contrats publics des autres chantiers sans posseder leur savoir :

- persistance et contrat externe : `anamu.application` (C08) ;
- operations de domaine : `anamu.integration.ports.OperRegistry` (C01-C07) ;
- documents, intents, verrouillages, patchs : `anamu.application.model` (C01/C08).

Invariants verifies ici (pas dans les domaines) : historique append-only,
controle de concurrence optimiste sur la tete du projet, verrouillages avant
adoption, base de proposition re-verifiee a l'adoption.

Adoption atomique et idempotente (chantier 8) : `_promouvoir` delegue au
store (`Store.adopt_revision`) l'append de la nouvelle revision, le
deplacement de la tete et l'enregistrement d'idempotence en une seule
operation — aucune revision orpheline si la tete a bouge entre-temps.
`adopter` (proposition de run, patch) et
`adopter_proposition_documentaire` (document isole produit par
`anamu.application.harmonization.harmonization_document_proposals` :
soprano verrouillee recopied a l'identique, alto/tenor/basse nouveaux)
partagent le meme chemin : cle d'idempotence deterministe par defaut
(``adoption:{run_id}:{proposal_id}`` / ``adoption-document:{proposal_id}``),
empreinte canonique de la demande, repetition avec la meme empreinte ->
revision deja creee retournee, meme cle avec une autre empreinte ->
`IdempotencyConflict`, tete obsolete -> `RevisionConflict`, cible couverte
par un verrou (ou evenement verrouille de la proposition modifie) ->
`LockViolation` avec violations detaillees. La revision source n'est
jamais mutee : le store persiste des snapshots profonds append-only.
"""

from __future__ import annotations

import hashlib
import json
import threading
from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field, replace
from typing import Any

from anamu.application.errors import (
    ContractError,
    IdempotencyConflict,
    LockViolation,
    NotFound,
    RevisionConflict,
    ValidationFailed,
)
from anamu.application.ids import new_id
from anamu.application.model import (
    COMMAND_TYPES,
    MAX_PATCH_OPS,
    Budget,
    Constraint,
    Intent,
    Lock,
    LockEffect,
    MusicalDocument,
    Patch,
    PatchOp,
    Project,
    Revision,
    RevisionCommand,
    RunRecord,
    RunStatus,
    _thaw_json,
    apply_patch_to_payload,
)
from anamu.application.store import IdempotencyRecord, Store
from anamu.integration.ports import OperationContext, OperationRegistry

ACTION_TO_EFFECT: dict[str, LockEffect] = {
    "create": LockEffect.INSERT,
    "update": LockEffect.MODIFY,
    "delete": LockEffect.DELETE,
    "move": LockEffect.MOVE,
}


def _now() -> str:
    import time

    return time.strftime("%Y-%m-%dT%H:%M:%S", time.gmtime()) + f".{int(time.time() * 1000) % 1000:03d}Z"


def request_fingerprint(payload: Mapping[str, Any]) -> str:
    """Empreinte canonique d'une demande (idempotence C08)."""
    canonical = json.dumps(payload, sort_keys=True, separators=(",", ":"), default=str)
    return hashlib.sha256(canonical.encode("utf-8")).hexdigest()


def verifier_verrous(revision: Revision, patch: Patch) -> list[dict[str, Any]]:
    """Violations de verrouillage avant adoption (effets directs du patch)."""
    violations: list[dict[str, Any]] = []
    for op in patch.ops:
        effect = ACTION_TO_EFFECT[op.action]
        for lock in revision.locks:
            if lock.covers(op.target_id, effect):
                violations.append(
                    {
                        "target_id": op.target_id,
                        "action": op.action,
                        "effect": effect.value,
                        "lock_id": lock.lock_id,
                        "lock_kind": lock.kind.value,
                    }
                )
    return violations


#: cle du payload ou `harmonization_document_proposals` joint sa proposition
#: (miroir de `anamu.application.harmonization.PROPOSAL_KEY`, sans importer
#: le module des propositions dans l'orchestrateur)
_HARMONIZATION_PROPOSAL_KEY = "harmonization_proposal"


def _adoption_existante(store: Store, key: str, fingerprint: str) -> Revision | None:
    """Revision deja adoptee sous `key`, ou None si jamais adoptee.

    Meme cle et meme empreinte -> revision existante (repetition
    idempotente, aucune seconde adoption). Meme cle et empreinte differente
    -> `IdempotencyConflict` explicite, rien n'est adopte.
    """
    existant = store.get_idempotent(key)
    if existant is None:
        return None
    if existant.request_hash != fingerprint:
        raise IdempotencyConflict(
            "cle d'idempotence d'adoption reutilisee avec un payload different",
            details={"key": key, "resource": existant.resource},
        )
    revision_id = str(existant.result.get("revision_id", ""))
    if not revision_id:
        raise IdempotencyConflict(
            "enregistrement d'adoption sans revision liee",
            details={"key": key, "resource": existant.resource},
        )
    return store.get_revision(revision_id)


def _evenements_par_id(payload: Mapping[str, Any]) -> tuple[dict[str, Any], list[str], list[Any]]:
    """Evenements identifies d'un payload : (par id degeles, ids dupliques, sans id)."""
    par_id: dict[str, Any] = {}
    dupliques: list[str] = []
    sans_id: list[Any] = []
    for raw in payload.get("events") or ():
        if not isinstance(raw, Mapping) or not raw.get("id"):
            sans_id.append(_thaw_json(raw))
            continue
        event_id = str(raw["id"])
        if event_id in par_id:
            dupliques.append(event_id)
        par_id[event_id] = _thaw_json(raw)
    return par_id, dupliques, sans_id


def verifier_diff_documentaire(
    base: Revision,
    document: MusicalDocument,
    *,
    proposal_id: str,
    locked_event_ids: Sequence[str] = (),
    produced_event_ids: Sequence[str] = (),
) -> Patch:
    """Traduit le diff base -> document propose en patch controle par les verrous.

    Meme semantique que `verifier_verrous` cote tete du projet, etendue aux
    documents isoles : un evenement que la proposition declare verrouille
    doit etre present a l'identique, un evenement produit ne doit ni
    manquer ni ecraser un identifiant de la base, les evenements sans
    identite ne doivent pas changer (on ne sait pas les cibler), et le diff
    ne doit pas etre vide. Le patch synthetise (create/update/delete par
    identifiant) est ensuite soumis a `verifier_verrous` comme n'importe
    quel patch de run.
    """
    if base.document is None:
        raise ContractError("revision cible sans document", details={"revision_id": base.revision_id})
    base_par_id, _base_dupliques, base_sans_id = _evenements_par_id(base.document.payload)
    prop_par_id, dupliques, prop_sans_id = _evenements_par_id(document.payload)
    if dupliques:
        raise ContractError(
            "document propose : identifiants d'evenements dupliques",
            details={"proposal_id": proposal_id, "violations": [
                {"target_id": eid, "reason": "duplicate_event_id"} for eid in sorted(set(dupliques))
            ]},
        )
    empreintes_base = sorted(request_fingerprint({"event": ev}) for ev in base_sans_id)
    empreintes_prop = sorted(request_fingerprint({"event": ev}) for ev in prop_sans_id)
    if empreintes_base != empreintes_prop:
        raise ContractError(
            "document propose : evenements sans identite modifies, non ciblables par patch",
            details={"proposal_id": proposal_id, "violations": [
                {"reason": "unidentified_event_changed"}
            ]},
        )

    verrouilles_moddifies: list[dict[str, Any]] = []
    for event_id in locked_event_ids:
        if event_id not in prop_par_id:
            verrouilles_moddifies.append({
                "target_id": event_id, "action": "delete", "effect": "delete",
                "reason": "locked_event_missing", "proposal_id": proposal_id,
            })
        elif event_id not in base_par_id or prop_par_id[event_id] != base_par_id[event_id]:
            verrouilles_moddifies.append({
                "target_id": event_id, "action": "update", "effect": "modify",
                "reason": "locked_event_modified", "proposal_id": proposal_id,
            })
    if verrouilles_moddifies:
        raise LockViolation(
            "adoption refusee : evenements verrouilles de la proposition modifies",
            details={"violations": verrouilles_moddifies, "proposal_id": proposal_id},
        )

    structurels: list[dict[str, Any]] = []
    for event_id in produced_event_ids:
        if event_id not in prop_par_id:
            structurels.append({"target_id": event_id, "reason": "produced_event_missing"})
        elif event_id in base_par_id:
            structurels.append({"target_id": event_id, "reason": "produced_event_collides_with_base"})
    if structurels:
        raise ContractError(
            "document propose : evenements produits incoherents avec la base",
            details={"proposal_id": proposal_id, "violations": structurels},
        )

    ops: list[PatchOp] = []
    for event_id in sorted(set(base_par_id) | set(prop_par_id)):
        if event_id not in base_par_id:
            event = prop_par_id[event_id]
            ops.append(PatchOp(
                action="create", target_id=event_id,
                fields={k: v for k, v in event.items() if k != "id"},
                derived_from=str(event.get("derived_from", "")),
            ))
        elif event_id not in prop_par_id:
            ops.append(PatchOp(action="delete", target_id=event_id))
        elif prop_par_id[event_id] != base_par_id[event_id]:
            event = prop_par_id[event_id]
            ops.append(PatchOp(
                action="update", target_id=event_id,
                fields={k: v for k, v in event.items() if k != "id"},
                derived_from=str(event.get("derived_from", "")),
            ))
    if not ops:
        raise ContractError(
            "document propose sans changement par rapport a la base : rien a adopter",
            details={"proposal_id": proposal_id, "base_revision_id": base.revision_id},
        )
    patch = Patch(
        patch_id=f"adoption-documentaire:{proposal_id}",
        base_revision_id=base.revision_id,
        ops=tuple(ops),
    )
    violations = verifier_verrous(base, patch)
    if violations:
        raise LockViolation(
            "adoption refusee : verrouillages actifs sur le diff",
            details={"violations": violations, "proposal_id": proposal_id},
        )
    return patch


def _degele(value: Any) -> Any:
    """Degel robuste du codec C08.

    `model._thaw_json` devine dictionnaire/liste au hasard et confond une liste
    de deux paires avec un dictionnaire de deux entrees. Ici un tuple n'est lu
    comme dictionnaire que si toutes ses entrees sont des paires a cles
    textuelles uniques. Bug signale a C08 dans `avancement.md` (aucune
    modification du module application/).
    """
    if isinstance(value, tuple):
        if value and all(
            isinstance(item, tuple) and len(item) == 2 and isinstance(item[0], str) for item in value
        ):
            keys = [item[0] for item in value]
            if len(set(keys)) == len(keys):
                return {key: _degele(item) for key, item in value}
        return [_degele(item) for item in value]
    return value


def _parse_local(
    commands: Sequence[Mapping[str, Any]] | Sequence[RevisionCommand],
) -> list[tuple[str, dict[str, Any]]]:
    """Valide les commandes C08 sans passer par le gel/degel ambigu du codec."""
    if len(commands) > MAX_PATCH_OPS:
        raise ValidationFailed(f"trop de commandes de revision: {len(commands)}")
    parsed: list[tuple[str, dict[str, Any]]] = []
    for item in commands:
        if isinstance(item, RevisionCommand):
            op, data = item.op, dict(_degele(item.data))
        elif isinstance(item, Mapping):
            op = str(item.get("op", ""))
            data = dict(item.get("data") or {})
        else:
            raise ValidationFailed("commande de revision de type inconnu", details={"type": str(type(item))})
        if op not in COMMAND_TYPES:
            raise ValidationFailed(f"commande inconnue: {op!r}", details={"op": op})
        parsed.append((op, data))
    return parsed


@dataclass(frozen=True, slots=True)
class Etape:
    """Trace d'une action du parcours (preuve examinable)."""

    index: int
    action: str
    revision_id: str = ""
    run_id: str = ""
    detail: Mapping[str, Any] = field(default_factory=dict)

    def to_dict(self) -> dict[str, Any]:
        return {
            "index": self.index,
            "action": self.action,
            "revision_id": self.revision_id,
            "run_id": self.run_id,
            "detail": dict(self.detail),
        }


class ParcoursVertical:
    """Orchestration de bout en bout, bornee aux contrats publics."""

    def __init__(self, store: Store, registry: OperationRegistry, *, principal: str = "c09") -> None:
        self._store = store
        self._registry = registry
        self._principal = principal
        self._lock = threading.RLock()
        self._trace: list[Etape] = []
        self._divergentes: list[str] = []

    # ------------------------------------------------------------------ #
    # Tracabilite
    # ------------------------------------------------------------------ #

    @property
    def trace(self) -> list[Etape]:
        return list(self._trace)

    @property
    def revisions_divergentes(self) -> list[str]:
        return list(self._divergentes)

    def _enregistrer(self, action: str, *, revision_id: str = "", run_id: str = "", **detail: Any) -> Etape:
        etape = Etape(
            index=len(self._trace),
            action=action,
            revision_id=revision_id,
            run_id=run_id,
            detail=detail,
        )
        self._trace.append(etape)
        return etape

    # ------------------------------------------------------------------ #
    # Creation
    # ------------------------------------------------------------------ #

    def creer_projet(
        self,
        name: str,
        document: MusicalDocument | None = None,
        *,
        engine_version: str = "",
        knowledge_fingerprint: str = "",
        meta: Mapping[str, Any] | None = None,
    ) -> tuple[Project, Revision]:
        with self._lock:
            project_id = new_id("project")
            revision_id = new_id("revision")
            revision = Revision(
                revision_id=revision_id,
                project_id=project_id,
                created_at=_now(),
                author=self._principal,
                message="creation",
                document=document,
                meta=dict(meta or {}),
            )
            project = Project(
                project_id=project_id,
                head_revision_id=revision_id,
                created_at=_now(),
                name=name,
                engine_version=engine_version,
                knowledge_fingerprint=knowledge_fingerprint,
                meta=dict(meta or {}),
            )
            self._store.create_project(project)
            self._store.append_revision(revision)
            self._enregistrer("creer_projet", revision_id=revision_id, project_id=project_id, name=name)
            return project, revision

    # ------------------------------------------------------------------ #
    # Edition append-only
    # ------------------------------------------------------------------ #

    def head(self, project_id: str) -> Revision:
        project = self._store.get_project(project_id)
        return self._store.get_revision(project.head_revision_id)

    def _revision_cible(self, project_id: str, revision_id: str | None) -> Revision:
        if revision_id is None:
            return self.head(project_id)
        return self._store.get_revision(revision_id)

    def _promouvoir(
        self,
        base: Revision,
        *,
        message: str,
        document: MusicalDocument | None,
        intents: Sequence[Intent],
        constraints: Sequence[Constraint],
        locks: Sequence[Lock],
        patch: Patch | None = None,
        meta: Mapping[str, Any] | None = None,
        expected_revision_id: str | None = None,
        revision_id: str | None = None,
        idempotency_record: IdempotencyRecord | None = None,
    ) -> Revision:
        with self._lock:
            project = self._store.get_project(base.project_id)
            head_id = project.head_revision_id
            attendue = expected_revision_id or base.revision_id
            if head_id != attendue:
                raise RevisionConflict(
                    "tete du projet modifiee : rebasement automatique interdit",
                    expected_revision_id=attendue,
                    current_revision_id=head_id,
                )
            nouvelle = Revision(
                revision_id=revision_id or new_id("revision"),
                project_id=base.project_id,
                parent_id=base.revision_id,
                created_at=_now(),
                author=self._principal,
                message=message,
                document=document,
                intents=tuple(intents),
                constraints=tuple(constraints),
                locks=tuple(locks),
                patch=patch,
                meta=dict(meta or {}),
            )
            adopt_revision = getattr(self._store, "adopt_revision", None)
            if callable(adopt_revision):
                # Append + deplacement de tete + idempotence en une seule
                # operation du store : si la tete a bouge entre le controle
                # ci-dessus et l'ecriture (autre instance, meme store), le
                # store leve RevisionConflict sans revision orpheline.
                return adopt_revision(
                    nouvelle,
                    expected_head_revision_id=attendue,
                    idempotency_record=idempotency_record,
                )
            # Repli pour un store externe sans adopt_revision : meme
            # sequence historique append-puis-CAS (la course multi-instance
            # peut alors laisser une revision divergente, tracee ci-dessous).
            self._store.append_revision(nouvelle)
            if not self._store.compare_and_set_head(base.project_id, attendue, nouvelle.revision_id):
                self._divergentes.append(nouvelle.revision_id)
                raise RevisionConflict(
                    "course sur la tete du projet pendant l'ecriture",
                    expected_revision_id=attendue,
                    current_revision_id=self._store.get_project(base.project_id).head_revision_id,
                )
            if idempotency_record is not None:
                self._store.put_idempotent(idempotency_record)
            return nouvelle

    def appliquer_commandes(
        self,
        project_id: str,
        commands: Sequence[Mapping[str, Any]] | Sequence[RevisionCommand],
        *,
        message: str = "",
        revision_id: str | None = None,
        expected_revision_id: str | None = None,
    ) -> Revision:
        """Applique des commandes C08 sur la tete (ou une revision designee)."""
        parsed = _parse_local(commands)
        with self._lock:
            base = self._revision_cible(project_id, revision_id)
            intents = list(base.intents)
            constraints = list(base.constraints)
            locks = list(base.locks)
            document = base.document
            patch: Patch | None = base.patch
            meta = dict(base.meta)
            patches_appliques: list[dict[str, Any]] = []

            for op, data in parsed:
                if op == "add_intent":
                    payload = dict(data.get("intent") or data)
                    if not payload.get("intent_id"):
                        payload["intent_id"] = new_id("intent")
                    intent = Intent.from_dict(payload)
                    if base.intent(intent.intent_id) or any(i.intent_id == intent.intent_id for i in intents):
                        raise ContractError(
                            f"intention deja presente: {intent.intent_id}",
                            details={"intent_id": intent.intent_id},
                        )
                    intents.append(intent)
                elif op == "update_intent":
                    payload = dict(data.get("intent") or data)
                    intent_id = str(payload.get("intent_id", ""))
                    idx = next((i for i, item in enumerate(intents) if item.intent_id == intent_id), None)
                    if idx is None:
                        raise NotFound(f"intention absente: {intent_id}", details={"intent_id": intent_id})
                    intents[idx] = Intent.from_dict({**intents[idx].to_dict(), **payload})
                elif op == "remove_intent":
                    intent_id = str(data.get("intent_id", ""))
                    keep = [i for i in intents if i.intent_id != intent_id]
                    if len(keep) == len(intents):
                        raise NotFound(f"intention absente: {intent_id}", details={"intent_id": intent_id})
                    intents = keep
                elif op == "add_constraint":
                    payload = dict(data.get("constraint") or data)
                    if not payload.get("constraint_id"):
                        payload["constraint_id"] = new_id("command")
                    constraints.append(Constraint.from_dict(payload))
                elif op == "remove_constraint":
                    constraint_id = str(data.get("constraint_id", ""))
                    keep = [c for c in constraints if c.constraint_id != constraint_id]
                    if len(keep) == len(constraints):
                        raise NotFound(
                            f"contrainte absente: {constraint_id}", details={"constraint_id": constraint_id}
                        )
                    constraints = keep
                elif op == "add_lock":
                    payload = dict(data.get("lock") or data)
                    if not payload.get("lock_id"):
                        payload["lock_id"] = new_id("lock")
                    locks.append(Lock.from_dict(payload))
                elif op == "remove_lock":
                    lock_id = str(data.get("lock_id", ""))
                    keep = [lk for lk in locks if lk.lock_id != lock_id]
                    if len(keep) == len(locks):
                        raise NotFound(f"verrou absent: {lock_id}", details={"lock_id": lock_id})
                    locks = keep
                elif op == "apply_patch":
                    payload = dict(data.get("patch") or data)
                    candidat = Patch.from_dict(
                        {
                            "patch_id": payload.get("patch_id") or new_id("patch"),
                            "base_revision_id": base.revision_id,
                            "ops": payload.get("ops") or [],
                            "preconditions": payload.get("preconditions") or [],
                            "expected_effects": payload.get("expected_effects") or [],
                        }
                    )
                    violations = verifier_verrous(base, candidat)
                    if violations:
                        raise LockViolation(
                            "patch refuse : verrouillages actifs",
                            details={"violations": violations},
                        )
                    if document is None:
                        raise ContractError("aucun document a patcher", details={"revision_id": base.revision_id})
                    nouveau_payload, ecarts = apply_patch_to_payload(document.payload, candidat)
                    if ecarts:
                        raise LockViolation(
                            "patch refuse : cibles invalides",
                            details={"violations": ecarts},
                        )
                    document = MusicalDocument(payload=nouveau_payload)
                    patch = candidat
                    patches_appliques.append({"patch_id": candidat.patch_id, "ops": len(candidat.ops)})
                elif op == "set_meta":
                    meta.update(data)
                else:  # pragma: no cover - filtre par _parse_local
                    raise ValidationFailed(f"commande inconnue: {op}")

            nouvelle = self._promouvoir(
                base,
                message=message or "edition",
                document=document,
                intents=intents,
                constraints=constraints,
                locks=locks,
                patch=patch,
                meta=meta,
                expected_revision_id=expected_revision_id,
            )
            self._enregistrer(
                "appliquer_commandes",
                revision_id=nouvelle.revision_id,
                project_id=project_id,
                ops=[c[0] for c in parsed],
                patches=patches_appliques,
            )
            return nouvelle

    def declarer_intention(self, intent: Intent, *, project_id: str, **kwargs: Any) -> Revision:
        return self.appliquer_commandes(
            project_id,
            [{"op": "add_intent", "data": intent.to_dict()}],
            message=kwargs.pop("message", "intention"),
            **kwargs,
        )

    def ajouter_contrainte(self, constraint: Constraint, *, project_id: str, **kwargs: Any) -> Revision:
        return self.appliquer_commandes(
            project_id,
            [{"op": "add_constraint", "data": constraint.to_dict()}],
            message=kwargs.pop("message", "contrainte"),
            **kwargs,
        )

    def verrouiller(self, lock: Lock, *, project_id: str, **kwargs: Any) -> Revision:
        return self.appliquer_commandes(
            project_id,
            [{"op": "add_lock", "data": lock.to_dict()}],
            message=kwargs.pop("message", "verrouillage"),
            **kwargs,
        )

    # ------------------------------------------------------------------ #
    # Execution
    # ------------------------------------------------------------------ #

    def executer(
        self,
        operation_id: str,
        *,
        project_id: str,
        revision_id: str | None = None,
        params: Mapping[str, Any] | None = None,
        budget: Budget | None = None,
        seed: int | None = None,
        mode: str = "propose",
        idempotency_key: str = "",
    ) -> RunRecord:
        spec = self._registry.get(operation_id)
        project = self._store.get_project(project_id)
        revision = self._revision_cible(project_id, revision_id)
        params = dict(params or {})
        budget = budget or Budget()
        fingerprint = request_fingerprint(
            {
                "operation_id": operation_id,
                "revision_id": revision.revision_id,
                "params": params,
                "seed": seed,
                "budget": budget.to_dict(),
                "mode": mode,
            }
        )

        if idempotency_key:
            existant = self._store.get_idempotent(idempotency_key)
            if existant is not None:
                if existant.request_hash != fingerprint:
                    raise IdempotencyConflict(
                        "cle d'idempotence reutilisee avec un payload different",
                        details={"key": idempotency_key, "resource": "run"},
                    )
                run_id = str(existant.result.get("run_id", ""))
                run = self._store.get_run(run_id)
                self._enregistrer(
                    "executer_idempotent",
                    revision_id=revision.revision_id,
                    run_id=run.run_id,
                    operation_id=operation_id,
                )
                return run

        context = OperationContext(
            revision=revision,
            params=params,
            budget=budget,
            seed=seed,
            knowledge_fingerprint=project.knowledge_fingerprint,
            principal=self._principal,
        )
        result = self._registry.run(operation_id, context)
        record = RunRecord(
            run_id=result.run_id,
            project_id=project_id,
            revision_id=revision.revision_id,
            operation_id=operation_id,
            status=result.status,
            termination=result.termination,
            mode=mode,
            domain=spec.domains[0] if spec.domains else "",
            request={"params": params, "seed": seed, "budget": budget.to_dict(), "fingerprint": fingerprint},
            result=result,
            progress={"proposals": len(result.proposals), "observations": len(result.observations)},
            created_at=result.created_at,
            updated_at=result.updated_at,
            idempotency_key=idempotency_key,
        )
        self._store.save_run(record)
        if idempotency_key:
            self._store.put_idempotent(
                IdempotencyRecord(
                    key=idempotency_key,
                    principal=self._principal,
                    resource="run",
                    request_hash=fingerprint,
                    result={"run_id": record.run_id},
                )
            )
        self._enregistrer(
            "executer",
            revision_id=revision.revision_id,
            run_id=record.run_id,
            operation_id=operation_id,
            status=record.status.value,
        )
        return record

    # ------------------------------------------------------------------ #
    # Adoption / rejet
    # ------------------------------------------------------------------ #

    def adopter(
        self,
        run_id: str,
        proposal_id: str,
        *,
        expected_revision_id: str | None = None,
        message: str = "adoption",
        project_id: str | None = None,
        idempotency_key: str = "",
    ) -> Revision:
        """Adopte une proposition de run (patch), atomiquement et idempotemment.

        Repetition (meme run/proposition, meme cle — deterministe
        ``adoption:{run_id}:{proposal_id}`` par defaut) : retourne la
        revision deja creee, sans seconde adoption, meme si la tete a
        bouge depuis. Meme cle avec un autre payload (autre patch, autre
        base attendue) : `IdempotencyConflict`. Tete obsolete pour une
        premiere adoption : `RevisionConflict` ; cible verrouillee :
        `LockViolation` ; la revision source reste intacte.
        """
        with self._lock:
            record = self._store.get_run(run_id)
            if record.result is None:
                raise ContractError(
                    "run sans resultat : rien a adopter", details={"run_id": run_id}
                )
            proposition = next(
                (p for p in record.result.proposals if p.proposal_id == proposal_id), None
            )
            if proposition is None:
                raise NotFound(
                    f"proposition absente: {proposal_id}",
                    details={"run_id": run_id, "proposal_id": proposal_id},
                )
            if proposition.patch is None:
                raise ContractError(
                    "proposition sans patch", details={"proposal_id": proposal_id}
                )
            if record.status in (RunStatus.FAILED, RunStatus.CANCELLED):
                raise ContractError(
                    f"run non adoptable: {record.status.value}",
                    details={"run_id": run_id, "status": record.status.value},
                )

            projet_id = project_id or record.project_id
            cible = expected_revision_id or proposition.base_revision_id
            cle = idempotency_key or f"adoption:{run_id}:{proposal_id}"
            fingerprint = request_fingerprint(
                {
                    "kind": "patch_adoption",
                    "run_id": run_id,
                    "proposal_id": proposal_id,
                    "project_id": projet_id,
                    "expected_revision_id": cible,
                    "patch": proposition.patch.to_dict(),
                }
            )
            # Idempotence d'abord : une repetition legitime doit reussir
            # meme si la premiere adoption a deplace la tete.
            existante = _adoption_existante(self._store, cle, fingerprint)
            if existante is not None:
                if str(record.progress.get("adopted_revision_id", "")) != existante.revision_id:
                    self._store.save_run(
                        replace(
                            record,
                            progress={
                                **dict(record.progress),
                                "adopted_revision_id": existante.revision_id,
                            },
                            updated_at=_now(),
                        )
                    )
                self._enregistrer(
                    "adopter_idempotent",
                    revision_id=existante.revision_id,
                    run_id=run_id,
                    proposal_id=proposal_id,
                )
                return existante

            base = self.head(projet_id)
            if base.revision_id != cible:
                raise RevisionConflict(
                    "base de la proposition plus ancienne : re-verification obligatoire",
                    expected_revision_id=cible,
                    current_revision_id=base.revision_id,
                    details={"run_id": run_id, "proposal_id": proposal_id},
                )

            violations = verifier_verrous(base, proposition.patch)
            if violations:
                raise LockViolation(
                    "adoption refusee : verrouillages actifs",
                    details={"violations": violations, "run_id": run_id},
                )
            if base.document is None:
                raise ContractError("revision cible sans document", details={"revision_id": base.revision_id})
            nouveau_payload, ecarts = apply_patch_to_payload(base.document.payload, proposition.patch)
            if ecarts:
                raise LockViolation(
                    "adoption refusee : cibles invalides", details={"violations": ecarts}
                )

            document = MusicalDocument(payload=nouveau_payload)
            nouvelle_id = new_id("revision")
            nouvelle = self._promouvoir(
                base,
                message=message,
                document=document,
                intents=base.intents,
                constraints=base.constraints,
                locks=base.locks,
                patch=proposition.patch,
                meta={
                    **base.meta,
                    "adopted_proposal_id": proposal_id,
                    "adopted_run_id": run_id,
                    "adopted_operation_id": record.operation_id,
                },
                expected_revision_id=expected_revision_id,
                revision_id=nouvelle_id,
                idempotency_record=IdempotencyRecord(
                    key=cle,
                    principal=self._principal,
                    resource="adoption",
                    request_hash=fingerprint,
                    result={
                        "revision_id": nouvelle_id,
                        "run_id": run_id,
                        "proposal_id": proposal_id,
                        "project_id": projet_id,
                    },
                ),
            )
            # Course inter-instances resolue par le store : il a retourne
            # la revision de l'autre adoption idempotente, pas la notre.
            if nouvelle.revision_id != nouvelle_id:
                self._enregistrer(
                    "adopter_idempotent",
                    revision_id=nouvelle.revision_id,
                    run_id=run_id,
                    proposal_id=proposal_id,
                )
                return nouvelle
            self._store.save_run(
                replace(
                    record,
                    progress={**dict(record.progress), "adopted_revision_id": nouvelle.revision_id},
                    updated_at=_now(),
                )
            )
            self._enregistrer(
                "adopter",
                revision_id=nouvelle.revision_id,
                run_id=run_id,
                proposal_id=proposal_id,
            )
            return nouvelle

    def adopter_proposition_documentaire(
        self,
        document: MusicalDocument,
        *,
        project_id: str,
        proposal_id: str,
        expected_revision_id: str | None = None,
        message: str = "adoption proposition documentaire",
        idempotency_key: str = "",
        locked_event_ids: Sequence[str] | None = None,
        produced_event_ids: Sequence[str] | None = None,
    ) -> Revision:
        """Adopte un document propose isole (proposition musicale reelle).

        Branche le document produit par
        `anamu.application.harmonization.harmonization_document_proposals`
        sur le chemin d'adoption commun : concurrence optimiste sur la
        tete (`expected_revision_id`, ou tete courante si None), diff
        base -> proposition traduit en patch et soumis aux verrous de la
        revision (`verifier_verrous`), evenements declares verrouilles
        (parametre, ou metadonnee ``harmonization_proposal`` du payload)
        verifies a l'identique, evenements produits verifies presents et
        sans collision, puis creation atomique de la nouvelle revision
        (append + tete + idempotence en une operation du store).

        Repetition (meme `proposal_id`/cle et meme document) : revision
        deja creee retournee. Meme cle, document different :
        `IdempotencyConflict`. Revision obsolete : `RevisionConflict`.
        Verrou viole ou soprano verrouillee modifiee : `LockViolation`
        detaille. La revision source n'est jamais mutee.
        """
        with self._lock:
            # accepte le document isole lui-meme ou la proposition
            # `HarmonizationDocumentProposal` qui le porte (`.document`) ;
            # ses identifiants verrouilles/produits servent alors de defaut.
            proposition_harmonisation = document if hasattr(document, "document") else None
            document = getattr(document, "document", document)
            if not isinstance(document, MusicalDocument):
                raise ContractError(
                    "document propose illisible : MusicalDocument attendu",
                    details={"type": type(document).__name__},
                )
            meta_prop = document.payload.get(_HARMONIZATION_PROPOSAL_KEY)
            meta: Mapping[str, Any] = meta_prop if isinstance(meta_prop, Mapping) else {}
            locked_ids = tuple(
                str(x)
                for x in (
                    locked_event_ids
                    if locked_event_ids is not None
                    else meta.get("locked_event_ids")
                    or getattr(proposition_harmonisation, "locked_event_ids", ())
                    or ()
                )
            )
            produced_ids = tuple(
                str(x)
                for x in (
                    produced_event_ids
                    if produced_event_ids is not None
                    else meta.get("produced_event_ids")
                    or getattr(proposition_harmonisation, "produced_event_ids", ())
                    or ()
                )
            )
            cle = idempotency_key or f"adoption-document:{proposal_id}"
            fingerprint = request_fingerprint(
                {
                    "kind": "document_adoption",
                    "proposal_id": proposal_id,
                    "project_id": project_id,
                    "expected_revision_id": expected_revision_id,
                    "document": document.to_dict(),
                }
            )
            existante = _adoption_existante(self._store, cle, fingerprint)
            if existante is not None:
                self._enregistrer(
                    "adopter_proposition_documentaire_idempotent",
                    revision_id=existante.revision_id,
                    proposal_id=proposal_id,
                )
                return existante

            base = self.head(project_id)
            cible = expected_revision_id or base.revision_id
            if base.revision_id != cible:
                raise RevisionConflict(
                    "base de la proposition plus ancienne : re-verification obligatoire",
                    expected_revision_id=cible,
                    current_revision_id=base.revision_id,
                    details={"proposal_id": proposal_id},
                )

            patch_diff = verifier_diff_documentaire(
                base,
                document,
                proposal_id=proposal_id,
                locked_event_ids=locked_ids,
                produced_event_ids=produced_ids,
            )

            nouvelle_id = new_id("revision")
            nouvelle = self._promouvoir(
                base,
                message=message,
                document=document,
                intents=base.intents,
                constraints=base.constraints,
                locks=base.locks,
                patch=patch_diff,
                meta={
                    **base.meta,
                    "adopted_proposal_id": proposal_id,
                    "adopted_document": True,
                    "adopted_locked_event_ids": list(locked_ids),
                    "adopted_produced_event_ids": list(produced_ids),
                    **(
                        {"adopted_origin": str(meta["origin"])}
                        if meta.get("origin")
                        else {}
                    ),
                },
                expected_revision_id=expected_revision_id,
                revision_id=nouvelle_id,
                idempotency_record=IdempotencyRecord(
                    key=cle,
                    principal=self._principal,
                    resource="adoption",
                    request_hash=fingerprint,
                    result={
                        "revision_id": nouvelle_id,
                        "proposal_id": proposal_id,
                        "project_id": project_id,
                    },
                ),
            )
            if nouvelle.revision_id != nouvelle_id:
                self._enregistrer(
                    "adopter_proposition_documentaire_idempotent",
                    revision_id=nouvelle.revision_id,
                    proposal_id=proposal_id,
                )
                return nouvelle
            self._enregistrer(
                "adopter_proposition_documentaire",
                revision_id=nouvelle.revision_id,
                proposal_id=proposal_id,
                locked_event_ids=list(locked_ids),
                produced_event_ids=list(produced_ids),
            )
            return nouvelle

    # alias court du chemin documentaire
    adopter_document = adopter_proposition_documentaire

    def rejeter(self, run_id: str, *, raison: str = "") -> RunRecord:
        record = self._store.get_run(run_id)
        updated = replace(
            record,
            progress={**dict(record.progress), "rejected": True, "rejection_reason": raison},
            updated_at=_now(),
        )
        self._store.save_run(updated)
        self._enregistrer("rejeter", run_id=run_id, raison=raison)
        return updated

    # ------------------------------------------------------------------ #
    # Etat
    # ------------------------------------------------------------------ #

    def etat_projet(self, project_id: str) -> dict[str, Any]:
        project = self._store.get_project(project_id)
        revisions = self._store.list_revisions(project_id)
        runs = self._store.list_runs(project_id)
        return {
            "project_id": project.project_id,
            "name": project.name,
            "head_revision_id": project.head_revision_id,
            "revision_count": len(revisions),
            "run_count": len(runs),
            "run_statuses": [r.status.value for r in runs],
            "engine_version": project.engine_version,
            "knowledge_fingerprint": project.knowledge_fingerprint,
        }


__all__ = [
    "ACTION_TO_EFFECT",
    "Etape",
    "ParcoursVertical",
    "request_fingerprint",
    "verifier_diff_documentaire",
    "verifier_verrous",
]