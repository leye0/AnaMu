# Avancement des chantiers

> Plan de reprise bidirectionnelle — 14 décembre 2026. Références : [goal.md](goal.md) (`795da16569b9ed0cc09ca31e411ef88ea62a9ae5`), [architecture.md](architecture.md) (`95dc6413c72f26d4a60f57e95a751dc007e7ae48`), [état des lieux](summary_of_existing_project.md), [Definition of Done](DEFINITION_OF_DONE.md).
>
> La décision du propriétaire ouvre la composition, la critique et la transformation dès maintenant, en parallèle de l'analyse. Le noyau musical commun, l'API externe et la cocomposition interactive sont le produit ; aucun LLM obligatoire, aucun DAW propriétaire. Les anciennes portes L01–L05 ne bloquent plus les livraisons bidirectionnelles. Les règles de provenance, d'exécution musicale et de tests/CI restent applicables.

| # | Chantier | Statut | Avancement | Agent | Notes |
|---|----------|--------|------------|-------|-------|
| 01 | Modèle, représentation et IO | À reprendre | — % | — | D13 ; modèles, coordonnées et lecteurs existants |
| 02 | Savoir, graphe et raisonnement coopératif | À reprendre | — % | — | D12/D13 transversal ; P0 et savoir existants |
| 03 | Harmonie et polyphonie | À reprendre | — % | — | D01/D02 ; H30 et C28 réutilisables, nombreuses preuves |
| 04 | Matériau, rythme et architecture musicale | À reprendre | — % | — | D03/D04/D05/D09/D10 ; transformations et rythmes avancés |
| 05 | Arrangement, voix et interprétation | À reprendre | — % | — | D06/D08/D11 ; état détaillé à établir |
| 06 | Acoustique, synthèse et production | À reprendre | — % | — | D07 ; analyse PCM existante, rendu/production à développer |
| 07 | Empirique et mémoire | À reprendre | — % | — | D12 empirique ; corpus et manifestes, accès Billboard à vérifier |
| 08 | API et service applicatif | À faire | 0% | — | Nouvelle couche produit ; CLI et fonctions Python à réutiliser |
| 09 | Intégration verticale et clôture | À reprendre | — % | — | D01–D13 transversal ; rapports, workflows et CLI existants |

## Règles de pilotage

- Les IDs du plan (01–09, C01–C09 dans architecture.md) ne remplacent pas les IDs D01–D13 ni les IDs locaux H, C, M, R, A de [AVANCEMENT.md](AVANCEMENT.md). Ce dernier conserve **intégralement** les sujets analytiques, paliers et preuves historiques. Par exemple le sujet contrapuntique C08 n'est pas le chantier 08. Les deux fichiers ont volontairement des capitalisations différentes : utiliser leurs chemins exacts dans le connecteur GitHub ; attention aux checkouts sur systèmes insensibles à la casse.
- Les pourcentages ci-dessus portent sur les nouveaux périmètres bidirectionnels. « — % » signifie non évalué, et non zéro. Les acquis ne sont pas annulés. Le 0% du 08 signifie que la nouvelle couche produit n'est pas constatée livrée par l'audit, non que l'API Python historique est inexistante. Aucun pourcentage global déduit des paliers anciens. Chaque agent établit son premier palier motivé au premier lot en vérifiant le code et les preuves.
- Échelle de maturité selon [AVANCEMENT.md](AVANCEMENT.md) et [DEFINITION_OF_DONE.md](DEFINITION_OF_DONE.md). À chaque lot intégré, mettre à jour sa seule ligne (statut, pourcentage, notes : preuve/PR, manque essentiel, prochain résultat), conserver les lignes des autres et relire le blob courant avant modification. Le 100% exige couverture essentielle, capacité réelle, robustesse, intégration, preuve examinée et livraison. Ne pas imposer un nombre arbitraire de cas, ni prolonger pour une variante marginale.
- Les titres de conversations sont exactement « NN - Titre du chantier » tels qu'affichés dans les briefs. Agent = lien de conversation vérifié dès sa création/communication ; aucun lien connu pour ces nouveaux chantiers au moment du plan. Ne pas inventer d'URL ni réassigner automatiquement les anciens agents.
- Toutes les opérations de repo passent par le connecteur GitHub ; lots utiles intégrés sur main, par PR si nécessaire. Relire goal.md, architecture.md, AGENTS.md, analysis/AGENTS.md et la définition de clôture avant le développement. Utiliser les workflows musicaux autorisés et examiner les sorties ; aucune nouvelle autorisation de créer/modifier/exécuter des suites de tests ni de modifier la CI existante.
- Les zones indiquées sous `analysis/anamu_analysis/` sont exclusives en écriture pour les nouveaux modules. Les chemins de sous-packages sont des cibles, pas des fichiers prétendument existants. Les fichiers historiques partagés (`engine.py`, `detectors.py`, `cli.py`, registres communs, manifeste Python) ont un propriétaire d'intégration ; proposer des changements ciblés à celui-ci, pas de réécriture concurrente. Les fiches et corpus sont des entrées en lecture seule pour le moteur.
- Commencer par une capacité musicale réutilisable, pas un framework général. Chaque lot utile est une verticale dans le domaine (observer/interpréter et proposer/transformer/évaluer lorsque musicalement pertinent), avec preuve et limites. Un savoir descriptif ou historique n'est pas forcément génératif. Préserver les sujets clos, étendre explicitement leur périmètre si nécessaire.

