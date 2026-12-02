# Regroupements à surface constante — parcours MIDI natif

2 décembre 2026. Quatre fichiers MIDI existants récupérés via GitHub, octets reconstruits sans perte et empreintes Git vérifiées localement. Lecture **native** `read_midi` (blob `7aa93f64995d5b80156998184184f7957531df99`), profil GM1 explicitement déclaré, seul import utilitaire SHA-256 repris localement par hashlib. Les modules natifs `rhythmic_observations.py` (`930e1b2ade2df14c31f4dec2c66f40d63f3a2e66`), `metric_hierarchy.py` (`6c3ef63abefbbd69020c279fab2fac9dac05fc1c`), `rhythmic_relations.py` (`4b725c8ecdcd20df950de2721e8275aa62d8b2ce`) et `subdivision_relations.py` (`21e4e710a1e01949501ecd5f1292268672678fea`) ont été reproduits octet pour octet et leurs empreintes vérifiées. Exécution directe de ce parcours et du nouveau module `grouping_transitions.py` (blob `0364f3172acb1b6244179430c81a58934a847478`), sérialisation JSON stricte, identifiants natifs des notes conservés. Pas d'adaptateur de notes reconstruit, ni recours aux marqueurs. La CLI complète et tous les détecteurs transversaux ne sont pas exécutés (checkout réseau indisponible).

## Exécutions

| Fichier | Blob Git vérifié | Attaques | Profils de mesure |
|---|---|---:|---:|
| OCMUS-105/six-croches-6-8-vers-3-4.mid | 872925146d2b66d7ccafed4e9cec37ba69fc2e77 | 48 | 8 |
| OCMUS-105/neuf-huit-trois-hierarchies.mid | bffaa01474b79184620353e7d4b6d1e96718fa30 | 108 | 12 |
| OPERC-160/cinq-quatre-deux-hierarchies-et-neutre.mid | aeb07ba50dea003cdafd598b97386ee9b99831dd | 60 | 12 |
| OPERC-160/douze-pulsations-12-8-vers-6-4.mid | fc216cc60829e4df31f4ab9505092b02c55c00dc | 96 | 8 |

312 attaques et 40 mesures (dont 48 attaques déjà étudiées dans metric-hierarchy-execution.md). Tous PPQ 480. Six transitions produites, sans transition pendant la répétition du même profil ; les 40 profils de grille complète sont également accessibles individuellement.

| Témoin / tick frontière | Grille | Signature change ? | Lecture avant → après | Appuis communs / retirés / nouveaux (indices) |
|---|---:|---|---|---|
| Six / 5760 | 240 | oui | 3+3 → 2+2+2 | [0] / [3] / [2,4] |
| Neuf / 8640 | 240 | non | 3+3+3 → 2+2+2+3 | [0,6] / [3] / [2,4] |
| Neuf / 17280 | 240 | non | 2+2+2+3 → 3+2+2+2 | [0] / [2,4,6] / [3,5,7] |
| Cinq / 9600 | 480 | non | 3+2 → 2+3 | [0] / [3] / [2] |
| Cinq / 19200 | 480 | non | 2+3 → pas de relief strict | non applicable |
| Douze / 11520 | 240 | oui | 3+3+3+3 → 2+2+2+2+2+2 | [0,6] / [3,9] / [2,4,8,10] |

Les témoins de six et douze croches donnent un rapport de nombre de groupes 3/2, échange binaire/ternaire sur une surface inchangée. Le 9/8 donne un rapport 4/3 puis 1 : changement de nombre d'appuis, puis déplacement sans changement de nombre. Dans le 5/4, une grille de croches incomplètement occupée ne permettait pas de distinguer les groupements 3+2 et 2+3 en noires : le nouveau niveau explicite résout ce cas, et conserve le contre-cas neutre (toutes les vélocités égales). Le 5/4 écrit est toujours présent.

## Portée

[OCMUS-105](../../docs/courses/berklee-online/OCMUS-105.md), C-1 et C-6 ; [OPERC-160](../../docs/courses/berklee-online/OPERC-160.md), jeux composés et 5/4 ; [CM-320](../../docs/courses/berklee/CM-320.md), « Cas documenté — deux groupements dans le même 9/8 ». L'opérateur permet d'évaluer des relectures d'appuis d'un matériau proposé sans modifier ses dates, mais ne prescrit ni une battue ni un effet esthétique. Aucun cas de vraie hémiolie cadentielle, notation d'accent ou jugement perceptif validé ; le rapport entre deux grilles de croches n'est pas une modulation métrique prouvée. Les profils hors grille, incomplets, groupements au-delà de 2/3 et interactions avec cadences et contrepoint restent ouverts. Aucun nouveau morceau, corpus, test ni CI modifié.
