# AnaMu — objectifs et périmètre courant

## Finalité

Constituer une vaste connaissance musicale issue de plusieurs programmes universitaires complets de composition, cours obligatoires, options et spécialisations pertinentes compris. Elle doit permettre de reconnaître et d'expliquer des choix dans des œuvres existantes, et de composer, critiquer, corriger et transformer à partir de cette même compréhension. Les deux sens avancent ensemble, sans moteur de connaissance indépendant. Voir [goal.md](../goal.md) et [architecture.md](../architecture.md).

Le [référentiel universitaire](university-curriculum.md) définit les sources de savoir. Le [périmètre musical](music-only-scope.md) exclut les cours sans objet musical. L'admissibilité administrative d'une option et sa pertinence musicale sont deux questions distinctes.

## Organisation

1. **Cours et exemples** : fiches par établissement et code dans `docs/courses/`, apprentissages sourcés, procédures d'analyse et d'intégration en composition, MIDI et autres supports dans le dossier du cours.
2. **Site web** : présentation de ces fiches et exemples, construite à partir des données et fichiers du dépôt.
3. **Corpus d'œuvres** : collections indépendantes des exemples pédagogiques, avec provenance et qualité documentées. L'[opéra](../corpus/opera/README.md) et le [catalogue pop/Billboard](../corpus/pop/README.md) sont intégrés. Les fichiers pop acquis sont remis séparément en paquet privé.

## Activité actuelle

Le chantier principal est [l'intégration opérationnelle de toute la matière disponible dans le moteur](../analysis/README.md). Les apprentissages sont étudiés transversalement et les capacités livrées progressivement, avec confrontation aux œuvres. Le référentiel et les preuves documentaires servent cette intégration ; aucun quota ni clôture de fragments ne conditionne le développement. L'approfondissement pédagogique ci-dessous reste complémentaire.

Le premier audit de tous les cours identifiables est terminé. **L'approfondissement des apprentissages dans les fiches existantes** est la tâche pédagogique courante : procédure de reconnaissance dans une œuvre, procédure de réinvestissement en composition, exemple ou contre-exemple et limites du support. Un vrai MIDI original est approprié pour les phénomènes démontrables en notes et événements; d'autres nécessitent audio, partition, contexte ou interprète.

Suivre le [gabarit](COURSE_ANALYSIS_TEMPLATE.md) et la [méthode par cours](course-material-collection.md). Les sujets généraux et les cours voisins peuvent apporter des explications sans prouver ce qui est enseigné par une section donnée. Le [TODO unique](todo-university-coverage.md) réunit les manques; [STATUS.md](STATUS.md) est l'état chiffré de référence.

Les recherches publiques bloquées ou closes sont conservées comme telles; les sources nouvelles peuvent rouvrir un dossier précis. L'acquisition de corpus continue en parallèle et ne promeut aucun cours.

## Statuts et preuves

| Objet | Ce qui est établi | Ce qui reste distinct |
|---|---|---|
| Catalogue | Un cours est annoncé dans un programme | Son syllabus et sa matière réellement obtenue |
| Carte thématique | Des sujets sont délimités par les sources | Une couverture complète du cours |
| Première évaluation | Un apprentissage a été examiné, avec exemple ou limite | La maîtrise du cours et tous ses apprentissages |
| MIDI pédagogique | Des événements illustrent un mécanisme expliqué | Une audition, la jouabilité ou une intention perceptive validée |
| Œuvre acquise | Des fichiers et leur provenance sont disponibles | La bonne partie vocale, l'alignement et l'analyse musicale vérifiés |

## Moteur bidirectionnel et API

La [base de connaissances](knowledge-base.md) décrit le rapprochement futur des cours, concepts, exceptions et preuves. Le [volet indépendant `analysis/`](../analysis/README.md), explicitement autorisé le 21 novembre 2026, commence la mise en commun des cours et le système d’analyse de morceau. Les entrées pédagogiques restent en lecture seule pour ce volet. Une simple reprise documentaire des cours n’ouvre pas de développement logiciel hors de ce périmètre.

La décision du propriétaire du 14 décembre 2026 ([goal.md](../goal.md)) ouvre la composition générative incrémentale sans préalable L01–L05. L'API est le produit principal ; la cocomposition est le scénario directeur. Les repères L restent des critères de qualité et de traçabilité, non des portes. Les règles de validation et les autorisations de tests/CI demeurent inchangées.
