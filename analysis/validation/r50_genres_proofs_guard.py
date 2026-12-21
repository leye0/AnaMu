"""Garde-fou r50 genres/idiomatismes : table fermée, preuve stricte, 0 analogie.

Vert seulement si : les 21 lignes nommées ont chacune une classe et >=1 fragment à
heading vérifiable ; tout prouve cite un détecteur des 41 v1, un témoin du dépôt
existant et un span (ligne numérique) valide dans l'analyse citée ; les lacunes
intro/couplet/refrain/bridge, solo nommé et rock/funk sans attestation sont nommées ;
0 promotion par analogie déclarée.

--countercase : injecte trois contre-cas (span absent, témoin hors dépôt, analogie
inventée) et exige le rouge nommé.
"""
import json
import re
import sys
import time
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
REG = ROOT / "analysis/knowledge/r50-genre-proofs.json"
DET = ROOT / "analysis/anamu_analysis/detectors.py"

EXPECTED = {
    "piano.latin_cycle_hand_role_split", "lacune.samba_bossa_clave_montuno_mh252_ar111",
    "harmony.jazz_guide_arrivals", "jazz.blues_comping_coordination",
    "jazz.rhythm_section_entry_alignment", "jazz.vocal_four_part_rhythm",
    "jazz.aaba_form_development", "jazz.extended_chords_ninth_to_thirteenth",
    "jazz.orchestra_project_vertical_chord_arrangement_function",
    "jazz.orchestra_vertical_chord_arrangement_function", "lacune.rock_funk",
    "lacune.formes_chanson_intro_couplet_refrain_bridge", "lacune.role_solo_nomme",
    "orchestration.reciprocal_exchange", "guitar.idiomatic_voicings",
    "piano.two_hand_keyboard_writing", "percussion.attack_layout",
    "voice.writing_tessitura_and_breath", "lacune.technique_violon",
    "arranging.vocal_groove_relay_across_voices",
    "electroacoustic.fixed_vs_live_association", "electroacoustic.sound_to_form_abstraction",
}
# le registre contient la forme exacte suivante (21 lignes) :
EXPECTED.discard("jazz.orchestra_project_vertical_chord_arrangement_function")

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

def check(data):
    errors = []
    dets41 = detectors_41()
    if len(dets41) != 41:
        errors.append(f"DETECTORS_COUNT: {len(dets41)} != 41")
    seen = {}
    for e in data.get("concepts") or []:
        cid = e.get("concept_id")
        if cid in seen:
            errors.append(f"CONCEPT_DUPLIQUE: {cid}")
        seen[cid] = e
        if cid not in EXPECTED:
            errors.append(f"CONCEPT_HORS_PERIMETRE: {cid}")
            continue
        if e.get("classe") not in ("prouve", "declare_seul", "sans_preuve", "hors_perimetre"):
            errors.append(f"CLASSE_ABSENTE_OU_INCONNUE: {cid} -> {e.get('classe')}")
        if not e.get("rationale") or len(e.get("rationale", "")) < 20:
            errors.append(f"DECISION_SANS_MOTIF: {cid}")
        frags = e.get("fragments_cours") or []
        if not frags:
            errors.append(f"FRAGMENT_CITE_ABSENT: {cid} (fragment cité obligatoire)")
        for f in frags:
            if f.get("heading") and f["heading"] not in headings_of(f.get("path", "")):
                errors.append(f"FRAGMENT_INTROUVABLE: {cid} :: {f.get('path')} :: {f.get('heading')}")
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
            if e.get("decision_code") != "a_prouve_localise":
                errors.append(f"PROUVE_CODE_DECISION_DIVERGENT: {cid} -> {e.get('decision_code')}")
        if e.get("classe") in ("sans_preuve", "hors_perimetre") and not str(e.get("decision_code", "")).startswith(("d_", "c_")):
            errors.append(f"SANS_PREUVE_SANS_DECISION_NOMMEE: {cid} -> {e.get('decision_code')}")
        if e.get("promotion_par_analogie"):
            errors.append(f"PROMOTION_PAR_ANALOGIE_INTERDITE: {cid}")
    missing = sorted(EXPECTED - set(seen))
    if missing:
        errors.append(f"CONCEPTS_MANQUANTS: {missing} ({len(missing)})")
    if len(seen) != len(EXPECTED):
        errors.append(f"PERIMETRE_COUNT: {len(seen)} != {len(EXPECTED)}")
    # lacunes nommées obligatoires
    for lac in ("lacune.formes_chanson_intro_couplet_refrain_bridge", "lacune.role_solo_nomme", "lacune.rock_funk"):
        e = seen.get(lac)
        if not e or e.get("classe") == "prouve":
            errors.append(f"LACUNE_NON_NOMMEE_OU_PROMUE: {lac}")
        elif "intro" not in str(e.get("rationale", "")).lower() and lac.endswith("bridge"):
            errors.append(f"LACUNE_FORMES_SANS_RATIONALE: {lac}")
    entries = data.get("concepts") or []
    recomputed = {
        "total": len(entries),
        "par_classe": dict(Counter(e.get("classe") for e in entries)),
        "par_decision": dict(Counter(e.get("decision_code") for e in entries)),
        "concepts_sans_classe": sum(1 for e in entries if e.get("classe") not in ("prouve", "declare_seul", "sans_preuve", "hors_perimetre")),
        "promotions_par_analogie": sum(1 for e in entries if e.get("promotion_par_analogie")),
    }
    declared = data.get("counts") or {}
    for k, v in recomputed.items():
        if declared.get(k) != v:
            errors.append(f"COMPTEUR_DIVERGENT: {k} declare={declared.get(k)} recalcule={v}")
    temps = data.get("temps_etapes_secondes") or []
    if not temps or any(not isinstance(t.get("secondes"), (int, float)) or t.get("secondes") < 0 for t in temps):
        errors.append("TEMPS_NON_PUBLIES")
    elif sum(t["secondes"] for t in temps) > 300:
        errors.append("TEMPS_HORS_ENVELOPPE")
    return errors

