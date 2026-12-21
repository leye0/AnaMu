"""R45 — Garde-fou rejouable du contrat Intent (chantier 45).

Forme retenue à l'exécution (décision nommée dans le bilan de la tâche) :
script de validation sous ``analysis/validation/r45_intent_contract.py``,
rejouable en commande unique, et non ``tests/test_composition_intent_contract.py``
(pytest), car les consignes du dépôt (``AGENTS.md`` racine et
``analysis/AGENTS.md``) interdisent de créer/modifier/exécuter des suites de
tests unitaires pour le chantier musical sans autorisation distincte ; la spec
prévoit exactement ce repli (« même contenu sous
analysis/validation/r45_intent_contract.py rejouable en commande unique »).

Couvre, sans aucun réseau et sans aucun ``.env`` (transport factice injecté,
environnement synthétique passé explicitement) :

- forme exacte complète acceptée et canonisée ;
- formes fautives rejetées nommément avec forme attendue (instrumentation
  chaîne/liste vide/hors vocabulaire, lockings pointés ``tonality.tonic`` et
  ``duration.bars``, ``duration`` sans ``target_seconds`` et valeur verrouillée
  invalide, ``tonic``/``mode`` hors vocabulaire, champ inconnu) ;
- prompt système contenant les types JSON par champ + la règle de verrouillage
  au premier niveau + un exemple valide qui passe ``validate_intent`` ;
- boucle de réessais comptée (invalide→valide ≤ plafond, invalide persistant =
  échec après exactement le plafond, compteur transport jamais au-dessus) ;
- aucun secret ni prompt en clair dans ``RunReport``.

Usage : python3 analysis/validation/r45_intent_contract.py
Code de sortie 0 si et seulement si tous les contrôles passent.
"""
from __future__ import annotations

import copy
import json
import os
import sys
from pathlib import Path

HERE = Path(__file__).resolve()
ANALYSIS = HERE.parents[1]
sys.path.insert(0, str(ANALYSIS))
os.environ.setdefault(
    "TMPDIR",
    "/mnt/new-home/leon-linux/home/leon/projects/devagent/data/tmp")

from anamu.composition_intent import (  # noqa: E402
    INTENT_FIELDS,
    MAX_ATTEMPTS,
    IntentRejected,
    build_system_prompt,
    intent_from_prompt,
    validate_intent,
)

SECRET = "SECRET-KEY-SHOULD-NOT-APPEAR-12345"
USER_MARKER = "PROMPT-SECRET-MARKER-xyzzy-98765"

_checks = 0
_failures: list[str] = []


def check(name: str, condition: bool, detail: str = "") -> None:
    global _checks
    _checks += 1
    if condition:
        print(f"ok       - {name}")
    else:
        _failures.append(name if not detail else f"{name} :: {detail}")
        print(f"ÉCHEC    - {name} :: {detail}")


def valid_candidate() -> dict:
    """Forme exacte complète, non canonique sur quelques champs (à canoniser)."""
    return {
        "schema_version": "1.0",
        "style_frame": "quatuor sobre",
        "form": "Binary",
        "instrumentation": ["Violin", "piano", "VIOLIN"],
        "duration": {"target_seconds": 60, "tolerance_seconds": 5, "bars": 16},
        "tonality": {"tonic": "DB", "mode": "Major"},
        "desired_motifs_traits": ["contrepoint"],
        "constraints": ["sans modulation"],
        "lockings": {
            "form": "binary",
            "tonality": {"tonic": "DB", "mode": "Major"},
        },
        "acceptance_criteria": ["forme binaire audible"],
    }


def expect_rejected(name: str, data, substrings: list[str]) -> None:
    try:
        validate_intent(data)
    except IntentRejected as exc:
        joined = "; ".join(exc.errors)
        missing = [s for s in substrings if s not in joined]
        check(name, not missing, f"motifs manquants={missing!r} motifs={joined!r}")
        return
    check(name, False, "validate_intent a accepté un candidat fautif")


