"""Integration verticale C09 : verifications, contre-cas et couverture goal."""

from __future__ import annotations

import json

import pytest

from anamu.application.ids import new_id
from anamu.application.model import (
    Evaluation,
    EvaluationStatus,
    MusicalDocument,
    Observation,
    Patch,
    PatchOp,
    Revision,
    RunResult,
    RunStatus,
    Termination,
)
from anamu.integration.adaptateurs import RapportConversion, import_legacy
from anamu.integration.preuves import (
    COUVERTURE_GOAL,
    ContreCas,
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
    verifier_verrouillage,
)


def _payload(events: list[dict]) -> dict:
    return {"document_id": new_id("command"), "clock_id": "score-qn", "events": events}


def _result(**kwargs) -> RunResult:
    defaults = {
        "run_id": new_id("run"),
        "base_revision_id": new_id("revision"),
        "status": RunStatus.BLOCKED,
        "termination": Termination.MISSING_EVIDENCE,
        "operation_id": "c09.test",
    }
    defaults.update(kwargs)
    return RunResult(**defaults)


# --------------------------------------------------------------------------- #
# Verifications
# --------------------------------------------------------------------------- #


def test_identites_preservees():
    avant = _payload([{"id": "e1", "pitch": 60}, {"id": "e2", "pitch": 62}])
    apres = _payload([{"id": "e1", "pitch": 60}, {"id": "e2", "pitch": 62}, {"id": "e3", "pitch": 64}])
    ok = verifier_identites(avant, apres, crees=["e3"])
    assert ok.resultat is Resultat.PASS
    assert ok.details["ajoutees_non_declarees"] == []


def test_identites_modifiees_ou_manquantes_echouent():
    avant = _payload([{"id": "e1", "pitch": 60}, {"id": "e2", "pitch": 62}])
    apres = _payload([{"id": "e1", "pitch": 66}, {"id": "e9", "pitch": 64}])
    ko = verifier_identites(avant, apres)
    assert ko.resultat is Resultat.FAIL
    assert ko.details["manquantes"] == ["e2"]
    assert ko.details["modifies"] == ["e1"]
    assert ko.details["ajoutees_non_declarees"] == ["e9"]


def test_horloges_comparees_cible_par_cible():
    avant = _payload(
        [
            {"id": "e1", "start": [0, 1], "duration": [1, 4], "clock_id": "score-qn"},
            {"id": "e2", "start": [1, 4], "duration": [1, 4], "clock_id": "score-qn"},
        ]
    )
    apres = _payload(
        [
            {"id": "e1", "start": [0, 1], "duration": [1, 4], "clock_id": "score-qn"},
            {"id": "e2", "start": [1, 4], "duration": [1, 4], "clock_id": "score-qn"},
            {"id": "e3", "start": [2, 1], "duration": [1, 2], "clock_id": "score-qn"},
        ]
    )
    assert verifier_horloges(avant, apres).resultat is Resultat.PASS

    decale = _payload([{"id": "e1", "start": [1, 8], "duration": [1, 4], "clock_id": "score-qn"}])
    ko = verifier_horloges(avant, decale, cibles=["e1"])
    assert ko.resultat is Resultat.FAIL
    assert ko.details["evenements_decales"][0]["id"] == "e1"

    autre_horloge = _payload(
        [{"id": "e1", "start": [0, 1], "duration": [1, 4], "clock_id": "ticks-480"}]
    )
    assert verifier_horloges(avant, autre_horloge).resultat is Resultat.FAIL


def test_verrouillage_verification():
    base = Revision(
        revision_id=new_id("revision"),
        project_id=new_id("project"),
        locks=(),
    )
    patch = Patch(
        patch_id=new_id("patch"),
        base_revision_id=base.revision_id,
        ops=(PatchOp(action="create", target_id="e9"),),
    )
    assert verifier_verrouillage(base, patch).resultat is Resultat.PASS

    from anamu.application.model import Lock, LockKind

    verrouille = Revision(
        revision_id=new_id("revision"),
        project_id=new_id("project"),
        locks=(Lock(lock_id="lk-1", target_ids=("e1",), kind=LockKind.CONTENT),),
    )
    patch2 = Patch(
        patch_id=new_id("patch"),
        base_revision_id=verrouille.revision_id,
        ops=(PatchOp(action="update", target_id="e1"),),
    )
    ko = verifier_verrouillage(verrouille, patch2)
    assert ko.resultat is Resultat.FAIL
    assert ko.details["violations"][0]["lock_id"] == "lk-1"


