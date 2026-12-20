# Cadencer sans conclure — trajectoires OLART-234

Exécution locale Python du 30 novembre 2026 sur `docs/courses/berklee-online/OLART-234/cadencer-sans-conclure.mid`, blob Git vérifié `87448c2edcdd58508b2e5c509a8155a259decf68`, 108 attaques, 480 PPQ. Lecture mido, appariement des attaques et relâchements, reconstruction de tranches de touches actives, sans lire les marqueurs. Le module existant `cadential_relations.py` (blob `7b8d4c01db93429fbed205b5ee855c97d55bae18`) et le nouveau noyau `cadential_trajectory.py` (blob `63e1407a534ab83f25ff621868277270dca3736a`) ont été exécutés sur les tranches.

Cinq configurations compatibles avec les critères d'une cadence authentique parfaite :

| Tick | Destination compatible |
|---:|---|
| 2880 | ré mineur |
| 5760 | ré mineur |
| 12480 | ré mineur |
| 15360 | do mineur |
| 19200 | ré mineur |

La trajectoire calculée sur les trois dernières arrivées relie ré mineur (12480), do mineur (15360), puis ré mineur (19200). Les ensembles de touches des deux sonorités aux ticks 12480 et 15360 sont transposés exactement de −2 demi-tons (et +2 au retour). La première arrivée de cette trajectoire est suivie immédiatement d'activité de hauteur, la deuxième d'un intervalle sans touches actives de 960 ticks, la dernière n'est suivie d'aucune activité de hauteur.

Ce résultat distingue une arrivée harmonique locale de la suite du parcours sans attribuer automatiquement la première cadence à une phrase ni la dernière à une coda. Le calcul porte sur les deux sonorités d'ancrage et d'arrivée; il ne démontre pas la transposition de l'ensemble du matériau intermédiaire. Les références d'événements sont conservées dans la sortie du noyau. La CLI intégrale n'a pas été exécutée. Les deux opérations de collection et de trajectoire sont réutilisables pour une future composition.
