"""Garde-fou r48 : registre de décisions des 164 concepts, promotions
uniquement sur double preuve (inventaire prouve + temoin d'imbrication
relue vers une unite prouvee), aucun declare_seul/sans_preuve/hors
perimetre promu.

Sans --countercase : vert seulement si 164/164 decisions nommees sans
doublon, temoins des promotions existants et relus a la ligne citee,
aucun concept non promu au vocabulaire /2 hors double preuve.
--countercase : injecte en memoire la promotion d'un concept
declare_seul/hors perimetre (audio.signal_energy) et d'un sans_preuve
(harmony.function) sans temoin valide ; exige le rouge nomme (code 1).
"""
import json, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
VOC = ROOT / "analysis/knowledge/composition_vocabulary.json"
DEC = ROOT / "analysis/knowledge/composition_promotion_decisions.json"
INV = ROOT / "analysis/knowledge/composition_inventory.json"
HORS_PREFIXES = ("audio.", "spectral")


def _hors(cid):
    return cid.startswith(HORS_PREFIXES) or "spectral" in cid or "microtonal" in cid


def check(vocab, dec, inv):
    errors = []
    status = {c["concept_id"]: c for c in inv["concepts"]}
    det = {c["concept_id"]: {d["name"] for d in c.get("detectors") or []} for c in inv["concepts"]}
    decisions = dec.get("decisions") or []
    by_id = {}
    for d in decisions:
        cid = d.get("concept_id")
        if cid in by_id:
            errors.append(f"DECISION_DUPLIQUEE: {cid}")
        by_id[cid] = d
        if not d.get("rationale"):
            errors.append(f"DECISION_SANS_RATIONALE: {cid}")
        if cid not in status:
            errors.append(f"DECISION_HORS_INVENTAIRE: {cid}")
        elif d.get("statut_inventaire") != status[cid]["status"]:
            errors.append(f"DECISION_STATUT_DIVERGENT: {cid}")
        if bool(d.get("hors_perimetre")) != _hors(cid):
            errors.append(f"DECISION_HORS_PERIMETRE_DIVERGENT: {cid}")
    if len(decisions) != 164 or len(by_id) != 164:
        errors.append(f"DECISIONS_COUNT: {len(decisions)} lignes, {len(by_id)} concepts != 164")
    # Catalogue d'origine (vocabulaire /1) = 164 concepts hors unites ; en /2,
    # le concept promu en sort : l'union catalogue actuel + promus doit valoir 164.
    catalogue = {e["concept_id"] for e in vocab.get("catalogue_sans_combinatoire_prouvee_dans_cette_synthese") or []}
    promoted = {c for u in vocab.get("units_prouvees") or []
                for c in (u.get("concept_ids") or []) if (u.get("promotion_r48") or {})}
    if promoted:
        if catalogue & promoted:
            errors.append(f"CONCEPT_PROMU_ENCORE_CATALOGUE: {sorted(catalogue & promoted)}")
        if len(catalogue | promoted) != 164:
            errors.append(f"CATALOGUE_PROMUS_COUNT: {len(catalogue | promoted)} != 164")
    else:
        if len(catalogue) != 164:
            errors.append(f"CATALOGUE_COUNT: {len(catalogue)} != 164")
    for cid, d in by_id.items():
        if d.get("decision") == "promu_double_preuve":
            if status[cid]["status"] != "prouve":
                errors.append(f"PROMU_NON_PROUVE: {cid} ({status[cid]['status']})")
            if _hors(cid) or d.get("hors_perimetre"):
                errors.append(f"PROMU_HORS_PERIMETRE: {cid}")
            tem = d.get("temoin") or {}
            if not tem.get("path") or not tem.get("line") or tem.get("concept_id") != cid:
                errors.append(f"PROMU_TEMOIN_INCOMPLET: {cid}")
            elif not d.get("unite_prouvee_nommee"):
                errors.append(f"PROMU_SANS_UNITE_NOMMEE: {cid}")
            else:
                p = ROOT / str(tem["path"])
                if not p.is_file():
                    errors.append(f"PROMU_TEMOIN_INTROUVABLE: {cid} -> {tem['path']}")
                else:
                    lines = p.read_text(encoding="utf-8", errors="ignore").splitlines()
                    if not (1 <= int(tem["line"]) <= len(lines)):
                        errors.append(f"PROMU_TEMOIN_LIGNE_INVALIDE: {cid} -> {tem['path']}:{tem['line']}")
                    elif cid not in lines[int(tem["line"]) - 1]:
                        errors.append(f"PROMU_TEMOIN_SANS_CONCEPT_ID: {cid} -> {tem['path']}:{tem['line']}")
            if cid not in promoted:
                errors.append(f"DECISION_PROMU_ABSENT_DU_VOCABULAIRE: {cid}")
        elif cid in promoted:
            errors.append(f"CONCEPT_PROMU_SANS_DOUBLE_PREUVE: {cid} ({d.get('decision')})")
    # Tout concept porte par une unite r48 doit avoir preuve inventaire coherente.
    for u in vocab.get("units_prouvees") or []:
        if not u.get("promotion_r48"):
            continue
        for cid in u.get("concept_ids") or []:
            if cid not in status or status[cid]["status"] != "prouve":
                errors.append(f"UNITE_R48_NON_PROUVE: {u['id']} -> {cid}")
            if _hors(cid):
                errors.append(f"UNITE_R48_HORS_PERIMETRE: {u['id']} -> {cid}")
            for pr in u.get("preuves") or []:
                if pr.get("concept_id") == cid and pr.get("detector") not in det.get(cid, set()):
                    errors.append(f"UNITE_R48_DETECTEUR_HORS_INVENTAIRE: {u['id']} -> {cid}:{pr.get('detector')}")
    hyp_concepts = {str(c)["concept_id"] if isinstance(c, dict) else str(c)
                    for h in vocab.get("unites_hypotheses") or [] for c in (h.get("concept_ids") or [])}
    extra_promoted = promoted - set(by_id)
    for cid in sorted(extra_promoted):
        errors.append(f"PROMU_SANS_DECISION: {cid}")
    return errors


