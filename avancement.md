# Avancement des chantiers

Plan bidirectionnel du 14 décembre 2026 — [goal.md](goal.md) et [architecture.md](architecture.md), respectivement blobs `795da165` et `2f20571e`. Les chantiers 01–09 correspondent exactement aux C01–C09 de l'architecture. Le [suivi historique D01–D13](AVANCEMENT.md) reste la référence des sujets et preuves analytiques ; ne pas le remplacer ni recalculer ses paliers. L'[état des lieux](summary_of_existing_project.md) décrit les acquis et lacunes avant cette évolution.

## Tableau de bord

| # | Chantier | Statut | Avancement | Agent | Notes |
|---|----------|--------|------------|-------|-------|
| 01 | Modèle, représentation et IO | À faire | 0% | — | D13 ; contrat minimal J1, import/patch/lock. |
| 02 | Savoir, graphe et raisonnement coopératif | À faire | 0% | — | D12/D13 transversaux ; P0, catalogue, recherche. |
| 03 | Harmonie et polyphonie | À faire | 0% | — | D01/D02 ; H30 et contrepoint à réutiliser. |
| 04 | Matériau, rythme et architecture musicale | À faire | 0% | — | D03/D04/D05/D09/D10 ; développement et forme. |
| 05 | Arrangement, voix et interprétation | À faire | 0% | — | D06/D08/D11 ; arrangement, prosodie, performance. |
| 06 | Acoustique, synthèse et production | À faire | 0% | — | D07 ; rendu PCM, mixage et critique sonore. |
| 07 | Empirique et mémoire | À faire | 0% | — | D12 empirique ; corpus, découverte, mémoire. |
| 08 | API et service applicatif | À faire | 0% | — | Façade Python, REST, révisions et travaux. |
| 09 | Intégration verticale et clôture | À faire | 0% | — | D01–D13 transversal ; harmonisation normative et parcours. |

**Lecture des pourcentages :** 0% signifie qu'aucun lot du *nouveau périmètre bidirectionnel* n'a encore été crédité dans ce suivi, et non que le code ou le savoir antérieur est absent. Les acquis historiques sont conservés et devront être crédités à leur juste portée après rapprochement avec les nouveaux critères ; aucune estimation de maturité musicale n'est déduite des nombres de fichiers ou des anciens paliers. Aucun lien de conversation d'agent C01–C09 vérifié lors de l'initialisation. Remplacer « — » par le lien réel dès attribution, avec le titre exact `NN - Titre du chantier` ; ne pas réutiliser des liens de chantiers d'une autre organisation.

## Règles de production communes

- La décision explicite du [goal.md](goal.md) du 14 décembre ouvre la composition bidirectionnelle incrémentale. Les anciennes portes L01–L05 ne bloquent plus cette activité ; 09 doit harmoniser immédiatement les consignes, plans et documents contradictoires. Les autorisations distinctes concernant suites de tests, validateurs, CI documentaire et déploiement demeurent inchangées. Seuls les parcours musicaux réels et workflows dédiés autorisés servent à la validation de ces lots.
- Lire les fichiers et preuves existants avant de modifier. Les zones ci-dessous sont des responsabilités exclusives, les nouveaux chemins de l'architecture sont des cibles et non des fichiers présumés existants. Ne pas réécrire les mécanismes déjà pertinents, déplacer massivement le code, dupliquer les règles ni rouvrir les sujets clos sans lacune essentielle ou extension bidirectionnelle.
- Chaque lot livre une capacité musicale effective, ses preuves examinées et ses limites ; exposer les sens d'usage pertinents (observer/interpréter/proposer/transformer/évaluer/corriger) à travers le noyau, sans symétrie artificielle. Pas de LLM obligatoire, de DAW propriétaire ni de dépendance obligatoire à un plugin externe.
- Utiliser uniquement le connecteur GitHub pour lecture/écriture/branches/PR/merge. Intégrer régulièrement les lots utiles sur main ; relire les fichiers partagés avant fusion, conserver les modifications d'autrui et traiter les conflits. Chaque agent modifie sa seule ligne du tableau et, au besoin, son brief/notes ; 09 coordonne les intégrations transversales. Les propriétaires de contrats valident les changements de leurs interfaces. Enregistrer les preuves par liens vers rapports, PR et commits, pas simplement par déclarations.
- Appliquer [DEFINITION_OF_DONE.md](DEFINITION_OF_DONE.md) : savoir essentiel, capacité, robustesse musicale, intégration, preuve examinée, livraison. Paliers indicatifs 20/40/60/80/100 selon ces critères : périmètre et matière identifiés avec travail commencé / mécanismes partiels / verticale intégrée et démontrée / périmètre largement intégré et contrasté / critères de fin réellement satisfaits. Justifier le palier par les acquis et le reste concret, sans moyenne arithmétique des sujets historiques. Le statut peut être À faire, En cours, Bloqué (ou blocage partiel signalé), Terminé. Un blocage local ne suspend pas le reste.
- Protéger les originaux privés, droits et provenance ; ne pas inventer d'accès, de données ni de résultats d'exécution. Préserver CLI/rapports historiques et site pédagogique. Les agents peuvent démarrer simultanément sur données existantes via adaptateurs transitoires ; seuls les changements de contrat nécessitent coordination.

