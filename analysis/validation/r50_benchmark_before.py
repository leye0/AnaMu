"""R50 — Benchmark figé AVANT promotion totale (chantier 50).

Rejeu lecture seule, borné et chronométré, aucun code produit modifié,
aucun réseau, aucun LLM, une seule demande à la fois (sous-processus
séquentiels timeoutés) :

- 4 demandes comparables rejouées sur le chemin structuré par défaut
  (``build_composition_plan`` sans ``vocabulary=`` explicite -> génération
  bornée -> critique -> export MIDI relu, seed 42) : ``sonate96`` (96),
  ``trio36`` (36), ``benchmark32`` (32), ``piece_moderne40`` (rondo
  flûte/guitare/piano de la campagne r49, 40 créneaux). Part
  ``generic_unproven`` publiée par section (positions) et totale,
  confrontée aux références r49 publiées (corps entier : sonate 33/96,
  trio 12/36, bench 11/32 ; campagne moderne : 15/40) ; tout écart est
  nommé avec sa mesure dans ``ecarts_vs_r49_nommes``, jamais absorbé.
- Registres rejoués en comptages purs (aucune réécriture) : couverture
  cours->concepts (424 documents / 419 identités, 78 attestés / 346
  lacunes par motif), preuves de concepts (236 : classes, modernes),
  vocabulaire (68 concepts hors unités prouvées = catalogue 36 +
  non-promues 32). Chaque compte est confronté au compte déclaré dans
  le registre et à la référence figée de la spec r50 ; tout écart est
  nommé. Les trois gardes r49 sont rejouées en sous-processus bornés.
- Sondes percussions pures : ``gm_program_for('drums')`` (et
  ``percussion``/``timpani``) = None, clé reconnue percussion, canal 9
  non alloué, et ``declared_part_allocation(['drums'])`` refuse la
  partie déclarée (``declared_part_without_line``) sans ligne de
  remplissage.
- Temps réels par étape (intent/plan/symbolique/critique/exports,
  registres, gardes, sondes) confrontés aux budgets publiés r44/r46
  (symbolique par paliers 2/5/5/16 s, plan 10 s, critique 30 s ; les
  autres étapes n'ont aucun budget publié séparé et sont mesurées sans
  imputation). Tout dépassement est nommé avec sa mesure.

Sorties : ``analysis/examples/r50-benchmark-avant-promotion-totale.{md,json}`` ;
MIDI des runs sous ``$TMPDIR/r50-benchmark-avant`` (purgés sauf ``--keep``).

Usage : timeout 300 python3 analysis/validation/r50_benchmark_before.py [--keep]
"""
from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
import time
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve()
ANALYSIS = HERE.parents[1]
REPO = ANALYSIS.parent
sys.path.insert(0, str(ANALYSIS))
os.environ.setdefault(
    "TMPDIR",
    "/mnt/new-home/leon-linux/home/leon/projects/devagent/data/tmp")
TMP_ROOT = Path(os.environ["TMPDIR"])
TMP = TMP_ROOT / "r50-benchmark-avant"
OUTDIR = ANALYSIS / "examples"

SEED = 42
SYMBOLIC_BUDGET_BY_SLOTS = [(0, 16, 2.0), (17, 32, 5.0), (33, 64, 5.0),
                           (65, 120, 16.0)]
