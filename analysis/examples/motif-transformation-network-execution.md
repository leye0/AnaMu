# Réseau de transformations motiviques — noyaux persistants et témoins chronologiques

Itération D03 du 2 décembre 2026, base `e27a6129e21487302e22fa1bb85e23a4f5de30b0`. Les apprentissages de MUTH-304 (fragments internes et leur fonction dans la suite) et de MUCO-242 (économie des moyens) motivent la comparaison de plusieurs transformations successives, sans imposer de sujet ni d'origine causale.

## Contrat

Les familles strictes et leurs observations antérieures restent inchangées. Le réseau réutilise les relations de tête (corps temporel exact uniquement), de densification (appuis) et de réécriture interne (appuis conjoints exacts). Les occurrences isolées sans famille stricte cible restent accessibles dans les rapports sources, mais ne sont pas des nœuds de ce réseau. Une relation est vérifiée sur le représentant et le membre réellement rapproché, puis normalisée sur les deux représentants. Les relations réciproques portant exactement sur les mêmes positions homologues sont fusionnées en conservant leurs références aux observations sources.

Un chemin de deux sauts doit relier trois familles distinctes. On intersecte les positions homologues au nœud intermédiaire, exige au moins quatre appuis non constants (au moins la moitié des attaques de chaque extrémité), puis compose les deux transformations affines de hauteur et de temps relatif. Le résultat est revérifié directement sur les représentants terminaux. La transformation inverse est autorisée en tant qu'opération descriptive, pas comme une hypothèse historique. L'identité motivique n'est pas transitive.

Pour chaque sens du chemin, un témoin chronologique est recherché parmi les membres réels des trois familles, avec fenêtres entièrement non chevauchantes. Le choix de la fenêtre se terminant le plus tôt à chaque étape permet de vérifier l'existence d'une telle succession ; ce choix n'est ni une préférence musicale ni une délimitation de phrase. La composition est recalculée sur les trois réalisations choisies. Un chemin vérifié peut rester sans témoin chronologique dans les deux sens.

Deux sauts seulement dans ce lot. Budgets : 10000 relations normalisées, 100000 paires adjacentes et 10000 chemins. Les blocages amont et le périmètre sont explicites. Pas de composition des gates, de fonction harmonique ni de classement thématique.

## Exécution native de partition

Les fichiers Humdrum externes déjà référencés dans MUTH-304 ont été vérifiés et analysés par `analyse_score_motifs` (blob `3aefa758f5d8ecfb1dccc631449bd055d9f81077`). Nouveau module exécuté : `28675d7b7f50bbfb0284049152de71e591d1a650`. Lecteur kern `f193f45e23c770fdfbed1cd486b12b5447a417c1`, relations mélodiques `00dd0e35bd61ec9d2bd28169dfb6b12569c0bf35`, découverte `d9b32e38fb36db2c53af88082f39588b13bfe57a`, passerelles `b3ed0de0e1e91236a72652773228279bfa6605c3`, réécritures `0c676503d5d16e7fc1b125cae635d3ffca796b45`. Blobs des partitions : BWV 846 `3070752d4acc73f654f21e44ce11b4c9831e07b9`, BWV 855 `6ec5b778119d4689cde852dd43cfe7bbccb39fa6`. Neuf observations sérialisées en JSON strict par partition (3,60 et 30,24 Mo). Aucun sujet fourni.

| Partition | Axe | Relations normalisées | Paires examinées | Chemins vérifiés | Avec témoin chronologique | Appuis insuffisants |
|---|---|---:|---:|---:|---:|---:|
| BWV 846 | Chromatique | 16 | 12 | 12 | 12 | 0 |
| BWV 846 | Diatonique | 49 | 102 | 79 | 64 | 23 |
| BWV 855 | Chromatique | 18 | 10 | 10 | 10 | 0 |
| BWV 855 | Diatonique | 35 | 26 | 22 | 19 | 4 |
| Total | Deux axes | 118 | 150 | 123 | 105 | 27 |

Aucun blocage. 121 éléments de preuve à cible isolée ont été laissés aux rapports sources (27+63+9+22). Les comptes agrègent des étendues et axes pouvant recouvrir les mêmes notes : ni thèmes indépendants ni précision annotée.

### BWV 846 : inversion et diminution sur quatre appuis

Chemin chromatique familles 300→299→301, quatre positions homologues 1 à 4 (sur cinq attaques). Un témoin successif est trouvé dans trois parties, spans en ticks PPQ 480 : spine:3 [29520,31080], spine:4 [41400,42000], spine:2 [46320,47160]. Composition terminale p'=-p+124, échelle temporelle 1/2, décalage relatif +120 ticks sur les appuis. L'autre sens a également un témoin. Cela démontre une relation descriptive entre réalisations distinctes, pas une direction de composition historique.

### BWV 846 : quinze appuis persistants

Chemin diatonique familles 0→37→23 : quinze positions homologues, dont les quatorze premières puis les offsets 15→14→15. Témoin chronologique dans spine:3, spans [240,4080], [18960,22080], [45360,48360] ; composition terminale de +3 degrés, échelle 1, sans décalage relatif. Le chemin inverse possède aussi un témoin. Les étendues entières ne sont pas déclarées équivalentes.

### BWV 855 : transfert entre parties

Chemin chromatique 4114→4127→4128 : cinq appuis (offsets 0,1,3,4,6), témoin spine:2 [11760,12600], spine:2 [13200,14040], spine:1 [39240,40080]. Composition terminale -17 demi-tons, échelle 1. Le sens inverse est aussi attesté par un autre témoin. L'axe diatonique produit notamment un chemin de sept appuis, familles 4512→4607→4574. Dans les deux cas, le réseau ne transforme pas une succession attestée en preuve de causalité.

## Exécution MIDI ciblée

Mêmes trois fichiers de cours préexistants, octets Git vérifiés, lecture mido et conversion locale aux runs. CM-221 (14 attaques, minimum de découverte 3) : aucune relation normalisée. MUCO-242 (46 attaques) : une relation de densification entre familles de quatre et huit attaques, aucun chemin de deux sauts. OCOMP-485 (144 attaques percussives exclues par GM1) : aucun nœud ni chemin. Aucun cas MIDI positif de deux sauts dans ces études ; le parcours MIDI intégré et la CLI complète n'ont pas été exécutés, ni la compilation globale du registre. Aucune modification des corpus ou de CI.

## Suite

Étendre les chemins à davantage de sauts sous budgets et sans érosion artificielle du noyau, puis confronter la chronologie aux appuis harmoniques, au rythme, à la forme et à la mémoire. Rechercher des témoins positifs hors des fugues de Bach. Aucune génération de production.
