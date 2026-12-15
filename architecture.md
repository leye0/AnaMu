# Architecture

> Architecture cible incrémentale — 14 décembre 2026. Projet existant AnaMu. Références : [goal.md](goal.md), [état des lieux](summary_of_existing_project.md), [contrat de raisonnement](analysis/architecture/CONTRATS_PREUVES_ET_RAISONNEMENT.md), [Definition of Done](DEFINITION_OF_DONE.md). Les noms de nouveaux modules, structures et opérations ci-dessous sont des contrats cibles, non des affirmations d'implémentation. Le planificateur doit les confronter aux équivalents déjà présents avant toute création.

## Vue d'ensemble

### Produit et invariants

AnaMu est une bibliothèque d'intelligence musicale et un service composable de cocomposition, indépendants du client. L'analyse, la composition, la critique, la correction et la transformation sont des parcours d'un même noyau. L'œuvre peut être donnée par l'appelant, partiellement construite, ou produite sur délégation. La priorité est le dialogue entre le compositeur et le moteur, pas l'optimisation d'une esthétique universelle.

La décision du 14 décembre dans goal.md remplace la succession analyse exhaustive puis composition. Chaque livraison verticale associe, lorsque pertinent, reconnaissance, proposition, évaluation, révision et exposition externe. Les connaissances non génératives (histoire, attribution, perception non observable) restent accessibles sans générateur fictif. Les anciennes restrictions de phase encore inscrites dans README.md, AGENTS.md, analysis/AGENTS.md, docs/OBJECTIVES.md, les plans et la Definition of Done devront être harmonisées explicitement par le planificateur, sans supprimer leurs règles de preuve, de périmètre, de collaboration ou de CI. Ce document ne modifie aucun de ces fichiers.

L'état initial comporte le package Python anamu_analysis, la CLI anamu-analyze, des primitives et détecteurs, une compilation de connaissances et des parcours spécialisés. Le registre existant et les preuves sont des actifs à réutiliser, pas une spécification à réimplémenter. Le site pédagogique reste indépendant. Aucun serveur, solveur général, graphe dynamique opérationnel ni moteur complet de composition ne doit être considéré comme déjà livré sur la foi de cette architecture.

### Architecture logique

```text
Clients externes (éditeur, DAW, script, outil de recherche)
             | API Python / JSON HTTP / CLI de compatibilité
             v
      Façade d'opérations + sessions + tâches
             |
      Orchestrateur bidirectionnel <----> Graphe de travail versionné
             |                                  |
      Agents algorithmiques spécialisés         |
             |                                  |
      Noyau musical partagé <----------> Connaissances / preuves
             |                                  ^
      Représentations symboliques et sonores    |
             |                         Statistiques / découverte / mémoire
      Adaptateurs IO / rendu / mesure <--------- Corpus avec provenance

  Site pédagogique existant <--- docs/courses et exemples (lecture seule)
```

Les flèches représentent des dépendances logiques, non des microservices. Un processus Python peut exécuter tout le parcours. Les agents sont des modules déterministes ou stochastiques bornés ; ni conversations LLM, ni appels réseau nécessaires au raisonnement. La couche HTTP est un adaptateur du produit, pas le lieu de la théorie musicale.

Deux axes de granularité coexistent : temporalité (note/événement, motif, phrase, section, œuvre) et abstraction (intention, structure, écriture, arrangement, interprétation, signal). Aucun axe n'est une hiérarchie unique obligatoire : polyphonie, musique non métrique, structures chevauchantes ou objets électroacoustiques peuvent produire des graphes distincts.

### Reprise concrète

| Actif existant | Traitement architectural |
|---|---|
| analysis/anamu_analysis/knowledge.py, analysis/knowledge/ | Conserver identités, compilation, registres et références ; ajouter les relations et index utiles sans second référentiel concurrent. |
| engine.py, detectors.py, midi_io.py, CLI | Conserver les parcours et rapports existants ; extraire progressivement leurs opérations réutilisables derrière une façade. Le registre de détecteurs devient une source d'enregistrement d'opérations, pas un goulot obligatoire pour tout domaine. |
| harmonic_intent, harmonic_overview, notation_relations, audio_relations, spectral_voicing | Points d'adaptation concrets déjà observés dans engine.py ; réutiliser leur logique, documenter les entrées et plafonds de preuve avant de les étendre. |
| Autres parcours spécialisés (contrepoint, motifs, rythme, réduction, mémoire...) | Inventorier leurs primitives et résultats réellement disponibles par chantier ; conserver compatibilité et preuves. |
| docs/courses, docs/data, corpus, exemples, site | Entrées et ressources existantes en lecture seule pour le moteur ; le site et sa publication ne sont pas à remplacer. |
| analysis/validation, workflows musicaux | Réutiliser les parcours autorisés pour démontrer les nouvelles capacités ; ne pas toucher aux suites de tests ni aux workflows existants non autorisés. |

L'actuel analyseur principal est orienté MIDI : engine.analyse compile les connaissances, lit les événements, prépare les modalités associées, exécute les détecteurs et constitue rapports, statuts et observations. La notation MusicXML et l'audio PCM ont des adaptateurs bornés ; paroles et contexte fournis peuvent rester non interprétés. Le nouveau modèle doit permettre une entrée audio seule, texte seul ou fragment symbolique sans inventer la donnée absente, mais ne doit pas déclarer ces parcours déjà couverts.

## Composants

### C1 — Représentations et adaptateurs

Responsable des identités, coordonnées, chronologies, alignements, importations et exportations. Construire une vue canonique progressive sur les modèles existants : un adaptateur vers les dictionnaires actuels est préférable à une migration massive. Le modèle ne force ni gamme diatonique, ni tempérament égal, ni quantification, ni note MIDI pour un objet sonore. Les données brutes et la graphie originale restent accessibles.

Les adaptateurs déclarent les modalités réellement interprétées, leur précision et les pertes. Un canal MIDI n'est pas une voix démontrée, un programme GM ne garantit pas l'instrument réel, un fichier de paroles n'est pas un alignement temporel. Chaque export déclare ses approximations (ornements, microtonalité, tempo, spatialisation, graphie, etc.).

### C2 — Connaissances et noyau musical

