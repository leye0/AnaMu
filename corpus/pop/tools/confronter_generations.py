#!/usr/bin/env python3
"""Confrontation déterministe prose générée (depuis paquet culturel)
vs analyse aveugle de référence (depuis audio), pour les 49 pièces.

Métriques par pièce, sans aucun appel LLM :
- rubriques 1-10 présentes dans chaque texte ;
- rappel/précision des horodatages mm:ss (tolérance ±15 s) ;
- concordance du tempo (BPM, ±10 % strict ou niveau double/demi) ;
- rappel des accords nommés (labels français et lettres normalisés) ;
- paroles : couverture lexicale des phrases horodatées du paquet dans
  la prose générée (pièces à lyrics embarqués seulement) ;
- proxy d'invention : termes d'instruments français présents dans la
  prose générée sans programme GM correspondant dans l'inventaire du
  paquet (liste de contrôle, pas un verdict).

Sorties : corpus/pop/genre/confrontation-generations.json et
analysis/examples/confrontation-generations-execution.md.
"""
import json
import re
import sys
from pathlib import Path

RACINE = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(RACINE / "analysis"))

BLIND = RACINE / "corpus/pop/llm-analysis-blind50"
GEN = RACINE / "corpus/pop/genre/analyses-depuis-culturel"
LECT = RACINE / "analysis/.cache/gen49/out"
OUT_JSON = RACINE / "corpus/pop/genre/confrontation-generations.json"
OUT_MD = RACINE / "analysis/examples/confrontation-generations-execution.md"

TS_RE = re.compile(r"\b(\d{1,2}):(\d{2})(?:[.,](\d))?\b")
HEAD_RE = re.compile(r"^\s*#{0,4}\s*(\d{1,2})\.\s+(.+)$", re.M)
BPM_RE = re.compile(r"`?(\d+(?:[.,]\d+)?)`?\s*[-–]?\s*BPM", re.I)
FR_ROOTS = {"Do": 0, "Ré": 2, "Mi": 4, "Fa": 5, "Sol": 7, "La": 9, "Si": 11}
FR_CHORD_RE = re.compile(
    r"\b(Do|Ré|Mi|Fa|Sol|La|Si)(♯|♭|#|b)?\s*(majeur|mineur|septième|diminué|augmenté)?\b")
LETTER_ROOTS = {"C": 0, "D": 2, "E": 4, "F": 5, "G": 7, "A": 9, "B": 11}
LETTER_CHORD_RE = re.compile(
    r"\b([A-G])(#|b)?(m7|maj7|min7|m|min|maj|dim|aug|sus2|sus4|7|9)?(?![a-zàâäéèêëîïôöùûüç])")

INSTRUMENTS = {
    "saxophone": ["sax"], "flûte": ["flute", "pan flute", "piccolo", "recorder"],
    "piano": ["piano"], "guitare": ["guitar"], "violon": ["violin"],
    "violoncelle": ["cello"], "trompette": ["trumpet"], "trombone": ["trombone"],
    "clarinette": ["clarinet"], "hautbois": ["oboe"], "basson": ["bassoon"],
    "chœur": ["choir"], "choeur": ["choir"], "chorale": ["choir"],
    "harmonica": ["harmonica"], "accordéon": ["accordion"],
    "harpe": ["harp"], "cuivres": ["brass", "trumpet", "trombone", "horn", "tuba"],
    "cordes": ["string"], "synthé": ["synth", "pad", "lead"], "synthe": ["synth", "pad", "lead"],
}
STOPWORDS = {"the", "and", "you", "that", "with", "this", "know", "like", "your",
             "have", "dont", "can't", "wasnt", "when", "what", "were",
             "pour", "avec", "dans", "sur", "les", "des", "une", "est", "qui"}


def _timestamps(texte):
    out = set()
    for m in TS_RE.finditer(texte):
        val = int(m.group(1)) * 60 + int(m.group(2))
        if m.group(3):
            val += int(m.group(3)) / 10
        out.add(round(val, 1))
    return out


def _recall(coverts, refs, tol=15.0):
    if not refs:
        return None
    hits = sum(1 for r in refs if any(abs(r - c) <= tol for c in coverts))
    return round(hits / len(refs), 3)


def _rubrics(texte):
    return sorted({int(m.group(1)) for m in HEAD_RE.finditer(texte) if 1 <= int(m.group(1)) <= 10})


def _tempi(texte):
    vals = []
    for m in BPM_RE.finditer(texte):
        try:
            vals.append(float(m.group(1).replace(",", ".")))
        except ValueError:
            continue
    return vals


