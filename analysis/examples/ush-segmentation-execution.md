# H32 — Partitions U.S.H. candidates à partir des unités et frontières candidates

## Matière et contrat

Le chantier précédent a ajouté au noyau `functional_units.py` des relations de frontière entre unités candidates
(`boundary_relations`, exposées par `jazz_voicing_context` en `candidate_boundary_confrontation`) : ancre partagée,
chevauchement, écart hors horizon, arrivée locale imbriquée appariée à l’arrivée terminale de l’unité sœur, désaccord
`expanded_start/minimal_dominant_start`. Il manquait l’assemblage : aucune partition candidate ne reliait ces unités.

Le nouveau module `analysis/anamu_analysis/ush_segmentation.py` consomme la sortie de `functional_units` (unités
candidates, relations de frontière, nombre d’ancres) sans la modifier et énumère des **partitions candidates
bornées** : chaînes maximales d’unités compatibles sur les indices d’ancres. Deux unités sont compatibles dans une
même partition si leurs spans sont disjoints ou ne partagent qu’une seule ancre-frontière (fin de la précédente =
début de la suivante). Chevauchement intérieur, emboîtement et même span sont des conflits : ils produisent des
partitions concurrentes distinctes et des zones non résolues, jamais une consolidation silencieuse. L’énumération est
bornée (32 partitions et 200 000 nœuds de recherche par défaut dans le module, 512 unités ; 8 partitions dans le
détecteur) avec statut de troncature explicite, jamais présenté comme une absence. Aucune règle complète de Beaudet
n’est reproduite et aucune segmentation unique n’est choisie.

Chaque partition sérialise : ses segments (une vue condensée par unité, référençant son indice source), les ancres
couvertes, les zones non couvertes (avant la première unité, entre unités, après la dernière), les ancres-frontières
partagées entre segments consécutifs, les transitions entre segments avec leurs arêtes d’horizon et ruptures
temporelles au-delà de l’horizon, les unités exclues pour conflit (avec leurs géométries), les unités concurrentes
emboîtées dans un segment choisi (enregistrées, non absorbées), et les zones de chevauchement non résolues touchant
la partition. Le statut reste `candidate` partout ; `phrase_boundary`, `global_segmentation`, `modulation` et
`closure` restent `not_established` au niveau du rapport, de chaque partition et de chaque segment. Les degrés
observés (`observed_degree_options_per_anchor`), les slots de substitution
(`substitution_slot_options_per_anchor`, avec `interpolation_candidate` séparé) et les arrivées locales
(`nested_local_arrivals`, `terminal_arrival_evidence`) restent trois vues distinctes par segment ; pour les unités
plagales, seuls les degrés de préparation du noyau sont exposés (les autres ancres portent une liste vide sourcée,
aucun degré n’est inventé).

Le détecteur `jazz_voicing_context` expose le rapport en un finding `ush_candidate_partition_scope` et un finding
`ush_candidate_partition` par partition, avec les ancres du pont cadentiel et le PPQ du fichier (horizon de quatre
noires, le même que le noyau fonctionnel). Les comptes d’unités historiques sont inchangés.

## Exécution (lecture seule)

Script `analysis/validation/h32_segmentation_execution.py`, workflow
`.github/workflows/h32-segmentation-execution.yml` (permissions lecture seule, checkout sans credentials persistés,
timeout borné, artefact JSON). Exécution locale sur les MIDI pédagogiques existants, blobs Git revérifiés avant
chaque lecture ; le workflow n’a pas été déclenché depuis cette tâche (aucun push autorisé), il est prêt pour le
déclenchement par l’orchestrateur.

| Fichier | Blob Git | Attaques | Ancres | Unités | Partitions |
|---|---|---:|---:|---:|---:|
| `docs/courses/berklee/HR-112/exemple.mid` | `d4f4ce1055ef66ef67c9257e08d7284de273464b` | 35 | 7 | 3 | 2 |
| `docs/courses/berklee/CM-211/six-quartes-trois-fonctions.mid` | `903eba91fc5867c8d6389a128cdbb040e8fef521` | 108 | 27 | 7 | 1 |

### HR-112 : deux partitions concurrentes, aucune consolidation

Les trois unités se chevauchent ou s’emboîtent : unité 0 en do majeur [0..2], unité 1 trop large en ré mineur
[0..4] (l’arrivée en do 1→2 y est imbriquée), unité 2 en do majeur [2..6]. L’énumération produit exactement deux
chaînes maximales compatibles :

- partition 0, unités [0, 2] : couvre toutes les ancres 0..6, ancre-frontière partagée 2, unité 1 exclue pour
  conflit (`nested` avec l’unité 0, `overlapping` avec l’unité 2) ;
