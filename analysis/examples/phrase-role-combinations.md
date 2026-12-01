# Sentence, période et hybride — MUTH-151

Exécution Python locale sur `docs/courses/mcgill/MUTH-151/sentence-periode-hybride.mid` (1468 octets, blob Git recalculé `66e784dee30a2c8fccaf8f9f77aa68d1af5c6b38`). 148 attaques appariées sans ambiguïté, 480 PPQ, 24 mesures de 2/4, fin tick 23040. Les marqueurs ne sont pas utilisés. Le lecteur mido local reconstruit les tranches de touches et les lignes monophoniques; le module `phrase_relations.py` (blob `ef8544a3f2fe47d2d8ac39c52d10a93cc7b3c701`) est exécuté avec les modules `cadential_relations.py` (`7b8d4c01db93429fbed205b5ee855c97d55bae18`) et `tonal_relations.py` (`f99888075650a9aa9d9e760e38e0d439aebfa4eb`), dont les empreintes locales correspondent à GitHub. La gamme majeure est fournie explicitement, comme dans SCALES. Pas de checkout intégral ni d'exécution de la CLI.

Trois arrivées finales satisfont les critères conditionnels du noyau cadentiel aux ticks 6720, 14400, 22080. Elles ancrent trois fenêtres, sans utiliser les noms des versions.

| Fenêtre | Appui médian | Répétition initiale | Retour complet à mi-parcours | Fragment séquencé | Combinaison compatible |
|---|---|---|---|---|---|
| 0–7680 | C, touches 48/55/64/72 | oui | non | oui | sentence |
| 7680–15360 | G, touches 43/55/59/74 | non | oui | non | période |
| 15360–23040 | G, touches 43/55/59/74 | non | non | oui | hybride antécédent–continuation |

Les fragments de A et C comptent trois attaques contre sept dans l'idée entière : do5–ré5–mi5 puis ré5–mi5–fa5. Le déplacement est d'un degré diatonique et non une transposition chromatique constante; les dates relatives et durées des deux fragments sont identiques, mais la dernière durée du fragment diffère du préfixe de l'idée entière. Les identifiants des attaques, appuis et arrivées sont conservés. Les trois arrivées finales ont les touches 48/55/64/72.

Ce résultat ne certifie pas une analyse de phrase de la musique classique : la dominante médiane ne prouve pas une demi-cadence. Le gabarit métrique et l'arrivée finale sont des contraintes de recherche. Les versions du comparateur sont pédagogiques et non des transcriptions de Beethoven, Haydn ou Mozart. L'opérateur de comparaison chromatique/diatonique et les indices de fragmentation peuvent servir à évaluer une future réalisation compositionnelle. Aucune génération, suite de tests ou CI modifiée.

Le module a ensuite été réexécuté avec le blob `a43bc3bf15fbd0363cca2c7fd6ff9ded0a029f96` : l'appui médian de tonique doit aussi correspondre au mode de référence, et l'ordre des modes candidats est déterministe. Les trois résultats du tableau restent inchangés.
