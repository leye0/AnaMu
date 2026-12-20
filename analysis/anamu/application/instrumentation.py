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

Extension chantier 19 (`confront_four_voice_registers`) : la même
confrontation est offerte pour une répartition déjà enregistrée
(`anamu.sonority.four_voice.FourVoiceLayout` — rôles, omissions,
doublures, touches excédentes) sans passer par un `MusicalDocument`. Un
mapping **déclaré** rôle -> partie documentée (`DeclaredInstrumentPart` :
`instrument_key` et relation de transposition fournies par l'appelant)
donne, pour chaque rôle couvert, le statut du registre écrit documenté,
la hauteur de concert projetée par la relation déclarée et la provenance
du registre (`register_source`). Un rôle sans partie déclarée ou une clé
non documentée reste en statut `unknown` explicite. Par défaut la touche
enregistrée est lue comme **hauteur écrite** (voicing lu tel quel) ;
`recorded_pitch_kind="concert"` déclare au contraire une touche sonnante
et récupère l'écrit (`recover_written_pitch`, même convention que
`instrumental_distribution`). Le layout ne porte aucune graphie : le
diatonique reste inconnu, le contrôle diatonique est sauté par note, et
la jouabilité reste `unknown` dans tous les cas. Les bornes SATB de
`four_voice` (`in_declared_range`) restent un bloc distinct des bornes
instrumentales documentées, jamais fusionnées.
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


@dataclass(frozen=True)
class DeclaredInstrumentPart:
    """Partie documentée déclarée pour un rôle d'un layout enregistré.

    `instrument_key` est la clé documentaire déclarée par l'appelant (table
    Brooks, voir `documented_register`) ; elle n'est jamais déduite d'un
    programme MIDI, d'un nom de piste ou d'une clef. Une clé absente de la
    table est conservée et confrontée en statut `unknown`.

    La relation de transposition est **déclarée** : chromatique et
    diatonique (déplacements écrit -> concert, convention de
    `instrument_transposition.transposition`) ; `(0, 0)` = partie en Do
    déclarée ; `diatonic=None` = déplacement diatonique non déclaré, donc
    hauteur de concert exacte en touches mais graphie inconnue.
    """

    instrument_key: str
    transposition_chromatic: int = 0
    transposition_diatonic: int | None = 0
    label: str = ""
    rationale: str = ""

    def __post_init__(self) -> None:
        if not isinstance(self.instrument_key, str) or not self.instrument_key.strip():
            raise InstrumentationContractError(
                "instrument_key vide : la clé documentaire est déclarée par l'appelant"
            )
        object.__setattr__(self, "instrument_key", self.instrument_key.strip())
        if not _is_int(self.transposition_chromatic):
            raise InstrumentationContractError(
                f"transposition chromatique non entière {self.transposition_chromatic!r}"
            )
        if self.transposition_diatonic is not None and not _is_int(self.transposition_diatonic):
            raise InstrumentationContractError(
                f"transposition diatonique non entière {self.transposition_diatonic!r}"
            )
        object.__setattr__(self, "label", str(self.label))
        object.__setattr__(self, "rationale", str(self.rationale))

    def to_dict(self) -> dict[str, Any]:
        return {
            "instrument_key": self.instrument_key,
            "transposition_chromatic": self.transposition_chromatic,
            "transposition_diatonic": self.transposition_diatonic,
            "label": self.label,
            "rationale": self.rationale,
        }

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> DeclaredInstrumentPart:
        if not isinstance(data, Mapping):
            raise InstrumentationContractError(f"partie documentée déclarée illisible : {data!r}")
        relation = data.get("transposition")
        if not isinstance(relation, Mapping):
            relation = {}
        chromatic = data.get(
            "transposition_chromatic", data.get("chromatic", relation.get("chromatic", 0))
        )
        if "transposition_diatonic" in data:
            diatonic = data.get("transposition_diatonic")
        elif "diatonic" in data:
            diatonic = data.get("diatonic")
        else:
            diatonic = relation.get("diatonic", 0)
        return cls(
            instrument_key=str(data.get("instrument_key", "")),
            transposition_chromatic=chromatic,  # type: ignore[arg-type]
            transposition_diatonic=diatonic,  # type: ignore[arg-type]
            label=str(data.get("label") or ""),
            rationale=str(data.get("rationale") or ""),
        )


