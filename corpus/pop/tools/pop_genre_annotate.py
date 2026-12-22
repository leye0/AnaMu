#!/usr/bin/env python3
"""Annotations genre/sous-genre par règles automatiques, depuis sources.json.

Tâche r57-annotation-regles (chantier 57). Entrée unique : le fichier committé
`corpus/pop/genre/sources.json` produit par pop_genre_sources.py (preuves par
chanson, aucune annotation), relu contre la taxonomie publiée
`corpus/pop/genre-taxonomie.json`. Sortie : `annotations-regles.json`, où chaque
annotation respecte le schéma fermé à 11 champs de la taxonomie
(methode=regle_automatique, annotateur=regle:<id>, confiance < 1,
verification_independante=false, sources_precises résolubles dans sources.json).

Règles numérotées (les seules qui annotent) :
- REGLE-01 marqueur country fort (taxonomie R6) : un nom de piste banjo/fiddle
  dans l'inventaire déclaré est le marqueur fort écrit par R6. Si la suggestion
  d'inventaire committée donne country_rock (resp. country_pop), annotation
  country/country_rock (resp. country_pop), même si l'étiquette source dit
  autre chose : le désaccord est conservé, pas tranché en silence. C'est le cas
  limite R6 traité explicitement (ex. banjo/fiddle + tag source pop).
- REGLE-02 trap par 808 nommé : suggestion d'inventaire trap unique (nom de
  piste « 808 », critère écrit de trap) et aucune étiquette source contredisant
  la famille rap_hiphop -> rap_hiphop/trap.
- REGLE-03 pop-rock concordant : suggestion d'inventaire pop_rock unique
  (part de guitares 0,30–0,50, critère écrit pop_rock « guitares en
  accompagnement ») ET étiquette source unique « pop » -> pop/pop_rock.
- REGLE-04 pop-rock sur inventaire seul : même suggestion pop_rock unique et
  aucune étiquette source -> pop/pop_rock, confiance réduite.

Garde-fous qui refusent d'annoter (motif de report nommé, jamais
inconnu_motive à ce stade) :
- REGLE-05 : pas de paire rock_pop+pop_rock (guitares ≥ 0,5) : R2 (hook pop vs
  riff porteur) n'est pas observable dans l'inventaire committé ; l'inventaire
  publié garde les deux lectures, la passe de règles ne tranche pas.
- REGLE-06 : pas de suggestion edm_festival seule : le critère écrit exige un
  drop instrumental structurel (R4), non observable ; une part de synthés ne
  suffit pas (suggestion publiée « faible » par l'extraction).
- REGLE-07 : aucun sous-genre marqué absent_lot_1_verifie par la taxonomie
  (ex. hard_rock) n'est attribué : la taxonomie a vérifié son absence du lot.
- REGLE-08 : une étiquette source seule, sans critère observable de sous-genre,
  ne suffit jamais (schéma taxonomie) ; aucun tag + aucune suggestion non plus ;
  étiquettes multiples ou tag disjoint des suggestions -> report contradictoire.

Les chansons non annotées sont listées dans `chansons_sans_decision_de_cette_passe`
avec identite, motif_de_report et détail citant les champs de sources.json.
Rejeu : mêmes entrées -> annotations identiques hors date_annotation
(--date permet de figer la date). Aucun réseau, aucune donnée privée.
"""

import argparse
import json
import sys
import time
from collections import Counter
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]  # corpus/pop
SOURCES_DEFAULT = ROOT / "genre" / "sources.json"
TAXONOMY_DEFAULT = ROOT / "genre-taxonomie.json"
OUT_DEFAULT = ROOT / "genre" / "annotations-regles.json"
MAX_SECONDS_DEFAULT = 280

FIELDS = ["identite_chanson", "genre", "sous_genre", "motif_inconnu_motive",
          "sources_precises", "methode", "annotateur", "date_annotation",
          "confiance", "verification_independante", "desaccords_conserves"]

