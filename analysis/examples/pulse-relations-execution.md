# Flux rythmiques, phase et périodes concurrentes

Exécution locale Python le 30 novembre 2026, à partir des blobs Git vérifiés de trois MIDI de `docs/courses/berklee-online/OCMUS-105/`. Les attaques, signatures et vélocités lues avec mido ont alimenté `pulse_observations.py` (blob `782bf1570fc035e99e2fc43ae1d57aad8d0da58e`) et `pulse_relations.py` (blob `26bb92abeeb6ed620924c6596673c3207c672c0a`), qui réutilisent `rhythmic_observations.py` et `rhythmic_relations.py`. GM1 déclaré; marqueurs de variantes non interprétés.

## 3 contre 2 puis réduction

`contre-rythme-3-contre-2-linearise.mid`, blob `63d68a5fbb5d68d2b400e83c17610304c8d836a8`, 36 attaques.

- M1–4 (ticks 0–5760) : flux GM67 à 0/720 et GM68 à 0/480/960, rapport 2:3, une coïncidence à 0, cinq attaques mais quatre dates distinctes par mesure.
- M5–8 (ticks 5760–11520) : quatre candidats de réduction, référence M4 (4320–5760), retrait de la position 0 de GM68, union inchangée [0,480,720,960]. Aucun rapport 2:3 complet n'est attribué à ces mesures.

## Trois phases

`contre-rythme-3-2-trois-phases.mid`, blob `4c7a516e6734ab3d1c4dd1e03fa18eca470ec608`, 60 attaques.

| Mesures | Phase GM77 | Coïncidence locale avec GM76 | Rapport calculé |
|---|---:|---|---|
| 1–4 | 0 | 0 | 2:3 |
| 5–8 | 240 | 720 | 2:3 |
| 9–12 | 120 | aucune | 2:3 |

Les trois blocs conservent cinq attaques par mesure et les deux espacements 720/480 ticks; le dernier ne perd donc pas une frappe.

## 4/4 contre un cycle de trois noires

`quatre-quarts-contre-cycle-trois-temps.mid`, blob `e46bb45374694d076a10cee0f20dba5e5fe0022d`, 68 attaques. Le flux GM75 entre au tick 11520; huit attaques jusqu'au tick 21600, période 1440 ticks, durée de barre 1920. Rapport des périodes 4:3; retour de phase calculé 5760 ticks; rencontres effectivement observées aux ticks 11520 et 17280. Aucun second méta-événement de signature n'est déduit.

Les résultats sont des rapports de positions, pas des jugements perceptifs. Le même noyau peut servir en composition pour vérifier une intention de rapport, de décalage ou de réduction. Pas de génération, pas de suite de tests, pas de changement de CI; le parcours ciblé n'est pas la CLI intégrale.
