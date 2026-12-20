# Étendues de l'ouverture imitative et continuations

Exécution Python locale avec le lecteur MIDI natif (`midi_io.py` blob `7aa93f64995d5b80156998184184f7957531df99`), fournisseur original de lignes monophoniques extrait du détecteur, `subject_relations.py` (blob `7b1af8aebb9e1b07169508e2701c9b8726174b16`) et les fonctions existantes de découpage et recouvrement reproduites textuellement. Nouveau module `opening_relations.py` blob `445d43e0c1fa525ad25f6680c9932b4f5a089aa2`. Les empreintes Git des trois MIDI originaux ont été vérifiées : CP-311/exemple.mid `ee84a47a5496a84d53dee6a844a0a54a215e3997` (44 attaques), MUTH-304/exemple.mid `afc57cb885991f2c02576dd97b927c193acc1d14` (18), MUTH-304/sujet-complet-ou-amorce.mid `3b4ae2be764a5a3d0fc360dc18636e7481fc9ddd` (45). Aucun avertissement ni exclusion de couche, aucune lecture de marqueurs. Les trois résultats sont sérialisables en JSON. Pas de CLI intégrale.

## CP-311

La couche 0/0 commence seule. Sa première fenêtre a 12 attaques; les couches 0/1 et 0/2 reprennent toutes les 12, la couche 0/3 seulement 8 avant sa fin. Deux étendues restent candidates :

| Étendue | Couvertures des 4 premières entrées | Chevauchements retardés | Continuations comparables |
|---|---|---:|---:|
| 8 | 8/8, 8/8, 8/8, 8/8 | 3 | 3 |
| 12 | 12/12, 12/12, 12/12, 8/12 | 5 | 0 |

Départs : 0,1920,3840,5760 ticks, décalages de hauteur 0,+7,-12,-5 demi-tons. Pour 8 attaques, les chevauchements de portée adjacents valent 1829 ticks et les intersections de touches 1556 ticks. Pour 12, les portées adjacentes valent 3734 ticks et les intersections 3052; deux chevauchements non adjacents sont aussi observés (1814/1496 ticks).

Sous le modèle de 8 attaques, les trois continuations de la voix précédente commencent 1920 ticks après l'entrée suivante et contiennent quatre attaques. Toutes correspondent aux quatre premières attaques du modèle, et les trois paires de continuations sont compatibles avec une transposition exacte (+7,-12,-19). Elles sont donc signalées comme accompagnements récurrents dérivés du sujet candidat, non comme contre-sujet indépendant établi. Les durées sont celles des touches et non des sons. Le cours choisit huit notes comme sujet; l'opération n'a pas utilisé cette annotation et ne tranche pas arbitrairement entre huit et douze.

## MUTH-304

Dans l'étude de 18 attaques, la fenêtre initiale compte 11 attaques, mais le préfixe maximal commun est de sept attaques, sous transposition +7 et retard 1920 ticks. Deux entrées complètes, chevauchement 1920 ticks. Une continuation de quatre attaques dans la première couche est observée; aucune paire récurrente, aucun fragment strict du modèle de même longueur. Une continuation unique ne suffit pas à établir un contre-sujet.

Dans le témoin de 45 attaques, les premières fenêtres confirment l'étendue de huit attaques, +12 et retard 1440 ticks, recouvrements 950/898 ticks. Ce mécanisme ne recompte pas les entrées suivantes : le mécanisme de couverture précédent garde ce rôle (dont l'amorce de cinq attaques).

Les opérations peuvent comparer différentes étendues d'un sujet proposé et évaluer la récurrence d'une continuation lors de la composition, sans prescrire un choix de frontière ou une indépendance stylistique. Aucun test ni changement de CI ou générateur de production.