REGLES = [
    {"id": "REGLE-01_marqueur_country_fort_R6", "effet": "annote",
     "decision": "country/country_rock si la suggestion d'inventaire committée est country_rock, country/country_pop si elle est country_pop",
     "conditions_sources": "candidats_depuis_inventaire contient country_rock ou country_pop (produit uniquement si track_keywords banjo/fiddle présent dans inventaire_midi_declare.observables)",
     "citation_taxonomie": "R6_country_pop_vs_pop_country + critères country_pop/country_rock : marqueur country fort (banjo/fiddle) audible -> famille country, même sous beat pop",
     "confiance": {"etiquette_country_concordante": 0.75, "autre_ou_absente": 0.65}},
    {"id": "REGLE-02_trap_808_nommes", "effet": "annote",
     "decision": "rap_hiphop/trap",
     "conditions_sources": "candidats_depuis_inventaire contient trap (nom de piste 808, guitares < 0,30) et aucune étiquette source hors {rap}",
     "citation_taxonomie": "critères trap : « 808 profondes, hi-hats roulants » ; R3 (phrasé parlé-rythmée) non contredit par une étiquette source de famille chantée",
     "confiance": 0.65},
    {"id": "REGLE-03_pop_rock_etiquette_pop", "effet": "annote",
     "decision": "pop/pop_rock",
     "conditions_sources": "candidats_depuis_inventaire == [pop_rock] seul (part guitares 0,30–0,50) ET etiquettes_source.valeur == [\"pop\"]",
     "citation_taxonomie": "critères pop_rock : « Guitares et batterie rock en accompagnement » sous refrain-hook pop ; R2 côté pop quand le hook domine",
     "confiance": 0.65},
    {"id": "REGLE-04_pop_rock_inventaire_seul", "effet": "annote",
     "decision": "pop/pop_rock",
     "conditions_sources": "candidats_depuis_inventaire == [pop_rock] seul ET etiquettes_source.valeur == [] (aucune étiquette contraire)",
     "citation_taxonomie": "mêmes critères écrits pop_rock que REGLE-03, sur le seul observable d'inventaire publié",
     "confiance": 0.55},
    {"id": "REGLE-05_paire_R2_non_tranchee", "effet": "garde_fou_report",
     "decision": "aucune annotation : motif ambiguite_R2_guitares_hautes_non_tranchee",
     "conditions_sources": "candidats_depuis_inventaire contient ensemble rock_pop et pop_rock (part guitares ≥ 0,5)",
     "citation_taxonomie": "R2_pop_rock_vs_rock_pop : hook pop dominant vs riff porteur non observables dans l'inventaire, non tranchés"},
    {"id": "REGLE-06_edm_sans_drop_non_observable", "effet": "garde_fou_report",
     "decision": "aucune annotation : motif suggestion_edm_sans_critere_drop_observable",
     "conditions_sources": "candidats_depuis_inventaire contient edm_festival (part synthés ≥ 0,5 seule publiée, sans critère de drop)",
     "citation_taxonomie": "R4_dance_chantee_vs_edm + critères edm_festival : drop instrumental structurel dominant, non observable dans sources.json"},
    {"id": "REGLE-07_sous_genre_absent_lot_1", "effet": "garde_fou_report",
     "decision": "aucune annotation : motif sous_genre_absent_lot_1_verifie_non_attribue",
     "conditions_sources": "seule autre piste : suggestion vers un sous-genre dont disponibilite_taxonomie == absent_lot_1_verifie (ex. hard_rock)",
     "citation_taxonomie": "taxonomie publiée : présence vérifiée absente du lot 1, jamais inventée par une règle"},
    {"id": "REGLE-08_sans_critere_observable_concordant", "effet": "garde_fou_report",
     "decision": "aucune annotation : motifs etiquette_unique_sans_critere_observable, aucune_source_decisive, etiquettes_source_multiples ou sources_contradictoires_sans_departage",
     "conditions_sources": "étiquette seule sans suggestion, ni étiquette ni suggestion, plusieurs étiquettes, ou étiquette disjointe des familles suggérées",
     "citation_taxonomie": "schéma taxonomie : le tag source « ne suffit pas seul sans critères observables documentés »"},
]

