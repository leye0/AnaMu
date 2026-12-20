"""Contrat externe canonique : objets JSON du service C08.

Aucune regle de musique ici : identites, temps, revisions, patchs,
verrouillages, propositions, travaux et artefacts. Les representations
musicales transitent en documents JSON generiques (schema_version) que les
operations C01-C07 interpretent via leurs ports.
"""

from __future__ import annotations

import json
import math
from dataclasses import dataclass, field, replace
from enum import Enum
from fractions import Fraction
from typing import Any, Iterable, Mapping, Sequence

SCHEMA_VERSION = 1

MAX_DOCUMENT_BYTES = 4_000_000
MAX_PATCH_OPS = 500
MAX_JSON_DEPTH = 32


# --------------------------------------------------------------------------- #
# Temps exact
# --------------------------------------------------------------------------- #


@dataclass(frozen=True, slots=True)
class Rational:
    """Temps note en fractions exactes ; JSON : [num, den]."""

    num: int
    den: int = 1

    def __post_init__(self) -> None:
        if self.den == 0:
            raise ValueError("denominateur nul")
        if self.den < 0:
            object.__setattr__(self, "num", -self.num)
            object.__setattr__(self, "den", -self.den)

    @property
    def fraction(self) -> Fraction:
        return Fraction(self.num, self.den)

    def to_list(self) -> list[int]:
        f = self.fraction
        return [f.numerator, f.denominator]

    @classmethod
    def from_any(cls, value: Any) -> Rational:
        if isinstance(value, Rational):
            return value
        if isinstance(value, int):
            return cls(value, 1)
        if isinstance(value, Fraction):
            return cls(value.numerator, value.denominator)
        if isinstance(value, (list, tuple)) and len(value) == 2:
            return cls(int(value[0]), int(value[1]))
        if isinstance(value, float) and value.is_integer():
            return cls(int(value), 1)
        raise ValueError(f"rationnel invalide: {value!r}")

    def __float__(self) -> float:
        return self.num / self.den

    def __lt__(self, other: Rational) -> bool:
        return self.fraction < other.fraction

    def __le__(self, other: Rational) -> bool:
        return self.fraction <= other.fraction

    def __add__(self, other: Rational) -> Rational:
        f = self.fraction + other.fraction
        return Rational(f.numerator, f.denominator)


@dataclass(frozen=True, slots=True)
class Span:
    """Intervalle semi-ouvert [start, end) sur une horloge, portee optionnelle."""

    clock_id: str
    start: Rational
    end: Rational
    scope: str = ""

    def __post_init__(self) -> None:
        if self.end < self.start:
            raise ValueError("fin de portee avant le debut")

    def to_dict(self) -> dict[str, Any]:
        return {
            "clock_id": self.clock_id,
            "start": self.start.to_list(),
            "end": self.end.to_list(),
            "scope": self.scope,
        }

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> Span:
        return cls(
            clock_id=str(data.get("clock_id", "score-qn")),
            start=Rational.from_any(data.get("start", [0, 1])),
            end=Rational.from_any(data.get("end", [0, 1])),
            scope=str(data.get("scope", "")),
        )


# --------------------------------------------------------------------------- #
# Statuts
# --------------------------------------------------------------------------- #


class RunStatus(str, Enum):
    QUEUED = "queued"
    RUNNING = "running"
    COMPLETED = "completed"
    PARTIAL = "partial"
    BLOCKED = "blocked"
    CANCELLED = "cancelled"
    FAILED = "failed"
    INTERRUPTED = "interrupted"


class Termination(str, Enum):
    OBJECTIVE_SATISFIED = "objective_satisfied"
    FRONTIER_EXHAUSTED = "frontier_exhausted"
    PROVEN_INFEASIBLE = "proven_infeasible"
    BUDGET_EXHAUSTED = "budget_exhausted"
    MISSING_EVIDENCE = "missing_evidence"
    CANCELLED = "cancelled"
    ERROR = "error"
    TIMEOUT = "timeout"


class LockKind(str, Enum):
    IDENTITY = "identity"
    CONTENT = "content"
    STRUCTURE = "structure"
    FIELDS = "fields"


class LockEffect(str, Enum):
    MODIFY = "modify"
    DELETE = "delete"
    MOVE = "move"
    INSERT = "insert"


class Authority(str, Enum):
    HUMAN = "human"
    DELEGATED = "delegated"


class IntentStatus(str, Enum):
    DECLARED = "declared"
    ASSUMED = "assumed"
    SATISFIED = "satisfied"
    VIOLATED = "violated"
    UNKNOWN = "unknown"


class ConstraintKind(str, Enum):
    STRICT = "strict"
    PREFERENCE = "preference"
    CONVENTION = "convention"


class EvaluationStatus(str, Enum):
    SATISFIED = "satisfied"
    VIOLATED = "violated"
    UNKNOWN = "unknown"
    NOT_APPLICABLE = "not_applicable"
    NO_MATCHING_OBSERVATION = "no_matching_observation"


class Feasibility(str, Enum):
    SATISFIED = "satisfied"
    VIOLATED = "violated"
    UNKNOWN = "unknown"


# --------------------------------------------------------------------------- #
# Document musical generique (contrat, pas theorie)
# --------------------------------------------------------------------------- #


def _json_size(data: Any) -> int:
    return len(json.dumps(data, sort_keys=True, separators=(",", ":")).encode("utf-8"))


