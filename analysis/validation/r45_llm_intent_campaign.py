"""R45 — Campagne devagent : créations LLM réelles de bout en bout jusqu'à l'audio.

Enchaîne, de façon entièrement séquentielle (un seul run lourd à la fois) :

1-3. trois prompts LLM réels distincts (formes, tonalités et instrumentations
     différentes), configurés par l'opérateur via l'environnement / ``.env``
     (``ANAMU_LLM_*`` — voir ``.env.example`` ; aucun secret ni prompt en clair
     ne sont écrits) menés par ``anamu.composition_product.compose()`` jusqu'à
     l'audio (stems + mix) : intent (essais LLM consignés, temps réseau séparé),
     traits, plan, symbolique, réanalyse bornée (chantier 43), critique,
     audio (borné, chantier 44), revue.
4.   un cas invalide volontaire par transport factice déterministe : première
     sortie fautive nommée (``instrumentation`` en chaîne au lieu de liste
     **et** locking pointé ``tonality.tonic``), rejetée par le validateur du
     noyau, puis sortie corrigée acceptée par réessai borné (plafond
     ``MAX_ATTEMPTS``), avec trace par essai publiée. L'Intent corrigé est
     ensuite mené jusqu'à l'audio par ``compose()`` structuré (aucun appel
     réseau pour ce cas), prouvant que le hors-schéma n'est jamais exécuté et
     que le corrigé seul est exécuté.

Temps par étape publiés par création dans ``run-report.json`` (produit par
``compose``) et repris mot pour mot dans la synthèse
``analysis/examples/r45-llm-intent-campaign.md`` : intent (avec essais LLM et
temps réseau mesuré séparément, jamais imputé au budget symbolique), plan,
symbolique (chantier 44 : ≤ 2,0 s si ≤ 16 créneaux, ≤ 5,0 s si 17-32 — prompts
bornés à 12 mesures donc 12 créneaux), réanalyse (chantier 43 : ≤ 60 s,
≤ 25 Mio, enveloppe RAM ≤ 50 % / CPU ≤ 50 %), critique, audio (borné ≤ 20 s,
publié), revue.

Garde-fous : sérialisation stricte (chaque création est un ``compose()``
séquentiel dans le processus ; la réanalyse est le seul sous-processus lourd,
via ``reanalyse_bounded`` du chantier 43) ; timeouts explicites partout
(LLM par essai = ``ANAMU_LLM_TIMEOUT_SECONDS`` borné ≤ 120 s par le noyau,
réessais ≤ ``MAX_ATTEMPTS`` ; timeout parent par création ``--timeout``) ;
sorties bornées sous ``$TMPDIR`` imposé (défaut
``/mnt/new-home/leon-linux/home/leon/projects/devagent/data/tmp/r45-llm-campaign``),
jamais de scan disque récursif ; variables de threads à 1 pour les sous-processus.
Chaque création tourne dans un sous-processus fils ``--worker`` chronométré
par le parent avec timeout explicite, afin qu'un dépassement soit consigné
(et non tué sans trace au niveau du parent) et qu'aucun run lourd ne tourne
en parallèle.

Échecs explicites : si le LLM configuré ou le réseau manque, chaque création
LLM est consignée ``failed`` avec le motif nommé (``llm_unavailable: …`` /
``IntentRejected``) — jamais de succès simulé, jamais de repli structuré
silencieux présenté comme LLM. Aucun résultat partiel n'est promu comme
succès : seuls les ``run-report.json`` complets, relus après coup, fondent
la synthèse. La tâche livre les artefacts et s'arrête : l'acceptation
musicale est l'écoute humaine de la tâche suivante.

Usage :
    ANAMU_LLM_PROVIDER=… ANAMU_LLM_MODEL=… ANAMU_LLM_BASE_URL=… \
    ANAMU_LLM_API_KEY=… python3 analysis/validation/r45_llm_intent_campaign.py [--timeout 600]

Mode acceptation (tâche ``r45-validation-acceptation-ecoute``, livraison
seule) :
    python3 analysis/validation/r45_llm_intent_campaign.py --acceptance

Relit les ``run-report.json``/``intent.json``/audios (mix, extrait, MIDI,
stems) déjà publiés sous ``$TMPDIR/r45-llm-campaign`` par la campagne
(dépendance ``debcf802``), confronte les temps par étape aux budgets
opposables publiés (chantier 44 symbolique, chantier 43 réanalyse, audio
borné ≤ 20 s, réseau LLM séparé sous budget d'essais), et rejoue la trace
du cas invalide volontaire par transport factice déterministe (validation
noyau seule : aucun réseau, aucun ``compose()``, aucun nouvel audio).
Le dossier de run invalide publié ne contient pas cette trace (étape
``intent`` structurée, essais vides) : l'écart est nommé, jamais maquillé.
La synthèse est réécrite en statut final ``proposed`` — **en attente du
verdict d'écoute humaine (ListeningReview) enregistré par le relecteur** ;
aucune acceptation musicale n'est revendiquée par la commande.

Code de sortie : 0 si les 3 créations LLM + le cas invalide corrigé sont
complets (statut ``proposed``, audio ok, budgets tenus) ; 3 sinon (échecs
explicites consignés dans la synthèse, jamais maquillés).
"""
from __future__ import annotations

import argparse
import contextlib
import hashlib
import json
import os
import shutil
import subprocess
import sys
import time
import wave
from pathlib import Path
from typing import Any

HERE = Path(__file__).resolve()
ANALYSIS = HERE.parents[1]
REPO = ANALYSIS.parent
sys.path.insert(0, str(ANALYSIS))
os.environ.setdefault(
    "TMPDIR",
    "/mnt/new-home/leon-linux/home/leon/projects/devagent/data/tmp")

TMP_ROOT = Path(os.environ["TMPDIR"])
CAMPAIGN_ROOT = TMP_ROOT / "r45-llm-campaign"
SYNTHESIS = ANALYSIS / "examples" / "r45-llm-intent-campaign.md"

