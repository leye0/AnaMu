"""Garde-fou r49 : couverture complete cours->concepts.

Sans --countercase : vert seulement si 424/424 documents et 419/419
identites ont une ligne nommee (concept_atteste avec fragment
path+heading exact, ou lacune_nommee avec motif), 8 familles nommees
comme familles (aucun cours individuel cree), chaque concept nouveau
r49 cite >=1 fragment exact, chaque attestation existante correspond
a concepts.json sources, et les comptes sont fermes/reproductibles.

--countercase : injecte en memoire quatre contre-cas (document sans
couverture, concept nouveau sans fragment, famille declinee en cours
individuel, integration semantique affirmee sans concept cite) et
exige le rouge nomme (code 1).
"""
import csv
import json
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
MAP = ROOT / "analysis/knowledge/course-concepts-coverage.json"
CSV_PATH = ROOT / "analysis/knowledge/course-coverage.csv"
COV = ROOT / "analysis/knowledge/coverage.json"
CONC = ROOT / "analysis/knowledge/concepts.json"
EXPECTED_FAMILIES = {"PIxx-111", "PIxx-112", "PIxx-211", "PIxx-212",
                     "ILxx", "ENxx", "LMAS-xxx", "AMAS-xxx"}
EXPECTED_INSTITUTIONS = {"berklee": 135, "berklee-online": 21, "mcgill": 63,
                         "mit": 3, "udem": 185, "udem-supplementary": 17}


def headings_of(path):
    text = (ROOT / path).read_text(encoding="utf-8", errors="ignore")
    return {line.lstrip("#").strip() for line in text.splitlines() if line.startswith("#")}


