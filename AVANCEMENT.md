# Suivi du lot de reprise — 20 décembre 2026

Les neuf chantiers ci-dessous sont des livrables bornés de la première itération de cocomposition, adossés aux neuf axes de l’architecture cible. Leur achèvement ne clôt pas l’ensemble des objectifs de [goal.md](goal.md). Les acquis restent décrits dans le [bilan consolidé](analysis/recovery/README.md) et le [suivi historique](analysis/progress/HISTORIQUE.md).

Le plan exécutable est [WORK_PLAN.json](analysis/planning/WORK_PLAN.json) : 20 tâches cohérentes, sans quota imposé au développement futur. Les dépendances nomment des tâches précises, y compris entre chantiers, et attendent leur acceptation sur main. Les capacités déjà livrées ne sont pas recréées.

**Aucun agent n’est actuellement en cours.** « Prêt » et « En attente » décrivent l’exécution du nouveau lot, pas la maturité musicale. Les futurs pourcentages comptent les tâches acceptées de ce lot, jamais la couverture de toute la musique.

| # | Chantier | Statut | Avancement | Agent | Notes |
|---|----------|--------|------------|-------|-------|
| 01 | Document stable et conversions MIDI | Prêt | — | — | Contrats applicatifs, lecteur historique et pont MIDI existent ; 64 événements réels relus dans SQLite. |
| 02 | Opérations musicales et révision de propositions | En attente | — | — | Catalogue de connaissances historique et deux ports d’opérations récupérés ; leur unification reste à faire. |
| 03 | Cadences et mélodie verrouillée | En attente | — | — | Sonorités, harmonie, cadences, guides H13 et leurs ponts sont présents ; les représentations restent distinctes. |
| 04 | Transformation motivique bornée | En attente | — | — | Motifs, transformations, rythmes et formes sont déjà implémentés dans le moteur historique. |
| 05 | Répartition instrumentale explicite | En attente | — | — | Mécanismes historiques de transposition, texture et instrumentation disponibles ; prosodie et chant ne sont pas livrés. |
| 06 | Rendu et retour analytique | En attente | — | — | Analyse audio opérationnelle ; le prototype de rendu validé est conservé dans le tag archive/consolidation-20261220. |
| 07 | Mémoire sur corpus autorisé | Prêt | — | — | Corpus d’opéra et manifestes disponibles ; disponibilité du paquet privé Billboard à distinguer du catalogue. |
| 08 | Façade et adoption atomique | En attente | — | — | Modèles, SQLite et parcours contractuel existent ; transport HTTP absent, opérations de démonstration non productives. |
| 09 | Verticale de cocomposition réelle | En attente | — | — | 19 parcours historiques rejoués et ponts récupérés ; le démonstrateur J1 n’est pas une verticale musicale complète. |

## Livraison et coordination

- Une tâche produit un petit changement cohérent. L’agent reste sur son worktree ; l’orchestrateur publie une PR courte vers main dès le bilan du lot, puis demande sa fusion immédiatement après les contrôles requis.
- La tâche reste en attente tant que le commit livré n’est pas effectivement dans origin/main. Pas de branche longue de chantier, de file de PR oubliées, de push forcé ou de contournement des protections. Les dépendances ne sont débloquées qu’après contrôle de la livraison intégrée.
- Les artefacts de suivi passent eux aussi par une PR courte. Aucun marqueur de saut de CI n’est ajouté aux livraisons. Les validations doivent respecter les AGENTS.md ; les contrôles obligatoires et la validation musicale sont distingués.
- Les propriétaires sont C01 pour identités/coordonnées/snapshots, C02 pour le port et les dépendances des opérations, C08 pour la façade et l’adoption, C09 pour l’assemblage et la preuve. Les domaines ne créent pas un second stockage ni une seconde théorie pour contourner un contrat manquant.
- Les documents de cours, corpus et preuves valides restent conservés. Les anciennes variantes de planning, prototypes alternatifs et inventaires de récupération sont archivés dans Git et ne dirigent pas le travail courant.

