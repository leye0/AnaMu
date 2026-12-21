"""Porte unique r50 — garde-fous mesurables de promotion totale (chantier 50).

Rejoue dans UNE commande bornée les gardes r44/r46/r47/r48/r49/r50 sans
desserrer leurs critères (imports de leurs ``check()`` + sous-processus
bornés pour les gardes à sortie processus), et verrouille :

(a) couverture 424 fermée : zéro document sans couverture nommée, 8
    familles restantes des familles, headings exacts relus dans les fiches
    (garde ``r50_couverture_guard.check`` importé, non réécrit) ;
    (b) promotion sur preuve uniquement : toute unité ``promotion_r50`` exige
    une entrée ``prouve`` des registres r50 avec preuve concordante
    (détecteur v1 du registre du concept + path/line d'analyse) ; un
    analogue promu (détecteur hors registre du concept) est rouge ;
    un concept ``grandfather`` non rejugé nommément est rouge ; les
    promotions nettes r50 ne sont jamais des rejugées, les concepts déjà
    promus avant r50 portés en unité r50 restent des relectures (pas des
    promotions), et la liste extension-r50 des rejugés promus sur preuve
    r50 est fermée et exacte — partitionnée en rejugés non portés avant
    r50 (promotions effectives) et rejugés déjà promus (relectures) ;
(c) consommation corps entier par défaut : plan étendu r50 relu par
    ``r50_body_consumption_guard.check_plan_r50`` (lui-même délégant au
    garde r49 sans l'affaiblir), toute zone ``generic_unproven`` nommée
    avec motif, et les 4 demandes du benchmark r50 rejouées en
    sous-processus séquentiels timeoutés — baisse des génériques
    seulement par les cycles/retours gouvernés vérifiés, jamais par
    renommage (contre-cas du garde r50_body conservé) ;
(d) conversion MIDI réelle : le MIDI publié de la demande benchmark32 est
    converti par le moteur réel (Timidity) ; programmes GM et canal 9
    relus au rapport de rendu, sha256 du MIDI d'entrée du mix == fichier
    publié ; moteur absent = échec nommé, jamais de repli silencieux ;
(e) mécanisme percussions : canal 9 alloué seulement aux parties batterie
    déclarées (allocation relue + génération réelle violon/piano/drums
    exportée type 1 relue), ``declared_part_without_line`` conservé pour
    une partie mélodique déclarée sans ligne, absent pour la batterie.

Budgets temps/coût par étape verrouillés sur les benchmarks publiés :
budgets r44/r46 (``anamu.composition_product._time_budgets_public`` :
symbolique par paliers 2/5/5/16 s, plan 10 s, critique 30 s) rejoués sur
les 4 demandes, budgets r50 publiés (timeouts workers 60/60/60/120 s,
enveloppe totale 600 s de la validation, sommes des
``temps_etapes_secondes`` des registres ≤ 300 s). Tout dépassement fait
échouer la porte avec sa mesure, jamais absorbé. Les étapes sans budget
publié séparé (intent, exports, gardes unitaires) sont mesurées et
publiées sans imputation.

Usage :
  timeout 600 python3 analysis/validation/r50_promotion_guard.py
  timeout 600 python3 analysis/validation/r50_promotion_guard.py --countercase

``--countercase`` : après base verte rejouée, injecte en mémoire huit
contre-cas nommés (heading inventé, promotion sans preuve r50, analogue
promu par analogie de détecteur, grandfather non rejugé, générique
renommé en retour, canal 9 mélodique, WAV sans sha MIDI concordant,
dépassement de budget) et exige le rouge nommé pour chacun (code 0 ssi
tous détectés, patron des gardes r47–r50). Temporaires sous ``$TMPDIR``
(defaut ``/mnt/new-home/leon-linux/home/leon/projects/devagent/data/tmp``),
purgés en fin de run ; aucun artefact promu dans le dépôt, aucun réseau,
aucun LLM (Intent structuré).
"""
from __future__ import annotations

import copy
import csv
import hashlib
import importlib.util
import io
import json
import os
import shutil
import subprocess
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
TMP = TMP_ROOT / "r50-promotion-guard"

import anamu.application  # noqa: E402,F401

import mido  # noqa: E402

from anamu.composition_product import _time_budgets_public  # noqa: E402
from anamu.composition_vocabulary import load_vocabulary  # noqa: E402
from anamu.rendering import render_midi_stems  # noqa: E402

import r48_promotion_guard  # noqa: E402
import r49_vocabulary_guard  # noqa: E402
import r50_body_consumption_guard  # noqa: E402
import r50_couverture_guard  # noqa: E402
import r50_vocabulary_guard  # noqa: E402

