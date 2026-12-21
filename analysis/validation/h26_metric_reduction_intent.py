"""Parcours musical réel H26 — réduction métrique exposée à l'évaluation d'intentions.

Exécute la CLI analyse en profil gm1 sur l'entrée MIDI pédagogique CM-211
(six-quartes-trois-fonctions) avec une spec d'intention réduite au nouveau kind
``metric_reduction``, puis relit statuts, témoins et limites dans le rapport
produit. Vérifie en outre, sur ``exemple.mid`` du même cours :

- qu'une candidate irrégulière (``irregular:7:1920:0``) est évaluée sans être
  jamais promue en fenêtre de partition métrique sélectionnée ;
- que ``harmonic_evidence`` transmet le finding ``metric_harmonic_reduction``
  depuis un rapport moteur existant sans relancer de détecteur ;
- que le schéma du port ``harmony.evaluate_harmonic_intent`` énumère le
  nouveau kind et ses champs ;
- qu'une ligne ``score_ticks`` du même finding n'est jamais appariée à un
  span midi_ticks.

Ce script n'est pas une suite de tests. Exécution (racine du dépôt) :
    python analysis/validation/h26_metric_reduction_intent.py
Chaque étape émet une ligne JSON ; le statut global n'est ``complete`` que si
chaque fait attendu a été observé.
"""
from __future__ import annotations

import copy
import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
ANALYSIS = ROOT / "analysis"
sys.path.insert(0, str(ANALYSIS))
from anamu_analysis.compact_report import read_report_value
from anamu_analysis.run_workspace import run_tempdir as _run_tempdir
# Le sous-processus CLI doit aussi résoudre le checkout courant : sans cela,
# un paquet installé pointant sur un autre worktree masquerait le code de
# cette branche.
ENV = {**os.environ, "PYTHONPATH": str(ANALYSIS) + os.pathsep + os.environ.get("PYTHONPATH", "")}

MIDI_MAIN = "docs/courses/berklee/CM-211/six-quartes-trois-fonctions.mid"
MIDI_IRREGULAR = "docs/courses/berklee/CM-211/exemple.mid"
SPEC = ROOT / "analysis/validation/intents/h26-metric-reduction.json"


def emit(obj: dict) -> None:
    print(json.dumps(obj, ensure_ascii=False, allow_nan=False, default=str), flush=True)


