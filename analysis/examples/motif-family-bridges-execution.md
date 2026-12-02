# Passerelles entre familles motiviques strictes : exécution sur partitions et MIDI

## Objectif et contrat

La découverte autonome des familles strictes (PR #55) conserve les invariants affines de hauteur et les proportions exactes des attaques. Une variation peut donc créer une autre famille, voire une occurrence isolée. Le nouveau mécanisme `motif_family_variants.bridge_families` ajoute des relations typées sans changer les appartenances ni prétendre identifier des fonctions thématiques.

- **Modification de tête** : même nombre d'attaques (au moins cinq), hauteur affine exacte sur l'axe choisi, corps temporel proportionnel à partir de la deuxième attaque, première note contiguë à la seconde dans les deux réalisations. Les différences de durée initiale sont explicites. Les occurrences isolées sont admissibles, les chevauchements avec les membres stricts sont conservés.
- **Densification** : deux familles fermées dans le périmètre de recherche, ancrées sur leur première attaque ; les attaques de la famille courte doivent toutes correspondre sous une même transformation affine de hauteur et de temps à une sous-suite de la famille longue. Au moins une insertion interne, rapport de longueurs au plus 2, au moins une paire de membres sans événements partagés. Les insertions internes, extensions finales, alternatives, durées d'appui et résidus chromatiques restent séparés.
- Les familles fermées et leurs premiers représentants constituent le périmètre de ce lot ; les gates ne sont pas invariants de famille. Une autre occurrence peut avoir une articulation différente. Aucun regroupement transitif ni ordre causal n'est déduit.

Les budgets sont indépendants (60000 fenêtres, 60000 vérifications de tête, 100000 paires de familles énumérées, 20000 relations par étape). Un blocage est déclaré et ne devient pas un relevé vide certifié. La comparaison chromatique/diatonique reste indépendante.

## Exécution

Exécution locale de Python avec `analyse_score_motifs`, lecteur kern natif et nouveau noyau ; empreintes Git des sources exécutées :
- `motif_family_variants.py` : `b3ed0de0e1e91236a72652773228279bfa6605c3`.
- `score_motifs.py` : `5f4a9372e16b7dbcada5a9b4abc41e06e2ebae45`.
- BWV 846 : `3070752d4acc73f654f21e44ce11b4c9831e07b9`.
- BWV 855 : `6ec5b778119d4689cde852dd43cfe7bbccb39fa6`.

Mêmes partitions externes vérifiées que dans [la découverte autonome](autonomous-motif-families-execution.md). Aucun sujet fourni au moteur, aucune annotation de départ pendant la recherche. Les familles correspondant au sujet sont sélectionnées après exécution pour évaluation, non par le moteur.

| Partition | Axe | Relations de tête | Paires de familles avec densification |
|---|---|---:|---:|
| BWV 846 | Chromatique | 54 | 1 |
| BWV 846 | Diatonique | 133 | 23 |
| BWV 855 | Chromatique | 1 | 1 |
| BWV 855 | Diatonique | 11 | 4 |

Les quatre recherches se terminent sans blocage. Ces comptes ne sont ni un inventaire de thèmes ni des correspondances indépendantes toutes annotées. Les deux axes peuvent décrire les mêmes événements.

### BWV 846 : l'occurrence jusque-là manquante

La famille diatonique stricte de 14 attaques (index 52 pour ce relevé) compte toujours ses 21 occurrences. La passerelle retrouve un candidat supplémentaire, dans `spine:1`, de 31680 à 34680 ticks : premier intervalle d'attaque de 240 à 480 ticks, première note contiguë, corps à échelle 1, 13 durées de corps exactement conservées. Transposition de -6 degrés, cinq résidus chromatiques non nuls de -1 demi-ton. Aucun identifiant de note partagé avec les membres stricts, aucun autre candidat de tête pour cette famille. Le candidat n'appartient à aucune famille stricte récurrente.

L'union descriptive famille stricte + cette variante atteint donc 22/22 départs du relevé local à références explicites. BWV 855 reste à 8/8 départs sans nouvelle variante de tête de sa famille diatonique de 25 attaques. Total : 30/30 pour les deux familles ciblées après découverte, sans départ supplémentaire dans ces deux familles évaluées. Ce n'est pas une mesure de précision sur toutes les relations découvertes ni la preuve d'une segmentation automatique.

### MUCO-242 : relier deux familles découvertes indépendamment

Exécution ciblée de `discover_families`, `midi_family_runs` et `bridge_families` sur les octets MIDI vérifiés (adaptateur local mido, pistes/canaux monophoniques ; pas le pipeline MIDI complet).

| Étude | Attaques | Familles strictes | Familles fermées | Variantes de tête | Densifications |
|---|---:|---:|---:|---:|---:|
| CM-221 (min. 3 attaques) | 14 | 1 | 1 | 0 | 0 |
| MUCO-242 | 46 | 17 | 3 | 0 | 1 |
| OCOMP-485 (percussions GM1 exclues) | 144 | 0 | 0 | 0 | 0 |

Blobs MIDI : CM-221 `7c0df1958e99a1fc888e1013e26c273e2545057f`, MUCO-242 `d5fc583485675ca0bf23499b830d9782dbc78ce3`, OCOMP-485 `3bc14a95fc7103f59aeabdbbd6d437f3cde5306a`.

MUCO-242 : famille courte index 12 (4 attaques, premier représentant 0–1824 ticks) et longue index 0 (8 attaques, premier représentant 5760–7608 ticks). Appuis indexés à partir de zéro : 0→0, 1→2, 2→4, 3→6. Trois insertions internes (1,3,5), extension finale (7), aucun déplacement chromatique, échelle temporelle 1. Les quatre gates changent : l'invariant d'attaque ne signifie pas conservation de l'articulation. Les représentants constituent une paire disjointe. Une seule alternative selon cette définition.

## Intégration et limites

Le parcours score-motifs publie deux observations indépendantes `notated_family_variation_bridges`, ainsi que les résumés par axe. Les cinq observations des rapports de BWV 846 et 855 sont sérialisables en JSON strict. Le détecteur MIDI `motif_family_context` publie une observation distincte liée au registre. La CLI intégrale, le détecteur MIDI intégré et la compilation complète du registre n'ont pas été exécutés dans cet environnement ; aucun changement de CI ni corpus.

Suites : comparaison de représentants alternatifs pour les gates, substitutions et appuis omis, réécritures rythmiques internes, confrontation avec les fragments et leur contexte. Le contrôle des faux positifs à l'échelle du corpus reste nécessaire, notamment pour les familles très courtes. Aucune composition de production.
