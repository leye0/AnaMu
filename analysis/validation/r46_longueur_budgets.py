"""R46 — Garde-fou longueur/budgets après relèvement au palier prouvé 120.

Vérifie, en sous-processus séquentiels à timeout explicite (un seul run
lourd à la fois, sorties sous ``$TMPDIR/r46-longueur-budgets`` purgées
sauf ``--keep``) :

1. les paliers publiés correspondent aux mesures figées du benchmark
   ``r46-benchmark-echelle`` (33-64: 5,0 s mesuré 3,158 s à 64 ;
   65-120: 16,0 s mesuré 10,589 s à 120 ; ≤16: 2,0 s et 17-32: 5,0 s
   inchangés) ;
2. un plan sonate violon-piano de 96 créneaux (forme sonata, exposition/
   developpement/reexposition, ``bars_per_chord=1``, modulation exigée)
   se génère dans son budget symbolique publié (16,0 s) sans override,
   avec chaîne de modulation réévaluée confirmée ou refus nommé, et
   chaque section cite ses unités du vocabulaire r47
   (concept_id+evidence_ref vérifiables) avec remplissage intérieur
   libellé ``generic_unproven`` ;
3. dépassements forcés : budget symbolique abaissé à 0,001 s et plan de
   123 créneaux > palier 120 → refus explicites nommés aux étapes
   fautives, aucun MIDI promu, code de sortie du garde-fou != 0 si un
   contrôle échoue.

Aucune suite de tests : rejeu réel du chemin produit relu.
Usage : python3 analysis/validation/r46_longueur_budgets.py [--keep]
"""
from __future__ import annotations

import argparse
import json
import os
import platform
import shutil
import subprocess
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve()
ANALYSIS = HERE.parents[1]
REPO = ANALYSIS.parent
sys.path.insert(0, str(ANALYSIS))
TMP_ROOT = Path(os.environ.get(
    "TMPDIR", "/mnt/new-home/leon-linux/home/leon/projects/devagent/data/tmp"))
TMP = TMP_ROOT / "r46-longueur-budgets"
OUTDIR = ANALYSIS / "examples"
BENCH_JSON = OUTDIR / "r46-benchmark-echelle.json"
VOCAB = ANALYSIS / "knowledge" / "composition_vocabulary.json"


def _env() -> dict:
    env = dict(os.environ)
    env.setdefault("TMPDIR", str(TMP_ROOT))
    env["PYTHONPATH"] = str(ANALYSIS) + (
        os.pathsep + env["PYTHONPATH"] if env.get("PYTHONPATH") else "")
    for var in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS",
                "NUMEXPR_NUM_THREADS"):
        env.setdefault(var, "1")
    return env


def _intent(form: str, bars: int, traits: list[str]) -> dict:
    return {
        "schema_version": "1.0",
        "style_frame": "sonate violon-piano, cadence finale authentique",
        "form": form, "instrumentation": ["violin", "piano"],
        "duration": {"target_seconds": 240, "bars": bars},
        "tonality": {"tonic": "G", "mode": "major"},
        "desired_motifs_traits": traits, "constraints": [],
        "acceptance_criteria": ["cadence finale authentique relue sans écart"],
    }


def _worker(args: list[str]) -> dict:
    case = args[0]
    from anamu.composition_product import compose
    if case == "sonate96":
        intent, kwargs = _intent("sonata", 96, ["modulation", "cadence_authentique"]), {}
    elif case == "depasse_budget":
        intent = _intent("binary", 12, ["cadence_authentique"])
        kwargs = {"symbolic_budget_seconds": 0.001}
    elif case == "depasse_palier":
        intent, kwargs = _intent("sonata", 123, ["modulation", "cadence_authentique"]), {}
    else:
        raise SystemExit(f"cas inconnu: {case}")
    out_dir = TMP / case
    report = compose(intent_data=intent, no_llm=True, seed=42, out_dir=out_dir,
                     plan_parameters={"bars_per_chord": 1}, **kwargs)
    return {"case": case, "status": report.get("status"), "error": report.get("error"),
            "out_dir": str(out_dir)}


