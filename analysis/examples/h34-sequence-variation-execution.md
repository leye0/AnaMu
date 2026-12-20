# Variations internes explicites d'une reproduction de marche — 20 décembre 2026

## Matière et opération

`analysis/anamu_analysis/harmonic_syntax.py` : `sequence_candidates` conserve son chemin chromatique exact historique (transposition chromatique, formes relatives identiques, modèles de 2 à 6 sonorités) et y ajoute, seulement lorsque l'exact échoue, une variante bornée : modèle d'au moins trois sonorités, **tête et queue exactes** (même forme relative, même déplacement chromatique constant `shift`), positions internes pouvant varier. Chaque position interne déviante est énumérée dans `internal_deviations` avec position dans le modèle, bloc, ancrages modèle/reproduction, forme relative attendue vs observée, racine attendue vs observée et écart chiffré (`root_deviation_pc`, en demi-tons modulo 12) ; la base `variation_basis` vaut `anchored_internal_variation`. Les candidates exactes portent `internal_deviations` explicitement vide et `variation_basis = exact_chromatic_transposition`. Le bloc modèle lui-même n'est jamais réécrit pour absorber une déviation. Les blocs d'extension après la première reproduction suivent la même règle par paires (déplacement constant, tête ancrée), avec leurs déviations ajoutées à la même liste ; la suppression du suffixe d'un run plus long à même déplacement s'applique aussi à travers la frontière exacte/variée. La variation systématique de qualité propre au déplacement diatonique reste la candidate séparée `diatonic_sequence_candidates` (chantier 34, tâche marches-diatoniques) et n'est pas dupliquée ici : ce chemin-ci est chromatique, à déplacement constant.

`analysis/anamu_analysis/detectors.py` ajoute la limite correspondante au scope `harmonic_syntax_scope` ; `analysis/knowledge/concepts.json` met à jour définition et limites du concept `harmony.multi_sonority_sequence` (même détecteur `jazz_voicing_context`, aucune nouvelle identité de concept). Aucune modulation, aucun type de marche de Beaudet, aucune identité de voix ne sont établis.

## Exécution locale

Parcours `analysis/validation/h34_sequence_variation_execution.py` (ancrages natifs `harmonic_paths`/`sequence_candidates` sur les onze MIDI du lot harmonic-syntax, SHA Git vérifiés avant exécution ; `jazz_voicing_context` relu sur HR-216 ; deux réalisations originales construites déclarées, ancrages construits en mémoire, jamais présentées comme corpus). Sortie JSON complète : `/mnt/new-home/leon-linux/home/leon/projects/devagent/data/tmp/hr34var/h34_sequence_variation.jsonl` (+ rejeu après stash/pop identique, `status: complete`). Aucune suite de tests, aucune CI, aucun push.

| Fichier | Blob Git | Attaques | Ancrages | Candidates exactes | Candidates variées |
| --- | --- | ---: | ---: | ---: | ---: |
| HR-114 | `eeb3fdb8…` | 46 | 7 | 0 | 0 |
| MTE-12042 | `d9cfd98c…` | 35 | 8 | 0 | 0 |
| CM-212 | `b2101b34…` | 15 | 5 | 0 | 0 |
| MUTH-151 | `01d28b82…` | 26 | 6 | 0 | 0 |
| MTE-12041 | `9d14c403…` | 34 | 8 | 0 | 0 |
| HR-112 | `d4f4ce10…` | 35 | 7 | 0 | 0 |
| MTE-1220 | `01f38833…` | 17 | 4 | 0 | 0 |
| MUTH-150 | `10b92adf…` | 16 | 4 | 0 | 0 |
| HR-212 | `592bfb03…` | 100 | 23 | 0 | 0 |
| OLART-234 | `87448c2e…` | 108 | 22 | 0 | 0 |
| HR-216 | `3355aaf3…` | 45 | 9 | 1 | 1 |

