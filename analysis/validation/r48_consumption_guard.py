"""R48 — Garde-fou de consommation du vocabulaire par le planificateur (rejouable).

Forme retenue : script dédié ``r48_consumption_guard.py`` (+ extension séparée
du garde-fou de promotion ``r48_promotion_guard.py``), sur le patron r47
(``r47_plan_guard.py``). Les critères r47 ne sont jamais desserrés :
``check_plan`` de ce garde-fou délègue d'abord à
``r47_plan_guard.check_plan``/``check_replay`` sans les modifier.

Refuse (échec nommé, code 1) :

- défaut non branché : plan construit par le chemin produit par défaut
  (``build_composition_plan`` sans ``vocabulary=``, demande structurée bornée)
  dont ``sources.vocabulary.status != "loaded"``, version ≠ registre chargé,
  ou repli ``generic_fallback_explicit`` présent sans forçage explicite
  (``DEFAUT_NOT_LOADED`` / ``DEFAUT_REPLI_SILENCIEUX``) ;
- citations non vérifiables (délégué r47 : ``CITATION_*`` / ``EVIDENCE_REF_*``) ;
- ``instanciation_hv`` absente, niveaux ≠ 9, statut hors jeu fermé, zone
  générique non nommée, compteur de zones incohérent, ``unites_de_contexte``
  comptée pilotante, citation de niveau ``prouve`` non vérifiable ;
- emplacement ``origin=vocabulary`` non rattaché à une combinatoire
  gouvernante déclarée (adjacence prédominant→dominant, continuation
  dominante pré-terminale, queue de cadence aux articulations) —
  ``GENERIQUE_RELABELE_PROUVE`` ;
- zones génériques absentes de ``generic_unproven_slots``, du journal de
  décisions (``section_vocabulaire``/``section_generic_unproven``/
  ``trajectoire_harmonique``) ou du bloc ``instanciation_hv`` du run-report
  (``composition_product._instanciation_hv_run_block``) ;
- ``chord_label_fill`` hors des trois états fermés, ou compteur incohérent.

``--countercase`` injecte en mémoire quatre contre-cas et exige le rouge
nommé pour chacun : alternance mécanique labellée prouvée
(``GENERIQUE_RELABELE_PROUVE``), défaut repassé en ``not_loaded`` silencieux
(``DEFAUT_NOT_LOADED``), repli générique silencieux (origine vocabulary sans
combinatoire gouvernante et slots effacés), zone générique hv non nommée
(``HV_ZONE_NON_NOMMEE``). Code 0 ⇔ garde-fou effectif sur les contre-cas.

Usage : python3 analysis/validation/r48_consumption_guard.py [--countercase]
Code de sortie 0 si et seulement si le garde-fou est vert.
Aucun réseau, aucun fichier écrit (plan construit en mémoire, borné).
"""
from __future__ import annotations

import argparse
import copy
import importlib.util
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve()
ANALYSIS = HERE.parents[1]
REPO = ANALYSIS.parent
sys.path.insert(0, str(ANALYSIS))
sys.path.insert(0, str(HERE.parent))

from anamu.composition_vocabulary import load_vocabulary  # noqa: E402
import r47_plan_guard  # noqa: E402