class FakeTransport:
    """Transport factice injecté : compte les appels, ne touche jamais le réseau."""

    def __init__(self, responses: list) -> None:
        self._responses = list(responses)
        self.calls = 0
        self.prompts: list[str] = []

    def __call__(self, prompt: str, cfg) -> str:
        self.calls += 1
        self.prompts.append(prompt)
        if not self._responses:
            raise RuntimeError("transport factice épuisé (appel en trop)")
        response = self._responses.pop(0)
        if isinstance(response, Exception):
            raise response
        return response


def llm_env() -> dict[str, str]:
    return {
        "ANAMU_LLM_PROVIDER": "fake-provider",
        "ANAMU_LLM_MODEL": "fake-model",
        "ANAMU_LLM_BASE_URL": "http://127.0.0.1:9/unused",
        "ANAMU_LLM_API_KEY": SECRET,
        "ANAMU_LLM_API_VERSION": "v-test",
    }


def empty_dirs() -> tuple[Path, Path]:
    base = Path(os.environ["TMPDIR"]) / "r45_intent_contract_empty"
    base.mkdir(parents=True, exist_ok=True)
    repo_root = base / "repo"
    cwd = base / "cwd"
    repo_root.mkdir(parents=True, exist_ok=True)
    cwd.mkdir(parents=True, exist_ok=True)
    # Aucun .env dans ces répertoires factices : la config vient de `environ`.
    return repo_root, cwd


def check_no_secret(name: str, report) -> None:
    serialized = json.dumps(report.to_dict(), ensure_ascii=False)
    check(f"{name} : aucun secret dans RunReport", SECRET not in serialized)
    check(f"{name} : aucun prompt en clair dans RunReport", USER_MARKER not in serialized)
    check(f"{name} : prompt_sha256 consigné (pas le prompt)",
          bool(report.prompt_sha256) and len(report.prompt_sha256) == 64
          and USER_MARKER not in report.prompt_sha256)


