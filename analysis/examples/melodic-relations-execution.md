# Transformations mélodiques entre lignes — 30 novembre 2026

Exécution Python locale de `melodic_relations.py` (blob `00dd0e35bd61ec9d2bd28169dfb6b12569c0bf35`) sur trois fichiers MIDI dont les blobs ont été vérifiés. Lecture mido des attaques et relâchements; aucun marqueur de réponses lu.

**OCOMP-250** : `docs/courses/berklee-online/OCOMP-250/exemple.mid`, blob `82fe0ad301e5d1a49cc4a3612e8971419e8ed39c`. 48 attaques. Trois paires locales avec délai 1920 ticks, 8 attaques chacune, rapport temporel 1/1, toutes les durées de touches concordantes :

| Modèle / réponse (départs en ticks) | Transformation | Recouvrement des fenêtres / touches |
|---|---|---|
| 0 / 1920 | Transposition directe | 1885 / 1630 ticks |
| 7680 / 9600 | Inversion intervallique | 1885 / 1630 ticks |
| 15360 / 17280 | Transposition directe | 1885 / 1630 ticks |

Six autres correspondances successives entre blocs sont conservées sans recouvrement, et ne sont pas appelées des réponses simultanées. Une première exécution concaténait les motifs à travers des silences longs identiques; la recherche a été scindée aux silences plus longs que les deux notes voisines, option explicite et non segmentation musicale universelle.

**MUTH-304** : `docs/courses/mcgill/MUTH-304/exemple.mid`, blob `afc57cb885991f2c02576dd97b927c193acc1d14`, 18 attaques. Une relation exacte de 7 attaques, modèle 0–3840 et réponse 1920–5760, transposition à +7 demi-tons, toutes les durées concordantes, recouvrement de 1920 ticks. Les 7 attaques concordantes ne sont pas automatiquement la longueur du sujet.

**MTE-1110** : `docs/courses/udem/MTE-1110/exemple.mid`, blob `8e07e4ac0b1c09bfa857c202b2a53c4d63e6b137`, 12 attaques. Aucun candidat dans ce contrat exact de comparaison; le contrepoint 2:1 ne devient pas automatiquement imitation.

Le rapport sépare durée de fenêtre et intersection des touches actives. La méthode accepte un rapport temporel rationnel distinct de 1, mais cette capacité n'a pas été confrontée ici à une réalisation d'augmentation ou diminution. Les réponses tonales avec intervalles ajustés et les fonctions formelles restent ouvertes. Pas de CLI intégrale, test ou CI exécutés. Le noyau exécuté correspond au fichier intégré.