def _check_depth(data: Any, depth: int = 0) -> None:
    if depth > MAX_JSON_DEPTH:
        raise ValueError("document trop profond")
    if isinstance(data, Mapping):
        for v in data.values():
            _check_depth(v, depth + 1)
    elif isinstance(data, (list, tuple)):
        for v in data:
            _check_depth(v, depth + 1)


@dataclass(frozen=True)
class MusicalDocument:
    """Document musical JSON generique : evenements, voix, horloges, meta."""

    payload: Mapping[str, Any] = field(default_factory=dict)
    schema_version: int = SCHEMA_VERSION

    def __post_init__(self) -> None:
        object.__setattr__(self, "payload", _freeze_mapping(self.payload))
        if self.schema_version != SCHEMA_VERSION:
            raise ValueError(f"schema_version non supporte: {self.schema_version}")
        size = _json_size(self.to_dict())
        if size > MAX_DOCUMENT_BYTES:
            raise ValueError(f"document trop volumineux: {size} octets")
        _check_depth(self.to_dict())

    @property
    def document_id(self) -> str:
        return str(self.payload.get("document_id", ""))

    def to_dict(self) -> dict[str, Any]:
        return {
            "schema_version": self.schema_version,
            "document_id": self.document_id,
            "payload": _thaw_json(self.payload),
        }

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> MusicalDocument:
        version = int(data.get("schema_version", SCHEMA_VERSION))
        payload = data.get("payload")
        if payload is None:
            payload = {k: v for k, v in data.items() if k != "schema_version"}
        return cls(payload=dict(payload), schema_version=version)

    @classmethod
    def from_json(cls, text: str) -> MusicalDocument:
        return cls.from_dict(json.loads(text))

    def to_json(self) -> str:
        return json.dumps(self.to_dict(), sort_keys=True, separators=(",", ":"))


class _FrozenMapping(dict):
    """dict JSON immuable : sous-classe de dict, mutations refusees.

    L'heritage de dict conserve les usages existants (.get, dict(x),
    json.dumps, egalite avec un dict ordinaire) ; toute tentative de
    mutation levee TypeError protege le snapshot contre les mutations
    imbriquees. Le degel produit un dict ordinaire neuf.
    """

    def _bloque(self, *args: Any, **kwargs: Any) -> Any:
        raise TypeError("structure JSON gelee : mutation interdite")

    __setitem__ = _bloque
    __delitem__ = _bloque
    __ior__ = _bloque
    clear = _bloque
    pop = _bloque
    popitem = _bloque
    setdefault = _bloque
    update = _bloque


class _FrozenList(list):
    """list JSON immuable : sous-classe de list, mutations refusees."""

    def _bloque(self, *args: Any, **kwargs: Any) -> Any:
        raise TypeError("structure JSON gelee : mutation interdite")

    __setitem__ = _bloque
    __delitem__ = _bloque
    __iadd__ = _bloque
    __imul__ = _bloque
    append = _bloque
    clear = _bloque
    extend = _bloque
    insert = _bloque
    pop = _bloque
    remove = _bloque
    reverse = _bloque
    sort = _bloque


def _freeze_json(value: Any, _depth: int = 0) -> Any:
    """Copie profonde immuable d'une valeur JSON autorisee.

    Types autorises : mapping a cles textuelles, liste/tuple (normalise en
    liste gelee), str, int, float fini, bool, None. Dictionnaire vide et
    liste vide restent distincts ; une liste de paires (par exemple des
    temps rationnels [num, den]) n'est jamais relue comme dictionnaire :
    les deux genres vivent dans des classes differentes (_FrozenMapping /
    _FrozenList), sans aucune heuristique de forme. Tout autre type
    (set, bytes, Rational, Fraction, cle non textuelle, float non fini,
    structure trop profonde) est refuse par ValueError plutot que perdu
    ou converti silencieusement plus tard.
    """
    if _depth > MAX_JSON_DEPTH:
        raise ValueError("document trop profond")
    if value is None or isinstance(value, bool):
        return value
    if isinstance(value, str):
        return str(value)
    if isinstance(value, int):
        return int(value)
    if isinstance(value, float):
        if not math.isfinite(value):
            raise ValueError(f"nombre JSON non fini: {value!r}")
        return float(value)
    if isinstance(value, Mapping):
        pairs: list[tuple[str, Any]] = []
        for key, item in value.items():
            if not isinstance(key, str):
                raise ValueError(f"cle JSON non textuelle: {key!r}")
            pairs.append((str(key), _freeze_json(item, _depth + 1)))
        return _FrozenMapping(pairs)
    if isinstance(value, (list, tuple)):
        return _FrozenList(_freeze_json(item, _depth + 1) for item in value)
    raise ValueError(f"type JSON non autorise: {type(value).__name__}")


def _thaw_json(value: Any) -> Any:
    """Copie profonde ordinaire (dict/list) d'une valeur JSON autorisee.

    Un _FrozenMapping ou un mapping ordinaire redevient dict, une liste
    gelee ou ordinaire redevient list : les genres sont lus sur les
    classes, jamais devines d'apres la forme (un evenement a deux cles et
    une liste de deux paires ne sont plus confondus). Les feuilles
    passent par _freeze_json, donc les types non autorises sont refuses
    ici aussi.
    """
    if isinstance(value, Mapping):
        sortie: dict[str, Any] = {}
        for key, item in value.items():
            if not isinstance(key, str):
                raise ValueError(f"cle JSON non textuelle: {key!r}")
            sortie[str(key)] = _thaw_json(item)
        return sortie
    if isinstance(value, (list, tuple)):
        return [_thaw_json(item) for item in value]
    return _freeze_json(value)


