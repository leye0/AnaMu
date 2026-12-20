# Le cor devance l'orchestre — déplacement d'entrée

Exécution locale Python sur `docs/courses/berklee-online/OLART-234/le-cor-devance-lorchestre.mid`, 718 octets, empreinte Git recalculée `9e36a11ee981756e7e2d2536d5382822cbf27d3a`. 62 attaques, PPQ 480, 3/4, fin au tick 28800. Lecture mido des attaques et relâchements sans avertissement; aucun marqueur interprété. Modules exécutés : `formal_relations.py` (`8b465771b6f23f9690e5183139491a676e118033`), `formal_observations.py` (`e5840db7f87091c689e56eaa0a6b83b0a32d4d25`), `order_relations.py` (`4ceba5f433344d1df8d28cac7c9cb98a8fb8e861`), `tonal_relations.py` (`f99888075650a9aa9d9e760e38e0d439aebfa4eb`), `placement_relations.py` (`2355ec156c1f9be0bcfe387f6c74abf127674814`), `placement_observations.py` (`2e2519dfb8d7197ab02ed60d0f5db04b5b61467e`). Lecteur local conforme au contrat d'événements nécessaire; fournisseur formel du dépôt exécuté directement, pas de CLI intégrale.

Deux passages de neuf mesures sont délimités par l'activité de touches, 0–12960 et 15840–28800. La mesure sans attaque 20160–21600 du second passage n'est pas considérée vide, car les deux notes commencées au tick 18720 restent actives.

Une seule couche se déplace : piste 4, canal 3. Ses six attaques conservent touches, durées et vélocités, avec un déplacement de +4320 ticks (trois mesures). Les 25 attaques du fond (pistes 1, 2, 3 ; canaux 0, 1, 2) sont identiques en positions relatives, touches, durées et vélocités.

| Offset relatif | Premier passage | Second passage | Touches actives du fond dans les deux |
|---|---:|---:|---|
| 2880 | 2880, entrée | 18720, pas encore d'entrée | 55, 65 (sol, fa) |
| 7200 | 7200, après l'appel | 23040, entrée | 36, 55, 64 (do, sol, mi) |

Le second groupe satisfait le gabarit de triade majeure en position fondamentale sur do; le premier n'établit pas un accord de dominante complet. Les identifiants de toutes les notes du fond et des entrées sont conservés, ainsi que les notes actives à chaque date. Les noms d'instruments proviennent du document pédagogique. Le résultat ne certifie pas une fonction harmonique, une réexposition ou la perception de l'avance; il porte sur les intervalles de touches, sans simulation de sustain ou de résonance.

Cette relation permet aussi d'évaluer une intention compositionnelle de déplacement d'un appel sur un fond inchangé. Aucune génération de production, CI ou suite de tests modifiée.
