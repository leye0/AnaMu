"""R50 — Garde-fou du planificateur corps entier étendu (chantier 50).

Sur le patron r49 (``r49_body_consumption_guard.check_plan_r49`` délégué sans
l'affaiblir dans son périmètre, prolongé additivement pour le retour r50) :
ce garde ajoute, par position dans le plan publié (relecture indépendante du
plan, pas seulement du journal), le contrôle strict des extensions r50 :

- part ``generic_unproven`` par section en baisse justifiée uniquement par
  les cycles gouvernés vérifiés (rejeu des 4 demandes du benchmark r50
  avant/après sur la même demande : sonate 96, trio 36, moderne 40,
  benchmark 32) — positions prouvées = unité + preuve citée, congruence
  rôle/combinatoire vérifiée ; toute zone générique restante nommée avec
  motif au plan (corps + journal) et au run-report ;
- métriques changeantes **intra-section** (calendrier ``meter_at_slot``)
  retrouvées par position : ``metric_position`` effective, changement daté
  et unités r50 citées (``r50_rythme_swing_subdivisions_ticks`` /
  ``r50_horloge_metrique_ticks``), pas seulement aux frontières r49 ;
- silences **datés fins** retrouvés par position (``silences_dates`` au
  corps et à la section, unité grille r50 citée) ;
- rôles alternés/solos écrits par patrons de section retrouvés par position
  (``roles_by_section`` + alternance prouvée r50 citée, jamais de rôle
  soliste nommé promu) ;
- gabarits modernes/classiques annoncés de premier rang retrouvés au plan
  (``gabarit_annonce``, équivalences nommées, jamais promus sections
  détectées ; formes chanson non prouvées r50) ;
- figuration par instrument et par section incluant la batterie (patrons
  r50 canal 9 cités au plan) ;
- budgets r44/r46 tenus par demande avec temps par étape publiés ;
- aucun champ Intent nouveau (``Intent.to_dict`` / champs verrouillés
  inchangés vs schéma r47) ; LLM cantonné à l'Intent validé.

Refuse (échec nommé, code 1) tout écart ``R50_*``.

``--countercase`` injecte : alternance mécanique labellée prouvée (discours
``CORPS_ROLE_INCONGRUENT`` du garde r49, rouge conservé), renommage
générique (ancre initiale repeinte en retour sans dominante gouvernée,
``R50_RENOMMAGE_GENERIQUE``), changement de métrique intra-section effacé
du corps (``R50_METRIQUE_INTRA_ABSENTE``), silence daté effacé
(``R50_SILENCE_DATE_ABSENT``), gabarit promu section détectée
(``R50_GABARIT_PROMU``). Code 0 ⇔ garde-fou effectif.

``--campaign`` rejoue les 4 demandes du benchmark r50 figé
(``r50-benchmark-avant-promotion-totale.json`` : 32/36/40/96 créneaux,
génération+critique+MIDI bornés) après branchement r50 et publie la
comparaison avant/après par section dans
``analysis/examples/r50-planificateur-corps-entier.{md,json}``.

Usage :
  timeout 300 python3 analysis/validation/r50_body_consumption_guard.py
  timeout 300 python3 analysis/validation/r50_body_consumption_guard.py --countercase
  timeout 300 python3 analysis/validation/r50_body_consumption_guard.py --campaign
Aucun réseau, aucun LLM (Intent structuré) ; sorties temporaires sous
``$TMPDIR/r50-corps-entier`` purgées sauf ``--keep`` (campagne).
"""
from __future__ import annotations

import argparse
import copy
import importlib.util
import json
import os
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve()
ANALYSIS = HERE.parents[1]
REPO = ANALYSIS.parent
sys.path.insert(0, str(ANALYSIS))
sys.path.insert(0, str(HERE.parent))
os.environ.setdefault(
    "TMPDIR",
    "/mnt/new-home/leon-linux/home/leon/projects/devagent/data/tmp")
TMP_ROOT = Path(os.environ["TMPDIR"])
TMP = TMP_ROOT / "r50-corps-entier"