## Briefs

### 01 - Document stable et conversions MIDI

**Objectif du lot :** Éditer un document musical sans perdre identités, coordonnées ou provenance.

**Déjà présent :** Contrats applicatifs, lecteur historique et pont MIDI existent ; 64 événements réels relus dans SQLite.

**Tâches restantes :**

- `c01-coordinates` — Stabiliser la conversion des événements et coordonnées MIDI. Dépendances : aucune. Étendre les adaptateurs existants pour un aller-retour borné MIDI/document. Aucun nouveau modèle musical général ; métadonnées et pertes explicites.

- `c01-snapshots` — Garantir la stabilité des révisions utilisées par les opérations. Dépendances : c01-coordinates. Réutiliser Revision, Patch et SQLite ; traiter les mutations imbriquées et l’isolation des snapshots, sans réécrire le stockage.

Les critères, fichiers et validations autorisées sont définis dans le plan exécutable. La fin du lot exige des livraisons réelles intégrées et acceptées, pas un nouveau bilan de promesses.

### 02 - Opérations musicales et révision de propositions

**Objectif du lot :** Remplacer les opérations factices par des évaluateurs existants et réviser un résultat lorsque ses données changent.

**Déjà présent :** Catalogue de connaissances historique et deux ports d’opérations récupérés ; leur unification reste à faire.

**Tâches restantes :**

- `c02-evaluator` — Exposer un évaluateur musical existant sous un port d’opération unique. Dépendances : c03-cadence-contract. Choisir le port consommé par la façade ; adapter un évaluateur existant avec provenance et limites. Ne pas construire un graphe universel ni créer une nouvelle théorie.

- `c02-revisit` — Réévaluer une proposition après changement d’intention. Dépendances : c02-evaluator, c08-adoption. Invalider et recalculer seulement le résultat dépendant d’une intention modifiée, sur la verticale du lot.

Les critères, fichiers et validations autorisées sont définis dans le plan exécutable. La fin du lot exige des livraisons réelles intégrées et acceptées, pas un nouveau bilan de promesses.

### 03 - Cadences et mélodie verrouillée

**Objectif du lot :** Produire et comparer des réalisations harmoniques respectant une voix imposée.

**Déjà présent :** Sonorités, harmonie, cadences, guides H13 et leurs ponts sont présents ; les représentations restent distinctes.

**Tâches restantes :**

- `c03-cadence-contract` — Relier les réalisations de cadence au document existant. Dépendances : c01-coordinates. Adapter les propositions de cadence existantes aux événements et coordonnées communs ; conserver les conventions des types distincts.

- `c03-locked-line` — Proposer une harmonisation avec soprano verrouillé. Dépendances : c03-cadence-contract, c01-snapshots. Utiliser harmonize_soprano et les contrôles de voix existants ; produire des propositions isolées, pas une mutation de la révision.

- `c03-compare` — Comparer les variantes avec les évaluateurs communs. Dépendances : c03-locked-line, c02-evaluator. Comparer les réalisations produites et expliquer leurs différences sur le même passage et la même intention.

Les critères, fichiers et validations autorisées sont définis dans le plan exécutable. La fin du lot exige des livraisons réelles intégrées et acceptées, pas un nouveau bilan de promesses.

### 04 - Transformation motivique bornée

**Objectif du lot :** Développer un matériau existant en conservant ses invariants et ses liens à la source.

**Déjà présent :** Motifs, transformations, rythmes et formes sont déjà implémentés dans le moteur historique.

**Tâches restantes :**

- `c04-transform` — Appliquer une transformation motivique existante au document. Dépendances : c01-coordinates. Utiliser les relations et transformations existantes sur une cellule explicitement sélectionnée. Aucun nouvel inventaire des motifs.

- `c04-boundaries` — Respecter des frontières déclarées dans un développement motivique. Dépendances : c04-transform. Borner le développement par un plan local et confronter le résultat aux observations de forme existantes ; ne pas déduire une forme certaine des seuls motifs.