def main():
    t0 = time.time()
    data = json.loads(REG.read_text(encoding="utf-8"))
    if "--countercase" in sys.argv:
        results = {}
        bad = json.loads(json.dumps(data))
        tgt = next(e for e in bad["concepts"] if e["classe"] == "prouve")
        tgt["preuve_localisee"]["span"] = {"path": "analysis/examples/r50-preuves-genres-idiomatismes.md", "line": 99999}
        results["span_absent"] = check(bad)
        bad = json.loads(json.dumps(data))
        tgt = next(e for e in bad["concepts"] if e["classe"] == "prouve")
        tgt["preuve_localisee"]["temoin"] = "/tmp/hors-depot.mid"
        results["temoin_hors_depot"] = check(bad)
        bad = json.loads(json.dumps(data))
        tgt = next(e for e in bad["concepts"] if e["classe"] == "prouve")
        tgt["promotion_par_analogie"] = True
        bad["counts"]["promotions_par_analogie"] = 1
        results["analogie_inventee"] = check(bad)
        required = {"span_absent": "PROUVE_SPAN_LIGNE_INVALIDE",
                    "temoin_hors_depot": "PROUVE_TEMOIN_INTROUVABLE",
                    "analogie_inventee": "PROMOTION_PAR_ANALOGIE_INTERDITE"}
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
            print(f"ROUGE garde-fou r50 genres --countercase: non détectés {failures}")
            return 1
        print("VERT garde-fou r50 genres --countercase: tous les contre-cas détectés nommément.")
        return 0
    errors = check(data)
    if errors:
        print("ROUGE garde-fou r50 genres:")
        for e in errors:
            print(" -", e)
        return 1
    c = data["counts"]
    print(f"VERT garde-fou r50 genres : {c['total']} lignes classees "
          f"({c['par_classe'].get('prouve', 0)} prouve, {c['par_classe'].get('declare_seul', 0)} declare, "
          f"{c['par_classe'].get('sans_preuve', 0)} sans_preuve, {c['par_classe'].get('hors_perimetre', 0)} hors_perimetre), "
          f"0 promotion par analogie, lacunes chanson/solo/rock nommees ; garde en {time.time()-t0:.3f} s.")
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
