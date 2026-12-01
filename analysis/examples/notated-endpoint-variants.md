# Variantes des extrémités — BWV 848

Exécution Python du parcours `analyse_score_entries` sur le [relevé Humdrum externe](https://github.com/humdrum-tools/bach-wtc-fugues/blob/master/kern/wtc1f03.krn), blob Git recalculé `fc22a8a33080e381d1630f48778b61f9ce60df28`, SHA-256 `9105c14975cbc96ec2aad04da4fbb15271e23e10e571db9ba82052b5c755fcae`. 55 mesures, 105600 ticks, 1410 attaques isolées et huit notes d'accords (1418 notes attaquées). La division terminale ajoute une quatrième spine contenant cinq positions écrites; elle est conservée jusqu'à la réunion terminale. Le fichier externe n'est pas redistribué. Références explicites : 17 premières attaques du soprano et de l'alto. Les départs attendus ne sont pas fournis.

Modules exécutés : `kern_io.py` `04a4f10f681fb28388bb2fae0a66d796325a49f9`, `endpoint_relations.py` `ce7740d39f3792106fdf2154175dba4d6a26a4fe`, `grouped_entry_relations.py` `420dff78356d2af186de6f4f0fb0cd3ed07f2fee`, `score_entries.py` `465a652a9d5e6608af36dcf4761b535463692751`, `notated_entry_relations.py` `3f4a18a54f8d3421033b1a516295d3447e82c166`, `fugal_architecture.py` `f940d373f36fe17f3726758ee61777a441a7256b`. Six parcours sérialisés en JSON.

| Partition | Avant option | Avec option | Départs supplémentaires |
|---|---:|---:|---|
| BWV 846 | 22 | 22 | aucun |
| BWV 847 | 8 | 8 | aucun |
| BWV 848 | 7 | 12 | 5 |

Les cinq nouveaux départs de BWV 848 concordent avec la fiche MUTH-304 :

| Mesure, temps | Partie | Tick | Variante |
|---|---|---:|---|
| 10, 2,5 | soprano | 18000 | broderie mi♯–fa♯–mi♯ |
| 24, 4,5 | soprano | 45840 | passage do♯–ré♯–mi♯ |
| 26, 4,5 | alto | 49680 | dernière note +12 demi-tons |
| 44, 2,5 | alto | 83280 | passage do♯–ré♯–mi♯ |
| 51, 4,5 | soprano | 97680 | broderie la♯–si–la♯ |

Les deux broderies correspondent aux deux patrons. Le meilleur rapprochement conserve la différence initiale de +2 demi-tons avec le patron choisi; tous les résidus des positions 2 à 17 sont nuls. Les passages conservent toutes les notes du patron plus une attaque intercalaire. Le déplacement terminal ne modifie que la dernière hauteur, d'une octave. Toutes les positions temporelles du patron restent présentes. Les quatre attaques intercalaires sont identifiées séparément et incluses dans les intersections effectives et les vérifications d'inclusion. La couverture des portées complètes passe de 23880 à 40560 ticks; 13 intervalles sans sujet complet, aucune paire retardée de sujets complets et 11 arrivées harmoniques candidates. Le compte de 1361 fenêtres de longueur nominale ne compte pas séparément les fenêtres d'une position de plus. Les trois groupes de cas du cours sont expliqués par le mécanisme; le 12/12 mesure l'ajustement sur cette oeuvre, pas une validation hors échantillon.

Le lecteur ne traite pas les divisions non terminales indépendantes, les ornements non écrits ou les liaisons mixtes. Aucun jugement de fonction, aucune généralisation automatique à l'ensemble du répertoire. CLI intégrale et compilation globale non exécutées; aucun test, changement CI ou génération de production.