Conserver le contrat de preuves ET/OU existant : sources versionnées, sens de concepts, assertions conditionnelles, chemins de preuve, observations, conclusions, alternatives et limites. Le graphe de connaissances durable répond à « que sait-on et sous quelles conditions ? ». Il n'est pas un inventaire de fichiers ni un modèle d'apprentissage opaque.

Le noyau implémente les relations, transformations, évaluateurs et contraintes paramétrables, réutilisés par les deux directions. Exemple : une seule relation de mouvement entre voix fournit à l'analyste un diagnostic et au chercheur de solutions un prédicat d'évaluation ; un opérateur de génération peut en exploiter les paramètres sans dupliquer les règles.

Une opération déclare ses entrées requises et facultatives, voies de preuve, portée, sorties, usages autorisés et dépendances. L'enregistrement d'une opération ne démontre pas sa justesse. Ne pas créer un nouveau DSL universel par anticipation : partir des opérateurs Python réellement nécessaires, avec descriptions et schémas sérialisables. L'ensemble des savoirs académiques disponibles reste le périmètre, y compris ceux qui exigent contexte ou jugement humain.

### C3 — Modules musicaux et agents spécialisés

Un module possède des primitives, observations et stratégies de proposition de son domaine. Un agent utilise ces primitives pour un objectif courant ; il ne possède pas une copie privée de la théorie.

| Domaine logique | Observations et propositions attendues |
|---|---|
| Harmonie / tonalité / modalité / post-tonalité | Centres et lectures concurrentes, accords et fonctions contextualisés, cadences, substitutions, trajectoires, transformations, réalisations, collections et relations intervalliques selon le système choisi. |
| Contrepoint / polyphonie / conduite des voix | Identités de voix attestées ou candidates, mouvements, dissonances, résolutions, indépendance, génération ou correction contrainte de lignes. |
| Mélodie / motifs / rythme / forme | Cellules, similarités, accentuation, métrique, transformations, variations, segmentation, développement, reprises, plans et réductions hiérarchiques. |
| Arrangement / orchestration | Rôles, textures, tessitures, doublures, équilibre, changements de timbre, adaptation aux effectifs et contraintes instrumentales. |
| Voix / texte | Structure textuelle, syllabation et phonétique conditionnées par langue, prosodie, alignements, chant, dramaturgie ; distinguer texte écrit et prononciation réalisée. |
| Interprétation / geste | Articulations, dynamique, phrasé, tempo, microtiming et intentions expressives ; distinguer événement prescrit, geste inféré et résultat entendu. |
| Acoustique / perception / production | Mesures de signal, spectre, enveloppes, synthèse, effets, routage, automation, mixage et spatialisation ; limites de l'inférence perceptive. |
| Style / contexte / mémoire | Conventions sourcées et situées, attentes, compatibilités, cas historiques, modèles empiriques et rappel de solutions abstraites. |

Les agents échangent des objets structurés : Proposal, Observation, Claim, Objection, Constraint, Impact. Ils ne mutent pas directement les documents des autres agents. Une proposition porte ses préconditions, son patch et les objets potentiellement affectés ; une objection cite un conflit ou un appui insuffisant. Le contrôleur seul applique les changements à l'état de travail.

### C4 — Graphe dynamique et orchestration

Le graphe de travail, distinct du référentiel de savoir mais lié par IDs, représente l'œuvre, les intentions, hypothèses, opérations effectuées, candidats et dépendances. Il est mis à jour à chaque révision. Il distingue les relations musicales (part_of, precedes, transforms_into), les dépendances de preuve (supports, challenges, derived_from), les dépendances d'exécution (requires_evidence, benefits_from, revisits_on) et les dépendances éditoriales (locks, affects). Les relations pédagogiques ne sont pas des contraintes de calcul.

Implémentation initiale : structures Python typées, index d'adjacence et d'identifiants, sérialisation JSON. Les références au savoir portent son édition et aux objets musicaux leur révision. Les arêtes de dépendance sont produites par les opérations selon leurs entrées réellement consommées. Les composants fortement connexes identifient des boucles de raisonnement légitimes ; une hypothèse ne peut se justifier uniquement par ses conséquences circulaires. Les ensembles cycliques sont réexaminés sous budget avec appuis externes ou marqués non résolus.

L'ordonnanceur sélectionne les opérations dont les prérequis sont satisfaits, garde les voies bloquées et leur raison, et évite les réexécutions à entrées identiques. Pour une édition, il invalide les résultats dérivés des objets ou portées modifiés ; les observations indépendantes restent valides. Si les dépendances sont inconnues, invalider conservativement la portée plus large, plutôt que conserver un résultat potentiellement faux. Pas de recomputation totale obligatoire ni de promesse de localité en toute circonstance.

### C5 — Recherche, critique et révision

Séparer stratégie de recherche et sémantique musicale. Partir d'énumération contrainte, propagation de domaines, programmation dynamique pour problèmes séquentiels, recherche en faisceau pour variantes et optimisation locale pour révision. Branch-and-bound ou solveurs spécialisés pourront être intégrés derrière un contrat si les contraintes sont réellement formalisables ; aucun choix de bibliothèque externe n'est requis au premier lot. Les problèmes non inversibles passent par proposition puis évaluation.

Le moteur peut générer plusieurs plans, remplir progressivement des variables, évaluer des fragments et revenir sur une décision de forme. Il maintient un ensemble borné d'alternatives, et protège les choix humains. Les contraintes dures filtrent ; les préférences et conventions pondèrent les candidats applicables ; les mesures empiriques apportent un signal supplémentaire. Présenter un vecteur de critères et des explications avant tout agrégat ; un classement scalaire éventuel expose ses poids. Une transgression stylistique motivée peut rester recevable, mais ne peut outrepasser un verrouillage ou une contrainte dure.

Les budgets sont explicites : temps, expansions, itérations, taille du faisceau, mémoire ou nombre de variantes selon l'opération. Détecter les états déjà visités par empreinte canonique ; arrêter sur satisfaction, stagnation, épuisement, annulation ou absence de progrès significatif. Distinguer impossibilité démontrée par un mécanisme valide et aucune solution trouvée dans le budget. Retourner les meilleurs candidats admissibles, ou des brouillons explicitement non admissibles, sans les appliquer automatiquement. Aucun objectif de latence n'est fixé avant mesure.

### C6 — Corpus, découverte et mémoire musicale