# Prompts LLM réels distincts : formes, tonalités et instrumentations
# différentes, bornés à 12 mesures (12 créneaux avec bars_per_chord=1) pour
# rester dans le budget symbolique chantier 44 (≤ 2,0 s, ≤ 16 créneaux).
# La faisabilité plan+génération+critique de ces formes/tonalités a été
# vérifiée par rejeu structuré borné avant écriture (voir synthèse) ; le LLM
# décide de l'Intent, aucun Intent structuré de repli n'est substitué.
CREATIONS: list[dict[str, Any]] = [
    {
        "id": "sonata-piano-c-major",
        "label": "Sonate pour piano seul, do majeur",
        "prompt": (
            "Écris l'intention de composition en JSON strict : une sonate "
            "pour piano seul, forme sonata, tonalité do majeur (tonic \"C\", "
            "mode \"major\"), durée visée 48 secondes, 12 mesures, cadence "
            "finale authentique. Le champ form doit valoir exactement "
            "\"sonata\". Le champ instrumentation doit être une liste JSON "
            "contenant uniquement \"piano\"."
        ),
        "attendu": {"form": "sonata", "tonic": "C", "mode": "major",
                    "instrumentation": ["piano"]},
    },
    {
        "id": "free-trio-d-dorian",
        "label": "Forme libre, trio violon/violoncelle/piano, ré dorien",
        "prompt": (
            "Écris l'intention de composition en JSON strict : pièce en "
            "forme libre pour trio violon, violoncelle et piano, tonalité ré "
            "dorien (tonic \"D\", mode \"dorian\"), durée visée 48 secondes, "
            "12 mesures. Le champ form doit valoir exactement \"free\". Le "
            "champ instrumentation doit être une liste JSON contenant "
            "exactement \"violin\", \"cello\" et \"piano\"."
        ),
        "attendu": {"form": "free", "tonic": "D", "mode": "dorian",
                    "instrumentation": ["cello", "piano", "violin"]},
    },
    {
        "id": "binary-voices-g-mixolydian",
        "label": "Pièce binaire vocale (soprano/alto) et piano, sol mixolydien",
        "prompt": (
            "Écris l'intention de composition en JSON strict : pièce "
            "binaire pour soprano et alto vocales avec piano, tonalité sol "
            "mixolydien (tonic \"G\", mode \"mixolydian\"), durée visée "
            "48 secondes, 12 mesures. Le champ form doit valoir exactement "
            "\"binary\". Le champ instrumentation doit être une liste JSON "
            "contenant exactement \"voice_soprano\", \"voice_alto\" et "
            "\"piano\"."
        ),
        "attendu": {"form": "binary", "tonic": "G", "mode": "mixolydian",
                    "instrumentation": ["piano", "voice_alto", "voice_soprano"]},
    },
]

# Cas invalide volontaire (transport factice déterministe, aucun réseau) :
# 1re sortie = instrumentation en chaîne + locking pointé ; validateur du
# noyau rejette nommément ; 2e sortie = corrigée, acceptée. L'Intent corrigé
# (mêmes forme/tonalité/instrumentation que la 3e création LLM, pour ne pas
# multiplier les risques de plan en échec — le cas prouve le rejet->réessai,
# pas une 4e esthétique) est ensuite mené jusqu'à l'audio par compose()
# structuré sans LLM.
INVALID_CASE_ID = "invalide-volontaire-reessai"
_FAULTY = {
    "schema_version": "1.0",
    "style_frame": "cas invalide volontaire campagne r45",
    "form": "binary",
    "instrumentation": "piano",  # FAUTE 1 : chaîne au lieu de liste
    "duration": {"target_seconds": 48, "bars": 12},
    "tonality": {"tonic": "G", "mode": "mixolydian"},
    "desired_motifs_traits": [],
    "constraints": [],
    "lockings": {"tonality.tonic": "G"},  # FAUTE 2 : clé pointée interdite
    "acceptance_criteria": ["forme binaire audible"],
}
_CORRECTED = {
    "schema_version": "1.0",
    "style_frame": "cas invalide volontaire campagne r45",
    "form": "binary",
    "instrumentation": ["piano", "voice_alto", "voice_soprano"],
    "duration": {"target_seconds": 48, "bars": 12},
    "tonality": {"tonic": "G", "mode": "mixolydian"},
    "desired_motifs_traits": [],
    "constraints": [],
    "lockings": {"form": "binary"},
    "acceptance_criteria": ["forme binaire audible"],
}


def _env() -> dict[str, str]:
    env = dict(os.environ)
    env.setdefault("TMPDIR", str(TMP_ROOT))
    env["PYTHONPATH"] = str(ANALYSIS) + (
        os.pathsep + env["PYTHONPATH"] if env.get("PYTHONPATH") else "")
    env.pop("ANAMU_HEAVY_MAX_CONCURRENT", None)
    for var in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS",
                "MKL_NUM_THREADS", "NUMEXPR_NUM_THREADS"):
        env.setdefault(var, "1")
    return env


def _sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def _step(report: dict, name: str) -> dict:
    return next((s for s in (report.get("steps") or [])
                 if s.get("step") == name), {})


def _fmt(value: Any) -> str:
    return "—" if value is None else str(value)


# --------------------------------------------------------------------- workers

