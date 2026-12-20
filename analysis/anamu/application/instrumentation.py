"""Repartition instrumentale explicite d'une realisation bornée.

Le chantier : prendre un `MusicalDocument` portant une réalisation bornée
(par exemple une proposition de `harmonization_document_proposals`, ou tout
document dont les événements portent un rôle — champ `voice` — et une hauteur
MIDI) et la **redistribuer entre des parties instrumentales explicites**
déclarées par l'appelant, sans jamais toucher à la mélodie ni aux éléments
verrouillés.

Aucune théorie n'est réimplémentée ici :

- les rôles sont ceux déjà portés par les événements (`voice` :
  soprano/alto/tenor/bass chez `application.harmonization`) ; un événement
  verrouillé sans `voice` est lu comme rôle soprano, sémantique de
  `harmonization_document_proposals`, et cette lecture est portée dans
  `limits` ;
- la confrontation aux registres écrits documentés et la projection de
  transposition sont celles de `anamu_analysis.instrument_transposition`
  (chantier 5, table Brooks via IntMus 12a : `confront_part_register`,
  `transposition`, `recover_written_pitch`, import paresseux comme les
  autres adaptateurs `anamu` vers le moteur historique) ;
- les coordonnées de hauteur diatoniques viennent de
  `anamu_analysis.pitch_coordinates.pitch_coordinates` ; une graphie absente,
  `unknown` ou illisible reste inconnue, jamais devinée.

Contrat d'échec et limites :

- erreurs structurelles (partie sans sélection, identifiants dupliqués ou
  absents, hauteur illisible, transposition non entière) :
  `InstrumentationContractError`, rien n'est produit ;
- conflits musicaux/instrumentaux (dépassement du registre écrit documenté,
  clé instrumentale non documentée, événement sans partie, événement
  revendiqué par deux parties, partie sans événement, graphie illisible,
  hauteur de concert non représentable en MIDI) : le document isolé est
  produit mais `status` vaut `distributed_with_conflicts` et chaque conflit
  est listé dans le résultat — signalé, jamais rejeté ni corrigé en silence ;
- la jouabilité reste **inconnue** dans tous les cas, y compris à l'intérieur
  des bornes documentées.

Le document de base n'est jamais muté. Le document produit est isolé : ses
`events` sont des copies profondes **à l'identique** de ceux de la base
(aucun champ ajouté aux événements, verrouillés compris) ; la répartition
vit sous la clé `instrumental_distribution` du payload (affectations
déclarées, hauteurs écrites dérivées, confrontation par partie, conflits,
limites) et dans l'objet retourné. Réviser une répartition consiste à
rappeler la fonction sur le même document de base avec d'autres parties
déclarées (`PartAssignment.from_dict`/`to_dict` pour les transporter).
"""

from __future__ import annotations

import copy
import re
from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field
from typing import Any

from anamu.application.errors import ContractError
from anamu.application.model import MusicalDocument, _thaw_json

#: cle du payload ou vivent la repartition et ses controles
DISTRIBUTION_KEY = "instrumental_distribution"

_STEPS = "CDEFGAB"
_NATURAL = (0, 2, 4, 5, 7, 9, 11)
_SPELLING_RE = re.compile(r"^([A-Ga-g])(##|#|bb|b|x|♯|♭|♯♯|♭♭)?(-?\d+)?$")
_ACCIDENTALS = {"": 0, "#": 1, "##": 2, "♯": 1, "♯♯": 2, "x": 2, "b": -1, "bb": -2, "♭": -1, "♭♭": -2}


class InstrumentationContractError(ContractError):
    """Contrat structurel violé ; rien n'est proposé, rien n'est fabriqué."""

    code = "instrumentation_contract_invalid"


def _is_int(value: Any) -> bool:
    return isinstance(value, int) and not isinstance(value, bool)


def _unique_strings(values: Any, *, champ: str) -> tuple[str, ...]:
    if values is None:
        return ()
    if isinstance(values, str):
        values = (values,)
    sortie: list[str] = []
    for value in values:
        if not isinstance(value, str) or not value.strip():
            raise InstrumentationContractError(f"{champ} : nom vide ou non textuel {value!r}")
        item = value.strip()
        if item not in sortie:
            sortie.append(item)
    return tuple(sortie)


