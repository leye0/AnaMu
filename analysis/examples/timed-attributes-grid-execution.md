# A07.c — Attributs datés et grilles écrites additives

## Apprentissage et contrat

Le cours [OCMUS-105](../../docs/courses/berklee-online/OCMUS-105.md), notamment les apprentissages 3 et C-4, distingue longueur de mesure, groupes internes, relief des accents et battue perçue. [CM-320](../../docs/courses/berklee/CM-320.md) fournit le contexte des changements métriques. Le noyau rejoint les concepts existants `rhythm.notated_grid`, `rhythm.metric_hierarchy`, `notation.written_concert_pitch` et `notation.exact_score_midi_alignment`; aucune nouvelle taxonomie.

Le lecteur MusicXML conserve les blocs d'attributs à leur coordonnée rationnelle, les déclarations de métrique avec leurs groupes littéraux, la signature agrégée et les régions intra-mesure. La signature historique du champ `measures[].signature` est celle du début de la mesure, non une affirmation de constance ; consulter `meter_regions` lorsque présent. Une étendue explicite traversant un changement de métrique n'est pas validée comme une mesure entière de la première signature. Les clefs, armures (XML source), divisions et transpositions ne sont pas des événements de notes. La transposition est résolue suivant la position écrite et la portée, indépendamment de l'ordre documentaire des voix. Les événements conservent leurs identifiants et leurs durées rationnelles ; des backups/forwards qui traversent des changements de divisions sont arrêtés explicitement plutôt que réinterprétés.

## Exécution réelle

[GitHub Actions 48226127844](https://github.com/leye0/AnaMu/actions/runs/48226127844), commit `d07bf6662724d14b17199ae2afe6b140e8aea7ae`, quatre parcours réussis. Les observations ci-dessous proviennent des journaux du vrai moteur, pas d'une suite de tests. Voir [requête](../validation/requests/architecture-a07-grilles.json).

| Parcours | Résultat examiné |
|---|---|
| OMPRD-386, partition de batterie 1 et MIDI existants ; re-encodage temporaire | 419/419 événements (dont 416 attaques) conservés à l'identique en dates rationnelles, identités, durées et instruments ; PPQ 480 → 960. 416 paires partition–MIDI avant et après ; 525 événements MIDI non appariés et 416 différences de durée demeurent inchangés. |
| Mozart, clarinettes et cors, préfixes de La Flûte enchantée, projection A06 | 8/8 attaques, graphies de concert et durées concordantes avec le MIDI pour les coordonnées et durées ; la graphie est comparée au préfixe écrit, pas inférée du MIDI. |
| MTE-1221, partition native et MIDI | 64/64 attaques et durées concordantes, 64 allers-retours de graphies et de hauteurs. |
| Mozart, projection temporaire avec déclaration intra-mesure | 8/8 attaques, hauteurs enregistrées, graphies projetées et durées conservées ; changement de la portée 1 à la noire 9/2, portée 2 inchangée. |

Dans la projection de batterie, la première région est écrite 2+2/4 et la seconde 1/4 + 2/8, avec changement de divisions à deux noires ; retour au 4/4 à quatre noires. Il s'agit d'un changement explicite de **représentation**, non d'une découverte de l'intention du compositeur ni d'une nouvelle pièce. Aucun événement musical du corpus n'a été ajouté ou déplacé. Dans la projection Mozart, deux fenêtres sont regroupées dans une seule mesure analytique ; la transposition de la première portée passe de +10 à 0 demi-tons, tandis que le cor garde +3. La barre originale n'est pas supprimée du corpus. Ce parcours démontre la conservation du son de concert sous la nouvelle écriture ; il ne certifie pas un changement d'instrument dans l'œuvre.

## Limites et suite

Les onze MusicXML natifs du dépôt ont uniquement des signatures 4/4 simples et aucun bloc d'attributs interne : les deux témoins positifs ci-dessus sont des projections explicites de musique existante. Les mètres indépendants par portée, barres non alignées entre parties et notation sans mesure restent rejetés ; les backups/forwards traversant une modification de divisions et les changements de déclaration rétroactifs incompatibles sont rejetés. La représentation de blocs d'armure est littérale, pas une analyse de tonalité. La métrique ressentie ne découle pas du chiffrage. Les autres domaines peuvent consommer les régions et groupes déclarés sans imposer une battue ou une fonction harmonique. Le sujet A07.c demeure ouvert pour les grilles indépendantes et les cas complexes non démontrés.