Les critères, fichiers et validations autorisées sont définis dans le plan exécutable. La fin du lot exige des livraisons réelles intégrées et acceptées, pas un nouveau bilan de promesses.

### 05 - Répartition instrumentale explicite

**Objectif du lot :** Répartir un matériau entre parties déclarées en signalant les contraintes et les inconnus.

**Déjà présent :** Mécanismes historiques de transposition, texture et instrumentation disponibles ; prosodie et chant ne sont pas livrés.

**Tâches restantes :**

- `c05-ranges` — Confronter une partie aux contraintes instrumentales documentées. Dépendances : c01-coordinates. Réutiliser transpositions et sources instrumentales existantes sur une partie déclarée ; ne pas inférer un instrument réel du seul programme MIDI.

- `c05-allocation` — Répartir les rôles en conservant la mélodie verrouillée. Dépendances : c05-ranges, c03-locked-line. Redistribuer une réalisation bornée entre parties explicites en réutilisant rôles et contraintes existants.

Les critères, fichiers et validations autorisées sont définis dans le plan exécutable. La fin du lot exige des livraisons réelles intégrées et acceptées, pas un nouveau bilan de promesses.

### 06 - Rendu et retour analytique

**Objectif du lot :** Relier un rendu sonore borné au document et examiner ses mesures.

**Déjà présent :** Analyse audio opérationnelle ; le prototype de rendu validé est conservé dans le tag archive/consolidation-20261220.

**Tâches restantes :**

- `c06-render` — Extraire le rendu utile du prototype vers le document courant. Dépendances : c01-coordinates. Récupérer uniquement synthèse, enveloppe, mixage et rendu depuis le tag d’archive. Adapter le document courant ; ne pas réinstaller les anciens modèles Score, la génération Markov ou le pipeline MIR.

- `c06-feedback` — Analyser le rendu et comparer une variante explicite. Dépendances : c06-render. Réutiliser analyze_audio sur le rendu et une modification contrôlée des paramètres ; distinguer mesures et jugement d’écoute.

Les critères, fichiers et validations autorisées sont définis dans le plan exécutable. La fin du lot exige des livraisons réelles intégrées et acceptées, pas un nouveau bilan de promesses.

### 07 - Mémoire sur corpus autorisé

**Objectif du lot :** Relier des observations de corpus existantes à une solution musicale réutilisable.

**Déjà présent :** Corpus d’opéra et manifestes disponibles ; disponibilité du paquet privé Billboard à distinguer du catalogue.

**Tâches restantes :**

- `c07-observations` — Extraire des observations contextualisées depuis le corpus déjà disponible. Dépendances : aucune. Réutiliser les manifestes et lecteurs existants sur des œuvres autorisées. Pas de nouvelle collecte ni de nouvel audit exhaustif des fichiers.

- `c07-reuse` — Retrouver puis réinstancier une solution abstraite. Dépendances : c07-observations, c04-transform. Utiliser la mémoire existante et une transformation de matériau pour réemployer une relation contextualisée, avec provenance.

Les critères, fichiers et validations autorisées sont définis dans le plan exécutable. La fin du lot exige des livraisons réelles intégrées et acceptées, pas un nouveau bilan de promesses.

### 08 - Façade et adoption atomique

**Objectif du lot :** Donner accès aux opérations réelles et adopter leurs propositions sans violer les révisions ni les locks.

**Déjà présent :** Modèles, SQLite et parcours contractuel existent ; transport HTTP absent, opérations de démonstration non productives.

**Tâches restantes :**

- `c08-facade` — Exposer la façade Python sur les opérations réelles. Dépendances : c01-snapshots, c02-evaluator. Réutiliser modèle, stockage et port retenu ; rendre l’opération réelle accessible à un client Python sans connaissance des modules internes.

- `c08-adoption` — Adopter atomiquement une proposition avec contrôle de révision et de locks. Dépendances : c08-facade, c03-locked-line. Brancher la proposition musicale réelle sur le mécanisme d’adoption existant, avec concurrence optimiste et idempotence.

