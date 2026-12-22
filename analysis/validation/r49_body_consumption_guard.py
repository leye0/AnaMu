"""R49 — Garde-fou du corps entier gouverné par le vocabulaire étendu.

Sur le patron r48 (``r48_consumption_guard.check_plan_r48`` délégué sans
le modifier dans son périmètre) : ce garde ajoute le contrôle strict,
par emplacement, du corps des sections — là où l'alternance mécanique
ne peut plus être repeinte en prouvée.

Refuse (échec nommé, code 1) :

- défaut non branché sur le registre étendu : plan construit par
  ``build_composition_plan`` sans ``vocabulary=`` dont
  ``sources.vocabulary.status != "loaded"``, version différente du
  registre chargé (``/2`` étendu), ou repli présent
  (``CORPS_DEFAUT_NON_CHARGE``) ;
- ``corps_par_position`` absent/incomplet, positions non séquentielles,
  étiquette différente de ``chord_labels``, statut d'étiquette
  incohérent avec ``label_origins``, compteur corps incohérent, bloc
  absent du run-report hv (``CORPS_*``) ;
- emplacement ``origin=vocabulary`` sans congruence rôle/combinatoire
  vérifiable sur les étiquettes : ``predominant_path`` seulement sur
  l'étiquette prédominante immédiatement suivie d'une dominante
  gouvernée (schéma ou queue), ``dominant_continuation`` seulement sur
  la dominante précédée d'un prédominant gouverné, unité de cadence
  seulement dans la queue d'articulation (frontière
  ``_vocabulary_head_tail_len``) avec ``combinatoire_gouvernante``
  nommée concordante (``CORPS_ROLE_INCONGRUENT`` /
  ``CORPS_COMBINATOIRE_SANS_PREUVE``) — l'alternance mécanique
  (ancre tonique, parité) labellée prouvée est rouge ;
- zone générique sans motif publié (corps ou journal de décisions),
  slots génériques incohérents entre origines/corps/décisions
  (``CORPS_MOTIF_MANQUANT`` / ``CORPS_SLOTS_INCOHERENTS``) ;
- citation par position invérifiable au registre étendu, ou unité
  étendue r49 absente des dimensions corps (sonorité verticale,
  groupement métrique, période harmonique)
  (``CORPS_CITATION_INVERIFIABLE`` / ``CORPS_UNITE_ETENDUE_ABSENTE``) ;
- corps sans cycle gouverné intérieur (régression à la seule adjacence
  pré-terminale r48 : au moins une paire prédominant→dominante gouvernée
  hors du dernier emplacement de tête) (``CORPS_SANS_CYCLE_INTERIEUR``).

``--countercase`` injecte quatre contre-cas et exige le rouge nommé :
alternance mécanique labellée prouvée (``CORPS_ROLE_INCONGRUENT``),
défaut repassé non chargé (``CORPS_DEFAUT_NON_CHARGE``), motif de zone
générique effacé (``CORPS_MOTIF_MANQUANT``), citation étendue falsifiée
(``CORPS_CITATION_INVERIFIABLE``). Code 0 ⇔ garde-fou effectif.

``--campaign`` rejoue les trois demandes du benchmark figé r49
(``r49_benchmark_before`` : 32/36/96 créneaux, génération+critique+MIDI
bornés) après promotion du corps entier et publie la comparaison
avant/après (benchmark figé ``r49-benchmark-avant-promotion.json``) dans
``analysis/examples/r49-planificateur-corps-entier.{md,json}`` : part
``generic_unproven`` par section et totale, temps par étape confrontés
aux budgets publiés r44/r46, dépassements nommés avec mesure. La baisse
des génériques n'y est comptée que par les emplacements gouvernés
vérifiés ci-dessus (même contrôle strict appliqué à chaque demande).

Usage :
  timeout 300 python3 analysis/validation/r49_body_consumption_guard.py
  timeout 300 python3 analysis/validation/r49_body_consumption_guard.py --countercase
  timeout 300 python3 analysis/validation/r49_body_consumption_guard.py --campaign
Aucun réseau, aucun LLM (Intent structuré) ; sorties temporaires sous
``$TMPDIR/r49-corps-entier`` purgées sauf ``--keep`` (campagne).
"""
from __future__ import annotations

import argparse
import copy
import importlib.util
import json
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve()
ANALYSIS = HERE.parents[1]
REPO = ANALYSIS.parent
sys.path.insert(0, str(ANALYSIS))
sys.path.insert(0, str(HERE.parent))

from anamu.composition_vocabulary import load_vocabulary  # noqa: E402
import r48_consumption_guard  # noqa: E402