def _tempo_statut(gen_tempi, blind_tempi):
    if not gen_tempi or not blind_tempi:
        return "absent"
    for g in gen_tempi:
        for b in blind_tempi:
            ratio = g / b if b else 0
            if 0.9 <= ratio <= 1.1:
                return "concordant"
            if 0.45 <= ratio <= 0.55 or 1.8 <= ratio <= 2.2:
                return "equivalent_niveau_double_demi"
    return "divergent"


def _quality_norm(raw):
    raw = (raw or "").lower()
    if raw in ("majeur", "maj", "major"):
        return "maj"
    if raw in ("mineur", "min", "m", "m7", "min7"):
        return "min"
    if raw in ("septième", "7", "9", "maj7"):
        return "7"
    if raw in ("diminué", "dim"):
        return "dim"
    if raw in ("augmenté", "aug"):
        return "aug"
    return ""


def _chords(texte):
    out = set()
    for m in FR_CHORD_RE.finditer(texte):
        root = FR_ROOTS[m.group(1)]
        if m.group(2) in ("♯", "#"):
            root = (root + 1) % 12
        elif m.group(2) in ("♭", "b"):
            root = (root - 1) % 12
        out.add(f"{root}:{_quality_norm(m.group(3))}")
    for m in LETTER_CHORD_RE.finditer(texte):
        quality = m.group(3) or ""
        if not quality:
            ctx = texte[max(0, m.start() - 14):m.end() + 14]
            if not any(sep in ctx for sep in ("–", "→", "/", ",")):
                continue
        root = LETTER_ROOTS[m.group(1)]
        if m.group(2) == "#":
            root = (root + 1) % 12
        elif m.group(2) == "b":
            root = (root - 1) % 12
        out.add(f"{root}:{_quality_norm(quality)}")
    # les racines seules (sans qualité) ne comptent que si la même racine
    # n'est pas déjà couverte avec une qualité : on garde les deux formes
    return out


def _paquet(code):
    from anamu_analysis.cultural_elements import transform_file

    path = LECT / code / "lecture.json"
    if not path.exists():
        return None
    try:
        return transform_file(path)
    except Exception:
        return None


