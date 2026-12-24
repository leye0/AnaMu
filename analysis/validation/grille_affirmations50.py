"""Grille affirmation-par-affirmation des 50 analyses LLM aveugles.

Extraction reproductible (aucun LLM, aucun moteur lancé) : chaque bullet
des 50 fichiers ``corpus/pop/llm-analysis-blind50/a*.md`` devient une
affirmation datée, classée en famille de sujet, puis rattachée sous elle
même à : concept(s) de ``concepts.json`` (+ cours path/heading qui les
motivent) et capacité moteur (scope lecture / détecteur tronqué en
lecture / complet seulement / sans détecteur). Le verdict est une
**capacité déclarée**, pas un jugement musical pièce par pièce : il dit
si notre matière + analyse peuvent soutenir ce type d’affirmation,
titre exact de section ouverte, pas un taux de réussite.
"""
import json
import re
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
BLIND = ROOT / "corpus/pop/llm-analysis-blind50"
CONCEPTS = ROOT / "analysis/knowledge/concepts.json"
OUT_JSON = ROOT / "corpus/pop/genre/grille-affirmations-50.json"
OUT_MD = ROOT / "analysis/examples/grille-affirmations-50.md"

READING = {
    "motif_family_context", "sonority_candidates", "tonal_continuation",
    "tonal_context", "cadential_context", "rhythmic_context",
    "event_inventory", "notated_timing", "velocity_commands", "sustain_commands",
}
PARTIAL_CONCEPTS = {
    "motif_family_context": {"motif.autonomous_families"},
    "rhythmic_context": {"rhythm.interlayer_timing", "rhythm.subdivision_alternatives"},
}

# famille -> (concepts primaires, mots-clés de classement dans le bullet)
FAMILIES = {
    "identification_tempo_metre": (
        ["rhythm.notated_grid"],
        ["tempo", "bpm", "mesure", "pulsation", "mètre", "signature", "durée", "4/4", "3/4", "6/8"]),
    "identification_tonalite_mode": (
        ["harmony.modal_bass_center", "harmony.tonal_installation_evidence",
         "harmony.modulation", "harmony.tonicization"],
        ["tonalit", "mode éolien", "mode mineur", "mode majeur", "mineur", "majeur",
         "modulation", "centre tonal"]),
    "structure_sections": (
        ["form.independent_returns", "motif.exact_recurrence", "form.phrase_hierarchy"],
        ["intro", "couplet", "refrain", "pré-refrain", "pont", "outro", "breakdown",
         "interlude", "transition", "coda", "section", "retour", "montée", "relance"]),
    "melodie_contour_registre": (
        ["motif.autonomous_families", "motif.contour_families", "pitch.support_attacks",
         "orchestration.register"],
        ["mélodie", "melodie", "motif", "contour", "tessiture", "ambitus", "registre",
         "culminant", "arche", "phrasé", "conjoint", "saut", "rise", "hook"]),
    "harmonie_accords_progression": (
        ["harmony.sonority", "harmony.lowest_pitch", "harmony.root_motion_chain",
         "form.harmonic_reduction_metric"],
        ["accord", "progression", "degré", "grille", "boucle harmonique", "arpège",
         "plaqué", "emprunt", "septième", "basse"]),
    "cadence_fonction": (
        ["harmony.cadence", "harmony.function", "harmony.cadential_arrival_shape",
         "harmony.dominant_continuation"],
        ["cadence", "dominante", "fonction", "plagale", "parfaite", "demi-cadence",
         "résolution", "suspension"]),
    "rythme_groove_batterie": (
        ["rhythm.subdivision_alternatives", "rhythm.interlayer_timing",
         "rhythm.metric_hierarchy", "percussion.attack_layout", "style.backbeat_rock",
         "style.swing_nominal_inegal"],
        ["rythme", "groove", "batterie", "caisse claire", "grosse caisse", "charleston",
         "syncope", "backbeat", "swing", "ostinato", "croche", "double-croche",
         "cymbale", "tom", "fill"]),
    "orchestration_timbres": (
        ["orchestration.local_roles", "sound.velocity", "sound.sustain"],
        ["synthé", "synthe", "piano", "guitare", "basse ", "flûte", "cuivre", "saxo",
         "chorale", "chœur", "cordes", "timbre", "artefact", "GM", "piste", "canal"]),
    "dynamique_texture_climax": (
        ["orchestration.active_texture_density"],
        ["densité", "densit", "climax", "texture", "crescendo", "tension", "superposition",
         "soustraction", "empilement", "relâchement", "point culminant"]),
    "paroles_voix": (
        ["vocal.text_alignment"],
        ["parole", "chant", "voix", "chanté", "parlando", "syllabique", "lyric", "texte"]),
    "synthese_certitude": (
        [],
        ["synthèse", "certitude", "certain", "probable", "incertain", "limite",
         "caractère", "style", "genre"]),
}

