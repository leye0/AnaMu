# Double retour — continuations contrastées

Exécution Python locale sur le MIDI original `docs/courses/berklee-online/OLART-234/double-retour-chez-haydn.mid`, 1621 octets, empreinte Git recalculée `5bd0835d0a12fe51f9fc2e52a1548368dc42cccb`. 179 attaques, 480 PPQ, 4/4. Lecture mido des attaques, sans utiliser les marqueurs. Les modules exécutés sont `continuation_relations.py` (`0e87a8afa708c3b73458dbcbbdbfffeac1b3bde5`) et `continuation_observations.py` (`8b0de71f29b4893c9d6b333bfae441366a5de3d1`). Pour ce parcours ciblé, les lignes de mesures complètes ont été construites directement à partir des événements mido suivant le contrat de l'adaptateur; la CLI intégrale et le fournisseur formel complet n'ont pas été exécutés.

| Entrée comparée à tick 0 | Groupes identiques | Attaques identiques | Première différence |
|---|---:|---:|---|
| tick 13440 (21 s) | 5 | 14 | Attaque supplémentaire/différente au tick relatif 1680, contre prochain groupe de référence à 1920 |
| tick 21120 (33 s) | 15 | 42 | Aucune différence observée dans la fenêtre de 5760 ticks |

Pour le premier retour, les trois touches 52, 64, 80 (piste 1, canal 0) apparaissent au tick relatif 1680, alors que le prochain groupe de référence n'arrive qu'au tick relatif 1920 (45, 57, 64, 73). La seconde comparaison est tronquée à la limite des mesures complètes (tick 26880, fin réelle du fichier 27840). Le résultat de 42 attaques constitue donc une borne inférieure, non une correspondance maximale certifiée. La comparaison ne lit ni durées ni vélocités.

Le retour plus long est compatible avec la description pédagogique d'une reprise qui retrouve davantage de sa suite; la fonction de reprise reste une interprétation. Le comparateur n'est pas le quatuor de Haydn. L'opération peut aussi évaluer deux continuations proposées en composition. Aucun test ni changement de CI.

## Extension exécutée — mesure terminale et paramètres du matériau commun

Même fichier MIDI et même noyau. Adaptateur révisé exécuté localement : `continuation_observations.py` (blob `32d068347a85e700613c2da1478f22575a4967b8`). Les 179 attaques ont été relues avec leurs Note Off, vélocités et identifiants; aucune ambiguïté d'appariement. Les mesures complètes ont de nouveau été fournies directement au contrat de l'adaptateur. Les attaques de la mesure terminale incomplète sont désormais incluses.

| Retour | Groupes communs | Attaques communes | Vélocités communes | Durées de touche communes |
|---|---:|---:|---|---|
| tick 13440 | 5 | 14 | identiques | identiques |
| tick 21120 | 18 | 48 | identiques | identiques |

Le premier point de divergence reste au tick relatif 1680. Le second retour conserve toutes les attaques jusqu'au tick 27840 (horizon 6720 ticks, soit 3,5 mesures à 4/4), sans différence observée dans cette fenêtre. La comparaison ne prétend pas que le retour reproduit toute la référence au-delà de cette borne. Le résultat précédent de 42 attaques correspondait à la fenêtre limitée aux mesures complètes; six attaques supplémentaires sont maintenant vérifiées. Les durées de touche sont des commandes MIDI et non des durées acoustiques. La CLI intégrale n'a pas été exécutée.
