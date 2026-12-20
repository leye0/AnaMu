# C04 — Convergence des contraintes de première espèce

La convention est choisie par l'appelant, non attribuée à une école. OCOMP-250 leçon 1, CP-210 apprentissage 2/Q3 et MTE-1110 (contraste 2:1) soutiennent la séparation des grilles, consonances, trajectoires et indépendance. Les barèmes complets ne sont pas accessibles. Le profil exécuté est volontairement explicite : ouverture classe 0/7, fermeture 0, ambitus de la voix de contrepoint ≤12 demi-tons, saut ≤7, récupération en sens opposé par pas conjoint après tout saut ≥5, fins simultanées, notes contiguës, pas d'unisson intérieur, clausula terminale et cinq contraintes de C02 (quintes et octaves répétées exactes, changement composé parfait, arrivée directe avec saut supérieur, croisement strict). Ces seuils ne sont pas présentés comme des lois historiques.

Le noyau species_convention.py réutilise first_species, pair_motion, motion_context et clausula_geometry. Chaque critère garde son statut et les IDs des notes; la durée des silences entre mouvements n'est pas perdue. La convention de mouvement écrit emploie la graphie, non une supposition chromatique. Une clôture en classe 0 peut échouer à la clausula; la géométrie terminale ne prouve pas une cadence formelle. Les contraintes mélodiques s'appliquent à la voix de contrepoint, pas au cantus imposé. La même opération peut évaluer des réalisations proposées. Le rapport écrit offre evaluate_written_species_convention.

## Exécution réelle

Module Python exact exécuté puis publié, blob ec3650bd27c7443cd2cfc8a05c3e2344870f1da5. Adaptateur local mido, primitives communes recopiées, first_species.py exact (ea4076795df0ef4b1eb79257157b5e533aef72c7). Les quatre MIDI de first-species-execution.md ont été vérifiés par empreinte Git; mêmes six paires (72 attaques). Aucun nouveau morceau ni suite de tests.

| Réalisation | Paires | Critères contredits | Indéterminés |
| --- | --- | ---: | ---: |
| CP-210 | 0/1 | 48 | 3 |
| MUTH-202 | 0/1 | 3 | 3 |
| MTE-1110 | 0/1 | 5 | 3 |
| MUTH-150 | 3/0 | 4 | 0 |
| MUTH-150 | 3/1 | 1 | 0 |
| MUTH-150 | 3/2 | 2 | 0 |

Les chiffres dénombrent des contrôles, pas des fautes indépendantes. CP-210 a des gates séparées (26 interruptions individuelles, 12 relâchements non égaux), à ne pas interpréter comme une faute de notation. MTE-1110 est bien 2:1; ses 4 relâchements inégaux sont attendus. MUTH-150 3/1, pourtant consonante et aux extrémités parfaites, échoue au contrôle terminal : la basse descend de 7 demi-tons, le dessus monte d'un demi-ton, donc pas une clausula conjointe. Cela illustre le gain de la convergence des mécanismes. Aucun jugement sur la qualité musicale de ces exemples.

Deux extraits écrits réels du même corpus déjà référencé, [Josquin, A l'heure](https://github.com/josquin-research-project/jrp-scores/blob/main/Jos/Jos2801-A_lheure.krn), blob 089bcf65cac1e23de27eae958ba1440dbd1ef3e1. Recherche exploratoire via horloges de spines fixes et liaisons; transcriptions locales des notes et graphies, pas lecteur natif. PPQ 480, IDs de source lignes exactes. La référence de cantus est expérimentale, pas une attribution historique. Chaque fenêtre est délimitée explicitement comme passage à évaluer, pas comme composition entière.

| Mesure, lignes, parties (1-based) | Paires successives | Résultat |
| --- | --- | --- |
| 19, 172–174, 3/4, ticks 106560–109440 | (58,70), (60,69), (58,70) | 28 contrôles satisfaits; sixte majeure→octave, −2/+1, profil de clausula demi-ton montant/ton descendant |
| 20, 179–181, 2/4, ticks 112320–115200 | (60,72), (62,70), (60,72) | 28 contrôles satisfaits; sixte mineure→octave, −2/+2, autre géométrie conjointe |

Les deux extraits conservent trois coattaques et fins égales, ambitus restreints, mouvements contraires et consonances écrites. Ils montrent des réalisations locales satisfaisant le profil choisi, non un exercice historique complet de première espèce. Le choix d'extraits positifs n'est pas une mesure de rappel. Les conclusions restent limitées à la paire, y compris si d'autres voix sonnent.

## Clôture du périmètre opérationnel et limites

C04 couvre désormais le cantus désigné, les grilles et durées, les consonances, les mouvements, les critères mélodiques déclarés et la géométrie terminale, avec chemins chromatique et écrit exécutés sur observations réelles. Le clone local reste bloqué par DNS; le parcours complet CLI et le rapport natif n'ont pas été exécutés. Aucun exercice universitaire complet de première espèce attesté n'a été identifié dans le dépôt : cette preuve externe et les conventions détaillées de chaque école restent des extensions, non des résultats acquis. Le palier ne certifie ni la correction historique ni une maîtrise universelle des espèces. Aucun corpus, test ou CI modifié.
