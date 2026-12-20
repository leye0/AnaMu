"""Proposition d'harmonisation d'une voix verrouillée dans un MusicalDocument.

Le chantier : utiliser `anamu.harmony.harmonize.harmonize_soprano` (qui
verrouille la voix supérieure par hauteur MIDI) et les contrôles de voix
`anamu.harmony.voices.check_voice_leading`, sans jamais muter le document
base. Chaque proposition est un document isolé (copie profonde) : les
événements verrouillés y sont recopiés à l'identique (hauteur, dates,
identités, graphie, drapeaux), et seuls des événements alto/tenor/basse
nouveaux, explicites et dérivés sont ajoutés.

Aucune théorie musicale n'est réimplémentée ici :

- les réalisations SATB et les contrôles de conduite viennent de
  `harmonize_soprano` / `voicings_for` / `check_voice_leading` ;
- l'analyse de progression vient de `harmony.progression.analyze` (via
  `Harmonization.analysis`) ;
- les temps rationnels et l'horloge viennent de l'adaptateur canonique
  (`to_exact`, grille du document) et sont recopiés tels quels ;
- l'orthographe produite est dérivée du degré d'accord dans la tonalité
  déclarée (`Key.spelling`) — une hypothèse déclarée, jamais une graphie
  source inventée.

Contrat d'échec : une mélodie incompatible avec un accord, ou une recherche
épuisée sans réalisation, ne produit **aucune** proposition présentée comme
réussite. Le résultat porte alors `status="infeasible"` (cause précise par
étape) ou `status="exhausted"` (voicings existants mais aucun chemin sans
violation dure), avec les conflits observables. Les erreurs structurelles
(identifiant verrouillé absent ou dupliqué, hauteur/date illisibles,
horloges mélangées, ordre contradictoire, longueurs incohérentes, tonalité
illisibles) lèvent `HarmonizationContractError` ; aucune proposition
partielle n'est fabriquée dans ces cas.
"""

from __future__ import annotations

import copy
from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field
from fractions import Fraction
from typing import Any

from anamu.application.errors import ContractError
from anamu.application.model import MusicalDocument, _thaw_json
from anamu.harmony.chords import RomanChord, parse_roman, realize
from anamu.harmony.functions import function_of
from anamu.harmony.harmonize import Harmonization, harmonize_soprano
from anamu.harmony.pitch import Key
from anamu.harmony.voices import check_voice_leading, voicings_for
from anamu.integration.adaptateurs import (
    DEFAULT_CLOCK,
    DEFAULT_TICKS_PER_QUARTER,
    to_exact,
)

#: cle du payload ou vivent la proposition et ses controles
PROPOSAL_KEY = "harmonization_proposal"

#: bornes de recherche (jamais silencieuses : elles figurent dans le resultat)
_MAX_STEPS = 256
_MAX_PROPOSALS_DEFAULT = 8


class HarmonizationContractError(ContractError):
    """Contrat structurel violé ; rien n'est proposé, rien n'est fabriqué."""

    code = "harmonization_contract_invalid"


@dataclass(frozen=True)
class LockedStep:
    """Un evenement verrouille lu : identite, hauteur, temps exacts."""

    event_id: str
    pitch: int
    start: Fraction
    duration: Fraction | None
    clock_id: str
    roman_label: str
    voicing_count: int

    def to_dict(self) -> dict[str, Any]:
        return {
            "event_id": self.event_id,
            "pitch": self.pitch,
            "start": [self.start.numerator, self.start.denominator],
            "duration": None
            if self.duration is None
            else [self.duration.numerator, self.duration.denominator],
            "clock_id": self.clock_id,
            "roman": self.roman_label,
            "voicing_count": self.voicing_count,
            "soprano_locked": True,
        }


@dataclass(frozen=True)
class StepConflict:
    """Cause observable d'impossibilite a une etape (non une reussite)."""

    step_index: int
    event_id: str
    roman_label: str
    pitch: int
    reason: str
    chord_pcs: tuple[int, ...] = ()
    bass_pc: int | None = None

    def to_dict(self) -> dict[str, Any]:
        data: dict[str, Any] = {
            "step_index": self.step_index,
            "event_id": self.event_id,
            "roman": self.roman_label,
            "pitch": self.pitch,
            "reason": self.reason,
            "chord_pcs": list(self.chord_pcs),
        }
        if self.bass_pc is not None:
            data["bass_pc"] = self.bass_pc
        return data


