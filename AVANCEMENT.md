# Avancement des chantiers

Plan bidirectionnel du 14 décembre, état consolidé le **20 décembre 2026**. Références directrices : [goal.md](goal.md), [architecture.md](architecture.md), [définition de clôture](DEFINITION_OF_DONE.md), [audit historique](summary_of_existing_project.md).

| # | Chantier | Statut | Avancement | Agent | Notes |
|---|----------|--------|------------|-------|-------|
| 01 | Modèle, représentation et IO | En cours | — | — | Modèles applicatifs récupérés ; lecteur historique relié au document, temps exacts, IDs et SQLite vérifiés sur 64 notes. Contrats entre représentations à harmoniser. |
| 02 | Savoir, graphe et raisonnement coopératif | En cours | — | — | Catalogue historique conservé, aucun concept des anciennes branches manquant. Registres et opérations de référence récupérés ; coopération musicale générale encore incomplète. |
| 03 | Harmonie et polyphonie | En cours | — | — | Opérateurs harmoniques, sonorités, cadences, mineur, diminutions et guides H13 récupérés. Lectures reliées aux tranches du lecteur historique ; représentations multiples encore à faire converger. |
| 04 | Matériau, rythme et architecture musicale | En cours | — | — | Mécanismes historiques de motifs, rythme et forme conservés ; grilles locales et notation non mesurée intégrées. Développement compositionnel global incomplet. |
| 05 | Arrangement, voix et interprétation | En cours | — | — | Capacités historiques de texture, instrumentation et performance préservées. Parcours prosodie–chant et orchestration générale non livrés. |
| 06 | Acoustique, synthèse et production | En cours | — | — | Prototype de génération/rendu isolé installé : MIDI 24 notes et WAV 5,29 s stéréo à 44,1 kHz exécutés. Parcours audio A08 exécuté sur le MP3 pédagogique existant. Qualité perceptive et AudioGraph de production non établis. |
| 07 | Empirique et mémoire | En cours | — | — | Catalogues, sources et mémoire existants préservés ; pas de nouvelle ingestion privée Billboard ni de découverte empirique générale annoncée. |
| 08 | API et service applicatif | En cours | — | — | Contrats applicatifs, stockage mémoire/SQLite et opérations récupérés ; relecture de 64 événements persistés. API Python partielle ; transport HTTP non livré. |
| 09 | Intégration verticale et clôture | En cours | — | — | Parcours historiques et récupérés exécutés ; traces et archives conservées. J1 vérifie le contrat, ses opérations restent des placeholders ; G01–G11 non clôturés. |


## État de reprise consolidé

Le code historique et les apports récupérables des branches ont été réunis. Le [bilan de consolidation](analysis/recovery/README.md) décrit les sources, les choix, les exécutions et les limites. Les anciens tests et commits restent dans leurs historiques ; les suites musicales n’ont pas été copiées ni exécutées pendant la reprise.

Les neuf chantiers sont **partiellement livrés**, pas remis à zéro et pas déclarés terminés. « — » signifie avancement non chiffré : le nombre de fichiers ou la réussite d’un exemple ne donnent pas un pourcentage global. Les agents doivent reprendre les composants présents et les lacunes décrites, sans réécrire le moteur ni refaire les preuves déjà suffisantes.

Composants récupérés : `analysis/anamu/` (opérateurs et objets applicatifs), `analysis/anamu_analysis/application_bridge.py` (lecteur/analyseur historique vers document et lectures de sonorités), `analysis/anamu_pipeline/` (prototype alternatif explicite). Le moteur historique reste l’entrée principale. Les chemins des briefs ci-dessous restent des cibles d’évolution ; ils ne justifient pas de recréer un modèle ou un stockage existant.

## Règles de reprise et coordination