## Briefs

### 01 - Modèle, représentation et IO

**Périmètre et fichiers :** D13 ; sous `analysis/anamu_analysis/`, `model/`, `adapters/`, lecteurs MIDI/notation et codecs existants (dont `midi_io.py` si concerné), contrats de coordonnées dans `analysis/architecture/`. Propriétaire du modèle canonique, validation structurelle des patchs, sémantique des locks et conversions ; 08 possède autorité, transaction et stockage, 02 invalidation.

**Lots :**
1. Inventorier D13 et les modèles existants ; livrer le contrat minimal immuable document/événement/identité/portée/horloge, et adaptateur MIDI/partition préservant la provenance.
2. Introduire Intent, Constraint, Lock, Proposal/Patch, préconditions, validation des changements directs et indirects ; codec JSON versionné. Fournir des exemples de contrat consommables par 02/03/08.
3. Étendre aux alignements notation/performance/audio/texte, graphies, accordages et formats disponibles (MusicXML, Humdrum, DCML, grilles jazz, LilyPond borné, PCM selon besoin) ; restitution et rapports de pertes.

**Critères de fin :** importer, modifier et restituer un passage en préservant identités et champs protégés ; vérifier suppression/déplacement et changements indirects, horloges notées/exécutées distinctes ; contre-cas voix/graphie inconnues, système non tonal. Formats réellement supportés et pertes documentés, aucune conversion trompeuse. Contrats consommés par noyau et service. G01/G02/G04/G09/G11.

### 02 - Savoir, graphe et raisonnement coopératif

**Périmètre et fichiers :** D12/D13 transversaux ; `analysis/anamu_analysis/knowledge.py`, `analysis/knowledge/`, nouveaux `graph/`, `operations/`, `reasoning/` ; préserver [P0](analysis/architecture/CONTRATS_PREUVES_ET_RAISONNEMENT.md). Propriétaire du catalogue d'opérations, dépendances, preuves et politique de décision ; pas des règles privées des domaines ni des statistiques de 07.

**Lots :**
1. Enregistrer un évaluateur existant (H30 avec 03) comme opération fine typée et versionnée ; préserver concepts, sources, preuves ET/OU, alternatives et états inconnus. Définir contrats minimaux avec 01 et 08.
2. Projections de graphe séparées, index inverses, invalidation versionnée ; agenda de tâches et réexamen après modification.
3. Recherche bornée (patchs, déduplication, propagation, alternatives, retour arrière/heuristiques), arbitrage strict/préférence/convention, objections inter-domaines, révision ascendante et descendante, seeds/budgets/annulation.

**Critères de fin :** même savoir effectivement mobilisé en analyse, proposition et évaluation ; lectures concurrentes révisées après preuve nouvelle ; coopération d'au moins deux domaines dans un parcours pertinent ; aucune adoption violant locks/contraintes strictes, différencier impossibilité prouvée, recherche épuisée et données absentes. Traces reproductibles, arrêt borné et limites accessibles. G01–G05/G07/G10.