- `c08-http` — Fournir un transport HTTP minimal de la façade validée. Dépendances : c08-adoption. Transport local borné pour découverte et exécution des opérations du lot ; ne pas annoncer une API complète de tout AnaMu.

Les critères, fichiers et validations autorisées sont définis dans le plan exécutable. La fin du lot exige des livraisons réelles intégrées et acceptées, pas un nouveau bilan de promesses.

### 09 - Verticale de cocomposition réelle

**Objectif du lot :** Assembler les composants du lot pour une modification musicale révisable, sans placeholders.

**Déjà présent :** 19 parcours historiques rejoués et ponts récupérés ; le démonstrateur J1 n’est pas une verticale musicale complète.

**Tâches restantes :**

- `c09-musical-vertical` — Exécuter import, lock, proposition, évaluation et adoption sur un passage. Dépendances : c08-adoption, c03-compare. Assembler les opérations réelles livrées, depuis un client Python indépendant. Ne pas accepter le scénario de référence placeholder comme preuve.

- `c09-rendered-vertical` — Relier transformation, répartition, rendu et retour analytique. Dépendances : c09-musical-vertical, c06-feedback, c04-boundaries, c05-allocation. Étendre le parcours borné aux composants du lot, avec sorties musicales et limites examinées. Pas de clôture de l’intégralité du projet.

Les critères, fichiers et validations autorisées sont définis dans le plan exécutable. La fin du lot exige des livraisons réelles intégrées et acceptées, pas un nouveau bilan de promesses.

## Contrats de passage entre chantiers


Ces échanges sont les premiers incréments du contrat cible d'architecture, non des capacités déjà livrées. Chaque producteur publie des exemples d'entrées/sorties et les limites connues ; les consommateurs peuvent utiliser des adaptateurs locaux tant que le contrat minimal est en cours de livraison.

| Producteur | Contrat / livrable de passage | Consommateurs |
|---|---|---|
| 01 | Identités stables, snapshot en lecture seule, coordonnées, portée, intention, verrouillages directs/indirects et patch isolé | 02–08 |
| 02 | Catalogue versionné, TaskRequest, ObservationResult, ProposalResult, Objection, RevisitRequest ; routes de preuve et invalidation | 03–09 |
| 03 / 04 | Opérations pures de réalisation harmonique, développement motivique et contraintes de forme, sans import privé réciproque | 02, 05, 08, 09 |
| 05 | Plan d'arrangement et performance versionnés, alignement texte/temps, objections de faisabilité | 01, 02, 06, 08 |
| 06 | Plan de production AudioGraph, mesures, artefacts audio/stems et limites perceptives | 02, 05, 08, 09 |
| 07 | Statistiques contextualisées et mémoire abstraite avec édition du corpus, provenance et incertitude | 02–05, 08, 09 |
| 08 | Adoption atomique, façade Python/REST, révisions, idempotence, état des runs et manifestes d'artefacts | 01, 02, 09 |
| 09 | Parcours d'intégration réellement exécutés et examinés ; écarts G01–G11 et compatibilité historique | Tous |

À chaque livraison : préciser les capacités réellement utilisables, le commit sur main, les preuves musicales examinées, les limites et le prochain lot. Un résultat calculé sur une ancienne révision n'est pas une preuve courante sans vérification de ses dépendances. Une absence de donnée ou un budget de recherche épuisé n'est pas une preuve d'incompatibilité. Les agents ne modifient jamais directement l'état canonique. En cas de blocage d'un contrat, poursuivre les opérations pures ou les parcours historiques pertinents, sans déclarer l'intégration acquise.

## Jalons et ordre de démarrage

Tous les agents peuvent démarrer en parallèle. C01/C02 publient d'abord les contrats minimaux nécessaires à la première verticale ; C03–C07 avancent sur primitives actuelles ; C08 expose les opérations disponibles ; C09 assemble les capacités au fur et à mesure. Pas de phase générale de plateforme ni de barrière de fin entre chantiers.

