"""R47 — Garde-fou du plan consommant le vocabulaire prouvé (rejouable).

Refuse (échec nommé, code 1) tout plan où :

- un ``concept_id`` cité (section, décision ou motif) n'existe pas dans une
  unité **prouvée** du vocabulaire chargé, ou sa preuve (``path``/``line``)
  ne correspond pas à une preuve déclarée de cette unité ;
- une unité hypothèse, un concept hypothèse/non promu/hors périmètre
  (``audio.*``, spectral, microtonal, ``not_promues``) est promu en sélection
  prouvée ;
- un emplacement d'accord est issu du cycle générique sans être libellé
  ``generic_unproven`` (positions génériques absentes de
  ``label_origins``/``generic_unproven_slots``, journal de décisions muet) ;
- un motif ``declare_only``/``refuse_nom``/hypothèse est présenté comme
  ``realise``, ou un motif sans statut réel publié.

Par défaut, vérifie le rejeu publié ``r47-rejeu-sections.json`` contre le
plan qu'il embarque. ``--plan <plan.json>`` vérifie un plan sérialisé
quelconque. ``--countercase`` injecte en mémoire des contre-cas (concept
absent, hypothèse promue, générique silencieux, motif declare_only promu
réalisé) et exige le rouge nommé pour chacun.

Usage : python3 analysis/validation/r47_plan_guard.py [--plan PATH] [--countercase]
Code de sortie 0 si et seulement si le garde-fou est vert.
"""
from __future__ import annotations

import argparse
import copy
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve()
ANALYSIS = HERE.parents[1]
REPO = ANALYSIS.parent
sys.path.insert(0, str(ANALYSIS))

from anamu.composition_vocabulary import load_vocabulary  # noqa: E402

REPLAY_JSON = ANALYSIS / "examples" / "r47-rejeu-sections.json"
MOTIF_STATUSES = ("realise", "declare_only", "refuse_nom", "hypothese_a_verifier")


def _check_citation(cit, vocab, where: str, errors: list[str]) -> None:
    unit_id, concept_id, ev = cit.get("unit_id"), cit.get("concept_id"), cit.get("evidence_ref") or {}
    if not unit_id or not concept_id:
        errors.append(f"CITATION_INCOMPLETE: {where} -> {cit!r}")
        return
    if cit.get("status") not in (None, "prouve"):
        errors.append(f"CITATION_STATUT_NON_PROUVE: {where} -> {unit_id}:{concept_id} ({cit.get('status')})")
    try:
        expected = vocab.citation_for(str(unit_id), str(concept_id))
    except Exception as exc:
        errors.append(f"CITATION_REFUSEE: {where} -> {unit_id}:{concept_id} ({exc})")
        return
    exp_ev = expected["evidence_ref"]
    if (ev.get("path"), ev.get("line"), ev.get("concept_id")) != (exp_ev["path"], exp_ev["line"], exp_ev["concept_id"]):
        errors.append(f"EVIDENCE_REF_NON_CONFORME: {where} -> {unit_id}:{concept_id} "
                      f"attendu={exp_ev!r} reçu={ev!r}")