@dataclass(frozen=True)
class HarmonizationDocumentProposal:
    """Un candidat d'harmonisation materialise en document isole."""

    document: MusicalDocument
    harmonization: Harmonization
    locked_event_ids: tuple[str, ...]
    produced_event_ids: tuple[str, ...]
    constraints: tuple[dict[str, Any], ...] = ()
    conflicts: tuple[dict[str, Any], ...] = ()
    limits: tuple[str, ...] = ()

    @property
    def ok(self) -> bool:
        violations = [
            conflict
            for conflict in self.conflicts
            if conflict.get("kind") not in ("voice_leading_warning",)
        ]
        return self.harmonization.ok and not violations

    def to_dict(self) -> dict[str, Any]:
        produced = {
            str(event.get("id")): _thaw_json(event)
            for event in (self.document.payload.get("events") or ())
            if isinstance(event, Mapping) and event.get("id") in self.produced_event_ids
        }
        return {
            "document_id": self.document.document_id,
            "locked_event_ids": list(self.locked_event_ids),
            "produced_event_ids": list(self.produced_event_ids),
            "produced_events": [produced[event_id] for event_id in self.produced_event_ids],
            "constraints_satisfied": copy.deepcopy(list(self.constraints)),
            "conflicts": copy.deepcopy(list(self.conflicts)),
            "limits": list(self.limits),
            "harmonization": self.harmonization.to_dict(),
            "ok": self.ok,
        }


@dataclass(frozen=True)
class HarmonizationDocumentOutcome:
    """Resultat complet : propositions isolees OU echec declare, jamais les deux."""

    status: str  # "proposed" | "infeasible" | "exhausted"
    key: Key
    romans: tuple[RomanChord, ...]
    locked_steps: tuple[LockedStep, ...]
    proposals: tuple[HarmonizationDocumentProposal, ...] = ()
    conflicts: tuple[StepConflict, ...] = ()
    search: Mapping[str, Any] = field(default_factory=dict)
    limits: tuple[str, ...] = ()

    @property
    def feasible(self) -> bool:
        return self.status == "proposed" and bool(self.proposals)

    def to_dict(self) -> dict[str, Any]:
        return {
            "status": self.status,
            "feasible": self.feasible,
            "key": self.key.to_dict(),
            "chords": [roman.label() for roman in self.romans],
            "locked_steps": [step.to_dict() for step in self.locked_steps],
            "proposals": [proposal.to_dict() for proposal in self.proposals],
            "conflicts": [conflict.to_dict() for conflict in self.conflicts],
            "search": copy.deepcopy(dict(self.search)),
            "limits": list(self.limits),
        }


def _unique_event_id(base: str, used: set[str]) -> str:
    candidate = base
    counter = 2
    while candidate in used:
        candidate = f"{base}.{counter}"
        counter += 1
    return candidate


def _produced_spelling(key: Key, roman: RomanChord, pitch: int) -> str:
    """Graphie produite : degre d'accord dans la tonalite declaree.

    Le degre est lu par appartenance aux classes de l'accord realise
    (root, tierce, quinte, septieme dans l'ordre de `Chord.pcs`), puis
    orthographie via `Key.spelling(degre, alter)`. Si l'appartenance ou
    l'alteration echoue, "unknown" est retourne : aucune graphie n'est
    inventee.
    """
    chord = realize(roman, key)
    pitch_class = int(pitch) % 12
    if pitch_class not in chord.pcs:
        return "unknown"
    tone_index = chord.pcs.index(pitch_class)
    tone_steps = (0, 2, 4, 6)  # root, 3rd, 5th, 7th (ordre de Chord.pcs)
    if tone_index >= len(tone_steps):
        return "unknown"
    if roman.secondary:
        target = {"I": 1, "II": 2, "III": 3, "IV": 4, "V": 5, "VI": 6, "VII": 7}[roman.secondary.upper()]
        root_degree = (target - 1 + 4) % 7 + 1
    else:
        root_degree = roman.degree
    degree = (root_degree - 1 + tone_steps[tone_index]) % 7 + 1
    for alter in range(-2, 3):
        if key.degree_pc(degree, alter) == pitch_class:
            return key.spelling(degree, alter)
    return "unknown"


