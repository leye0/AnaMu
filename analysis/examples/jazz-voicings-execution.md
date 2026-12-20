# Voicings de jazz : exécution sur les exemples existants

Les fiches AR-201, HR-211 et HR-212 motivent la séparation de la disposition réelle, de la coquille, des extensions, des collections compatibles, de la conduite et de la répartition des couches. Le nouveau noyau réutilise les classes de hauteurs et la relation de tendance préexistantes. Aucune composition produite.

## Parcours réellement exécuté

Les cinq MIDI existants ont été récupérés via le connecteur et vérifiés avec `git hash-object`. Lecture par `read_midi(..., 'gm1')`, balayage local reproduisant les tranches demi-ouvertes de touches actives de `sonority_candidates` / `pitched_segments`, exécution de `jazz_observations` et `reallocation_observations`. Blob du noyau exécuté : `ed0bc0b4ac1c064c9dfcbd3182fd5c606fdb08b4`. Aucun avertissement d'appariement sur ces fichiers. Pas d'exécution du moteur MIDI intégral, ni de compilation globale du registre, ni de suite de tests.

| Source (sous docs/courses/berklee/) | Blob Git | Attaques | Géométries | Transitions | Réallocations |
|---|---|---:|---:|---:|---:|
| AR-201/exemple.mid | 59582fba52f85aefc0cf88e44edb6681bac83cba | 20 | 4 | 3 | 0 |
| AR-201/grille-voicing-jazz.mid | 5a549ee5fd57178a96ec76b8b88ae3b376b0535b | 136 | 112 | 0 | 1 |
| HR-211/exemple.mid | e8e4e0d4770fa688fb1288e4f3f38e146e1ddd65 | 40 | 8 | 2 | 0 |
| HR-211/substitution-deux-notes-guides.mid | 3f6bb3b1a5d7cc87f23f6c59ad34814762ce376e | 64 | 16 | 4 | 0 |
| HR-212/exemple.mid | 2643d211fa70f5d649f84a720feb0a6ae348d5fc | 56 | 40 | 0 | 0 |

## Résultats et contre-exemples

- AR-201/exemple : les quatre blocs ont cinq hauteurs distinctes et quatre quartes parfaites adjacentes. Les déplacements enregistrés valent +2, +2, −4 demi-tons. Une lecture mineure septième avec quinte absente reste mathématiquement possible sans annuler la disposition quartale.
- AR-201/grille : aux ticks 1920 et 9600, les clés actives [43, 53, 59, 64] soutiennent G7 avec treizième, quinte omise. Les collections mixolydienne, lydienne dominante et octatonique demi-ton/ton contiennent ces classes. Cela ne choisit pas une gamme de jeu. Les blocs [0,7680) et [7680,15360) conservent exactement 68 événements chacun, dont 36 groupes changent d'affectation piste/canal. La basse et les hauteurs de la grille ne suffisent pas à expliquer cette différence d'arrangement.
- HR-211/exemple : deux arrivées candidates G7 vers C et Db7 vers C, aux plages [1920,5760] et [9600,13440]. 
- HR-211/substitution-deux-notes-guides : les arrivées [11520,15360] et [28800,32640] conservent les classes-guides 5 et 11 dans les deux lectures de départ et attestent les mouvements ascendant de la sensible (piste 3, canal 2), descendant de la septième de la dominante ordinaire (piste 4, canal 3). Les deux autres arrivées candidates ont ces classes mais pas ces mouvements observés : ne pas les confondre.
- HR-212 : 40 tranches de géométrie, aucune arrivée répondant au contrat restrictif de ce nouveau mécanisme. Cela ne réfute pas la pédale, le mouvement déceptif ou la fonction analysés par d'autres mécanismes.

Les hypothèses harmoniques sont finies, non exhaustives. Une gamme compatible n'est pas une recommandation de tensions, une coquille n'est pas un symbole définitif; ni triade supérieure autonome, ni réduction contextuelle des notes de passage, ni réalisation instrumentale réelle ne sont inférées. Les fonctions existantes restent indépendantes.
