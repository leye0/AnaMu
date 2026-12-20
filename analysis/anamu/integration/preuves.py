"""Preuves communes des parcours transversaux (C09).

Primitives examinables, jamais auto-attribuees : chaque verification porte une
entree, un resultat et des details rejetables. Les statuts des criteres du goal
distinguent explicitement `demontré` / `partiel` / `non démontré` / `bloqué` :
aucune couverture n'est presumee par un parcours unique (architecture.md : « un
scenario unique ne suffit pas pour declarer toute la matiere couverte »).
"""

from __future__ import annotations

import json
import time
from collections.abc import Iterable, Mapping, Sequence
from dataclasses import dataclass, field
from enum import Enum
from typing import Any

from anamu.application.model import (
    MusicalDocument,
    Patch,
    Revision,
    RunResult,
    RunStatus,
    Termination,
)
from anamu.integration.adaptateurs import RapportConversion
from anamu.integration.parcours import verifier_verrous


class Statut(str, Enum):
    DEMONTRÉ = "demontré"
    PARTIEL = "partiel"
    NON_DEMONTRÉ = "non démontré"
    BLOQUÉ = "bloqué"


#: champs portes par la conversion sous un autre nom (pas une perte)
RENOMMAGES = {"dur": "duration", "channel": "source_channel"}


class Resultat(str, Enum):
    PASS = "pass"
    FAIL = "fail"


@dataclass(frozen=True, slots=True)
class Verification:
    identifiant: str
    intitule: str
    resultat: Resultat
    details: Mapping[str, Any] = field(default_factory=dict)

    def to_dict(self) -> dict[str, Any]:
        return {
            "id": self.identifiant,
            "intitule": self.intitule,
            "resultat": self.resultat.value,
            "details": dict(self.details),
        }


@dataclass(frozen=True, slots=True)
class ContreCas:
    identifiant: str
    intitule: str
    attendu: str
    observe: str
    conforme: bool
    details: Mapping[str, Any] = field(default_factory=dict)

    def to_dict(self) -> dict[str, Any]:
        return {
            "id": self.identifiant,
            "intitule": self.intitule,
            "attendu": self.attendu,
            "observe": self.observe,
            "conforme": self.conforme,
            "details": dict(self.details),
        }


# --------------------------------------------------------------------------- #
# Verifications
# --------------------------------------------------------------------------- #


def verifier_identites(
    avant: Mapping[str, Any],
    apres: Mapping[str, Any],
    *,
    crees: Iterable[str] = (),
) -> Verification:
    """Les identites existantes survivent ; seuls les ids declares sont nouveaux."""
    ev_avant = {str(e.get("id")): e for e in avant.get("events") or [] if isinstance(e, Mapping)}
    ev_apres = {str(e.get("id")): e for e in apres.get("events") or [] if isinstance(e, Mapping)}
    crees_set = set(crees)
    manquantes = sorted(set(ev_avant) - set(ev_apres))
    nouvelles = sorted(set(ev_apres) - set(ev_avant))
    non_declarees = sorted(set(nouvelles) - crees_set)
    modifies = sorted(
        key
        for key in set(ev_avant) & set(ev_apres)
        if dict(ev_avant[key]) != dict(ev_apres[key])
    )
    ok = not manquantes and not non_declarees and not modifies
    return Verification(
        identifiant="identites",
        intitule="Preservation des identites d'evenements",
        resultat=Resultat.PASS if ok else Resultat.FAIL,
        details={
            "avant": len(ev_avant),
            "apres": len(ev_apres),
            "manquantes": manquantes,
            "ajoutees_non_declarees": non_declarees,
            "modifies": modifies,
        },
    )