DEMAND_IDS = ("benchmark32", "trio36", "piece_moderne40", "sonate96")
# Budgets d'étape de la porte elle-même, bornés par les enveloppes
# publiées : validation totale 600 s (spec), gardes rejouées sous
# timeouts 120 s publiés du benchmark r50, workers 60/60/60/120 s.
TOTAL_BUDGET_SECONDS = 600.0
STAGE_BUDGETS = {
    "a_couverture": 120.0,
    "b_promotion": 120.0,
    "c_corps": 300.0,
    "d_conversion": 120.0,
    "e_percussion": 120.0,
    "gardes_rejouees": 300.0,
}
# Gardes rejouées en sous-processus bornés (sortie processus = contrat),
# chacune sous son timeout publié/borné ; aucune n'écrit dans le dépôt en
# mode normal (vérifié sur le dépôt livré : seuls les benchmarks
# régénérants r44/r46_* et r47_replay_sections écrivent leurs synthèses,
# exclus ici — leurs budgets publiés sont en revanche verrouillés §budgets).
GUARD_SUBPROCESSES = [
    ("r47_plan_guard", ANALYSIS / "validation" / "r47_plan_guard.py", 120.0),
    ("r47_vocabulary_guard", ANALYSIS / "validation" / "r47_vocabulary_guard.py", 120.0),
    ("r48_promotion_guard", ANALYSIS / "validation" / "r48_promotion_guard.py", 120.0),
    ("r48_consumption_guard", ANALYSIS / "validation" / "r48_consumption_guard.py", 120.0),
    ("r49_couverture_guard", ANALYSIS / "validation" / "r49_couverture_guard.py", 120.0),
    ("r49_concept_proofs_guard", ANALYSIS / "validation" / "r49_concept_proofs_guard.py", 120.0),
    ("r49_vocabulary_guard", ANALYSIS / "validation" / "r49_vocabulary_guard.py", 120.0),
    ("r49_body_consumption_guard", ANALYSIS / "validation" / "r49_body_consumption_guard.py", 120.0),
    ("r50_couverture_guard", ANALYSIS / "validation" / "r50_couverture_guard.py", 120.0),
    ("r50_rythme_percussion_proofs_guard",
     ANALYSIS / "validation" / "r50_rythme_percussion_proofs_guard.py", 120.0),
    ("r50_genres_proofs_guard", ANALYSIS / "validation" / "r50_genres_proofs_guard.py", 120.0),
    ("r50_vocabulary_guard", ANALYSIS / "validation" / "r50_vocabulary_guard.py", 120.0),
    ("r50_body_consumption_guard", ANALYSIS / "validation" / "r50_body_consumption_guard.py", 120.0),
    ("r50_percussion_guard", ANALYSIS / "validation" / "r50_percussion_guard.py", 120.0),
    ("r46_midi_conversion_guard", ANALYSIS / "validation" / "r46_midi_conversion_guard.py", 120.0),
]


def _load_module(name: str, path: Path):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _budget_exceeded(label: str, measured: float, budget: float) -> str:
    return (f"BUDGET_DEPASSE: {label} mesure={measured:.3f}s > budget publié "
            f"{budget:g}s (dépassement={measured - budget:.3f}s, jamais absorbé)")


def _symbolic_budget(slots: int) -> float | None:
    tb = _time_budgets_public(slots)["symbolic"]
    return tb.get("published_budget_seconds")


def check_worker_budgets(summaries: dict) -> list[str]:
    """Budgets r44/r46 publiés rejoués sur les 4 demandes (mesures nommées)."""
    errors: list[str] = []
    plan_budget = float(_time_budgets_public()["plan_seconds"])
    critique_budget = float(_time_budgets_public()["critique_seconds"])
    for demand_id in DEMAND_IDS:
        s = summaries.get(demand_id)
        if not s:
            errors.append(f"WORKER_ABSENT: {demand_id} (demande non rejouée)")
            continue
        timings = s.get("timings") or {}
        slots = int((s.get("totals") or {}).get("slots") or 0)
        budgets = {"plan_seconds": plan_budget,
                   "symbolic_seconds": _symbolic_budget(slots),
                   "critique_seconds": critique_budget}
        for step, budget in budgets.items():
            value = timings.get(step)
            if budget is not None and value is not None and float(value) > budget:
                errors.append(_budget_exceeded(
                    f"{demand_id}/{step} ({slots} créneaux)", float(value), budget))
        wall = s.get("wall_seconds")
        timeout = s.get("timeout_seconds")
        if wall is not None and timeout is not None and float(wall) > float(timeout):
            errors.append(_budget_exceeded(
                f"{demand_id}/worker_wall", float(wall), float(timeout)))
    return errors


def check_published_budgets(reg_r50r: dict, reg_r50g: dict) -> tuple[list[str], dict]:
    """Budgets r50 publiés des registres (temps d'étapes ≤ enveloppe 300 s)."""
    errors: list[str] = []
    out = {}
    for label, reg in (("r50-concept-proofs", reg_r50r), ("r50-genre-proofs", reg_r50g)):
        temps = reg.get("temps_etapes_secondes") or []
        total = round(sum(float(t.get("secondes") or 0) for t in temps), 3)
        out[label] = {"temps_etapes_secondes": [t.get("secondes") for t in temps],
                      "total_secondes": total, "enveloppe_secondes": 300.0}
        if not temps:
            errors.append(f"TEMPS_R50_NON_PUBLIES: {label}")
        elif total > 300.0:
            errors.append(_budget_exceeded(f"{label}/temps_etapes", total, 300.0))
    return errors, out


# ---------------------------------------------------------------- (a)
def check_a(state: dict) -> tuple[list[str], dict]:
    errors = list(r50_couverture_guard.check(state["cov_data"], state["cov_rows"]))
    counts = state["cov_data"].get("counts") or {}
    docs = state["cov_data"].get("documents") or []
    sans = sum(1 for d in docs
               if d.get("statut_carte") not in ("concept_atteste", "lacune_nommee"))
    if sans:
        errors.append(f"DOCUMENTS_SANS_COUVERTURE: {sans} document(s) sans couverture nommée")
    closed = {
        "documents": counts.get("documents"),
        "identities": counts.get("identities"),
        "documents_sans_couverture": sans,
        "documents_concept_atteste": counts.get("documents_concept_atteste"),
        "documents_lacune_nommee": counts.get("documents_lacune_nommee"),
        "detail_r50_documents_lacune_precisee": counts.get("detail_r50_documents_lacune_precisee"),
        "detail_r50_documents_sans_detail": counts.get("detail_r50_documents_sans_detail"),
        "familles": len(state["cov_data"].get("choice_families") or []),
    }
    return [f"[a] {e}" for e in errors], closed