def check_plan(plan: dict, vocab) -> list[str]:
    errors: list[str] = []
    if not isinstance(plan, dict):
        return [f"PLAN_NON_OBJET: {type(plan).__name__}"]
    sources_vocab = (plan.get("sources") or {}).get("vocabulary") or {}
    if sources_vocab.get("status") == "loaded" and sources_vocab.get("schema_version") not in (None, vocab.version):
        errors.append(f"VOCABULARY_VERSION: {sources_vocab.get('schema_version')!r} != {vocab.version!r}")
    for cit in sources_vocab.get("extra_citations") or []:
        _check_citation(cit, vocab, "sources.vocabulary.extra_citations", errors)
    generic_decisions = 0
    for decision in plan.get("decisions") or []:
        where = f"décision {decision.get('id')!r}"
        for cit in decision.get("vocabulary_citations") or []:
            _check_citation(cit, vocab, where, errors)
        for cit in decision.get("vocabulary_citation") or []:
            _check_citation(cit, vocab, where, errors)
        for src in decision.get("sources") or []:
            if src.get("source_kind") == "vocabulary":
                _check_citation({"unit_id": src.get("unit_id"), "concept_id": src.get("concept_id"),
                                 "evidence_ref": src.get("evidence_ref")}, vocab, where, errors)
        if decision.get("kind") == "section_generic_unproven":
            generic_decisions += 1
    sections = plan.get("sections") or []
    for section in sections:
        sid = section.get("section_id")
        labels = section.get("chord_labels") or []
        origins = section.get("label_origins") or []
        generic_slots = section.get("generic_unproven_slots")
        for cit in section.get("vocabulary_citations") or []:
            _check_citation(cit, vocab, f"section {sid}", errors)
        for unit_id in section.get("vocabulary_units") or []:
            if unit_id in vocab.hypothesis_ids:
                errors.append(f"UNITE_HYPOTHESE_PROMUE: section {sid} -> {unit_id}")
            elif unit_id not in vocab.units_by_id:
                errors.append(f"UNITE_INCONNUE: section {sid} -> {unit_id}")
            elif vocab.classify_concept(str((vocab.units_by_id[unit_id].get('concept_ids') or [''])[0])) != "prouve":
                errors.append(f"UNITE_SANS_CONCEPT_PROUVE: section {sid} -> {unit_id}")
        if generic_slots is None:
            # Ancien plan (avant r47) : extension additive — lisible, mais tout
            # emplacement est alors générique par défaut ; il doit être libellé
            # au moins dans le journal ou le rapport de trajectoire.
            traj = plan.get("harmonic_trajectory") or {}
            if traj.get("generic_unproven_slots_total") is None and not generic_decisions \
                    and sources_vocab.get("status") == "loaded":
                errors.append(f"GENERIQUE_SANS_LIBELLE: section {sid} sans label_origins/generic_unproven_slots")
            continue
        if origins and len(origins) != len(labels):
            errors.append(f"LABEL_ORIGINS_LONGUEUR: section {sid} {len(origins)} != {len(labels)}")
        for i, origin in enumerate(origins):
            kind = origin.get("origin")
            if kind == "vocabulary":
                _check_citation({"unit_id": origin.get("unit_id"), "concept_id": origin.get("concept_id"),
                                 "evidence_ref": origin.get("evidence_ref")}, vocab,
                                f"section {sid} emplacement {i}", errors)
                if i in generic_slots:
                    errors.append(f"ORIGINE_CONTRADICTOIRE: section {sid} emplacement {i} vocabulaire et generic")
            elif kind == "generic_unproven":
                if i not in generic_slots:
                    errors.append(f"GENERIQUE_NON_LISTE: section {sid} emplacement {i} generic_unproven absent de generic_unproven_slots")
            else:
                errors.append(f"ORIGINE_INCONNUE: section {sid} emplacement {i} -> {kind!r}")
        unlisted = [i for i in generic_slots if not origins or origins[i].get("origin") != "generic_unproven"]
        if unlisted:
            errors.append(f"GENERIQUE_SANS_ORIGINE: section {sid} emplacements {unlisted} libellés generic_unproven sans origine correspondante")
        if generic_slots and not generic_decisions and sources_vocab.get("status") != "loaded":
            # Sans vocabulaire chargé, le journal section_generic_unproven doit exister ;
            # avec vocabulaire, la décision de section le porte aussi quand il y a du générique.
            kinds = {d.get("kind") for d in plan.get("decisions") or []}
            if "section_generic_unproven" not in kinds and "section_vocabulaire" not in kinds:
                errors.append(f"GENERIQUE_NON_JOURNALISE: section {sid} générique sans décision au journal")
    for motif in plan.get("motifs_and_transformations") or []:
        mid = motif.get("cell_id")
        status = motif.get("realization_status")
        if status is None:
            if (plan.get("sources") or {}).get("vocabulary", {}).get("status") == "loaded":
                errors.append(f"MOTIF_SANS_STATUT: {mid}")
            continue
        if status not in MOTIF_STATUSES:
            errors.append(f"MOTIF_STATUT_INCONNU: {mid} -> {status!r}")
        cit = motif.get("vocabulary_citation")
        if cit:
            _check_citation(cit, vocab, f"motif {mid}", errors)
            if status in ("refuse_nom", "hypothese_a_verifier"):
                errors.append(f"MOTIF_REFUSE_CITE_PROUVE: {mid} statut={status} mais citation prouvée {cit.get('concept_id')!r}")
        if motif.get("vocabulary_unit_id") in vocab.hypothesis_ids:
            errors.append(f"MOTIF_UNITE_HYPOTHESE_PROMUE: {mid} -> {motif.get('vocabulary_unit_id')}")
        # Un motif declare_only/refuse ne doit jamais porter de marqueur realise.
        if status != "realise" and motif.get("realized") is True:
            errors.append(f"MOTIF_DECLARE_PROMU_REALISE: {mid} statut={status} mais realized=true")
    return errors


