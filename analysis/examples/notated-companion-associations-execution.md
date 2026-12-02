# Associations contrapuntiques écrites — BWV 846 (2 décembre 2026)

## Matière et opération
CP-311 Q2 et MUTH-304 Q2 : récurrence de la deuxième ligne, contrôle des
rencontres écrites et distinction d'un contre-sujet de fragments du sujet.
Le noyau réutilise les entrées complètes du parcours noté, les comparateurs
_matching_runs et _reference_fragments de counterpoint_associations, et
written_interval de score_counterpoint. Il ne redétecte pas le sujet.
Il compare les accompagnements de notes entières sur les mêmes dates
relatives aux entrées, par transposition chromatique ou diatonique exacte.
Les accords-barrières et silences étendus scindent les fenêtres; une entrée
dont la réalisation n'est pas explicitement monophonique est exclue et
documentée. Deux occurrences doivent avoir des identifiants distincts.
Les rencontres effectivement coactives sont comparées, sans supposer
l'égalité des durées écrites. La quarte juste reste contextuelle au niveau
de la paire. Les variantes de sujet reconnues par l'autre mécanisme restent
admises, sans les requalifier en transpositions chromatiques strictes.

L'échange local de registre exige l'ordre strict opposé; la qualification
générique à l'octave, dixième ou douzième exige aussi une grille d'intersections
égale et une différence signée de coordonnées diatoniques constante (7, 9, 11
degrés). Le cas diatonique à l'octave avec variation chromatique est séparé
de l'échange à douze demi-tons. Cette géométrie n'est pas la preuve d'une
composition en contrepoint double sur toute la phrase. La qualité écrite et
ses changements restent explicites, sans verdict historique.

Le moteur conserve les notes accompagnatrices couvertes par des fragments
exacts chromatiques ou diatoniques du modèle, et celles qui appartiennent à
une autre entrée complète candidate. Un accompagnement non expliqué par ces
routes n'est pas automatiquement indépendant. Recherche bornée à 64 entrées
et 12000 comparaisons de fenêtres; les résultats peuvent partager des
événements et des passages. Aucun compteur n'est un nombre de contresujets.

## Exécution musicale réelle
Partition externe déjà référencée :
[wtc1f01.krn](https://github.com/humdrum-tools/bach-wtc-fugues/blob/master/kern/wtc1f01.krn).
Blob Git recalculé 3070752d4acc73f654f21e44ce11b4c9831e07b9, 27 mesures,
732 attaques monophoniques et deux notes d'accord-barrière. Le module
Python score_companions.py (blob 0d21cb5705f7996026d11a1f58b04efe09499026)
a été exécuté localement avec les primitives reprises des modules intégrés.
Même adaptateur de lecture kern et comparaison des entrées que le rapport
notated-counterpoint-execution.md : 14 attaques initiales de l'alto comme
référence explicite, 22 entrées complètes et 38 amorces. Aucun départ attendu
fourni. Les 22 entrées complètes sont éligibles. Rapport JSON sérialisé.
Pas de CLI intégrale ni de compilation globale; le clone Git reste bloqué
dans le conteneur. Les résultats ne sont pas validés indépendamment
par un musicologue.

| Mesure | Résultat |
|---|---:|
| Comparaisons de fenêtres | 1385 |
| Associations candidates | 248 |
| Compatibles avec les deux axes | 87 |
| Axe diatonique seul | 132 |
| Axe chromatique seul | 29 |
| Disposition modifiée | 134 |
| Disposition écrite identique | 3 |
| Ordre des registres inversé sans qualification générique | 104 |
| Échange diatonique à l'octave avec variation chromatique | 5 |
| Échange local à la douzième | 2 |
| Échange chromatique strict à l'octave / échange à la dixième | 0 / 0 |
| Sans fragment exact retrouvé dans les deux accompagnements | 40 |
| Sans fragment exact ni note dans une autre entrée complète | 33 |

Parmi ces 33 pistes de contrechant, trois comportent au moins cinq attaques.
Exemple de neuf attaques : soprano, lignes sources 59–71 et 87–97
(événements retenus, non toutes les lignes intermédiaires), entrées d'indices
4 et 6 (indices zéro du rapport), transposition -7 demi-tons, -4 degrés,
1200 ticks communs. Aucun changement de famille d'intervalle sur les
rencontres communes; grilles de rencontres non identiques. Aucune des
neuf attaques de chaque accompagnement ne relève des correspondances de
fragments ou d'entrées complètes du modèle dans ce parcours.

Échanges locaux à la douzième :
- Entrées indices 12 et 17, accompagnements basse puis soprano, trois attaques,
  360 ticks communs, déplacement relatif constant de 11 degrés, différence
  chromatique 18 ou 19 demi-tons. Intervalles signés -10,-14,-16 vers
  +8,+5,+3; la quarte reste contextuelle. Source : lignes 148–151 et 184–187.
- Entrées indices 12 et 56, accompagnements ténor puis soprano, trois
  attaques, 360 ticks communs. Différence relative de 11 degrés et 19
  demi-tons constante; tierces composées -16,-15,-15 vers +3,+4,+4.
  Source : lignes 172–174 et 423–425. Les trois rencontres demeurent
  consonantes selon leurs familles écrites.

Ces deux fragments sont compatibles avec des fragments du sujet : aucun
contre-sujet indépendant renversable entier n'est attesté par eux. Cinq
autres fragments montrent l'inversion générique à l'octave avec variation
chromatique. Le prochain lot doit comparer des contre-sujets documentés
dans d'autres fugues et des échanges de plus grande étendue, vérifier
les dissonances dans la texture et couvrir le cas de la dixième.
Aucun corpus modifié, aucune génération de musique ni suite de tests.
