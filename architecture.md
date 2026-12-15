# Architecture

> Architecture cible — AnaMu, 14 décembre 2026. Mode reprise de projet existant.
> Référence fonctionnelle : [goal.md](goal.md), blob `795da16569b9ed0cc09ca31e411ef88ea62a9ae5`.
> Point de départ : [summary_of_existing_project.md](summary_of_existing_project.md), blob `ddc1cda93755fe2ef2343a673b4367958533e04d`, audit du commit `19ac7d03416c8c29d334c6e6b7d8cc861dc87905`.
> Statut : décisions d'architecture et prescriptions de migration, non déclaration de capacités implémentées. Lecture documentaire et ciblée du code sur main ; aucune exécution musicale réalisée pour ce document.

## Vue d'ensemble

### Finalité et changement de phase

AnaMu est un moteur d'intelligence musicale programmable, indépendant du client, qui sait examiner, construire, critiquer, corriger et transformer des réalisations musicales à partir du même savoir. Son produit principal est une API riche, non un DAW, un éditeur graphique ou un générateur de morceaux par prompt. Le scénario directeur est la cocomposition interactive avec un humain ou un outil tiers.

Le goal du 14 décembre ouvre la composition de production incrémentale. La règle historique « achever l'analyse avant d'ouvrir la composition » est donc remplacée, mais la provenance, la rigueur, la définition de clôture, les sources en lecture seule et les restrictions relatives aux tests/CI restent en vigueur. Le planificateur doit faire harmoniser explicitement README, AGENTS.md, analysis/AGENTS.md, docs/OBJECTIVES.md, les passages normatifs de DEFINITION_OF_DONE.md et les plans concernés avec cette décision, sans réécrire les archives ni rouvrir des sujets clos arbitrairement. Les portes L01–L05 ne doivent plus constituer un verrou global de composition : conserver leur valeur pédagogique et les prérequis musicaux effectivement nécessaires à chaque capacité. Aucun autre élargissement d'autorisation n'est implicite.

### Situation existante, à préserver