def _copy_json(value: Any) -> Any:
    """Copie profonde ordinaire validee d'une valeur JSON autorisee."""
    return _thaw_json(_freeze_json(value))


def _freeze_mapping(value: Any) -> _FrozenMapping:
    """Gele un mapping JSON (None vaut {}), en copie profonde immuable."""
    if value is None:
        return _FrozenMapping()
    if not isinstance(value, Mapping):
        raise ValueError(f"mapping JSON attendu, recu: {type(value).__name__}")
    frozen = _freeze_json(value)
    if not isinstance(frozen, _FrozenMapping):  # pragma: no cover - garde interne
        raise ValueError("mapping JSON attendu")
    return frozen


# --------------------------------------------------------------------------- #
# Intentions, contraintes, verrouillages
# --------------------------------------------------------------------------- #


@dataclass(frozen=True, slots=True)
class Intent:
    intent_id: str
    objective: str
    span: Span | None = None
    authority: Authority = Authority.HUMAN
    status: IntentStatus = IntentStatus.DECLARED
    priority: int = 50
    params: Mapping[str, Any] = field(default_factory=dict)

    def __post_init__(self) -> None:
        object.__setattr__(self, "params", _freeze_mapping(self.params))

    def to_dict(self) -> dict[str, Any]:
        return {
            "intent_id": self.intent_id,
            "objective": self.objective,
            "span": self.span.to_dict() if self.span else None,
            "authority": self.authority.value,
            "status": self.status.value,
            "priority": self.priority,
            "params": _thaw_json(self.params),
        }

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> Intent:
        span_data = data.get("span")
        return cls(
            intent_id=str(data["intent_id"]),
            objective=str(data["objective"]),
            span=Span.from_dict(span_data) if span_data else None,
            authority=Authority(data.get("authority", "human")),
            status=IntentStatus(data.get("status", "declared")),
            priority=int(data.get("priority", 50)),
            params=dict(data.get("params") or {}),
        )


@dataclass(frozen=True, slots=True)
class Constraint:
    constraint_id: str
    kind: ConstraintKind
    predicate: str
    span: Span | None = None
    params: Mapping[str, Any] = field(default_factory=dict)
    priority: int = 50
    on_unknown: str = "unknown"

    def __post_init__(self) -> None:
        object.__setattr__(self, "params", _freeze_mapping(self.params))

    def to_dict(self) -> dict[str, Any]:
        return {
            "constraint_id": self.constraint_id,
            "kind": self.kind.value,
            "predicate": self.predicate,
            "span": self.span.to_dict() if self.span else None,
            "params": _thaw_json(self.params),
            "priority": self.priority,
            "on_unknown": self.on_unknown,
        }

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> Constraint:
        span_data = data.get("span")
        return cls(
            constraint_id=str(data["constraint_id"]),
            kind=ConstraintKind(data["kind"]),
            predicate=str(data["predicate"]),
            span=Span.from_dict(span_data) if span_data else None,
            params=dict(data.get("params") or {}),
            priority=int(data.get("priority", 50)),
            on_unknown=str(data.get("on_unknown", "unknown")),
        )


@dataclass(frozen=True, slots=True)
class Lock:
    lock_id: str
    target_ids: tuple[str, ...]
    kind: LockKind
    effects: tuple[LockEffect, ...] = (LockEffect.MODIFY, LockEffect.DELETE)
    fields: tuple[str, ...] = ()
    span: Span | None = None
    origin_revision_id: str = ""

    def covers(self, target_id: str, effect: LockEffect) -> bool:
        return effect in self.effects and (
            target_id in self.target_ids or (self.span is not None and self.kind == LockKind.STRUCTURE)
        )

    def to_dict(self) -> dict[str, Any]:
        return {
            "lock_id": self.lock_id,
            "target_ids": list(self.target_ids),
            "kind": self.kind.value,
            "effects": [e.value for e in self.effects],
            "fields": list(self.fields),
            "span": self.span.to_dict() if self.span else None,
            "origin_revision_id": self.origin_revision_id,
        }

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> Lock:
        span_data = data.get("span")
        return cls(
            lock_id=str(data["lock_id"]),
            target_ids=tuple(str(x) for x in data.get("target_ids") or ()),
            kind=LockKind(data["kind"]),
            effects=tuple(LockEffect(e) for e in data.get("effects") or ("modify", "delete")),
            fields=tuple(str(x) for x in data.get("fields") or ()),
            span=Span.from_dict(span_data) if span_data else None,
            origin_revision_id=str(data.get("origin_revision_id", "")),
        )


# --------------------------------------------------------------------------- #
# Commandes de revision et patchs
# --------------------------------------------------------------------------- #

COMMAND_TYPES = (
    "add_intent",
    "update_intent",
    "remove_intent",
    "add_lock",
    "remove_lock",
    "add_constraint",
    "remove_constraint",
    "apply_patch",
    "adopt_proposal",
    "set_meta",
)