Trois services séparés sur les mêmes représentations :
- Statistiques : fréquences, distributions conditionnelles, cooccurrences, transitions, intervalles d'incertitude selon données et taille de l'échantillon ; stratification par période, style, effectif ou qualité de l'encodage quand les métadonnées le permettent.
- Découverte : extraction de motifs séquentiels, regroupements ou associations, recherche de régularités multi-échelles, évaluation sur œuvres ou familles distinctes ; un résultat reste hypothèse empirique tant que sa portée n'est pas établie.
- Mémoire : cas structurés en problème, contexte, solution abstraite, paramètres, contraintes, effets et provenance. Recherche par caractéristiques et relations musicales, adaptation paramétrique puis réévaluation. Pas de stockage de fragments protégés dans une réponse destinée à la redistribution sans droit.

Le catalogue Billboard n'est pas un ensemble de fichiers disponibles : l'audit mentionne 1 331 identités candidates et un paquet privé. Établir un manifeste d'accès réel et distinguer œuvres, arrangements, transcriptions, doublons et variantes. Le classement commercial est une variable descriptive, pas une mesure intrinsèque de qualité, ni une preuve causale. Les exemples pédagogiques et l'opéra ont leur propre distribution ; ne pas les fusionner sans étiquettes. Séparer corpus d'estimation et d'évaluation au niveau de l'œuvre ou famille pour éviter fuite. Le moteur reste opérationnel sans corpus privé.

Choix initial : calcul batch reproductible, artefacts dérivés versionnés en JSON/CSV, index SQLite local pour requêtes structurées si les volumes l'exigent ; pas de base vectorielle ni serveur de graphes imposé. Les index sont reconstruisibles. Les signatures d'œuvres et contrôles de similarité doivent être adaptés au phénomène, ne garantissent pas l'absence de ressemblance ou de contrefaçon.

### C7 — Rendu et boucle audio

Chaîne séparée mais liée au score : réalisation symbolique -> plan d'interprétation -> événements de performance -> instruments / générateurs / sources -> graphe audio -> rendu -> mesures -> observations et révision. Le graphe audio contient pistes, bus, effets, ordre, routage, automation, paramètres et unités ; les boucles de feedback non prises en charge sont rejetées ou explicitement modélisées avec délai. Références aux stems et rendus par empreinte, fréquence d'échantillonnage, canaux et version du moteur.

Première réalisation autonome : rendu hors ligne simple et reproductible par synthèse algorithmique/échantillons autorisés, PCM/WAV, puis effets paramétrables et mixage. NumPy est déjà un extra audio ; réutiliser les mécanismes existants avant d'ajouter une dépendance de synthèse. SpessaSynth du site n'est pas un backend Python supposé disponible ; une intégration optionnelle de SoundFont/rendu ou d'un moteur externe doit isoler la licence et les capacités. Évoluer vers enveloppes, timbres, filtres, dynamique, réverbération, panorama, automation et mesures pertinentes. Le contrat vocal peut d'abord réaliser rythmes, hauteurs et phonèmes/paramètres explicites ; la synthèse chantée sonore constitue un livrable distinct, pas une capacité déduite d'un MIDI. Éviter de rendre un modèle externe ou opaque indispensable ; si un backend facultatif est utilisé, annoncer son absence et ses limites.

Les mesures (niveau, crêtes, énergie, spectre, dynamique, etc.) ne démontrent pas la qualité artistique, le naturel d'une voix ou la jouabilité. Les conclusions perceptives nécessitent un appui approprié, parfois humain. L'objectif G08 exige une chaîne sonore réellement utilisable, pas seulement un plan de mixage.

### C8 — Façade, persistance, exploitation

La façade définit les opérations de produit, gère validation des requêtes, états, annulation, pagination, références d'artefacts et version de contrat. Elle appelle les opérations communes ; ni décisions musicales ni connaissance dans les routes HTTP. Les sessions, révisions et tâches sont des services applicatifs simples. Exécution synchrone pour appels courts et tâches explicites pour calcul long ; commencer dans un processus, isoler ensuite les calculs lourds si nécessaire.

Les dossiers ci-dessous indiquent des frontières cibles sous le package existant, à adapter après inventaire :

```text
analysis/anamu_analysis/
  engine.py, cli.py, detectors.py, knowledge.py, ...  # compatibilité existante
  core/               # types partagés, opérations, relations réutilisées
  reasoning/          # graphe de travail, ordonnanceur, recherche, agents
  domains/            # uniquement extensions/points d'entrée non déjà présents
  corpus/             # ingestion dérivée, statistiques, découverte, mémoire
  production/         # rendu, DSP, graphe de signal
  application/        # façade, sessions, commandes, tâches, stockage
  api/                # transport HTTP optionnel, schémas, erreurs
```

Ce n'est pas une obligation de déménager les centaines de modules existants. Une façade stable peut importer les primitives là où elles sont. La responsabilité d'un fichier reste unique ; éviter deux implémentations dans ancien et nouveau répertoires. Les sources et exemples restent aux emplacements actuels.

## Données / modèles

### Identités, coordonnées et modalités

| Objet logique | Contenu / invariants |
|---|---|
| Work / Representation | ID opaque stable, version, origine, parties, modalités présentes, systèmes de hauteurs et de temps ; plusieurs représentations reliées, aucune assimilée automatiquement à l'autre. |
| MusicalEvent / SoundObject | ID, partie/voix si connue, position et durée, attributs d'encodage, graphie ou hauteur selon système, source et précision ; objet sonore possible sans note. |
| Scope / Alignment | Référence à œuvre et révision, partie(s), intervalle temporel ou structure ; horloge, unité et qualité d'alignement ; alignement potentiellement plusieurs-à-plusieurs et incertain. |
| StructuralNode | Motif, phrase, section ou autre unité identifiée ; membres, relations et hypothèses de frontières. Ne pas imposer un arbre unique. |
| SourceDocument / ConceptSense / KnowledgeAssertion | Identifiants et provenances existants, portée culturelle/stylistique, conditions, exceptions, statut épistémique et édition. |
| EvidenceItem / Observation / Claim | Encodage, dérivation ou interprétation séparés ; preuves, hypothèses, alternatives, limites, versions et appuis. Une absence de preuve n'est pas une preuve d'absence. |
| Intent | Objectif humain ou délégué, domaine, portée, paramètres, justification éventuelle ; peut être abstrait et révisable. |
| Constraint / Preference / Lock | Prédicat typé et paramètres, force, contexte, portée, auteur ; verrouillage de valeur, existence ou relation, avec IDs stables. |
| Proposal / Objection / Evaluation | Patch sur révision de base, préconditions, provenance de l'opération, effets et critères ; objection reliée aux éléments concernés ; évaluation par axe avec inconnu/non applicable distincts. |
| CompositionSession / Revision | Référence à l'œuvre, intentions, règles, verrous et graphe de travail ; parent, changements, état immuable validé, version de savoir, historique. |
| CorpusAsset / EmpiricalFinding / MemoryCase | Identité d'œuvre et de version, droits et disponibilité, données dérivées, méthode, cohorte et biais ; abstraction réutilisable et contrôle de similarité. |
| PerformancePlan / AudioGraph / Artifact | Correspondance avec version symbolique, paramètres et unités, routage, provenance de rendu, format, empreinte et droit d'accès. |
| Run / OperationResult | Entrées et éditions, seed et paramètres, version d'opération, budget, état terminal, résultats et preuves, manques, temps mesuré si pertinent. |