def test_pertes_declarees_completes():
    sources = [
        {"id": "e1", "pitch": 60, "start": 0.0, "dur": 1.0, "voice": "m", "articulation": "staccato"},
        {"pitch": 64, "start": 1.0, "dur": 1.0, "channel": 2},
    ]
    document, rapport = import_legacy(sources, source="x.mid")
    verdict = verifier_pertes_declarees(sources, document, rapport)
    assert verdict.resultat is Resultat.PASS
    assert verdict.details["pertes_silencieuses"] == []


def test_pertes_silencieuses_detectees():
    sources = [{"id": "e1", "pitch": 60, "start": 0.0, "dur": 1.0, "ornament": "turn"}]
    document, _ = import_legacy(sources)
    faux_rapport = RapportConversion(
        sens="import",
        source="x",
        entrees=1,
        produits=1,
        pertes=(),
        rejets=(),
    )
    ko = verifier_pertes_declarees(sources, document, faux_rapport)
    assert ko.resultat is Resultat.FAIL
    assert ko.details["pertes_silencieuses"] == [{"source_index": 0, "champ": "ornament"}]


def test_reproductibilite():
    sans = _result()
    assert verifier_reproductibilite(sans).resultat is Resultat.FAIL
    avec = _result()
    from anamu.application.model import Reproducibility

    avec = RunResult(
        run_id=avec.run_id,
        base_revision_id=avec.base_revision_id,
        status=RunStatus.COMPLETED,
        termination=Termination.OBJECTIVE_SATISFIED,
        operation_id="c03.op",
        reproducibility=Reproducibility(
            seed=1, engine_version="0.1.0", operation_version="c03.op@1.0.0"
        ),
    )
    verdict = verifier_reproductibilite(avec)
    assert verdict.resultat is Resultat.PASS
    assert verdict.details["seed"] == 1


# --------------------------------------------------------------------------- #
# Contre-cas
# --------------------------------------------------------------------------- #


def test_contre_cas_document_absent():
    bloque = _result(missing_inputs=("document",))
    assert contre_cas_document_absent(bloque).conforme is True
    faux_succes = _result(
        status=RunStatus.COMPLETED,
        termination=Termination.OBJECTIVE_SATISFIED,
    )
    assert contre_cas_document_absent(faux_succes).conforme is False


def test_contre_cas_voix_absente():
    sources = [{"id": "e1", "pitch": 60, "start": 0.0, "dur": 1.0, "channel": 3}]
    document, _ = import_legacy(sources, source="canal.mid")
    limite = _result(
        status=RunStatus.COMPLETED,
        termination=Termination.OBJECTIVE_SATISFIED,
        observations=(
            Observation(
                observation_id=new_id("observation"),
                summary="structurel",
                limitations=("aucune capacite musicale revendiquee",),
            ),
        ),
    )
    assert contre_cas_voix_absente(sources, document, limite).conforme is True

    sans_limitation = _result(
        status=RunStatus.COMPLETED,
        termination=Termination.OBJECTIVE_SATISFIED,
        observations=(Observation(observation_id=new_id("observation"), summary="ok"),),
    )
    assert contre_cas_voix_absente(sources, document, sans_limitation).conforme is False

    # un adaptateur qui infere la voix depuis le canal est detecte
    inferee = MusicalDocument(
        payload={"document_id": "d", "events": [{"id": "e1", "pitch": 60, "voice": "melody"}]}
    )
    cas = contre_cas_voix_absente(sources, inferee, limite)
    assert cas.conforme is False
    assert cas.details["inferees"] == [{"id": "e1", "voice": "melody"}]


