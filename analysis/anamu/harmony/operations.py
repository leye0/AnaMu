"""Operations d'harmonie publiees au registre d'integration (contrat J1).

Adaptateurs minces des fonctions pures du module (`progression`, `harmonize`,
`voices`) vers le port `anamu.integration.ports` : chaque handler traduit
`OperationContext.params` (serialisables) vers la fonction pure et porte son
`to_dict` dans l'observation du `RunResult`. Aucune regle musicale n'est
ajoutee ici, et l'import de ce module n'enregistre rien : seul un appel
explicite a `register_operations(registry)` remplit un registre.

Parametres communs :
- `key` (requis) : chaine lue par `Key.parse` (`"C"`, `"Am"`, `"C majeur"`),
  mapping `{"tonic": <chaine ou pc entier>, "mode": "major"|"minor"}`, ou
  objet `Key`. `mode` en parametre autonome surcharge le mode de la cle.
- `chords` (alias `items`, `romans`) : liste de chiffrages (`["ii", "V", "I"]`).
- `melody` : liste de numeros MIDI de la voix superieure verrouillee.
- `first` / `second` (alias `roman_a` / `roman_b`) : chiffrages de `realize_pair`.

Un parametre manquant ou invalide rend un `RunResult` bloque
(`missing_inputs` / `errors`), jamais une exception hors contrat.
"""

from __future__ import annotations

from collections.abc import Mapping
from typing import Any

from anamu.application.ids import new_id
from anamu.application.model import (
    Observation,
    RunResult,
    RunStatus,
    Termination,
)
from anamu.harmony.chords import parse_roman
from anamu.harmony.harmonize import cadence_proposals as _cadence_proposals
from anamu.harmony.harmonize import harmonize_soprano as _harmonize_soprano
from anamu.harmony.pitch import Key
from anamu.harmony.progression import analyze as _analyze
from anamu.harmony.progression import cadence_at as _cadence_at
from anamu.harmony.progression import prepare_v as _prepare_v
from anamu.harmony.voices import realize_pair as _realize_pair
from anamu.integration.ports import (
    OperationContext,
    OperationRegistry,
    OperationSpec,
)

HARMONY_OPERATIONS_VERSION = "1.0.0"

_DOMAIN = ("harmony",)
_OWNER = "C03"

_BASE_LIMITATIONS = (
    "parametres de chiffrages en chaines serialisables, tonalite via params.key",
    "aucune lecture audio, partition ou MIDI document : entrees declarees par params uniquement",
)


def _blocked(
    context: OperationContext,
    operation_id: str,
    *,
    missing: tuple[str, ...] = (),
    errors: tuple[str, ...] = (),
    limitations: tuple[str, ...] = _BASE_LIMITATIONS,
) -> RunResult:
    return RunResult(
        run_id=new_id("run"),
        base_revision_id=context.revision.revision_id,
        status=RunStatus.BLOCKED,
        termination=Termination.MISSING_EVIDENCE,
        operation_id=operation_id,
        missing_inputs=missing,
        errors=errors,
        limits=limitations,
    )


def _result(
    context: OperationContext,
    operation_id: str,
    data: Mapping[str, Any],
    *,
    summary: str,
    limitations: tuple[str, ...],
    algorithm: str,
) -> RunResult:
    if data.get("count") == 0 and ("harmonizations" in data or "voice_leadings" in data):
        status, termination = RunStatus.PARTIAL, Termination.PROVEN_INFEASIBLE
    else:
        status, termination = RunStatus.COMPLETED, Termination.OBJECTIVE_SATISFIED
    observation = Observation(
        observation_id=new_id("observation"),
        summary=summary,
        data=dict(data),
        algorithm=algorithm,
        algorithm_version=HARMONY_OPERATIONS_VERSION,
        limitations=limitations,
        input_revision_id=context.revision.revision_id,
    )
    return RunResult(
        run_id=new_id("run"),
        base_revision_id=context.revision.revision_id,
        status=status,
        termination=termination,
        operation_id=operation_id,
        observations=(observation,),
        limits=limitations,
    )


def _mode(value: Any) -> str:
    return Key.parse("C", mode=str(value)).mode


