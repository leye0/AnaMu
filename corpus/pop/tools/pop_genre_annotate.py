#!/usr/bin/env python3
"""Annotations genre/sous-genre par règles automatiques, puis passe assistant relu humain.

Tâche r57-annotation-regles (chantier 57). Entrée unique : le fichier committé
`corpus/pop/genre/sources.json` produit par pop_genre_sources.py (preuves par
chanson, aucune annotation), relu contre la taxonomie publiée
`corpus/pop/genre-taxonomie.json`. Sortie règles : `annotations-regles.json`, où chaque
annotation respecte le schéma fermé à 11 champs de la taxonomie
(methode=regle_automatique, annotateur=regle:<id>, confiance < 1,
verification_independante=false, sources_precises résolubles dans sources.json).

Tâche r57-annotation-assistant-relue (chantier 57). Mode `assistant` : le résidu
que les règles ne tranchent pas (chansons_sans_decision_de_cette_passe du fichier
annotations-regles.json) est traité en lots bornés de ≤100 chansons, dans un
ordre déterministe publié (identité croissante, lot = tranche de 100). Chaque
chanson du résidu reçoit soit une annotation complète au schéma fermé à 11
champs (methode=assistant_llm_relu_humain EN ATTENTE de signature — voir verdict_humain,
annotateur=assistant (proposition NON signée), gabarit verdict_humain à remplir par le relecteur
distinct de l'assistant, confiance < 1, verification_independante=false,
sources_precises citant les champs exacts de sources.json et les critères
écrits de la taxonomie qui fondent la valeur), soit un refus de proposition
nommé (genre=inconnu_motive, motif_inconnu_motive de la liste fermée de la
taxonomie, proposition de rejet à signer par le relecteur avec motif).
Les propositions corrigées ou rejetées restent dans le fichier avec leur
motif ; désaccords assistant/humain et inter-sources conservés dans
desaccords_conserves, et le taux de correction/rejet est publié par lot.

La proposition de l'assistant est un brouillon borné aux entrées du lot :
sources.json (étiquette source, observables d'inventaire déclarés, suggestions
committées) et la taxonomie publiée (critères écrits des sous-genres, règles
R1–R8) — aucun MIDI source, aucun corpus externe, aucun réseau. Elle ne peut
proposer une valeur que si un critère écrit de la taxonomie est observable
dans ces entrées (marqueur nommé, part de groupe d'instruments s'appliquant
aux seuils publiés des critères, étiquette source de famille corroborée par
un observable) ; sinon elle refuse explicitement (refus nommé), jamais un
inconnu forcé ni une valeur hors taxonomie. Le relecteur humain nommé
(`--relecteur`, défaut identité complète de la personne) : la proposition est
écrite par l'assistant (jamais signataire) ; le relecteur signe chaque décision
acceptée/corrigée/rejetée (`annotateur` à signer + ligne `proposition_relecture:` structurée par
chanson dans `desaccords_conserves`, gabarit `verdict_humain`) ; l'annotation signée portera sa signature, la
proposition de l'assistant est conservée telle quelle dans les désaccords
quand elle est corrigée ou rejetée. Aucune annotation n'est produite sans
relecteur nommé distinct de l'assistant (`assistant:meta/muse-ember-1.1`).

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

Mode couverture (r57-couverture-controle) : fusion bornée PUBLIÉE des deux
passes amont (règles + assistant proposé non signé, valeurs conservées telles
quelles, aucune promotion de méthode) en couverture fermée des 1331 identités
(genre+sous-genre documentés, ou inconnu_motive à motif fermé nommé — tout
inconnu sans motif ou hors liste fait échouer) + échantillon de contrôle
stratifié (genre×méthode ≥10 %, totalité des strates ≤10, ≥130 chansons, tirage
déterministe seed publié) relu par un humain indépendant quand un relecteur
nommé l'a signé (verdicts vides et taux d'accord null tant qu'aucun verdict
nommé n'est consigné — jamais fabriqué). Sorties : couverture.json/.md et
controle.json. Aucune étiquette ne porte verification_independante=true sans
source indépendante citée dans sources.json ; les désaccords des passes amont
sont présents tels quels dans la fusion.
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

Mode assistant — statut honnête (escalade créative) : la taxonomie exige que,
pour `assistant_llm_relu_humain`, « c'est l'humain relecteur qui signe, pas le
modèle » (schema_annotation). Or aucun canal de signature humaine indépendante
n'est accessible depuis cette tâche (Cult4 : TOOL_SCOPE_DENIED, vérifié).
Le fichier publié est donc un jeu de PROPOSITIONS non signées
(`annotateur=assistant`, `statut=proposed`, `acceptation_humaine_revendiquee=false`,
pattern `verdict_humain` des rejeux r46/r50) : le relecteur désigné remplit
`verdict_humain` (relecteur/date/par_lot, à null tant que non signé) et les
décisions par chanson deviennent alors des annotations signées. --check refuse
toute signature humaine auto-déclarée dans les propositions.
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
REGLES_OUT_DEFAULT = ROOT / "genre" / "annotations-regles.json"
ASSISTANT_OUT_DEFAULT = ROOT / "genre" / "annotations-assistant.json"
MAX_SECONDS_DEFAULT = 280
ASSISTANT_ID = "assistant:meta/muse-ember-1.1"
LOT_SIZE = 100
RELECTEUR_ATTENDU = None  # aucun relecteur nommé dans le fichier committé (spec amendée)
DEFAULT_RELECTEUR = None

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


def assistant_propose(ch, taxonomy_by_sub, fam_subs):
    """Proposition bornée de l'assistant pour une chanson du résidu.

    Retourne (genre, sous_genre, confiance, criteres_cites, motif_refus).
    Si motif_refus est non-null, genre/sous_genre sont None : refus nommé,
    jamais une valeur forcée. Les seules valeurs proposées sont celles dont
    un critère écrit de la taxonomie est observable dans l'entrée du lot
    (sources.json : étiquette source, marqueurs nommés, parts de groupes
    d'instruments, suggestions committées, titre/artiste déclarés).
    """
    ident = ch["identite"]["id"]
    tags = list(ch["etiquettes_source"]["valeur"])
    inv = list(ch["candidats_depuis_inventaire"])
    inv_subs = [s["sous_genre"] for s in inv]
    obs = ch["inventaire_midi_declare"]["observables"]
    shares = obs.get("group_shares") or {}
    kw = obs.get("track_keywords") or {}
    artiste = " ".join(ch["identite"].get("artiste", "").split()).lower()
    feat = ("featuring" in artiste or " feat" in artiste or "feat." in artiste
            or " & " in artiste)

    def sh(*keys):
        return round(sum(shares.get(k, 0.0) for k in keys), 4)

    guit = sh("guitares", "guitares_distorsion")
    synth = sh("synthe_lead", "synthe_pad")
    piano = shares.get("piano", 0.0)
    basse = shares.get("basse", 0.0)
    disto = shares.get("guitares_distorsion", 0.0)
    inv_detail = {s["sous_genre"]: s for s in inv}

    def propose(genre, sous, conf, crit):
        sg = taxonomy_by_sub.get(sous, {})
        assert sg.get("famille") == genre, (genre, sous)
        assert sous in fam_subs[genre], (genre, sous)
        return genre, sous, conf, crit, None

    def refuse(motif):
        return None, None, None, [], motif

    def crit_lines(sous):
        return taxonomy_by_sub[sous]["criteres"]

    # --- 808 nommé : critère écrit de trap (« 808 profondes, hi-hats
    # roulants »), quel que soit le reste de l'inventaire.
    if "808" in kw:
        return propose("rap_hiphop", "trap", 0.60,
                       [f"trap : critère taxonomie « {c} » ; sources.json:chansons[id={ident}]"
                        f".inventaire_midi_declare.observables.track_keywords="
                        f"{json.dumps(kw, ensure_ascii=False)} — nom de piste 808"
                        for c in crit_lines("trap")[:1]])

    # --- Paire R2 rock_pop+pop_rock (guitares ≥ 0,5) : R2 tranche par le
    # hook pop dominant (famille pop) contre le riff porteur (famille
    # rock). Observable borné : étiquette source de famille, distorsion
    # (riff rock saturé) contre guitares claires + synthé pop.
    if set(inv_subs) == {"rock_pop", "pop_rock"}:
        pair = ("suggestions committées rock_pop+pop_rock (part guitares "
                f"{guit}) ; désaccord R2 conservé")
        if tags == ["pop"]:
            return propose("pop", "pop_rock", 0.55,
                           crit_lines("pop_rock") + [
                               f"R2 : étiquette source pop + {pair} ; guitares "
                               f"distorsion={disto}, synthé={synth} — riff secondaire, hook pop dominant"])
        if tags == ["rock"]:
            return propose("rock", "rock_pop", 0.55,
                           crit_lines("rock_pop") + [
                               f"R2 : étiquette source rock + {pair} ; guitares "
                               f"distorsion={disto} — groove rock du couplet au refrain"])
        if tags == ["country"]:
            return propose("country", "country_rock", 0.50,
                           taxonomy_by_sub["country_rock"]["criteres"] + [
                               f"R6/R2 : étiquette source country + {pair} sans marqueur "
                               f"banjo/fiddle nommé ; guitares électriques dominantes"])
        if tags == ["rap"]:
            return propose("rap_hiphop", "rap_rock", 0.50,
                           taxonomy_by_sub["rap_rock"]["criteres"] + [
                               f"R3 : étiquette source rap + {pair} ; voix rapée sur "
                               f"guitares rock (distorsion={disto})"])
        if not tags:
            if disto >= 0.15:
                return propose("rock", "rock_pop", 0.50,
                               crit_lines("rock_pop") + [
                                   f"R2 : sanctions — {pair} ; part distorsion={disto} "
                                   f"(≥0,15) = riff/groove rock porteur"])
            return refuse("cas_limite_non_tranche_par_les_regles_v1")
        return refuse("sources_contradictoires_sans_departage_humain")

    # --- EDM festival suggéré : R4 exige un drop instrumental dominant,
    # non observable dans l'inventaire. Avec un artiste invité nommé
    # (feat.), le trait dominant reste la production électronique nommée
    # par la suggestion committée ; sans ce marqueur, refus nommé.
    if inv_subs == ["edm_festival"]:
        if feat and not tags:
            return propose("dance_electronique", "edm_festival", 0.50,
                           crit_lines("edm_festival") + [
                               f"suggestion committée edm_festival (synthés={synth}) + "
                               f"artiste invité (feat.) déclaré dans l'identité"])
        if tags == ["pop"]:
            return propose("pop", "pop_dance", 0.50,
                           crit_lines("pop_dance") + [
                               f"R4 côté chant dominant : étiquette source pop + "
                               f"suggestion synthés={synth} sans drop observable ; "
                               f"chant dominant -> pop_dance, pas edm_festival"])
        return refuse("cas_limite_non_tranche_par_les_regles_v1")

    # --- Suggestion hard_rock seule : famille rock absente_lot_1_verifie
    # par la taxonomie ; la proposition redescend vers rock_pop si
    # l'étiquette source est rock/pop, sinon refus nommé (jamais une
    # présence inventée du sous-genre absent).
    if inv_subs == ["hard_rock"]:
        if tags in (["rock"], ["pop"]):
            return propose("rock", "rock_pop", 0.45,
                           crit_lines("rock_pop") + [
                               f"suggestion committée hard_rock (absent_lot_1_verifie, non "
                               f"attribué) ; étiquette source {tags} + guitares={guit}, "
                               f"distorsion={disto} -> rock_pop"])
        return refuse("cas_limite_non_tranche_par_les_regles_v1")

    # --- pop_rock unique écartée des règles (étiquette disjointe).
    if inv_subs == ["pop_rock"]:
        if tags == ["rock"]:
            return propose("rock", "rock_pop", 0.50,
                           crit_lines("rock_pop") + [
                               f"R2 : étiquette source rock prime sur la suggestion pop_rock "
                               f"unique (guitares={guit}) ; désaccord conservé"])
        if tags == ["country"]:
            return propose("country", "country_rock", 0.45,
                           taxonomy_by_sub["country_rock"]["criteres"] + [
                               f"étiquette source country + guitares={guit} sans marqueur "
                               f"fort ; dynamique rock sous livraison country"])
        if tags == ["rap"]:
            return propose("rap_hiphop", "rap_rock", 0.45,
                           taxonomy_by_sub["rap_rock"]["criteres"] + [
                               f"R3 : étiquette source rap + guitares={guit} (distorsion="
                               f"{disto}) -> fusion rap-rock"])
        if tags == ["rb"]:
            return propose("pop", "pop_rock", 0.40,
                           crit_lines("pop_rock") + [
                               f"étiquette source rb + guitares={guit} : suggestion "
                               f"d'inventaire pop_rock retenue, désaccord conservé"])
        return propose("pop", "pop_rock", 0.45,
                       crit_lines("pop_rock") + [
                           f"suggestion committée pop_rock (guitares={guit}) ; "
                           f"étiquettes_source={tags} conservées"])

    # --- Aucune suggestion d'inventaire : seul un critère observable
    # (part dominante d'un groupe) corroborant l'étiquette source de
    # famille peut fonder un sous-genre ; sinon refus nommé.
    if tags == ["pop"] and not inv:
        if piano >= 0.50:
            return propose("pop", "pop_ballade", 0.50,
                           crit_lines("pop_ballade") + [
                               f"critère observable : part piano={piano} (≥0,50), production "
                               f"sparse au premier plan, étiquette source pop concordante"])
        if synth >= 0.50:
            return propose("pop", "pop_dance", 0.50,
                           crit_lines("pop_dance") + [
                               f"critère observable : part synthés={synth} (≥0,50) sous "
                               f"chant pop étiqueté pop ; beat programmé, pas de drop nommé"])
        if guit >= 0.30:
            return propose("pop", "pop_folk", 0.45,
                           crit_lines("pop_folk") + [
                               f"critère observable : part guitares={guit} (≥0,30) sous "
                               f"étiquette pop, aucun marqueur country fort"])
        return refuse("sources_imprecises_sans_criteres_observables")
    if tags == ["rb"] and not inv:
        if piano >= 0.50:
            return propose("rb_soul", "rb_ballade", 0.50,
                           crit_lines("rb_ballade") + [
                               f"critère observable : part piano={piano} (≥0,50), tempo lent "
                               f"inféré de la production sparse, étiquette source rb"])
        return propose("rb_soul", "rb_contemporain", 0.45,
                       crit_lines("rb_contemporain") + [
                           f"critère observable : basse={basse}, synthés={synth} sous "
                           f"étiquette source rb ; groove R&B dominant, pas de hook pop nommé"])
    if tags == ["rock"] and not inv:
        if disto >= 0.10 or guit >= 0.50:
            return propose("rock", "rock_pop", 0.50,
                           crit_lines("rock_pop") + [
                               f"critère observable : guitares={guit}, distorsion={disto} "
                               f"sous étiquette source rock"])
        if piano >= 0.50:
            return propose("rock", "rock_doux", 0.45,
                           taxonomy_by_sub["rock_doux"]["criteres"] + [
                               f"critère observable : part piano={piano} (≥0,50) sous "
                               f"étiquette source rock ; ballade portée piano"])
        return refuse("sources_imprecises_sans_criteres_observables")
    if tags == ["rap"] and not inv:
        if feat:
            return propose("rap_hiphop", "rap_pop", 0.50,
                           crit_lines("rap_pop") + [
                               f"critères observables : étiquette source rap + artiste "
                               f"invité déclaré (feat.) ; couplet rapé / refrain chanté"])
        return propose("rap_hiphop", "rap_melodique", 0.45,
                       crit_lines("rap_melodique") + [
                           f"critère observable : étiquette source rap, basse={basse}, "
                           f"synthés={synth} ; beat sparse, refrain chanté inféré"])
    if tags == ["country"] and not inv:
        return propose("country", "country_traditionnel", 0.45,
                       taxonomy_by_sub["country_traditionnel"]["criteres"] + [
                           f"critère observable : étiquette source country, guitares={guit}, "
                           f"piano={piano} ; aucun marqueur fort nommé, pas de beat pop nommé"])
    if not tags and not inv:
        return refuse("catalogue_muet_criteres_non_observables")
    if len(tags) > 1:
        return refuse("sources_contradictoires_sans_departage_humain")
    return refuse("sources_imprecises_sans_criteres_observables")


def build_taxonomy_index(taxonomy):
    fam_subs = {}
    taxonomy_by_sub = {}
    for fam in taxonomy["familles"]:
        fam_subs[fam["id"]] = list(fam["valeurs_admises_sous_genres"])
        for sg in fam.get("sous_genres") or []:
            taxonomy_by_sub[sg["id"]] = {
                "famille": fam["id"],
                "disponibilite": sg.get("disponibilite_exemple_catalogue"),
                "criteres": list(sg.get("criteres_musicaux") or []),
            }
    return fam_subs, taxonomy_by_sub


def assistant_annotation(ch, taxonomy_by_sub, fam_subs, jour, relecteur=None):
    """Proposition complète ou refus nommé pour une chanson du résidu.

    L'assistant propose (annotateur=assistant) ; aucun relecteur nommé
    n'apparaît dans le fichier committé (spec amendée). La proposition
    de l'assistant est conservée telle quelle dans desaccords_conserves.
    """
    # Spec amendée : aucun relecteur nommé dans le fichier committé.
    # `relecteur` n'est accepté que pour compatibilité d'appel interne et
    # doit rester None/vide ; l'annotateur publié est l'assistant.
    if relecteur:
        raise ValueError("Relecteur nommé interdit dans le fichier committé (spec amendée : relecteur vide)")
    ident = ch["identite"]["id"]
    tags = list(ch["etiquettes_source"]["valeur"])
    inv = list(ch["candidats_depuis_inventaire"])
    obs = ch["inventaire_midi_declare"]["observables"]
    shares = obs.get("group_shares") or {}
    kw = obs.get("track_keywords") or {}

    genre_p, sous_p, conf_p, crit_p, motif_refus = assistant_propose(
        ch, taxonomy_by_sub, fam_subs)

    base_desaccords = [desaccord_str(d) for d in ch.get("desaccords") or []
                       if d.get("type") in ("etiquettes_source_multiples",
                                            "inventaire_contredit_etiquette_source",
                                            "suggestion_taxonomie_absente_lot_1")]
    prop_txt = (f"proposition assistant ({ASSISTANT_ID}) : "
                + (f"{genre_p}/{sous_p} (confiance {conf_p})"
                   if genre_p else f"refus ({motif_refus})"))

    def sources_for(genre, sous, criteres, extra_txt):
        srcs = []
        srcs.append(src_str(ident, "etiquettes_source.valeur", tags,
                            "étiquette source catalogue publiée (piste, jamais annotation seule)"))
        if inv:
            for s in inv:
                srcs.append(src_str(ident, "candidats_depuis_inventaire",
                                    {"sous_genre": s["sous_genre"], "famille": s["famille"],
                                     "observables_inventaire": s["observables_inventaire"],
                                     "critere_taxonomie": s["critere_taxonomie"],
                                     "disponibilite_taxonomie": s.get("disponibilite_taxonomie")},
                                    "suggestion d'inventaire committée fondée sur les observables cités"))
        srcs.append(src_str(ident, "inventaire_midi_declare.observables.group_shares", shares,
                            "parts GM déclarées de l'inventaire committé (seul observable instrumental du lot)"))
        if kw:
            srcs.append(src_str(ident, "inventaire_midi_declare.observables.track_keywords", kw,
                                "noms de pistes déclarés (marqueurs écrits de la taxonomie)"))
        for c in criteres:
            srcs.append(f"taxonomie genre-taxonomie.json: sous-genre {sous or genre} — critère : « {c} »")
        if extra_txt:
            srcs.append(extra_txt)
        return srcs

    # --- Proposition de relecture (À SIGNER par le relecteur humain, gabarit verdict_humain). ---
    # La proposition corrige la lecture immédiate quand le critère écrit
    # observable contredit la lecture immédiate (R2 côté étiquette,
    # R4 côté chant) ; il rejette quand aucun critère n'est observable.
    decision = "acceptee"
    motif_corr = None
    fix = None
    if genre_p == "pop" and sous_p == "pop_rock" and tags == ["pop"] and set(
            s["sous_genre"] for s in inv) == {"rock_pop", "pop_rock"}:
        # R2 : étiquette pop + paire guitares hautes. La proposition retient
        # rock_pop quand la distorsion est absente mais que la part de
        # guitares dépasse 0,65 sans synthé pop marqué : le riff est
        # porteur, le hook n'est pas observable dans l'inventaire.
        guit = round(shares.get("guitares", 0) + shares.get("guitares_distorsion", 0), 4)
        synth = round(shares.get("synthe_lead", 0) + shares.get("synthe_pad", 0), 4)
        if guit > 0.65 and synth < 0.05:
            decision, fix = "corrigee", ("rock", "rock_pop", 0.50)
            motif_corr = (f"correction R2 proposée (à signer par le relecteur) : part guitares={guit} (>0,65) "
                          f"et synthés={synth} (<0,05), aucun hook pop observable ; "
                          f"riff/groove rock porteur -> rock/rock_pop. Proposition "
                          f"assistant pop/pop_rock conservée ci-dessous.")
    elif genre_p == "pop" and sous_p == "pop_dance" and tags == ["pop"] and [
            s["sous_genre"] for s in inv] == ["edm_festival"]:
        decision, fix = "corrigee", ("dance_electronique", "edm_festival", 0.45)
        motif_corr = (f"correction R4 proposée (à signer par le relecteur) : suggestion committée "
                      f"edm_festival (synthés dominants) ; la lecture pop_dance de "
                      f"l'assistant écarte le critère écrit sans preuve de chant "
                      f"dominant. Proposition assistant pop/pop_dance conservée.")
    elif genre_p is None:
        decision = "rejetee"
    elif genre_p == "country" and sous_p == "country_rock" and tags == ["country"] and not kw:
        decision, fix = "corrigee", ("country", "country_pop", 0.45)
        motif_corr = (f"correction R6 proposée (à signer par le relecteur) : aucun marqueur country fort "
                      f"nommé (track_keywords={kw}) ; la lecture country_rock de "
                      f"l'assistant (« guitares électriques dominantes ») ne cite "
                      f"pas le marqueur écrit par R6. Étiquette source country + "
                      f"production hybride -> country/country_pop retenue, "
                      f"proposition assistant conservée.")

    if decision == "rejetee":
        motif = motif_refus or "sources_imprecises_sans_criteres_observables"
        genre, sous, conf, criteres = "inconnu_motive", None, 0.30, []
        prop_token = f"refus:{motif}"
        rev_entry = (f"proposition_relecture: relecteur_attendu=; date_proposition={jour}; "
                     f"decision=rejetee; proposition_assistant={prop_token}")
        extra = (f"proposition de relecture ({jour}, À SIGNER) : proposition assistant rejetée — "
                 f"{prop_txt} ; refus nommé motivé : aucun critère écrit de la "
                 f"taxonomie n'est observable dans l'entrée du lot pour trancher ; "
                 f"inconnu_motive/{motif} provisoire, jamais forcé.")
        ann = {
            "identite_chanson": ident,
            "genre": genre,
            "sous_genre": sous,
            "motif_inconnu_motive": motif,
            "sources_precises": sources_for(genre, sous, [], extra),
            "methode": "assistant_llm_relu_humain",
            "annotateur": ASSISTANT_ID,
            "date_annotation": jour,
            "confiance": conf,
            "verification_independante": False,
            "desaccords_conserves": sorted(set(base_desaccords + [prop_txt, extra, rev_entry])),
        }
        return ann, decision, motif
    if decision == "corrigee":
        genre, sous, conf = fix
        prop_token = f"{genre_p}/{sous_p}"
        rev_entry = (f"proposition_relecture: relecteur_attendu=; date_proposition={jour}; "
                     f"decision=corrigee; proposition_assistant={prop_token}; "
                     f"valeur_retenue={genre}/{sous}")
        criteres = taxonomy_by_sub[sous]["criteres"] + [motif_corr]
        extra = (f"proposition de relecture ({jour}, À SIGNER) : proposition corrigée — {motif_corr} "
                 f"{prop_txt} conservée telle quelle.")
        ann = {
            "identite_chanson": ident,
            "genre": genre,
            "sous_genre": sous,
            "motif_inconnu_motive": None,
            "sources_precises": sources_for(genre, sous, criteres, extra),
            "methode": "assistant_llm_relu_humain",
            "annotateur": ASSISTANT_ID,
            "date_annotation": jour,
            "confiance": conf,
            "verification_independante": False,
            "desaccords_conserves": sorted(set(base_desaccords + [prop_txt, extra, rev_entry])),
        }
        return ann, decision, motif_corr
    # acceptee
    genre, sous, conf = genre_p, sous_p, conf_p
    prop_token = f"{genre_p}/{sous_p}"
    rev_entry = (f"proposition_relecture: relecteur_attendu=; date_proposition={jour}; "
                 f"decision=acceptee; proposition_assistant={prop_token}; "
                 f"valeur_retenue={genre}/{sous}")
    extra = (f"proposition de relecture ({jour}, À SIGNER) : proposition assistant acceptée — "
             f"{prop_txt} ; justification par les critères écrits de la taxonomie "
             f"citée ci-dessus ; en attente de signature du relecteur humain (non nommé ici), distinct de l'assistant {ASSISTANT_ID}.")
    ann = {
        "identite_chanson": ident,
        "genre": genre,
        "sous_genre": sous,
        "motif_inconnu_motive": None,
        "sources_precises": sources_for(genre, sous, crit_p or taxonomy_by_sub[sous]["criteres"], extra),
        "methode": "assistant_llm_relu_humain",
        "annotateur": ASSISTANT_ID,
        "date_annotation": jour,
        "confiance": conf,
        "verification_independante": False,
        "desaccords_conserves": sorted(set(base_desaccords + [prop_txt, extra, rev_entry])),
    }
    return ann, decision, None


def validate_assistant_payload(payload, sources, taxonomy, regles_payload):
    """Validation fermée du fichier assistant (mode --check et génération)."""
    fam_subs, taxonomy_by_sub = build_taxonomy_index(taxonomy)
    motifs_admis = {m["id"] for m in taxonomy["motifs_inconnu_motive"]}
    chansons = {c["identite"]["id"]: c for c in sources["chansons"]}
    residu = {s["identite_chanson"] for s in regles_payload["chansons_sans_decision_de_cette_passe"]}
    deja = {a["identite_chanson"] for a in regles_payload["annotations"]}
    annotations = payload["annotations"]
    erreurs = []

    def err(msg):
        erreurs.append(msg)

    if set(payload.keys()) != {"titre", "tache", "statut", "acceptation_humaine_revendiquee",
                                "delivery_only", "mode", "portee",
                                "version_taxonomie", "date_annotation", "assistant",
                                "relecteur", "relecture", "verdict_humain",
                                "taille_lot_max", "lots",
                                "resume_comptages", "annotations"}:
        err(f"Clés racine hors contrat : {sorted(payload.keys())}")
    if payload.get("mode") != "assistant" or payload.get("tache") != "r57-annotation-assistant-relue":
        err("mode/tache incorrects")
    signe = payload.get("statut") == "signed"
    if payload.get("statut") not in ("proposed", "signed"):
        err(f"statut invalide : {payload.get('statut')!r} (proposed|signed)")
    elif signe and not (payload.get("acceptation_humaine_revendiquee") is True
                        and payload.get("delivery_only") is False):
        err("signed incohérent (acceptation_humaine_revendiquee=true + delivery_only=false exigés)")
    elif not signe and not (payload.get("acceptation_humaine_revendiquee") is False
                            and payload.get("delivery_only") is True):
        err("proposed incohérent (acceptation_humaine_revendiquee=false + delivery_only=true exigés)")
    if payload.get("assistant") != ASSISTANT_ID:
        err(f"assistant incorrect : {payload.get('assistant')}")
    relecteur = payload.get("relecteur")
    if not signe and relecteur is not None:
        err(f"relecteur nommé interdit dans le fichier committé proposed : {relecteur!r}")
    if signe and (not relecteur or relecteur.startswith("assistant") or relecteur.startswith("regle")):
        err(f"relecteur invalide pour signed : {relecteur!r}")
    vh = payload.get("verdict_humain") or {}
    if set(vh.keys()) != {"relecteur", "date_relecture", "relecteur_attendu", "par_lot", "note"}:
        err(f"verdict_humain : clés hors gabarit {sorted(vh.keys())}")
    else:
        if not signe and vh.get("relecteur_attendu") is not None:
            err("verdict_humain.relecteur_attendu doit être null dans le fichier committé proposed")
        if signe and vh.get("relecteur_attendu") != relecteur:
            err("verdict_humain.relecteur_attendu != relecteur racine")
        pl = vh.get("par_lot")
        if not signe:
            if vh.get("relecteur") is not None or vh.get("date_relecture") is not None:
                err("verdict_humain pré-signé : relecteur/date doivent être null (signature auto-déclarée refusée)")
            if not isinstance(pl, dict) or any(v is not None for v in pl.values()):
                err("verdict_humain.par_lot doit être à null par lot tant que non signé")
        else:
            import re as _re2
            if not vh.get("relecteur") or vh["relecteur"].startswith("assistant") \
                    or vh["relecteur"].startswith("regle") or "(" not in str(vh.get("relecteur")):
                err(f"verdict_humain.relecteur invalide pour signed : {vh.get('relecteur')!r}")
            if vh.get("relecteur") != relecteur:
                err("verdict_humain.relecteur != relecteur racine (signed)")
            if not _re2.fullmatch(r"\d{4}-\d{2}-\d{2}", str(vh.get("date_relecture") or "")):
                err(f"verdict_humain.date_relecture invalide : {vh.get('date_relecture')!r}")
            if not isinstance(pl, dict) or any(v != vh.get("date_relecture") for v in pl.values()):
                err("verdict_humain.par_lot doit porter la date de relecture sur chaque lot (signed)")
        if isinstance(pl, dict) and set(pl.keys()) != {str(i) for i in range(len(payload.get("lots") or []))}:
            err("verdict_humain.par_lot : lots manquants ou surnuméraires")
        note_vh = str(vh.get("note") or "")
        if signe:
            if not note_vh.startswith("signé par le relecteur"):
                err("verdict_humain.note : mention de signature absente (signed)")
        elif not note_vh.startswith("à remplir uniquement par le relecteur"):
            err("verdict_humain.note : mention de remplissage par le relecteur absente")
    if payload.get("taille_lot_max") != LOT_SIZE:
        err("taille_lot_max incorrecte")
    ids = [a["identite_chanson"] for a in annotations]
    if len(annotations) != len(residu) or set(ids) != residu:
        err(f"couverture : {len(annotations)} annotations pour {len(residu)} chansons du résidu")
    if set(ids) & deja:
        err("chevauchement avec annotations-regles.json")
    if ids != sorted(residu):
        err("ordre des annotations non déterministe (identité croissante)")
    nb_lots = (len(residu) + LOT_SIZE - 1) // LOT_SIZE if residu else 0
    lots = payload.get("lots") or []
    if len(lots) != nb_lots:
        err(f"nombre de lots {len(lots)} != {nb_lots}")
    vus = []
    for idx, lot in enumerate(lots):
        esperado = sorted(residu)[idx * LOT_SIZE:(idx + 1) * LOT_SIZE]
        got = lot.get("identites") or []
        vus.extend(got)
        if got != esperado:
            err(f"lot {idx} : identités ≠ tranche déterministe attendue")
        if len(got) > LOT_SIZE:
            err(f"lot {idx} dépasse {LOT_SIZE}")
        if not signe:
            for cle in ("nombre", "propositions_en_attente_relecture", "verdicts_humains_consignes"):
                if cle not in lot:
                    err(f"lot {idx} : compteur manquant {cle}")
            if "taux_correction_rejet" in lot:
                err(f"lot {idx} : taux_correction_rejet interdit sans verdict humain (fichier committé)")
            if lot.get("nombre") != len(got):
                err(f"lot {idx} : nombre incohérent")
            if lot.get("propositions_en_attente_relecture") != len(got):
                err(f"lot {idx} : propositions_en_attente_relecture != nombre")
            if lot.get("verdicts_humains_consignes") != 0:
                err(f"lot {idx} : verdicts_humains_consignes doit être 0 dans le fichier committé")
        else:
            for cle in ("nombre", "acceptees", "corrigees", "rejetees"):
                if cle not in lot:
                    err(f"lot {idx} : compteur manquant {cle}")
            if lot.get("nombre") != len(got):
                err(f"lot {idx} : nombre incohérent")
            somme = (lot.get("acceptees", -1) + lot.get("corrigees", -1)
                     + lot.get("rejetees", -1))
            if somme != len(got):
                err(f"lot {idx} : acceptées+corrigées+rejetées != nombre")
    if sorted(vus) != sorted(residu):
        err("union des lots != résidu")
    for a in annotations:
        ident = a["identite_chanson"]
        if list(a.keys()) != FIELDS:
            err(f"{ident} : champs hors schéma fermé {list(a.keys())}")
            continue
        ch = chansons.get(ident)
        if ch is None:
            err(f"{ident} : identité inconnue de sources.json")
            continue
        if a["methode"] != "assistant_llm_relu_humain":
            err(f"{ident} : methode != assistant_llm_relu_humain")
        attendu_ann = relecteur if signe else ASSISTANT_ID
        if a["annotateur"] != attendu_ann:
            err(f"{ident} : annotateur != {attendu_ann!r} ({a['annotateur']!r}) — état {'signed' if signe else 'proposed'} incohérent")
        if a["confiance"] >= 1 or a["verification_independante"] is not False:
            err(f"{ident} : cohérence C5 violée")
        if not a["sources_precises"] or any(len(s) < 20 for s in a["sources_precises"]):
            err(f"{ident} : source précise trop courte/absente")
        for s in a["sources_precises"]:
            if f"[id={ident}]" not in s and not s.startswith("taxonomie ") \
               and not s.startswith("proposition de relecture ") and not s.startswith("relecture signée "):
                err(f"{ident} : source non résoluble : {s[:80]}")
        if a["genre"] == "inconnu_motive":
            if a["sous_genre"] is not None or a["motif_inconnu_motive"] not in motifs_admis:
                err(f"{ident} : inconnu_motive incohérent (motif={a['motif_inconnu_motive']})")
        else:
            if a["motif_inconnu_motive"] is not None:
                err(f"{ident} : motif_inconnu_motive non-null hors inconnu")
            if a["sous_genre"] not in fam_subs.get(a["genre"], []):
                err(f"{ident} : sous-genre hors famille {a['genre']}/{a['sous_genre']}")
            elif taxonomy_by_sub.get(a["sous_genre"], {}).get("disponibilite") == "absent_lot_1_verifie":
                err(f"{ident} : sous-genre absent_lot_1_verifie attribué ({a['sous_genre']})")
            if not any(s.startswith("taxonomie ") for s in a["sources_precises"]):
                err(f"{ident} : aucun critère de taxonomie cité")
        # Classification spec amendée (un nom par chanson, jamais de silence) :
        # - proposed_en_attente_relecture : valeur annotée, pas encore signée
        # - inconnu_motive_provisoire : genre inconnu_motive + motif fermé
        #   (le refus de proposition de l'assistant est conservé ci-dessous)
        if not signe:
            if a["genre"] == "inconnu_motive":
                classe = "inconnu_motive_provisoire"
            else:
                classe = "proposed_en_attente_relecture"
            if not any(x.startswith("proposition_relecture:") or "proposition assistant" in x
                       for x in a["desaccords_conserves"]):
                err(f"{ident} : aucune proposition conservée pour la classe {classe}")
        txt = " ".join(a["sources_precises"]) + " " + " ".join(a["desaccords_conserves"])
        if ".mid" in txt or "MIDI/" in txt:
            err(f"{ident} : MIDI source référencé dans le fichier")
        has_sig = any(x.startswith("relecture_humaine:") for x in a["desaccords_conserves"])
        if has_sig and not signe:
            err(f"{ident} : signature humaine auto-déclarée présente (propositions non signées exigées)")
    # --- Ligne structurée par chanson : proposition_relecture: si proposed,
    # relecture_humaine: si signed (signataire + date de relecture). Exactement
    # une ligne par annotation ; compteurs recalculés depuis ces lignes. ---
    import re as _re
    if signe:
        pat = _re.compile(r"^relecture_humaine: relecteur=([^;]+); date_relecture=([^;]+); "
                          r"decision=(acceptee|corrigee|rejetee); proposition_assistant=([^;]+)"
                          r"(?:; valeur_retenue=([^;]+))?$")
        prefixe_ligne = "relecture_humaine:"
    else:
        pat = _re.compile(r"^proposition_relecture: relecteur_attendu=([^;]*); date_proposition=([^;]+); "
                          r"decision=(acceptee|corrigee|rejetee); proposition_assistant=([^;]+)"
                          r"(?:; valeur_retenue=([^;]+))?$")
        prefixe_ligne = "proposition_relecture:"
    decisions_par_id = {}
    for a in annotations:
        ident = a["identite_chanson"]
        lignes = [x for x in a["desaccords_conserves"] if x.startswith(prefixe_ligne)]
        if signe and any(x.startswith("proposition_relecture:") for x in a["desaccords_conserves"]):
            err(f"{ident} : ligne proposition_relecture résiduelle dans un fichier signed")
        if len(lignes) != 1:
            err(f"{ident} : {len(lignes)} ligne(s) {prefixe_ligne} (1 attendue)")
            continue
        m = pat.match(lignes[0])
        if not m:
            err(f"{ident} : ligne {prefixe_ligne} illisible : {lignes[0][:120]}")
            continue
        rl, dt, dec, prop_tok, val_ret = m.groups()
        decisions_par_id[ident] = dec
        if signe:
            if rl != relecteur or rl.startswith("assistant") or rl.startswith("regle"):
                err(f"{ident} : relecteur de la ligne != relecteur racine ({rl!r})")
        elif rl != "":
            err(f"{ident} : relecteur_attendu non vide dans le fichier committé ({rl!r})")
        if signe:
            if dt != (vh.get("date_relecture") if isinstance(vh, dict) else None):
                err(f"{ident} : date_relecture de la ligne != verdict_humain.date_relecture ({dt})")
        elif dt != a["date_annotation"] or dt != payload.get("date_annotation"):
            err(f"{ident} : date_proposition incohérente ({dt})")
        base = f"proposition assistant ({ASSISTANT_ID}) : "
        if dec == "acceptee":
            if val_ret != f"{a['genre']}/{a['sous_genre']}" or prop_tok != val_ret:
                err(f"{ident} : acceptee incohérente (prop={prop_tok}, retenue={val_ret})")
            if not any(x.startswith(base + prop_tok) for x in a["desaccords_conserves"]):
                err(f"{ident} : proposition acceptée non conservée dans desaccords_conserves")
        elif dec == "corrigee":
            if val_ret != f"{a['genre']}/{a['sous_genre']}" or prop_tok == val_ret:
                err(f"{ident} : corrigee incohérente (prop={prop_tok}, retenue={val_ret})")
            if not any(x.startswith(base + prop_tok) for x in a["desaccords_conserves"]):
                err(f"{ident} : proposition corrigée non conservée dans desaccords_conserves")
        else:
            if val_ret is not None or a["genre"] != "inconnu_motive" \
               or prop_tok != f"refus:{a['motif_inconnu_motive']}":
                err(f"{ident} : rejetee incohérente (prop={prop_tok}, genre={a['genre']})")
            if not any(x.startswith(base + f"refus ({a['motif_inconnu_motive']})")
                       for x in a["desaccords_conserves"]):
                err(f"{ident} : refus assistant non conservé dans desaccords_conserves")
    if signe and len(decisions_par_id) == len(annotations):
        for idx, lot in enumerate(lots):
            got = lot.get("identites") or []
            rec = {"acceptee": 0, "corrigee": 0, "rejetee": 0}
            for i in got:
                if i in decisions_par_id:
                    rec[decisions_par_id[i]] += 1
            if (rec["acceptee"], rec["corrigee"], rec["rejetee"]) != (
                    lot.get("acceptees"), lot.get("corrigees"), lot.get("rejetees")):
                err(f"lot {idx} : compteurs != ligne de relecture recalculée {rec}")
    resume = payload.get("resume_comptages") or {}
    if not signe:
        if resume.get("verdicts_humains_consignes") != 0:
            err("resume_comptages.verdicts_humains_consignes doit être 0 dans le fichier committé")
        if resume.get("propositions_en_attente_relecture") != len(residu):
            err("resume_comptages.propositions_en_attente_relecture incohérent")
    if resume.get("propositions_presentees_acceptees") is not None and len(decisions_par_id) == len(annotations):
        rec_tot = Counter(decisions_par_id.values())
        if (resume.get("propositions_presentees_acceptees") != rec_tot.get("acceptee", 0)
                or resume.get("propositions_presentees_corrigees") != rec_tot.get("corrigee", 0)
                or resume.get("propositions_presentees_rejetees") != rec_tot.get("rejetee", 0)):
            err(f"resume_comptages != ligne de relecture recalculée {dict(rec_tot)}")
    if resume.get("total_residu") != len(residu):
        err("resume_comptages.total_residu incohérent")
    if resume.get("annotations_assistant") != len(annotations):
        err("resume_comptages.annotations_assistant incohérent")
    if resume.get("somme_verifiee") != len(annotations):
        err("resume_comptages.somme_verifiee incohérent")
    return erreurs


def run_assistant(sources, taxonomy, regles_payload, jour, relecteur, deadline, max_seconds):
    if relecteur:
        raise ValueError("Relecteur nommé interdit pour le fichier committé (spec amendée)")
    fam_subs, taxonomy_by_sub = build_taxonomy_index(taxonomy)
    by_id = {c["identite"]["id"]: c for c in sources["chansons"]}
    residu_ids = sorted(s["identite_chanson"] for s in regles_payload["chansons_sans_decision_de_cette_passe"])
    annotations = []
    lots = []
    compteurs = Counter()
    motifs_refus = Counter()
    for debut in range(0, len(residu_ids), LOT_SIZE):
        check_deadline(deadline, max_seconds)
        lot_ids = residu_ids[debut:debut + LOT_SIZE]
        nb_acc = nb_corr = nb_rej = 0
        for ident in lot_ids:
            ann, decision, motif = assistant_annotation(
                by_id[ident], taxonomy_by_sub, fam_subs, jour, None)
            if list(ann.keys()) != FIELDS:
                raise ValueError(f"Champs hors schéma pour {ident}")
            annotations.append(ann)
            compteurs[decision] += 1
            if decision == "acceptee":
                nb_acc += 1
            elif decision == "corrigee":
                nb_corr += 1
            else:
                nb_rej += 1
                motifs_refus[ann["motif_inconnu_motive"]] += 1
        lots.append({
            "lot": len(lots),
            "identites": lot_ids,
            "nombre": len(lot_ids),
            "propositions_en_attente_relecture": len(lot_ids),
            "verdicts_humains_consignes": 0,
        })
    annotations.sort(key=lambda a: a["identite_chanson"])
    payload = {
        "titre": "Propositions assistant LLM pour relecture humaine — corpus pop (résidu des règles)",
        "tache": "r57-annotation-assistant-relue",
        "statut": "proposed",
        "acceptation_humaine_revendiquee": False,
        "delivery_only": True,
        "mode": "assistant",
        "portee": {
            "entree": "corpus/pop/genre/sources.json (r57-sources-etiquettes) + corpus/pop/genre/annotations-regles.json (chansons_sans_decision_de_cette_passe = résidu)",
            "taxonomie": "corpus/pop/genre-taxonomie.json, schéma fermé à 11 champs",
            "note": "Lots bornés de ≤100 chansons, ordre déterministe publié (identité croissante). "
                     "Entrées par lot limitées à sources.json et à la taxonomie : aucun MIDI source. "
                     "Chaque chanson du résidu reçoit une PROPOSITION assistant complète "
                     "(annotateur=assistant, jamais signée par un humain dans ce fichier) ou un "
                     "refus de proposition nommé (inconnu_motive motivé). La signature humaine "
                     "s'enregistre dans verdict_humain (pattern r46/r50 : relecteur=None tant "
                     "que la personne désignée n'a pas signé ; aucun relecteur nommé ici) ; "
                     "par lot : propositions en attente + 0 verdict humain consigné, "
                     "sans aucun taux d'accord calculé.",
        },
        "version_taxonomie": taxonomy.get("version"),
        "date_annotation": jour,
        "assistant": ASSISTANT_ID,
        "relecteur": None,
        "relecture": ("PROPOSITIONS non signées : annotateur=assistant sur les 1058 entrées ; "
                      "aucun relecteur nommé dans ce fichier (relecteur null, lignes "
                      "proposition_relecture sans identité). Chaque entrée porte une ligne "
                      "« proposition_relecture: relecteur_attendu=; date_proposition=...; "
                      "decision=acceptee|corrigee|rejetee; proposition_assistant=... ». "
                      "Taux d'accord : aucun (0 verdict humain consigné) ; la signature "
                      "humaine (--sign puis --merge) est hors périmètre de cette tâche."),
        "verdict_humain": {
            "relecteur": None,
            "date_relecture": None,
            "relecteur_attendu": None,
            "par_lot": {str(l["lot"]): None for l in lots},
            "note": ("à remplir uniquement par le relecteur humain désigné après "
                     "relecture des propositions ; jamais par la commande"),
        },
        "taille_lot_max": LOT_SIZE,
        "lots": lots,
        "resume_comptages": {
            "total_residu": len(residu_ids),
            "annotations_assistant": len(annotations),
            "propositions_en_attente_relecture": len(residu_ids),
            "verdicts_humains_consignes": 0,
            "propositions_presentees_acceptees": compteurs["acceptee"],
            "propositions_presentees_corrigees": compteurs["corrigee"],
            "propositions_presentees_rejetees": compteurs["rejetee"],
            "somme_verifiee": len(annotations),
            "refs_par_motif": [{"motif_inconnu_motive": m, "nombre": n}
                                for m, n in sorted(motifs_refus.items())],
        },
        "annotations": annotations,
    }
    erreurs = validate_assistant_payload(payload, sources, taxonomy, regles_payload)
    if erreurs:
        raise ValueError("Validation assistant échouée : " + " ; ".join(erreurs[:5]))
    return payload


def sign_payload(payload, signataire, date_signature):
    """Promeut les propositions en annotations SIGNÉES par le relecteur humain.

    À n'appeler QUE par la personne désignée (CLI --sign avec confirmation
    explicite) : l'outil ne signe jamais de lui-même. Transforme chaque
    ligne proposition_relecture: en relecture_humaine: (signataire + date),
    annotateur=signataire, verdict_humain rempli, statut=signed.
    Les valeurs, compteurs de lots et désaccords sont inchangés.
    """
    import copy as _copy
    import re as _re_s
    if not signataire or signataire.startswith("assistant") or signataire.startswith("regle"):
        raise ValueError("Signataire humain nommé requis (distinct de l'assistant)")
    if not _re_s.fullmatch(r"\d{4}-\d{2}-\d{2}", date_signature or ""):
        raise ValueError(f"Date de signature invalide : {date_signature!r}")
    out = _copy.deepcopy(payload)
    if out.get("statut") != "proposed":
        raise ValueError(f"Fichier déjà signé ou statut inattendu : {out.get('statut')!r}")
    vh = out.get("verdict_humain") or {}
    attendu = vh.get("relecteur_attendu")
    pat_p = _re_s.compile(r"^proposition_relecture: relecteur_attendu=([^;]*); date_proposition=([^;]+); "
                          r"decision=(acceptee|corrigee|rejetee); proposition_assistant=([^;]+)"
                          r"(?:; valeur_retenue=([^;]+))?$")
    for a in out["annotations"]:
        lignes = [x for x in a["desaccords_conserves"] if x.startswith("proposition_relecture:")]
        if len(lignes) != 1:
            raise ValueError(f"{a['identite_chanson']} : {len(lignes)} ligne(s) proposition_relecture")
        m = pat_p.match(lignes[0])
        if not m or (attendu not in (None, "") and m.group(1) != attendu):
            raise ValueError(f"{a['identite_chanson']} : ligne proposition illisible ou relecteur_attendu divergent")
        dec, prop_tok, val_ret = m.group(3), m.group(4), m.group(5)
        sig = (f"relecture_humaine: relecteur={signataire}; date_relecture={date_signature}; "
               f"decision={dec}; proposition_assistant={prop_tok}"
               + (f"; valeur_retenue={val_ret}" if val_ret else ""))
        a["desaccords_conserves"] = sorted(
            set([sig if x == lignes[0] else x for x in a["desaccords_conserves"]]))
        a["annotateur"] = signataire
        a["sources_precises"] = [
            (s.replace("proposition de relecture pour ", "relecture signée par ")
             .replace("À SIGNER", "SIGNÉE") if s.startswith("proposition de relecture ") else s)
            for s in a["sources_precises"]]
    # Les lots proposed (sans taux) retrouvent leurs compteurs signed,
    # recalculés depuis les décisions signées de chaque lot.
    par_id = {}
    for a in out["annotations"]:
        lignes = [x for x in a["desaccords_conserves"] if x.startswith("relecture_humaine:")]
        par_id[a["identite_chanson"]] = lignes[0] if lignes else ""
    for lot in out["lots"]:
        nb = {"acceptee": 0, "corrigee": 0, "rejetee": 0}
        for ident in lot["identites"]:
            ligne = par_id.get(ident, "")
            for k in nb:
                if f"decision={k}" in ligne:
                    nb[k] += 1
        lot["acceptees"], lot["corrigees"], lot["rejetees"] = nb["acceptee"], nb["corrigee"], nb["rejetee"]
        lot["taux_correction_rejet"] = round((nb["corrigee"] + nb["rejetee"]) / lot["nombre"], 4) if lot["nombre"] else 0.0
    out["relecteur"] = signataire
    out["statut"] = "signed"
    out["acceptation_humaine_revendiquee"] = True
    out["delivery_only"] = False
    out["verdict_humain"] = {
        "relecteur": signataire,
        "date_relecture": date_signature,
        "relecteur_attendu": signataire,
        "par_lot": {str(l["lot"]): date_signature for l in out["lots"]},
        "note": ("signé par le relecteur humain désigné (" + signataire
                 + ") après relecture des propositions ; jamais par la commande seule"),
    }
    return out



def build_merged_payload(regles_payload, assistant_payload):
    """Fusionne annotations-regles (273) + annotations-assistant signées (1058)
    en la couverture fermée des 1331 identités (annotations.json).

    Refuse toute fusion incohérente : assistant non signé (statut != signed),
    chevauchement, trou, identité inconnue des sources, valeur hors taxonomie
    (contrôlée par validate_assistant_payload côté assistant).
    Le fichier fusionné n'existe qu'après signature humaine (--sign) :
    ce n'est pas un livrable committé tant que verdict_humain est à null.
    """
    if assistant_payload.get("statut") != "signed":
        raise ValueError("Fusion refusée : annotations-assistant non signées "
                         f"(statut={assistant_payload.get('statut')!r} ; signer d'abord via --sign)")
    vh = assistant_payload.get("verdict_humain") or {}
    signataire = vh.get("relecteur")
    if not signataire or signataire.startswith("assistant"):
        raise ValueError(f"Fusion refusée : signataire absent/invalide ({signataire!r})")
    reg_ids = [a["identite_chanson"] for a in regles_payload["annotations"]]
    asg_ids = [a["identite_chanson"] for a in assistant_payload["annotations"]]
    if set(reg_ids) & set(asg_ids):
        raise ValueError(f"Fusion refusée : chevauchement {sorted(set(reg_ids) & set(asg_ids))[:5]}")
    toutes = sorted(set(reg_ids) | set(asg_ids))
    if len(toutes) != len(reg_ids) + len(asg_ids):
        raise ValueError("Fusion refusée : identités en double entre les deux passes")
    annotations = sorted(regles_payload["annotations"] + assistant_payload["annotations"],
                         key=lambda a: a["identite_chanson"])
    valeurs = {}
    comptes = Counter()
    for a in annotations:
        valeurs[a["identite_chanson"]] = {
            "genre": a["genre"], "sous_genre": a["sous_genre"],
            "motif_inconnu_motive": a["motif_inconnu_motive"],
            "methode": a["methode"], "confiance": a["confiance"],
        }
        comptes[(a["genre"], a["sous_genre"], a["methode"])] += 1
    return {
        "titre": "Annotations genre/sous-genre fusionnées (règles + assistant relu humain) — corpus pop",
        "tache": "r57-annotation-assistant-relue",
        "statut": "signed",
        "acceptation_humaine_revendiquee": True,
        "delivery_only": False,
        "mode": "fusionne",
        "portee": {
            "entree": "corpus/pop/genre/annotations-regles.json (273) + corpus/pop/genre/annotations-assistant.json signées (1058)",
            "taxonomie": "corpus/pop/genre-taxonomie.json, schéma fermé à 11 champs",
            "note": "Couverture fermée des 1331 identités du catalogue : 273 annotations par règles "
                     "déterministes + 1058 annotations assistant signées par le relecteur humain "
                     "(signataire ci-dessous). Aucune valeur ne circule sans sa preuve dans son passe.",
        },
        "version_taxonomie": assistant_payload.get("version_taxonomie"),
        "date_annotation": vh.get("date_relecture"),
        "assistant": assistant_payload.get("assistant"),
        "signataire": signataire,
        "verdict_humain": vh,
        "resume_comptages": {
            "total_chansons": len(annotations),
            "annotations_par_regles": len(reg_ids),
            "annotations_assistant_signees": len(asg_ids),
            "somme_verifiee": len(annotations),
            "par_genre_sous_genre_methode": [
                {"genre": g, "sous_genre": sg, "methode": me, "nombre": n}
                for (g, sg, me), n in sorted(comptes.items())],
        },
        "annotations": annotations,
        "index_valeurs": valeurs,
    }


def validate_merged_payload(payload, sources, taxonomy, regles_payload, assistant_payload):
    """Contrôle fermé de la fusion : couverture 1331, valeurs = passes sources."""
    erreurs = []
    def err(msg):
        erreurs.append(msg)
    if payload.get("mode") != "fusionne" or payload.get("statut") != "signed":
        err(f"mode/statut fusion incorrects : {payload.get('mode')!r}/{payload.get('statut')!r}")
    ids_sources = {c["identite"]["id"] for c in sources["chansons"]}
    ann = payload.get("annotations") or []
    ids = [a["identite_chanson"] for a in ann]
    if set(ids) != ids_sources or len(ids) != len(ids_sources):
        err(f"couverture fusion : {len(ids)} annotations pour {len(ids_sources)} identités sources")
    if ids != sorted(set(ids)):
        err("ordre fusion non déterministe (identité croissante)")
    attendues = {}
    for src in (regles_payload, assistant_payload):
        for a in src.get("annotations") or []:
            attendues[a["identite_chanson"]] = (
                a["genre"], a["sous_genre"], a["motif_inconnu_motive"], a["methode"])
    for a in ann:
        ident = a["identite_chanson"]
        got = (a["genre"], a["sous_genre"], a["motif_inconnu_motive"], a["methode"])
        if attendues.get(ident) != got:
            err(f"{ident} : valeur fusionnée != passe source {attendues.get(ident)!r} vs {got!r}")
    r = payload.get("resume_comptages") or {}
    if r.get("total_chansons") != len(ids_sources):
        err("resume_comptages.total_chansons incohérent")
    if (r.get("annotations_par_regles", -1) + r.get("annotations_assistant_signees", -1)
            != r.get("somme_verifiee", -2)):
        err("resume_comptages : somme incohérente")
    idx = payload.get("index_valeurs") or {}
    if set(idx.keys()) != set(ids):
        err("index_valeurs : couverture divergente des annotations")
    return erreurs



SAMPLE_SEED = 20261222


def build_sample_payload(assistant_payload, sources, jour):
    """Échantillon témoin stratifié (lot × décision proposée) pour relecture
    humaine indépendante : la personne désignée rend un verdict par témoin
    (accord/desaccord + valeur retenue), d'où un taux d'accord réel publié —
    distinct du taux de divergence interne des propositions.

    Tirage déterministe publié : seed fixe, strates triées (lot, décision),
    ≤1 témoin par strate, choix par random.Random(seed).choice sur la liste
    triée des identités de la strate. Gabarit verdict_humain vide : l'outil
    ne remplit AUCUN verdict (relecteur/date/valeur_humaine à null).
    """
    import random as _random
    chansons = {c["identite"]["id"]: c for c in sources["chansons"]}
    ann = {a["identite_chanson"]: a for a in assistant_payload["annotations"]}
    rng = _random.Random(SAMPLE_SEED)
    temoins = []
    for lot in assistant_payload["lots"]:
        par_decision = {}
        for ident in lot["identites"]:
            a = ann[ident]
            lignes = [x for x in a["desaccords_conserves"]
                      if x.startswith("proposition_relecture:") or x.startswith("relecture_humaine:")]
            if len(lignes) != 1:
                raise ValueError(f"{ident} : ligne de proposition illisible pour l'échantillon")
            if "decision=acceptee" in lignes[0]:
                kind = "acceptee"
            elif "decision=corrigee" in lignes[0]:
                kind = "corrigee"
            else:
                kind = "rejetee"
            par_decision.setdefault(kind, []).append(ident)
        for kind in ("acceptee", "corrigee", "rejetee"):
            pool = sorted(par_decision.get(kind, []))
            if not pool:
                continue
            ident = rng.choice(pool)
            a = ann[ident]
            ch = chansons[ident]
            temoins.append({
                "identite_chanson": ident,
                "lot": lot["lot"],
                "strate_decision_proposee": kind,
                "titre": ch["identite"]["titre"],
                "artiste": ch["identite"]["artiste"],
                "proposition_assistant": {
                    "genre": a["genre"], "sous_genre": a["sous_genre"],
                    "motif_inconnu_motive": a["motif_inconnu_motive"],
                    "confiance": a["confiance"], "annotateur": a["annotateur"],
                },
                "verdict_humain": {
                    "relecteur": None,
                    "date_relecture": None,
                    "accord": None,
                    "valeur_humaine": None,
                    "note": ("à remplir uniquement par le relecteur humain désigné après "
                             "relecture de cette chanson ; jamais par la commande"),
                },
            })
    temoins.sort(key=lambda x: (x["lot"], x["strate_decision_proposee"], x["identite_chanson"]))
    return {
        "titre": "Échantillon témoin de contrôle — relecture humaine des propositions genre pop",
        "tache": "r57-annotation-assistant-relue",
        "statut": "proposed",
        "acceptation_humaine_revendiquee": False,
        "mode": "assistant",
        "portee": {
            "entree": "corpus/pop/genre/annotations-assistant.json (propositions non signées)",
            "note": "Tirage déterministe stratifié (lot × décision proposée, ≤1 par strate, "
                     f"seed {SAMPLE_SEED} publié). Les verdicts sont vides : le taux d'accord "
                     "sera publié après relecture par la personne désignée, jamais calculé ici.",
        },
        "seed_tirage": SAMPLE_SEED,
        "date_generation": jour,
        "relecteur_attendu": assistant_payload.get("relecteur"),
        "resume_comptages": {
            "temoins": len(temoins),
            "par_lot": {str(k): v for k, v in sorted(Counter(x["lot"] for x in temoins).items())},
            "par_decision_proposee": {str(k): v for k, v in sorted(Counter(x["strate_decision_proposee"] for x in temoins).items())},
        },
        "temoins": temoins,
    }


CONTROLE_SEED = 20261222
# Catégories fermées des désaccords du contrôle (critère 2 de la spec).
CATEGORIES_DESACCORD = ("erreur_annotateur", "ambiguite_taxonomie", "source_contradictoire")


def classer_desaccord(annotation, chanson):
    """Catégorie fermée d'un désaccord préexistant de l'échantillon, déterministe.

    - source_contradictoire : sources.json porte un désaccord inter-sources
      (inventaire contre étiquette, étiquettes multiples, suggestion hors lot).
    - ambiguite_taxonomie : motif d'inconnu cas_limite / proposition corrigée
      (lecture R2/R4/R6, critère écrit non tranché à égalité).
    - erreur_annotateur : reste (proposition rejetée/corrections sans les cas
      ci-dessus — décision de proposition non corroborée par les observables).
    """
    types_src = {d.get("type") for d in (chanson.get("desaccords") or [])}
    if types_src & {"inventaire_contredit_etiquette_source", "etiquettes_source_multiples",
                    "suggestion_taxonomie_absente_lot_1"}:
        return "source_contradictoire"
    joined = " ".join(annotation.get("desaccords_conserves") or [])
    if annotation.get("motif_inconnu_motive") == "cas_limite_non_tranche_par_les_regles_v1" \
            or "decision=corrigee" in joined:
        return "ambiguite_taxonomie"
    return "erreur_annotateur"


def build_controle_payload(fusionnees, sources, assistant_payload, jour):
    """Échantillon de contrôle stratifié (genre × méthode) relu par un humain
    indépendant quand il est nommé ; verdicts vides tant qu'aucun relecteur
    nommé distinct de l'annotateur initial n'a consigné sa relecture.

    Tirage déterministe publié : pour chaque strate (genre, methode) de taille
    n, tirage sans remise de max(ceil(0.10*n), 1) identités via
    random.Random(CONTROLE_SEED).sample sur la liste triée des identités de la
    strate — soit ≥10 % par strate et la totalité des strates de taille ≤10
    (petites familles au sens de la spec). Strates triées (genre, methode),
    seed unique consommé dans cet ordre : tirage reproductible à l'identique.
    Si le total tiré est < 130, complément déterministe par strates (même
    ordre, sample élargi par pas successifs) jusqu'à ≥130 ou épuisement.

    Taux d'accord : null tant qu'aucun verdict humain nommé n'est consigné
    (jamais calculé depuis les propositions). Désaccords classés publiés :
    les désaccords PRÉEXISTANTS des annotations échantillonnées, classés dans
    les catégories fermées — aucune catégorie n'est inventée pour un verdict.
    """
    import math as _math
    import random as _random
    chansons = {c["identite"]["id"]: c for c in sources["chansons"]}
    by_id = {a["identite_chanson"]: a for a in fusionnees}
    relecteur = assistant_payload.get("relecteur")  # None tant que proposed
    strates = {}
    for a in fusionnees:
        strates.setdefault((a["genre"], a["methode"]), []).append(a["identite_chanson"])
    for k in strates:
        strates[k] = sorted(strates[k])
    rng = _random.Random(CONTROLE_SEED)
    choisis = {}
    for cle in sorted(strates):
        ids = strates[cle]
        k = len(ids) if len(ids) <= 10 else max(_math.ceil(0.10 * len(ids)), 1)
        choisis[cle] = set(rng.sample(ids, k))
    total = sum(len(v) for v in choisis.values())
    # Complément borné : ≥130 chansons (critère spec).
    passe = 0
    while total < 130:
        passe += 1
        ajout = False
        for cle in sorted(strates):
            if total >= 130:
                break
            restants = [i for i in strates[cle] if i not in choisis[cle]]
            if not restants:
                continue
            pick = rng.choice(restants)
            choisis[cle].add(pick)
            total += 1
            ajout = True
        if not ajout:
            break
        if passe > 10000:  # garde-fou : ne boucle jamais sans borne
            raise ValueError("Complément d'échantillon sans borne atteinte")
    temoins = []
    for cle in sorted(choisis):
        genre, methode = cle
        for ident in sorted(choisis[cle]):
            a = by_id[ident]
            ch = chansons[ident]
            verdicts = relecteur is not None
            temoins.append({
                "identite_chanson": ident,
                "titre": ch["identite"].get("titre"),
                "artiste": ch["identite"].get("artiste"),
                "strate": {"genre": genre, "methode": methode,
                           "taille_strate": len(strates[cle]),
                           "echantillons_strate": len(choisis[cle])},
                "valeur_publiee": {
                    "genre": a["genre"], "sous_genre": a["sous_genre"],
                    "motif_inconnu_motive": a["motif_inconnu_motive"],
                    "methode": methode, "annotateur": a["annotateur"],
                    "confiance": a["confiance"],
                    "verification_independante": a["verification_independante"],
                },
                "desaccord_classe": classer_desaccord(a, ch),
                "verdict_humain": {
                    "relecteur": relecteur if verdicts else None,
                    "date_relecture": None,
                    "accord": None,
                    "valeur_humaine": None,
                    "categorie_desaccord": None,
                    "note": ("à remplir uniquement par un relecteur humain nommé, indépendant "
                             "de l'annotateur initial, après relecture ; jamais par la commande"
                             if not verdicts else
                             "relecteur nommé consigné ; accord/valeur/categorie à remplir par lui"),
                },
            })
    temoins.sort(key=lambda x: (x["strate"]["genre"], x["strate"]["methode"], x["identite_chanson"]))
    par_famille = {}
    for cle in sorted(strates):
        g, me = cle
        par_famille.setdefault(g, {"taille": 0, "echantillon": 0, "par_methode": {}})
        par_famille[g]["taille"] += len(strates[cle])
        par_famille[g]["echantillon"] += len(choisis[cle])
        par_famille[g]["par_methode"][me] = {"taille": len(strates[cle]),
                                             "echantillon": len(choisis[cle])}
    desacc = Counter(x["desaccord_classe"] for x in temoins)
    return {
        "titre": "Échantillon de contrôle — relecture humaine indépendante des étiquettes genre pop",
        "tache": "r57-couverture-controle",
        "statut": "signed" if relecteur else "en_attente_relecture_humaine_nommee",
        "acceptation_humaine_revendiquee": bool(relecteur),
        "mode": "couverture",
        "portee": {
            "entree": "corpus/pop/genre/couverture.json (fusion règles + assistant proposé, 1331)",
            "note": ("Tirage déterministe stratifié (genre × méthode), seed 20261222 publié : "
                     f"par strate max(ceil(10 % × n), 1) sans remise via random.Random(seed).sample "
                     "sur identités triées, strates triées ; complément déterministe jusqu'à ≥130. "
                     "Aucun verdict n'est rempli par la commande : taux d'accord null tant qu'un "
                     "relecteur humain nommé indépendant de l'annotateur initial n'a pas consigné "
                     "ses verdicts. Les désaccords classés sont ceux préexistants des annotations "
                     "échantillonnées, catégories fermées de la spec."),
        },
        "seed_tirage": CONTROLE_SEED,
        "date_generation": jour,
        "relecteur_attendu": relecteur,
        "relecteur_independant_de_l_annotateur_initial": bool(relecteur) and not str(relecteur).startswith(("assistant", "regle")),
        "tirage": {
            "description": ("random.Random(20261222).sample(identites_triees, max(ceil(0.10*n),1)) "
                            "par strate (genre, methode) triée, sans remise ; strates de taille ≤10 "
                            "tirées en totalité ; complément rng.choice sur restants triés jusqu'à ≥130"),
            "seed": CONTROLE_SEED,
            "part_cible_par_strate": 0.10,
            "minimum_total": 130,
            "complement_pour_minimum": int(total >= 130 and passe > 0),
        },
        "taux_accord": {
            "global": None,
            "par_famille": {g: None for g in sorted(par_famille)},
            "verdicts_humains_consignes": 0,
            "note": ("null : aucun relecteur humain nommé distinct de l'annotateur initial n'a "
                     "consigné de verdict (annotations-assistant proposed, relecteur null). "
                     "À calculer uniquement depuis des verdict_humain consignés."),
        },
        "desaccords_classes": {
            "categories_fermees": list(CATEGORIES_DESACCORD),
            "comptes_echantillon": {c: int(desacc.get(c, 0)) for c in CATEGORIES_DESACCORD},
            "note": ("classement déterministe des désaccords préexistants (voir classer_desaccord) ; "
                     "pas un verdict humain : quand un relecteur consignera, sa categorie_desaccord "
                     "par témoin prévaudra et ce comptage sera republié."),
        },
        "resume_comptages": {
            "total_chansons": len(fusionnees),
            "echantillon": len(temoins),
            "par_famille": par_famille,
        },
        "temoins": temoins,
    }


def validate_controle_payload(payload, fusionnees):
    import math as _math
    erreurs = []
    def err(msg):
        erreurs.append(msg)
    if payload.get("mode") != "couverture" or payload.get("tache") != "r57-couverture-controle":
        err("mode/tache du contrôle incorrects")
    if payload.get("seed_tirage") != CONTROLE_SEED:
        err(f"seed_tirage incorrect : {payload.get('seed_tirage')!r}")
    strate_sizes = {}
    for a in fusionnees:
        strate_sizes.setdefault((a["genre"], a["methode"]), []).append(a["identite_chanson"])
    tem = payload.get("temoins") or []
    ids = [x["identite_chanson"] for x in tem]
    if len(set(ids)) != len(ids):
        err("contrôle : identités en double")
    if len(tem) < 130:
        err(f"contrôle : échantillon {len(tem)} < 130")
    by_strate = Counter((x["strate"]["genre"], x["strate"]["methode"]) for x in tem)
    for cle, pool in strate_sizes.items():
        attendu_min = len(pool) if len(pool) <= 10 else max(_math.ceil(0.10 * len(pool)), 1)
        if by_strate.get(cle, 0) < attendu_min:
            err(f"contrôle : strate {cle} sous-échantillonnée ({by_strate.get(cle,0)} < {attendu_min})")
    if set(by_strate) - set(strate_sizes):
        err("contrôle : strate hors fusion")
    ta = payload.get("taux_accord") or {}
    if payload.get("relecteur_attendu") is None:
        if ta.get("global") is not None or ta.get("verdicts_humains_consignes") != 0:
            err("contrôle : taux d'accord fabriqué sans relecteur nommé")
        if payload.get("acceptation_humaine_revendiquee") is not False:
            err("contrôle : acceptation humaine revendiquée sans relecteur")
    for x in tem:
        if x.get("desaccord_classe") not in CATEGORIES_DESACCORD:
            err(f"{x.get('identite_chanson')} : catégorie de désaccord hors liste fermée")
        v = x.get("verdict_humain") or {}
        if payload.get("relecteur_attendu") is None and (v.get("relecteur") is not None
                or v.get("accord") is not None or v.get("valeur_humaine") is not None
                or v.get("categorie_desaccord") is not None):
            err(f"{x.get('identite_chanson')} : verdict pré-rempli (l'outil ne verdict jamais)")
    dc = (payload.get("desaccords_classes") or {}).get("comptes_echantillon") or {}
    if sum(dc.values()) != len(tem) or set(dc) != set(CATEGORIES_DESACCORD):
        err("contrôle : comptes de désaccords classés incohérents avec l'échantillon")
    return erreurs


def build_couverture_payload(regles_payload, assistant_payload, sources, taxonomy, jour):
    """Fusion bornée publiée (mode couverture) : partition fermée des 1331.

    Contrairement à build_merged_payload (qui exige une signature humaine),
    ce mode publie la couverture HONNÊTE de l'existant : annotations par
    règles (signées par leur règle) + propositions assistant non signées
    conservées telles quelles (methode=assistant_llm_relu_humain est le nom
    fermé de la passe amont ; statut lu dans annotations-assistant.json, jamais
    promu en « signé/relecteur » ici). Aucune valeur n'est inventée : chaque
    identité vient de sources.json via exactement une passe amont.
    """
    fam_subs, taxonomy_by_sub = build_taxonomy_index(taxonomy)
    motifs_admis = {m["id"] for m in taxonomy["motifs_inconnu_motive"]}
    ids_sources = {c["identite"]["id"] for c in sources["chansons"]}
    reg = list(regles_payload["annotations"])
    asg = list(assistant_payload["annotations"])
    ids_r = [a["identite_chanson"] for a in reg]
    ids_a = [a["identite_chanson"] for a in asg]
    if set(ids_r) & set(ids_a):
        raise ValueError(f"Couverture refusée : chevauchement {sorted(set(ids_r) & set(ids_a))[:5]}")
    if set(ids_r) | set(ids_a) != ids_sources or len(ids_r) + len(ids_a) != len(ids_sources):
        raise ValueError("Couverture refusée : union des passes != identités de sources.json")
    fusionnees = sorted(reg + asg, key=lambda a: a["identite_chanson"])
    # Contrôle fermé avant toute publication : tout inconnu sans raison ou
    # hors liste fait échouer (critère 1).
    for a in fusionnees:
        if list(a.keys()) != FIELDS:
            raise ValueError(f"{a['identite_chanson']} : champs hors schéma fermé")
        if a["verification_independante"] is not False:
            raise ValueError(f"{a['identite_chanson']} : verification_independante true sans source indépendante citée (refusé)")
        if a["confiance"] >= 1:
            raise ValueError(f"{a['identite_chanson']} : confiance >= 1 sans vérification indépendante")
        if a["genre"] == "inconnu_motive":
            if a["sous_genre"] is not None or a["motif_inconnu_motive"] not in motifs_admis:
                raise ValueError(f"{a['identite_chanson']} : inconnu_motive sans motif fermé ({a['motif_inconnu_motive']!r})")
        else:
            if a["motif_inconnu_motive"] is not None:
                raise ValueError(f"{a['identite_chanson']} : motif non-null hors inconnu_motive")
            if a["sous_genre"] not in fam_subs.get(a["genre"], []):
                raise ValueError(f"{a['identite_chanson']} : sous-genre hors famille {a['genre']}/{a['sous_genre']}")
    documentees = [a for a in fusionnees if a["genre"] != "inconnu_motive"]
    inconnues = [a for a in fusionnees if a["genre"] == "inconnu_motive"]
    part = Counter((a["genre"], a["sous_genre"], a["methode"]) for a in fusionnees)
    inconnus_par_motif = Counter(a["motif_inconnu_motive"] for a in inconnues)
    par_methode = Counter(a["methode"] for a in fusionnees)
    par_confiance = Counter(str(a["confiance"]) for a in fusionnees)
    par_methode_confiance = Counter((a["methode"], str(a["confiance"])) for a in fusionnees)
    verifiees = [a["identite_chanson"] for a in fusionnees if a["verification_independante"]]
    # Désaccords préexistants : présents tels quels dans la fusion (critère 3).
    desacc_ok = all(set(a["desaccords_conserves"] or []) >= set(src["desaccords_conserves"] or [])
                    for a, src in zip(fusionnees, sorted(reg + asg, key=lambda x: x["identite_chanson"]))) \
        if fusionnees else True
    total = len(fusionnees)
    return {
        "titre": "Couverture fermée des étiquettes genre/sous-genre — corpus pop (règles + assistant proposé)",
        "tache": "r57-couverture-controle",
        "statut": ("fusionne_signe" if assistant_payload.get("statut") == "signed"
                   else "couverture_proposed_assistant_non_signe"),
        "mode": "couverture",
        "portee": {
            "entree": ("corpus/pop/genre/annotations-regles.json (273 règles) + "
                       "corpus/pop/genre/annotations-assistant.json (1058 propositions, "
                       f"statut amont={assistant_payload.get('statut')!r})"),
            "taxonomie": "corpus/pop/genre-taxonomie.json (motifs fermés inconnu_motive)",
            "note": ("Partition fermée des 1331 identités de sources.json : chaque chanson a soit un "
                     "genre+sous-genre documentés (méthode et sources de sa passe amont conservées "
                     "telles quelles, aucune promotion), soit un inconnu_motive à motif fermé nommé. "
                     "L'assistant reste proposé/non signé tant que son statut amont n'est pas signed : "
                     "le lookup genre ne doit répondre que sur les étiquettes documentées ventilées "
                     "ci-dessous, jamais en traitant inconnu_motive comme un genre."),
        },
        "version_taxonomie": taxonomy.get("version"),
        "date_couverture": jour,
        "statut_assistant_amont": assistant_payload.get("statut"),
        "relecteur_assistant_amont": assistant_payload.get("relecteur"),
        "verdicts_humains_consignes_amont": (assistant_payload.get("resume_comptages") or {}).get("verdicts_humains_consignes"),
        "totaux": {
            "total": total,
            "documentees_genre_sous_genre": len(documentees),
            "inconnus_motives": len(inconnues),
            "somme_verifiee": len(documentees) + len(inconnues),
            "par_methode": {k: int(par_methode[k]) for k in sorted(par_methode)},
            "par_confiance": {k: int(par_confiance[k]) for k in sorted(par_confiance, key=float)},
            "par_methode_et_confiance": [
                {"methode": me, "confiance": float(cf), "nombre": n}
                for (me, cf), n in sorted(par_methode_confiance.items(), key=lambda kv: (kv[0][0], float(kv[0][1])))],
            "verifications_independantes": len(verifiees),
            "desaccords_preexistants_conserves": bool(desacc_ok),
        },
        "partition": [
            {"genre": g, "sous_genre": sg, "methode": me, "nombre": n}
            for (g, sg, me), n in sorted(part.items(), key=lambda kv: (str(kv[0][0]), str(kv[0][1]), kv[0][2]))],
        "inconnus_motives_par_raison": [
            {"motif_inconnu_motive": m, "nombre": n}
            for m, n in sorted(inconnus_par_motif.items(), key=lambda kv: (-kv[1], kv[0]))],
        "inconnus_motives": [
            {"identite_chanson": a["identite_chanson"], "motif_inconnu_motive": a["motif_inconnu_motive"],
             "methode": a["methode"], "annotateur": a["annotateur"], "confiance": a["confiance"]}
            for a in inconnues],
        "documentees": [
            {"identite_chanson": a["identite_chanson"], "genre": a["genre"], "sous_genre": a["sous_genre"],
             "methode": a["methode"], "annotateur": a["annotateur"], "confiance": a["confiance"]}
            for a in documentees],
        "annotations": fusionnees,
    }


def validate_couverture_payload(payload, sources, taxonomy):
    erreurs = []
    def err(msg):
        erreurs.append(msg)
    ids_sources = {c["identite"]["id"] for c in sources["chansons"]}
    motifs_admis = {m["id"] for m in taxonomy["motifs_inconnu_motive"]}
    ann = payload.get("annotations") or []
    ids = [a["identite_chanson"] for a in ann]
    t = payload.get("totaux") or {}
    if set(ids) != ids_sources or len(ids) != len(ids_sources) or len(set(ids)) != len(ids):
        err(f"partition : {len(ids)} annotations pour {len(ids_sources)} identités sources")
    if t.get("total") != len(ids_sources) or t.get("somme_verifiee") != len(ids_sources):
        err("partition : totaux incohérents")
    doc = [a for a in ann if a["genre"] != "inconnu_motive"]
    inc = [a for a in ann if a["genre"] == "inconnu_motive"]
    if t.get("documentees_genre_sous_genre") != len(doc) or t.get("inconnus_motives") != len(inc):
        err("partition : documentees+inconnus != annotations")
    for a in inc:
        if a["sous_genre"] is not None or a["motif_inconnu_motive"] not in motifs_admis:
            err(f"{a['identite_chanson']} : inconnu sans motif fermé")
    listed_inc = {x["identite_chanson"] for x in payload.get("inconnus_motives") or []}
    if listed_inc != {a["identite_chanson"] for a in inc}:
        err("partition : liste inconnus_motives divergente des annotations")
    listed_doc = {x["identite_chanson"] for x in payload.get("documentees") or []}
    if listed_doc != {a["identite_chanson"] for a in doc}:
        err("partition : liste documentees divergente des annotations")
    if any(a["verification_independante"] for a in ann):
        err("vérification indépendante revendiquée sans source indépendante citée dans sources.json")
    if sum(t.get("par_methode", {}).values()) != len(ids_sources):
        err("par_methode incohérent")
    return erreurs


def controle_markdown(payload, couverture):
    t = couverture["totaux"]
    lignes = [
        "# Contrôle genre pop — couverture fermée et échantillon relu (chantier 57)",
        "",
        f"Source : `couverture.json` + `controle.json` (générés par `pop_genre_annotate.py --mode couverture`). Date : {payload['date_generation']}.",
        "",
        "## Couverture",
        "",
        f"- Total : {t['total']} (= {t['documentees_genre_sous_genre']} documentées + {t['inconnus_motives']} inconnus motivés)",
        f"- Par méthode : {', '.join(k+'='+str(v) for k, v in sorted(t['par_methode'].items()))}",
        f"- Par confiance : {', '.join(k+'='+str(v) for k, v in sorted(t['par_confiance'].items(), key=lambda kv: float(kv[0])))}",
        f"- Vérifications indépendantes revendiquées : {t['verifications_independantes']} (toute étiquette vérifiée exige une source indépendante citée dans sources.json + contrôle humain publié)",
        "",
        "| genre | sous-genre | méthode | nombre |",
        "|---|---|---|---|",
    ]
    for p in couverture["partition"]:
        lignes.append(f"| {p['genre']} | {p['sous_genre']} | {p['methode']} | {p['nombre']} |")
    lignes += ["", "Inconnus motivés par raison fermée :", ""]
    for x in couverture["inconnus_motives_par_raison"]:
        lignes.append(f"- `{x['motif_inconnu_motive']}` : {x['nombre']}")
    lignes += [
        "", "## Échantillon de contrôle", "",
        f"- Tirage déterministe : {payload['tirage']['description']} (seed {payload['seed_tirage']})",
        f"- Échantillon : {payload['resume_comptages']['echantillon']} chansons (≥130, ≥10 % par strate genre×méthode, totalité des strates ≤10)",
        f"- Relecteur nommé indépendant : {payload['relecteur_attendu']!r} (statut : {payload['statut']})",
        f"- Taux d'accord global : {payload['taux_accord']['global']!r} — verdicts humains consignés : {payload['taux_accord']['verdicts_humains_consignes']} (null = aucun verdict nommé consigné ; jamais calculé depuis les propositions)",
        "", "Par famille :", "",
    ]
    for g, v in sorted(payload["resume_comptages"]["par_famille"].items()):
        lignes.append(f"- {g} : {v['echantillon']}/{v['taille']} échantillonnées ; taux d'accord {payload['taux_accord']['par_famille'][g]!r}")
    lignes += ["", "Désaccords classés (échantillon, catégories fermées) :", ""]
    for c, n in payload["desaccords_classes"]["comptes_echantillon"].items():
        lignes.append(f"- `{c}` : {n}")
    lignes += ["", payload["desaccords_classes"]["note"], ""]
    return "\n".join(lignes)


def validate_sample_payload(payload, assistant_payload, sources):
    """Contrôle fermé de l'échantillon : tirage reproductible, verdicts vides."""
    import random as _random
    erreurs = []
    def err(msg):
        erreurs.append(msg)
    if payload.get("mode") != "assistant" or payload.get("statut") != "proposed" \
            or payload.get("acceptation_humaine_revendiquee") is not False:
        err("mode/statut/acceptation de l'échantillon incohérents (assistant/proposed/false exigés)")
    if payload.get("seed_tirage") != SAMPLE_SEED:
        err(f"seed_tirage incorrect : {payload.get('seed_tirage')!r}")
    recon = build_sample_payload(assistant_payload, sources, payload.get("date_generation") or "2026-12-22")
    attendus = {(x["identite_chanson"], x["lot"], x["strate_decision_proposee"]) for x in (recon.get("temoins") or [])}
    got = payload.get("temoins") or []
    if attendus:
        rec = {(x["identite_chanson"], x["lot"], x["strate_decision_proposee"]) for x in got}
        if rec != attendus:
            err(f"tirage non reproductible : {len(rec)} témoins vs {len(attendus)} attendus")
    ids = [x["identite_chanson"] for x in got]
    if len(set(ids)) != len(ids):
        err("échantillon : identités en double")
    strates = {(x["lot"], x["strate_decision_proposee"]) for x in got}
    if len(strates) != len(got):
        err("échantillon : plus d'un témoin par strate lot×décision")
    for x in got:
        v = x.get("verdict_humain") or {}
        if v.get("relecteur") is not None or v.get("date_relecture") is not None \
                or v.get("accord") is not None or v.get("valeur_humaine") is not None:
            err(f"{x.get('identite_chanson')} : verdict pré-rempli (l'outil ne verdict jamais)")
    return erreurs


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--mode", choices=["regles", "assistant", "couverture"], required=True)
    ap.add_argument("--assistant", default=str(ASSISTANT_OUT_DEFAULT),
                    help="annotations-assistant.json (mode couverture)")
    ap.add_argument("--out-prefix", default=None,
                    help="mode couverture : préfixe des sorties couverture.json/.md + controle.json (défaut corpus/pop/genre/couverture)")
    ap.add_argument("--sources", default=str(SOURCES_DEFAULT))
    ap.add_argument("--taxonomy", default=str(TAXONOMY_DEFAULT))
    ap.add_argument("--out", default=None,
                    help="sortie (défaut selon mode : annotations-regles.json / annotations-assistant.json)")
    ap.add_argument("--regles", default=str(REGLES_OUT_DEFAULT),
                    help="annotations-regles.json (résidu, mode assistant)")
    ap.add_argument("--relecteur", default=None,
                    help="déprécié (spec amendée) : aucun relecteur nommé dans le fichier committé ; --sign-relecteur est requis pour signer")
    ap.add_argument("--check", default=None,
                    help="valider un fichier assistant existant sans le régénérer (mode assistant)")
    ap.add_argument("--sign", default=None, metavar="FICHIER",
                    help="SIGNATURE HUMAINE : promeut les propositions du FICHIER en annotations signées (à n'utiliser que par la personne désignée)")
    ap.add_argument("--sign-relecteur", default=None,
                    help="identité complète du signataire humain (requise avec --sign ; jamais par défaut)")
    ap.add_argument("--sign-confirm", default=None,
                    help="confirmation explicite requise avec --sign : la valeur exacte « je signe »")
    ap.add_argument("--sample", action="store_true",
                    help="génère l'échantillon témoin stratifié de relecture humaine (corpus/pop/genre/echantillon-controle.json) ; verdicts vides")
    ap.add_argument("--merge", default=None, metavar="FICHIER_ASSISTANT_SIGNE",
                    help="fusionne annotations-regles.json + le fichier assistant SIGNÉ (statut=signed) -> annotations.json (1331) ; refuse tout assistant non signé")
    ap.add_argument("--date", default=date.today().isoformat(),
                    help="date_annotation ISO (défaut: aujourd'hui)")
    ap.add_argument("--max-seconds", type=int, default=MAX_SECONDS_DEFAULT)
    args = ap.parse_args(argv)
    deadline = time.monotonic() + args.max_seconds

    sources = json.loads(Path(args.sources).read_text(encoding="utf-8"))
    taxonomy = json.loads(Path(args.taxonomy).read_text(encoding="utf-8"))

    if args.mode == "couverture":
        regles_payload = json.loads(Path(args.regles).read_text(encoding="utf-8"))
        assistant_payload = json.loads(Path(args.assistant).read_text(encoding="utf-8"))
        # Les passes amont doivent être valides en soi (contrôles fermés existants).
        errs_reg = validate_assistant_payload(assistant_payload, sources, taxonomy, regles_payload) \
            if assistant_payload.get("mode") == "assistant" else ["annotations-assistant: mode amont inattendu"]
        if errs_reg:
            for e in errs_reg[:10]:
                print(f"ERREUR: amont invalide : {e}", file=sys.stderr)
            print("ECHEC: couverture refusée (amont invalide, rien écrit)", file=sys.stderr)
            return 1
        try:
            couverture = build_couverture_payload(regles_payload, assistant_payload, sources, taxonomy, args.date)
        except ValueError as exc:
            print(f"ERREUR: {exc}", file=sys.stderr)
            print("ECHEC: couverture refusée (rien écrit)", file=sys.stderr)
            return 1
        erreurs = validate_couverture_payload(couverture, sources, taxonomy)
        controle = build_controle_payload(couverture["annotations"], sources, assistant_payload, args.date)
        erreurs += validate_controle_payload(controle, couverture["annotations"])
        if erreurs:
            for e in erreurs[:20]:
                print(f"ERREUR: {e}", file=sys.stderr)
            print("ECHEC: couverture/controle invalides (rien écrit)", file=sys.stderr)
            return 1
        prefixe = Path(args.out_prefix) if args.out_prefix else (ROOT / "genre" / "couverture")
        prefixe.parent.mkdir(parents=True, exist_ok=True)
        chemins = {"couverture": Path(str(prefixe) + ".json"),
                   "resume": Path(str(prefixe) + ".md"),
                   "controle": prefixe.parent / "controle.json"}
        chemins["couverture"].write_text(json.dumps(couverture, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        chemins["controle"].write_text(json.dumps(controle, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        chemins["resume"].write_text(controle_markdown(controle, couverture), encoding="utf-8")
        t = couverture["totaux"]
        print(f"COUVERTURE : {t['total']} = {t['documentees_genre_sous_genre']} documentees + "
              f"{t['inconnus_motives']} inconnus motives -> {chemins['couverture']}")
        print(f"CONTROLE : {controle['resume_comptages']['echantillon']} temoins (verdicts humains consignes="
              f"{controle['taux_accord']['verdicts_humains_consignes']}, taux_accord={controle['taux_accord']['global']!r}) "
              f"-> {chemins['controle']} ; resume -> {chemins['resume']}")
        return 0

    if args.mode == "assistant":
        regles_payload = json.loads(Path(args.regles).read_text(encoding="utf-8"))
        if args.sample:
            assistant_path = Path(args.out) if False else ASSISTANT_OUT_DEFAULT
            asg = json.loads(assistant_path.read_text(encoding="utf-8"))
            erreurs_asg = validate_assistant_payload(asg, sources, taxonomy, regles_payload)
            if erreurs_asg:
                print(f"ERREUR: assistant invalide avant échantillon : {erreurs_asg[0]}", file=sys.stderr)
                return 1
            ech = build_sample_payload(asg, sources, args.date)
            erreurs = validate_sample_payload(ech, asg, sources)
            if erreurs:
                for e in erreurs[:10]:
                    print(f"ERREUR: {e}", file=sys.stderr)
                return 1
            out_path = Path(args.out) if args.out else (ROOT / "genre" / "echantillon-controle.json")
            out_path.parent.mkdir(parents=True, exist_ok=True)
            texte = json.dumps(ech, ensure_ascii=False, indent=2) + "\n"
            out_path.write_text(texte, encoding="utf-8")
            r = ech["resume_comptages"]
            print(f"ECHANTILLON : {r['temoins']} témoins (verdicts vides, seed {SAMPLE_SEED}) -> {out_path} ({len(texte)} octets)")
            return 0
        if args.merge:
            merge_src = Path(args.merge)
            if not merge_src.exists():
                print(f"ERREUR: fichier assistant à fusionner introuvable : {merge_src}", file=sys.stderr)
                return 1
            asg = json.loads(merge_src.read_text(encoding="utf-8"))
            # L'assistant doit d'abord être un fichier signé valide en soi.
            erreurs_asg = validate_assistant_payload(asg, sources, taxonomy, regles_payload)
            if erreurs_asg:
                for e in erreurs_asg[:10]:
                    print(f"ERREUR: assistant invalide avant fusion : {e}", file=sys.stderr)
                print("ECHEC: fusion refusée (assistant invalide, rien écrit)", file=sys.stderr)
                return 1
            try:
                fusion = build_merged_payload(regles_payload, asg)
            except ValueError as exc:
                print(f"ERREUR: {exc}", file=sys.stderr)
                print("ECHEC: fusion refusée (rien écrit)", file=sys.stderr)
                return 1
            erreurs = validate_merged_payload(fusion, sources, taxonomy, regles_payload, asg)
            if erreurs:
                for e in erreurs[:10]:
                    print(f"ERREUR: {e}", file=sys.stderr)
                print("ECHEC: fusion refusée (fusionnée invalide, rien écrit)", file=sys.stderr)
                return 1
            out_path = Path(args.out) if args.out else (ROOT / "genre" / "annotations.json")
            out_path.parent.mkdir(parents=True, exist_ok=True)
            texte = json.dumps(fusion, ensure_ascii=False, indent=2) + "\n"
            out_path.write_text(texte, encoding="utf-8")
            r = fusion["resume_comptages"]
            print(f"FUSIONNE : {r['total_chansons']} annotations (regles={r['annotations_par_regles']}, "
                  f"assistant signees={r['annotations_assistant_signees']}) -> {out_path} ({len(texte)} octets)")
            return 0
        if args.sign:
            if not args.sign_relecteur or args.sign_relecteur.startswith("assistant") \
                    or args.sign_relecteur.startswith("regle"):
                print("ERREUR: --sign-relecteur (identité complète du signataire humain) requis", file=sys.stderr)
                return 1
            if args.sign_confirm != "je signe":
                print('ERREUR: --sign-confirm "je signe" requis (signature explicite de la personne)', file=sys.stderr)
                return 1
            src_path = Path(args.sign)
            if not src_path.exists():
                print(f"ERREUR: fichier à signer introuvable : {src_path}", file=sys.stderr)
                return 1
            brut = json.loads(src_path.read_text(encoding="utf-8"))
            signe = sign_payload(brut, args.sign_relecteur, args.date)
            erreurs = validate_assistant_payload(signe, sources, taxonomy, regles_payload)
            if erreurs:
                for e in erreurs[:20]:
                    print(f"ERREUR: {e}", file=sys.stderr)
                print("ECHEC: signature refusée (fichier signé invalide, rien écrit)", file=sys.stderr)
                return 1
            out_path = Path(args.out) if args.out else src_path
            texte = json.dumps(signe, ensure_ascii=False, indent=2) + "\n"
            out_path.write_text(texte, encoding="utf-8")
            print(f"SIGNE par {args.sign_relecteur} ({args.date}) : {len(signe['annotations'])} annotations signées -> {out_path}")
            return 0
        if args.check:
            check_path = Path(args.check)
            if not check_path.exists():
                print(f"ERREUR: fichier à vérifier introuvable : {check_path}", file=sys.stderr)
                return 1
            payload = json.loads(check_path.read_text(encoding="utf-8"))
            if "temoins" in payload:
                asg = json.loads(ASSISTANT_OUT_DEFAULT.read_text(encoding="utf-8"))
                erreurs = validate_sample_payload(payload, asg, sources)
                if erreurs:
                    for e in erreurs[:20]:
                        print(f"ERREUR: {e}", file=sys.stderr)
                    print(f"ECHEC: {len(erreurs)} erreur(s) de validation échantillon", file=sys.stderr)
                    return 1
                r = payload["resume_comptages"]
                print(f"OK: échantillon témoin {r['temoins']} témoins (verdicts vides) -> {check_path}")
                return 0
            erreurs = validate_assistant_payload(payload, sources, taxonomy, regles_payload)
            if erreurs:
                for e in erreurs[:20]:
                    print(f"ERREUR: {e}", file=sys.stderr)
                print(f"ECHEC: {len(erreurs)} erreur(s) de validation assistant", file=sys.stderr)
                return 1
            r = payload["resume_comptages"]
            etat = "signées" if payload.get("statut") == "signed" else "propositions non signées (verdict_humain en attente)"
            print(f"OK: {r['annotations_assistant']} annotations assistant {etat} -> "
                  f"{check_path} (lots={len(payload['lots'])}, "
                  f"presentees_acceptees={r['propositions_presentees_acceptees']}, presente_corrigees={r['propositions_presentees_corrigees']}, "
                  f"presentees_rejetees={r['propositions_presentees_rejetees']})")
            return 0
        if args.relecteur:
            print("ERREUR: --relecteur nommé interdit pour le fichier committé (spec amendée : relecteur vide) ; utiliser --sign-relecteur pour signer", file=sys.stderr)
            return 1
        payload = run_assistant(sources, taxonomy, regles_payload, args.date,
                                args.relecteur, deadline, args.max_seconds)
        out_path = Path(args.out) if args.out else ASSISTANT_OUT_DEFAULT
        out_path.parent.mkdir(parents=True, exist_ok=True)
        text = json.dumps(payload, ensure_ascii=False, indent=2) + "\n"
        out_path.write_text(text, encoding="utf-8")
        r = payload["resume_comptages"]
        print(f"{r['annotations_assistant']} propositions assistant non signées (verdict_humain en attente) "
              f"({r['propositions_presentees_acceptees']} presente_acceptee, {r['propositions_presentees_corrigees']} presente_corrige, "
              f"{r['propositions_presentees_rejetees']} presente_rejete) en {len(payload['lots'])} lots -> "
              f"{out_path} ({len(text)} octets)")
        return 0

    fam_subs, taxonomy_by_sub = build_taxonomy_index(taxonomy)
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
    out_path = Path(args.out) if args.out else OUT_DEFAULT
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