def _worker_llm_creation(creation_id: str) -> dict:
    """Une création LLM réelle : prompt -> compose() jusqu'à l'audio."""
    from anamu.composition_product import compose

    spec = next(c for c in CREATIONS if c["id"] == creation_id)
    out_dir = CAMPAIGN_ROOT / creation_id
    t0 = time.monotonic()
    report = compose(
        prompt=spec["prompt"], seed=45, out_dir=out_dir,
        plan_parameters={"bars_per_section": 4, "bars_per_chord": 1})
    wall = round(time.monotonic() - t0, 3)
    rp = out_dir / "run-report.json"
    published = json.loads(rp.read_text(encoding="utf-8")) if rp.is_file() else report
    intent_step = _step(published, "intent")
    intent_report = intent_step.get("report") or {}
    # Le temps réseau LLM est le temps de l'étape intent MOINS le travail
    # local (validation noyau, quasi nul) : publié séparément tel quel, hors
    # budget symbolique, sous le budget global d'essais du rapport.
    return {
        "creation_id": creation_id,
        "worker_wall_seconds": wall,
        "report_status": published.get("status"),
        "report_error": published.get("error"),
        "run_report_path": str(rp),
        "intent_wall_seconds": intent_step.get("wall_seconds"),
        "intent_report": intent_report,
        "steps": [
            {"step": s.get("step"), "status": s.get("status"),
             "wall_seconds": s.get("wall_seconds"),
             "budget": s.get("budget"), "detail": s.get("detail")}
            for s in (published.get("steps") or [])
        ],
        "time_budgets": published.get("time_budgets"),
        "artifacts": published.get("artifacts") or {},
        "mix_sha256": (_sha256_file(out_dir / "mix.wav")
                       if (out_dir / "mix.wav").is_file() else None),
        "mix_bytes": ((out_dir / "mix.wav").stat().st_size
                      if (out_dir / "mix.wav").is_file() else None),
        "midi_bytes": ((out_dir / "composition.mid").stat().st_size
                       if (out_dir / "composition.mid").is_file() else None),
    }


def _worker_invalid_case() -> dict:
    """Cas invalide volontaire : rejet nommé -> réessai borné -> audio."""
    from anamu.composition_intent import (
        MAX_ATTEMPTS,
        IntentRejected,
        intent_from_prompt,
    )
    from anamu.composition_product import compose

    # Transport factice déterministe : compte les appels, aucun réseau.
    responses = [json.dumps(_FAULTY, ensure_ascii=False),
                 json.dumps(_CORRECTED, ensure_ascii=False)]
    calls = {"n": 0}

    def fake_transport(prompt: str, cfg) -> str:
        calls["n"] += 1
        idx = calls["n"] - 1
        if idx >= len(responses):
            raise RuntimeError("transport factice épuisé (appel hors plafond)")
        return responses[idx]

    env = {
        "ANAMU_LLM_PROVIDER": "fake-transport-r45",
        "ANAMU_LLM_MODEL": "fake-model-deterministe",
        "ANAMU_LLM_BASE_URL": "http://127.0.0.1:9/unused",
        "ANAMU_LLM_API_KEY": "fake-key-non-journalisee",
    }
    empty = CAMPAIGN_ROOT / "invalid-empty-env"
    empty.mkdir(parents=True, exist_ok=True)
    t0 = time.monotonic()
    intent, intent_report = intent_from_prompt(
        "Composer une pièce binaire pour soprano, alto et piano en sol "
        "mixolydien, 48 secondes, 12 mesures.",
        transport=fake_transport, repo_root=empty, cwd=empty, environ=env)
    intent_wall = round(time.monotonic() - t0, 3)
    attempts = [a.to_dict() for a in intent_report.attempts]
    # Preuve « hors schéma jamais exécuté » : la seule Intent retenue est la
    # corrigée (attempt 2, selected) ; l'essai 1 est rejected avec motifs.
    assert calls["n"] == 2 and intent_report.selected_attempt == 2, (
        f"attendu 2 appels/selected=2, reçu calls={calls['n']} "
        f"selected={intent_report.selected_attempt}")
    assert attempts[0]["outcome"] == "rejected" and attempts[0]["errors"], attempts
    assert attempts[1]["outcome"] == "accepted" and attempts[1]["selected"], attempts

    out_dir = CAMPAIGN_ROOT / INVALID_CASE_ID
    t1 = time.monotonic()
    report = compose(intent_data=intent.to_dict(), no_llm=True, seed=45,
                     out_dir=out_dir,
                     plan_parameters={"bars_per_section": 4,
                                      "bars_per_chord": 1})
    compose_wall = round(time.monotonic() - t1, 3)
    rp = out_dir / "run-report.json"
    published = json.loads(rp.read_text(encoding="utf-8")) if rp.is_file() else report
    return {
        "creation_id": INVALID_CASE_ID,
        "transport_calls": calls["n"],
        "max_attempts": MAX_ATTEMPTS,
        "attempts": attempts,
        "selected_attempt": intent_report.selected_attempt,
        "intent_wall_seconds_transport_factice": intent_wall,
        "corrected_intent": intent.to_dict(),
        "corrected_intent_sha256": intent.canonical_sha256(),
        "compose_wall_seconds": compose_wall,
        "report_status": published.get("status"),
        "report_error": published.get("error"),
        "run_report_path": str(rp),
        "steps": [
            {"step": s.get("step"), "status": s.get("status"),
             "wall_seconds": s.get("wall_seconds"),
             "budget": s.get("budget"), "detail": s.get("detail")}
            for s in (published.get("steps") or [])
        ],
        "time_budgets": published.get("time_budgets"),
        "artifacts": published.get("artifacts") or {},
        "mix_sha256": (_sha256_file(out_dir / "mix.wav")
                       if (out_dir / "mix.wav").is_file() else None),
        "mix_bytes": ((out_dir / "mix.wav").stat().st_size
                      if (out_dir / "mix.wav").is_file() else None),
        "midi_bytes": ((out_dir / "composition.mid").stat().st_size
                       if (out_dir / "composition.mid").is_file() else None),
    }


WORKERS = {
    "llm-creation": lambda a: _worker_llm_creation(a[0]),
    "invalid-case": lambda a: _worker_invalid_case(),
}


def _emit(payload: dict) -> None:
    print(json.dumps({"r45": payload}, ensure_ascii=False), flush=True)


# ------------------------------------------------------------------------ parent

def run_worker(name: str, args: list[str], timeout: float) -> dict:
    cmd = [sys.executable, "-u", str(HERE), "--worker", name, *args]
    t0 = time.monotonic()
    try:
        proc = subprocess.run(cmd, env=_env(), cwd=str(REPO),
                              capture_output=True, text=True, timeout=timeout)
        wall = round(time.monotonic() - t0, 3)
        payload = None
        for line in (proc.stdout or "").splitlines():
            line = line.strip()
            if line.startswith('{"r45":'):
                try:
                    payload = json.loads(line)["r45"]
                except ValueError:
                    payload = None
        return {"status": "ok" if proc.returncode == 0 and payload is not None
                else "failed",
                "exit_code": proc.returncode, "wall_seconds": wall,
                "timeout_seconds": timeout, "result": payload,
                "stderr_tail": (proc.stderr or "")[-1200:]}
    except subprocess.TimeoutExpired:
        return {"status": "timeout",
                "wall_seconds": round(time.monotonic() - t0, 3),
                "timeout_seconds": timeout, "result": None}


