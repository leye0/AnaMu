"""Garde-fou r50 : preuves rythme/percussion (30 concepts, miroir borné de r49).

Vert seulement si : chaque concept du périmètre (rhythm.*/percussion.*/notation.* de
concepts.json + 5 nouveaux rythmiques de la couverture) a exactement une classe nommée ;
tout prouve cite un détecteur des 41 version 1, un témoin du dépôt existant et un span
(ligne numérique) dans l'analyse citée ; swing OPERC-160 publié en ticks/ratios exacts
sans promotion du swing perçu ; décisions (d) pour les reste audio/perceptifs.

--countercase : injecte trois contre-cas (span absent, témoin hors dépôt, ratio inventé)
et exige le rouge nommé.
"""
import json
import re
import sys
import time
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
REG = ROOT / "analysis/knowledge/r50-concept-proofs.json"
CONC = ROOT / "analysis/knowledge/concepts.json"
COV = ROOT / "analysis/knowledge/course-concepts-coverage.json"
DET = ROOT / "analysis/anamu_analysis/detectors.py"
R49 = ROOT / "analysis/knowledge/r49-concept-proofs.json"

EXTRA = ["jazz.rhythm_section_entry_alignment", "jazz.vocal_four_part_rhythm",
         "jazz.blues_comping_coordination", "arranging.vocal_groove_relay_across_voices",
         "piano.latin_cycle_hand_role_split"]
SWING_TEMOIN = "docs/courses/berklee-online/OPERC-160/swing-croches-trois-rapports.mid"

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

def perimeter(conc, cov):
    expected = {}
    for c in conc["concepts"]:
        if c["id"].startswith(("rhythm.", "percussion.", "notation.")):
            expected[c["id"]] = ("concepts_json", [{"path": s["path"], "heading": s.get("heading")} for s in c.get("sources") or []])
    newc = {n["id"]: n for n in cov["new_concepts_r49"]}
    for cid in EXTRA:
        nc = newc[cid]
        expected[cid] = ("nouveau_rhythmique_couverture", [{"path": f["path"], "heading": f["heading"]} for f in nc["fragments"]])
    return expected

def check(data, conc, cov):
    errors = []
    dets41 = detectors_41()
    if len(dets41) != 41:
        errors.append(f"DETECTORS_COUNT: {len(dets41)} != 41")
    expected = perimeter(conc, cov)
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
        if not e.get("rationale") or len(e.get("rationale", "")) < 20:
            errors.append(f"DECISION_SANS_MOTIF: {cid}")
        got = [{"path": f.get("path"), "heading": f.get("heading")} for f in e.get("fragments_cours") or []]
        if got != frags:
            errors.append(f"FRAGMENTS_DIVERGENTS: {cid}")
        for f in got:
            if f["heading"] and f["heading"] not in headings_of(f["path"]):
                errors.append(f"FRAGMENT_INTROUVABLE: {cid} :: {f['path']} :: {f['heading']}")
        if src == "nouveau_rhythmique_couverture" and not got:
            errors.append(f"CONCEPT_NOUVEAU_SANS_FRAGMENT: {cid}")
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
                temoin = str(p.get("temoin", ""))
                if not (ROOT / temoin).is_file():
                    errors.append(f"PROUVE_TEMOIN_INTROUVABLE: {cid} -> {temoin}")
                elif not (temoin.startswith("docs/courses/") or temoin.startswith("corpus/") or temoin.startswith("analysis/examples/")):
                    errors.append(f"PROUVE_TEMOIN_HORS_DEPOT: {cid} -> {temoin}")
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
        if e.get("classe") == "declare_seul" and not e.get("detecteurs"):
            errors.append(f"DECLARE_SANS_DETECTEUR: {cid}")
        if e.get("classe") == "declare_seul" and e.get("preuve_localisee") is not None:
            errors.append(f"DECLARE_AVEC_PREUVE_LOCALISEE: {cid}")
        if e.get("moderne") and e.get("classe") != "prouve" and not str(e.get("decision_code", "")).startswith("d_"):
            if cid not in ("rhythm.accent_grouping",):
                errors.append(f"MODERNE_SANS_DECISION_D: {cid} -> {e.get('decision_code')}")
    missing = sorted(set(expected) - set(seen))
    if missing:
        errors.append(f"CONCEPTS_MANQUANTS: {missing[:5]} ({len(missing)})")
    if len(seen) != len(expected):
        errors.append(f"PERIMETRE_COUNT: {len(seen)} != {len(expected)}")
    # swing OPERC-160 : ratios publiés exacts, jamais de swing perçu promu
    sw = data.get("swing_operc160") or {}
    if not (ROOT / SWING_TEMOIN).is_file():
        errors.append("SWING_TEMOIN_ABSENT")
    if sw.get("temoin") != SWING_TEMOIN:
        errors.append(f"SWING_TEMOIN_DIVERGENT: {sw.get('temoin')}")
    if sw.get("total_notes") != 144:
        errors.append(f"SWING_TOTAL_DIVERGENT: {sw.get('total_notes')} != 144")
    couples = sw.get("couples_ticks") or {}
    for key, want in (("section1", [240, 240]), ("section2", [320, 160]), ("section3", [288, 192])):
        if couples.get(key) != want:
            errors.append(f"RATIO_SWING_INVENTE_OU_DIVERGENT: {key} {couples.get(key)} != {want}")
    ratios = sw.get("ratios") or {}
    for key, want in (("section1", "1:1"), ("section2", "2:1"), ("section3", "3:2")):
        if ratios.get(key) != want:
            errors.append(f"RATIO_SWING_INVENTE_OU_DIVERGENT: {key} {ratios.get(key)} != {want}")
    if sw.get("canal") != 9 or sw.get("ppq") != 480 or sw.get("bpm") != 120:
        errors.append("SWING_INVARIANTS_DIVERGENTS")
    if sw.get("swing_percu_promu"):
        errors.append("SWING_PERCU_PROMU_INTERDIT: swing perçu inféré du MIDI quantifié")
    if not sw.get("limite") or "jamais" not in str(sw.get("limite")):
        errors.append("SWING_LIMITE_ABSENTE")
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
    # temps publiés sous enveloppe (garde-fou timeout 300 s)
    temps = data.get("temps_etapes_secondes") or []
    if not temps or any(not isinstance(t.get("secondes"), (int, float)) or t.get("secondes") < 0 for t in temps):
        errors.append("TEMPS_NON_PUBLIES")
    elif sum(t["secondes"] for t in temps) > 300:
        errors.append("TEMPS_HORS_ENVELOPPE")
    return errors