@dataclass(frozen=True, slots=True)
class RevisionCommand:
    """Commande typee de revision. `op` designe l'action, `data` les arguments."""

    op: str
    data: Mapping[str, Any] = field(default_factory=dict)

    def __post_init__(self) -> None:
        if self.op not in COMMAND_TYPES:
            raise ValueError(f"commande de revision inconnue: {self.op!r}")
        object.__setattr__(self, "data", _freeze_mapping(self.data))

    def to_dict(self) -> dict[str, Any]:
        return {"op": self.op, "data": dict(_thaw_json(_freeze_json(self.data)))}

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> RevisionCommand:
        return cls(op=str(data["op"]), data=dict(data.get("data") or {}))


@dataclass(frozen=True, slots=True)
class PatchOp:
    """Operation d'edition typée : create/update/delete/move d'un objet."""

    action: str
    target_id: str
    fields: Mapping[str, Any] = field(default_factory=dict)
    derived_from: str = ""

    def __post_init__(self) -> None:
        if self.action not in ("create", "update", "delete", "move"):
            raise ValueError(f"action de patch inconnue: {self.action!r}")
        object.__setattr__(self, "fields", _freeze_mapping(self.fields))

    def to_dict(self) -> dict[str, Any]:
        return {
            "action": self.action,
            "target_id": self.target_id,
            "fields": dict(_thaw_json(_freeze_json(self.fields))),
            "derived_from": self.derived_from,
        }

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> PatchOp:
        return cls(
            action=str(data["action"]),
            target_id=str(data["target_id"]),
            fields=dict(data.get("fields") or {}),
            derived_from=str(data.get("derived_from", "")),
        )


@dataclass(frozen=True, slots=True)
class Patch:
    patch_id: str
    base_revision_id: str
    ops: tuple[PatchOp, ...] = ()
    preconditions: tuple[str, ...] = ()
    expected_effects: tuple[str, ...] = ()

    def __post_init__(self) -> None:
        object.__setattr__(self, "ops", tuple(self.ops))
        object.__setattr__(self, "preconditions", tuple(self.preconditions))
        object.__setattr__(self, "expected_effects", tuple(self.expected_effects))
        if len(self.ops) > MAX_PATCH_OPS:
            raise ValueError(f"patch trop grand: {len(self.ops)} operations")

    def to_dict(self) -> dict[str, Any]:
        return {
            "patch_id": self.patch_id,
            "base_revision_id": self.base_revision_id,
            "ops": [op.to_dict() for op in self.ops],
            "preconditions": list(self.preconditions),
            "expected_effects": list(self.expected_effects),
        }

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> Patch:
        return cls(
            patch_id=str(data["patch_id"]),
            base_revision_id=str(data.get("base_revision_id", "")),
            ops=tuple(PatchOp.from_dict(op) for op in data.get("ops") or ()),
            preconditions=tuple(str(x) for x in data.get("preconditions") or ()),
            expected_effects=tuple(str(x) for x in data.get("expected_effects") or ()),
        )


# --------------------------------------------------------------------------- #
# Observations, evaluations, propositions
# --------------------------------------------------------------------------- #


@dataclass(frozen=True, slots=True)
class Observation:
    observation_id: str
    span: Span | None = None
    summary: str = ""
    data: Mapping[str, Any] = field(default_factory=dict)
    algorithm: str = ""
    algorithm_version: str = ""
    quality: str = ""
    limitations: tuple[str, ...] = ()
    input_revision_id: str = ""

    def __post_init__(self) -> None:
        object.__setattr__(self, "data", _freeze_mapping(self.data))
        object.__setattr__(self, "limitations", tuple(self.limitations))

    def to_dict(self) -> dict[str, Any]:
        return {
            "observation_id": self.observation_id,
            "span": self.span.to_dict() if self.span else None,
            "summary": self.summary,
            "data": _thaw_json(self.data),
            "algorithm": self.algorithm,
            "algorithm_version": self.algorithm_version,
            "quality": self.quality,
            "limitations": list(self.limitations),
            "input_revision_id": self.input_revision_id,
        }

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> Observation:
        span_data = data.get("span")
        return cls(
            observation_id=str(data["observation_id"]),
            span=Span.from_dict(span_data) if span_data else None,
            summary=str(data.get("summary", "")),
            data=dict(data.get("data") or {}),
            algorithm=str(data.get("algorithm", "")),
            algorithm_version=str(data.get("algorithm_version", "")),
            quality=str(data.get("quality", "")),
            limitations=tuple(str(x) for x in data.get("limitations") or ()),
            input_revision_id=str(data.get("input_revision_id", "")),
        )


@dataclass(frozen=True, slots=True)
class Evaluation:
    evaluation_id: str
    status: EvaluationStatus
    level: str = ""
    span: Span | None = None
    summary: str = ""
    measures: Mapping[str, Any] = field(default_factory=dict)
    subject_id: str = ""
    constraint_id: str = ""

    def __post_init__(self) -> None:
        object.__setattr__(self, "measures", _freeze_mapping(self.measures))

    def to_dict(self) -> dict[str, Any]:
        return {
            "evaluation_id": self.evaluation_id,
            "status": self.status.value,
            "level": self.level,
            "span": self.span.to_dict() if self.span else None,
            "summary": self.summary,
            "measures": _thaw_json(self.measures),
            "subject_id": self.subject_id,
            "constraint_id": self.constraint_id,
        }

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> Evaluation:
        span_data = data.get("span")
        return cls(
            evaluation_id=str(data["evaluation_id"]),
            status=EvaluationStatus(data["status"]),
            level=str(data.get("level", "")),
            span=Span.from_dict(span_data) if span_data else None,
            summary=str(data.get("summary", "")),
            measures=dict(data.get("measures") or {}),
            subject_id=str(data.get("subject_id", "")),
            constraint_id=str(data.get("constraint_id", "")),
        )


