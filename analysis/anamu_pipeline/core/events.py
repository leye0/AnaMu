"""Evenements symboliques purs du modele musical.

Aucune dependance tierce. Tous les evenements sont immuables.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Union

from anamu_pipeline.core.identity import GLOBAL_SCOPE, EventId, Scope, SourceProvenance

PITCH_MIN = 0
PITCH_MAX = 127
VELOCITY_MIN = 1
VELOCITY_MAX = 127
CONTROLLER_MIN = 0
CONTROLLER_MAX = 127
VALUE_MIN = 0
VALUE_MAX = 127


def _check_int(name: str, value: int, lo: int, hi: int) -> None:
    if not isinstance(value, int) or isinstance(value, bool):
        raise TypeError(f"{name} doit etre un int, recu {type(value).__name__}")
    if value < lo or value > hi:
        raise ValueError(f"{name} doit etre dans [{lo}, {hi}], recu {value}")


def _check_tick(name: str, value: int) -> None:
    if not isinstance(value, int) or isinstance(value, bool):
        raise TypeError(f"{name} doit etre un int, recu {type(value).__name__}")
    if value < 0:
        raise ValueError(f"{name} doit etre >= 0, recu {value}")


def _check_identity(event_id: object, scope: object, provenance: object) -> None:
    if event_id is not None and not isinstance(event_id, (str, EventId)):
        raise TypeError("event_id doit etre une str ou EventId")
    if not isinstance(scope, Scope):
        raise TypeError("scope doit etre une Scope")
    if provenance is not None and not isinstance(provenance, SourceProvenance):
        raise TypeError("provenance doit etre une SourceProvenance")


def _id_str(event_id: str | EventId | None) -> str:
    return "" if event_id is None else str(event_id)


@dataclass(frozen=True, slots=True)
class Note:
    """Note MIDI symbolique (pitch, velocite, position et duree en ticks).

    Porte en plus du contenu musical : identite stable, portee (voix/partie)
    et provenance — contrat C01.
    """

    pitch: int
    velocity: int
    start_tick: int
    duration_ticks: int
    channel: int = 0
    event_id: str = ""
    scope: Scope = GLOBAL_SCOPE
    provenance: SourceProvenance | None = field(default=None)

    def __post_init__(self) -> None:
        _check_int("pitch", self.pitch, PITCH_MIN, PITCH_MAX)
        _check_int("velocity", self.velocity, VELOCITY_MIN, VELOCITY_MAX)
        _check_tick("start_tick", self.start_tick)
        _check_int("duration_ticks", self.duration_ticks, 1, 2**31 - 1)
        _check_int("channel", self.channel, 0, 15)
        _check_identity(self.event_id, self.scope, self.provenance)

    @property
    def end_tick(self) -> int:
        return self.start_tick + self.duration_ticks

    @property
    def eid(self) -> str:
        """Identite stable (chaine vide si non assignee)."""
        return self.event_id


@dataclass(frozen=True, slots=True)
class ControlChange:
    """Change de controle MIDI (CC)."""

    controller: int
    value: int
    tick: int
    channel: int = 0

    def __post_init__(self) -> None:
        _check_int("controller", self.controller, CONTROLLER_MIN, CONTROLLER_MAX)
        _check_int("value", self.value, VALUE_MIN, VALUE_MAX)
        _check_tick("tick", self.tick)
        _check_int("channel", self.channel, 0, 15)


@dataclass(frozen=True, slots=True)
class TimeSignatureEvent:
    """Signature temporelle (mesure) a un tick donne."""

    tick: int
    numerator: int
    denominator: int

    def __post_init__(self) -> None:
        _check_tick("tick", self.tick)
        _check_int("numerator", self.numerator, 1, 32)
        if self.denominator not in (1, 2, 4, 8, 16, 32):
            raise ValueError(f"denominator doit etre une puissance de 2 dans [1, 32], recu {self.denominator}")


@dataclass(frozen=True, slots=True)
class KeySignatureEvent:
    """Signature tonale (armure) a un tick donne."""

    tick: int
    sharps: int  # -7 (7 bemols) .. +7 (dieses)
    mode: str = "major"  # "major" | "minor"

    def __post_init__(self) -> None:
        _check_tick("tick", self.tick)
        _check_int("sharps", self.sharps, -7, 7)
        if self.mode not in ("major", "minor"):
            raise ValueError(f"mode doit etre 'major' ou 'minor', recu {self.mode!r}")


@dataclass(frozen=True, slots=True)
class Marker:
    """Marqueur de position (repere de forme)."""

    tick: int
    text: str

    def __post_init__(self) -> None:
        _check_tick("tick", self.tick)
        if not isinstance(self.text, str):
            raise TypeError("text doit etre une chaine")
        if len(self.text) > 512:
            raise ValueError("text trop long (max 512)")


Event = Union[Note, ControlChange, TimeSignatureEvent, KeySignatureEvent, Marker]

EVENT_TYPES = (Note, ControlChange, TimeSignatureEvent, KeySignatureEvent, Marker)


def event_tick(event: Event) -> int:
    """Retourne le tick de depart de l'evenement."""
    if isinstance(event, Note):
        return event.start_tick
    return event.tick