## Briefs

### 01 - Modèle, représentation et IO

**Mission :** propriétaire des représentations communes et adaptateurs ; garantir que le moteur peut lire, éditer, identifier et restituer les objets musicaux sans confondre leurs modalités. G01, G02, G04, G09, G11 ; reprend D13 pour les représentations.

**Fichiers concernés :** `analysis/anamu_analysis/model/`, `adapters/` (cibles), lecteurs historiques dont `midi_io.py`, adaptateurs notation/MusicXML/Humdrum/DCML, codecs et contrats de coordonnées dans `analysis/architecture/`. Exemples et preuves de ce domaine dans `analysis/examples/` et `analysis/validation/`. C09 détient l'intégration des points d'entrée historiques.

**Lots :**
1. Extraire un contrat minimal exploitable : identités stables, événements, parties/voix, ancrages et intervalles temporels, rationnels exacts, provenance et modalités connues. Adapter le MIDI et une partition existante sans conversion destructive.
2. Représenter intentions, préférences, contraintes, verrouillages et patchs typés ; valider préconditions et intégrité, y compris effets indirects et suppressions. Fournir un codec JSON versionné et une interface pure pour C02/C08.
3. Étendre aux structures multiscalaires, accordages non 12-TET, texte, performance, alignements et AudioGraph ; import/export explicite avec rapports de pertes. Préserver les lecteurs existants et IDs de concepts.

**Critères de fin :** import/édition/restitution d'entrées pertinentes, conservation des identités et des locks, distinction entre note écrite et sonnante, horloges et données inconnues ; contre-cas de graphie/voix absente et cadre non tonal ; formats effectivement pris en charge annoncés et pertes explicites ; contrats intégrés aux opérations et à la façade. Couvrir les besoins essentiels des domaines, pas tous les formats imaginables.

**Dépendances :** aucune pour les modèles de base. C08 possède transactions/persistance et contrôle d'autorité ; C02 possède invalidation de raisonnement ; C05/C06 consomment performance et AudioGraph. Publier le noyau minimal tôt, étendre de façon compatible.

### 02 - Savoir, graphe et raisonnement coopératif

**Mission :** moteur commun d'opérations, preuves et agents algorithmiques ; rendre la connaissance mobilisable dans les deux sens, avec recherche et révision multi-domaines bornées. G01–G05, G07, G10 ; D12/D13 transversaux.

**Fichiers concernés :** `analysis/anamu_analysis/knowledge.py`, `analysis/knowledge/`, `analysis/anamu_analysis/graph/`, `operations/`, `reasoning/` (cibles), `analysis/architecture/CONTRATS_PREUVES_ET_RAISONNEMENT.md`. Ne pas recréer un registre parallèle ; les propriétaires des domaines fournissent leurs opérateurs et propositions d'assertions.