def test_contre_cas_cadre_non_tonal():
    document = MusicalDocument(payload={"document_id": "d", "events": [{"id": "e1", "pitch": 60}]})
    limite = _result(
        status=RunStatus.COMPLETED,
        termination=Termination.OBJECTIVE_SATISFIED,
        observations=(
            Observation(
                observation_id=new_id("observation"),
                summary="structurel",
                limitations=("aucune capacite musicale revendiquee",),
            ),
        ),
    )
    assert contre_cas_cadre_non_tonal(document, limite).conforme is True

    verdict_tonal = _result(
        status=RunStatus.COMPLETED,
        termination=Termination.OBJECTIVE_SATISFIED,
        observations=(
            Observation(
                observation_id=new_id("observation"),
                summary="structurel",
                limitations=("aucune capacite musicale revendiquee",),
            ),
        ),
        evaluations=(
            Evaluation(
                evaluation_id=new_id("evaluation"),
                status=EvaluationStatus.SATISFIED,
                summary="cadence tonale respectee",
            ),
        ),
    )
    assert contre_cas_cadre_non_tonal(document, verdict_tonal).conforme is False


def test_contre_cas_verrou_actif():
    assert contre_cas_verrou_violation({"violations": [{"target_id": "e1"}]}).conforme is True
    assert contre_cas_verrou_violation(None).conforme is False
    assert contre_cas_verrou_violation({}).conforme is False


# --------------------------------------------------------------------------- #
# Couverture goal
# --------------------------------------------------------------------------- #


def test_couverture_par_defaut_ne_presume_rien():
    table = couverture_goal()
    assert set(table) == set(COUVERTURE_GOAL)
    assert all(entree["statut"] == Statut.NON_DEMONTRÉ.value for entree in table.values())
    # la table d'origine n'est pas mutee
    assert COUVERTURE_GOAL["G11"]["statut"] is Statut.NON_DEMONTRÉ


def test_couverture_mise_a_jour_et_preuves_cumulees():
    table = couverture_goal(
        {
            "G04": {"statut": Statut.PARTIEL.value, "preuves": ["parcours J1 verrou+adoption"]},
            "G09": {"statut": Statut.PARTIEL.value, "preuves": ["rapport preuves JSON"]},
            "G11": {"statut": Statut.BLOQUÉ.value, "limites": ["rendu audio absent (C06)"]},
        }
    )
    assert table["G04"]["statut"] == "partiel"
    assert table["G04"]["proprietaires"] == ["C08", "C01", "C02"]
    assert table["G11"]["limites"] == ["rendu audio absent (C06)"]
    assert table["G07"]["statut"] == "non démontré"
    with pytest.raises(ValueError):
        couverture_goal({"G99": {"statut": "partiel"}})


# --------------------------------------------------------------------------- #
# Rapport
# --------------------------------------------------------------------------- #


def test_rapport_composition_et_serialisation():
    rapport = RapportPreuves(scenario="J1")
    rapport.ajouter(
        Verification(
            identifiant="identites",
            intitule="identites",
            resultat=Resultat.PASS,
            details={"avant": 2},
        )
    )
    rapport.ajouter(
        ContreCas(
            identifiant="cc",
            intitule="contre-cas",
            attendu="bloque",
            observe="bloque",
            conforme=True,
        )
    )
    rapport.limites.append("operations de domaine non enregistrees")
    rapport.couverture = couverture_goal(
        {"G04": {"statut": Statut.PARTIEL.value, "preuves": ["parcours J1"]}}
    )

    assert rapport.est_vert is True
    assert rapport.totaux == {
        "verifications": 1,
        "verifications_ok": 1,
        "contre_cas": 1,
        "contre_cas_ok": 1,
    }
    data = json.loads(rapport.to_json())
    assert data["vert"] is True
    assert data["totaux"]["verifications_ok"] == 1
    assert data["couverture_goal"]["G04"]["statut"] == "partiel"
    assert data["couverture_goal"]["G06"]["statut"] == "non démontré"
    assert data["limites"] == ["operations de domaine non enregistrees"]
    assert "G04" in rapport.apercu()


def test_rapport_non_vert_quand_verification_echoue():
    rapport = RapportPreuves(scenario="J1")
    rapport.ajouter(
        Verification(identifiant="x", intitule="x", resultat=Resultat.FAIL, details={})
    )
    rapport.ajouter(
        ContreCas(
            identifiant="cc",
            intitule="cc",
            attendu="a",
            observe="b",
            conforme=False,
        )
    )
    assert rapport.est_vert is False
    assert rapport.totaux["verifications_ok"] == 0
    assert rapport.totaux["contre_cas_ok"] == 0