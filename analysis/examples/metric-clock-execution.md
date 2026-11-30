# Changements d'horloge métrique — CM-320

Exécution locale Python le 30 novembre 2026 sur `docs/courses/berklee/CM-320/quatre-temps-deux-horloges.mid`, blob Git vérifié `ccffaa677a85d0d2fa3ff8c5db68c13de34054b8`, 234 attaques, PPQ 960. Les événements de mido ont alimenté `tempo_relations.py` (blob `4fd459ea6a59168e9a50dbfe8b8ba6a4259d3bdc`) et `tempo_observations.py` (blob `4b87ef82e672963bb7b9d60e4319459dc99fd7dd`). Aucun marqueur de variante n'a servi au calcul.

| Changement effectif | Noire avant → après | Mesure nominale avant → après | Intervalles observés dans les couches sources |
|---|---|---|---|
| Tick 8640 / 4,50 s, 3/4 → 4/4 | 500 → 375 ms | 1500 → 1500 ms | piste 3 : 500 → 375 ms; piste 4 : 1500 → 1500 ms |
| Tick 24000 / 10,50 s, 4/4 → 3/4 | 375 → 500 ms | 1500 → 1500 ms | piste 3 : 375 → 500 ms; piste 4 : 1500 → 1500 ms |
| Tick 41280 / 19,50 s, 3/4 → 4/4 | 500 → 500 ms | 1500 → 2000 ms | piste 3 : 500 → 500 ms; piste 4 : 1500 → 2000 ms |
| Tick 52800 / 25,50 s, 4/4 → 3/4 | 500 → 500 ms | 2000 → 1500 ms | piste 3 : 500 → 500 ms; piste 4 : 2000 → 1500 ms |

Le bloc sans modification de signature ni de tempo ne donne pas de faux changement d'horloge. Le premier passage produit, entre autres, l'équivalence arithmétique ancienne croche pointée = nouvelle noire = 375 ms; cela ne démontre pas que le compositeur ait choisi cette valeur comme battue commune. Les identifiants de méta-événements et d'attaques sont conservés dans les observations.

La distinction entre durée de noire et durée de mesure est réutilisable pour une future composition qui voudrait conserver la longueur d'un cycle ou la valeur du temps. Les durées de la mesure sont nominales, les intervalles d'attaque effectivement lus sont séparés; ni l'audition ni une analyse de modulation métrique complète ne sont revendiquées. Ce parcours ciblé ne constitue pas une exécution de la CLI intégrale.