@dataclass(frozen=True, slots=True)
class Proposal:
    proposal_id: str
    run_id: str
    base_revision_id: str
    feasibility: Feasibility = Feasibility.UNKNOWN
    patch: Patch | None = None
    evaluation_ids: tuple[str, ...] = ()
    observation_ids: tuple[str, ...] = ()
    explanation_id: str = ""
    limits: tuple[str, ...] = ()
    parameters: Mapping[str, Any] = field(default_factory=dict)
    # Provenance etendue pour la re-evaluation apres changement d'intention
    # (chantier 2) : operation qui a produit la proposition, revision source
    # du run, et empreinte de l'ensemble des intentions de cette revision.
    # Valeurs vides = provenance non capturee (anciens runs, propositions
    # de domaine sans operation) : decorations explicites, jamais devinees.
    operation_id: str = ""
    source_revision_id: str = ""
    intent_fingerprint: str = ""

    def __post_init__(self) -> None:
        object.__setattr__(self, "parameters", _freeze_mapping(self.parameters))
        object.__setattr__(self, "evaluation_ids", tuple(self.evaluation_ids))
        object.__setattr__(self, "observation_ids", tuple(self.observation_ids))
        object.__setattr__(self, "limits", tuple(self.limits))

    def to_dict(self) -> dict[str, Any]:
        return {
            "proposal_id": self.proposal_id,
            "run_id": self.run_id,
            "base_revision_id": self.base_revision_id,
            "feasibility": self.feasibility.value,
            "patch_ref": self.patch.patch_id if self.patch else "",
            "patch": self.patch.to_dict() if self.patch else None,
            "evaluation_ids": list(self.evaluation_ids),
            "observation_ids": list(self.observation_ids),
            "explanation_id": self.explanation_id,
            "limits": list(self.limits),
            "parameters": _thaw_json(self.parameters),
            "operation_id": self.operation_id,
            "source_revision_id": self.source_revision_id,
            "intent_fingerprint": self.intent_fingerprint,
        }

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> Proposal:
        patch_data = data.get("patch")
        return cls(
            proposal_id=str(data["proposal_id"]),
            run_id=str(data.get("run_id", "")),
            base_revision_id=str(data.get("base_revision_id", "")),
            feasibility=Feasibility(data.get("feasibility", "unknown")),
            patch=Patch.from_dict(patch_data) if patch_data else None,
            evaluation_ids=tuple(str(x) for x in data.get("evaluation_ids") or ()),
            observation_ids=tuple(str(x) for x in data.get("observation_ids") or ()),
            explanation_id=str(data.get("explanation_id", "")),
            limits=tuple(str(x) for x in data.get("limits") or ()),
            parameters=dict(data.get("parameters") or {}),
            operation_id=str(data.get("operation_id", "")),
            source_revision_id=str(data.get("source_revision_id", "")),
            intent_fingerprint=str(data.get("intent_fingerprint", "")),
        )


# --------------------------------------------------------------------------- #
# Travaux et artefacts
# --------------------------------------------------------------------------- #


@dataclass(frozen=True, slots=True)
class Budget:
    max_expansions: int = 5000
    max_results: int = 8
    max_duration_ms: int = 60_000

    def to_dict(self) -> dict[str, Any]:
        return {
            "max_expansions": self.max_expansions,
            "max_results": self.max_results,
            "max_duration_ms": self.max_duration_ms,
        }

    @classmethod
    def from_dict(cls, data: Mapping[str, Any] | None) -> Budget:
        data = data or {}
        return cls(
            max_expansions=int(data.get("max_expansions", 5000)),
            max_results=int(data.get("max_results", 8)),
            max_duration_ms=int(data.get("max_duration_ms", 60_000)),
        )


@dataclass(frozen=True, slots=True)
class Reproducibility:
    seed: int | None = None
    engine_version: str = ""
    knowledge_fingerprint: str = ""
    operation_version: str = ""

    def to_dict(self) -> dict[str, Any]:
        return {
            "seed": self.seed,
            "engine_version": self.engine_version,
            "knowledge_fingerprint": self.knowledge_fingerprint,
            "operation_version": self.operation_version,
        }

    @classmethod
    def from_dict(cls, data: Mapping[str, Any] | None) -> Reproducibility:
        data = data or {}
        seed = data.get("seed")
        return cls(
            seed=int(seed) if seed is not None else None,
            engine_version=str(data.get("engine_version", "")),
            knowledge_fingerprint=str(data.get("knowledge_fingerprint", "")),
            operation_version=str(data.get("operation_version", "")),
        )


@dataclass(frozen=True, slots=True)
class Artifact:
    artifact_id: str
    name: str
    mime: str
    size: int
    sha256: str
    kind: str = "file"
    scope: str = "project"
    created_at: str = ""
    rights: str = "private"
    origin: str = ""
    locator: str = ""

    def to_dict(self) -> dict[str, Any]:
        return {
            "artifact_id": self.artifact_id,
            "name": self.name,
            "mime": self.mime,
            "size": self.size,
            "sha256": self.sha256,
            "kind": self.kind,
            "scope": self.scope,
            "created_at": self.created_at,
            "rights": self.rights,
            "origin": self.origin,
            "locator": self.locator,
        }

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> Artifact:
        return cls(
            artifact_id=str(data["artifact_id"]),
            name=str(data.get("name", "")),
            mime=str(data.get("mime", "application/octet-stream")),
            size=int(data.get("size", 0)),
            sha256=str(data.get("sha256", "")),
            kind=str(data.get("kind", "file")),
            scope=str(data.get("scope", "project")),
            created_at=str(data.get("created_at", "")),
            rights=str(data.get("rights", "private")),
            origin=str(data.get("origin", "")),
            locator=str(data.get("locator", "")),
        )