| Jalon | Résultat observable | Chantiers |
|---|---|---|
| J1 | Import, intention et lock ; proposition harmonique/contrapuntique évaluée puis adoptée depuis client Python | 01/02/03/08/09 |
| J2 | Développement motivique, rythme et forme ; révision ascendante et conflit inter-domaines | 02/03/04/08/09 |
| J3 | Arrangement, prosodie, interprétation, rendu et critique sonore | 04/05/06/09 |
| J4 | Corpus autorisé : statistiques, découverte et mémoire réutilisée ; Billboard si accessible | 07 + domaines |
| J5 | API externe fine et composée, révision persistante, preuves et artefacts, scénario complet | 01–09 |

Les jalons se chevauchent et ne remplacent pas les critères de fin des chantiers. Le suivi de la couverture académique reste détaillé dans le fichier historique. Les pourcentages seront établis sur des capacités démontrées et les lacunes restantes, jamais sur une impression de maturité.

## État de départ documenté et reprise des preuves

Référence historique : [summary_of_existing_project.md](summary_of_existing_project.md), audit du commit `19ac7d03416c8c29d334c6e6b7d8cc861dc87905`. Les nombres ci-dessous sont des sujets analytiques déclarés clos / sujets principaux évalués à ce commit, **pas** des pourcentages des chantiers bidirectionnels. Les agents vérifient les preuves et le suivi actuel avant toute nouvelle estimation.

| Chantier | Acquis historiques à reprendre | Première preuve nouvelle à intégrer |
|---|---|---|
| 01 | D13 : 5/14 ; lecteurs et coordonnées existants | Import, identité stable, patch et verrouillage utilisables par un autre module |
| 02 | P0, compilateur de savoir ; D12 non évalué | Un évaluateur existant exposé comme opération, avec alternative et invalidation |
| 03 | D01 : 5/39 ; D02 : 27/28 | Réalisation harmonique proposée et évaluée par H30 et les relations de voix |
| 04 | D03 : 18/30 ; D04 : 17/33 ; D05/D09/D10 non évalués | Développement d'une cellule et révision motivée d'un plan |
| 05 | D06/D08/D11 non évalués ; corpus opéra et paroles | Attribution instrumentale et alignement prosodique avec conflit explicite |
| 06 | D07 non évalué ; relations audio existantes | Rendu PCM et retour analytique sur un défaut mesuré |
| 07 | D12 empirique non évalué ; catalogue pop et corpus opéra | Statistique traçable sur fichiers autorisés et solution abstraite réutilisée |
| 08 | CLI et fonctions Python ; service HTTP non identifié par l'audit | Client indépendant adoptant une proposition sur révision attendue |
| 09 | Moteur, CLI et validations historiques | Première verticale J1 et préservation du parcours historique |

### Passage de relais entre agents

À chaque lot, noter dans la ligne du chantier ou dans une preuve liée : commit intégré, opération réellement disponible (ID/version si applicable), entrées et sorties, preuve musicale examinée, limites essentielles restantes, interface publique à réutiliser par les autres agents et prochain lot. Si un contrat partagé manque, produire un adaptateur local minimal compatible avec l'architecture, puis coordonner son intégration avec le propriétaire du contrat ; ne pas attendre la clôture d'un chantier voisin. C02/C08 coordonnent notamment l'édition de savoir portable hors checkout ; C08/C09 démontrent son utilisation par un client indépendant avant de déclarer G09 acquis.

Les URL d'agents ne sont renseignées qu'à partir d'un lien effectivement fourni ou vérifié. Le présent état de départ ne crée pas de nouvelle preuve d'exécution et ne modifie aucun pourcentage déjà justifié.

## Traçabilité des preuves de reprise