- Le 14 décembre, le propriétaire a explicitement autorisé le développement simultané de l'analyse et de la composition, y compris les réalisations originales nécessaires aux capacités. Les anciennes portes L01–L05 ne bloquent plus cette évolution. Les autres règles (notamment tests/CI, droits, provenance et preuve musicale) restent inchangées. Les documents historiques contradictoires doivent être harmonisés sans perdre leur historique.
- Les neuf chantiers correspondent exactement à C01–C09 de l'architecture. Les sujets historiques D01–D13 et leurs paliers restent dans [analysis/progress/HISTORIQUE.md](analysis/progress/HISTORIQUE.md), distinct de ce tableau des nouveaux périmètres. Ne pas renommer leurs IDs ni remettre leurs acquis à zéro. La collision de casse a été supprimée pendant la consolidation : un seul AVANCEMENT.md à la racine, historique séparé sous analysis/progress/.
- « — » signifie non évalué, pas 0 %. Aucun audit de clôture des nouveaux périmètres n'a encore été effectué par le planificateur. Les agents reprennent les preuves existantes et établissent un pourcentage justifié par le travail restant, conformément à la définition de clôture ; aucune moyenne mécanique des anciens paliers. 100 % exige couverture essentielle, opération réelle, robustesse, intégration, preuve examinée et livraison sur main.
- Chaque agent utilise exactement le titre de son brief comme titre de conversation. Les URL de conversations ne sont pas fournies ni vérifiées : remplacer le tiret par le lien réel dès qu'il existe. Ne pas inventer d'URL. Les statuts possibles sont À faire, En cours, Bloqué, Terminé ; préciser les blocages partiels et avancer sur les capacités indépendantes.
- Chaque agent modifie ses modules et sa ligne de suivi seulement, ainsi que ses sujets historiques si nécessaire. C01 possède le modèle partagé, C02 le catalogue et le raisonnement, C08 le contrat externe et la transaction, C09 le moteur historique et les preuves transversales. Coordonner les modifications des fichiers communs avec leur propriétaire ; relire main et préserver les modifications concurrentes avant fusion. Lots utiles intégrés à main via GitHub.
- Les chemins sous `analysis/anamu_analysis/` indiqués ci-dessous sont des zones cibles, non une obligation de déplacer les modules existants. Réutiliser le code et les preuves, n'ajouter des abstractions qu'au besoin. Ne pas créer, modifier ou exécuter de suites de tests sans autorisation distincte ; utiliser les parcours musicaux autorisés et examiner leurs résultats. Aucune dépendance obligatoire à un LLM.


- **Un seul propriétaire de développement par chantier :** avant tout lancement, vérifier la colonne Agent et reprendre la conversation attribuée si elle existe. En cas d'attribution concurrente, coordonner le relais avant de modifier les mêmes modules ; ne pas créer de nouveaux identifiants ni écraser les liens existants.

- **Arbitrage des sujets historiques partagés (D12/D13) :** C01 possède les modèles, coordonnées et conversions de D13 ; C02 possède ses contrats de raisonnement, de preuve et d'invalidation. Pour D12, C07 possède les observations de corpus, la découverte et les solutions mémorisées ; C02 possède leur exploitation dans les décisions, les attentes et la révision coopérative. C09 coordonne les preuves transversales et la compatibilité, sans dupliquer ces implémentations. Lorsqu'un sujet historique traverse ces frontières, désigner un seul responsable de sa ligne historique et référencer les contributions des autres, plutôt que clôturer ou compter deux fois le même sujet. Les contrats de production et de consommation sont distincts de la preuve d'intégration.

## Briefs

### 01 - Modèle, représentation et IO

**Fichiers :** `analysis/anamu_analysis/model/`, `adapters/`, lecteurs existants dont `midi_io.py`, `analysis/pyproject.toml` (coordonné) ; D13 et contrat P0. Propriété des identités, coordonnées, alignements, schémas d'intention/contrainte/lock/patch et validation structurelle ; C08 possède la transaction.

**Premier lot :** adapter des événements existants en objets à identité stable, temps noté exact, portées et provenance ; ajouter intention, patch et verrouillage consommables par C02/C08. Étendre par besoin vers partition, performance, texte et audio, en préservant les formats historiques.

**Fin :** import/édition/export démontrés, identités et protections directes/indirectes préservées, différences d'horloge et pertes déclarées ; contre-cas de voix/graphie absente et cadre non tonal. Couvrir les formats pertinents et préserver les IDs historiques. G01/G02/G04/G09/G11. Aucune dépendance initiale ; publier le contrat minimal avant extension.