# ---------------------------------------------------------------- (b)
def _register_entries(reg_r: dict, reg_g: dict) -> dict[str, list[tuple[str, dict]]]:
    out: dict[str, list[tuple[str, dict]]] = {}
    for e in reg_r.get("concepts") or []:
        out.setdefault(e["concept_id"], []).append(
            ("analysis/knowledge/r50-concept-proofs.json", e))
    for e in reg_g.get("concepts") or []:
        out.setdefault(e["concept_id"], []).append(
            ("analysis/knowledge/r50-genre-proofs.json", e))
    return out


def _prouve_union(state: dict) -> set[str]:
    out = set()
    for reg in (state["reg_r49"], state["reg_r50r"], state["reg_r50g"]):
        for e in reg.get("concepts") or []:
            if e.get("classe") == "prouve":
                out.add(e["concept_id"])
    return out


def check_b(state: dict) -> tuple[list[str], dict]:
    vocab, inv = state["vocab"], state["inv"]
    errors: list[str] = []
    errors += r49_vocabulary_guard.check(vocab, state["reg_r49"], inv)
    errors += r50_vocabulary_guard.check(vocab, state["reg_r50r"], state["reg_r50g"], inv)
    errors += r48_promotion_guard.check(vocab, state["decisions"], inv)

    units = vocab.get("units_prouvees") or []
    carried = {c for u in units for c in (u.get("concept_ids") or [])}
    entries = _register_entries(state["reg_r50r"], state["reg_r50g"])
    prev_promoted: set[str] = set()
    for u in units:
        if u.get("promotion_r48") or u.get("promotion_r49"):
            prev_promoted.update(u.get("concept_ids") or [])
    nets: set[str] = set()
    r50_carried: set[str] = set()
    for u in units:
        pr = u.get("promotion_r50")
        if not pr:
            continue
        r50_carried.update(u.get("concept_ids") or [])
        for cid in (pr.get("concepts_promus_nets") or []):
            nets.add(cid)
            if cid in prev_promoted:
                errors.append(f"PROMU_NET_R50_DEJA_PROMU_AVANT: {u.get('id')} -> {cid}")
            if cid not in (u.get("concept_ids") or []):
                errors.append(f"PROMU_NET_R50_HORS_UNITE: {u.get('id')} -> {cid}")
        for cid in u.get("concept_ids") or []:
            prouve = [(path, e) for path, e in entries.get(cid, [])
                      if e.get("classe") == "prouve"]
            if not prouve:
                errors.append(f"PROMU_SANS_PREUVE_R50: {u.get('id')} -> {cid}")
                continue
            if pr.get("registre") not in {path for path, _e in prouve}:
                errors.append(f"REGISTRE_R50_DIVERGENT: {u.get('id')} -> {cid} "
                              f"déclare {pr.get('registre')!r}")
    ext = vocab.get("extension_r50") or {}
    if set(ext.get("concepts_promus_net_r50") or []) != nets:
        errors.append("PROMUS_NETS_R50_EXTENSION_DIVERGENTE: "
                      f"extension={sorted(ext.get('concepts_promus_net_r50') or [])} "
                      f"unités={sorted(nets)}")
    expected_rejuges = r50_carried - nets
    declared_rejuges = set(ext.get("concepts_rejuges_promus_sur_preuve_r50_dans_nouvelles_unites") or [])
    if declared_rejuges != expected_rejuges:
        errors.append("REJUGES_R50_DIVERGENTS: "
                      f"manquants={sorted(expected_rejuges - declared_rejuges)} "
                      f"supplémentaires={sorted(declared_rejuges - expected_rejuges)}")
    # Partition fermée des rejugés : déjà promus avant r50 => relecture en
    # unité r50 (jamais une promotion nouvelle) ; non portés avant => entrée
    # effective en vocabulaire, qui doit quitter le catalogue.
    rejugees_deja_promus = expected_rejuges & prev_promoted
    rejugees_nouveaux = expected_rejuges - prev_promoted
    catalogue_now = {x["concept_id"] for x in
                     vocab.get("catalogue_sans_combinatoire_prouvee_dans_cette_synthese") or []}
    for cid in sorted(rejugees_nouveaux):
        if cid in catalogue_now:
            errors.append(f"REJUGEE_R50_ENCORE_CATALOGUE: {cid}")
    # Grandfather : ensemble fermé, décision nommée, jamais promu en silence.
    gf = {g.get("concept_id"): g for g in (ext.get("grandfather_rejuges") or [])}
    for cid in sorted(r50_vocabulary_guard.GRANDFATHER):
        g = gf.get(cid)
        if g is None or not g.get("decision_r50"):
            errors.append(f"GRANDFATHER_NON_REJUGEE: {cid}")
    # Tout concept porté doit être prouvé (registres) ou grandfather nommé.
    prouve = _prouve_union(state)
    for cid in sorted(carried - prouve - set(r50_vocabulary_guard.GRANDFATHER)):
        errors.append(f"CONCEPT_PORTE_SANS_PREUVE: {cid}")
    # 0 concept prouvé sans unité ni décision nommée.
    sans_unite_ni_decision = []
    for cid in sorted(prouve):
        if cid in carried:
            continue
        codes = []
        for reg in (state["reg_r49"], state["reg_r50r"], state["reg_r50g"]):
            for e in reg.get("concepts") or []:
                if e.get("concept_id") == cid:
                    codes.append(str(e.get("decision_code") or ""))
        if not any(c.startswith("d_") or c.startswith("c_") for c in codes):
            sans_unite_ni_decision.append(cid)
            errors.append(f"PROUVE_SANS_UNITE_NI_DECISION: {cid}")
    closed = {
        "unites_r50": sum(1 for u in units if u.get("promotion_r50")),
        "promus_nets_r50": sorted(nets),
        "rejuges_promus_r50": sorted(expected_rejuges),
        "rejuges_nouveaux_r50": sorted(rejugees_nouveaux),
        "rejuges_deja_promus_relus_r50": sorted(rejugees_deja_promus),
        "prouves_sans_unite_ni_decision": sans_unite_ni_decision,
        "concepts_portes_sans_preuve": sorted(
            carried - prouve - set(r50_vocabulary_guard.GRANDFATHER)),
        "grandfather": sorted(r50_vocabulary_guard.GRANDFATHER),
        "concepts_prouves_union": len(prouve),
        "concepts_portes": len(carried),
    }
    return [f"[b] {e}" for e in errors], closed


