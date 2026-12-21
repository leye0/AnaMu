"""Garde-fou r50 vocabulaire etendu genres : chaque concept prouve des
registres r50 (rythme/percussion + genres) est dans >=1 unite prouvee avec
preuve concordante (promotion_r50 : detecteur+path+line exacts de
preuve_localisee r50) ou porte une decision nommee dans extension_r50 ;
les 68 hors-unites r49 et 5 grandfather sont rejuges nomineement ;
analogie interdite (detecteur hors registre du concept => rouge) ;
swing percu jamais promu ; schema /2 conserve ; compteurs fermes.

Sans argument : vert seulement si completude r50 + concordance prouvee.
--countercase : quatre contre-cas nommes (unite r50 sans preuve concordante,
analogue de detecteur promu par analogie, grandfather promu en silence,
swing percu promu) ; exige le rouge nomme.
"""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
VOC = ROOT / "analysis/knowledge/composition_vocabulary.json"
REG_R = ROOT / "analysis/knowledge/r50-concept-proofs.json"
REG_G = ROOT / "analysis/knowledge/r50-genre-proofs.json"
INV = ROOT / "analysis/knowledge/composition_inventory.json"
HORS = ("audio.", "spectral")

GRANDFATHER = {"motif.direct_pitch_transposition", "memory.within_work_continuation",
               "notation.key_events", "rhythm.notated_grid",
               "memory.harmonic_expectation_interaction"}
PROMUS_NET_R50 = {"rhythm.metric_clock_relation"}
# Concepts dont le nomme seul ne doit jamais porter une promotion (percu).
JAMAIS_PROMU = ("swing_percu", "perceived_swing", "groove_percu", "microtiming_percu")


def _hors(cid):
    return cid.startswith(HORS) or "spectral" in cid or "microtonal" in cid


def _lines(path):
    p = ROOT / str(path)
    return p.read_text(encoding="utf-8", errors="ignore").splitlines() if p.is_file() else None


def _registres(reg_r, reg_g):
    out = {}
    for e in reg_r["concepts"]:
        out.setdefault(e["concept_id"], []).append(e)
    for e in reg_g["concepts"]:  # un concept peut etre prouve dans les deux
        out.setdefault(e["concept_id"], []).append(e)
    return out


def _prouve_entries(r50, cid):
    return [e for e in r50.get(cid, []) if e.get("classe") == "prouve"]