def _read_locked(
    document: MusicalDocument,
    locked_event_ids: Sequence[str],
    romans: tuple[RomanChord, ...],
    key: Key,
) -> tuple[tuple[LockedStep, ...], tuple[Fraction, ...], tuple[Fraction | None, ...]]:
    raw_events = document.payload.get("events") or ()
    by_id: dict[str, list[Mapping[str, Any]]] = {}
    for raw in raw_events:
        if isinstance(raw, Mapping) and raw.get("id"):
            by_id.setdefault(str(raw["id"]), []).append(raw)  # type: ignore[arg-type]

    locked_ids = tuple(str(event_id) for event_id in locked_event_ids)
    if len(locked_ids) < 1:
        raise HarmonizationContractError("au moins un evenement verrouille est requis")
    if len(set(locked_ids)) != len(locked_ids):
        raise HarmonizationContractError(
            "identifiants verrouilles dupliques : un evenement ne peut pas verrouiller deux pas"
        )
    if len(locked_ids) > _MAX_STEPS:
        raise HarmonizationContractError(
            f"trop de pas verrouilles : {len(locked_ids)} > {_MAX_STEPS}"
        )
    if len(romans) != len(locked_ids):
        raise HarmonizationContractError(
            f"longueurs incoherentes : {len(locked_ids)} evenements verrouilles, "
            f"{len(romans)} accords declares"
        )

    ppq_raw = document.payload.get("ticks_per_quarter")
    ppq = ppq_raw if isinstance(ppq_raw, int) and not isinstance(ppq_raw, bool) and ppq_raw > 0 else DEFAULT_TICKS_PER_QUARTER
    document_clock = str(document.payload.get("clock_id") or DEFAULT_CLOCK)

    steps: list[LockedStep] = []
    starts: list[Fraction] = []
    durations: list[Fraction | None] = []
    clocks: list[str] = []
    for index, (event_id, roman) in enumerate(zip(locked_ids, romans)):
        occurrences = by_id.get(event_id, [])
        if len(occurrences) != 1:
            raise HarmonizationContractError(
                f"evenement verrouille {event_id!r} present {len(occurrences)} fois dans le document"
            )
        event = occurrences[0]
        pitch = event.get("pitch")
        if not isinstance(pitch, int) or isinstance(pitch, bool) or not 0 <= pitch <= 127:
            raise HarmonizationContractError(
                f"evenement verrouille {event_id!r} sans hauteur MIDI valide : {pitch!r}"
            )
        if "start" not in event:
            raise HarmonizationContractError(
                f"evenement verrouille {event_id!r} sans date de depart explicite"
            )
        try:
            start, _exact = to_exact(event["start"], ppq)
            duration_raw = event.get("duration")
            duration = None if duration_raw is None else to_exact(duration_raw, ppq)[0]
        except Exception as exc:
            raise HarmonizationContractError(
                f"evenement verrouille {event_id!r} : temps illisibles ({exc})"
            ) from exc
        if start < 0 or (duration is not None and duration < 0):
            raise HarmonizationContractError(
                f"evenement verrouille {event_id!r} : temps negatifs"
            )
        clock = str(event.get("clock_id") or document_clock)
        options = voicings_for(roman, key, soprano=int(pitch), limit=256)
        steps.append(
            LockedStep(
                event_id=event_id,
                pitch=int(pitch),
                start=start,
                duration=duration,
                clock_id=clock,
                roman_label=roman.label(),
                voicing_count=len(options),
            )
        )
        starts.append(start)
        durations.append(duration)
        clocks.append(clock)

    if len(set(clocks)) != 1:
        raise HarmonizationContractError(
            f"evenements verrouilles sur plusieurs horloges {sorted(set(clocks))} : "
            "aucune conversion TimeMap n'est inventee"
        )
    if any(later < earlier for earlier, later in zip(starts, starts[1:])):
        raise HarmonizationContractError(
            "dates de depart decroissantes : l'ordre declare contredit les temps du document"
        )
    return tuple(steps), tuple(starts), tuple(durations)