def _normalize_layout_role(value: Any) -> str:
    if not isinstance(value, str) or not value.strip():
        raise InstrumentationContractError(f"rôle de layout illisible : {value!r}")
    role = value.strip().lower()
    return "basse" if role == "bass" else role


def _coerce_declared_part(role: str, value: Any) -> DeclaredInstrumentPart:
    if isinstance(value, DeclaredInstrumentPart):
        return value
    if isinstance(value, PartAssignment):
        if value.event_ids:
            raise InstrumentationContractError(
                f"rôle {role!r} : un PartAssignment avec event_ids ne décrit pas un rôle "
                "de layout ; déclarer instrument_key et transposition pour ce rôle"
            )
        if value.voices and tuple(_normalize_layout_role(v) for v in value.voices) != (role,):
            raise InstrumentationContractError(
                f"rôle {role!r} : les voices du PartAssignment fourni "
                f"({list(value.voices)!r}) contredisent le mapping rôle -> partie"
            )
        return DeclaredInstrumentPart(
            instrument_key=value.instrument_key,
            transposition_chromatic=value.transposition_chromatic,
            transposition_diatonic=value.transposition_diatonic,
            label=value.label,
            rationale=value.rationale,
        )
    if isinstance(value, Mapping):
        return DeclaredInstrumentPart.from_dict(value)
    raise InstrumentationContractError(
        f"rôle {role!r} : partie déclarée illisible {value!r} "
        "(DeclaredInstrumentPart, mapping ou PartAssignment attendu)"
    )


def _plain_entry(value: Any) -> Any:
    to_dict = getattr(value, "to_dict", None)
    if callable(to_dict):
        return _thaw_json(to_dict())
    return _thaw_json(value)


@dataclass(frozen=True)
class RoleRegisterConfrontation:
    """Un rôle enregistré confronté (ou non) à une partie documentée déclarée."""

    role: str
    recorded_key: int
    recorded_pitch_kind: str
    member: str = "inconnu"
    pitch_class: int | None = None
    interval: int | None = None
    four_voice_declared_range: tuple[int, int] | None = None
    in_declared_range: bool | None = None
    declared_part: DeclaredInstrumentPart | None = None
    transposition_relation: Mapping[str, Any] | None = None
    written_pitch: Mapping[str, Any] | None = None
    concert_pitch: Mapping[str, Any] | None = None
    written_label: str | None = None
    concert_label: str | None = None
    concert_spelling_status: str = "unknown"
    register_status: str = "unknown"
    register_detail: str | None = None
    documented_register: Mapping[str, Any] | None = None
    register_source: Mapping[str, Any] | None = None

    @property
    def instrument_key_declared(self) -> str | None:
        return None if self.declared_part is None else self.declared_part.instrument_key

    def to_dict(self) -> dict[str, Any]:
        return {
            "role": self.role,
            "recorded_key": self.recorded_key,
            "recorded_pitch_kind": self.recorded_pitch_kind,
            "member": self.member,
            "pitch_class": self.pitch_class,
            "interval": self.interval,
            "four_voice_declared_range": (
                list(self.four_voice_declared_range) if self.four_voice_declared_range is not None else None
            ),
            "in_declared_range": self.in_declared_range,
            "declared_part": None if self.declared_part is None else self.declared_part.to_dict(),
            "instrument_key_declared": self.instrument_key_declared,
            "transposition_relation": (
                None if self.transposition_relation is None else copy.deepcopy(dict(self.transposition_relation))
            ),
            "written_pitch": None if self.written_pitch is None else _thaw_json(self.written_pitch),
            "written_key": None if self.written_pitch is None else self.written_pitch.get("key"),
            "concert_pitch": None if self.concert_pitch is None else _thaw_json(self.concert_pitch),
            "concert_key": None if self.concert_pitch is None else self.concert_pitch.get("key"),
            "written_label": self.written_label,
            "concert_label": self.concert_label,
            "concert_spelling_status": self.concert_spelling_status,
            "register_status": self.register_status,
            "register_detail": self.register_detail,
            "documented_register": (
                None if self.documented_register is None else _thaw_json(self.documented_register)
            ),
            "register_source": None if self.register_source is None else _thaw_json(self.register_source),
            "playability": "unknown",
        }


