# Placement de performance et dispersion — trois prises humaines Groove MIDI Dataset

2 décembre 2026. Sources : trois prises humaines du Groove MIDI Dataset v1.0.0 (Google Magenta, CC BY 4.0), conservées sous `docs/courses/berklee-online/OPERC-160/`. [Fiche OPERC-160](../../docs/courses/berklee-online/OPERC-160.md), sections « Trois batteurs, le même motif à 105 BPM » et « Écoute à l’aveugle : conserver le placement ou le quantifier ? »; [provenance des prises](../../docs/data/percussion-context-2026-11-17.json). [OMPRD-386](../../docs/courses/berklee-online/OMPRD-386.md), apprentissage A.

## Exécution réelle ciblée

Le connecteur GitHub a livré les blobs SMF : décodage base64, calcul indépendant SHA-1 Git sur les octets, lecture des événements MIDI (delta ticks, Note On, index, canal, touche, vélocité, signatures et tempos), puis transfert des observations exactes vers Python. Les flux textuels compacts d'événements ont été vérifiés par SHA-1 aux deux extrémités. Les trois prises sont type 0, piste 0, canal 9, PPQ 480, signature 4/4 au tick 0, tempo 571429 µs/noire. Leurs fins respectives sont aux ticks 30535, 30714 et 30323, légèrement avant la borne nominale de 16 mesures (30720). Aucune queue d'attaques n'est supprimée pour obtenir un nombre entier de mesures. Les contrôleurs CC4 ne sont pas interprétés. Module Python exécuté : blob Git `5e7b74328435ec63232f503c29138436050112f0`; primitive `nearest_grid` reprise du moteur.

| Prise | Blob MIDI vérifié | SHA-1 du flux d'attaques transféré | Attaques |
|---|---|---|---:|
| drummer1 | bb14473249b4c6d1c868ec7c3c768888eeba85aa | 99bf1086b24d44261ce06251071ffdd89ea23021 | 324 |
| drummer5 | 3fed3c6f94e62c1f7e0b09203f74adaeea142437 | 74c21dcbd4bdebfc91b2f437117aa168a1f0437a | 334 |
| drummer7 | 1c5b9437e3b4c159d533922f4d882da21db104d2 | f01e5fe91b3c91c81b0af528f659b8d740bcdff2 | 254 |

## Résultats du profil de double-croches

| Prise | Attaques assignées sans ambiguïté | Équidistantes (exclues des médianes) | Collisions potentielles de même touche à dates distinctes | Écart médian (ticks) | Médiane absolue (ticks) | MAD (ticks) |
|---|---:|---:|---:|---:|---:|---:|
| drummer1 | 322 | 2 | 12 | -3 | 13 | 13 |
| drummer5 | 333 | 1 | 17 | +5 | 13 | 13 |
| drummer7 | 254 | 0 | 1 | -9 | 10 | 9 |

912 attaques, 909 assignations uniques, 3 équidistances, 30 groupes de collisions distinctes. La médiane absolue est celle des écarts à la grille; MAD celle des écarts à la médiane signée. Aucun de ces nombres n'est un score de qualité. L'affectation de chaque attaque est conservée avec son ID; deux frappes sur une case ne sont ni simultanées ni fusionnées par définition.

## La phase et la relation aux autres couches changent la lecture

Les identifiants de touches restent bruts, sans interprétation GM1 du TD-11. Dans drummer7, touche 38 : 16 attaques à la phase 4 de la mesure (temps 2), médiane -17,5 ticks, vélocité médiane 83; 16 à la phase 12 (temps 4), médiane -8 ticks, vélocité médiane 83,5. La médiane globale -13,5 ticks masque cette dissymétrie temporelle malgré des vélocités proches. Sur les 30 cases communes non ambiguës des touches 38 et 42, le décalage médian 42 moins 38 est +6 ticks, MAD 2 ticks : relation locale, non différence des médianes globales. À 105 BPM, 6 ticks valent environ 7,14 ms.

Pour drummer1, touches 36/38 : six cases appariées, médiane -4 ticks, trois cases exclues pour multiplicité et deux pour affectation équidistante. Pour drummer5 : 18 appariements, médiane +10 ticks, trois exclusions pour multiplicité et une pour équidistance. Le nombre d'attaques de chaque couche n'est pas requis identique : cela étend le contrat d'appariement ordinal exact de l'itération précédente. Une différence de signe ne démontre pas une intention de jouer avant/après; les sélections et les tailles d'échantillon diffèrent.

## Limites et réemploi

Les trois prestations ne sont pas des variations contrôlées d'un unique fichier MIDI; les densités, touches et vélocités diffèrent. Le zéro de grille n'est pas un clic acoustique. Le profil peut servir à comparer et évaluer des placements en composition sans les prescrire ni les modifier. Il ne prouve ni un geste, un style, un appui perçu, un accent agogique ou un hypermètre. Pas d'écoute ni d'interprétation CC4; regroupements de familles et appariements entre pistes à documenter séparément. La CLI complète reste non exécutée (clonage réseau inaccessible); le parcours est une exécution ciblée réelle sur les événements vérifiés, pas une suite de tests. Aucun corpus ni workflow CI modifié.