@dataclass(frozen=True, slots=True)
class RunResult:
    """Contrat de resultat de run (statut run ≠ statut musical ≠ terminaison)."""

    run_id: str
    base_revision_id: str
    status: RunStatus
    termination: Termination
    schema_version: int = SCHEMA_VERSION
    operation_id: str = ""
    proposals: tuple[Proposal, ...] = ()
    observations: tuple[Observation, ...] = ()
    evaluations: tuple[Evaluation, ...] = ()
    conflicts: tuple[dict[str, Any], ...] = ()
    missing_inputs: tuple[str, ...] = ()
    limits: tuple[str, ...] = ()
    errors: tuple[str, ...] = ()
    reproducibility: Reproducibility = field(default_factory=Reproducibility)
    artifact_ids: tuple[str, ...] = ()
    created_at: str = ""
    updated_at: str = ""

    def __post_init__(self) -> None:
        object.__setattr__(
            self, "conflicts", tuple(_freeze_mapping(c) for c in self.conflicts)
        )

    def to_dict(self) -> dict[str, Any]:
        return {
            "schema_version": self.schema_version,
            "run_id": self.run_id,
            "operation_id": self.operation_id,
            "base_revision_id": self.base_revision_id,
            "status": self.status.value,
            "termination": self.termination.value,
            "proposals": [p.to_dict() for p in self.proposals],
            "observations": [o.to_dict() for o in self.observations],
            "evaluations": [e.to_dict() for e in self.evaluations],
            "conflicts": [_thaw_json(c) for c in self.conflicts],
            "missing_inputs": list(self.missing_inputs),
            "limits": list(self.limits),
            "errors": list(self.errors),
            "reproducibility": self.reproducibility.to_dict(),
            "artifact_ids": list(self.artifact_ids),
            "created_at": self.created_at,
            "updated_at": self.updated_at,
        }

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> RunResult:
        return cls(
            run_id=str(data["run_id"]),
            base_revision_id=str(data.get("base_revision_id", "")),
            status=RunStatus(data.get("status", "failed")),
            termination=Termination(data.get("termination", "error")),
            schema_version=int(data.get("schema_version", SCHEMA_VERSION)),
            operation_id=str(data.get("operation_id", "")),
            proposals=tuple(Proposal.from_dict(p) for p in data.get("proposals") or ()),
            observations=tuple(Observation.from_dict(o) for o in data.get("observations") or ()),
            evaluations=tuple(Evaluation.from_dict(e) for e in data.get("evaluations") or ()),
            conflicts=tuple(dict(c) for c in data.get("conflicts") or ()),
            missing_inputs=tuple(str(x) for x in data.get("missing_inputs") or ()),
            limits=tuple(str(x) for x in data.get("limits") or ()),
            errors=tuple(str(x) for x in data.get("errors") or ()),
            reproducibility=Reproducibility.from_dict(data.get("reproducibility")),
            artifact_ids=tuple(str(x) for x in data.get("artifact_ids") or ()),
            created_at=str(data.get("created_at", "")),
            updated_at=str(data.get("updated_at", "")),
        )


@dataclass(frozen=True, slots=True)
class RunRecord:
    run_id: str
    project_id: str
    revision_id: str
    operation_id: str
    status: RunStatus
    termination: Termination = Termination.ERROR
    mode: str = "propose"
    domain: str = ""
    request: Mapping[str, Any] = field(default_factory=dict)
    result: RunResult | None = None
    progress: Mapping[str, Any] = field(default_factory=dict)
    created_at: str = ""
    updated_at: str = ""
    cancel_requested: bool = False
    idempotency_key: str = ""

    def __post_init__(self) -> None:
        object.__setattr__(self, "request", _freeze_mapping(self.request))
        object.__setattr__(self, "progress", _freeze_mapping(self.progress))

    def to_dict(self) -> dict[str, Any]:
        return {
            "run_id": self.run_id,
            "project_id": self.project_id,
            "revision_id": self.revision_id,
            "operation_id": self.operation_id,
            "status": self.status.value,
            "termination": self.termination.value,
            "mode": self.mode,
            "domain": self.domain,
            "request": _thaw_json(self.request),
            "result": self.result.to_dict() if self.result else None,
            "progress": _thaw_json(self.progress),
            "created_at": self.created_at,
            "updated_at": self.updated_at,
            "cancel_requested": self.cancel_requested,
            "idempotency_key": self.idempotency_key,
        }

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> RunRecord:
        result_data = data.get("result")
        return cls(
            run_id=str(data["run_id"]),
            project_id=str(data.get("project_id", "")),
            revision_id=str(data.get("revision_id", "")),
            operation_id=str(data.get("operation_id", "")),
            status=RunStatus(data.get("status", "failed")),
            termination=Termination(data.get("termination", "error")),
            mode=str(data.get("mode", "propose")),
            domain=str(data.get("domain", "")),
            request=dict(data.get("request") or {}),
            result=RunResult.from_dict(result_data) if result_data else None,
            progress=dict(data.get("progress") or {}),
            created_at=str(data.get("created_at", "")),
            updated_at=str(data.get("updated_at", "")),
            cancel_requested=bool(data.get("cancel_requested", False)),
            idempotency_key=str(data.get("idempotency_key", "")),
        )


