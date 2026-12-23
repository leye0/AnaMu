# Calculer les fournisseurs de la lecture, pas tous les travaux de recherche

Le précédent parcours demandait tous les détecteurs, puis n'utilisait
qu'une petite partie de leurs résultats pour écrire la lecture musicale.
Ce changement porte sur la demande de calcul, pas sur un classement des
cours ou des connaissances musicales en « utiles » et « inutiles ».

## Travail non consommé par la lecture actuelle

| Travail calculé auparavant | Usage dans la lecture actuelle | Traitement |
|---|---|---|
| Familles motiviques autonomes | Exemples localisés de matériau et de retours | Conserver la recherche et ses budgets |
| Réécritures, permutations, transformations par morceaux, graphes de variantes après les familles | Aucun consommateur dans cette lecture | Demander dans l'analyse complète |
| Backbeat écrit et niveaux de pulsation voisins | Rythme, placements et alternatives | Conserver les mêmes opérations |
| Microdécalages, projections de quantification, subdivisions fines, appariements temporels partiels, traductions entre couches | Aucun consommateur dans cette lecture | Demander dans l'analyse complète |
| Sonorités littérales, noyaux présents, réduction métrique, arrivées cadentielles et hiérarchie harmonique | Harmonie et alternatives locales | Conserver les fournisseurs existants |
| Appariements de voix implicites, classifications de voicings jazz, transformations de collections, mémoire de continuations et recherches formelles détaillées | Aucun consommateur direct dans cette lecture | Demander dans l'analyse complète |
| Activité des sources, registres, cycles harmoniques, cellules communes et axes de retour | Arrangement, sections candidates et contrastes | Garder les lecteurs déjà intégrés |

L'absence d'usage désigne le **consommateur actuel**. Une recherche de
voicings, de contrepoint ou de continuités peut être pertinente pour une
question musicale précise ou pour la composition. Aucun opérateur ni
apprentissage n'est supprimé. Lorsqu'une nouvelle lecture utilise un de ces
résultats, ses dépendances de calcul doivent être ajoutées explicitement.

Sur a07, le lecteur ne consommait que les backbeats parmi les 4 295
observations du détecteur rythmique. La recherche des familles seule prend
1,34 s et conserve les 6 858 familles trouvées et leurs alternatives
observées, dans les mêmes budgets et avec les mêmes statuts partiels ; les
recherches supplémentaires ne modifient pas ces familles et ne sont pas
consommées par le lecteur. Le choix n'est fondé ni sur le titre du morceau,
ni sur son genre présumé, ni sur un quota arbitraire de résultats.

## Commandes et contrat

La commande courante produit désormais la lecture JSON et française :

```sh
anamu-analyze analyse-piece morceau.mid --midi-profile gm1
```

Le contrôle avec tous les détecteurs reste possible :

```sh
anamu-analyze analyse-piece morceau.mid --midi-profile gm1 --complete-analysis
anamu-analyze analyse-piece morceau.mid --midi-profile gm1 --format both
```

Les formats explicites `json`, `md` et `both` conservent la demande complète
et les références d'expansion des traits. Une demande de preuves complètes
ou d'expansion sans format explicite conserve aussi le format `both`.
Des modalités supplémentaires sans format explicite conservent également
le format `both`.
L'API analytique et les usages compositionnels existants restent complets
par défaut. Des modalités supplémentaires déclenchent le parcours complet,
sans les ignorer au profit de la lecture MIDI.

Les calculs écartés portent `not_requested` et les concepts associés
`not_requested_by_analysis_scope`, jamais « aucun phénomène trouvé ».
Les deux demandes partielles exposent leurs concepts demandés. La lecture
signale sa portée et l'option complète. Les mêmes relations et règles
musicales sont utilisées par les deux portées.

## Exécutions effectivement examinées

| MIDI | Lecture avec fournisseurs demandés | Pic mémoire | Référence complète |
|---|---:|---:|---:|
| a07 | 6,2982 s | 171 282 432 octets | 52,1929 s, 920 109 056 octets |
| a19 | 7,7500 s | 195 997 696 octets | 89,3111 s avec mesure coûteuse des tailles |

Ce sont les temps du processus borné ; le temps extérieur de la commande
est mesuré séparément dans [le relevé JSON](reading-scope-execution.json).
Le chronométrage extérieur, démarrage du CLI et superviseur compris, donne
6,38 s puis 6,46 s sur a07 et 8,23 s sur a19.
Une œuvre à la fois, mêmes fichiers a07/a19 et limites de production.

Le contenu musical JSON de la lecture est comparé à celui des références
complètes : collections et noms, dates, durées, durées d'appui, motifs,
intervalles, identifiants des notes, hypothèses de sections, lectures en
degrés, axes de retour, backbeats et alternatives restent identiques sur
ces deux œuvres. Seules les métadonnées d'exécution et les références
d'observations renumérotées sont normalisées dans la comparaison.
Le registre de concepts est également examiné dans la portée demandée.

Le contrôle complet est réexécuté après modification pour vérifier le
maintien de l'ancien parcours : 50,4710 s sur a07, avec les mêmes états
d'exécution et le même contenu musical que la référence complète. Dans la
portée lecture, les 1 611 observations d'a07 ont 9 870 références examinées,
toutes valides ; aucun concept différé n'est présenté comme recherché sans
résultat. Les chiffres et empreintes sont dans le
relevé. Aucun test unitaire, d'intégration ou de non-régression créé ou
exécuté : il s'agit de parcours musicaux et d'examen de leurs sorties.

Ces exécutions ne certifient ni les dix secondes sur tous les fichiers
a01–a57, ni une couverture exhaustive de Gemini ou du corpus académique.
Les limites musicales de la lecture précédente subsistent. La sélection
est versionnée et explicitée ; un calcul non demandé n'est pas une preuve
qu'une connaissance ne servira jamais.
