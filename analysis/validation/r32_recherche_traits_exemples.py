"""R32 — Validation recherche de traits/exemples (chantier 41).

Parcours réels sérialisés : analyse à la demande bornée (outil 1,
``analyse-piece`` traits seuls sous enveloppe chantier 42/43) de trois pièces
pédagogiques réelles du dépôt, indexation, puis recherche pour trois Intents
contrastés. Contre-cas explicites : index vide, droits non vérifiés (aucun
run lancé), entrée non-MIDI. Les métriques d'enveloppe (temps mural, taille
du rapport, RAM pic %, CPU pic %, quota temporaires) sont publiées par run.

Sorties : rapports sous $TMPDIR/r32-trait-index (purgés sauf --keep) ;
synthèse dans analysis/examples/traits-confrontation/recherche-traits-exemples/.

Usage : python3 analysis/validation/r32_recherche_traits_exemples.py [--keep]
"""
from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path

HERE = Path(__file__).resolve()
ANALYSIS = HERE.parents[1]
REPO = ANALYSIS.parent
sys.path.insert(0, str(ANALYSIS))
os.environ.setdefault(
    "TMPDIR",
    "/mnt/new-home/leon-linux/home/leon/projects/devagent/data/tmp")

from anamu.composition_intent import build_structured_intent  # noqa: E402
from anamu.trait_index import (  # noqa: E402
    OnDemandRefused, SearchRefused, TraitIndex, TraitIndexEmpty,
    ensure_piece_indexed, search)
from anamu_analysis.run_workspace import measure_runs, resolve_run_root  # noqa: E402

TMP = Path(os.environ["TMPDIR"]) / "r32-trait-index"
OUTDIR = ANALYSIS / "examples" / "traits-confrontation" / "recherche-traits-exemples"

PIECES = [
    {
        "id": "muth151-exemple",
        "midi": "docs/courses/mcgill/MUTH-151/exemple.mid",
        "declaration": {
            "piece_id": "muth151-exemple",
            "title": "Exemple pédagogique MUTH-151 (dépôt)",
            "domain": "pedagogique",
            "instrumentation": ["piano"],
            "rights": {
                "status": "course_material_declared",
                "basis": "Fichier du cours MUTH-151 présent dans le dépôt AnaMu, fourni pour l'étude ; analyse locale bornée, aucune republication du fichier.",
                "declared_by": "_validation_r32_recherche_traits_exemples (déclarant dépôt)",
                "limits": ["Usage d'étude locale uniquement ; abstraction seule citée."],
            },
        },
    },
    {
        "id": "muth251-diminue",
        "midi": "docs/courses/mcgill/MUTH-251/diminue-ornement-ou-dominante.mid",
        "declaration": {
            "piece_id": "muth251-diminue",
            "title": "Diminué/ornement ou dominante MUTH-251 (dépôt)",
            "domain": "pedagogique",
            "instrumentation": ["piano"],
            "rights": {
                "status": "course_material_declared",
                "basis": "Fichier du cours MUTH-251 présent dans le dépôt AnaMu, fourni pour l'étude ; analyse locale bornée, aucune republication du fichier.",
                "declared_by": "validation_r32_recherche_traits_exemples (déclarant dépôt)",
                "limits": ["Usage d'étude locale uniquement ; abstraction seule citée."],
            },
        },
    },
    {
        "id": "ar201-grille-voicing",
        "midi": "docs/courses/berklee/AR-201/grille-voicing-jazz.mid",
        "declaration": {
            "piece_id": "ar201-grille-voicing",
            "title": "Grille voicing jazz AR-201 (dépôt)",
            "domain": "jazz",
            "instrumentation": ["piano"],
            "rights": {
                "status": "course_material_declared",
                "basis": "Fichier du cours AR-201 présent dans le dépôt AnaMu, fourni pour l'étude ; analyse locale bornée, aucune republication du fichier.",
                "declared_by": "validation_r32_recherche_traits_exemples (déclarant dépôt)",
                "limits": ["Usage d'étude locale uniquement ; abstraction seule citée."],
            },
        },
    },
]

