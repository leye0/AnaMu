# C23 — Densité polyphonique, registre et indépendance à plusieurs échelles

Réutilisation de [profils contrapuntiques](contrapuntal-profiles-execution.md), texture_relations, [R10](r10-partial-layer-correspondence-native.md), CP-210, CP-311 et CP-350. La même intégration de texture s'applique aux adresses écrites et aux couches MIDI. Les composantes d'accord écrit comptent pour l'effectif de notes et les hauteurs, jamais comme nouvelles voix. Les continuations de liaisons ne comptent pas comme nouvelles attaques. La densité continue inclut les silences ; l'échantillonnage aux attaques n'est pas une distribution temporelle.

La trajectoire continue conserve les propriétaires des extrêmes et l'inventaire, les modifications internes de collection et les identités. Une seconde trajectoire échantillonnée peut franchir un silence, dont la durée est explicite. Les dates exactes communes/exclusives et les occupations communes de créneaux de quart de noire, noire et quatre noires sont comparées, sur l'ensemble et dans les fenêtres successives de quatre noires ; ces fenêtres sont une convention d'origine, non des phrases. Unisson/octave de coactivité, synchronisme d'attaques à décalage de hauteur constant et égalité des fins sont indépendants.

## Exécution native

[Run 48231690434](https://github.com/leye0/AnaMu/actions/runs/48231690434), job 148056843417, commit 12e6d522f8812ab651c312f7c3da3534e905c8e8, réussi. Deux partitions épinglées et trois études MIDI du dépôt, blobs vérifiés, rapports examinés.

| Source | Dates d'attaque | Durée totale (ticks) | Occupation maximale de couches (ticks) | Fenêtres rythmiques | Séries synchrones à transposition fixe |
| --- | ---: | ---: | ---: | ---: | ---: |
| Bach BWV 846 | 397 | 51840 | 4 / 25440 | 26 | 2 |
| Josquin Agnus | 942 | 773760 | 4 / 368640 | 365 | 5 |
| CP-350 | 20 | 9518 | 3 / 4776 | 5 | 1 |
| CP-210 | 16 | 7603 | 2 / 4776 | 3 | 0 |
| MTE-1110 | 8 | 3840 | 2 / 3840 | 2 | 0 |

- BWV 846 : quatre couches pendant 25440 ticks, cinq notes pendant 960 ticks (accord-barrière final de spine:3) ; 199 des 397 dates d'attaque ont quatre couches actives. 1080 ticks d'unisson entre basse et ténor mais seulement des séries synchrones à tierce, non une doublure permanente. Les deux premières lignes ont 64 dates exactes communes sur 255 dates distinctes, mais 19 des 24 créneaux de quatre noires occupés par au moins l'une sont communs. À 8040 l'intérieur change la collection sans modifier l'enveloppe ni ses propriétaires.
- Josquin : 117 changements internes de collection en continuité ; 4 couches occupées durant 368640 ticks. Basse/ténor ont 175 dates d'attaque communes et 485 exclusives ; 199/369 créneaux larges communs. La série aux ticks 48000–51840 a quatre attaques parallèles de 15 demi-tons et fins égales, non une doublure à l'octave.
- CP-350 : 1558 ticks de silence total, 12 dates sur 20 à trois couches, contre 4776/9518 ticks en triple coactivité. Les canaux 0 et 2 partagent 12 attaques avec écart de cinq demi-tons et fins égales, mais quatre dates exclusives chacun. La trajectoire continue ne traverse pas les silences ; 19 transitions aux attaques subsistent, dont quatre changements d'inventaire. Les 82 ticks séparant les attaques 0 et 480 ne sont pas effacés.
- CP-210 : 12/16 dates à deux couches, mais seulement 4776/7603 ticks. Aucune série de transposition constante sous le contrat, bien que les 12 dates du second canal soient partagées. MTE-1110 : les deux couches coactives pendant 3840 ticks, quatre dates communes et quatre exclusives du dessus ; deux créneaux larges communs sur deux, malgré le débit différent.

## Portée

C23 satisfait le périmètre des textures explicites, états continus et échantillonnés, comparaisons temporelles multi-échelles, doublures potentielles et changements de registre. Les témoins ne prouvent pas la fusion perceptive, la saillance auditive ou une orchestration acoustique ; ces jugements dépendent de D06–D08 et de données audio. Les mêmes mesures permettent de comparer une réalisation proposée sans générer de musique. Aucun corpus ni CI existante modifiés, aucune suite de tests.
