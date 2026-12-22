#!/usr/bin/env python3
"""Generateur L2 v1 : phrases humaines depuis les traits calcules.

Pour chaque code aNN : lit traits-calcules-50.json et les definitions
analysis/knowledge/language/traits/*.json, remplit le gabarit rendu_fr de
chaque trait avec les slots disponibles (valeur/preuve/statut), rend
'non porté' pour les slots sans donnée, et signale 'seuil non atteint'
quand le statut est absent. Sortie : corpus/pop/genre/analyses-depuis-traits/
aNN.md. Aucun titre ni artiste dans les textes générés (codes uniquement).
"""
import json
from pathlib import Path

RACINE = Path(__file__).resolve().parents[3]
TRAITS_DIR = RACINE / "analysis/knowledge/language/traits"
CALC = RACINE / "corpus/pop/genre/traits-calcules-50.json"
SORTIE = RACINE / "corpus/pop/genre/analyses-depuis-traits"
ORDRE_FAMILLES = ["meta", "rythme", "hauteur", "melodie", "forme", "texture"]
NOMS_FAMILLES = {"meta": "Identification (tempo, métrique, durée)",
                 "rythme": "Rythme et métrique",
                 "hauteur": "Hauteur et harmonie",
                 "melodie": "Mélodie et motifs",
                 "forme": "Forme et répétition",
                 "texture": "Texture, batterie et paroles"}


def slots_pour(tid, trait_calc, rec):
    v = trait_calc["valeur"]
    p = trait_calc.get("preuve", {})
    s = {"statut": trait_calc["statut"],
         "span_debut_ticks": 0, "span_fin_ticks": rec.get("tick_max", "non porté"),
         "span_debut_secondes": 0.0, "span_fin_secondes": rec.get("duree_midi_secondes", "non porté")}
    if isinstance(v, dict):
        s.update(v)
    else:
        s["valeur"] = v
    s.update(p)
    # Adaptations slot par trait (noms des gabarits -> champs calcules)
    if tid == "meta.tempo_ecrit_mediane":
        s["mediane_bpm"] = v
        s["nombre_evenements"] = p.get("nb_tempos_ecrits")
        s["nombre_changements"] = max(0, (p.get("nb_tempos_ecrits") or 1) - 1)
    elif tid == "meta.signatures_metriques_ecrites":
        s["nombre_signatures"] = v.get("distinctes")
        s["nombre_changements"] = v.get("changements")
    elif tid == "meta.duree_densite_globale":
        s["duree_ticks"] = rec.get("tick_max", "non porté")
        s["duree_secondes"] = rec.get("duree_midi_secondes")
        s["nombre_attaques"] = p.get("attaques")
        s["nombre_canaux"] = rec.get("nb_canaux_declares", "non porté")
        s["densite"] = v
        s["seuil"] = 10.3472
    elif tid == "rythme.backbeat_caisse_claire":
        s["mesures_avec_backbeat"] = p.get("mesures_avec_backbeat")
        s["mesures_avec_batterie"] = p.get("mesures_44")
        s["ratio"] = v
    elif tid == "rythme.subdivisions_par_section":
        s["subdivision"] = "16e"
        s["nombre_occurrences"] = v
    elif tid == "rythme.attaques_hors_temps_forts":
        s["nombre_faibles"] = v
        s["nombre_total"] = p.get("attaques_totales")
        s["ratio"] = round(v / p["attaques_totales"], 3) if p.get("attaques_totales") else "non porté"
    elif tid == "rythme.silences_par_couche_declaree":
        s["nombre_lacunes"] = v
    elif tid == "hauteur.sonorite_classes_fenetre":
        s["classes"] = ", ".join(str(x) for x in v.get("classes_dominantes", []))
        s["nombre_classes"] = len(v.get("classes_dominantes", []))
        s["nombre_notes"] = v.get("mesures")
    elif tid == "hauteur.grille_accords_repetee":
        s["nombre_mesures_repetees"] = v
        s["nombre_mesures_suite"] = v
    elif tid == "hauteur.notes_etrangeres_preparees_resolues":
        s["nombre_candidats"] = v
    elif tid == "hauteur.ambitus_tessiture_canal_declare":
        s["ecart_canal"] = v
        s["canal"] = p.get("canal")
    elif tid == "melodie.motif_repete_identique":
        s["nombre_paires"] = v
    elif tid == "melodie.motif_transpose":
        s["nombre_paires"] = v
    elif tid == "melodie.contour_sauts_recto_tono":
        s["nombre_fenetres"] = p.get("fenetres")
        s["nombre_constantes"] = v.get("recto_tono") if isinstance(v, dict) else "non porté"
        s["nombre_sauts"] = v.get("avec_sauts") if isinstance(v, dict) else "non porté"
    elif tid == "melodie.culminant_localise":
        if isinstance(v, dict):
            s["touche_maximale"] = v.get("hauteur_midi")
            s["tick_premier_maximum"] = "non porté"
    elif tid == "forme.sections_repetees_mespans":
        s["nombre_repetitions"] = v
    elif tid == "forme.entree_sortie_couches":
        s["nombre_changements"] = v
    elif tid == "forme.climax_mesure_densite_registre":
        if isinstance(v, dict):
            s["densite"] = v.get("densite_par_noire")
            s["rang"] = v.get("mesure_index")
            s["span_debut_secondes"] = v.get("secondes_debut", s["span_debut_secondes"])
    elif tid == "texture.effectif_pistes_actives":
        s["nombre_actifs"] = v
    elif tid == "texture.doublages_meme_hauteur":
        s["nombre_paires"] = v
        s["intervalle"] = 0
    elif tid == "texture.batterie_role_grosse_caisse":
        s["nombre_percussions"] = p.get("attaques_canal9")
        s["nombre_gc"] = round(v * p["attaques_canal9"]) if p.get("attaques_canal9") is not None else "non porté"
        s["ratio"] = v
    elif tid == "texture.velocites_canal_declare":
        s["ecart"] = v
        s["canal"] = p.get("canal")
    elif tid == "texture.paroles_alignees":
        s["presence_textuelle"] = "présentes" if v else "absentes"
        s["nombre_evenements"] = v
    # valeurs None -> non porté a l'affichage
    for k in list(s):
        if s[k] is None:
            s[k] = "non porté"
    return s