**Lots :**
1. Adapter P0 et un évaluateur existant au catalogue d'opérations : ID/version, modes, portée, paramètres, conditions, preuve et limites. Distinguer savoir durable, graphe d'œuvre, preuves et exécution.
2. Agenda, index inverses et invalidation versionnée ; routes ET/OU, alternatives, objections, dépendances strictes/facultatives, inconnus ; cycles d'interprétation sans preuve circulaire.
3. Recherche sur propositions de patchs (propagation, retour arrière, beam ou stratégie adaptée) ; arbitrage explicable, comparateur multidimensionnel, budgets et seed ; contraintes strictes/locks avant préférences, conventions et empirique.
4. Révision ascendante/descendante et coopération : demandes de preuves, conflits inter-domaines, détection d'oscillations, résultats partiels et terminaison explicite.

**Critères de fin :** une relation réelle observée, proposée et évaluée via la même sémantique ; alternatives harmoniques départagées et révisées après nouvelle preuve ; deux modules échangent propositions/objections et une décision supérieure est réexaminée ; contraintes incompatibles, preuve manquante et budget épuisé distingués ; replay reproductible et locks préservés. Pas de score esthétique universel, ni de LLM obligatoire.

**Dépendances :** contrats minimaux 01, opérateurs 03/04 ; commencer avec les évaluateurs existants et un adaptateur en mémoire. C07 détient l'extraction et découverte empirique, pas la politique d'arbitrage ; C08 détient l'adoption persistante.

### 03 - Harmonie et polyphonie

**Mission :** convertir le savoir harmonique et contrapuntique en intelligence de réalisation, transformation et critique, à partir des acquis D01/D02. G01–G05.

**Fichiers concernés :** `analysis/anamu_analysis/harmonic_intent.py`, modules harmoniques, intervalliques, de contrepoint et conduite des voix existants ; extensions sous `domains/` dédiées à ces phénomènes. [Preuve H30](analysis/examples/harmonic-intent-third-relations-execution.md), [C28](analysis/examples/contrapuntal-intentions-execution.md), [AVANCEMENT.md](AVANCEMENT.md) D01/D02, fiches sources correspondantes. Registre/détecteurs communs coordonnés avec 02/09.

**Lots :**
1. Reprendre H30 et C28 sans réécrire les évaluateurs ; proposer cadences, harmonisations et voix complémentaires paramétrées, puis les analyser avec les relations existantes. Préserver note/voix verrouillée ; distinguer littéral, substitution et incompatibilité.
2. Développer voicings, voix indépendantes, dissonances contextualisées, imitation, modulations et réharmonisation ; corrections localisées, variantes et comparaison des effets.
3. Traiter les lacunes essentielles D01/D02, dont chromatisme, jazz et interactions polyphoniques attestées ; fédérer les opérateurs au catalogue commun.

**Critères de fin :** mêmes relations utilisées en analyse et réalisation ; plusieurs solutions distinctes sous contraintes ; cas littéral, substitution, conflit et correction examinés ; faisabilité de voix et conventions stylistiques distinguées ; couverture des apprentissages essentiels D01/D02 et lacunes documentées sans rouvrir les sujets déjà clos pour leur seul sens analytique.

**Dépendances :** 01/02 au niveau des contrats ; démarrer par fonctions pures sur modèles actuels. 04 demande les évaluations via catalogue, pas import privé.

### 04 - Matériau, rythme et architecture musicale

**Mission :** relier mélodie, motifs, rythme, métrique, temporalité, forme, hiérarchie, réduction, systèmes modaux/post-tonaux et cadres historiques/stylistiques. D03/D04/D05/D09/D10 ; G01–G03, G05, G08.

**Fichiers concernés :** modules motifs, transformations, rythme/métrique, `pulse_relations.py`, `pulse_observations.py`, segmentation et réduction existants ; `domains/` pour matériau, rythme, forme et cadres stylistiques ; preuves et sources D03/D04/D05/D09/D10. Les primitives temporelles génériques relèvent de 01, la décision de performance de 05.

**Lots :**
1. Réemployer transformations motiviques et relations rythmiques attestées ; proposer variations et complétion de phrase sous invariants et contraintes métriques. Réaliser la critique avec les mêmes mesures et alternatives.
2. Plans formels, sections, retours, hiérarchies, réductions, trajectoires de tension, transformations locales et transitions ; une observation ascendante doit pouvoir réviser le plan.
3. Intégrer les systèmes modaux, post-tonaux, contemporains et traditions attestées ; distinguer style/histoire d'une prescription universelle. Évaluer D05/D09/D10 sans supposer qu'ils sont vides ; achever les lacunes essentielles D03/D04.