def main():
    from anamu_analysis.cultural_elements import transform_file  # noqa: F401 (import précoce)

    rows, manquantes = [], []
    for blind_path in sorted(BLIND.glob("a*.md")):
        code = blind_path.stem
        gen_path = GEN / f"{code}-depuis-culturel.md"
        blind = blind_path.read_text(encoding="utf-8")
        if not gen_path.exists() or gen_path.stat().st_size <= 1000:
            manquantes.append(code)
            continue
        gen = gen_path.read_text(encoding="utf-8")
        blind_rub, gen_rub = _rubrics(blind), _rubrics(gen)
        blind_ts, gen_ts = _timestamps(blind), _timestamps(gen)
        blind_ch, gen_ch = _chords(blind), _chords(gen)
        paquet = _paquet(code)
        phrases, gm_names = [], []
        if paquet is not None:
            phrases = paquet["blocs"]["identification"].get("phrases_horodatees") or []
            for row in paquet["blocs"].get("orchestration_gm_declaree") or []:
                gm_names += [n.lower() for n in row.get("noms_gm1") or []]
        gen_lower = gen.lower()
        # paroles : couverture lexicale des phrases du paquet
        lyric_cov, lyric_words_n = None, 0
        if phrases:
            words = set()
            for phrase in phrases[:8]:
                for w in re.findall(r"[a-zàâäéèêëîïôöùûüç']{5,}", phrase["texte"].lower()):
                    if w.strip("'") not in STOPWORDS:
                        words.add(w.strip("'"))
            lyric_words_n = len(words)
            if words:
                lyric_cov = round(sum(1 for w in words if w in gen_lower) / len(words), 3)
        # proxy d'invention d'instruments
        flags = []
        for terme, marques in INSTRUMENTS.items():
            if terme in gen_lower and not any(any(mk in nom for mk in marques) for nom in gm_names):
                flags.append(terme)
        rows.append({
            "code": code,
            "rubriques_blind": blind_rub, "rubriques_gen": gen_rub,
            "rubriques_communes": len(set(blind_rub) & set(gen_rub)),
            "ts_blind": len(blind_ts), "ts_gen": len(gen_ts),
            "ts_rappel_15s": _recall(gen_ts, blind_ts),
            "ts_precision_15s": _recall(blind_ts, gen_ts),
            "tempo_blind": _tempi(blind), "tempo_gen": _tempi(gen),
            "tempo_statut": _tempo_statut(_tempi(gen), _tempi(blind)),
            "accords_blind": len(blind_ch), "accords_gen": len(gen_ch),
            "accords_rappel": (round(len(blind_ch & gen_ch) / len(blind_ch), 3)
                               if blind_ch else None),
            "paroles_phrases_paquet": len(phrases),
            "paroles_couverture_lexicale": lyric_cov,
            "paroles_mots_distincts": lyric_words_n,
            "instruments_sans_programme_paquet": sorted(set(flags)),
        })

    def moyenne(key, subset):
        vals = [r[key] for r in subset if r[key] is not None]
        return round(sum(vals) / len(vals), 3) if vals else None

    agregees = {
        "pieces_confrontees": len(rows),
        "pieces_sans_generation": manquantes,
        "rubriques_communes_moyenne": moyenne("rubriques_communes", rows),
        "ts_rappel_moyen": moyenne("ts_rappel_15s", rows),
        "ts_precision_moyen": moyenne("ts_precision_15s", rows),
        "tempo_statuts": {s: sum(1 for r in rows if r["tempo_statut"] == s)
                          for s in ("concordant", "equivalent_niveau_double_demi", "divergent", "absent")},
        "accords_rappel_moyen": moyenne("accords_rappel", rows),
        "paroles_pieces": sum(1 for r in rows if r["paroles_phrases_paquet"]),
        "paroles_couverture_moyenne": moyenne("paroles_couverture_lexicale", rows),
        "pieces_avec_flags_invention": sum(1 for r in rows if r["instruments_sans_programme_paquet"]),
    }
    doc = {"schema_version": "anamu.confrontation-generations/1", "date": "2026-12-24",
           "methode": ("Métriques déterministes sans appel LLM : rubriques, horodatages "
                       "(tolérance 15 s), tempo (10 % ou niveau double/demi), accords "
                       "normalisés, couverture lexicale des phrases de paroles du paquet, "
                       "proxy d'invention d'instruments (terme français sans programme GM "
                       "correspondant dans l'inventaire du paquet)."),
           "agregees": agregees, "pieces": rows}
    OUT_JSON.write_text(json.dumps(doc, ensure_ascii=False, indent=1), encoding="utf-8")

    lines = [
        "# Confrontation générations LLM (depuis culturel) vs aveugles Gemini — 49 pièces",
        "",
        "Métriques déterministes du 24 décembre 2026",
        "(`corpus/pop/tools/confronter_generations.py`, sortie",
        "`corpus/pop/genre/confrontation-generations.json`).",
        "Aucun appel LLM dans la confrontation.",
        "",
        f"- Pièces confrontées : {agregees['pieces_confrontees']}/49 "
        f"(sans génération : {manquantes or 'aucune'})",
        f"- Rubriques communes (moy.) : {agregees['rubriques_communes_moyenne']}/10",
        f"- Horodatages : rappel {agregees['ts_rappel_moyen']}, précision {agregees['ts_precision_moyen']} (tolérance ±15 s)",
        f"- Tempo : {agregees['tempo_statuts']}",
        f"- Accords : rappel moyen {agregees['accords_rappel_moyen']}",
        f"- Paroles : {agregees['paroles_pieces']} pièces avec phrases horodatées, "
        f"couverture lexicale moyenne {agregees['paroles_couverture_moyenne']}",
        f"- Proxy invention : {agregees['pieces_avec_flags_invention']} pièces avec ≥1 terme d'instrument sans programme GM au paquet",
        "",
        "| Pièce | Rubr. communes | Rappel ts | Tempo | Rappel accords | Paroles (phrases/couv.) | Flags invention |",
        "|---|---:|---:|---|---:|---|---|",
    ]
    for r in rows:
        lines.append(
            f"| {r['code']} | {r['rubriques_communes']}/10 | {r['ts_rappel_15s']} | "
            f"{r['tempo_statut']} | {r['accords_rappel']} | "
            f"{r['paroles_phrases_paquet']}/{r['paroles_couverture_lexicale']} | "
            f"{', '.join(r['instruments_sans_programme_paquet']) or '—'} |")
    lines += [
        "",
        "Limites : les métriques mesurent la présence de faits datés et de noms",
        "d'accords, pas la justesse musicale des interprétations ; le proxy",
        "d'invention est une liste de contrôle lexicale (synonymes français/GM",
        "non couverts possibles). La relecture qualitative pièce par pièce",
        "reste le complément de cette grille.",
    ]
    OUT_MD.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(json.dumps(agregees, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