def _constraints_for(
    harmonization: Harmonization,
    locked_steps: tuple[LockedStep, ...],
    romans: tuple[RomanChord, ...],
    key: Key,
) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    """Contraintes satisfaites et conflits d'un candidat, sans reimplementer la regle.

    Les violations/avertissements de conduite sont ceux de
    `check_voice_leading` (deja portes par `Harmonization.checks`, et
    reverifies ici sur les paires de voicings du candidat). La couverture
    d'accord et le verrouillage de soprano sont reverifies contre les
    hauteurs lues dans le document.
    """
    satisfied: list[dict[str, Any]] = []
    conflicts: list[dict[str, Any]] = []

    for index, (step, roman, voicing) in enumerate(
        zip(locked_steps, romans, harmonization.voicings)
    ):
        chord = realize(roman, key)
        locked_ok = voicing.soprano == step.pitch
        covers = set(chord.pcs) <= set(voicing.pcs)
        if locked_ok:
            satisfied.append({
                "kind": "soprano_locked",
                "step_index": index,
                "event_id": step.event_id,
                "pitch": step.pitch,
                "detail": "hauteur soprano identique a l'evenement verrouille",
            })
        else:  # pragma: no cover - harmonize_soprano garantit le verrouillage
            conflicts.append({
                "kind": "soprano_locked",
                "step_index": index,
                "event_id": step.event_id,
                "detail": f"soprano {voicing.soprano} != hauteur verrouillee {step.pitch}",
            })
        if covers:
            satisfied.append({
                "kind": "chord_coverage",
                "step_index": index,
                "event_id": step.event_id,
                "roman": roman.label(),
                "detail": "toutes les classes de l'accord realise sont presentes dans le voicing",
            })
        else:
            conflicts.append({
                "kind": "chord_coverage",
                "step_index": index,
                "event_id": step.event_id,
                "roman": roman.label(),
                "detail": "classe(s) d'accord manquante(s) dans le voicing",
            })

    for index, check in enumerate(harmonization.checks):
        if check.ok and not check.warnings:
            satisfied.append({
                "kind": "voice_leading_pair",
                "step_index": index + 1,
                "detail": "conduite sans violation ni avertissement (check_voice_leading)",
            })
            continue
        if check.ok:
            satisfied.append({
                "kind": "voice_leading_pair",
                "step_index": index + 1,
                "detail": "aucune violation dure de conduite",
                "warnings": list(check.warnings),
            })
        for violation in check.violations:
            conflicts.append({
                "kind": "voice_leading_pair",
                "step_index": index + 1,
                "detail": violation,
            })
        for warning in check.warnings:
            conflicts.append({
                "kind": "voice_leading_warning",
                "step_index": index + 1,
                "detail": warning,
            })

    # re-verification independante des paires (meme operateur, pas de regle nouvelle)
    for index in range(len(harmonization.voicings) - 1):
        fresh = check_voice_leading(
            harmonization.voicings[index],
            harmonization.voicings[index + 1],
            key,
            romans[index],
            romans[index + 1],
        )
        if fresh.to_dict() != harmonization.checks[index].to_dict():  # pragma: no cover
            conflicts.append({
                "kind": "voice_leading_recheck",
                "step_index": index + 1,
                "detail": "le controle frais differe du controle joint au candidat",
            })
    return satisfied, conflicts


