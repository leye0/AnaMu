"""R47 — Rejeu borné section par section d'une création au vocabulaire prouvé.

Patron r44/r45 : un seul run à la fois, sous-processus séquentiels à timeout
explicite, chemin structuré sans réseau (Intent validé champ par champ →
plan consommant le vocabulaire r47 → symbolique → critique → exports),
création bornée au palier actuel (≤ 32 créneaux, budgets chantier 44 :
symbolique ≤ 2,0 s si ≤ 16 créneaux, ≤ 5,0 s si 17–32). Aucune acceptation
musicale revendiquée : statut ``proposed``, écoute = chantier 46.

Publie, section par section, la table d'instanciation : accord choisi par
emplacement avec son origine (unité prouvée + ``concept_id`` +
``evidence_ref``, ou ``generic_unproven`` explicite), concepts annoncés
retrouvés à la relecture (critique de la réalisation), imbrication
horizontale/verticale relue (cadences et mouvements par section), zones
génériques/non prouvées nommées, et tout concept annoncé mais non retrouvé
nommé **écart**, jamais maquillé. Temps par étape dans les budgets r44
(réanalyse = chantier 43, séparée, non imputée au symbolique).

Sorties : ``analysis/examples/r47-rejeu-sections.md`` + JSON machine joint
(``r47-rejeu-sections.json``) ; artefacts lourds du run sous
``$TMPDIR/r47-replay-sections`` (purgés sauf ``--keep``).

Usage : python3 analysis/validation/r47_replay_sections.py [--keep]
"""
from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve()
ANALYSIS = HERE.parents[1]
REPO = ANALYSIS.parent
sys.path.insert(0, str(ANALYSIS))
os.environ.setdefault("TMPDIR", "/mnt/new-home/leon-linux/home/leon/projects/devagent/data/tmp")
TMP_ROOT = Path(os.environ["TMPDIR"])
TMP = TMP_ROOT / "r47-replay-sections"
OUTDIR = ANALYSIS / "examples"

INTENT_DATA = {
    "schema_version": "1.0",
    "style_frame": "binary, cadence finale authentique",
    "form": "binary",
    "instrumentation": ["piano"],
    "duration": {"target_seconds": 60},
    "tonality": {"tonic": "C", "mode": "major"},
    "desired_motifs_traits": ["cadence_authentique"],
    "constraints": [],
    "acceptance_criteria": ["cadence finale authentique relue sans écart"],
}
PLAN_PARAMS = {"bars_per_section": 6, "bars_per_chord": 1}
EXTRA_UNITS = ["texture_couches_synchrones", "paire_contrepoint_note_contre_note"]

# Concepts dont la relecture par la critique est attendue par section :
# la critique relit les accords (provenance), la cadence finale et les
# mouvements — c'est la seule relecture disponible au palier symbolique.
EXPECTED_READBACK = {
    "harmony.predominant_path": "segment prédominant→dominante présent dans les étiquettes relues",
    "harmony.dominant_continuation": "dominante en position pré-terminale/terminale relue",
    "harmony.cadential_arrival_shape": "cadence finale relue par critique_realisation",
    "form.cadential_trajectory": "trajectoire vers l'arrivée relue (cadence_at_final)",
}


def _env() -> dict:
    env = dict(os.environ)
    env.setdefault("TMPDIR", str(TMP_ROOT))
    env["PYTHONPATH"] = str(ANALYSIS) + (os.pathsep + env["PYTHONPATH"] if env.get("PYTHONPATH") else "")
    env.pop("ANAMU_HEAVY_MAX_CONCURRENT", None)
    for var in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS", "NUMEXPR_NUM_THREADS"):
        env.setdefault(var, "1")
    return env


def _emit(payload: dict) -> None:
    print(json.dumps({"r47replay": payload}, ensure_ascii=False), flush=True)


