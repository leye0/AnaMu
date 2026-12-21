"""R49 — Benchmark figé AVANT promotion totale (couverture/vocabulaire étendu).

Rejeu lecture seule, chemin par défaut du produit après r48 : ``compose()``
construit le plan via ``build_composition_plan(intent, search, params)``
sans ``vocabulary=`` explicite (``composition_product.py``:579, défaut
chargé depuis la promotion r48). Ce script rejoue le même chemin structuré
que r48 (Intent -> plan sans vocabulary explicite -> génération bornée ->
critique -> export MIDI relu), un sous-processus séquentiel timeouté à la
fois, aucun réseau, aucun LLM, **aucun code produit modifié**.

Trois demandes bornées rejouables, comparables à la référence r48 publiée :

- ``benchmark32`` : demande r48 (sonate violon-piano, 32 créneaux) ;
- ``sonate96``    : demande r48 au palier prouvé r46 (96 créneaux) ;
- ``trio36``      : demande trio r46 (ternaire, 36 créneaux).

Publié par demande : part ``generic_unproven`` totale, par section et par
position (positions des créneaux génériques dans chaque section et dans la
pièce), unités pilotantes (``label_origins`` d'origine ``vocabulary``) vs
citées (``vocabulary_citations``), temps par étape
(intent/plan/symbolique/critique/exports) confrontés aux budgets publiés
r44/r46 (symbolique par paliers 2/5/5/16 s, plan 10 s, critique 30 s ;
intent et exports : aucun budget publié, mesurés tels quels). Tout
dépassement est nommé avec sa mesure dans ``depasseurs_nommes``.

Sorties : ``analysis/examples/r49-benchmark-avant-promotion.{md,json}`` ;
MIDI des runs sous ``$TMPDIR/r49-benchmark-avant`` (purgés sauf ``--keep``).

Usage : timeout 300 python3 analysis/validation/r49_benchmark_before.py [--keep]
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
os.environ.setdefault(
    "TMPDIR",
    "/mnt/new-home/leon-linux/home/leon/projects/devagent/data/tmp")
TMP_ROOT = Path(os.environ["TMPDIR"])
TMP = TMP_ROOT / "r49-benchmark-avant"
OUTDIR = ANALYSIS / "examples"

SEED = 42
# Budgets publiés r44/r46 (composition_product._time_budgets_public, v2 r46).
SYMBOLIC_BUDGET_BY_SLOTS = [(0, 16, 2.0), (17, 32, 5.0), (33, 64, 5.0),
                           (65, 120, 16.0)]
PLAN_BUDGET_SECONDS = 10.0
CRITIQUE_BUDGET_SECONDS = 30.0
# Référence r48 publiée (analysis/examples/r48-benchmark-avant-consommation.json
# commité ; trio 25/36 = référence de spec r49, demande r46 rejouée par défaut).
REFERENCE_R48 = {
    "benchmark32": {"generic": 23, "slots": 32},
    "sonate96": {"generic": 85, "slots": 96},
    "trio36": {"generic": 25, "slots": 36},
}

DEMANDS: dict[str, dict] = {
    "benchmark32": {
        "label": "Benchmark r48 — sonate violon-piano, 32 créneaux",
        "timeout_seconds": 60.0,
        "intent": {
            "style_frame": "benchmark r48 avant branchement, cadence finale authentique",
            "form": "sonata", "instrumentation": ["violin", "piano"],
            "duration": {"target_seconds": 240, "bars": 32},
            "tonality": {"tonic": "G", "mode": "major"},
            "desired_motifs_traits": ["modulation", "cadence_authentique"],
            "constraints": [],
            "acceptance_criteria": ["cadence finale authentique relue sans écart"],
        },
        "plan_parameters": {
            "bars_per_chord": 1,
            "figuration_by_section": {
                "S1": {"violin": "arpege", "piano": "plaque"},
                "S2": {"violin": "passage", "piano": "pulsation"},
                "S3": {"violin": "arpege", "piano": "arpege"},
            },
        },
    },
    "sonate96": {
        "label": "Sonate r48/r46 — violon-piano, 96 créneaux (palier prouvé)",
        "timeout_seconds": 120.0,
        "intent": {
            "style_frame": "benchmark r48 avant branchement, cadence finale authentique",
            "form": "sonata", "instrumentation": ["violin", "piano"],
            "duration": {"target_seconds": 240, "bars": 96},
            "tonality": {"tonic": "G", "mode": "major"},
            "desired_motifs_traits": ["modulation", "cadence_authentique"],
            "constraints": [],
            "acceptance_criteria": ["cadence finale authentique relue sans écart"],
        },
        "plan_parameters": {
            "bars_per_chord": 1,
            "figuration_by_section": {
                "S1": {"violin": "arpege", "piano": "plaque"},
                "S2": {"violin": "passage", "piano": "pulsation"},
                "S3": {"violin": "arpege", "piano": "arpege"},
            },
        },
    },
    "trio36": {
        "label": "Trio r46 — violon/violoncelle/piano, 36 créneaux",
        "timeout_seconds": 60.0,
        "intent": {
            "style_frame": "campagne r46, cadence finale authentique",
            "form": "ternary",
            "instrumentation": ["violin", "cello", "piano"],
            "duration": {"target_seconds": 240, "bars": 36},
            "tonality": {"tonic": "C", "mode": "major"},
            "desired_motifs_traits": ["cadence_authentique"],
            "constraints": [],
            "acceptance_criteria": ["cadence finale authentique relue sans écart"],
        },
        "plan_parameters": {
            "bars_per_chord": 1,
            "figuration_by_section": {
                "S1": {"violin": "none", "cello": "none", "piano": "plaque"},
                "S2": {"violin": "passage", "cello": "none", "piano": "pulsation"},
                "S3": {"violin": "arpege", "cello": "none", "piano": "arpege"},
            },
        },
    },
}


def _symbolic_budget(slots: int) -> float | None:
    for lo, hi, seconds in SYMBOLIC_BUDGET_BY_SLOTS:
        if lo <= slots <= hi:
            return seconds
    return None


def _env() -> dict:
    env = dict(os.environ)
    env.setdefault("TMPDIR", str(TMP_ROOT))
    env["PYTHONPATH"] = str(ANALYSIS) + (
        os.pathsep + env["PYTHONPATH"] if env.get("PYTHONPATH") else "")
    env.pop("ANAMU_HEAVY_MAX_CONCURRENT", None)
    for var in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS",
                "NUMEXPR_NUM_THREADS"):
        env.setdefault(var, "1")
    return env


def _emit(payload: dict) -> None:
    print(json.dumps({"r49": payload}, ensure_ascii=False), flush=True)


def _worker(demand_id: str) -> dict:
    """Chemin r48 par défaut : build_composition_plan sans vocabulary=."""
    import io

    import mido

    from anamu.composition_generation import critique_realisation, generate_realisation
    from anamu.composition_intent import build_structured_intent
    from anamu.composition_plan import build_composition_plan

    cfg = DEMANDS[demand_id]
    timings: dict[str, float] = {}
    t0 = time.monotonic()
    intent = build_structured_intent(**cfg["intent"])
    timings["intent_seconds"] = round(time.monotonic() - t0, 3)

    t0 = time.monotonic()
    # Défaut produit (composition_product.py:579 via compose()) : aucun
    # argument vocabulary= explicite.
    plan = build_composition_plan(intent, None, cfg["plan_parameters"])
    timings["plan_seconds"] = round(time.monotonic() - t0, 3)

    t0 = time.monotonic()
    realisation = generate_realisation(plan, seed=SEED)
    timings["symbolic_seconds"] = round(time.monotonic() - t0, 3)

    t0 = time.monotonic()
    critique = critique_realisation(realisation)
    timings["critique_seconds"] = round(time.monotonic() - t0, 3)

    t0 = time.monotonic()
    midi_bytes, midi_info = realisation.export_midi()
    mf = mido.MidiFile(file=io.BytesIO(midi_bytes))
    program_changes = [{"track": ti, "channel": msg.channel, "program": msg.program}
                       for ti, track in enumerate(mf.tracks) for msg in track
                       if msg.type == "program_change"]
    note_on = sum(1 for track in mf.tracks for msg in track
                  if msg.type == "note_on" and msg.velocity > 0)
    timings["exports_seconds"] = round(time.monotonic() - t0, 3)
    TMP.mkdir(parents=True, exist_ok=True)
    (TMP / f"{demand_id}.mid").write_bytes(midi_bytes)

    plan_dict = plan.to_dict()
    metrics = dict(realisation.metrics or {})
    return {
        "demand_id": demand_id, "seed": SEED, "timings": timings,
        "intent_canonical_sha256": plan_dict["sources"].get(
            "intent_canonical_sha256"),
        "vocabulary_status": (plan_dict.get("sources") or {}).get(
            "vocabulary", {}).get("status"),
        "vocabulary_block": (plan_dict.get("sources") or {}).get("vocabulary"),
        "plan_status": plan.status, "plan_executable": plan.executable,
        "plan_canonical_sha256": plan.canonical_sha256(),
        "realisation_status": realisation.status,
        "critique_status": critique.get("status") if isinstance(critique, dict) else None,
        "critique_blocking_kinds": (critique.get("blocking_kinds")
                                     if isinstance(critique, dict) else None),
        "metrics": {k: metrics.get(k) for k in
                    ("slots", "total_events", "skeleton_events", "figured_events",
                     "events_by_part", "events_by_pattern", "distinct_onsets")},
        "midi": {"bytes": len(midi_bytes), "sha256": midi_info["sha256"],
                 "type": mf.type, "tracks": len(mf.tracks),
                 "program_change_present": bool(program_changes),
                 "program_changes": program_changes, "note_on": note_on},
        "sections": plan_dict.get("sections") or [],
    }


def _run_worker(demand_id: str, timeout: float) -> dict:
    cmd = [sys.executable, "-u", str(HERE), "--worker", demand_id]
    t0 = time.monotonic()
    try:
        proc = subprocess.run(cmd, env=_env(), cwd=str(REPO),
                              capture_output=True, text=True, timeout=timeout)
    except subprocess.TimeoutExpired:
        return {"status": "timeout", "demand_id": demand_id,
                "wall_seconds": round(time.monotonic() - t0, 3),
                "timeout_seconds": timeout, "result": None,
                "depasseurs_nommes": [
                    f"{demand_id}: worker timeout {timeout:g}s "
                    f"(wall={round(time.monotonic() - t0, 3)}s)"]}
    payload = None
    for line in (proc.stdout or "").splitlines():
        line = line.strip()
        if line.startswith('{"r49":'):
            try:
                payload = json.loads(line)["r49"]
            except ValueError:
                payload = None
    return {"status": "ok" if proc.returncode == 0 and payload is not None else "failed",
            "exit_code": proc.returncode,
            "wall_seconds": round(time.monotonic() - t0, 3),
            "timeout_seconds": timeout, "result": payload,
            "stderr_tail": (proc.stderr or "")[-1200:]}


def _summarize(demand_id: str, run: dict) -> dict:
    res = run["result"]
    sections = []
    total_slots = generic_total = 0
    generic_positions_global: list[int] = []
    pilot_units: set[str] = set()
    cited_units: set[str] = set()
    offset = 0
    for s in res["sections"]:
        labels = [str(x) for x in s.get("chord_labels") or []]
        generic = [int(x) for x in (s.get("generic_unproven_slots") or [])]
        origins = s.get("label_origins") or []
        pilot = sorted({str(o["unit_id"]) for o in origins
                        if o.get("origin") == "vocabulary" and o.get("unit_id")})
        cited = sorted({str(c["unit_id"]) for c in s.get("vocabulary_citations") or []
                        if c.get("unit_id")})
        pilot_units.update(pilot)
        cited_units.update(cited)
        total_slots += len(labels)
        generic_total += len(generic)
        generic_positions_global.extend(offset + p for p in generic)
        offset += len(labels)
        sections.append({
            "section_id": s.get("section_id"), "key": s.get("key"),
            "role": s.get("role"), "bars": s.get("bars"),
            "n_slots": len(labels), "chord_labels": labels,
            # Position : indices des créneaux génériques dans la section.
            "generic_unproven_positions_in_section": generic,
            "generic_count": len(generic),
            "generic_share": round(len(generic) / len(labels), 4) if labels else None,
            "chord_label_fill": s.get("chord_label_fill"),
            "vocabulary_status_section": s.get("vocabulary_status"),
            "vocabulary_units_plan": s.get("vocabulary_units") or [],
            "pilot_units_chord": pilot, "cited_units": cited,
            "n_citations": len(s.get("vocabulary_citations") or []),
            "label_origin_counts": {
                "vocabulary": sum(1 for o in origins if o.get("origin") == "vocabulary"),
                "generic_unproven": sum(1 for o in origins
                                         if o.get("origin") == "generic_unproven"),
            },
        })
    timings = res["timings"]
    slots = (res.get("metrics") or {}).get("slots") or total_slots
    symbolic_budget = _symbolic_budget(slots)
    budgets = {
        "intent_seconds": None,  # aucun budget publié r44/r46 pour l'intent structuré
        "plan_seconds": PLAN_BUDGET_SECONDS,
        "symbolic_seconds": symbolic_budget,
        "critique_seconds": CRITIQUE_BUDGET_SECONDS,
        "exports_seconds": None,  # aucun budget publié séparé (inclus hors symbolique r48)
    }
    depasseurs: list[str] = []
    for step, budget in budgets.items():
        value = timings.get(step)
        if budget is not None and value is not None and value > budget:
            depasseurs.append(
                f"{demand_id}/{step}: {value} s > budget publié {budget:g} s "
                f"({slots} créneaux)")
    depasseurs.extend(run.get("depasseurs_nommes") or [])
    ref = REFERENCE_R48[demand_id]
    return {
        "demand_id": demand_id, "label": DEMANDS[demand_id]["label"],
        "seed": SEED, "wall_seconds": run["wall_seconds"],
        "timeout_seconds": run["timeout_seconds"], "timings": timings,
        "budgets_seconds": budgets,
        "within_published_budgets": not depasseurs,
        "depasseurs_nommes": depasseurs,
        "intent_canonical_sha256": res["intent_canonical_sha256"],
        "plan_canonical_sha256": res["plan_canonical_sha256"],
        "vocabulary_status": res["vocabulary_status"],
        "vocabulary_block": res["vocabulary_block"],
        "plan_status": res["plan_status"], "plan_executable": res["plan_executable"],
        "realisation_status": res["realisation_status"],
        "critique_status": res["critique_status"],
        "critique_blocking_kinds": res["critique_blocking_kinds"],
        "sections": sections,
        "totals": {
            "slots": slots, "generic_unproven_slots": generic_total,
            "generic_share": round(generic_total / total_slots, 4) if total_slots else None,
            # Position : indices globaux des créneaux génériques dans la pièce.
            "generic_unproven_positions_global": generic_positions_global,
            "pilot_units_chord": sorted(pilot_units),
            "cited_units": sorted(cited_units),
            "pilot_unit_count": len(pilot_units),
            "cited_unit_count": len(cited_units),
        },
        "reference_r48": ref,
        "matches_reference_r48": bool(
            generic_total == ref["generic"] and total_slots == ref["slots"]),
        "metrics": res["metrics"], "midi": res["midi"],
    }


def _head_sha() -> str | None:
    try:
        proc = subprocess.run(["git", "rev-parse", "HEAD"], cwd=str(REPO),
                              capture_output=True, text=True, timeout=10)
        return proc.stdout.strip() or None
    except Exception:
        return None


def _md(report: dict) -> str:
    lines = [
        "# R49 — Benchmark figé avant promotion totale",
        "",
        "Rejeu borné par `analysis/validation/r49_benchmark_before.py` "
        "(sous-processus séquentiels timeoutés, un seul run lourd à la fois, "
        "aucun réseau, aucun LLM : Intent structuré → `build_composition_plan` "
        "sans `vocabulary=` explicite — défaut produit de `compose()` depuis "
        "r48 — → génération bornée → critique → MIDI relu). **Aucun code "
        "produit modifié** : ce benchmark fige la consommation actuelle avant "
        "toute extension de couverture/vocabulaire du chantier 49.",
        "",
        f"- Commande unique de reproduction : "
        f"`timeout 300 python3 analysis/validation/r49_benchmark_before.py` "
        f"(commit de départ `{report.get('head_commit_at_run')}`, seed {SEED}).",
        "- Budgets confrontés (publiés r44/r46, `anamu.composition-time-budgets/2`) : "
        "symbolique ≤2,0 s (≤16 créneaux) / ≤5,0 s (17-32) / ≤5,0 s (33-64) / "
        "≤16,0 s (65-120) ; plan ≤10,0 s ; critique ≤30,0 s. Intent structuré "
        "et exports MIDI : aucun budget publié séparé — mesurés, non imputés.",
        "- Référence r48 comparable : sonate 85/96, trio 25/36, benchmark 32 créneaux 23/32.",
        "",
    ]
    for demand_id in ("benchmark32", "trio36", "sonate96"):
        v = report["demands"][demand_id]
        t, tm, b = v["totals"], v["timings"], v["budgets_seconds"]
        lines += [
            f"## {v['label']}",
            "",
            f"- Vocabulaire par défaut : `sources.vocabulary.status`="
            f"`{v['vocabulary_status']}` ; plan `{v['plan_status']}` "
            f"(executable={v['plan_executable']}), réalisation "
            f"`{v['realisation_status']}`, critique `{v['critique_status']}` "
            f"(blocking={v['critique_blocking_kinds']}).",
            f"- Génériques : **{t['generic_unproven_slots']} / {t['slots']}** "
            f"(part {t['generic_share']}) — référence r48 "
            f"{v['reference_r48']['generic']}/{v['reference_r48']['slots']}, "
            f"identique={v['matches_reference_r48']}. Positions globales : "
            f"`{t['generic_unproven_positions_global']}`.",
            f"- Unités pilotantes (accords d'origine `vocabulary`) : "
            f"`{t['pilot_units_chord']}` ; citées : `{t['cited_units']}`.",
            f"- Temps : intent {tm.get('intent_seconds')} s (budget publié : aucun), "
            f"plan {tm.get('plan_seconds')} s (≤{b.get('plan_seconds')} s), "
            f"symbolique {tm.get('symbolic_seconds')} s "
            f"(≤{b.get('symbolic_seconds')} s pour {t['slots']} créneaux), "
            f"critique {tm.get('critique_seconds')} s (≤{b.get('critique_seconds')} s), "
            f"exports+relecture MIDI {tm.get('exports_seconds')} s (budget publié : aucun) ; "
            f"wall sous-processus {v['wall_seconds']} s (timeout {v['timeout_seconds']} s). "
            f"Within budgets publiés = {v['within_published_budgets']}.",
            f"- MIDI relu : {v['midi']['bytes']} o, program_change="
            f"{v['midi']['program_change_present']}, note_on {v['midi']['note_on']}, "
            f"événements {v['metrics'].get('total_events')}.",
            "",
            "| Section | Créneaux | Génériques | Part | Positions génériques (dans la section) | Origines vocabulaire/générique | Pilotantes |",
            "|---|---:|---:|---:|---|---:|---|",
        ]
        for s in v["sections"]:
            lines.append(
                f"| `{s['section_id']}` | {s['n_slots']} | {s['generic_count']} | "
                f"{s['generic_share']} | `{s['generic_unproven_positions_in_section']}` | "
                f"{s['label_origin_counts']['vocabulary']}/"
                f"{s['label_origin_counts']['generic_unproven']} | "
                f"`{s['pilot_units_chord']}` |")
        lines.append("")
    lines += [
        "## Dépasseurs nommés (budgets r44/r46)",
        "",
        f"`{report.get('depasseurs_nommes')}` — liste vide = aucun dépassement "
        f"mesuré sur les étapes budgétées ; chaque dépassement éventuel est "
        f"publié ci-dessus avec sa mesure, jamais absorbé en silence.",
        "",
        "## Limites explicites",
        "",
        "- Benchmark figé avant promotion : aucune extension de couverture ou de "
        "vocabulaire dans cette tâche ; les parts ci-dessus sont la référence "
        "avant à confronter aux rejeux après promotion.",
        "- La « pièce moderne de référence bout en bout » du chantier 49 n'est "
        "pas définie dans le dépôt à cette date (tâche de couverture ultérieure) : "
        "ce benchmark fige les trois demandes comparables nommées par la spec "
        "r49 (benchmark 32, trio 36, sonate 96). La pièce moderne devra être "
        "rejouée sur le même chemin et confrontée à ces chiffres.",
        "- Aucune acceptation musicale revendiquée : générations `proposed`, "
        "écoute hors périmètre de ce benchmark.",
        "",
        f"Échecs nommés : `{report.get('failures_named')}`. Contrôles : "
        f"`{report.get('checks')}`.",
        "",
        "JSON machine joint : `r49-benchmark-avant-promotion.json`. MIDI des runs "
        "sous `$TMPDIR/r49-benchmark-avant` (purgés sauf `--keep`).",
        "",
    ]
    return "\n".join(lines)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--keep", action="store_true")
    ap.add_argument("--worker", nargs=1)
    args = ap.parse_args()
    if args.worker:
        _emit(_worker(args.worker[0]))
        return 0

    started = time.monotonic()
    failures_named: list[str] = []
    depasseurs_nommes: list[str] = []
    demands: dict[str, dict] = {}
    for demand_id in ("benchmark32", "trio36", "sonate96"):
        # Garde enveloppe globale 300 s : ne pas lancer un run qui la dépasserait.
        elapsed = time.monotonic() - started
        timeout = DEMANDS[demand_id]["timeout_seconds"]
        if elapsed + timeout > 290.0:
            note = (f"{demand_id}: skipped_outer_guard "
                    f"(écoulé={round(elapsed, 1)}s + timeout {timeout:g}s > 290s)")
            failures_named.append(note)
            depasseurs_nommes.append(note)
            continue
        run = _run_worker(demand_id, timeout)
        if run["status"] != "ok":
            note = (f"{demand_id}: status={run['status']} "
                    f"wall={run['wall_seconds']}s timeout={run['timeout_seconds']}s "
                    f"stderr_tail={(run.get('stderr_tail') or '')[-300:]}")
            failures_named.append(note)
            depasseurs_nommes.extend(run.get("depasseurs_nommes") or [])
            continue
        summary = _summarize(demand_id, run)
        demands[demand_id] = summary
        depasseurs_nommes.extend(summary["depasseurs_nommes"])

    checks: dict[str, bool] = {}
    if len(demands) == 3:
        checks = {
            "all_three_demands_published": True,
            "slots_32_36_96": bool(
                demands["benchmark32"]["totals"]["slots"] == 32
                and demands["trio36"]["totals"]["slots"] == 36
                and demands["sonate96"]["totals"]["slots"] == 96),
            "default_vocabulary_loaded_all": all(
                v["vocabulary_status"] == "loaded" for v in demands.values()),
            "generic_counts_match_r48_reference": all(
                v["matches_reference_r48"] for v in demands.values()),
            "generic_positions_published_each_section": all(
                all("generic_unproven_positions_in_section" in s
                    for s in v["sections"]) for v in demands.values()),
            "pilot_units_published_each_demand": all(
                bool(v["totals"]["pilot_units_chord"]) for v in demands.values()),
            "all_proposed_critique_ok": all(
                v["realisation_status"] == "proposed"
                and v["critique_status"] == "ok" for v in demands.values()),
            "all_midi_program_change_present": all(
                v["midi"]["program_change_present"] for v in demands.values()),
            "all_step_times_published": all(
                all(v["timings"].get(step) is not None for step in
                    ("intent_seconds", "plan_seconds", "symbolic_seconds",
                     "critique_seconds", "exports_seconds"))
                for v in demands.values()),
            "within_published_budgets_r44_r46": all(
                v["within_published_budgets"] for v in demands.values()),
            "depasseurs_named_with_measure": True,  # liste publiée, vide ou non
        }
    report: dict = {
        "task": "r49-benchmark-avant-promotion",
        "generated_by": "analysis/validation/r49_benchmark_before.py",
        "commande": "timeout 300 python3 analysis/validation/r49_benchmark_before.py",
        "head_commit_at_run": _head_sha(),
        "status_claimed": ("benchmark figé avant promotion totale — aucune "
                           "acceptation musicale revendiquée, aucun code produit modifié"),
        "envelope": {
            "sequential_subprocesses_one_at_a_time": True,
            "network": "none (structured intent, no LLM)",
            "default_path": "build_composition_plan sans vocabulary= explicite "
                            "(défaut produit de compose(), composition_product.py:579)",
            "timeouts_seconds": {k: v["timeout_seconds"]
                                 for k, v in DEMANDS.items()},
            "tmp_root": str(TMP),
            "wall_seconds_total": round(time.monotonic() - started, 3),
        },
        "budgets_publies_r44_r46": {
            "source": "anamu.composition-time-budgets/2 "
                      "(composition_product._time_budgets_public)",
            "symbolic_seconds_by_slots": [
                {"palier": "0-16", "secondes": 2.0},
                {"palier": "17-32", "secondes": 5.0},
                {"palier": "33-64", "secondes": 5.0},
                {"palier": "65-120", "secondes": 16.0}],
            "plan_seconds": PLAN_BUDGET_SECONDS,
            "critique_seconds": CRITIQUE_BUDGET_SECONDS,
            "intent_exports": "aucun budget publié séparé — mesurés",
            "reference_r48_generic": REFERENCE_R48,
        },
        "demands": demands,
        "depasseurs_nommes": depasseurs_nommes,
        "failures_named": failures_named,
        "checks": checks,
    }
    report["envelope"]["wall_seconds_total"] = round(time.monotonic() - started, 3)
    OUTDIR.mkdir(parents=True, exist_ok=True)
    (OUTDIR / "r49-benchmark-avant-promotion.json").write_text(
        json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    if len(demands) == 3:
        (OUTDIR / "r49-benchmark-avant-promotion.md").write_text(
            _md(report), encoding="utf-8")
    if not args.keep:
        import shutil
        shutil.rmtree(TMP, ignore_errors=True)
    core_ok = bool(checks) and all(checks.values())
    print(json.dumps({"r49_benchmark": "PASS" if core_ok else "FAIL",
                      "checks": checks, "failures_named": failures_named,
                      "depasseurs_nommes": depasseurs_nommes,
                      "generic": {k: [v["totals"]["generic_unproven_slots"],
                                       v["totals"]["slots"]]
                                  for k, v in demands.items()},
                      "wall_seconds_total": report["envelope"]["wall_seconds_total"]},
                     ensure_ascii=False))
    return 0 if core_ok else 3


if __name__ == "__main__":
    raise SystemExit(main())
