"""Parcours musical réel H30 — contrat du port harmonique sur la route score_ticks.

Construit le faisceau via ``application_bridge.harmonic_evidence`` depuis un
rapport moteur MIDI existant (HR-112 gm1) et, pour la route écrite, depuis
``score_notation_context`` sur la partition MusicXML existante de CM-211,
puis exécute l'opération du port ``harmony.evaluate_harmonic_intent`` en
``midi_ticks``/gm1 et en ``score_ticks``, et relit statuts, provenance et
spans dans le ``RunResult`` produit :

- une spec ``score_ticks`` sur un kind admis (``metric_reduction``,
  ``phrase_hierarchy``) ne porte ni déclaration, ni provenance, ni span
  étiquetés ``midi_ticks`` à tort ; un span sans PPQ score déclaré est
  ``None``, jamais converti ;
- la spec ``midi_ticks`` gm1 existante (``hr112.json``) garde ses statuts
  historiques via le port ;
- un kind non admis en ``score_ticks`` (``formula``) est rejeté par le
  noyau et produit un résultat bloqué du port, sans appariement sur des
  lignes MIDI ;
- les champs publiés par kind dans le schéma restent égaux aux champs du
  noyau pour les onze kinds ;
- les limitations publiées ne déclarent plus la route écrite inexistante.

Ce script n'est pas une suite de tests. Exécution (racine du dépôt) :
    python analysis/validation/h30_score_ticks_port.py
Chaque étape émet une ligne JSON ; le statut global n'est ``complete`` que si
chaque fait attendu a été observé.
"""
from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
ANALYSIS = ROOT / "analysis"
sys.path.insert(0, str(ANALYSIS))

HR112_MIDI = ROOT / "docs/courses/berklee/HR-112/exemple.mid"
HR112_SPEC = ROOT / "analysis/validation/intents/hr112.json"
HR212_MIDI = ROOT / "docs/courses/berklee/HR-212/dominante-resout-devie-ou-glisse.mid"
HR212_SPEC = ROOT / "analysis/validation/intents/hr212.json"
SCORE_XML = ROOT / "docs/courses/berklee/CM-211/partition-six-quartes-trois-fonctions.musicxml"


def emit(obj: dict) -> None:
    print(json.dumps(obj, ensure_ascii=False, allow_nan=False, default=str), flush=True)


