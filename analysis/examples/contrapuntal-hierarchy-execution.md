# C15 — Réductions linéaires à plusieurs niveaux et lectures concurrentes

## Matière et intelligence commune

[MUTH-528](../../docs/courses/mcgill/MUTH-528.md) Q1/Q2 : distinguer durée, importance, niveaux de structure, prolongation et interprétations graphiques concurrentes ; [CM-211](../../docs/courses/berklee/CM-211.md) Q1/Q3 : appuis fonctionnels et conduite des lignes ; [réductions locales](local-reduction-context.md), [hiérarchies harmoniques H26](harmonic-phrase-hierarchy-execution.md), [C14](voice-support-execution.md) et le graphe de réduction mélodique du domaine motifs.

Le module `contrapuntal_hierarchy.py` réemploie `reduction_graphs` et `reduction_geometry`, les relations de broderie/passage et retours harmoniques existantes. Les arêtes admissibles, identités d'événements, appuis, patients et témoins métriques restent accessibles. Trois politiques conditionnelles : géométrie seule, métrique ou épisode contrapuntique corroborant, et préservation des appuis contextuels (arrivées, clausulae, appuis stationnaires, reprises de cellules, limites de section et d'entrée thématique déclarée). Chaque politique choisit un chemin minimal représentatif, en conservant le nombre exact d'ex aequo et les arêtes admissibles ; cette préférence algorithmique ne certifie pas une interprétation musicologique. Les autres chemins restent reconstructibles par le graphe et les contraintes déclarées.

Un deuxième niveau peut composer les relations du premier niveau dans les politiques géométrique et contextuellement protégée. Une nouvelle relation conserve ses ancres, ses relations enfants et toutes les notes de surface intermédiaires ; elle n'invente ni nouvelle hauteur ni continuité à travers un silence. Les réductions métriques restent au premier niveau en absence d'une nouvelle justification contextuelle. Les notes protégées écartées par les autres politiques apparaissent comme conflits, pas comme fautes. Les lectures globales conservent aussi les notes et accords-barrières des lignes non réductibles. Comparaisons d'inclusion ou non-emboîtement par identités, non par simples nombres d'attaques.

Les retours harmoniques réutilisent le noyau existant sur segments contigus ; les coordonnées locales et globales sont distinctes. Les retours de hauteur monodiques ne sont pas des retours harmoniques polyphoniques. La route de contrepoint écrit et la route d'entrées thématiques partagent les mêmes opérations. Les preuves fournissent des critères de comparaison d'élaborations proposées en composition sans transformer une réduction candidate en prescription.

## Exécution musicale native

[Run 48226499649](https://github.com/leye0/AnaMu/actions/runs/48226499649), job 148039399686, commit 2f2ddf4aac97d13f10082872d4cd6879e20243c8 ; quatre fugues épinglées BWV 846–849, mêmes blobs que C13/C14, et second parcours BWV 846 avec la référence de 14 attaques de spine:3 déjà documentée. Le parcours général [48226499712](https://github.com/leye0/AnaMu/actions/runs/48226499712) est également terminé avec succès ; il ne constitue pas une preuve spécialisée indépendante. Aucun test ni modification de CI existante.

| Fugue | Événements source | Géométrie, conservés | Métrique/contexte, conservés | Appuis préservés, conservés |
| --- | ---: | ---: | ---: | ---: |
| BWV 846 | 733 | 410 | 563 | 463 |
| BWV 847 | 747 | 428 | 582 | 503 |
| BWV 848 | 1414 | 996 | 1213 | 1031 |
| BWV 849 | 1326 | 735 | 942 | 872 |
| Total | 4220 | 2569 | 3300 | 2869 |

17 runs réductibles, 3255 arêtes admissibles, 123 retours locaux dont 111 en contexte polyphonique, 5 retours harmoniques (3 contiennent des réductions locales), 32 arrivées tonales candidates. 85 relations composées au deuxième niveau géométrique, 48 dans la politique avec appuis protégés. La géométrie écarte 337 identités protégées, la métrique/contexte 153, la politique protégée zéro (contrainte déclarée, non preuve indépendante de pertinence). 44 comparaisons de lignes non emboîtées, et les douze comparaisons globales entre politiques sont toutes non emboîtées. Les alternatives ne correspondent donc pas à un simple curseur de quantité de notes.

### Cas examinés

- BWV 846, basse, 42240–42720 : le chemin protégé réduit d'abord l'appoggiature de la ligne 385 entre 384 et 386 (mouvements +4, -2, partenaire ténor constant, épisode 249), puis considère la note 386 comme broderie entre 384 et 387. La relation de deuxième niveau conserve l'appoggiature enfant et les deux notes intérieures de surface ; la cible 387, appui cadentiel, reste. L'accent de l'appoggiature est atypique dans cette lecture et ne disparaît pas.
- BWV 846, basse, 30240–30960 : le voisin 277 entre 276 et 281 est un candidat métriquement faible. Il appartient pourtant à une arrivée tonale candidate. La géométrie seule et la métrique peuvent donc s'opposer à la préservation d'un appui ; la politique protégée le retient.
- BWV 846, 31200–39480 : retour candidat vers sol majeur, deux appuis antérieurs, dominante puis arrivée ; plusieurs retours locaux, dont la broderie sol–la–sol de la basse à 32880–33120 tandis que les autres lignes tiennent. Une autre broderie à 37440–37800 laisse le déplacement d'octave de la basse comme mouvement retenu. Les dépendances locales et l'hypothèse de retour plus large ne sont pas assimilées.
- Dans BWV 846, géométrie et politique métrique retiennent respectivement 50 et 203 identités exclusives. Les deux ne sont pas emboîtées. L'ajout de la référence thématique au parcours protège 44 frontières d'entrée candidates ; la politique protégée conserve 467 événements au lieu de 463, la géométrie reste à 410. Cette différence démontre l'interaction du contexte formel avec la réduction, sans établir une hiérarchie unique du sujet.

## Clôture

C15 satisfait le périmètre opérationnel de réductions linéaires bornées, niveaux composés et alternatives globales confrontées aux appuis harmoniques, cadentiels et formels disponibles. Un graphe schenkerien complet (Urlinie/Ursatz, transferts structurels libres, lecture de la totalité du répertoire et jugement interprétatif) n'est pas certifié. Ces recherches sont des extensions, pas des conditions supplémentaires de clôture.