def _parse_key(value: Any, mode_override: Any = None) -> Key:
    if isinstance(value, Key):
        if mode_override is None:
            return value
        return Key(tonic=value.tonic, mode=_mode(mode_override), tonic_letter=value.tonic_letter)  # type: ignore[arg-type]
    mode = mode_override
    if isinstance(value, Mapping):
        mode = value.get("mode") or mode
        tonic = value.get("tonic", value.get("tonic_pc", value.get("pc")))
        if tonic is None or isinstance(tonic, bool):
            raise ValueError("params.key : tonic manquant")
        resolved_mode = _mode(mode) if mode is not None else "major"
        if isinstance(tonic, int):
            return Key(tonic=tonic, mode=resolved_mode)  # type: ignore[arg-type]
        return Key.parse(str(tonic), mode=resolved_mode)  # type: ignore[arg-type]
    if isinstance(value, str):
        key = Key.parse(value)
        if mode is not None:
            return Key(tonic=key.tonic, mode=_mode(mode), tonic_letter=key.tonic_letter)  # type: ignore[arg-type]
        return key
    raise ValueError(f"params.key illisible: {value!r}")


def _first_present(params: Mapping[str, Any], names: tuple[str, ...]) -> Any:
    for name in names:
        if params.get(name) is not None:
            return params[name]
    return None


def _str_list(params: Mapping[str, Any], *names: str) -> tuple[str, ...]:
    value = _first_present(params, names)
    if isinstance(value, str):
        return (value,)
    if isinstance(value, (list, tuple)) and all(isinstance(item, str) for item in value):
        return tuple(value)
    raise ValueError(f"params.{names[0]} : liste de chiffrages attendue")


def _int_list(params: Mapping[str, Any], *names: str) -> tuple[int, ...]:
    value = _first_present(params, names)
    if isinstance(value, int) and not isinstance(value, bool):
        return (value,)
    if isinstance(value, (list, tuple)) and all(
        isinstance(item, int) and not isinstance(item, bool) for item in value
    ):
        return tuple(int(item) for item in value)
    raise ValueError(f"params.{names[0]} : liste d'entiers attendue")


def _int_param(params: Mapping[str, Any], name: str, default: int) -> int:
    value = params.get(name)
    if value is None:
        return default
    if isinstance(value, bool) or not isinstance(value, int):
        raise ValueError(f"params.{name} : entier attendu")
    return value


def _bool_param(params: Mapping[str, Any], name: str, default: bool) -> bool:
    value = params.get(name)
    if value is None:
        return default
    if not isinstance(value, bool):
        raise ValueError(f"params.{name} : booleen attendu")
    return value


def _limit(params: Mapping[str, Any], default: int) -> int:
    limit = _int_param(params, "limit", default)
    if limit < 1:
        raise ValueError("params.limit : entier >= 1 attendu")
    return limit


def _invalid(context: OperationContext, operation_id: str, exc: Exception, limitations: tuple[str, ...]) -> RunResult:
    return _blocked(
        context,
        operation_id,
        errors=(f"{operation_id}: {exc}",),
        limitations=limitations,
    )


_LIMITATIONS_ANALYZE = _BASE_LIMITATIONS + (
    "analyse fonctionnelle common-practice d'une suite de chiffrages ; aucune conduite de voix",
)
_LIMITATIONS_PREPARE_V = _BASE_LIMITATIONS + (
    "options de pre-dominante proposees, jamais adoptees ; la realisation reste a construire",
)
_LIMITATIONS_CADENCE_AT = _BASE_LIMITATIONS + (
    "cadence None quand le couple precedent/cible a l'index ne forme aucune cadence reconnue",
)
_LIMITATIONS_HARMONIZE = _BASE_LIMITATIONS + (
    "enumeration bornee par params.limit et par les registres SATB du module voices",
    "chaque harmonisation est un candidat examine, sans adoption automatique",
)
_LIMITATIONS_REALIZE_PAIR = _BASE_LIMITATIONS + (
    "enumeration bornee par params.limit ; strict=True ne garde que les paires sans violation dure",
)