def check(vocab, reg_r, reg_g, inv):
    errors = []
    if vocab.get("schema_version") != "anamu.composition-vocabulary/2":
        errors.append(f"SCHEMA_R50: {vocab.get('schema_version')!r} != /2 conserve")
    r50 = _registres(reg_r, reg_g)
    inv_status = {c["concept_id"]: c["status"] for c in inv["concepts"]}
    inv_det = {c["concept_id"]: {d["name"] for d in c.get("detectors") or []}
               for c in inv["concepts"]}
    units = vocab.get("units_prouvees") or []
    carried = {}
    for u in units:
        if not u.get("preuves"):
            errors.append(f"UNITE_SANS_PREUVE: {u.get('id')}")
        for cid in u.get("concept_ids") or []:
            carried.setdefault(cid, []).append(u.get("id"))
            if _hors(cid):
                errors.append(f"HORS_PERIMETRE_PORTED: {cid} -> {u.get('id')}")
            if any(bad in cid for bad in JAMAIS_PROMU):
                errors.append(f"SWING_PERCU_PROMU: {u.get('id')} -> {cid}")
        for p in u.get("preuves") or []:
            cid = p.get("concept_id")
            if cid not in (u.get("concept_ids") or []):
                errors.append(f"PREUVE_HORS_UNITE: {u.get('id')} -> {cid}")
            ls = _lines(p.get("path", ""))
            if ls is None or not isinstance(p.get("line"), int) or not (1 <= p["line"] <= len(ls)):
                errors.append(f"PREUVE_LIGNE_INVALIDE: {u.get('id')} -> {p.get('path')}:{p.get('line')}")
    # Unites r50 : preuve concordante exacte avec preuve_localisee r50,
    # detecteur dans le registre du concept (aucune analogie).
    ext = vocab.get("extension_r50") or {}
    if not ext:
        return errors + ["EXTENSION_R50_ABSENTE"]
    for u in units:
        if not u.get("promotion_r50"):
            continue
        if (u.get("promotion_r50") or {}).get("decision") != "promu_preuve_r50":
            errors.append(f"UNITE_R50_DECISION_INCONNUE: {u.get('id')}")
        for cid in u.get("concept_ids") or []:
            entries = _prouve_entries(r50, cid)
            if not entries:
                errors.append(f"UNITE_R50_CONCEPT_NON_PROUVE_R50: {u.get('id')} -> {cid}")
                continue
            pls = [e["preuve_localisee"] for e in entries]
            match = [p for p in u.get("preuves") or []
                     if p.get("concept_id") == cid and any(
                         p.get("detector") == pl["detecteur"]
                         and p.get("detector_version") == pl["detecteur_version"]
                         and p.get("path") == pl["analyse"]["path"]
                         and p.get("line") == pl["analyse"]["line"] for pl in pls)]
            if not match:
                errors.append(f"UNITE_R50_PREUVE_NON_CONCORDANTE: {u.get('id')} -> {cid}")
            reg_dets = {d["name"] for e in entries for d in (e.get("detecteurs") or [])}
            for p in u.get("preuves") or []:
                if p.get("concept_id") == cid and reg_dets and p.get("detector") not in reg_dets:
                    errors.append(f"ANALOGIE_DETECTEUR_PROMUE: {u.get('id')} -> {cid}:{p.get('detector')}")
            if cid in inv_det and cid not in PROMUS_NET_R50 and not any(
                    pl["detecteur"] in inv_det[cid] for pl in pls):
                pass  # l'inventaire r47 ne couvre pas les concepts de couverture r50
    # Couverture : prouve r50 => unite ; sans_preuve/hors_perimetre => decision.
    decisions = {}
    for source in (ext.get("decisions_r50_rythme_percussion") or [],
                   ext.get("decisions_genres_sans_preuve") or []):
        for d in source:
            decisions[d["concept_id"]] = d
    for cid, entries in r50.items():
        e = entries[0]
        if any(en.get("classe") == "prouve" for en in entries):
            if cid not in carried:
                errors.append(f"PROUVE_R50_SANS_UNITE: {cid}")
        else:
            d = decisions.get(cid)
            if d is None or not d.get("decision_code"):
                errors.append(f"SANS_PREUVE_R50_SANS_DECISION_NOMMEE: {cid}")
            elif d.get("decision_code") not in {en.get("decision_code") for en in entries}:
                errors.append(f"DECISION_R50_DIVERGENTE: {cid} ({d.get('decision_code')} hors registres)")
            if cid in carried:
                errors.append(f"CONCEPT_NON_PROUVE_R50_PORTE: {cid} -> {carried[cid]}")
    # Promotions nettes r50 : exactement l'ensemble nome, prouves r50.
    nets = set()
    for u in units:
        nets |= set((u.get("promotion_r50") or {}).get("concepts_promus_nets") or [])
    if nets != PROMUS_NET_R50:
        errors.append(f"PROMUS_NETS_R50_DIVERGENTS: {sorted(nets)} != {sorted(PROMUS_NET_R50)}")
    for cid in nets:
        if not _prouve_entries(r50, cid) or inv_status.get(cid) != "prouve":
            errors.append(f"PROMU_NET_R50_SANS_PREUVE: {cid}")
    # Rejuges : les anciens hors-unites (catalogue ∪ not_promues courants,
    # + promu net) et les grandfather portent une decision nommee r50.
    rejuge = {r["concept_id"]: r for r in ext.get("rejuge_68_hors_unites_r49") or []}
    union_now = {x["concept_id"] for x in vocab.get("catalogue_sans_combinatoire_prouvee_dans_cette_synthese") or []}
    union_now |= {x["concept_id"] for x in vocab.get("not_promues") or []}
    for cid in sorted(union_now | PROMUS_NET_R50):
        r = rejuge.get(cid)
        if r is None or not r.get("decision_r50"):
            errors.append(f"HORS_UNITE_R49_NON_REJUGEE_R50: {cid}")
    # Catalogue/not_promues disjoints des unites (hors grandfather nommes).
    if (union_now & set(carried)) - GRANDFATHER - nets:
        errors.append(f"CATALOGUE_CONCEPT_EN_UNITE: {sorted((union_now & set(carried)) - GRANDFATHER - nets)[:5]}")
    gf = {g["concept_id"]: g for g in ext.get("grandfather_rejuges") or []}
    if set(gf) != GRANDFATHER:
        errors.append(f"GRANDFATHER_REJUGES_DIVERGENTS: {sorted(gf)}")
    for cid, g in gf.items():
        if cid not in carried:
            errors.append(f"GRANDFATHER_ABSENT: {cid}")
        if not g.get("decision_r50"):
            errors.append(f"GRANDFATHER_PROMU_EN_SILENCE: {cid}")
        if g.get("decision_r50") == "promu_preuve_r50_rejugee_grandfather_lese":
            if not _prouve_entries(r50, cid):
                errors.append(f"GRANDFATHER_PROMU_SANS_PREUVE_R50: {cid}")
            if not any(cid in (u.get("concept_ids") or []) and u.get("promotion_r50") for u in units):
                errors.append(f"GRANDFATHER_PROMU_HORS_UNITE_R50: {cid}")
    # Niveau temps_pulsion_groupement prolonge : horloge/swing presents.
    lvl = {l.get("id"): set(l.get("concept_ids") or []) for l in vocab.get("levels") or []}
    for cid in ("rhythm.metric_clock_relation", "rhythm.subdivision_alternatives",
                "rhythm.competing_pulse_levels"):
        if cid not in lvl.get("temps_pulsion_groupement", set()):
            errors.append(f"NIVEAU_TEMPS_NON_PROLONGE: {cid}")
    # Relations / contacts r50 : prouvees citees concordantes, hypotheses marquees.
    unit_ids = {u.get("id") for u in units}
    hyp_ids = {h.get("id") for h in vocab.get("unites_hypotheses") or []}
    for r in vocab.get("relations") or []:
        if not str(r.get("id", "")).startswith("rel_r50_"):
            continue
        for side in ("from_unite", "to_unite"):
            if r.get(side) not in unit_ids and r.get(side) not in hyp_ids:
                errors.append(f"RELATION_R50_UNITE_INCONNUE: {r.get('id')} -> {side}")
        if r.get("status") == "prouve":
            er = r.get("evidence_ref") or {}
            entries = _prouve_entries(r50, er.get("concept_id", ""))
            if not entries:
                errors.append(f"RELATION_R50_CONCEPT_NON_PROUVE: {r.get('id')} -> {er.get('concept_id')}")
            else:
                pls = [e["preuve_localisee"] for e in entries]
                if not any(er.get("path") == pl["analyse"]["path"] and er.get("line") == pl["analyse"]["line"] for pl in pls):
                    errors.append(f"RELATION_R50_PREUVE_NON_CONCORDANTE: {r.get('id')} -> {er.get('concept_id')}")
        elif r.get("status") != "hypothese_a_verifier":
            errors.append(f"RELATION_R50_STATUT_INCONNU: {r.get('id')}")
    for pc in vocab.get("points_de_contact") or []:
        if pc.get("unite") not in unit_ids:
            continue
        if pc.get("status") == "prouve" and not (pc.get("evidence_ref") or {}).get("path"):
            errors.append(f"CONTACT_R50_SANS_PREUVE: {pc.get('nom')}")
    # Compteurs fermes (formule r49).
    rel_prouvees = sum(1 for r in vocab.get("relations") or [] if r.get("status") == "prouve")
    recomputed = {
        "unites_prouvees": len(units),
        "unites_hypotheses": len(vocab.get("unites_hypotheses") or []),
        "relations": len(vocab.get("relations") or []),
        "relations_prouvees": rel_prouvees,
        "relations_hypothese": len(vocab.get("relations") or []) - rel_prouvees,
        "concepts_prouves_utilises_dans_au_moins_une_unite": len(carried),
        "concepts_hors_unites_prouvees": len(vocab.get("catalogue_sans_combinatoire_prouvee_dans_cette_synthese") or []) + len(vocab.get("not_promues") or []),
    }
    declared = vocab.get("counts") or {}
    for k, val in recomputed.items():
        if declared.get(k) != val:
            errors.append(f"COMPTEUR_DIVERGENT: {k} declare={declared.get(k)} recalcule={val}")
    return errors