@dataclass(frozen=True)
class PartAssignment:
    """Choix explicite et révisable d'une partie instrumentale.

    `instrument_key` est la clé documentaire déclarée par l'appelant
    (table Brooks, voir `documented_register`) ; elle n'est jamais déduite
    d'un programme MIDI, d'un nom de piste ou d'une clef. Une clé absente de
    la table est conservée et confrontée en statut `unknown`.

    La sélection des événements est explicite : `voices` (rôles portés par
    les événements) et/ou `event_ids` (identités nommées). Au moins l'une
    des deux est requise.

    La relation de transposition est **déclarée** : chromatique et
    diatonique (déplacements écrit -> concert, convention de
    `instrument_transposition.transposition`) ; `(0, 0)` = partie en Do
    déclarée ; `diatonic=None` = déplacement diatonique non déclaré, donc
    graphie écrite inconnue alors que la hauteur de concert reste exacte.
    """

    part_id: str
    instrument_key: str
    voices: tuple[str, ...] = ()
    event_ids: tuple[str, ...] = ()
    transposition_chromatic: int = 0
    transposition_diatonic: int | None = 0
    label: str = ""
    rationale: str = ""

    def __post_init__(self) -> None:
        if not isinstance(self.part_id, str) or not self.part_id.strip():
            raise InstrumentationContractError("part_id vide : chaque partie est nommée explicitement")
        if not isinstance(self.instrument_key, str) or not self.instrument_key.strip():
            raise InstrumentationContractError(
                f"partie {self.part_id!r} : instrument_key vide : la clé documentaire est déclarée par l'appelant"
            )
        object.__setattr__(self, "part_id", self.part_id.strip())
        object.__setattr__(self, "instrument_key", self.instrument_key.strip())
        object.__setattr__(self, "voices", tuple(v.lower() for v in _unique_strings(self.voices, champ="voices")))
        object.__setattr__(self, "event_ids", _unique_strings(self.event_ids, champ="event_ids"))
        if not _is_int(self.transposition_chromatic):
            raise InstrumentationContractError(
                f"partie {self.part_id!r} : transposition chromatique non entière {self.transposition_chromatic!r}"
            )
        if self.transposition_diatonic is not None and not _is_int(self.transposition_diatonic):
            raise InstrumentationContractError(
                f"partie {self.part_id!r} : transposition diatonique non entière {self.transposition_diatonic!r}"
            )
        if not self.voices and not self.event_ids:
            raise InstrumentationContractError(
                f"partie {self.part_id!r} : aucune sélection déclarée (voices et event_ids vides)"
            )
        object.__setattr__(self, "label", str(self.label))
        object.__setattr__(self, "rationale", str(self.rationale))

    def to_dict(self) -> dict[str, Any]:
        return {
            "part_id": self.part_id,
            "instrument_key": self.instrument_key,
            "voices": list(self.voices),
            "event_ids": list(self.event_ids),
            "transposition_chromatic": self.transposition_chromatic,
            "transposition_diatonic": self.transposition_diatonic,
            "label": self.label,
            "rationale": self.rationale,
        }

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> PartAssignment:
        if not isinstance(data, Mapping):
            raise InstrumentationContractError(f"partie déclarée illisible : {data!r}")
        relation = data.get("transposition")
        if not isinstance(relation, Mapping):
            relation = {}
        chromatic = data.get(
            "transposition_chromatic", relation.get("chromatic", 0)
        )
        if "transposition_diatonic" in data:
            diatonic = data.get("transposition_diatonic")
        else:
            diatonic = relation.get("diatonic", 0)
        return cls(
            part_id=str(data.get("part_id", "")),
            instrument_key=str(data.get("instrument_key", "")),
            voices=tuple(data.get("voices") or ()),
            event_ids=tuple(data.get("event_ids") or ()),
            transposition_chromatic=chromatic,  # type: ignore[arg-type]
            transposition_diatonic=diatonic,  # type: ignore[arg-type]
            label=str(data.get("label") or ""),
            rationale=str(data.get("rationale") or ""),
        )


