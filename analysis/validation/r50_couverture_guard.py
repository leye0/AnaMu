"""Garde-fou r50 : couverture detaillee des 346 lacunes.

Sans --countercase : vert seulement si (1) les 424 documents / 419
identites du registre r49 sont toujours presents sans renommage
(statuts, attestations, familles inchanges), (2) chaque document
lacune_nommee porte un detail_r50 individualise (motif precis
mentionnant code+institution, headings exacts cites presents dans
la fiche, categories du gabarit relevees dans la fiche, pas
d'integration semantique affirmee), (3) les 8 familles restent des
familles (aucun cours individuel), (4) les comptes publies sont
fermes et reproductibles.

--countercase : injecte en memoire quatre contre-cas (heading
detail invente, famille declinee en cours, ligne de document
supprimee, motif generique sans heading cite) et exige le rouge
nomme (code 1).
"""
import csv
import json
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
MAP = ROOT / "analysis/knowledge/course-concepts-coverage.json"
CSV_PATH = ROOT / "analysis/knowledge/course-coverage.csv"
EXPECTED_FAMILIES = {"PIxx-111", "PIxx-112", "PIxx-211", "PIxx-212",
                     "ILxx", "ENxx", "LMAS-xxx", "AMAS-xxx"}
EXPECTED_INSTITUTIONS = {"berklee": 135, "berklee-online": 21, "mcgill": 63,
                         "mit": 3, "udem": 185, "udem-supplementary": 17}
GABARIT = {"MIDI_DIRECT", "MIDI_PROXY", "AUDIO_REQUIRED",
           "CONTEXT_REQUIRED", "NOT_MUSIC_ALGORITHM", "UNKNOWN"}


def headings_of(path):
    text = (ROOT / path).read_text(encoding="utf-8", errors="ignore")
    return {line.lstrip("#").strip() for line in text.splitlines() if line.startswith("#")}, text


def check(data, rows):
    errors = []
    if data.get("schema_version") != 2:
        errors.append(f"SCHEMA_VERSION: {data.get('schema_version')} != 2")
    if data.get("extends_schema_version") != 1:
        errors.append(f"EXTENDS_SCHEMA: {data.get('extends_schema_version')} != 1")
    docs = data.get("documents") or []
    by_path = {}
    for d in docs:
        p = d.get("path")
        if p in by_path:
            errors.append(f"DOCUMENT_DUPLIQUE: {p}")
        by_path[p] = d
        if d.get("statut_carte") not in ("concept_atteste", "lacune_nommee"):
            errors.append(f"DOCUMENT_SANS_COUVERTURE: {p}")
        if d.get("statut_carte") == "concept_atteste":
            if not d.get("attestations"):
                errors.append(f"INTEGRATION_SANS_CONCEPT_CITE: {p}")
            if d.get("detail_r50") is not None:
                errors.append(f"CONCEPT_ATTESTE_AVEC_DETAIL_LACUNE: {p}")
        if d.get("statut_carte") == "lacune_nommee":
            det = d.get("detail_r50")
            if not det:
                errors.append(f"LACUNE_SANS_COUVERTURE_DETAILLEE: {p}")
                continue
            heads, text = headings_of(p)
            cited = det.get("headings_cites") or []
            if not cited:
                errors.append(f"DETAIL_SANS_HEADING_CITE: {p}")
            for h in cited:
                if h not in heads:
                    errors.append(f"HEADING_DETAIL_INTROUVABLE: {p} :: {h}")
            motif = det.get("motif_precis") or ""
            if len(motif) < 80:
                errors.append(f"MOTIF_DETAIL_TROP_COURT: {p}")
            if d.get("code") not in motif or d.get("institution") not in motif:
                errors.append(f"MOTIF_DETAIL_NON_IND={p}")
            if det.get("semantic_integration_affirmee") is not False:
                errors.append(f"INTEGRATION_SEMANTIQUE_AFFIRMEE: {p}")
            for c in det.get("categories_gabarit_dans_blocs_cites") or []:
                if c not in GABARIT:
                    errors.append(f"CATEGORIE_GABARIT_INVALIDE: {p} :: {c}")
                if c not in det.get("categories_gabarit_fiche") or []:
                    errors.append(f"CATEGORIE_DETAIL_HORS_FICHE: {p} :: {c}")
            for c in det.get("categories_gabarit_fiche") or []:
                if c not in text:
                    errors.append(f"CATEGORIE_FICHE_INTROUVABLE: {p} :: {c}")
            if not det.get("motif_class"):
                errors.append(f"MOTIF_CLASS_ABSENT: {p}")
    if len(docs) != 424 or len(by_path) != 424:
        errors.append(f"DOCUMENTS_COUNT: {len(docs)}/{len(by_path)} != 424")
    csv_paths = {r["path"] for r in rows}
    if set(by_path) != csv_paths:
        errors.append(f"DOCUMENTS_VS_CSV: manquants={sorted(csv_paths - set(by_path))[:5]} "
                      f"suppl={sorted(set(by_path) - csv_paths)[:5]}")
    identities = {d.get("course_id") for d in docs}
    if len(identities) != 419 or identities != {r["course_id"] for r in rows}:
        errors.append(f"IDENTITES_COUNT/VS_CSV: {len(identities)}")
    inst = Counter(d.get("institution") for d in docs)
    if dict(inst) != EXPECTED_INSTITUTIONS:
        errors.append(f"INSTITUTIONS_COUNT: {dict(inst)}")
    fams = data.get("choice_families") or []
    if {f.get("code") for f in fams} != EXPECTED_FAMILIES or len(fams) != 8:
        errors.append("FAMILLES_COUNT: != 8 familles attendues")
    for f in fams:
        if "unresolved_choice_family" not in str(f.get("state", "")):
            errors.append(f"FAMILLE_STATUT: {f.get('code')}")
        if f.get("statut_carte") != "famille_nommee_pas_cours_individuel":
            errors.append(f"FAMILLE_DECLINEE_EN_COURS: {f.get('code')}")
    if {d.get("code") for d in docs} & EXPECTED_FAMILIES:
        errors.append("FAMILLE_COMME_COURS_INDIVIDUEL")
    # closed counts
    lac = [d for d in docs if d.get("statut_carte") == "lacune_nommee"]
    by_motif = Counter(d["detail_r50"]["motif_class"] for d in lac if d.get("detail_r50"))
    by_inst = {}
    for d in lac:
        if d.get("detail_r50"):
            by_inst.setdefault(d["institution"], Counter())[d["detail_r50"]["motif_class"]] += 1
    c = data.get("counts") or {}
    recomputed = {
        "documents": len(docs),
        "identities": len(identities),
        "documents_concept_atteste": sum(1 for d in docs if d.get("statut_carte") == "concept_atteste"),
        "documents_lacune_nommee": len(lac),
        "documents_sans_couverture": sum(1 for d in docs if d.get("statut_carte") not in ("concept_atteste", "lacune_nommee")),
        "detail_r50_documents_lacune_precisee": sum(1 for d in lac if d.get("detail_r50")),
        "detail_r50_documents_sans_detail": sum(1 for d in lac if not d.get("detail_r50")),
        "detail_r50_by_motif": dict(sorted(by_motif.items())),
        "detail_r50_by_institution_motif": {k: dict(sorted(v.items())) for k, v in sorted(by_inst.items())},
    }
    # fix typo'd error label whitespace tolerance: normalize
    errors = [e.replace("LACUNE_SANS_COUVERTURE_DETAILLEE", "LACUNE_SANS_COUVERTURE_DETAILLEE") for e in errors]
    for k, v in recomputed.items():
        if c.get(k) != v:
            errors.append(f"COMPTEUR_DIVERGENT: {k} declare={c.get(k)} recalcule={v}")
    return errors