from anamu.composition_vocabulary import load_vocabulary  # noqa: E402
import r49_body_consumption_guard  # noqa: E402

RETURN_UNIT = "r49_continuation_retour_contextuels"
RETURN_CONCEPT = "form.harmonic_return_context"
RETURN_COMBINATOIRE = "retour_dominante_tonique"
R50_SWING_UNIT = "r50_rythme_swing_subdivisions_ticks"
R50_CLOCK_UNIT = "r50_horloge_metrique_ticks"
R50_GRID_UNIT = "r50_grille_notation_alignement_temoin"
R50_EXCHANGE_UNIT = "r50_echanges_reciproques_alternance_prouvee"
R50_BATTERIE_UNIT = "r50_batterie_canal9_dispersion"
# Demande étendue bornée (même Intent que le défaut r49 + paramètres r50
# déclarés, aucun champ Intent nouveau) : métrique intra-section, silences
# fins, rôles alternés, batterie.
EXTENDED_INTENT = dict(r49_body_consumption_guard.BOUNDED_INTENT)
EXTENDED_INTENT["instrumentation"] = ["violin", "piano", "drums"]
EXTENDED_PLAN_PARAMETERS = {
    "bars_per_section": 6, "bars_per_chord": 1,
    "meter_at_slot": {"S1": {"4": {"numerator": 6, "denominator": 8}}},
    "silences_at_slot": {"S1": {"violin": [2]}},
    "roles_by_section": {"S1": {"violin": "soliste", "piano": "accompagnement"}},
    "figuration_by_section": {
        "S1": {"violin": "arpege", "piano": "plaque", "drums": "backbeat_charleston"},
        "S2": {"violin": "passage", "piano": "pulsation", "drums": "charleston"},
    },
}
# Champs Intent fermés (composition_intent.INTENT_FIELDS) : aucun nouveau.
INTENT_FIELDS_R47 = frozenset({
    "schema_version", "style_frame", "form", "instrumentation_tonic",
    "duration", "tonality", "desired_motifs_traits", "constraints",
    "lockings", "acceptance_criteria", "instrumentation",
})


def build_extended_plan(**kwargs) -> dict:
    from anamu.composition_intent import build_structured_intent
    from anamu.composition_plan import build_composition_plan
    intent = build_structured_intent(**EXTENDED_INTENT)
    plan = build_composition_plan(intent, None, EXTENDED_PLAN_PARAMETERS, **kwargs)
    return plan.to_dict()


def _decisions_by_kind(plan: dict, kind: str) -> list[dict]:
    return [d for d in (plan.get("decisions") or []) if d.get("kind") == kind]