@dataclass(frozen=True)
class PartDistribution:
    """Une partie déclarée, ses événements et sa confrontation de registre."""

    assignment: PartAssignment
    event_records: tuple[dict[str, Any], ...] = ()
    register_report: Mapping[str, Any] = field(default_factory=dict)

    def to_dict(self) -> dict[str, Any]:
        return {
            "assignment": self.assignment.to_dict(),
            "event_ids": [str(record.get("event_id")) for record in self.event_records],
            "events": copy.deepcopy(list(self.event_records)),
            "register_summary": copy.deepcopy(
                dict(self.register_report.get("summary") or {})
            ),
            "documented_register": copy.deepcopy(
                _thaw_json(self.register_report.get("documented_register"))
            )
            if self.register_report.get("documented_register") is not None
            else None,
            "register_source": copy.deepcopy(
                _thaw_json(self.register_report.get("register_source"))
            )
            if self.register_report.get("register_source") is not None
            else None,
            "playability": "unknown",
        }


@dataclass(frozen=True)
class InstrumentalDistributionOutcome:
    """Répartition produite : document isolé, parties, conflits, limites."""

    document: MusicalDocument
    locked_event_ids: tuple[str, ...]
    parts: tuple[PartDistribution, ...] = ()
    conflicts: tuple[dict[str, Any], ...] = ()
    limits: tuple[str, ...] = ()
    unassigned_event_ids: tuple[str, ...] = ()
    not_pitched_event_ids: tuple[str, ...] = ()

    @property
    def status(self) -> str:
        return "distributed" if not self.conflicts else "distributed_with_conflicts"

    @property
    def ok(self) -> bool:
        return not self.conflicts

    def to_dict(self) -> dict[str, Any]:
        return {
            "status": self.status,
            "ok": self.ok,
            "document_id": self.document.document_id,
            "locked_event_ids": list(self.locked_event_ids),
            "parts": [part.to_dict() for part in self.parts],
            "conflicts": copy.deepcopy(list(self.conflicts)),
            "limits": list(self.limits),
            "unassigned_event_ids": list(self.unassigned_event_ids),
            "not_pitched_event_ids": list(self.not_pitched_event_ids),
            "playability": "unknown",
        }


def _concert_diatonic(event: Mapping[str, Any], pitch: int) -> tuple[int | None, str]:
    """Diatonique de concert lu dans l'événement, ou inconnu explicite.

    Priorité : champ `diatonic` entier déclaré, sinon graphie `spelling`
    lue (lettre + altération + octave, octave déduite de la hauteur quand
    elle est absente). Retourne `(diatonic, statut)` avec statut
    `known`/`unknown`/`inconsistent` ; aucune graphie n'est inventée.
    """
    declared = event.get("diatonic")
    if _is_int(declared):
        return int(declared), "known"
    if declared is not None:
        return None, "inconsistent"
    spelling = event.get("spelling")
    if spelling is None or (isinstance(spelling, str) and spelling.strip().lower() in ("", "unknown")):
        return None, "unknown"
    if not isinstance(spelling, str):
        return None, "inconsistent"
    match = _SPELLING_RE.match(spelling.strip())
    if match is None:
        return None, "inconsistent"
    letter, accidental_text, octave_text = match.group(1).upper(), match.group(2) or "", match.group(3)
    step = _STEPS.index(letter)
    alter = _ACCIDENTALS.get(accidental_text)
    if alter is None:
        return None, "inconsistent"
    if octave_text is not None:
        octave = int(octave_text)
    else:
        remainder = pitch - alter - _NATURAL[step]
        if remainder % 12 != 0:
            return None, "inconsistent"
        octave = remainder // 12 - 1
    if 12 * (octave + 1) + _NATURAL[step] + alter != pitch:
        return None, "inconsistent"
    return octave * 7 + step, "known"


def _role_of(event: Mapping[str, Any], event_id: str, locked_ids: set[str]) -> str | None:
    voice = event.get("voice")
    if isinstance(voice, str) and voice.strip():
        return voice.strip().lower()
    if voice is not None and not isinstance(voice, str):
        return None
    if event_id in locked_ids:
        return "soprano"
    return None