Pour initialiser le pourcentage de chaque nouveau chantier, l'agent relève dans son premier lot les capacités historiques réutilisables, les preuves consultables et les extensions bidirectionnelles restantes. Il indique un pourcentage numérique motivé dans sa ligne, sans extrapoler les anciens paliers. Jusqu'à ce relevé, « — » est une absence de mesure (ni 0 % ni 100 %). À chaque livraison, noter dans la colonne Notes le lot, la référence du commit ou de la PR, le résultat musical examiné et le prochain manque essentiel ; conserver le lien de conversation s'il est connu. Les preuves de clôture restent celles de la définition de clôture et des briefs, sans pondération arbitraire.

| Critère du goal | Responsable principal de la preuve | Contributions |
|---|---|---|
| G01–G03 | 02 | 01, 03, 04 : réutilisation de relations, analyse multiscalaire et révision ascendante |
| G04 | 08 | 01, 02 : verrouillages, variantes, adoption et révision |
| G05 | 02 | 03–06 : critique contextualisée et distinction contraintes/conventions |
| G06 | 07 | Domaines producteurs de caractéristiques : statistiques, découverte, mémoire |
| G07 | 02, 09 | Domaines : coopération, invalidation et objections |
| G08 | 09 | 03–06 : couverture musicale et parcours sonore/vocal |
| G09 | 08, 09 | 01, 02 : client externe, restitution et portabilité du savoir |
| G10 | 02, 08 | 06, 07 : autonomie algorithmique et reproductibilité |
| G11 | 09 | Tous : continuité, preuve et livraison |

Compléments contractuels à ne pas perdre dans les premiers lots :

- **01/02 :** distinguer les dépendances de sélecteurs des seuls IDs présents (une insertion peut invalider une conclusion), les horloges de notation et d'exécution, ainsi que les différentes formes de données inconnues.
- **02/08 :** prévoir une édition portable et versionnée du savoir, chargeable sans checkout complet ni corpus privé. **08/09 :** démontrer le client hors checkout avant clôture de G09 ; expliciter idempotence, reprise des travaux interrompus et droits d'accès aux artefacts.
- **05/06 :** un guide instrumental ne prouve pas le chant. Livrer un véritable parcours de réalisation vocale, ou maintenir explicitement ce volet non clôturé ; distinguer synthèse, prosodie et qualité perceptive.
- **07 :** séparer découverte et confrontation par identité d'œuvre, avec contre-cas et contrôle de similarité ; ne pas présenter une fréquence comme causalité ou qualité absolue.
- **09 :** les anciennes restrictions de phase relevées dans l'audit sont historiques ; harmoniser les textes normatifs avec la décision explicite de goal.md avant que ces restrictions n'entravent les lots de composition. Ne pas étendre les autorisations de tests/CI.

## Points d'intégration à vérifier dès les premiers lots

Ces points concrétisent les contrats de l'architecture sans ajouter de barrière de clôture entre agents.

| Livraison | Producteur → consommateurs | Critère observable |
|---|---|---|
| Snapshot, identités, coordonnées et protections | 01 → 02–08 | Un patch sur une révision ne modifie ni la base ni les éléments verrouillés, y compris par effet indirect ; les pertes de conversion sont explicites. |
| Échange interdomaines minimal | 02 avec 01 → 03–07/08 | TaskRequest, ObservationResult, ProposalResult, Objection et RevisitRequest (ou équivalents documentés) portent révision, portée, versions et preuve ; aucune mutation directe du projet. |
| Première verticale H30 | 03 avec 02 → 08/09 | Une réalisation littérale, une substitution et un cas indéterminé sont distingués par le même évaluateur ; pas de recompilation du savoir par branche de recherche si une route plus étroite suffit. |
| Invalidation | 02 avec 04/05 → 09 | Modification de tempo, attribution de voix ou insertion dans une portée : les résultats concernés sont recalculés ou marqués obsolètes ; les dépendances de collection sont prises en compte. |
| Performance et retour audio | 05 → 06 → 02/09 | Alignements symbolique/performance/PCM, défaut audio mesuré et correction réévaluée ; une piste-guide instrumentale ne vaut pas preuve de chant. |
| Savoir portable et client indépendant | 02 + 08 → 09 | Édition de savoir versionnée, fournisseur configurable, démonstration hors checkout ; absence de ressources privées signalée sans les embarquer. |
| Reprise et artefacts | 08 → 09 | Révision attendue, idempotence, annulation, accès autorisé aux artefacts ; après interruption, reprise réelle seulement si checkpoint compatible, sinon état interrompu explicite. |