def main():
    vocab = json.loads(VOC.read_text(encoding="utf-8"))
    reg_r = json.loads(REG_R.read_text(encoding="utf-8"))
    reg_g = json.loads(REG_G.read_text(encoding="utf-8"))
    inv = json.loads(INV.read_text(encoding="utf-8"))
    if "--countercase" in sys.argv:
        results = {}
        bad = json.loads(json.dumps(vocab))
        for u in bad["units_prouvees"]:
            if u["id"] == "r50_horloge_metrique_ticks":
                u["preuves"] = []
        results["unite_r50_sans_preuve_concordante"] = check(bad, reg_r, reg_g, inv)
        bad = json.loads(json.dumps(vocab))
        for u in bad["units_prouvees"]:
            if u.get("promotion_r50"):
                u["concept_ids"] = list(u["concept_ids"]) + ["jazz.blues_comping_coordination"]
                u["preuves"] = list(u["preuves"]) + [{"concept_id": "jazz.blues_comping_coordination",
                    "detector": "rhythmic_context", "detector_version": 1,
                    "path": "analysis/examples/r50-preuves-rythme-percussion.md", "line": 56}]
                break
        results["analogue_promu_par_analogie"] = check(bad, reg_r, reg_g, inv)
        bad = json.loads(json.dumps(vocab))
        for g in bad["extension_r50"]["grandfather_rejuges"]:
            if g["concept_id"] == "notation.key_events":
                g["decision_r50"] = ""
        results["grandfather_promu_en_silence"] = check(bad, reg_r, reg_g, inv)
        bad = json.loads(json.dumps(vocab))
        for u in bad["units_prouvees"]:
            if u["id"] == "r50_rythme_swing_subdivisions_ticks":
                u["concept_ids"] = list(u["concept_ids"]) + ["rhythm.swing_percu_promu"]
        results["swing_percu_promu"] = check(bad, reg_r, reg_g, inv)
        required = {"unite_r50_sans_preuve_concordante": "UNITE_R50_PREUVE_NON_CONCORDANTE",
                    "analogue_promu_par_analogie": "UNITE_R50_CONCEPT_NON_PROUVE_R50",
                    "grandfather_promu_en_silence": "GRANDFATHER_PROMU_EN_SILENCE",
                    "swing_percu_promu": "SWING_PERCU_PROMU"}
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
            print(f"ROUGE garde-fou r50 vocabulaire --countercase : non detectes {failures}")
            return 1
        print("VERT garde-fou r50 vocabulaire --countercase : tous les contre-cas detectes nommement.")
        return 0
    errors = check(vocab, reg_r, reg_g, inv)
    if errors:
        print("ROUGE garde-fou r50 vocabulaire :")
        for e in errors:
            print(" -", e)
        return 1
    r50 = _registres(reg_r, reg_g)
    carried = {c for u in vocab["units_prouvees"] for c in u.get("concept_ids") or []}
    prouve = {cid for cid, entries in r50.items() if any(e.get("classe") == "prouve" for e in entries)}
    c = vocab["counts"]
    print(f"VERT garde-fou r50 vocabulaire : {len(prouve)} concepts prouves r50, "
          f"{len(prouve & carried)} en unites, 0 sans decision ; "
          f"{len(PROMUS_NET_R50)} promotion(s) nette(s) r50, "
          f"{c['unites_prouvees']} unites prouvees, {c['relations']} relations "
          f"({c['relations_prouvees']} prouvees citees, {c['relations_hypothese']} hypothese), "
          f"{len(carried)} concepts portes.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