# ---------------------------------------------------------------- (c)
def _generic_zones_named(plan: dict, label: str) -> list[str]:
    errors = []
    for section in plan.get("sections") or []:
        corps = section.get("corps_par_position") or []
        for pos in section.get("generic_unproven_slots") or []:
            entry = corps[int(pos)] if int(pos) < len(corps) else {}
            if not entry.get("motif_generique"):
                errors.append(f"ZONE_GENERIQUE_SANS_MOTIF: {label} section "
                              f"{section.get('section_id')} position {pos}")
    return errors


def check_c(state: dict, bench) -> tuple[list[str], dict]:
    vocab = state["vocab_obj"]
    errors: list[str] = []
    published = json.loads(
        (ANALYSIS / "examples" / "r50-planificateur-corps-entier.json").read_text(encoding="utf-8"))
    frozen = json.loads(
        (ANALYSIS / "examples" / "r50-benchmark-avant-promotion-totale.json").read_text(encoding="utf-8"))
    extended = r50_body_consumption_guard.build_extended_plan()
    errors += [f"[c] plan étendu: {e}"
               for e in r50_body_consumption_guard.check_plan_r50(extended, vocab)]
    errors += [f"[c] {e}" for e in _generic_zones_named(extended, "plan_étendu")]
    per_demand = {}
    for demand_id in DEMAND_IDS:
        summary = state["summaries"].get(demand_id)
        if not summary:
            errors.append(f"[c] WORKER_ABSENT: {demand_id}")
            continue
        from anamu.composition_intent import build_structured_intent
        from anamu.composition_plan import build_composition_plan
        intent = build_structured_intent(**bench.DEMANDS[demand_id]["intent"])
        rebuilt = build_composition_plan(
            intent, None, bench.DEMANDS[demand_id]["plan_parameters"]).to_dict()
        errors += [f"[c] {demand_id}: {e}"
                   for e in r50_body_consumption_guard.check_plan_r50(rebuilt, vocab)]
        errors += [f"[c] {e}" for e in _generic_zones_named(rebuilt, demand_id)]
        apres = summary["totals"]
        pub = ((published.get("demands") or {}).get(demand_id) or {}).get("apres") or {}
        avant_pub = ((published.get("demands") or {}).get(demand_id) or {}).get("avant") or {}
        frz = ((frozen.get("demands") or {}).get(demand_id) or {}).get("totals") or {}
        if (apres.get("generic_unproven_slots"), apres.get("slots")) != (
                pub.get("generic"), pub.get("slots")):
            errors.append(f"[c] GENERIC_PUBLIE_DIVERGENT: {demand_id} rejoué "
                          f"{apres.get('generic_unproven_slots')}/{apres.get('slots')} != "
                          f"publié corps entier {pub.get('generic')}/{pub.get('slots')}")
        if pub.get("generic_share") != apres.get("generic_share"):
            errors.append(f"[c] PART_GENERIQUE_PUBLIE_DIVERGENTE: {demand_id} "
                          f"rejoué {apres.get('generic_share')} != publié {pub.get('generic_share')}")
        avant_generic = avant_pub.get("generic", frz.get("generic_unproven_slots"))
        if apres.get("generic_unproven_slots") is None or avant_generic is None \
                or not (apres["generic_unproven_slots"] < avant_generic):
            errors.append(f"[c] BAISSE_GENERIQUES_NON_PROUVEE: {demand_id} "
                          f"après={apres.get('generic_unproven_slots')} avant={avant_generic} "
                          "(baisse seulement par combinatoire gouvernée vérifiée)")
        per_demand[demand_id] = {
            "slots": apres.get("slots"),
            "generic_avant": avant_generic,
            "generic_apres": apres.get("generic_unproven_slots"),
            "generic_share_apres": apres.get("generic_share"),
            "timings": summary.get("timings"),
            "within_published_budgets": summary.get("within_published_budgets"),
        }
    return errors, per_demand


# ---------------------------------------------------------------- (d)
def _tracks_by_name(midi_bytes: bytes):
    mf = mido.MidiFile(file=io.BytesIO(midi_bytes))
    out = {}
    for track in mf.tracks:
        name = next((m.name for m in track if m.type == "track_name"), None)
        pcs = [(int(m.program), int(m.channel)) for m in track if m.type == "program_change"]
        notes = [(int(m.note), int(m.channel)) for m in track
                 if m.type == "note_on" and int(getattr(m, "velocity", 0)) > 0]
        out[str(name)] = {"programmes": pcs, "notes": notes}
    return mf, out


