# AnaMu — consignes de travail

## Mission et organisation

Transformer **toute la matière musicale académique disponible** en une intelligence musicale commune capable d'analyser, expliquer, composer, critiquer, corriger et transformer les œuvres en réutilisant cette même connaissance. Les cours obligatoires, optionnels et voisins pertinents sont tous dans le périmètre. L'objectif n'est ni un catalogue ni un audit de documents : la priorité est l'intelligence bidirectionnelle réelle dans `analysis/`, accessible par une API musicale riche et indépendante. Voir [goal.md](goal.md), [architecture.md](architecture.md) et [avancement.md](avancement.md).

Le projet contient trois ensembles de sources et un volet d’analyse indépendant :

- `docs/courses/<établissement>/<code>.md` : apprentissages sourcés, procédures d'analyse et de réinvestissement en composition. Les MIDI, audio et partitions sont dans le dossier `<code>/` du cours.
- `site/` et `scripts/build_course_site.py` : présentation web des fiches et de leurs exemples.
- `corpus/` : œuvres acquises pour l'étude, distinctes des exemples pédagogiques. [Opéra](corpus/opera/README.md) et [pop/Billboard](corpus/pop/README.md) sont intégrés. Pour la pop, le catalogue et la réacquisition sont dans le dépôt; les MIDI et paroles acquis ont été remis en paquet privé.

- `analysis/` : [mise en commun des connaissances et premier moteur d’analyse](analysis/README.md), autorisés explicitement par Léon le 21 novembre 2026. Les entrées des autres volets restent en lecture seule.

## Documents de référence

1. [README.md](README.md) : entrée du projet.
2. [État courant](docs/STATUS.md) : compteurs, capacités présentes et limites.
3. [Objectifs](docs/OBJECTIVES.md) et [référentiel universitaire](docs/university-curriculum.md) : finalité et périmètre musical.
4. [Méthode par cours](docs/course-material-collection.md) et [gabarit](docs/COURSE_ANALYSIS_TEMPLATE.md) : travail à effectuer dans les fiches existantes.
5. [Connaissances communes](docs/knowledge-base.md) : matière musicale et synthèses sourcées, avec formulations historiques non normatives.
6. [Référentiel de compétences](docs/todo-university-coverage.md) : tâches pédagogiques et critères L01–L05.
7. [Consignes du moteur](analysis/AGENTS.md) et [plan opérationnel](analysis/planning/PLAN_RAISONNEMENT_MUSICAL.md) : références de séquencement du développement analytique.

Les dossiers `raw-batches/`, les audits et les pistes de sources servent de preuves datées. Leurs anciennes consignes de « prochaine recherche » ne définissent pas le travail courant. L'historique des décisions est conservé par Git, sans accumulation de bilans dans les documents de pilotage.

## Travail autorisé maintenant

**Invariant d'architecture : une seule connaissance musicale, deux usages.** Les représentations musicales, relations, transformations, contraintes et méthodes d'évaluation appartiennent au noyau commun ; l'analyse les mobilise pour comprendre une œuvre, la composition pour proposer et évaluer une réalisation selon une intention. Ne pas enfermer le savoir dans des détecteurs jetables ni dupliquer les règles pour la composition. Développer en parallèle l'analyse, la proposition, l'évaluation, la correction et la transformation lorsque le phénomène s'y prête.

**Validation proportionnée :** un résultat musical concret, examiné dans son contexte, vaut mieux qu'un quota de preuves. Aucun nombre obligatoire de sources, assertions, contre-exemples, œuvres, experts, champs ou pourcentage de réussite ne doit être inventé pour bloquer un développement ou le passage à la composition. Les lacunes sont signalées et corrigées au besoin, sans transformer la rigueur en procédure administrative.