PLAN_BUDGET_SECONDS = 10.0
CRITIQUE_BUDGET_SECONDS = 30.0
# Références r49 publiées (corps entier + campagne moderne), à confronter.
REFERENCE_R49 = {
    "benchmark32": {"generic": 11, "slots": 32},
    "trio36": {"generic": 12, "slots": 36},
    "sonate96": {"generic": 33, "slots": 96},
    "piece_moderne40": {"generic": 15, "slots": 40},
}
# Référence figée de la spec r50 pour les registres.
EXPECTED_REGISTRIES = {
    "documents": 424, "identities": 419,
    "documents_concept_atteste": 78, "documents_lacune_nommee": 346,
    "lacune_non_reconciliee": 309,
    "lacune_documentaire_sans_apprentissage_atteste": 19,
    "lacune_sans_concept_mobilisable_etabli": 18,
    "concepts_total": 236,
    "prouve": 180, "declare_seul": 29, "sans_preuve": 27,
    "modernes": 62, "modernes_prouves": 22, "modernes_decision_d": 40,
    "concepts_hors_unites_prouvees": 68,
}
GUARDS = [
    ("r49_couverture_guard", "analysis/validation/r49_couverture_guard.py", 120.0),
    ("r49_concept_proofs_guard", "analysis/validation/r49_concept_proofs_guard.py", 120.0),
    ("r49_vocabulary_guard", "analysis/validation/r49_vocabulary_guard.py", 120.0),
]

