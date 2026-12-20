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
    "coordonnee du rapport conservee sans conversion : midi_ticks "
    "(PPQ du document pour les portees projetees) ou score_ticks "
    "(PPQ score declare pour les portees projetees, sinon portee None) ; "
    "midi_ticks et score_ticks ne sont jamais apparies entre eux",
    "les observations sont celles fournies (revue ou contexte params) : aucun detecteur n'est relance ici",
)

#: Schema explicite de l'operation reelle `harmony.evaluate_harmonic_intent`.
#: C'est le contrat lu par la facade Python (`anamu.application.facade`) : un
#: client n'a ni a connaitre les modules internes, ni a deviner les cles.
#: `params` decalque `evaluate_harmonic_intent_operation` ; `output` decalque
#: la lecture de`RunResult` consommee la (`evaluations[].measures`,
#: `observations[0].data`) ; `errors` liste les refus structurels possibles
#: (bloque musical conserve tel quel, jamais promu en erreur 500).
HARMONIC_INTENT_INPUT_SCHEMA: dict[str, Any] = {
    "operation_id": HARMONIC_INTENT_OPERATION_ID,
    "version": "1.0.0",
    "coordinate_system": ["midi_ticks", "score_ticks"],
    "revision": {
        "required": ["revision_id"],
        "optional": ["document.payload"],
        "notes": (
            "snapshot immuable (Revision) ; le document n'est jamais mute. "
            "payload.harmonic_observations {observations, execution} est "
            "reutilise quand params.harmonic_observations est absent ; "
            "payload.end_tick ou payload.source_features.end_tick fournit "
            "la fin declaree quand params.end_tick est absent."
        ),
    },
    "params": {
        "harmonic_intent_spec": {
            "required": True,
            "type": "mapping {coordinate_system: 'midi_ticks'|'score_ticks', constraints: [...] }",
            "constraints": (
                "1..64 objets {id, kind, span_ticks, expect, match[, "
                "allow_structural_substitution]} ; span_ticks [debut, fin) "
                "entiers avec 0 <= debut < fin <= end_tick ; expect "
                "'require'|'avoid' ; kind dans "
                "{formula, associated_ii, dominant_chain, cadential_arrival, "
                "tonal_installation, composite_layer, persistent_support, "
                "constant_structure, dominant_continuation, metric_reduction, "
                "phrase_hierarchy} ; match non vide, cles limitees aux "
                "champs du kind (voir champs ci-dessous)."
            ),
            "fields_by_kind": {
                "formula": ["name", "tonic_pc", "mode", "terminal"],
                "associated_ii": ["target_pc", "dominant_relation", "destination_status"],
                "dominant_chain": ["target_pc", "dominant_count"],
                "cadential_arrival": ["candidate_tonic_pc", "dominant_quality", "mode", "relation"],
                "tonal_installation": [
                    "continuation_evidence", "reference_pc", "destination_pc",
                    "reference_mode", "destination_mode",
                ],
                "composite_layer": [
                    "basis", "kind", "single_chord_model_status",
                    "has_layer_continuation",
                ],
                "persistent_support": [
                    "support_midi_key", "support_type", "support_event_count",
                    "source_track", "source_channel", "register_role",
                    "other_collection_count",
                ],
                "constant_structure": [
                    "stacking_regime", "registered_shift_semitones",
                    "background_status",
                ],
                "dominant_continuation": [
                    "root_pc", "target_pc", "outcome", "evidence_status",
                    "functional_evidence_status",
                ],
                "metric_reduction": [
                    "support", "level", "window_index",
                    "in_coarsest_supported_partition",
                    "repeated_registered_attack_pattern",
                    "stable_registered_bass", "pitch_classes", "exact_reading",
                    "reading_count", "lowest_interval", "collection_basis",
                    "collection_reading", "collection_root_pc",
                    "collection_template", "irregular_root_pc",
                    "irregular_template", "irregular_mode", "irregular_basis",
                    "irregular_registered_bass",
                ],
                "phrase_hierarchy": [
                    "policy", "policies", "alternative_id", "unit_count",
                    "internal_cut_ticks", "boundaries_crossed_by_return_count",
                    "boundaries_crossed_by_return_ticks",
                    "refines_alternative_ids", "refined_by_alternative_ids",
                    "nonnested_with_alternative_ids",
                    "has_different_target_interior_return",
                    "different_target_interior_return_count",
                    "returns_with_interior_arrival_count", "references",
                    "selection",
                ],
            },
            "notes": (
                "name (kind=formula) doit identifier un gabarit de "
                "anamu_analysis.harmonic_syntax.FORMULAS ; *_pc entier 0..11 ; "
                "dominant_count >= 2 ; mode 'major'|'minor' ; terminal dans "
                "{tonic_arrival, deceptive, open_dominant} ; "
                "allow_structural_substitution booleen, formule uniquement ; "
                "persistent_support : support_type dans "
                "{one_key_event, contiguous_reattacks}, support_midi_key entier "
                "0..127, support_event_count >= 1, register_role dans "
                "{bass, inner, upper, shared_extreme} (rang uniforme seulement), "
                "source_track/source_channel entiers >= 0, "
                "other_collection_count >= 2 ; aucune fonction de pedale certifiee ; "
                "metric_reduction : admis sur les routes midi_ticks et "
                "score_ticks (score_notation_context) ; les lignes de "
                "l'autre systeme du meme finding sont filtrees par "
                "coordinate_system ; sur la route score_ticks, seuls "
                "metric_reduction, phrase_hierarchy et composite_layer "
                "sont admis, tout autre kind est refuse par l'evaluateur ; "
                "support dans {literal_invariant_collection, "
                "repeated_registered_attack_projection, unresolved, "
                "irregular_candidate} ; level entier 0..2 (0=mesure, 1=demi, 2=quart) ; "
                "window_index entier >= 0 ; in_coarsest_supported_partition / "
                "repeated_registered_attack_pattern / stable_registered_bass booleens ; "
                "pitch_classes liste triee non vide de classes 0..11 (lecture de "
                "collection aux bornes exactes du span) ; reading_count entier >= 0 ; "
                "lowest_interval entier ou null ; collection_basis dans "
                "{metric_window, irregular_candidate} ; collection_template / "
                "irregular_template dans CHORD_TEMPLATES du detecteur ; "
                "collection_root_pc / irregular_root_pc entier 0..11 ; "
                "irregular_mode dans {whole_texture, upper_over_registered_bass} ; "
                "irregular_basis dans {explicit_stepwise_elaboration, "
                "independent_bass_and_upper_collection, nonrepeating_accumulation} ; "
                "irregular_registered_bass entier 0..127 ; une candidate irreguliere "
                "n'est jamais promue en fenetre de partition metrique selectionnee "
                "(in_coarsest_supported_partition=false, collection_basis="
                "irregular_candidate) ; fenetre non resolue ou absente : "
                "not_demonstrated / blocked_input_or_detector, jamais une refutation ; "
                "phrase_hierarchy : admis sur les routes midi_ticks et "
                "score_ticks (score_notation_context) ; les lignes de "
                "l'autre systeme du meme finding (roles formels ecrits "
                "compris) sont filtrees par coordinate_system ; policy/policies dans "
                "{local_arrival_partition, articulation_supported_partition, "
                "metric_aligned_arrival_partition, shared_reference_partition, "
                "formal_role_span_partition, formal_role_unit_partition} "
                "(vocabulaire du detecteur, aucune politique elue) ; "
                "alternative_id chaine 'hierarchy:N' emise ; unit_count entier >= 1 ; "
                "internal_cut_ticks liste triee sans doublon d'entiers >= 0 "
                "(coupes internes completes de l'alternative emise, pas le resume "
                "tronque a douze) ; boundaries_crossed_by_return_count entier >= 0 "
                "et boundaries_crossed_by_return_ticks liste triee correspondante "
                "(un retour traversant une coupe ne l'annule pas) ; "
                "refines_alternative_ids / refined_by_alternative_ids / "
                "nonnested_with_alternative_ids listes d'identifiants 'hierarchy:N' "
                "des relations partition_refinement / nonnested_competing_partitions "
                "emises (aucun raffinement n'efface une partition non emboitee : "
                "elle reste temoin concurrent / other_reading) ; "
                "has_different_target_interior_return booleen, "
                "different_target_interior_return_count / "
                "returns_with_interior_arrival_count entiers >= 0 (arrivee "
                "interieure a un retour, cible differente ou non) ; references "
                "liste de {pc entier 0..11, mode major|minor} emise par "
                "l'alternative ; selection uniquement 'not_established' (aucune "
                "frontiere certifiee phrase ; global_tonality_and_phrase_hierarchy "
                "reste not_established) ; finding absent ou detecteur bloque : "
                "blocked_input_or_detector, jamais lu comme absence de phrase."
            ),
        },
        "harmonic_observations": {
            "required": False,
            "type": "mapping {observations: [...], execution: [...]}",
            "notes": (
                "produit par le moteur historique (ou extrait par "
                "anamu_analysis.application_bridge.harmonic_evidence) ; "
                "a defaut de params, lu dans "
                "revision.document.payload['harmonic_observations']. "
                "Sans l'un ni l'autre : RunResult blocked (missing_inputs)."
            ),
        },
        "profile": {
            "required": False,
            "type": "str, defaut 'unknown'",
            "notes": "seul 'gm1' debloque les statuts observes midi_ticks ; "
                     "tout autre profil donne blocked_input_or_detector sur "
                     "cette route. La route score_ticks est gatee par le "
                     "statut propre du detecteur score, pas par profile.",
        },
        "end_tick": {
            "required": False,
            "type": "int > 0",
            "notes": (
                "fin declaree explicite ; sinon payload end_tick / "
                "source_features.end_tick ; jamais deduite de la derniere "
                "portee observee. Absente partout : RunResult blocked."
            ),
        },
    },
    "budget": "Budget C08 (max_results tronque les evaluations en PARTIAL apres coup ; "
              "max_duration_ms depasse -> PARTIAL/TIMEOUT, jamais d'extension silencieuse).",
    "ignored_params": "toute cle params hors harmonic_intent_spec/harmonic_observations/profile/end_tick est ignoree par l'adaptateur.",
}