def main():
    t0 = time.time()
    data = json.loads(REG.read_text(encoding="utf-8"))
    conc = json.loads(CONC.read_text(encoding="utf-8"))
    cov = json.loads(COV.read_text(encoding="utf-8"))
    if "--countercase" in sys.argv:
        results = {}
        bad = json.loads(json.dumps(data))
        tgt = next(e for e in bad["concepts"] if e["classe"] == "prouve")
        tgt["preuve_localisee"]["span"] = {"path": "analysis/examples/r50-preuves-rythme-percussion.md", "line": 99999}
        results["span_absent"] = check(bad, conc, cov)
        bad = json.loads(json.dumps(data))
        tgt = next(e for e in bad["concepts"] if e["classe"] == "prouve")
        tgt["preuve_localisee"]["temoin"] = "/tmp/hors-depot.mid"
        results["temoin_hors_depot"] = check(bad, conc, cov)
        bad = json.loads(json.dumps(data))
        bad["swing_operc160"]["couples_ticks"]["section2"] = [300, 180]
        bad["swing_operc160"]["ratios"]["section2"] = "5:3"
        results["ratio_invente"] = check(bad, conc, cov)
        required = {"span_absent": "PROUVE_SPAN_LIGNE_INVALIDE",
                    "temoin_hors_depot": "PROUVE_TEMOIN_INTROUVABLE",
                    "ratio_invente": "RATIO_SWING_INVENTE_OU_DIVERGENT"}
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
            print(f"ROUGE garde-fou r50 preuves --countercase: non détectés {failures}")
            return 1
        print("VERT garde-fou r50 preuves --countercase: tous les contre-cas détectés nommément.")
        return 0
    errors = check(data, conc, cov)
    if errors:
        print("ROUGE garde-fou r50 preuves:")
        for e in errors:
            print(" -", e)
        return 1
    c = data["counts"]
    print(f"VERT garde-fou r50 preuves : {c['total']} concepts classes "
          f"({c['par_classe'].get('prouve', 0)} prouve, {c['par_classe'].get('declare_seul', 0)} declare_seul, "
          f"{c['par_classe'].get('sans_preuve', 0)} sans_preuve), swing OPERC-160 240/240, 320/160, 288/192 "
          f"publies sans swing percu promu, 0 sans classe ; garde en {time.time()-t0:.3f} s.")
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