def main() -> int:
    steps: list[dict] = []
    ok = True

    def step(name: str, observed: bool, **extra) -> None:
        nonlocal ok
        ok = ok and observed
        row = {"step": name, "status": "observed" if observed else "echec"}
        row.update(extra)
        steps.append(row)
        emit(row)

    commit = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip()
    emit({"checkout": commit})

    from anamu_analysis.harmonic_intent import evaluate_harmonic_intent

    # --- 1. Parcours CLI réel sur CM-211 (gm1, spec réduite au nouveau kind) ---
    with _run_tempdir('h26-metric-reduction-intent') as tmp:
        out = Path(tmp) / "analysis"
        proc = subprocess.run(
            [
                sys.executable, "-m", "anamu_analysis.cli",
                "--repo", str(ROOT),
                "analyse", str(ROOT / MIDI_MAIN),
                "--midi-profile", "gm1",
                "--harmonic-intent", str(SPEC),
                "--out", str(out),
            ],
            cwd=ROOT, capture_output=True, text=True, timeout=600, env=ENV,
        )
        report_path = out / "report.json"
        step("cli_cm211_exit", proc.returncode == 0 and report_path.is_file(),
             returncode=proc.returncode, stderr=proc.stderr[-500:] if proc.returncode else None)
        report = read_report_value(report_path) if report_path.is_file() else {}
    intent = report.get("harmonic_intent") or {}
    by_id = {c["id"]: c for c in intent.get("constraints") or []}
    main_row = by_id.get("cm211-fin0-literal-partition") or {}
    witness = (main_row.get("matching_witnesses") or [{}])[0]
    reading = witness.get("reading") or {}
    step(
        "cm211_exact_span_supported",
        main_row.get("status") == "supported"
        and witness.get("span_ticks") == [0, 1920]
        and isinstance(witness.get("observation_index"), int)
        and reading.get("support") == "literal_invariant_collection"
        and reading.get("level") == 0
        and reading.get("window_index") == 0
        and reading.get("collection_basis") == "metric_window"
        and reading.get("in_coarsest_supported_partition") is True
        and reading.get("pitch_classes") == [0, 4, 7],
        status=main_row.get("status"),
        witness_observation_index=witness.get("observation_index"),
        witness_span=witness.get("span_ticks"),
        exact_reading=reading.get("exact_reading"),
    )
    step(
        "cm211_avoid_conflict_not_refutation",
        (by_id.get("cm211-fin0-avoid-literal") or {}).get("status") == "avoidance_conflict",
        status=(by_id.get("cm211-fin0-avoid-literal") or {}).get("status"),
    )
    unresolved = by_id.get("cm211-unresolved-6240") or {}
    absent = by_id.get("cm211-absent-span") or {}
    step(
        "cm211_unresolved_and_absent_abstain_never_refute",
        unresolved.get("status") == "not_demonstrated" and not unresolved.get("matching_witnesses")
        and absent.get("status") == "not_demonstrated" and not absent.get("matching_witnesses"),
        unresolved_status=unresolved.get("status"),
        unresolved_other_readings=len(unresolved.get("other_readings") or []),
        absent_status=absent.get("status"),
        limits=intent.get("limits"),
    )
    step(
        "cm211_limits_declared",
        any("absence is not musical impossibility" in str(limit) for limit in intent.get("limits") or []),
        status_counts=intent.get("status_counts"),
    )

    # --- 2. Candidate irrégulière jamais promue en partition métrique ---
    from anamu_analysis.midi_io import read_midi
    from anamu_analysis.detectors import tonal_continuation

    features = read_midi(ROOT / MIDI_IRREGULAR, "gm1")
    observations = tonal_continuation(features)
    spec_irregular = {
        "coordinate_system": "midi_ticks",
        "constraints": [
            {
                "id": "irreg-supported",
                "kind": "metric_reduction",
                "span_ticks": [1920, 3840],
                "expect": "require",
                "match": {"collection_basis": "irregular_candidate", "irregular_root_pc": 0},
            },
            {
                "id": "irreg-never-metric-partition",
                "kind": "metric_reduction",
                "span_ticks": [1920, 3840],
                "expect": "require",
                "match": {
                    "collection_basis": "metric_window",
                    "in_coarsest_supported_partition": True,
                    "support": "literal_invariant_collection",
                },
            },
        ],
    }
    rep = evaluate_harmonic_intent(
        observations, [{"id": "tonal_continuation", "status": "completed"}],
        spec_irregular, features["end_tick"], "gm1",
    )
    irreg_row = {c["id"]: c for c in rep["constraints"]}
    irreg_witness = (irreg_row["irreg-supported"].get("matching_witnesses") or [{}])[0]
    irreg_reading = irreg_witness.get("reading") or {}
    step(
        "irregular_candidate_supported_without_promotion",
        irreg_row["irreg-supported"]["status"] == "supported"
        and irreg_reading.get("collection_basis") == "irregular_candidate"
        and irreg_reading.get("in_coarsest_supported_partition") is False
        and irreg_reading.get("irregular_template") == "major_seventh"
        and irreg_row["irreg-never-metric-partition"]["status"] == "not_demonstrated",
        irreg_status=irreg_row["irreg-supported"]["status"],
        partition_status=irreg_row["irreg-never-metric-partition"]["status"],
        irregular_template=irreg_reading.get("irregular_template"),
    )

    # --- 3. Pont applicatif : transmission sans relance ni recopie des notes ---
    from anamu_analysis.application_bridge import (
        _HARMONIC_EVIDENCE_KINDS,
        harmonic_evidence,
        import_and_analyse,
    )

    imported = import_and_analyse(ROOT / MIDI_IRREGULAR, profile="gm1")
    source_rows = [o for o in imported.analysis["observations"] if o.get("kind") == "metric_harmonic_reduction"]
    bundle = harmonic_evidence(imported)
    forwarded = [o for o in bundle["observations"] if o.get("kind") == "metric_harmonic_reduction"]
    step(
        "bridge_forwards_finding_without_rerun",
        "metric_harmonic_reduction" in _HARMONIC_EVIDENCE_KINDS
        and len(source_rows) == 1 and len(forwarded) == 1
        and forwarded[0]["observed"]["windows"] == source_rows[0]["observed"]["windows"]
        and any(e.get("id") == "tonal_continuation" for e in bundle["execution"]),
        forwarded_count=len(forwarded),
        source_windows=len(source_rows[0]["observed"]["windows"]) if source_rows else None,
    )

    # --- 4. Schéma du port : kind et champs énumérés ---
    from anamu.integration.ports import HARMONIC_INTENT_INPUT_SCHEMA

    spec_schema = HARMONIC_INTENT_INPUT_SCHEMA["params"]["harmonic_intent_spec"]
    fields = spec_schema["fields_by_kind"].get("metric_reduction") or []
    step(
        "port_schema_enumerates_kind_and_fields",
        "metric_reduction" in spec_schema["constraints"]
        and {"support", "level", "collection_basis", "irregular_template", "pitch_classes"} <= set(fields)
        and "irregular_candidate" in spec_schema["notes"]
        and "score_ticks" in spec_schema["notes"],
        fields=fields,
    )

    # --- 5. Filtrage coordinate_system : jamais d'appariement score -> MIDI ---
    score_row = copy.deepcopy(source_rows[0])
    score_row["observed"]["coordinate_system"] = "score_ticks"
    rep_score = evaluate_harmonic_intent(
        [score_row], [{"id": "tonal_continuation", "status": "completed"}],
        {
            "coordinate_system": "midi_ticks",
            "constraints": [{
                "id": "score-row",
                "kind": "metric_reduction",
                "span_ticks": [1920, 2880],
                "expect": "require",
                "match": {"support": "literal_invariant_collection"},
            }],
        },
        features["end_tick"], "gm1",
    )
    step(
        "score_ticks_row_never_matches_midi_span",
        rep_score["constraints"][0]["status"] == "not_demonstrated"
        and not rep_score["constraints"][0]["matching_witnesses"],
        status=rep_score["constraints"][0]["status"],
    )

    emit({"global_status": "complete" if ok else "echec", "steps": [s["step"] for s in steps]})
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