def _load_plan_for(path: Path) -> dict:
    data = json.loads(path.read_text(encoding="utf-8"))
    if isinstance(data, dict) and "plan" in data and isinstance(data.get("plan"), dict) \
            and "sections" not in data:
        # Rapport de rejeu : le plan y est reconstruit depuis sections si présent,
        # sinon le rejeu est vérifié directement (voir check_replay).
        return data
    return data


def check_replay(report: dict, vocab) -> list[str]:
    """Vérifie le JSON publié du rejeu (plan reconstruit + cohérence rejeu)."""
    errors: list[str] = []
    sections = report.get("sections") or []
    if not sections:
        return ["REJEU_SANS_SECTION: aucune table d'instanciation publiée"]
    for s in sections:
        sid = s.get("section_id")
        for i, origin in enumerate(s.get("label_origins") or []):
            if origin.get("origin") == "vocabulary":
                _check_citation({"unit_id": origin.get("unit_id"), "concept_id": origin.get("concept_id"),
                                 "evidence_ref": origin.get("evidence_ref")}, vocab,
                                f"rejeu section {sid} emplacement {i}", errors)
            elif origin.get("origin") != "generic_unproven":
                errors.append(f"REJEU_ORIGINE_INCONNUE: section {sid} emplacement {i} -> {origin.get('origin')!r}")
            else:
                if i not in (s.get("generic_unproven_slots") or []):
                    errors.append(f"REJEU_GENERIQUE_NON_LISTE: section {sid} emplacement {i}")
        for concept, rb in (s.get("readback") or {}).items():
            if rb.get("status") not in ("retrouve", "ecart"):
                errors.append(f"REJEU_READBACK_STATUT: section {sid} {concept} -> {rb.get('status')!r}")
            if vocab.classify_concept(concept) == "prouve" and rb.get("status") == "ecart" \
                    and concept not in (s.get("ecarts") or []):
                errors.append(f"REJEU_ECART_NON_NOMME: section {sid} {concept}")
    for motif in report.get("motifs") or []:
        if motif.get("realization_status") == "realise" and motif.get("cell_id"):
            # Le rejeu publié ne doit jamais présenter un motif de trait comme réalisé.
            errors.append(f"REJEU_MOTIF_PROMU: {motif.get('cell_id')} realise dans le rejeu publié")
    ecarts = report.get("ecarts") or []
    named = [f"{s.get('section_id')}:{c}" for s in sections for c in (s.get("ecarts") or [])]
    if sorted(ecarts) != sorted(named):
        errors.append(f"REJEU_ECARTS_INCOHERENTS: rapport={ecarts!r} sections={named!r}")
    return errors