SCHEMA_UNIT = "schema_predominant_dominante"
CADENCE_UNIT = "cadence_schema_arrivee"
# r50 (extension additive stricte) : retour harmonique gouverné — admis
# seulement sur la tonique suivant immédiatement une dominante gouvernée.
RETURN_UNIT = "r49_continuation_retour_contextuels"
RETURN_CONCEPT = "form.harmonic_return_context"
RETURN_COMBINATOIRE = "retour_dominante_tonique"
PRED_CONCEPT = "harmony.predominant_path"
DOM_CONCEPT = "harmony.dominant_continuation"
# r52 rotations depuis unités prouvées (même extension stricte que r48) :
# admises sur la tête seulement si la section publie harmony_rotation
# prouvée congruente ; l'exigence « cycle intérieur prédominant→dominant »
# (CORPS_SANS_CYCLE_INTERIEUR) est satisfaite par une rotation prouvée
# publiée — jamais par un renommage silencieux.
ROTATION_UNIT = "accord_fonction_en_contexte"
ROTATION_CONCEPT = "harmony.functional_unit_candidate"
ROTATION_NAMES = (
    "prolongation_tonique", "descente_tierces", "retour_sous_mediante",
    "ouverture_sous_mediante", "predominant_dominant_preterminal",
)
EXTENDED_BODY_UNITS = {
    "r49_collections_hauteurs_regions",
    "r49_metrique_hierarchie_groupement",
    "r49_rythme_periodes_subdivisions",
}

BOUNDED_INTENT = dict(
    style_frame="binary, cadence finale authentique", form="binary",
    instrumentation=["piano"], duration={"target_seconds": 60},
    tonality={"tonic": "C", "mode": "major"},
    desired_motifs_traits=["cadence_authentique"], constraints=[],
    acceptance_criteria=["cadence finale authentique relue sans écart"])
BOUNDED_PLAN_PARAMETERS = {"bars_per_section": 6, "bars_per_chord": 1}


def build_default_plan(**kwargs) -> dict:
    """Plan par le chemin produit par défaut (vocabulary=None → registre /2)."""
    from anamu.composition_intent import build_structured_intent
    from anamu.composition_plan import build_composition_plan
    intent = build_structured_intent(**BOUNDED_INTENT)
    plan = build_composition_plan(intent, None, BOUNDED_PLAN_PARAMETERS, **kwargs)
    return plan.to_dict()


def _check_citation(cit, vocab, where, errors) -> None:
    r48_consumption_guard._check_citation(cit, vocab, where, errors)


def _tail_len(section, final_cadence: str) -> int:
    from anamu.composition_plan import _vocabulary_head_tail_len
    _head, tail = _vocabulary_head_tail_len(
        len(section.get("chord_labels") or []),
        str(section.get("closing") or "middle"), final_cadence)
    return tail


def _final_cadence(plan: dict) -> str:
    for d in plan.get("decisions") or []:
        if d.get("kind") == "cadence_finale_evaluee":
            return str(d.get("expected_cadence") or "authentic")
        if d.get("kind") == "cadence_finale":
            return str(d.get("cadence_kind") or "authentic")
    return "authentic"


