"""Scenario integreur C09 — parcours J1 de bout en bout.

Execution locale et reproductible :

    python -m anamu.integration.runner [--out analysis/.cache/c09_parcours_j1.json] [--seed N]

Le parcours : import historique a pertes declarees -> projet -> intention ->
verrouillage -> observation -> proposition -> adoption -> contre-cas (verrou
actif, conflit de revision, document absent, voix absente, cadre non tonal)
-> rapport de preuves JSON ecrit dans le depot.

Aucune musique n'est fabriquee ici : les operations exercees sont des
adaptateurs de parcours marques `placeholder` tant que C01-C07 n'ont pas
enregistre leurs operations reelles.
"""

from __future__ import annotations

import argparse
import json
import sys
from collections.abc import Sequence
from pathlib import Path
from typing import Any

from anamu.application.errors import LockViolation, RevisionConflict
from anamu.application.ids import new_id
from anamu.application.model import (
    Authority,
    Budget,
    Intent,
    Lock,
    LockEffect,
    LockKind,
)
from anamu.application.store import InMemoryStore, Store
from anamu.integration.adaptateurs import import_legacy
from anamu.examples.integration_ops import register_reference_operations
from anamu.integration.parcours import ParcoursVertical
from anamu.integration.ports import OperationRegistry
from anamu.integration.preuves import (
    RapportPreuves,
    Resultat,
    Statut,
    Verification,
    contre_cas_cadre_non_tonal,
    contre_cas_document_absent,
    contre_cas_verrou_violation,
    contre_cas_voix_absente,
    couverture_goal,
    verifier_horloges,
    verifier_identites,
    verifier_pertes_declarees,
    verifier_reproductibilite,
)

#: entree "historique" : meme forme legatee que le moteur ancien
SOURCE_HISTORIQUE: list[dict[str, Any]] = [
    {"id": "m1", "pitch": 62, "start": 0.0, "dur": 0.5, "channel": 0, "articulation": "staccato"},
    {"id": "m2", "pitch": 64, "start": 0.5, "dur": 0.5, "channel": 0},
    {"id": "m3", "pitch": 65, "start": 1.0, "dur": 1.0, "channel": 0},
    {"id": "b1", "pitch": 50, "start": 0.0, "dur": 2.0, "voice": "basse", "velocity": 72},
    {"id": "x1", "pitch": 67, "start": 2.0, "dur": 0.5},
]

VOIX_HISTORIQUE: list[dict[str, Any]] = [
    {"id": "v1", "pitch": 60, "start": 0.0, "dur": 1.0, "channel": 4},
]

RAPPORT_PAR_DEFAUT = Path("analysis/.cache/c09_parcours_j1.json")


