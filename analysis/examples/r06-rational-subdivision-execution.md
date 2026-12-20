# R06 — Subdivisions rationnelles, cellules composées et marques écrites

3 décembre 2026. Complète [subdivision-alternatives-execution.md](subdivision-alternatives-execution.md), R03 et R08. Sources : [OCMUS-105](../../docs/courses/berklee-online/OCMUS-105.md), leçons 1–2 et 8–11 (division, simple/composé, triolets, distinction syncope/triolet) ; [OPERC-160](../../docs/courses/berklee-online/OPERC-160.md), OP-3 et G6 ; [OMPRD-386](../../docs/courses/berklee-online/OMPRD-386.md), apprentissage A/PR-1 ; [MUSP-240](../../docs/courses/mcgill/MUSP-240.md), protocole AnaMu distinguant divisions mixtes, notation et hypothèses de battue.

## Intelligence opérationnelle

`subdivision_contexts` conserve les cellules explicites de noire, unité du dénominateur, battue composée conventionnelle, mesure entière /8 et groupements additifs observés. Les divisions 2,3,4,5,6,7,8,9,10,12,14,15,16,21 sont évaluées sur des fractions exactes. Pour une division, `cell_grid_evidence` distingue résidu signé, compatibilité exacte, compatibilité à un demi-tick et occupation complète. Une cellule complète requiert des affectations uniques, toutes les cases internes et aucune date empruntée à la cellule suivante. Les alternatives de factorisation et les partitions locales en enfants 2 ou 3 sont conservées ; chaque enfant doit avoir une subdivision complètement occupée parmi 2,3,4,5,7. Des enfants de divisions différentes ne se réduisent pas à une division uniforme. Une attaque sur la borne suivante est observée séparément, y compris après une barre. L'arrondi à un demi-tick n'est pas une tolérance de microtiming, et une case compatible ne prouve pas une notation.

Le détecteur existant `rhythmic_context` expose `rational_subdivision_context` en complément des profils historiques. Le concept commun `rhythm.subdivision_alternatives` est actualisé ; pas de registre parallèle. Le lecteur MusicXML conserve littéralement type, points, time-modification, marques tuplet et leur numéro ; `written_subdivision` restitue les ratios, concordance conditionnelle type/durée, groupes start/stop, inclusions strictes et marques non résolues. Cette preuve écrite est exposée dans le rapport score-notation, sans inférer des tuplets à partir de dates. La time-modification seule peut correspondre à un autre phénomène, par exemple un trémolo. Les opérations peuvent évaluer un matériau proposé sans générer de musique.

## Exécution native vérifiée

