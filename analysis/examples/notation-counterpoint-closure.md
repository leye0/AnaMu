# C25 — Graphie, continuité et correspondance des preuves contrapuntiques

Réemploi des contrats de [continuité kern](kern-written-continuity-execution.md), [adresses écrites](written-address-layout-execution.md), [correspondances partition–MIDI](score-event-correspondence-execution.md), [hypothèses temporelles](score-midi-temporal-correspondence.md), C03 et MTE-1221. Le lecteur conserve la graphie, les réciproques, la mesure et les sections, les liaisons et les accords-barrières. La nouvelle relation applique le noyau de consonance écrit/chromatique aux chaînes de liaison MusicXML, conservant les identités des segments et les graphies écrite/concert distinctes. La comparaison MIDI emploie exclusivement les groupes d'attaques singleton de la correspondance exacte existante. Une correspondance de coordonnées n'est pas une identité de voix. Les intervalles réellement coactifs sont confrontés en fractions rationnelles de noire, avec les basses effectives de chaque source, sans recalage automatique ni prédiction acoustique. Les groupes ambigus, gates non fiables et matériaux non pitchés ne sont pas convertis en preuve contrapuntique.

## Exécution CLI native

[Run 48232119181](https://github.com/leye0/AnaMu/actions/runs/48232119181), job 148058266799, commit 560bdb4f9e32c244c298c7bd432a8c28313a0151 ; premier run [48232077679](https://github.com/leye0/AnaMu/actions/runs/48232077679). Tous réussis. Les quatre rapports JSON sont lus par le script après exécution de la CLI réellement installée ; les blobs sont vérifiés.

| Source | Attaques/événements | États de paire | Preuve spécifique |
| --- | ---: | ---: | --- |
| MTE-1221 MusicXML/MIDI | 64/64 | 96 | 64 coordonnées singleton et durées égales |
| CM-343 MusicXML/MIDI | 288/288 | 0 pitché | 288 durées différentes, matériau unpitched non promu |
| Bach BWV 846 kern | 733 | 1651 | 847 segments, 52 continuations de liaison, 1 accord-barrière, 28 barres |
| Josquin Agnus kern | 1651 | 4220 | 2060 segments, 193 continuations, 185 barres, 3 sections |

MTE-1221 : 96 états appariés entièrement coactifs, total 384 noires-paires, aucune durée de paire non couverte. Dans mesure 5, fa dièse4 et mi bémol3, 15 demi-tons, forment une neuvième augmentée dissonante selon la graphie alors que le MIDI donne une classe de tierce mineure consonante. Les deux attaques sont retrouvées (P1:measure:5:note:1/3 vers track:4:event:13 et track:2:event:13), ainsi que les deux autres notes de texture ; la divergence dure quatre noires. Elle persiste malgré la concordance des attaques et gates. Une graphie ne peut être récupérée par la simple identité de touche.

CM-343 : aucun état de paire pitchée malgré la concordance des 288 coordonnées non pitchées ; le comparateur d'attaques conserve les 288 différences de durée. Le nouveau noyau ne les traite pas comme des intervalles de contrepoint.

Bach : les composantes du dernier accord ne deviennent pas des voix implicites ; Josquin : le tenor absent de la deuxième section, les trois rapports de mensuration, les fins et les réciproques sont conservés par le parcours intégral. Les rapports natifs réutilisent les preuves C03/C09–C17/C22/C23, sans supposer une analyse exhaustive de l'œuvre.

## Clôture

Les coordonnées, graphies, liaisons, cas groupés et comparaisons exactes avec MIDI sont opérationnels dans les parcours pertinents. Les groupes ambigus restent exclus de la relation de paire ; aucune correspondance expressive non linéaire, reconstruction de voix ou identité acoustique n'est garantie. Les formats de notation non pris en charge et la comparaison d'une exécution réelle non alignée relèvent des domaines représentation/performance. Aucun corpus, CI existante, composition ni suite de tests modifiés.