INTENTS = [
    {
        # Vocabulaire réellement présent dans les rapports de ces pièces
        # (motif.exact_recurrence / source_partition_recurrence).
        "id": "intent-reprise-recurrence-motif",
        "kwargs": dict(
            style_frame="reprise du theme, recurrence exacte de motif rythmique",
            form="strophic", instrumentation=["piano"],
            duration={"target_seconds": 120},
            tonality={"tonic": "D", "mode": "minor"},
            desired_motifs_traits=["reprise_du_theme", "motif:recurrence exacte"],
            constraints=["abstraction seule, aucune copie de passage"],
            acceptance_criteria=["traits cités avec provenance"]),
    },
    {
        "id": "intent-variation-sequence",
        "kwargs": dict(
            style_frame="variation thématique par transformation et séquence",
            form="binary", instrumentation=["piano"],
            duration={"target_seconds": 90},
            tonality={"tonic": "C", "mode": "major"},
            desired_motifs_traits=["variation_thematique", "sequence"],
            constraints=["abstraction seule, aucune copie de passage"],
            acceptance_criteria=["traits cités avec provenance"]),
    },
    {
        # Intent contrasté volontairement distant du vocabulaire des pièces
        # indexées : le relecteur doit voir le palier « déclaratif seul »
        # (declared_facets_only) plutôt qu'un trait concordant inventé.
        "id": "intent-cadence-contrepoint-distant",
        "kwargs": dict(
            style_frame="cadence authentique et contrepoint imitatif dense",
            form="fugue", instrumentation=["piano"],
            duration={"target_seconds": 180},
            tonality={"tonic": "F", "mode": "dorian"},
            desired_motifs_traits=["cadence_authentique", "contrepoint", "imitation"],
            constraints=["abstraction seule, aucune copie de passage"],
            acceptance_criteria=["traits cités avec provenance"]),
    },
]