TS = re.compile(r"\b(\d{1,2}):(\d{2})(?:[.,](\d))?\b")
HEADING = re.compile(r"^#{2,4}\s+(.*)$")
BULLET = re.compile(r"^\s*(?:[\*\-•]|\d+[.)])\s+(.*)$")


def _seconds(span_match):
    minutes, seconds, tenth = span_match.groups()
    return int(minutes) * 60 + int(seconds) + (int(tenth) / 10 if tenth else 0)


def _section_of(heading):
    heading = heading.strip().lower()
    for name, keys in [
        ("identification", ["identification"]),
        ("structure", ["structure"]),
        ("melodie", ["mélodie", "melodie"]),
        ("harmonie", ["harmonie"]),
        ("rythme_groove", ["rythme", "groove"]),
        ("orchestration", ["orchestration"]),
        ("dynamique", ["dynamique"]),
        ("paroles", ["paroles"]),
        ("synthese", ["synthèse", "synthese"]),
        ("certitude", ["certitude"]),
    ]:
        if any(k in heading for k in keys):
            return name
    return "autre"


def _family(bullet, section):
    text = bullet.lower()
    scores = {}
    for family, (_, keywords) in FAMILIES.items():
        scores[family] = sum(1 for kw in keywords if kw.lower() in text)
    # Priorité à la section Gemini quand elle est informative : le classement
    # par mots-clés ne sert qu'à départager dans les sections mixtes
    # (synthese/certitude/autre) — sinon une phrase sur la batterie dans la
    # section Structure quitterait sa famille de section.
    by_section = {"identification": None, "structure": "structure_sections",
                  "melodie": "melodie_contour_registre",
                  "harmonie": "harmonie_accords_progression",
                  "rythme_groove": "rythme_groove_batterie",
                  "orchestration": "orchestration_timbres",
                  "dynamique": "dynamique_texture_climax", "paroles": "paroles_voix"}
    if section in by_section and by_section[section]:
        return by_section[section]
    best = max(scores, key=lambda k: scores[k])
    if scores[best] == 0:
        return {"identification": "identification_tempo_metre",
                "structure": "structure_sections", "melodie": "melodie_contour_registre",
                "harmonie": "harmonie_accords_progression", "rythme_groove": "rythme_groove_batterie",
                "orchestration": "orchestration_timbres", "dynamique": "dynamique_texture_climax",
                "paroles": "paroles_voix", "synthese": "synthese_certitude",
                "certitude": "synthese_certitude",
                "autre": "synthese_certitude"}.get(section, "synthese_certitude")
    return best


def _scope(concept):
    detectors = concept["detectors"]
    if not detectors:
        return "sans_detecteur"
    if any(d in READING and (d not in PARTIAL_CONCEPTS or concept["id"] in PARTIAL_CONCEPTS[d])
           for d in detectors):
        return "scope_lecture"
    if any(d in READING for d in detectors):
        return "detecteur_tronque_en_lecture"
    return "complet_seulement"


def _capacity(concept_ids, by_id):
    scopes = [_scope(by_id[cid]) for cid in concept_ids if cid in by_id]
    for wanted in ("scope_lecture", "detecteur_tronque_en_lecture", "complet_seulement"):
        if wanted in scopes:
            return wanted
    return "sans_detecteur"


def extract():
    concepts = {c["id"]: c for c in json.loads(CONCEPTS.read_text())["concepts"]}
    files = sorted(BLIND.glob("a*.md"))
    claims, per_file = [], {}
    for path in files:
        section, heading = "autre", ""
        made = 0
        for line in path.read_text(encoding="utf-8").splitlines():
            hm = HEADING.match(line)
            if hm:
                heading = hm.group(1).strip()
                section = _section_of(heading)
                continue
            bm = BULLET.match(line)
            if not bm:
                continue
            text = re.sub(r"\s+", " ", bm.group(1)).strip()
            if len(text) < 12:
                continue
            stamps = [_seconds(m) for m in TS.finditer(text)]
            family = _family(text, section)
            concept_ids = FAMILIES[family][0]
            claims.append({
                "fichier": path.name, "section_gemini": section,
                "heading": heading, "famille": family,
                "text": text[:420],
                "spans_secondes": stamps,
                "concepts": [{"concept_id": cid,
                              "nom_fr": concepts[cid]["name"],
                              "sources_cours": [f"{s['path']}" + (f" § {s['heading']}" if s.get('heading') else "")
                                                for s in concepts[cid]["sources"][:2]],
                              "detecteurs": concepts[cid]["detectors"],
                              "scope": _scope(concepts[cid])}
                             for cid in concept_ids if cid in concepts],
                "capacite_moteur": _capacity(concept_ids, concepts),
            })
            made += 1
        per_file[path.name] = made
    return claims, per_file, concepts