HARMONIC_INTENT_OUTPUT_SCHEMA: dict[str, Any] = {
    "type": "RunResult (anamu.application.model)",
    "operation_id": HARMONIC_INTENT_OPERATION_ID,
    "on_success": {
        "status": "completed | partial (partial quand au moins une contrainte est blocked_input_or_detector ou not_demonstrated)",
        "termination": "objective_satisfied | missing_evidence (si partial)",
        "observations[0]": "compte et empreinte des lignes moteur fournies (provenance) ; les lignes "
                           "elles-memes ne sont pas recopies (cle d'indice dans les evaluations)",
        "evaluations[]": "une par contrainte, dans l'ordre declare : {evaluation_id, status "
                         "(satisfied|violated|unknown), level 'harmonic_intent:<kind>', span "
                         "(systeme du rapport projete via le PPQ declare de ce systeme : "
                         "ticks_per_quarter du document pour midi_ticks, "
                         "ticks_per_quarter_score du document pour score_ticks ; "
                         "sinon None, jamais converti entre systemes), "
                         "summary, constraint_id, measures {harmonic_intent_status, expect, match, "
                         "matching_witnesses, substitution_only_witnesses, other_readings, "
                         "provenance {evaluator, operation_id, spec_sha256, profile, end_tick, "
                         "coordinate_system (systeme du rapport), "
                         "input_revision_id}}} ; substitution_only et avoidance_unresolved restent "
                         "unknown (jamais promus en satisfied/violated)",
        "conflicts[]": "uniquement les avoidance_conflict (expect='avoid') : {constraint_id, kind, "
                       "expect, status, evaluation_id, matching_witnesses, reason} — conflit "
                       "conditionnel sur temoin exact, pas une impossibilite",
        "limits": "HARMONIC_INTENT_LIMITATIONS, toujours presents",
        "reproducibility": "{engine_version, operation_version 'harmony.evaluate_harmonic_intent@1.0.0'} completees par le registre (seed, connaissance)",
    },
    "refs": "operation_id, run_id, base_revision_id (revision d'entree), evaluation_id/constraint_id par contrainte, input_revision_id dans la provenance",
}