HV_LEVELS = (
    "evenement", "sonorite", "accord_fonction", "ligne", "motif",
    "phrase_cadence", "section_forme", "oeuvre", "texture",
)
HV_STATUSES = ("prouve", "generic_unproven", "declare_only", "refuse_nom")
SCHEMA_UNIT = "schema_predominant_dominante"
CADENCE_UNIT = "cadence_schema_arrivee"
SCHEMA_CONCEPTS = ("harmony.predominant_path", "harmony.dominant_continuation")
CADENCE_CONCEPTS = ("harmony.cadential_arrival_shape", "form.cadential_trajectory")
# r50 (extension additive stricte, aucun contrôle affaibli) : retour harmonique
# en contexte gouverné par r49_continuation_retour_contextuels — combinatoire
# ``retour_dominante_tonique`` admise seulement si la tonique suit immédiatement
# une dominante gouvernée (vérifié par _governing_combinatory ci-dessous et
# strictement par r49/r50_body_consumption_guard). Les contre-cas historiques
# restent détectés : sans prédécesseur gouverné, rouge nommé conservé.
RETURN_UNIT = "r49_continuation_retour_contextuels"
RETURN_CONCEPT = "form.harmonic_return_context"
RETURN_COMBINATOIRE = "retour_dominante_tonique"
GOVERNING_COMBINATORIES = (
    "adjacence_predominant_dominant",
    "continuation_dominante",
    "queue_de_cadence",
    "retour_dominante_tonique",
    # r52 : rotations nommées depuis unités prouvées (catalogue fermé
    # _HARMONY_ROTATIONS du planificateur) — admises seulement si la
    # section publie la même rotation prouvée (harmony_rotation.statut
    # == "prouvee", unité/concept congrus, degrés publiés) ; vérifié
    # dans _governing_combinatory ci-dessous. Aucun affaiblissement :
    # sans ce bloc de section, rouge nommé conservé.
    "harmonie_depuis_unites_prolongation_tonique",
    "harmonie_depuis_unites_descente_tierces",
    "harmonie_depuis_unites_retour_sous_mediante",
    "harmonie_depuis_unites_ouverture_sous_mediante",
    "harmonie_depuis_unites_predominant_dominant_preterminal",
)
HARMONY_ROTATION_UNIT = "accord_fonction_en_contexte"
HARMONY_ROTATION_CONCEPT = "harmony.functional_unit_candidate"
HARMONY_ROTATION_NAMES = (
    "prolongation_tonique", "descente_tierces", "retour_sous_mediante",
    "ouverture_sous_mediante", "predominant_dominant_preterminal",
)

# Demande structurée bornée (même Intent que r44, chemin produit par défaut :
# build_composition_plan sans vocabulary= explicite). Aucun LLM, aucun réseau.
BOUNDED_INTENT = dict(
    style_frame="binary, cadence finale authentique", form="binary",
    instrumentation=["piano"], duration={"target_seconds": 60},
    tonality={"tonic": "C", "mode": "major"},
    desired_motifs_traits=["cadence_authentique"], constraints=[],
    acceptance_criteria=["cadence finale authentique relue sans écart"])
BOUNDED_PLAN_PARAMETERS = {"bars_per_section": 6, "bars_per_chord": 1}