def analyze_operation(context: OperationContext) -> RunResult:
    """`harmony.analyze` : params `key`, `chords` -> observation `analysis` (to_dict pur)."""
    operation_id = "harmony.analyze"
    params = dict(context.params or {})
    missing = tuple(
        name
        for name, present in (
            ("params.key", params.get("key") is not None),
            ("params.chords", _first_present(params, ("chords", "items", "romans")) is not None),
        )
        if not present
    )
    if missing:
        return _blocked(context, operation_id, missing=missing, limitations=_LIMITATIONS_ANALYZE)
    try:
        key = _parse_key(params.get("key"), params.get("mode"))
        analysis = _analyze(key, _str_list(params, "chords", "items", "romans"))
    except (TypeError, ValueError) as exc:
        return _invalid(context, operation_id, exc, _LIMITATIONS_ANALYZE)
    return _result(
        context,
        operation_id,
        {"analysis": analysis.to_dict()},
        summary=f"analyze: {'-'.join(analysis.to_dict()['chords'])}",
        limitations=_LIMITATIONS_ANALYZE,
        algorithm="anamu.harmony.progression.analyze",
    )


def prepare_v_operation(context: OperationContext) -> RunResult:
    """`harmony.prepare_v` : params `key`, `target`, `neapolitan`, `aug6`, `seventh`, `only` -> `options`."""
    operation_id = "harmony.prepare_v"
    params = dict(context.params or {})
    if params.get("key") is None:
        return _blocked(context, operation_id, missing=("params.key",), limitations=_LIMITATIONS_PREPARE_V)
    try:
        key = _parse_key(params.get("key"), params.get("mode"))
        target = params.get("target")
        if target is not None and not isinstance(target, str):
            raise ValueError("params.target : chaine attendue")
        only_raw = params.get("only")
        only = None if only_raw is None else _str_list(params, "only")
        options = _prepare_v(
            key,
            target=str(target) if target is not None else "V",
            neapolitan=_bool_param(params, "neapolitan", True),
            aug6=_bool_param(params, "aug6", False),
            seventh=_bool_param(params, "seventh", False),
            only=only,
        )
    except (TypeError, ValueError) as exc:
        return _invalid(context, operation_id, exc, _LIMITATIONS_PREPARE_V)
    return _result(
        context,
        operation_id,
        {"key": key.to_dict(), "options": [option.to_dict() for option in options]},
        summary=f"prepare_v: {len(options)} option(s) vers {options[0].target if options else params.get('target') or 'V'}",
        limitations=_LIMITATIONS_PREPARE_V,
        algorithm="anamu.harmony.progression.prepare_v",
    )


def cadence_at_operation(context: OperationContext) -> RunResult:
    """`harmony.cadence_at` : params `key`, `chords`, `index` -> observation `cadence` (to_dict pur ou None)."""
    operation_id = "harmony.cadence_at"
    params = dict(context.params or {})
    missing = tuple(
        name
        for name, present in (
            ("params.key", params.get("key") is not None),
            ("params.chords", _first_present(params, ("chords", "items", "romans")) is not None),
            ("params.index", params.get("index") is not None),
        )
        if not present
    )
    if missing:
        return _blocked(context, operation_id, missing=missing, limitations=_LIMITATIONS_CADENCE_AT)
    try:
        key = _parse_key(params.get("key"), params.get("mode"))
        index = _int_param(params, "index", 0)
        romans = tuple(
            parse_roman(text, key) for text in _str_list(params, "chords", "items", "romans")
        )
        cadence = _cadence_at(romans, index)
    except (TypeError, ValueError) as exc:
        return _invalid(context, operation_id, exc, _LIMITATIONS_CADENCE_AT)
    return _result(
        context,
        operation_id,
        {"cadence": cadence.to_dict() if cadence is not None else None},
        summary=f"cadence_at[{index}]: {cadence.kind.value if cadence else 'aucune'}",
        limitations=_LIMITATIONS_CADENCE_AT,
        algorithm="anamu.harmony.progression.cadence_at",
    )