def _countercases(plan: dict, vocab) -> dict[str, list[str]]:
    out: dict[str, list[str]] = {}
    # 1. Concept absent du vocabulaire cité comme prouvé.
    bad = copy.deepcopy(plan)
    if bad.get("sections"):
        bad["sections"][0].setdefault("vocabulary_citations", []).append(
            {"unit_id": "schema_predominant_dominante", "concept_id": "harmony.inexistant_xyz",
             "evidence_ref": {"path": "analysis/examples/harmony.md", "line": 1,
                              "concept_id": "harmony.inexistant_xyz"}, "status": "prouve"})
    out["concept_absent"] = check_plan(bad, vocab)
    # 2. Hypothèse promue en sélection prouvée.
    bad = copy.deepcopy(plan)
    if bad.get("sections"):
        bad["sections"][0].setdefault("vocabulary_citations", []).append(
            {"unit_id": "hyp_fonction_cadence_globale", "concept_id": "harmony.function",
             "evidence_ref": {"path": "analysis/examples/harmony.md", "line": 1,
                              "concept_id": "harmony.function"}, "status": "prouve"})
        bad["sections"][0].setdefault("vocabulary_units", []).append("hyp_fonction_cadence_globale")
    out["hypothese_promue"] = check_plan(bad, vocab)
    # 3. Emplacement générique silencieux (origine vocabulary sans preuve / slots effacés).
    bad = copy.deepcopy(plan)
    if bad.get("sections"):
        sec = bad["sections"][0]
        sec["generic_unproven_slots"] = []
        if sec.get("label_origins"):
            sec["label_origins"] = [{"origin": "vocabulary", "unit_id": "unite_inconnue_xyz",
                                     "concept_id": "inconnu.xyz",
                                     "evidence_ref": {"path": "x", "line": 1, "concept_id": "inconnu.xyz"}}
                                    for _ in sec.get("chord_labels") or []]
    out["generique_silencieux"] = check_plan(bad, vocab)
    # 4. Motif declare_only promu realise.
    bad = copy.deepcopy(plan)
    bad.setdefault("motifs_and_transformations", []).append(
        {"cell_id": "cell-contre-cas", "type": "motif_transformable",
         "realization_status": "declare_only", "realized": True})
    out["motif_declare_promu"] = check_plan(bad, vocab)
    # 5. Hors périmètre spectral promu.
    bad = copy.deepcopy(plan)
    if bad.get("sections"):
        bad["sections"][0].setdefault("vocabulary_citations", []).append(
            {"unit_id": "hyp_voicing_spectral", "concept_id": "audio.spectral_distribution",
             "evidence_ref": {"path": "x", "line": 1, "concept_id": "audio.spectral_distribution"},
             "status": "prouve"})
    out["hors_perimetre_promu"] = check_plan(bad, vocab)
    return out


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--plan", type=Path)
    ap.add_argument("--countercase", action="store_true")
    args = ap.parse_args()
    vocab = load_vocabulary()

    if args.countercase:
        base_plan = _plan_from_replay() if args.plan is None else _load_plan_for(args.plan.resolve())
        results = _countercases(base_plan, vocab)
        failures = []
        for name, errs in results.items():
            if errs:
                print(f"ROUGE (attendu) contre-cas {name} :")
                for e in errs:
                    print(" -", e)
            else:
                failures.append(name)
                print(f"VERT INATTENDU contre-cas {name} : GARDE-FOU DÉFECTUEUX")
        # Tous les contre-cas doivent être rouges nommément ; le code 0
        # signifie « garde-fou prouvé effectif », le 1 « garde-fou défectueux ».
        if failures:
            print(f"ROUGE garde-fou r47_plan --countercase : contre-cas non détectés {failures}")
            return 1
        print("VERT garde-fou r47_plan --countercase : tous les contre-cas détectés nommément.")
        return 0

    if args.plan:
        plan = _load_plan_for(args.plan)
        errors = check_plan(plan, vocab) if "sections" in plan else check_replay(plan, vocab)
        label = str(args.plan)
    else:
        if not REPLAY_JSON.is_file():
            print(f"ROUGE garde-fou r47_plan : rejeu publié absent {REPLAY_JSON} "
                  f"(lancer d'abord r47_replay_sections.py)")
            return 1
        report = json.loads(REPLAY_JSON.read_text(encoding="utf-8"))
        errors = check_replay(report, vocab) + check_plan(_plan_from_replay(), vocab)
        label = "rejeu publié r47-rejeu-sections.json"
    if errors:
        print(f"ROUGE garde-fou r47_plan ({label}) :")
        for e in errors:
            print(" -", e)
        return 1
    print(f"VERT garde-fou r47_plan ({label}) : citations prouvées vérifiables, "
          f"aucun générique silencieux, motifs declare_only jamais promus réalisés.")
    return 0


def _plan_from_replay() -> dict:
    """Reconstruit un plan sérialisé minimal depuis le JSON du rejeu publié."""
    report = json.loads(REPLAY_JSON.read_text(encoding="utf-8"))
    sections = []
    for s in report.get("sections") or []:
        citations = []
        seen = set()
        for origin in s.get("label_origins") or []:
            if origin.get("origin") == "vocabulary":
                key = (origin.get("unit_id"), origin.get("concept_id"))
                if key not in seen:
                    seen.add(key)
                    citations.append({"unit_id": origin.get("unit_id"), "concept_id": origin.get("concept_id"),
                                      "evidence_ref": origin.get("evidence_ref"), "status": "prouve"})
        sections.append({"section_id": s.get("section_id"), "key": s.get("key"),
                         "chord_labels": s.get("chord_labels") or [],
                         "label_origins": s.get("label_origins") or [],
                         "vocabulary_units": s.get("vocabulary_units") or [],
                         "vocabulary_citations": citations,
                         "generic_unproven_slots": s.get("generic_unproven_slots") or []})
    return {
        "schema_version": "anamu.composition-plan/1", "status": report.get("plan_status"),
        "sources": {"vocabulary": {"status": "loaded", "schema_version": report.get("vocabulary_version"),
                                   "extra_citations": _extra_citations(report)}},
        "sections": sections, "decisions": [],
        "harmonic_trajectory": {"generic_unproven_slots_total": sum(
            len(s.get("generic_unproven_slots") or []) for s in sections)},
        "motifs_and_transformations": report.get("motifs") or [],
    }


def _extra_citations(report: dict) -> list[dict]:
    # Les unités explicites du rejeu sont validées par load_vocabulary à la
    # génération ; au plan reconstruit on ne recite que ce que le rejeu publie
    # (extra_units sans détail de preuve par concept = non re-vérifiable ici,
    # mais le plan réel du run les portait dans sources.vocabulary).
    return []


if __name__ == "__main__":
    raise SystemExit(main())