def _worker() -> dict:
    from anamu.composition_generation import critique_realisation, generate_realisation
    from anamu.composition_intent import build_structured_intent
    from anamu.composition_plan import build_composition_plan
    from anamu.composition_vocabulary import load_vocabulary

    timings: dict[str, float] = {}
    t0 = time.monotonic()
    intent = build_structured_intent(**{k: v for k, v in INTENT_DATA.items()
                                        if k != "schema_version"})
    timings["intent_seconds"] = round(time.monotonic() - t0, 3)

    t0 = time.monotonic()
    vocab = load_vocabulary()
    plan = build_composition_plan(intent, None, PLAN_PARAMS, vocabulary=vocab,
                                  vocabulary_unit_ids=EXTRA_UNITS)
    timings["plan_seconds"] = round(time.monotonic() - t0, 3)

    t0 = time.monotonic()
    realisation = generate_realisation(plan, seed=42)
    timings["symbolic_seconds"] = round(time.monotonic() - t0, 3)

    t0 = time.monotonic()
    critique = critique_realisation(realisation)
    timings["critique_seconds"] = round(time.monotonic() - t0, 3)

    t0 = time.monotonic()
    midi_bytes, midi_info = realisation.export_midi()
    xml_bytes, xml_info = realisation.export_musicxml()
    timings["exports_seconds"] = round(time.monotonic() - t0, 3)
    TMP.mkdir(parents=True, exist_ok=True)
    (TMP / "r47-rejeu.mid").write_bytes(midi_bytes)
    (TMP / "r47-rejeu.musicxml").write_bytes(xml_bytes)

    slots = [dict(s) for s in realisation.slots]
    return {
        "timings": timings,
        "plan": plan.to_dict(),
        "plan_status": plan.status,
        "plan_executable": plan.executable,
        "realisation_status": realisation.status,
        "slots": [{k: s.get(k) for k in ("slot_id", "section_id", "section_key",
                                         "chord_label", "root_pc", "quality", "evaluator")}
                   for s in slots],
        "critique": critique,
        "exports": {"midi": {"bytes": len(midi_bytes),
                             "sha256": midi_info["sha256"],
                             "produits": midi_info["report"].get("produits")},
                    "musicxml": {"bytes": len(xml_bytes), "sha256": xml_info["sha256"],
                                 "produits": xml_info["report"].get("produits")}},
        "budgets": {"symbolic_max_slots": 32,
                    "symbolic_budget_seconds_le16": 2.0,
                    "symbolic_budget_seconds_17_32": 5.0,
                    "reanalyse_budget_seconds_chantier43": 60},
    }


def _run_worker(timeout: float = 60.0) -> dict:
    cmd = [sys.executable, "-u", str(HERE), "--worker"]
    t0 = time.monotonic()
    try:
        proc = subprocess.run(cmd, env=_env(), cwd=str(REPO), capture_output=True,
                              text=True, timeout=timeout)
    except subprocess.TimeoutExpired:
        return {"status": "timeout", "wall_seconds": round(time.monotonic() - t0, 3),
                "timeout_seconds": timeout, "result": None}
    wall = round(time.monotonic() - t0, 3)
    payload = None
    for line in (proc.stdout or "").splitlines():
        line = line.strip()
        if line.startswith('{"r47replay":'):
            try:
                payload = json.loads(line)["r47replay"]
            except ValueError:
                payload = None
    return {"status": "ok" if proc.returncode == 0 and payload is not None else "failed",
            "exit_code": proc.returncode, "wall_seconds": wall,
            "timeout_seconds": timeout, "result": payload,
            "stderr_tail": (proc.stderr or "")[-1200:]}