### 02 - Savoir, graphe et raisonnement coopératif

**Fichiers :** `analysis/anamu_analysis/knowledge.py`, `analysis/knowledge/`, `analysis/architecture/CONTRATS_PREUVES_ET_RAISONNEMENT.md`, `analysis/anamu_analysis/{graph,operations,reasoning}/` ; D12/D13 transversaux.

**Premier lot :** exposer un évaluateur musical existant comme opération commune, distinguer observations/interprétations/contraintes, intégrer routes de preuve ET/OU et invalidation. Agenda et recherche bornée sur patchs, puis objections, alternatives et arbitrage entre agents algorithmiques. Pas de duplication de théorie, pas d'écriture directe dans l'état canonique.

**Fin :** lectures concurrentes et révision sur preuve nouvelle, coopération réelle de deux domaines, propagation ascendante/descendante, comparaison stricte/convention/préférence, verrouillages respectés, arrêt reproductible et distinction incompatibilité démontrée/recherche épuisée/donnée manquante. G01–G05/G07/G10. Démarrer sur les modèles/évaluateurs actuels, adopter le contrat C01 progressivement.

### 03 - Harmonie et polyphonie

**Fichiers :** `analysis/anamu_analysis/harmonic_intent.py`, modules existants d'harmonie, contrepoint et conduite des voix ; extensions `domains/` correspondantes, preuves de D01/D02 dans `analysis/examples/` et `analysis/validation/`. Ne pas éditer le registre central sans C02/C09.

**Premier lot :** réutiliser H30 et les évaluateurs contrapuntiques pour proposer cadences, harmonisations, voicings et voix complémentaires. Traiter les lacunes essentielles D01/D02 plutôt que répéter les preuves des sujets clos.

**Fin :** mêmes relations effectivement employées pour observer, construire, transformer et critiquer ; mélodie verrouillée et plusieurs réalisations, substitution versus intention littérale, conduite des voix, conflit et correction expliqués. Couvrir les savoirs essentiels tonals, chromatiques, jazz et polyphoniques attestés. G01–G05/G08. Opérations pures immédiatement possibles ; intégration par C01/C02.

### 04 - Matériau, rythme et architecture musicale

**Fichiers :** modules existants de motifs, mélodie, rythme, métrique, forme, réduction, systèmes modaux/post-tonals et contexte stylistique dans `analysis/anamu_analysis/`, extensions `domains/` et preuves D03/D04/D05/D09/D10. Les règles harmoniques restent chez C03.

**Premier lot :** reprendre segmentation et transformations existantes ; développer une cellule en phrase et variations, représenter plan formel, attentes et tension ; permettre la révision du plan à partir du détail. Auditer les domaines historiques non évalués.

**Fin :** développement ascendant/descendant, variations conservant invariants, opérations métriques précises, formes et hiérarchies concurrentes, trajectoire et révision locale/globale démontrées ; contre-cas hors tonalité conventionnelle et cadres historiques conditionnels. Couvrir les savoirs essentiels attestés. G01–G03/G05/G08. Avancer sur primitives actuelles ; relations C03 via contrat C02.

### 05 - Arrangement, voix et interprétation

**Fichiers :** modules instrumentation, texture, voix/texte, dramaturgie, performance et geste dans `analysis/anamu_analysis/` et `domains/`, sources `docs/courses/`, couples MIDI–paroles `corpus/opera/` en lecture ; D06/D08/D11. C06 possède le DSP, C05 le plan d'arrangement/performance.

**Premier lot :** recenser capacités et contraintes instrumentales existantes, distribuer des rôles/notes, aligner syllabes et rythmes et produire une performance articulée, nuancée et contextualisée.

**Fin :** mélodie verrouillée réorchestrée pour effectifs distincts, conflit de registre et faisabilité signalés, parcours texte–prosodie–chant révisable après changement de texte/rythme, phrasé, microtiming et expression reproductibles. Limites du MIDI et du jugement de jouabilité/écoute explicites ; collaborer avec C06 pour la voix sonore. G05/G07/G08. Démarrer sur les matériaux disponibles et publier le contrat de performance avec C01.

### 06 - Acoustique, synthèse et production