def harmonization_document_proposals(
    document: MusicalDocument,
    locked_event_ids: Sequence[str],
    items: Sequence[RomanChord | str],
    *,
    key: Key | str | None = None,
    limit: int = _MAX_PROPOSALS_DEFAULT,
    proposal_prefix: str = "harmonization",
) -> HarmonizationDocumentOutcome:
    """Propose des harmonisations SATB sous soprano verrouillée du document.

    `locked_event_ids` designe, dans l'ordre melodique declare, les
    evenements du document dont la hauteur doit rester a la voix
    superieure. `items` donne un chiffrage (texte ou `RomanChord`) par pas
    verrouille. `key` declare la tonalité (`Key` ou texte parse par
    `Key.parse`, ex. `"C"`, `"Am"`), defaut : deduction depuis le document
    si elle y est declaree sous `key`/`tonalite`, sinon `C` majeur declare
    comme hypothese explicite dans `limits`.

    Chaque proposition est un **document isole** : copie profonde du payload
    de base (inchange), evenements verrouilles recopies a l'identique, et
    seuls des evenements alto/tenor/basse nouveaux ajoutes, avec date et
    duree rationnelles copiees du pas verrouille correspondant, `derived_from`
    l'identite verrouillee et `source` l'origine declaree de l'operateur.

    Succes : `status="proposed"`, chaque candidat expose ses contraintes
    satisfaites (`constraints_satisfied`), ses avertissements/conflits
    (`conflicts`) et ses `limits`. Echec musical : `status="infeasible"`
    (un pas n'a aucun voicing sous la soprano verrouillée, cause precise)
    ou `status="exhausted"` (des voicings existent par pas mais aucun
    chemin complet sans violation dure) — dans les deux cas
    `proposals` est vide et rien n'est presente comme une reussite.
    Erreurs structurelles : `HarmonizationContractError`.
    """
    if limit < 1:
        raise HarmonizationContractError("limit doit etre >= 1")
    if not items:
        raise HarmonizationContractError("au moins un accord declare est requis")

    # tonalite declaree, jamais devinee silencieusement
    limits: list[str] = []
    if isinstance(key, Key):
        harmony_key = key
    elif isinstance(key, str):
        try:
            harmony_key = Key.parse(key)
        except ValueError as exc:
            raise HarmonizationContractError(f"tonalite illisible : {key!r}") from exc
    elif key is None:
        declared = document.payload.get("key") or document.payload.get("tonalite")
        if isinstance(declared, str) and declared.strip():
            try:
                harmony_key = Key.parse(declared)
            except ValueError as exc:
                raise HarmonizationContractError(
                    f"tonalite declaree dans le document illisible : {declared!r}"
                ) from exc
        else:
            harmony_key = Key.parse("C")
            limits.append(
                "tonalite non declaree dans le document : hypothese explicite C majeur "
                "(Key.parse('C')) ; declarez key= pour une autre tonalite"
            )
    else:  # pragma: no cover - garde de type
        raise HarmonizationContractError(f"key doit etre Key, str ou None, recu : {type(key).__name__}")

    if len(items) > _MAX_STEPS:
        raise HarmonizationContractError(f"trop d'accords declares : {len(items)} > {_MAX_STEPS}")

    try:
        romans = tuple(
            item if isinstance(item, RomanChord) else parse_roman(str(item), harmony_key)
            for item in items
        )
    except (ValueError, TypeError) as exc:
        raise HarmonizationContractError(f"chiffrage illisible : {exc}") from exc

    locked_steps, starts, durations = _read_locked(document, locked_event_ids, romans, harmony_key)
    pitches = tuple(step.pitch for step in locked_steps)
    origin = f"application.harmonization_document_proposals via harmonize_soprano ({'->'.join(r.label() for r in romans)})"

    # --- echec par pas : aucune realisation sous la soprano verrouillee --- #
    infeasible: list[StepConflict] = []
    for index, (step, roman) in enumerate(zip(locked_steps, romans)):
        if step.voicing_count == 0:
            chord = realize(roman, harmony_key)
            pitch_class = step.pitch % 12
            if pitch_class not in chord.pcs:
                reason = (
                    f"hauteur verrouillee {step.pitch} (pc {pitch_class}) hors des classes "
                    f"de l'accord {roman.label()} {list(chord.pcs)}"
                )
            else:
                reason = (
                    f"aucun voicing SATB realise {roman.label()} avec soprano {step.pitch} "
                    "dans les registres/couvertures de voicings_for"
                )
            infeasible.append(
                StepConflict(
                    step_index=index,
                    event_id=step.event_id,
                    roman_label=roman.label(),
                    pitch=step.pitch,
                    reason=reason,
                    chord_pcs=tuple(chord.pcs),
                    bass_pc=chord.bass_pc,
                )
            )
    search: dict[str, Any] = {
        "operator": "anamu.harmony.harmonize.harmonize_soprano",
        "voice_leading": "anamu.harmony.voices.check_voice_leading",
        "voicings_per_step": [step.voicing_count for step in locked_steps],
        "limit": limit,
        "origin": origin,
    }
    if infeasible:
        return HarmonizationDocumentOutcome(
            status="infeasible",
            key=harmony_key,
            romans=romans,
            locked_steps=locked_steps,
            proposals=(),
            conflicts=tuple(infeasible),
            search=search,
            limits=tuple(limits + [
                "impossibilite declaree par pas : aucune proposition n'est fabriquee",
                "document de base inchange ; aucun evenement n'est ajoute",
            ]),
        )

    harmonizations = harmonize_soprano(harmony_key, pitches, romans, limit=limit, origin=origin)
    if not harmonizations:
        return HarmonizationDocumentOutcome(
            status="exhausted",
            key=harmony_key,
            romans=romans,
            locked_steps=locked_steps,
            proposals=(),
            conflicts=(),
            search=search,
            limits=tuple(limits + [
                "des voicings existent par pas mais aucun chemin complet ne survit "
                "aux violations dures de check_voice_leading : recherche epuisee, "
                "presentee comme echec et non comme reussite",
                "document de base inchange ; aucun evenement n'est ajoute",
            ]),
        )

    raw_events = document.payload.get("events") or ()
    used_ids = {
        str(event.get("id"))
        for event in raw_events
        if isinstance(event, Mapping) and event.get("id")
    }
    prefix = proposal_prefix or "harmonization"
    clock_id = locked_steps[0].clock_id
    proposals: list[HarmonizationDocumentProposal] = []

    base_limits = (
        "document de proposition isole : le document de base est inchange et rien n'est adopte",
        "evenements verrouilles recopies a l'identique (identite, hauteur, dates, graphie) ; "
        "seuls alto/tenor/basse sont produits",
        "duree inconnue sur un pas verrouille reste inconnue sur les evenements produits "
        "(duration_null + duration_unknown=true) ; aucun export borne ne les quantifie",
        "graphie produite derivee du degre d'accord dans la tonalite declaree : hypothese, "
        "jamais une graphie source ; 'unknown' quand la derivation echoue",
        "registres SATB et espacement de voicings_for ; pas de registre instrumental (C05), "
        "pas de rythme ni de dissonance non harmonique (appoggiatures hors perimetre)",
    )

    for harmonization in harmonizations:
        satisfied, conflict_dicts = _constraints_for(
            harmonization, locked_steps, romans, harmony_key
        )
        # un candidat joint par harmonize_soprano ne porte que des checks ok ;
        # les avertissements restent exposes comme conflits d'usage, pas masques
        produced_events: list[dict[str, Any]] = []
        for step_index, (step, roman, voicing) in enumerate(
            zip(locked_steps, romans, harmonization.voicings)
        ):
            for voice_name, pitch in (
                ("alto", voicing.alto),
                ("tenor", voicing.tenor),
                ("bass", voicing.bass),
            ):
                event_id = _unique_event_id(
                    f"{prefix}-p{len(proposals)}-s{step_index}-{voice_name}", used_ids
                )
                used_ids.add(event_id)
                spelling = _produced_spelling(harmony_key, roman, int(pitch))
                duration = durations[step_index]
                event: dict[str, Any] = {
                    "id": event_id,
                    "pitch": int(pitch),
                    "start": [starts[step_index].numerator, starts[step_index].denominator],
                    "duration": (
                        None
                        if duration is None
                        else [duration.numerator, duration.denominator]
                    ),
                    "voice": voice_name,
                    "spelling": spelling,
                    "clock_id": clock_id,
                    "source": origin,
                    "derived_from": step.event_id,
                    "roman": roman.label(),
                    "function": function_of(roman).value,
                    "chord_index": step_index,
                }
                if duration is None:
                    event["duration_unknown"] = True
                if spelling == "unknown":
                    event["spelling_unknown"] = True
                produced_events.append(event)

        payload = _thaw_json(document.payload)
        if not isinstance(payload, dict):  # pragma: no cover - garde interne
            raise HarmonizationContractError("payload de document illisible")
        payload["events"] = [_thaw_json(event) for event in raw_events] + produced_events
        payload[PROPOSAL_KEY] = {
            "origin": origin,
            "key": harmony_key.to_dict(),
            "chords": [roman.label() for roman in romans],
            "locked_event_ids": list(locked_steps[i].event_id for i in range(len(locked_steps))),
            "produced_event_ids": [str(event["id"]) for event in produced_events],
            "locked_steps": [step.to_dict() for step in locked_steps],
            "constraints_satisfied": satisfied,
            "conflicts": conflict_dicts,
            "analysis": harmonization.analysis.to_dict(),
            "limits": list(limits) + list(base_limits),
        }
        proposals.append(
            HarmonizationDocumentProposal(
                document=MusicalDocument(payload=payload),
                harmonization=harmonization,
                locked_event_ids=tuple(step.event_id for step in locked_steps),
                produced_event_ids=tuple(str(event["id"]) for event in produced_events),
                constraints=tuple(satisfied),
                conflicts=tuple(conflict_dicts),
                limits=tuple(list(limits) + list(base_limits)),
            )
        )

    return HarmonizationDocumentOutcome(
        status="proposed",
        key=harmony_key,
        romans=romans,
        locked_steps=locked_steps,
        proposals=tuple(proposals),
        conflicts=(),
        search=search,
        limits=tuple(limits),
    )


__all__ = [
    "PROPOSAL_KEY",
    "HarmonizationContractError",
    "HarmonizationDocumentOutcome",
    "HarmonizationDocumentProposal",
    "LockedStep",
    "StepConflict",
    "harmonization_document_proposals",
]