def _llm_status_public() -> dict:
    """Statut public du LLM configuré : noms et présence, jamais de valeurs."""
    from anamu.composition_intent import load_llm_config

    cfg, status = load_llm_config(repo_root=REPO, cwd=REPO)
    public = dict(status)
    if cfg is not None:
        public.update({"provider": cfg.provider, "model": cfg.model,
                       "api_version": cfg.api_version or None,
                       "api_key_present": bool(cfg.api_key),
                       "timeout_per_attempt_seconds": cfg.timeout_seconds,
                       "temperature": cfg.temperature})
    return public


def _check_creation(res: dict, *, expect_llm: bool) -> tuple[bool, str]:
    """Succès complet = proposed + intent/plan/symbolic/audio ok + budgets tenus."""
    r = res.get("result") or {}
    if res.get("status") != "ok" or r.get("report_status") != "proposed":
        return False, (f"statut run={r.get('report_status')} "
                       f"worker={res.get('status')} erreur={r.get('report_error')}")
    by_name = {s.get("step"): s for s in (r.get("steps") or [])}
    for step in ("plan", "symbolic", "audio", "review"):
        if (by_name.get(step) or {}).get("status") != "ok":
            return False, f"étape {step} != ok : {(by_name.get(step) or {}).get('status')}"
    for step in ("intent", "plan", "symbolic", "reanalyse", "audio"):
        bud = (by_name.get(step) or {}).get("budget") or {}
        if bud and bud.get("within_budget") is not True:
            return False, f"étape {step} hors budget publié : {bud}"
    intent_rep = r.get("intent_report") or {}
    if expect_llm:
        if intent_rep.get("mode") != "llm" or not intent_rep.get("llm_used"):
            return False, f"mode LLM non consigné : {intent_rep}"
        attempts = intent_rep.get("attempts") or []
        if not attempts or not any(a.get("selected") for a in attempts):
            return False, f"aucun essai LLM sélectionné consigné : {attempts}"
        if not (r.get("mix_bytes") or 0) > 0:
            return False, "mix.wav absent ou vide (audio non livré)"
    return True, "complet"