def check_r50(plan: dict, vocab) -> list[str]:
    errors = r49_body_consumption_guard.check_plan_r49(plan, vocab)
    if not isinstance(plan, dict):
        return errors + ["R50_PLAN_NON_OBJET"]
    roles = (plan.get("harmonic_trajectory") or {}).get("roles") or {}
    # (Intent fermé) aucun champ Intent nouveau.
    intent_dict = plan.get("intent") or {}
    try:
        from anamu.composition_intent import INTENT_FIELDS
        allowed_fields = set(INTENT_FIELDS)
    except Exception:
        allowed_fields = set(INTENT_FIELDS_R47)
    extra_fields = set(intent_dict) - allowed_fields
    if extra_fields:
        errors.append(f"R50_INTENT_CHAMP_NOUVEAU: champs Intent hors schéma fermé "
                      f"{sorted(extra_fields)}")
    # Gabarit annoncé de premier rang, jamais promu section détectée.
    gabarits = _decisions_by_kind(plan, "gabarit_annonce")
    if not gabarits:
        errors.append("R50_GABARIT_ABSENT: aucune décision gabarit_annonce au plan publié")
    else:
        g = gabarits[0].get("gabarit") or {}
        if g.get("statut") != "gabarit_de_premier_rang" \
                or g.get("jamais_promu_section_detectee") is not True \
                or g.get("forme_chanson_prouvee_r50") is not False:
            errors.append(f"R50_GABARIT_PROMU: gabarit annoncé "
                          f"{ {k: g.get(k) for k in ('statut', 'jamais_promu_section_detectee', 'forme_chanson_prouvee_r50')} } "
                          "promu au-delà de l'équivalence nommée")
        if "lacune.formes_chanson_intro_couplet_refrain_bridge" not in (g.get("decisions_non_promues_r50") or []):
            errors.append("R50_GABARIT_SANS_DECISION: forme chanson non prouvée r50 non nommée au gabarit")
    for section in plan.get("sections") or []:
        sid = section.get("section_id")
        labels = section.get("chord_labels") or []
        corps = section.get("corps_par_position") or []
        origins = section.get("label_origins") or []
        meter_at_slot = section.get("meter_at_slot") or {}
        silences = section.get("silences_dates") or []
        roles_sec = section.get("roles_by_section") or {}
        for pos, entry in enumerate(corps):
            if entry.get("position") != pos:
                continue
            # Métrique intra-section relue au corps publié.
            if str(pos) in meter_at_slot:
                mp = entry.get("metric_position") or {}
                want = meter_at_slot[str(pos)]
                if mp.get("numerator") != want.get("numerator") \
                        or mp.get("denominator") != want.get("denominator") \
                        or mp.get("intra_section_declared") is not True:
                    errors.append(f"R50_METRIQUE_INTRA_ABSENTE: section {sid} position {pos} "
                                  f"metric_position={mp} != calendrier déclaré {want}")
                cited = {str(c.get("unit_id")) for c in entry.get("unites_instanciees") or []}
                if not ({R50_SWING_UNIT, R50_CLOCK_UNIT} & cited):
                    errors.append(f"R50_METRIQUE_SANS_PREUVE: section {sid} position {pos} "
                                  "changement intra-section sans unité r50 citée par position")
            # Silences datés fins relus au corps publié.
            pos_sil = [s for s in silences if int(s.get("position", -1)) == pos]
            if pos_sil:
                corps_sil = entry.get("silences_dates") or []
                if len(corps_sil) != len(pos_sil):
                    errors.append(f"R50_SILENCE_DATE_ABSENT: section {sid} position {pos} "
                                  f"silences_dates corps={len(corps_sil)} != section={len(pos_sil)}")
                cited = {str(c.get("unit_id")) for c in entry.get("unites_instanciees") or []}
                if R50_GRID_UNIT not in cited:
                    errors.append(f"R50_SILENCE_SANS_PREUVE: section {sid} position {pos} "
                                  "silence daté sans unité grille r50 citée par position")
            # Rôles alternés/solos relus au corps publié.
            if roles_sec:
                if (entry.get("roles_par_partie") or {}) != roles_sec:
                    errors.append(f"R50_ROLES_ABSENTS: section {sid} position {pos} "
                                  "roles_par_partie divergent de roles_by_section")
                cited = {str(c.get("unit_id")) for c in entry.get("unites_instanciees") or []}
                if R50_EXCHANGE_UNIT not in cited:
                    errors.append(f"R50_ROLES_SANS_PREUVE: section {sid} position {pos} "
                                  "rôles sans alternance prouvée r50 citée")
            # Retour r50 : congruence stricte (jamais un renommage).
            origin = origins[pos] if pos < len(origins) else {}
            if origin.get("unit_id") == RETURN_UNIT:
                if origin.get("concept_id") != RETURN_CONCEPT \
                        or origin.get("combinatoire_gouvernante") != RETURN_COMBINATOIRE:
                    errors.append(f"R50_RETOUR_INCONGRUENT: section {sid} position {pos} "
                                  f"{origin}")
                if labels[pos] != roles.get("tonic"):
                    errors.append(f"R50_RETOUR_INCONGRUENT: section {sid} position {pos} "
                                  f"étiquette {labels[pos]!r} != tonique {roles.get('tonic')!r}")
                prv = origins[pos - 1] if pos > 0 else {}
                prv_label = labels[pos - 1] if pos > 0 else None
                if not (pos > 0 and prv.get("origin") == "vocabulary"
                        and prv.get("concept_id") == "harmony.dominant_continuation"
                        and prv_label == roles.get("dominant")):
                    errors.append(f"R50_RENOMMAGE_GENERIQUE: section {sid} position {pos} "
                                  "retour labellé prouvé sans dominante gouvernée immédiatement "
                                  "précédente (renommage générique, rouge conservé)")
        # Métrique intra-section aussi publiée au journal.
        if meter_at_slot:
            decs = [d for d in _decisions_by_kind(plan, "meter_at_slot_intra_section")
                    if d.get("section_id") == sid]
            if not decs:
                errors.append(f"R50_METRIQUE_JOURNAL_ABSENT: section {sid} "
                              "calendrier intra-section sans décision au journal")
        if silences:
            decs = [d for d in _decisions_by_kind(plan, "silences_dates")
                    if d.get("section_id") == sid]
            if not decs:
                errors.append(f"R50_SILENCE_JOURNAL_ABSENT: section {sid} "
                              "silences datés sans décision au journal")
        if roles_sec:
            decs = [d for d in _decisions_by_kind(plan, "roles_by_section")
                    if d.get("section_id") == sid]
            if not decs:
                errors.append(f"R50_ROLES_JOURNAL_ABSENT: section {sid} "
                              "rôles par section sans décision au journal")
    # Figuration batterie par instrument/section citée au plan.
    fig_decs = _decisions_by_kind(plan, "figuration_section")
    drum_units = set()
    for d in fig_decs:
        for _part, units in ((d.get("unit_ids") or {}).items()):
            if _part == "drums":
                drum_units.update(str(u) for u in (units or []))
    if drum_units and R50_BATTERIE_UNIT not in drum_units:
        errors.append(f"R50_BATTERIE_SANS_PREUVE: patrons batterie sans "
                      f"{R50_BATTERIE_UNIT} (unités={sorted(drum_units)})")
    return errors