[Run 47101793931](https://github.com/leye0/AnaMu/actions/runs/47101793931), job 144237171096, commit `1909e85f6222f7b10a5e40e363051b3d1ca8368c`, succès. Installation du paquet réel, Python 3.12, `python analysis/validation/r06_native.py`. Lecteurs natifs MIDI et MusicXML et opérateurs de subdivision exécutés directement sur le checkout, sans adaptateur. Code musical `subdivision_relations.py` blob `294789d16268da7105b6a773fb344931cec7ae5c`. Journaux JSON récupérés et examinés. Le [premier run 47101441713](https://github.com/leye0/AnaMu/actions/runs/47101441713) avait déjà réussi avant l'ajout des partitions de mesure entière. Le workflow commun [47101436617](https://github.com/leye0/AnaMu/actions/runs/47101436617) a réussi ses quatre commandes score-notation mais échoué sur la CLI analyse générale avec le contrat transversal préexistant `voices.written_suspension_units: ['score_counterpoint_context']`. Aucune modification de ce contrat ; le détecteur intégral et la CLI générale ne sont pas validés par le parcours ciblé. Aucune suite de tests ni CI existante modifiée.

| Exemple | Attaques | Profils de parent |
|---|---:|---:|
| OPERC-160/swing-croches-trois-rapports.mid | 144 | 36 |
| OMPRD-386/quantization-groove-quatre-variables.mid | 192 | 48 |
| OCMUS-105/six-croches-6-8-vers-3-4.mid | 48 | 20 |
| OCMUS-105/sept-huit-trois-groupements-identiques.mid | 84 | 36 |
| OCMUS-105/neuf-huit-trois-hierarchies.mid | 108 | 44 |
| OPERC-160/douze-pulsations-12-8-vers-6-4.mid | 96 | 20 |
| OPERC-160/gmd-groove2-drummer7.mid | 254 | 15 |
| MUSP-240/accelerer-quoi.mid | 348 | 104 |
| Total | 1274 | 323 |

Les profils comptent des hypothèses de parent et couches, non des mesures ou œuvres uniques. Les 48 paires du témoin swing donnent 16 rapports 1:1, 16 rapports 2:1, 16 rapports 3:2, avec 47 bornes suivantes observées (la dernière manque). OMPRD-386 donne 48 paires 1:1 et 16 paires 11:9, 63 bornes suivantes observées. Les 254 attaques humaines (profil inconnu, pas de mapping GM supposé) ne produisent aucune occupation complète sur les grilles examinées ; la compatibilité d'une attaque isolée n'est pas un tuplet.

### Cellules composées, additives et imbriquées

- 6/8, première mesure 0–1440, GM75 : six croches à 240 ticks ; la lecture 2 enfants de 720 ticks chacun divisés en 3 et la lecture 3 enfants de 480 ticks chacun divisés en 2 sont toutes deux complètes. Quatre mesures donnent une subdivision complète à six positions ; le passage en 3/4 ne change pas leur surface, mais change la lecture conventionnelle.
- 7/8 : 12 partitions complètes de mesure en 7 (240 ticks par unité), et quatre occurrences de chacun des groupements 3+2+2, 2+3+2, 2+2+3. Exemple 0–1680 : cellules [0,720), [720,1200), [1200,1680). Sept unités ordinaires dans une mesure 7/8 **ne sont pas un septuplet**.
- 9/8 : 12 partitions complètes en 9, dont 3 enfants de 720 ticks divisés chacun en 3. Les alternatives additives 2+2+2+3 et 3+2+2+2 sont chacune observées quatre fois.
- 12/8 : quatre partitions complètes en 12 ; trois enfants de 960 ticks chacun divisés en 4 constituent une lecture géométrique concurrente à la lecture composée conventionnelle en quatre groupes de trois. Aucun changement de tactus perçu n'est inféré.

### Recherche native dans le corpus existant

679 MIDI de cours et scores d'opéra `score.mid` lus nativement, tous lisibles. Scan de cellules de noire ou composée complète, par piste/canal sans mapping GM implicite, avec 3, 5 ou 7 dates distinctes. 9762 cellules de trois dates, dont 2927 occupations ternaires exactes ; 265 cellules de cinq dates et 81 de sept dates, aucune occupation complète exacte ou à un demi-tick pour 5/7. Aucun témoin complet arrondi (3/5/7) ni témoin de compatibilité partielle à un demi-tick sur une grille de septièmes non entière trouvé dans cette recherche. Le nombre d'occupations ternaires n'est pas un nombre de triolets écrits.

La recherche complémentaire a localisé trois cas de subdivisions locales mixtes (dont deux couches du même passage) :
- `corpus/opera/items/mutopia-1035-lesFetesDeRamire-49/score.mid`, PPQ 384, pistes/canaux 1/1 et 3/3, noire [8064,8448), dates 8064,8160,8256,8320,8384. Premier demi-temps [8064,8256) divisé en 2, second [8256,8448) en 3. Il s'agit d'une géométrie 2 puis 3, non d'un quintolet uniforme. 
- `corpus/opera/items/mutopia-1363-HippolyteEtAricie-103/score.mid`, PPQ 384, piste/canal 1/1, noire [36864,37248), dates 36864,36960,37056,37104,37152,37200. Deux subdivisions dans la première moitié et quatre dans la seconde. Cette comparaison directe utilise les dates du lecteur natif (identifiants locaux de dates pour le parcours de scan) ; la notation et le statut de tuplet ne sont pas inférés.

### Notation et reste à démontrer

Les 11 MusicXML disponibles (1926 événements écrits, silences compris) sont lisibles par le lecteur natif. Aucun ne contient de time-modification ni de marque tuplet. Aucun groupe explicite, imbriqué ou non résolu n'est donc constaté. Le parcours négatif prouve l'abstention sur ces entrées, pas l'exécution d'un groupe écrit positif.

R06.a–d : clos dans le périmètre opérationnel documenté, avec grilles rationnelles, occupation, frontières réelles, parents composés/additifs et preuve de subdivisions mixtes sur le répertoire existant. R06.e : mécanisme de septièmes et arrondis rationnels implémenté ; preuve positive de division 7 à l'échelle d'une mesure, mais aucun vrai septuplet complet sur temps ni cas d'arrondi non entier positif. R06.f : lecture explicite implémentée, parcours négatif exécuté sur toutes les partitions ; manque un vrai tuplet écrit. Les deux sous-chantiers restent ouverts sans invention de musique, et les questions de battue et interprétation restent R02/R07/R27/R31. La CLI générale reste R32.
