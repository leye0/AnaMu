# Le second thème revient d'abord — ordre et transposition des blocs

Exécution locale Python sur le MIDI original `docs/courses/berklee-online/OLART-234/le-second-theme-revient-dabord.mid`, 2345 octets, empreinte Git recalculée `978d8e74da3dd85096bbc9ed529747dc123125f5`. Lecture mido, appariement des Note On/Off sans avertissement, 258 attaques, PPQ 480, 3/4, fin au tick 40320. Les marqueurs n'ont pas été lus pour la recherche. Modules exécutés : `formal_relations.py` (`8b465771b6f23f9690e5183139491a676e118033`), `formal_observations.py` (`e5840db7f87091c689e56eaa0a6b83b0a32d4d25`), `order_relations.py` (`4ceba5f433344d1df8d28cac7c9cb98a8fb8e861`) et `order_observations.py` (`b5a38af03021b61ea1de8132586a0695fcd1cd3e`). Le lecteur mido local reproduit le contrat d'événements nécessaire, et le fournisseur formel du dépôt est exécuté directement. Pas de CLI intégrale.

Trois passages de huit mesures complètes et 86 attaques chacun, séparés par deux mesures sans attaques. Les comparaisons sont calculées sans frontières de modules fournies.

| Référence | Réponse | Ordre calculé des blocs (numérotés à partir de 1) | Transpositions en ordre de référence |
|---|---|---|---|
| 0–11520 | 14400–25920 | 1, 2 | 0, +5 |
| 0–11520 | 28800–40320 | 2, 3, 1, 4 | 0, 0, +5, +5 |
| 14400–25920 | 28800–40320 | 2, 1, 3 | 0, 0, 0 |

Pour la deuxième comparaison, quatre blocs de deux mesures ont été retrouvés : 21, 21, 26, 18 attaques. Les blocs de la référence 0–2880, 2880–5760, 5760–8640, 8640–11520 correspondent respectivement à 34560–37440, 28800–31680, 31680–34560, 37440–40320. Toutes les correspondances de chaque comparaison conservent les durées de touche et les vélocités. Les deux autres comparaisons fusionnent les blocs adjacents qui gardent une même transposition et un même ordre relatif. Les rôles P, T, S, K sont ceux du document pédagogique, non des étiquettes produites par l'algorithme.

La permutation observée n'est pas une preuve de réexposition. Les passages sont des suites de mesures avec attaques et non des sections inférées; les profils dupliqués ou altérés, les reprises sans mesure vide et les correspondances partielles ne sont pas pris en charge. Le même opérateur peut évaluer la conservation du matériau lors d'une réorganisation en composition. Aucun test ni CI modifiés.