def main():
    claims, per_file, concepts = extract()
    by_family = Counter(c["famille"] for c in claims)
    by_capacity = Counter(c["capacite_moteur"] for c in claims)
    by_section = Counter(c["section_gemini"] for c in claims)

    families_doc = {}
    for family, (concept_ids, _) in FAMILIES.items():
        families_doc[family] = {
            "concepts": [{"concept_id": cid, "nom_fr": concepts[cid]["name"],
                          "question": concepts[cid]["question"],
                          "definition": concepts[cid]["definition"],
                          "sources_cours": [f"{s['path']}" + (f" § {s['heading']}" if s.get('heading') else "")
                                            for s in concepts[cid]["sources"]],
                          "detecteurs": concepts[cid]["detectors"],
                          "requires": concepts[cid]["requires"],
                          "capacite": _scope(concepts[cid]),
                          "limites": concepts[cid]["limits"]}
                         for cid in concept_ids if cid in concepts],
            "affirmations": by_family.get(family, 0),
        }

    doc = {
        "schema_version": "anamu.grille-affirmations-50/1",
        "date": "2026-12-23",
        "methode": ("Extraction reproductible des bullets des 50 analyses aveugles ; "
                    "classement par mots-clés de famille ; rattachement concept+cours "
                    "via concepts.json ; capacite = scope du détecteur du concept "
                    "(lecture / tronqué en lecture / complet seulement / sans détecteur). "
                    "Verdict de capacité, pas jugement pièce par pièce."),
        "totaux": {"fichiers": len(per_file), "affirmations": len(claims),
                   "familles": dict(by_family), "capacites": dict(by_capacity),
                   "sections_gemini": dict(by_section),
                   "fichiers_sans_affirmation": [f for f, n in per_file.items() if n == 0]},
        "familles": families_doc,
        "affirmations": claims,
    }
    OUT_JSON.write_text(json.dumps(doc, ensure_ascii=False, indent=1), encoding="utf-8")

    lines = [
        "# Grille des 50 analyses LLM aveugles — affirmations classées et capacités",
        "",
        "Extraction reproductible du 23 décembre 2026 "
        "(`analysis/validation/grille_affirmations50.py`, "
        "sortie `corpus/pop/genre/grille-affirmations-50.json`).",
        "Chaque bullet daté d’une analyse Gemini est classé en famille, puis",
        "rattaché au concept de `concepts.json` qui le motive (cours cités) et",
        "à la capacité du moteur pour ce concept : **scope lecture** (détecteur",
        "en lecture rapide), **tronqué** (détecteur présent mais branche",
        "désactivée en lecture), **complet seulement** (détecteur hors scope",
        "lecture), **sans détecteur** (concept documenté seulement).",
        "Aucun taux de réussite : c’est une cartographie de couverture.",
        "",
        f"- Fichiers : {len(per_file)}/50 · affirmations extraites : {len(claims)}",
        f"- Par capacité : " + ", ".join(f"{k} {v}" for k, v in sorted(by_capacity.items())),
        f"- Par famille : " + ", ".join(f"{k} {v}" for k, v in sorted(by_family.items())),
        "",
    ]
    for family, info in families_doc.items():
        lines.append(f"## {family} — {info['affirmations']} affirmations")
        lines.append("")
        for concept in info["concepts"]:
            lines.append(f"- **{concept['concept_id']}** ({concept['nom_fr']}) — "
                         f"capacité {concept['capacite']}, détecteurs {concept['detecteurs']}")
            for source in concept["sources_cours"][:2]:
                lines.append(f"  - cours : {source}")
        if not info["concepts"]:
            lines.append("- (aucun concept : jugement/certitude, layer humain uniquement)")
        lines.append("")
    lines += [
        "## Affirmations (échantillon relu : a19, structure + harmonie)",
        "",
    ]
    sample = [c for c in claims if c["fichier"] == "a19.md" and c["section_gemini"] in ("structure", "harmonie")][:12]
    for claim in sample:
        lines.append(f"- [{claim['fichier']} §{claim['section_gemini']}] ({claim['famille']}, "
                     f"capacité {claim['capacite_moteur']}) {claim['text'][:200]}")
        for concept in claim["concepts"][:1]:
            lines.append(f"  ↳ {concept['concept_id']} — {concept['sources_cours'][0] if concept['sources_cours'] else '(sans source)'}")
    lines += [
        "",
        "## Trous prioritaires (familles dominantes sans capacité lecture)",
        "",
    ]
    for family, info in sorted(families_doc.items(), key=lambda kv: -kv[1]["affirmations"]):
        caps = {c["capacite"] for c in info["concepts"]}
        lines.append(f"- {family} : {info['affirmations']} affirmations, capacités {sorted(caps) or ['aucun concept']}")
    OUT_MD.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"fichiers={len(per_file)} affirmations={len(claims)}")
    print("capacites:", dict(by_capacity))
    print("familles:", dict(by_family))
    print("sorties:", OUT_JSON, OUT_MD)


if __name__ == "__main__":
    main()