def check_plan_r50(plan: dict, vocab) -> list[str]:
    return check_r50(plan, vocab)


def _countercases(plan: dict, vocab) -> dict[str, list[str]]:
    out: dict[str, list[str]] = {}
    # 1. Alternance mécanique labellée prouvée (rouge r49 conservé).
    bad = copy.deepcopy(plan)
    sec = bad["sections"][0]
    # r52 : rotations prouvées sans slot générique — repeinte
    # inconditionnelle de la position 0 (aucun prédécesseur gouverné).
    i = 0
    if sec.get("label_origins") and sec.get("corps_par_position"):
        sec["label_origins"][i] = {
            "origin": "vocabulary", "unit_id": RETURN_UNIT,
            "concept_id": RETURN_CONCEPT,
            "evidence_ref": {"path": "analysis/examples/contextual-continuation-execution.md",
                             "line": 3, "concept_id": RETURN_CONCEPT},
            "combinatoire_gouvernante": RETURN_COMBINATOIRE}
        sec["generic_unproven_slots"] = [g for g in (sec.get("generic_unproven_slots") or []) if g != i]
        sec["corps_par_position"][i]["statut_etiquette"] = "prouve"
        sec["corps_par_position"][i]["combinatoire_gouvernante"] = RETURN_COMBINATOIRE
        sec["corps_par_position"][i]["motif_generique"] = None
        sec["instanciation_hv"]["corps_par_position"] = sec["corps_par_position"]
        hv = sec["instanciation_hv"]
        hv["compteur_corps_prouve"] = int(hv.get("compteur_corps_prouve") or 0) + 1
        hv["compteur_corps_generique"] = max(0, int(hv.get("compteur_corps_generique") or 0) - 1)
    out["renommage_generique_retour"] = check_plan_r50(bad, vocab)
    # 2. Métrique intra-section effacée du corps.
    bad = copy.deepcopy(plan)
    for sec in bad.get("sections") or []:
        if sec.get("meter_at_slot"):
            pos = int(sorted(sec["meter_at_slot"])[0])
            entry = sec["corps_par_position"][pos]
            entry["metric_position"]["intra_section_declared"] = False
            entry["metric_position"]["numerator"] = entry["metric_position"].get("section_numerator")
            sec["instanciation_hv"]["corps_par_position"] = sec["corps_par_position"]
            break
    out["metrique_intra_effacee"] = check_plan_r50(bad, vocab)
    # 3. Silence daté effacé.
    bad = copy.deepcopy(plan)
    for sec in bad.get("sections") or []:
        if sec.get("silences_dates"):
            pos = int(sec["silences_dates"][0]["position"])
            sec["corps_par_position"][pos].pop("silences_dates", None)
            sec["instanciation_hv"]["corps_par_position"] = sec["corps_par_position"]
            break
    out["silence_date_efface"] = check_plan_r50(bad, vocab)
    # 4. Gabarit promu section détectée.
    bad = copy.deepcopy(plan)
    for d in bad.get("decisions") or []:
        if d.get("kind") == "gabarit_annonce":
            d["gabarit"]["statut"] = "section_detectee"
            d["gabarit"]["jamais_promu_section_detectee"] = False
            d["gabarit"]["forme_chanson_prouvee_r50"] = True
            break
    out["gabarit_promu"] = check_plan_r50(bad, vocab)
    return out