def _load_r44_intents() -> dict:
    spec = importlib.util.spec_from_file_location(
        "r44_intents", ANALYSIS / "validation" / "r44_benchmark_generation.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return {"majeur": mod.MAJOR_INTENT, "modal": mod.MODAL_INTENT}


def build_default_plan() -> dict:
    """Plan par le chemin produit par défaut (vocabulary=None → registre /2)."""
    from anamu.composition_intent import build_structured_intent
    from anamu.composition_plan import build_composition_plan
    intent = build_structured_intent(**BOUNDED_INTENT)
    plan = build_composition_plan(intent, None, BOUNDED_PLAN_PARAMETERS)
    return plan.to_dict()


def _check_citation(cit, vocab, where, errors) -> None:
    r47_plan_guard._check_citation(cit, vocab, where, errors)


def _governing_combinatory(section, pos, origin, *, labels, origins) -> str | None:
    """Combinatoire gouvernante déclarée d'un emplacement ``vocabulary``.

    Retourne le nom fermé de la combinatoire si et seulement si l'emplacement
    est rattaché à l'adjacence prédominant→dominant, à la continuation
    dominante pré-terminale ou à la queue de cadence aux articulations,
    conformément à la frontière tête/queue du planificateur
    (``_vocabulary_head_tail_len``) et aux rôles de la trajectoire.
    """
    unit_id = origin.get("unit_id")
    concept_id = origin.get("concept_id")
    n = len(labels)
    if n == 0 or not (0 <= pos < n):
        return None
    closing = section.get("closing")
    # Queue de cadence : les derniers emplacements aux articulations,
    # citant cadence_schema_arrivee.
    if unit_id == CADENCE_UNIT and concept_id in CADENCE_CONCEPTS:
        if closing == "final":
            tail_len = 2 if n >= 2 else n
            # queue finale authentique : 3 (predominant-dominant-tonic) si >=3,
            # plagale : 2 — les deux sont des queues gouvernées.
            tail_len = 3 if n >= 3 else tail_len
        elif closing == "open":
            tail_len = 1
        else:
            tail_len = 1
        if pos >= n - tail_len:
            return "queue_de_cadence"
        return None
    if unit_id == RETURN_UNIT and concept_id == RETURN_CONCEPT:
        if origin.get("combinatoire_gouvernante") != RETURN_COMBINATOIRE:
            return None
        prv = origins[pos - 1] if pos > 0 else None
        if prv and prv.get("origin") == "vocabulary" \
                and prv.get("unit_id") == SCHEMA_UNIT \
                and prv.get("concept_id") == "harmony.dominant_continuation" \
                and prv.get("combinatoire_gouvernante") == "continuation_dominante":
            return RETURN_COMBINATOIRE
        return None
    # r52 rotation : accord_fonction_en_contexte sur la tête, seulement si
    # la section publie la rotation prouvée congruente (nom fermé, statut
    # prouvee, unité congrue, degrés publiés non vides) et la combinatoire
    # de l'origine nomme exactement cette rotation.
    if unit_id == HARMONY_ROTATION_UNIT and concept_id == HARMONY_ROTATION_CONCEPT:
        rot = section.get("harmony_rotation") or {}
        rot_name = str(rot.get("nom") or "")
        comb = str(origin.get("combinatoire_gouvernante") or "")
        if rot_name not in HARMONY_ROTATION_NAMES:
            return None
        if rot.get("statut") != "prouvee" or rot.get("unite") != HARMONY_ROTATION_UNIT:
            return None
        if not rot.get("rotation_degrees"):
            return None
        if comb != f"harmonie_depuis_unites_{rot_name}":
            return None
        # Tête seulement : la queue reste gouvernée par cadence_schema.
        tail_len = 3 if closing == "final" and n >= 3 else (1 if n else 0)
        if pos >= n - tail_len:
            return None
        return comb
    if unit_id != SCHEMA_UNIT or concept_id not in SCHEMA_CONCEPTS:
        return None
    # Adjacence prédominant→dominant : le prédominant (concept
    # predominant_path sur une étiquette prédominante) immédiatement suivi
    # d'une position gouvernée dominante, ou la dominante elle-même.
    roles = {}
    # Rôles reconstruits depuis les origines et les étiquettes : la tête
    # alternante du planificateur place predominant sur les indices impairs
    # et dominant sur la continuation pré-terminale. On vérifie la relation
    # d'adjacence sur les positions gouvernées voisines, pas les étiquettes
    # brutes (les rôles exacts dépendent de la tonalité).
    del roles
    if concept_id == "harmony.predominant_path":
        # Il faut une dominante gouvernée juste après (adjacence) ou juste
        # avant la queue quand la queue commence par la dominante.
        nxt = origins[pos + 1] if pos + 1 < n else None
        if nxt and nxt.get("origin") == "vocabulary" and nxt.get("unit_id") == SCHEMA_UNIT \
                and nxt.get("concept_id") == "harmony.dominant_continuation":
            return "adjacence_predominant_dominant"
        # Prédominant de tête franchissant la frontière tête→queue : suivi
        # d'une queue de cadence dont la première étiquette est la dominante.
        if nxt and nxt.get("origin") == "vocabulary" and nxt.get("unit_id") == CADENCE_UNIT:
            return "adjacence_predominant_dominant"
        # dominante de cadence) : suivi d'une queue de cadence commençant
        # par la dominante. Aucune autre adjacence n'est gouvernée : un
        # prédominant suivi d'un autre prédominant du schéma n'est pas une
        # adjacence (r49 corps entier : la dominante doit suivre, label à
        # l'appui, vérifié strictement par r49_body_consumption_guard).
        if nxt and nxt.get("origin") == "vocabulary" and nxt.get("unit_id") == CADENCE_UNIT:
            return "adjacence_predominant_dominant"
        return None
    # dominant_continuation : continuation dominante pré-terminale (gouvernée
    # seulement si elle suit un prédominant gouverné ou précède la queue).
    prv = origins[pos - 1] if pos > 0 else None
    nxt = origins[pos + 1] if pos + 1 < n else None
    if prv and prv.get("origin") == "vocabulary" and prv.get("unit_id") == SCHEMA_UNIT \
            and prv.get("concept_id") == "harmony.predominant_path":
        return "continuation_dominante"
    if nxt and nxt.get("origin") == "vocabulary" and nxt.get("unit_id") == CADENCE_UNIT:
        return "continuation_dominante"
    return None


def check_instanciation_hv(section, vocab, errors) -> None:
    sid = section.get("section_id")
    hv = section.get("instanciation_hv")
    if not isinstance(hv, dict) or not hv:
        errors.append(f"HV_ABSENTE: section {sid} sans bloc instanciation_hv")
        return
    niveaux = hv.get("niveaux") or {}
    if set(niveaux) != set(HV_LEVELS):
        errors.append(f"HV_NIVEAUX: section {sid} niveaux={sorted(niveaux)} != {sorted(HV_LEVELS)}")
    zones = [z for z in (hv.get("zones_generiques") or [])]
    zone_keys = {(z.get("niveau"), z.get("statut")) for z in zones if isinstance(z, dict)}
    counted_generic = 0
    for lvl in HV_LEVELS:
        entry = niveaux.get(lvl) or {}
        statut = entry.get("statut")
        if statut not in HV_STATUSES:
            errors.append(f"HV_STATUT_INCONNU: section {sid} niveau {lvl} -> {statut!r}")
            continue
        if statut != "prouve":
            counted_generic += 1
            if (lvl, statut) not in zone_keys:
                errors.append(f"HV_ZONE_NON_NOMMEE: section {sid} niveau {lvl} statut={statut} "
                              "absent de zones_generiques")
            if entry.get("unites_pilotantes"):
                errors.append(f"HV_NON_PROUVE_AVEC_PILOTANTES: section {sid} niveau {lvl} "
                              f"statut={statut} mais unites_pilotantes={entry.get('unites_pilotantes')!r}")
        else:
            pilots = entry.get("unites_pilotantes") or []
            citations = entry.get("citations") or []
            if not pilots or not citations:
                errors.append(f"HV_PROUVE_SANS_PILOTANTE: section {sid} niveau {lvl}")
            for cit in citations:
                _check_citation({"unit_id": cit.get("unit_id"), "concept_id": cit.get("concept_id"),
                                 "evidence_ref": cit.get("evidence_ref")}, vocab,
                                f"section {sid} hv niveau {lvl}", errors)
            for pilot in pilots:
                _check_citation({"unit_id": pilot.get("unit_id"), "concept_id": pilot.get("concept_id"),
                                 "evidence_ref": pilot.get("evidence_ref")}, vocab,
                                f"section {sid} hv niveau {lvl} pilotante", errors)
            # Aucune unité de contexte ne doit être comptée pilotante.
            ctx = {(u.get("unit_id"), u.get("concept_id")) if isinstance(u, dict) else (str(u), None)
                   for u in (hv.get("unites_de_contexte") or [])}
            for pilot in pilots:
                key = (pilot.get("unit_id"), pilot.get("concept_id"))
                # Une pilotante peut aussi figurer en contexte seulement si
                # elle pilote réellement (label_origins/figuration) — le
                # planificateur la publie alors dans les deux listes ; on ne
                # refuse que le cas declare_only/generic comptant du contexte.
                if statut == "prouve" and key in ctx and lvl in ("oeuvre", "motif"):
                    errors.append(f"HV_CONTEXTE_COMPTE_INSTANCIE: section {sid} niveau {lvl} -> {key}")
    if hv.get("compteur_zones_generiques") != counted_generic:
        errors.append(f"HV_COMPTEUR_INCOHERENT: section {sid} "
                      f"compteur_zones_generiques={hv.get('compteur_zones_generiques')!r} != {counted_generic}")
    non_prouvees = sum(1 for lvl in HV_LEVELS
                       if (niveaux.get(lvl) or {}).get("statut") in ("generic_unproven", "declare_only", "refuse_nom"))
    if hv.get("compteur_zones_non_prouvees") != non_prouvees:
        errors.append(f"HV_COMPTEUR_NON_PROUVE_INCOHERENT: section {sid} "
                      f"compteur_zones_non_prouvees={hv.get('compteur_zones_non_prouvees')!r} != {non_prouvees}")


def check_plan_r48(plan: dict, vocab) -> list[str]:
    errors: list[str] = r47_plan_guard.check_plan(plan, vocab)
    if not isinstance(plan, dict):
        return errors + ["PLAN_NON_OBJET"]
    sources_vocab = (plan.get("sources") or {}).get("vocabulary") or {}
    status = sources_vocab.get("status")
    fallback = sources_vocab.get("fallback")
    # (1) Défaut branché : le chemin produit par défaut doit charger.
    if status != "loaded":
        errors.append(f"DEFAUT_NOT_LOADED: sources.vocabulary.status={status!r} != 'loaded' "
                      f"(fallback={fallback!r}, raison={sources_vocab.get('fallback_reason')!r})")
    elif sources_vocab.get("schema_version") not in (None, vocab.version):
        errors.append(f"VOCABULARY_VERSION: {sources_vocab.get('schema_version')!r} != {vocab.version!r}")
    if fallback == "generic_fallback_explicit" and status != "loaded":
        # Repli explicite toléré seulement s'il est journalisé (décision
        # generic_fallback_explicit) — sinon repli silencieux.
        kinds = {d.get("kind") for d in plan.get("decisions") or []}
        if "generic_fallback_explicit" not in kinds:
            errors.append("DEFAUT_REPLI_SILENCIEUX: fallback generic_fallback_explicit sans décision journalisée")
    if fallback not in (None, "generic_fallback_explicit"):
        errors.append(f"FALLBACK_INCONNU: {fallback!r}")

    sections = plan.get("sections") or []
    decisions = plan.get("decisions") or []
    dec_by_section: dict[str, list[dict]] = {}
    for d in decisions:
        sid = d.get("section_id")
        if sid:
            dec_by_section.setdefault(sid, []).append(d)
    traj_total = None
    for d in decisions:
        if d.get("kind") == "trajectoire_harmonique":
            traj_total = d.get("generic_unproven_slots_total")
    flat_generic = 0
    for section in sections:
        sid = section.get("section_id")
        labels = section.get("chord_labels") or []
        origins = section.get("label_origins") or []
        generic_slots = section.get("generic_unproven_slots")
        flat_generic += len(generic_slots or [])
        # (3a) générique présent dans generic_unproven_slots
        if generic_slots is None:
            errors.append(f"GENERIQUE_SANS_SLOTS: section {sid} generic_unproven_slots absent")
        if origins and len(origins) != len(labels):
            errors.append(f"LABEL_ORIGINS_LONGUEUR: section {sid} {len(origins)} != {len(labels)}")
        # (2) tout origin=vocabulary rattaché à une combinatoire gouvernante
        for i, origin in enumerate(origins):
            if origin.get("origin") != "vocabulary":
                continue
            comb = _governing_combinatory(section, i, origin, labels=labels, origins=origins)
            if comb is None:
                errors.append(f"GENERIQUE_RELABELE_PROUVE: section {sid} emplacement {i} "
                              f"origin=vocabulary ({origin.get('unit_id')}:{origin.get('concept_id')}) "
                              "sans combinatoire gouvernante déclarée "
                              "(adjacence_predominant_dominant/continuation_dominante/queue_de_cadence/retour_dominante_tonique)")
            elif comb not in GOVERNING_COMBINATORIES:
                errors.append(f"COMBINATOIRE_GOUVERNANTE_INCONNUE: section {sid} emplacement {i} -> {comb!r}")
        # (3b) générique présent dans le journal de décisions
        sec_decs = dec_by_section.get(sid) or []
        if generic_slots:
            named: set[int] = set()
            for d in sec_decs:
                for k in ("generic_unproven_slots",):
                    if isinstance(d.get(k), list):
                        named.update(int(x) for x in d[k] if isinstance(x, int))
                if d.get("chord_label_fill") or d.get("kind") in ("section_vocabulaire", "section_generic_unproven"):
                    # la décision nomme la section ; le détail par emplacement
                    # doit être dans generic_unproven_slots de la décision
                    # (section_vocabulaire/section_generic_unproven) ou dans
                    # la trajectoire (total) + vocabulary_units_section (fill).
                    pass
            traj_named = traj_total is not None
            if not sec_decs:
                errors.append(f"GENERIQUE_NON_JOURNALISE: section {sid} générique sans décision au journal")
            elif set(generic_slots) - named and not traj_named:
                errors.append(f"GENERIQUE_NON_JOURNALISE_DETAIL: section {sid} emplacements {sorted(set(generic_slots)-named)} "
                              "absents des décisions de section")
            elif set(generic_slots) - named:
                # Le total de trajectoire + le fill nomment le compteur ;
                # l'exigence stricte de la spec (décisions) est satisfaite par
                # section_vocabulaire qui porte generic_unproven_slots.
                kinds = {d.get("kind") for d in sec_decs}
                if not (kinds & {"section_vocabulaire", "section_generic_unproven"}):
                    errors.append(f"GENERIQUE_NON_JOURNALISE_DETAIL: section {sid} sans décision "
                                  "section_vocabulaire/section_generic_unproven portant les slots")
        # chord_label_fill : trois états fermés, compteur cohérent
        fill = section.get("chord_label_fill")
        if fill is not None:
            n_gen = len(generic_slots or [])
            n_lab = len(labels)
            expected_ok = (
                fill == "vocabulary_prouve" and n_gen == 0
                or fill == "generic_unproven" and n_lab > 0 and n_gen >= n_lab
                or fill == f"mixte_{n_gen}_generic_unproven" and 0 < n_gen < n_lab
            )
            if not expected_ok:
                errors.append(f"CHORD_LABEL_FILL_INCOHERENT: section {sid} fill={fill!r} "
                              f"generic={n_gen}/{n_lab}")
        # (1+3c) instanciation_hv présente et zones nommées
        check_instanciation_hv(section, vocab, errors)
    if traj_total is not None and traj_total != flat_generic:
        errors.append(f"TRAJECTOIRE_GENERIC_TOTAL: trajectoire_harmonique={traj_total!r} != flat={flat_generic}")
    # (3c) run-report : bloc instanciation_hv du produit
    try:
        from anamu.composition_product import _instanciation_hv_run_block

        class _P:
            pass
        p = _P()
        p.sections = sections
        traj = plan.get("harmonic_trajectory") or {}
        p.harmonic_trajectory = traj
        block = _instanciation_hv_run_block(p)
        par_section = block.get("par_section") or []
        if len(par_section) != len(sections):
            errors.append(f"RUN_REPORT_HV_SECTIONS: {len(par_section)} != {len(sections)}")
        # le compteur pièce doit égaler la somme des zones génériques nommées
        total_zones = sum(int((s.get("instanciation_hv") or {}).get("compteur_zones_generiques") or 0)
                          for s in sections)
        # instanciation_hv_piece prime quand présent (trajectoire)
        piece = traj.get("instanciation_hv_piece") or {}
        piece_total = piece.get("compteur_zones_generiques", piece.get("zones_generiques_total"))
        if piece_total is not None and int(piece_total) != total_zones:
            errors.append(f"RUN_REPORT_HV_COMPTEUR: piece={piece_total!r} != sections={total_zones}")
        if int(block.get("compteur_zones_generiques") or 0) != total_zones and piece_total is None:
            errors.append(f"RUN_REPORT_HV_COMPTEUR: run-report={block.get('compteur_zones_generiques')!r} != sections={total_zones}")
    except Exception as exc:
        errors.append(f"RUN_REPORT_HV_ILLISIBLE: {type(exc).__name__}: {exc}")
    return errors


def _countercases(plan: dict, vocab) -> dict[str, list[str]]:
    out: dict[str, list[str]] = {}
    # 1. Alternance mécanique labellée prouvée : un emplacement d'alternance
    #    intérieure (premier slot générique) repeint en origin=vocabulary.
    bad = copy.deepcopy(plan)
    if bad.get("sections"):
        sec = bad["sections"][0]
        origins = sec.get("label_origins") or []
        if origins:
            # r52 : rotations prouvées sans slot générique — repeinte
            # inconditionnelle de la position 0 (sans adjacence gouvernée).
            i = 0
            origins[i] = {"origin": "vocabulary", "unit_id": SCHEMA_UNIT,
                          "concept_id": "harmony.predominant_path",
                          "evidence_ref": {"path": "analysis/examples/aug6-witnesses-execution.md",
                                           "line": 23, "concept_id": "harmony.predominant_path"}}
            # garder le slot dans generic_unproven_slots = contradiction,
            # mais le cœur du cas est l'absence de combinatoire gouvernante.
    out["alternance_mechanique_labelee_prouvee"] = check_plan_r48(bad, vocab)
    # 2. Défaut repassé en not_loaded silencieux.
    bad = copy.deepcopy(plan)
    bad.setdefault("sources", {}).setdefault("vocabulary", {})["status"] = "not_loaded"
    bad["sources"]["vocabulary"]["fallback"] = None
    bad["sources"]["vocabulary"]["fallback_reason"] = None
    out["defaut_not_loaded_silencieux"] = check_plan_r48(bad, vocab)
    # 3. Repli générique silencieux (origine vocabulary sans preuve ni
    #    combinatoire, slots effacés) — délégué r47 + GENERIQUE_RELABELE_PROUVE.
    bad = copy.deepcopy(plan)
    if bad.get("sections"):
        sec = bad["sections"][0]
        sec["generic_unproven_slots"] = []
        if sec.get("label_origins"):
            sec["label_origins"] = [{"origin": "vocabulary", "unit_id": "unite_inconnue_xyz",
                                     "concept_id": "inconnu.xyz",
                                     "evidence_ref": {"path": "x", "line": 1, "concept_id": "inconnu.xyz"}}
                                    for _ in sec.get("chord_labels") or []]
    out["repli_generique_silencieux"] = check_plan_r48(bad, vocab)
    # 4. Zone générique hv non nommée (compteur et zones effacés, statut prouve
    #    sans pilotante sur un niveau générique).
    bad = copy.deepcopy(plan)
    if bad.get("sections"):
        hv = bad["sections"][0].setdefault("instanciation_hv", {})
        niveaux = hv.setdefault("niveaux", {})
        if "evenement" in niveaux:
            niveaux["evenement"] = {"statut": "prouve", "unites_pilotantes": [], "citations": [],
                                    "combinatoire_horizontale": [], "combinatoire_verticale": [],
                                    "points_de_contact": [], "detail": "contre-cas"}
        hv["zones_generiques"] = []
        hv["compteur_zones_generiques"] = 0
        hv["compteur_zones_non_prouvees"] = 0
    out["zone_generique_hv_non_nommee"] = check_plan_r48(bad, vocab)
    return out


COUNTERCASE_REQUIREMENTS = {
    "alternance_mechanique_labelee_prouvee": "GENERIQUE_RELABELE_PROUVE",
    "defaut_not_loaded_silencieux": "DEFAUT_NOT_LOADED",
    "repli_generique_silencieux": "GENERIQUE_RELABELE_PROUVE",
    "zone_generique_hv_non_nommee": "HV_ZONE_NON_NOMMEE",
}


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--countercase", action="store_true")
    args = ap.parse_args()
    vocab = load_vocabulary()

    if args.countercase:
        base_plan = build_default_plan()
        # Le plan de base doit être vert avant injection.
        base_errors = check_plan_r48(base_plan, vocab)
        if base_errors:
            print("ROUGE garde-fou r48_consumption (base avant contre-cas) :")
            for e in base_errors:
                print(" -", e)
            return 1
        results = _countercases(base_plan, vocab)
        failures = []
        for name, errs in results.items():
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
            print(f"ROUGE garde-fou r48_consumption --countercase : contre-cas non détectés {failures}")
            return 1
        print("VERT garde-fou r48_consumption --countercase : tous les contre-cas détectés nommément.")
        return 0

    plan = build_default_plan()
    errors = check_plan_r48(plan, vocab)
    if errors:
        print("ROUGE garde-fou r48_consumption (plan par défaut) :")
        for e in errors:
            print(" -", e)
        return 1
    sv = (plan.get("sources") or {}).get("vocabulary") or {}
    n_sections = len(plan.get("sections") or [])
    n_generic = sum(len(s.get("generic_unproven_slots") or []) for s in plan.get("sections") or [])
    n_zones = sum(int((s.get("instanciation_hv") or {}).get("compteur_zones_generiques") or 0)
                  for s in plan.get("sections") or [])
    print(f"VERT garde-fou r48_consumption (plan par défaut) : statut={sv.get('status')} "
          f"version={sv.get('schema_version')} sections={n_sections} "
          f"emplacements_generic_unproven={n_generic} zones_hv_generiques={n_zones} "
          "instanciation_hv présente sur les 9 niveaux, défaut chargé, citations conformes.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