def main() -> int:
    print("== R45 garde-fou contrat Intent ==")
    print(f"plafond de réessais (MAX_ATTEMPTS) : {MAX_ATTEMPTS}")

    # ------------------------------------------------------------------ #
    # 1. Forme exacte complète acceptée et canonisée
    # ------------------------------------------------------------------ #
    intent = validate_intent(valid_candidate())
    expected = {
        "schema_version": "1.0",
        "style_frame": "quatuor sobre",
        "form": "binary",
        "instrumentation": ["piano", "violin"],
        "duration": {"target_seconds": 60.0, "tolerance_seconds": 5.0, "bars": 16},
        "tonality": {"tonic": "C#", "mode": "major"},
        "desired_motifs_traits": ["contrepoint"],
        "constraints": ["sans modulation"],
        "lockings": {"form": "binary", "tonality": {"tonic": "C#", "mode": "major"}},
        "acceptance_criteria": ["forme binaire audible"],
    }
    check("forme exacte complète acceptée et canonisée",
          intent.to_dict() == expected,
          f"obtenu={intent.to_dict()!r} attendu={expected!r}")
    check("champs de premier niveau == INTENT_FIELDS",
          tuple(intent.to_dict()) == INTENT_FIELDS)

    # ------------------------------------------------------------------ #
    # 2. Formes fautives rejetées nommément, avec forme attendue
    # ------------------------------------------------------------------ #
    cases: list[tuple[str, dict, list[str]]] = []

    d = valid_candidate(); d["instrumentation"] = "piano"
    cases.append(("instrumentation en chaîne (pas liste)",
                  d, ["instrumentation:", "liste non vide de chaînes attendue",
                      "jamais une chaîne"]))

    d = valid_candidate(); d["instrumentation"] = []
    cases.append(("instrumentation liste vide",
                  d, ["instrumentation:", "liste non vide"]))

    d = valid_candidate(); d["instrumentation"] = ["piano", "kazoo"]
    cases.append(("instrumentation hors vocabulaire",
                  d, ["instrumentation[1]:", "instrument hors vocabulaire",
                      "piano"]))

    d = valid_candidate(); d["lockings"] = {"tonality.tonic": "C"}
    cases.append(("locking pointé tonality.tonic",
                  d, ["lockings.tonality.tonic:", "clé pointée interdite",
                      "'tonality'", "premier niveau"]))

    d = valid_candidate(); d["lockings"] = {"duration.bars": 16}
    cases.append(("locking pointé duration.bars",
                  d, ["lockings.duration.bars:", "clé pointée interdite",
                      "'duration'", "premier niveau"]))

    d = valid_candidate(); d["duration"] = {"bars": 16}
    cases.append(("duration sans target_seconds",
                  d, ["duration.target_seconds:", "champ requis manquant",
                      "forme attendue"]))

    d = valid_candidate(); d["lockings"] = {"duration": {"bars": 16}}
    cases.append(("locking duration invalide (sans target_seconds)",
                  d, ["lockings.duration:", "valeur verrouillée",
                      "duration.target_seconds"]))

    d = valid_candidate(); d["lockings"] = {"tonality": {"tonic": "C"}}
    cases.append(("locking tonality invalide (mode manquant)",
                  d, ["lockings.tonality:", "valeur verrouillée"]))

    d = valid_candidate(); d["tonality"] = {"tonic": "X", "mode": "major"}
    cases.append(("tonic hors vocabulaire",
                  d, ["tonality.tonic:", "tonique hors vocabulaire", "attendue"]))

    d = valid_candidate(); d["tonality"] = {"tonic": "C", "mode": "weirdian"}
    cases.append(("mode hors vocabulaire",
                  d, ["tonality.mode:", "mode hors vocabulaire", "attendue"]))

    d = valid_candidate(); d["notes"] = ["do", "ré"]
    cases.append(("champ inconnu hors schéma",
                  d, ["notes:", "champ inconnu hors schéma", "attendus"]))

    for name, data, substrings in cases:
        expect_rejected(name, data, substrings)

    # ------------------------------------------------------------------ #
    # 3. Prompt système : types par champ, règle de verrouillage, exemple
    # ------------------------------------------------------------------ #
    prompt = build_system_prompt()
    for fragment in [
        "schema_version : chaîne requise",
        "style_frame : chaîne requise",
        "form : chaîne requise parmi",
        "instrumentation : liste JSON requise NON VIDE",
        "duration : objet requis",
        "target_seconds (nombre requis",
        "bars? (entier",
        "tonality : objet requis",
        "desired_motifs_traits : liste JSON facultative",
        "constraints : liste JSON facultative",
        "lockings : objet facultatif",
        "acceptance_criteria : liste JSON requise NON VIDE",
        "premier niveau",
        '"tonality.tonic"',
        '"duration.bars"',
        "piano",
        "major",
        "binary",
    ]:
        check(f"prompt système contient {fragment!r}", fragment in prompt)

    # Exemple valide du prompt : extraire le JSON et le repasser au validateur.
    marker = "Exemple complet et valide"
    check("prompt système annonce un exemple valide", marker in prompt)
    example_obj = None
    if marker in prompt:
        tail = prompt.split(marker, 1)[1]
        start = tail.index("{")
        example_obj, _ = json.JSONDecoder().raw_decode(tail[start:])
    check("exemple du prompt extrait en JSON", isinstance(example_obj, dict))
    if isinstance(example_obj, dict):
        check("exemple du prompt : exactement INTENT_FIELDS",
              set(example_obj) == set(INTENT_FIELDS),
              f"champs={sorted(example_obj)!r}")
        try:
            example_intent = validate_intent(example_obj)
            check("exemple du prompt passe validate_intent", True)
            check("exemple du prompt canonisé == lui-même (forme exacte)",
                  example_intent.to_dict() == example_obj,
                  f"obtenu={example_intent.to_dict()!r}")
        except IntentRejected as exc:
            check("exemple du prompt passe validate_intent", False,
                  "; ".join(exc.errors))

    # ------------------------------------------------------------------ #
    # 4. Réessais comptés (transport factice, aucun réseau)
    # ------------------------------------------------------------------ #
    repo_root, cwd = empty_dirs()
    valid_json = json.dumps(valid_candidate()["lockings"] and valid_candidate())
    faulty = valid_candidate(); faulty["instrumentation"] = "piano"
    faulty_json = json.dumps(faulty)
    user_prompt = f"composer une pièce binaire ; marqueur {USER_MARKER}"

    # 4a. invalide -> valide, dans le plafond.
    fake = FakeTransport([faulty_json, valid_json])
    intent2, report2 = intent_from_prompt(
        user_prompt, transport=fake, repo_root=repo_root, cwd=cwd,
        environ=llm_env())
    check("invalide->valide : exactement 2 appels transport",
          fake.calls == 2, f"appels={fake.calls}")
    check("invalide->valide : compteur <= plafond MAX_ATTEMPTS",
          fake.calls <= MAX_ATTEMPTS)
    check("invalide->valide : Intent retenu canonisé",
          intent2.to_dict() == expected)
    check("invalide->valide : attempts consignés (rejected, accepted)",
          [a.outcome for a in report2.attempts] == ["rejected", "accepted"],
          f"outcomes={[a.outcome for a in report2.attempts]!r}")
    check("invalide->valide : selected_attempt == 2",
          report2.selected_attempt == 2)
    check("invalide->valide : motifs du 1er essai joints au prompt de correction",
          "Correction requise" in fake.prompts[1]
          and "instrumentation:" in fake.prompts[1])
    check_no_secret("invalide->valide", report2)

    # 4b. invalide persistant : échec explicite après exactement le plafond.
    fake3 = FakeTransport([faulty_json] * 10)
    try:
        intent_from_prompt(user_prompt, transport=fake3, repo_root=repo_root,
                           cwd=cwd, environ=llm_env())
        check("invalide persistant : IntentRejected explicite", False,
              "aucune exception levée")
    except IntentRejected as exc:
        joined = "; ".join(exc.errors)
        check("invalide persistant : échec explicite (épuisement nommé)",
              "épuisement" in joined, joined)
        check("invalide persistant : aucun Intent promu (report sans sha Intent)",
              exc.report is not None and exc.report.intent_sha256 is None
              and exc.report.selected_attempt is None)
        check("invalide persistant : exactement MAX_ATTEMPTS appels transport",
              fake3.calls == MAX_ATTEMPTS,
              f"appels={fake3.calls} plafond={MAX_ATTEMPTS}")
        check("invalide persistant : compteur jamais au-dessus du plafond",
              fake3.calls <= MAX_ATTEMPTS)
        check("invalide persistant : MAX_ATTEMPTS attempts rejetés consignés",
              exc.report is not None
              and [a.outcome for a in exc.report.attempts]
              == ["rejected"] * MAX_ATTEMPTS,
              f"attempts={exc.report.attempts if exc.report else None!r}")
        if exc.report is not None:
            check_no_secret("invalide persistant (échec)", exc.report)

    # 4c. Plafond resserré à 2 : exactement 2 appels, jamais davantage.
    fake2 = FakeTransport([faulty_json] * 10)
    try:
        intent_from_prompt(user_prompt, transport=fake2, repo_root=repo_root,
                           cwd=cwd, environ=llm_env(), max_attempts=2)
        check("plafond=2 : IntentRejected explicite", False, "aucune exception")
    except IntentRejected:
        check("plafond=2 : exactement 2 appels transport",
              fake2.calls == 2, f"appels={fake2.calls}")

    # 4d. Sans configuration LLM (environ vide, aucun .env) : refus explicite,
    #     zéro appel transport possible (aucun réseau, aucun .env requis).
    try:
        intent_from_prompt(user_prompt, transport=FakeTransport([valid_json]),
                           repo_root=repo_root, cwd=cwd, environ={})
        check("sans config LLM : LLMUnavailable explicite", False,
              "aucune exception levée")
    except Exception as exc:  # LLMUnavailable attendu, nommé ci-dessous
        check("sans config LLM : LLMUnavailable explicite",
              type(exc).__name__ == "LLMUnavailable", f"reçu {type(exc).__name__}")

    print(f"\n{_checks} contrôles, {len(_failures)} échec(s).")
    if _failures:
        print("GARDE-FOU ROUGE :")
        for failure in _failures:
            print(f"  - {failure}")
        return 1
    print("GARDE-FOU VERT : contrat Intent verrouillé "
          f"(forme exacte, {len(cases)} formes fautives rejetées nommément, "
          f"prompt système conforme, réessais comptés ≤ {MAX_ATTEMPTS}).")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