MOTIF_ETIQUETTE_SEULE = "etiquette_unique_sans_critere_observable"
MOTIF_AUCUNE = "aucune_source_decisive"
MOTIF_MULTIPLES = "etiquettes_source_multiples"
MOTIF_CONTRADICTOIRES = "sources_contradictoires_sans_departage"
MOTIF_R2 = "ambiguite_R2_guitares_hautes_non_tranchee"
MOTIF_EDM = "suggestion_edm_sans_critere_drop_observable"
MOTIF_ABSENT = "sous_genre_absent_lot_1_verifie_non_attribue"


def check_deadline(deadline, timeout_seconds):
    if time.monotonic() > deadline:
        raise TimeoutError(f"Délai dépassé : timeout de {timeout_seconds} s atteint")


def src_str(ident, champ, valeur, etabli):
    return (f"sources.json:chansons[id={ident}].{champ}={json.dumps(valeur, ensure_ascii=False)}"
            f" — {etabli}")


def desaccord_str(d):
    return (f"{d.get('type')}: champ_source={d.get('champ_source')} "
            f"valeur={json.dumps(d.get('valeur_source'), ensure_ascii=False)} ; {d.get('detail')}")


def annotate(ch, taxonomy_by_sub, jour):
    ident = ch["identite"]["id"]
    tags = list(ch["etiquettes_source"]["valeur"])
    inv = list(ch["candidats_depuis_inventaire"])
    inv_subs = [s["sous_genre"] for s in inv]
    obs = ch["inventaire_midi_declare"]["observables"]

    base_desaccords = [desaccord_str(d) for d in ch.get("desaccords") or []
                       if d.get("type") in ("etiquettes_source_multiples",
                                            "inventaire_contredit_etiquette_source",
                                            "suggestion_taxonomie_absente_lot_1")]
    kw = obs.get("track_keywords") or {}

    def make(regle_id, genre, sous_genre, confiance, source_strings, extra_desaccords=()):
        return {
            "identite_chanson": ident,
            "genre": genre,
            "sous_genre": sous_genre,
            "motif_inconnu_motive": None,
            "sources_precises": source_strings,
            "methode": "regle_automatique",
            "annotateur": f"regle:{regle_id}",
            "date_annotation": jour,
            "confiance": confiance,
            "verification_independante": False,
            "desaccords_conserves": sorted(set(base_desaccords) | set(extra_desaccords)),
        }

    def inv_source(sub):
        s = next(x for x in inv if x["sous_genre"] == sub)
        return src_str(ident, "candidats_depuis_inventaire",
                       {"sous_genre": s["sous_genre"], "famille": s["famille"],
                        "observables_inventaire": s["observables_inventaire"],
                        "critere_taxonomie": s["critere_taxonomie"],
                        "disponibilite_taxonomie": s.get("disponibilite_taxonomie")},
                       "suggestion d'inventaire committée fondée sur les observables cités")

    def tag_source(etabli):
        return src_str(ident, "etiquettes_source.valeur", tags,
                       etabli + " (champ catalogue lyrics_source_genre_tags)")

    # REGLE-01 — marqueur country fort (R6), prioritaire sur l'étiquette source.
    country_sub = next((s for s in ("country_rock", "country_pop") if s in inv_subs), None)
    if country_sub and any(k in kw for k in ("banjo", "fiddle")):
        rid = "REGLE-01_marqueur_country_fort_R6"
        conf = 0.75 if tags == ["country"] else 0.65
        extra = []
        if tags and "country" not in tags:
            extra.append(f"etiquette_source conservée sans effet : etiquettes_source.valeur={tags} "
                         f"contredite par le marqueur fort R6 (track_keywords={kw}) ; famille "
                         f"country retenue par REGLE-01, désaccord conservé")
        for s in inv_subs:
            if s != country_sub:
                extra.append(f"suggestion d'inventaire écartée par R6 : {s} "
                             f"(guitares seules, sans le marqueur fort)")
        return make(rid, "country", country_sub, conf, [
            src_str(ident, "inventaire_midi_declare.observables.track_keywords", kw,
                    "noms de pistes banjo/fiddle = marqueur country fort écrit par R6"),
            inv_source(country_sub),
            f"règle {rid} appliquée : {next(r['decision'] for r in REGLES if r['id'] == rid)} ; "
            f"taxonomie R6_country_pop_vs_pop_country",
        ], extra), rid

    # REGLE-02 — trap.
    if "trap" in inv_subs and set(tags) <= {"rap"}:
        rid = "REGLE-02_trap_808_nommes"
        sources = [inv_source("trap"),
                   src_str(ident, "inventaire_midi_declare.observables.track_keywords", kw,
                           "nom de piste 808, critère écrit de trap")]
        if tags:
            sources.append(tag_source("étiquette source rap concordante"))
        sources.append(f"règle {rid} appliquée : rap_hiphop/trap ; critères trap de la taxonomie")
        return make(rid, "rap_hiphop", "trap", 0.65, sources), rid

    # REGLE-03 / REGLE-04 — pop_rock unique.
    if inv_subs == ["pop_rock"]:
        if tags == ["pop"]:
            rid = "REGLE-03_pop_rock_etiquette_pop"
            return make(rid, "pop", "pop_rock", 0.65, [
                tag_source("étiquette source pop concordante avec la famille pop"),
                inv_source("pop_rock"),
                f"règle {rid} appliquée : pop/pop_rock ; critères pop_rock et R2 côté pop",
            ]), rid
        if tags == []:
            rid = "REGLE-04_pop_rock_inventaire_seul"
            return make(rid, "pop", "pop_rock", 0.55, [
                tag_source("aucune étiquette source, aucune contradiction"),
                inv_source("pop_rock"),
                f"règle {rid} appliquée : pop/pop_rock ; critères pop_rock, confiance réduite sans étiquette",
            ]), rid

    # Garde-fous -> report motivé.
    tag_families = {c["famille_candidate"] for c in ch["candidats_depuis_etiquettes_source"]
                    if c.get("famille_candidate")}
    inv_families = {s["famille"] for s in inv}
    if any(taxonomy_by_sub.get(s, {}).get("disponibilite") == "absent_lot_1_verifie"
           for s in inv_subs):
        return None, (MOTIF_ABSENT, "REGLE-07_sous_genre_absent_lot_1",
                      f"suggestions {inv_subs} vers un sous-genre absent_lot_1_verifie ; "
                      f"REGLE-07 refuse d'inventer la présence")
    if "rock_pop" in inv_subs and "pop_rock" in inv_subs:
        return None, (MOTIF_R2, "REGLE-05_paire_R2_non_tranchee",
                      f"paire rock_pop+pop_rock (part guitares "
                      f"{obs.get('group_shares', {}).get('guitares')}) : hook vs riff non "
                      f"observables, R2 non tranché ; etiquettes_source.valeur={tags} conservée")
    if "edm_festival" in inv_subs:
        return None, (MOTIF_EDM, "REGLE-06_edm_sans_drop_non_observable",
                      f"suggestion edm_festival sur part de synthés seule "
                      f"(group_shares={obs.get('group_shares')}) : drop R4 non observable")
    if len(tags) > 1:
        return None, (MOTIF_MULTIPLES, "REGLE-08_sans_critere_observable_concordant",
                      f"etiquettes_source.valeur={tags} multiples, conservées sans départage")
    if tags and inv and not (tag_families & inv_families):
        return None, (MOTIF_CONTRADICTOIRES, "REGLE-08_sans_critere_observable_concordant",
                      f"familles étiquettes {sorted(tag_families)} disjointes des suggestions "
                      f"{sorted(inv_families)} ; aucune règle ne départage")
    if tags and not inv:
        return None, (MOTIF_ETIQUETTE_SEULE, "REGLE-08_sans_critere_observable_concordant",
                      f"etiquettes_source.valeur={tags} seule, aucune suggestion d'inventaire : "
                      f"sous-genre indécidable sans critère observable")
    if not tags and not inv:
        return None, (MOTIF_AUCUNE, "REGLE-08_sans_critere_observable_concordant",
                      "ni étiquette source ni suggestion d'inventaire dans sources.json")
    return None, (MOTIF_CONTRADICTOIRES, "REGLE-08_sans_critere_observable_concordant",
                  f"combinaison non couverte par les règles écrites : tags={tags}, "
                  f"suggestions={inv_subs}, conservée sans annotation forcée")


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--mode", choices=["regles"], required=True)
    ap.add_argument("--sources", default=str(SOURCES_DEFAULT))
    ap.add_argument("--taxonomy", default=str(TAXONOMY_DEFAULT))
    ap.add_argument("--out", default=str(OUT_DEFAULT))
    ap.add_argument("--date", default=date.today().isoformat(),
                    help="date_annotation ISO (défaut: aujourd'hui)")
    ap.add_argument("--max-seconds", type=int, default=MAX_SECONDS_DEFAULT)
    args = ap.parse_args(argv)
    deadline = time.monotonic() + args.max_seconds

    sources = json.loads(Path(args.sources).read_text(encoding="utf-8"))
    taxonomy = json.loads(Path(args.taxonomy).read_text(encoding="utf-8"))

    fam_subs = {}
    taxonomy_by_sub = {}
    for fam in taxonomy["familles"]:
        fam_subs[fam["id"]] = list(fam["valeurs_admises_sous_genres"])
        for sg in fam.get("sous_genres") or []:
            taxonomy_by_sub[sg["id"]] = {"famille": fam["id"],
                                         "disponibilite": sg.get("disponibilite_exemple_catalogue")}

    chansons = sorted(sources["chansons"], key=lambda c: c["identite"]["id"])
    ids = [c["identite"]["id"] for c in chansons]
    if len(set(ids)) != len(ids):
        raise ValueError("Identités en double dans sources.json")
    by_id = {c["identite"]["id"]: c for c in chansons}

    annotations, sans_decision = [], []
    comptes = Counter()
    motifs = Counter()
    cas_limites = []
    for ch in chansons:
        check_deadline(deadline, args.max_seconds)
        result, info = annotate(ch, taxonomy_by_sub, args.date)
        if result is not None:
            regle_id = info
            # Vérifications du schéma fermé et de la taxonomie.
            if list(result.keys()) != FIELDS:
                raise ValueError(f"Champs hors schéma pour {result['identite_chanson']}")
            if result["sous_genre"] not in fam_subs.get(result["genre"], []):
                raise ValueError(f"Sous-genre hors famille taxonomie : {result}")
            if result["confiance"] >= 1 or result["verification_independante"] is not False:
                raise ValueError(f"Cohérence C5 violée : {result['identite_chanson']}")
            if result["motif_inconnu_motive"] is not None or result["methode"] != "regle_automatique":
                raise ValueError(f"Annotation hors passe règles : {result['identite_chanson']}")
            if not result["sources_precises"] or any(len(s) < 20 for s in result["sources_precises"]):
                raise ValueError(f"Source précise trop courte : {result['identite_chanson']}")
            for s in result["sources_precises"]:
                if f"[id={result['identite_chanson']}]" not in s and not s.startswith("règle "):
                    raise ValueError(f"Source non résoluble dans sources.json : {s}")
            # La valeur annotée doit figurer dans les suggestions committées.
            sugg = [x["sous_genre"] for x in ch["candidats_depuis_inventaire"]]
            if result["sous_genre"] not in sugg:
                raise ValueError(f"Valeur sans suggestion committée : {result['identite_chanson']}")
            annotations.append(result)
            comptes[(result["genre"], result["sous_genre"], regle_id)] += 1
            if regle_id.startswith("REGLE-01"):
                kw = ch["inventaire_midi_declare"]["observables"].get("track_keywords") or {}
                cas_limites.append({
                    "cas_limite_taxonomie": "R6_country_pop_vs_pop_country",
                    "regle_appliquee": regle_id,
                    "identite_chanson": result["identite_chanson"],
                    "titre": ch["identite"]["titre"], "artiste": ch["identite"]["artiste"],
                    "decision": "country/" + result["sous_genre"],
                    "etiquette_source_conservee": ch["etiquettes_source"]["valeur"],
                    "marqueur_country_fort": kw,
                    "detail": "marqueur fort banjo/fiddle (R6) : famille country même si "
                              "l'étiquette source est pop/absente ; désaccord conservé",
                })
        else:
            motif, garde_fou, detail = info
            motifs[motif] += 1
            sans_decision.append({
                "identite_chanson": ch["identite"]["id"],
                "titre": ch["identite"]["titre"], "artiste": ch["identite"]["artiste"],
                "motif_de_report": motif,
                "garde_fou": garde_fou,
                "detail": detail,
                "etiquettes_source": ch["etiquettes_source"]["valeur"],
                "suggestions_inventaire": [s["sous_genre"] for s in ch["candidats_depuis_inventaire"]],
            })

    annotations.sort(key=lambda a: a["identite_chanson"])
    sans_decision.sort(key=lambda s: s["identite_chanson"])
    if len(annotations) + len(sans_decision) != len(chansons):
        raise ValueError("Couverture incomplète : annotations + reports != chansons")
    seen = {a["identite_chanson"] for a in annotations} & {s["identite_chanson"] for s in sans_decision}
    if seen:
        raise ValueError(f"Identités annotées et reportées à la fois : {sorted(seen)[:5]}")

    payload = {
        "titre": "Annotations genre/sous-genre par règles automatiques — corpus pop (passe règles)",
        "tache": "r57-annotation-regles",
        "statut": "annotations_par_regles_seules_aucune_verification_independante",
        "mode": "regles",
        "portee": {
            "entree": "corpus/pop/genre/sources.json (r57-sources-etiquettes, preuves committées)",
            "taxonomie": "corpus/pop/genre-taxonomie.json, schéma fermé à 11 champs",
            "note": "Seules les chansons que les règles numérotées tranchent sont annotées. "
                    "Les autres sont nommées en sans_decision, par motif technique de report : "
                    "aucun inconnu_motive n'est émis à ce stade.",
        },
        "version_taxonomie": taxonomy.get("version"),
        "date_annotation": args.date,
        "regles": REGLES,
        "resume_comptages": {
            "total_chansons_sources": len(chansons),
            "annotations_par_regles": len(annotations),
            "chansons_sans_decision_de_cette_passe": len(sans_decision),
            "somme_verifiee": len(annotations) + len(sans_decision),
        },
        "comptes_par_genre_sous_genre_regle": [
            {"genre": g, "sous_genre": sg, "regle": r, "annotateur": f"regle:{r}", "nombre": n}
            for (g, sg, r), n in sorted(comptes.items())
        ],
        "chansons_sans_decision_par_motif": [
            {"motif_de_report": m, "nombre": n}
            for m, n in sorted(motifs.items(), key=lambda kv: (-kv[1], kv[0]))
        ],
        "cas_limites_traites_par_regle_ecrite": cas_limites,
        "annotations": annotations,
        "chansons_sans_decision_de_cette_passe": sans_decision,
    }
    out_path = Path(args.out)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    text = json.dumps(payload, ensure_ascii=False, indent=2) + "\n"
    out_path.write_text(text, encoding="utf-8")
    print(f"{len(annotations)} annotations, {len(sans_decision)} sans décision -> "
          f"{out_path} ({len(text)} octets)")
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except (ValueError, TimeoutError, FileNotFoundError, KeyError, json.JSONDecodeError) as exc:
        print(f"ERREUR: {exc}", file=sys.stderr)
        sys.exit(1)