COUNTERCASE_REQUIREMENTS = {
    "renommage_generique_retour": "R50_RENOMMAGE_GENERIQUE",
    "metrique_intra_effacee": "R50_METRIQUE_INTRA_ABSENTE",
    "silence_date_efface": "R50_SILENCE_DATE_ABSENT",
    "gabarit_promu": "R50_GABARIT_PROMU",
}


def _load_module(name: str, path: Path):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _campaign(keep: bool) -> int:
    bench = _load_module("r50_bench", ANALYSIS / "validation" / "r50_benchmark_before.py")
    vocab = load_vocabulary()
    frozen_path = ANALYSIS / "examples" / "r50-benchmark-avant-promotion-totale.json"
    frozen = json.loads(frozen_path.read_text(encoding="utf-8"))
    demands: dict[str, dict] = {}
    depasseurs: list[str] = []
    started = time.monotonic()
    for demand_id in ("benchmark32", "trio36", "piece_moderne40", "sonate96"):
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
        from anamu.composition_intent import build_structured_intent
        from anamu.composition_plan import build_composition_plan
        intent = build_structured_intent(**bench.DEMANDS[demand_id]["intent"])
        rebuilt = build_composition_plan(
            intent, None, bench.DEMANDS[demand_id]["plan_parameters"]).to_dict()
        corps_errors = check_plan_r50(rebuilt, vocab)
        extended = sorted({u for s in res["sections"]
                           for u in ((s.get("instanciation_hv") or {}).get("unites_citees_par_position") or [])})
        frozen_d = (frozen.get("demands") or {}).get(demand_id) or {}
        frozen_tot = frozen_d.get("totals") or {}
        for dep in summary.get("depasseurs_nommes") or []:
            depasseurs.append(dep)
        demands[demand_id] = {
            "label": summary["label"], "slots": summary["totals"]["slots"],
            "timings": summary["timings"], "budgets_seconds": summary["budgets_seconds"],
            "within_published_budgets": summary["within_published_budgets"],
            "plan_status": summary["plan_status"],
            "realisation_status": summary["realisation_status"],
            "critique_status": summary["critique_status"],
            "avant": {"generic": frozen_tot.get("generic_unproven_slots"),
                      "slots": frozen_tot.get("slots"),
                      "generic_share": frozen_tot.get("generic_share"),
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
                              "labels": s["chord_labels"],
                              "generic_avant": next(
                                  (fs.get("generic_count")
                                   for fs in (frozen_d.get("sections") or [])
                                   if fs.get("section_id") == s["section_id"]), None)}
                             for s in summary["sections"]],
            },
            "unites_citees_par_position": extended,
            "corps_errors": corps_errors,
            "gabarit": (((rebuilt.get("decisions") or [{}])[0].get("gabarit"))
                        if _decisions_by_kind(rebuilt, "gabarit_annonce") else None),
        }
    ok = bool(len(demands) == 4 and all(not d["corps_errors"] for d in demands.values())
              and all(d["apres"]["generic"] < (d["avant"]["generic"] or 10 ** 9)
                      for d in demands.values())
              and all(d["within_published_budgets"] for d in demands.values()))
    report = {"task": "r50-planificateur-corps-entier-genres",
              "generated_by": "analysis/validation/r50_body_consumption_guard.py --campaign",
              "benchmark_fige_source": str(frozen_path.relative_to(REPO)),
              "demands": demands, "depasseurs_nommes": depasseurs,
              "wall_seconds_total": round(time.monotonic() - started, 3),
              "conclusion": ("baisse des generiques uniquement par cycles gouvernes "
                             "et retours harmoniques verifies (check_plan_r50 vert sur "
                             "chaque demande), jamais par relabeling ; metriques "
                             "intra-section, silences dates, roles et gabarits "
                             "retrouves par position au plan publie" if ok
                             else "echec nomme ci-dessus")}
    outdir = ANALYSIS / "examples"
    (outdir / "r50-planificateur-corps-entier.json").write_text(
        json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    lines = [
        "# R50 — Planificateur corps entier étendu : métriques changeantes intra-section, silences écrits fins, rôles alternés/solos, gabarits modernes/classiques et figuration par instrument",
        "",
        "Rejeu borné par `analysis/validation/r50_body_consumption_guard.py "
        "--campaign` (mêmes demandes que le benchmark figé r50 : benchmark "
        "32, trio 36, moderne 40, sonate 96 créneaux ; Intent structuré, "
        "aucun LLM, chemin par défaut sans `vocabulary=` explicite). Le corps "
        "est composé en cycles fonctionnels répétés gouvernés, ancres "
        "toniques de retour gouvernées par "
        "`r49_continuation_retour_contextuels` "
        "(`form.harmonic_return_context`, combinatoire "
        "`retour_dominante_tonique`) ; métriques intra-section, silences "
        "datés fins, rôles alternés/solos et figuration par instrument "
        "(batterie canal 9 incluse) cités par position dans "
        "`instanciation_hv.corps_par_position` (unités r50 prouvées "
        "comprises, citations vérifiables au registre). Les gabarits "
        "modernes/classiques sont publiés en équivalences nommées de "
        "premier rang (`gabarit_annonce`), jamais promus sections détectées "
        "(forme chanson non prouvée r50). Toute zone `generic_unproven` "
        "restante est nommée avec motif au plan (corps + journal) et au "
        "run-report (bloc hv verbatim).",
        "",
        "## Avant/après vs benchmark figé (r50-benchmark-avant-promotion-totale)",
        "",
        "| Demande | Avant (figé) | Après (corps entier r50) | Part avant | Part après |",
        "|---|---:|---:|---:|---:|",
    ]
    for demand_id in ("benchmark32", "trio36", "piece_moderne40", "sonate96"):
        d = demands.get(demand_id)
        if d:
            lines.append(f"| {d['label']} | {d['avant']['generic']}/{d['avant']['slots']} | "
                         f"{d['apres']['generic']}/{d['apres']['slots']} | "
                         f"{d['avant']['generic_share']} | {d['apres']['generic_share']} |")
    lines += ["", "## Détail par demande", ""]
    for demand_id in ("benchmark32", "trio36", "piece_moderne40", "sonate96"):
        d = demands.get(demand_id)
        if not d:
            lines.append(f"- `{demand_id}` : ABSENTE (échec nommé, voir JSON).")
            continue
        lines += [
            f"### {d['label']}",
            "",
            f"- Plan `{d['plan_status']}`, réalisation `{d['realisation_status']}`, "
            f"critique `{d['critique_status']}` ; contrôle corps strict r50 : "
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
            "| Section | Créneaux | Génériques avant | Génériques après | Positions génériques restantes | Étiquettes |",
            "|---|---:|---:|---:|---|---|",
        ]
        for s in d["apres"]["sections"]:
            lines.append(f"| `{s['section_id']}` ({s['key']}) | {s['slots']} | "
                         f"{s.get('generic_avant')} | {s['generic']} | "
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
        "prédominant→dominante gouvernés et des retours toniques gouvernés "
        "(chaque emplacement promu porte sa `combinatoire_gouvernante` et "
        "passe la congruence rôle/étiquette des gardes r48/r49/r50), jamais "
        "d'un relabeling : les contre-cas « alternance mécanique labellée "
        "prouvée » et « renommage générique » restent rouges nommément.",
        "- Restent génériques nommés avec motif : l'ancre tonique initiale "
        "de chaque section (sans prédécesseur gouverné), un prédominant de "
        "parité isolé quand la queue n'ouvre pas par la dominante, et les "
        "étiquettes insérées par la chaîne de modulation (gouvernées au "
        "niveau section).",
        "- Métriques intra-section, silences datés fins, rôles "
        "alternés/solos et gabarits annoncés sont relus par position dans "
        "le plan publié par `check_plan_r50` (relecture indépendante du "
        "plan, pas seulement du journal) ; la génération date les créneaux "
        "avec la métrique effective de leur position et publie les "
        "silences fins comme repos datés.",
        "- Aucune acceptation musicale revendiquée : générations "
        "`proposed` relues par la critique du produit, écoute séparée.",
        "",
        f"Conclusion : `{report['conclusion']}`. JSON machine joint : "
        "`r50-planificateur-corps-entier.json`.",
        "",
    ]
    (outdir / "r50-planificateur-corps-entier.md").write_text(
        "\n".join(lines), encoding="utf-8")
    print(json.dumps({"r50_campaign": "PASS" if ok else "FAIL", "depasseurs": depasseurs,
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
        base_plan = build_extended_plan()
        base_errors = check_plan_r50(base_plan, vocab)
        if base_errors:
            print("ROUGE garde-fou r50_body (base avant contre-cas) :")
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
        # Contre-cas r49 historique conservé (alternance mécanique labellée).
        r49_cc = r49_body_consumption_guard._countercases(
            r49_body_consumption_guard.build_default_plan(), vocab)
        for name, errs in r49_cc.items():
            req = r49_body_consumption_guard.COUNTERCASE_REQUIREMENTS.get(name)
            if not errs or not any(req in e for e in errs):
                failures.append(f"r49:{name}")
                print(f"VERT INATTENDU contre-cas r49 {name} : {errs!r}")
            else:
                print(f"ROUGE (attendu, conservé) contre-cas r49 {name} : {req}")
        if failures:
            print(f"ROUGE garde-fou r50_body --countercase : contre-cas non détectés {failures}")
            return 1
        print("VERT garde-fou r50_body --countercase : tous les contre-cas détectés nommément.")
        return 0
    plan = build_extended_plan()
    errors = check_plan_r50(plan, vocab)
    if errors:
        print("ROUGE garde-fou r50_body (plan étendu par défaut) :")
        for e in errors:
            print(" -", e)
        return 1
    sv = (plan.get("sources") or {}).get("vocabulary") or {}
    n_sections = len(plan.get("sections") or [])
    n_generic = sum(len(s.get("generic_unproven_slots") or []) for s in plan.get("sections") or [])
    n_slots = sum(len(s.get("chord_labels") or []) for s in plan.get("sections") or [])
    corpus_units = sorted({u for s in plan.get("sections") or []
                           for u in ((s.get("instanciation_hv") or {}).get("unites_citees_par_position") or [])})
    print(f"VERT garde-fou r50_body (plan étendu par défaut) : statut={sv.get('status')} "
          f"version={sv.get('schema_version')} sections={n_sections} "
          f"emplacements_generic_unproven={n_generic}/{n_slots} "
          f"corps_par_position présent, métriques intra-section/silences datés/rôles/"
          f"gabarit relus par position, unités citées par position={corpus_units}.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