**Chantier principal :** suivre [les consignes d'analyse](analysis/AGENTS.md) et [le plan opérationnel](analysis/planning/PLAN_RAISONNEMENT_MUSICAL.md). Lire et synthétiser les apprentissages par ensembles musicaux cohérents, les intégrer au moteur au fil de l'eau et démontrer leur application à des œuvres. La clôture de fragments, les compteurs d'assertions et la complétude administrative ne sont pas des préalables. Les activités pédagogiques et de corpus ci-dessous sont complémentaires, pas des tâches bloquant ce chantier.

Approfondir **chaque apprentissage attesté dans son cours** : expliquer comment le reconnaître dans une œuvre, comment l'employer en composition et donner des exemples ou contre-exemples localisés. Produire un véritable MIDI pédagogique original quand le phénomène est observable dans ce support; conserver les sources et les fichiers du cours. Les exemples pédagogiques ne sont pas un moteur de composition automatique.

Employer les catégories `MIDI_DIRECT`, `MIDI_PROXY`, `AUDIO_REQUIRED`, `CONTEXT_REQUIRED`, `NOT_MUSIC_ALGORITHM`, `UNKNOWN` du gabarit. Pour un phénomène acoustique, perceptif, instrumental ou contextuel, conserver la preuve manquante plutôt que fabriquer une démonstration MIDI.

L'acquisition de corpus peut se poursuivre en parallèle : MIDI originaux acquis, paroles, partie chantée identifiable, provenance, licence déclarée et limites. Distinguer fichiers, chansons, variantes, paroles disponibles, horodatages et alignements validés. Ne pas identifier la voix par le registre aigu, le timbre GM ou l'ordre supposé des pistes.

## Règles de preuve et de suivi

- Les matières musicales uniquement sont admissibles : [périmètre](docs/music-only-scope.md). Ne pas réintroduire les cours de culture générale sans objet musical.
- Une notice de catalogue n'est pas un syllabus; un exemple ne couvre pas un cours; un rendu synthétique n'est pas une audition ni une validation de jouabilité.
- Distinguer source du cours, source d'un mécanisme et cours voisin. Ne pas transférer un syllabus ou une section entre codes ou établissements.
- Conserver `UNKNOWN` ou `null` quand la matière manque. Ne pas promouvoir un statut parce qu'un exemple a été créé.
- Les 378 cours identifiables ont reçu une première évaluation. La suite est l'approfondissement des apprentissages, pas la répétition de cet audit initial.
- Les recherches publiques des 115 fiches partielles sont arrêtées en meilleur effort : 93 closes, 22 bloquées et **0 recherche cyclique active**. Réouvrir uniquement sur preuve nouvelle; les huit familles de choix restent à préciser.
- Réutiliser les études et rendus présents. Choisir les prochaines lacunes dans le TODO au lieu de régénérer les mêmes lots.
- Vérifier directement les sources, liens et fichiers modifiés. Préserver les changements d'autrui et les preuves encore utilisées.

## Périmètre et autorisations

**Le développement bidirectionnel du moteur dans `analysis/` est explicitement autorisé par la décision du propriétaire du 14 décembre 2026** ([goal.md](goal.md)). Voir ses [consignes propres](analysis/AGENTS.md). Les portes L01–L05 ne sont plus des préalables à la composition de production ; les réalisations originales nécessaires au développement et à la validation sont autorisées. Une simple reprise documentaire ne donne pas d'autorisation logicielle hors de ce périmètre. Les autres règles de preuve et les autorisations de tests et CI restent inchangées.

**Ne pas créer, modifier ou exécuter de suites de tests unitaires**, d'intégration ou de non-régression pour le chantier d'analyse musicale sans autorisation distincte. Ne pas modifier les validateurs, la CI documentaire ou ses workflows pour faire passer une collecte au vert. Les contrôles documentaires existants ne prouvent aucune compétence musicale.

**GitHub Actions est autorisé pour la validation musicale réelle.** Les agents peuvent créer, adapter et déclencher un workflow dédié à l'exécution musicale réelle du moteur sur leurs branches, indépendant de la CI documentaire, des tests et du déploiement. Cette autorisation inclut l'exception de périmètre minimale sous `.github/workflows/` et les scripts de parcours sous `analysis/`. Préférer ce mode lorsque le dépôt ne peut être cloné ou exécuté localement ; voir [les consignes d'analyse](analysis/AGENTS.md). Ne pas désactiver ni modifier les contrôles existants, ni publier de secrets.

Pour décider du prochain lot bidirectionnel, lire `analysis/AGENTS.md`, le plan opérationnel et les capacités présentes dans le code ; choisir un manque musical et livrer une amélioration intégrée. Le TODO universitaire sert de référentiel de compétences et de lacunes de sources, pas de file imposée au moteur. Actualiser les compteurs seulement lorsque les registres ou les fichiers justifient le changement.