def check_d_pure(report: dict, midi_path: Path) -> list[str]:
    errors: list[str] = []
    if not midi_path.is_file():
        return [f"MIDI_PUBLIE_INTROUVABLE: {midi_path}"]
    midi_sha = hashlib.sha256(midi_path.read_bytes()).hexdigest()
    sha_entree = (report.get("midi_entree") or {}).get("sha256")
    sha_mix = (report.get("mix") or {}).get("sha256_entree_midi")
    if sha_entree != midi_sha:
        errors.append(f"MIDI_SHA_DIVERGENT: midi_entree.sha256={sha_entree!r} != "
                      f"fichier publié {midi_sha[:16]}…")
    if sha_mix != midi_sha:
        errors.append(f"MIDI_SHA_DIVERGENT: mix.sha256_entree_midi={sha_mix!r} != "
                      f"fichier publié {midi_sha[:16]}… (WAV sans MIDI sha concordant)")
    if report.get("statut") != "ok" or not str(report.get("moteur") or "").startswith("midi-reel"):
        errors.append(f"CONVERSION_NON_REELLE: statut={report.get('statut')} "
                      f"moteur={report.get('moteur')!r} motif={report.get('motif_echec')!r}")
    mix = report.get("mix") or {}
    mix_file = mix.get("fichier")
    if not mix_file or not Path(str(mix_file)).is_file() \
            or Path(str(mix_file)).stat().st_size <= 1024:
        errors.append(f"WAV_MIX_ABSENT_OU_VIDE: {mix_file!r}")
    _mf, tracks = _tracks_by_name(midi_path.read_bytes())
    expected_prog = {"violin": 40, "piano": 0}
    for name, track in tracks.items():
        low = name.lower()
        if "drums" in low or "batterie" in low:
            continue
        for prog, ch in track["programmes"]:
            if ch == 9:
                errors.append(f"CANAL9_MELODIQUE: piste {name} programme {prog} canal 9")
        for key, prog_attendu in expected_prog.items():
            if key in low:
                progs = [p for p, _c in track["programmes"]]
                if prog_attendu not in progs:
                    errors.append(f"PROGRAMME_MIDI_DIVERGENT: piste {name} "
                                  f"programmes={track['programmes']} (attendu {prog_attendu})")
    for source, rows in (("pistes", report.get("pistes") or []),
                         ("mix.pistes_relues",
                          (next((c for c in report.get("conversions") or []
                                 if c.get("label") == "mix"), {}) or {}).get(
                                     "pistes_relues_dans_l_entree") or [])):
        for row in rows:
            nom = str(row.get("nom_piste") or "")
            low = nom.lower()
            if "drums" in low or "batterie" in low:
                continue
            if row.get("canal") == 9:
                errors.append(f"CANAL9_MELODIQUE: {source}:{nom} canal 9 au rapport")
            for key, prog_attendu in expected_prog.items():
                if key in low and row.get("programme_gm") != prog_attendu:
                    errors.append(f"PROGRAMME_RAPPORT_DIVERGENT: {source}:{nom} "
                                  f"programme_gm={row.get('programme_gm')!r} != {prog_attendu}")
    return errors


def live_d(state: dict) -> tuple[list[str], dict]:
    bench = state["bench"]
    midi_path = bench.TMP / "benchmark32.mid"
    if not midi_path.is_file():
        return [f"[d] MIDI_PUBLIE_INTROUVABLE: {midi_path}"], {}
    out_dir = TMP / "rendu-benchmark32"
    report = render_midi_stems(midi_path, out_dir)
    errors = check_d_pure(report, midi_path)
    detail = {"midi_sha256": hashlib.sha256(midi_path.read_bytes()).hexdigest(),
              "statut": report.get("statut"), "moteur": report.get("moteur"),
              "motif_echec": report.get("motif_echec")}
    return [f"[d] {e}" for e in errors], detail


# ---------------------------------------------------------------- (e)
def check_e_tracks(tracks: dict, drum_track_names: set[str]) -> list[str]:
    errors = []
    for name, track in tracks.items():
        if name in drum_track_names:
            if track["programmes"]:
                errors.append(f"BATTERIE_PROGRAMME_MELODIQUE: {name} programmes="
                              f"{track['programmes']} (aucun program_change sur canal 9)")
            channels = sorted({c for _n, c in track["notes"]})
            if channels and channels != [9]:
                errors.append(f"BATTERIE_HORS_CANAL9: {name} canaux={channels}")
        else:
            for prog, ch in track["programmes"]:
                if ch == 9:
                    errors.append(f"CANAL9_MELODIQUE: piste {name} programme {prog} canal 9")
            melodic9 = [n for n, c in track["notes"] if c == 9]
            if melodic9:
                errors.append(f"CANAL9_MELODIQUE: piste {name} notes canal 9={melodic9[:5]}")
    return errors


def check_e_pure(state_parts: dict) -> list[str]:
    """Allocation + pistes relues (pur, rejouable en contre-cas)."""
    errors = list(state_parts.get("track_errors") or [])
    parts = state_parts.get("parts") or []
    for part in parts:
        if part.get("drum_line"):
            if part.get("canal") != 9:
                errors.append(f"BATTERIE_NON_CANAL9: {part}")
        elif part.get("canal") == 9:
            errors.append(f"CANAL9_MELODIQUE_ALLOCATION: {part}")
    if state_parts.get("drums_declared") and not any(
            p.get("canal") == 9 for p in parts):
        errors.append("BATTERIE_DECLAREE_SANS_CANAl9".replace("CAnAl9", "CANAL9"))
    if not state_parts.get("melodic_without_line_named"):
        errors.append("DECLARED_PART_WITHOUT_LINE_ABSENT: partie mélodique déclarée "
                      "sans ligne non nommée (mécanisme affaibli)")
    if state_parts.get("drums_without_line_named"):
        errors.append("BATTERIE_DECLAREE_SANS_LIGNE: declared_part_without_line "
                      "présent pour la batterie déclarée")
    return errors


