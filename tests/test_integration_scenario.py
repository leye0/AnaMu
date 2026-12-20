"""Integration verticale C09 : scenario integreur J1 et rapport de preuves."""

from __future__ import annotations

import json

from anamu.integration.preuves import Statut
from anamu.integration.runner import RAPPORT_PAR_DEFAUT, executer_scenario, main


def test_scenario_est_vert_et_exercice_les_garde_fous():
    rapport = executer_scenario(ecrire=False)
    assert rapport.est_vert is True
    totaux = rapport.totaux
    assert totaux["verifications"] >= 5
    assert totaux["verifications_ok"] == totaux["verifications"]
    assert totaux["contre_cas"] >= 4
    assert totaux["contre_cas_ok"] == totaux["contre_cas"]

    ids = {v.identifiant for v in rapport.verifications}
    assert {"identites", "horloges", "pertes", "reproductibilite", "conflit_revision"} <= ids
    contre_cas = {c.identifiant for c in rapport.contre_cas}
    assert {
        "cc_verrou_actif",
        "cc_document_absent",
        "cc_voix_absente",
        "cc_cadre_non_tonal",
    } <= contre_cas

    assert rapport.metrique["erreurs_structurelles"] == {
        "verrou_actif": True,
        "conflit_revision": True,
    }
    assert rapport.metrique["placeholder_only"] is True
    assert rapport.metrique["projet"]["revision_count"] >= 3
    assert rapport.trace[0]["action"] == "creer_projet"


def test_scenario_ne_presume_pas_la_couverture():
    rapport = executer_scenario(ecrire=False)
    couverture = rapport.couverture
    assert couverture["G04"]["statut"] == Statut.PARTIEL.value
    assert couverture["G09"]["statut"] == Statut.PARTIEL.value
    assert couverture["G11"]["statut"] == Statut.PARTIEL.value
    assert couverture["G08"]["statut"] == Statut.BLOQUÉ.value
    assert couverture["G06"]["statut"] == Statut.NON_DEMONTRÉ.value
    assert couverture["G07"]["statut"] == Statut.NON_DEMONTRÉ.value
    # les criteres non exerces ici restent non pretendus
    assert couverture["G01"]["statut"] == Statut.NON_DEMONTRÉ.value
    assert couverture["G01"]["preuves"] == []
    assert len(rapport.limites) >= 5


def test_scenario_ecrit_un_rapport_examinable(tmp_path):
    chemin = tmp_path / "preuves" / "rapport.json"
    rapport = executer_scenario(chemin_rapport=chemin, seed=7)
    assert chemin.exists()
    data = json.loads(chemin.read_text(encoding="utf-8"))
    assert data["vert"] is True
    assert data["chantier"] == "C09"
    assert data["scenario"].startswith("J1")
    assert data["totaux"]["verifications_ok"] == data["totaux"]["verifications"]
    assert data["metrique"]["seed"] == 7
    assert data["metrique"]["operations_disponibles"] == 3
    assert data["couverture_goal"]["G11"]["statut"] == "partiel"
    assert data["metrique"]["import"]["pertes_declarees"] is True
    assert any(p["champ"] == "articulation" for p in data["metrique"]["import"]["pertes"])
    assert len(data["trace"]) >= 6
    assert rapport.metrique["rapport_ecrit"] == str(chemin)


def test_scenario_reproductible_meme_graine():
    premier = executer_scenario(ecrire=False, seed=42)
    second = executer_scenario(ecrire=False, seed=42)
    assert premier.est_vert and second.est_vert
    assert premier.metrique["seed"] == second.metrique["seed"]
    assert premier.totaux == second.totaux
    assert [
        (v.identifiant, v.resultat.value) for v in premier.verifications
    ] == [(v.identifiant, v.resultat.value) for v in second.verifications]


def test_main_retourne_zero_et_n_ecrit_pas_avec_no_write(tmp_path, capsys):
    code = main(["--no-write", "--out", str(tmp_path / "x.json"), "--seed", "3"])
    captured = capsys.readouterr()
    assert code == 0
    assert "verifications=5/5" in captured.out
    assert not (tmp_path / "x.json").exists()


def test_chemin_rapport_par_defaut():
    assert RAPPORT_PAR_DEFAUT.name == "c09_parcours_j1.json"
    assert RAPPORT_PAR_DEFAUT.parts[:2] == ("docs", "preuves")