TIMEOUTS = {"sonate96": 360.0, "depasse_budget": 180.0, "depasse_palier": 180.0}


def _run_case(case: str) -> dict:
    out_dir = TMP / case
    shutil.rmtree(out_dir, ignore_errors=True)
    t0 = time.monotonic()
    try:
        proc = subprocess.run(
            [sys.executable, "-u", str(HERE), "--worker", case],
            env=_env(), cwd=str(REPO), capture_output=True, text=True,
            timeout=TIMEOUTS[case])
        wall = round(time.monotonic() - t0, 3)
        payload = None
        for line in (proc.stdout or "").splitlines():
            line = line.strip()
            if line.startswith('{"r46long":'):
                try:
                    payload = json.loads(line)["r46long"]
                except ValueError:
                    payload = None
        report_path = out_dir / "run-report.json"
        report = json.loads(report_path.read_text(encoding="utf-8")) if report_path.is_file() else {}
        plan_path = out_dir / "plan.json"
        plan = json.loads(plan_path.read_text(encoding="utf-8")) if plan_path.is_file() else {}
        return {"case": case, "exit_code": proc.returncode, "worker_ok": payload is not None,
                "wall_seconds": wall, "timeout_seconds": TIMEOUTS[case],
                "stderr_tail": (proc.stderr or "")[-500:],
                "report": report, "plan": plan,
                "midi_present": (out_dir / "composition.mid").is_file()}
    except subprocess.TimeoutExpired:
        return {"case": case, "exit_code": None, "worker_ok": False,
                "wall_seconds": round(time.monotonic() - t0, 3),
                "timeout_seconds": TIMEOUTS[case], "report": {}, "plan": {},
                "midi_present": (out_dir / "composition.mid").is_file()}


def _step(report: dict, name: str) -> dict:
    return next((s for s in report.get("steps") or [] if s.get("step") == name), {})


def _vocab_index() -> dict[str, dict]:
    data = json.loads(VOCAB.read_text(encoding="utf-8"))
    return {str(u["id"]): u for u in data.get("units_prouvees") or []}