def main():
    vocab = json.loads(VOC.read_text(encoding="utf-8"))
    dec = json.loads(DEC.read_text(encoding="utf-8"))
    inv = json.loads(INV.read_text(encoding="utf-8"))
    if "--countercase" in sys.argv:
        bad_v = json.loads(json.dumps(vocab))
        bad_d = json.loads(json.dumps(dec))
        base_unit = {"id": "contre_cas_r48", "niveau": "evenement_note", "nom": "contre-cas",
                     "status": "prouve", "concept_ids": ["audio.signal_energy", "harmony.function"],
                     "conditions_emploi": [], "combinatoire_horizontale": "",
                     "combinatoire_verticale": "", "transformations_attestees": [],
                     "incompatibilites_prouvees": [], "preuves": [],
                     "promotion_r48": {"decision": "promu_double_preuve"}}
        bad_v["units_prouvees"].append(base_unit)
        for d in bad_d["decisions"]:
            if d["concept_id"] == "audio.signal_energy":
                d["decision"] = "promu_double_preuve"
                d["temoin"] = {"path": "analysis/examples/harmony.md", "line": 27, "concept_id": "audio.signal_energy"}
                d["unite_prouvee_nommee"] = "contre_cas_r48"
        errors = check(bad_v, bad_d, inv)
        if errors:
            print("ROUGE (attendu) contre-cas r48 :")
            for e in errors:
                print(" -", e)
            return 1
        print("VERT inattendu sur contre-cas : GARDE-FOU DEFEKTUEUX")
        return 1
    errors = check(vocab, dec, inv)
    if errors:
        print("ROUGE garde-fou r48 :")
        for e in errors:
            print(" -", e)
        return 1
    from collections import Counter
    counts = Counter(d["decision"] for d in dec["decisions"])
    total_promoted = sum(1 for d in dec["decisions"] if d["decision"] == "promu_double_preuve")
    print(f"VERT garde-fou r48 : {len(dec['decisions'])}/164 decisions nommees, "
          f"{total_promoted} promotion(s) double preuve, compteurs {dict(counts)}.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