Pour chaque lot, l'agent renseigne sa ligne avec le pourcentage évalué, le lien de conversation réel (si disponible), la capacité effectivement livrée, la référence du commit ou de la PR sur main, la preuve musicale examinée et le prochain écart essentiel. Un pourcentage non évalué reste « — » ; une capacité déjà attestée est reprise, non remise à zéro. Les références ci-dessus complètent les briefs et ne remplacent pas la définition de clôture.

## Références de planification et coordination normative

Plan vérifié par rapport à `goal.md` (blob `795da16569b9ed0cc09ca31e411ef88ea62a9ae5`), `architecture.md` (blob `8fa4ae253f886683f7423e55aa44f07d94affaff`) et `summary_of_existing_project.md` (blob `ddc1cda93755fe2ef2343a673b4367958533e04d`). Les neuf identifiants et titres restent stables ; ces références permettent de détecter une évolution des documents directeurs sans réinitialiser le suivi.

- **C09 — harmonisation prioritaire :** la planification a mis en cohérence `AGENTS.md`, `analysis/AGENTS.md`, `README.md`, `docs/OBJECTIVES.md`, le plan opérationnel, `DEFINITION_OF_DONE.md`, `analysis/README.md`, le TODO universitaire et l'en-tête du suivi historique avec la décision du 14 décembre. Maintenir cette cohérence en préservant les exigences de preuve, les historiques et les autorisations de tests/CI. Vérifier les éventuels écarts résiduels au fil des lots ; cette correction documentaire ne constitue pas une preuve de capacité musicale ni un motif de hausse de pourcentage.
- **Identifiants :** employer les numéros 01–09 ou les références « chantier C01–C09 » pour les nouveaux périmètres. Ne pas confondre ces références avec les sujets contrapuntiques historiques D02/C01–C28.
- **Coordination des preuves :** chaque domaine possède ses preuves musicales locales et C09 possède les démonstrations transversales. Pour une dépendance non disponible, publier l'interface minimale attendue et continuer les lots indépendants ; distinguer clairement simulation locale, intégration effective et preuve musicale examinée.
- **Suivi concurrent :** avant chaque modification du tableau, relire le blob courant sur `main` ; conserver les autres lignes, leurs liens et leurs preuves. En cas de conflit de SHA, relire puis réappliquer uniquement la modification propre au chantier.

### Référence de planification et démarrage autonome

Plan vérifié le 14 décembre 2026 contre les blobs de `goal.md` (`795da16569b9ed0cc09ca31e411ef88ea62a9ae5`) et `architecture.md` (`8fa4ae253f886683f7423e55aa44f07d94affaff`). Le découpage 01–09 reste aligné sur C01–C09 ; les titres exacts des briefs constituent les titres de lancement des conversations. Les anciens sujets D01–D13 ne sont pas des conversations de ce nouveau plan.

Pour démarrer sans attendre les voisins, chaque chantier choisit un premier incrément à partir d'une entrée disponible : 01, un MIDI existant ; 02, un évaluateur existant ; 03, H30 et les relations contrapuntiques ; 04, une cellule motivique ; 05, une partie instrumentale ou un couple MIDI–paroles ; 06, un signal ou une performance locale ; 07, un manifest autorisé ; 08, une opération Python existante ; 09, un parcours CLI historique. Si une interface cible manque, conserver un adaptateur minimal local et noter le contrat attendu et son propriétaire dans le relais. Une intégration manquante bloque uniquement la preuve qui en dépend, jamais les autres lots utiles. Les statuts et liens déjà renseignés demeurent inchangés ; un avancement inconnu ne doit pas être remplacé par 0 % pour satisfaire un format de suivi.

