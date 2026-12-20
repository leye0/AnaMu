# Formules : interpolation avec saut explicite borné — 20 décembre 2026

## Mécanisme

`formula_match` (`analysis/anamu_analysis/harmonic_syntax.py`) garde son ordre historique : suffixe contigu d'abord, puis un événement signalé `interpolation_candidate`. Le saut du chantier 34 n'intervient qu'après l'échec de ces deux lectures et seulement avec `allow_jump=True` (activé par `jazz_voicing_context` dans `detectors.py`) :

- au plus **une** position intérieure du gabarit est élidée (`MAX_JUMP_ELISIONS=1`), jamais la première, jamais la dominante principale, jamais la position finale (en ouvert, la dominante tronquée clôt le gabarit et reste non élidable) ;
- un saut n'existe que si **un ancrage réel** (clés présentes, ne réalisant ni en observé ni en substitution le degré élidé) sépare strictement les deux positions appariées (`MAX_JUMP_SEPARATING_ANCHORS=1`) ; sans cet ancrage, aucune lecture n'est produite ;
- la lecture expose `jumped_positions` : indice de gabarit, `expected_degree` du degré élidé, `anchor_index`/`separating_anchor_index` de l'ancrage séparant, ses degrés observés et options de substitution, sa basse relative et son ancrage ; les indices sont aussi repris dans `jumped_anchor_indices`. L'ancrage séparant ne compte jamais comme position réalisée, et degré observé / slot de substitution restent séparés par position ;
- le terminal reste aligné sur `principal_dominant_index` ; une fin ouverte reste tronquée sur V et une fin déceptive exige toujours une substitution structurelle en dernière position appariée.

Ce saut est distinct des interventions de `functional_units` (dominantes appliquées, IV pour II, paires pléonastiques) : il porte sur les positions du gabarit de formule, pas sur le cycle fonctionnel local.

## Parcours réel — lot harmonic-syntax (11 MIDI, profil gm1 déclaré)

Reconstruction native (`harmonic_paths` → passerelle cadentielle → `functional_units` → `harmonic_syntax`), mêmes fichiers que le bilan harmonic-syntax. Base pré-changement capturée avant modification : 71 lectures de formules.

| Fichier | Sans saut | Avec saut | Dont lectures de saut |
|---|---:|---:|---:|
| HR-114 | 5 | 7 | 2 |
| MTE-12042 | 7 | 8 | 1 |
| CM-212 | 3 | 4 | 1 |
| MUTH-151 | 4 | 6 | 2 |
| MTE-12041 | 6 | 7 | 1 (ouvert) |
| HR-112 | 4 | 7 | 3 |
| MTE-1220 | 4 | 4 | 0 |
| MUTH-150 | 4 | 4 | 0 |
| HR-212 | 16 | 18 | 2 (dont 1 déceptive) |
| OLART-234 | 13 | 13 | 0 |
| HR-216 | 5 | 6 | 1 |

- Sans saut activé (`allow_jump=False`), les 71 lectures sont **identiques** à la base pré-changement (comparaison exhaustive des objets sérialisés, fichier par fichier).
- Avec saut, aucune lecture historique ne disparaît ni ne change ; les 13 lectures ajoutées portent toutes `jumped_positions`. Exemples réels : HR-212, gabarit I–IV–V–I en déceptive, degré IV élidé, ancrage séparant n° 11 à 24960 (degré II observé) ; MTE-12041, gabarit I–IV–II–V–I en ouvert, IV élidé, séparant n° 5 à 9600 (degré VI) ; HR-112, II élidé entre IV et V, séparant n° 2 à 3840 sans degré observé.
- Chaque lecture de saut vérifie : degré attendu égal au degré du gabarit à l'indice élidé, ancrage séparant réel strictement entre les dates des positions appariées voisines, dominante = degré 5 à la position pré-terminale (ou finale en ouvert). Aucun problème relevé.
- Le parcours d'intentions h33 existant reste à 19/19 contrôles.

## Contre-cas (unités déclarées construites)

- Suffixe I–IV–V–I sans ancrage entre IV et V, gabarit I–IV–II–V–I : aucune lecture de saut.
- Ancrage séparant à clés vides : aucune lecture.
- Élision de la dominante (gabarit I–II–V–I, suffixe I–II–X–I) : aucune lecture.
- Déceptive avec saut : admise seulement si la dernière position appariée est une substitution structurelle ; rejetée si elle est observée.
- Ouvert avec saut : degrés réalisés tronqués sur V, aucune tonique inventée.

## Limites

Une seule élision et un seul ancrage séparant par lecture ; gabarits de trois positions exclus du saut. Une lecture de saut est un candidat concurrent des lectures contiguës et interpolées sur d'autres gabarits, pas une preuve d'identité de catalogue (`catalogue_identity: not_established`), ni une segmentation ou une fonction établie. Aucune suite de tests unitaires ; validation par parcours musical réel et contre-cas déclarés uniquement.
