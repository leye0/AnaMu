# Découverte autonome de motifs et familles imbriquées

Itération D03 du 2 décembre 2026, base `958a8e084da31e2af9237d377ab31bdade25c6f8`. Sources : MUCO-242 Q2 (économie des moyens), MUTH-304 (fragments internes et variantes notées). Aucun modèle fourni au nouveau moteur.

## Mécanisme

`motif_discovery.py` indexe chaque fenêtre monophonique admissible de 4 à 32 attaques (paramètres modifiables), sans frontière de mesure. Les intervalles signés sont canonicalisés sous inversion; les rapports entiers réduits entre attaques sont une seconde composante obligatoire. Le noyau affine existant vérifie chaque membre. Deux fenêtres disjointes en événements sont exigées; toutes les occurrences, même chevauchantes, restent ensuite visibles. Les témoins disjoints sont choisis par fin croissante pour les fenêtres de même longueur dans une run. Cela mesure un support en événements, pas une indépendance statistique. Chaque membre conserve l'axe de hauteur, le signe, le décalage, l'échelle temporelle, les résidus chromatiques, les dates extrêmes, les identifiants et l'accord des gates séparément.

Les relations parent/enfant n'utilisent que des sous-fenêtres immédiates, à la même position dans chaque occurrence du parent. Une famille est non fermée lorsqu'une extension recensée explique exactement toutes ses occurrences; elle reste accessible. Une famille fermée peut être une fenêtre quelconque, non un thème; les familles à la borne maximale sont dénombrées. Les comptes de fenêtres de même rythme seul ou de même contour seul (non constantes, même longueur, même input) sont des contrastes descriptifs, pas une probabilité de coïncidence, ni une mesure perceptive. Les signatures chromatiques et diatoniques sont indépendantes; leur comparaison repose uniquement sur les mêmes identifiants écrits. Des graphies différentes peuvent séparer une famille chromatique en plusieurs familles génériques. Aucun regroupement transitif de ressemblances approximatives.

Le parcours MIDI `analyse --midi-profile gm1` utilise `motif_family_context` (pistes/canaux monophoniques; silences étendus selon la règle existante; pairing ambigu bloqué). Le nouveau parcours :

```sh
python -m anamu_analysis score-motifs /chemin/wtc1f01.krn --min-attacks 4 --max-attacks 32
```

utilise `analyse_score_motifs` et le lecteur kern existant, conserve l'axe chromatique et l'axe diatonique séparés, sans référence ni tonalité donnée. Accords barrières; aucun chemin de voix inféré. Les budgets par axe (60000 fenêtres, 8000 familles, 30000 appartenances, 16000 liens) bloquent explicitement la recherche, sans publier un relevé partiel comme complet.

## Exécution notée sans modèle imposé

Partitions Humdrum externes déjà référencées dans MUTH-304, octets Git vérifiés : BWV 846 `3070752d4acc73f654f21e44ce11b4c9831e07b9`, BWV 855 `6ec5b778119d4689cde852dd43cfe7bbccb39fa6`. Exécution Python réelle de `analyse_score_motifs`, JSON strict sérialisé. Fichiers locaux de la route et du lecteur identiques aux blobs publiés : `motif_discovery.py` d9b32e38fb36db2c53af88082f39588b13bfe57a, `score_motifs.py` 4f3bc4498a55dc415a8f59ae7ae7898c66279878, `kern_io.py` f193f45e23c770fdfbed1cd486b12b5447a417c1. Primitives affines du module `melodic_relations.py` reprises textuellement et fichier intégral ensuite vérifié (00dd0e35bd61ec9d2bd28169dfb6b12569c0bf35). CLI entière, moteur MIDI complet et compilation de l'ensemble du registre non exécutés (pas de clone réseau); aucune suite de tests, nouvelle musique ou changement de CI.

| Œuvre | Axe | Attaques isolées | Fenêtres | Familles | Fermées | Liens d'inclusion | Familles de 32 attaques |
|---|---|---:|---:|---:|---:|---:|---:|
| BWV 846 | chromatique | 732 | 19256 | 375 | 90 | 636 | 0 |
| BWV 846 | diatonique | 732 | 19256 | 395 | 104 | 676 | 0 |
| BWV 855 | chromatique | 810 | 22504 | 4575 | 232 | 8936 | 144 |
| BWV 855 | diatonique | 810 | 22504 | 5252 | 268 | 10350 | 183 |

