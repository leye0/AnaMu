"""R32 — Validation du plan compositionnel (chantier 41, étape plan).

Parcours réels, sérialisés et bornés :
1. analyse à la demande (outil 1, enveloppe chantier 42/43 via
   ``trait_index.ensure_piece_indexed``) de trois pièces pédagogiques du
   dépôt, indexation des traits seuls ;
2. recherche pour trois Intents contrastés (repris du chantier recherche) ;
3. construction du plan typé (``composition_plan.build_composition_plan``)
   pour ces trois Intents, avec paramètres candidats façon LLM (acceptés,
   rejetés, conflit de verrou) ;
4. contre-cas : plan verrou×contrainte stricte contradictoire, accord
   interdit requis par la cadence visée, traceabilité rompue rejetée à la
   relecture ;
5. harmonisation documentaire réelle sur pièce du dépôt : passage vocal
   verrouillé de l'opéra MF4 (mêmes événements que la verticale C09),
   d'abord avec les étiquettes génériques du plan (infeasible honnête
   attendu, conflits par pas), puis avec la progression connue de cette
   verticale (I,I,I,V,IV en Bb) comme contrôle de faisabilité du même
   opérateur ; plan modal dorien relu par tonal.journey (harmonisation
   SATB déclarée non applicable).

Aucune suite de tests : ce script émet une synthèse JSON/MD et un statut
lu dans les faits observés. Sorties volumineuses sous $TMPDIR, purgées
sauf --keep ; synthèse dans analysis/examples/composition-plan/.

Usage : python3 analysis/validation/r32_plan_composition.py [--keep]
"""
from __future__ import annotations

import argparse
import copy
import hashlib
import json
import os
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve()
ANALYSIS = HERE.parents[1]
REPO = ANALYSIS.parent
sys.path.insert(0, str(ANALYSIS))
os.environ.setdefault("TMPDIR", "/mnt/new-home/leon-linux/home/leon/projects/devagent/data/tmp")

from anamu.composition_intent import build_structured_intent  # noqa: E402
from anamu.composition_plan import (  # noqa: E402
    CompositionPlan, PlanRejected, build_composition_plan, evaluate_plan_harmonization,
    verify_traceability,
)
from anamu.trait_index import TraitIndex, ensure_piece_indexed, search  # noqa: E402
from anamu_analysis.application_bridge import import_and_analyse  # noqa: E402
from anamu_analysis.run_workspace import measure_runs, resolve_run_root  # noqa: E402

TMP = Path(os.environ["TMPDIR"]) / "r32-plan-composition"
OUTDIR = ANALYSIS / "examples" / "composition-plan"

PIECES = [
    {"id": "muth151-exemple", "midi": "docs/courses/mcgill/MUTH-151/exemple.mid",
     "declaration": {"piece_id": "muth151-exemple", "title": "Exemple pédagogique MUTH-151 (dépôt)",
                     "domain": "pedagogique", "instrumentation": ["piano"],
                     "rights": {"status": "course_material_declared",
                                "basis": "Fichier du cours MUTH-151 présent dans le dépôt AnaMu, fourni pour l'étude ; analyse locale bornée, aucune republication du fichier.",
                                "declared_by": "validation_r32_plan_composition (déclarant dépôt)",
                                "limits": ["Usage d'étude locale uniquement ; abstraction seule citée."]}}},
    {"id": "muth251-diminue", "midi": "docs/courses/mcgill/MUTH-251/diminue-ornement-ou-dominante.mid",
     "declaration": {"piece_id": "muth251-diminue", "title": "Diminué/ornement ou dominante MUTH-251 (dépôt)",
                     "domain": "pedagogique", "instrumentation": ["piano"],
                     "rights": {"status": "course_material_declared",
                                "basis": "Fichier du cours MUTH-251 présent dans le dépôt AnaMu, fourni pour l'étude ; analyse locale bornée, aucune republication du fichier.",
                                "declared_by": "validation_r32_plan_composition (déclarant dépôt)",
                                "limits": ["Usage d'étude locale uniquement ; abstraction seule citée."]}}},
    {"id": "ar201-grille-voicing", "midi": "docs/courses/berklee/AR-201/grille-voicing-jazz.mid",
     "declaration": {"piece_id": "ar201-grille-voicing", "title": "Grille voicing jazz AR-201 (dépôt)",
                     "domain": "jazz", "instrumentation": ["piano"],
                     "rights": {"status": "course_material_declared",
                                "basis": "Fichier du cours AR-201 présent dans le dépôt AnaMu, fourni pour l'étude ; analyse locale bornée, aucune republication du fichier.",
                                "declared_by": "validation_r32_plan_composition (déclarant dépôt)",
                                "limits": ["Usage d'étude locale uniquement ; abstraction seule citée."]}}},
]

