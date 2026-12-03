# M02 — Clôture des transpositions directes chromatiques et diatoniques

## Périmètre opérationnel

M02 couvre les translations directes d'une suite contiguë de notes dans des lignes monophoniques explicitement encodées, intra- et inter-lignes. Deux axes indépendants : demi-tons enregistrés et degrés écrits (graphie disponible uniquement). Deux bases de rapprochement indépendantes : intervalles signés exacts seuls et intervalles signés exacts avec proportions d'attaque positives constantes. Les silences internes sont conservés. Une translation chromatique seule peut ne pas préserver la graphie ; une translation générique seule peut modifier certains demi-tons. Les durées de touche sont comparées séparément quand l'échelle temporelle existe. Les motifs de hauteur constante, décalages nuls, événements partagés et coordonnées non disponibles sont signalés, sans faire d'une relation exacte une preuve de perception ou de fonction.

Le noyau `motif_direct_transpositions.direct_transpositions` calcule par suffixes dynamiques le nombre d'intervalles signés égaux, et séparément le nombre d'intervalles égaux dont les rapports consécutifs de gaps coïncident par produits croisés entiers. Une égalité contiguë des intervalles équivaut à une translation constante des hauteurs ; une égalité de tous les rapports des gaps équivaut à une seule échelle temporelle positive. Chaque sous-fenêtre éligible peut être étendue à gauche puis à droite dans sa base, et est donc une restriction d'une paire maximale émise. La recherche n'impose aucune longueur maximale : minimum trois attaques par défaut, borne supérieure de deux millions de paires de départs, vingt mille paires maximales et deux millions d'attaques de preuve par axe. Un dépassement bloque explicitement l'axe sans préfixe tronqué. Les identifiants des runs, positions et longueurs permettent de retrouver exactement les événements et les résidus.

L'absence de rythme proportionnel ne supprime pas un rapprochement de hauteur, et la conservation des attaques ne garantit pas celle des durées. Les familles affines existantes, qui peuvent inclure l'inversion et ont leur propre borne de longueur, sont inchangées. La relation ne prouve ni une tonalité, ni une modulation, ni une fonction, ni une identité thématique. Les déformations internes, inversions, contours approximatifs et contexte tonal relèvent des autres sujets D03 ; les accords ne sont pas séparés en voix et les polyphonies non résolues restent hors périmètre monophoniques (M01 couvre déjà la récurrence exacte de groupes simultanés).

## Sources musicales directement accessibles

Cinq partitions complètes, récupérées individuellement, sans archive :

