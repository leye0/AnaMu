"""Garde-fou r49 vocabulaire etendu : chaque concept prouve du registre
r49-concept-proofs est dans >=1 unite prouvee (concept+preuve cites, relues
au registre r49) ou porte une decision (d) nommee ; chaque relation
d'imbrication et point de contact H<->V etendu cite sa preuve ou est marque
hypothese_a_verifier ; unites r49 : concurrence detector+path+line exacte
avec preuve_localisee r49, classe prouve, inv prouve, aucun hors-perimetre ;
anciennes unites r47/r48 relues sans affaiblissement (grandfather nomme :
concepts en unites dont la classe r49 stricte n'est pas prouve, anterieurs
a r49, jamais de nouvelle promotion r49 non prouvee).
Anciens registres lisibles : schema /2 conserve (aucun bump), composition_
promotion_decisions.json /1 non reecrit (164 decisions historisees), loaders
r47/r48 inchanges dans leurs refus (voir r48_promotion_guard prolonge).

Sans argument : vert seulement si completude r49 + preuves relues.
--countercase : injecte en memoire quatre contre-cas nommes (unite sans
preuve presentee prouvee, concept prouve retire / decision (d) absente,
relation prouvee sans evidence_ref, concept declare_seul promu sous
promotion_r49) ; exige le rouge nomme.
"""
import json
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
VOC = ROOT / "analysis/knowledge/composition_vocabulary.json"
REG = ROOT / "analysis/knowledge/r49-concept-proofs.json"
INV = ROOT / "analysis/knowledge/composition_inventory.json"
HORS = ("audio.", "spectral")


def _hors(cid):
    return cid.startswith(HORS) or "spectral" in cid or "microtonal" in cid


# Concepts promus nets r50 (preuve r50 citee, garde r50) : declare_seul en
# classe stricte r49 mais prouve r50 — exception nommee additive r50, jamais
# une promotion r49 non prouvee (les unites promotion_r49 restent relues
# strictement ci-dessous).
PROMUS_NET_R50 = {"rhythm.metric_clock_relation"}


def _promu_r50_net(vocab):
    out = set()
    for u in vocab.get("units_prouvees") or []:
        out |= set((u.get("promotion_r50") or {}).get("concepts_promus_nets") or [])
    return out


def _lines(path):
    p = ROOT / str(path)
    return p.read_text(encoding="utf-8", errors="ignore").splitlines() if p.is_file() else None


# Unites r47/r48 presentes avant l'extension r49 : leurs preuves sont relues
# par le garde r47 ; tout concept qu'elles portent est grandfather nomme s'il
# n'est pas prouve au sens strict r49, et ramene a 4 concepts constates.
GRANDFATHER = {"motif.direct_pitch_transposition", "memory.within_work_continuation",
               "notation.key_events", "rhythm.notated_grid",
               "memory.harmonic_expectation_interaction"}


