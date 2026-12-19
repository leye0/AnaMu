"""Import/export historique vers le document canonique — pertes declarees (ADR-09).

Le moteur historique (`engine.py`, `detectors.py`) et ses lecteurs ne sont pas
presents dans ce workspace (voir `summary_of_existing_project.md`) : ce module
definit donc le **contrat d'adaptation** de la couche d'evenements legacies la
plus ancienne du projet (dictionnaires `pitch/start/dur/voice`) vers le
`MusicalDocument` canonique, et l'inverse. Chaque champ non representable est
declare comme perte ; rien n'est infere silencieusement.

Regles reprises d'architecture.md :
- temps en fractions exactes, horloge explicite, pas d'alignement arbitraire ;
- jamais de voix ou de graphie inferee du seul canal MIDI ;
- import/export avec pertes declarees, identites stables ou derivees.
"""

from __future__ import annotations

from collections.abc import Iterable, Mapping, Sequence
from dataclasses import dataclass
from fractions import Fraction
from typing import Any

from anamu.application.errors import ValidationFailed
from anamu.application.ids import new_id
from anamu.application.model import MusicalDocument

DEFAULT_TICKS_PER_QUARTER = 480
DEFAULT_CLOCK = "score-qn"

#: champs historiques lus a l'import et non transfers tels quels
KNOWN_LEGACY_FIELDS = ("id", "pitch", "start", "dur", "duration", "voice", "velocity", "channel", "clock_id")


@dataclass(frozen=True, slots=True)
class Perte:
    """Champ ou information non conserve par la conversion."""

    champ: str
    raison: str
    cible: str = ""

    def to_dict(self) -> dict[str, str]:
        return {"champ": self.champ, "raison": self.raison, "cible": self.cible}


@dataclass(frozen=True, slots=True)
class Rejet:
    """Entree refusee (invalide) : pas d'evenement produit."""

    index: int
    raison: str
    valeur: Any = None

    def to_dict(self) -> dict[str, Any]:
        return {"index": self.index, "raison": self.raison, "valeur": self.valeur}


@dataclass(frozen=True, slots=True)
class RapportConversion:
    sens: str
    source: str
    entrees: int
    produits: int
    pertes: tuple[Perte, ...] = ()
    rejets: tuple[Rejet, ...] = ()
    horloge: str = DEFAULT_CLOCK
    ticks_par_noire: int = DEFAULT_TICKS_PER_QUARTER
    exact: bool = True

    @property
    def pertes_declarees(self) -> bool:
        return bool(self.pertes)

    def to_dict(self) -> dict[str, Any]:
        return {
            "sens": self.sens,
            "source": self.source,
            "entrees": self.entrees,
            "produits": self.produits,
            "pertes": [p.to_dict() for p in self.pertes],
            "rejets": [r.to_dict() for r in self.rejets],
            "horloge": self.horloge,
            "ticks_par_noire": self.ticks_par_noire,
            "exact": self.exact,
            "pertes_declarees": self.pertes_declarees,
        }


def to_exact(value: Any, ticks_par_noire: int = DEFAULT_TICKS_PER_QUARTER) -> tuple[Fraction, bool]:
    """Convertit un temps legacy (float ou tick) en fraction exacte.

    Retourne (valeur, exact) ; `exact` est faux quand la conversion a du
    arrondir (float -> fraction). L'alignement sur la grille de ticks est
    verifie separement a l'import et declare comme perte s'il n'est pas trivial.
    """
    if isinstance(value, Fraction):
        return value, True
    if isinstance(value, int):
        return Fraction(value, 1), True
    if isinstance(value, (list, tuple)) and len(value) == 2:
        return Fraction(int(value[0]), int(value[1])), True
    if isinstance(value, float):
        fraction = Fraction(value).limit_denominator(ticks_par_noire * 16)
        exact = abs(float(fraction) - value) < 1e-9
        return fraction, exact
    if isinstance(value, str):
        num, _, den = value.partition("/")
        if not den:
            raise ValidationFailed(f"temps illisible: {value!r}")
        return Fraction(int(num), int(den)), True
    raise ValidationFailed(f"temps de type inconnu: {value!r}")


