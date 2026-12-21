"""Garde-fou r49 : preuves des concepts modernes (236 = 220 + 16 nouveaux).

Vert seulement si : chaque concept du périmètre (concepts.json ∪
new_concepts_r49 de la couverture) a exactement une classe nommée
(prouve/declare_seul/sans_preuve) ; tout prouve cite un détecteur de
DETECTORS (41) version 1, un témoin du dépôt existant et un span
(ligne numérique) dans l'analyse citée ; tout concept moderne non
prouve porte une décision (d) motivée ; tout concept nouveau cite un
fragment de cours exact (path+heading) ; comptes fermés.

--countercase : injecte en mémoire cinq contre-cas et exige le rouge nommé.
"""
import json
import re
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
REG = ROOT / "analysis/knowledge/r49-concept-proofs.json"
CONC = ROOT / "analysis/knowledge/concepts.json"
COV = ROOT / "analysis/knowledge/course-concepts-coverage.json"
DET = ROOT / "analysis/anamu_analysis/detectors.py"

_lines = {}
def lines_of(path):
    if path not in _lines:
        _lines[path] = (ROOT / path).read_text(encoding="utf-8", errors="ignore").splitlines() if (ROOT / path).is_file() else None
    return _lines[path]

def headings_of(path):
    ls = lines_of(path)
    return {l.lstrip("#").strip() for l in ls if l.startswith("#")} if ls else set()

def detectors_41():
    text = DET.read_text(encoding="utf-8", errors="ignore")
    m = re.search(r"DETECTORS\s*=\s*\{(.*?)\n\}", text, re.S)
    return set(re.findall(r'"([a-z0-9_]+)"\s*:', m.group(1))) if m else set()