**BWV 846.** Après découverte, recherche des familles qui contiennent la première occurrence du sujet connu (14 attaques) uniquement pour évaluer le résultat. Une famille chromatique fermée rassemble 15 occurrences; la famille diatonique correspondante, 21. Comparaison par (voix, tick) au relevé local de 22 entrées complètes utilisant le modèle explicite et l'allongement initial : intersections 15 et 21, aucun nouveau départ dans ces deux familles, seul manque diatonique à la basse au tick 31680. Six occurrences de la famille générique ont des résidus chromatiques. Le rythme seul donne 21 fenêtres admissibles, le contour seul 22; cela ne suffit pas à distinguer toutes les transformations. Une famille de 22 attaques, avec trois témoins aux ticks 240, 8880 et 45360, rappelle qu'une extension peut être aussi récurrente que le sujet et n'est pas automatiquement son étendue exacte.

**BWV 855.** La famille chromatique contenant les 25 attaques initiales du sujet ne comporte que trois occurrences, non fermée; la famille diatonique correspondante comporte huit occurrences, fermée. Comparaison après découverte au relevé local de huit entrées utilisant le sujet et la réponse : 8/8 mêmes départs, zéro départ ajouté dans cette famille, pas une validation exhaustive des 5252 familles. Cinq occurrences comportent des résidus chromatiques. Le rythme seul est retrouvé dans 144 fenêtres de 25 attaques, le contour dans huit. Les 183 familles diatoniques à 32 attaques sont censurées par le plafond de recherche. Les nombreuses sous-familles liées ne constituent pas autant d'idées musicales indépendantes. 4576 liens d'appartenance chromatique/diatonique ont été obtenus; dans BWV 846, 375. Les rapports JSON complets font environ 3,2 et 29,8 Mo; la représentation est exploitable par index mais le coût de sérialisation et l'affichage restent à améliorer.

Ces vérifications ne fournissent pas un classement automatique du sujet : celui-ci est retrouvé au sein de toutes les familles candidates. Le rapprochement postérieur avec les départs du relevé local ne constitue pas une annotation indépendante de toutes les familles. En particulier, le mécanisme strict ne traite pas l'allongement isolé de tête du sujet à la basse de BWV 846.

## Exécutions MIDI contrastées

Lecture mido et conversion locale des événements de trois MIDI existants, empreintes Git vérifiées; route MIDI native non exécutée. Même noyau, sans modèle. Les lignes non monophoniques et les percussions GM sont exclues.

| Exemple | Blob | Attaques éligibles | Familles (min. 4) | Fermées |
|---|---|---:|---:|---:|
| CM-221 | 7c0df1958e99a1fc888e1013e26c273e2545057f | 14 | 0 | 0 |
| MUCO-242 | d5fc583485675ca0bf23499b830d9782dbc78ce3 | 46 | 17 | 3 |
| OCOMP-485 | 3bc14a95fc7103f59aeabdbbd6d437f3cde5306a | 0 (144 percussions) | 0 | 0 |

Dans CM-221, le minimum de trois attaques révèle exactement une famille de trois occurrences, avec compression et retour. À quatre attaques, son absence est attendue : la fenêtre exclut le petit motif. MUCO-242 révèle une famille fermée de quatre notes dans les trois mesures initiales et une famille fermée de huit notes dans les trois occurrences densifiées. Leur parenté interne ne découle pas encore de l'appartenance affine; le mécanisme d'alignement de la PR #46 apporte des preuves complémentaires. À trois attaques, 28 familles et 8 fermées, dont des sous-cellules banales : pas d'inférence de saillance. OCOMP-485 reste le contre-cas percussif.

## Suite

Enrichir la découverte par des relations de variation hors famille stricte (têtes allongées, graphies, insertions et suppressions), puis relier les familles à la densité, aux entrées et au contexte harmonique. Réduire la duplication de représentation et confronter la spécificité à un corpus plus large. Les sujets M21/M22 avancent, mais la segmentation libre et la hiérarchie fonctionnelle ne sont pas résolues. Aucun générateur de musique de production.