def import_legacy(
    events: Sequence[Mapping[str, Any]] | Iterable[Mapping[str, Any]],
    *,
    source: str = "",
    document_id: str = "",
    horloge: str = DEFAULT_CLOCK,
    ticks_par_noire: int = DEFAULT_TICKS_PER_QUARTER,
    meta: Mapping[str, Any] | None = None,
) -> tuple[MusicalDocument, RapportConversion]:
    """Importe des evenements legacies vers un document canonique.

    Pertes declarees : canal MIDI non converti en voix, metadonnees de tempo/
    mesure non representables dans la couche evenements, champs inconnus.
    Rejets : entrees structurellement invalides (hauteur ou duree illisible).
    """
    entries = list(events)
    pertes: dict[str, Perte] = {}
    rejets: list[Rejet] = []
    produced: list[dict[str, Any]] = []
    exact = True

    for index, raw in enumerate(entries):
        if not isinstance(raw, Mapping):
            rejets.append(Rejet(index=index, raison="evenement non structure", valeur=raw))
            continue

        pitch = raw.get("pitch")
        if not isinstance(pitch, int) or isinstance(pitch, bool) or not 0 <= pitch <= 127:
            rejets.append(Rejet(index=index, raison="hauteur invalide", valeur=pitch))
            continue

        try:
            start, start_exact = to_exact(raw.get("start", 0), ticks_par_noire)
            duration, dur_exact = to_exact(raw.get("duration", raw.get("dur", 0)), ticks_par_noire)
        except ValidationFailed as exc:
            rejets.append(Rejet(index=index, raison=str(exc), valeur=raw.get("start")))
            continue
        on_grid = (start * ticks_par_noire).denominator == 1 and (
            duration * ticks_par_noire
        ).denominator == 1
        exact = exact and start_exact and dur_exact and on_grid
        if not start_exact or not dur_exact:
            pertes["arrondi_temps"] = Perte(
                champ="start/duration",
                raison="valeur non representable exactement : arrondi a la fraction la plus proche",
                cible="evenement",
            )
        elif not on_grid:
            pertes["hors_grille"] = Perte(
                champ="start/duration",
                raison=f"hors grille de {ticks_par_noire} ticks/noire : conserve comme fraction exacte, "
                "alignement declare non trivial",
                cible="evenement",
            )

        if start < 0 or duration < 0:
            rejets.append(Rejet(index=index, raison="temps negatif", valeur=[str(start), str(duration)]))
            continue

        event_id = str(raw.get("id") or "")
        if event_id:
            identite_declaree = False
        else:
            event_id = new_id("command")
            identite_declaree = True
            pertes["identite_source"] = Perte(
                champ="id",
                raison="identite source absente : identifiant genere, derived_from conserve",
                cible="evenement",
            )

        voice = raw.get("voice")
        if voice in (None, ""):
            if "channel" in raw:
                pertes["voix_non_inferee"] = Perte(
                    champ="voice",
                    raison="voix non inferee du canal MIDI (interdit par architecture.md)",
                    cible="evenement",
                )
            voice = "unattributed"

        event: dict[str, Any] = {
            "id": event_id,
            "pitch": pitch,
            "start": [start.numerator, start.denominator],
            "duration": [duration.numerator, duration.denominator],
            "voice": str(voice),
            "clock_id": str(raw.get("clock_id") or horloge),
            "source": source or "legacy",
        }
        if "velocity" in raw and isinstance(raw["velocity"], int):
            event["velocity"] = int(raw["velocity"])
        if "channel" in raw:
            event["source_channel"] = int(raw["channel"]) if isinstance(raw["channel"], int) else raw["channel"]
        if identite_declaree:
            event["derived_from"] = f"legacy[{index}]"
        for key in raw:
            if key not in KNOWN_LEGACY_FIELDS:
                pertes[f"champ_inconnu:{key}"] = Perte(
                    champ=str(key),
                    raison="champ legacy non represente dans le document canonique",
                    cible="evenement",
                )
        produced.append(event)

    meta = dict(meta or {})
    if meta:
        pertes["meta"] = Perte(
            champ=",".join(sorted(meta)),
            raison="metadonnees (tempo, mesure, systeme) non representables dans la couche evenements : TimeMap requis",
            cible="document",
        )

    payload: dict[str, Any] = {
        "document_id": document_id or new_id("command"),
        "events": produced,
        "clock_id": horloge,
        "ticks_per_quarter": ticks_par_noire,
        "provenance": {"format": "legacy-events", "source": source},
    }
    if meta:
        payload["meta_unmapped"] = dict(meta)

    report = RapportConversion(
        sens="import",
        source=source or "legacy",
        entrees=len(entries),
        produits=len(produced),
        pertes=tuple(pertes[k] for k in sorted(pertes)),
        rejets=tuple(rejets),
        horloge=horloge,
        ticks_par_noire=ticks_par_noire,
        exact=exact,
    )
    return MusicalDocument(payload=payload), report


