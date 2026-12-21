"""Garde-fou r47 : vocabulaire de composition uniquement depuis l'inventaire prouvé.

Refuse (échec nommé, code 1) : unité promue sans preuve citée ; relation sans
evidence_ref non marquée hypothese_a_verifier ; concept hors inventaire ou
declare_seul/sans_preuve promu comme unité prouvée ; module hors périmètre.
--countercase injecte un contre-cas en mémoire et exige le rouge nommé.
"""
import json, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]
VOC = ROOT / "analysis/knowledge/composition_vocabulary.json"
INV = ROOT / "analysis/knowledge/composition_inventory.json"
HORS_PREFIXES = ("audio.", "spectral")

def check(vocab, inv):
    errors = []
    status = {c["concept_id"]: c["status"] for c in inv["concepts"]}
    det = {c["concept_id"]: c["detectors"] for c in inv["concepts"]}
    unit_ids = set()
    for u in vocab.get("units_prouvees", []):
        unit_ids.add(u["id"])
        if not u.get("preuves"):
            errors.append(f"UNITE_SANS_PREUVE: {u['id']}")
        for cid in u.get("concept_ids", []):
            if cid not in status:
                errors.append(f"CONCEPT_HORS_INVENTAIRE: {u['id']} -> {cid}")
            elif status[cid] != "prouve":
                errors.append(f"CONCEPT_NON_PROUVE_PROMU: {u['id']} -> {cid} ({status[cid]})")
            if cid.startswith(HORS_PREFIXES) or "spectral" in cid or "microtonal" in cid:
                errors.append(f"HORS_PERIMETRE_SYMBOLIQUE: {u['id']} -> {cid}")
        for p in u.get("preuves", []):
            cid = p.get("concept_id")
            if cid not in u.get("concept_ids", []):
                errors.append(f"PREUVE_HORS_UNITE: {u['id']} -> {cid}")
            elif not any(d.get("name") == p.get("detector") and d.get("version") == p.get("detector_version") for d in det.get(cid, [])):
                errors.append(f"DETECTEUR_NON_INVENTAIRE: {u['id']} -> {cid}:{p.get('detector')} v{p.get('detector_version')}")
            path = ROOT / str(p.get("path", ""))
            if not path.is_file():
                errors.append(f"PREUVE_INTROUVABLE: {u['id']} -> {p.get('path')}")
            else:
                try:
                    n = len(path.read_text(encoding="utf-8", errors="ignore").splitlines())
                    if not (1 <= int(p.get("line", 0)) <= n):
                        errors.append(f"PREUVE_LIGNE_INVALIDE: {u['id']} -> {p.get('path')}:{p.get('line')}")
                except Exception as e:
                    errors.append(f"PREUVE_LECTURE: {u['id']} -> {e}")
        for field in ("conditions_emploi", "combinatoire_horizontale", "combinatoire_verticale", "transformations_attestees", "incompatibilites_prouvees"):
            if field not in u:
                errors.append(f"CHAMP_MANQUANT: {u['id']} -> {field}")
    hyp_ids = {h["id"] for h in vocab.get("unites_hypotheses", [])}
    for r in vocab.get("relations", []):
        if r.get("status") == "prouve":
            if not r.get("evidence_ref"):
                errors.append(f"RELATION_SANS_EVIDENCE_REF: {r['id']}")
            else:
                p = ROOT / str(r["evidence_ref"].get("path", ""))
                if not p.is_file():
                    errors.append(f"RELATION_PREUVE_INTROUVABLE: {r['id']}")
        elif r.get("status") == "hypothese_a_verifier":
            pass
        else:
            errors.append(f"RELATION_STATUT_INCONNU: {r['id']} -> {r.get('status')}")
        for side in ("from_unite", "to_unite"):
            if r.get(side) not in unit_ids and r.get(side) not in hyp_ids:
                errors.append(f"RELATION_UNITE_INCONNUE: {r['id']} -> {side}={r.get(side)}")
    lvl = {l["id"] for l in vocab.get("levels", [])}
    for u in vocab.get("units_prouvees", []):
        if u.get("niveau") not in lvl:
            errors.append(f"NIVEAU_INCONNU: {u['id']} -> {u.get('niveau')}")
    return errors

def main():
    vocab = json.loads(VOC.read_text(encoding="utf-8"))
    inv = json.loads(INV.read_text(encoding="utf-8"))
    if "--countercase" in sys.argv:
        bad = json.loads(json.dumps(vocab))
        bad["units_prouvees"].append({"id": "contre_cas_sans_preuve", "niveau": "evenement_note", "nom": "contre-cas",
            "status": "prouve", "concept_ids": ["harmony.function"], "conditions_emploi": [], "combinatoire_horizontale": "",
            "combinatoire_verticale": "", "transformations_attestees": [], "incompatibilites_prouvees": [], "preuves": []})
        bad["relations"].append({"id": "contre_cas_relation", "kind": "contenance", "type_hv": "imbrication",
            "from_unite": "contre_cas_sans_preuve", "to_unite": "evenement_attaque_duree", "status": "prouve"})
        errors = check(bad, inv)
        if errors:
            print("ROUGE (attendu) contre-cas r47 :")
            for e in errors: print(" -", e)
            return 1
        print("VERT inattendu sur contre-cas : GARDE-FOU DEFEKTUEUX")
        return 1
    errors = check(vocab, inv)
    if errors:
        print("ROUGE garde-fou r47 :")
        for e in errors: print(" -", e)
        return 1
    print(f"VERT garde-fou r47 : {len(vocab['units_prouvees'])} unités prouvées, {len(vocab['relations'])} relations, "
          f"{vocab['counts']['concepts_prouves_utilises_dans_au_moins_une_unite']} concepts prouvés utilisés.")
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
