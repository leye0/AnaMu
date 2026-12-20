# M15 — fragments écrits, noyaux de réécriture et citations partielles

[Exécution native 48080676866](https://github.com/leye0/AnaMu/actions/runs/48080676866), commit 4c70b19bbae59c90e96b6b4e0da0e00bcc97748c ; trois jobs réussis. Script `analysis/validation/m15_fragment_axes.py`. Les trois partitions Humdrum intégrales sont récupérées à la révision 5095752e0503c63663f28f4b8d21a5b6ea081a08, empreintes Git recalculées et comparées aux preuves précédentes.

## Savoir et contrat

[MUTH-304](../../docs/courses/mcgill/MUTH-304.md), sections « Améliorer la récupération », « Approfondissement fonctionnel » et « Vérification hors échantillon » : les trois citations de BWV 855 m.39–42, les deux rappels BWV 846 et la différence entre portion conservée et retour intégral. Voir [première preuve](notated-fragment-lineage-execution.md). La citation est une interprétation documentaire ou musicale, pas un verdict déduit du nombre de notes.

La recherche de fragments contigus conserve séparément l'axe chromatique et l'axe diatonique écrit. Elle réutilise les opérations affines exactes, maximalité, dates rationnelles, durées de touche, exclusion par appartenance des notes aux entrées complètes, groupement des étendues et liens de noyau commun. Les résidus en demi-tons sont conservés pour chaque relation générique. Aucun degré tonal ni graphie n'est inventé. Les liens de noyau portent leur axe et ne sont pas des preuves de filiation causale.

Le parcours natif expose aussi les noyaux propres des réécritures M07/M08 : première à dernière position d'appui, au moins six appuis et deux noires d'étendue de référence par défaut, couverture et budgets du rapport parent. Le noyau conserve tous les événements entre ces appuis, y compris les résidus, par lien à l'observation originale. Les limites externes non étayées restent explicites, et les propositions entièrement incluses dans une entrée complète sont exclues. Une tête, une queue et un fragment intérieur sont distingués. Les échelles multiples n'impliquent aucune interpolation temporelle entre blocs. Contexte : autres entrées contemporaines, recouvrement d'attaque avec entrée complète, arrivées écrites candidates. Aucun nouveau jugement formel, ni causalité ni identité perceptive.

## Résultats

| Œuvre | Attaques isolées | Entrées complètes | Fragments / départs / liens de noyau chromatiques | Fragments / départs / liens de noyau écrits | Noyaux réécrits / alternatives |
|---|---:|---:|---|---|---|
| BWV 846 | 732 | 22 | 2 / 2 / 1 | 3 / 3 / 1 | 883 / 1 858 |
| BWV 851 | 694 | 9 | 4 / 4 / 3 | 19 / 19 / 127 | 1 200 / 2 065 |
| BWV 855 | 810 | 8 | 4 / 3 / 1 | 3 / 3 / 1 | 4 / 7 |

Total 2 236 attaques isolées, 2 087 noyaux propres et 3 930 alternatives liées, dont 3 814 à plusieurs échelles temporelles. Ce sont des possibilités sous les contrats parents, pas autant de fragments thématiques distincts. Vérification par reconstruction des coordonnées des comparaisons, noyaux partagés et couples d'appuis, y compris les égalités affines dans les blocs : 183 comparaisons ou alternatives de liens contigus et 3 930 alternatives de réécriture vérifiées, aucun écart observé. Cette reconstruction ne garantit pas un rappel exhaustif de toutes les citations.

BWV 846 : les deux fragments chromatiques du relevé antérieur, ticks 25680 et 28080, sont retrouvés dans le moteur natif et sur l'axe écrit, avec les deux et une autres entrées complètes contemporaines. L'axe écrit apporte un troisième départ. Un noyau réécrit générique à échelle 2, offsets [5,14), huit appuis, ticks 3480–6720, conserve un candidat d'arrivée et deux entrées d'autres voix.

BWV 851 : une queue écrite aux ticks 11520–13440, offsets [5,12), sept appuis, porte un résidu chromatique +1 sur une position. La tête inverse aux ticks 30480–33240 conserve onze appuis génériques et deux résidus −1. Un noyau intérieur écrit [1,11) aux ticks 29400–33240 conserve dix appuis, des proportions 1 et 1/2, et une position externe non résolue de chaque côté. Les alternatives qui contiennent des événements différents ne sont pas assimilées. Au total 1 985 alternatives à échelles multiples dans cette fugue.

BWV 855 : le moteur natif retrouve les trois citations attestées dans la fiche, départs 54720 (tête 13/25, deux patrons), 56520 (intérieur 10, offsets [3,13)), 57960 (deux étendues chromatiques, dont queue de la réponse [15,25)). Les deux étendues du dernier départ ne sont pas deux nouvelles entrées ; l'axe écrit conserve trois départs et une étendue maximale à ce dernier départ. Le noyau partagé tête/intérieur reste observable ; aucune arrivée détectée sur cette partition à deux voix ne signifie pas absence de cadence. Les huit entrées complètes restent huit.

## Limites et clôture

La recherche segmentée écrite sur BWV 846 et les deux recherches segmentées sur les modèles longs de BWV 855 atteignent le budget déclaré ; les comptes de noyaux de ces œuvres ne couvrent donc pas tous les rapports. Les fragments contigus et la route combinée terminent. BWV 851 démontre les quatre rapports de réécriture complets. La recherche de noyaux propres ne cherche pas indépendamment des parents tous les fragments très brefs ni toutes les sous-références temporellement déformées.

M15.a–d sont clos au regard des apprentissages essentiels documentés : fragments internes, tête/queue, noyaux concurrents, réemploi et citations annotées, intervalles génériques, résidus et réécriture temporelle, contexte et preuve native sur corpus élargi. L'identification perceptive, les citations très brèves, l'attribution historique entre œuvres, la sélection autonome et les optimisations de budgets restent des extensions ou relèvent des sujets transversaux. Une relation structurale ne reçoit jamais automatiquement le statut de citation attestée. Aucun test logiciel ni changement de CI existante.