**Critères de fin :** développement ascendant et descendant d'un matériau ; variation contrôlée conservant ses invariants ; distinction métriques concurrentes, révision justifiée d'une décision formelle ; contre-cas hors tonalité conventionnelle ; savoir essentiel réellement mobilisé dans les sens pertinents, limitations perceptives/contextuelles indiquées.

**Dépendances :** 01/02 ; 03 via opérations harmoniques publiques pour les interactions utiles. Le développement de motifs et rythme peut commencer indépendamment.

### 05 - Arrangement, voix et interprétation

**Mission :** transformer le document musical en arrangement et performance expressifs, sans absorber le moteur DSP ; intégrer texte, chant et dramaturgie. D06/D08/D11 ; G05, G07, G08.

**Fichiers concernés :** modules instrumentation, texture, orchestration, expressivité, geste, paroles/prosodie existants ; `domains/` dédiés ; composantes symboliques de performance en coordination avec 01 ; références pédagogiques et corpus opéra en lecture seule. Pas d'implémentation de mixage/synthèse (06).

**Lots :**
1. Examiner les acquis et formaliser rôles, tessitures, registres, textures, doublures, contraintes de jouabilité conditionnelles ; proposer une redistribution en préservant le matériau.
2. Segmenter/aligner texte, syllabes/phonèmes et événements sur données disponibles ; proposer et critiquer accentuation, mélismes, souffle, déclamation, structure et dramaturgie, sans inventer voix ou alignement.
3. Produire performance versionnée : articulations, nuances, phrasé, rubato, microtiming et gestes selon cadre ; traduire les décisions vers contrat de rendu et demander correction si une mesure le justifie.

**Critères de fin :** mélodie verrouillée arrangée pour effectifs distincts, conflit de tessiture/texture ou jouabilité signalé ; parcours vocal où changement de texte/rythme déclenche révision ; performance expressive reproductible exportable à 06 ; distinctions entre encodage, faisabilité physique, rendu vocal et jugement d'écoute. Couverture essentielle D06/D08/D11 examinée.

**Dépendances :** 01/02 ; 03/04 seulement pour évaluations musicales pertinentes. 06 reçoit la performance ; 05 ne se bloque pas sur le rendu.

### 06 - Acoustique, synthèse et production

**Mission :** réaliser et analyser le signal, de la synthèse au mixage, et proposer des révisions reliées au document. D07 et production nouvelle ; G08.

**Fichiers concernés :** `analysis/anamu_analysis/audio_relations.py`, `spectral_voicing.py`, autres modules PCM/spectre, `realization/` (cible : synthèse, DSP, pistes/bus, effets/automation, export), preuves de rendu. C01 détient les contrats Performance/AudioGraph, C05 les décisions de jeu ; actifs audio licenciés seulement.

**Lots :**
1. Réutiliser mesures existantes et définir un parcours PCM hors temps réel reproductible, synthèse algorithmique simple/adaptateur autorisé, pistes, format et alignements ; comparaison de niveaux/spectres.
2. Développer timbres, enveloppes, effets, routage, bus, automation, spatialisation, mixage et export stems/master ; headroom, latence et ressources déclarés, boucles interdites hors effets explicitement bornés.
3. Relier mesures et limites perceptives aux événements et paramètres ; proposer corrections de signal, puis réévaluer. Étendre le rendu vocal avec 05 si données/capacités disponibles, sans promettre un chant naturel.

**Critères de fin :** vrai rendu audio (pas seulement MIDI) depuis performance, stems/master, comparaison de traitements, défaut mesuré puis correction réexaminée ; graphe, paramètres et versions reproductibles, droits et limites d'écoute explicites. Couvrir savoir essentiel D07 et production, indépendamment d'un DAW, du temps réel ou de plugins propriétaires obligatoires.

**Dépendances :** 01 pour contrats, 05 pour performance et révision de jeu ; commencer sur audio/performances déjà disponibles.