| Élément constaté | Emplacement | Évolution |
| --- | --- | --- |
| Fiches, apprentissages, exemples et sources universitaires | docs/courses/, docs/data/ | Entrées versionnées en lecture seule du moteur ; réutiliser les acquis, pas de nouvelle indexation générale. |
| Corpus opéra et pop | corpus/opera/, corpus/pop/ | Distinguer catalogue, fichiers acquis et droits. Les données pop privées ne sont pas à republier. |
| Compilation et registre de savoir | analysis/anamu_analysis/knowledge.py, analysis/knowledge/ | Édition immuable du savoir curaté ; étendre les opérations et liens typés sans registre concurrent. |
| Relations musicales Python | analysis/anamu_analysis/*_relations.py et modules spécialisés | Préserver, factoriser uniquement les duplications avérées ; rendre appelables dans les deux sens. |
| Analyse principale | engine.py, detectors.py, midi_io.py | Maintenir la façade historique ; introduire un plan d'opérations et adaptateurs progressifs. |
| Parcours autonomes | cli.py et modules spécialisés de notation, contrepoint, motifs, rythme, etc. | Inventorier les contrats et adapter au nouveau service, sans imposer un parcours MIDI à tous. |
| Intention harmonique | harmonic_intent.py, branchement dans engine.py | Point de départ concret de critique et de composition ; ne pas créer un second évaluateur de syntaxe harmonique. |
| Audio et notation bornés | audio_relations.py, notation_relations.py, spectral_voicing.py | Étendre selon les routes de preuve ; ne pas confondre mesure audio et jugement auditif. |
| Contrats et preuves | analysis/architecture/CONTRATS_PREUVES_ET_RAISONNEMENT.md, analysis/examples/, analysis/validation/ | Hériter du contrat P0, des preuves réellement exécutées, et de la définition de clôture. |
| Site statique | site/, scripts/build_course_site.py | Préservé ; ni dépendance du moteur ni client obligatoire. |

La lecture de engine.py confirme que le point d'entrée analyse() compile actuellement le savoir, lit un MIDI, appelle run_detectors puis construit des états par concept. Le chemin MusicXML est restreint, le chemin audio PCM conditionnel ; paroles et contexte fournis ne sont pas automatiquement interprétés. detectors.py importe de nombreux mécanismes ; ce n'est pas encore un protocole coopératif. Les primitives indépendantes du support (voice_leading.py, tonal_relations.py, contrapuntal_relations.py, melodic_relations.py, rhythmic_relations.py, etc.) sont les premiers candidats de réutilisation. Le README d'analyse contient aussi des chiffres historiques : ne pas s'en servir comme mesure actuelle.

L'audit existant recense 386 entrées du registre de cours, 122 cours avec exemple MIDI initial, 115 cartes partielles, 439 couples MIDI–paroles d'opéra et 1 331 identités pop candidates. Ce sont des états d'inventaire, non des garanties de couverture musicale ni de disponibilité. D05–D12 sont non évalués dans le suivi audité, pas nécessairement inexistants ; D01–D04 et D13 ont des paliers déclarés, pas de validation indépendante générale. Il faut préserver les identifiants des sujets existants.

### Architecture logique cible

```mermaid
flowchart TD
  Client["Client externe / CLI / SDK"] --> API["Façade musicale Python / HTTP"]
  API --> Sessions["Sessions, intentions, révisions et artefacts"]
  API --> Queries["Consultation du savoir et des opérations"]
  Sessions --> Coordinator["Coordinateur et planification bornée"]
  Coordinator <--> Agents["Agents algorithmiques spécialisés"]
  Agents <--> Kernel["Noyau commun : relations, opérateurs, évaluateurs"]
  Kernel <--> Graph["Graphe de savoir et de dépendances"]
  Queries --> Graph
  Sources["Cours, sources et preuves"] --> Graph
  Inputs["MIDI, partition, texte, audio, contexte"] --> Adapters["Adaptateurs et alignements"]
  Adapters --> Sessions
  Corpus["Corpus accessibles et autorisés"] --> Empirical["Statistiques, découverte et mémoire"]
  Empirical <--> Kernel
  Coordinator --> Render["Réalisation, interprétation et production"]
  Render --> Analysis["Observations de la réalisation sonore"]
  Analysis --> Coordinator
  Coordinator --> API
```

Le noyau est un **monolithe modulaire Python**, avec interfaces explicites et possibilité de processus de travail séparés. Pas de microservices par discipline, ni base de graphes distante, ni message broker obligatoire, ni LLM obligatoire. Le graphe est un modèle de données et de calcul ; les agents sont des composants logiciels spécialisés. L'architecture doit fonctionner localement/offline avec les artefacts disponibles, puis se déployer en service autonome.

Les trois boucles fondamentales sont :
- connaître : réconcilier savoir académique et observations empiriques, sans les confondre ;
- raisonner : produire des observations et interprétations, évaluer des contraintes, conserver les alternatives ;
- agir : proposer des modifications, les analyser, les comparer et les réviser sous contrôle humain.

Aucune boucle n'est un pipeline rigide en cascade : une décision de forme peut être révisée par le rythme, un choix de prosodie modifier le motif, une difficulté d'orchestration déplacer un registre, un rendu audio conduire à revoir arrangement ou mixage.

### Qualités structurantes

- Identité stable, coordonnées explicites, provenance versionnée, incertitudes et contradictions visibles.
- Composabilité : opérations fines, opérations composées et parcours complets exposent le même noyau.
- Contrôle : verrouillages, contraintes strictes et choix humains ne sont jamais changés implicitement.
- Reproductibilité sous entrées, édition de savoir, paramètres, versions et graine fixés ; résultats limités par le contexte, le budget et la plateforme signalés.
- Extensibilité musicale : modes, tempéraments, métriques, formes, systèmes non tonals et traditions non occidentales ne doivent pas être rendus impossibles par le schéma.
- Livraison verticale : un mécanisme utilisable n'attend pas que tous les autres domaines soient achevés.

## Composants

### 1. Implantation et frontières de dépendance

Les chemins suivants sont **cibles proposées**, sous le package existant analysis/anamu_analysis/, sauf mention explicite. Ce sont des espaces de responsabilité, pas une obligation de déplacer en masse les fichiers existants. Le planner peut commencer par des modules plats si cela évite des conflits ; conserver les importations historiques au moyen de façades.

| Espace logique cible | Responsabilité | Dépendances autorisées |
| --- | --- | --- |
| model/ | Objets musicaux, coordonnées, identité, état, patchs, contrats de sérialisation | Bibliothèque standard, types simples |
| knowledge.py + knowledge/ (données hors package) + reasoning/ | Édition de savoir, assertions P0, graphe, preuves, routes, invalidation | model |
| operators/ ou modules de relations existants | Relations, transformations, évaluateurs et descriptions des opérateurs spécialisés | model, contrats du savoir ; pas de serveur ni persistance |
| adapters/ | Import/export, alignements, ponts avec formats/structures historiques | model, primitives pertinentes |
| domains/ (façades) | Agrégation par domaine et description des capacités | operators, reasoning, model |
| coordination/ | Planificateur, recherche, agents, conflits, budgets | contrats model/reasoning/domains ; pas de dépendance HTTP |
| empirical/ | Corpus, index dérivés, statistiques, hypothèses et mémoire | model, savoir, opérateurs |
| realization/ | Arrangement, événements d'interprétation, rendu, DSP, voix, évaluateurs signal | model, opérateurs, ports de ressources |
| service/ | Cas d'usage, sessions, transactions, jobs, politiques | autres couches via contrats publics |
| api/ | Transport HTTP, schémas, auth, erreurs, diffusion d'événements | service seulement |
| storage/ | Implémentation des ports de sessions, jobs, artefacts et index | model, ports de service |
| analysis/architecture/, examples/, validation/ | Contrats détaillés et preuves exécutées | Hors runtime |

Les modules historiques spécialisés restent propriétaires de leur sémantique musicale. Éviter des wrappers vides : créer une abstraction commune lorsqu'une deuxième opération réelle ou une intégration verticale en établit le besoin. Pas de dépendances circulaires entre agents ; les interactions passent par le coordinateur et les objets versionnés. Les modules purs ne lisent pas de fichiers globaux ni n'écrivent de résultats hors transaction. Les I/O, ressources, compilations et accès au corpus sont injectés aux frontières.

### 2. Noyau musical partagé et registre d'opérations

Réutiliser les relations et connaissances existantes. Une opération déclarée est une capacité concrète, pas un concept abstrait ni un simple endpoint. Sa signature décrit types d'entrées, portée musicale, conditions, routes P0, sorties admissibles, effets, coûts indicatifs, versions et limites. La granularité varie : intervalle, transformation motivique, analyse de section, proposition d'arrangement. Un même concept peut avoir plusieurs opérations et une opération peut servir plusieurs concepts.

| Port d'opération (noms indicatifs) | Sémantique |
| --- | --- |
| observe(context, scope) | Mesures ou événements attestables, avec route de preuve. |
| interpret(context, evidence, hypotheses) | Hypothèses contextualisées, appuis, objections et alternatives. |
| evaluate(context, candidate, intent) | Contraintes satisfaites, violées ou indéterminées ; jugements conditionnels. |
| propose(context, intent, domain, budget) | Patches candidats finis ou itérateur borné ; pas de modification implicite. |
| transform(context, selection, parameters) | Transformation déclarée et préconditions, correspondance d'identités et pertes éventuelles. |
| explain(result, scope) | Trace structurée des décisions et limites, sans dépendance LLM. |

Ces ports ne sont pas six méthodes obligatoires sur chaque concept. Un savoir historique peut ne fournir qu'une assertion contextualisée ; une mesure spectrale peut n'avoir aucune inverse ; une transformation non bijective garde plusieurs antécédents possibles. Les générateurs cherchent des réalisations en utilisant les évaluateurs communs, mais ne sont pas eux-mêmes de nouvelles théories.

Exemple H30 : l'évaluation d'un ii–V–I littéral, d'une substitution et d'un conflit de contexte doit être appelée par le chemin d'analyse et par le chercheur qui propose des suites harmoniques. Les choix de voicing, de basse et de voix proviennent de primitives de conduite des voix ; l'interprétation fonctionnelle reste conditionnelle. Un résultat satisfaisant la classe harmonique mais pas le mouvement des voix ne devient pas acceptable par simple agrégation.

Le registre réutilise les IDs de concepts existants et les routes attestées. Il doit permettre de demander « quelles opérations sont réellement disponibles pour cette intention et ces modalités ? » et distinguer documented, implemented, executable, blocked et demonstrated. Ne pas relancer une compilation complète des sources à chaque proposition : figer une édition du savoir par hash de manifeste et charger une fois par contexte de travail ; invalider explicitement quand l'édition change. La compilation actuelle et les anciens rapports restent accessibles.

### 3. Graphe dynamique : trois couches, pas un graphe magique

1. **Savoir durable** : SourceDocument/SourceSpan, ConceptSense, KnowledgeAssertion, conditions, exceptions, relations, opérations et routes. Immuable pour une édition. Hériter de P0, ne pas redéfinir ses identifiants.
2. **Graphe de réalisation** : événements, voix, motifs, segments, plans, relations interprétatives, observations, hypothèses et liens multimodaux d'une révision. Plusieurs analyses possibles de la même œuvre.
3. **Graphe d'exécution et décision** : tâches, exigences, résultats, contraintes, dépendances de calcul, propositions, invalidations, objections, arbitrages et décisions humaines.

Les graphes sont distincts mais reliés par des références typées. Par exemple une assertion générale soutient une interprétation par une route, qui dépend de trois observations d'événements d'une révision. La validité de ces événements n'implique pas la validité universelle de l'assertion.

Le graphe de relations musicales accepte cycles et alternatives. Le plan d'exécution utilise des dépendances strictes, des exigences any_of/all_of, des bénéfices facultatifs et des abonnements revisits_on. Une conclusion ne peut se justifier uniquement par un cycle qui la présuppose. Pour un cycle de révision, regrouper les opérations interdépendantes, borner le nombre de reprises et détecter états répétés et absence de progrès. Stocker les versions des entrées effectivement lues et des sorties, non uniquement une date de calcul.

Index minimaux : par ID, portée, type de relation, dépendance inverse et édition. Une adjacency map Python suffit initialement pour le raisonnement en mémoire ; persistance structurée dans SQLite et JSON selon besoin. Une base spécialisée ne sera envisagée qu'après mesure et preuve d'un goulot.

### 4. Agents algorithmiques et recherche de solutions

Un agent est un exécutant spécialisé à responsabilité claire : il reçoit un contexte immuable, une question, une portée et un budget ; il retourne observations, claims, contraintes dérivées, candidats, objections ou blocages. Il ne change pas l'état canonique et n'invoque pas les autres agents directement. Il peut fonctionner seul (opération fine) ou être sollicité par le coordinateur.

Le coordinateur construit un agenda de travail à partir des objectifs, des opérations disponibles et des dépendances de preuves. Il sélectionne des tâches prêtes, demande des propositions, évalue les candidats, applique une hypothèse à un espace de travail isolé et relance les opérations concernées. Les agents peuvent faire remonter une objection à un choix supérieur, y compris de forme ou d'intention, mais ne peuvent modifier une intention humaine. L'agent transversal n'est pas propriétaire de règles de discipline ; il orchestre et confronte leurs résultats.

Algorithmes de recherche proposés :
- Propagation de domaines et vérification des préconditions pour contraintes discrètes (durées, hauteurs, positions, voix, tessitures).
- Énumération bornée et backtracking pour réalisations locales ; programmation dynamique lorsque la dépendance est réellement locale et l'état suffisamment représentatif.
- Recherche en faisceau, construction hiérarchique et réparation locale pour développement et forme ; conserver diversité des alternatives, pas uniquement les variantes superficielles du meilleur score.
- Méthodes stochastiques avec graine, optimisation multiobjectif et solveurs de contraintes en adaptateur facultatif quand les problèmes réels le justifient. Pas de solveur universel ni de dépendance lourde imposée immédiatement.
- Recherche à budgets explicites (expansions, évaluations, temps, mémoire et profondeur pertinents), interruption coopérative ; évaluer les contraintes strictes indépendamment du score.

Une solution peut être dominante sur les critères, ou seulement meilleure selon une politique explicite de préférence. Retourner un ensemble non dominé ou diversifié lorsque les critères sont incompatibles (p. ex. simplicité, tension, contraste, confort instrumental). Ne pas promettre d'optimalité globale hors domaine où elle est prouvée. Ne déclarer UNSAT que si une contradiction démontrée ou une recherche exhaustive sur le domaine déclaré le permet ; sinon retourner PARTIAL, BUDGET_EXHAUSTED ou BLOCKED avec le meilleur état admissible et les raisons. Aucune réalisation violant une contrainte stricte n'est proposée comme acceptable.

L'ordre de travail favorise les problèmes qui empêchent la réalisation entière : conflits stricts, interfaces interdomaines et lacunes essentielles, avant les améliorations esthétiques optionnelles. La politique et les tie-breaks sont enregistrés. Des processus peuvent exécuter des opérations pures en parallèle sur une même révision ; commits sérialisés, résultats obsolètes invalidés ou recalculés.

### 5. Modules musicaux spécialisés

| Domaine | Reprise du savoir et opérations à développer | Interactions obligatoires |
| --- | --- | --- |
| Intention, style et culture | Cadres stylistiques versionnés, concepts historiques, intentions et trajectoires, règles conditionnelles ; compatibilité avec cadres modaux/post-tonals/expérimentaux. | Tous ; un style n'est pas déduit de quelques traits. |
| Harmonie | Relations tonales, chromatiques, jazz, modales, analyse des fonctions alternatives ; harmoniser, substitutions, trajectoires, tension, réalisations avec basse. | Contrepoint, forme, rythme, orchestration. |
| Mélodie, contrepoint, polyphonie | Conduite de voix, imitation, dissonances, lignes, indépendance, construction et réparation. | Harmonie, prosodie, instrumentation, rythme. |
| Motifs, rythme, métrique | Opérateurs de transformation, familles, groupements, pulsations, cycles, timing symbolique, génération de variantes. | Forme, interprétation, texte, mémoire. |
| Forme, hiérarchie, dramaturgie | Segments, réductions alternatives, développement, récurrence, fonction, plans et contraintes multiscalaires. | Tous les domaines compositionnels. |
| Arrangement et orchestration | Rôles, textures, répartition des parties, tessitures, transpositions, doublures, équilibres et limites physiques. | Écriture, interprétation, acoustique, production. |
| Voix, paroles et prosodie | Syllabation, accents, phonèmes, liaisons selon langue, métrique textuelle, alignement, tessiture, respiration, relation scène/texte/musique. | Mélodie, rythme, forme, interprétation, audio. |
| Interprétation, expressivité et geste | Phrasé, articulation, dynamiques, timing, rubato, enveloppes et gestes ; événements d'exécution distincts de l'écriture. | Orchestration, voix, tempo, rendu audio. |
| Acoustique, perception et production | Analyse PCM, spectre, enveloppes, timbre, synthèse, effets, automation, mix et spatialisation, évaluation conditionnelle. | Interprétation, arrangement, voix ; distinguer métrique de signal et écoute humaine. |
| Mémoire et attentes | Récurrences, relations, attentes contextualisées, retrieval de solutions abstraites et adaptation. | Forme, tous les opérateurs, empirique. |

Les agents ne sont pas obligatoirement un par ligne. Les façades de domaine décrivent les capacités et permettent de les combiner dans une question. L'écriture non tonale ne passe pas par un faux centre tonal ; objets sonores et événements sans hauteurs notées ont leur représentation propre. Les profils instrumentaux distinguent contraintes du modèle, hypothèses physiques et possibilités réelles documentées ; un rendu synthétique n'établit pas la jouabilité.

### 6. Corpus, apprentissage empirique et mémoire

Pipeline indépendant du moteur interactif :
catalogue → manifeste d'actifs réellement accessibles → ingestion contrôlée → extraction via les adaptateurs et opérations du noyau → observations normalisées → statistiques et découverte → révision/qualification des résultats → index de mémoire réutilisable.

Les trois fonctions ne doivent pas être confondues :
- Statistiques : distributions, transitions, cooccurrences, fréquences conditionnées par style, époque, contexte, granularité, qualité des annotations ; dénominateurs, données manquantes, intervalles ou incertitudes lorsque justifiés. Dédoublonner variantes d'une même œuvre et expliciter le poids par chanson vs par événement.
- Découverte : algorithmes de motifs fréquents, séquences, clustering, dépendances ou modèles probabilistes interprétables ; proposer des hypothèses nouvelles, comparer des explications alternatives et des contre-cas. Séparer découverte et évaluation, partitionner par identités d'œuvres/familles pour limiter la fuite de données. Les sorties restent des observations empiriques/hypothèses, jamais des règles académiques automatiques.
- Mémoire : index de fragments abstraits (rôles, intervalles, contour, relations rythmiques, fonction conditionnelle, forme, contraintes et contexte), distance ou compatibilité explicite, récupération et adaptation par les opérateurs. Conserver lien privé à la source et provenance de chaque adaptation ; contrôle de proximité avec les sources lorsque pertinent, sans prétendre garantir une absence universelle de ressemblance.

Le Billboard est un échantillon conditionné par la popularité et la disponibilité, pas une vérité esthétique. Inclure les autres corpus et exemples selon leur apport. Ne pas fabriquer d'exemples de chansons absentes. Les données privées sont accessibles uniquement par un fournisseur local autorisé, avec séparation des résultats dérivés publiables et des actifs tiers. Si non montées, les chemins empiriques concernés retournent BLOCKED/MISSING_ASSET, les opérations académiques continuent de fonctionner.

Choix initial : manifests JSON, observations structurées, index SQLite, calcul NumPy lorsque pertinent. Éviter un data lake ou un moteur vectoriel obligatoire ; les descripteurs doivent être musicalement justifiés et inspectables. Le cache dérivé est indexé par empreinte d'actif, opération et édition du savoir ; reconstruisible.

### 7. Réalisation et production sonore

Architecture d'une chaîne audio sans DAW propriétaire :
parties et intentions → performance explicite → sources sonores → pistes/stems → graphe de routage et traitements → rendu → analyse signal et critique → révision.

Adopter des interfaces de fournisseurs de sons : synthèse de référence locale, échantillons et SoundFonts autorisés, sources vocales ou instrumentales facultatives. Le moteur ne dépend pas du site ni d'un fournisseur commercial. Un premier rendu local simple (MIDI avec banque autorisée ou synthèse déterministe PCM) est acceptable pour démontrer une tranche ; il ne constitue pas une orchestration réaliste ou un chant expressif complet. Les adaptateurs de voix doivent distinguer plan prosodique, phonèmes et audio effectivement rendu. Un fournisseur de chant externe éventuel est facultatif ; le raisonnement et les plans demeurent disponibles sans lui.

Le graphe audio décrit nœuds typés (source, instrument, gain, filtre, dynamique, délai, réverbération, spatialisation, bus, sortie), paramètres en unités déclarées, automation, canaux et latences ; DAG pour les flux ordinaires, boucles explicites uniquement si elles ont un délai et des garanties de stabilité. Rendu hors ligne prioritaire, blocs déterministes, fréquences d'échantillonnage et conversions explicites. Préserver synchronisation entre stems, horloge performance et audio, politique de tail et headroom. Première chaîne de traitement paramétrique et mixage simple ; approfondir synthèse, effets, perception, espace et évaluation selon matière académique. Aucun hébergement arbitraire de plugins binaires ni temps réel à faible latence requis. Les métriques de niveau, crête, clipping, spectre, enveloppe ou balance sont des observations, pas un jugement de qualité absolue.

## Données / modèles

### Contrats d'identité, temps et représentations

Les noms ci-dessous désignent des contrats cibles, non des classes déjà présentes. Réutiliser les types compatibles existants et préserver les preuves P0. En Python, préférer dataclasses immuables, types explicites et collections bornées ; DTO de transport séparés. JSON versionné, validation aux frontières et aucune dépendance HTTP dans les objets du noyau.

| Objet | Données essentielles / invariants |
| --- | --- |
| Work / Asset | Identité stable de l'œuvre et des versions, hash, format, provenance, droits, accès, état de disponibilité ; plusieurs actifs peuvent décrire une même œuvre. |
| MusicalDocument / Realization | Identité, révision, parties, pistes, événements, segments, horloges, profils, liens vers actifs ; les réalisations ne sont pas des conclusions. |
| MusicalEvent | ID stable, type (note, silence noté, geste, objet sonore, contrôle, etc.), coordonnées, valeur et source ; variantes spécialisées au lieu d'un objet note universel. |
| Pitch / Tuning | Graphie et octave si connues, valeur MIDI si encodée, fréquence ou intervalle/offset rationnel si pertinent, système et référence ; ne pas forcer 12-TET. |
| Part / Voice / Track | Partie intentionnelle, voix musicale et piste technique distinctes ; appartenance attestée ou hypothétique, rôles et instrument déclarés. |
| MusicalScope / Segment | Sélection par IDs, intervalles d'une horloge et/ou hiérarchie ; segmentations alternatives et portées versionnées. |
| Alignment | Correspondance partielle entre événements de notation, MIDI, texte et audio, preuve et ambiguïtés ; plusieurs-à-plusieurs possible. |
| Context / StyleProfile | Cadres théoriques, conventions, période, effectif, langue, hypothèses et sources ; ensembles compatibles ou concurrents. |
| Intent / Objective | Intention de l'appelant et portée, direction expressive/formelle, horizon, priorités, critères ; ne pas confondre avec intention inférée. |
| Constraint / Lock | ID, propriétaire, portée, prédicat ou champ protégé, force, conditions, justification, priorité et version ; aucune relaxation implicite d'une contrainte stricte. |
| Observation / EvidenceItem | Fait encodé ou dérivé, coordonnées, route, version, source ; réutiliser IDs de preuves, pas de double comptage. |
| Assertion / Claim | Assertion de savoir P0 distincte d'une interprétation d'œuvre ; appuis, objections, alternatives, conditions, statut et révision. |
| Evaluation | Critères séparés, satisfaction/violation/inconnu/non applicable, métriques avec unités, preuve et portée ; score uniquement si politique explicite. |
| Proposal / Patch | Révision de base, modifications atomiques, préconditions, dépendances, intentions ciblées, évaluations, provenance, coût et alternatives ; ne mutent pas l'état. |
| Session / Revision | État accepté, parents, intents, locks, édition du savoir, décisions, hash et journal ; branches de variantes possibles. |
| Run / Job / Artifact | Entrées/version, opération, paramètres, budget, graine, états, trace, sorties/artefacts et erreurs ; fichiers volumineux hors JSON. |
| EmpiricalObservation / MemoryItem | Corpus/édition, descripteurs contextualisés, conditions, données manquantes, méthode, provenance et niveau de revue ; ne devient pas assertion universelle. |
| Performance / AudioGraph | Horloge d'exécution, commandes expressives et sources, routage, paramètres, automation et artefacts PCM ; liens à l'écriture et à l'analyse signal. |

Les coordonnées musicales symboliques sont rationnelles (numérateur/dénominateur, dénominateur positif) en unité déclarée, par exemple noire relative à une origine, avec ticks et résolution originaux conservés. Temps de performance en microsecondes ou rationnels selon précision ; audio en index d'échantillon avec fréquence et canal. Intervalles [start,end) par défaut pour les opérations temporelles, points instantanés séparés, autres conventions explicites. Conserver tempo, métrique et conversions versionnées ; une position de mesure n'est pas toujours déterminable. Ne pas aligner deux horloges par simple égalité numérique. Les nombres non finis sont interdits dans JSON ; inconnus représentés par null accompagné d'un motif si pertinent.

Un ID d'événement ne dépend pas de sa hauteur, son ordre dans un tableau ni son timestamp modifiable. Une transformation conserve l'identité pour une modification du même événement, ou produit une nouvelle identité avec derived_from lors de copie, scission ou fusion. L'identité des événements importés doit être stable pour une même version d'actif/adaptateur. Les objets supprimés restent référencés historiquement. Les graphes d'interprétation sont attachés à une révision et une édition du savoir.

### Contraintes, décisions et inconnues

Quatre niveaux sémantiques : verrouillage humain ; contrainte stricte explicite (incluant intégrité du modèle) ; préférence/intention souple ; convention conditionnelle. Une convention peut être promue en contrainte par l'appelant ; elle ne l'est pas automatiquement. Une contrainte stricte indéterminée faute de données n'est pas satisfaite par défaut. Les états musicaux de conformité sont distincts des états techniques d'exécution.

Un verrou spécifie ce qui est protégé : présence et identité, champs (hauteur, durée, placement, texte, rôle), valeurs de référence, ou portée structurelle. Les locks peuvent concerner notes, motifs, pistes, sections ou décisions. Les dépendances indirectes sont contrôlées lors de l'évaluation du patch (p. ex. une transposition globale modifie une note verrouillée, même si le patch cible la tonalité). Modifier un verrou requiert une commande séparée et explicite de l'appelant autorisé. L'état conserve l'origine user/agent/import et la raison des changements.

Pour chaque conflit, retourner contraintes impliquées, événements/portées concernés, preuve ou données manquantes, et options de réparation. Une option qui suppose de relâcher une contrainte stricte est marquée comme requérant décision humaine, non auto-appliquée. Distinguer preuve d'incompatibilité et absence de solution trouvée.

### Persistance et versionnement

- Sources : Git et manifestes existants ; édition du savoir par hash des entrées pertinentes et version des opérateurs. Ne pas muter les sources via une session.
- Sessions : port Repository avec implémentation mémoire pour appels simples, SQLite local transactionnel pour sessions persistantes et service mono-nœud. Journal append-only des commandes acceptées et révisions ; snapshots sérialisés pour reconstruction sans réexécuter des algorithmes potentiellement changés. Pas d'event sourcing distribué.
- Artefacts : stockage local hors dépôt par hash et manifeste (MIDI, notation, WAV, stems, rapports, index). Port de stockage pour remplacer par stockage objet si nécessaire. Accès via identifiants et politique de session, jamais via chemin arbitraire fourni par un client HTTP.
- Caches : reconstruisibles, clés par édition, inputs, versions et paramètres ; aucune vérité musicale ne dépend uniquement d'une entrée de cache. Les résultats d'analyse sur des états anciens ne sont pas réutilisés comme résultats courants.
- Migrations : schema_version séparée de engine_version et knowledge_version. Migrations explicites, compatibilité de lecture ou erreur structurée, pas d'écrasement silencieux des sauvegardes. Les rapports et commandes CLI historiques gardent leurs contrats jusqu'à dépréciation documentée.
- Concurrence : expected_revision à l'écriture ; transaction atomique vérifiant révision, verrouillages et intégrité. Des variantes partent de la même base ; seules des fusions validées ou un recalcul permettent d'appliquer un candidat ancien. Les décisions humaines sont historisées.

SQLite est le choix initial pour sa simplicité et son fonctionnement local, pas un engagement à une topologie distribuée. Les actifs privés, sessions utilisateurs et fichiers audio générés ne sont pas commités automatiquement. Définir rétention et suppression des données privées au déploiement ; les preuves partageables sont explicitement sélectionnées.

## Flux

### A. Ingestion et analyse d'une réalisation

1. L'appelant fournit actifs, profil ou cadre éventuel, question et portée. Valider format, taille, limites et disponibilité ; enregistrer hash et métadonnées, préserver l'original.
2. Les adaptateurs construisent la représentation canonique partielle et les liens de provenance. Conserver données non interprétées et avertissements, sans inventer voix, graphies, alignements ou perceptions.
3. Le coordinateur choisit les routes P0 prêtes ; les agents produisent observations et interprétations candidates et les confrontent entre domaines. Une route bloquée n'empêche pas une autre.
4. Agréger hypothèses, contradictions, limites, portée et dépendances ; renvoyer rapport structuré et, si utile, une restitution compatible avec les rapports actuels.
5. Un nouvel actif ou contexte déclenche le réexamen des conclusions affectées. Ne pas déclarer un phénomène absent si le détecteur est indisponible ou la route insuffisante.

### B. Cocomposition descendante et ascendante

1. Créer une session à partir d'une réalisation vide ou importée. Ajouter intentions, contraintes, priorités, conventions, verrous.
2. À partir d'un plan descendant (forme, fonctions, trajectoire expressive) ou d'une cellule ascendante (motif, rythme, texte), identifier les décisions libres et leurs dépendances. Le plan est une hypothèse de travail, pas une obligation absolue sauf intention stricte.
3. Produire un ensemble borné de candidats : chaque agent fournit patches et raisons. Les appliquer uniquement à une copie de travail ; vérifier intégrité, contraintes strictes et locks avant classement.
4. Réanalyser les réalisations par le noyau commun. Les agents peuvent signaler un conflit entre deux disciplines et proposer des corrections locales ou une révision du plan supérieur. Comparer les candidats, conserver ceux qui diffèrent musicalement.
5. Retourner variantes et explications ; si la demande est déléguée, une politique explicite peut sélectionner et accepter automatiquement un candidat admissible. Sinon aucune modification avant acceptation explicite.
6. L'utilisateur accepte, adapte, rejette ou demande une autre proposition. La transaction crée une nouvelle révision et réexamine ce qui a changé. Les candidats rejetés peuvent servir de contexte de préférence de la session, non de vérité générale.

Exemple : mélodie verrouillée, cible de cadence et forme A–B–A. L'agent harmonie cherche des suites compatibles, l'agent voix des mouvements réalisables, l'agent forme évalue le contraste et le retour. Si la cadence prévue implique un changement de note verrouillée, rechercher basse, rythme harmonique ou voix intérieures alternatifs. Si le développement local rend la durée de B insuffisante, proposer de revoir B, à moins que sa durée soit stricte. Le moteur explique quel choix doit être délégué ou modifié, sans effacer la mélodie. La composition n'est pas la simple inversion de l'analyse : elle mobilise la recherche et l'évaluation partagée.

### C. Révision incrémentale et convergence

```text
base = snapshot(revision, knowledge_edition)
agenda = routes(question, changed_scopes, available_evidence)
while agenda and budget.remaining():
    task = select_ready(agenda)
    result = execute(task, immutable_workspace)
    record(result, read_versions, evidence, seed)
    invalidate_affected_dependents(result)
    candidate = reconcile_proposals_and_objections()
    if candidate:
        verify_locks_and_hard_constraints(candidate)
        reobserve_and_evaluate(candidate, affected_scopes)
    if repeated_state_or_no_progress():
        break_with_explanation()
return admissible_candidates, conflicts, blocked_routes, trace
```

Pseudo-code d'orientation, non algorithme livré. L'invalidation propage dépendances d'identité, de portée (recouvrement, voisinage, hiérarchie, domaine) et de version. Une opération déclare aussi les dépendances non locales pertinentes (centre tonal, tempo, forme globale, style) ; à défaut d'une frontière sûre, recalculer plus largement. Ne pas limiter arbitrairement à la mesure modifiée. Établir le graphe des tâches à chaque changement significatif, conserver une trace bornée et les causes de révision. Terminer en cas de résultat admissible selon demande, budget épuisé, absence de tâches prêtes ou cycle non résolu. Un job annulé peut retourner un état partiel explicite sans commit.

### D. Corpus et mémoire

Lancer un job d'ingestion pour un manifeste autorisé. Extraire des observations avec les mêmes opérateurs que l'analyse normale. Construire des populations explicites, statistiques et hypothèses, mesurer leur portée et sélectionner les solutions abstraites indexables. Une demande de composition récupère des options compatibles avec l'intention, les adapte, puis les évalue comme toute autre proposition. Les statistiques peuvent informer un classement contextuel, mais ne supplantent pas une contrainte humaine ou une convention explicitement choisie. Aucune mutation automatique de l'édition académique par apprentissage.

### E. Arrangement, voix, interprétation et audio

Une réalisation symbolique acceptée ou candidate alimente une demande de mise en texture et d'instrumentation. Déduire des possibilités à partir de profils déclarés, signaler les limites de jeu ou d'équilibre. Pour le chant, travailler avec langue, texte, phonèmes, accents et alignements ; rendre des hypothèses, demander les données manquantes. Les intentions expressives deviennent plans de performance, sans réécrire les notes symboliques. La chaîne audio réalise les plans disponibles, produit stems, mix, trace de ressources et observations acoustiques. Le coordinateur peut proposer une correction d'orchestration, d'interprétation ou de DSP à la bonne couche ; une mesure de clipping ne justifie pas automatiquement de modifier la composition.

### F. Parcours externe intégrateur et preuve

Un client indépendant importe une mélodie, crée la session, pose intentions et verrouillages, demande développement et arrangement, sélectionne une variante, demande interprétation et audio, récupère analyse/critique, change une contrainte et obtient une nouvelle proposition ou un conflit explicite. Réutiliser au départ un exemple pédagogique existant approprié et une réalisation originale autorisée pour illustrer le chemin bidirectionnel ; étendre ensuite aux parcours vocaux, empiriques et de production. Les sorties musicales et audio doivent être examinées, pas seulement leur présence. Le scénario n'est pas une preuve exhaustive des domaines.

## Décisions structurantes

| ADR | Décision | Justification / condition de réexamen |
| --- | --- | --- |
| A01 | Python >=3.11, package anamu_analysis et setuptools préservés ; mido existant, NumPy en extra audio. | Capitaliser le code et ses utilisateurs. Nouveau package ou changement de stack seulement si besoin mesuré. |
| A02 | Monolithe modulaire, API Python publique d'abord ; HTTP en adaptateur. | Une seule théorie et exécution offline. Séparation de processus possible pour CPU/DSP, sans distribuer prématurément le domaine. |
| A03 | Modèle canonique partiel, représentation multimodale avec P0 et provenance ; adapters legacy. | Éviter un schéma MIDI universel ou une réécriture du modèle existant. |
| A04 | Registre d'opérations fines et composées ; capacités explicites et routes alternatives. | L'API doit offrir plus que analyse/compose. Éviter catalogue sans exécution. |
| A05 | Graphe typé à trois couches, dépendances versionnées et invalidation. | Raisonnement révisable sans confondre ordre musical, pédagogique et calcul. |
| A06 | Agents algorithmiques coopératifs, coordinateur unique d'état, recherche bornée multiobjectif. | Interactions réelles, auditabilité, pas de LLM indispensable ni d'optimalité fictive. |
| A07 | Sessions et révisions optimistes ; propositions isolées ; locks vérifiés atomiquement. | Préserver la contribution humaine, offrir variantes, annulation et révision. |
| A08 | Savoir académique, observation empirique et choix humain séparés ; corpus en lecture seule. | Limiter biais, copie et conclusions illégitimes ; respecter droits. |
| A09 | SQLite + fichiers d'artefacts locaux, ports de stockage. | Faible coût de déploiement, usage offline ; évoluer selon concurrence, volumes et mesures. |
| A10 | HTTP JSON REST orienté ressources et opérations, OpenAPI, jobs asynchrones, SSE optionnel. | Interopérabilité linguistique, sans imposer un client ; pas de GraphQL ni WebSocket obligatoire. |
| A11 | Adaptateur ASGI FastAPI + Pydantic en extra facultatif proposé, serveur Uvicorn en extra ; contrats Python indépendants. | Génération OpenAPI et validation des DTO ; versions exactes à épingler après vérification de compatibilité. Ne pas importer la stack serveur dans le noyau. |
| A12 | Rendu audio hors ligne, chaîne DSP explicite et fournisseurs optionnels. | Démontrer toute la chaîne sans construire un DAW ou promettre le temps réel. |
| A13 | Migration verticale, façades de compatibilité, pas de big bang. | Agents simultanés, nombreuses capacités existantes ; préserver preuves et chemins. |
| A14 | Validation musicale réelle selon DEFINITION_OF_DONE, politique tests/CI inchangée. | Pas de preuve fabriquée ni de quota ; autorisation distincte avant évolution des suites de tests. |

Les ADR fixent des choix techniques délégués à l'architecte, non des technologies constatées déjà présentes (notamment HTTP/ASGI, SQLite de sessions, jobs, moteur de recherche et chaîne de rendu). Aucun SLO arbitraire n'est fixé. Instrumenter temps d'exécution par opération, coût des propositions, taille des graphes, taux d'invalidation, mémoire et taille des sorties ; mesurer sur cas représentatifs avant de fixer des budgets par défaut ou objectifs chiffrés. Les budgets exposés sont des limites de ressources, non des quotas de validation.

### Séquence de migration

- M0 : harmonisation des documents normatifs de phase et responsabilités, cartographie ciblée des primitives publiques et preuves, gel des contrats essentiels et interfaces de domaine. Ne pas créer une nouvelle phase d'audit exhaustif.
- M1 : première tranche bidirectionnelle sur harmonie/voix/motif avec modèle minimal, adaptateur legacy, intentions/locks, proposition et évaluation via noyau, révision et résultat accessible Python puis HTTP. Les agents de domaine peuvent travailler dès la signature des ports.
- M2 : agenda coopératif, alternatives et invalidation réelle entre plusieurs domaines ; développement forme/rythme et adaptation à partir de mémoire. Brancher progressivement les parcours spécialisés existants.
- M3 : arrangement, prosodie, performance et réalisation audio dans le même modèle ; boucler critiques sur corrections. Développer ces modules en parallèle dès leurs contrats définis.
- M4 : parcours intégrateur complet externe, corpus enrichi et couverture académique essentielle ; traiter les lacunes qui bloquent, mesurer et durcir les interfaces. Les capacités déjà livrées ne sont pas retenues jusqu'à ce jalon.

Les jalons sont des points d'intégration, pas des verrous de phase pour tous les chantiers. Un module vocal, audio ou de corpus peut être livré avant M2 s'il est utile indépendamment et respecte ses ports. Ne pas déplacer simultanément les modules centraux ; utiliser adaptateurs, évolution additive et dépréciation explicite. Les modifications du moteur restent sous analysis/, sauf exceptions autorisées et fichiers de pilotage. Les preuves existantes sont conservées et référencées.

## Interfaces (API, UI, IO)

### API Python — contrat primaire

Proposer une façade stable `anamu_analysis.service` exposant un service de musique (noms indicatifs) ; les anciennes fonctions restent disponibles. Les opérations sont réutilisables sans session persistante, les parcours interactifs utilisent les sessions.

```python
# Contrat cible illustratif, non implémenté.
service = MusicService(knowledge_provider=..., repositories=..., resources=...)
catalog = service.capabilities(context=...)
analysis = service.execute(OperationRequest(
    operation_id="...", inputs=..., scope=..., parameters=..., budget=...
))
session = service.create_session(initial_document=..., knowledge_version=...)
revision = service.command(session.id, expected_revision=session.revision,
                           command=SetIntent(...))
proposals = service.propose(session.id, revision=revision.id, request=...)
evaluation = service.evaluate(session.id, revision=revision.id,
                              candidate=proposals.items[0].id)
new_revision = service.accept(session.id, expected_revision=revision.id,
                              proposal_id=proposals.items[0].id)
```

Le service est l'entrée de référence pour opérations, composition, comparaison, corpus et réalisation. Les clients ne doivent ni importer detectors.py comme interface stable, ni réimplémenter l'arbitrage. Un appel direct peut être synchrone ou retourner un handle de job pour travaux lourds. Les opérations fines exposent paramètres et limites réels, et les opérations composées retournent sous-opérations, décisions et références de preuves.

### API HTTP v1 — ressources et routes cibles

Version du transport dans /v1 ; version de schéma dans les enveloppes. Les routes suivantes définissent la surface recommandée, peuvent être mises en œuvre progressivement et ne doivent pas annoncer une capacité non disponible.

| Méthode et route | Contrat |
| --- | --- |
| GET /v1/capabilities | Opérations implémentées et disponibles, types, entrées, sorties, paramètres, limitations, éditions ; filtrer par domaine et modalités. |
| GET /v1/knowledge/concepts ; GET /v1/knowledge/concepts/{id} | Savoir, sources, conditions, routes et relations autorisées. |
| GET /v1/knowledge/assertions/{id} ; POST /v1/knowledge/query | Assertions et navigation typée, filtrée, paginée ; pas de requêtes arbitraires sur stockage. |
| POST /v1/assets ; GET /v1/assets/{id} | Import contrôlé, métadonnées, disponibilité et droits ; uploads ou identifiants de fournisseurs autorisés. |
| POST /v1/operations/{id}/runs | Exécuter opération fine ou composée, scope, paramètres, contexte, version, budget ; résultat ou job. |
| POST /v1/analyses | Parcours d'analyse globale ou ciblée, réutilisant le service d'opérations. |
| POST /v1/sessions ; GET /v1/sessions/{id} | Créer/lire une session et sa révision courante. |
| GET /v1/sessions/{id}/revisions/{rev} | Lire une version immuable, avec pagination/sélection des grandes collections. |
| POST /v1/sessions/{id}/commands | Commandes typées : set_intent, add_constraint, unlock, edit, accept_proposal, reject_proposal, revert_to ; expected_revision obligatoire. |
| POST /v1/sessions/{id}/proposals | Proposer, compléter, développer, réparer, transformer, arranger ou interpréter ; portée, révision et politique. |
| GET /v1/sessions/{id}/proposals/{pid} | Lire patch, état, évaluations et provenance. |
| POST /v1/sessions/{id}/evaluations | Critiquer ou comparer des réalisations/candidats sans mutation. |
| GET /v1/explanations/{id} | Explication structurée, preuves, conditions, objections et décisions ; filtrage selon droits. |
| GET /v1/corpora ; POST /v1/corpora/{id}/statistics | Métadonnées, disponibilité, population, calcul statistique borné. |
| POST /v1/corpora/{id}/discoveries ; POST /v1/memory/query | Jobs de découverte, retrieval et solutions abstraites contextualisées ; protection des sources privées. |
| POST /v1/renders ; POST /v1/exports | Rendu ou export selon révision, profil, paramètres et formats supportés, artefacts et avertissements. |
| GET /v1/jobs/{id} ; POST /v1/jobs/{id}/cancel | État, résultats partiels, erreur, annulation coopérative ; reprise via nouveau job sauf checkpoint explicite. |
| GET /v1/jobs/{id}/events | SSE optionnel, progression et événements numérotés ; polling suffisant au départ. |
| GET /v1/artifacts/{id} | Métadonnées/flux autorisé, type MIME, hash, taille ; fichiers volumineux hors enveloppe JSON. |

Une commande de mutation n'est jamais une opération GET. Les requêtes coûteuses retournent 202 + job_id, un état terminal peut contenir des résultats partiels. Les commandes persistantes utilisent une clé d'idempotence dans la portée de la session et du principal : même clé et même payload → même réponse ; payload différent → conflit. HTTP 409 ou précondition 412 pour révision obsolète, 422 pour données invalides, 404 pour ressource absente/non accessible selon politique, 413/429 pour limites et 503 pour dépendance temporairement indisponible. Une demande musicalement impossible valide peut produire un résultat métier UNSAT/CONFLICT sans être une erreur serveur. Ne pas faire passer un job échoué pour une exécution musicale concluante.

Exemple de demande de propositions (contrat cible, pas un endpoint déjà livré) :

```json
{
  "base_revision": "rev-42",
  "operation": "develop",
  "scope": {"segment_ids": ["section-b"]},
  "intent_ids": ["formal-contrast", "cadential-goal"],
  "policy": {"commit": "manual", "allow_soft_violations": true},
  "budget": {"max_candidates": 12, "seed": 71}
}
```

Les nombres de l'exemple sont des paramètres choisis par un client fictif, non des quotas ou défauts imposés. Les locks sont lus dans la révision : leur omission du payload ne les désactive pas.

Exemple de résultat partiel (illustratif) :

```json
{
  "schema_version": "1",
  "run_id": "run-81",
  "base_revision": "rev-42",
  "engine_version": "<version>",
  "knowledge_version": "<manifest-hash>",
  "status": "PARTIAL",
  "proposals": [{"id": "p1", "patch_id": "patch-1",
    "strict_constraints": "SATISFIED", "evaluation_id": "eval-1",
    "explanation_id": "why-1"}],
  "unresolved": [{"kind": "MISSING_EVIDENCE", "scope": "section-b",
    "required": ["verified_voice_identity"]}],
  "termination": {"reason": "BUDGET_EXHAUSTED", "seed": 71}
}
```

Un candidat n'est marqué SATISFIED que pour les contraintes strictes effectivement applicables et vérifiées ; si une preuve manque pour une contrainte stricte, il reste indéterminé et non acceptable en l'état. Les données manquantes de l'exemple peuvent concerner une interprétation facultative. Les explications retournent références aux preuves, critères utilisés, alternatives et différences, pas une chaîne de pensée d'un modèle.

### Formats IO et politique de fidélité

| Format | Engagement |
| --- | --- |
| JSON canonique versionné | Format principal de sessions, intentions, opérations, graphes et résultats structurés ; schémas documentés. |
| MIDI SMF | Import historique et export des réalisations/performance compatibles ; warnings pour graphie, microtonalité, voix et métadonnées perdues. |
| MusicXML | Import restreint existant, export notation progressivement ; l'étendue réellement supportée est annoncée. |
| Humdrum **kern, DCML TSV, grilles jazz, LilyPond | Préserver les parcours existants, exposer adaptateurs lorsque justifié, pas de promesse de round-trip complet. |
| Texte/paroles | UTF-8, langue/structure, alignement syllabes/phonèmes en JSON ; paroles non alignées restent non alignées. |
| WAV PCM et stems | Entrée audio PCM existante, sortie de référence avec fréquence, canaux, durée, time origin et manifestes ; autres codecs en adaptateurs facultatifs. |
| CSV / JSON de corpus | Exports dérivés autorisés, agrégats, provenance, unités et populations ; aucun actif tiers privé par défaut. |

Les import/export retournent diagnostic de capacités et pertes. Un MIDI ne reconstitue pas une partition fidèle, une partition ne fixe pas une performance, une waveform ne révèle pas toutes les intentions. Prévoir export de plans partiels lorsqu'un fournisseur de rendu manque. Les artefacts portent types, version, empreinte et liens à la réalisation.

### UI et intégration client

Aucun front-end obligatoire ; le site pédagogique reste indépendant. Fournir une CLI compatible avec `anamu-analyze`, puis commandes documentées ou une CLI additionnelle pour sessions/opérations/rendus et un exemple de client HTTP indépendant. Les clients peuvent présenter variantes, conflits, verrouillages, carte de dépendances, explications et previews grâce aux objets d'API. Le moteur ne présume aucune UX ni intégration DAW.

### Sécurité, ressources et exploitation

Mode local par défaut, écouter loopback sauf déploiement explicite ; en réseau, authentification et contrôle d'accès session/actif/job, TLS au proxy ou serveur, pas d'accès anonyme aux corpus privés. Authentification et quotas au service, pas dans les opérateurs musicaux. Séparer workers de calcul CPU/audio du serveur si nécessaire ; au départ file locale bornée, états persistés et récupération des jobs interrompus. Aucun broker externe obligatoire. Limiter taille et durée des entrées, expansions de recherche, fichiers, sorties, décompression et analyse XML (pas d'entités externes), parser sans exécuter code, pickles ni contenu du corpus. Aucun fetch réseau arbitraire via chemin/URL client ; les fournisseurs d'actifs sont explicitement autorisés. Journaux sans paroles privées, chemins sensibles ou données musicales complètes par défaut. Métriques par opération et jobs, corrélation run_id, logs structurés. L'isolation multi-tenant et les limites d'exposition doivent être démontrées avant ouverture publique, non supposées parce que le service fonctionne en local.

## Risques & dettes

| Risque | Prévention / prochain résultat concret |
| --- | --- |
| Dérive analyse vs composition | Choisir les connaissances réutilisables en premier ; montrer analyse, proposition ou transformation et critique avec le même évaluateur. |
| Silos de détecteurs et parcours autonomes | Cartographier les vrais points d'entrée, brancher des façades incrémentales, prouver au moins une interaction réelle pour la tranche concernée. |
| Explosion combinatoire / oscillation | Contraintes et heuristiques contextualisées, budgets, beam/backtracking selon cas, détection d'états répétés, diagnostics honnêtes. |
| Graphe surabstrait ou graphe de dépendance incomplet | Commencer par dépendances réellement utilisées ; valider un changement avec invalidation et recalcul, fallback large si incertain. |
| Faux score esthétique universel | Critères séparés, contexte, trade-offs explicites ; statistiques de popularité non normatives. |
| Faux positif de compatibilité ou verrouillage indirect | Validation de patch sur snapshot complet, stricts inconnus non satisfaits, commit atomique ; ne pas masquer les conflits. |
| Données incomplètes et formats hétérogènes | Routes P0, types partiels, alignements prouvés, erreurs explicites, contre-cas selon modalités. |
| Érosion des sujets clos et inflation de suivi | Conserver D01–D13, preuves et statuts ; évaluer D05–D12 selon code réel, ne rouvrir qu'en cas de défaut essentiel ou périmètre explicitement étendu. |
| Couverture académique incomplète | Relier chaque capacité à matière disponible et preuves ; ne pas reprendre une recherche close sans élément nouveau. |
| Biais, fuite de corpus, reproduction | Manifeste de disponibilité, séparation des œuvres entre ensembles, droits et filtres de proximité, agrégats contrôlés. |
| Audio/voix trop superficiels | Chaîne instrumentale et vocale explicite, métriques signal, preuves audio, limites d'écoute et de jouabilité documentées ; ne pas appeler synthèse de référence « production complète ». |
| Conflits multi-agents et fichier de registre partagé | Propriétaires par famille de modules, interfaces stables, lots ciblés, mises à jour du registre coordonnées, pas de refactor global concurrent. |
| Compatibilité historique et performance | Façades, migrations progressives, comparer résultats et preuves réellement nécessaires ; mesurer plutôt que garantir un SLO sans base. |
| Restrictions de tests et CI | Conserver politique actuelle ; exécutions musicales réelles via workflows autorisés. Demander autorisation distincte pour stratégie de suites de non-régression ; ne pas bloquer les livraisons déjà démontrables. |
| Secrets et actifs utilisateurs | Fournisseurs explicites, sandbox des entrées, limites de ressources, stockage hors repo, auth et suppression selon politique de déploiement. |

### Clôture et validation

Appliquer les six critères de [DEFINITION_OF_DONE.md](DEFINITION_OF_DONE.md) : couverture du savoir essentiel, capacité opérationnelle, robustesse musicale essentielle, intégration, preuve réellement exécutée et examinée, traçabilité. Pour chaque capacité générative pertinente, démontrer une réalisation originale ou transformation, réutiliser l'analyse pour la critiquer et montrer les limites déterminantes ; une seule preuve bien choisie peut suffire pour un périmètre donné. Pour une capacité non générative, démontrer son apport réel et expliciter pourquoi la symétrie ne s'applique pas.

Utiliser les exemples et preuves existants quand ils répondent à la question, puis les vrais workflows musicaux autorisés si nécessaire. Les sorties doivent être examinées selon la connaissance musicale et les contre-cas importants. Un résultat CI verte, une simple compilation, une couverture d'endpoints ou un inventaire ne prouvent pas la maîtrise. Ne pas créer de suites de tests d'intégration, unitaires ou de non-régression ni modifier CI documentaire sans décision séparée. La preuve de parcours métier réel est autorisée selon les consignes ; ne pas déguiser une nouvelle suite de tests en workflow musical. L'architecture n'autorise aucune modification supplémentaire des contrôles existants.

Le suivi AVANCEMENT.md garde les IDs existants ; le planificateur établit une correspondance des sujets vers les chantiers ci-dessous, précise les manques essentiels et les preuves déjà suffisantes. Ne pas additionner les pourcentages historiques et nouveaux ni calculer un taux global artificiel.

## Découpage recommandé en chantiers (5-10, indépendants)

### Organisation générale

Neuf chantiers C01–C09 (identifiants d'architecture nouveaux, distincts des D01–D13 et des anciens sujets C/H/R/etc.). Les chantiers sont **indépendants en responsabilité et en livraison de lots**, pas indépendants de toute interface : ils partagent le noyau et un contrat minimal. Ils doivent pouvoir commencer sur interfaces gelées et fixtures musicales existantes, en évitant d'attendre l'achèvement intégral de C01 ou C02. Un port provisoire ne doit pas être présenté comme preuve finale d'intégration. Chaque chantier possède son périmètre de fichiers, ses opérations et ses preuves ; modifications transversales négociées avec le propriétaire.

| Chantier | Propriété | D historiques principalement repris | Contrats consommés |
| --- | --- | --- | --- |
| C01 Socle musical, savoir et I/O | model, adapters, knowledge, raisonnement P0, identité/version | D13 + connaissances communes | Sources, formats existants |
| C02 Coordination, recherche et sessions | coordination, service state, storage sessions | D12 transversal | C01, ports de domaine |
| C03 Harmonie, mélodie et polyphonie | relations et opérateurs harmoniques/contrapuntiques | D01, D02, part de D09 | C01 |
| C04 Motifs, rythme, forme et styles | transformations, hiérarchie, cadres, développement | D03, D04, D05, D09, D10 | C01, port C03 |
| C05 Arrangement, orchestration et interprétation | instrumentation, textures, performance | D06, D08 | C01, ports C03/C04 |
| C06 Voix, texte et dramaturgie | langue, prosodie, alignements et chant | D11, part D05/D08 | C01, ports C03/C04/C05 |
| C07 Acoustique, rendu et production | audio, DSP, synthèse, mixage et perception | D07 | C01, contrats performance C05/C06 |
| C08 Corpus, découverte et mémoire musicale | ingestion, stats, hypothèses, retrieval | D12 empirique + corpus | C01, ports d'opérations C03–C07 |
| C09 API externe, intégration et livraison | api, CLI, façade de transport, preuve intégratrice, pilotage | D13 surface externe | Ports C01–C08 |

D09/D10 sont transversaux : C04 possède le modèle de cadre/style/forme non tonale, C03 possède la sémantique harmonique et contrapuntique applicable, les autres modules interprètent le cadre sans le redéfinir. C02 possède l'arbitrage transversal, C08 possède les données de mémoire, C01 possède le graphe de savoir et les schémas partagés. C09 ne doit pas devenir une équipe qui réimplémente les capacités musicales pour exposer une API.

### C01 — Socle musical, savoir, graphes et I/O

**Mission :** établir les contrats minimaux réutilisables, et rendre les entrées/observations existantes interopérables. Réutiliser knowledge.py, les fichiers de registre, les représentations/contrats D13, P0, midi_io.py et les parcours notation.

- Premier lot : contrat d'identité/coordonnées et adaptateur du chemin MIDI actuel ; snapshot de savoir, ports d'opérations et routes de preuve ; une analyse historique préservée.
- Lots suivants : graphes typés et invalidation indexable, sérialisation, alignements partition/MIDI/texte/audio, systèmes de hauteurs alternatifs, export progressif et compatibilité.
- Livrable public : représentation canonique partielle, catalogue d'opérations et requête de savoir, diagnostics de disponibilité, import/export documentés.
- Clôture : les mécanismes essentiels du contrat P0 et du D13 sont réellement utilisés dans les domaines, les versions/coordonnées alternatives sont préservées, la preuve manquante reste explicite. Exemple d'entrée multimodale avec alignement partiel et une conclusion révisable.
- Limite : ne pas construire toutes les représentations imaginables ni réindexer le dépôt ; laisser la sémantique des relations aux propriétaires musicaux.

### C02 — Coordination, recherche, contraintes et sessions

**Mission :** faire coopérer les agents et préserver l'état contrôlé par l'humain. Démarrer avec les ports de C01 et des évaluateurs existants de C03 ; remplacer les fixtures de protocole par de vrais opérateurs dès le premier lot intégré.

- Premier lot : session, snapshot, patch, expected_revision, locks, intentions strictes/souples et évaluation sur une réalisation musicale réelle.
- Lots suivants : agenda de routes P0, agents, recherche bornée, classement multiobjectif, objections, invalidation, cycles, explication et persistance des décisions.
- Livrable public : proposer, accepter/rejeter, réviser, comparer, obtenir conflits et alternatives, annuler un job ; ne pas modifier le savoir par transaction.
- Clôture : démontrer coopération et révision interdomaines (G03/G04/G07), dont un conflit de verrouillage indirect et un cas de recherche inachevée correctement signalé.
- Limite : aucune règle d'harmonie, prosodie ou orchestration dans le coordinateur ; aucun solveur général préalable.

### C03 — Harmonie, mélodie et polyphonie

**Mission :** terminer les acquis D01/D02 essentiels et leur exploitation bidirectionnelle, en respectant cadres tonals, modaux, chromatiques, jazz et non tonals appropriés.

- Premier lot : réutiliser H30 et les primitives de conduite des voix pour proposer une réalisation harmonique autour d'une mélodie verrouillée, distinguer progression littérale, substitution et conflit ; analyse et critique identiques.
- Lots suivants : harmonisation, fonctions alternatives, modulations, voicings, mélodie, dissonances, contrepoint, imitation/polyphonie, réparations localisées et relations multiscalaires.
- Livrable public : opérations fines de relations/transformations et parcours de génération/évaluation, propositions avec préconditions et preuves.
- Clôture : parcours de construction et critique de réalisations musicales contextualisées, variantes essentielles et limites selon matière ; préserver les preuves D02 déjà concluantes.
- Limite : la génération n'impose pas une tonalité ou une convention à tout matériau ; ne pas rouvrir tous les sujets contrapuntiques clos sans écart avéré.

### C04 — Motifs, rythme, forme et cadres stylistiques

**Mission :** réinvestir D03/D04, évaluer D05/D09/D10 réels, intégrer développement et hiérarchie ascendante/descendante.

- Premier lot : prendre motif et rythme d'un exemple existant, appliquer transformations paramétrées, proposer variante et retour, évaluer relations avec le même opérateur que la reconnaissance.
- Lots suivants : développement, métriques, cycles, tensions, articulations, formalisme de plans hiérarchiques et révisions, profils stylistiques et systèmes expérimentaux/relatifs aux traditions disponibles.
- Livrable public : détection et transformation motivique, complétion rythmique, plans et développement de sections, comparaison de formes et alternatives de contexte.
- Clôture : un développement fait évoluer le plan supérieur à partir d'une observation locale, avec preuve des relations entre domaines ; une structure non tonale ou contexte non réductible au MIDI n'est pas forcé dans un modèle tonal.
- Limite : C04 produit plans/contraintes, C03 réalise ou critique les hauteurs selon ses relations ; ni orchestration ni rendu dans ce chantier.

### C05 — Arrangement, orchestration et interprétation

**Mission :** évaluer puis compléter D06/D08 ; relier écriture, rôles, textures et réalisation expressive.

- Premier lot : répartition de parties et rôles dans un effectif explicite, contrôle des tessitures, transpositions et mouvements ; proposition de performance MIDI compatible avec l'écriture.
- Lots suivants : doublures, textures, équilibre, limites instrumentales, phrasés, articulations, dynamiques, rubato, microtiming et gestes ; trajectoires expressives et contraintes d'exécution.
- Livrable public : instrument_profiles, arrange, evaluate_playability, interpret, performance_to_events et plans documentés, avec ambiguïtés.
- Clôture : une modification d'effectif entraîne une révision musicalement pertinente, un plan expressif conserve la partition et ses verrous ; distinguer faisabilité documentée, proxy et audition.
- Limite : le profil GM ne prouve pas l'instrument réel ; C07 produit et analyse le signal.

### C06 — Voix, texte, prosodie et dramaturgie

**Mission :** couvrir les connaissances D11 et leurs liens avec forme, mélodie, rythme, interprétation. Préserver le corpus opéra comme source distincte.

- Premier lot : import texte/paroles avec langue déclarée, syllabation et alignement explicite à une ligne vocale identifiée ; critique d'accent et de durée, proposition de correction.
- Lots suivants : prosodie, phonèmes, respiration, tessiture, construction mélodie/texte, transformations textuelles structurées, dramaturgie, plan de chant et adaptateur sonore facultatif.
- Livrable public : opérations texte-musique, alignement, contraintes vocales, création/complétion et plan vocal exploitable par C07.
- Clôture : un parcours vocal réel montre adaptation d'une mélodie ou d'un texte selon intention et verrous, avec restitution du plan et rendu vocal pour les cas supportés, limites de langue et synthèse explicites. L'absence de fournisseur n'est pas assimilée à un chant livré.
- Limite : aucun agent LLM obligatoire pour écrire des paroles ; privilégier structures, contraintes et mécanismes de transformation ; préserver la provenance et éviter de recopier des paroles privées.

### C07 — Acoustique, synthèse, rendu et production

**Mission :** évaluer D07 et transformer connaissances acoustiques, psychoacoustiques et de production en opérations sur signaux et plans de rendu.

- Premier lot : rendre une performance musicale originale ou existante vers PCM avec ressource autorisée, extraire observations de niveau, enveloppe ou spectre via noyau audio existant, restituer artefact et provenance.
- Lots suivants : choix/transformations de timbre, synthèse, traitements, automation, routage, stems, mixage, spatialisation, analyse conditionnelle, adaptation des paramètres et révision interdomaines.
- Livrable public : render, analyze_audio, compare_audio, propose_processing, graph de production et exports WAV/stems ; fournisseurs facultatifs via ports.
- Clôture : parcours sonore de bout en bout avec au moins les distinctions essentielles de la matière disponible, critique mesurée et correction audible/mesurable pertinente ; expliciter ce qui nécessite écoute humaine.
- Limite : pas de DAW ni éditeur de plugins ; ne pas présenter un rendu simple comme preuve de toutes les capacités perceptives.

### C08 — Corpus, statistiques, découverte et mémoire

**Mission :** exploiter le Billboard réellement accessible et les autres corpus, produire savoir empirique réutilisable, sans en faire une norme esthétique.

- Premier lot : manifeste des œuvres et actifs accessibles, ingestion d'un corpus autorisé par opérations existantes, distribution contextualisée avec population et provenance. Si pop privé indisponible, expliciter et commencer sur corpus autorisé, sans prétendre avoir étudié le Billboard.
- Lots suivants : analyses dérivées cacheables, dédoublonnage, statistiques stratifiées, découverte de régularités et contre-cas, mémoire abstraite, recherche et adaptation, évaluation de proximité.
- Livrable public : catalogue empirique, statistiques, découvertes, mémoire interrogable et adaptation d'une solution par les opérateurs.
- Clôture : G06 démontré sur les actifs concernés, y compris un nouveau contexte non copié et distinction observation/hypothèse ; exploitation Billboard effective lorsque les actifs nécessaires sont disponibles, sinon blocage spécifique restant.
- Limite : pas de prédiction commerciale, pas de réacquisition circulaire ni redistribution de contenu non autorisé.

### C09 — API publique, intégration et livraison

**Mission :** rendre les capacités réellement consommables par des outils externes, garantir cohérence des contrats de transport et organiser le parcours intégrateur. Avec le planificateur, harmoniser la phase dans les documents normatifs en début de chantier (M0).

- Premier lot : façade Python publique, capacités et exécution d'une opération réelle, CLI préservée, adaptateur HTTP minimal documenté ; ne pas annoncer routes non opérationnelles comme disponibles.
- Lots suivants : sessions, commandes, propositions, corpus, explications, jobs, artefacts, pagination, OpenAPI, client de référence indépendant, sécurité et gestion d'erreurs. Intégrer verticalement les lots disponibles sans attendre la totalité.
- Livrable public : installation locale du moteur et du serveur optionnel, spécification de contrat, exemples d'appels reproductibles et sortie symbolique/sonore.
- Clôture : client externe réalise le scénario G09 et les parcours intégrateurs de G08 ; erreurs/limites et versions vérifiables. Les preuves des disciplines restent celles de leurs propriétaires.
- Limite : pas de GUI obligatoire ; ne pas recréer de règles métier dans les endpoints, ni modifier la politique des tests/CI sans autorisation.

### Dépendances minimales et intégration parallèle

```text
C01 contrats minimaux ──> C02 / C03 / C04 / C05 / C06 / C07 / C08 / C09
C03 et C04 premières opérations ──> première recherche coopérative C02
C05 performance + C06 plan vocal ──> intégration rendu C07
C03–C07 opérations ──> enrichissement empirique C08
C02 et opérations disponibles ──> parcours de bout en bout C09
C08 mémoire ──> candidats contextualisés C02/C03/C04/C05/C06
```

Les flèches concernent des interfaces et incréments de capacité, pas des fins de chantier. Exemple : C07 peut déjà lire et traiter PCM avant la livraison de C05 ; C08 peut calculer sur des opérations historiques avant le nouveau coordinateur ; C09 peut exposer une opération d'analyse existante avant les sessions. En cas de contrat manquant, demander un contrat minimal au propriétaire, livrer un adaptateur explicite et poursuivre les autres capacités.

Chaque PR utile porte un changement ciblé, les sources et preuves pertinentes, les limites et le prochain manque essentiel ; fusion sur main selon les consignes. Pour un fichier partagé (registre, CLI, suivi), relire la version main et coordonner une modification additive courte ; éviter de remplacer le travail d'autres agents. Aucun chantier ne déclare sa clôture sur simple existence d'un squelette.

### Traçabilité vers goal.md

| Critère | Chantiers responsables | Démonstration intégratrice attendue |
| --- | --- | --- |
| G01 Noyau commun | C01, C03–C07 | Une relation sert réellement à analyser et à proposer/transformer et critiquer. |
| G02 Analyse multiscalaire | C01, C03–C07 | Une réalisation examinée à plusieurs niveaux, preuves et interprétations alternatives. |
| G03 Construction bidirectionnelle | C02–C04 | Réalisation descendante et révision ascendante d'un plan. |
| G04 Contrôle humain | C02, C09 | Verrouillage, contraintes, variantes et révision via client. |
| G05 Critique | C02–C07 | Distinguer strict, souple, convention et exception voulue. |
| G06 Corpus | C08 + opérateurs | Statistique, découverte et mémoire adaptée avec provenance. |
| G07 Coopération | C01, C02, domaines | Changement interdomaines, invalidation, objections et résolution/blocage. |
| G08 Chaîne complète | C03–C07, C09 | Intention à audio, parcours voix/texte et production, boucle de correction. |
| G09 API externe | C09, C01/C02, domaines | Client indépendant, opérations fines et composées, états et artefacts. |
| G10 Autonomie | Tous | Fonctionnement sans appel LLM obligatoire, versions et graines explicites. |
| G11 Continuité | Tous, C09 coordination | Préservation, migration, preuves examinées, lacunes et intégration. |

Le planificateur doit transformer ce découpage en lots musicaux concrets, avec priorité aux capacités verticales qui débloquent la boucle analyse–composition–critique. Ne pas convertir cette architecture en nouveau catalogue exhaustif ni attendre la perfection d'une infrastructure avant de livrer une connaissance. Le critère ultime demeure la capacité du moteur à faire de la musique et à rendre ses décisions musicalement intelligibles, avec le compositeur aux commandes.