DEMANDS: dict[str, dict] = {
    "benchmark32": {
        "label": "Benchmark r48/r49 — sonate violon-piano, 32 créneaux",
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
    "trio36": {
        "label": "Trio r46/r49 — violon/violoncelle/piano, 36 créneaux",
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
    "sonate96": {
        "label": "Sonate r49 — violon-piano, 96 créneaux (palier prouvé, run lourd unique)",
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
    "piece_moderne40": {
        "label": "Pièce moderne r49 — rondo flûte/guitare/piano, 40 créneaux",
        "timeout_seconds": 60.0,
        "intent": {
            "style_frame": "r49 piece moderne, cadence finale authentique",
            "form": "rondo",
            "instrumentation": ["flute", "guitar", "piano"],
            "duration": {"target_seconds": 120, "bars": 40},
            "tonality": {"tonic": "G", "mode": "major"},
            "desired_motifs_traits": ["cadence_authentique"],
            "constraints": [],
            "acceptance_criteria": ["cadence finale authentique relue sans écart"],
        },
        "plan_parameters": {
            "bars_per_chord": 1,
            "tempo_bpm": 112,
            "meter_by_section": {
                "S2": {"numerator": 3, "denominator": 4},
                "S3": {"numerator": 4, "denominator": 4},
                "S4": {"numerator": 3, "denominator": 4},
                "S5": {"numerator": 4, "denominator": 4},
            },
            "figuration_by_section": {
                "S1": {"flute": "arpege", "guitar": "pulsation", "piano": "plaque"},
                "S2": {"flute": "passage", "guitar": "silence", "piano": "silence"},
                "S3": {"flute": "arpege", "guitar": "pulsation", "piano": "plaque"},
                "S4": {"flute": "silence", "guitar": "arpege", "piano": "pulsation"},
                "S5": {"flute": "passage", "guitar": "arpege", "piano": "arpege"},
            },
        },
    },
}
ORDER = ("benchmark32", "trio36", "piece_moderne40", "sonate96")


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
    print(json.dumps({"r50": payload}, ensure_ascii=False), flush=True)


def _worker(demand_id: str) -> dict:
    """Chemin produit par défaut : build_composition_plan sans vocabulary=."""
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
        wall = round(time.monotonic() - t0, 3)
        return {"status": "timeout", "demand_id": demand_id,
                "wall_seconds": wall, "timeout_seconds": timeout, "result": None,
                "depasseurs_nommes": [
                    f"{demand_id}: worker timeout {timeout:g}s (wall={wall}s)"]}
    payload = None
    for line in (proc.stdout or "").splitlines():
        line = line.strip()
        if line.startswith('{"r50":'):
            try:
                payload = json.loads(line)["r50"]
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
            "generic_unproven_positions_in_section": generic,
            "generic_count": len(generic),
            "generic_share": round(len(generic) / len(labels), 4) if labels else None,
            "chord_label_fill": s.get("chord_label_fill"),
            "vocabulary_status_section": s.get("vocabulary_status"),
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
    budgets = {
        "intent_seconds": None,
        "plan_seconds": PLAN_BUDGET_SECONDS,
        "symbolic_seconds": _symbolic_budget(slots),
        "critique_seconds": CRITIQUE_BUDGET_SECONDS,
        "exports_seconds": None,
    }
    depasseurs: list[str] = []
    for step, budget in budgets.items():
        value = timings.get(step)
        if budget is not None and value is not None and value > budget:
            depasseurs.append(
                f"{demand_id}/{step}: {value} s > budget publié {budget:g} s "
                f"({slots} créneaux)")
    depasseurs.extend(run.get("depasseurs_nommes") or [])
    ref = REFERENCE_R49[demand_id]
    ecarts: list[str] = []
    if generic_total != ref["generic"] or total_slots != ref["slots"]:
        ecarts.append(
            f"{demand_id}: generic_unproven rejoué {generic_total}/{total_slots} "
            f"vs référence r49 {ref['generic']}/{ref['slots']} "
            f"(écart génériques={generic_total - ref['generic']}, "
            f"créneaux={total_slots - ref['slots']})")
    return {
        "demand_id": demand_id, "label": DEMANDS[demand_id]["label"],
        "seed": SEED, "wall_seconds": run["wall_seconds"],
        "timeout_seconds": run["timeout_seconds"], "timings": timings,
        "budgets_seconds": budgets,
        "within_published_budgets": not depasseurs,
        "depasseurs_nommes": depasseurs,
        "ecarts_vs_r49_nommes": ecarts,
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
            "generic_unproven_positions_global": generic_positions_global,
            "pilot_units_chord": sorted(pilot_units),
            "cited_units": sorted(cited_units),
            "pilot_unit_count": len(pilot_units),
            "cited_unit_count": len(cited_units),
        },
        "reference_r49": ref,
        "matches_reference_r49": bool(
            generic_total == ref["generic"] and total_slots == ref["slots"]),
        "metrics": res["metrics"], "midi": res["midi"],
    }


def _registries_replay() -> tuple[dict, list[str]]:
    """Comptages purs des registres ; écarts vs déclaré et vs spec nommés."""
    t0 = time.monotonic()
    ecarts: list[str] = []
    cov = json.loads((ANALYSIS / "knowledge/course-concepts-coverage.json")
                     .read_text(encoding="utf-8"))
    docs = cov.get("documents") or []
    lacunes = Counter((d.get("lacune") or {}).get("id")
                      for d in docs if d.get("statut_carte") == "lacune_nommee")
    coverage = {
        "documents": len(docs),
        "identities": len({d.get("course_id") for d in docs}),
        "documents_concept_atteste": sum(
            1 for d in docs if d.get("statut_carte") == "concept_atteste"),
        "documents_lacune_nommee": sum(
            1 for d in docs if d.get("statut_carte") == "lacune_nommee"),
        "lacunes_par_motif": dict(sorted(lacunes.items())),
        "declared_counts": cov.get("counts"),
    }
    proofs = json.loads((ANALYSIS / "knowledge/r49-concept-proofs.json")
                        .read_text(encoding="utf-8"))
    entries = proofs.get("concepts") or []
    modernes = [e for e in entries if e.get("moderne")]
    concept_proofs = {
        "total": len(entries),
        "par_classe": dict(sorted(Counter(e.get("classe") for e in entries).items())),
        "modernes_total": len(modernes),
        "modernes_par_classe": dict(sorted(
            Counter(e.get("classe") for e in modernes).items())),
        "modernes_decision_d": sum(
            1 for e in modernes if str(e.get("decision_code", "")).startswith("d_")),
        "declared_counts": proofs.get("counts"),
    }
    voc = json.loads((ANALYSIS / "knowledge/composition_vocabulary.json")
                     .read_text(encoding="utf-8"))
    carried: set[str] = set()
    for unit in voc.get("units_prouvees") or []:
        carried.update(str(c) for c in unit.get("concept_ids") or [])
        for t in unit.get("transformations_attestees") or []:
            if t.get("concept_id"):
                carried.add(str(t["concept_id"]))
        for p in unit.get("preuves") or []:
            if p.get("concept_id"):
                carried.add(str(p["concept_id"]))
    hors = (len(voc.get("catalogue_sans_combinatoire_prouvee_dans_cette_synthese")
             or [])
            + len(voc.get("not_promues") or []))
    vocabulary = {
        "concepts_prouves_utilises_dans_au_moins_une_unite_recalcules":
            len(carried),
        "concepts_hors_unites_prouvees_recalcules": hors,
        "catalogue_sans_combinatoire": len(
            voc.get("catalogue_sans_combinatoire_prouvee_dans_cette_synthese") or []),
        "not_promues": len(voc.get("not_promues") or []),
        "declared_counts": voc.get("counts"),
    }
    measured = {
        "documents": coverage["documents"],
        "identities": coverage["identities"],
        "documents_concept_atteste": coverage["documents_concept_atteste"],
        "documents_lacune_nommee": coverage["documents_lacune_nommee"],
        **{k: coverage["lacunes_par_motif"].get(k, 0)
           for k in EXPECTED_REGISTRIES if k.startswith("lacune_")},
        "concepts_total": concept_proofs["total"],
        "prouve": concept_proofs["par_classe"].get("prouve", 0),
        "declare_seul": concept_proofs["par_classe"].get("declare_seul", 0),
        "sans_preuve": concept_proofs["par_classe"].get("sans_preuve", 0),
        "modernes": concept_proofs["modernes_total"],
        "modernes_prouves": concept_proofs["modernes_par_classe"].get("prouve", 0),
        "modernes_decision_d": concept_proofs["modernes_decision_d"],
        "concepts_hors_unites_prouvees": hors,
    }
    for key, expected in EXPECTED_REGISTRIES.items():
        if measured.get(key) != expected:
            ecarts.append(
                f"registre/{key}: rejoué {measured.get(key)} vs "
                f"référence spec r50 {expected} "
                f"(écart={measured.get(key, 0) - expected})")
    declared_checks = {
        "couverture_documents": (cov.get("counts") or {}).get("documents")
        == coverage["documents"],
        "preuves_total_236": (proofs.get("counts") or {}).get("total")
        == concept_proofs["total"],
        "vocabulaire_hors_unites_68": (voc.get("counts") or {}).get(
            "concepts_hors_unites_prouvees") == hors,
        "vocabulaire_utilises_185": (voc.get("counts") or {}).get(
            "concepts_prouves_utilises_dans_au_moins_une_unite")
        == vocabulary["concepts_prouves_utilises_dans_au_moins_une_unite_recalcules"],
    }
    for name, ok in declared_checks.items():
        if not ok:
            ecarts.append(f"registre/{name}: compte déclaré divergent du rejeu")
    out = {
        "couverture": coverage, "preuves_concepts": concept_proofs,
        "vocabulaire": vocabulary, "mesures_vs_spec": measured,
        "declared_checks": declared_checks,
        "wall_seconds": round(time.monotonic() - t0, 3),
        "budget_seconds": None,
    }
    return out, ecarts


def _percussion_probes() -> tuple[dict, list[str]]:
    t0 = time.monotonic()
    ecarts: list[str] = []
    from anamu.composition_generation import declared_part_allocation
    from anamu.midi_programs import (PERCUSSION_CHANNEL, PERCUSSION_KEYS,
                                     gm_program_for, is_percussion_key)

    keys = ["drums", "percussion", "timpani"]
    programs = {k: gm_program_for(k) for k in keys}
    expected_none = {k: None for k in keys}
    if programs != expected_none:
        ecarts.append(f"percussions/gm_program_for: {programs} != {expected_none}")
    probes = {
        "gm_program_for": programs,
        "is_percussion_key": {k: is_percussion_key(k) for k in keys},
        "percussion_keys": sorted(PERCUSSION_KEYS),
        "percussion_channel_zero_based": PERCUSSION_CHANNEL,
        "allocations": {},
    }
    for label, instrumentation in (("drums_seul", ["drums"]),
                                   ("piano_et_drums", ["piano", "drums"])):
        parts, _voice_map, conflicts = declared_part_allocation(instrumentation)
        kinds = [c.get("kind") for c in conflicts]
        drums_parts = [p for p in parts if p["instrument_key"] == "drums"]
        probes["allocations"][label] = {
            "instrumentation": instrumentation, "parts": parts,
            "conflict_kinds": kinds, "conflicts": conflicts,
            "drums_part_voices": [p["voices"] for p in drums_parts],
        }
        if "declared_part_without_line" not in kinds:
            ecarts.append(
                f"percussions/{label}: refus 'declared_part_without_line' absent "
                f"(kinds={kinds})")
        if any(p["voices"] for p in drums_parts):
            ecarts.append(f"percussions/{label}: partie drums avec ligne {drums_parts}")
    probes["wall_seconds"] = round(time.monotonic() - t0, 3)
    probes["budget_seconds"] = None
    return probes, ecarts


def _run_guards() -> tuple[dict, list[str]]:
    results: dict[str, dict] = {}
    ecarts: list[str] = []
    for name, rel_path, timeout in GUARDS:
        t0 = time.monotonic()
        try:
            proc = subprocess.run(
                [sys.executable, str(REPO / rel_path)],
                env=_env(), cwd=str(REPO), capture_output=True, text=True,
                timeout=timeout)
            results[name] = {
                "exit_code": proc.returncode,
                "wall_seconds": round(time.monotonic() - t0, 3),
                "timeout_seconds": timeout,
                "stdout_tail": (proc.stdout or "").strip()[-600:],
                "stderr_tail": (proc.stderr or "").strip()[-300:],
            }
            if proc.returncode != 0:
                ecarts.append(
                    f"garde/{name}: exit={proc.returncode} "
                    f"stdout={(proc.stdout or '').strip()[-300:]}")
        except subprocess.TimeoutExpired:
            wall = round(time.monotonic() - t0, 3)
            results[name] = {"exit_code": None, "wall_seconds": wall,
                             "timeout_seconds": timeout, "stdout_tail": "",
                             "stderr_tail": "timeout"}
            ecarts.append(f"garde/{name}: timeout {timeout:g}s (wall={wall}s)")
    return results, ecarts


def _head_sha() -> str | None:
    try:
        proc = subprocess.run(["git", "rev-parse", "HEAD"], cwd=str(REPO),
                              capture_output=True, text=True, timeout=10)
        return proc.stdout.strip() or None
    except Exception:
        return None


def _md(report: dict) -> str:
    lines = [
        "# R50 — Benchmark figé avant promotion totale",
        "",
        "Rejeu borné par `analysis/validation/r50_benchmark_before.py` "
        "(sous-processus séquentiels timeoutés, un seul run lourd à la fois "
        "— la sonate 96 —, aucun réseau, aucun LLM : Intent structuré → "
        "`build_composition_plan` sans `vocabulary=` explicite — défaut "
        "produit de `compose()` — → génération bornée → critique → MIDI "
        "relu ; registres rejoués en comptages purs ; gardes r49 rejouées ; "
        "sondes percussions pures). **Aucun code produit modifié** : ce "
        "benchmark fige les références chiffrées du besoin r_057be5b0 avant "
        "l'extension du chantier 50 (promotion totale).",
        "",
        f"- Commande unique de reproduction : "
        f"`timeout 300 python3 analysis/validation/r50_benchmark_before.py` "
        f"(commit de départ `{report.get('head_commit_at_run')}`, seed {SEED}).",
        "- Budgets confrontés (publiés r44/r46, `anamu.composition-time-budgets/2`) : "
        "symbolique ≤2,0 s (≤16 créneaux) / ≤5,0 s (17-32) / ≤5,0 s (33-64) / "
        "≤16,0 s (65-120) ; plan ≤10,0 s ; critique ≤30,0 s. Intent structuré, "
        "exports MIDI, rejeu des registres, gardes et sondes : aucun budget "
        "publié séparé — mesurés, non imputés.",
        "- Références r49 comparables : sonate 33/96, trio 12/36, benchmark "
        "11/32 (corps entier), pièce moderne 15/40 (campagne r49).",
        "",
        "## Registres rejoués (comptages purs, lecture seule)",
        "",
        f"- Couverture : {report['registres']['couverture']['documents']} documents / "
        f"{report['registres']['couverture']['identities']} identités ; "
        f"{report['registres']['couverture']['documents_concept_atteste']} attestés / "
        f"{report['registres']['couverture']['documents_lacune_nommee']} lacunes "
        f"par motif `{report['registres']['couverture']['lacunes_par_motif']}` "
        f"(rejeu {report['registres']['wall_seconds']} s).",
        f"- Concepts : {report['registres']['preuves_concepts']['total']} "
        f"`{report['registres']['preuves_concepts']['par_classe']}` ; modernes "
        f"{report['registres']['preuves_concepts']['modernes_total']} "
        f"`{report['registres']['preuves_concepts']['modernes_par_classe']}`, "
        f"{report['registres']['preuves_concepts']['modernes_decision_d']} en décision (d).",
        f"- Vocabulaire : "
        f"{report['registres']['vocabulaire']['concepts_hors_unites_prouvees_recalcules']} "
        f"concepts hors unités prouvées (catalogue "
        f"{report['registres']['vocabulaire']['catalogue_sans_combinatoire']} + "
        f"non-promues {report['registres']['vocabulaire']['not_promues']}) ; "
        f"{report['registres']['vocabulaire']['concepts_prouves_utilises_dans_au_moins_une_unite_recalcules']} "
        f"utilisés dans au moins une unité. "
        f"Contrôles vs déclarés : `{report['registres']['declared_checks']}`.",
        "",
    ]
    for demand_id in ORDER:
        if demand_id not in report["demands"]:
            lines += [f"## {demand_id} — NON PUBLIÉ (échec nommé)", ""]
            continue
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
            f"(part {t['generic_share']}) — référence r49 "
            f"{v['reference_r49']['generic']}/{v['reference_r49']['slots']}, "
            f"identique={v['matches_reference_r49']}. Positions globales : "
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
        "## Sondes percussions (pures, horodatées)",
        "",
        f"- `gm_program_for('drums'|'percussion'|'timpani')` = "
        f"`{report['percussions']['gm_program_for']}` (aucun programme par défaut) ; "
        f"`is_percussion_key` = `{report['percussions']['is_percussion_key']}` ; "
        f"canal percussion (zéro-based) = {report['percussions']['percussion_channel_zero_based']} "
        f"(non alloué comme programme mélodique).",
    ]
    for label, alloc in report["percussions"]["allocations"].items():
        lines.append(
            f"- `{label}` ({alloc['instrumentation']}) : partie drums voix="
            f"`{alloc['drums_part_voices']}`, conflits "
            f"`{alloc['conflict_kinds']}` — refus nommé "
            f"`declared_part_without_line`, aucune ligne de remplissage.")
    lines += [
        f"- Temps des sondes : {report['percussions']['wall_seconds']} s "
        f"(budget publié : aucun, mesuré).",
        "",
        "## Gardes r49 rejouées",
        "",
    ]
    for name, g in report["gardes_r49"].items():
        lines.append(
            f"- `{name}` : exit={g['exit_code']}, wall {g['wall_seconds']} s "
            f"(timeout {g['timeout_seconds']} s) — {(g['stdout_tail'] or '')[-200:]}")
    lines += [
        "",
        "## Dépasseurs nommés (budgets r44/r46)",
        "",
        f"`{report.get('depasseurs_nommes')}` — liste vide = aucun dépassement "
        f"mesuré sur les étapes budgétées ; chaque dépassement éventuel est "
        f"publié ci-dessus avec sa mesure, jamais absorbé en silence.",
        "",
        "## Écarts vs r49 / spec nommés",
        "",
        f"`{report.get('ecarts_nommes')}` — chaque écart (registres, parts "
        f"generic_unproven, gardes, percussions) y figure avec sa mesure ; "
        f"liste vide = rejeu identique aux références figées.",
        "",
        "## Limites explicites",
        "",
        "- Benchmark figé avant promotion totale du chantier 50 : aucune "
        "extension de couverture, de vocabulaire ou de génération dans "
        "cette tâche ; ces chiffres sont la référence avant, à confronter "
        "aux rejeux après promotion.",
        "- La pièce moderne est rejouée sur le chemin structuré direct "
        "(Intent → plan → génération → critique → MIDI), sans la conversion "
        "audio de la campagne r49 (hors périmètre de ce rejeu borné).",
        "- Aucune acceptation musicale revendiquée : générations `proposed`, "
        "écoute hors périmètre de ce benchmark.",
        "",
        f"Échecs nommés : `{report.get('failures_named')}`. Contrôles : "
        f"`{report.get('checks')}`.",
        "",
        "JSON machine joint : `r50-benchmark-avant-promotion-totale.json`. MIDI des runs "
        "sous `$TMPDIR/r50-benchmark-avant` (purgés sauf `--keep`).",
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
    ecarts_nommes: list[str] = []

    registres, reg_ecarts = _registries_replay()
    ecarts_nommes.extend(reg_ecarts)

    percussions, perc_ecarts = _percussion_probes()
    ecarts_nommes.extend(perc_ecarts)

    gardes, garde_ecarts = _run_guards()
    ecarts_nommes.extend(garde_ecarts)

    demands: dict[str, dict] = {}
    for demand_id in ORDER:
        elapsed = time.monotonic() - started
        timeout = DEMANDS[demand_id]["timeout_seconds"]
        if elapsed + timeout > 290.0:
            note = (f"{demand_id}: skipped_outer_guard "
                    f"(écoulé={round(elapsed, 1)}s + timeout {timeout:g}s > 290s)")
            failures_named.append(note)
            depasseurs_nommes.append(note)
            ecarts_nommes.append(note)
            continue
        run = _run_worker(demand_id, timeout)
        if run["status"] != "ok":
            note = (f"{demand_id}: status={run['status']} "
                    f"wall={run['wall_seconds']}s timeout={run['timeout_seconds']}s "
                    f"stderr_tail={(run.get('stderr_tail') or '')[-300:]}")
            failures_named.append(note)
            ecarts_nommes.append(note)
            depasseurs_nommes.extend(run.get("depasseurs_nommes") or [])
            continue
        summary = _summarize(demand_id, run)
        demands[demand_id] = summary
        depasseurs_nommes.extend(summary["depasseurs_nommes"])
        ecarts_nommes.extend(summary["ecarts_vs_r49_nommes"])

    checks: dict[str, bool] = {}
    if len(demands) == 4:
        checks = {
            "all_four_demands_published": True,
            "slots_32_36_40_96": bool(
                demands["benchmark32"]["totals"]["slots"] == 32
                and demands["trio36"]["totals"]["slots"] == 36
                and demands["piece_moderne40"]["totals"]["slots"] == 40
                and demands["sonate96"]["totals"]["slots"] == 96),
            "default_vocabulary_loaded_all": all(
                v["vocabulary_status"] == "loaded" for v in demands.values()),
            "generic_positions_published_each_section": all(
                all("generic_unproven_positions_in_section" in s
                    for s in v["sections"]) for v in demands.values()),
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
            "generic_matches_r49_reference": all(
                v["matches_reference_r49"] for v in demands.values()),
            "within_published_budgets_r44_r46": all(
                v["within_published_budgets"] for v in demands.values()),
            "depasseurs_named_with_measure": True,
            "ecarts_named_with_measure": True,
        }
    core_checks = {
        "all_four_demands_published": checks.get("all_four_demands_published", False),
        "slots_32_36_40_96": checks.get("slots_32_36_40_96", False),
        "default_vocabulary_loaded_all": checks.get(
            "default_vocabulary_loaded_all", False),
        "generic_positions_published_each_section": checks.get(
            "generic_positions_published_each_section", False),
        "all_proposed_critique_ok": checks.get("all_proposed_critique_ok", False),
        "all_midi_program_change_present": checks.get(
            "all_midi_program_change_present", False),
        "all_step_times_published": checks.get("all_step_times_published", False),
        "registries_match_spec_and_declared": not reg_ecarts,
        "percussion_probes_program_none_and_refusal_named": not perc_ecarts,
        "guards_r49_green": not garde_ecarts,
    }
    report: dict = {
        "task": "r50-benchmark-avant-promotion-totale",
        "generated_by": "analysis/validation/r50_benchmark_before.py",
        "commande": "timeout 300 python3 analysis/validation/r50_benchmark_before.py",
        "head_commit_at_run": _head_sha(),
        "status_claimed": ("benchmark figé avant promotion totale du chantier 50 — "
                           "aucune acceptation musicale revendiquée, aucun code "
                           "produit modifié"),
        "envelope": {
            "sequential_subprocesses_one_at_a_time": True,
            "single_heavy_run": "sonate96 uniquement (timeout 120 s) ; les autres "
                                "demandes sont bornées à 60 s chacune",
            "network": "none (structured intent, no LLM)",
            "default_path": "build_composition_plan sans vocabulary= explicite "
                            "(défaut produit de compose())",
            "timeouts_seconds": {k: v["timeout_seconds"]
                                 for k, v in DEMANDS.items()},
            "guards_timeouts_seconds": {name: t for name, _p, t in GUARDS},
            "tmp_root": str(TMP),
            "resource_note": "threads BLAS bornés à 1 par l'environnement du worker",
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
            "intent_exports_registries_guards_probes":
                "aucun budget publié séparé — mesurés",
            "reference_r49_generic": REFERENCE_R49,
            "expected_registries_spec_r50": EXPECTED_REGISTRIES,
        },
        "registres": registres,
        "percussions": percussions,
        "gardes_r49": gardes,
        "demands": demands,
        "depasseurs_nommes": depasseurs_nommes,
        "ecarts_nommes": ecarts_nommes,
        "failures_named": failures_named,
        "checks": checks,
        "core_checks": core_checks,
    }
    report["envelope"]["wall_seconds_total"] = round(time.monotonic() - started, 3)
    OUTDIR.mkdir(parents=True, exist_ok=True)
    (OUTDIR / "r50-benchmark-avant-promotion-totale.json").write_text(
        json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    if demands:
        (OUTDIR / "r50-benchmark-avant-promotion-totale.md").write_text(
            _md(report), encoding="utf-8")
    if not args.keep:
        import shutil
        shutil.rmtree(TMP, ignore_errors=True)
    core_ok = bool(core_checks) and all(core_checks.values())
    print(json.dumps({"r50_benchmark": "PASS" if core_ok else "FAIL",
                      "core_checks": core_checks, "checks": checks,
                      "failures_named": failures_named,
                      "depasseurs_nommes": depasseurs_nommes,
                      "ecarts_nommes": ecarts_nommes,
                      "generic": {k: [v["totals"]["generic_unproven_slots"],
                                       v["totals"]["slots"]]
                                  for k, v in demands.items()},
                      "wall_seconds_total": report["envelope"]["wall_seconds_total"]},
                     ensure_ascii=False))
    return 0 if core_ok else 3


if __name__ == "__main__":
    raise SystemExit(main())