def harmonize_soprano_operation(context: OperationContext) -> RunResult:
    """`harmony.harmonize_soprano` : params `key`, `melody`, `chords`, `limit`, `origin` -> `harmonizations`."""
    operation_id = "harmony.harmonize_soprano"
    params = dict(context.params or {})
    missing = tuple(
        name
        for name, present in (
            ("params.key", params.get("key") is not None),
            ("params.melody", _first_present(params, ("melody", "soprano")) is not None),
            ("params.chords", _first_present(params, ("chords", "items", "romans")) is not None),
        )
        if not present
    )
    if missing:
        return _blocked(context, operation_id, missing=missing, limitations=_LIMITATIONS_HARMONIZE)
    try:
        key = _parse_key(params.get("key"), params.get("mode"))
        origin = params.get("origin") or ""
        if not isinstance(origin, str):
            raise ValueError("params.origin : chaine attendue")
        harmonizations = _harmonize_soprano(
            key,
            _int_list(params, "melody", "soprano"),
            _str_list(params, "chords", "items", "romans"),
            limit=_limit(params, 16),
            origin=origin,
        )
    except (TypeError, ValueError) as exc:
        return _invalid(context, operation_id, exc, _LIMITATIONS_HARMONIZE)
    return _result(
        context,
        operation_id,
        {
            "harmonizations": [item.to_dict() for item in harmonizations],
            "count": len(harmonizations),
        },
        summary=f"harmonize_soprano: {len(harmonizations)} candidat(s)",
        limitations=_LIMITATIONS_HARMONIZE,
        algorithm="anamu.harmony.harmonize.harmonize_soprano",
    )


def cadence_proposals_operation(context: OperationContext) -> RunResult:
    """`harmony.cadence_proposals` : params `key`, `melody` (3 hauteurs), `limit` -> `harmonizations`."""
    operation_id = "harmony.cadence_proposals"
    params = dict(context.params or {})
    missing = tuple(
        name
        for name, present in (
            ("params.key", params.get("key") is not None),
            ("params.melody", _first_present(params, ("melody", "soprano")) is not None),
        )
        if not present
    )
    if missing:
        return _blocked(context, operation_id, missing=missing, limitations=_LIMITATIONS_HARMONIZE)
    try:
        key = _parse_key(params.get("key"), params.get("mode"))
        harmonizations = _cadence_proposals(
            key,
            _int_list(params, "melody", "soprano"),
            limit=_limit(params, 16),
        )
    except (TypeError, ValueError) as exc:
        return _invalid(context, operation_id, exc, _LIMITATIONS_HARMONIZE)
    return _result(
        context,
        operation_id,
        {
            "harmonizations": [item.to_dict() for item in harmonizations],
            "count": len(harmonizations),
        },
        summary=f"cadence_proposals: {len(harmonizations)} candidat(s)",
        limitations=_LIMITATIONS_HARMONIZE,
        algorithm="anamu.harmony.harmonize.cadence_proposals",
    )


def realize_pair_operation(context: OperationContext) -> RunResult:
    """`harmony.realize_pair` : params `key`, `first`, `second`, `limit`, `strict` -> `voice_leadings`."""
    operation_id = "harmony.realize_pair"
    params = dict(context.params or {})
    missing = tuple(
        name
        for name, present in (
            ("params.key", params.get("key") is not None),
            ("params.first", _first_present(params, ("first", "roman_a")) is not None),
            ("params.second", _first_present(params, ("second", "roman_b")) is not None),
        )
        if not present
    )
    if missing:
        return _blocked(context, operation_id, missing=missing, limitations=_LIMITATIONS_REALIZE_PAIR)
    try:
        key = _parse_key(params.get("key"), params.get("mode"))
        first = _first_present(params, ("first", "roman_a"))
        second = _first_present(params, ("second", "roman_b"))
        if not isinstance(first, str) or not isinstance(second, str):
            raise ValueError("params.first/params.second : chiffrages en chaines attendus")
        pairs = _realize_pair(
            key,
            parse_roman(first, key),
            parse_roman(second, key),
            limit=_limit(params, 32),
            strict=_bool_param(params, "strict", True),
        )
    except (TypeError, ValueError) as exc:
        return _invalid(context, operation_id, exc, _LIMITATIONS_REALIZE_PAIR)
    return _result(
        context,
        operation_id,
        {"voice_leadings": [pair.to_dict() for pair in pairs], "count": len(pairs)},
        summary=f"realize_pair {first}->{second}: {len(pairs)} paire(s)",
        limitations=_LIMITATIONS_REALIZE_PAIR,
        algorithm="anamu.harmony.voices.realize_pair",
    )