def verifier_horloges(
    avant: Mapping[str, Any], apres: Mapping[str, Any], *, cibles: Sequence[str] = ()
) -> Verification:
    """Comparaison d'horloges : memes horloges, temps preserves sur les cibles."""
    clocks_avant = set(_horloges(avant))
    clocks_apres = set(_horloges(apres))
    ev_avant = {str(e.get("id")): e for e in avant.get("events") or [] if isinstance(e, Mapping)}
    ev_apres = {str(e.get("id")): e for e in apres.get("events") or [] if isinstance(e, Mapping)}
    cibles_list = [c for c in cibles if c in ev_avant] or sorted(set(ev_avant) & set(ev_apres))
    decales: list[dict[str, Any]] = []
    for key in cibles_list:
        gauche, droite = ev_avant[key], ev_apres.get(key)
        if droite is None:
            continue
        if list(gauche.get("start", [])) != list(droite.get("start", [])) or list(
            gauche.get("duration", [])
        ) != list(droite.get("duration", [])):
            decales.append(
                {
                    "id": key,
                    "avant": {"start": gauche.get("start"), "duration": gauche.get("duration")},
                    "apres": {"start": droite.get("start"), "duration": droite.get("duration")},
                }
            )
    ok = clocks_avant == clocks_apres and not decales
    return Verification(
        identifiant="horloges",
        intitule="Comparaison des horloges avant/apres",
        resultat=Resultat.PASS if ok else Resultat.FAIL,
        details={
            "horloges_avant": sorted(clocks_avant),
            "horloges_apres": sorted(clocks_apres),
            "cibles_comparees": cibles_list,
            "evenements_decales": decales,
        },
    )


def _horloges(payload: Mapping[str, Any]) -> set[str]:
    clocks = {str(payload.get("clock_id") or "")} if payload.get("clock_id") else set()
    for event in payload.get("events") or []:
        if isinstance(event, Mapping) and event.get("clock_id"):
            clocks.add(str(event["clock_id"]))
    return {c for c in clocks if c}


def verifier_verrouillage(revision: Revision, patch: Patch) -> Verification:
    violations = verifier_verrous(revision, patch)
    return Verification(
        identifiant="verrouillages",
        intitule="Respect des verrouillages avant adoption",
        resultat=Resultat.PASS if not violations else Resultat.FAIL,
        details={"violations": violations, "verrous_actifs": len(revision.locks)},
    )


def verifier_pertes_declarees(
    sources: Sequence[Mapping[str, Any]],
    document: MusicalDocument | None,
    rapport: RapportConversion,
) -> Verification:
    """Aucun champ source ne disparait sans entrer dans le rapport de pertes."""
    if document is None:
        return Verification(
            identifiant="pertes",
            intitule="Pertes de conversion declarees",
            resultat=Resultat.FAIL,
            details={"raison": "document absent"},
        )
    par_id: dict[str, Mapping[str, Any]] = {}
    for event in document.payload.get("events") or []:
        if isinstance(event, Mapping):
            par_id[str(event.get("id"))] = event
            derived = str(event.get("derived_from") or "")
            if derived.startswith("legacy["):
                par_id[derived] = event

    declarees = {p.champ for p in rapport.pertes}
    non_declarees: list[dict[str, Any]] = []
    for index, source in enumerate(sources):
        if not isinstance(source, Mapping):
            continue
        sortie = par_id.get(str(source.get("id") or "")) or par_id.get(f"legacy[{index}]")
        if sortie is None:
            continue
        for key in source:
            if key in sortie:
                continue
            if RENOMMAGES.get(key, "") in sortie:
                continue
            if key in declarees or any(d.endswith(f":{key}") or d == key for d in declarees):
                continue
            non_declarees.append({"source_index": index, "champ": key})
    return Verification(
        identifiant="pertes",
        intitule="Pertes de conversion declarees",
        resultat=Resultat.PASS if not non_declarees else Resultat.FAIL,
        details={
            "pertes_declarees": sorted(declarees),
            "rejets_declares": len(rapport.rejets),
            "pertes_silencieuses": non_declarees,
            "entrees": rapport.entrees,
            "produits": rapport.produits,
        },
    )