- partition 1, unité [1] : couvre les ancres 0..4, laisse les ancres 5–6 non couvertes après la dernière unité
  (ticks 9600–11520, dans l’horizon), unités 0 et 2 exclues pour conflit, unité 0 enregistrée comme concurrente
  strictement emboîtée dans le segment en ré — pas absorbée.

Les zones non résolues globales sont explicites : (0, 1) `nested` sur [0..2] et (1, 2) `overlapping` sur [2..4],
chacune présente dans les deux partitions. La distinction des vues est vérifiée dans la sortie sérialisée : dans la
partition 0, le segment de l’unité 2 porte à l’ancre 3 un degré observé vide et un slot de substitution [6] ;
dans la partition 1, le segment de l’unité 1 porte à l’ancre 2 un degré observé vide alors que son arrivée locale
imbriquée en do (source 1 → arrivée 2) subsiste dans `nested_local_arrivals`, distincte du degré de son centre en
ré. Sans ticks d’ancres ni PPQ, le statut au-delà de l’horizon de la zone non couverte reste inconnu (`null`),
jamais inventé.

### CM-211 : une partition, zones non couvertes et ruptures au-delà de l’horizon

Les sept unités sont disjointes ou partagent une seule ancre-frontière (4, 13, 22, 24) : une seule chaîne maximale
les assemble toutes. Elle couvre les ancres 0..15 et 18..26 ; les ancres 16–17 sont non couvertes entre les unités
3 et 4 (ticks 29760–30720). Avec un PPQ de 480, l’horizon du noyau est de quatre noires (1920 ticks) : l’arête
17→18 (3840 ticks) est au-delà de l’horizon, et la transition entre les unités 1 et 2 franchit aussi une rupture
au-delà de l’horizon (arête 8→9, 3840 ticks) alors même qu’aucune ancre n’est non couverte entre elles — la rupture
temporelle est signalée dans la transition, pas seulement par les zones non couvertes. Les vues restent distinctes :
le segment de l’unité 0 porte à l’ancre 2 un degré observé [4] et un slot de substitution [2] ; les segments
plagals exposent leurs degrés de préparation du noyau (unité 3, ancre 14 : [2] ; unité 5, ancre 23 : [2] ; unité 6,
ancre 25 : [4]) avec des slots vides explicites.

### Contre-cas sur ancres réelles extraites (pas un nouveau MIDI)

Les ancres réelles 0..8 et 18..22 de CM-211, réinjectées comme sous-ensemble dans le noyau natif, donnent trois
unités et une partition couvrant toutes les ancres du sous-ensemble ; la transition entre les unités 1 et 2 franchit
un saut de 21120 ticks (arête 8, au-delà de l’horizon) signalé comme rupture temporelle. Ce contre-cas démontre le
signalement d’un écart au-delà de l’horizon sans ancre non couverte ; il ne prétend pas être une pièce nouvelle.

### Non-régression

Le script rejoue le parcours `h32_boundaries_execution.py` tel quel après le branchement du détecteur : code de
sortie 0, statut complet, confrontations de frontières et comptes historiques du pont cadentiel (24→33 unités)
reproduits. L’ajout de la couche de partitions ne modifie ni les unités ni leurs comptes (3 sur HR-112, 7 sur
CM-211, vérifiés aussi côté détecteur).

## Limites consignées

- Les partitions sont des chaînes maximales compatibles sur les indices d’ancres ; cette définition bornée ne
  reproduit pas les règles complètes de découpage U.S.H. de Beaudet et ne choisit aucune segmentation.
- Une ancre partagée entre segments consécutifs est une jonction d’indices, pas une frontière de phrase ; la
  distinction U.S.H./phrase est maintenue, aucune phrase, modulation ou clôture perceptive n’est affirmée.
- Une zone non couverte signale l’absence d’unité candidate dans cette partition sur ces ancres, pas une absence de
  structure musicale ; une arête au-delà de l’horizon signale seulement que l’écart de ticks dépasse les quatre
  noires du noyau fonctionnel.
- Une unité concurrente emboîtée dans un segment choisi est enregistrée comme telle et reste disponible dans sa
  propre partition ; elle n’est ni fusionnée ni corrigée.
- Les budgets d’énumération (partitions, nœuds, unités) sont explicites ; un statut tronqué n’est jamais une absence.
- Aucune suite de tests unitaires ; la preuve est l’exécution musicale relue ci-dessus (JSON du script, rejouage du
  parcours des frontières), dans le périmètre des deux MIDI pédagogiques et du contre-cas d’ancres extraites déclaré.