def export_legacy(
    document: MusicalDocument | None,
) -> tuple[list[dict[str, Any]], RapportConversion]:
    """Exporte un document canonique vers la forme legacy la plus ancienne.

    Pertes declarees : champs canoniques non representables dans cette forme
    (horloge, provenance, derived_from, champs ajoutes par les domaines).
    """
    pertes: dict[str, Perte] = {}
    events: list[dict[str, Any]] = []
    entries = 0
    if document is None:
        pertes["document"] = Perte(champ="document", raison="document absent : export vide", cible="")
        entries = 0
    else:
        raw_events = document.payload.get("events") or ()
        entries = len(raw_events)
        for raw in raw_events:
            if not isinstance(raw, Mapping):
                pertes["evenement_invalide"] = Perte(
                    champ="events", raison="evenement non structure non exporte", cible="legacy"
                )
                continue
            try:
                start, _ = to_exact(raw.get("start", [0, 1]))
                duration, _ = to_exact(raw.get("duration", [0, 1]))
            except ValidationFailed as exc:
                pertes[f"temps:{raw.get('id')}"] = Perte(
                    champ="start/duration", raison=str(exc), cible="legacy"
                )
                continue
            item: dict[str, Any] = {
                "id": str(raw.get("id", "")),
                "pitch": int(raw.get("pitch", 0)),
                "start": float(start),
                "dur": float(duration),
                "voice": str(raw.get("voice", "")),
            }
            if "velocity" in raw:
                item["velocity"] = raw["velocity"]
            for key in raw:
                if key not in ("id", "pitch", "start", "duration", "voice", "velocity", "clock_id", "source",
                               "source_channel", "derived_from"):
                    pertes[f"champ:{key}"] = Perte(
                        champ=str(key),
                        raison="champ canonique non representable dans la forme legacy",
                        cible="legacy",
                    )
            for key in ("clock_id", "source", "source_channel", "derived_from"):
                if key in raw:
                    pertes[f"champ:{key}"] = Perte(
                        champ=key,
                        raison="champ canonique non representable dans la forme legacy",
                        cible="legacy",
                    )
            events.append(item)

    report = RapportConversion(
        sens="export",
        source=document.document_id if document else "",
        entrees=entries,
        produits=len(events),
        pertes=tuple(pertes[k] for k in sorted(pertes)),
        rejets=(),
        exact=True,
    )
    return events, report


__all__ = [
    "DEFAULT_CLOCK",
    "DEFAULT_TICKS_PER_QUARTER",
    "KNOWN_LEGACY_FIELDS",
    "Perte",
    "RapportConversion",
    "Rejet",
    "export_legacy",
    "import_legacy",
    "to_exact",
]