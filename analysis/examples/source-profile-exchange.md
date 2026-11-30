# Relais du thème — échanges de couches

Exécution Python locale sur le fichier original `docs/courses/berklee-online/OLART-234/relais-du-theme.mid` (blob Git `0cc383526d7517297ed5b0c82d612232b6407557`, empreinte recalculée sur les 1465 octets). Le fichier contient 144 attaques, 480 PPQ, douze mesures de 2/4. Les événements ont été extraits avec mido et appariés sans ambiguïté; les marqueurs n'ont pas servi au calcul. Les modules exécutés sont `formal_relations.py` (`8b465771b6f23f9690e5183139491a676e118033`), `formal_observations.py` (`e5840db7f87091c689e56eaa0a6b83b0a32d4d25`), `relay_relations.py` (`8ed6006526b5b467eb02f23b91655b404e1b7140`) et `relay_observations.py` (`000b50f0c3b386ccc99fa70db9fbe9ef42c1fcf7`).

| Relation calculée | M1–4 → M5–8 | M5–8 → M9–12 |
|---|---:|---:|
| Piste 1/canal 0 → piste 3/canal 2 | 8 attaques | 32 attaques |
| Piste 3/canal 2 → piste 1/canal 0 | 32 attaques | 8 attaques |
| Piste 2/canal 1 inchangée | 4 attaques | 4 attaques |
| Piste 4/canal 3 inchangée | 4 attaques | 4 attaques |

Pour les huit correspondances, les hauteurs, les positions relatives, les vélocités et les durées de touches coïncident exactement. Les bornes observées sont 0, 3840, 7680, 11520 ticks. Le résultat distingue l'échange réciproque de deux parties et le maintien de deux autres. Les noms de pistes (violon I, alto, violon II, violoncelle) sont des métadonnées; l'identification des parties échangées ne dépend pas de ces noms. Le rôle thématique ou perceptif reste à examiner.

La première exécution n'a retourné que le premier échange: une suppression excessive des fenêtres sur la même diagonale masquait le retour. Après correction, le second échange apparaît également. La recherche retient des fenêtres non chevauchantes pour un décalage donné, sans prétendre déterminer les limites de phrase.

Parcours ciblé utilisant les modules formels existants et le nouveau noyau; pas d'exécution de la CLI complète ni de suite de tests. L'échange de profils et la comparaison indépendante de leurs paramètres pourront servir à évaluer une réalisation en composition.