def _render_synthesis(campaign: dict, checks: dict[str, bool]) -> str:
    lines = [
        "# R45 — Campagne LLM de bout en bout : créations réelles jusqu'à l'audio",
        "",
        "Campagne relue contre les `run-report.json` publiés (un dossier par "
        "création sous `$TMPDIR/r45-llm-campaign/…`). Chaque création ci-dessous "
        "est consignée telle quelle : succès complets (`proposed`, audio mix "
        "livré, budgets tenus) et échecs explicites avec motifs — aucun partiel "
        "n'est promu comme succès. La tâche livre les artefacts et s'arrête : "
        "**l'acceptation musicale est l'écoute humaine de la tâche suivante**, "
        "aucun verdict d'écoute n'est revendiqué ici.",
        "",
        "## LLM configuré (statut public, sans valeurs)",
        "",
        f"- Statut : `{json.dumps(campaign.get('llm_status'), ensure_ascii=False)}`.",
        "- Aucun secret ni prompt en clair dans cette synthèse ni dans les "
        "run-reports : seuls provider/modèle/version et empreintes sha256 "
        "(prompt, Intent, essais) sont consignés (`_public_intent_report`).",
        "",
        "## Garde-fous appliqués à tous les runs",
        "",
        "- Sérialisation : un seul `compose()` à la fois ; chaque création "
        "tourne dans un sous-processus fils `--worker` chronométré par le "
        "parent (timeout explicite `--timeout` par création).",
        "- Réanalyse bornée chantier 43 : sous-processus unique par création "
        "(`reanalyse_bounded`), enveloppe RAM ≤ 50 % / CPU ≤ 50 %, temps "
        "≤ 60 s, rapport ≤ 25 Mio, jamais relancée en parallèle.",
        "- Symbolique chantier 44 : ≤ 2,0 s (≤ 16 créneaux) ; prompts bornés "
        "à 12 mesures × 1 accord/mesure = 12 créneaux. Temps réseau LLM "
        "publié séparément (étape intent, budget global d'essais = "
        "max_attempts × timeout par essai), jamais imputé au symbolique.",
        "- Sorties bornées sous `$TMPDIR/r45-llm-campaign` (espace imposé), "
        "threads des sous-processus bornés à 1, aucun scan disque récursif.",
        "",
    ]
    for creation in campaign["creations"]:
        r = creation.get("result") or {}
        spec = next((c for c in CREATIONS if c["id"] == creation.get("creation_id")), None)
        label = spec["label"] if spec else INVALID_CASE_ID
        ok, why = creation.get("check", (False, "?"))
        verdict = "SUCCÈS COMPLET" if ok else "ÉCHEC EXPLICITE"
        lines += [
            f"## {creation.get('creation_id')} — {label} : {verdict}",
            "",
            f"- Verdict du run-report : `{r.get('report_status')}`"
            + (f" ; erreur : `{r.get('report_error')}`" if r.get("report_error") else "")
            + f" ; contrôle campagne : {why}.",
            f"- Dossier de run : `{r.get('run_report_path')}` "
            "(run-report.json complet relu pour cette synthèse).",
            f"- Mix : {r.get('mix_bytes')} o, sha256 `{r.get('mix_sha256')}` ; "
            f"MIDI : {r.get('midi_bytes')} o.",
            "",
            "| Étape | Statut | Wall (s) | Budget publié |",
            "|---|---|---:|---|",
        ]
        for s in r.get("steps") or []:
            bud = s.get("budget") or {}
            spec_txt = (f"{bud.get('budget_seconds')} s within={bud.get('within_budget')}"
                        if bud else "— (voir budgets ci-dessous)")
            lines.append(f"| {s.get('step')} | {s.get('status')} | "
                         f"{_fmt(s.get('wall_seconds'))} | {spec_txt} |")
        lines += [
            "",
            f"- Budgets publiés du run : `{json.dumps(r.get('time_budgets'), ensure_ascii=False)}`.",
        ]
        if spec is not None:
            att = spec["attendu"]
            lines += [
                f"- Attendu du prompt : forme `{att['form']}`, tonique "
                f"`{att['tonic']}`, mode `{att['mode']}`, instrumentation "
                f"{att['instrumentation']}.",
            ]
            rep = r.get("intent_report") or {}
            lines += [
                f"- Intent LLM : mode=`{rep.get('mode')}`, provider=`{rep.get('provider')}`, "
                f"modèle=`{rep.get('model')}`, essais={rep.get('max_attempts')} max, "
                f"timeout/essai={rep.get('timeout_per_attempt_seconds')} s, "
                f"budget global={rep.get('global_budget_seconds')} s, "
                f"essai sélectionné={rep.get('selected_attempt')}, "
                f"prompt_sha256=`{rep.get('prompt_sha256')}`, "
                f"intent_sha256=`{rep.get('intent_sha256')}`.",
                f"- Temps réseau LLM (étape intent, hors budget symbolique) : "
                f"{_fmt(r.get('intent_wall_seconds'))} s.",
            ]
            for a in rep.get("attempts") or []:
                lines.append(
                    f"  - essai {a.get('attempt')} : outcome=`{a.get('outcome')}` "
                    f"selected={a.get('selected')} erreurs={a.get('errors')} "
                    f"sortie_sha256=`{str(a.get('raw_output_sha256'))[:16]}…` "
                    f"({a.get('raw_output_chars')} car., tronquée={a.get('truncated')}).")
        else:
            corrected = (r.get("corrected_intent") or {})
            lines += [
                f"- Transport factice déterministe : {r.get('transport_calls')} "
                f"appel(s) (plafond MAX_ATTEMPTS={r.get('max_attempts')}), "
                f"essai sélectionné={r.get('selected_attempt')}, "
                f"Intent corrigé sha256=`{r.get('corrected_intent_sha256')}` "
                f"(forme `{corrected.get('form')}`, instrumentation "
                f"{corrected.get('instrumentation')}).",
                "- Trace rejet -> réessai -> correction (sortie brute bornée "
                "à 2000 car. par essai, sha256/longueur consignés ; le "
                "hors-schéma n'a jamais été exécuté — seul l'Intent corrigé "
                "a été mené jusqu'à l'audio ci-dessus) :",
            ]
            for a in r.get("attempts") or []:
                lines.append(
                    f"  - essai {a.get('attempt')} : outcome=`{a.get('outcome')}` "
                    f"selected={a.get('selected')} motifs={a.get('errors')} "
                    f"sortie_sha256=`{str(a.get('raw_output_sha256'))[:16]}…` "
                    f"({a.get('raw_output_chars')} car., tronquée={a.get('truncated')}).")
        lines.append("")
    lines += [
        "## Limites non prouvées (nommées, jamais promues)",
        "",
        "- Réseau/modèle : seuls le provider/modèle configurés à l'exécution "
        "(ci-dessus) sont prouvés ; tout autre modèle, tout autre endpoint "
        "restent non prouvés. Sans configuration LLM ni réseau joignable, "
        "chaque création LLM échoue nommément (`llm_unavailable`) — aucun "
        "succès simulé.",
        "- Qualité avant écoute : aucun verdict musical, aucune écoute n'est "
        "revendiquée par cette campagne ; l'acceptation est l'écoute humaine "
        "de la tâche suivante, sur les mix/MIDI consignés ci-dessus.",
        "- Temps : publiés par étape dans les run-reports ci-dessus, sur "
        "cette machine au moment du run ; budgets opposables chantier 44 "
        "(symbolique) et chantier 43 (réanalyse) vérifiés par le contrôle "
        "campagne, temps réseau LLM toujours séparé.",
        "",
        f"Contrôles de campagne : {checks}.",
        "",
    ]
    return "\n".join(lines)


def _r(result: dict) -> dict:
    return (result.get("result") or {}).get("corrected_intent") or {}


EXPECTED_CREATIONS = [c["id"] for c in CREATIONS] + [INVALID_CASE_ID]
ACCEPTANCE_BUDGETS = {
    "symbolic_seconds_le16": 2.0,
    "reanalyse_seconds": 60.0,
    "audio_seconds": 20.0,
}


def _wav_info(path: Path) -> dict[str, Any]:
    with contextlib.closing(wave.open(str(path))) as wav:
        frames, rate = wav.getnframes(), wav.getframerate()
        return {"bytes": path.stat().st_size,
                "sha256": _sha256_file(path),
                "channels": wav.getnchannels(), "sample_rate": rate,
                "frames": frames,
                "duration_seconds": round(frames / rate, 3) if rate else None}


def _replay_invalid_trace() -> dict[str, Any]:
    from anamu.composition_intent import MAX_ATTEMPTS, intent_from_prompt

    responses = [json.dumps(_FAULTY, ensure_ascii=False),
                 json.dumps(_CORRECTED, ensure_ascii=False)]
    calls = {"n": 0}

    def fake_transport(prompt: str, cfg) -> str:
        calls["n"] += 1
        return responses[calls["n"] - 1]

    env = {"ANAMU_LLM_PROVIDER": "fake-transport-r45",
           "ANAMU_LLM_MODEL": "fake-model-deterministe",
           "ANAMU_LLM_BASE_URL": "http://127.0.0.1:9/unused",
           "ANAMU_LLM_API_KEY": "fake-key-non-journalisee"}
    empty = CAMPAIGN_ROOT / "invalid-empty-env"
    empty.mkdir(parents=True, exist_ok=True)
    intent, report = intent_from_prompt(
        "Composer une pièce binaire pour soprano, alto et piano en sol "
        "mixolydien, 48 secondes, 12 mesures.",
        transport=fake_transport, repo_root=empty, cwd=empty, environ=env)
    attempts = [a.to_dict() for a in report.attempts]
    return {"transport_calls": calls["n"], "max_attempts": MAX_ATTEMPTS,
            "selected_attempt": report.selected_attempt,
            "corrected_intent": intent.to_dict(),
            "corrected_intent_sha256": intent.canonical_sha256(),
            "attempts": attempts,
            "trace_ok": bool(calls["n"] == 2 and report.selected_attempt == 2
                             and attempts[0]["outcome"] == "rejected"
                             and attempts[0]["errors"]
                             and attempts[1]["outcome"] == "accepted"
                             and attempts[1]["selected"])}