Coordonnées : temps symbolique rationnel (numérateur/dénominateur en unité déclarée, par exemple noire), ticks MIDI avec PPQ, mesures et positions si signature connue, secondes et indices d'échantillons avec fréquence pour le signal. Ne pas arrondir globalement lors de l'import. Tempo et métrique sont des cartes dépendantes de la représentation ; les alignements sont explicites, les intervalles demi-ouverts [début, fin) par convention, les événements instantanés gardent leur identité. Ne pas confondre hauteur acoustique, classe de hauteur, note écrite et degré fonctionnel ; les conversions déclarent accordage et précision.

### État, révision et cohérence

Une révision validée est immuable. Une édition explicite de l'appelant produit un nouveau parenté ; une proposition est un patch indépendant (ajout, modification, suppression, relation, réglage). Les variantes partagent leur révision de base et n'altèrent pas la session. L'adoption est atomique avec contrôle de révision attendu, revalidation des préconditions, contraintes dures et verrouillages. Si la base a changé, réponse de conflit ; pas de rebase automatique ambiguë. Une annulation revient à une nouvelle révision dérivée d'une précédente, sans perdre l'historique.

Un verrou de note interdit non seulement de changer sa hauteur ou sa durée verrouillée, mais aussi de la remplacer par une autre identité, de la supprimer indirectement ou de déplacer sa portée protégée. Les propriétés verrouillables doivent être nommées (écrit, performance, relation, identité/existence), afin qu'un verrou sur la mélodie écrite n'interdise pas implicitement toute variation d'interprétation. Si une conversion perd une propriété verrouillée, signaler la perte avant adoption/export ; ne pas faire passer la conversion pour une modification fidèle.

Contraintes dures déclarées par le client > préférences de l'appelant > conventions contextuelles et signaux empiriques dans le classement. Les invariants de validité du modèle et sécurité d'exécution ne sont jamais négociables. Une préférence contradictoire est expliquée et arbitrable ; des contraintes dures contradictoires donnent un conflit, non un choix caché. Une convention ne devient dure que si l'intention l'impose. L'utilisateur peut réviser explicitement ses propres contraintes et verrouillages.

### Stockage et versions