HARMONIC_INTENT_ERRORS: dict[str, Any] = {
    "blocked_musical": (
        "RunResult status=blocked, termination=missing_evidence, missing_inputs nommant "
        "params.harmonic_intent_spec / params.harmonic_observations(.observations|.execution) / "
        "end_tick — resultat valide, pas une exception"
    ),
    "invalid_spec": (
        "spec present mais invalide selon l'evaluateur historique (contraintes, portee, predicat) : "
        "RunResult blocked avec errors=['specification d'intention invalide: ...']"
    ),
    "operation_not_found": (
        "identifiant hors registre de production (default_registry) : OperationNotFound "
        "(anamu.application.errors, code operation_not_found) — les placeholders "
        "anamu.examples.integration_ops ne sont jamais enregistres par defaut"
    ),
    "handler_error": (
        "exception hors contrat dans le handler : RunResult failed/Termination.ERROR "
        "produit par OperationRegistry.run, errors=['<Type>: <message>']"
    ),
}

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
    et la portee dans le systeme du rapport (``midi_ticks`` ou
    ``score_ticks``) restent ceux de l'evaluateur.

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
    coordinate_system = str(report["coordinate_system"])
    provenance = {
        "evaluator": HARMONIC_INTENT_EVALUATOR,
        "operation_id": HARMONIC_INTENT_OPERATION_ID,
        "spec_sha256": spec_sha256,
        "profile": profile,
        "end_tick": int(end_tick),
        "coordinate_system": coordinate_system,
        "observation_count": len(observations),
        "execution_count": len(execution),
        "input_revision_id": revision.revision_id,
    }
    if coordinate_system == "score_ticks":
        ppq = payload.get("ticks_per_quarter_score")
    elif coordinate_system == "midi_ticks":
        ppq = payload.get("ticks_per_quarter")
    else:
        ppq = None
    ppq = ppq if isinstance(ppq, int) and not isinstance(ppq, bool) and ppq > 0 else None

    def span_for(span_ticks: Any) -> Span | None:
        if ppq is None or not isinstance(span_ticks, (list, tuple)) or len(span_ticks) != 2:
            return None
        return Span(
            clock_id=coordinate_system,
            start=Rational(int(span_ticks[0]), ppq),
            end=Rational(int(span_ticks[1]), ppq),
            scope=coordinate_system,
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


#: comparateur de sixtes augmentees expose par ce port (API publique `anamu.harmony`)
COMPARE_AUGMENTED_SIXTHS_EVALUATOR = "anamu.harmony.compare_variants"
COMPARE_AUGMENTED_SIXTHS_OPERATION_ID = "harmony.compare_augmented_sixths"
COMPARE_AUGMENTED_SIXTHS_LIMITATIONS = (
    "calcul depuis une tonalité déclarée (params.key) uniquement : aucune graphie observée n'est déduite d'un document",
    "aucune détection dans un document : aucune sonorité observée n'est relue comme sixte augmentée",
    "les graphies, résolutions et lectures enharmoniques sont celles de "
    "anamu.harmony.compare_variants pour la tonalité déclarée ; aucune lecture concurrente n'est tranchée",
)

#: Schema explicite de l'operation reelle `harmony.compare_augmented_sixths`,
#: sur le meme modele que `HARMONIC_INTENT_*` : `params` decalque
#: `compare_augmented_sixths_operation` ; `output` decalque la lecture de
#: `RunResult` consommee la (`observations[0].data`, evaluations par variante) ;
#: `errors` liste les refus structurels possibles (bloque musical conserve
#: tel quel, jamais promu en erreur 500).
COMPARE_AUGMENTED_SIXTHS_INPUT_SCHEMA: dict[str, Any] = {
    "operation_id": COMPARE_AUGMENTED_SIXTHS_OPERATION_ID,
    "version": "1.0.0",
    "revision": {
        "required": ["revision_id"],
        "optional": [],
        "notes": (
            "snapshot immuable (Revision) ; le document n'est jamais lu pour "
            "en deduire une graphie, et jamais mute. La tonalité vient "
            "uniquement de params.key."
        ),
    },
    "params": {
        "key": {
            "required": True,
            "type": "str, format accepte par anamu.harmony.pitch.Key.parse",
            "notes": (
                "tonalité déclarée, par exemple 'C', 'Am', 'Bb' ou 'C majeur' "
                "(memes tonalités que le parcours anamu.harmony.aug6_example). "
                "Absente ou illisible : RunResult blocked (missing_inputs "
                "nommant params.key), sans exception propagee."
            ),
        },
    },
    "budget": "Budget C08 (max_results tronque les propositions ; "
              "max_duration_ms depasse -> PARTIAL/TIMEOUT, jamais d'extension silencieuse).",
    "ignored_params": "toute cle params hors key est ignoree par l'adaptateur.",
}

COMPARE_AUGMENTED_SIXTHS_OUTPUT_SCHEMA: dict[str, Any] = {
    "type": "RunResult (anamu.application.model)",
    "operation_id": COMPARE_AUGMENTED_SIXTHS_OPERATION_ID,
    "on_success": {
        "status": "completed",
        "termination": "objective_satisfied",
        "observations[0]": "comparison complete de anamu.harmony.compare_variants pour la "
                           "tonalité déclarée : {evaluator, operation_id, declared_key, parsed_key, "
                           "input_revision_id, key, shared_roles, shared_spellings, graphies "
                           "[graphie reliee par '-' de chaque variante], variants[] {label, quality, "
                           "tones, spellings, graphie}, resolutions[] {label, direct, "
                           "parallel_fifth_risk, risk_note, via_six_four, enharmonic}}",
        "evaluations[]": "une par variante, dans l'ordre It+6/Fr+6/Ger+6 : {evaluation_id, status "
                         "unknown (comparaison descriptive, aucune exigence satisfaite ou violee), "
                         "level 'augmented_sixth:<label>', summary, measures {variant "
                         "(graphie comprise), resolution (directe, risque de quintes paralleles, "
                         "route 6/4, lecture enharmonique), provenance}}",
        "limits": "COMPARE_AUGMENTED_SIXTHS_LIMITATIONS, toujours presents",
        "reproducibility": "{engine_version, operation_version "
                            "'harmony.compare_augmented_sixths@1.0.0'} completees par le registre (seed, connaissance)",
    },
    "refs": "operation_id, run_id, base_revision_id (revision d'entree), input_revision_id dans la provenance",
}

COMPARE_AUGMENTED_SIXTHS_ERRORS: dict[str, Any] = {
    "blocked_missing_key": (
        "RunResult status=blocked, termination=missing_evidence, missing_inputs="
        "('params.key',) quand la tonalité déclarée est absente — resultat valide, "
        "pas une exception, document de la revision non mute"
    ),
    "blocked_invalid_key": (
        "params.key present mais illisible selon Key.parse : RunResult blocked avec "
        "missing_inputs=('params.key',) et errors=['tonalité illisible pour params.key: ...']"
    ),
    "operation_not_found": (
        "identifiant hors registre de production (default_registry) : OperationNotFound "
        "(anamu.application.errors, code operation_not_found) — les placeholders "
        "anamu.examples.integration_ops ne sont jamais enregistres par defaut"
    ),
    "handler_error": (
        "exception hors contrat dans le handler : RunResult failed/Termination.ERROR "
        "produit par OperationRegistry.run, errors=['<Type>: <message>']"
    ),
}

#: alias courts H12 (mêmes objets que les schemas canoniques ci-dessus)
AUG6_EVALUATOR = COMPARE_AUGMENTED_SIXTHS_EVALUATOR
AUG6_OPERATION_ID = COMPARE_AUGMENTED_SIXTHS_OPERATION_ID
AUG6_LIMITATIONS = COMPARE_AUGMENTED_SIXTHS_LIMITATIONS
AUG6_INPUT_SCHEMA = COMPARE_AUGMENTED_SIXTHS_INPUT_SCHEMA
AUG6_OUTPUT_SCHEMA = COMPARE_AUGMENTED_SIXTHS_OUTPUT_SCHEMA
AUG6_ERRORS = COMPARE_AUGMENTED_SIXTHS_ERRORS


def compare_augmented_sixths_operation(context: OperationContext) -> RunResult:
    """Compare les trois sixtes augmentées dans une tonalité déclarée.

    Adaptateur mince du port unique `integration.ports` vers l'API publique
    `anamu.harmony.compare_variants` (import paresseux : le comparateur pur
    ne connait pas ce port). Aucune regle musicale n'est ajoutee : graphies,
    resolutions (directe, route 6/4 de l'allemande, risque de quintes
    paralleles) et lectures enharmoniques restent ceux du comparateur.

    Entree : ``params.key``, tonalité au format accepte par
    ``anamu.harmony.pitch.Key.parse`` (par exemple ``"C"`` ou ``"Am"``,
    mêmes tonalités que le parcours ``anamu.harmony.aug6_example``), lue
    depuis le snapshot de revision immuable, jamais depuis le document :
    il s'agit d'un calcul depuis une tonalité déclarée, pas d'une détection
    dans un document, et aucune graphie observée n'est deduite. Cle absente
    ou illisible : RunResult blocked nommant ``params.key``, sans exception
    propagee et sans mutation du document.
    """
    revision = context.revision
    params = dict(context.params)
    raw_key = params.get("key")

    def blocked(errors: tuple[str, ...] = ()) -> RunResult:
        return RunResult(
            run_id=new_id("run"),
            base_revision_id=revision.revision_id,
            status=RunStatus.BLOCKED,
            termination=Termination.MISSING_EVIDENCE,
            operation_id=COMPARE_AUGMENTED_SIXTHS_OPERATION_ID,
            missing_inputs=("params.key",),
            limits=COMPARE_AUGMENTED_SIXTHS_LIMITATIONS,
            errors=errors,
        )

    if not isinstance(raw_key, str) or not raw_key.strip():
        errors = (
            (f"tonalité illisible pour params.key: {raw_key!r}",)
            if raw_key is not None
            else ()
        )
        return blocked(errors)

    from anamu.harmony import Key, compare_variants

    try:
        comparison = compare_variants(Key.parse(raw_key))
    except (TypeError, ValueError) as exc:
        return blocked((f"tonalité illisible pour params.key: {exc}",))

    comparison_data = comparison.to_dict()
    graphies = ["-".join(variant.spellings) for variant in comparison.variants]
    enriched_variants = [
        {**variant_data, "graphie": graphie}
        for variant_data, graphie in zip(comparison_data["variants"], graphies)
    ]
    provenance = {
        "evaluator": COMPARE_AUGMENTED_SIXTHS_EVALUATOR,
        "operation_id": COMPARE_AUGMENTED_SIXTHS_OPERATION_ID,
        "declared_key": raw_key.strip(),
        "parsed_key": dict(comparison.key),
        "input_revision_id": revision.revision_id,
    }
    observed = Observation(
        observation_id=new_id("observation"),
        summary=(
            f"comparaison des trois sixtes augmentées en {raw_key.strip()} : "
            + ", ".join(
                f"{variant.label} {graphie}" for variant, graphie in zip(comparison.variants, graphies)
            )
        ),
        data={
            **provenance,
            "key": dict(comparison.key),
            "shared_roles": list(comparison.shared_roles),
            "shared_spellings": list(comparison.shared_spellings),
            "graphies": graphies,
            "variants": enriched_variants,
            "resolutions": comparison_data["resolutions"],
        },
        algorithm=COMPARE_AUGMENTED_SIXTHS_EVALUATOR,
        input_revision_id=revision.revision_id,
        limitations=COMPARE_AUGMENTED_SIXTHS_LIMITATIONS,
    )
    evaluations = [
        Evaluation(
            evaluation_id=new_id("evaluation"),
            status=EvaluationStatus.UNKNOWN,
            level=f"augmented_sixth:{variant.label}",
            summary=(
                f"{variant.label} : {graphie} — "
                f"lecture enharmonique {resolution.enharmonic.label}"
            ),
            measures={
                "variant": variant_data,
                "resolution": resolution_data,
                "provenance": provenance,
            },
        )
        for variant, graphie, variant_data, resolution, resolution_data in zip(
            comparison.variants,
            graphies,
            enriched_variants,
            comparison.resolutions,
            comparison_data["resolutions"],
        )
    ]
    return RunResult(
        run_id=new_id("run"),
        base_revision_id=revision.revision_id,
        status=RunStatus.COMPLETED,
        termination=Termination.OBJECTIVE_SATISFIED,
        operation_id=COMPARE_AUGMENTED_SIXTHS_OPERATION_ID,
        observations=(observed,),
        evaluations=tuple(evaluations),
        limits=COMPARE_AUGMENTED_SIXTHS_LIMITATIONS,
        reproducibility=Reproducibility(
            engine_version=ENGINE_VERSION,
            operation_version=f"{COMPARE_AUGMENTED_SIXTHS_OPERATION_ID}@1.0.0",
        ),
    )


COMPARE_AUGMENTED_SIXTHS_SPEC = OperationSpec(
    operation_id=COMPARE_AUGMENTED_SIXTHS_OPERATION_ID,
    version="1.0.0",
    objective=(
        "Comparer les trois sixtes augmentées (italienne, française, allemande) "
        "d'une tonalité déclarée via anamu.harmony.compare_variants : graphies, "
        "résolutions et lectures enharmoniques, sans détection dans un document"
    ),
    handler=compare_augmented_sixths_operation,
    domains=("harmony",),
    capabilities=("compare",),
    family="evaluate",
    owner="C03",
    placeholder=False,
    limitations=COMPARE_AUGMENTED_SIXTHS_LIMITATIONS,
)

#: alias court H12 (même objet que la spec canonique ci-dessus)
AUG6_SPEC = COMPARE_AUGMENTED_SIXTHS_SPEC


def _register_augmented_sixths(registry: OperationRegistry) -> OperationRegistry:
    if not registry.has(COMPARE_AUGMENTED_SIXTHS_SPEC.operation_id):
        registry.register(COMPARE_AUGMENTED_SIXTHS_SPEC)
    return registry


def default_registry() -> OperationRegistry:
    """Catalogue de production : uniquement les operations reelles enregistrees.

    Aucune operation placeholder n'est proposee par defaut : les adaptateurs
    de demonstration restent explicites (`anamu.examples.integration_ops`).
    """
    registry = _register_harmonic_evaluator(OperationRegistry())
    return _register_augmented_sixths(registry)


__all__ = [
    "AUG6_ERRORS",
    "AUG6_EVALUATOR",
    "AUG6_INPUT_SCHEMA",
    "AUG6_LIMITATIONS",
    "AUG6_OPERATION_ID",
    "AUG6_OUTPUT_SCHEMA",
    "AUG6_SPEC",
    "COMPARE_AUGMENTED_SIXTHS_ERRORS",
    "COMPARE_AUGMENTED_SIXTHS_EVALUATOR",
    "COMPARE_AUGMENTED_SIXTHS_INPUT_SCHEMA",
    "COMPARE_AUGMENTED_SIXTHS_LIMITATIONS",
    "COMPARE_AUGMENTED_SIXTHS_OPERATION_ID",
    "COMPARE_AUGMENTED_SIXTHS_OUTPUT_SCHEMA",
    "COMPARE_AUGMENTED_SIXTHS_SPEC",
    "ENGINE_VERSION",
    "HARMONIC_INTENT_ERRORS",
    "HARMONIC_INTENT_EVALUATOR",
    "HARMONIC_INTENT_INPUT_SCHEMA",
    "HARMONIC_INTENT_LIMITATIONS",
    "HARMONIC_INTENT_OPERATION_ID",
    "HARMONIC_INTENT_OUTPUT_SCHEMA",
    "HARMONIC_INTENT_SPEC",
    "OPERATION_FAMILIES",
    "OperationContext",
    "OperationRegistry",
    "OperationSpec",
    "compare_augmented_sixths_operation",
    "default_registry",
    "evaluate_harmonic_intent_operation",
]