- **HR-216 exact conservé** : E7–A7 (ticks 0, 1920) puis D7–G7 (3840, 5760), modèle de 2 sonorités, déplacement 10 demi-tons, `internal_deviations: []` explicite, lecture simultanée de chaîne de dominantes conservée. Le détecteur natif `jazz_voicing_context` émet le même couple de candidates avec les deux nouveaux champs.
- **Témoin réel varié (HR-216, même entrée)** : modèle G7–Cmaj7–Fmaj7 (ticks 5760, 7680, 9600), reproduction D7–G7–Cmaj7 (11520, 13440, 15360), déplacement +7 demi-tons, tête et queue exactes. Une seule déviation interne, localisée et chiffrée : position 1 du bloc 1, ancrage modèle 4 (tick 7680) → ancrage reproduction 7 (tick 13440), forme attendue `[0,4,7,11]` (septième majeure) vs observée `[0,4,7,10]` (dominante), racine attendue 7 = observée 7 (`root_deviation_pc: 0`, `shape_deviates: true`, `root_deviates: false`). Les blocs exposés gardent le modèle Cmaj7 verbatim : la déviation n'est absorbée ni dans l'identité du modèle ni dans la forme attendue.
- **Réalisations construites déclarées** (ancrages en mémoire, modèle Am7–Fmaj7–Dm7, déplacement +3) : (a) forme seule — tête Cm7 exacte, interne Ab7 là où Abmaj7 `[0,4,7,11]` est attendu (racine 8 conforme, écart 0), queue Fm7 exacte ; (b) forme et racine — interne Eb7 (racine 3) là où Abmaj7 (racine 8) est attendu, `root_deviation_pc: 7`. Dans les deux cas chaque position déviante est énumérée avec attendu vs observé ; le parallélisme construit de dominantes (G7–A♭7–B♭7 seul) ne produit aucune candidate variée.
- **Contre-cas HR-212** : la fin en dominantes parallèles G7–A♭7–B♭7 (ancrages 20–22, ticks 44160, 46080, 48000) n'est **pas** promue reproduction variée — ni exacte plurisonore, d'ailleurs. Raison mécanique, pas absence constatée : la tête ne s'ancre pas (aucun modèle de trois sonorités dont la première reproduirait exactement à déplacement constant ne peut précéder cette fin dans l'entrée), et un parallélisme d'une seule sonorité est hors du contrat de marche depuis l'origine. L'entrée HR-212 entière ne produit aucune candidate (exacte ou variée) sur ce lot.

## Non-régression et limite consignée

Le script historique `h34_catalogue_motifs_execution.py` échoue avec des totaux de formules génériques divergents (51→83 au lieu de 45→63 ; récurrences 21→47 au lieu de 18→33). Le même échec, à l'identique, est reproduit sur l'arbre propre sans les modifications de cette tâche (stash des trois fichiers suivis, réexécution, restauration) : divergence préexistante du lot historique par rapport à l'état fusionné du dépôt, sans rapport avec la variante de marche (qui ne touche ni `FORMULAS`, ni `formula_match`, ni les unités fonctionnelles). Elle est consignée ici comme limite ; elle n'est pas « corrigée » dans cette tâche. `concepts.json` relu par `json.load` : valide.

## Limites

Modèle varié d'au moins trois sonorités : un modèle de deux sonorités entièrement déviant à l'intérieur est impossible par construction (il n'a pas d'intérieur), et deux sonorités qui ne reproduisent pas exactement restent hors contrat — le parallélisme d'une seule sonorité ne devient jamais une marche variée. Le déplacement est constant et chromatique : une reproduction diatonique à qualités variables relève de `diatonic_sequence_candidates`, avec ses propres gardes. La garde cinquième historique s'applique inchangée aux deux voies (symétrie rythmique initiale et formes contrastées ou arête de septième de dominante). Les candidates concurrentes sur les mêmes ancrages ne sont pas des preuves indépendantes. Ni type de marche de Beaudet, ni modulation, ni identité de voix ne sont établis.