def _allocation_state(tracks: dict) -> tuple[list[str], dict]:
    from anamu.composition_generation import declared_part_allocation
    parts, _v2p, _conf = declared_part_allocation(["violin", "piano", "drums"])
    _p2, _v, conf_unknown = declared_part_allocation(
        ["violin", "piano", "instrument_inconnu_r50_porte"])
    drum_tracks = {n for n in tracks if "drums" in n.lower() or "batterie" in n.lower()}
    state_parts = {
        "parts": parts,
        "track_errors": check_e_tracks(tracks, drum_tracks),
        "drums_declared": bool(drum_tracks),
        "melodic_without_line_named": any(
            c.get("kind") == "declared_part_without_line" for c in conf_unknown),
        "drums_without_line_named": any(
            c.get("kind") == "declared_part_without_line" and "drums" in str(
                c.get("instrument_key") or c.get("part_id")) for c in _conf),
    }
    drums_track = tracks.get("drums_1") or {}
    detail = {
        "allocation": [{k: p.get(k) for k in ("part_id", "instrument_key", "canal", "drum_line")}
                       for p in parts],
        "drums_touches": sorted({n for n, _c in drums_track.get("notes") or []}),
        "drums_programmes": drums_track.get("programmes"),
        "declared_part_without_line_melodique_sans_ligne": (
            state_parts["melodic_without_line_named"]),
    }
    return check_e_pure(state_parts), detail


def live_e() -> tuple[list[str], dict]:
    from anamu.composition_generation import generate_realisation
    from anamu.composition_intent import build_structured_intent
    from anamu.composition_plan import build_composition_plan
    intent = build_structured_intent(
        style_frame="binary, cadence finale authentique", form="binary",
        instrumentation=["violin", "piano", "drums"],
        duration={"target_seconds": 60}, tonality={"tonic": "C", "mode": "major"},
        desired_motifs_traits=["cadence_authentique"], constraints=[],
        acceptance_criteria=["cadence finale authentique relue sans écart"])
    plan = build_composition_plan(intent, None, {"bars_per_section": 2, "bars_per_chord": 1})
    real = generate_realisation(plan, seed=7)
    midi_bytes, _exp = real.export_midi()
    mf, tracks = _tracks_by_name(midi_bytes)
    errors, detail = _allocation_state(tracks)
    detail["midi_type"] = mf.type
    detail["pistes"] = sorted(tracks)
    if mf.type != 1:
        errors.append(f"BATTERIE_MIDI_TYPE: type={mf.type} != 1")
    if detail["drums_touches"] and detail["drums_touches"] != [38, 42, 44]:
        errors.append(f"BATTERIE_TOUCHES_DIVERGENTES: {detail['drums_touches']} != [38, 42, 44]")
    return [f"[e] {e}" for e in errors], detail


# ---------------------------------------------------------------- gardes
def run_guard_subprocesses() -> tuple[list[str], dict]:
    errors: list[str] = []
    walls = {}
    for name, path, timeout in GUARD_SUBPROCESSES:
        if not path.is_file():
            errors.append(f"[gardes] GARDE_ABSENTE: {name} -> {path}")
            continue
        t0 = time.monotonic()
        try:
            proc = subprocess.run([sys.executable, str(path)], cwd=str(REPO),
                                  capture_output=True, text=True, timeout=timeout)
            wall = round(time.monotonic() - t0, 3)
            walls[name] = wall
            if proc.returncode != 0:
                tail = (proc.stderr or proc.stdout or "")[-400:].replace("\n", " | ")
                errors.append(f"[gardes] GARDE_ROUGE: {name} exit={proc.returncode} "
                              f"wall={wall}s :: {tail}")
        except subprocess.TimeoutExpired:
            wall = round(time.monotonic() - t0, 3)
            walls[name] = wall
            errors.append(_budget_exceeded(f"[gardes] {name}", wall, timeout))
    return errors, walls


# ---------------------------------------------------------------- assemblage
def _load_state() -> dict:
    bench = _load_module("r50_benchmark_before_promotion",
                         ANALYSIS / "validation" / "r50_benchmark_before.py")
    state = {
        "bench": bench,
        "cov_data": json.loads(
            (ANALYSIS / "knowledge" / "course-concepts-coverage.json").read_text(encoding="utf-8")),
        "cov_rows": list(csv.DictReader(open(
            ANALYSIS / "knowledge" / "course-coverage.csv", encoding="utf-8"))),
        "vocab": json.loads(
            (ANALYSIS / "knowledge" / "composition_vocabulary.json").read_text(encoding="utf-8")),
        "reg_r49": json.loads(
            (ANALYSIS / "knowledge" / "r49-concept-proofs.json").read_text(encoding="utf-8")),
        "reg_r50r": json.loads(
            (ANALYSIS / "knowledge" / "r50-concept-proofs.json").read_text(encoding="utf-8")),
        "reg_r50g": json.loads(
            (ANALYSIS / "knowledge" / "r50-genre-proofs.json").read_text(encoding="utf-8")),
        "inv": json.loads(
            (ANALYSIS / "knowledge" / "composition_inventory.json").read_text(encoding="utf-8")),
        "decisions": json.loads(
            (ANALYSIS / "knowledge" / "composition_promotion_decisions.json").read_text(encoding="utf-8")),
        "vocab_obj": load_vocabulary(),
        "summaries": {},
    }
    return state


def _run_workers(state: dict) -> list[str]:
    bench = state["bench"]
    errors = []
    for demand_id in DEMAND_IDS:
        timeout = bench.DEMANDS[demand_id]["timeout_seconds"]
        run = bench._run_worker(demand_id, timeout)
        if run["status"] != "ok":
            errors.append(f"[c] WORKER_{demand_id.upper()}: status={run['status']} "
                          f"stderr={(run.get('stderr_tail') or '')[-300:]}")
            continue
        state["summaries"][demand_id] = bench._summarize(demand_id, run)
    return errors


