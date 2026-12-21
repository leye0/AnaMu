"""Parcours musical réel H30 — route écrite score_ticks des intentions.

Exerce positivement, sur la partition MusicXML existante de CM-211 déjà
utilisée par les parcours H26 (route ``score_notation_context``), les trois
kinds admis en ``score_ticks`` (``metric_reduction``, ``phrase_hierarchy``,
``composite_layer``) :

- parcours moteur CLI ``analyse --midi-profile gm1 --score <MusicXML>
  --harmonic-intent <spec score_ticks>`` : le moteur borne les spans par la
  fin du score (``engine.py``) et relit statuts, témoins et limites dans
  ``harmonic_intent`` du rapport produit ;
- même parcours via le port ``harmony.evaluate_harmonic_intent`` aligné sur
  ``coordinate_system`` : mêmes statuts par contrainte, provenance
  ``score_ticks`` et spans étiquetés ``score_ticks`` ;
- refus : kind non admis (``formula``) rejeté explicitement ; mélange
  midi/score dans une même exécution sans appariement croisé ; détecteur
  bloqué/absent -> ``blocked_input_or_detector`` ; finding absent ou span
  sans témoin -> ``not_demonstrated`` explicite, jamais un témoin MIDI.

Sur CM-211, ``metric_reduction`` et ``phrase_hierarchy`` émettent des lignes
``score_ticks`` au span exact (témoins supported). ``composite_layer`` est
exercé sur la même entrée : le détecteur écrit n'y émet aucune relation
(seuil >= 6 notes actives non atteint sur cette partition à une portée), la
contrainte reste donc ``not_demonstrated`` documentée — aucun témoin n'est
inventé ni emprunté à la route MIDI.

Ce script n'est pas une suite de tests. Exécution (racine du dépôt) :
    python analysis/validation/h30_score_ticks_intents.py
Chaque étape émet une ligne JSON ; le statut global n'est ``complete`` que si
chaque fait attendu a été observé.
"""
from __future__ import annotations

import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
ANALYSIS = ROOT / "analysis"
sys.path.insert(0, str(ANALYSIS))
from anamu_analysis.run_workspace import run_tempdir as _run_tempdir
from anamu_analysis.compact_report import read_report_value
ENV = {**os.environ, "PYTHONPATH": str(ANALYSIS) + os.pathsep + os.environ.get("PYTHONPATH", "")}

MIDI_MAIN = ROOT / "docs/courses/berklee/CM-211/six-quartes-trois-fonctions.mid"
SCORE_XML = ROOT / "docs/courses/berklee/CM-211/partition-six-quartes-trois-fonctions.musicxml"
SPEC = ROOT / "analysis/validation/intents/h26-score-ticks.json"
SCORE_END = 49920

# Statuts attendus par contrainte sur CM-211 (route écrite), observés en
# direct sur score_notation_context avant rédaction de ce parcours.
EXPECTED = {
    "cm211-score-fin0-literal": "supported",
    "cm211-score-fin0-avoid-literal": "avoidance_conflict",
    "cm211-score-shared-reference-partition": "supported",
    "cm211-score-local-arrival-partition": "supported",
    "cm211-score-composite-require": "not_demonstrated",
    "cm211-score-absent-metric": "not_demonstrated",
    "cm211-score-absent-phrase": "not_demonstrated",
}


def emit(obj: dict) -> None:
    print(json.dumps(obj, ensure_ascii=False, allow_nan=False, default=str), flush=True)


def run_port(document, spec, bundle, end_tick, profile):
    from anamu.application.model import Revision
    from anamu.integration.ports import (
        HARMONIC_INTENT_OPERATION_ID,
        OperationContext,
        default_registry,
    )

    revision = Revision(revision_id="h30-score-ticks-revision", project_id="h30-project", document=document)
    context = OperationContext(
        revision=revision,
        params={
            "harmonic_intent_spec": spec,
            "harmonic_observations": bundle,
            "profile": profile,
            "end_tick": end_tick,
        },
    )
    return default_registry().run(HARMONIC_INTENT_OPERATION_ID, context)