def check(data, conc, cov):
    errors = []
    dets41 = detectors_41()
    if len(dets41) != 41:
        errors.append(f"DETECTORS_COUNT: {len(dets41)} != 41")
    expected = {}
    for c in conc["concepts"]:
        expected[c["id"]] = ("concepts_json", [{"path": s["path"], "heading": s.get("heading")} for s in c.get("sources") or []])
    for nc in cov["new_concepts_r49"]:
        expected[nc["id"]] = ("nouveau_r49_couverture", [{"path": f["path"], "heading": f["heading"]} for f in nc["fragments"]])
    seen = {}
    for e in data.get("concepts") or []:
        cid = e.get("concept_id")
        if cid in seen:
            errors.append(f"CONCEPT_DUPLIQUE: {cid}")
        seen[cid] = e
        if cid not in expected:
            errors.append(f"CONCEPT_HORS_PERIMETRE: {cid}")
            continue
        src, frags = expected[cid]
        if e.get("source") != src:
            errors.append(f"SOURCE_DIVERGENTE: {cid} {e.get('source')} != {src}")
        if e.get("classe") not in ("prouve", "declare_seul", "sans_preuve"):
            errors.append(f"CLASSE_ABSENTE_OU_INCONNUE: {cid} -> {e.get('classe')}")
        if not e.get("decision_code") or not e.get("rationale") or len(e.get("rationale", "")) < 20:
            errors.append(f"DECISION_SANS_MOTIF: {cid}")
        # fragments exacts (aucun concept inventé)
        got = [{"path": f.get("path"), "heading": f.get("heading")} for f in e.get("fragments_cours") or []]
        if got != frags:
            errors.append(f"FRAGMENTS_DIVERGENTS: {cid}")
        for f in got:
            if f["heading"] and f["heading"] not in headings_of(f["path"]):
                errors.append(f"FRAGMENT_INTROUVABLE: {cid} :: {f['path']} :: {f['heading']}")
        if src == "nouveau_r49_couverture" and not got:
            errors.append(f"CONCEPT_NOUVEAU_SANS_FRAGMENT: {cid}")
        # détecteurs déclarés : tous dans DETECTORS v1
        for d in e.get("detecteurs") or []:
            if d.get("name") not in dets41 or d.get("version") != 1:
                errors.append(f"DETECTEUR_HORS_REGISTRE: {cid} -> {d.get('name')} v{d.get('version')}")
        if e.get("classe") == "prouve":
            p = e.get("preuve_localisee")
            if not p:
                errors.append(f"PROUVE_SANS_PREUVE_LOCALISEE: {cid}")
            else:
                if p.get("detecteur") not in dets41 or p.get("detecteur_version") != 1:
                    errors.append(f"PROUVE_DETECTEUR_INVALIDE: {cid} -> {p.get('detecteur')} v{p.get('detecteur_version')}")
                if not any(d.get("name") == p.get("detecteur") for d in e.get("detecteurs") or []):
                    errors.append(f"PROUVE_DETECTEUR_NON_DECLARE: {cid} -> {p.get('detecteur')}")
                if not (ROOT / str(p.get("temoin", ""))).is_file():
                    errors.append(f"PROUVE_TEMOIN_INTROUVABLE: {cid} -> {p.get('temoin')}")
                an = p.get("analyse") or {}
                als = lines_of(an.get("path", ""))
                if als is None or not isinstance(an.get("line"), int) or not (1 <= an["line"] <= len(als)):
                    errors.append(f"PROUVE_ANALYSE_LIGNE_INVALIDE: {cid} -> {an.get('path')}:{an.get('line')}")
                sp = p.get("span") or {}
                sls = lines_of(sp.get("path", ""))
                if sls is None or not isinstance(sp.get("line"), int) or not (1 <= sp["line"] <= len(sls)):
                    errors.append(f"PROUVE_SPAN_LIGNE_INVALIDE: {cid} -> {sp.get('path')}:{sp.get('line')}")
                elif sp.get("excerpt") and sls[sp["line"] - 1].strip()[:len(sp["excerpt"])] != sp["excerpt"]:
                    errors.append(f"PROUVE_SPAN_EXCERPT_DIVERGENT: {cid}")
                if als is not None and p.get("aiguille") and p["aiguille"] not in "\n".join(als):
                    errors.append(f"PROUVE_AIGUILLE_ABSENTE: {cid} -> {p.get('aiguille')}")
            if e.get("decision_code") != "a_prouve_localise":
                errors.append(f"PROUVE_CODE_DECISION_DIVERGENT: {cid} -> {e.get('decision_code')}")
        if e.get("classe") == "declare_seul":
            if not e.get("detecteurs"):
                errors.append(f"DECLARE_SANS_DETECTEUR: {cid}")
            if e.get("preuve_localisee") is not None:
                errors.append(f"DECLARE_AVEC_PREUVE_LOCALISEE: {cid}")
        if e.get("classe") == "sans_preuve" and src == "concepts_json" and e.get("detecteurs"):
            errors.append(f"SANS_PREUVE_AVEC_DETECTEUR: {cid}")
        if e.get("moderne") and e.get("classe") != "prouve" and not str(e.get("decision_code", "")).startswith("d_"):
            errors.append(f"MODERNE_SANS_DECISION_D: {cid} -> {e.get('decision_code')}")
    missing = sorted(set(expected) - set(seen))
    if missing:
        errors.append(f"CONCEPTS_MANQUANTS: {missing[:5]} ({len(missing)})")
    if len(seen) != len(expected):
        errors.append(f"PERIMETRE_COUNT: {len(seen)} != {len(expected)}")
    # lacunes modernes nommées, jamais promues en concepts
    lac = data.get("lacunes_modernes_non_concepts") or []
    if len(lac) < 2 or any(not str(x.get("decision_code", "")).startswith("d_") for x in lac):
        errors.append("LACUNES_MODERNES_SANS_DECISION_D")
    # comptes fermés
    entries = data.get("concepts") or []
    recomputed = {
        "total": len(entries),
        "par_classe": dict(Counter(e.get("classe") for e in entries)),
        "par_decision": dict(Counter(e.get("decision_code") for e in entries)),
        "par_source": dict(Counter(e.get("source") for e in entries)),
        "modernes": sum(1 for e in entries if e.get("moderne")),
        "modernes_sans_preuve_decision_d": sum(1 for e in entries if e.get("moderne") and str(e.get("decision_code", "")).startswith("d_")),
        "concepts_sans_classe": sum(1 for e in entries if e.get("classe") not in ("prouve", "declare_seul", "sans_preuve")),
    }
    declared = data.get("counts") or {}
    for k, v in recomputed.items():
        if declared.get(k) != v:
            errors.append(f"COMPTEUR_DIVERGENT: {k} declare={declared.get(k)} recalcule={v}")
    return errors