### 03 - Harmonie et polyphonie

**Périmètre et fichiers :** D01 et D02 (sujets H et contrepoint), modules harmoniques, contrapuntiques et conduite des voix existants sous `analysis/anamu_analysis/` dont `harmonic_intent.py`, rapports sous `analysis/examples/`, extensions locales de `domains/`. 09 coordonne engine/detectors/CLI ; pas de duplication des évaluateurs.

**Lots :**
1. Reprendre H30 (évaluation déjà documentée) et contrepoint écrit ; réaliser des cadences, harmonisations d'une ligne et voix complémentaires à partir des relations existantes. Livrer une première verticale J1 avec 01/02/08.
2. Étendre aux substitutions, modulations, couleurs chromatiques, jazz, voicings, dissonances et formes de polyphonie attestées ; proposer réharmonisations et réparations conditionnelles.
3. Achever les lacunes essentielles D01/D02 ; relier harmonie aux métriques, hiérarchies et contraintes d'arrangement via opérations publiques, sans refaire les sujets déjà clos.

**Critères de fin :** plusieurs réalisations d'un passage verrouillé, réanalyse par les mêmes primitives, comparaison littéral/substitution, conduite des voix et correction expliquée ; incompatibilité explicite sans modifier la mélodie ; conventions et intention distinguées. Les phénomènes essentiels chromatiques/jazz/contrapuntiques disponibles sont couverts dans les sens pertinents et intégrés. G01–G05.

### 04 - Matériau, rythme et architecture musicale

**Périmètre et fichiers :** D03/D04/D05/D09/D10 ; modules existants de motifs, transformations, mélodie, rythme, métrique, forme, hiérarchie, réduction, systèmes modaux/post-tonaux/expérimentaux et style sous `analysis/anamu_analysis/` et nouveaux opérateurs locaux `domains/`. C03 garde le contenu harmonique ; 02 l'arbitrage ; 07 le savoir empirique.

**Lots :**
1. Reprendre familles motiviques, segmentation et transformations existantes ; développer une cellule en phrase, variations contrôlées, superpositions et transformations rythmiques à coordonnées exactes.
2. Proposer sections, reprises, transitions et trajectoires multifactorielles ; exploiter réductions, hiérarchies et alternatives ; permettre révision ascendante à partir d'une observation locale.
3. Cartographier et combler les lacunes essentielles des D05/D09/D10 non évalués historiquement, préserver cadres culturels et stylistiques conditionnels sans imposer tonalité ou 12-TET universels.

**Critères de fin :** un même matériau développé par voies ascendante et descendante, invariants préservés et analysés ; modification locale révisant un plan global délégué, contre-cas métrique/non tonal ; opérations interopérables avec harmonie, voix et arrangement, savoir essentiel documenté et opérationnel selon sa nature. G01–G03/G05/G08.

### 05 - Arrangement, voix et interprétation

**Périmètre et fichiers :** D06/D08/D11 ; modules de texture, instrumentation, texte, prosodie, dramaturgie, geste et interprétation existants sous `analysis/anamu_analysis/`, extensions `domains/` et sortie de performance. Réutiliser les données de cours et le corpus opéra sans les modifier. 06 possède synthèse/DSP, 01 contrat Performance.

**Lots :**
1. Vérifier acquis et manques ; rôles, tessitures, doublures, densité et faisabilité instrumentale ; proposer arrangements/réorchestrations et analyser leurs conséquences.
2. Texte/langue, syllabes, accentuation, phonétique, mélismes, souffle et dramaturgie ; aligner texte et rythme et proposer révisions, génération textuelle bornée seulement si étayée.
3. Convertir phrasé, articulations, nuances et temporalité expressive en performance reproductible ; fournir le plan de réalisation à 06 et réexaminer les retours audio.

**Critères de fin :** mélodie verrouillée arrangée pour différents effectifs, conflit de tessiture explicite ; changement textuel/rythmique révisant la prosodie ; performance avec timing/nuances évaluables, échange réel avec 06. Distinguer données écrites, proxy MIDI et jouabilité ou diction non vérifiées. G05/G07/G08.

### 06 - Acoustique, synthèse et production

