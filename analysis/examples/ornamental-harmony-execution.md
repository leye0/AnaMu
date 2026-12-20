# Élaboration chromatique et retours englobants — 2 décembre 2026

## Connaissance et opération

Les lectures de MUTH-251 sur les diminués ornementaux et la hiérarchie locale/globale sont complémentaires : la même collection diminuée ne possède pas nécessairement la même fonction dans deux parcours. Le retour plus large à une tonique ne décide pas de l'interprétation de chaque événement intérieur.

Le noyau `ornamental_harmony.py` (blob local et publié identique `537bd5e9270b2d9075303d2eab97e2ce5b23dff3`) rapproche les sorties existantes de `diminished_relations`, `local_reductions` et `harmonic_return_spans` par l'indice de tranche. La collection commune, les lignes stables et l'identité des événements restent distinctes. Les quatre lectures de sensible, la preuve de voisinage, les destinations immédiates et les retours englobants sont conservés ensemble. L'adaptateur ne remplace ni les mécanismes existants ni leurs limites, et ne compte pas plusieurs fois une preuve comme indépendante.

## Exécution

Exécution Python/mido locale sur les dix MIDI pédagogiques vérifiés du [rapport de concordance](cadential-anchor-alignment-execution.md), 624 attaques et 211 tranches. Le noyau exécuté est identique au blob publié; `reduction_relations.py` vérifié par empreinte `d0540d5041630029e51284959e1536f1105e91d8` et extraits des autres primitives reproduits localement. Les sorties JSON sont sérialisables. Pas de CLI intégrale : le terminal ne résout toujours pas GitHub. Aucune suite de tests, modification CI ou création musicale.

Trois occurrences pertinentes, dont deux dans le comparateur MUTH-251 :

| MIDI | Fenêtre locale (ticks) | Lecture | Retour englobant |
|---|---|---|---|
| MUTH-251, exemple | 0–5760 | cible do, collection seule, sans mouvement de ligne établi | aucun relevé |
| MUTH-251, diminué, A | 1920–7680 | retour exact des lignes, voisinage autour de do | do, 0–15360 |
| MUTH-251, diminué, B | 19200–24960 | destination sol, collection et sensible ascendante | do, 17280–32640 |

Dans A, la basse do (MIDI 48) reste à la même hauteur, mais les événements source successifs 1, 2 et 3 sont distincts : il s'agit de réattaques et non d'une seule note tenue. Dans B, le même diminué reçoit une destination immédiate en sol sans retour local exact. Les deux variantes conservent un retour plus large vers do par dominante. Cela démontre l'intérêt de maintenir les deux niveaux d'observation, sans conclure que toute sonorité intermédiaire est structurellement subordonnée.

Les huit autres fichiers n'ont pas de septième diminuée dans le contexte local retenu. Le mécanisme reste limité aux tranches contiguës et aux collections diminuées exactes. Les autres accords chromatiques ornementaux, les textures sans correspondance de voix, les graphies et la hiérarchie structurelle confirmée demeurent ouverts.