def remplir(gabarit, slots):
    out = gabarit
    import re
    for nom in re.findall(r"\{([a-z0-9_]+)\}", gabarit):
        valeur = slots.get(nom, "non porté")
        if isinstance(valeur, list):
            valeur = ", ".join(str(x) for x in valeur)
        out = out.replace("{" + nom + "}", str(valeur))
    return out


def main():
    definitions = {}
    for f in sorted(TRAITS_DIR.glob("*.json")):
        d = json.loads(f.read_text(encoding="utf-8"))
        definitions[d["trait_id"]] = d
    calcules = json.loads(CALC.read_text(encoding="utf-8"))["resultats"]
    SORTIE.mkdir(parents=True, exist_ok=True)
    codes = sorted(calcules)
    print(f"generation L2 pour {len(codes)} morceaux...", flush=True)
    for n, code in enumerate(codes, 1):
        rec = calcules[code]
        lignes = [f"# Analyse depuis les traits — {code}", "",
                  f"Durée du MIDI analysé : {rec['duree_midi_secondes']} s. "
                  f"Texte généré uniquement depuis les traits calculés ({len(rec['traits'])} traits L1), "
                  f"sans titre ni artiste. Les valeurs entre parenthèses sont les preuves (spans/effectifs) quand elles existent.",
                  ""]
        for fam in ORDRE_FAMILLES:
            lignes.append(f"## {NOMS_FAMILLES[fam]}")
            lignes.append("")
            for tid in sorted(t for t in rec["traits"] if t.startswith(fam + ".")):
                d = definitions.get(tid)
                if not d:
                    continue
                tc = rec["traits"][tid]
                phrase = remplir(d["rendu_fr"]["gabarit"], slots_pour(tid, tc, rec))
                suffixe = ""
                if tc["statut"] == "absent":
                    suffixe = " [statut : seuil non atteint — mesure publiée, pas d'affirmation de présence]"
                lignes.append(f"- ({d.get('nom_fr', tid)}) {phrase}{suffixe}")
            lignes.append("")
        (SORTIE / f"{code}.md").write_text("\n".join(lignes), encoding="utf-8")
        if n % 10 == 0 or n == len(codes):
            print(f"  {n}/{len(codes)} textes generes ({code})", flush=True)
    print("TERMINE ->", SORTIE)


if __name__ == "__main__":
    main()