### 07 - Empirique et mémoire

**Mission :** statistiques contextualisées, découverte vérifiable et mémoire abstraite de solutions, réutilisables par le noyau. D12 empirique ; G06, G10.

**Fichiers concernés :** `analysis/anamu_analysis/empirical/` (cible), modules de mémoire existants, adaptateurs aux manifestes `corpus/opera/`, `corpus/pop/` et exemples pédagogiques en lecture seule, dérivés autorisés dans espace dédié ; interfaces de consultation avec 02/08.

**Lots :**
1. Déclarer les œuvres/fichiers réellement disponibles, identité, provenance, droits et variantes ; extraire les features par les opérateurs existants avec versions, couverture et inconnus. Le catalogue pop n'est pas un corpus acquis.
2. Distributions conditionnelles, transitions, cooccurrences, dénominateurs et incertitude ; découverte algorithmique, confrontation sur groupes d'œuvres distincts, contrôle de biais et contre-cas.
3. Construire mémoire abstraite paramétrable : rôle, invariants, paramètres libres, conditions, provenance, transformations et recherche de compatibilité. Réinstancier via le noyau, contrôler similarité et droits ; pas de copie par défaut.
4. Préparer ingestion locale privée Billboard ; l'utiliser si l'accès et les droits sont vérifiés. Signaler séparément tout résultat spécifiquement bloqué par l'absence des fichiers.

**Critères de fin :** une distribution traçable, découverte confrontée à des œuvres distinctes avec limites, solution abstraite récupérée et adaptée à un contexte nouveau puis évaluée ; accès et dérivés privés protégés, absence de prétention de causalité ou qualité esthétique fondée sur le succès Billboard. Pour G06 complet, distinguer validation sur corpus disponible et volet Billboard encore bloqué si applicable.

**Dépendances :** 01/02, opérations 03–06 au fil des livraisons. Exploiter dès maintenant les sorties et œuvres disponibles ; aucune dépendance bloquante au corpus privé pour les premiers lots.

### 08 - API et service applicatif

**Mission :** produit externe composable, propriétaire de la façade Python, du transport REST versionné et de l'état applicatif. G04, G09, G10. Aucune règle musicale privée dans les couches service/transport.

**Fichiers concernés :** `analysis/anamu_analysis/application/`, `api/` (cibles), persistance SQLite/artefacts, documentation OpenAPI, contrats et exemples clients ; coordination manifeste `analysis/pyproject.toml` avec 09, pas de modification concurrente de CLI/engine.

**Lots :**
1. Façade Python sur opérations existantes et contextes temporaires ; découverte capacités, schémas, résultats et erreurs explicites. Gestion de projets/révisions, patchs et locks via 01.
2. Adoption/rejet/undo atomiques, expected_revision_id, persistance et reprise ; travaux bornés, annulation, résultat partiel, provenance et artefacts ; pas d'adoption silencieuse d'une révision obsolète.
3. REST/JSON /v1, OpenAPI, serveur facultatif, séparation état de run/résultat musical ; endpoints fins et composés (savoir, analyse, proposition, évaluation, correction, transformations, arrangement/performance/rendu, corpus et mémoire) exposés au fil des capacités.
4. Sécurité : loopback par défaut, validation de fichiers et tailles, pas d'exécution arbitraire, accès projet/corpus, isolation si exposition réseau, erreurs structurées, pagination et quotas. SDK sans serveur ni LLM obligatoire.

**Critères de fin :** client indépendant fournit matériau, verrouille, demande et compare variantes, adopte, révise intention, récupère explication et artefact ; preuve de conflit de révision, persistance/relecture et annulation sans corruption ; opérations fines et composées documentées, capacités indisponibles explicitement annoncées. Préserver l'usage CLI historique avec 09.

**Dépendances :** contrats 01/02 ; première façade sur fonctions actuelles, adaptateurs simulés uniquement pour mise au point technique et jamais comme preuve musicale. Intégrer les verticales 03–07 progressivement.

### 09 - Intégration verticale et clôture

**Mission :** préserver le moteur historique et assembler les parcours de bout en bout, avec preuves musicales et compatibilité ; suivre les écarts du goal sans réécrire les opérateurs des domaines. G07–G09, G11 ; D01–D13 transversal.

