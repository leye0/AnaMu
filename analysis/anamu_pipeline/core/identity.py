"""Identites stables, portees et provenance — contrat C01 (modele, representation, IO).

Chaque evenement musical emporte une identite stable, une portee (voix/partie/
groupe) explicite et sa provenance (source, convertisseur, identite source).
Le contrat est consommable par C02 (raisonnement) et C08 (transaction) sans
importer les modules internes du modele.
"""

from __future__ import annotations

import hashlib
from dataclasses import dataclass
from enum import Enum

ID_MAX = 64
TEXT_MAX = 512


class ScopeKind(str, Enum):
    """Nature d'une portee. Une portee globale est explicite (GLOBAL)."""

    GLOBAL = "global"
    VOICE = "voice"
    PART = "part"
    GROUP = "group"
    LAYER = "layer"


def _check_text(value: str, name: str, limit: int) -> None:
    if not isinstance(value, str):
        raise TypeError(f"{name} doit etre une chaine")
    if len(value) > limit:
        raise ValueError(f"{name} trop long (max {limit})")


@dataclass(frozen=True, slots=True)
class Scope:
    """Portee d'un evenement ou d'un Span : voix, partie, groupe ou couche.

    ``Scope.global_()`` est la portee globale explicite ; jamais implicite
    par omission de metadonnee.
    """

    kind: ScopeKind
    name: str = ""

    def __post_init__(self) -> None:
        if not isinstance(self.kind, ScopeKind):
            try:
                object.__setattr__(self, "kind", ScopeKind(self.kind))
            except (ValueError, TypeError) as exc:
                raise ValueError(f"kind de portee invalide: {self.kind!r}") from exc
        _check_text(self.name, "scope.name", TEXT_MAX)
        if self.kind is not ScopeKind.GLOBAL and not self.name:
            raise ValueError("une portee non globale doit porter un nom")

    @classmethod
    def global_(cls) -> Scope:
        return cls(ScopeKind.GLOBAL, "*")

    @classmethod
    def voice(cls, name: str) -> Scope:
        return cls(ScopeKind.VOICE, str(name))

    @classmethod
    def part(cls, name: str) -> Scope:
        return cls(ScopeKind.PART, str(name))

    @classmethod
    def group(cls, name: str) -> Scope:
        return cls(ScopeKind.GROUP, str(name))

    @property
    def is_global(self) -> bool:
        return self.kind is ScopeKind.GLOBAL

    def __str__(self) -> str:
        return f"{self.kind.value}:{self.name}"


GLOBAL_SCOPE = Scope.global_()


@dataclass(frozen=True, slots=True)
class EventId:
    """Identite stable et opaque d'un evenement musical.

    - ``EventId.make(namespace, index)`` : deterministic (reproductible a lecture
      identique), utilise par les lecteurs.
    - ``EventId.from_text(text)`` : derive par empreinte SHA-256 d'une reference
      source canonique.
    """

    value: str

    def __post_init__(self) -> None:
        _check_text(self.value, "EventId.value", ID_MAX)
        if not self.value:
            raise ValueError("EventId ne peut pas etre vide")

    @classmethod
    def make(cls, namespace: str, index: int) -> EventId:
        _check_text(namespace, "namespace", TEXT_MAX)
        if not isinstance(index, int) or index < 0:
            raise ValueError(f"index invalide: {index!r}")
        raw = f"{namespace}#{index}"
        digest = hashlib.sha256(raw.encode("utf-8")).hexdigest()[: ID_MAX - len(namespace) - 1]
        return cls(f"{namespace}-{digest}")

    @classmethod
    def from_text(cls, text: str) -> EventId:
        _check_text(text, "text", TEXT_MAX)
        digest = hashlib.sha256(text.encode("utf-8")).hexdigest()[:ID_MAX]
        return cls(digest)

    def __str__(self) -> str:
        return self.value


@dataclass(frozen=True, slots=True)
class SourceProvenance:
    """Provenance d'un evenement : d'ou il vient et qui l'a converti."""

    source_ref: str = ""
    converter: str = ""
    original_id: str = ""

    def __post_init__(self) -> None:
        _check_text(self.source_ref, "source_ref", TEXT_MAX)
        _check_text(self.converter, "converter", TEXT_MAX)
        _check_text(self.original_id, "original_id", ID_MAX)

    @property
    def is_empty(self) -> bool:
        return not (self.source_ref or self.converter or self.original_id)


def new_event_id() -> EventId:
    """Identite aleatoire pour creation interactive (pas de round-trip)."""
    import uuid

    return EventId(uuid.uuid4().hex[:ID_MAX])