**Périmètre et fichiers :** D07 et production nouvelle ; `analysis/anamu_analysis/realization/`, modules audio existants (`audio_relations`, `spectral_voicing`), rendu PCM, synthèse, bus, effets, automation et mixage. 05 possède la performance symbolique ; 08 exposition des artefacts.

**Lots :**
1. Reprendre analyse acoustique et spectrale ; rendu hors temps réel reproductible depuis performance existante, synthèse algorithmique ou ressources licenciées, pistes et master PCM.
2. Graphe audio versionné avec fréquence, canaux, gain/pan, bus, envois, timbres, effets et automations ; contrôle des crêtes, latence, headroom, ressources et isolation des éventuels plugins.
3. Mesures et critique du rendu (spectre, dynamique, masquage proxy, équilibre, espace), propositions de correction et nouveau rendu ; parcours vocal avec 05, en déclarant les limites du backend.

**Critères de fin :** restituer signal audio et stems, comparer traitements, mesurer un défaut puis vérifier la correction ; versionner paramètres et alignement avec le matériau. Pas de résultat audio prétendu si signal absent, ni de jugement perceptif universel ; limites de voix naturelle et de jouabilité déclarées. G08.

### 07 - Empirique et mémoire

**Périmètre et fichiers :** D12 empirique ; `analysis/anamu_analysis/empirical/`, modules de mémoire/extraction existants, manifestes et dérivés autorisés ; `corpus/opera/`, `corpus/pop/` comme sources selon accès et droits. 02 possède le graphe de décision ; les opérateurs musicaux restent dans leurs domaines.

**Lots :**
1. Inventorier fichiers effectivement accessibles et manifestes, grouper variantes par identité d'œuvre et distinguer modalités, licences, couverture ; extraction versionnée par moteur existant. Préparer ingestion locale privée du Billboard.
2. Distributions, transitions, cooccurrences et statistiques conditionnelles avec dénominateurs, biais et incertitudes ; découverte de motifs/relations, confrontation sur groupes d'œuvres distincts et contre-cas.
3. Mémoire de solutions abstraites paramétrées (rôles, invariants, contexte, provenance), recherche, réinstanciation via noyau, transformation et contrôle de proximité sans reproduction par défaut.

**Critères de fin :** distributions réelles traçables, régularité examinée sur données distinctes, solution abstraite réutilisée dans un contexte nouveau et réévaluée ; provenance, droits et similarité documentés. Billboard : si fichiers non accessibles, avancer sur œuvres autorisées mais signaler cette partie de G06 non démontrée. Ne pas confondre catalogue et fichiers ni popularité et qualité absolue. G06/G10.

### 08 - API et service applicatif

**Périmètre et fichiers :** `analysis/anamu_analysis/application/`, `api/`, persistance, sessions, jobs et artefacts ; manifeste `analysis/pyproject.toml` en coordination avec 09 si extras nécessaires. Façade Python canonique, REST/JSON /v1 OpenAPI facultatif ; SQLite et blobs fichiers, stockage mémoire initial. Pas de règles musicales dans transport/application.

**Lots :**
1. Façade Python pour opérations fines et parcours historiques, révision temporaire ou projet, intention/lock, requête de proposition, adoption et résultats typés ; client de référence indépendant dès J1.
2. Révisions immuables, historique, contrôle de concurrence optimiste, adoption atomique, stockage SQLite, undo par nouvelle révision, erreurs structurées.
3. Exposer progressivement capacités, savoir, analyse/composition/évaluation/transformation/arrangement/performance/rendu, corpus/mémoire, preuves et exports ; REST versionné, jobs bornés, polling/annulation, limites de ressources, sécurité des entrées et isolation, documentation.

**Critères de fin :** client indépendant utilise opérations fines et composées, soumet motif, verrouille, demande variantes, adopte, révise, récupère explications et artefacts ; conflit de révision/annulation sans corruption. Résultats de domaine distincts des erreurs système, capacités absentes déclarées, aucun LLM ni UI obligatoire, versions et graines accessibles. G04/G09/G10.

### 09 - Intégration verticale et clôture