def executer_scenario(
    *,
    store: Store | None = None,
    chemin_rapport: Path | str | None = None,
    seed: int = 1337,
    ecrire: bool = True,
) -> RapportPreuves:
    """Execute le parcours J1 et construit le rapport de preuves."""
    rapport = RapportPreuves(scenario="J1 — verticale bidirectionnelle minimale")
    stockage = store or InMemoryStore()
    registry = register_reference_operations(OperationRegistry())
    parcours = ParcoursVertical(stockage, registry, principal="c09-runner")
    budget = Budget(max_results=8, max_duration_ms=30_000)

    # --- 1. import historique a pertes declarees ------------------------ #
    document, rapport_import = import_legacy(
        SOURCE_HISTORIQUE, source="exemple_historique.mid", meta={"tempo_bpm": 96}
    )
    rapport.ajouter(verifier_pertes_declarees(SOURCE_HISTORIQUE, document, rapport_import))
    rapport.metrique["import"] = rapport_import.to_dict()

    # --- 2. projet + intention + verrouillage --------------------------- #
    project, _ = parcours.creer_projet(
        "scenario-j1",
        document,
        engine_version="0.1.0",
        knowledge_fingerprint="legacy:exemple_historique.mid",
    )
    pid = project.project_id
    parcours.declarer_intention(
        Intent(
            intent_id=new_id("intent"),
            objective="melodie de tete conservee sans modification",
            authority=Authority.HUMAN,
            priority=90,
        ),
        project_id=pid,
    )
    lock = Lock(
        lock_id=new_id("lock"),
        target_ids=("m1", "m2", "m3"),
        kind=LockKind.IDENTITY,
        effects=(LockEffect.MODIFY, LockEffect.DELETE, LockEffect.MOVE),
    )
    parcours.verrouiller(lock, project_id=pid)
    avant = dict(parcours.head(pid).document.payload)

    # --- 3. observation structurelle ------------------------------------ #
    run_obs = parcours.executer(
        "c09.observe_document", project_id=pid, seed=seed, budget=budget
    )
    rapport.ajouter(verifier_reproductibilite(run_obs.result))

    # --- 4. proposition + adoption -------------------------------------- #
    run_prop = parcours.executer(
        "c09.propose_event",
        project_id=pid,
        seed=seed,
        budget=budget,
        params={
            "event_id": "n1",
            "pitch": 72,
            "start": [3, 1],
            "duration": [1, 2],
            "voice": "contre-chant",
        },
    )
    proposition = run_prop.result.proposals[0]
    adoption = parcours.adopter(run_prop.run_id, proposition.proposal_id)
    crees = [op.target_id for op in proposition.patch.ops]
    rapport.ajouter(verifier_identites(avant, adoption.document.payload, crees=crees))
    rapport.ajouter(
        verifier_horloges(avant, adoption.document.payload, cibles=list(lock.target_ids))
    )

    # --- 5. contre-cas : verrou actif sur l'adoption --------------------- #
    run_lock = parcours.executer(
        "c09.propose_update",
        project_id=pid,
        seed=seed,
        budget=budget,
        params={"target_id": "m1", "fields": {"pitch": 63}},
    )
    details_verrou: dict[str, Any] | None = None
    try:
        parcours.adopter(run_lock.run_id, run_lock.result.proposals[0].proposal_id)
    except LockViolation as exc:
        details_verrou = dict(exc.details)
    rapport.ajouter(contre_cas_verrou_violation(details_verrou))

    # --- 6. contre-cas : conflit de revision (pas de rebasement) --------- #
    conflit: dict[str, Any] | None = None
    try:
        parcours.appliquer_commandes(
            pid,
            [{"op": "set_meta", "data": {"revision_obsolete": True}}],
            expected_revision_id=project.head_revision_id,
        )
    except RevisionConflict as exc:
        conflit = {
            "expected_revision_id": exc.expected_revision_id,
            "current_revision_id": exc.current_revision_id,
            "recoverable": exc.recoverable,
        }
    rapport.ajouter(
        Verification(
            identifiant="conflit_revision",
            intitule="Conflit de revision signale sans rebasement automatique",
            resultat=Resultat.PASS if conflit else Resultat.FAIL,
            details=conflit or {},
        )
    )

    # --- 7. contre-cas : document absent --------------------------------- #
    projet_sans_document, _ = parcours.creer_projet("sans-document", None)
    run_sans_doc = parcours.executer(
        "c09.observe_document",
        project_id=projet_sans_document.project_id,
        seed=seed,
        budget=budget,
    )
    rapport.ajouter(contre_cas_document_absent(run_sans_doc.result))

    # --- 8. contre-cas : voix absente + cadre non tonal ------------------- #
    document_voix, rapport_voix = import_legacy(VOIX_HISTORIQUE, source="chant_sans_voix.mid")
    projet_voix, _ = parcours.creer_projet("voix-absente", document_voix)
    run_voix = parcours.executer(
        "c09.observe_document",
        project_id=projet_voix.project_id,
        seed=seed,
        budget=budget,
    )
    rapport.ajouter(contre_cas_voix_absente(VOIX_HISTORIQUE, document_voix, run_voix.result))
    rapport.ajouter(contre_cas_cadre_non_tonal(document_voix, run_voix.result))
    rapport.metrique["import_voix"] = rapport_voix.to_dict()

    # --- 9. couverture des criteres du goal ------------------------------ #
    rapport.couverture = couverture_goal(
        {
            "G04": {
                "statut": Statut.PARTIEL.value,
                "preuves": ["intention, verrouillage, adoption et conflit de revision sur parcours J1"],
                "limites": ["aucun client HTTP (C08)", "aucune operation de domaine reelle"],
            },
            "G09": {
                "statut": Statut.PARTIEL.value,
                "preuves": ["rapport de preuves JSON", "erreurs structurelles 404/409 avec details"],
                "limites": ["transport REST non livre (C08)"],
            },
            "G10": {
                "statut": Statut.PARTIEL.value,
                "preuves": ["seed, engine_version et operation_version sur chaque run"],
                "limites": ["aucune recherche autonome : domaines non enregistres"],
            },
            "G11": {
                "statut": Statut.PARTIEL.value,
                "preuves": [
                    "identites preservees, horloges comparees, pertes declarees",
                    "limites ecrites dans ce rapport",
                ],
                "limites": [
                    "preuve musicale reelle absente : domaines C03-C06 non livres",
                    "rendu audio et voix absents (G08 bloque)",
                ],
            },
            "G08": {
                "statut": Statut.BLOQUÉ.value,
                "limites": ["C05/C06 non livres : ni performance ni rendu audio"],
            },
            "G07": {
                "statut": Statut.NON_DEMONTRÉ.value,
                "limites": ["arbitrage et invalidation inter-domaines non livres (C02)"],
            },
            "G06": {
                "statut": Statut.NON_DEMONTRÉ.value,
                "limites": ["C07 non livre ; aucun corpus mobilise par C09"],
            },
            "G01": {"limites": ["domaines C03/C04 non enregistres"]},
            "G02": {"limites": ["domaines C03/C04 non enregistres"]},
            "G03": {"limites": ["construction descendante/ascendante non livree (C02/C04)"]},
            "G05": {"limites": ["distinction strict/convention/transgression non livree (C02)"]},
        }
    )

    # --- 10. limites et metriques ---------------------------------------- #
    rapport.limites.extend(
        [
            (
                "Operations de domaine non enregistrees : adaptateurs placeholder C09 "
                "uniquement (remplacables par les operations C01-C07 via OperationRegistry)."
            ),
            (
                "Moteur historique (engine.py, detectors.py, cli.py) absent du depot : "
                "l'adaptation cible le format d'evenements legacy, pas le code absent."
            ),
            "Aucun rendu audio ni rendu vocal : G08 declare bloque.",
            "Aucun corpus empirique mobilise : G06 non pretendu par C09.",
            "Un seul parcours : il ne certifie pas la couverture des domaines (architecture.md).",
        ]
    )
    etat = parcours.etat_projet(pid)
    rapport.metrique.update(
        {
            "seed": seed,
            "projet": etat,
            "revisions_parcours": len(parcours.trace),
            "operations_disponibles": registry.describe()["count"],
            "placeholder_only": all(
                spec.placeholder for spec in registry.list()
            ),
            "erreurs_structurelles": {
                "verrou_actif": details_verrou is not None,
                "conflit_revision": conflit is not None,
            },
        }
    )
    rapport.trace = [etape.to_dict() for etape in parcours.trace]

    # --- 11. ecriture du rapport ----------------------------------------- #
    if ecrire:
        cible = Path(chemin_rapport or RAPPORT_PAR_DEFAUT)
        cible.parent.mkdir(parents=True, exist_ok=True)
        cible.write_text(rapport.to_json() + "\n", encoding="utf-8")
        rapport.metrique["rapport_ecrit"] = str(cible)
    return rapport


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Parcours integre C09 (J1)")
    parser.add_argument("--out", default=str(RAPPORT_PAR_DEFAUT), help="chemin du rapport JSON")
    parser.add_argument("--seed", type=int, default=1337, help="graine de reproductibilite")
    parser.add_argument("--no-write", action="store_true", help="ne pas ecrire le rapport")
    args = parser.parse_args(list(argv) if argv is not None else None)

    rapport = executer_scenario(
        chemin_rapport=args.out, seed=args.seed, ecrire=not args.no_write
    )
    print(rapport.apercu())
    print(json.dumps(rapport.totaux, ensure_ascii=False))
    return 0 if rapport.est_vert else 1


if __name__ == "__main__":  # pragma: no cover
    sys.exit(main())