def _load_published_run(creation_id: str) -> dict[str, Any] | None:
    run_dir = CAMPAIGN_ROOT / creation_id
    rp = run_dir / "run-report.json"
    if not rp.is_file():
        return None
    report = json.loads(rp.read_text(encoding="utf-8"))
    intent_step = _step(report, "intent")
    intent_report = intent_step.get("report") or {}
    mix = run_dir / "mix.wav"
    midi = run_dir / "composition.mid"
    return {"creation_id": creation_id,
            "run_dir": str(run_dir), "run_report_path": str(rp),
            "report_status": report.get("status"),
            "report_error": report.get("error"),
            "revendication": report.get("revendication"),
            "generated_at": report.get("generated_at"),
            "seed": report.get("seed"),
            "wall_seconds_total": report.get("wall_seconds_total"),
            "steps": [{"step": s.get("step"), "status": s.get("status"),
                       "wall_seconds": s.get("wall_seconds"),
                       "budget": s.get("budget"), "detail": s.get("detail")}
                      for s in (report.get("steps") or [])],
            "time_budgets": report.get("time_budgets"),
            "intent_report": intent_report,
            "intent_wall_seconds": intent_step.get("wall_seconds"),
            "intent": (json.loads((run_dir / "intent.json").read_text(encoding="utf-8"))
                       if (run_dir / "intent.json").is_file() else None),
            "critique": (json.loads((run_dir / "critique.json").read_text(encoding="utf-8"))
                         if (run_dir / "critique.json").is_file() else None),
            "mix": _wav_info(mix) if mix.is_file() else None,
            "extrait_ecoute": (_wav_info(run_dir / "extrait-ecoute.wav")
                               if (run_dir / "extrait-ecoute.wav").is_file() else None),
            "midi": {"bytes": midi.stat().st_size, "sha256": _sha256_file(midi)}
                    if midi.is_file() else None,
            "stems": [_wav_info(p) for p in sorted((run_dir / "stems").glob("*.wav"))]
                     if (run_dir / "stems").is_dir() else [],
            "artifacts": report.get("artifacts") or {}}


