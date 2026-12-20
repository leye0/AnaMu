# Motifs — fragments internes, noyaux partagés et organisation imitative

Itération du 2 décembre 2026. Base `80c385919f63970340d3b102517b3a555574e2be`.

## Apprentissages et opération

MUTH-304, « Améliorer la récupération — chercher aussi à l'intérieur du sujet », « Approfondissement fonctionnel — ce que le fragment fait à la suite » et « Vérification hors échantillon — le seuil des trois quarts dans BWV 850 et BWV 855 » : une tête, un fragment intérieur et une queue n'impliquent pas une nouvelle entrée complète; leur relation aux autres voix et aux arrivées peut changer. Le mécanisme réutilise `interval_signature`, `affine_parameters`, `matches_note` et `compare_realizations` : indexer toutes les sous-fenêtres du modèle, étendre sous une seule transformation affine de hauteur et de temps, conserver les limites réellement reconnues. Pas d'inférence de segmentation ni de causalité.

Les correspondances intégrales sont comptées séparément. Un fragment dont les identifiants sont tous inclus dans une entrée complète de la même partie n'est pas une occurrence autonome de ce relevé. Les autres recouvrements sont exposés. Les étendues concurrentes au même départ sont groupées. Deux réalisations disjointes en identifiants peuvent partager une portion du même modèle, avec composition des paramètres de transposition/inversion et de durée; le lien conserve le noyau, les notes et les dates correspondantes. Il ne suppose pas que le second fragment provient historiquement du premier.

Intégration au parcours `score-entries --thematic-variants` : `motif.notated_fragment_lineage`, sans modifier le relevé intégral, l'analyse d'architecture ou les arrivées. Les limites de recherche (six attaques, deux noires entre première et dernière attaque de référence, budgets) restent explicites. Les gates sont évaluées indépendamment des dates d'attaque. Une diminution peut produire une réalisation plus courte que la durée minimale du modèle.

## Exécution musicale ciblée

Les deux partitions Humdrum de David Huron/Craig Sapp sont les sources symboliques externes déjà explicitement référencées dans la fiche MUTH-304, et non des œuvres nouvelles ou des fichiers ajoutés au dépôt. Octets récupérés par le connecteur GitHub et empreintes de blob vérifiées localement avant décodage.

| Œuvre | Blob Git Humdrum | Attaques monophoniques | Entrées complètes fournies | Départs de fragments | Étendues | Liens de noyau partagé |
|---|---|---:|---:|---:|---:|---:|
| [BWV 846](https://github.com/humdrum-tools/bach-wtc-fugues/blob/master/kern/wtc1f01.krn) | `3070752d4acc73f654f21e44ce11b4c9831e07b9` | 732 | 22 | 2 | 2 | 1 |
| [BWV 855](https://github.com/humdrum-tools/bach-wtc-fugues/blob/master/kern/wtc1f10.krn) | `6ec5b778119d4689cde852dd43cfe7bbccb39fa6` | 810 | 8 | 3 | 4 | 1 |

Exécution Python réelle du module `fragment_lineage.py` (blob `028c157d79ece963b1c8a2ab4300243fa14dc1b8`) sur les 1542 attaques monophoniques. Le clone réseau et le parcours CLI complet sont indisponibles dans cet environnement. Les événements ont été convertis localement depuis les partitions (liaisons réunies, lecture sic, accords barrières, horloges de voix et barres vérifiées). Le relevé d'entrées fourni au mécanisme est une comparaison locale des modèles complets sur les axes chromatique et diatonique, avec l'allongement initial permis sous les conditions écrites; ce n'est pas l'exécution de `scan_grouped_entries`. Les quatre primitives mélodiques reprises sont identiques au code lu. Les trois fichiers tonals `cadential_relations.py`, `tonal_relations.py` et `score_tonal_context.py` ont été exécutés localement avec blobs identiques à la base (respectivement `7b8d4c01db93429fbed205b5ee855c97d55bae18`, `f99888075650a9aa9d9e760e38e0d439aebfa4eb`, `5a55c34444a5a4cea4fdeab556b8f3cd2357ca0e`). Le lien aux arrivées a été effectivement calculé. Aucun test unitaire ni nouvelle pièce.

### BWV 846 : fragments pendant la poursuite des entrées

Modèle : `spine:3`, première attaque, 14 notes. PPQ 480, 4/4. Deux étendues hors entrée complète : `spine:2` ticks 25680–28080 (m.14, temps 2 et demi; notes 1 à 10 du modèle), puis `spine:4` ticks 28080–29520 (m.15, temps 3 et demi; notes 1 à 7). Leur noyau commun de sept notes est transposé d'une octave vers l'aigu, sans changement d'échelle temporelle, à 2400 ticks (cinq noires) de distance. Les deux fragments sont contemporains d'autres entrées complètes (respectivement deux et une). Une prochaine entrée complète commence au tick 29520; une arrivée candidate en do est relevée au tick 30720. Aucun fragment ne contient cette arrivée. Il serait erroné de qualifier automatiquement ce passage d'épisode sans sujet, ou de conclure à une cadence formelle sur la seule arrivée.

### BWV 855 : transformer le rappel en matériau de terminaison

Modèles : `spine:2` et `spine:1`, premières 25 attaques de chaque partie. PPQ 480, 3/4. Dernière entrée complète terminée au tick 47760; aucune autre ensuite. Trois départs distincts :

- Soprano, m.39, tick 54720 : tête de 13 notes (offsets 0–13 demi-ouverts), durée 1560 ticks.
- Basse, m.40, temps 1 et 3/4, tick 56520 : fragment intérieur de 10 notes (offsets 3–13), jusqu'au tick 57840. Le noyau commun avec la tête supérieure est déplacé de douze demi-tons vers le grave, avec un délai de 1440 ticks entre les débuts correspondants. Les deux fragments ne se chevauchent pas; la réponse n'est pas un sujet complet, ni une strette complète.
- Soprano, m.41, temps 1 et 3/4, tick 57960 : deux étendues de queue (9 notes du sujet ou 10 de la réponse), jusqu'aux ticks 59040 ou 59100. Un même départ, pas deux nouveaux fragments indépendants.

Le lien tête/intérieur est fondé sur dix positions du modèle, mais la queue reprend une partie disjointe : aucun lien de noyau commun n'est créé avec elle. La continuité de la terminaison reste une question formelle. Ce résultat s'accorde avec la distinction documentée entre rappel et retour intégral. Les sonorités à deux voix ne satisfont aucune des formes d'arrivée détectées par le noyau cadentiel actuel : **zéro arrivée candidate, et non absence de cadence réelle**. Le passage de clôture décrit dans la fiche ne peut donc pas être automatiquement validé harmoniquement par cette route.

## Sensibilité

Avec cinq attaques et 720 ticks de référence au lieu de six et 960, BWV 846 passe de deux à quatre départs, dont une correspondance à échelle temporelle non unitaire; elle n'est pas validée comme fragment musical par une annotation externe. BWV 855 reste à trois départs. Avec sept attaques et 960 ticks, les deux relevés ne changent pas. Le seuil ne constitue pas une définition de l'identité motivique; aucun taux de rappel exhaustif n'est annoncé.

Prochaine direction : examiner la réécriture diatonique des fragments (en réutilisant les variantes notées existantes), la spécificité du matériau et les parcours de cadence à effectif réduit avec les agents concernés. La recherche libre de modèles et l'interprétation perceptive restent ouvertes.
