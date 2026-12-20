"""Facade Python sur les operations reelles (chantier 8, tache c08-facade).

Un client Python importe `AnaMuClient` et appelle une operation reelle
(aujourd'hui `harmony.evaluate_harmonic_intent`, l'evaluateur historique
`anamu_analysis.harmonic_intent.evaluate_harmonic_intent` adapte par
l'unique port `anamu.integration.ports`) sans connaitre les modules
internes : ni registre, ni `OperationContext`, ni construction manuelle
de `Revision`/`Project`, ni cles `params.*` devinees.

Contrat explicite pour le client :

- catalogue : `describe_operations()` liste uniquement les operations de
  production (`placeholder=False`) du registre par defaut ; les
  demontrateurs (`anamu.examples.integration_ops`, `placeholder=True`)
  ne sont jamais inscrits comme capacites de production par cette facade
  — meme si un registre injecte en contient, ils sont exclus du catalogue
  et comptes separement (`placeholders_excluded`) ;
- schemas : `operation_schema(operation_id)` renvoie pour l'operation
  reelle les schemas d'entree/sortie et la table d'erreurs declares dans
  `anamu.integration.ports` (`HARMONIC_INTENT_INPUT_SCHEMA`,
  `HARMONIC_INTENT_OUTPUT_SCHEMA`, `HARMONIC_INTENT_ERRORS`) ;
- erreurs : les erreurs de contrat/echec structurel sont les
  `AnaMuError` de `anamu.application.errors` (codes stables, `details`
  localises) et se propagent telles quelles — operation inconnue
  (`OperationNotFound`), projet/revision absent (`NotFound`), conflit
  de revision ou de verrou a l'adoption (`RevisionConflict`,
  `LockViolation`) ; un echec musical d'entree (spec/observations/fin
  manquants) n'est PAS une exception : c'est un `RunRecord` bloque
  (`result.status='blocked'`, `result.missing_inputs` nommant les cles),
  conserve tel quel ;
- limites : chaque resultat porte ses `limits` ; la facade n'ajoute
  aucune regle musicale et ne relance aucun detecteur — les observations
  harmoniques fournies (ou extraites d'un MIDI reel par
  `anamu_analysis.application_bridge.harmonic_evidence`) restent celles
  de l'appelant/la source.

Lorsqu'aucun stockage n'est fourni, le client utilise `open_store()`
(memoire) et le registre de production `default_registry()` du port
unique. Fournir son propre `store` (p. ex. `SQLiteStore`) ou son propre
registre reste possible : la facade reutilise alors exactement ces
objets, sans les reconstruire.
"""

from __future__ import annotations

from collections.abc import Mapping
from typing import Any

from anamu.application.errors import OperationNotFound, ValidationFailed
from anamu.application.model import (
    Budget,
    MusicalDocument,
    Project,
    Revision,
    RunRecord,
)
from anamu.application.store import Store, open_store
from anamu.integration.parcours import ParcoursVertical
from anamu.integration.ports import (
    HARMONIC_INTENT_ERRORS,
    HARMONIC_INTENT_EVALUATOR,
    HARMONIC_INTENT_INPUT_SCHEMA,
    HARMONIC_INTENT_OPERATION_ID,
    HARMONIC_INTENT_OUTPUT_SCHEMA,
    OperationRegistry,
    default_registry as _production_registry,
)

#: operation reelle exposee par la facade (unique aujourd'hui)
HARMONIC_INTENT_OPERATION = HARMONIC_INTENT_OPERATION_ID