# --------------------------------------------------------------------------- #
# Projet et revision
# --------------------------------------------------------------------------- #


@dataclass(frozen=True, slots=True)
class Revision:
    revision_id: str
    project_id: str
    parent_id: str = ""
    created_at: str = ""
    author: str = ""
    message: str = ""
    document: MusicalDocument | None = None
    intents: tuple[Intent, ...] = ()
    constraints: tuple[Constraint, ...] = ()
    locks: tuple[Lock, ...] = ()
    patch: Patch | None = None
    meta: Mapping[str, Any] = field(default_factory=dict)

    def __post_init__(self) -> None:
        object.__setattr__(self, "meta", _freeze_mapping(self.meta))
        object.__setattr__(self, "intents", tuple(self.intents))
        object.__setattr__(self, "constraints", tuple(self.constraints))
        object.__setattr__(self, "locks", tuple(self.locks))

    def intent(self, intent_id: str) -> Intent | None:
        for item in self.intents:
            if item.intent_id == intent_id:
                return item
        return None

    def lock(self, lock_id: str) -> Lock | None:
        for item in self.locks:
            if item.lock_id == lock_id:
                return item
        return None

    def to_dict(self) -> dict[str, Any]:
        return {
            "revision_id": self.revision_id,
            "project_id": self.project_id,
            "parent_id": self.parent_id,
            "created_at": self.created_at,
            "author": self.author,
            "message": self.message,
            "document": self.document.to_dict() if self.document else None,
            "intents": [i.to_dict() for i in self.intents],
            "constraints": [c.to_dict() for c in self.constraints],
            "locks": [lk.to_dict() for lk in self.locks],
            "patch": self.patch.to_dict() if self.patch else None,
            "meta": _thaw_json(self.meta),
        }

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> Revision:
        doc_data = data.get("document")
        patch_data = data.get("patch")
        return cls(
            revision_id=str(data["revision_id"]),
            project_id=str(data.get("project_id", "")),
            parent_id=str(data.get("parent_id", "")),
            created_at=str(data.get("created_at", "")),
            author=str(data.get("author", "")),
            message=str(data.get("message", "")),
            document=MusicalDocument.from_dict(doc_data) if doc_data else None,
            intents=tuple(Intent.from_dict(i) for i in data.get("intents") or ()),
            constraints=tuple(Constraint.from_dict(c) for c in data.get("constraints") or ()),
            locks=tuple(Lock.from_dict(lk) for lk in data.get("locks") or ()),
            patch=Patch.from_dict(patch_data) if patch_data else None,
            meta=dict(data.get("meta") or {}),
        )


@dataclass(frozen=True, slots=True)
class Project:
    project_id: str
    head_revision_id: str
    created_at: str = ""
    name: str = ""
    engine_version: str = ""
    knowledge_fingerprint: str = ""
    meta: Mapping[str, Any] = field(default_factory=dict)

    def __post_init__(self) -> None:
        object.__setattr__(self, "meta", _freeze_mapping(self.meta))

    def to_dict(self) -> dict[str, Any]:
        return {
            "project_id": self.project_id,
            "head_revision_id": self.head_revision_id,
            "created_at": self.created_at,
            "name": self.name,
            "engine_version": self.engine_version,
            "knowledge_fingerprint": self.knowledge_fingerprint,
            "meta": _thaw_json(self.meta),
        }

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> Project:
        return cls(
            project_id=str(data["project_id"]),
            head_revision_id=str(data["head_revision_id"]),
            created_at=str(data.get("created_at", "")),
            name=str(data.get("name", "")),
            engine_version=str(data.get("engine_version", "")),
            knowledge_fingerprint=str(data.get("knowledge_fingerprint", "")),
            meta=dict(data.get("meta") or {}),
        )


# --------------------------------------------------------------------------- #
# Utilitaires de validation de contrat
# --------------------------------------------------------------------------- #


def parse_commands(raw: Iterable[Mapping[str, Any]] | Sequence[Mapping[str, Any]]) -> tuple[RevisionCommand, ...]:
    commands = tuple(RevisionCommand.from_dict(item) for item in raw)
    if len(commands) > MAX_PATCH_OPS:
        raise ValueError(f"trop de commandes de revision: {len(commands)}")
    return commands


def empreinte_intentions(intents: Iterable[Intent]) -> str:
    """Empreinte canonique de l'ensemble des intentions d'une revision.

    Retriees tries par `intent_id`, JSON trie, SHA-256 hex. Sert a relier
    une proposition a l'etat d'intention sous lequel son run a ete execute
    (revision source) : si une intention change ensuite, l'empreinte de la
    tete courante diverge et la proposition est explicitement obsolete
    plutot qu'adoptee silencieusement. Deux etats d'intentions identiques
    donnent la meme empreinte quelle que soit la revision (par ex. apres
    re-derivation ou retour a l'etat source) ; des intentions differentes
    donnent des empreintes differentes.
    """
    items = [
        Intent.to_dict(item) if isinstance(item, Intent) else dict(item)
        for item in intents or ()
    ]
    items.sort(key=lambda d: str(d.get("intent_id", "")))
    canonical = json.dumps(items, sort_keys=True, separators=(",", ":"), default=str)
    import hashlib as _hashlib

    return _hashlib.sha256(canonical.encode("utf-8")).hexdigest()


