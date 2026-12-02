# Réécritures motiviques internes éparses : preuves d'appuis et lectures concurrentes

Itération D03 du 2 décembre 2026, base `faedf9bad8123ed657f25bb3a304bcabc2eba410`. Sources : MUTH-304 (variantes aux extrémités, inversion et fins modifiées), MUCO-242 (économie de moyens, fonctions contrastées). Le mécanisme prolonge les familles autonomes et les passerelles déjà intégrées sans modifier leurs appartenances.

## Contrat

`compare_sparse` conserve deux attaques extérieures sous une seule transformation affine de hauteur et de temps, puis compare deux hypothèses indépendantes : grille des dates exactes (attaque omise, ajoutée, ou hauteur substituée) et chemin ordinal à nombre d'attaques égal (déplacement temporel, changement de hauteur ou combinaison des deux). Les dates sont comparées par produits croisés entiers et résidus rationnels. Les gates, résidus chromatiques et positions d'appuis restent distincts. Par défaut : deux modifications internes au plus et au moins cinq appuis exacts, représentant au moins trois quarts de la plus longue fenêtre. Ce sont des paramètres de recherche et non des critères d'identité musicale. Les deux hypothèses peuvent expliquer les mêmes notes, sans chronologie d'édition déduite.

`discover_sparse_variants` indexe les fenêtres par nombre d'attaques et intervalle absolu entre extrémités. Les représentants des familles fermées d'au moins six attaques sont confrontés à toutes les fenêtres admissibles, y compris celles ne constituant aucune famille stricte récurrente. Un membre de la famille de référence sans événements partagés avec le candidat est requis ; ce témoin disjoint peut différer du représentant évalué pour les gates. Aucune fusion transitive, attribution de fonction, ou sélection automatique d'un sujet. Budgets indépendants : 60000 fenêtres, 250000 comparaisons, 10000 relations ; un blocage ne signifie pas un résultat vide. Pas de variations aux extrémités dans cette opération.

## Exécution native de partition

Le nouveau parcours `analyse_score_motifs` (empreinte Git `1153951ff0768a02a57c6d70174ea79de2422f38`) a été exécuté sur les deux partitions Humdrum externes déjà référencées dans MUTH-304, empreintes vérifiées : BWV 846 `3070752d4acc73f654f21e44ce11b4c9831e07b9`, BWV 855 `6ec5b778119d4689cde852dd43cfe7bbccb39fa6`. Module `motif_sparse_variants.py` exécuté : `0c676503d5d16e7fc1b125cae635d3ffca796b45`. Primitives de découverte `d9b32e38fb36db2c53af88082f39588b13bfe57a`, passerelles `b3ed0de0e1e91236a72652773228279bfa6605c3`, lecteur kern `f193f45e23c770fdfbed1cd486b12b5447a417c1`, relations mélodiques `00dd0e35bd61ec9d2bd28169dfb6b12569c0bf35`. Sept observations sérialisées en JSON strict par partition, rapports d'environ 3,49 et 30,15 Mo. Aucun sujet n'est communiqué à la découverte.

| Partition | Axe | Comparaisons | Relations candidates | Hypothèses |
|---|---|---:|---:|---:|
| BWV 846 | Chromatique | 12482 | 57 | 57 |
| BWV 846 | Diatonique | 24923 | 116 | 121 |
| BWV 855 | Chromatique | 37228 | 105 | 105 |
| BWV 855 | Diatonique | 71729 | 204 | 204 |
| Total | Deux axes | 146362 | 482 | 487 |

Aucun des quatre parcours bloqué. Les relations ne sont pas toutes annotées et peuvent recouvrir les mêmes événements sous plusieurs axes et étendues. Elles ne représentent ni 482 thèmes distincts ni un taux de précision. Les exemples ci-dessous sont des témoins examinés après la recherche, non des labels utilisés par celle-ci. PPQ 480, offsets de notes indexés à partir de zéro.

### BWV 846 : substitution interne, motif complet candidat

Famille chromatique 41, représentant `spine:3` ticks 240–3000, réponse dans la même partie 18960–21840. Quatorze attaques, transposition +2 demi-tons, échelle temporelle 1. Treize appuis concordent exactement. Au treizième (offset 12), hauteur de référence 65 (fa), hauteur prévue 67 (sol), hauteur écrite 68 (sol dièse), sans écart temporel. Tous les autres appuis et leurs dates concordent. Le résultat décrit un changement interne chromatique et non une altération fonctionnelle inférée. Cette variante peut déjà appartenir à une famille sur l'autre axe ; les appartenances restent indépendantes.

### BWV 846 : deux lectures d'une réécriture rythmique

Famille diatonique 24, représentant `spine:2` 6000–9600, réponse `spine:2` 39600–43440. Seize attaques, transposition +2 degrés, échelle 1. Quinze appuis conjoints. À l'offset 14 : date relative attendue 2880, date réelle 3120 ticks, hauteur générique conforme. La grille relève une omission à 2880 et un ajout à 3120 ; le chemin ordinal relève un déplacement de +240 ticks de cette attaque. Les deux hypothèses sont conservées.

Autre témoin diatonique, famille 273 : `spine:4` 22320–23280 et `spine:3` 29280–31080. Six attaques sous augmentation ×2, cinq appuis exacts. À l'offset 2, le chemin ordinal trouve une substitution de -2 degrés et un retard de 240 ticks ; la grille trouve une omission et un ajout. Cela illustre une transformation combinée sans en inférer une intention.

### BWV 855 : omission interne sans déplacement des appuis restants

Famille diatonique 4531 : `spine:2` 7080–8160 (9 attaques), réponse `spine:1` 22320–23520 (8 attaques, membre de la famille stricte 4697). Transposition -13 degrés, échelle 1. Les huit appuis de la réponse correspondent à huit attaques du représentant. Seule l'attaque à 840 ticks, offset 7, manque ; l'attaque terminale reste à 960 ticks. La comparaison relève une omission relative au modèle, sans conclure que Bach a effectivement supprimé une note au cours d'une révision.

## Contre-cas MIDI

Lecture des trois MIDI préexistants via mido et conversion locale aux runs existantes ; empreintes Git vérifiées : CM-221 `7c0df1958e99a1fc888e1013e26c273e2545057f` (14 attaques), MUCO-242 `d5fc583485675ca0bf23499b830d9782dbc78ce3` (46), OCOMP-485 `3bc14a95fc7103f59aeabdbbd6d437f3cde5306a` (144 percussives exclues par GM1). Aucun résultat de réécriture éparse dans ces trois cas. CM-221 (minimum de découverte 3) n'a pas de famille fermée assez longue pour ce mécanisme, OCOMP-485 non plus. MUCO-242 comporte une famille fermée admissible et 15 comparaisons sans résultat ; la densification de 4 à 8 attaques relève d'une passerelle différente. Ces contre-cas ne valident pas la détection MIDI positive.

Intégration : observations distinctes dans `score_motif_context` et `motif_family_context` avec deux concepts sourcés. La CLI intégrale, le détecteur MIDI natif complet et la compilation globale du registre n'ont pas été exécutés. Les résultats de partition valident le nouveau parcours Python natif. Aucun changement de corpus, génération de musique ou modification de CI.

Suite : comparer des représentants alternatifs pour le rôle des gates et les contextes d'appui, relier les familles par transformations composées vérifiables et confronter les relations candidates à davantage d'annotations indépendantes. Pas de segmentation libre ni d'identité perceptive établie.