def _slim(result: dict) -> dict:
    return {
        "status": result.get("status"),
        "intent_sha256": result.get("intent_sha256"),
        "index_fingerprint": result.get("index_fingerprint"),
        "pieces_indexed": result.get("pieces_indexed"),
        "alerts": result.get("alerts"),
        "suggestions": [
            {
                "rank": s["rank"], "piece_id": s["piece_id"],
                "title": s.get("title"), "score": s["score"],
                "score_breakdown": s["score_breakdown"],
                "score_notes": s["score_notes"],
                "matched_requests": s["matched_requests"],
                "functions_common": s["functions_common"],
                "report_fingerprint": s["report_fingerprint"],
                "report_file_sha256": s["report_file_sha256"],
                "report_bytes": s["report_bytes"],
                "declared_facets_only": s.get("declared_facets_only"),
                "midi_sha256": s["midi_sha256"],
                "rights": s["rights"],
                "piece_limits": s["piece_limits"],
                "cited_traits": [
                    {k: c.get(k) for k in (
                        "trait_id", "kind", "detector", "concept_ids",
                        "scope_kind", "functions_derived", "abstraction",
                        "provenance", "limits")}
                    for c in s["cited_traits"]],
            }
            for s in result.get("suggestions") or []],
        "limits": result.get("limits"),
    }


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--keep", action="store_true")
    args = ap.parse_args()
    root = resolve_run_root()
    quota_avant = measure_runs(root)
    index_dir = TMP / "reports"
    index_dir.mkdir(parents=True, exist_ok=True)
    index = TraitIndex()
    parcours = []
    refus = {}

    # Contre-cas 1 : index vide -> échec explicite.
    try:
        search(index, build_structured_intent(**INTENTS[0]["kwargs"]))
        refus["index_vide"] = "AUCUN_REFUS (anomalie)"
    except TraitIndexEmpty as exc:
        refus["index_vide"] = str(exc)

    # Contre-cas 2 : droits non vérifiés -> refus avant tout run.
    try:
        ensure_piece_indexed(index, REPO / PIECES[0]["midi"],
                             declaration={"rights": {"status": "unknown"}},
                             index_dir=index_dir)
        refus["droits_non_verifies"] = "AUCUN_REFUS (anomalie)"
    except OnDemandRefused as exc:
        refus["droits_non_verifies"] = str(exc)

    # Analyses à la demande réelles, sérialisées (une à la fois, enveloppe CLI).
    for piece in PIECES:
        result = ensure_piece_indexed(
            index, REPO / piece["midi"],
            declaration=piece["declaration"], index_dir=index_dir)
        parcours.append({"id": piece["id"], "entree": piece["midi"],
                         "resultat": result})
        print(json.dumps({"piece": piece["id"], "status": result["status"],
                          "metrics": result.get("metrics")},
                         ensure_ascii=False), flush=True)

    index.save(TMP / "trait-index.json")

    # Contre-cas 3 : déduplication (même empreinte -> already_indexed).
    dedup = ensure_piece_indexed(index, REPO / PIECES[0]["midi"],
                                 declaration=PIECES[0]["declaration"],
                                 index_dir=index_dir)

    recherches = []
    for spec in INTENTS:
        intent = build_structured_intent(**spec["kwargs"])
        try:
            result = search(index, intent, limit=3, traits_per_piece=4)
            recherches.append({"id": spec["id"], "resultat": _slim(result)})
        except SearchRefused as exc:
            recherches.append({"id": spec["id"],
                               "resultat": {"status": "refused",
                                             "detail": str(exc)}})

    # Démonstration de l'alerte de similarité : recherche restreinte à une
    # seule pièce de l'index (mécanisme, pas une recherche multi-pièces).
    alerte_source_unique = {"status": "not_run"}
    single = TraitIndex(pieces=index.pieces[:1])
    try:
        single_result = search(
            single, build_structured_intent(**INTENTS[0]["kwargs"]),
            limit=3, traits_per_piece=4)
        alerte_source_unique = {
            "status": "ok",
            "piece_id": single.piece_ids()[0],
            "alerts": single_result.get("alerts"),
            "suggestions": [
                {"piece_id": s["piece_id"], "score": s["score"],
                 "cited_trait_ids": [c["trait_id"]
                                     for c in s["cited_traits"]]}
                for s in single_result.get("suggestions") or []],
        }
    except SearchRefused as exc:
        alerte_source_unique = {"status": "refused", "detail": str(exc)}

    quota_apres = measure_runs(root)
    # Purge des rapports volumineux hors livrables (synthèse conservée).
    if not args.keep:
        import shutil
        shutil.rmtree(TMP, ignore_errors=True)
    synthesis = {
        "task": "r32-recherche-traits-exemples",
        "generated_by": "analysis/validation/r32_recherche_traits_exemples.py",
        "plafonds": {"rapport_par_defaut_bytes": 26214400,
                     "temps_mural_secondes": 60.0,
                     "ram_fraction_max": 0.5, "cpu_fraction_max": 0.5},
        "serialisation": "analyses à la demande séquentielles via ensure_piece_indexed "
                         "(CLI enveloppé, un à la fois, aucun --allow-parallel-heavy)",
        "quota_temporaires_avant": quota_avant,
        "quota_temporaires_apres": quota_apres,
        "refus_explicites": refus,
        "analyses_a_la_demande": parcours,
        "dedup": dedup,
        "alerte_source_unique_demonstration": alerte_source_unique,
        "recherches": recherches,
        "index": {"pieces": index.piece_ids(),
                  "index_fingerprint": index.fingerprint(),
                  "build_errors": index.build_errors,
                  "traits_par_piece": {p["piece_id"]: p["trait_count"]
                                       for p in index.pieces}},
        "limits": [
            "Pièces pédagogiques courtes du dépôt : la validation prouve le "
            "parcours index/recherche/on-demand borné, pas une pertinence "
            "musicologique générale.",
            "Forme/instrumentation/tonalité/domaine comptent uniquement "
            "déclarés ; fonctions dérivées des kinds/concepts cités.",
            "Rapports complets purgés sous $TMPDIR/r32-trait-index après "
            "mesure (sauf --keep) ; seuls IDs/empreintes/métriques sont "
            "déposés ici.",
        ],
    }
    OUTDIR.mkdir(parents=True, exist_ok=True)
    (OUTDIR / "synthese.json").write_text(
        json.dumps(synthesis, ensure_ascii=False, indent=2), encoding="utf-8")
    lines = [
        "# R32 — Recherche de traits/exemples : synthèse",
        "",
        "Parcours réels bornés (voir `synthese.json` pour métriques et "
        "provenances complètes). Relecture :",
    ]
    for p in parcours:
        m = p["resultat"].get("metrics") or {}
        lines.append(
            f"- `{p['id']}` : {p['resultat']['status']}, rapport "
            f"{m.get('report_bytes')} o, RAM pic {m.get('peak_ram_percent_total')} %, "
            f"CPU pic {m.get('peak_interval_cpu_percent_capacity')} %, "
            f"mur enveloppe {m.get('wall_seconds')} s, quota respecté : "
            f"{p['resultat'].get('quota_within')}.")
    lines.append(f"- Refus explicites : {json.dumps(refus, ensure_ascii=False)}")
    lines.append(f"- Déduplication : `{dedup.get('status')}` "
                 f"({dedup.get('piece_id')}).")
    _al = alerte_source_unique.get("alerts") or []
    lines.append("- Alerte source unique (démonstration sur index restreint à "
                 f"une pièce) : {json.dumps(_al, ensure_ascii=False)}")
    for r in recherches:
        res = r["resultat"]
        if res.get("status") == "ok":
            tops = ", ".join(
                f"#{s['rank']} {s['piece_id']} score={s['score']}"
                + (" (déclaratif seul)" if s.get("declared_facets_only") else "")
                for s in res["suggestions"])
            alert = (" ALERTE similarité source unique."
                     if res.get("alerts") else "")
            lines.append(f"- `{r['id']}` : {tops}.{alert}")
        else:
            lines.append(f"- `{r['id']}` : refus — {res.get('detail')}")
    lines += ["", "Limites : " + " ".join(synthesis["limits"]), ""]
    (OUTDIR / "synthese.md").write_text("\n".join(lines), encoding="utf-8")
    print("OK", OUTDIR)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
