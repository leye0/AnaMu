# Élaboration chromatique et retours englobants — 2 décembre 2026, extension chantier 37

## Connaissance et opération

Les lectures de MUTH-251 sur les diminués ornementaux et la hiérarchie locale/globale sont complémentaires : la même collection diminuée ne possède pas nécessairement la même fonction dans deux parcours. Le retour plus large à une tonique ne décide pas de l'interprétation de chaque événement intérieur.

Le noyau `ornamental_harmony.py` rapproche les sorties existantes par l'indice de tranche. La collection commune, les lignes stables et l'identité des événements restent distinctes. Les lectures concurrentes, les destinations immédiates et différées et les retours englobants sont conservés ensemble. L'adaptateur ne remplace ni les mécanismes existants ni leurs limites, et ne compte pas plusieurs fois une preuve comme indépendante. `ornamental_function_and_structural_rank` reste `not_established` pour toutes les familles.

### Extension aux triades augmentées et à la sixte allemande énharmonique

La boucle, auparavant limitée à `diminished_relations`, compare désormais, sur les mêmes fenêtres de trois tranches contiguës :

- les lectures de sensible diminuée (comportement historique inchangé, y compris `common_tone_diminished_neighbor_candidate`) ;
- les trois racines de la triade augmentée réutilisées de `augmented_triad_context` (`harmonic_geometry.py`, inchangé) : destinations immédiates (collection distincte suivante) et différées (collection distincte suivante+1) séparées par racine, sans promotion silencieuse d'une racine ; une triade augmentée ouvrant le segment (MUTH-251/exemple.mid) est fenêtrée sur son groupe, le groupe étant alors la première des trois tranches ;
- les lectures `german_sixth_preparation_candidate` puis `enharmonic_dominant_seventh_reading` réutilisées de `augmented_sixth_relations` (inchangé) : les deux lectures énharmoniques restent côte à côte sur les mêmes touches, avec compatibilités 6/4, dominante suivante et dominante différée pour la lecture allemande, et cible immédiate propre pour la lecture V7 énharmonique.

Un littéral générique `exact_neighbor_motif` a été extrait dans `chromatic_relations.py` (retour exact des lignes, tenue + mouvement ≤2 demi-tons, collection médiane distincte) et réutilisé par `diminished_relations` ; le candidat historique diminué en dérive sans changement de contenu. Pour chaque famille, la présence ou l'absence explicite du motif exact est exposée (`exact_neighbor_motif.by_family`), ainsi que les classes communes aux trois tranches et les retours englobants ; un motif présent n'est jamais promu en fonction ornementale.

## Exécution

CLI intégrale `PYTHONPATH=analysis python3 -m anamu_analysis analyse <midi> --midi-profile gm1 --out <tmp>/…` (sorties sous `/mnt/new-home/leon-linux/home/leon/projects/devagent/data/tmp/t29/`, non versionnées), inspection de `report.json` :

| Entrée | Fenêtre lue | Familles exposées | Motif exact | Retours englobants |
|---|---|---|---|---|
| MUTH-251/diminue-ornement-ou-dominante.mid, A (1920–7680) | milieu diminué | diminished_seventh | présent (ligne stable do, trois voisines) | do, 0–15360 |
| MUTH-251/diminue-ornement-ou-dominante.mid, B (19200–24960) | milieu diminué | diminished_seventh | absent | do, 17280–32640 |
| MUTH-251/exemple.mid (0–1920 augmenté ; 1920–3840 diminué) | augmenté ouvrant, puis diminué | augmented_triad (racines 0, 4, 8) ; diminished_seventh | absent dans les deux fenêtres | aucun relevé |
| UdeM MTE-1221/meme-touche-fa-diese-sol-bemol.mid, deux segments (7680–9600 et 24960–26880) | milieu Ger+6/V7 | german_sixth_enharmonic | absent explicite dans les deux segments | aucun relevé |
| UdeM MUS-2328/l-accent-arrive-trop-tot.mid (52800–52932) | milieu augmenté | augmented_triad (racines 0, 4, 8) | absent explicite | aucun relevé |

Sur MUTH-251/exemple.mid, la lecture C (racine 0) garde sa destination différée `augmented_fifth_down` vers do majeur après la collection diminuée intermédiaire, sans destination immédiate ; les racines 4 et 8 restent sans arrivée observée. Sur MTE-1221, le premier segment expose la convergence allemande (sixte abaissée → sol, quarte haussée → sol, 6/4 compatible, dominante différée compatible) aux côtés de la lecture V7 énharmonique sans cible observée ; le second segment conserve la même coexistence énharmonique sans convergence établie. Dans A, la basse do (MIDI 48) reste à la même hauteur avec les événements source 7, 9, 11 distincts : réattaques, non note tenue. Dans B, le même diminué reçoit la destination sol immédiate sans retour local exact. Les deux variantes conservent le retour plus large vers do par dominante. `ornamental_function_and_structural_rank` vaut `not_established` dans toutes les lignes produites.

Vérification de non-régression historique : sur MUTH-251/diminue-ornement-ou-dominante.mid, les champs historiques (`neighbor_evidence`, `immediate_target_evidence`, `diminished_readings`, `common_pitch_classes_all_three`, `stable_registered_lines`, `enclosing_returns`, `local_evidence_pattern`) sont identiques avant/après extension (937 observations, dont 4 `chromatic_context`, inchangés en nombre).

Les autres accords chromatiques ornementaux, les textures sans correspondance de voix, les graphies et la hiérarchie structurelle confirmée demeurent ouverts. Aucune suite de tests.