def check_all(state: dict, stage_walls: dict | None = None) -> tuple[list[str], dict]:
    errors: list[str] = []
    counts: dict = {}
    bench = state["bench"]

    def timed(label, fn):
        t0 = time.monotonic()
        out = fn()
        wall = round(time.monotonic() - t0, 3)
        if stage_walls is not None:
            stage_walls[label] = wall
        budget = STAGE_BUDGETS.get(label)
        if budget is not None and wall > budget:
            errors.append(_budget_exceeded(f"étape {label}", wall, budget))
        return out

    ea, counts["a_couverture"] = timed("a_couverture", lambda: check_a(state))
    errors += ea
    eb, counts["b_promotion"] = timed("b_promotion", lambda: check_b(state))
    errors += eb
    pub_errors, counts["budgets_r50_registres"] = check_published_budgets(
        state["reg_r50r"], state["reg_r50g"])
    errors += [f"[budgets] {e}" for e in pub_errors]
    ec, counts["c_corps_par_piece"] = timed("c_corps", lambda: check_c(state, bench))
    errors += ec
    errors += [f"[budgets] {e}" for e in check_worker_budgets(state["summaries"])]
    ed, counts["d_conversion"] = timed("d_conversion", lambda: live_d(state))
    errors += ed
    ee, counts["e_percussion"] = timed("e_percussion", live_e)
    errors += ee
    return errors, counts


def _state_copy(state: dict) -> dict:
    """Copie profonde des seuls contenus JSON/vocabulaire (pas des modules)."""
    out = dict(state)
    for key in ("cov_data", "cov_rows", "vocab", "reg_r49", "reg_r50r", "reg_r50g",
                "inv", "decisions", "summaries"):
        out[key] = copy.deepcopy(state.get(key))
    return out


def _countercases(state: dict) -> dict[str, list[str]]:
    out: dict[str, list[str]] = {}
    # 1. Heading inventé dans le détail r50 d'une lacune.
    bad_state = _state_copy(state)
    tgt = next(d for d in bad_state["cov_data"]["documents"] if d.get("detail_r50"))
    tgt["detail_r50"]["headings_cites"] = ["Apprentissage inventé — heading présent nulle part"]
    tgt["detail_r50"]["motif_precis"] += " Apprentissage inventé."
    out["heading_invente"], _c = check_a(bad_state)
    # 2. Promotion sans preuve r50 (concept déclaré sans preuve des registres).
    bad_state = _state_copy(state)
    bad_state["vocab"]["units_prouvees"].append({
        "id": "contre_cas_promu_sans_preuve_r50", "niveau": "evenement_note",
        "nom": "contre-cas", "status": "prouve",
        "concept_ids": ["jazz.blues_comping_coordination"],
        "conditions_emploi": [], "combinatoire_horizontale": "",
        "combinatoire_verticale": "", "transformations_attestees": [],
        "incompatibilites_prouvees": [],
        "preuves": [{"concept_id": "jazz.blues_comping_coordination",
                     "detector": "rhythmic_context", "detector_version": 1,
                     "path": "analysis/examples/r50-preuves-rythme-percussion.md", "line": 56}],
        "promotion_r50": {"decision": "promu_preuve_r50",
                          "registre": "analysis/knowledge/r50-genre-proofs.json",
                          "classe_r50": "prouve", "detecteur_version": 1,
                          "detecteurs": ["rhythmic_context"]}})
    out["promotion_sans_preuve_r50"], _c = check_b(bad_state)
    # 3. Analogue promu : détecteur de preuve remplacé par celui d'un autre
    # concept (hors registre du concept promu net).
    bad_state = _state_copy(state)
    for u in bad_state["vocab"]["units_prouvees"]:
        if u.get("id") == "r50_horloge_metrique_ticks":
            for p in u.get("preuves") or []:
                p["detector"] = "rhythmic_context"
    out["analogue_promu"], _c = check_b(bad_state)
    # 4. Grandfather non rejugé : entrée de rejugement retirée.
    bad_state = _state_copy(state)
    ext = bad_state["vocab"]["extension_r50"]
    ext["grandfather_rejuges"] = [g for g in ext["grandfather_rejuges"]
                                  if g.get("concept_id") != "motif.direct_pitch_transposition"]
    out["grandfather_non_rejuge"], _c = check_b(bad_state)
    # 5. Générique renommé en retour gouverné (contre-cas r50_body conservé).
    base_plan = r50_body_consumption_guard.build_extended_plan()
    cc = r50_body_consumption_guard._countercases(base_plan, state["vocab_obj"])
    out["generique_renomme"] = cc.get("renommage_generique_retour") or []
    # 6. Canal 9 mélodique injecté (piste violon programme 40 canal 9).
    mf_bad = mido.MidiFile(type=1, ticks_per_beat=480)
    trk = mido.MidiTrack()
    trk.append(mido.MetaMessage("track_name", name="violon_injecte", time=0))
    trk.append(mido.Message("program_change", program=40, channel=9, time=0))
    trk.append(mido.Message("note_on", note=69, velocity=90, channel=9, time=0))
    trk.append(mido.MetaMessage("end_of_track", time=0))
    mf_bad.tracks.append(trk)
    buf = io.BytesIO(); mf_bad.save(file=buf)
    _mf, tracks_bad = _tracks_by_name(buf.getvalue())
    out["canal9_melodique"] = check_e_tracks(tracks_bad, set())
    # 7. WAV sans sha MIDI concordant : rapport réel corrompu en mémoire.
    bench = state["bench"]
    midi_path = bench.TMP / "benchmark32.mid"
    report = render_midi_stems(midi_path, TMP / "rendu-contre-cas")
    bad_report = copy.deepcopy(report)
    if bad_report.get("mix"):
        bad_report["mix"]["sha256_entree_midi"] = "0" * 64
    out["wav_sans_midi_sha"] = check_d_pure(bad_report, midi_path)
    # 8. Dépassement de budget publié injecté dans les timings rejoués.
    bad_summaries = copy.deepcopy(state["summaries"])
    if bad_summaries.get("benchmark32"):
        bad_summaries["benchmark32"]["timings"]["symbolic_seconds"] = 999.0
    out["budget_depasse"] = check_worker_budgets(bad_summaries)
    return out