Commencer par un backend mémoire et une persistance locale exportable (JSON versionné, répertoire d'artefacts par empreinte), avec écriture atomique. Pour le service multi-session durable, SQLite transactionnel est le choix cible initial pour métadonnées, révisions, jobs et index ; les blobs musicaux volumineux restent en fichiers séparés référencés par digest. Prévoir un port de stockage abstrait limité aux besoins effectifs pour remplacement éventuel, pas une infrastructure distribuée. Éviter de dupliquer les observations en base et en graphe sans source canonique.

Version de schéma, édition du savoir, version du code et des opérations, hash des entrées et paramètres, seed par opération dérivée de la seed de run et ID stable. Tri stable pour égalités. Reproductibilité conditionnelle au backend, versions et environnement documentés ; pour délais réels et calculs audio flottants, indiquer les limites de reproduction. Le cache est indexé sur toutes les dépendances pertinentes et ne traverse pas les droits d'accès. La CLI existante continue de produire ses rapports ; une traduction explicite relie les anciens IDs et nouveaux champs, plutôt qu'une mutation opaque des formats.

## Flux

### F1 — Analyse de données existantes (G01, G02, G10)

1. Importer les représentations, vérifier intégrité, profil et modalités ; produire observations encodées et manques.
2. Sélectionner les opérations applicables via leurs routes ET/OU, réaliser les observations locales, puis relier les résultats et hypothèses à plusieurs échelles.
3. Les agents confrontent leurs interprétations : par exemple, l'hypothèse de cadence réinterroge une segmentation formelle, qui peut à son tour faire évoluer la lecture harmonique.
4. Propager les preuves et objections, conserver alternatives, arrêter sous budget. Restituer résultats, portée, provenance et blocages ; ni la couverture documentaire ni le passage d'un détecteur ne prouve un phénomène.
5. Conserver compatibilité avec engine.analyse et ses rapports tant que les clients historiques en dépendent.

### F2 — Cocomposition initiale (G01, G03, G04, G05, G07)

1. Client crée une session, importe mélodie, définit cadre stylistique, plan formel et intentions harmoniques, verrouille identité, hauteurs et durées des notes écrites.
2. Les agents formels et harmoniques proposent des régions, cadences et réalisations ; contrepoint, rythme et motifs proposent des développements compatibles.
3. Chaque candidat est un patch sur un état isolé. Les contraintes filtrent ; les modules analysent le résultat réel avec les mêmes primitives que F1, émettent objections et évaluations.
4. Si les contraintes locales rendent le plan supérieur inadéquat, l'orchestrateur réouvre les choix non verrouillés concernés. Exemple : une note imposée rend une cadence littérale impossible dans un emplacement ; proposer un déplacement de cadence ou un changement de plan autorisé, et non modifier la note. Si l'intention est dure et interdit ces changements, signaler le conflit.
5. L'appelant obtient les variantes, différences musicales et conséquences, puis adopte celle choisie par commande atomique. La suite peut compléter arrangement, interprétation et rendu.

### F3 — Révision interactive et critique

Une modification du compositeur touche un ou plusieurs IDs/portées. L'impact remonte les index de dépendance du graphe, invalide résultats affectés et réexamine les contraintes. Garder les autres choix intacts autant que possible ; minimiser la distance éditoriale lorsque c'est une préférence demandée et déclarer sa définition. Une critique sur œuvre non modifiable retourne des propositions distinctes, jamais une réécriture silencieuse. Montrer raisons, appuis, alternative et conséquences d'une violation. Le moteur peut dire « non évaluable sans partition/texte/audio » et demander la modalité pertinente.

Boucle indicative :

```text
état = snapshot(revision)
frontière = proposer_plans_et_fragments(état, intention, budget)
tant que budget disponible et frontière non vide:
    candidat = choisir(frontière, stratégie)
    vérifier_patch_et_verrous(candidat)
    observations = analyser_portées_affectées(candidat)
    critiques = évaluer(candidat, observations, contraintes, contexte)
    publier_candidat_si_admissible(candidat, critiques)
    si besoin: ajouter_variantes_et_révisions(candidat, critiques)
    détecter_répétitions_et_stagnation()
retourner_variantes, conflits, état_du_budget, dépendances
```

Aucun candidat n'est appliqué à la révision publique dans cette boucle. Les révisions internes peuvent être versionnées pour preuve. L'échec d'une heuristique ne prouve pas une impossibilité.

### F4 — Corpus vers savoir réutilisable (G06)

Ingestion avec manifeste, dédoublonnage d'œuvres, validation des modalités ; extraction par le moteur commun ; constitution des cohortes ; estimation/découverte ; évaluation hors des familles d'entraînement ; production d'une observation empirique sourcée ; conversion des motifs de solution en abstractions de mémoire. La façade permet leur consultation et leur adaptation dans une autre tonalité, métrique ou instrumentation selon les conditions du cas. Le noyau évalue la nouvelle réalisation et ses différences avec la source. Une statistique jamais observée ne devient pas une interdiction, une association ne devient pas une règle académique.

### F5 — Intention vers signal et retour (G08, G09)

Depuis une variante symbolique adoptée, planifier effectifs, paroles/voix lorsque pertinent, interprétation, timbres et routage. Exécuter un rendu réel, conserver alignements et artefacts, mesurer le signal. Relier une observation (par exemple saturation d'un bus ou dynamique insuffisante au regard d'une cible) aux paramètres et au passage. Proposer une correction de mixage ou d'arrangement qui n'altère pas les éléments verrouillés. Réécouter ou examiner le nouveau rendu selon la question ; l'automatisation ne remplace pas une appréciation d'écoute. Le scénario vocal doit également démontrer la chaîne texte–prosodie–chant–signal dans les limites déclarées.

### F6 — Livraison verticale (G11)

Choisir une capacité essentielle sourcée et son périmètre ; repérer les primitives existantes ; implémenter l'extension minimale ; exposer l'opération et, si pertinent, proposition/critique/révision ; exécuter réellement sur un exemple musical approprié et examiner les résultats et contre-cas essentiels ; intégrer sur main et mettre à jour AVANCEMENT.md de manière coordonnée. Réutiliser les preuves existantes pertinentes ; aucune répétition obligatoire ni quota arbitraire. Les workflows musicaux autorisés sont distincts de la CI et des suites de tests interdites sans accord distinct. Ne pas assimiler le merge d'un document au progrès musical.

## Décisions structurantes

| ID | Décision cible | Conséquence / alternative rejetée |
|---|---|---|
| A01 | Python >= 3.11 et package actuel, réutilisation progressive | Pas de réécriture ni microservices ; une migration de stack nécessite justification mesurée. |
| A02 | Noyau unique et livraisons bidirectionnelles | Pas de second registre de théorie pour la composition, ni de blocage par l'exhaustivité analytique. |
| A03 | Graphe de savoir durable et graphe de travail versionné, reliés | Pas de base graphe obligatoire ; distinguer preuves, intentions et dépendances. |
| A04 | Modèle multimodal et coordonné sans vérité unique du MIDI | Pas de quantification forcée ni d'hypothèse tonale universelle. |
| A05 | Agents algorithmiques et contrôleur de révision | Pas de LLM obligatoire, ni d'agents modifiant silencieusement un état partagé. |
| A06 | Recherche hybride, contrainte et bornée | Pas de promesse d'optimalité esthétique ni de solveur universel ; stratégies sélectionnées par problème. |
| A07 | API Python d'abord, transport HTTP JSON versionné comme cible externe | Le service peut évoluer séparément ; la CLI reste compatible ; pas de GUI/DAW propriétaire. |
| A08 | Persistance locale JSON/artefacts, SQLite quand service durable nécessaire | Pas d'infrastructure distribuée ni de service externe par défaut. |
| A09 | Empirique contextualisé et séparé du savoir normatif | Pas d'optimisation Billboard, ni publication de corpus privé, ni causalité inférée. |
| A10 | Rendu audio hors ligne reproductible et backends facultatifs | Pas de dépendance à un service de génération ; pas d'exigence temps réel avant besoin. |
| A11 | Provenance, versions, budgets et verrous explicites | Les limites et échecs sont des résultats de première classe, non des exceptions masquées. |
| A12 | Definition of Done existante, harmonisée avec le nouveau séquencement | Pas de quotas, nouvelle CI ou suites de tests sans autorisation ; preuve musicale réellement examinée. |

Décisions d'implémentation à vérifier au premier lot : noms et types existants à conserver, couverture réelle des adaptateurs, coût de compilation du savoir et des appels, disponibilité du corpus, backend vocal et synthèse, éventuels solveurs, politiques de déploiement et authentification selon exposition. Le choix de FastAPI (extra facultatif avec validation de schémas) est recommandé pour le transport HTTP Python et OpenAPI, à confirmer après inventaire des dépendances ; la façade doit fonctionner sans lui. Aucune décision ici ne suppose une installation effectuée.

## Interfaces (API, UI, IO)

### Contrat de façade

L'API principale est une façade Python typée, indépendante du transport, accessible sans serveur. Les entrées/sorties publiques sont des structures JSON sérialisables (sauf blobs référencés). La CLI existante conserve ses commandes et options ; ajouter des parcours via la façade, sans obliger à changer de CLI pour les capacités historiques. L'API HTTP versionnée /v1 est l'adaptateur de référence pour clients indépendants du langage. Schémas documentés, identités stables, version du contrat et version des opérations visibles.

| Opération logique Python cible | HTTP indicatif | Contrat |
|---|---|---|
| capabilities / describe_operation | GET /v1/capabilities ; GET /v1/operations/{id} | Entrées, sorties, modalités, versions, voies et limitations ; catalogue réel. |
| query_knowledge | GET /v1/knowledge/concepts ; POST /v1/knowledge/query | Concepts, assertions, conditions, sources, relations ; filtres/pagination. |
| import_representation | POST /v1/representations | Métadonnées + fichier ou objet ; validation, identité, modalités et pertes. |
| analyze / evaluate / transform | POST /v1/operations/{id}/runs | Opérations fines et parcours composés, portée, paramètres, preuves, résultats. |
| create_session / get_revision | POST /v1/sessions ; GET /v1/sessions/{id}/revisions/{rev} | État et références d'objets, intentions et verrous. |
| edit_session | POST /v1/sessions/{id}/edits | Patch explicite, base_revision, contrôle de concurrence, impacts. |
| propose / critique / revise | POST /v1/sessions/{id}/proposals | Intention, contraintes, portée, stratégie, budget, variantes et objections. |
| adopt_proposal | POST /v1/sessions/{id}/adoptions | ID de variante + révision attendue ; commit atomique ou conflit. |
| query_corpus / discover / recall | POST /v1/corpus/queries ; opérations spécialisées | Résultats agrégés, accès limité, provenance, cas abstraits. |
| render / export | POST /v1/operations/{id}/runs | Rendu/exports, options, artefacts et pertes. |
| get_run / cancel_run | GET /v1/runs/{id} ; POST /v1/runs/{id}/cancel | Progression observable, résultat terminal, annulation coopérative. |
| get_artifact | GET /v1/artifacts/{id} | Métadonnées ou bytes autorisés, type MIME, empreinte, taille. |

Les noms de routes sont des conventions cibles à stabiliser dans un contrat machine-readable lors du premier chantier API. Les opérations sont identifiées indépendamment du transport (ex. harmony.evaluate_intent, motif.transform, arrangement.propose). Des identifiants historiques existants doivent être préférés s'ils portent déjà la sémantique. Le catalogue expose uniquement des opérations exécutables ou clairement marquées non disponibles ; pas d'endpoint factice pour simuler une couverture.

Exemple de requête de proposition (illustratif, non exécutable aujourd'hui) :

```json
{
  "base_revision": "rev:12",
  "operation_id": "composition.develop",
  "scope": {"structural_node_id": "section:A"},
  "intent_refs": ["intent:cadence", "intent:development"],
  "constraint_refs": ["constraint:melody-lock"],
  "preferences": [{"criterion": "minimal_edit", "weight": 0.6}],
  "seed": 31,
  "budget": {"max_expansions": 500, "max_candidates": 4}
}
```

Exemple de réponse de run terminal partiel (IDs et chiffres illustratifs) :

```json
{
  "run_id": "run:42",
  "schema_version": "1",
  "state": "partial",
  "termination_reason": "budget_exhausted",
  "base_revision": "rev:12",
  "proposals": [{
    "id": "proposal:3",
    "admissibility": "admissible",
    "patch_ref": "artifact:patch3",
    "evaluation_refs": ["eval:3"],
    "affected_refs": ["section:A"],
    "unknowns": ["instrument_playability_unverified"]
  }],
  "conflicts": [],
  "missing_evidence": ["verified_instrument_setup"],
  "provenance_ref": "artifact:run42-manifest"
}
```

États d'exécution : queued, running, succeeded, partial, blocked, cancelled, failed ; terminaison distincte : satisfied, search_exhausted, budget_exhausted, stagnation, infeasible_proven, missing_input, cancelled ou internal_error. Un run succeeded peut conclure à l'absence d'une observation ; une proposition admissible satisfait les contraintes vérifiables requises mais n'est pas une garantie de qualité artistique. Les exigences strictes non vérifiables empêchent l'adoption tant que leur statut n'est pas résolu. Les inconnues facultatives sont visibles.

Erreurs de contrat : validation et format invalide (400/422), ID absent (404), révision obsolète ou conflit d'adoption (409), accès interdit (403), limites d'entrée/ressources (413/429 selon cause), indisponibilité backend (503). Les conflits musicaux sont généralement des résultats de domaine et non des erreurs HTTP 500. Chaque erreur structurée contient code stable, message, champs/IDs concernés, éventuellement action de reprise et identifiant de run. Les jobs longs retournent 202 avec run_id ; polling d'abord, événements SSE facultatifs ensuite. Les commandes mutantes acceptent une clé d'idempotence dans le périmètre de la session pour éviter adoption répétée en cas de retry réseau.

### Entrées / sorties

| Format / modalité | Contrat cible et limites |
|---|---|
| MIDI SMF | Import existant, export à étendre/vérifier ; tempo, événements, profil et pertes de graphie, voix, microtonalité ou contexte. |
| MusicXML | Import restreint existant, exporter le sous-ensemble attesté puis élargir ; signaler reprises, articulations et graphies non préservées. |
| Humdrum **kern, DCML TSV, grilles jazz, LilyPond | Préserver adaptateurs spécialisés et leurs périmètres ; pas de promesse de round-trip général. |
| JSON AnaMu | Représentation canonique versionnée, état, preuves, patch, intentions, paramètres et rapports ; référence pour round-trip interne. |
| Texte / paroles / phonétique | UTF-8, langue et métadonnées, alignement explicite et incertitude ; conserver le texte original selon droits. |
| Audio PCM/WAV | Mesures et rendu initial hors ligne, fréquence/canaux déclarés ; autres codecs facultatifs, pertes documentées. |
| Stems / graphe de production | Références aux artefacts, pistes/bus/effets/automation ; aucune assimilation automatique à un format DAW tiers. |

### Client, sécurité et exploitation

Aucune UI propriétaire n'est exigée. Un client de référence minimal (script Python ou HTTP) démontre G04 et G09, sans dépendance au site. Il doit pouvoir consulter les opérations disponibles, manipuler une session, afficher résultats et variantes, adopter et récupérer des artefacts. L'interface pédagogique actuelle reste un consommateur distinct des ressources existantes.

Par défaut le service écoute localement, sans exposition publique. Avant exposition réseau : authentification et isolation des sessions/artefacts, quotas d'entrée et d'exécution, contrôle de concurrence, journalisation sans contenu musical privé ni secrets, annulation et nettoyage. Pas de lecture de chemins arbitraires, d'exécution de scripts de corpus, de pickles ni de plugins non approuvés. Valider formats, archives, tailles et références ; ne pas récupérer d'URL arbitraires depuis les requêtes sans politique dédiée. Les droits de corpus s'appliquent aux résultats et caches, pas seulement aux fichiers sources.

Instrumentation : logs structurés par run/operation/version, durée et ressources, motifs de terminaison, nombre de révisions/recalculs, erreurs par domaine. Établir des mesures de référence sur œuvres et fragments pertinents avant de fixer des cibles de performance. Ne pas confondre métrique technique et validation musicale.

## Risques & dettes

| Risque / dette | Impact | Action concrète / condition de clôture |
|---|---|---|
| Ancienne politique de phase contradictoire | Agents bloqués ou divergents | Harmoniser explicitement les passages concernés avec goal.md avant lancement des lots de production ; conserver historique et règles de preuve. |
| Couverture académique non évaluée dans D05–D12 | Trou de capacité masqué ou réécriture inutile | Reprendre les modules et preuves existants par domaine, distinguer essentiel, opérationnel et inconnu ; ne pas repartir à zéro ni calculer un taux global artificiel. |
| Duplication des détecteurs et règles de génération | Divergence musicale | Extraire la relation commune au premier usage bidirectionnel et démontrer analyse et proposition sur même primitive. |
| Modèles actuels hétérogènes, MIDI dominant | Fausses conclusions, pertes d'IO | Adaptateurs et coordonnées versionnées ; signaler modalités et preuve manquantes ; migrer par tranche. |
| Graphe et cache incomplets | Conclusions obsolètes | Dépendances d'entrées explicites, invalidation conservatrice et vérification sur révision réelle. |
| Explosion de recherche / boucles | Latence, non-terminaison | Budgets, états visités, décomposition, alternatives et motifs d'arrêt ; distinguer impossibilité et limite de recherche. |
| Classement esthétique arbitraire | Perte de contrôle humain | Évaluation multi-axes et poids visibles ; conventions contextualisées et transgressions justifiées. |
| Verrous contournés par transformation indirecte | Perte de matériel humain | Validation atomique du patch et de l'état résultant ; IDs et portées protégées. |
| Catalogue pop, droits, biais | Statistiques trompeuses / diffusion illicite | Inventaire d'accès et provenance, dédoublonnage, agrégats autorisés, cohortes et évaluation indépendante ; continuer sans paquet privé si nécessaire. |
| Écart symbolique–audio, naturel vocal | Rendu factice ou capacité surestimée | Rendus réels, mesures et écoute appropriée, adaptateurs explicites ; distinguer plans, signal et perception. |
| API instable ou dépendance au repo checkout | Intégration externe fragile | Versionner façade et schémas, fournir ressource de connaissances packagée/configurable, documenter migration ; ne pas supposer compile_knowledge indépendant du checkout aujourd'hui. |
| Absence de non-régression autorisée par suites de tests | Risque de casse progressive | Préserver CI et parcours existants ; utiliser exécutions musicales autorisées, soumettre toute évolution de politique au propriétaire. |
| Conflits entre agents sur fichiers centraux | Lots non intégrables | Propriétaire d'interface, patches courts, contrats partagés, PR et merge incrémental, coordination de registre et suivi. |
| Surarchitecture documentaire | Retard sans capacité réelle | Chaque abstraction introduite par un parcours musical concret ; pas de registre parallèle ni de framework sans usage. |

Les limites de preuve et les questions de recherche intrinsèques ne bloquent que les résultats essentiels qui en dépendent. Les sources non accessibles sont signalées, pas remplacées par des règles inventées. Les améliorations marginales ne rouvrent pas automatiquement les sujets clos.

## Découpage recommandé en chantiers (5-10, indépendants)

Neuf chantiers propriétaires de surfaces distinctes. L'indépendance signifie lots parallélisables avec interfaces partagées, non absence magique de dépendances. Un chantier peut travailler sur ses primitives et exemples existants avant que les autres aient livré leur intégration ; aucun chantier musical ne doit attendre que tout le noyau soit parfait. Les noms D01–D13 restent les références historiques de couverture ; ne pas réinitialiser leurs états.

| ID | Chantier / responsabilité | Surface principale / dépendances minimales | Première tranche utile |
|---|---|---|---|
| CH01 | Modèles, connaissances et primitives transversales | core, knowledge, adaptateurs communs, identités, coordonnées ; D13 et contrat de preuve | Adaptation d'un passage existant et d'un patch original, préservation d'identités, lien vers assertion et route de preuve. |
| CH02 | Orchestration, agents, recherche et révision | reasoning, graphe de travail, budgets et verrous ; contrat CH01 | Boucle proposition–analyse–objection–révision sur un cas harmonique réel ; correction indirecte interdite par un verrou. |
| CH03 | Harmonie, contrepoint, systèmes de hauteurs et styles | primitives et modules existants D01/D02/D09/D10 ; types CH01 | Réalisation originale d'une intention harmonique avec conduite de voix, évaluée par le noyau ; cas littéral/substitution/incompatibilité. |
| CH04 | Mélodie, motifs, rythme, forme et hiérarchie | D03/D04/D05 ; types CH01, propositions CH02 | Développement d'un motif avec structure descendante et révision d'une décision de forme à partir du résultat local. |
| CH05 | Arrangement, orchestration et interprétation | D06/D08 ; représentation CH01, performance plan partagé CH08 | Transformer une réalisation vers un effectif et un phrasé, expliciter faisabilité et limites, protéger mélodie écrite. |
| CH06 | Voix, texte, prosodie et dramaturgie | D11 ; types texte/alignement CH01, interface de rendu CH08 | Alignement syllabique et proposition de réalisation chantée, critique de la prosodie ; ensuite signal vocal réel. |
| CH07 | Corpus, statistiques, découverte, mémoire et attentes | D12, corpus dérivé et indices ; primitives CH01, opérations des autres domaines au fil de l'eau | Cohorte d'œuvres accessibles, statistique contextualisée, régularité examinée, rappel et adaptation d'une solution abstraite. |
| CH08 | Acoustique, perception, synthèse et production sonore | D07, graphe DSP/rendu, mesures, voix et performance CH05/06 | Rendu WAV reproductible, mesure d'un défaut, modification paramétrique et nouveau rendu ; élargir vers mixage, automation, spatialisation. |
| CH09 | API externe, sessions, persistance, intégration et livraison | application, api, CLI, contrats clients ; interfaces CH01/02, adaptateurs des domaines | Client indépendant manipule une session, demande et adopte une variante, obtient explications et artefact ; trajectoire complète G09. |

### Frontières d'édition et coordination

- CH01 possède les schémas et IDs communs ; les agents de domaine proposent des extensions nécessaires plutôt que copier les types. CH02 possède les algorithmes d'ordonnancement, pas les règles musicales. CH09 possède la persistance et les transports, pas le graphe sémantique ou les heuristiques.
- CH03 et CH04 coordonnent segmentation, cadence, tonalité et motifs sans deux registres de théorie. CH05 possède le plan d'interprétation et effectif ; CH06 possède le texte, prosodie et contraintes vocales ; CH08 possède les backends signal et leurs paramètres. Les contrats partagés définissent la liaison, et leurs propriétaires approuvent les modifications.
- CH07 ne modifie pas les œuvres sources ni la nature des connaissances académiques ; il publie des observations empiriques identifiées. Les autres chantiers consomment leur version, avec fonctionnement de secours sans corpus.
- Un propriétaire de coordination (planificateur) gère les points de collision engine.py, detectors.py, registres de connaissances, façade et AVANCEMENT.md : extensions enregistrées ou patches ciblés, relire main avant merge, éviter remplacements de fichiers concurrents. Le suivi distingue anciens périmètres Dxx, nouveaux parcours bidirectionnels et preuves. Un agent ne déclare pas l'avancement d'un autre.

### Dépendances de démarrage et intégration

```text
Contrats minimaux CH01 (identités, scope, observation, patch)
    +-- CH02 (graphe/révision/recherche)
    +-- CH03/04/05/06/07/08 (primitives et opérations)
    +-- CH09 (façade et sessions)
CH03 + CH02 + CH09 -> première cocomposition harmonique
CH04 + CH03 + CH02 -> révision multi-échelle
CH05 + CH06 + CH08 -> performance et rendu instrumental/vocal
CH07 -> signaux empiriques facultatifs pour chaque domaine
Tous -> parcours intégré, validation et API (CH09 coordonne)
```

Les premiers contrats peuvent être stabilisés sur un cas réellement exécuté et évoluer de façon additive. Les chantiers de domaine réutilisent les formats actuels tant que l'adaptateur commun est en cours ; ils ne doivent pas implémenter des interfaces privées incompatibles. Les intégrations se font progressivement sur main, sans attendre la fin d'un chantier entier.

### Jalons proposés, sans calendrier arbitraire

| Jalon | Résultat démontrable, pas une porte globale |
|---|---|
| J0 — Reprise | Harmonisation des consignes, inventaire ciblé de l'existant, contrats minimaux et responsabilités des fichiers partagés. N'attend pas une nouvelle collecte exhaustive de cours. |
| J1 — Première boucle | Sur une mélodie verrouillée, produire des réalisations originales d'intention harmonique, les évaluer avec les mécanismes existants, restituer alternatives et conflit. Façade Python et client HTTP minimal au fil de l'eau. |
| J2 — Interaction multi-échelle | Modifier une contrainte ou un fragment, propager les effets entre harmonie, rythme, motif et forme, réviser un choix supérieur, conserver une version adoptée. |
| J3 — Empirique et arrangement | Intégrer une solution abstraite issue de corpus accessible, la transformer en réalisation nouvelle, arranger et interpréter ; justifier sans score esthétique universel. |
| J4 — Signal et voix | Rendus instrumentaux et vocaux, mesures, correction et nouveau rendu ; API de résultats et artefacts ; limites de perception et d'alignement. |
| J5 — Élargissement et intégration | Couvrir les autres capacités essentielles attestées dans chaque domaine et démontrer les parcours intégrés, notamment scénario G08/G09 complet. Clôture par Definition of Done, pas par présence des neuf modules. |

Les jalons sont des points de convergence, pas une nouvelle obligation de séquence analyse puis composition. Les lots de voix, audio, corpus ou forme commencent dès leurs prérequis locaux disponibles.

### Traçabilité des objectifs

| Critère goal.md | Chantiers responsables / preuve attendue |
|---|---|
| G01 noyau commun | CH01 + domaines : même relation utilisée dans observation, proposition et évaluation ; savoir non génératif conservé. |
| G02 analyse multiscalaire | CH01/02/03/04 et domaines : observations, alternatives, relations et preuves localisées à plusieurs niveaux. |
| G03 bidirectionnalité | CH02/03/04 : plan descendant et révision ascendante réellement effectuée. |
| G04 contrôle humain | CH02/09 : modification, adoption atomique et respect du verrou avec conflit démontré. |
| G05 critique | CH03–08 + CH02 : distinguer contrainte dure, convention et intention de transgression. |
| G06 corpus et mémoire | CH07 + domaine : extraction contextualisée, découverte examinée et adaptation originale. |
| G07 coopération | CH01/02 + domaines : échange structuré et invalidation transversale avec résultat. |
| G08 chaîne complète | CH03–08 + CH09 : parcours de l'intention au signal, y compris voix et production, avec révision sonore. |
| G09 API externe | CH09 : client indépendant, opérations fines et composées, révisions, preuves et exports. |
| G10 autonomie | Tous : parcours sans LLM obligatoire, manifeste reproductible et stratégies bornées. |
| G11 continuité | Tous : préserver/migrer les preuves, intégrer sur main, maintenir suivi et appliquer la clôture proportionnée. |

**Instruction de planification :** pour chaque chantier, partir des capacités et preuves existantes ; définir les résultats essentiels encore manquants et les premiers lots verticaux, leurs frontières et dépendances locales. Ne pas transformer les tableaux ci-dessus en quotas de validation ou en nouveaux compteurs administratifs. La première livraison ne doit pas être un nouveau registre seul : elle doit faire progresser une capacité musicale utilisable. L'architecture est un guide vivant ; toute divergence substantielle est justifiée dans la PR correspondante et répercutée dans ce document si elle change un contrat partagé.