def check_corps(plan: dict, vocab) -> list[str]:
    errors: list[str] = []
    if not isinstance(plan, dict):
        return ["CORPS_PLAN_NON_OBJET"]
    sources_vocab = (plan.get("sources") or {}).get("vocabulary") or {}
    # (1) Défaut branché sur le registre étendu (par défaut).
    if sources_vocab.get("status") != "loaded":
        errors.append(f"CORPS_DEFAUT_NON_CHARGE: sources.vocabulary.status="
                      f"{sources_vocab.get('status')!r} != 'loaded' "
                      f"(fallback={sources_vocab.get('fallback')!r}) — "
                      "build_composition_plan sans vocabulary explicite doit "
                      "charger le registre étendu par défaut")
    elif sources_vocab.get("schema_version") not in (None, vocab.version):
        errors.append(f"CORPS_VERSION: {sources_vocab.get('schema_version')!r} "
                      f"!= registre étendu {vocab.version!r}")
    roles = (plan.get("harmonic_trajectory") or {}).get("roles") or {}
    final_cadence = _final_cadence(plan)
    extended_cited: set[str] = set()
    dec_by_section: dict[str, list[dict]] = {}
    for d in plan.get("decisions") or []:
        sid = d.get("section_id")
        if sid:
            dec_by_section.setdefault(sid, []).append(d)
    interior_cycle_ok = False
    for section in plan.get("sections") or []:
        sid = section.get("section_id")
        labels = section.get("chord_labels") or []
        origins = section.get("label_origins") or []
        generic_slots = [int(x) for x in (section.get("generic_unproven_slots") or [])]
        corps = section.get("corps_par_position")
        if not isinstance(corps, list) or len(corps) != len(labels):
            errors.append(f"CORPS_ABSENT_OU_INCOMPLET: section {sid} "
                          f"corps_par_position={len(corps) if isinstance(corps, list) else type(corps).__name__} "
                          f"emplacements pour {len(labels)} étiquettes")
            continue
        hv = section.get("instanciation_hv") or {}
        if hv.get("corps_par_position") != corps:
            errors.append(f"CORPS_HV_DIVERGENT: section {sid} instanciation_hv.corps_par_position "
                          "diffère de section.corps_par_position")
        n_prouve = sum(1 for c in corps if c.get("statut_etiquette") == "prouve")
        n_gen = sum(1 for c in corps if c.get("statut_etiquette") != "prouve")
        if hv.get("compteur_corps_prouve") != n_prouve or hv.get("compteur_corps_generique") != n_gen:
            errors.append(f"CORPS_COMPTEURS_INCOHERENTS: section {sid} hv="
                          f"{hv.get('compteur_corps_prouve')}/{hv.get('compteur_corps_generique')} "
                          f"corps={n_prouve}/{n_gen}")
        tail_len = _tail_len(section, final_cadence)
        head_len = len(labels) - tail_len
        generic_from_corps: list[int] = []
        for pos, entry in enumerate(corps):
            if entry.get("position") != pos:
                errors.append(f"CORPS_POSITION: section {sid} entrée {pos} "
                              f"position={entry.get('position')!r}")
            if entry.get("chord_label") != labels[pos]:
                errors.append(f"CORPS_ETIQUETTE: section {sid} position {pos} "
                              f"corps={entry.get('chord_label')!r} != plan={labels[pos]!r}")
            origin = origins[pos] if pos < len(origins) else {}
            is_vocab = origin.get("origin") == "vocabulary"
            expected_statut = "prouve" if is_vocab else "generic_unproven"
            if entry.get("statut_etiquette") != expected_statut:
                errors.append(f"CORPS_STATUT_INCOHERENT: section {sid} position {pos} "
                              f"corps={entry.get('statut_etiquette')!r} != origine {expected_statut}")
            if not is_vocab:
                generic_from_corps.append(pos)
            # (3) zone générique : motif publié au corps.
            if expected_statut == "generic_unproven":
                if not str(entry.get("motif_generique") or "").strip():
                    errors.append(f"CORPS_MOTIF_MANQUANT: section {sid} position {pos} "
                                  "sans motif_generique publié dans corps_par_position")
            elif entry.get("motif_generique"):
                errors.append(f"CORPS_MOTIF_SUR_PROUVE: section {sid} position {pos} "
                              "prouvé avec motif générique parasite")
            # (2) congruence rôle/combinatoire sur les étiquettes.
            if is_vocab:
                unit_id = origin.get("unit_id")
                concept_id = origin.get("concept_id")
                comb = origin.get("combinatoire_gouvernante")
                label = labels[pos]
                def incongruent(detail: str) -> None:
                    errors.append(f"CORPS_ROLE_INCONGRUENT: section {sid} position {pos} "
                                  f"étiquette={label!r} {unit_id}:{concept_id} — {detail}")
                if unit_id == SCHEMA_UNIT and concept_id == PRED_CONCEPT:
                    if label != roles.get("predominant"):
                        incongruent(f"predominant_path exige l'étiquette prédominante "
                                    f"{roles.get('predominant')!r}")
                    if comb != "adjacence_predominant_dominant":
                        errors.append(f"CORPS_COMBINATOIRE_SANS_PREUVE: section {sid} position {pos} "
                                      f"combinatoire_gouvernante={comb!r} != 'adjacence_predominant_dominant'")
                    nxt = origins[pos + 1] if pos + 1 < len(labels) else None
                    nxt_label = labels[pos + 1] if pos + 1 < len(labels) else None
                    nxt_ok = bool(nxt and nxt.get("origin") == "vocabulary"
                                  and nxt_label == roles.get("dominant")
                                  and ((nxt.get("unit_id") == SCHEMA_UNIT
                                        and nxt.get("concept_id") == DOM_CONCEPT)
                                       or nxt.get("unit_id") == CADENCE_UNIT))
                    if not nxt_ok:
                        incongruent("aucune dominante gouvernée ne suit immédiatement")
                    elif pos < head_len - 1:
                        interior_cycle_ok = True
                elif unit_id == SCHEMA_UNIT and concept_id == DOM_CONCEPT:
                    if label != roles.get("dominant"):
                        incongruent(f"dominant_continuation exige l'étiquette dominante "
                                    f"{roles.get('dominant')!r}")
                    if comb != "continuation_dominante":
                        errors.append(f"CORPS_COMBINATOIRE_SANS_PREUVE: section {sid} position {pos} "
                                      f"combinatoire_gouvernante={comb!r} != 'continuation_dominante'")
                    prv = origins[pos - 1] if pos > 0 else None
                    prv_label = labels[pos - 1] if pos > 0 else None
                    prv_ok = bool(prv and prv.get("origin") == "vocabulary"
                                  and prv.get("unit_id") == SCHEMA_UNIT
                                  and prv.get("concept_id") == PRED_CONCEPT
                                  and prv_label == roles.get("predominant"))
                    if not prv_ok:
                        incongruent("aucun prédominant gouverné ne précède immédiatement")
                elif unit_id == RETURN_UNIT and concept_id == RETURN_CONCEPT:
                    if comb != RETURN_COMBINATOIRE:
                        errors.append(f"CORPS_COMBINATOIRE_SANS_PREUVE: section {sid} position {pos} "
                                      f"combinatoire_gouvernante={comb!r} != '{RETURN_COMBINATOIRE}'")
                    if label != roles.get("tonic"):
                        incongruent(f"retour harmonique exige l'étiquette tonique "
                                    f"{roles.get('tonic')!r}")
                    prv = origins[pos - 1] if pos > 0 else None
                    prv_label = labels[pos - 1] if pos > 0 else None
                    prv_ok = bool(prv and prv.get("origin") == "vocabulary"
                                  and prv.get("unit_id") == SCHEMA_UNIT
                                  and prv.get("concept_id") == DOM_CONCEPT
                                  and prv.get("combinatoire_gouvernante") == "continuation_dominante"
                                  and prv_label == roles.get("dominant"))
                    if not prv_ok:
                        incongruent("aucune dominante gouvernée ne précède immédiatement le retour")
                elif unit_id == ROTATION_UNIT and concept_id == ROTATION_CONCEPT:
                    rot = section.get("harmony_rotation") or {}
                    rot_name = str(rot.get("nom") or "")
                    if rot_name not in ROTATION_NAMES or rot.get("statut") != "prouvee" \
                            or rot.get("unite") != ROTATION_UNIT or not rot.get("rotation_degrees"):
                        incongruent("rotation r52 non prouvée publiée par la section "
                                      "(harmony_rotation congruente requise)")
                    elif comb != f"harmonie_depuis_unites_{rot_name}":
                        errors.append(f"CORPS_COMBINATOIRE_SANS_PREUVE: section {sid} position {pos} "
                                      f"combinatoire_gouvernante={comb!r} != "
                                      f"'harmonie_depuis_unites_{rot_name}'")
                    elif pos >= head_len:
                        incongruent("rotation r52 seulement sur la tête (queue = cadence_schema)")
                    elif pos < head_len - 1:
                        interior_cycle_ok = True
                elif unit_id == CADENCE_UNIT:
                    if comb != "queue_de_cadence":
                        errors.append(f"CORPS_COMBINATOIRE_SANS_PREUVE: section {sid} position {pos} "
                                      f"combinatoire_gouvernante={comb!r} != 'queue_de_cadence'")
                    if pos < len(labels) - tail_len:
                        incongruent(f"queue de cadence seulement aux articulations "
                                    f"(queue_len={tail_len} en fin de section)")
                else:
                    errors.append(f"CORPS_ORIGINE_ETIQUETTE_INCONNUE: section {sid} position {pos} "
                                  f"origine vocabulary hors jeu fermé étiquettes: {unit_id}:{concept_id}")
                if entry.get("combinatoire_gouvernante") != comb:
                    errors.append(f"CORPS_COMBINATOIRE_DIVERGENTE: section {sid} position {pos} "
                                  "corps_par_position ne reprend pas la combinatoire de l'origine")
            # (4) citations par position vérifiables au registre étendu.
            for cit in entry.get("unites_instanciees") or []:
                uid = str(cit.get("unit_id") or "")
                if uid.startswith("r49_"):
                    extended_cited.add(uid)
                _check_citation({"unit_id": cit.get("unit_id"),
                                 "concept_id": cit.get("concept_id"),
                                 "evidence_ref": cit.get("evidence_ref")},
                                vocab, f"CORPS_CITATION_INVERIFIABLE section {sid} position {pos}", errors)
        if sorted(generic_from_corps) != sorted(generic_slots):
            errors.append(f"CORPS_SLOTS_INCOHERENTS: section {sid} génériques corps="
                          f"{sorted(generic_from_corps)} != generic_unproven_slots={sorted(generic_slots)}")
        # Motifs aussi publiés au journal (sections ayant une décision dédiée).
        sec_decs = dec_by_section.get(sid) or []
        for d in sec_decs:
            if d.get("kind") in ("section_vocabulaire", "section_generic_unproven"):
                motifs_dec = d.get("generic_unproven_motifs") or {}
                for pos in generic_slots:
                    if not str(motifs_dec.get(str(pos)) or "").strip():
                        errors.append(f"CORPS_MOTIF_MANQUANT_JOURNAL: section {sid} position {pos} "
                                      "absente de generic_unproven_motifs de la décision au journal")
    missing_extended = sorted(EXTENDED_BODY_UNITS - extended_cited)
    if missing_extended:
        errors.append(f"CORPS_UNITE_ETENDUE_ABSENTE: unités étendues non citées par "
                      f"position dans le corps: {missing_extended}")
    if not interior_cycle_ok:
        errors.append("CORPS_SANS_CYCLE_INTERIEUR: aucune paire prédominant→dominante "
                      "gouvernée avant le dernier emplacement de tête — corps non "
                      "consommé au-delà de l'adjacence pré-terminale (r48)")
    # Run-report hv : le corps est repris verbatim.
    try:
        from anamu.composition_product import _instanciation_hv_run_block

        class _P:
            pass
        p = _P()
        p.sections = plan.get("sections") or []
        p.harmonic_trajectory = plan.get("harmonic_trajectory") or {}
        block = _instanciation_hv_run_block(p)
        for entry, section in zip(block.get("par_section") or [], plan.get("sections") or []):
            hv_rr = entry.get("instanciation_hv") or {}
            if hv_rr.get("corps_par_position") != (section.get("instanciation_hv") or {}).get("corps_par_position"):
                errors.append(f"CORPS_RUN_REPORT_ABSENT: section {section.get('section_id')} "
                              "corps_par_position absent/divergent au run-report")
    except Exception as exc:
        errors.append(f"CORPS_RUN_REPORT_ILLISIBLE: {type(exc).__name__}: {exc}")
    return errors