@dataclass(frozen=True)
class FourVoiceRegisterConfrontation:
    """Rôles d'un layout enregistré confrontés aux registres documentés déclarés."""

    roles: tuple[RoleRegisterConfrontation, ...] = ()
    declared_parts: Mapping[str, DeclaredInstrumentPart] = field(default_factory=dict)
    recorded_pitch_kind: str = "written"
    layout_state: str | None = None
    layout_keys: tuple[int, ...] = ()
    missing_roles: tuple[str, ...] = ()
    extra_keys: tuple[Any, ...] = ()
    doublings: tuple[Any, ...] = ()
    has_crossing: bool | None = None
    crossing_pairs: tuple[Any, ...] = ()
    conflicts: tuple[dict[str, Any], ...] = ()
    limits: tuple[str, ...] = ()

    @property
    def status(self) -> str:
        return "confronted" if not self.conflicts else "confronted_with_conflicts"

    @property
    def ok(self) -> bool:
        return not self.conflicts

    @property
    def summary(self) -> dict[str, Any]:
        exceeding = [
            role.role
            for role in self.roles
            if role.register_status
            in (
                "below_documented_written_register",
                "above_documented_written_register",
                "below_documented_written_register_diatonic",
                "above_documented_written_register_diatonic",
            )
        ]
        return {
            "playability": "unknown",
            "recorded_pitch_kind": self.recorded_pitch_kind,
            "layout_state": self.layout_state,
            "role_count": len(self.roles),
            "declared_role_count": sum(1 for role in self.roles if role.declared_part is not None),
            "undeclared_role_count": sum(1 for role in self.roles if role.declared_part is None),
            "inside_documented_written_register": sum(
                1 for role in self.roles if role.register_status == "inside_documented_written_register"
            ),
            "exceeding_documented_register": len(exceeding),
            "exceeding_roles": exceeding,
            "unknown_register_status": sum(
                1 for role in self.roles if role.register_status == "unknown"
            ),
            "unknown_register_roles": [
                role.role for role in self.roles if role.register_status == "unknown"
            ],
            "unknown_concert_spelling": sum(
                1 for role in self.roles if role.concert_spelling_status == "unknown"
            ),
            "concert_not_midi_representable": sum(
                1
                for role in self.roles
                if role.concert_pitch is not None and not 0 <= int(role.concert_pitch.get("key", -1)) <= 127
            ),
            "documented_bounds_by_role": {
                role.role: (
                    None if role.documented_register is None else _thaw_json(role.documented_register)
                )
                for role in self.roles
            },
            "four_voice_declared_ranges_by_role": {
                role.role: (
                    list(role.four_voice_declared_range)
                    if role.four_voice_declared_range is not None
                    else None
                )
                for role in self.roles
            },
            "in_four_voice_declared_range_count": sum(
                1 for role in self.roles if role.in_declared_range is True
            ),
            "out_of_four_voice_declared_range_roles": [
                role.role for role in self.roles if role.in_declared_range is False
            ],
            "declared_part_without_voice_roles": [
                conflict.get("role")
                for conflict in self.conflicts
                if conflict.get("kind") == "declared_part_without_voice"
            ],
            "missing_roles": list(self.missing_roles),
            "extra_keys": [_plain_entry(entry) for entry in self.extra_keys],
            "extra_key_count": len(self.extra_keys),
        }

    def to_dict(self) -> dict[str, Any]:
        return {
            "status": self.status,
            "ok": self.ok,
            "recorded_pitch_kind": self.recorded_pitch_kind,
            "layout": {
                "state": self.layout_state,
                "keys": list(self.layout_keys),
                "missing_roles": list(self.missing_roles),
                "extra_keys": [_plain_entry(entry) for entry in self.extra_keys],
                "doublings": [_plain_entry(entry) for entry in self.doublings],
                "has_crossing": self.has_crossing,
                "crossing_pairs": [_plain_entry(entry) for entry in self.crossing_pairs],
            },
            "roles": [role.to_dict() for role in self.roles],
            "declared_parts": {
                role: part.to_dict() for role, part in self.declared_parts.items()
            },
            "conflicts": copy.deepcopy(list(self.conflicts)),
            "limits": list(self.limits),
            "summary": self.summary,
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


def _layout_voice_value(voice: Any, field_name: str) -> Any:
    if isinstance(voice, Mapping):
        return voice.get(field_name)
    return getattr(voice, field_name, None)


def _normalize_layout(layout: Any) -> dict[str, Any]:
    """Normalise un `FourVoiceLayout` (objet ou mapping `to_dict`) sans rien inventer."""
    if isinstance(layout, Mapping):
        raw_voices = layout.get("voices")
        state = layout.get("state")
        keys = layout.get("keys") or ()
        missing_roles = layout.get("missing_roles") or ()
        extra_keys = layout.get("extra_keys") or ()
        doublings = layout.get("doublings") or ()
        has_crossing = layout.get("has_crossing")
        crossing_pairs = layout.get("crossing_pairs") or ()
    else:
        raw_voices = getattr(layout, "voices", None)
        state = getattr(layout, "state", None)
        keys = getattr(layout, "keys", ()) or ()
        missing_roles = getattr(layout, "missing_roles", ()) or ()
        extra_keys = getattr(layout, "extra_keys", ()) or ()
        doublings = getattr(layout, "doublings", ()) or ()
        has_crossing = getattr(layout, "has_crossing", None)
        crossing_pairs = getattr(layout, "crossing_pairs", ()) or ()
    if not isinstance(raw_voices, (list, tuple)) or not raw_voices:
        raise InstrumentationContractError(
            "répartition enregistrée sans voix : FourVoiceLayout ou mapping avec voices attendu"
        )
    voices: list[dict[str, Any]] = []
    seen_roles: set[str] = set()
    for raw in raw_voices:
        role = _normalize_layout_role(_layout_voice_value(raw, "role"))
        if role in seen_roles:
            raise InstrumentationContractError(f"rôle {role!r} présent deux fois dans le layout")
        seen_roles.add(role)
        key = _layout_voice_value(raw, "key")
        if not _is_int(key) or not 0 <= int(key) <= 127:
            raise InstrumentationContractError(f"rôle {role!r} : touche enregistrée illisible {key!r}")
        key = int(key)
        declared_range = _layout_voice_value(raw, "declared_range")
        normalized_range: tuple[int, int] | None = None
        if declared_range is not None:
            if (
                not isinstance(declared_range, (list, tuple))
                or len(declared_range) != 2
                or not all(_is_int(bound) for bound in declared_range)
            ):
                raise InstrumentationContractError(
                    f"rôle {role!r} : borne déclarée four_voice illisible {declared_range!r}"
                )
            normalized_range = (int(declared_range[0]), int(declared_range[1]))
        in_declared_range = _layout_voice_value(raw, "in_declared_range")
        if in_declared_range is None and normalized_range is not None:
            in_declared_range = normalized_range[0] <= key <= normalized_range[1]
        elif in_declared_range is not None and not isinstance(in_declared_range, bool):
            raise InstrumentationContractError(
                f"rôle {role!r} : in_declared_range illisible {in_declared_range!r}"
            )
        member = _layout_voice_value(raw, "member")
        pitch_class = _layout_voice_value(raw, "pitch_class")
        interval = _layout_voice_value(raw, "interval")
        voices.append(
            {
                "role": role,
                "key": key,
                "member": member if isinstance(member, str) and member.strip() else "inconnu",
                "pitch_class": int(pitch_class) if _is_int(pitch_class) else key % 12,
                "interval": int(interval) if _is_int(interval) else None,
                "declared_range": normalized_range,
                "in_declared_range": in_declared_range,
            }
        )
    normalized_keys: list[int] = []
    for key in keys if isinstance(keys, (list, tuple)) else ():
        if not _is_int(key):
            raise InstrumentationContractError(f"touche de layout illisible : {key!r}")
        normalized_keys.append(int(key))
    return {
        "voices": voices,
        "state": str(state) if isinstance(state, str) and state.strip() else None,
        "keys": tuple(normalized_keys) or tuple(voice["key"] for voice in voices),
        "missing_roles": tuple(
            _normalize_layout_role(role) for role in missing_roles if isinstance(role, str) and role.strip()
        )
        if isinstance(missing_roles, (list, tuple))
        else (),
        "extra_keys": tuple(extra_keys) if isinstance(extra_keys, (list, tuple)) else (),
        "doublings": tuple(doublings) if isinstance(doublings, (list, tuple)) else (),
        "has_crossing": has_crossing if isinstance(has_crossing, bool) else None,
        "crossing_pairs": tuple(crossing_pairs) if isinstance(crossing_pairs, (list, tuple)) else (),
    }


def confront_four_voice_registers(
    layout: Any,
    role_parts: Mapping[str, Any] | None = None,
    *,
    recorded_pitch_kind: str = "written",
) -> FourVoiceRegisterConfrontation:
    """Confronte les rôles d'un layout enregistré aux registres documentés déclarés.

    `layout` est un `FourVoiceLayout` de `anamu.sonority.four_voice` (ou son
    mapping `to_dict()`). `role_parts` déclare explicitement, rôle par rôle,
    la partie documentée reçue : `DeclaredInstrumentPart`, mapping
    (`instrument_key`, `transposition_chromatic`/`transposition_diatonic` ou
    `transposition: {chromatic, diatonic}`) ou `PartAssignment` dont la
    clé et la relation sont reprises. Les rôles du layout sont ceux de
    `four_voice` (`basse`, `tenor`, `alto`, `soprano` ; `bass` est lu
    `basse`).

    `recorded_pitch_kind` déclare la nature des touches du layout, que le
    layout ne code pas lui-même : `"written"` (défaut) lit la touche
    enregistrée comme hauteur écrite confrontée au registre documenté, la
    hauteur de concert étant projetée par la relation déclarée ;
    `"concert"` lit une touche sonnante et récupère l'écrit avant
    confrontation (`recover_written_pitch`, convention de
    `instrumental_distribution`).

    Pour chaque rôle couvert, le résultat donne le statut
    `inside/below/above_documented_written_register` de la touche (écrite),
    la hauteur de concert par la relation, et la provenance du registre
    (`documented_register`/`register_source` de la table Brooks via
    IntMus 12a, réutilisés tels quels). Un rôle sans partie déclarée ou
    une clé non documentée produit un statut `unknown` explicite, jamais
    une tessiture supposée. Le layout ne porte aucune graphie : le
    diatonique reste inconnu et le contrôle diatonique est sauté par
    note. Les bornes SATB de `four_voice` (`in_declared_range`, bloc
    `four_voice_declared_ranges_by_role` du résumé) restent distinctes
    des bornes instrumentales documentées (`documented_bounds_by_role`),
    sans fusion. La jouabilité reste `unknown` dans tous les cas.

    Erreurs structurelles (layout sans voix, rôle ou touche illisible,
    `instrument_key` vide, transposition non entière, `recorded_pitch_kind`
    inconnu) : `InstrumentationContractError`, rien n'est produit. Les
    conflits musicaux (rôle non déclaré, clé non documentée, dépassement
    du registre documenté, partie déclarée sans voix dans le layout) sont
    listés dans `conflicts`, jamais rejetés ni corrigés en silence. Le
    layout, ses rôles manquants, ses touches excédentes et ses doublures
    sont conservés tels quels dans le résultat.
    """
    # import paresseux : anamu ne depend pas de anamu_analysis a l'import
    # (meme convention que instrumental_distribution ci-dessus).
    from anamu_analysis.instrument_transposition import (
        confront_part_register,
        documented_register,
        recover_written_pitch,
        transposition as declared_transposition,
    )
    from anamu_analysis.pitch_coordinates import pitch_coordinates

    if recorded_pitch_kind not in ("written", "concert"):
        raise InstrumentationContractError(
            f"recorded_pitch_kind illisible {recorded_pitch_kind!r} : 'written' ou 'concert' attendu"
        )
    context = _normalize_layout(layout)
    voices: list[dict[str, Any]] = context["voices"]

    declared: dict[str, DeclaredInstrumentPart] = {}
    if role_parts is not None:
        if not isinstance(role_parts, Mapping):
            raise InstrumentationContractError("mapping rôle -> partie déclarée attendu")
        for raw_role, raw_part in role_parts.items():
            role = _normalize_layout_role(raw_role)
            if role in declared:
                raise InstrumentationContractError(f"rôle {role!r} déclaré deux fois")
            declared[role] = _coerce_declared_part(role, raw_part)

    conflicts: list[dict[str, Any]] = []
    voice_roles = {voice["role"] for voice in voices}
    for role, part in declared.items():
        if role not in voice_roles:
            conflicts.append({
                "kind": "declared_part_without_voice",
                "role": role,
                "instrument_key": part.instrument_key,
                "detail": "partie déclarée pour un rôle absent du layout enregistré : aucune voix confrontée",
            })

    limits: list[str] = [
        "layout enregistré inchangé ; rôles manquants, touches excédentes et doublures conservés tels quels",
        f"touches enregistrées lues comme hauteurs {recorded_pitch_kind} (déclarées par recorded_pitch_kind) ; "
        "aucun instrument, aucune transposition ni aucun registre inférés d'un programme MIDI, d'un nom de piste ou d'une clef",
        "registres écrits documentés Brooks via IntMus 12a (confront_part_register/documented_register) : "
        "tessiture de référence, extensions non encodées ; à l'intérieur des bornes ne prouve ni jouabilité, ni confort, ni doigté, ni timbre",
        "jouabilité inconnue dans tous les cas ; dépassements signalés par rôle, jamais rejetés ni corrigés",
        "graphie inconnue conservée : le layout ne porte aucune graphie, le diatonique reste inconnu "
        "et le contrôle diatonique du registre est sauté par note ; aucune enharmonie n'est choisie",
        "bornes SATB déclarées de four_voice (in_declared_range) et bornes instrumentales documentées "
        "gardées dans des blocs distincts du résumé, jamais fusionnées",
    ]
    if context["extra_keys"]:
        limits.append(
            "touches excédentes du layout conservées dans extra_keys : sans rôle, elles ne sont confrontées à aucune partie"
        )

    roles: list[RoleRegisterConfrontation] = []
    for voice in voices:
        role: str = voice["role"]
        recorded_key: int = voice["key"]
        part = declared.get(role)
        shared: dict[str, Any] = {
            "role": role,
            "recorded_key": recorded_key,
            "recorded_pitch_kind": recorded_pitch_kind,
            "member": voice["member"],
            "pitch_class": voice["pitch_class"],
            "interval": voice["interval"],
            "four_voice_declared_range": voice["declared_range"],
            "in_declared_range": voice["in_declared_range"],
        }
        if part is None:
            conflicts.append({
                "kind": "undeclared_role",
                "role": role,
                "recorded_key": recorded_key,
                "detail": "aucune partie documentée déclarée pour ce rôle : registre unknown, aucune borne supposée",
            })
            roles.append(
                RoleRegisterConfrontation(
                    **shared,
                    register_status="unknown",
                    register_detail="aucune partie déclarée pour ce rôle : registre unknown, aucune borne supposée",
                )
            )
            continue

        relation = declared_transposition(
            part.transposition_chromatic,
            part.transposition_diatonic,
            origin="declared_by_caller",
            declaration_id=role,
        )
        if recorded_pitch_kind == "written":
            written = pitch_coordinates(None, recorded_key)
        else:
            written = recover_written_pitch(pitch_coordinates(None, recorded_key), relation)
        documented = documented_register(part.instrument_key)
        if documented is None:
            conflicts.append({
                "kind": "undocumented_instrument_key",
                "role": role,
                "instrument_key": part.instrument_key,
                "detail": "aucune borne écrite documentée pour la clé déclarée : registre unknown, aucune borne inventée",
            })
        report = confront_part_register(
            [{"note_id": role, "written_pitch": written}], part.instrument_key, relation
        )
        row = (report.get("notes") or [{}])[0]
        status = str(row.get("register_status") or "unknown")
        roles.append(
            RoleRegisterConfrontation(
                **shared,
                declared_part=part,
                transposition_relation=_thaw_json(relation),
                written_pitch=_thaw_json(row.get("written_pitch") or written),
                concert_pitch=_thaw_json(row.get("concert_pitch")),
                written_label=row.get("written_label"),
                concert_label=row.get("concert_label"),
                concert_spelling_status=str(row.get("concert_spelling_status") or "unknown"),
                register_status=status,
                register_detail=row.get("register_detail"),
                documented_register=_thaw_json(documented),
                register_source=_thaw_json(report.get("register_source")),
            )
        )
        if status in (
            "below_documented_written_register",
            "above_documented_written_register",
            "below_documented_written_register_diatonic",
            "above_documented_written_register_diatonic",
        ):
            conflicts.append({
                "kind": "register_exceeding",
                "role": role,
                "instrument_key": part.instrument_key,
                "recorded_key": recorded_key,
                "written_pitch": _thaw_json(row.get("written_pitch")),
                "written_label": row.get("written_label"),
                "concert_pitch": _thaw_json(row.get("concert_pitch")),
                "register_status": status,
                "detail": row.get("register_detail"),
            })
        if row.get("concert_midi_representable") is False:
            conflicts.append({
                "kind": "concert_not_midi_representable",
                "role": role,
                "instrument_key": part.instrument_key,
                "detail": "hauteur de concert projetée hors 0..127",
            })

    return FourVoiceRegisterConfrontation(
        roles=tuple(roles),
        declared_parts=dict(declared),
        recorded_pitch_kind=recorded_pitch_kind,
        layout_state=context["state"],
        layout_keys=tuple(context["keys"]),
        missing_roles=tuple(context["missing_roles"]),
        extra_keys=tuple(context["extra_keys"]),
        doublings=tuple(context["doublings"]),
        has_crossing=context["has_crossing"],
        crossing_pairs=tuple(context["crossing_pairs"]),
        conflicts=tuple(conflicts),
        limits=tuple(limits),
    )


__all__ = [
    "DISTRIBUTION_KEY",
    "DeclaredInstrumentPart",
    "FourVoiceRegisterConfrontation",
    "InstrumentationContractError",
    "InstrumentalDistributionOutcome",
    "PartAssignment",
    "PartDistribution",
    "RoleRegisterConfrontation",
    "confront_four_voice_registers",
    "instrumental_distribution",
]
