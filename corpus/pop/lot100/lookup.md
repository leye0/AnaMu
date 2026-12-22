# Lot 100 pop Billboard — lookup bidirectionnel déterministe (chantier 54)

Lookup genre/année de classement/artiste ↔ traits sur les projections committées de 54.5, par-dessus `analysis/anamu/trait_index.py` (schéma `anamu.trait-index/1` inchangé) via le module mince `analysis/anamu/pop_lookup.py`. Aucun score LLM, aucun classement non reproductible, aucune ré-analyse : les rapports complets de 54.5 sont purgés, l'index du lot se construit uniquement depuis `corpus/pop/lot100/projections.json` (99 projections + 1 refus nommé `timeout_enveloppe_60s`, conservé dans `build_errors` de l'index).

## Contribution à l'usage idéal

La mémoire empirique du lot devient interrogeable dans les deux sens — « quels traits mesurés caractérisent telle année de classement, tel artiste ou tel genre source dans ce lot, avec quel effectif et quel écart au reste ? » et « quelles chansons/artistes/genres partagent tel faisceau de traits ? » — par des réponses reproductibles et citées (titre, artiste, sha256 du MIDI, preuve Billboard datée), avec dénominateurs, médianes, lift vs reste du lot et échecs nommés, sans jamais recevoir de passage copié d'une œuvre source. C'est l'usage « interroger la mémoire empirique » du produit, borné au lot committé tant qu'aucune extension au-delà de 100 n'est décidée sur les mesures publiées de 54.5.

## Index construit depuis les projections

`build_pop_index()` lit les projections et produit un `TraitIndex` v1 : une pièce par projection (99), facettes agrégées kind/détecteur portées comme traits représentatifs (`count` = nombre de traits de la facette dans la projection). Les métadonnées pop — genre source, **année de classement**, artiste normalisé, preuve Billboard, sha256 MIDI — transitent par un bloc additif `pop` de chaque pièce, attaché via `trait_index.attach_extra_block` (extension additive générique, clés cœur protégées, aucun écrasement). Le schéma `anamu.trait-index/1`, `save`/`load` et le consommateur existant `search` restent compatibles : la clé `pop` est ignorée par `search` et préservée telle quelle au round-trip.

Constantes et seuils publiés (dans chaque réponse) : groupe minimum `MIN_GROUP_SONGS = 5` chansons ; reste du lot minimum pour un lift `MIN_REST_SONGS_FOR_LIFT = 5`.

## Sens (a) — groupe → traits surreprésentés

Pour un genre source, une année ou plage d'années de classement, ou un artiste présent dans le lot :

- chaque ligne porte `n_chansons_groupe_avec_trait`, `n_chansons_groupe`, la fraction `k/N` du groupe, les mêmes effectifs pour le reste du lot, le `lift` = proportion du groupe portant la facette / proportion du reste la portant, et les médianes (compte par chanson portant la facette dans le groupe et dans le reste, médianes span/start/durée des facettes) ;
- **aucun pourcentage sans dénominateur** : les réponses JSON ne contiennent aucun symbole pour-cent ; toute proportion est accompagnée de ses deux effectifs et de sa fraction `k/N` ;
- groupe sous le seuil → refus nommé `effectif_faible` (ou `genre_source_absent_du_lot`, `artiste_absent_du_lot`, `annee_de_classement_absente_du_lot`, `index_vide`, `requete_vide`, `requete_invalide`) **sans aucun lift** ; reste du lot insuffisant ou vide → lignes rendues avec `lift: null` et `lift_refusal: reste_du_lot_insuffisant_ou_vide` (statut `ok_sans_lift`), jamais de division par zéro ;
- tri stable publié : lift décroissant (lift nul en dernier), proportion du groupe décroissante, effectif décroissant, puis kind/detector/concepts lexicographiques. Une facette portée par une seule chanson du groupe est marquée `fiabilite_facet_groupe: effectif_unitaire_dans_le_groupe` — descriptive, elle ne caractérise pas le groupe ;
- l'année est toujours libellée « année de classement » (première observation Hot 100), jamais année de sortie ;
- artiste : correspondance sur l'artiste normalisé complet, sur l'artiste principal (avant « Featuring ») ou sur préfixe normalisé suivi d'un jeton (ex. « Bruno Mars » atteint les crédits « Bruno Mars Featuring … ») ;
- sous-genre inféré : servi seulement s'il est présent comme inféré dans les projections (méthode et incertitude publiées dans la pièce) ; a défaut, refus `sous_genre_infere_non_disponible` — les projections 54.5 du lot ne portent aucun sous-genre inféré, donc aucune inférence n'est fabriquée ici.

Exemple réel (année de classement 2011, 16 chansons du groupe, 83 du reste) : la facette `rhythmic_grid_profile`/`rhythmic_context` est portée par 14/16 chansons du groupe contre 53/83 du reste (lift 1.370283, médiane de compte 144.5 par chanson la portant) ; `source_partition_recurrence` (répétitions mesurées, jamais nommées couplet/refrain) par 8/16 contre 50/83 (lift 0.83).

## Sens (b) — faisceau de traits → chansons, artistes, genres proches