COUNTERCASE_REQUIREMENTS = {
    "heading_invente": "HEADING_DETAIL_INTROUVABLE",
    "promotion_sans_preuve_r50": "PROMU_SANS_PREUVE_R50",
    "analogue_promu": "ANALOGIE_DETECTEUR_PROMUE",
    "grandfather_non_rejuge": "GRANDFATHER_NON_REJUGEE",
    "generique_renomme": "R50_RENOMMAGE_GENERIQUE",
    "canal9_melodique": "CANAL9_MELODIQUE",
    "wav_sans_midi_sha": "MIDI_SHA_DIVERGENT",
    "budget_depasse": "BUDGET_DEPASSE",
}


def main() -> int:
    started = time.monotonic()
    shutil.rmtree(TMP, ignore_errors=True)
    TMP.mkdir(parents=True, exist_ok=True)
    try:
        state = _load_state()
        worker_errors = _run_workers(state)
        stage_walls: dict[str, float] = {}
        errors, counts = check_all(state, stage_walls)
        errors = worker_errors + errors
        guard_errors, guard_walls = run_guard_subprocesses()
        counts["gardes_rejouees_murs_secondes"] = guard_walls
        counts["etapes_murs_secondes"] = stage_walls
        if "--countercase" in sys.argv:
            if errors:
                print("ROUGE porte r50 (base avant contre-cas) :")
                for e in errors:
                    print(" -", e)
                return 1
            print("BASE VERTE porte r50 : contre-cas injectés ci-dessous.")
            results = _countercases(state)
            failures = []
            for name, errs in results.items():
                req = COUNTERCASE_REQUIREMENTS.get(name)
                if errs and req and any(req in e for e in errs):
                    print(f"ROUGE (attendu) contre-cas {name} :")
                    for e in errs:
                        if req in e:
                            print(" -", e)
                else:
                    failures.append(name)
                    print(f"VERT INATTENDU contre-cas {name} : marque {req!r} "
                          f"absente ({errs!r})")
            if failures:
                print(f"ROUGE porte r50 --countercase : contre-cas non détectés {failures}")
                return 1
            print("VERT porte r50 --countercase : tous les contre-cas détectés nommément.")
            return 0
        all_errors = errors + guard_errors
        wall_total = round(time.monotonic() - started, 3)
        counts["wall_total_secondes"] = wall_total
        counts["budget_total_secondes"] = TOTAL_BUDGET_SECONDS
        if wall_total > TOTAL_BUDGET_SECONDS:
            all_errors.append(_budget_exceeded("porte_r50/total", wall_total,
                                               TOTAL_BUDGET_SECONDS))
        if all_errors:
            print("ROUGE porte unique r50 :")
            for e in all_errors:
                print(" -", e)
            print(json.dumps({"counts": counts}, ensure_ascii=False, sort_keys=True))
            return 1
        a = counts["a_couverture"]
        b = counts["b_promotion"]
        print(f"VERT porte unique r50 : (a) couverture {a['documents']}/424 documents, "
              f"{a['identities']}/419 identités, {a['documents_sans_couverture']} sans "
              f"couverture, {a['familles']} familles ; (b) promotion "
              f"{b['unites_r50']} unités r50, promus nets {b['promus_nets_r50']}, "
              f"{len(b['rejuges_promus_r50'])} rejugés sur preuve r50 "
              f"({len(b['rejuges_nouveaux_r50'])} nouveaux, "
              f"{len(b['rejuges_deja_promus_relus_r50'])} relectures déjà promues), "
              f"{len(b['prouves_sans_unite_ni_decision'])} prouvé(s) sans unité ni "
              f"décision, {len(b['concepts_portes_sans_preuve'])} porté(s) sans preuve ; "
              f"(c) corps entier par pièce "
              + ", ".join(f"{k}={v['generic_apres']}/{v['slots']} "
                          f"(part {v['generic_share_apres']}, avant {v['generic_avant']})"
                          for k, v in counts["c_corps_par_piece"].items())
              + f" ; (d) conversion sha {str(counts['d_conversion'].get('midi_sha256'))[:12]}… "
                f"moteur {counts['d_conversion'].get('moteur')} ; "
                f"(e) batterie touches {counts['e_percussion'].get('drums_touches')} "
                f"canal 9 seul, without_line mélodique conservé="
                f"{counts['e_percussion'].get('declared_part_without_line_melodique_sans_ligne')} ; "
                f"budgets : 0 dépassement r44/r46/r50, étapes {stage_walls} s, "
                f"gardes {len(guard_walls)} rejouées vertes, total {wall_total} s "
                f"(budget {TOTAL_BUDGET_SECONDS:g} s).")
        print(json.dumps({"counts": counts}, ensure_ascii=False, sort_keys=True))
        return 0
    except Exception as exc:
        import traceback
        print(f"ROUGE porte unique r50 (exception): {type(exc).__name__}: {exc}")
        print(traceback.format_exc(limit=3))
        return 1
    finally:
        shutil.rmtree(TMP, ignore_errors=True)


if __name__ == "__main__":
    raise SystemExit(main())