def verifier_reproductibilite(result: RunResult) -> Verification:
    repro = result.reproducibility
    manquants = [
        name
        for name, value in (
            ("engine_version", repro.engine_version),
            ("operation_version", repro.operation_version),
        )
        if not value
    ]
    return Verification(
        identifiant="reproductibilite",
        intitule="Versions et parametres de reproductibilite",
        resultat=Resultat.PASS if not manquants else Resultat.FAIL,
        details={
            "seed": repro.seed,
            "engine_version": repro.engine_version,
            "operation_version": repro.operation_version,
            "knowledge_fingerprint": repro.knowledge_fingerprint,
            "manquants": manquants,
        },
    )


# --------------------------------------------------------------------------- #
# Contre-cas
# --------------------------------------------------------------------------- #


def contre_cas_document_absent(result: RunResult) -> ContreCas:
    conforme = (
        result.status in (RunStatus.BLOCKED, RunStatus.PARTIAL)
        and result.termination is Termination.MISSING_EVIDENCE
        and bool(result.missing_inputs)
        and not result.proposals
    )
    return ContreCas(
        identifiant="cc_document_absent",
        intitule="Document absent : pas de succes invente",
        attendu="statut bloque, termination missing_evidence, aucune proposition",
        observe=(
            f"status={result.status.value}, termination={result.termination.value}, "
            f"missing_inputs={list(result.missing_inputs)}, propositions={len(result.proposals)}"
        ),
        conforme=conforme,
        details={"errors": list(result.errors)},
    )


def contre_cas_voix_absente(
    sources: Sequence[Mapping[str, Any]],
    document: MusicalDocument | None,
    result: RunResult,
) -> ContreCas:
    """Une voix non fournie a la source n'est jamais inferee, et la limite est declaree."""
    if document is None:
        return ContreCas(
            identifiant="cc_voix_absente",
            intitule="Voix absente : aucune inference",
            attendu="voix restant inattribuee, limite declaree",
            observe="document absent",
            conforme=False,
        )
    par_id: dict[str, Mapping[str, Any]] = {}
    for event in document.payload.get("events") or []:
        if isinstance(event, Mapping):
            par_id[str(event.get("id"))] = event
            derived = str(event.get("derived_from") or "")
            if derived:
                par_id[derived] = event

    sans_voix: list[str] = []
    inferees: list[dict[str, Any]] = []
    for index, source in enumerate(sources):
        if not isinstance(source, Mapping) or str(source.get("voice") or "").strip():
            continue
        sortie = par_id.get(str(source.get("id") or "")) or par_id.get(f"legacy[{index}]")
        if sortie is None:
            continue
        cible = str(sortie.get("id") or f"legacy[{index}]")
        sans_voix.append(cible)
        voix_sortante = str(sortie.get("voice") or "")
        if voix_sortante not in ("", "unattributed"):
            inferees.append({"id": cible, "voice": voix_sortante})

    limitations = [lim for obs in result.observations for lim in obs.limitations]
    conforme = bool(sans_voix) and not inferees and bool(limitations)
    return ContreCas(
        identifiant="cc_voix_absente",
        intitule="Voix absente : aucune inference depuis le canal ou le registre",
        attendu="evenements source sans voix marques unattributed et observation limitee",
        observe=(
            f"sans_voix={len(sans_voix)}, inferees={inferees}, "
            f"limitations={limitations[:1]}"
        ),
        conforme=conforme,
        details={"ids_sans_voix": sans_voix, "inferees": inferees},
    )


