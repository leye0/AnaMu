# La tonique avant le thème — conservation des attaques d'appui

Exécution Python locale sur `docs/courses/berklee-online/OLART-234/la-tonique-avant-le-theme.mid`, blob Git vérifié `9598f9b54f52eae747458f73d9dd42b7ad0fc229`. 244 attaques, PPQ 480, 4/4. Lecture mido, appariement sans ambiguïté, marqueurs non utilisés. Modules exécutés : `formal_relations.py` (`8b465771b6f23f9690e5183139491a676e118033`), `formal_observations.py` (`e5840db7f87091c689e56eaa0a6b83b0a32d4d25`), `figuration_relations.py` (`e5cbbac5b97a6ee1c8ee18ee41a1e83e42182412`) et `figuration_observations.py` (`866954d2eed82f0c024538371148c1d9184424cd`).

Quatre comparaisons calculées sur la grille de noires :

| Premier passage (ticks) | Second passage (ticks) | Appuis communs | Attaques intercalaires |
|---|---|---:|---:|
| 0–13440 | 19200–32640 | 83 | 4 → 12 |
| 7680–11520 | 13440–17280 | 25 | 2 → 10 |
| 13440–17280 | 32640–36480 | 25 | 10 → 2 |
| 26880–30720 | 32640–36480 | 25 | 10 → 2 |

Les huit attaques supplémentaires apparaissent sur deux mesures, aux offsets relatifs 432, 864, 1248, 1728 ticks de chacune. Leurs hauteurs MIDI respectives sont 78, 77, 75, 79 puis 77, 76, 74, 76. Dans les quatre comparaisons, les vélocités des attaques d'appui sont égales, mais les durées ne sont pas toutes égales. La fenêtre de sept mesures conserve le contexte commun des deux versions; les fenêtres de deux mesures isolent le contraste effectif. Ce ne sont pas des segments de phrase établis.

L'opération porte sur les profils polyphoniques de la partition source, non une mélodie séparée. Elle peut vérifier une intention compositionnelle d'enrichissement sans déplacer certaines attaques. Les fonctions d'ornement, la hiérarchie et le retour tonal nécessitent des interprétations supplémentaires. Exécution ciblée, pas de CLI intégrale ni de suite de tests.