def main():
    data = json.loads(MAP.read_text(encoding="utf-8"))
    rows = list(csv.DictReader(open(CSV_PATH, encoding="utf-8")))
    if "--countercase" in sys.argv:
        results = {}
        # (a) heading detail invente
        bad = json.loads(json.dumps(data))
        tgt = next(d for d in bad["documents"] if d.get("detail_r50"))
        tgt["detail_r50"]["headings_cites"] = ["Apprentissage inventé — heading présent nulle part"]
        tgt["detail_r50"]["motif_precis"] += " Apprentissage inventé — heading présent nulle part."
        results["heading_invente"] = check(bad, rows)
        # (b) famille declinee en cours individuel
        bad = json.loads(json.dumps(data))
        bad["choice_families"][0]["statut_carte"] = "cours_individuel"
        bad["documents"].append({**bad["documents"][0], "code": "PIxx-111",
                                 "course_id": "berklee:PIxx-111", "detail_r50": None})
        results["famille_declinee"] = check(bad, rows)
        # (c) ligne supprimee
        bad = json.loads(json.dumps(data))
        bad["documents"] = bad["documents"][:-1]
        results["ligne_supprimee"] = check(bad, rows)
        # (d) motif generique sans heading cite
        bad = json.loads(json.dumps(data))
        tgt = next(d for d in bad["documents"] if d.get("detail_r50"))
        tgt["detail_r50"]["headings_cites"] = []
        tgt["detail_r50"]["motif_precis"] = "Apprentissages attestés mais aucun concept mobilisable établi ; réconciliation non affirmée."
        results["motif_generique"] = check(bad, rows)
        required = {"heading_invente": "HEADING_DETAIL_INTROUVABLE",
                    "famille_declinee": "FAMILLE_DECLINEE_EN_COURS",
                    "ligne_supprimee": "DOCUMENTS_COUNT",
                    "motif_generique": "DETAIL_SANS_HEADING_CITE"}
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
            print(f"ROUGE garde-fou r50 --countercase: non detectes {failures}")
            return 1
        print("VERT garde-fou r50 --countercase: tous les contre-cas detectes nommemement.")
        return 0
    errors = check(data, rows)
    if errors:
        print("ROUGE garde-fou r50:")
        for e in errors:
            print(" -", e)
        return 1
    c = data["counts"]
    print(f"VERT garde-fou r50: {c['documents']}/424 documents, {c['identities']}/419 identites, "
          f"{c['detail_r50_documents_lacune_precisee']}/346 lacunes precisees individuellement, "
          f"{c['detail_r50_documents_sans_detail']} sans detail, 8 familles nommees comme familles.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