def contre_cas_cadre_non_tonal(document: MusicalDocument | None, result: RunResult) -> ContreCas:
    """Sans cadre theorique declare, aucune evaluation ne peut dire 'satisfait'."""
    cadres = {}
    if document is not None:
        cadres = dict(document.payload.get("frame") or document.payload.get("cadre") or {})
    evaluations_satisfaites = [
        e.evaluation_id for e in result.evaluations if e.status.value == "satisfied"
    ]
    limitations = [lim for obs in result.observations for lim in obs.limitations]
    conforme = not cadres and not evaluations_satisfaites and bool(limitations)
    return ContreCas(
        identifiant="cc_cadre_non_tonal",
        intitule="Cadre non tonal declare absent : aucun verdict tonal fabrique",
        attendu="aucune evaluation 'satisfied', cadre absent, limites declarees",
        observe=(
            f"cadre={cadres or 'absent'}, evaluations_satisfaites={evaluations_satisfaites}, "
            f"limitations={limitations[:1]}"
        ),
        conforme=conforme,
        details={"evaluations": [e.to_dict() for e in result.evaluations]},
    )


def contre_cas_verrou_violation(signale: Mapping[str, Any] | None) -> ContreCas:
    """Un verrou actif empeche l'adoption : conflit, pas d'ecriture silencieuse."""
    conforme = signale is not None and bool(signale.get("violations"))
    return ContreCas(
        identifiant="cc_verrou_actif",
        intitule="Verrou actif : adoption refusee explicitement",
        attendu="LockViolation (409) avec violations detaillees, tete inchangee",
        observe=(
            f"violations={len(signale.get('violations', [])) if signale else 0}"
            if conforme
            else "adoption acceptee malgre le verrou" if signale is None else "details incomplets"
        ),
        conforme=conforme,
        details=dict(signale or {}),
    )


# --------------------------------------------------------------------------- #
# Couverture des criteres du goal
# --------------------------------------------------------------------------- #

#: proprietaires rappes d'architecture.md ; statut initial = rien n'est presum.
COUVERTURE_GOAL: dict[str, dict[str, Any]] = {
    "G01": {"proprietaires": ["C02", "C03", "C04"], "statut": Statut.NON_DEMONTRÉ, "preuves": [], "limites": []},
    "G02": {"proprietaires": ["C02", "C01", "C04"], "statut": Statut.NON_DEMONTRÉ, "preuves": [], "limites": []},
    "G03": {"proprietaires": ["C02", "C03", "C04"], "statut": Statut.NON_DEMONTRÉ, "preuves": [], "limites": []},
    "G04": {"proprietaires": ["C08", "C01", "C02"], "statut": Statut.NON_DEMONTRÉ, "preuves": [], "limites": []},
    "G05": {"proprietaires": ["C02"], "statut": Statut.NON_DEMONTRÉ, "preuves": [], "limites": []},
    "G06": {"proprietaires": ["C07"], "statut": Statut.NON_DEMONTRÉ, "preuves": [], "limites": []},
    "G07": {"proprietaires": ["C02", "C09"], "statut": Statut.NON_DEMONTRÉ, "preuves": [], "limites": []},
    "G08": {"proprietaires": ["C03", "C04", "C05", "C06", "C09"], "statut": Statut.NON_DEMONTRÉ, "preuves": [], "limites": []},
    "G09": {"proprietaires": ["C08", "C09"], "statut": Statut.NON_DEMONTRÉ, "preuves": [], "limites": []},
    "G10": {"proprietaires": ["C02", "C08", "C07", "C06"], "statut": Statut.NON_DEMONTRÉ, "preuves": [], "limites": []},
    "G11": {"proprietaires": ["C09"], "statut": Statut.NON_DEMONTRÉ, "preuves": [], "limites": []},
}