def main():
    data = json.loads(REG.read_text(encoding="utf-8"))
    conc = json.loads(CONC.read_text(encoding="utf-8"))
    cov = json.loads(COV.read_text(encoding="utf-8"))
    if "--countercase" in sys.argv:
        results = {}
        bad = json.loads(json.dumps(data)); del bad["concepts"][0]["classe"]
        results["sans_classe"] = check(bad, conc, cov)
        bad = json.loads(json.dumps(data))
        tgt = next(e for e in bad["concepts"] if e["classe"] == "prouve")
        tgt["preuve_localisee"]["detecteur"] = "detecteur_invente_xyz"
        results["prouve_detecteur_invente"] = check(bad, conc, cov)
        bad = json.loads(json.dumps(data))
        tgt = next(e for e in bad["concepts"] if e["source"] == "nouveau_r49_couverture")
        tgt["fragments_cours"] = []
        results["nouveau_sans_fragment"] = check(bad, conc, cov)
        bad = json.loads(json.dumps(data))
        tgt = next(e for e in bad["concepts"] if e["moderne"] and e["classe"] == "sans_preuve")
        tgt["decision_code"] = "b_declare_seul_detecteur_sans_span_localise"
        results["moderne_promu_ou_sans_d"] = check(bad, conc, cov)
        bad = json.loads(json.dumps(data)); bad["concepts"] = bad["concepts"][:-1]
        results["concept_manquant"] = check(bad, conc, cov)
        required = {"sans_classe": "CLASSE_ABSENTE_OU_INCONNUE",
                    "prouve_detecteur_invente": "PROUVE_DETECTEUR_INVALIDE",
                    "nouveau_sans_fragment": "CONCEPT_NOUVEAU_SANS_FRAGMENT",
                    "moderne_promu_ou_sans_d": "MODERNE_SANS_DECISION_D",
                    "concept_manquant": "CONCEPTS_MANQUANTS"}
        failures = []
        for name, errs in results.items():
            req = required[name]
            if errs and any(req in e for e in errs):
                print(f"ROUGE (attendu) contre-cas {name}:")
                for e in errs:
                    if req in e:
                        print(" -", e)
            else:
                failures.append(name)
                print(f"VERT INATTENDU contre-cas {name}: marque {req!r} absente ({errs!r})")
        if failures:
            print(f"ROUGE garde-fou r49 preuves --countercase: non détectés {failures}")
            return 1
        print("VERT garde-fou r49 preuves --countercase: tous les contre-cas détectés nommément.")
        return 0
    errors = check(data, conc, cov)
    if errors:
        print("ROUGE garde-fou r49 preuves:")
        for e in errors:
            print(" -", e)
        return 1
    c = data["counts"]
    print(f"VERT garde-fou r49 preuves : {c['total']} concepts classes "
          f"({c['par_classe'].get('prouve', 0)} prouve, {c['par_classe'].get('declare_seul', 0)} declare_seul, "
          f"{c['par_classe'].get('sans_preuve', 0)} sans_preuve), {c['modernes']} modernes "
          f"dont {c['modernes_sans_preuve_decision_d']} en décision (d), 0 sans classe.")
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