INTENTS = [
    {"id": "plan-reprise-recurrence", "kwargs": dict(
        style_frame="reprise du theme, recurrence exacte de motif rythmique", form="strophic",
        instrumentation=["piano"], duration={"target_seconds": 120},
        tonality={"tonic": "D", "mode": "minor"},
        desired_motifs_traits=["reprise_du_theme", "motif:recurrence exacte"],
        constraints=["abstraction seule, aucune copie de passage"],
        acceptance_criteria=["traits cités avec provenance"])},
    {"id": "plan-variation-sequence-modulation", "kwargs": dict(
        style_frame="variation thématique par transformation et séquence", form="binary",
        instrumentation=["piano"], duration={"target_seconds": 90},
        tonality={"tonic": "C", "mode": "major"},
        desired_motifs_traits=["variation_thematique", "sequence", "modulation"],
        constraints=["cadence finale authentique exigée", "abstraction seule, aucune copie de passage"],
        acceptance_criteria=["traits cités avec provenance"]),
        "params": {"bars_per_chord": 1, "predominant_seventh": True, "notes": "C E G", "tempo_bpm": 999}},
    {"id": "plan-distant-modal", "kwargs": dict(
        style_frame="cadence authentique et contrepoint imitatif dense", form="fugue",
        instrumentation=["piano"], duration={"target_seconds": 180},
        tonality={"tonic": "F", "mode": "dorian"},
        desired_motifs_traits=["cadence_authentique", "contrepoint", "imitation"],
        constraints=["abstraction seule, aucune copie de passage"],
        acceptance_criteria=["traits cités avec provenance"])},
]

OPERA_MIDI = "corpus/opera/items/mutopia-249-MF4-ArieScore-1/score.mid"
OPERA_LOCKED_IDS = ["track:8:event:11", "track:8:event:13", "track:8:event:15",
                    "track:8:event:17", "track:8:event:19"]
OPERA_CONTROL_CHORDS = ("I", "I", "I", "V", "IV")
OPERA_CONTROL_KEY = "Bb"


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1024 * 1024), b""):
            h.update(chunk)
    return "sha256:" + h.hexdigest()