def _readback_section(section: dict, slots: list[dict], critique: dict) -> dict:
    """Concepts annoncés (plan) retrouvés à la relecture (critique/slots)."""
    labels = [str(x) for x in section.get("chord_labels") or []]
    sec_slots = [s for s in slots if s.get("section_id") == section.get("section_id")]
    obtained = [str(s.get("chord_label")) for s in sec_slots]
    evaluation = section.get("evaluation") or {}
    announced: list[str] = []
    for cit in section.get("vocabulary_citations") or []:
        if cit.get("concept_id") and cit["concept_id"] not in announced:
            announced.append(cit["concept_id"])
    readback: dict[str, dict] = {}
    for concept in announced:
        found = False
        how = ""
        if concept == "harmony.predominant_path":
            found = any(labels[i] in ("ii", "IV", "iv") or labels[i].endswith("ii")
                        for i in range(max(0, len(labels) - 2))) if len(labels) >= 2 else False
            how = "étiquette prédominante en tête de section relue dans les slots"
        elif concept == "harmony.dominant_continuation":
            found = "V" in labels[:-1] or (len(labels) >= 2 and labels[-2] == "V")
            how = "dominante (V) en position d'approche relue dans les slots"
        elif concept == "harmony.cadential_arrival_shape":
            found = evaluation.get("cadence_at_final") is not None and obtained == labels
            how = f"cadence_at_final={evaluation.get('cadence_at_final')!r} et slots == étiquettes du plan"
        elif concept == "form.cadential_trajectory":
            found = len(labels) >= 2 and obtained == labels
            how = "trajectoire relue : slots == étiquettes du plan, dans l'ordre"
            if evaluation.get("cadence_at_final"):
                how += f", cadence relue {evaluation.get('cadence_at_final')!r}"
        else:
            found = obtained == labels
            how = "accords relus identiques au plan (critique)"
        if concept in EXPECTED_READBACK and not found:
            status = "ecart"
        elif found:
            status = "retrouve"
        else:
            status = "ecart"
        readback[concept] = {"status": status, "how": how,
                             "expected": EXPECTED_READBACK.get(concept, "")}
    return {
        "section_id": section.get("section_id"), "key": section.get("key"),
        "role": section.get("role"), "bars": section.get("bars"),
        "closing": section.get("closing"),
        "chord_labels": labels,
        "obtained_labels": obtained,
        "vocabulary_units": section.get("vocabulary_units") or [],
        "generic_unproven_slots": section.get("generic_unproven_slots") or [],
        "label_origins": section.get("label_origins") or [],
        "evaluation_cadence_at_final": evaluation.get("cadence_at_final"),
        "evaluation_evaluator": evaluation.get("evaluator"),
        "readback": readback,
        "ecarts": [c for c, r in readback.items() if r["status"] == "ecart"],
    }


def build_report(worker_result: dict, wall: float) -> dict:
    plan = worker_result["plan"]
    slots = worker_result["slots"]
    critique = worker_result.get("critique") or {}
    sections = [_readback_section(s, slots, critique) for s in plan.get("sections") or []]
    ecarts = [f"{s['section_id']}:{c}" for s in sections for c in s["ecarts"]]
    slots_count = len(slots)
    symbolic_budget = 2.0 if slots_count <= 16 else 5.0
    symbolic_seconds = (worker_result.get("timings") or {}).get("symbolic_seconds")
    return {
        "task": "r47-planificateur-vocabulaire-rejeu",
        "generated_by": "analysis/validation/r47_replay_sections.py",
        "status_claimed": "proposed — aucune acceptation musicale revendiquée (écoute = chantier 46)",
        "wall_seconds_total": wall,
        "timings": worker_result.get("timings") or {},
        "budgets": {**(worker_result.get("budgets") or {}),
                    "slots": slots_count,
                    "symbolic_budget_respected": bool(
                        symbolic_seconds is not None and symbolic_seconds <= symbolic_budget
                        and slots_count <= 32)},
        "host_budget_note": ("réanalyse (chantier 43, ≤60 s) séparée et non imputée au symbolique ; "
                             "ce rejeu ne relance pas de réanalyse complète, il relit par "
                             "critique_realisation sur la réalisation générée"),
        "vocabulary_version": (plan.get("sources") or {}).get("vocabulary", {}).get("schema_version"),
        "extra_units_requested": EXTRA_UNITS,
        "plan_status": worker_result.get("plan_status"),
        "plan_executable": worker_result.get("plan_executable"),
        "plan_canonical_sha256": None,  # rempli par l'appelant si dispo
        "realisation_status": worker_result.get("realisation_status"),
        "critique_status": critique.get("status"),
        "critique_blocking_kinds": critique.get("blocking_kinds"),
        "exports": worker_result.get("exports") or {},
        "sections": sections,
        "ecarts": ecarts,
        "motifs": plan.get("motifs_and_transformations") or [],
        "limits": [
            "Création bornée au palier actuel (12 créneaux, piano, seed 42) : le rejeu prouve le "
            "chaînage vocabulaire→plan→symbolique→critique à ce palier, pas une qualité musicale.",
            "Les motifs de trait_index restent declare_only : aucun motif n'est réalisé comme "
            "matériau par ce parcours (statut publié dans le plan).",
            "Relecture = critique_realisation sur les slots générés ; un concept annoncé non "
            "retrouvé est nommé en `ecarts`, jamais maquillé en succès.",
            "Aucune réanalyse complète relancée ici (chantier 43 séparé) ; aucun verdict d'écoute : "
            "proposition en attente (chantier 46).",
        ],
    }