def check(data, rows, cov, conc):
    errors = []
    docs = data.get("documents") or []
    by_path = {}
    for d in docs:
        p = d.get("path")
        if p in by_path:
            errors.append(f"DOCUMENT_DUPLIQUE: {p}")
        by_path[p] = d
        if d.get("statut_carte") not in ("concept_atteste", "lacune_nommee"):
            errors.append(f"DOCUMENT_SANS_COUVERTURE: {p} statut={d.get('statut_carte')}")
        if d.get("statut_carte") == "concept_atteste":
            if not d.get("attestations"):
                errors.append(f"INTEGRATION_SANS_CONCEPT_CITE: {p}")
            if d.get("lacune") is not None:
                errors.append(f"CONCEPT_ATTESTE_AVEC_LACUNE: {p}")
        if d.get("statut_carte") == "lacune_nommee":
            if d.get("attestations"):
                errors.append(f"LACUNE_AVEC_ATTESTATIONS: {p}")
            lac = d.get("lacune") or {}
            if not lac.get("id") or not lac.get("motif") or len(lac.get("motif", "")) < 20:
                errors.append(f"LACUNE_SANS_MOTIF: {p}")
        # exact fragment check (only when heading present)
        for a in d.get("attestations") or []:
            if a.get("path") != p:
                errors.append(f"ATTESTATION_HORS_DOCUMENT: {p} -> {a.get('path')}")
            if a.get("heading"):
                if a["heading"] not in headings_of(p):
                    errors.append(f"FRAGMENT_INTROUVABLE: {p} :: {a['heading']}")
            elif a.get("source_kind") == "r49_bounded_extraction":
                errors.append(f"CONCEPT_NOUVEAU_SANS_FRAGMENT: {a.get('concept_id')} dans {p}")
    if len(docs) != 424 or len(by_path) != 424:
        errors.append(f"DOCUMENTS_COUNT: {len(docs)} lignes / {len(by_path)} chemins != 424")
    csv_paths = {r["path"] for r in rows}
    if set(by_path) != csv_paths:
        errors.append(f"DOCUMENTS_VS_CSV: manquants={sorted(csv_paths - set(by_path))[:5]} "
                      f"supplementaires={sorted(set(by_path) - csv_paths)[:5]}")
    identities = {d.get("course_id") for d in docs}
    if len(identities) != 419:
        errors.append(f"IDENTITES_COUNT: {len(identities)} != 419")
    csv_ids = {r["course_id"] for r in rows}
    if identities != csv_ids:
        errors.append(f"IDENTITES_VS_CSV: ecart sym={sorted(identities ^ csv_ids)[:5]}")
    for row in rows:
        d = by_path.get(row["path"])
        if d and (d.get("course_id") != row["course_id"] or d.get("institution") != row["institution"]
                  or d.get("code") != row["code"] or int(d.get("fragment_count", -1)) != int(row["fragment_count"])):
            errors.append(f"DOCUMENT_DIVERGENT_CSV: {row['path']}")
    inst = Counter(d.get("institution") for d in docs)
    if dict(inst) != EXPECTED_INSTITUTIONS:
        errors.append(f"INSTITUTIONS_COUNT: {dict(inst)} != {EXPECTED_INSTITUTIONS}")
    # choice families: named as families, never individual courses/documents
    fams = data.get("choice_families") or []
    fam_codes = {f.get("code") for f in fams}
    if fam_codes != EXPECTED_FAMILIES or len(fams) != 8:
        errors.append(f"FAMILLES_COUNT: {sorted(fam_codes)} ({len(fams)}) != 8 familles attendues")
    for f in fams:
        if "unresolved_choice_family" not in str(f.get("state", "")):
            errors.append(f"FAMILLE_STATUT: {f.get('code')} -> {f.get('state')}")
        if f.get("statut_carte") != "famille_nommee_pas_cours_individuel":
            errors.append(f"FAMILLE_DECLINEE_EN_COURS: {f.get('code')}")
    doc_codes = {d.get("code") for d in docs}
    if doc_codes & EXPECTED_FAMILIES:
        errors.append(f"FAMILLE_COMME_COURS_INDIVIDUEL: {sorted(doc_codes & EXPECTED_FAMILIES)}")
    cov_fams = {f["code"] for f in cov.get("choice_families") or []}
    if cov_fams != EXPECTED_FAMILIES:
        errors.append(f"FAMILLES_COVERAGE_JSON_DIVERGENTES: {sorted(cov_fams)}")
    # existing attestations must match concepts.json sources exactly
    conc_sources = set()
    for c in conc["concepts"]:
        for s in c.get("sources") or []:
            if s["path"].startswith("docs/courses/"):
                conc_sources.add((c["id"], s["path"], s.get("heading")))
    for d in docs:
        for a in d.get("attestations") or []:
            if a.get("source_kind") == "existing_concepts_json":
                if (a.get("concept_id"), a.get("path"), a.get("heading")) not in conc_sources:
                    errors.append(f"ATTESTATION_EXISTANTE_HORS_CONCEPTS_JSON: {a.get('concept_id')} {d['path']}")
    # new concepts: >=1 exact fragment, no collision with concepts.json
    existing_ids = {c["id"] for c in conc["concepts"]}
    cited_new = Counter()
    for d in docs:
        for a in d.get("attestations") or []:
            if a.get("source_kind") == "r49_bounded_extraction":
                cited_new[a["concept_id"]] += 1
                if a["concept_id"] in existing_ids:
                    errors.append(f"CONCEPT_NOUVEAU_EN_COLLISION: {a['concept_id']}")
    for nc in data.get("new_concepts_r49") or []:
        if not nc.get("fragments"):
            errors.append(f"CONCEPT_NOUVEAU_SANS_FRAGMENT: {nc.get('id')}")
        if cited_new.get(nc["id"], 0) < 1:
            errors.append(f"CONCEPT_NOUVEAU_NON_CARTOGRAPHIE: {nc.get('id')}")
        for fr in nc.get("fragments") or []:
            if fr.get("heading") not in headings_of(fr["path"]):
                errors.append(f"CONCEPT_NOUVEAU_FRAGMENT_INTROUVABLE: {nc['id']} :: {fr.get('path')}")
    # closed counts
    c = data.get("counts") or {}
    recomputed = {
        "documents": len(docs),
        "identities": len(identities),
        "documents_concept_atteste": sum(1 for d in docs if d.get("statut_carte") == "concept_atteste"),
        "documents_lacune_nommee": sum(1 for d in docs if d.get("statut_carte") == "lacune_nommee"),
        "documents_sans_couverture": sum(1 for d in docs if d.get("statut_carte") not in ("concept_atteste", "lacune_nommee")),
        "attestations_existing_concepts_json": sum(1 for d in docs for a in d.get("attestations") or [] if a.get("source_kind") == "existing_concepts_json"),
        "attestations_r49_bounded_extraction": sum(1 for d in docs for a in d.get("attestations") or [] if a.get("source_kind") == "r49_bounded_extraction"),
        "fragments_cites_distincts": len({(a["path"], a["heading"]) for d in docs for a in d.get("attestations") or [] if a.get("heading")}),
        "new_concepts_r49": len(data.get("new_concepts_r49") or []),
        "choice_families": len(fams),
    }
    for k, v in recomputed.items():
        if c.get(k) != v:
            errors.append(f"COMPTEUR_DIVERGENT: {k} declare={c.get(k)} recalcule={v}")
    return errors