def instrumental_distribution(
    document: MusicalDocument,
    parts: Sequence[PartAssignment | Mapping[str, Any]],
    locked_event_ids: Sequence[str] | str | None = None,
) -> InstrumentalDistributionOutcome:
    """Redistribue les rôles d'un document borné entre parties déclarées.

    `parts` déclare explicitement, pour chaque partie, sa clé instrumentale
    documentaire, les rôles (`voices`) et/ou événements (`event_ids`)
    qu'elle reçoit, et sa relation de transposition déclarée (écrit ->
    concert). `locked_event_ids` désigne les événements verrouillés à
    conserver à l'identique ; à défaut, ceux joints par une proposition
    d'harmonisation (`harmonization_proposal.locked_event_ids`) sont repris,
    sinon aucun.

    Le document retourné est isolé : copie profonde à l'identique des
    événements de base (verrouillés inchangés, aucun champ ajouté aux
    événements), plus la répartition sous `payload["instrumental_distribution"]`.
    Les dépassements de registre documenté sont signalés dans `conflicts`
    sans rejet ; la jouabilité reste inconnue.
    """
    # import paresseux : anamu ne depend pas de anamu_analysis a l'import
    # (meme convention que integration.ports) ; les registres documentes et
    # la projection de transposition sont ceux du chantier 5, reutilises tels quels.
    from anamu_analysis.instrument_transposition import (
        DOCUMENTED_WRITTEN_REGISTERS,
        confront_part_register,
        recover_written_pitch,
        transposition as declared_transposition,
    )
    from anamu_analysis.pitch_coordinates import pitch_coordinates

    if isinstance(parts, (str, Mapping)) or not parts:
        raise InstrumentationContractError("au moins une partie déclarée est requise")
    assignments: list[PartAssignment] = []
    seen_part_ids: set[str] = set()
    for raw in parts:
        assignment = raw if isinstance(raw, PartAssignment) else PartAssignment.from_dict(raw)  # type: ignore[arg-type]
        if assignment.part_id in seen_part_ids:
            raise InstrumentationContractError(f"partie {assignment.part_id!r} déclarée deux fois")
        seen_part_ids.add(assignment.part_id)
        assignments.append(assignment)

    raw_events = document.payload.get("events") or ()
    if not isinstance(raw_events, (list, tuple)):
        raise InstrumentationContractError("events du document : liste attendue")

    by_id: dict[str, Mapping[str, Any]] = {}
    pitched: dict[str, tuple[Mapping[str, Any], int]] = {}
    not_pitched: list[str] = []
    for raw in raw_events:
        if not isinstance(raw, Mapping):
            continue
        event_id = raw.get("id")
        pitch = raw.get("pitch")
        if pitch is None:
            if isinstance(event_id, str) and event_id:
                not_pitched.append(event_id)
            continue
        if not isinstance(event_id, str) or not event_id:
            raise InstrumentationContractError("événement avec hauteur sans identité explicite")
        if event_id in by_id:
            raise InstrumentationContractError(f"événement {event_id!r} présent deux fois dans le document")
        if not _is_int(pitch) or not 0 <= int(pitch) <= 127:
            raise InstrumentationContractError(
                f"événement {event_id!r} sans hauteur MIDI valide : {pitch!r}"
            )
        by_id[event_id] = raw
        pitched[event_id] = (raw, int(pitch))
    if not pitched:
        raise InstrumentationContractError("aucun événement avec hauteur à répartir dans le document")

    # identites verrouillees : declarees, sinon reprises de la proposition jointe
    if locked_event_ids is None:
        proposal = document.payload.get("harmonization_proposal")
        declared_locked: Any = ()
        if isinstance(proposal, Mapping):
            declared_locked = proposal.get("locked_event_ids") or ()
        locked_ids = _unique_strings(declared_locked, champ="locked_event_ids")
    elif isinstance(locked_event_ids, str):
        locked_ids = (locked_event_ids.strip(),) if locked_event_ids.strip() else ()
    else:
        locked_ids = _unique_strings(list(locked_event_ids), champ="locked_event_ids")
    for event_id in locked_ids:
        if event_id not in by_id:
            raise InstrumentationContractError(
                f"événement verrouillé {event_id!r} absent du document ou sans hauteur"
            )
    locked_set = set(locked_ids)

    for assignment in assignments:
        for event_id in assignment.event_ids:
            if event_id not in by_id:
                raise InstrumentationContractError(
                    f"partie {assignment.part_id!r} : événement déclaré {event_id!r} absent du document ou sans hauteur"
                )

    roles: dict[str, str | None] = {
        event_id: _role_of(event, event_id, locked_set)
        for event_id, (event, _pitch) in pitched.items()
    }

    conflicts: list[dict[str, Any]] = []
    claims: dict[str, list[str]] = {}
    selection: dict[str, list[str]] = {}
    for assignment in assignments:
        chosen: list[str] = []
        for event_id in pitched:
            role = roles[event_id]
            if (role is not None and role in assignment.voices) or event_id in assignment.event_ids:
                chosen.append(event_id)
                claims.setdefault(event_id, []).append(assignment.part_id)
        selection[assignment.part_id] = chosen
        if not chosen:
            conflicts.append({
                "kind": "empty_part",
                "part_id": assignment.part_id,
                "instrument_key": assignment.instrument_key,
                "detail": "partie déclarée sans aucun événement avec hauteur dans le document",
            })
        if assignment.instrument_key not in DOCUMENTED_WRITTEN_REGISTERS:
            conflicts.append({
                "kind": "undocumented_instrument_key",
                "part_id": assignment.part_id,
                "instrument_key": assignment.instrument_key,
                "detail": "aucune borne écrite documentée pour la clé déclarée : registre unknown, aucune borne inventée",
            })

    for event_id, part_ids in claims.items():
        if len(part_ids) > 1:
            conflicts.append({
                "kind": "duplicate_assignment",
                "event_id": event_id,
                "role": roles[event_id],
                "part_ids": list(part_ids),
                "detail": "événement revendiqué par plusieurs parties déclarées",
            })

    unassigned: list[str] = []
    for event_id in pitched:
        if event_id not in claims:
            unassigned.append(event_id)
            conflicts.append({
                "kind": "unassigned_event",
                "event_id": event_id,
                "role": roles[event_id],
                "detail": "événement avec hauteur sans partie déclarée",
            })

    limits: list[str] = [
        "document de base inchangé ; document de répartition isolé, rien n'est adopté",
        "événements de base recopiés à l'identique dans events (verrouillés compris, aucun champ ajouté aux événements) ; "
        "la répartition vit sous la clé instrumental_distribution du payload",
        "registres écrits documentés Brooks via IntMus 12a (confront_part_register) : tessiture de référence, "
        "extensions non encodées ; à l'intérieur des bornes ne prouve ni jouabilité, ni confort, ni doigté, ni timbre",
        "jouabilité inconnue dans tous les cas ; dépassements signalés par note, jamais rejetés ni corrigés",
        "aucun instrument, aucune transposition ni aucun registre n'est inférés d'un programme MIDI, d'un nom de piste ou d'une clef ; "
        "clé et relation sont déclarées par l'appelant dans chaque PartAssignment",
        "graphie inconnue conservée quand la graphie de concert est absente, unknown ou illisible, ou quand le déplacement "
        "diatonique n'est pas déclaré ; aucune enharmonie n'est choisie",
    ]
    if any(event_id in locked_set and not (isinstance(pitched[event_id][0].get("voice"), str) and pitched[event_id][0].get("voice", "").strip()) for event_id in locked_set):
        limits.append(
            "événements verrouillés sans champ voice lus comme rôle soprano "
            "(sémantique harmonization_document_proposals : l'harmonisation verrouille la voix supérieure)"
        )

    distributions: list[PartDistribution] = []
    for assignment in assignments:
        relation = declared_transposition(
            assignment.transposition_chromatic,
            assignment.transposition_diatonic,
            origin="declared_by_caller",
            declaration_id=assignment.part_id,
        )
        notes: list[dict[str, Any]] = []
        meta_by_id: dict[str, dict[str, Any]] = {}
        for event_id in selection[assignment.part_id]:
            event, pitch = pitched[event_id]
            diatonic, spelling_status = _concert_diatonic(event, pitch)
            concert = pitch_coordinates(diatonic, pitch)
            written = recover_written_pitch(concert, relation)
            notes.append({"note_id": event_id, "written_pitch": written})
            meta_by_id[event_id] = {
                "role": roles[event_id],
                "locked": event_id in locked_set,
                "concert_pitch": pitch,
                "concert_spelling": event.get("spelling") if isinstance(event.get("spelling"), str) else None,
                "spelling_status": spelling_status,
            }
            if spelling_status == "inconsistent":
                conflicts.append({
                    "kind": "spelling_inconsistent",
                    "event_id": event_id,
                    "part_id": assignment.part_id,
                    "detail": f"graphie déclarée {event.get('spelling')!r} illisible ou incohérente avec la hauteur {pitch} : diatonique inconnu",
                })

        report = confront_part_register(notes, assignment.instrument_key, relation) if notes else {
            "instrument_key_declared": assignment.instrument_key,
            "documented_register": None,
            "register_source": None,
            "transposition_relation": relation,
            "notes": [],
            "summary": {"note_count": 0, "playability": "unknown"},
        }
        rows_by_id = {
            str(row.get("note_id")): row
            for row in (report.get("notes") or [])
            if isinstance(row, Mapping)
        }
        records: list[dict[str, Any]] = []
        for event_id in selection[assignment.part_id]:
            row = rows_by_id.get(event_id, {})
            meta = meta_by_id[event_id]
            written = row.get("written_pitch") if isinstance(row.get("written_pitch"), Mapping) else notes[[n["note_id"] for n in notes].index(event_id)]["written_pitch"]
            record = {
                "event_id": event_id,
                "role": meta["role"],
                "locked": meta["locked"],
                "concert_pitch": meta["concert_pitch"],
                "concert_spelling": meta["concert_spelling"],
                "spelling_status": meta["spelling_status"],
                "written_pitch": _thaw_json(written),
                "written_label": row.get("written_label"),
                "concert_label": row.get("concert_label"),
                "concert_spelling_status": row.get("concert_spelling_status", "unknown"),
                "register_status": row.get("register_status", "unknown"),
                "register_detail": row.get("register_detail"),
            }
            records.append(record)
            status = record["register_status"]
            if status in (
                "below_documented_written_register",
                "above_documented_written_register",
                "below_documented_written_register_diatonic",
                "above_documented_written_register_diatonic",
            ):
                conflicts.append({
                    "kind": "register_exceeding",
                    "event_id": event_id,
                    "part_id": assignment.part_id,
                    "instrument_key": assignment.instrument_key,
                    "role": meta["role"],
                    "locked": meta["locked"],
                    "written_pitch": record["written_pitch"],
                    "written_label": record["written_label"],
                    "concert_pitch": meta["concert_pitch"],
                    "register_status": status,
                    "detail": record["register_detail"],
                })
            if row.get("concert_midi_representable") is False:
                conflicts.append({
                    "kind": "concert_not_midi_representable",
                    "event_id": event_id,
                    "part_id": assignment.part_id,
                    "detail": "hauteur de concert projetée hors 0..127",
                })
            concert_row = row.get("concert_pitch")
            if isinstance(concert_row, Mapping) and concert_row.get("key") != meta["concert_pitch"]:
                conflicts.append({
                    "kind": "projection_roundtrip_failed",
                    "event_id": event_id,
                    "part_id": assignment.part_id,
                    "detail": "la projection écrit-->concert ne redonne pas la hauteur du document",
                })
        distributions.append(
            PartDistribution(
                assignment=assignment,
                event_records=tuple(records),
                register_report=_thaw_json(report),
            )
        )

    payload = _thaw_json(document.payload)
    if not isinstance(payload, dict):  # pragma: no cover - garde interne
        raise InstrumentationContractError("payload de document illisible")
    payload[DISTRIBUTION_KEY] = {
        "origin": "application.instrumental_distribution",
        "locked_event_ids": list(locked_ids),
        "assignments": [assignment.to_dict() for assignment in assignments],
        "parts": [part.to_dict() for part in distributions],
        "conflicts": copy.deepcopy(conflicts),
        "limits": list(limits),
        "unassigned_event_ids": list(unassigned),
        "not_pitched_event_ids": list(not_pitched),
        "playability": "unknown",
    }
    outcome_document = MusicalDocument(payload=payload)

    # verrouillage : les evenements portes sont inchanges, verrouilles compris
    produced_by_id = {
        str(event.get("id")): _thaw_json(event)
        for event in (outcome_document.payload.get("events") or ())
        if isinstance(event, Mapping) and event.get("id")
    }
    for event_id in locked_ids:  # pragma: no branch - garde interne
        if produced_by_id.get(event_id) != _thaw_json(by_id[event_id]):
            raise InstrumentationContractError(
                f"événement verrouillé {event_id!r} modifié par la répartition"
            )

    return InstrumentalDistributionOutcome(
        document=outcome_document,
        locked_event_ids=tuple(locked_ids),
        parts=tuple(distributions),
        conflicts=tuple(conflicts),
        limits=tuple(limits),
        unassigned_event_ids=tuple(unassigned),
        not_pitched_event_ids=tuple(not_pitched),
    )


__all__ = [
    "DISTRIBUTION_KEY",
    "InstrumentationContractError",
    "InstrumentalDistributionOutcome",
    "PartAssignment",
    "PartDistribution",
    "instrumental_distribution",
]