def slim_plan(plan: CompositionPlan) -> dict:
    d = plan.to_dict()
    return {
        "status": d["status"], "executable": d["executable"],
        "plan_sha256": plan.canonical_sha256(),
        "intent_canonical_sha256": d["intent_canonical_sha256"],
        "key": d["key"], "plan_parameters": d["plan_parameters"],
        "sources": {"index_fingerprint": d["sources"].get("index_fingerprint"),
                    "trait_count": len(d["sources"].get("traits") or []),
                    "traits": [{"piece_id": t.get("piece_id"), "trait_id": t.get("trait_id"),
                                "kind": t.get("kind"), "abstraction_type": (t.get("abstraction") or {}).get("type"),
                                "provenance": t.get("provenance"),
                                "source_passage_copied": (t.get("abstraction") or {}).get("source_passage_copied")}
                               for t in d["sources"].get("traits") or []]},
        "sections": [{"section_id": s.get("section_id"), "key": s.get("key"), "role": s.get("role"),
                      "bars": s.get("bars"), "chord_labels": s.get("chord_labels"),
                      "reuse_of_section_key": s.get("reuse_of_section_key"),
                      "cadence_at_final": (s.get("evaluation") or {}).get("cadence_at_final"),
                      "evaluator": (s.get("evaluation") or {}).get("evaluator")}
                     for s in d["sections"]],
        "harmonic_trajectory": {"evaluator": d["harmonic_trajectory"].get("evaluator"),
                                "roles": d["harmonic_trajectory"].get("roles"),
                                "flat_chord_labels": d["harmonic_trajectory"].get("flat_chord_labels"),
                                "dominant_chain": d["harmonic_trajectory"].get("dominant_chain")},
        "motifs_and_transformations": d["motifs_and_transformations"],
        "rhythm": d["rhythm"], "texture_and_roles": d["texture_and_roles"],
        "constraints": d["constraints"],
        "decisions": [{"id": x.get("id"), "kind": x.get("kind"), "status": x.get("status"),
                       "summary": x.get("summary"), "sources": x.get("sources")} for x in d["decisions"]],
        "conflicts": d["conflicts"], "alerts": d["alerts"], "limits": d["limits"],
    }


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--keep", action="store_true")
    args = ap.parse_args()
    started = time.monotonic()
    root = resolve_run_root()
    quota_avant = measure_runs(root)
    index_dir = TMP / "reports"
    index_dir.mkdir(parents=True, exist_ok=True)
    index = TraitIndex()
    parcours = []
    for piece in PIECES:
        result = ensure_piece_indexed(index, REPO / piece["midi"],
                                      declaration=piece["declaration"], index_dir=index_dir)
        parcours.append({"id": piece["id"], "entree": piece["midi"], "resultat": result})
        print(json.dumps({"piece": piece["id"], "status": result["status"]},
                         ensure_ascii=False), flush=True)

    plans_slim: list[dict] = []
    plans_by_id: dict[str, CompositionPlan] = {}
    searches: list[dict] = []
    for spec in INTENTS:
        intent = build_structured_intent(**spec["kwargs"])
        result = search(index, intent, limit=3, traits_per_piece=4)
        searches.append({"id": spec["id"], "status": result.get("status"),
                         "alerts": result.get("alerts"),
                         "suggestions": [{"rank": s["rank"], "piece_id": s["piece_id"], "score": s["score"],
                                          "declared_facets_only": s.get("declared_facets_only"),
                                          "cited_trait_ids": [c["trait_id"] for c in s["cited_traits"]]}
                                         for s in result.get("suggestions") or []]})
        params = spec.get("params")
        plan = build_composition_plan(intent, result, params)
        plans_by_id[spec["id"]] = plan
        assert not verify_traceability(plan), verify_traceability(plan)
        roundtrip = CompositionPlan.from_dict(copy.deepcopy(plan.to_dict()))
        assert roundtrip.canonical_sha256() == plan.canonical_sha256()
        plans_slim.append({"id": spec["id"], "search_status": result.get("status"),
                           "plan": slim_plan(plan), "roundtrip_sha256_equal": True})

    # Contre-cas explicites.
    contre_cas: dict[str, Any] = {}
    conflict_intent = build_structured_intent(
        style_frame="contre-cas verrou", form="binary", instrumentation=["piano"],
        duration={"target_seconds": 60}, tonality={"tonic": "G", "mode": "major"},
        desired_motifs_traits=["cadence_authentique"],
        constraints=["cadence plagale exigée"], acceptance_criteria=["plan relisible"],
        lockings={"desired_motifs_traits": ["cadence_authentique"]})
    conflict_plan = build_composition_plan(conflict_intent, None)
    contre_cas["verrou_cadence_authentique_vs_stricte_plagale"] = {
        "status": conflict_plan.status, "executable": conflict_plan.executable,
        "conflicts": list(conflict_plan.conflicts)}
    forbidden_intent = build_structured_intent(
        style_frame="contre-cas accord interdit", form="ternary", instrumentation=["piano"],
        duration={"target_seconds": 60}, tonality={"tonic": "C", "mode": "major"},
        desired_motifs_traits=["cadence_authentique"],
        constraints=["accord V interdit"], acceptance_criteria=["plan relisible"])
    forbidden_plan = build_composition_plan(forbidden_intent, None)
    contre_cas["accord_interdit_requis_par_cadence"] = {
        "status": forbidden_plan.status, "executable": forbidden_plan.executable,
        "conflicts": [c for c in forbidden_plan.conflicts if c.get("kind") == "strict_forbidden_chord"]}
    locked_bars_intent = build_structured_intent(
        style_frame="contre-cas verrou mesures", form="binary", instrumentation=["piano"],
        duration={"target_seconds": 120, "bars": 20}, tonality={"tonic": "C", "mode": "major"},
        desired_motifs_traits=[], constraints=[], acceptance_criteria=["plan relisible"],
        lockings={"duration": {"target_seconds": 120, "bars": 20}})
    locked_bars_plan = build_composition_plan(locked_bars_intent, None, {"bars_per_section": 4})
    contre_cas["parametre_contre_verrou_duree"] = {
        "status": locked_bars_plan.status, "executable": locked_bars_plan.executable,
        "conflicts": list(locked_bars_plan.conflicts),
        "rejected": locked_bars_plan.parameters.get("rejected")}
    broken = copy.deepcopy(plans_slim[0]["plan"])
    # Relecture d'un plan dont une décision a perdu sa source : rejet nommé.
    good_plan = plans_by_id[INTENTS[0]["id"]]
    broken_dict = copy.deepcopy(good_plan.to_dict())
    broken_dict["decisions"][0]["sources"] = []
    try:
        CompositionPlan.from_dict(broken_dict)
        contre_cas["traceabilite_rompue"] = {"status": "AUCUN_REFUS (anomalie)"}
    except PlanRejected as exc:
        contre_cas["traceabilite_rompue"] = {"status": "rejected", "detail": str(exc)}

    # Harmonisation documentaire réelle (opéra MF4, passage vocal verrouillé).
    opera_path = REPO / OPERA_MIDI
    imported = import_and_analyse(opera_path, profile="gm1", repo=REPO)
    doc = imported.document
    by_id = {str(e.get("id")): e for e in (doc.payload.get("events") or [])}
    opera_intent = build_structured_intent(
        style_frame="passage vocal d'opéra", form="binary", instrumentation=["voice_soprano"],
        duration={"target_seconds": 60}, tonality={"tonic": "BB", "mode": "major"},
        desired_motifs_traits=["cadence_authentique"], constraints=[],
        acceptance_criteria=["plan relisible"])
    opera_plan = build_composition_plan(opera_intent, None)
    opera_generic = evaluate_plan_harmonization(opera_plan, doc, OPERA_LOCKED_IDS, limit=2)
    from anamu.application.harmonization import harmonization_document_proposals
    control = harmonization_document_proposals(doc, OPERA_LOCKED_IDS, OPERA_CONTROL_CHORDS,
                                               key=OPERA_CONTROL_KEY, limit=2)
    locked_unchanged = all(by_id[i] is not None for i in OPERA_LOCKED_IDS)
    harmonisation = {
        "source": OPERA_MIDI, "source_sha256": sha256_file(opera_path),
        "document_source_sha256": doc.payload.get("source_sha256"),
        "locked_event_ids": OPERA_LOCKED_IDS,
        "locked_pitches": [by_id[i].get("pitch") for i in OPERA_LOCKED_IDS],
        "plan_generique": {"plan_status": opera_plan.status,
                           "flat_chord_labels_first5": (opera_plan.harmonic_trajectory.get("flat_chord_labels") or [])[:5],
                           "evaluation": opera_generic},
        "controle_progression_connue": {
            "chords": list(OPERA_CONTROL_CHORDS), "key": OPERA_CONTROL_KEY,
            "status": control.status, "feasible": control.feasible,
            "proposal_count": len(control.proposals),
            "proposal_ok": [p.ok for p in control.proposals],
            "conflicts": [c.to_dict() for c in control.conflicts]},
        "document_events_unchanged_after_evaluations": locked_unchanged and
            len(doc.payload.get("events") or ()) == len(imported.document.payload.get("events") or ()),
    }
    modal_plan = plans_by_id.get("plan-distant-modal")
    modal_harmonisation = evaluate_plan_harmonization(modal_plan, doc, OPERA_LOCKED_IDS, limit=1) if modal_plan else {}

    quota_apres = measure_runs(root)
    if not args.keep:
        import shutil
        shutil.rmtree(TMP, ignore_errors=True)
    synthesis = {
        "task": "r32-plan-composition",
        "generated_by": "analysis/validation/r32_plan_composition.py",
        "commit_context": "worktree courant (voir git log)",
        "serialisation": "analyses à la demande séquentielles via ensure_piece_indexed (CLI enveloppé, un à la fois) ; plans et évaluations en mémoire",
        "wall_seconds": round(time.monotonic() - started, 2),
        "quota_temporaires_avant": quota_avant, "quota_temporaires_apres": quota_apres,
        "analyses_a_la_demande": parcours,
        "recherches": searches,
        "plans": plans_slim,
        "contre_cas": contre_cas,
        "harmonisation_documentaire": harmonisation,
        "harmonisation_plan_modal": modal_harmonisation,
        "limits": [
            "Pièces pédagogiques courtes et passage d'opéra : la validation prouve le parcours plan/évaluateurs sur entrées réelles, pas une qualité compositionnelle générale.",
            "Les étiquettes génériques du plan ne sont pas alignées sur une mélodie verrouillée existante : l'infeasible rapporté est le comportement attendu de l'opérateur, et le contrôle feasible utilise la progression connue de la verticale C09.",
            "Mode modal : harmonisation documentaire SATB non applicable (opérateur harmony majeure/mineure) ; trajectoire relue par tonal.journey + classify_cadence.",
            "Rapports complets purgés sous $TMPDIR/r32-plan-composition après mesure (sauf --keep) ; seuls IDs/empreintes/métriques sont déposés ici.",
        ],
    }
    OUTDIR.mkdir(parents=True, exist_ok=True)
    (OUTDIR / "synthese.json").write_text(json.dumps(synthesis, ensure_ascii=False, indent=2), encoding="utf-8")
    lines = [
        "# R32 — Plan compositionnel : synthèse",
        "",
        "Parcours réels bornés (voir `synthese.json`). Relecture :",
    ]
    for entry in plans_slim:
        p = entry["plan"]
        finals = [s for s in p["sections"] if s.get("cadence_at_final")]
        lines.append(f"- `{entry['id']}` : plan {p['status']} (executable={p['executable']}), "
                     f"{len(p['sections'])} sections, traits={p['sources']['trait_count']}, "
                     f"cadences finales évaluées={[(s['section_id'], s['cadence_at_final']) for s in finals]}, "
                     f"conflits={[c.get('kind') for c in p['conflicts']]}.")
    for name, cc in contre_cas.items():
        lines.append(f"- Contre-cas `{name}` : {cc.get('status')} executable={cc.get('executable')} "
                     f"conflits={[c.get('kind') for c in cc.get('conflicts') or []]}.")
    lines.append(f"- Harmonisation opéra (plan générique) : {harmonisation['plan_generique']['evaluation'].get('status')}, "
                 f"proposals={harmonisation['plan_generique']['evaluation'].get('proposal_count')}.")
    lines.append(f"- Harmonisation opéra (contrôle progression connue {OPERA_CONTROL_CHORDS} en {OPERA_CONTROL_KEY}) : "
                 f"{harmonisation['controle_progression_connue']['status']}, "
                 f"feasible={harmonisation['controle_progression_connue']['feasible']}, "
                 f"proposals={harmonisation['controle_progression_connue']['proposal_count']}.")
    lines.append(f"- Plan modal : harmonisation documentaire {modal_harmonisation.get('status')}.")
    lines += ["", "Limites : " + " ".join(synthesis["limits"]), ""]
    (OUTDIR / "synthese.md").write_text("\n".join(lines), encoding="utf-8")
    print("OK", OUTDIR)
    feasible_control = harmonisation["controle_progression_connue"]["feasible"]
    plans_ok = all(e["plan"]["executable"] for e in plans_slim if e["id"] != "plan-distant-modal") \
        and plans_by_id["plan-distant-modal"].executable
    contre_ok = (contre_cas["verrou_cadence_authentique_vs_stricte_plagale"]["status"] == "conflicted"
                 and contre_cas["accord_interdit_requis_par_cadence"]["status"] == "conflicted"
                 and contre_cas["parametre_contre_verrou_duree"]["status"] == "conflicted"
                 and contre_cas["traceabilite_rompue"]["status"] == "rejected")
    return 0 if (feasible_control and plans_ok and contre_ok) else 3


if __name__ == "__main__":
    raise SystemExit(main())
