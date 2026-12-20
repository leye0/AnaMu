"""H05 — parcours de démonstration : sept cas contrastés + CLI."""

import json
import subprocess
import sys

from anamu.tonicization import example
from anamu.tonicization.continuation import Continuation
from anamu.tonicization.episodes import find_candidates
from anamu.tonicization.example import CASES, render, walkthrough


def test_walkthrough_covers_all_cases():
    reports = walkthrough()
    assert set(reports) == set(CASES)
    assert len(CASES) == 7


def test_return_cases():
    reports = walkthrough()
    for name in ("mte1221_retour", "cm212_a_retour"):
        reading = reports[name].readings[0]
        assert reading.kind is Continuation.RETOUR_REFERENCE, name
        assert reading.closure_status == "cloture_non_etablie"


def test_installation_candidate_never_modulation():
    rep = walkthrough()["cm212_b_installation"]
    assert rep.readings[0].kind is Continuation.INSTALLATION_CANDIDATE
    assert rep.readings[0].arrivals_on_target == 3
    assert rep.closures_established == 0
    assert "modulation" not in rep.summary()["kinds"]


def test_deception_and_non_cadential_target():
    reports = walkthrough()
    decep = reports["deception"]
    assert decep.readings[0].kind is Continuation.SANS_ARRIVEE
    non_cad = reports["cible_non_cadentielle"]
    assert non_cad.episodes[0].applied.target_degree == 3  # cible non cadentielle
    assert all(r.closure_status == "cloture_non_etablie" or
               r.kind is Continuation.CLOTURE_CANDIDAT_FINALE
               for r in non_cad.readings)


def test_chain_case():
    rep = walkthrough()["chaine_lointaine"]
    statuses = [e.status.value for e in rep.episodes]
    assert statuses[0] == "chained"
    assert statuses[1] == "confirmed_arrival"


def test_false_positive_never_claimed():
    seq = list(CASES["faux_positif_diatonique"])
    from anamu.tonicization.example import _C

    assert find_candidates(_C, seq) == ()
    assert len(find_candidates(_C, seq, include_ambiguous=True)) >= 1
    assert walkthrough()["faux_positif_diatonique"].readings == ()


def test_render_text():
    text = render()
    assert "# Tonicisation" in text
    assert "clôtures établies = 0" in text
    assert "faux_positif_diatonique" in text
    assert "non_cadential" in text


def test_cli_json():
    proc = subprocess.run(
        [sys.executable, "-m", "anamu.tonicization", "--json"],
        capture_output=True,
        check=False,
        text=True,
        env={"PYTHONPATH": "src", "PATH": "/usr/bin:/bin"},
        timeout=30,
    )
    assert proc.returncode == 0, proc.stderr
    payload = json.loads(proc.stdout)
    assert set(payload) == set(CASES)
    assert payload["cm212_b_installation"]["summary"]["closures_established"] == 0


def test_cli_text():
    proc = subprocess.run(
        [sys.executable, "-m", "anamu.tonicization"],
        capture_output=True,
        check=False,
        text=True,
        env={"PYTHONPATH": "src", "PATH": "/usr/bin:/bin"},
        timeout=30,
    )
    assert proc.returncode == 0, proc.stderr
    assert "Parcours" not in proc.stdout or "# Tonicisation" in proc.stdout
    assert "cm212_a_retour" in proc.stdout


def test_example_module_importable():
    assert example.CASES["cm212_a_retour"] == ("V7/V", "V", "V7", "I")