## Références de planification vérifiées

Découpage C01–C09 vérifié le 14 décembre 2026 sur les versions de `goal.md` (blob `795da16569b9ed0cc09ca31e411ef88ea62a9ae5`), `architecture.md` (blob `8fa4ae253f886683f7423e55aa44f07d94affaff`) et `summary_of_existing_project.md` (blob `ddc1cda93755fe2ef2343a673b4367958533e04d`). Les briefs sont les points d'entrée des neuf agents, sans renumérotation du suivi historique.

Au démarrage, chaque agent vérifie les consignes applicables et les preuves de son périmètre sur main, renseigne son lien de conversation réel s'il est disponible, puis choisit un premier lot autonome selon son brief. En cas d'écart entre une interface cible et le code présent, documenter l'adaptateur temporaire et prévenir le propriétaire du contrat ; ne pas bloquer les travaux indépendants. Les preuves, statuts et pourcentages existants priment sur toute initialisation administrative. Aucun avancement musical nouveau n'est attesté par cette vérification documentaire.

## Démarrage indépendant : livrables de premier lot

Les neuf conversations peuvent être ouvertes simultanément, avec exactement les titres des briefs. Les premiers lots ci-dessous sont des livrables de démarrage, non des critères de clôture ni une déclaration d'avancement.

| Chantier | Travail réalisable sans attendre un autre chantier | Passage de relais minimal |
|---|---|---|
| 01 | Adapter un événement MIDI existant et vérifier ses coordonnées, son identité et ses protections. | Exemple de snapshot et de patch avec refus motivé d'une modification verrouillée. |
| 02 | Envelopper un évaluateur existant dans une opération de lecture seule et documenter ses dépendances. | Contrat d'échange minimal et résultat localisé, versionné, avec état inconnu explicite. |
| 03 | Réaliser plusieurs harmonisations d'une voix à partir des primitives existantes, puis les évaluer. | Candidats, preuves H30 et objections de conduite des voix, sans dépendre d'un serveur. |
| 04 | Développer et transformer une cellule avec les opérateurs existants. | Matériau, invariants préservés et propositions de structure révisables. |
| 05 | Construire une attribution instrumentale et un alignement texte/rythme sur des données existantes. | Plan de performance, contraintes de faisabilité et limites d'alignement. |
| 06 | Analyser un signal PCM disponible et produire un rendu instrumental borné. | Artefact audio, paramètres, mesures et correction réévaluée ; distinguer la voix chantée. |
| 07 | Vérifier les manifestes, droits et identités d'œuvres, puis extraire une caractéristique avec le moteur existant. | Distribution traçable, dénominateur et couverture ; indisponibilité Billboard explicite si pertinente. |
| 08 | Exposer une opération existante derrière la façade Python sans transport obligatoire. | Appel de référence, résultat typé, erreur structurée et contrat de révision attendue. |
| 09 | Identifier les restrictions historiques devenues obsolètes et les parcours existants à préserver. | Cartographie des écarts normatifs, intégration progressive de J1 et références des preuves historiques. |

Pour les points de composition partagés, C02 coordonne l'enregistrement des opérations, C08 l'adoption atomique et l'exposition externe, et C09 l'adaptation du registre de détecteurs et de la CLI historiques. Si un contrat manque, documenter l'adaptateur provisoire, le consommateur concerné et la migration attendue ; ne pas créer un second contrat canonique. Une fois le lot intégré, l'agent renseigne son état réel et les références de preuve dans le tableau, sans modifier les statuts des autres chantiers.

**Dépendances du package :** C09 coordonne les modifications de `analysis/pyproject.toml` proposées par les domaines (notamment les extras audio de C06 et serveur de C08). Aucun ajout de dépendance facultative ne doit rendre les opérations symboliques historiques inutilisables sans cet extra.