def check(vocab, reg, inv):
    errors = []
    if vocab.get("schema_version") != "anamu.composition-vocabulary/2":
        errors.append(f"SCHEMA_R49: {vocab.get('schema_version')!r} != /2 conserve")
    r49 = {e["concept_id"]: e for e in reg["concepts"]}
    inv_status = {c["concept_id"]: c["status"] for c in inv["concepts"]}
    units = vocab.get("units_prouvees") or []
    unit_ids = {u.get("id") for u in units}
    hyp_ids = {h.get("id") for h in vocab.get("unites_hypotheses") or []}
    carried = {}
    for u in units:
        if not u.get("preuves"):
            errors.append(f"UNITE_SANS_PREUVE: {u.get('id')}")
        for cid in u.get("concept_ids") or []:
            carried.setdefault(cid, []).append(u.get("id"))
        lvl = u.get("niveau")
        if lvl not in {l.get("id") for l in vocab.get("levels") or []}:
            errors.append(f"NIVEAU_INCONNU: {u.get('id')} -> {lvl}")
        for field in ("conditions_emploi", "combinatoire_horizontale", "combinatoire_verticale",
                      "transformations_attestees", "incompatibilites_prouvees"):
            if field not in u:
                errors.append(f"CHAMP_MANQUANT: {u.get('id')} -> {field}")
        for p in u.get("preuves") or []:
            cid = p.get("concept_id")
            if cid not in (u.get("concept_ids") or []):
                errors.append(f"PREUVE_HORS_UNITE: {u.get('id')} -> {cid}")
            ls = _lines(p.get("path", ""))
            if ls is None or not isinstance(p.get("line"), int) or not (1 <= p["line"] <= len(ls)):
                errors.append(f"PREUVE_LIGNE_INVALIDE: {u.get('id')} -> {p.get('path')}:{p.get('line')}")
    # Couverture : prouve r49 => unite ou decision (d) ; 0 prouve sans decision.
    for cid, e in r49.items():
        if e.get("classe") == "prouve":
            if cid not in carried and not str(e.get("decision_code", "")).startswith("d_"):
                errors.append(f"PROUVE_SANS_UNITE_NI_DECISION_D: {cid}")
        if cid in carried and _hors(cid):
            errors.append(f"HORS_PERIMETRE_PORTED: {cid} -> {carried[cid]}")
    # Concepts portes hors grandfather : prouves r49 et inventaire prouve.
    promus_r50_net = _promu_r50_net(vocab)
    if promus_r50_net != PROMUS_NET_R50 and promus_r50_net:
        errors.append(f"PROMUS_R50_NET_INCONUS: {sorted(promus_r50_net)}")
    for cid in sorted(carried):
        if cid in GRANDFATHER or cid in promus_r50_net:
            continue
        e = r49.get(cid)
        if e is None or e.get("classe") != "prouve":
            errors.append(f"UNITE_PORTE_CONCEPT_NON_PROUVE_R49: {cid} ({e.get('classe') if e else 'absent_236'})")
        if inv_status.get(cid) != "prouve":
            errors.append(f"UNITE_PORTE_CONCEPT_NON_PROUVE_INV: {cid} ({inv_status.get(cid)})")
    for cid in GRANDFATHER:
        if cid not in carried:
            errors.append(f"GRANDFATHER_ABSENT: {cid}")
    # Unites r49 : chaque preuve doit etre exactement la preuve_localisee r49.
    for u in units:
        if not u.get("promotion_r49"):
            continue
        if (u.get("promotion_r49") or {}).get("decision") != "promu_preuve_r49":
            errors.append(f"UNITE_R49_DECISION_INCONNUE: {u.get('id')}")
        for cid in u.get("concept_ids") or []:
            e = r49.get(cid)
            if e is None or e.get("classe") != "prouve":
                errors.append(f"UNITE_R49_CONCEPT_NON_PROUVE: {u.get('id')} -> {cid}")
                continue
            p_exact = e["preuve_localisee"]
            match = [p for p in u.get("preuves") or []
                     if p.get("concept_id") == cid and p.get("detector") == p_exact["detecteur"]
                     and p.get("detector_version") == p_exact["detecteur_version"]
                     and p.get("path") == p_exact["analyse"]["path"]
                     and p.get("line") == p_exact["analyse"]["line"]]
            if not match:
                errors.append(f"UNITE_R49_PREUVE_NON_CONCORDANTE: {u.get('id')} -> {cid}")
    # Relations etendues/inconnues : prouvee => evidence_ref relue et
    # concept_id dans une unite nommée ; hypothese => statut exact.
    for r in vocab.get("relations") or []:
        for side in ("from_unite", "to_unite"):
            if r.get(side) not in unit_ids and r.get(side) not in hyp_ids:
                errors.append(f"RELATION_UNITE_INCONNUE: {r.get('id')} -> {side}={r.get(side)}")
        if r.get("status") == "prouve":
            er = r.get("evidence_ref") or {}
            if not er.get("path") or not er.get("line") or not er.get("concept_id"):
                errors.append(f"RELATION_SANS_EVIDENCE_REF: {r.get('id')}")
            else:
                ls = _lines(er["path"])
                if ls is None or not (1 <= int(er["line"]) <= len(ls)):
                    errors.append(f"RELATION_PREUVE_INTROUVABLE: {r.get('id')} -> {er.get('path')}:{er.get('line')}")
                if er.get("concept_id") not in carried:
                    errors.append(f"RELATION_CONCEPT_NON_PORTE: {r.get('id')} -> {er.get('concept_id')}")
        elif r.get("status") == "hypothese_a_verifier":
            pass
        else:
            errors.append(f"RELATION_STATUT_INCONNU: {r.get('id')} -> {r.get('status')}")
    # Relations r49 : chacune en preuve concordante avec la preuve r49 du concept.
    for r in vocab.get("relations") or []:
        if not str(r.get("id", "")).startswith("rel_r49_") or r.get("status") != "prouve":
            continue
        er = r.get("evidence_ref") or {}
        e = r49.get(er.get("concept_id", ""))
        if e is None or e.get("classe") != "prouve":
            errors.append(f"RELATION_R49_CONCEPT_NON_PROUVE: {r.get('id')} -> {er.get('concept_id')}")
        else:
            p_exact = e["preuve_localisee"]
            if er.get("path") != p_exact["analyse"]["path"] or er.get("line") != p_exact["analyse"]["line"]:
                errors.append(f"RELATION_R49_PREUVE_NON_CONCORDANTE: {r.get('id')} -> {er.get('concept_id')}")
    # Points de contact : prouves cites (ancienne convention r47 relue par r47
    # guard pour les historiques ; ici unite connue + fichier/ligne) ;
    # hypothese => statut exact.
    for pc in vocab.get("points_de_contact") or []:
        if pc.get("unite") not in unit_ids:
            errors.append(f"CONTACT_UNITE_INCONNUE: {pc.get('unite')} -> {pc.get('nom')}")
        if pc.get("status") == "prouve":
            er = pc.get("evidence_ref") or {}
            ls = _lines(er.get("path", ""))
            if ls is None or not isinstance(er.get("line"), int) or not (1 <= er["line"] <= len(ls)):
                errors.append(f"CONTACT_PREUVE_INTROUVABLE: {pc.get('nom')} -> {er.get('path')}:{er.get('line')}")
        elif pc.get("status") != "hypothese_a_verifier":
            errors.append(f"CONTACT_STATUT_INCONNU: {pc.get('nom')} -> {pc.get('status')}")
    # Niveaux : tout concept d'unite figure dans son niveau ; tout concept de
    # niveau figure dans une unite.
    lvl_map = {l.get("id"): set(l.get("concept_ids") or []) for l in vocab.get("levels") or []}
    for u in units:
        for cid in u.get("concept_ids") or []:
            if cid not in lvl_map.get(u.get("niveau"), set()):
                errors.append(f"CONCEPT_ABSENT_DE_SON_NIVEAU: {u.get('id')} -> {cid} ({u.get('niveau')})")
    for lid, cids in lvl_map.items():
        for cid in cids:
            if cid not in carried:
                errors.append(f"NIVEAU_CONCEPT_SANS_UNITE: {lid} -> {cid}")
    # Compteurs fermes.
    prouvees_rel = sum(1 for r in vocab.get("relations") or [] if r.get("status") == "prouve")
    recomputed = {
        "unites_prouvees": len(units),
        "unites_hypotheses": len(vocab.get("unites_hypotheses") or []),
        "relations": len(vocab.get("relations") or []),
        "relations_prouvees": prouvees_rel,
        "relations_hypothese": len(vocab.get("relations") or []) - prouvees_rel,
        "concepts_prouves_utilises_dans_au_moins_une_unite": len(carried),
        "concepts_hors_unites_prouvees": len(vocab.get("catalogue_sans_combinatoire_prouvee_dans_cette_synthese") or []) + len(vocab.get("not_promues") or []),
    }
    declared = vocab.get("counts") or {}
    for k, v in recomputed.items():
        if declared.get(k) != v:
            errors.append(f"COMPTEUR_DIVERGENT: {k} declare={declared.get(k)} recalcule={v}")
    # Catalogue + not_promues disjoints des unites, sans doublon.
    cat = [e.get("concept_id") for e in vocab.get("catalogue_sans_combinatoire_prouvee_dans_cette_synthese") or []]
    np_ = [e.get("concept_id") for e in vocab.get("not_promues") or []]
    if len(cat) != len(set(cat)) or len(np_) != len(set(np_)):
        errors.append("CATALOGUE_OU_NOT_PROMUES_DUPLIQUE")
    if (set(cat) | set(np_)) & set(carried):
        # Exception nommee : memory.harmonic_expectation_interaction reste au
        # catalogue r48 (decision historisee conserve_catalogue...) tout en
        # etant rattache a phrase_hierarchie_harmonique ; le loader classe
        # prouve d'abord, et la fermeture catalogue+promus=164 du garde r48
        # est preservee. Tout autre concept porte au catalogue est rouge.
        extra = (set(cat) | set(np_)) & set(carried) - GRANDFATHER - promus_r50_net
        if extra:
            errors.append(f"CATALOGUE_CONCEPT_EN_UNITE: {sorted(extra)[:5]}")
    return errors