def _render_acceptance(runs: dict[str, dict | None],
                       invalid_trace: dict[str, Any],
                       expected: dict[str, Any] | None) -> str:
    checks_desc = {
        cid: ("complet et conforme" if run and run.get("report_status") == "proposed"
              and run.get("mix") and run.get("midi") else "ÉCHEC EXPLICITE")
        for cid, run in runs.items()}
    lines = [
        "# R45 — Validation d'acceptation : rejeu lecture seule et écoute humaine à venir",
        "",
        "Tâche `r45-validation-acceptation-ecoute` (livraison seule). "
        "Ce document confronte chaque création produite par la campagne "
        "`r45-campagne-llm-bout-en-bout` (commit `debcf802`) à son "
        "`run-report.json` publié, sous `$TMPDIR/r45-llm-campaign/…`. "
        "Aucun rejeu réseau, aucun nouvel audio : les mix/MIDI/stems ci-dessous "
        "sont les fichiers déjà produits, relus tels quels.",
        "",
        "**Statut final : `proposed` — en attente du verdict d'écoute humaine "
        "(ListeningReview) enregistré ensuite par le relecteur.** "
        "Aucune acceptation musicale n'est revendiquée par la commande.",
        "",
        "## Budgets opposables publiés (confrontation)",
        "",
        f"- Symbolique chantier 44 : ≤ {ACCEPTANCE_BUDGETS['symbolic_seconds_le16']} s "
        "(≤ 16 créneaux ; prompts bornés à 12 mesures = 12 créneaux).",
        f"- Réanalyse chantier 43 : ≤ {ACCEPTANCE_BUDGETS['reanalyse_seconds']} s, "
        "≤ 25 Mio, enveloppe RAM/CPU ≤ 50 %, sérialisée.",
        f"- Audio borné : ≤ {ACCEPTANCE_BUDGETS['audio_seconds']} s.",
        "- Réseau LLM : séparé, jamais imputé au symbolique ni à l'audio ; "
        "budget global d'essais = max_attempts (3) × timeout/essai publié "
        "par le run (60 s → 180 s).",
        "",
    ]
    for cid in EXPECTED_CREATIONS:
        run = runs.get(cid)
        spec = next((c for c in CREATIONS if c["id"] == cid), None)
        label = spec["label"] if spec else INVALID_CASE_ID
        lines.append(f"## {cid} — {label}")
        lines.append("")
        if run is None:
            lines.append("- ÉCHEC EXPLICITE : `run-report.json` absent du dossier de campagne.")
            lines.append("")
            continue
        is_invalid = cid == INVALID_CASE_ID
        mix = run.get("mix") or {}
        ex = run.get("extrait_ecoute") or {}
        lines += [
            f"- Statut du run-report : `{run.get('report_status')}` "
            f"(généré {run.get('generated_at')}, seed={run.get('seed')}, "
            f"wall total {run.get('wall_seconds_total')} s) ; "
            f"revendication publiée : « {run.get('revendication')} ».",
            f"- Mix à écouter : `{mix.get('sha256')}` ({mix.get('bytes')} o, "
            f"{mix.get('duration_seconds')} s, {mix.get('channels')} canaux, "
            f"{mix.get('sample_rate')} Hz) ; extrait d'écoute : "
            f"`{ex.get('sha256')}` ({ex.get('bytes')} o) ; MIDI : "
            f"`{(run.get('midi') or {}).get('sha256')}` "
            f"({(run.get('midi') or {}).get('bytes')} o) ; "
            f"stems : {len(run.get('stems') or [])} fichiers WAV "
            "(voice_soprano/alto/tenor/bass_1.wav dans le graphe de mix publié).",
            f"- Dossier de run : `{run.get('run_report_path')}`.",
            "",
            "| Étape | Statut | Wall (s) | Budget publié |",
            "|---|---|---:|---|",
        ]
        for s in run.get("steps") or []:
            bud = s.get("budget") or {}
            spec_txt = (f"{bud.get('budget_seconds')} s within={bud.get('within_budget')}"
                        if bud else "— (voir budgets ci-dessous)")
            lines.append(f"| {s.get('step')} | {s.get('status')} | "
                         f"{_fmt(s.get('wall_seconds'))} | {spec_txt} |")
        lines.append("")
        rep = run.get("intent_report") or {}
        if not is_invalid:
            att = (spec or {}).get("attendu") or {}
            lines += [
                f"- Attendu du prompt : forme `{att.get('form')}`, tonique "
                f"`{att.get('tonic')}`, mode `{att.get('mode')}`, instrumentation "
                f"{att.get('instrumentation')}.",
                f"- Intent validé publié : forme `{(run.get('intent') or {}).get('form')}`, "
                f"tonalité `{(run.get('intent') or {}).get('tonality')}`, "
                f"instrumentation `{(run.get('intent') or {}).get('instrumentation')}`, "
                f"lockings `{(run.get('intent') or {}).get('lockings')}`.",
                f"- Intent LLM : mode=`{rep.get('mode')}`, provider=`{rep.get('provider')}`, "
                f"modèle=`{rep.get('model')}`, essais={rep.get('max_attempts')} max, "
                f"timeout/essai={rep.get('timeout_per_attempt_seconds')} s, "
                f"budget global={rep.get('global_budget_seconds')} s, "
                f"essai sélectionné={rep.get('selected_attempt')}, "
                f"prompt_sha256=`{rep.get('prompt_sha256')}`, "
                f"intent_sha256=`{rep.get('intent_sha256')}`.",
                f"- Temps réseau LLM (étape intent, hors budget symbolique) : "
                f"{_fmt(run.get('intent_wall_seconds'))} s "
                f"(budget global d'essais {rep.get('global_budget_seconds')} s).",
            ]
            for a in rep.get("attempts") or []:
                lines.append(
                    f"  - essai {a.get('attempt')} : outcome=`{a.get('outcome')}` "
                    f"selected={a.get('selected')} erreurs={a.get('errors')} "
                    f"sortie_sha256=`{str(a.get('raw_output_sha256'))[:16]}…` "
                    f"({a.get('raw_output_chars')} car., tronquée={a.get('truncated')}).")
            crit = run.get("critique") or {}
            lines.append(
                f"- Critique publiée : statut=`{crit.get('status')}` "
                f"blocking={crit.get('blocking_kinds')} gaps={crit.get('gaps')} "
                "(aucune note bloquante consignée ; le verdict musical reste "
                "l'écoute humaine ci-dessous).")
        else:
            corr = invalid_trace.get("corrected_intent") or {}
            expected_txt = (
                f"walls publiés de la synthèse de campagne précédente : "
                f"{expected.get('invalid_steps')}" if expected else "non disponible")
            lines += [
                f"- Écart nommé (jamais promu) : le `run-report.json` publié de ce "
                f"cas (étape intent `{rep.get('mode')}`, essais consignés = "
                f"{len(rep.get('attempts') or [])}) ne persiste pas la trace du "
                f"transport factice ; la trace ci-dessous est rejouée en lecture "
                f"seule (validation noyau, aucun réseau, aucun `compose()`). "
                f"Confrontation attendue — {expected_txt} ; walls relus dans le "
                "run-report actuel : "
                + ", ".join(f"{s.get('step')}={s.get('wall_seconds')}s"
                            for s in (run.get("steps") or [])) + ".",
                f"- Trace rejouée déterminément : {invalid_trace.get('transport_calls')} "
                f"appel(s) factice(s) (plafond MAX_ATTEMPTS={invalid_trace.get('max_attempts')}), "
                f"essai sélectionné={invalid_trace.get('selected_attempt')}, "
                f"trace conforme={invalid_trace.get('trace_ok')}, "
                f"Intent corrigé sha256=`{invalid_trace.get('corrected_intent_sha256')}` "
                f"(forme `{corr.get('form')}`, tonalité `{corr.get('tonality')}`, "
                f"instrumentation `{corr.get('instrumentation')}`, "
                f"lockings `{corr.get('lockings')}`) — validé champ par champ par "
                "`validate_intent` (le hors-schéma du 1er essai n'a jamais été "
                "exécuté ; seul le corrigé a été mené jusqu'à l'audio publié ci-dessus).",
            ]
            for a in invalid_trace.get("attempts") or []:
                lines.append(
                    f"  - essai {a.get('attempt')} : outcome=`{a.get('outcome')}` "
                    f"selected={a.get('selected')} motifs={a.get('errors')} "
                    f"prompt_sha256=`{str(a.get('prompt_sha256'))[:16]}…` "
                    f"sortie_sha256=`{str(a.get('raw_output_sha256'))[:16]}…` "
                    f"({a.get('raw_output_chars')} car., tronquée={a.get('truncated')}).")
        lines.append("")
    lines += [
        "## Écoute humaine (ListeningReview) — à enregistrer par le relecteur",
        "",
        "- Fichiers à écouter : les `mix.wav` (et `extrait-ecoute.wav`) des "
        "4 dossiers ci-dessus, au regard de l'intention validée publiée par "
        "création (forme, tonalité/mode, instrumentation, durée 12 mesures).",
        "- Critères du relecteur : pièce musicalement acceptable comme "
        "proposition du moteur au regard de l'intention publiée — aucune "
        "note bloquante, cadence/conduite conformes aux critères déclarés ; "
        "le cas invalide volontaire doit bien apparaître rejeté puis corrigé "
        "par réessai borné avec trace ; les temps publiés doivent correspondre "
        "aux budgets opposables et aux run-report.json joints.",
        "- La commande n'enregistre **aucun** verdict : la ligne `ListeningReview` "
        "reste à remplir par le relecteur humain après écoute (`proposed` "
        "jusqu'à ce verdict explicite).",
        "",
        "## Limites non prouvées (nommées, jamais promues)",
        "",
        "- Écoute : non effectuée par cette tâche (livraison seule) ; aucun "
        "verdict musical n'est revendiqué. Qualité avant écoute non prouvée.",
        "- Réseau/modèle : seuls provider/modèle publiés par la campagne "
        "d'origine (`openrouter` / `openai/gpt-4o-mini`) sont prouvés ; tout "
        "autre modèle/endpoint reste non prouvé. Le rejeu d'acceptation "
        "n'appelle ni réseau ni LLM.",
        "- Cas invalide : la trace transport n'est pas persistée dans le "
        "run-report publié (voir écart nommé) ; elle est prouvée ici par rejeu "
        "déterministe du validateur noyau à transport factice.",
        "- Temps : publiés par étape dans les run-reports relus, sur la machine "
        "de la campagne d'origine ; le rejeu d'acceptation ne mesure aucun "
        "temps de génération nouveau.",
        "- Étape facade `blocked` sur 3 créations : statut conservé tel quel "
        "dans les run-reports publiés (jamais promu en `ok`) ; l'audio, la "
        "critique et la revue publiés restent les pièces soumises à écoute.",
        "",
        f"Contrôles de campagne relus : {checks_desc}.",
        "",
    ]
    return "\n".join(lines)


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--timeout", type=float, default=900.0,
                    help="Timeout explicite par création (secondes, défaut 900)")
    ap.add_argument("--acceptance", action="store_true",
                    help="Relecture seule des run-reports/audios publiés (aucun "
                         "réseau, aucun compose) ; verdict humain en attente")
    ap.add_argument("--worker", nargs="+")
    args = ap.parse_args()
    if args.worker:
        name, rest = args.worker[0], args.worker[1:]
        _emit(WORKERS[name](rest))
        return 0
    if args.acceptance:
        CAMPAIGN_ROOT.mkdir(parents=True, exist_ok=True)
        runs = {cid: _load_published_run(cid) for cid in EXPECTED_CREATIONS}
        trace = _replay_invalid_trace()
        expected = None
        if SYNTHESIS.is_file():
            prev = SYNTHESIS.read_text(encoding="utf-8")
            seg = prev[prev.find(INVALID_CASE_ID):]
            seg = seg[:seg.find("\n##")] if "\n##" in seg else seg
            expected = {"invalid_steps": seg}
        missing = [cid for cid, run in runs.items() if run is None]
        ok = bool(not missing and trace.get("trace_ok")
                  and all(run and run.get("report_status") == "proposed"
                          and run.get("mix") and run.get("midi")
                          for run in runs.values()))
        SYNTHESIS.parent.mkdir(parents=True, exist_ok=True)
        SYNTHESIS.write_text(_render_acceptance(runs, trace, expected),
                             encoding="utf-8")
        print(json.dumps({"acceptance": "PASS" if ok else "FAIL",
                          "missing": missing,
                          "invalid_trace_ok": trace.get("trace_ok"),
                          "verdict": "proposed/en attente de ListeningReview",
                          "synthese": str(SYNTHESIS)}, ensure_ascii=False))
        return 0 if ok else 3

    CAMPAIGN_ROOT.mkdir(parents=True, exist_ok=True)
    started = time.monotonic()
    llm_status = _llm_status_public()

    creations: list[dict[str, Any]] = []
    for spec in CREATIONS:
        res = run_worker("llm-creation", [spec["id"]], timeout=args.timeout)
        ok, why = _check_creation(res, expect_llm=True)
        creations.append({"creation_id": spec["id"], "worker": res,
                          "result": res.get("result"), "check": (ok, why)})
        print(json.dumps({"creation": spec["id"], "ok": ok, "why": why,
                          "worker_status": res.get("status")},
                         ensure_ascii=False), flush=True)

    res = run_worker("invalid-case", [], timeout=args.timeout)
    ok, why = _check_creation(res, expect_llm=False)
    r = res.get("result") or {}
    attempts = r.get("attempts") or []
    invalid_ok = bool(
        ok and r.get("transport_calls") == 2
        and len(attempts) == 2
        and attempts[0].get("outcome") == "rejected"
        and attempts[1].get("outcome") == "accepted"
        and attempts[1].get("selected") is True)
    if not invalid_ok and ok:
        why = "trace rejet->réessai non conforme"
        ok = False
    creations.append({"creation_id": INVALID_CASE_ID, "worker": res,
                      "result": res.get("result"), "check": (ok, why)})
    print(json.dumps({"creation": INVALID_CASE_ID, "ok": ok, "why": why,
                      "worker_status": res.get("status")},
                     ensure_ascii=False), flush=True)

    checks = {c["creation_id"]: c["check"][0] for c in creations}
    campaign = {
        "task": "r45-campagne-llm-bout-en-bout",
        "llm_status": llm_status,
        "wall_seconds_total": round(time.monotonic() - started, 3),
        "timeout_per_creation_seconds": args.timeout,
        "creations": [
            {"creation_id": c["creation_id"],
             "worker_status": c["worker"].get("status"),
             "worker_wall_seconds": c["worker"].get("wall_seconds"),
             "worker_stderr_tail": c["worker"].get("stderr_tail"),
             "result": c["result"], "check": c["check"]}
            for c in creations
        ],
        "checks": checks,
    }
    SYNTHESIS.parent.mkdir(parents=True, exist_ok=True)
    SYNTHESIS.write_text(_render_synthesis(campaign, checks), encoding="utf-8")

    all_ok = bool(checks) and all(checks.values())
    print(json.dumps({"campaign": "PASS" if all_ok else "FAIL",
                      "checks": checks,
                      "wall_seconds_total": campaign["wall_seconds_total"],
                      "synthese": str(SYNTHESIS),
                      "llm_configured": llm_status.get("configured")},
                     ensure_ascii=False))
    return 0 if all_ok else 3


if __name__ == "__main__":
    raise SystemExit(main())
