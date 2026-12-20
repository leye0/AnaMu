"""Pont applicatif : analyse de cadences dans un MusicalDocument (contrat C08).

Lit la progression harmonique du `payload` generique sous la cle `harmony`
(schema `harmony_payload` : events, key, phrase_end_indices), produit
l'analyse du domaine (cadences, demi-cadences, arrivees evitees, profil de
cloture) et l'ecrit sous `cadence_analysis` a la racine du meme `payload`.
Les cles `HARMONY_KEY` et `ANALYSIS_KEY` sont employees telles quelles, et
`analyze_payload` / `attach_analysis` de `domains/harmony/phrase.py` sont
reutilises sans duplication. Le contrat C08 (`MusicalDocument`, `Store`)
n'est ni modifie ni etendu : l'analyse voyage dans le payload JSON persiste
par le `Store` existant.
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from typing import Any

from anamu.application.errors import ContractError
from anamu.application.model import MusicalDocument
from anamu.domains.harmony.phrase import (
    ANALYSIS_KEY,
    HARMONY_KEY,
    ProgressionAnalysis,
    analyze_payload,
    attach_analysis,
)


class HarmonyPayloadInvalid(ContractError):
    """Cle `harmony` presente mais non analysable ; rien n'est fabrique."""

    code = "harmony_payload_invalid"


def harmony_section(document: MusicalDocument) -> Mapping[str, Any] | None:
    """Section `harmony` exploitable du document, ou None si absente.

    Exploitable : cle `harmony` presente, objet, avec une liste `events`
    non vide. Sinon None : aucune analyse ne peut etre tiree du document.
    """
    section = document.payload.get(HARMONY_KEY)
    if not isinstance(section, Mapping):
        return None
    events = section.get("events")
    if isinstance(events, str) or not isinstance(events, Sequence) or not events:
        return None
    return section


def analyze_document(document: MusicalDocument) -> ProgressionAnalysis:
    """Analyse la progression `harmony` du document via le domaine.

    Leve `HarmonyPayloadInvalid` (sous-classe de `ContractError`) si la cle
    `harmony` est absente ou non exploitable, ou si son contenu n'est pas
    analysable ; aucun `cadence_analysis` n'est fabrique dans ces cas.
    """
    section = harmony_section(document)
    if section is None:
        raise HarmonyPayloadInvalid(
            f"document sans cle {HARMONY_KEY} exploitable",
            details={"document_id": document.document_id, "key": HARMONY_KEY},
        )
    try:
        return analyze_payload(section)
    except (KeyError, TypeError, ValueError) as exc:
        raise HarmonyPayloadInvalid(
            f"payload {HARMONY_KEY} non analysable: {exc}",
            details={"document_id": document.document_id, "key": HARMONY_KEY},
        ) from exc


def annotate_cadence_analysis(document: MusicalDocument) -> MusicalDocument:
    """Renvoie le document dont le payload porte `cadence_analysis`.

    Sans cle `harmony` exploitable, le document est rendu strictement
    inchange : aucun `cadence_analysis` n'est fabrique a partir de rien. Une
    cle `harmony` presente mais non analysable leve `HarmonyPayloadInvalid`.
    `harmony` reste intact ; re-analyser un document deja annote remplace
    `cadence_analysis` a l'identique (analyse deterministe).
    """
    if harmony_section(document) is None:
        return document
    analysis = analyze_document(document)
    merged = attach_analysis(dict(document.payload), analysis)
    return MusicalDocument(payload=merged, schema_version=document.schema_version)


def read_cadence_analysis(document: MusicalDocument) -> ProgressionAnalysis | None:
    """Lit `cadence_analysis` du payload, ou None si absent/non objet.

    La relecture `ProgressionAnalysis.from_dict` restitue les memes cadences,
    sous-types et forces de cloture que l'analyse directe de la progression.
    """
    data = document.payload.get(ANALYSIS_KEY)
    if not isinstance(data, Mapping):
        return None
    return ProgressionAnalysis.from_dict(data)


__all__ = [
    "ANALYSIS_KEY",
    "HARMONY_KEY",
    "HarmonyPayloadInvalid",
    "analyze_document",
    "annotate_cadence_analysis",
    "harmony_section",
    "read_cadence_analysis",
]