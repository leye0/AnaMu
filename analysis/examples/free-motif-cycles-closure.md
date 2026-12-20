# M11 — Cycles motiviques libres, transformations et phase relative

## Contrat musical partagé

Sources : [OCOMP-485](../../docs/courses/berklee-online/OCOMP-485.md), leçons 6–7 et cas rotation/dérive ; [OCMUS-105](../../docs/courses/berklee-online/OCMUS-105.md) ; [MUCO-242](../../docs/courses/mcgill/MUCO-242.md). Voir [première étude de développement motivique](motif-development-execution.md) et surtout [clôture R20](r20-rhythmic-process-closure.md) : le mécanisme de rotation mesurée, de géométrie conjointe et de trajectoire temporelle est partagé avec D04, non réimplémenté.

La recherche libre ne fixe pas les frontières sur des mesures. Elle examine les phases de départ et tailles de cellules contiguës de 1 à 16 attaques, au moins trois cycles, dans les lignes encodées. Un cycle de hauteur est une hypothèse de rotation ordonnée et de translation sur l'axe chromatique ou écrit. Les rotations symétriques restent concurrentes. Les progressions de phase sont examinées après regroupement des états identiques ; un pas non nul constant exige au moins trois états distincts. Les transpositions successives, les retours de hauteur, les dates d'attaque, la période de début et les gates sont distingués. Une répétition de touche seule n'est pas une mélodie et exige une régularité rythmique pour être retenue comme cellule de plusieurs attaques. Une période finale sans attaque suivante reste censurée.

La période et les écarts de phase restent des observations : trajectoires ordinales conditionnelles à une étendue proposée, au moyen de la primitive de D04, et comparaison de cycles fixes de couches différentes à partir d'un départ commun observé. Les rencontres réelles sont distinguées de l'intervalle de réalignement calculable. Ni interpolation entre attaques ni intention historique ou perceptive ne sont inférées. Les limites de recherche et éventuels blocages sont explicites.

## Preuves exécutées

Les parcours natifs MIDI et partition sont raccordés respectivement à `motif_development_context` et `score_motif_context`. Le script `analysis/validation/m11_free_cycles.py` relit les sources existantes avec contrôle des blobs ; il reconstruit les rotations par énumération indépendante des décalages, les dates relatives et les décalages des départs de couches.

Premier [run 48226659372](https://github.com/leye0/AnaMu/actions/runs/48226659372), checkout 39e1e1b97a90173e6ff5fdb2ae4c93ece7236a1d, deux jobs réussis. Il démontre les nouveaux mécanismes et révèle le manque de discrimination de la recherche pour les touches constantes. Le correctif impose la régularité rythmique dans ce cas et explicite les hypothèses de progression de phase ; [run 48226859714](https://github.com/leye0/AnaMu/actions/runs/48226859714), checkout 32a40f059e9ecf72d93c6a96d5bfffacd2f20cde.

| Source MIDI | Attaques | Séries libres après correction | Cycles reconstruits | Comparaisons de périodes |
|---|---:|---:|---:|---:|
| OCOMP-485 | 144 | 43 | 194 | 0 |
| OCMUS-105, quatre contre trois | 68 | 3 | 68 | 3 |
| OCMUS-105, trois phases 3:2 | 60 | 9 | 108 | 2 |
| MUCO-242 | 46 | 3 | 10 | 0 |
| OCOMP-367, retours décalés | 120 | non exposé par le parcours | — | — |
| OPERC-160, GMD drummer7 | 254 | 5 | 15 | 0 |

Les cinq rapports de cycles libres MIDI disponibles sont observés, sans divergence de reconstruction sur 395 cycles et 5 comparaisons relatives. L'absence du nouveau rapport sur le sixième MIDI ne vaut ni absence de cycles ni démonstration de cette entrée. Les 692 attaques des six entrées ont été lues. Le mécanisme mesuré reste indépendant du rapport libre.

- OCOMP-485 : les huit états de trois cycles, les sept pas de -240 ticks et le retour de phase sont retrouvés par R20 ; les coïncidences évoluent 3,1,0,2,2,0,1,3. La recherche libre ne confond pas cette rotation par paliers avec un déplacement mélodique.
- OCMUS-105 quatre contre trois : périodes 1920/1440, départ commun 11520, pas relatif -480 par paire ordinale et rencontres 11520 puis 17280 (5760 ticks). La période de 480 ticks est également observée. Ce ne sont pas des valeurs de battue perçue.
- OCMUS-105 trois phases : les trois solutions symétriques de chaque état sont conservées par R20 ; les périodes libres de 720 et 480 ticks donnent un pas relatif -240 et des rencontres tous les 1440 ticks pendant le segment commun.
- MUCO-242 : trois séries de translation variable, dont deux à plusieurs hauteurs ; le contre-cas de la cellule à touches [71,71], [74,74], [67,67], [69,69] conserve les deux phases de hauteur indiscernables et ne constitue pas une progression constante.
- GMD : le filtrage réduit 344 hypothèses libres de la première exécution à cinq séries étayées. Cela ne réfute pas les trajectoires locales fluctuantes déjà attestées par R20, ni n'en fait un processus minimaliste intentionnel.

Dans BWV 851, la première exécution native sur partition complète (694 attaques isolées) a trouvé 26 séries chromatiques et 113 écrites. Au soprano, ticks 35880–37320, trois cellules chromatiques de quatre attaques [67,67,69,70], [69,69,71,72], [71,71,73,74] conservent la période 480 et les offsets +0,+2,+4. Sur l'axe écrit, ticks 35640–37680, quatre cellules de quatre attaques donnent +0,+1,+2,+3 degrés, période 480. À l'alto, ticks 49200–54960, huit cellules écrites à période 720 alternent notamment phases 0 et 2 avec des translations différentes : une rotation de l'ordre de hauteur n'est pas une rotation rythmique, et deux phases alternantes ne démontrent pas un pas cyclique unique généralisable.

Les deux jobs du run corrigé sont réussis. Les comptes de BWV 851 sont inchangés : 26 séries chromatiques et 113 diatoniques, respectivement 86 et 528 cycles reconstruits sans divergence. Sur l'axe écrit, 23 séries offrent au moins une hypothèse de pas constant de phase de hauteur sous le contrat décrit. Ces candidats ne sont pas des preuves d'un processus minimaliste dans Bach. Total final : 202 séries, 1 009 cycles et cinq comparaisons relatives reconstruits sur les rapports disponibles, sans divergence observée ; pas une mesure du rappel exhaustif.

## Décision de clôture

M11.a–d sont terminés dans le périmètre des cycles encodés et des correspondances conditionnelles : ostinatos, phases concurrentes, transformations de hauteur, rotation mesurée et retour conjoint, cycles libres et périodes superposées, trajectoires graduelles échantillonnées et contre-cas. R20 fournit en commun les preuves de variation directionnelle sur prises humaines, de ruptures de rotation et de changements de période. Une dérive continue intentionnelle du motif entier entre attaques n'est pas attestée par les entrées disponibles ; les mesures échantillonnées ne prouvent ni cette continuité ni une intention compositionnelle. Cette limite, la sélection perceptive des frontières et la fonction formelle restent explicites ; elles ne deviennent pas de nouvelles conditions de clôture. Les relations sont réutilisables pour contrôler une réalisation musicale proposée sans générateur distinct. Aucun morceau produit, aucun corpus ni workflow CI existant modifié.