**Fichiers concernés :** `analysis/anamu_analysis/engine.py`, `detectors.py`, `cli.py`, `analysis/pyproject.toml` (propriétaire intégration), `analysis/validation/` et `analysis/examples/` pour parcours communs, workflows musicaux dédiés autorisés, documentation de pilotage. Les autres domaines restent responsables de leurs preuves ciblées.

**Lots :**
1. Vérifier l'harmonisation normative liée à goal.md (travail initial du planificateur), préserver références D→C ; établir une verticale 01/02/03/08 réutilisant H30/C28, sans rompre le rapport v1 ni les commandes existantes.
2. Intégrer progressivement les nouveaux opérateurs dans la composition explicite du moteur ; démontrer coopération et invalidation, compatibilité de rapports, utilisation de la façade et du CLI.
3. Assembler parcours multiscalaire, arrangement, voix, interprétation et rendu, puis mémoire empirique ; examiner résultats réels, alternatives, cas défavorables et limites.
4. Examiner les preuves G01–G11 et les lacunes essentielles par propriétaire ; fermer uniquement les périmètres satisfaits, remonter blocages sans retarder les lots indépendants.

**Critères de fin :** scénario intégrateur de goal.md : mélodie verrouillée, développement, arrangement, interprétation, audio réel, critique, révision après modification d'une contrainte, restitution des explications et artefacts à client indépendant ; complément vocal et empirique ; compatibilité historique conservée ou migration explicite ; preuve musicale examinée et main vérifiée. Une seule verticale ne démontre pas toute la couverture des savoirs.

**Dépendances :** tous les chantiers pour leurs résultats finaux, aucun pour débuter l'intégration historique. Coordonner les fichiers centralisés ; pas de nouvelle suite de tests/CI sans autorisation.

## Démarrage parallèle et jalons fonctionnels

| Jalon | Résultat | Responsables |
|---|---|---|
| J1 | Import, intention, lock, réalisation harmonique/contrapuntique proposée puis évaluée par le noyau existant ; adoption Python | 01/02/03/08/09 |
| J2 | Développement motivique et rythmique, forme et révision ascendante, conflits et alternatives | 02/03/04/08/09 |
| J3 | Arrangement, parcours vocal, performance, rendu PCM et critique/correction de signal | 04/05/06/09 |
| J4 | Statistiques contextualisées, découverte et mémoire adaptée ; Billboard si accessible | 07 + domaines |
| J5 | Client externe, API fine/composée, révisions, artefacts et parcours intégrateur examiné | 01–09 |

Les neuf agents peuvent démarrer en parallèle. 01 et 02 publient le minimum de contrats tôt ; 03–07 utilisent d'abord les opérateurs et données déjà présents ; 08 expose d'abord l'existant ; 09 intègre chaque verticale dès qu'elle est utile. Ces jalons se chevauchent : ni un jalon ni une dépendance ne signifie attendre le 100% d'un autre chantier. Préférer une interface publique simple et des adaptateurs temporaires déclarés à une réécriture générale.

## Traçabilité des critères du goal

| Critère | Responsable principal | Contributeurs |
|---|---|---|
| G01 Noyau partagé | 02 | 01,03,04,05,06 |
| G02 Analyse explicable | 02 | 01,03,04,05,06 |
| G03 Construction bidirectionnelle | 02 | 03,04,09 |
| G04 Contrôle humain | 08 | 01,02,09 |
| G05 Critique contextualisée | 02 | 03,04,05,06 |
| G06 Corpus et mémoire | 07 | 02,03,04,05,06 |
| G07 Coopération | 02,09 | 01,03–08 |
| G08 Chaîne musicale | 09 | 03,04,05,06 |
| G09 API externe | 08 | 01,02,09 |
| G10 Autonomie algorithmique | 02,08 | 03–07 |
| G11 Continuité et livraison | 09 | 01–08 |

**État initial du plan :** aucune nouvelle exécution musicale ni clôture annoncée par le planificateur. Les preuves historiques restent consultables dans AVANCEMENT.md et les rapports associés ; les agents vérifient leur portée avant d'établir les pourcentages du nouveau périmètre.