**Fichiers :** `analysis/anamu_analysis/realization/`, modules existants audio (dont `audio_relations`, `spectral_voicing`), adaptateurs PCM, preuves D07 et nouveaux parcours de rendu. Contrat AudioGraph avec C01/C05 ; ne pas construire de DAW.

**Premier lot :** analyser des signaux existants, rendre une performance hors temps réel avec pistes/bus, mesures et alignement ; enrichir synthèse, timbre, effets, automation, mixage et spatialisation selon les besoins et ressources licenciées.

**Fin :** audio et stems réels reproductibles, versionnement du plan et des paramètres, comparaison de variantes, défaut mesuré puis correction réévaluée, limites perceptives et de ressources déclarées. Compléter le parcours vocal avec C05. G08/G10. Les entrées audio existantes permettent de travailler indépendamment du rendu compositionnel ; pas de promesse de rendu naturel non démontré.

### 07 - Empirique et mémoire

**Fichiers :** `analysis/anamu_analysis/empirical/`, manifestes `corpus/pop/`, `corpus/opera/`, `docs/data/`, modules de mémoire existants (D12 empirique). C02 possède la logique d'arbitrage ; C07 possède extraction, statistiques, découverte et mémoire.

**Premier lot :** inventorier les fichiers réellement disponibles et droits, grouper variantes par œuvre, extraire via moteur existant et produire distributions conditionnelles avec dénominateurs ; préparer ingestion privée Billboard sans publier les sources.

**Fin :** statistiques contextualisées et versionnées, découverte de régularité confrontée à des œuvres distinctes, mémoire abstraite paramétrée réinstanciée puis transformée/évaluée dans un nouveau contexte ; provenance, données manquantes, biais, incertitude et proximité avec sources explicités. G06/G10. Catalogue ≠ corpus acquis : si fichiers Billboard absents, poursuivre sur œuvres autorisées, laisser la partie Billboard bloquée et ne pas déclarer G06 entièrement acquis.

### 08 - API et service applicatif

**Fichiers :** `analysis/anamu_analysis/{application,api}/`, `analysis/pyproject.toml` (coordonné), documentation du contrat, client de référence. Propriété de la façade Python, du REST /v1, du stockage et de l'adoption atomique, pas des règles musicales.

**Premier lot :** façade Python sur opérations existantes, révisions/patchs/verrouillages et résultats typés ; adapter ensuite REST/JSON OpenAPI, persistance mémoire puis SQLite, fichiers d'artefacts, travaux longs bornés, annulation, concurrence optimiste et sécurité.

**Fin :** client indépendant capable d'importer, analyser finement, poser intention et lock, demander/évaluer des variantes, adopter, modifier et réviser, récupérer explications et artefacts. Conflits de révision, annulation, droits et indisponibilité explicites. Opérations composables sans projet persistant lorsque pertinent ; aucun écran ou LLM requis. G04/G09/G10. Démarrer sur fonctions existantes et intégrer les contrats C01/C02 progressivement.

### 09 - Intégration verticale et clôture

**Fichiers :** `analysis/anamu_analysis/{engine,detectors,cli}.py` (coordonnés), `analysis/validation/`, `analysis/examples/` pour preuves transversales, documents de pilotage (AGENTS, README, objectifs, plans historiques, définition de clôture). Préserver rapport historique v1, CLI et site pédagogique. C09 ne réimplémente pas les domaines.

**Premier lot :** vérifier harmonisation normative avec la décision de goal.md, cartographier les D01–D13 existants sans réinitialisation, assembler une première verticale import–lock–proposition–évaluation–adoption depuis client Python. Les parcours historiques peuvent être adaptés dès maintenant.

**Fin :** parcours externes de référence G01–G11, mélodie verrouillée, développement, arrangement, interprétation, audio, critique, modification d'intention et révision ou conflit explicite ; preuves complémentaires vocales et empiriques, résultats réellement examinés et limites tracées. Compatibilité des anciens parcours préservée ; pas de clôture globale si un domaine essentiel est absent. Dépend des livraisons partielles C01–C08, jamais de leur clôture préalable.

## Contrats de passage entre chantiers