| Fichier | Source | Blob Git vérifié |
|---|---|---|
| usa01.krn | [Essen, ballade de Nouvelle-Angleterre](https://github.com/ccarh/essen-folksong-collection/blob/2d0ca75e87dc7a725556c8090e3681c1fa3a0452/america/usa/usa01.krn) | 8973f6595056ceb7c52e60710df10d1547a0798f |
| danmark2.krn | [Essen, ballade danoise](https://github.com/ccarh/essen-folksong-collection/blob/2d0ca75e87dc7a725556c8090e3681c1fa3a0452/europa/danmark/danmark2.krn) | fbe23b5c791e4f74f726249f9dc047fbea05f0f7 |
| arabic01.krn | [Essen, Muwaschah Lamma Bada](https://github.com/ccarh/essen-folksong-collection/blob/2d0ca75e87dc7a725556c8090e3681c1fa3a0452/africa/arabic01.krn) | 84a395ca94abcf67b9d29e929c9f349bbf37a0d6 |
| china08.krn | [Essen, chant de travail du Sichuan, métadonnées du corpus](https://github.com/ccarh/essen-folksong-collection/blob/2d0ca75e87dc7a725556c8090e3681c1fa3a0452/asia/china/xinhua/china08.krn) | 687d1176e0a9abc5c6812b5cc709c923cb0eb2d6 |
| chor006.krn | [Bach, Christus, der ist mein Leben, BWV 281](https://github.com/craigsapp/bach-370-chorales/blob/5010adee06e7ca977f25d1ab48d61e76e5065d29/kern/chor006.krn) | a4dcb838e00be0119221407d7a0d8552d3fdd873 |

Le corpus Essen attribue les transcriptions à Helmut Schaffrath ; ces fichiers représentent les hauteurs et rythmes écrits, non les pratiques acoustiques ou les systèmes d'intonation des traditions. Dans les quatre fichiers Essen, le seul adaptateur supprime les marques optionnelles de phrase `{` et `}` des lignes de données avant le lecteur natif ; aucune note, durée, ligne source ou graphie n'est changée. Le choral est lu sans changement. Empreintes du lecteur natif `kern_io.py` 37fbe536d969930ddc441c0cbe50a11df5195d29 et `kern_rhythm.py` 9bac3b5fecae28cd817a266a403b993e6c930a48. Nouveau noyau et wrapper de partition exécutés : `motif_direct_transpositions.py` 919cb3e59503d9b2544b0b02a806e6e3703baaa1. Les sources tierces ne sont pas republiées.

## Exécutions

| Partition | Attaques | Chromatique, hauteur seule | Chromatique, hauteur + dates | Diatonique, hauteur seule | Diatonique, hauteur + dates |
|---|---:|---:|---:|---:|---:|
| Ballade USA | 49 | 19 | 13 | 27 | 21 |
| Ballade danoise | 46 | 31 | 14 | 40 | 17 |
| Lamma Bada | 136 | 224 | 104 | 501 | 202 |
| Chant du Sichuan | 27 | 8 | 4 | 8 | 4 |
| Choral BWV 281 | 120 | 97 | 63 | 257 | 156 |
| Total | 378 | 379 | 198 | 833 | 400 |

**1 810 paires maximales, zéro manquante et zéro supplémentaire** dans une énumération indépendante : pour chaque départ admissible, fixer le décalage absolu de hauteur et, si applicable, l'échelle rationnelle des deux premières dates, prolonger par comparaison directe jusqu'à la première discordance, refuser une extension gauche possible. La borne supérieure de paires de départs sur les cinq œuvres et deux axes est 37 764 ; les départs trop courts ne sont pas examinés par les boucles. Un second contrôle reconstitue indépendamment les événements des 1 810 paires, compare leurs deux décalages de hauteur, distributions de résidus, rapports temporels, nombres de durées concordantes et disjonction d'identifiants : aucun écart. Les dix rapports du wrapper de partition sont sérialisés en JSON strict. Les trois budgets ont été forcés sur le choral : blocages explicites attendus.

### Témoins musicaux (PPQ 480, positions indexées depuis zéro)

- **Lamma Bada**, ligne 1, départs 7 et 119, 17 attaques : transposition à l'octave descendante, −12 demi-tons et −7 degrés écrits, dates et 17 durées exactement conservées (1320–4800 et 25440–28920 ticks). Les étendues de 18 attaques partant une note plus tôt gardent le même déplacement de hauteur mais plus de rapport temporel unique. Sur neuf autres attaques (départs 4 et 71), même déplacement générique nul et mêmes dates, huit déplacements chromatiques nuls et un résidu −1 demi-ton. Inversement, trois attaques aux départs 24 et 105 conservent −3 demi-tons mais pas une seule translation écrite : deux offsets génériques −2 et un −1.
- **Ballade USA**, départs 4 et 26, trois attaques : +2 degrés, échelle temporelle 1/2, deux translations de +3 demi-tons et une de +4 ; deux durées concordantes à l'échelle. Une vraie différence entre invariants chromatique et écrit. Six attaques aux départs 2 et 28 gardent exactement leurs hauteurs sans conservation proportionnelle du rythme.
- **Ballade danoise**, départs 14 et 37, trois attaques : −2 degrés, échelle ×2, deux translations de −4 demi-tons et une de −3 ; deux gates concordantes.
- **Chant du Sichuan**, départs 2 et 18, trois attaques : −5 demi-tons et −3 degrés, échelle ×2 ; deux durées concordantes.
- **Choral BWV 281**, quatre lignes et 120 attaques : 38 relations chromatiques et 106 relations diatoniques de hauteur+dates inter-lignes non constantes. Exemple simultané basse/alto, cinq attaques aux départs 4/4, ticks 1920–3360 : +9 degrés, trois déplacements +15 demi-tons et deux +16, mêmes dates et cinq durées exactes. Ce n'est pas en soi une imitation ni une interprétation harmonique. Un autre rapprochement basse/soprano de quatre attaques conserve +31 demi-tons et +18 degrés ainsi que les durées ; l'ordre de comparaison des lignes n'est pas une direction historique.

### MIDI et coordonnées inconnues

Le MIDI de CM-221 (blob vérifié 7c0df1958e99a1fc888e1013e26c273e2545057f) est lu avec mido et un adaptateur explicite d'appariement des touches et de groupement par piste/canal, sans inférer de voix ; 14 attaques, deux lignes, trois paires hauteur seule et trois hauteur+dates, concordance exacte avec l'énumération indépendante. C'est un témoin de récurrence de hauteur sous réécriture temporelle, pas un cas positif de décalage chromatique non nul. Le noyau refuse la recherche diatonique sans graphie, et les champs diatoniques des paires chromatiques restent nuls. Même confrontation à l'absence de graphie sur chacune des cinq partitions. Un autre MIDI et une autre mélodie ont été écartés parce que leurs octets locaux ne concordaient pas avec l'empreinte attendue ; ils ne sont pas comptés. Aucun accès aux archives privées tenté.

## Clôture

Le nouveau noyau est raccordé à `score_motif_context` et à un détecteur MIDI indépendant `motif_direct_transposition_context` (profil GM1 et appariements non ambigus). Le wrapper natif de partition et le noyau sont réellement exécutés ; la CLI intégrale, le compilateur global et le détecteur MIDI complet n'ont pas été exécutés dans cet environnement. Les résultats complètent les témoins de transposition sur Bach et les études MIDI antérieures, sans réouvrir M01. M02 est clos dans le périmètre des translations directes exactes de lignes encodées (100 % de maturité du périmètre, non taux de détection de thèmes). Les autres transformations, ambiguïtés de voix, modulations et perception restent dans leurs chantiers propres. Aucune modification des suites de tests, de CI, de corpus ou génération de compositions.