def main():
    data = json.loads(MAP.read_text(encoding="utf-8"))
    rows = list(csv.DictReader(open(CSV_PATH, encoding="utf-8")))
    cov = json.loads(COV.read_text(encoding="utf-8"))
    conc = json.loads(CONC.read_text(encoding="utf-8"))
    if "--countercase" in sys.argv:
        results = {}
        # (a) document sans couverture
        bad = json.loads(json.dumps(data)); bad["documents"][0]["statut_carte"] = None
        results["sans_couverture"] = check(bad, rows, cov, conc)
        # (b) concept nouveau sans fragment
        bad = json.loads(json.dumps(data))
        bad["new_concepts_r49"][0]["fragments"] = []
        results["concept_sans_fragment"] = check(bad, rows, cov, conc)
        # (c) famille declinee en cours individuel
        bad = json.loads(json.dumps(data))
        bad["choice_families"][0]["statut_carte"] = "cours_individuel"
        bad["documents"].append({**bad["documents"][0], "path": bad["documents"][0]["path"],
                                 "code": "PIxx-111", "course_id": "berklee:PIxx-111"})
        results["famille_declinee"] = check(bad, rows, cov, conc)
        # (d) integration affirmee sans concept cite
        bad = json.loads(json.dumps(data))
        tgt = next(d for d in bad["documents"] if d["statut_carte"] == "lacune_nommee")
        tgt["statut_carte"] = "concept_atteste"
        results["integration_sans_concept"] = check(bad, rows, cov, conc)
        required = {"sans_couverture": "DOCUMENT_SANS_COUVERTURE",
                    "concept_sans_fragment": "CONCEPT_NOUVEAU_SANS_FRAGMENT",
                    "famille_declinee": "FAMILLE_DECLINEE_EN_COURS",
                    "integration_sans_concept": "INTEGRATION_SANS_CONCEPT_CITE"}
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
            print(f"ROUGE garde-fou r49 --countercase: non detectes {failures}")
            return 1
        print("VERT garde-fou r49 --countercase: tous les contre-cas detectes nommemement.")
        return 0
    errors = check(data, rows, cov, conc)
    if errors:
        print("ROUGE garde-fou r49:")
        for e in errors:
            print(" -", e)
        return 1
    c = data["counts"]
    print(f"VERT garde-fou r49: {c['documents']}/424 documents, {c['identities']}/419 identites, "
          f"{c['documents_concept_atteste']} concept_atteste, {c['documents_lacune_nommee']} lacune_nommee, "
          f"{c['fragments_cites_distincts']} fragments cites distincts, "
          f"{c['new_concepts_r49']} concepts nouveaux r49, 8 familles.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