class AnaMuClient:
    """Client Python minimal sur le parcours vertical et le port unique.

    Parametres :
    - `store` : stockage C08 (`InMemoryStore`/`SQLiteStore`) ; defaut
      `open_store()` (memoire).
    - `registry` : registre du port unique ; defaut le catalogue de
      production `anamu.integration.ports.default_registry()`
      (uniquement des operations reelles, aucun placeholder).
    - `principal` : auteur attribue aux revisions/runs crees.
    """

    def __init__(
        self,
        store: Store | None = None,
        registry: OperationRegistry | None = None,
        *,
        principal: str = "python-client",
    ) -> None:
        self._store: Store = store if store is not None else open_store()
        self._registry: OperationRegistry = (
            registry if registry is not None else _production_registry()
        )
        self._principal = principal
        self._parcours = ParcoursVertical(self._store, self._registry, principal=principal)

    # -- catalogue explicite -------------------------------------------- #

    def describe_operations(self) -> dict[str, Any]:
        """Catalogue de production : operations reelles uniquement.

        Les specs dont `placeholder=True` (demontrateurs) sont exclues et
        signalees par le compteur `placeholders_excluded` ; elles ne sont
        jamais presentees comme des capacites de production. Pour
        l'operation harmonique reelle, le schema d'entree/sortie et la
        table d'erreurs declares sur le port sont joints.
        """
        description = self._registry.describe()
        production: list[dict[str, Any]] = []
        excluded = 0
        for spec in self._registry.list():
            if spec.placeholder:
                excluded += 1
                continue
            production.append(spec.to_dict())
        return {
            "engine_version": description["engine_version"],
            "operations": production,
            "placeholders_excluded": excluded,
            "schemas": {
                HARMONIC_INTENT_OPERATION_ID: {
                    "input_schema": HARMONIC_INTENT_INPUT_SCHEMA,
                    "output_schema": HARMONIC_INTENT_OUTPUT_SCHEMA,
                    "errors": HARMONIC_INTENT_ERRORS,
                    "evaluator": HARMONIC_INTENT_EVALUATOR,
                }
            },
        }

    def operation_schema(self, operation_id: str) -> dict[str, Any]:
        """Schema explicite d'une operation du catalogue de production.

        Leve `OperationNotFound` si l'identifiant n'existe pas dans le
        registre — en particulier, un demontrateur injecte dans un
        registre personnalise n'est pas une capacite de production :
        son schema est refuse ici comme n'importe quel identifiant hors
        production... sauf mention explicite `placeholder=True` jointe
        pour diagnostic, jamais pour execution via la facade reelle.
        """
        spec = self._registry.get(operation_id)
        if spec.placeholder:
            raise OperationNotFound(
                f"operation demonstrateur (placeholder), hors production: {operation_id}",
                details={"operation_id": operation_id, "placeholder": True},
            )
        payload: dict[str, Any] = {
            "spec": spec.to_dict(),
            "placeholder": False,
        }
        if operation_id == HARMONIC_INTENT_OPERATION_ID:
            payload["input_schema"] = HARMONIC_INTENT_INPUT_SCHEMA
            payload["output_schema"] = HARMONIC_INTENT_OUTPUT_SCHEMA
            payload["errors"] = HARMONIC_INTENT_ERRORS
            payload["evaluator"] = HARMONIC_INTENT_EVALUATOR
        else:
            payload["input_schema"] = None
            payload["output_schema"] = None
            payload["errors"] = None
            payload["note"] = (
                "operation de production sans schema specifique declare sur le port "
                "(spec ci-dessus fait foi)"
            )
        return payload

    # -- projet / revision ---------------------------------------------- #

    def create_project(
        self,
        name: str,
        document: MusicalDocument | None = None,
        *,
        engine_version: str = "",
        knowledge_fingerprint: str = "",
        meta: Mapping[str, Any] | None = None,
    ) -> tuple[Project, Revision]:
        """Cree un projet (et sa revision initiale) ; retourne (projet, revision)."""
        if not name:
            raise ValidationFailed("nom de projet requis", details={"name": name})
        return self._parcours.creer_projet(
            name,
            document,
            engine_version=engine_version,
            knowledge_fingerprint=knowledge_fingerprint,
            meta=meta,
        )

    def head(self, project_id: str) -> Revision:
        """Revision courante (tete) d'un projet. `NotFound` si absent."""
        return self._parcours.head(project_id)

    def project_state(self, project_id: str) -> dict[str, Any]:
        """Etat agrege d'un projet (compteurs revisions/runs, version moteur)."""
        return self._parcours.etat_projet(project_id)

    # -- execution generique -------------------------------------------- #

    def run_operation(
        self,
        operation_id: str,
        *,
        project_id: str,
        revision_id: str | None = None,
        params: Mapping[str, Any] | None = None,
        budget: Budget | None = None,
        seed: int | None = None,
        idempotency_key: str = "",
    ) -> RunRecord:
        """Execute une operation de production sur un projet existant.

        Identifiant hors catalogue de production : `OperationNotFound`.
        Le port unique refuse en outre tout `placeholder` enregistre par
        un registre injecte lorsque ce client l'execute via la facade
        reelle — voir `evaluate_harmonic_intent` et `describe_operations`.
        """
        self.operation_schema(operation_id)  # refus explicite des placeholders/inconnus
        return self._parcours.executer(
            operation_id,
            project_id=project_id,
            revision_id=revision_id,
            params=params,
            budget=budget,
            seed=seed,
            idempotency_key=idempotency_key,
        )

    # -- operation reelle : intention harmonique ------------------------ #

    def evaluate_harmonic_intent(
        self,
        *,
        spec: Mapping[str, Any],
        project_id: str | None = None,
        document: MusicalDocument | None = None,
        revision_id: str | None = None,
        observations: Mapping[str, Any] | None = None,
        profile: str = "unknown",
        end_tick: int | None = None,
        budget: Budget | None = None,
        seed: int | None = None,
        idempotency_key: str = "",
        name: str = "harmonic-intent",
    ) -> RunRecord:
        """Evalue une intention harmonique explicite sur des observations moteur.

        Formes d'appel (exactement une source de revision) :

        - `project_id=` (+ `revision_id=` optionnel) : evalue la tete (ou
          la revision designee) de ce projet ;
        - `document=` (`MusicalDocument`) : cree un projet ephemere dans
          le stockage du client avec ce document comme revision initiale,
          puis evalue sa tete. `observations`, lorsqu'il est fourni, est
          passe en `params` (jamais injecte dans le payload : le codec
          C08 refuse des cles non textuelles que les lignes moteur
          complettes contiennent) ; a defaut, le port reutilise
          `payload['harmonic_observations']` si le document en porte deja
          une copie compatible codec.

        `spec` est la specification de l'evaluateur historique
        (`{coordinate_system: 'midi_ticks', constraints: [...]}` — voir
        `operation_schema(HARMONIC_INTENT_OPERATION_ID)['input_schema']`).
        `observations` est `{observations: [...], execution: [...]}`
        produit par le moteur historique (extraction : `harmonic_evidence`
        dans `anamu_analysis.application_bridge`). `profile` defaut
        `'unknown'` (statuts bloques conserves, jamais promus) ; seul
        `'gm1'` debloque les lectures observees. `end_tick` defaut : fin
        declaree du document (`end_tick`/`source_features.end_tick`).

        Retour : le `RunRecord` persiste (son `.result` est le `RunResult`
        du port). Entrees musicales manquantes -> run bloque explicite
        (`missing_inputs`), pas d'exception ; spec invalide -> run bloque
        avec `errors` ; aucun detecteur n'est relance par la facade.
        """
        if project_id is not None and document is not None:
            raise ValidationFailed(
                "project_id et document sont exclusifs : fournir exactement une source de revision",
                details={"project_id": project_id},
            )
        if project_id is None and document is None:
            raise ValidationFailed(
                "project_id ou document requis pour evaluer une intention harmonique",
                details={"operation_id": HARMONIC_INTENT_OPERATION_ID},
            )
        if not isinstance(spec, Mapping):
            raise ValidationFailed(
                "spec d'intention harmonique : mapping {coordinate_system, constraints} requis",
                details={"operation_id": HARMONIC_INTENT_OPERATION_ID, "type": type(spec).__name__},
            )

        params: dict[str, Any] = {
            "harmonic_intent_spec": dict(spec),
            "profile": profile,
        }
        if end_tick is not None:
            params["end_tick"] = end_tick

        if document is not None:
            doc = document
            # Les lignes moteur completes ne transitent PAS par le payload
            # du document (codec C08 : cles textuelles uniquement, taille
            # bornee) : elles restent en params, lues par l'adaptateur via
            # OperationContext.params. Seule une copie deja presente dans
            # le payload d'origine est reutilisee par le port.
            if observations is not None:
                params["harmonic_observations"] = dict(observations)
            project, _initial = self._parcours.creer_projet(name, doc)
            project_id = project.project_id
            revision_id = None
        elif observations is not None:
            params["harmonic_observations"] = dict(observations)

        assert project_id is not None  # pour le verific-eur de types ; garde ci-dessus
        return self._parcours.executer(
            HARMONIC_INTENT_OPERATION_ID,
            project_id=project_id,
            revision_id=revision_id,
            params=params,
            budget=budget,
            seed=seed,
            idempotency_key=idempotency_key,
        )

    # -- adoption (pass-through borne au parcours) ---------------------- #

    def adopt(self, run_id: str, proposal_id: str, *, expected_revision_id: str | None = None) -> Revision:
        """Adopte une proposition d'un run (controle revision/locks du parcours).

        `RevisionConflict` si la base est obsolete, `LockViolation` si un
        verrou couvre la cible, `NotFound` si run/proposition absent.
        La facade n'adopte jamais silencieusement une autre base.
        """
        return self._parcours.adopter(
            run_id, proposal_id, expected_revision_id=expected_revision_id
        )

    def close(self) -> None:
        """Ferme le stockage sous-jacent (sans effet sur le registre)."""
        close = getattr(self._store, "close", None)
        if callable(close):
            close()


def create_client(
    store: Store | None = None,
    registry: OperationRegistry | None = None,
    *,
    principal: str = "python-client",
) -> AnaMuClient:
    """Fabrique explicite : client sur stockage/registre fournis ou defauts de production."""
    return AnaMuClient(store, registry, principal=principal)


__all__ = [
    "HARMONIC_INTENT_OPERATION",
    "AnaMuClient",
    "create_client",
]