Ces échanges sont les premiers incréments du contrat cible d'architecture, non des capacités déjà livrées. Chaque producteur publie des exemples d'entrées/sorties et les limites connues ; les consommateurs peuvent utiliser des adaptateurs locaux tant que le contrat minimal est en cours de livraison.

| Producteur | Contrat / livrable de passage | Consommateurs |
|---|---|---|
| 01 | Identités stables, snapshot en lecture seule, coordonnées, portée, intention, verrouillages directs/indirects et patch isolé | En cours | — | — | Modèles applicatifs récupérés ; lecteur historique relié au document, temps exacts, IDs et SQLite vérifiés sur 64 notes. Contrats entre représentations à harmoniser. |
| 02 | Catalogue versionné, TaskRequest, ObservationResult, ProposalResult, Objection, RevisitRequest ; routes de preuve et invalidation | En cours | — | — | Catalogue historique conservé, aucun concept des anciennes branches manquant. Registres et opérations de référence récupérés ; coopération musicale générale encore incomplète. |
| 03 / 04 | Opérations pures de réalisation harmonique, développement motivique et contraintes de forme, sans import privé réciproque | 02, 05, 08, 09 |
| 05 | Plan d'arrangement et performance versionnés, alignement texte/temps, objections de faisabilité | En cours | — | — | Capacités historiques de texture, instrumentation et performance préservées. Parcours prosodie–chant et orchestration générale non livrés. |
| 06 | Plan de production AudioGraph, mesures, artefacts audio/stems et limites perceptives | En cours | — | — | Prototype de génération/rendu isolé installé : MIDI 24 notes et WAV 5,29 s stéréo à 44,1 kHz exécutés. Parcours audio A08 exécuté sur le MP3 pédagogique existant. Qualité perceptive et AudioGraph de production non établis. |
| 07 | Statistiques contextualisées et mémoire abstraite avec édition du corpus, provenance et incertitude | En cours | — | — | Catalogues, sources et mémoire existants préservés ; pas de nouvelle ingestion privée Billboard ni de découverte empirique générale annoncée. |
| 08 | Adoption atomique, façade Python/REST, révisions, idempotence, état des runs et manifestes d'artefacts | En cours | — | — | Contrats applicatifs, stockage mémoire/SQLite et opérations récupérés ; relecture de 64 événements persistés. API Python partielle ; transport HTTP non livré. |
| 09 | Parcours d'intégration réellement exécutés et examinés ; écarts G01–G11 et compatibilité historique | En cours | — | — | Parcours historiques et récupérés exécutés ; traces et archives conservées. J1 vérifie le contrat, ses opérations restent des placeholders ; G01–G11 non clôturés. |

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
| 01 | D13 : 5/14 ; lecteurs et coordonnées existants | En cours | — | — | Modèles applicatifs récupérés ; lecteur historique relié au document, temps exacts, IDs et SQLite vérifiés sur 64 notes. Contrats entre représentations à harmoniser. |
| 02 | P0, compilateur de savoir ; D12 non évalué | En cours | — | — | Catalogue historique conservé, aucun concept des anciennes branches manquant. Registres et opérations de référence récupérés ; coopération musicale générale encore incomplète. |
| 03 | D01 : 5/39 ; D02 : 27/28 | En cours | — | — | Opérateurs harmoniques, sonorités, cadences, mineur, diminutions et guides H13 récupérés. Lectures reliées aux tranches du lecteur historique ; représentations multiples encore à faire converger. |
| 04 | D03 : 18/30 ; D04 : 17/33 ; D05/D09/D10 non évalués | En cours | — | — | Mécanismes historiques de motifs, rythme et forme conservés ; grilles locales et notation non mesurée intégrées. Développement compositionnel global incomplet. |
| 05 | D06/D08/D11 non évalués ; corpus opéra et paroles | En cours | — | — | Capacités historiques de texture, instrumentation et performance préservées. Parcours prosodie–chant et orchestration générale non livrés. |
| 06 | D07 non évalué ; relations audio existantes | En cours | — | — | Prototype de génération/rendu isolé installé : MIDI 24 notes et WAV 5,29 s stéréo à 44,1 kHz exécutés. Parcours audio A08 exécuté sur le MP3 pédagogique existant. Qualité perceptive et AudioGraph de production non établis. |
| 07 | D12 empirique non évalué ; catalogue pop et corpus opéra | En cours | — | — | Catalogues, sources et mémoire existants préservés ; pas de nouvelle ingestion privée Billboard ni de découverte empirique générale annoncée. |
| 08 | CLI et fonctions Python ; service HTTP non identifié par l'audit | En cours | — | — | Contrats applicatifs, stockage mémoire/SQLite et opérations récupérés ; relecture de 64 événements persistés. API Python partielle ; transport HTTP non livré. |
| 09 | Moteur, CLI et validations historiques | En cours | — | — | Parcours historiques et récupérés exécutés ; traces et archives conservées. J1 vérifie le contrat, ses opérations restent des placeholders ; G01–G11 non clôturés. |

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
| 01 | Adapter un événement MIDI existant et vérifier ses coordonnées, son identité et ses protections. | En cours | — | — | Modèles applicatifs récupérés ; lecteur historique relié au document, temps exacts, IDs et SQLite vérifiés sur 64 notes. Contrats entre représentations à harmoniser. |
| 02 | Envelopper un évaluateur existant dans une opération de lecture seule et documenter ses dépendances. | En cours | — | — | Catalogue historique conservé, aucun concept des anciennes branches manquant. Registres et opérations de référence récupérés ; coopération musicale générale encore incomplète. |
| 03 | Réaliser plusieurs harmonisations d'une voix à partir des primitives existantes, puis les évaluer. | En cours | — | — | Opérateurs harmoniques, sonorités, cadences, mineur, diminutions et guides H13 récupérés. Lectures reliées aux tranches du lecteur historique ; représentations multiples encore à faire converger. |
| 04 | Développer et transformer une cellule avec les opérateurs existants. | En cours | — | — | Mécanismes historiques de motifs, rythme et forme conservés ; grilles locales et notation non mesurée intégrées. Développement compositionnel global incomplet. |
| 05 | Construire une attribution instrumentale et un alignement texte/rythme sur des données existantes. | En cours | — | — | Capacités historiques de texture, instrumentation et performance préservées. Parcours prosodie–chant et orchestration générale non livrés. |
| 06 | Analyser un signal PCM disponible et produire un rendu instrumental borné. | En cours | — | — | Prototype de génération/rendu isolé installé : MIDI 24 notes et WAV 5,29 s stéréo à 44,1 kHz exécutés. Parcours audio A08 exécuté sur le MP3 pédagogique existant. Qualité perceptive et AudioGraph de production non établis. |
| 07 | Vérifier les manifestes, droits et identités d'œuvres, puis extraire une caractéristique avec le moteur existant. | En cours | — | — | Catalogues, sources et mémoire existants préservés ; pas de nouvelle ingestion privée Billboard ni de découverte empirique générale annoncée. |
| 08 | Exposer une opération existante derrière la façade Python sans transport obligatoire. | En cours | — | — | Contrats applicatifs, stockage mémoire/SQLite et opérations récupérés ; relecture de 64 événements persistés. API Python partielle ; transport HTTP non livré. |
| 09 | Identifier les restrictions historiques devenues obsolètes et les parcours existants à préserver. | En cours | — | — | Parcours historiques et récupérés exécutés ; traces et archives conservées. J1 vérifie le contrat, ses opérations restent des placeholders ; G01–G11 non clôturés. |

Pour les points de composition partagés, C02 coordonne l'enregistrement des opérations, C08 l'adoption atomique et l'exposition externe, et C09 l'adaptation du registre de détecteurs et de la CLI historiques. Si un contrat manque, documenter l'adaptateur provisoire, le consommateur concerné et la migration attendue ; ne pas créer un second contrat canonique. Une fois le lot intégré, l'agent renseigne son état réel et les références de preuve dans le tableau, sans modifier les statuts des autres chantiers.

**Dépendances du package :** C09 coordonne les modifications de `analysis/pyproject.toml` proposées par les domaines (notamment les extras audio de C06 et serveur de C08). Aucun ajout de dépendance facultative ne doit rendre les opérations symboliques historiques inutilisables sans cet extra.