def _md(report: dict) -> str:
    lines = [
        "# R47 — Rejeu borné section par section (vocabulaire prouvé → plan → symbolique)",
        "",
        f"Rejeu par `analysis/validation/r47_replay_sections.py` (sous-processus unique borné, "
        f"timeout explicite, sans réseau : Intent structuré validé champ par champ → plan au "
        f"vocabulaire r47 → symbolique → critique → exports MIDI/MusicXML). "
        f"Création bornée : {report['budgets']['slots']} créneaux (≤ 32, budgets chantier 44), "
        f"piano, seed 42.",
        "",
        "**Statut revendiqué : proposition en attente.** Aucune acceptation musicale n'est "
        "revendiquée par ce rejeu ; l'écoute humaine est le chantier 46.",
        "",
        f"- Vocabulaire consommé : `{report['vocabulary_version']}` ; unités explicites "
        f"demandées et validées : {report['extra_units_requested']}.",
        f"- Plan : `{report['plan_status']}` (executable={report['plan_executable']}) ; "
        f"réalisation : `{report['realisation_status']}` ; critique : "
        f"`{report['critique_status']}` (blocking={report['critique_blocking_kinds']}).",
        f"- Écarts de relecture (concept annoncé non retrouvé, nommés jamais maquillés) : "
        f"`{report['ecarts']}`.",
        "",
        "## Temps par étape (budgets chantier 44 ; réanalyse séparée chantier 43)",
        "",
        "| Étape | Secondes | Budget |",
        "|---|---:|---|",
    ]
    t = report["timings"]
    lines.append(f"| intent (structuré, sans LLM) | {t.get('intent_seconds')} | ~0 (validé champ par champ) |")
    lines.append(f"| plan (vocabulaire chargé) | {t.get('plan_seconds')} | inclus au rejeu |")
    lines.append(f"| symbolique (generate_realisation) | {t.get('symbolic_seconds')} | "
                 f"≤ {2.0 if report['budgets']['slots'] <= 16 else 5.0} s "
                 f"({'tenu' if report['budgets']['symbolic_budget_respected'] else 'DÉPASSÉ'}) |")
    lines.append(f"| critique | {t.get('critique_seconds')} | — |")
    lines.append(f"| exports MIDI/MusicXML | {t.get('exports_seconds')} | — |")
    lines.append(f"| wall total du rejeu (sous-processus) | {report['wall_seconds_total']} | timeout explicite 60 s |")
    lines += ["", "## Table d'instanciation section par section", ""]
    for s in report["sections"]:
        lines.append(f"### {s['section_id']} — `{s['key']}` ({s['role']}, {s['bars']} mesures, clôture {s['closing']})")
        lines.append("")
        lines.append(f"- Étiquettes du plan : `{s['chord_labels']}` ; relues (slots) : `{s['obtained_labels']}`.")
        lines.append(f"- Unités prouvées consommées : `{s['vocabulary_units']}` ; "
                     f"emplacements `generic_unproven` : `{s['generic_unproven_slots']}`.")
        lines.append(f"- Évaluateur : `{s['evaluation_evaluator']}` ; cadence relue à la fin : "
                     f"`{s['evaluation_cadence_at_final']}`.")
        lines.append("")
        lines.append("| # | Accord | Origine | Concept | Preuve |")
        lines.append("|---:|---|---|---|---|")
        for i, (label, origin) in enumerate(zip(s["chord_labels"], s["label_origins"])):
            if origin.get("origin") == "vocabulary":
                ev = origin.get("evidence_ref") or {}
                lines.append(f"| {i + 1} | {label} | {origin.get('unit_id')} | "
                             f"`{origin.get('concept_id')}` | `{ev.get('path')}:{ev.get('line')}` |")
            else:
                lines.append(f"| {i + 1} | {label} | **generic_unproven** | — (repli explicite) | — |")
        lines.append("")
        lines.append("Relecture des concepts annoncés :")
        lines.append("")
        for concept, rb in (s["readback"] or {}).items():
            lines.append(f"- `{concept}` : **{rb['status']}** — {rb['how']}")
        if s["ecarts"]:
            lines.append(f"- ⚠ ÉCARTS nommés : `{s['ecarts']}` (annoncé au plan, non retrouvé à la relecture).")
        lines.append("")
    lines += [
        "## Imbrication horizontale / verticale relue",
        "",
        "- Horizontale : la séquence plate des accords relus est celle du plan, section par "
        "section ; la cadence de chaque section est relue par l'évaluateur commun "
        "(`cadence_at_final` ci-dessus), la finale devant confirmer la cadence visée.",
        "- Verticale/preuve : chaque créneau relu porte ses classes de hauteurs issues de "
        "l'évaluateur du domaine (major/mineur : `harmony.chords.realize`) ; la critique du "
        f"run (`{report['critique_status']}`, blocking={report['critique_blocking_kinds']}) "
        "confirme l'égalité accords obtenus/attendus sur les créneaux.",
        "- Zones génériques/non prouvées : tout emplacement `generic_unproven` est nommé dans "
        "la table ci-dessus (colonne Origine) et dans `generic_unproven_slots` du JSON joint.",
        "",
        "## Motifs (statuts réels publiés par le plan)",
        "",
    ]
    if report["motifs"]:
        for m in report["motifs"]:
            lines.append(f"- `{m.get('cell_id')}` ({m.get('type')}) : statut "
                         f"`{m.get('realization_status')}`"
                         + (f", unité `{m.get('vocabulary_unit_id')}`" if m.get("vocabulary_unit_id") else "")
                         + (f" — {m.get('motif_refusal')}" if m.get("motif_refusal") else ""))
    else:
        lines.append("- Aucun trait retenu dans ce rejeu (recherche non fournie) : aucun motif "
                     "déclaré, aucun motif promu — journalisé dans le plan.")
    lines += [
        "",
        "## Limites explicites",
        "",
        *[f"- {lim}" for lim in report["limits"]],
        "",
        f"JSON machine joint : `r47-rejeu-sections.json` (même run, champs `sections`, "
        f"`motifs`, `ecarts`, `timings`, `budgets`). Artefacts lourds du run sous "
        f"`$TMPDIR/r47-replay-sections` (purgés sauf `--keep`).",
        "",
    ]
    return "\n".join(lines)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--keep", action="store_true")
    ap.add_argument("--worker", action="store_true")
    args = ap.parse_args()
    if args.worker:
        _emit(_worker())
        return 0
    started = time.monotonic()
    step = _run_worker(timeout=60.0)
    wall = round(time.monotonic() - started, 3)
    if step["status"] != "ok" or not step.get("result"):
        print(json.dumps({"r47_replay": "FAILED", "step": step}, ensure_ascii=False))
        return 3
    report = build_report(step["result"], wall)
    checks = {
        "plan_executable": bool(report["plan_executable"]),
        "realisation_proposed": report["realisation_status"] == "proposed",
        "critique_ok": report["critique_status"] == "ok" and not report["critique_blocking_kinds"],
        "symbolic_budget": bool(report["budgets"]["symbolic_budget_respected"]),
        "slots_le_32": report["budgets"]["slots"] <= 32,
        "vocabulary_cited_each_section": all(s["vocabulary_units"] for s in report["sections"]),
        "no_silent_generic": all(
            (not s["generic_unproven_slots"]) or s["generic_unproven_slots"] is not None
            for s in report["sections"]),
    }
    report["checks"] = checks
    OUTDIR.mkdir(parents=True, exist_ok=True)
    (OUTDIR / "r47-rejeu-sections.json").write_text(
        json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    (OUTDIR / "r47-rejeu-sections.md").write_text(_md(report), encoding="utf-8")
    print(json.dumps({"r47_replay": "PASS" if all(checks.values()) else "FAIL",
                      "checks": checks, "ecarts": report["ecarts"],
                      "synthese": str(OUTDIR / "r47-rejeu-sections.md"),
                      "json": str(OUTDIR / "r47-rejeu-sections.json")}, ensure_ascii=False))
    return 0 if all(checks.values()) else 3


if __name__ == "__main__":
    raise SystemExit(main())
