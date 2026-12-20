# Convergence harmonique native — mémoire et pont cadentiel (H29)

Exécution locale du script dédié `analysis/validation/h29_convergence_execution.py`
sur le commit de départ `d27a21d89d39a26035f34d109fc2060e4857276b`, sans adaptateur
local : les détecteurs natifs `memory_context` et `jazz_voicing_context` du dépôt
sont exécutés directement sur les MIDI en lecture seule, après vérification de
chaque empreinte Git (blob SHA-1). Le script échoue avec un motif nommé
(`blob_mismatch:…`, `memory_…`, `bridge_…`) et aucun statut promu dès qu'une
empreinte ou un comptage historique diverge ; il n'a produit ici aucun échec.

## Mémoire harmonique — les quatre observations historiques retrouvées nativement

Périmètre historique publié (`memory-harmonic-execution.md`) : contexte de
4 groupes, scopes `recent` et `long`, racine de septième candidate commune.
Les deux études OLART-234 portent leurs empreintes vérifiées
(`exemple.mid` `b09c0a7f…`, 57 attaques, 4 observations harmoniques natives ;
`double-retour-chez-haydn.mid` `5bd0835d…`, 179 attaques, 12 observations).

| Étude | Tick | Sonorité courante | Racine → cible | Destinations historiques natives | Arrivée réelle rétrospective |
|---|---:|---|---|---|---|
| exemple | 12960 | sol7 [55, 62, 65, 71] | 7 → do (0) | recent + long : do majeur [48, 60, 64, 72] (`major`) | la mineur [45, 60, 64, 72], compatible déceptif en do majeur (`major_key_deceptive_compatible`, aucune arrivée) |
| exemple | 20640 | sol7 [55, 62, 65, 71] | 7 → do (0) | recent : la mineur ; long : la mineur + do majeur | do majeur [48, 60, 64, 72] (`major`) |
| Haydn | 24000 | si7 [47, 57, 63, 78] | 11 → mi (4) | long : [44, 59, 64, 76], collection de mi majeur sur sol♯, `arrival_modes` vide | la même collection non reconnue comme arrivée en position fondamentale |
| Haydn | 26400 | si7 [47, 57, 63, 78] | 11 → mi (4) | long : mi majeur en position fondamentale [40, 59, 68, 76] | mi majeur [40, 59, 68, 76] (`major`) |

La voix supérieure si–do est conservée dans les deux arrivées d'`exemple.mid` ;
seule la basse distingue do majeur (48) de la mineur (45). À Haydn 24000, le noyau
tonal natif n'augmente pas la collection non reconnue en arrivée : le script
l'exige vide, comme l'historique. Les destinations sont des sonorités historiques
témoins sous la même racine de septième, pas des prédictions ; les arrivées réelles
sont rétrospectives et jamais sélectionnées par la mémoire.

## Pont cadentiel racine-tierce — dix promotions, 24→33 unités, 45→63 formules

Les comptages « avant » sont recomputés dans le même run par les mêmes noyaux
natifs (`functional_units`, `harmonic_syntax`) sur les ancrages ordinaires à
trois classes, avant toute promotion. Les promotions sont les alignements natifs
`promoted_root_third_arrival` ; chaque destination promue est une dyade
racine-tierce (deux classes, racine au grave, quinte absente) atteinte depuis une
dominante en position fondamentale concordante avec les touches actives des deux
côtés, avec `no_independent_confirmation = same_encoded_events` conservé.

| Fichier | Empreinte Git vérifiée | Attaques | Promotions | Unités avant → après | Formules avant → après |
|---|---|---:|---:|---:|---:|
| berklee/CM-211/six-quartes-trois-fonctions.mid | `903eba91…` | 108 | 0 | 7 → 7 | 12 → 12 |
| mcgill/MUTH-251/exemple.mid | `eeba8bf3…` | 22 | 0 | 1 → 1 | 0 → 0 |
| berklee/HR-214/exemple.mid | `ba02e2c0…` | 64 | 0 | 0 → 0 | 0 → 0 |
| udem/MTE-1221/meme-touche-fa-diese-sol-bemol.mid | `17700a57…` | 64 | 1 (tick 26880) | 4 → 5 | 8 → 8 |
| berklee-online/OLART-234/cadencer-sans-conclure.mid | `87448c2e…` | 108 | 5 (2880, 5760, 12480, 15360, 19200) | 1 → 5 | 2 → 13 |
| berklee/CM-212/tonicisation-ou-region-en-sol.mid | `6303dfee…` | 132 | 4 (11520, 44160, 51840, 61440) | 5 → 9 | 14 → 21 |
| berklee/CM-227/exemple.mid | `bacd38e1…` | 17 | 0 | 1 → 1 | 2 → 2 |
| mcgill/MUTH-251/diminue-ornement-ou-dominante.mid | `8f41d6c7…` | 64 | 0 | 2 → 2 | 3 → 3 |
| berklee/CM-212/exemple.mid | `b2101b34…` | 15 | 0 | 2 → 2 | 3 → 3 |
| berklee/HR-213/exemple.mid | `3d8f53e6…` | 30 | 0 | 1 → 1 | 1 → 1 |
| **Total** | | 624 | **10** | **24 → 33** | **45 → 63** |

Non-promotions explicites conservées par le parcours natif :
`both_collections_already_observed` (CM-211 ×4, dont l'arrivée en fa sur basse do
rapportée comme configuration et non promue en unité en fa ; MUTH-251, CM-227,
MTE-1221 et CM-212 comparatif), et l'absence totale d'alignement pour HR-214
(passage modal) et HR-213 (septièmes de tonique jazz, voie cadentielle stricte
non applicable). Aucune inversion n'est promue : la discipline root-position est
revérifiée par le script sur chaque promotion (basse de dominante et de tonique,
concordance des collections active/coattaque, deux classes, tierce du mode déclaré,
quinte jamais inventée).

Précision de comptage : les unités après comptent les lectures
`functional_unit_candidate` **et** `plagal_unit_candidate` du détecteur natif
(CM-211 : 4 + 3 = 7, avant comme après) ; les formules comptent les seules
`harmonic_formula_candidate`, comme l'historique.

## Limites

- Les alignements partagent les mêmes événements codés que les arrivées
  cadentielles : concordance, pas confirmation indépendante. Les comptes sont des
  lectures candidates, non des vérités indépendantes.
- Aucun mécanisme musical nouveau, aucune suite de tests : le script ne fait
  qu'exécuter le moteur natif sur les témoins vérifiés et asserter les invariants.
- Le run GitHub Actions dédié (`.github/workflows/h29-convergence-execution.yml`,
  permissions lecture) rejoue exactement le même script sur le checkout de la
  branche ; son artefact JSON est la même sortie que celle relue ici.