- distance déterministe par chanson : `1 - matched_count / requested_count_effectif` (0 = faisceau entièrement porté) ; concordance par le même score de jetons que `trait_index.search` (`_trait_match_score`, égalité de jeton entier et synonymes FR→EN existants, jamais de sous-chaîne) ;
- tri stable publié : distance croissante, traits concordants décroissant, `catalogue_id`, sha256 MIDI ;
- agrégats artistes (par artiste normalisé) et genres sources : distance moyenne sur toutes les chansons du groupe dans le lot, distance minimale/maximale, effectif `n_chansons`, citations des 5 premières chansons du groupe (effectif total publié à côté) ;
- faisceau vide → refus `faisceau_vide` ; aucune concordance → refus `aucune_concordance` ; réponse toujours avec effectifs et limites.

Exemple réel : le faisceau `declared_timing source_partition_recurrence` rend en tête (distance 0) « 24K Magic » — Bruno Mars, sha256 MIDI `57f5f36b…`, preuve Billboard 2016-12-10 / rang 4 — puis « 7 Years » (Lukas Graham, 2016-04-09 / rang 2) et « All About That Bass » (Meghan Trainor, 2014-09-20 / rang 1), triés par `catalogue_id` à distance égale.

## Citations et limites (chaque réponse concernée)

Chaque chanson citée porte : titre, artiste affiché et artiste normalisé, `catalogue_id`, sha256 du MIDI, preuve Billboard (`date`, `rank`, artiste, titre), année de classement et sa date de première observation Hot 100, étiquettes de genre source. Les réponses (a) citent toutes les chansons du groupe ; chaque ligne de trait cite les 3 premières chansons du groupe portant la facette (par rang de lot).

Limites répétées dans les réponses : genre source non vérifié indépendamment (étiquettes publiées telles quelles) ; traits `vocal_dependent` exclus du lookup principal par défaut — identification vocale non validée sur MIDI seul, inclusion seulement par `--include-vocal` explicite avec la limite répétée (dans les projections 54.5 du lot, aucun trait n'est marqué `vocal_dependent`, le mécanisme est vérifié par cas synthétiques dans la garde) ; biais du lot (tranche la plus chartée `song_top5`, la mieux étiquetée `pop`, la mieux transcrite du corpus committé — ni représentative du corpus, ni du Hot 100, ni de la pop) ; répétitions mesurées jamais nommées couplet/refrain ; index construit depuis les projections purgées (facettes agrégées, pas de charges `observed`).

Cas réels bornés du lot : genre `pop` = 99/99 chansons (reste vide → `ok_sans_lift`, aucun lift inventé) ; genre `rock` = 1 chanson → refus `effectif_faible` ; année de classement 2018 = 4 chansons → refus `effectif_faible` (plage 2018–2019 : 11 chansons, réponse) ; artiste « Bruno Mars » = 4 chansons → refus `effectif_faible`.

## CLI bornée

Depuis la racine du dépôt (sorties JSON sur stdout, code retour 0 = réponse, 2 = refus nommé toujours en JSON) :

```bash
python3 analysis/anamu/pop_lookup.py genre pop --limit 20
python3 analysis/anamu/pop_lookup.py artiste "Taylor Swift" --limit 20
python3 analysis/anamu/pop_lookup.py annee-de-classement 2011 --limit 20
python3 analysis/anamu/pop_lookup.py annee-de-classement --min 2018 --max 2019
python3 analysis/anamu/pop_lookup.py traits declared_timing source_partition_recurrence --limit 10
python3 analysis/anamu/pop_lookup.py sous-genre-infere <valeur>   # refus nommé sur ce lot
python3 analysis/anamu/pop_lookup.py --projections corpus/pop/lot100/projections.json build-index --out $TMPDIR/pop_index.json
```

Options : `--include-vocal` (facettes `vocal_dependent`, limite publiée), `--limit` (borné : 1..500 en sens (a), 1..100 en sens (b)), `--strict` (lève une erreur nommée au lieu du dict de refus), `--projections <chemin>` (défaut : projections committées du lot).

## Fonctions pures

```python
import sys; sys.path.insert(0, "analysis")
from anamu.pop_lookup import (
    build_pop_index, lookup_by_genre, lookup_by_chart_year,
    lookup_by_artist, lookup_by_trait_bundle, lookup_group,
)
index = build_pop_index()                                  # TraitIndex v1 + bloc pop
lookup_by_genre(index, "pop")                              # ok_sans_lift sur ce lot
lookup_by_chart_year(index, 2011)                          # année de classement 2011
lookup_by_chart_year(index, chart_year_min=2018, chart_year_max=2019)
lookup_by_artist(index, "Taylor Swift")
lookup_by_trait_bundle(index, ["declared_timing", "source_partition_recurrence"])
lookup_group(index, genre="pop", chart_year_min=2011, chart_year_max=2013)
```

Chaque fonction accepte un `TraitIndex`, un dict de projections 54.5 ou un chemin JSON ; les refus sont des dicts `{"status": "refus", "refusal_code": …, "effectifs": …}` sauf avec `strict=True` (`PopLookupRefused`). Validation : `timeout 300 python3 analysis/validation/r54_pop_lookup_guard.py`.