**Périmètre et fichiers :** `analysis/anamu_analysis/engine.py`, `detectors.py`, `cli.py` (coordination avec propriétaires), `analysis/validation/`, preuves transversales `analysis/examples/` ; `AGENTS.md`, `analysis/AGENTS.md`, `README.md`, `analysis/README.md`, `docs/OBJECTIVES.md`, `docs/todo-university-coverage.md`, `analysis/planning/`, `DEFINITION_OF_DONE.md`, en-tête de `AVANCEMENT.md` et autres formulations de phase actives à harmoniser. Préserver contenu et historique, règles de tests/CI et paliers par sujet. Propriétaire de la compatibilité et des preuves intégrées, pas des savoirs des autres agents.

**Lots :**
1. Priorité immédiate : harmoniser les documents normatifs avec goal.md, retirer les interdictions de génération devenues obsolètes sans changer les autorisations tests/CI ; préciser que les anciens critères de couverture restent utiles mais non bloquants pour la composition. Coordonner les zones et références D→C.
2. Relier J1 (harmonisation/contrepoint avec 01/02/03/08), préserver rapport v1 et CLI ; documenter intégration effective et limites. Puis relier J2 (forme, développement, révision et coopération).
3. Relier J3–J5 : arrangement/voix/performance, rendu et critique sonore, mémoire empirique, API externe. Exécuter les parcours musicaux autorisés sur le vrai moteur, examiner résultats, comparer contre-cas et consigner écarts G01–G11.

**Critères de fin :** scénario intégrateur de goal.md (mélodie verrouillée, développement, arrangement, interprétation, audio, critique, révision) avec preuves vocales et empiriques complémentaires ; conflits et limites visibles, compatibilité historique préservée. Les critères des domaines doivent être vérifiés séparément ; un seul scénario ne prouve pas la couverture entière. Pas de clôture avec lacune essentielle ni modification non autorisée de CI. G07/G08/G09/G11.

## Coordination et jalons

Les dépendances ci-dessous sont des besoins de contrat ou d'intégration, jamais des barrières de fin de chantier.

| Chantier | Interfaces à consommer | Peut démarrer indépendamment sur |
|---|---|---|
| 01 | Aucune pour contrat initial | Lecteurs et modèles existants |
| 02 | 01, évaluateurs 03/04 | P0, connaissances et évaluateurs existants |
| 03 | 01/02 | H30, contrepoint écrit et exemples |
| 04 | 01/02, opérations publiques 03 | Motifs/rythmes/réductions existants |
| 05 | 01/02 | Instrumentation, textes, données et performance locale |
| 06 | 01, performance 05 | Audio existant et performance de référence |
| 07 | 01/02, opérations domaines | Manifestes autorisés, rapports existants |
| 08 | 01/02 | Façade des fonctions historiques et adaptateur mémoire |
| 09 | Verticales 01–08 | Harmonisation normative et parcours historiques |

| Jalon | Résultat | Responsables |
|---|---|---|
| J1 | Import, intention et verrouillage ; réalisation harmonique/contrapuntique proposée puis évaluée par le même noyau, adoption client Python. | 01/02/03/08/09 |
| J2 | Motif, rythme, forme ; révision ascendante et objections multi-domaines. | 02/03/04/08/09 |
| J3 | Arrangement, prosodie, interprétation, audio et critique de signal ; cadres musicaux élargis. | 04/05/06/09 |
| J4 | Statistiques, découverte et mémoire réinstanciée ; Billboard selon accès réel. | 07 + domaines |
| J5 | API externe fine et composée, état persistant, révision et scénario intégrateur examiné. | 01–09 |

Jalons chevauchables ; pas de calendrier ni de quotas inventés. Les preuves de chaque domaine restent sous la responsabilité de son agent. Le détail de la traçabilité G01–G11 est dans [architecture.md](architecture.md#traçabilité-des-critères-du-goal).

**Point de vigilance :** GitHub distingue `avancement.md` (ce nouveau plan) et `AVANCEMENT.md` (suivi historique). Ne pas les écraser l'un par l'autre ; sur un système de fichiers insensible à la casse, utiliser des chemins Git explicites via le connecteur. Une consolidation ou un renommage ultérieur doit être coordonné, pas effectué implicitement.
