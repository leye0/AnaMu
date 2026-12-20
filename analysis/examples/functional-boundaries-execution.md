# H32 — Confrontation des frontières candidates des unités adjacentes et chevauchantes

## Matière et contrat

Le noyau historique `analysis/anamu_analysis/functional_units.py` émet, pour un même balayage, des unités candidates
`functional_unit_candidate` et `plagal_unit_candidate` portant chacune des frontières candidates
(`expanded_start_index`, `minimal_dominant_start_index`, `observed_terminal_index`) et, pour les unités fonctionnelles,
une liste `nested_local_arrivals`. Aucune relation ne confrontait deux unités entre elles : sur HR-112, l’arrivée en do
que l’unité candidate trop large en ré (commençant à l’ancre 0) conservait dans `nested_local_arrivals` restait sans
confrontation ; sur CM-211, les unités adjacentes partageant une ancre-frontière n’étaient reliées par aucune relation.

`boundary_relations(relations, unlinked_edges=())` confronte deux unités candidates du même balayage par pure géométrie
d’indices d’ancres : `same_span_concurrent_readings`, `nested`, `shared_anchor_adjacent`, `overlapping`,
`adjacent_disjoint`, `disjoint`. Chaque ligne porte les deux lectures inchangées (`first`/`second`), les indices
partagés, l’écart éventuel entre spans, le passage hors horizon de recherche (`outside_search_horizon`, fondé sur les
arêtes non liées du balayage), le désaccord explicite entre `expanded_start_index` / `minimal_dominant_start_index` des
deux côtés, et les confrontations d’arrivée imbriquée : une arrivée locale d’une unité est appariée à l’arrivée terminale
de l’unité englobée/sœur (`arrival_matches_inner_terminal`, `arrival_strictly_interior`). Les lectures concurrentes sont
toutes conservées (`readings_preserved: true`) ; aucune fusion, aucune sélection. Budget borné explicite (512 unités,
4096 lignes) avec statut `truncated_pair_budget` jamais présenté comme absence.

Le détecteur `jazz_voicing_context` expose ces relations en findings `candidate_boundary_confrontation` assortis d’un
scope `candidate_boundary_scope`, avec les limites du noyau fonctionnel. `phrase_boundary` et `global_segmentation`
restent `not_established` dans chaque unité fonctionnelle et chaque ligne de frontière (les candidates plagales ne portent
pas de champ de segmentation globale). La liste `relations` du noyau est inchangée : les comptes d’unités historiques sont
préservés.

## Exécution (lecture seule)

Script `analysis/validation/h32_boundaries_execution.py`, workflow `.github/workflows/h32-boundaries-execution.yml`
(permissions lecture seule, checkout sans credentials persistés, timeout borné, artefact JSON). Exécution locale sur les
MIDI pédagogiques existants, blobs Git revérifiés avant chaque lecture :

| Fichier | Blob Git | Attaques | Unités | Relations de frontière |
|---|---|---:|---:|---:|
| `docs/courses/berklee/HR-112/exemple.mid` | `d4f4ce1055ef66ef67c9257e08d7284de273464b` | 35 | 3 | 3 |
| `docs/courses/berklee/CM-211/six-quartes-trois-fonctions.mid` | `903eba91fc5867c8d6389a128cdbb040e8fef521` | 108 | 7 | 21 |

### HR-112

L’unité candidate en ré mineur [ancres 0..4] (expanded_start 0, minimal_dominant_start 3) englobe strictement l’unité
candidate en do majeur [0..2]. La relation `nested` signale la confrontation : l’arrivée locale en do (source 1 →
arrivée 2) portée par `nested_local_arrivals` de l’unité large correspond exactement à l’arrivée terminale de l’unité en
do (`arrival_matches_inner_terminal: true`), strictement intérieure à l’unité large (`arrival_strictly_interior: true`).
Le désaccord de frontière est explicite : même `expanded_start_index` (0), `minimal_dominant_start_index` 1 contre 3.
L’unité large n’est ni corrigée ni remplacée ; les deux lectures persistent. La troisième relation confronte de même
l’arrivée en ré imbriquée dans l’unité en do [2..6].

### CM-211

Quatre ancres-frontières partagées relient explicitement des unités adjacentes sans fusion des lectures :
ancre 4 (unité fonctionnelle 0 → unité fonctionnelle 1), ancre 13 (unité fonctionnelle 2 → unité plagale 3),
ancre 22 (unité fonctionnelle 4 → unité plagale 5), ancre 24 (unité plagale 5 → unité plagale 6). Les sept unités
restent émises séparément ; chaque relation `shared_anchor_adjacent` porte les deux côtés inchangés.

### Reproduction des comptes historiques (pont cadentiel)

Le script rejoue la machinerie des cas du pont cadentiel de `h29_convergence_execution.py` sur les ancres ordinaires de
même noyau : 24 unités avant → 33 après, 45 formules avant → 63 après, 10 promotions, aucune défaillance. Le parcours h29
complet a en outre été rejoué tel quel (code de sortie 0, `status: complete`, mêmes totaux). L’ajout de la couche de
confrontation ne modifie pas les comptes d’unités.

## Limites consignées

- Les relations de frontière sont une géométrie d’indices d’ancres entre lectures candidates du même balayage ; elles ne
  départagent aucune lecture et n’établissent ni frontière de phrase, ni segmentation globale, ni centre tonal, ni cadence.
- Une arrivée imbriquée appariée à l’arrivée terminale de l’unité sœur est une confrontation, pas une résolution : le
  départ trop large de l’unité candidate en ré sur HR-112 reste une lecture candidate concurrente.
- Une ancre partagée entre unités adjacentes n’est pas établie comme frontière de phrase ; la contiguïté d’indices n’est
  pas une contiguïté acoustique ni formelle.
- `outside_search_horizon` signale uniquement qu’une arête non liée du balayage sépare les deux spans ; l’absence de
  relation dans ces cas n’est pas une absence de structure musicale.
- Aucune suite de tests unitaires ; la preuve est l’exécution musicale relue ci-dessus (JSON du script, rejouage h29),
  dans le périmètre des deux MIDI pédagogiques et des dix témoins du pont cadentiel déjà versés au dépôt.