ANALYZE_SPEC = OperationSpec(
    operation_id="harmony.analyze",
    version=HARMONY_OPERATIONS_VERSION,
    objective="Analyser fonctionnellement une suite de chiffrages : preparations de V (ii/IV, napolitaine), cadences et lectures de sequence",
    handler=analyze_operation,
    domains=_DOMAIN,
    capabilities=("interpret",),
    family="interpret",
    owner=_OWNER,
    limitations=_LIMITATIONS_ANALYZE,
)

PREPARE_V_SPEC = OperationSpec(
    operation_id="harmony.prepare_v",
    version=HARMONY_OPERATIONS_VERSION,
    objective="Proposer les pre-dominantes (ii, IV, napolitaine, sixtes augmentees) preparant une dominante cible",
    handler=prepare_v_operation,
    domains=_DOMAIN,
    capabilities=("build",),
    family="build",
    owner=_OWNER,
    limitations=_LIMITATIONS_PREPARE_V,
)

CADENCE_AT_SPEC = OperationSpec(
    operation_id="harmony.cadence_at",
    version=HARMONY_OPERATIONS_VERSION,
    objective="Identifier la cadence formee en un index donne d'une suite de chiffrages, ou constater son absence",
    handler=cadence_at_operation,
    domains=_DOMAIN,
    capabilities=("interpret",),
    family="interpret",
    owner=_OWNER,
    limitations=_LIMITATIONS_CADENCE_AT,
)

HARMONIZE_SOPRANO_SPEC = OperationSpec(
    operation_id="harmony.harmonize_soprano",
    version=HARMONY_OPERATIONS_VERSION,
    objective="Harmoniser une voix superieure verrouillee sur une suite de chiffrages avec realisations SATB controlees",
    handler=harmonize_soprano_operation,
    domains=_DOMAIN,
    capabilities=("build",),
    family="build",
    owner=_OWNER,
    limitations=_LIMITATIONS_HARMONIZE,
)

CADENCE_PROPOSALS_SPEC = OperationSpec(
    operation_id="harmony.cadence_proposals",
    version=HARMONY_OPERATIONS_VERSION,
    objective="Proposer les cadences (pre-dominante -> V -> tonique) realisees sous une melodie de trois hauteurs",
    handler=cadence_proposals_operation,
    domains=_DOMAIN,
    capabilities=("build",),
    family="build",
    owner=_OWNER,
    limitations=_LIMITATIONS_HARMONIZE,
)

REALIZE_PAIR_SPEC = OperationSpec(
    operation_id="harmony.realize_pair",
    version=HARMONY_OPERATIONS_VERSION,
    objective="Realiser a quatre voix une paire de chiffrages avec controle de conduite entre les deux accords",
    handler=realize_pair_operation,
    domains=_DOMAIN,
    capabilities=("build", "evaluate"),
    family="build",
    owner=_OWNER,
    limitations=_LIMITATIONS_REALIZE_PAIR,
)

HARMONY_OPERATION_SPECS: tuple[OperationSpec, ...] = (
    ANALYZE_SPEC,
    PREPARE_V_SPEC,
    CADENCE_AT_SPEC,
    HARMONIZE_SOPRANO_SPEC,
    CADENCE_PROPOSALS_SPEC,
    REALIZE_PAIR_SPEC,
)


def register_operations(registry: OperationRegistry) -> OperationRegistry:
    """Enregistre les six operations `harmony.*` dans `registry` et le retourne.

    Appel explicite uniquement : l'import du module ne remplit aucun registre.
    Un second appel leve `ValidationFailed` (contrat du registre, sans
    `replace`) plutot que d'ecraser silencieusement les specs presentes.
    """
    for spec in HARMONY_OPERATION_SPECS:
        registry.register(spec)
    return registry


__all__ = [
    "ANALYZE_SPEC",
    "CADENCE_AT_SPEC",
    "CADENCE_PROPOSALS_SPEC",
    "HARMONY_OPERATION_SPECS",
    "HARMONY_OPERATIONS_VERSION",
    "HARMONIZE_SOPRANO_SPEC",
    "PREPARE_V_SPEC",
    "REALIZE_PAIR_SPEC",
    "analyze_operation",
    "cadence_at_operation",
    "cadence_proposals_operation",
    "harmonize_soprano_operation",
    "prepare_v_operation",
    "realize_pair_operation",
    "register_operations",
]