def check_plan_r49(plan: dict, vocab) -> list[str]:
    """Délègue r48 (sans desserrer) puis ajoute le contrôle strict du corps."""
    errors = r48_consumption_guard.check_plan_r48(plan, vocab)
    errors.extend(check_corps(plan, vocab))
    return errors


def _countercases(plan: dict, vocab) -> dict[str, list[str]]:
    out: dict[str, list[str]] = {}
    # 1. Alternance mécanique labellée prouvée : l'ancre tonique générique
    #    (position 0) repeinte predominant_path avec preuve valide.
    bad = copy.deepcopy(plan)
    sec = bad["sections"][0]
    # r52 : rotations prouvées sans slot générique — repeinte
    # inconditionnelle de la position 0 (ancre sans adjacence gouvernée).
    i = 0
    if sec.get("label_origins"):
        sec["label_origins"][i] = {
            "origin": "vocabulary", "unit_id": SCHEMA_UNIT,
            "concept_id": PRED_CONCEPT,
            "evidence_ref": {"path": "analysis/examples/aug6-witnesses-execution.md",
                             "line": 23, "concept_id": PRED_CONCEPT},
            "combinatoire_gouvernante": "adjacence_predominant_dominant"}
        sec["generic_unproven_slots"] = [g for g in (sec.get("generic_unproven_slots") or []) if g != i]
        sec["corps_par_position"][i]["statut_etiquette"] = "prouve"
        sec["corps_par_position"][i]["combinatoire_gouvernante"] = "adjacence_predominant_dominant"
        sec["corps_par_position"][i]["motif_generique"] = None
        hv = sec["instanciation_hv"]
        hv["corps_par_position"] = sec["corps_par_position"]
        hv["compteur_corps_prouve"] = int(hv.get("compteur_corps_prouve") or 0) + 1
        hv["compteur_corps_generique"] = max(0, int(hv.get("compteur_corps_generique") or 0) - 1)
        sec["chord_label_fill"] = "vocabulary_prouve"
    out["alternance_mechanique_labelee_prouvee"] = check_plan_r49(bad, vocab)
    # 2. Défaut repassé en not_loaded silencieux.
    bad = copy.deepcopy(plan)
    bad.setdefault("sources", {}).setdefault("vocabulary", {})["status"] = "not_loaded"
    bad["sources"]["vocabulary"]["fallback"] = None
    bad["sources"]["vocabulary"]["fallback_reason"] = None
    out["defaut_not_loaded_silencieux"] = check_plan_r49(bad, vocab)
    # 3. Motif de zone générique effacé (corps + journal).
    bad = copy.deepcopy(plan)
    sec = bad["sections"][0]
    # r52 : aucun slot générique au défaut — injecter un générique explicite
    # (origine + motif publiés) puis l'effacer : CORPS_MOTIF_MANQUANT exigé.
    i = 0
    if sec.get("label_origins") and sec.get("corps_par_position"):
        sec["label_origins"][i] = {"origin": "generic_unproven"}
        sec["generic_unproven_slots"] = sorted(set(list(sec.get("generic_unproven_slots") or [])) | {i})
        sec["corps_par_position"][i]["statut_etiquette"] = "generic_unproven"
        sec["corps_par_position"][i]["motif_generique"] = "zone injectée pour contre-cas motif effacé"
        sec["instanciation_hv"]["corps_par_position"] = sec["corps_par_position"]
        sec["corps_par_position"][i]["motif_generique"] = None
        for d in bad.get("decisions") or []:
            if d.get("section_id") == sec.get("section_id") and isinstance(d.get("generic_unproven_motifs"), dict):
                d["generic_unproven_motifs"].pop(str(i), None)
    out["motif_generique_efface"] = check_plan_r49(bad, vocab)
    # 4. Citation étendue falsifiée (preuve inventée sur une unité r49 du corps).
    bad = copy.deepcopy(plan)
    done = False
    for sec in bad.get("sections") or []:
        for entry in sec.get("corps_par_position") or []:
            for cit in entry.get("unites_instanciees") or []:
                if str(cit.get("unit_id") or "").startswith("r49_"):
                    cit["evidence_ref"] = {"path": "analysis/examples/inexistant-r49.md",
                                           "line": 999,
                                           "concept_id": cit.get("concept_id")}
                    done = True
                    break
            if done:
                break
        if done:
            sec["instanciation_hv"]["corps_par_position"] = sec["corps_par_position"]
            break
    out["citation_etendue_falsifiee"] = check_plan_r49(bad, vocab)
    return out