def run_port(document, spec, bundle, end_tick, profile):
    from anamu.application.model import Revision
    from anamu.integration.ports import (
        HARMONIC_INTENT_OPERATION_ID,
        OperationContext,
        default_registry,
    )

    revision = Revision(revision_id="h30-revision", project_id="h30-project", document=document)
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

    from anamu.application.model import MusicalDocument
    from anamu.integration.ports import (
        HARMONIC_INTENT_INPUT_SCHEMA,
        HARMONIC_INTENT_LIMITATIONS,
    )
    from anamu_analysis.harmonic_intent import FIELDS

    # --- 1. Champs publiés par kind égaux aux champs du noyau (onze kinds) ---
    published = HARMONIC_INTENT_INPUT_SCHEMA["params"]["harmonic_intent_spec"]["fields_by_kind"]
    step(
        "published_fields_equal_core_eleven_kinds",
        set(published) == set(FIELDS)
        and len(FIELDS) == 11
        and all(list(published[kind]) == list(FIELDS[kind]) for kind in FIELDS),
        kinds=sorted(FIELDS),
        mismatch=[kind for kind in FIELDS if list(published.get(kind) or []) != list(FIELDS[kind])],
    )

    # --- 2. Route midi_ticks gm1 : hr112 garde ses statuts historiques ---
    from anamu_analysis.application_bridge import harmonic_evidence, import_and_analyse

    imported = import_and_analyse(HR112_MIDI, profile="gm1")
    bundle = harmonic_evidence(imported)
    hr_spec = json.loads(HR112_SPEC.read_text(encoding="utf-8"))
    midi_result = run_port(
        imported.document, hr_spec, bundle,
        imported.analysis["features"]["end_tick"], "gm1",
    )
    midi_statuses = statuses_by_id(midi_result)
    midi_provenance = (
        (midi_result.evaluations[0].measures or {}).get("provenance") or {}
        if midi_result.evaluations else {}
    )
    midi_spans = [evaluation.span for evaluation in midi_result.evaluations]
    step(
        "midi_hr112_statuses_preserved",
        midi_statuses.get("literal-ii-v-i") == "supported"
        and midi_statuses.get("associated-ii") == "supported"
        and midi_statuses.get("no-substitution-route") == "not_observed_not_proven_absent"
        and midi_provenance.get("coordinate_system") == "midi_ticks"
        and all(span is not None and span.clock_id == "midi_ticks" and span.scope == "midi_ticks"
                for span in midi_spans),
        statuses=midi_statuses,
        run_status=str(midi_result.status),
        provenance_coordinate_system=midi_provenance.get("coordinate_system"),
        span_clocks=[span.clock_id if span else None for span in midi_spans],
    )

    # Statut historique substitution_only conservé sur la route MIDI.
    imported212 = import_and_analyse(HR212_MIDI, profile="gm1")
    bundle212 = harmonic_evidence(imported212)
    hr212_spec = json.loads(HR212_SPEC.read_text(encoding="utf-8"))
    hr212_result = run_port(
        imported212.document, hr212_spec, bundle212,
        imported212.analysis["features"]["end_tick"], "gm1",
    )
    hr212_statuses = statuses_by_id(hr212_result)
    step(
        "midi_hr212_substitution_only_preserved",
        hr212_statuses.get("strict-ii-v-i") == "substitution_only"
        and hr212_statuses.get("alternative-slot") == "supported"
        and hr212_statuses.get("avoid-iv-v-i") == "avoidance_conflict",
        statuses=hr212_statuses,
    )

    # --- 3. Route score_ticks : provenance et spans du rapport, jamais midi ---
    from anamu_analysis.detectors import score_notation_context
    from anamu_analysis.notation_relations import analyze_score_notation

    score_report = analyze_score_notation(SCORE_XML)
    score_observations = score_notation_context(score_report)
    score_bundle = {
        "observations": score_observations,
        "execution": [{"id": "score_notation_context", "status": "completed"}],
    }
    score_end = score_report["score"]["end_tick"]
    score_ppq = score_report["score"]["ticks_per_quarter"]
    score_spec = {
        "coordinate_system": "score_ticks",
        "constraints": [
            {
                "id": "score-metric-supported",
                "kind": "metric_reduction",
                "span_ticks": [0, 1920],
                "expect": "require",
                "match": {"support": "literal_invariant_collection", "level": 0, "window_index": 0},
            },
            {
                "id": "score-metric-avoid-conflict",
                "kind": "metric_reduction",
                "span_ticks": [0, 1920],
                "expect": "avoid",
                "match": {"support": "literal_invariant_collection", "level": 0, "window_index": 0},
            },
            {
                "id": "score-phrase-supported",
                "kind": "phrase_hierarchy",
                "span_ticks": [0, score_end],
                "expect": "require",
                "match": {"selection": "not_established"},
            },
        ],
    }
    # PPQ score distinct du PPQ MIDI du document (480 des deux côtés ici,
    # mais la clé score_ticks_per_quarter est la seule lue sur cette route) :
    # le document de la route écrite ne porte aucun ticks_per_quarter MIDI.
    score_document = MusicalDocument(payload={
        "ticks_per_quarter_score": score_ppq,
        "end_tick": score_end,
    })
    score_result = run_port(score_document, score_spec, score_bundle, score_end, "unknown")
    score_statuses = statuses_by_id(score_result)
    score_provenance = (
        (score_result.evaluations[0].measures or {}).get("provenance") or {}
        if score_result.evaluations else {}
    )
    score_spans = [evaluation.span for evaluation in score_result.evaluations]
    observation_provenance = (
        dict(score_result.observations[0].data) if score_result.observations else {}
    )
    step(
        "score_ticks_route_statuses_and_provenance",
        score_statuses.get("score-metric-supported") == "supported"
        and score_statuses.get("score-metric-avoid-conflict") == "avoidance_conflict"
        and score_statuses.get("score-phrase-supported") == "supported"
        and score_provenance.get("coordinate_system") == "score_ticks"
        and observation_provenance.get("coordinate_system") == "score_ticks"
        and str(score_result.status).endswith("COMPLETED"),
        statuses=score_statuses,
        run_status=str(score_result.status),
        provenance_coordinate_system=score_provenance.get("coordinate_system"),
        observation_coordinate_system=observation_provenance.get("coordinate_system"),
    )
    step(
        "score_ticks_spans_labelled_score_never_midi",
        len(score_spans) == 3
        and all(span is not None and span.clock_id == "score_ticks" and span.scope == "score_ticks"
                for span in score_spans)
        and score_spans[0].start.num == 0
        and score_spans[0].end.num == 1920
        and score_spans[0].end.den == score_ppq
        and score_spans[2].end.num == score_end,
        spans=[span.to_dict() if span else None for span in score_spans],
    )

    # Même route sans PPQ score déclaré : le span est None, jamais converti
    # silencieusement depuis le PPQ MIDI du document.
    bare_document = MusicalDocument(payload={
        "ticks_per_quarter": 480,
        "end_tick": score_end,
    })
    bare_result = run_port(
        bare_document,
        {"coordinate_system": "score_ticks", "constraints": [score_spec["constraints"][0]]},
        score_bundle, score_end, "unknown",
    )
    bare_span = bare_result.evaluations[0].span if bare_result.evaluations else "absent"
    bare_provenance = (
        (bare_result.evaluations[0].measures or {}).get("provenance") or {}
        if bare_result.evaluations else {}
    )
    step(
        "score_span_without_declared_score_ppq_is_none",
        bare_span is None
        and bare_provenance.get("coordinate_system") == "score_ticks"
        and statuses_by_id(bare_result).get("score-metric-supported") == "supported",
        span=bare_span,
        provenance_coordinate_system=bare_provenance.get("coordinate_system"),
        statuses=statuses_by_id(bare_result),
    )

    # --- 4. Kind non admis en score_ticks : rejet explicite, zéro appariement ---
    formula_spec = {
        "coordinate_system": "score_ticks",
        "constraints": [{
            "id": "score-formula-rejected",
            "kind": "formula",
            "span_ticks": [0, 1920],
            "expect": "require",
            "match": {"name": "predominant_dominant_tonic", "tonic_pc": 0},
        }],
    }
    formula_result = run_port(score_document, formula_spec, score_bundle, score_end, "unknown")
    step(
        "formula_on_score_route_blocked_without_witness",
        str(formula_result.status).endswith("BLOCKED")
        and not formula_result.evaluations
        and not formula_result.observations
        and any("intention invalide" in str(error) for error in formula_result.errors)
        and any("score_ticks" in str(error) for error in formula_result.errors),
        run_status=str(formula_result.status),
        errors=list(formula_result.errors),
        evaluation_count=len(formula_result.evaluations),
    )

    # --- 5. Limitations publiées : la route écrite n'est plus niée ---
    limitations_text = " ; ".join(HARMONIC_INTENT_LIMITATIONS)
    schema_coordinate = HARMONIC_INTENT_INPUT_SCHEMA.get("coordinate_system")
    schema_text = json.dumps(HARMONIC_INTENT_INPUT_SCHEMA, ensure_ascii=False)
    step(
        "published_limitations_and_schema_admit_written_route",
        "midi_ticks uniquement" not in limitations_text
        and "route midi_ticks uniquement" not in schema_text
        and schema_coordinate == ["midi_ticks", "score_ticks"]
        and "score_ticks" in limitations_text
        and "sans conversion" in limitations_text,
        limitations=HARMONIC_INTENT_LIMITATIONS,
        schema_coordinate_system=schema_coordinate,
        midi_only_in_limitations=("midi_ticks uniquement" in limitations_text),
    )

    emit({"global_status": "complete" if ok else "echec", "steps": [s["step"] for s in steps]})
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