def diff_intentions(
    avant: Iterable[Intent], apres: Iterable[Intent]
) -> dict[str, Any]:
    """Differences entre deux etats d'intentions, par identifiant.

    Retourne ``{"changed": [...], "added": [...], "removed": [...]}``
    (identifiants tries) : une intention presente des deux cotes avec un
    contenu different est ``changed`` ; absente d'un cote elle est
    ``added``/``removed``. Utilise pour invalider *seulement* le resultat
    dependant d'une intention modifiee.
    """

    def _par_id(items: Iterable[Intent]) -> dict[str, dict[str, Any]]:
        out: dict[str, dict[str, Any]] = {}
        for item in items or ():
            data = item.to_dict() if isinstance(item, Intent) else dict(item)
            out[str(data.get("intent_id", ""))] = data
        return out

    def _canonnel(data: Mapping[str, Any]) -> str:
        return json.dumps(data, sort_keys=True, separators=(",", ":"), default=str)

    gauche, droite = _par_id(avant), _par_id(apres)
    changed = sorted(
        iid for iid in gauche.keys() & droite.keys() if _canonnel(gauche[iid]) != _canonnel(droite[iid])
    )
    return {
        "changed": changed,
        "added": sorted(droite.keys() - gauche.keys()),
        "removed": sorted(gauche.keys() - droite.keys()),
    }


def apply_patch_to_payload(
    payload: Mapping[str, Any], patch: Patch
) -> tuple[Mapping[str, Any], list[dict[str, Any]]]:
    """Applique un patch au payload document (dict) et retourne les violations.

    Renvoie (nouveau_payload, violations). Les violations decrivent des
    cibles verrouillees ou absentes ; aucune mutation n'est effectuee en cas
    de violation (atomicite).

    Isolation : le payload d'entree est copie en profondeur avant toute
    edition, et les champs de chaque operation sont degeles en copies
    fraiches. Ni le payload source (y compris ses structures imbriquees
    non touchees par le patch, horloges, metadonnees...), ni retour de
    violation (une copie, jamais le payload source lui-meme) ne partagent
    de reference mutable avec le resultat : muter le resultat ne peut pas
    modifier la revision source.
    """
    source = _copy_json(payload)
    if not isinstance(source, dict):
        raise ValueError("payload de document invalide: mapping attendu")
    raw_events = source.get("events") or ()
    if isinstance(raw_events, (list, tuple)):
        event_list: list[Any] = list(raw_events)
    else:
        event_list = []

    violations: list[dict[str, Any]] = []

    staged: list[Any] = list(event_list)
    staged_index = {str(e.get("id")): i for i, e in enumerate(staged) if isinstance(e, Mapping) and e.get("id")}

    for op in patch.ops:
        fields = _thaw_json(op.fields)
        if op.action == "create":
            if op.target_id in staged_index:
                violations.append({"action": op.action, "target_id": op.target_id, "reason": "already_exists"})
                continue
            created = {"id": op.target_id}
            created.update(fields)
            staged.append(created)
            staged_index[op.target_id] = len(staged) - 1
        elif op.action == "update":
            idx = staged_index.get(op.target_id)
            if idx is None:
                violations.append({"action": op.action, "target_id": op.target_id, "reason": "missing_target"})
                continue
            merged = dict(staged[idx])
            merged.update(fields)
            staged[idx] = merged
        elif op.action == "delete":
            idx = staged_index.get(op.target_id)
            if idx is None:
                violations.append({"action": op.action, "target_id": op.target_id, "reason": "missing_target"})
                continue
            staged[idx] = None
        elif op.action == "move":
            idx = staged_index.get(op.target_id)
            if idx is None:
                violations.append({"action": op.action, "target_id": op.target_id, "reason": "missing_target"})
                continue
            merged = dict(staged[idx])
            merged.update(fields)
            merged["derived_from"] = op.derived_from or str(merged.get("derived_from", ""))
            staged[idx] = merged

    if violations:
        return source, violations

    new_payload = dict(source)
    new_payload["events"] = [e for e in staged if e is not None]
    return new_payload, []


def patch_targets(patch: Patch) -> list[tuple[str, str]]:
    return [(op.action, op.target_id) for op in patch.ops]


__all__ = [
    "Artifact",
    "Authority",
    "Budget",
    "COMMAND_TYPES",
    "Constraint",
    "ConstraintKind",
    "Evaluation",
    "EvaluationStatus",
    "Feasibility",
    "Intent",
    "IntentStatus",
    "Lock",
    "LockEffect",
    "LockKind",
    "MAX_DOCUMENT_BYTES",
    "MAX_PATCH_OPS",
    "MusicalDocument",
    "Observation",
    "Patch",
    "PatchOp",
    "Project",
    "Proposal",
    "Rational",
    "Reproducibility",
    "Revision",
    "RevisionCommand",
    "RunRecord",
    "RunResult",
    "RunStatus",
    "SCHEMA_VERSION",
    "Span",
    "Termination",
    "apply_patch_to_payload",
    "diff_intentions",
    "empreinte_intentions",
    "parse_commands",
    "patch_targets",
]