COUNTERCASE_REQUIREMENTS = {
    "alternance_mechanique_labelee_prouvee": "CORPS_ROLE_INCONGRUENT",
    "defaut_not_loaded_silencieux": "CORPS_DEFAUT_NON_CHARGE",
    "motif_generique_efface": "CORPS_MOTIF_MANQUANT",
    "citation_etendue_falsifiee": "CORPS_CITATION_INVERIFIABLE",
}


# ---------------------------------------------------------------- campagne -- #
def _load_module(name: str, path: Path):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _campaign(keep: bool) -> int:
    """Avant/après vs benchmark figé r49 (benchmark32/trio36/sonate96)."""
    bench = _load_module("r49_bench", ANALYSIS / "validation" / "r49_benchmark_before.py")
    vocab = load_vocabulary()
    frozen_path = ANALYSIS / "examples" / "r49-benchmark-avant-promotion.json"
    frozen = json.loads(frozen_path.read_text(encoding="utf-8"))
    demands: dict[str, dict] = {}
    depasseurs: list[str] = []
    started = time.monotonic()
    for demand_id in ("benchmark32", "trio36", "sonate96"):
        timeout = bench.DEMANDS[demand_id]["timeout_seconds"]
        if time.monotonic() - started + timeout > 290.0:
            depasseurs.append(f"{demand_id}: skipped_outer_guard")
            continue
        run = bench._run_worker(demand_id, timeout)
        if run["status"] != "ok":
            depasseurs.append(f"{demand_id}: worker status={run['status']} "
                              f"stderr={(run.get('stderr_tail') or '')[-300:]}")
            continue
        res = run["result"]
        summary = bench._summarize(demand_id, run)
        # Contrôle strict du corps sur le plan produit de chaque demande.
        # Plan reconstruit borné (même Intent/paramètres, défaut sans
        # vocabulary explicite) pour le contrôle strict rôles/cadence ;
        # les sections du worker portent les mêmes corps/hv publiés.
        from anamu.composition_intent import build_structured_intent
        from anamu.composition_plan import build_composition_plan
        intent = build_structured_intent(**bench.DEMANDS[demand_id]["intent"])
        rebuilt = build_composition_plan(
            intent, None, bench.DEMANDS[demand_id]["plan_parameters"]).to_dict()
        corps_errors = check_plan_r49(rebuilt, vocab)
        extended = sorted({u for s in res["sections"]
                           for u in ((s.get("instanciation_hv") or {}).get("unites_citees_par_position") or [])})
        frozen_d = (frozen.get("demands") or {}).get(demand_id) or {}
        for dep in summary.get("depasseurs_nommes") or []:
            depasseurs.append(dep)
        demands[demand_id] = {
            "label": summary["label"], "slots": summary["totals"]["slots"],
            "timings": summary["timings"], "budgets_seconds": summary["budgets_seconds"],
            "within_published_budgets": summary["within_published_budgets"],
            "plan_status": summary["plan_status"],
            "realisation_status": summary["realisation_status"],
            "critique_status": summary["critique_status"],
            "avant": {"generic": (frozen_d.get("totals") or {}).get("generic_unproven_slots"),
                      "slots": (frozen_d.get("totals") or {}).get("slots"),
                      "generic_share": (frozen_d.get("totals") or {}).get("generic_share"),
                      "timings": frozen_d.get("timings")},
            "apres": {
                "generic": summary["totals"]["generic_unproven_slots"],
                "slots": summary["totals"]["slots"],
                "generic_share": summary["totals"]["generic_share"],
                "generic_positions_global": summary["totals"]["generic_unproven_positions_global"],
                "pilot_units_chord": summary["totals"]["pilot_units_chord"],
                "corps_prouve_total": (rebuilt.get("harmonic_trajectory") or {}).get("instanciation_hv_piece", {}).get("corps_prouve_total"),
                "corps_generique_total": (rebuilt.get("harmonic_trajectory") or {}).get("instanciation_hv_piece", {}).get("corps_generique_total"),
                "sections": [{"section_id": s["section_id"], "key": s["key"],
                              "generic": s["generic_count"], "slots": s["n_slots"],
                              "positions_generiques": s["generic_unproven_positions_in_section"],
                              "labels": s["chord_labels"]}
                             for s in summary["sections"]],
            },
            "unites_citees_par_position": extended,
            "corps_errors": corps_errors,
        }
    ok = bool(len(demands) == 3 and all(not d["corps_errors"] for d in demands.values())
              and all(d["apres"]["generic"] < (d["avant"]["generic"] or 10 ** 9)
                      for d in demands.values()))
    report = {"task": "r49-planificateur-corps-entier",
              "generated_by": "analysis/validation/r49_body_consumption_guard.py --campaign",
              "benchmark_fige_source": str(frozen_path.relative_to(REPO)),
              "demands": demands, "depasseurs_nommes": depasseurs,
              "wall_seconds_total": round(time.monotonic() - started, 3),
              "conclusion": ("baisse des generiques uniquement par cycles gouvernes "
                             "verifies (check_plan_r49 vert sur chaque demande), "
                             "jamais par relabeling" if ok else "echec nomme ci-dessus")}
    outdir = ANALYSIS / "examples"
    (outdir / "r49-planificateur-corps-entier.json").write_text(
        json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    lines = [
        "# R49 — Planificateur : vocabulaire étendu consommé sur le corps entier",
        "",
        "Rejeu borné par `analysis/validation/r49_body_consumption_guard.py "
        "--campaign` (mêmes demandes que le benchmark figé r49 : benchmark "
        "32, trio 36, sonate 96 créneaux ; Intent structuré, aucun LLM, "
        "chemin par défaut sans `vocabulary=` explicite). Le corps des "
        "sections est composé en cycles fonctionnels répétés "
        "tonique–prédominant–dominante, paires gouvernées par "
        "`schema_predominant_dominante` (combinatoire nommée "
        "par emplacement), queue de cadence inchangée ; chaque position "
        "cite ses unités instanciées dans `instanciation_hv.corps_par_position` "
        "(étiquette, collection verticale, groupement métrique, période "
        "harmonique — unités étendues r49 comprises). Le repli `_fill_labels` "
        "ne survit qu'en zone nommée `generic_unproven` avec motif publié "
        "au plan (corps + journal) et au run-report (bloc hv verbatim).",
        "",
        "## Avant/après vs benchmark figé (r49-benchmark-avant-promotion)",
        "",
        "| Demande | Avant (figé) | Après (corps entier) | Part avant | Part après |",
        "|---|---:|---:|---:|---:|",
    ]
    for demand_id in ("benchmark32", "trio36", "sonate96"):
        d = demands.get(demand_id)
        if d:
            lines.append(f"| {d['label']} | {d['avant']['generic']}/{d['avant']['slots']} | "
                         f"{d['apres']['generic']}/{d['apres']['slots']} | "
                         f"{d['avant']['generic_share']} | {d['apres']['generic_share']} |")
    lines += ["", "## Détail par demande", ""]
    for demand_id in ("benchmark32", "trio36", "sonate96"):
        d = demands.get(demand_id)
        if not d:
            lines.append(f"- `{demand_id}` : ABSENTE (échec nommé, voir JSON).")
            continue
        lines += [
            f"### {d['label']}",
            "",
            f"- Plan `{d['plan_status']}`, réalisation `{d['realisation_status']}`, "
            f"critique `{d['critique_status']}` ; contrôle corps strict r49 : "
            f"errors=`{d['corps_errors']}`.",
            f"- Unités citées par position (corps entier) : "
            f"`{d['unites_citees_par_position']}` ; pilotantes étiquette : "
            f"`{d['apres']['pilot_units_chord']}`.",
            f"- Corps : prouvés={d['apres']['corps_prouve_total']}, "
            f"génériques={d['apres']['corps_generique_total']} "
            f"(positions globales génériques : `{d['apres']['generic_positions_global']}`).",
            f"- Temps : " + ", ".join(f"{k}={v} s" for k, v in d["timings"].items())
            + " ; budgets r44/r46 : plan ≤10 s, symbolique par palier "
              "(voir JSON `budgets_seconds`), critique ≤30 s ; "
              f"within_published_budgets={d['within_published_budgets']}.",
            "",
            "| Section | Créneaux | Génériques | Positions génériques | Étiquettes |",
            "|---|---:|---:|---|---|",
        ]
        for s in d["apres"]["sections"]:
            lines.append(f"| `{s['section_id']}` ({s['key']}) | {s['slots']} | {s['generic']} | "
                         f"`{s['positions_generiques']}` | `{s['labels']}` |")
        lines.append("")
    lines += [
        "## Dépasseurs nommés (budgets r44/r46)",
        "",
        f"`{depasseurs}`",
        "",
        "## Lecture honnête",
        "",
        "- La baisse des génériques vient uniquement des cycles répétés "
        "prédominant→dominante gouvernés (chaque emplacement promu porte "
        "sa `combinatoire_gouvernante` et passe la congruence rôle/étiquette "
        "du garde r49), jamais d'un relabeling : les contre-cas "
        "« alternance mécanique labellée prouvée » restent rouges nommément.",
        "- Restent génériques nommés avec motif : les ancres toniques "
        "de cycle de chaque section, un prédominant de parité isolé quand la queue "
        "n'ouvre pas par la dominante, et les étiquettes insérées par la "
        "chaîne de modulation (gouvernées au niveau section).",
        "- Aucune acceptation musicale revendiquée : générations "
        "`proposed` relues par la critique du produit, écoute séparée.",
        "",
        f"Conclusion : `{report['conclusion']}`. JSON machine joint : "
        "`r49-planificateur-corps-entier.json`.",
        "",
    ]
    (outdir / "r49-planificateur-corps-entier.md").write_text(
        "\n".join(lines), encoding="utf-8")
    print(json.dumps({"r49_campaign": "PASS" if ok else "FAIL", "depasseurs": depasseurs,
                      "generic": {k: [v["apres"]["generic"], v["apres"]["slots"]]
                                  for k, v in demands.items()},
                      "wall_seconds_total": report["wall_seconds_total"]},
                     ensure_ascii=False))
    return 0 if ok else 1


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--countercase", action="store_true")
    ap.add_argument("--campaign", action="store_true")
    ap.add_argument("--keep", action="store_true", help="(campagne) conserver les MIDI temporaires")
    args = ap.parse_args()
    if args.campaign:
        return _campaign(keep=args.keep)
    vocab = load_vocabulary()
    if args.countercase:
        base_plan = build_default_plan()
        base_errors = check_plan_r49(base_plan, vocab)
        if base_errors:
            print("ROUGE garde-fou r49_body (base avant contre-cas) :")
            for e in base_errors:
                print(" -", e)
            return 1
        failures = []
        for name, errs in _countercases(base_plan, vocab).items():
            required = COUNTERCASE_REQUIREMENTS.get(name)
            if errs and (required is None or any(required in e for e in errs)):
                print(f"ROUGE (attendu) contre-cas {name} :")
                for e in errs:
                    print(" -", e)
            else:
                failures.append(name)
                print(f"VERT INATTENDU contre-cas {name} : GARDE-FOU DÉFECTUEUX "
                      f"(erreur nommée requise: {required!r}, obtenu: {errs!r})")
        if failures:
            print(f"ROUGE garde-fou r49_body --countercase : contre-cas non détectés {failures}")
            return 1
        print("VERT garde-fou r49_body --countercase : tous les contre-cas détectés nommément.")
        return 0
    plan = build_default_plan()
    errors = check_plan_r49(plan, vocab)
    if errors:
        print("ROUGE garde-fou r49_body (plan par défaut) :")
        for e in errors:
            print(" -", e)
        return 1
    sv = (plan.get("sources") or {}).get("vocabulary") or {}
    n_sections = len(plan.get("sections") or [])
    n_generic = sum(len(s.get("generic_unproven_slots") or []) for s in plan.get("sections") or [])
    n_slots = sum(len(s.get("chord_labels") or []) for s in plan.get("sections") or [])
    corpus_units = sorted({u for s in plan.get("sections") or []
                           for u in ((s.get("instanciation_hv") or {}).get("unites_citees_par_position") or [])})
    print(f"VERT garde-fou r49_body (plan par défaut) : statut={sv.get('status')} "
          f"version={sv.get('schema_version')} sections={n_sections} "
          f"emplacements_generic_unproven={n_generic}/{n_slots} "
          f"corps_par_position présent, cycles gouvernés intérieurs vérifiés, "
          f"unités citées par position={corpus_units}.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