def _citation_ok(unit: dict, citation: dict, vocab: dict[str, dict]) -> bool:
    ref = citation.get("evidence_ref") or {}
    concept = citation.get("concept_id")
    if concept not in (unit.get("concept_ids") or []):
        return False
    for proof in unit.get("preuves") or []:
        if (proof.get("concept_id") == concept and proof.get("path") == ref.get("path")
                and proof.get("line") == ref.get("line")):
            return True
    for trans in unit.get("transformations_attestees") or []:
        tref = trans.get("evidence_ref") or {}
        if (trans.get("concept_id") == concept and tref.get("path") == ref.get("path")
                and tref.get("line") == ref.get("line")):
            return True
    return False


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--keep", action="store_true")
    ap.add_argument("--worker", nargs="+")
    args = ap.parse_args()
    if args.worker:
        print(json.dumps({"r46long": _worker(args.worker)}, ensure_ascii=False), flush=True)
        return 0

    failures: list[str] = []
    checks: list[dict] = []

    def check(name: str, ok: bool, detail: str = "") -> None:
        checks.append({"check": name, "ok": bool(ok), "detail": detail})
        if not ok:
            failures.append(f"{name}: {detail}")

    from anamu.composition_product import (
        SYMBOLIC_BUDGET_SECONDS, SYMBOLIC_MAX_SLOTS, TIME_BUDGETS_VERSION,
        _symbolic_budget, _time_budgets_public)
    bench = json.loads(BENCH_JSON.read_text(encoding="utf-8")) \
        if BENCH_JSON.is_file() else {}
    bands = bench.get("proposition_paliers") or {}
    check("benchmark_present", bool(bands), str(BENCH_JSON))
    check("palier_33_64", SYMBOLIC_BUDGET_SECONDS.get((33, 64))
          == (bands.get("33-64") or {}).get("budget_propose_secondes") == 5.0,
          f"{SYMBOLIC_BUDGET_SECONDS.get((33, 64))} vs benchmark {(bands.get('33-64') or {}).get('budget_propose_secondes')}")
    check("palier_65_120", SYMBOLIC_BUDGET_SECONDS.get((65, 120))
          == (bands.get("65-120") or {}).get("budget_propose_secondes") == 16.0,
          f"{SYMBOLIC_BUDGET_SECONDS.get((65, 120))} vs benchmark {(bands.get('65-120') or {}).get('budget_propose_secondes')}")
    check("paliers_historiques_inchanges",
          SYMBOLIC_BUDGET_SECONDS.get((0, 16)) == 2.0
          and SYMBOLIC_BUDGET_SECONDS.get((17, 32)) == 5.0
          and _symbolic_budget(16) == 2.0 and _symbolic_budget(32) == 5.0
          and _symbolic_budget(64) == 5.0 and _symbolic_budget(120) == 16.0
          and _symbolic_budget(121) is None,
          str(SYMBOLIC_BUDGET_SECONDS))
    check("plafond_prouve_120", SYMBOLIC_MAX_SLOTS == 120
          and (bands.get("palier_maximal_prouve_creneaux") == 120),
          f"max={SYMBOLIC_MAX_SLOTS} bench={bands.get('palier_maximal_prouve_creneaux')}")
    pub = _time_budgets_public(96)
    check("budgets_publies_v2", TIME_BUDGETS_VERSION == "anamu.composition-time-budgets/2"
          and pub["symbolic"].get("65-120_slots_seconds") == 16.0
          and pub["symbolic"].get("published_budget_seconds") == 16.0
          and "r46-benchmark-echelle" in str(pub["symbolic"].get("benchmark_provenance", {}).get("source")),
          json.dumps(pub.get("symbolic"), ensure_ascii=False)[:400])

    TMP.mkdir(parents=True, exist_ok=True)
    cases = [_run_case("sonate96")]
    sonate = cases[0]
    report, plan = sonate.get("report") or {}, sonate.get("plan") or {}
    sym = _step(report, "symbolic")
    check("sonate_run_proposed", sonate.get("worker_ok") and report.get("status") == "proposed",
          f"run={report.get('status')} error={report.get('error')} worker_ok={sonate.get('worker_ok')}")
    check("sonate_symbolic_dans_budget", sym.get("status") == "ok"
          and (sym.get("budget") or {}).get("within_budget") is True
          and (sym.get("budget") or {}).get("budget_seconds") == 16.0
          and (sym.get("budget") or {}).get("wall_seconds", 1e9) <= 16.0
          and sym.get("slots") == 96,
          json.dumps(sym.get("budget"), ensure_ascii=False))
    check("sonate_midi_present", sonate.get("midi_present") is True, "")
    check("sonate_critique_reanalyse_presentes",
          _step(report, "critique").get("status") in ("ok", "blocked")
          and bool(_step(report, "reanalyse")),
          f"critique={_step(report, 'critique').get('status')} reanalyse={_step(report, 'reanalyse').get('status')}")
    tb = report.get("time_budgets") or {}
    check("sonate_runreport_paliers", (tb.get("symbolic") or {}).get("65-120_slots_seconds") == 16.0
          and (tb.get("symbolic") or {}).get("max_slots") == 120
          and (tb.get("symbolic") or {}).get("published_budget_seconds") == 16.0,
          json.dumps(tb.get("symbolic"), ensure_ascii=False)[:300])
    sections = plan.get("sections") or []
    keys = [s.get("key") for s in sections]
    check("sonate_sections_nommes", keys == ["exposition", "developpement", "reexposition"],
          str(keys))
    total_slots = sum(len(s.get("chord_labels") or []) for s in sections)
    check("sonate_96_creneaux", total_slots == 96, f"slots={total_slots}")
    chain = ((plan.get("harmonic_trajectory") or {}).get("dominant_chain") or {})
    check("sonate_modulation_confirmee_ou_refus_nomme",
          chain.get("reevaluation_confirmed") is True
          or any("modulat" in str(c.get("kind") or c.get("detail") or "")
                 for c in plan.get("conflicts") or []),
          json.dumps(chain, ensure_ascii=False)[:300])
    vocab = _vocab_index()
    vocab_ok, vocab_detail = True, []
    for sec in sections:
        if sec.get("chord_label_fill") != "generic_unproven":
            vocab_ok = False
            vocab_detail.append(f"{sec.get('section_id')}:fill={sec.get('chord_label_fill')}")
        units = sec.get("vocabulary_units") or []
        if not units:
            vocab_ok = False
            vocab_detail.append(f"{sec.get('section_id')}:aucune_unite")
        for entry in units:
            unit = vocab.get(str(entry.get("unit_id")))
            if unit is None:
                vocab_ok = False
                vocab_detail.append(f"{sec.get('section_id')}:unite_inconnue={entry.get('unit_id')}")
                continue
            for cit in entry.get("citations") or []:
                if not _citation_ok(unit, cit, vocab):
                    vocab_ok = False
                    vocab_detail.append(f"{entry.get('unit_id')}:{cit.get('concept_id')}")
            if not entry.get("citations"):
                vocab_ok = False
                vocab_detail.append(f"{entry.get('unit_id')}:sans_citation")
    check("sonate_vocabulaire_r47_par_section", vocab_ok and len(sections) == 3,
          "; ".join(vocab_detail[:8]))
    cases.append(_run_case("depasse_budget"))
    over = cases[-1]
    orep = over.get("report") or {}
    check("depasse_budget_refus_nomme", orep.get("status") == "failed"
          and "symbolic_budget_exceeded" in str(orep.get("error"))
          and _step(orep, "symbolic").get("status") == "budget_exceeded"
          and over.get("midi_present") is False,
          f"status={orep.get('status')} error={orep.get('error')} midi={over.get('midi_present')}")
    cases.append(_run_case("depasse_palier"))
    over2 = cases[-1]
    orep2 = over2.get("report") or {}
    check("depasse_palier_refus_nomme", orep2.get("status") == "failed"
          and ("refused_over_symbolic_limit" in str(_step(orep2, "symbolic").get("status"))
               or "symbolic_refused_over_limit" in str(orep2.get("error")))
          and _step(orep2, "symbolic").get("status") == "refused_over_symbolic_limit"
          and over2.get("midi_present") is False,
          f"status={orep2.get('status')} error={str(orep2.get('error'))[:200]} midi={over2.get('midi_present')}")

    synthese = {
        "task": "r46-longueur-plan-sonate-budgets",
        "machine": {"platform": platform.platform(), "python": platform.python_version(),
                    "cpus": os.cpu_count()},
        "benchmark_machine": bench.get("machine"),
        "budgets": {"version": TIME_BUDGETS_VERSION, "max_slots": SYMBOLIC_MAX_SLOTS,
                    "tiers": {f"{lo}-{hi}": s for (lo, hi), s in
                              sorted(SYMBOLIC_BUDGET_SECONDS.items())}},
        "benchmark": {"33-64": bands.get("33-64"), "65-120": bands.get("65-120")},
        "cases": [{k: v for k, v in c.items() if k not in ("report", "plan")}
                  | {"run_status": (c.get("report") or {}).get("status"),
                     "run_error": (c.get("report") or {}).get("error"),
                     "steps": {s.get("step"): {"status": s.get("status"),
                                                "wall_seconds": s.get("wall_seconds"),
                                                "budget": s.get("budget")}
                               for s in (c.get("report") or {}).get("steps") or []}}
                  for c in cases],
        "sonate_sections": [{"section_id": s.get("section_id"), "key": s.get("key"),
                             "role": s.get("role"), "slots": len(s.get("chord_labels") or []),
                             "chord_label_fill": s.get("chord_label_fill"),
                             "vocabulary_units": [u.get("unit_id") for u in s.get("vocabulary_units") or []],
                             "citations": sum(len(u.get("citations") or [])
                                              for u in s.get("vocabulary_units") or [])}
                            for s in sections],
        "modulation": chain,
        "checks": checks,
        "ok": not failures,
        "failures": failures,
    }
    OUTDIR.mkdir(parents=True, exist_ok=True)
    (OUTDIR / "r46-longueur-plan-sonate-budgets.json").write_text(
        json.dumps(synthese, ensure_ascii=False, indent=2), encoding="utf-8")
    lines = ["# R46 — Longueur bornée prouvée : paliers budget et plan sonate",
             "",
             f"Garde-fou `analysis/validation/r46_longueur_budgets.py` ; benchmark figé "
             f"`analysis/examples/r46-benchmark-echelle.md` (machine {bench.get('machine')}). "
             f"Paliers publiés : ≤16: {SYMBOLIC_BUDGET_SECONDS[(0, 16)]:g} s (inchangé), "
             f"17-32: {SYMBOLIC_BUDGET_SECONDS[(17, 32)]:g} s (inchangé), "
             f"33-64: {SYMBOLIC_BUDGET_SECONDS[(33, 64)]:g} s (mesuré 3,158 s à 64), "
             f"65-120: {SYMBOLIC_BUDGET_SECONDS[(65, 120)]:g} s (mesuré 10,589 s à 120) ; "
             f"plafond prouvé {SYMBOLIC_MAX_SLOTS} créneaux, au-delà refus nommé. "
             "Un seul worker séquentiel à la fois, timeouts explicites, sorties sous $TMPDIR purgées.",
             "", "## Cas rejoués", ""]
    for c in synthese["cases"]:
        st = c.get("steps") or {}
        lines.append(f"- {c['case']} : worker_ok={c.get('worker_ok')} wall={c.get('wall_seconds')} s "
                     f"run={c.get('run_status')} midi_present={c.get('midi_present')} "
                     f"symbolic={st.get('symbolic')} critique_status={st.get('critique', {}).get('status')} "
                     f"reanalyse_status={st.get('reanalyse', {}).get('status')} erreur={c.get('run_error')}")
    lines += ["", "## Plan sonate (96 créneaux, violon-piano, modulation exigée)", ""]
    for s in synthese["sonate_sections"]:
        lines.append(f"- {s['section_id']} `{s['key']}` ({s['role']}) : {s['slots']} créneaux, "
                     f"remplissage libellé `{s['chord_label_fill']}`, unités r47 {s['vocabulary_units']} "
                     f"({s['citations']} citations concept_id+evidence_ref).")
    lines += [f"- Modulation : chaîne réévaluée confirmée={chain.get('reevaluation_confirmed')} "
              f"étiquettes={chain.get('harmony_labels')}.",
              "", "## Contrôles", ""]
    for ch in checks:
        lines.append(f"- {'OK' if ch['ok'] else 'ÉCHEC'} `{ch['check']}` {ch['detail']}")
    lines += ["", f"Verdict garde-fou : {'OK' if not failures else 'ÉCHEC ' + '; '.join(failures)}",
              "Aucun contrôle contourné : critique et réanalyse présentes au run sonate, "
              "aucun override de budget au cas nominal, dépassements forcés refusés nommément "
              "sans MIDI promu."]
    (OUTDIR / "r46-longueur-plan-sonate-budgets.md").write_text(
        "\n".join(lines) + "\n", encoding="utf-8")
    for c in cases:
        if not args.keep:
            shutil.rmtree(TMP / c["case"], ignore_errors=True)
    print(json.dumps({"ok": not failures, "failures": failures,
                      "synthese": str(OUTDIR / "r46-longueur-plan-sonate-budgets.md")},
                     ensure_ascii=False))
    return 0 if not failures else 1


if __name__ == "__main__":
    raise SystemExit(main())