def couverture_goal(
    majs: Mapping[str, Mapping[str, Any]] | None = None,
) -> dict[str, dict[str, Any]]:
    """Table de couverture : jamais inferieure a zero, jamais presumee complete."""
    table = {
        cle: {
            "proprietaires": list(valeur["proprietaires"]),
            "statut": valeur["statut"].value,
            "preuves": list(valeur["preuves"]),
            "limites": list(valeur["limites"]),
        }
        for cle, valeur in COUVERTURE_GOAL.items()
    }
    for cle, majs_item in (majs or {}).items():
        if cle not in table:
            raise ValueError(f"criteres du goal inconnu: {cle}")
        entree = table[cle]
        if "statut" in majs_item:
            entree["statut"] = Statut(majs_item["statut"]).value
        entree["preuves"] = list(dict.fromkeys(entree["preuves"] + list(majs_item.get("preuves", []))))
        entree["limites"] = list(dict.fromkeys(entree["limites"] + list(majs_item.get("limites", []))))
    return table


# --------------------------------------------------------------------------- #
# Rapport
# --------------------------------------------------------------------------- #


@dataclass
class RapportPreuves:
    """Rapport de parcours examinable : verifications, contre-cas, couverture."""

    scenario: str
    chantier: str = "C09"
    generated_at: str = ""
    verifications: list[Verification] = field(default_factory=list)
    contre_cas: list[ContreCas] = field(default_factory=list)
    couverture: dict[str, dict[str, Any]] = field(default_factory=dict)
    limites: list[str] = field(default_factory=list)
    trace: list[Mapping[str, Any]] = field(default_factory=list)
    metrique: dict[str, Any] = field(default_factory=dict)

    def __post_init__(self) -> None:
        if not self.generated_at:
            self.generated_at = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
        if not self.couverture:
            self.couverture = couverture_goal()

    def ajouter(self, item: Verification | ContreCas) -> None:
        if isinstance(item, Verification):
            self.verifications.append(item)
        else:
            self.contre_cas.append(item)

    @property
    def est_vert(self) -> bool:
        return all(v.resultat is Resultat.PASS for v in self.verifications) and all(
            c.conforme for c in self.contre_cas
        )

    @property
    def totaux(self) -> dict[str, int]:
        return {
            "verifications": len(self.verifications),
            "verifications_ok": sum(1 for v in self.verifications if v.resultat is Resultat.PASS),
            "contre_cas": len(self.contre_cas),
            "contre_cas_ok": sum(1 for c in self.contre_cas if c.conforme),
        }

    def apercu(self) -> str:
        totaux = self.totaux
        lignes = [
            f"scenario={self.scenario}",
            f"verifications={totaux['verifications_ok']}/{totaux['verifications']}",
            f"contre-cas={totaux['contre_cas_ok']}/{totaux['contre_cas']}",
        ]
        for cle, entree in sorted(self.couverture.items()):
            if entree["statut"] != Statut.NON_DEMONTRÉ.value or entree["preuves"]:
                lignes.append(f"  {cle}: {entree['statut']} ({', '.join(entree['preuves']) or 'sans preuve'})")
        return "\n".join(lignes)

    def to_dict(self) -> dict[str, Any]:
        return {
            "chantier": self.chantier,
            "scenario": self.scenario,
            "generated_at": self.generated_at,
            "vert": self.est_vert,
            "totaux": self.totaux,
            "verifications": [v.to_dict() for v in self.verifications],
            "contre_cas": [c.to_dict() for c in self.contre_cas],
            "couverture_goal": self.couverture,
            "limites": list(self.limites),
            "metrique": dict(self.metrique),
            "trace": [dict(item) for item in self.trace],
        }

    def to_json(self) -> str:
        return json.dumps(self.to_dict(), ensure_ascii=False, indent=2, sort_keys=False)


__all__ = [
    "COUVERTURE_GOAL",
    "ContreCas",
    "RapportPreuves",
    "Resultat",
    "Statut",
    "Verification",
    "contre_cas_cadre_non_tonal",
    "contre_cas_document_absent",
    "contre_cas_verrou_violation",
    "contre_cas_voix_absente",
    "couverture_goal",
    "verifier_horloges",
    "verifier_identites",
    "verifier_pertes_declarees",
    "verifier_reproductibilite",
    "verifier_verrouillage",
]