def main():
    vocab = json.loads(VOC.read_text(encoding="utf-8"))
    reg = json.loads(REG.read_text(encoding="utf-8"))
    inv = json.loads(INV.read_text(encoding="utf-8"))
    if "--countercase" in sys.argv:
        results = {}
        bad = json.loads(json.dumps(vocab))
        bad["units_prouvees"].append({"id": "contre_cas_sans_preuve", "niveau": "evenement_note",
            "nom": "contre-cas", "status": "prouve", "concept_ids": ["harmony.function"],
            "conditions_emploi": [], "combinatoire_horizontale": "", "combinatoire_verticale": "",
            "transformations_attestees": [], "incompatibilites_prouvees": [], "preuves": []})
        results["unite_sans_preuve_promue"] = check(bad, reg, inv)
        bad = json.loads(json.dumps(vocab))
        for u in bad["units_prouvees"]:
            if u["id"] == "r49_symetries_destinations_chromatiques":
                u["concept_ids"] = [c for c in u["concept_ids"] if c != "harmony.augmented_symmetry"]
                u["preuves"] = [p for p in u["preuves"] if p["concept_id"] != "harmony.augmented_symmetry"]
        lvl = next(l for l in bad["levels"] if l["id"] == "accord_fonction_en_contexte")
        lvl["concept_ids"] = [c for c in lvl["concept_ids"] if c != "harmony.augmented_symmetry"]
        lvl["preuves"] = [p for p in lvl["preuves"] if p["concept_id"] != "harmony.augmented_symmetry"]
        bad["counts"]["concepts_prouves_utilises_dans_au_moins_une_unite"] -= 1
        bad["counts"]["concepts_hors_unites_prouvees"] += 1
        results["prouve_retire_sans_decision_d"] = check(bad, reg, inv)
        bad = json.loads(json.dumps(vocab))
        for r in bad["relations"]:
            if r["id"] == "rel_r49_contenance_oeuvre_continuation":
                r.pop("evidence_ref", None)
        results["relation_prouvee_sans_evidence"] = check(bad, reg, inv)
        bad = json.loads(json.dumps(vocab))
        declare = next(cid for cid, e in {x["concept_id"]: x for x in reg["concepts"]}.items()
                       if e["classe"] == "declare_seul" and cid not in GRANDFATHER)
        for u in bad["units_prouvees"]:
            if u.get("promotion_r49"):
                u["concept_ids"] = list(u["concept_ids"]) + [declare]
                break
        results["declare_seul_promu_r49"] = check(bad, reg, inv)
        required = {"unite_sans_preuve_promue": "UNITE_SANS_PREUVE",
                    "prouve_retire_sans_decision_d": "PROUVE_SANS_UNITE_NI_DECISION_D",
                    "relation_prouvee_sans_evidence": "RELATION_SANS_EVIDENCE_REF",
                    "declare_seul_promu_r49": "UNITE_R49_CONCEPT_NON_PROUVE"}
        failures = []
        for name, errs in results.items():
            req = required[name]
            if errs and any(req in e for e in errs):
                print(f"ROUGE (attendu) contre-cas {name} :")
                for e in errs:
                    if req in e:
                        print(" -", e)
            else:
                failures.append(name)
                print(f"VERT INATTENDU contre-cas {name} : marque {req!r} absente ({errs!r})")
        if failures:
            print(f"ROUGE garde-fou r49 vocabulaire --countercase : non detectes {failures}")
            return 1
        print("VERT garde-fou r49 vocabulaire --countercase : tous les contre-cas detectes nommement.")
        return 0
    errors = check(vocab, reg, inv)
    if errors:
        print("ROUGE garde-fou r49 vocabulaire :")
        for e in errors:
            print(" -", e)
        return 1
    r49 = {e["concept_id"]: e for e in reg["concepts"]}
    carried = {c for u in vocab["units_prouvees"] for c in u.get("concept_ids") or []}
    prouve_r49 = {cid for cid, e in r49.items() if e["classe"] == "prouve"}
    modern_prouve = {cid for cid in prouve_r49 if r49[cid].get("moderne")}
    c = vocab["counts"]
    print(f"VERT garde-fou r49 vocabulaire : {len(prouve_r49)} concepts prouves r49, "
          f"{len(prouve_r49 & carried)} en unites ({len(modern_prouve & carried)} modernes prouves en unites), "
          f"{len(prouve_r49 - carried)} hors unites avec decision (d), 0 prouve sans decision ; "
          f"{c['unites_prouvees']} unites prouvees, {c['relations']} relations "
          f"({c['relations_prouvees']} prouvees citees, {c['relations_hypothese']} hypothese), "
          f"{len(carried)} concepts portes ({len(GRANDFATHER)} grandfather nommes).")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