def statuses_by_id(result):
    return {
        evaluation.constraint_id: str((evaluation.measures or {}).get("harmonic_intent_status"))
        for evaluation in result.evaluations
    }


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

    # --- 1. Parcours moteur CLI : entrée écrite + spec score_ticks ---
    with _run_tempdir('h30-score-ticks-intents') as tmp:
        out = Path(tmp) / "analysis"
        proc = subprocess.run(
            [
                sys.executable, "-m", "anamu_analysis.cli",
                "--repo", str(ROOT),
                "analyse", str(MIDI_MAIN),
                "--midi-profile", "gm1",
                "--score", str(SCORE_XML),
                "--harmonic-intent", str(SPEC),
                "--out", str(out),
            ],
            cwd=ROOT, capture_output=True, text=True, timeout=600, env=ENV,
        )
        report_path = out / "report.json"
        step("cli_cm211_score_exit", proc.returncode == 0 and report_path.is_file(),
             returncode=proc.returncode, stderr=proc.stderr[-800:] if proc.returncode else None)
        report = read_report_value(report_path) if report_path.is_file() else {}

    intent = report.get("harmonic_intent") or {}
    engine_by_id = {c["id"]: c for c in intent.get("constraints") or []}
    engine_statuses = {cid: row.get("status") for cid, row in engine_by_id.items()}
    observations = report.get("observations") or []

    def obs_at(index):
        if isinstance(index, int) and 0 <= index < len(observations):
            return observations[index]
        return {}

    # --- 2. metric_reduction : témoin supported sur ligne score_ticks ---
    main_row = engine_by_id.get("cm211-score-fin0-literal") or {}
    witness = (main_row.get("matching_witnesses") or [{}])[0]
    reading = witness.get("reading") or {}
    w_obs = obs_at(witness.get("observation_index"))
    step(
        "score_metric_supported_written_witness",
        engine_statuses.get("cm211-score-fin0-literal") == "supported"
        and intent.get("coordinate_system") == "score_ticks"
        and witness.get("span_ticks") == [0, 1920]
        and isinstance(witness.get("observation_index"), int)
        and w_obs.get("kind") == "metric_harmonic_reduction"
        and w_obs.get("detector") == "score_notation_context"
        and (w_obs.get("observed") or {}).get("coordinate_system") == "score_ticks"
        and reading.get("support") == "literal_invariant_collection"
        and reading.get("level") == 0
        and reading.get("window_index") == 0
        and reading.get("collection_basis") == "metric_window"
        and reading.get("in_coarsest_supported_partition") is True
        and reading.get("pitch_classes") == [0, 4, 7],
        status=engine_statuses.get("cm211-score-fin0-literal"),
        coordinate_system=intent.get("coordinate_system"),
        witness_observation_index=witness.get("observation_index"),
        witness_observation_kind=w_obs.get("kind"),
        witness_detector=w_obs.get("detector"),
        witness_coordinate_system=(w_obs.get("observed") or {}).get("coordinate_system"),
        witness_span=witness.get("span_ticks"),
    )
    step(
        "score_metric_avoid_conflict_not_refutation",
        engine_statuses.get("cm211-score-fin0-avoid-literal") == "avoidance_conflict",
        status=engine_statuses.get("cm211-score-fin0-avoid-literal"),
    )

    # --- 3. phrase_hierarchy : partitions soutenues, sélection non établie ---
    phrase_rows = {}
    phrase_detail = {}
    for cid in ("cm211-score-shared-reference-partition", "cm211-score-local-arrival-partition"):
        row = engine_by_id.get(cid) or {}
        w = (row.get("matching_witnesses") or [{}])[0]
        r = w.get("reading") or {}
        o = obs_at(w.get("observation_index"))
        phrase_rows[cid] = (
            row.get("status") == "supported"
            and w.get("span_ticks") == [0, SCORE_END]
            and o.get("kind") == "harmonic_phrase_hierarchy"
            and o.get("detector") == "score_notation_context"
            and (o.get("observed") or {}).get("coordinate_system") == "score_ticks"
            and r.get("selection") == "not_established"
            and len(row.get("other_readings") or []) == 3
        )
        phrase_detail[cid] = {
            "status": row.get("status"),
            "policy": r.get("policy"),
            "alternative_id": r.get("alternative_id"),
            "unit_count": r.get("unit_count"),
            "other_readings": len(row.get("other_readings") or []),
            "observation_index": w.get("observation_index"),
        }
    step("score_phrase_supported_written_witnesses", all(phrase_rows.values()),
         **phrase_detail)

    # --- 4. composite_layer exercé : aucun témoin écrit sur CM-211 ---
    comp_row = engine_by_id.get("cm211-score-composite-require") or {}
    comp_obs = [o for o in observations
                if o.get("kind") == "composite_harmony_profile"
                and o.get("detector") == "score_notation_context"]
    comp_candidates = sum(len(o.get("candidate_interpretations") or []) for o in comp_obs)
    comp_status = (comp_obs[0].get("observed") or {}).get("status") if comp_obs else None
    step(
        "score_composite_exercised_not_demonstrated_no_midi_witness",
        engine_statuses.get("cm211-score-composite-require") == "not_demonstrated"
        and not comp_row.get("matching_witnesses")
        and len(comp_obs) == 1
        and comp_candidates == 0
        and comp_status == "observed",
        status=engine_statuses.get("cm211-score-composite-require"),
        written_composite_observations=len(comp_obs),
        written_composite_candidates=comp_candidates,
        written_composite_detector_status=comp_status,
        limits=("le détecteur score_notation_context n'émet aucune relation "
                "composite sur CM-211 (seuil >= 6 notes actives non atteint) : "
                "not_demonstrated explicite, jamais un témoin de la route MIDI"),
    )

    # --- 5. Spans absents : not_demonstrated, jamais une réfutation ---
    absent_ok = all(
        engine_statuses.get(cid) == "not_demonstrated"
        and not (engine_by_id.get(cid) or {}).get("matching_witnesses")
        for cid in ("cm211-score-absent-metric", "cm211-score-absent-phrase")
    )
    step(
        "score_absent_spans_not_demonstrated",
        absent_ok,
        absent_metric=engine_statuses.get("cm211-score-absent-metric"),
        absent_phrase=engine_statuses.get("cm211-score-absent-phrase"),
        status_counts=intent.get("status_counts"),
        limits=intent.get("limits"),
    )
    step(
        "score_intent_limits_and_counts",
        intent.get("coordinate_system") == "score_ticks"
        and any("absence is not musical impossibility" in str(limit) for limit in intent.get("limits") or [])
        and intent.get("status_counts") == {"avoidance_conflict": 1, "not_demonstrated": 3, "supported": 3},
        status_counts=intent.get("status_counts"),
    )

    # --- 6. Même spec via le port aligné : mêmes statuts, provenance score ---
    from anamu.application.model import MusicalDocument
    from anamu_analysis.application_bridge import harmonic_evidence, import_and_analyse
    from anamu_analysis.notation_relations import analyze_score_notation
    from anamu_analysis.detectors import score_notation_context

    score_report = analyze_score_notation(SCORE_XML)
    score_observations = score_notation_context(score_report)
    score_bundle = {
        "observations": score_observations,
        "execution": [{"id": "score_notation_context", "status": "completed"}],
    }
    score_end = score_report["score"]["end_tick"]
    score_ppq = score_report["score"]["ticks_per_quarter"]
    spec = json.loads(SPEC.read_text(encoding="utf-8"))
    score_document = MusicalDocument(payload={
        "ticks_per_quarter_score": score_ppq,
        "end_tick": score_end,
    })
    port_result = run_port(score_document, spec, score_bundle, score_end, "unknown")
    port_statuses = statuses_by_id(port_result)
    port_provenance = (
        (port_result.evaluations[0].measures or {}).get("provenance") or {}
        if port_result.evaluations else {}
    )
    port_spans = [evaluation.span for evaluation in port_result.evaluations]
    step(
        "port_matches_engine_statuses_score_provenance",
        port_statuses == EXPECTED
        and port_statuses == engine_statuses
        and port_provenance.get("coordinate_system") == "score_ticks"
        # Le port publie PARTIAL des qu'une contrainte est not_demonstrated /
        # bloquee (unknown = MISSING_EVIDENCE) : ce n'est pas un echec du
        # parcours, les statuts par contrainte restent ceux du moteur.
        and str(port_result.status).endswith("PARTIAL")
        and len(port_spans) == len(EXPECTED)
        and all(span is not None and span.clock_id == "score_ticks" and span.scope == "score_ticks"
                for span in port_spans),
        engine_statuses=engine_statuses,
        port_statuses=port_statuses,
        provenance_coordinate_system=port_provenance.get("coordinate_system"),
        span_clocks=[span.clock_id if span else None for span in port_spans],
        run_status=str(port_result.status),
    )

    # --- 7. Refus : kind non admis en score_ticks (formula) ---
    from anamu_analysis.harmonic_intent import evaluate_harmonic_intent

    formula_spec = {
        "coordinate_system": "score_ticks",
        "constraints": [{
            "id": "cm211-score-formula-rejected",
            "kind": "formula",
            "span_ticks": [0, 1920],
            "expect": "require",
            "match": {"name": "predominant_dominant_tonic", "tonic_pc": 0},
        }],
    }
    try:
        evaluate_harmonic_intent(
            score_observations, [{"id": "score_notation_context", "status": "completed"}],
            formula_spec, score_end, "unknown",
        )
        engine_rejection = "not_rejected"
    except ValueError as exc:
        engine_rejection = str(exc)
    formula_result = run_port(score_document, formula_spec, score_bundle, score_end, "unknown")
    step(
        "formula_on_score_route_rejected_without_witness",
        "not admitted on the score_ticks route" in engine_rejection
        and str(formula_result.status).endswith("BLOCKED")
        and not formula_result.evaluations
        and any("intention invalide" in str(error) for error in formula_result.errors)
        and any("score_ticks" in str(error) for error in formula_result.errors),
        engine_rejection=engine_rejection,
        run_status=str(formula_result.status),
        errors=list(formula_result.errors),
        evaluation_count=len(formula_result.evaluations),
    )

    # --- 8. Mélange midi/score : aucun appariement croisé ---
    imported = import_and_analyse(MIDI_MAIN, profile="gm1")
    midi_bundle = harmonic_evidence(imported)
    mixed_observations = list(midi_bundle["observations"]) + list(score_observations)
    mixed_execution = list(midi_bundle["execution"]) + [{"id": "score_notation_context", "status": "completed"}]
    # Une contrainte score_ticks au span exact du témoin écrit, en présence
    # des lignes MIDI de la même pièce : seul le témoin score peut matcher.
    mixed_report = evaluate_harmonic_intent(
        mixed_observations, mixed_execution,
        {"coordinate_system": "score_ticks", "constraints": [spec["constraints"][0]]},
        score_end, "unknown",
    )
    mixed_row = (mixed_report.get("constraints") or [{}])[0]
    mixed_witness = (mixed_row.get("matching_witnesses") or [{}])[0]
    mixed_obs = mixed_observations[mixed_witness.get("observation_index")] \
        if isinstance(mixed_witness.get("observation_index"), int) else {}
    # Et symétriquement : une contrainte midi_ticks ne doit jamais matcher
    # une ligne score_ticks copiée dans le faisceau MIDI.
    import copy

    score_metric_row = [o for o in score_observations if o.get("kind") == "metric_harmonic_reduction"]
    midi_only_rejected = False
    if score_metric_row:
        forged = copy.deepcopy(score_metric_row[0])
        # Ligne écrite présentée au détecteur MIDI : jamais appariée en midi_ticks.
        rep_midi = evaluate_harmonic_intent(
            [forged], [{"id": "tonal_continuation", "status": "completed"}],
            {"coordinate_system": "midi_ticks", "constraints": [{
                "id": "forged-midi",
                "kind": "metric_reduction",
                "span_ticks": [0, 1920],
                "expect": "require",
                "match": {"support": "literal_invariant_collection"},
            }]},
            imported.analysis["features"]["end_tick"], "gm1",
        )
        midi_only_rejected = (
            rep_midi["constraints"][0]["status"] == "not_demonstrated"
            and not rep_midi["constraints"][0]["matching_witnesses"]
        )
    step(
        "mixed_midi_score_no_cross_pairing",
        mixed_row.get("status") == "supported"
        and mixed_obs.get("detector") == "score_notation_context"
        and (mixed_obs.get("observed") or {}).get("coordinate_system") == "score_ticks"
        and midi_only_rejected,
        mixed_status=mixed_row.get("status"),
        mixed_witness_detector=mixed_obs.get("detector"),
        mixed_witness_coordinate_system=(mixed_obs.get("observed") or {}).get("coordinate_system"),
        written_row_never_matches_midi_span=midi_only_rejected,
    )

    # --- 9. Détecteur bloqué/absent : blocked_input_or_detector ---
    blocked_ok = True
    blocked_detail = {}
    for label, execution in (
        ("blocked", [{"id": "score_notation_context", "status": "blocked"}]),
        ("absent", []),
    ):
        rep = evaluate_harmonic_intent(
            score_observations, execution,
            {"coordinate_system": "score_ticks", "constraints": [spec["constraints"][0]]},
            score_end, "unknown",
        )
        row_status = rep["constraints"][0]["status"]
        blocked_detail[label] = row_status
        # Statut bloqué = jamais un témoin admis : l'évaluateur conserve le
        # témoin brut mais ne le publie pas comme matching_witness admis
        # (accepted est vide dès que le statut est bloqué). On exige donc
        # le statut bloqué, pas l'absence de ligne candidate.
        blocked_ok = blocked_ok and row_status == "blocked_input_or_detector"
    # Finding phrase absent du faisceau : bloqué, jamais lu comme absence de phrase.
    no_phrase_obs = [o for o in score_observations if o.get("kind") != "harmonic_phrase_hierarchy"]
    rep_no_phrase = evaluate_harmonic_intent(
        no_phrase_obs, [{"id": "score_notation_context", "status": "completed"}],
        {"coordinate_system": "score_ticks", "constraints": [spec["constraints"][2]]},
        score_end, "unknown",
    )
    blocked_ok = blocked_ok and rep_no_phrase["constraints"][0]["status"] == "blocked_input_or_detector"
    blocked_detail["finding_phrase_absent"] = rep_no_phrase["constraints"][0]["status"]
    step("blocked_or_absent_detector_blocks_never_refutes", blocked_ok, **blocked_detail)

    emit({"global_status": "complete" if ok else "echec", "steps": [s["step"] for s in steps]})
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
