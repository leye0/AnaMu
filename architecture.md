# Architecture

**AnaMu — architecture cible de reprise, 14 décembre 2026.** Ce document fixe les frontières, les contrats et le découpage de la prochaine évolution ; il ne déclare aucune nouvelle capacité implémentée. Il s'appuie sur [goal.md](goal.md) (blob `795da16569b9ed0cc09ca31e411ef88ea62a9ae5`), [summary_of_existing_project.md](summary_of_existing_project.md) (audit de main au commit `19ac7d03416c8c29d334c6e6b7d8cc861dc87905`), la lecture ciblée du moteur, les [contrats de raisonnement](analysis/architecture/CONTRATS_PREUVES_ET_RAISONNEMENT.md) et la [Definition of Done](DEFINITION_OF_DONE.md). L'état des lieux est historique ; le goal du 14 décembre autorise explicitement l'évolution bidirectionnelle et prime sur l'ancien séquencement de phase. Les règles non modifiées (provenance, droits, preuve, coordination, suites de tests/CI) demeurent.

## Vue d'ensemble

### Produit et architecture de référence

AnaMu est un moteur musical programmable, autonome, coopératif et bidirectionnel. Le produit principal est une API riche utilisable indépendamment de tout DAW, site, application graphique ou LLM. Une même connaissance musicale doit servir à expliquer ce qui existe, à explorer ce qui pourrait exister, à évaluer ce qui a été proposé et à transformer une réalisation sous contraintes. Les stratégies de recherche et d'observation peuvent différer, mais les relations, transformations, conventions et critères ne sont pas réimplémentés dans des moteurs distincts.

On conserve Python >= 3.11, le package `anamu_analysis`, son CLI `anamu-analyze`, mido et les dépendances audio optionnelles. Le nom historique du package n'impose plus une séparation fonctionnelle. Il s'agit d'une bibliothèque modulaire dans un seul processus par défaut, avec possibilité de l'exposer par un serveur mince. Ni microservices, ni base graphe distante, ni service ML, ni orchestration de processus distribués requis initialement. Le site pédagogique existant reste un consommateur éventuel, jamais un prérequis.

```mermaid
flowchart TD
    Sources["Cours, références, exemples"] --> K["Connaissances musicales et provenance"]
    Corpus["Corpus autorisés et manifestes"] --> E["Statistiques, découverte, mémoire"]
    E --> K
    K --> O["Opérations musicales communes"]
    IO["Adaptateurs symboliques, texte, audio"] <--> W["Réalisation multiscalaire"]
    O <--> G["Graphe de travail et dépendances"]
    W <--> G
    I["Intentions, préférences, contraintes, verrous"] <--> G
    O <--> A["Agents algorithmiques spécialisés"]
    A <--> R["Ordonnanceur, recherche, arbitrage"]
    G <--> R
    R <--> S["Sessions et révisions"]
    S <--> API["API Python + transport externe"]
    API <--> C["Clients externes"]
    W <--> P["Réalisation sonore et mesures"]
    P <--> O
```

Le graphe n'est pas un substitut au modèle musical ni un moteur universel de déduction. Il connecte les objets, connaissances, résultats, tâches et raisons. Les agents spécialisés sont des algorithmes explicites, avec entrée/sortie structurée, et non des agents conversationnels. Ils peuvent coopérer sur une pièce entière sans transformer chaque phénomène en règle logique générique.

### Frontière de réutilisation

| Existant constaté | Direction cible |
| --- | --- |
| `knowledge.py`, `analysis/knowledge/`, références de sources et concepts | Compiler une édition de savoir versionnée, réutiliser IDs, assertions, relations et routes ET/OU ; ajouter des opérations seulement lorsque la matière les justifie. |
| `midi_io.py`, `notation_relations.py`, adaptateurs spécialisés, rapports PCM | Façades d'adaptation vers le modèle commun, préservation du brut, des limites et des coordonnées ; pas de conversion universelle forcée vers MIDI. |
| `voice_leading.py`, `tonal_relations.py`, `chromatic_relations.py`, `tonal_context.py` et autres relations spécialisées | Réemploi direct des fonctions pures ; séparation des observations d'entrée, des relations musicales et des stratégies de génération ; extension incrémentale. |
| `engine.analyse`, `detectors.py`, CLI, `harmonic_intent.py` et parcours autonomes | Compatibilité des rapports existants, adaptateurs d'opérations puis intégration progressive à l'ordonnanceur ; H30 fournit un premier évaluateur réutilisable, pas un générateur déjà livré. |
| `analysis/examples/`, `analysis/validation/`, workflows musicaux | Démonstrations verticales et résultats examinés ; préserver les preuves historiques et leurs versions. |
| `docs/`, `corpus/`, `site/` | Sources en lecture seule pour le moteur ; respecter les règles propres de collecte et de publication. Le corpus pop complet n'est pas disponible sur main. |

Pas de migration générale obligatoire. Tout nouveau module réutilise d'abord les structures effectivement présentes, puis introduit une frontière stable au fur et à mesure d'une capacité utile. Les chemins proposés ci-après sont des zones de responsabilité cibles, non un inventaire de fichiers déjà créés.

## Composants

### 1. Noyau de représentation et d'opérations

Dans `analysis/anamu_analysis/`, isoler progressivement les contrats partagés (zone proposée `core/`) : identités, coordonnées, objets musicaux, portée, état de modalité, intention, patch, résultats et diagnostics. Les modèles sont des structures Python typées, sérialisables, sans dépendance au transport ni au stockage ; préférer dataclasses immuables et structures explicites à une hiérarchie de classes lourde. Les objets historiques sont adaptés, pas copiés dans un deuxième modèle divergent.

Une opération musicale enregistrée dans le registre commun déclare son identité stable, sa version, ses types d'entrée/sortie, sa portée, ses modalités et conditions, ses dépendances, sa relation au savoir et les modes réellement supportés. Les modes sont des capacités, pas des méthodes obligatoires à implémenter artificiellement :

- observer : produire des faits encodés ou dérivés ;
- interpréter : produire des hypothèses et preuves conditionnelles ;
- proposer : construire des candidats bornés satisfaisant une partie d'une demande ;
- transformer : appliquer une opération paramétrée à des objets existants ;
- évaluer : confronter une réalisation à une relation, convention ou intention ;
- expliquer : rendre les appuis et limites des résultats déjà obtenus.

Exemple : une relation de mouvement conjoint peut être évaluée directement, reconnue dans une ligne ou employée pour énumérer des hauteurs compatibles. Une interprétation historique ou un jugement perceptif ne devient pas pour autant une fonction inverse. Un détecteur historique peut exposer uniquement observer/interpréter pendant sa migration. Le registre déclare explicitement les modes absents.

Les opérations élémentaires ne mutent pas la session. Elles reçoivent un instantané et retournent observations, conclusions, propositions ou diagnostics. Les opérations coûteuses signalent leurs limites et acceptent une échéance ou un budget ; l'appel direct à une opération ne contourne ni les verrous ni la validation lors de son adoption.

### 2. Connaissances et graphe

Compiler le référentiel existant en un instantané en mémoire, indexé par identifiants, type de relation, concept, domaine, modalité et portée. Réutiliser les fichiers de connaissances et leurs empreintes, pas de seconde ontologie parallèle. Une édition est immuable pendant une exécution ; une mise à jour du savoir produit une autre édition explicitement sélectionnée.

Trois couches logiques partagent les identités, mais ont des cycles de vie différents :

| Couche | Contenu | Durée |
| --- | --- | --- |
| Savoir | Concepts, assertions, conventions contextualisées, opérations, routes, sources | Édition versionnée, lecture seule pendant les parcours |
| Travail | Objets de la pièce, observations, interprétations, contraintes, propositions, objections, dépendances et tâches | Révision de session, mise à jour incrémentale |
| Empirique | Jeux de données, observations agrégées, régularités candidates, exemples abstraits, liens de provenance | Artefacts versionnés, révocables selon données/droits |

Stockage initial en dictionnaires et index d'adjacence typés, avec listes d'arêtes entrantes/sortantes ; possibilité d'un index local persistant sans changer le contrat. Les arêtes de dépendance de calcul sont distinctes des liens pédagogiques, de succession musicale ou de support théorique. Les cycles de rééclairage musical sont permis ; une preuve ne peut s'autojustifier par une boucle fermée sans appui extérieur.

La consultation permet de naviguer du concept à ses sources, de l'opération à ses prérequis, d'une conclusion aux preuves et alternatives, d'un objet aux éléments qui en dépendent. Ne pas transposer toute relation en triplet générique au détriment des arguments musicaux spécialisés. Les arêtes référencent des objets typés qui restent la source de vérité.

### 3. Agents algorithmiques et recherche

Zone proposée `reasoning/` : ordonnanceur, gestion des dépendances, arbitrage, stratégies de recherche et explication de la décision. Les agents ne communiquent pas entre eux par texte libre ni via des importations circulaires. Chaque module spécialisé fournit un ou plusieurs agents/handlers déclarant :

- opérations et portée (notes, voix, passage, forme, piste sonore…) ;
- types d'événements qui déclenchent une reprise et modalités exigées ;
- types de propositions, observations, objections ou contraintes produits ;
- estimation de coût si connue et stratégie d'arrêt.

L'ordonnanceur examine les routes ET/OU disponibles, établit les tâches prêtes/bloquées, appelle les handlers sur un snapshot, incorpore les résultats et planifie les dépendances réellement affectées. Il peut fonctionner séquentiellement de façon déterministe ; la concurrence de calcul est une optimisation ultérieure, avec ordre d'intégration stable. Pas de boucle de discussion infinie entre agents.

Stratégies recommandées par famille de problème, interchangeables derrière le contrat : programmation dynamique pour certaines séquences locales ; propagation de contraintes et backtracking pour la conduite des voix ; recherche de faisceau pour développements, harmonisations et alternatives ; optimisation multiobjectif ou recherche locale pour arrangement, interprétation et paramètres sonores ; statistiques/probabilités conditionnelles pour prioriser des candidats. N'ajouter un solveur externe que si les capacités musicales et le coût constaté le justifient. La recherche est bornée, ne prétend pas être exhaustive sauf preuve de complétude.

### 4. Modules musicaux spécialisés

Les modules existants restent à leur emplacement jusqu'à migration utile. Les nouveaux services de domaine peuvent regrouper leurs opérations derrière des façades sans déplacer mécaniquement tous les fichiers. Frontières de responsabilité :

| Domaine | Objets et relations | Analyse / création / critique |
| --- | --- | --- |
| Intention, style, culture | Cadres, époques, pratiques, attentes, finalités expressives, systèmes de hauteurs | Sélectionner les conventions applicables, proposer des cadres compatibles, expliquer quand le contexte manque ; préserver les savoirs non occidentaux et expérimentaux. |
| Harmonie et tonalité | Fonctions, degrés, collections, graphies, basses, parcours tonals, cadences, substituts, tensions | Réutiliser les relations tonales et chromatiques, comparer interprétations, proposer harmonisations/réharmonisations et vérifier l'intention avec les évaluateurs partagés. |
| Mélodie, contrepoint, polyphonie | Voix, intervalles, profils mélodiques, conduites, dissonances, imitations, cellules | Produire et examiner lignes, complétions, contrechants, transformations ; préserver voix et matériel verrouillé. |
| Motifs, rythme, métrique | Cellules, variantes, accents, durées, groupements, structures métriques, polyrythmie | Détecter et transformer, développer des familles, proposer continuations rythmiques compatibles ; séparer métrique notée et perçue. |
| Forme et hiérarchie | Sections, phrases, réductions, tension, trajectoires, reprises et contrastes | Maintenir plusieurs segmentations et réductions ; planifier et réviser une forme à partir des possibilités locales. |
| Arrangement et orchestration | Rôles, effectifs, tessitures, techniques, registres, texture, équilibre | Analyse de texture, redistribution et voicings, substitutions, faisabilité conditionnelle, choix d'instruments. |
| Voix et texte | Texte versionné, phonèmes, syllabes, accents, langues, alignements, rôles dramatiques | Analyse prosodique conditionnelle, mise en musique, propositions de rythme/ligne chantée, correction d'alignement et de tessiture ; paroles et identité vocale non inférées du MIDI seul. |
| Interprétation | Geste, articulation, phrasé, microtiming, dynamique, rubato, transitions | Inférer des candidats à partir de preuves appropriées ; produire paramètres expressifs, préserver les notes et temps symboliques ; vérifier les contraintes de réalisation. |
| Acoustique et production | Timbres, signal, enveloppes, spectres, instruments de synthèse, routage, effets, spatialisation, automation | Mesurer, proposer ou transformer des paramètres de rendu, comparer les signaux, exposer limites d'écoute et de perception. |
| Raisonnement transversal | Attentes, mémoire, relations inter-domaines, causalité conditionnelle | Réviser des hypothèses, détecter contradictions et exploiter la mémoire ; coordonner sans prendre la place des règles des domaines. |

Chaque famille doit porter la matière académique essentielle et les distinctions du référentiel actuel, pas seulement les exemples nommés ici. Pour la musique modale, post-tonale, microtonale, électroacoustique ou non occidentale, les opérations spécifient le système et les conditions. L'absence d'accord, de mesure ou de tonalité fonctionnelle n'est pas un défaut du modèle.

### 5. Corpus, découverte et mémoire musicale

Zone proposée `empirical/` : adaptateurs des manifestes, extraction avec les mêmes opérations que l'analyse, calcul statistique, découverte, index de solutions abstraites, adaptation. Trois fonctions distinctes, mais accessibles aux agents :

1. Statistiques par unités et contextes musicaux (motifs, cadences, transitions, densités, prosodie, arrangement…), avec dénominateurs, unités, méthodes, données absentes et incertitudes. Distinguer distributions par morceau, occurrence, style et période.
2. Découverte algorithmique (motifs séquentiels, cooccurrences, regroupements, relations conditionnelles, répétitions hiérarchiques). Comparer à des références appropriées ; contrôler artefacts d'encodage, répétitions d'une même œuvre et surajustement. Les régularités proposées sont des hypothèses empiriques, pas une nouvelle convention automatiquement applicable.
3. Mémoire de solutions : représentation paramétrée, conditions d'emploi, intention ou contexte, transformations permises, métriques et provenance. Retrieval par index de structure/contexte, puis adaptation par les opérations communes et évaluation avec les contraintes de la session. Mémoriser des relations et choix abstraits plutôt que des séquences caractéristiques de chansons.

Réutiliser les mécanismes existants de motifs et de mémoire. Séparer catalogue, artefact acquis, variante, œuvre et observation. Le lot pop documenté contient 1 331 identités candidates dont seulement une partie est elle-même classée ; aucune chanson n'est déclarée satisfaire l'intégralité des critères de validation dans le README audité. Ne pas mélanger titres classés et autres titres d'artistes admissibles. Les analyses privées exigent un chemin ou fournisseur explicitement configuré ; si absent, retourner un état bloqué et pouvoir démontrer les algorithmes sur les exemples et corpus autorisés accessibles. Ne pas présenter ces démonstrations comme des statistiques Billboard.

### 6. Sessions et réalisation sonore

Zone proposée `sessions/` : référentiel d'états, intentions, verrous, snapshots, historique, transactions et révisions. L'appelant choisit les propositions à adopter ou autorise explicitement une adoption automatique selon sa demande. Le moteur ne modifie pas la pièce simplement parce qu'il l'analyse.

Zone proposée `rendering/` : représentation de la réalisation sonore distincte de la partition, adaptateurs d'instrument/renderer, graphe de signal et mesures. Le rendu local hors ligne est prioritaire pour la reproductibilité et l'absence de dépendance à une UI. Utiliser les outils de rendu déjà disponibles quand techniquement et juridiquement appropriés ; le synthétiseur web du site est un actif existant, pas une dépendance obligatoire de Python. Implémenter ou choisir un backend audio local optionnel après vérification de ses licences et capacités. Un backend minimal de synthèse explicite et export PCM peut fournir un premier parcours ; il ne prouve pas le réalisme d'un orchestre ni la validité perceptive d'un mix.

Pour la voix, prévoir un rendu chanté paramétrable par phonèmes et hauteurs via un backend remplaçable ; privilégier une voie algorithmique/autonome (synthèse source-filtre ou autre technique explicite) lorsque faisable. Une voix-guide instrumentale n'est pas du chant intelligible et ne satisfait pas à elle seule G08. L'absence d'un renderer vocal approprié doit être signalée. L'API de production expose les choix de synthèse, timbres, effets, automatisations et mesures, pas un DAW.

### 7. Services d'application et adaptateurs

Zone proposée `api/` : façade Python de services, schémas JSON de version 1, conversion des erreurs et pagination ; transport HTTP mince et facultatif. Le CLI historique appelle progressivement les mêmes services sans casser les usages existants ; les commandes fines et la commande d'analyse d'œuvre coexistent. L'API externe ne dépend pas des chemins internes ni de la forme brute de tous les dictionnaires historiques.

Sens de dépendance : adaptateurs I/O et clients → services → sessions/raisonnement → opérations, modèles et connaissances. Le noyau ne connaît ni HTTP, ni serveur, ni site, ni stockage concret. Les modules musicaux dépendent des contrats et fonctions musicales communes ; ils ne modifient jamais directement l'état privé d'un autre module. Les accès au savoir, à la mémoire et aux artefacts passent par des interfaces explicites. Un composant transversal ne doit pas importer la totalité des modules spécialisés : l'assemblage s'effectue dans la composition root du service.

## Données / modèles

### Modèle de réalisation musicale

Adopter un modèle canonique fédéré : un document musical contient plusieurs représentations synchronisables, pas une seule matrice de notes à laquelle on réduit tout. Les classes ci-dessous sont des noms de contrat cibles, à aligner avec les types présents avant implémentation.

| Objet | Données et invariants |
| --- | --- |
| Work / Realization / Revision | Identifiants distincts de l'œuvre, de la version/arrangement et de la révision ; origine, empreintes, relations de dérivation ; une œuvre peut avoir plusieurs réalisations. |
| Span / Coordinate / Alignment | Horloge et intervalle semi-ouvert explicites ; unité, référence de timeline, éventuellement piste, voix, mesure et région ; correspondances partielles et ambiguës conservées. |
| SymbolicEvent / Note / Rest | Identité stable, début/durée, hauteur et graphie si disponibles, articulation et source ; un événement MIDI encodé n'est pas une voix confirmée ni une note acoustiquement soutenue. |
| Pitch / PitchSystem | Système d'accordage/hauteur, degré ou nom écrit et hauteur sonore distincts ; MIDI 0–127 seulement lorsqu'il s'agit d'une représentation MIDI ; écart microtonal, absence de hauteur ou catégorie percussive possibles. |
| Part / Voice / Instrument | Partie écrite, piste, canal, rôle, voix candidate/confirmée, instrument déclaré, tessiture/techniques et source distincts. |
| Segment / Motif / Relation | Région, occurrences, transformations, hiérarchie alternative ; ne pas figer une segmentation ou une fonction unique lorsque plusieurs lectures existent. |
| Text / Syllable / Phoneme | Langue, source, accents, segmentation, correspondance texte-musique, certitude ; lyrics MIDI non assimilées à des syllabes validées. |
| PerformanceEvent / Curve | Référence à la réalisation symbolique, temps physique ou mapping, intensité/velocity, articulation, automatisations ; unités explicites, indépendantes de la partition. |
| AudioAsset / SignalGraph | Références immuables vers artefacts, empreintes, fréquence d'échantillonnage, canaux, format, nœuds instruments/effets/bus, paramètres et routes ; pas de gros tableaux audio dans le JSON de session. |

Coordonnées musicales rationnelles (numérateur/dénominateur pour les positions en noires lorsque cette métrique est pertinente), ticks source + PPQ conservés ; indices d'échantillons et secondes pour audio, temps noté et temps réalisé reliés par un tempo-map explicite. Les repères de mesure doivent tenir compte de l'anacrouse et des changements métriques. Ne pas traiter une mesure ou un tick comme un identifiant pérenne. Aucun mapping en l'absence de preuves ; les conversions indiquent les pertes ou arrondis. Les frontières d'un passage s'expriment dans son horloge et ne sont pas comparées directement à celles d'une autre.

### Modèle de savoir et de preuve

Conserver le contrat P0 existant : SourceDocument/SourceSpan, MaterialUnit, Mention, ConceptSense, KnowledgeAssertion, Relation, AnalysisOperation, EvidenceItem, AnalysisClaim, AnalysisTask. Étendre les types ou enveloppes seulement pour les opérations qui en ont besoin. L'assertion a une portée et des conditions d'application, des exceptions, des appuis et objections ; une revendication analytique porte sur une réalisation et une révision précises. Un fait encodé n'est pas automatiquement une interprétation.

Ajouter un type commun de résultat d'opération pour les deux directions :

```json
{
  "operation_id": "operation:example",
  "operation_version": "1",
  "revision_id": "rev:example",
  "knowledge_edition": "sha256:example",
  "scope": {"timeline_id": "score:example", "unit": "quarter", "start": [0,1], "end": [4,1]},
  "status": "partial",
  "evidence_refs": ["evidence:example"],
  "claims": [],
  "candidate_refs": [],
  "diagnostics": [{"code": "MISSING_VOICE_IDENTITY", "message": "La voix reste une hypothèse."}],
  "dependencies": ["object:example"],
  "reproducibility": {"seed": null, "parameters": {}}
}
```

Exemple de forme cible, identifiants fictifs, non résultat exécuté. Les résultats possibles distinguent : `ok`, `partial`, `blocked`, `unsupported`, `conflict`, `budget_exhausted`, `error`, `cancelled`. Pour une relation évaluée, verdict distinct : satisfaite, violée, non applicable, indéterminée. Absence d'observation ≠ absence du phénomène. Une recherche bornée sans solution ne constitue pas une preuve d'insatisfiabilité. Une certitude empirique chiffrée exige une méthode et une calibration ; pas de score de confiance arbitraire.

### Intention, contraintes et évaluation

| Type | Sens |
| --- | --- |
| Intent | But musical exprimé dans une portée, par ex. continuité motivique, augmentation de tension, caractère ou cadence ; opérationnalisation explicite quand possible, texte descriptif conservé si non résolu. |
| HardConstraint | Condition stricte de l'appelant ou invariant structurel de la représentation ; doit être satisfaite avant adoption. |
| Preference | Orientation négociable, priorité/poids explicitement donnés ou valeur par défaut documentée ; non satisfaite ne signifie pas violation stricte. |
| Convention | Savoir conditionnel, rattaché à une tradition et une source ; peut être suivie ou transgressée avec explication. |
| Lock | Cible stable, propriétés verrouillées, portée, révision de création ; contrôle au niveau du patch et après propagation, pas seulement une forte pénalité. |
| Evaluation | Vecteur de verdicts et métriques (faisabilité, cohérence, adéquation, coûts de transformation, style, mesure acoustique…), preuves, limites et compromis ; pas de note universelle de beauté. |

Exemple : une note verrouillée peut garder hauteur et durée symbolique tout en autorisant une variation de vélocité ; si le verrou inclut l'interprétation, celle-ci est également protégée. Un verrou de région doit préciser sa sémantique vis-à-vis des insertions, déplacements et changements de métrique. Les contraintes humaines sont modifiées seulement par une commande explicite de l'appelant. Une intention explicite peut justifier une convention transgressée, mais jamais annuler implicitement un verrou ou une contrainte stricte. L'arbitrage filtre d'abord les invariants et contraintes strictes, ensuite compare les candidats viables via priorités explicites ou front de Pareto. Les valeurs par défaut sont visibles dans l'explication.

### Propositions et historique

Candidate = base_revision, patch typé, objets créés/modifiés, dépendances affectées, origine (agent/opération), évaluations et raisons, données manquantes, statut, empreinte. Un patch exprime les opérations sur IDs (insert, update, remove, set relation, set intent…) plutôt qu'une modification opaque du JSON. Avant application, vérifier les conflits de révision, références, verrous, invariants de format, contraintes strictes applicables et statut des dépendances essentielles. Simuler sur une copie ; l'acceptation crée une nouvelle révision atomique ou ne change rien.

Conserver un historique append-only logique avec snapshots périodiques si nécessaire, undo/redo sous forme de révision et distinction entre rejet, abandon et adoption. Un résultat issu d'une ancienne révision reste consultable mais est marqué obsolète si ses dépendances ont changé. Une nouvelle interprétation ne remplace pas silencieusement une lecture antérieure. Les candidats transitoires peuvent être évincés du cache, mais les propositions adoptées et leurs raisons sont conservées dans l'historique.

### Persistance

Phase initiale : session en mémoire et export/import d'un dossier/paquet versionné JSON + artefacts adressés par contenu. Le stockage est optionnel, abstrait par SessionStore, ArtifactStore et KnowledgeProvider. SQLite local pourra fournir transactions, index et persistance des sessions lorsque le besoin multi-session l'exige ; éviter de rendre SQL ou un serveur obligatoire pour importer la bibliothèque. N'introduire une base distribuée ou graphe externe qu'après mesure d'un besoin.

Les données sources sont en lecture seule. Les caches d'extraction et de rendu sont invalidés par empreinte des entrées, versions de code et du savoir, paramètres, graine et versions des backends. L'identité métier reste distincte des hashes de contenu. Les exports distinguent les artefacts réutilisables, les traces internes et les données à diffusion restreinte ; aucun paquet privé Billboard ni texte intégral tiers dans Git ou dans les réponses publiques par défaut.

## Flux

### A. Importation et analyse

1. Importer un fichier ou document symbolique, audio, texte et/ou contexte ; valider le format, conserver les références aux sources et signaler les pertes et modalités non interprétées. Une importation audio seule ou partition seule n'impose pas MIDI.
2. Choisir l'édition du savoir, le cadre déclaré et la portée ; exécuter les adaptateurs puis les opérations dont les voies de preuve sont prêtes. Les anciens détecteurs alimentent les observations communes via un adaptateur de résultat.
3. Construire des conclusions candidates, rapprocher les échelles et les domaines, garder les alternatives et les appuis localisés. Réexaminer une lecture tonale après obtention de la graphie, d'une voix ou d'une continuation.
4. Restituer observations, interprétations, limites, capacités non exécutées et diagnostics. Un client peut demander une opération précise sans déclencher systématiquement la totalité de la compilation et des détecteurs. Le rapport historique d'analyse complète continue d'exister.

### B. Composition bidirectionnelle

Une session peut partir de rien, d'un motif, d'une grille, d'une forme, d'un texte, d'une pièce ou d'un signal existant. Un candidat complet n'est pas nécessaire à chaque itération.

1. Traduire l'intention structurée en tâches et objectifs par échelle ; par exemple sections et trajectoire tonale au niveau global, familles de motifs au niveau intermédiaire, mouvements et durées au niveau local.
2. Les agents proposent des fragments et relations possibles (descendant). Les agents examinent également les motifs émergents et solutions locales susceptibles d'influencer la structure (ascendant). Rechercher par domaine puis réconcilier les contraintes partagées ; garder des alternatives si elles ne sont pas comparables.
3. Évaluer sur le même noyau : notes-guides, fonction conditionnelle, continuité des voix, rythme, phrase, style et autres critères applicables ; détecter les incompatibilités, suggérer réparations et réévaluer les modifications proposées.
4. Si une possibilité locale est incompatible avec une préférence de forme, proposer soit une réparation locale soit une révision explicite de cette préférence/du plan. Ne jamais modifier une intention stricte ou un verrou. Comparer les candidats dans le contexte de la pièce et expliquer les conséquences transversales.
5. Retourner des candidats, leurs vecteurs d'évaluation, les conflits éventuels, les traces pertinentes et les limites de recherche. L'adoption explicite, ou préautorisée par l'appelant pour une portée, crée une révision. Poursuivre depuis celle-ci.

L'algorithme initial doit résoudre un vrai problème musical étroit, par exemple harmoniser une mélodie courte verrouillée en respectant une cadence et une conduite de voix contextualisée avec les relations existantes. Il évolue par verticales, non par construction préalable d'un méta-framework. Montrer ensuite une révision de plan supérieur motivée par une observation locale (G03), pas simplement deux appels successifs indépendants.

### C. Révision et propagation

```mermaid
sequenceDiagram
    participant C as Client
    participant S as Session
    participant R as Ordonnanceur
    participant A as Agents musicaux
    C->>S: Demande de changement (base revision)
    S->>S: Simule patch et contrôle verrous
    S->>R: Snapshot et objets affectés
    R->>A: Réexaminer dépendances et proposer réparations
    A-->>R: Observations, candidats, objections
    R->>R: Évaluer, arbitrer, borner les reprises
    R-->>S: Variantes et conflits
    S-->>C: Résultat, diff, explication
    C->>S: Adopter un candidat (base revision)
    S->>S: Contrôles finaux et commit atomique
    S-->>C: Nouvelle révision ou conflit
```

Conserver un index inverse de dépendances : modification d'un objet ou paramètre → invalidation des résultats qui le lisent → propagation transitive vers les tâches concernées, par fenêtre et granularité lorsque possible. Les agents déclarent leurs lectures effectives et dépendances sur des ensembles (par ex. toutes les notes d'une mesure), pour que l'insertion d'une note déclenche également le réexamen. En cas de dépendances inconnues dans un détecteur historique, réexécuter plus largement et documenter la portée ; préférer la correction à une optimisation incorrecte.

Ordonnancer les tâches acycliques en ordre topologique stable. Regrouper les composantes cycliques, réévaluer par tours bornés sur des snapshots versionnés. Arrêter à l'absence de changements significatifs, à un résultat acceptable, à un conflit prouvé, à une oscillation identifiée par empreinte d'état, à une annulation ou au budget fourni. Retourner les tâches non stabilisées et le meilleur candidat connu seulement s'il respecte les contraintes strictes ; ne pas déclarer un succès si un prérequis essentiel reste indéterminé. Garder les révisions humaines hors de l'optimisation implicite.

### D. Apprentissage empirique et récupération

Manifestes → résolution des fichiers accessibles et autorisés → dédoublonnage par identité/variantes et empreintes → extraction versionnée → agrégations contextualisées → candidats de régularités → examen sur données distinctes ou contre-cas appropriés → mémoire abstraite. Séparer les jeux de découverte et de confirmation par œuvre/artiste lorsque cela est pertinent ; ne pas compter deux arrangements comme confirmations indépendantes. Les données manquantes, qualité des encodages, biais de genre/période et classement sont des résultats à part entière.

Au moment de composer : requête de contexte → récupération d'abstractions autorisées → instanciation/transformation → comparaison avec les contraintes → contrôle de similarité avec des sources accessibles lorsque risque de reproduction → proposition avec provenance et limites. Les statistiques orientent la recherche, ne dictent jamais une prescription. Les agrégats, mémoires et modèles approuvés sont épinglés par version de session ; ne pas apprendre silencieusement à partir de données privées du client.

### E. De la partition au résultat sonore puis retour

Partition et arrangement → plan d'interprétation → instruments/synthèse et routage → courbes de paramètres et effets → rendu hors ligne (stems et mix si demandé) → mesures acoustiques → observations et évaluation. Représenter les paramètres de temps, hauteur, niveau, panoramique, filtrage, enveloppe et spatialisation avec unités, domaine valide et interpolation explicite. Le renderer valide ses capacités avant exécution ; un backend qui ne supporte pas une articulation ne la transforme pas silencieusement en autre chose.

Le graphe audio est un DAG initialement (routage de bus et effets), avec boucles admises seulement à travers un composant de délai explicite et un traitement sûr. Le renderer journalise la version des instruments et banques, le sample rate, la seed éventuelle, les paramètres et limitations. Mesures objectives possibles : crête, RMS, énergie spectrale, dynamique, durée, saturation, timing, stéréo ; une mesure de niveau n'est ni une préférence d'écoute ni une preuve d'équilibre artistique. Le module de production propose des corrections de paramètres sous contraintes puis compare le rendu, en réutilisant les observations. Des jugements humains peuvent être ajoutés comme preuves distinctes. Éviter toute promesse d'identité avec un enregistrement commercial ou de rendu vocal naturel sans démonstration.

## Décisions structurantes

| Décision | Raisonnement | Conséquence vérifiable |
| --- | --- | --- |
| A01 — évolution sur l'existant Python | Le socle musical et les preuves sont substantiels ; une réécriture retarderait la capacité | Les opérations historiques et CLI restent accessibles ; migration par adaptateurs et verticales. |
| A02 — noyau unique et contrats de capacité | Éviter une théorie d'analyse distincte de celle de composition | Même relation/évaluateur appelé par observation, proposition et critique lorsqu'applicable ; modes non disponibles explicites. |
| A03 — graphe typé et versionné, pas de DB imposée | Les cycles musicaux et l'incertitude exigent une sémantique, non une infrastructure | Liens support, contestation, dépendance et portée distincts ; index d'invalidation vérifiable. |
| A04 — agents logiciels spécialisés + recherche bornée | La complexité musicale exige des stratégies locales et des compromis transversaux | Convergence, oscillations, conflits et budgets visibles ; pas de dépendance à un LLM. |
| A05 — représentation fédérée et temps explicite | MIDI seul ne porte ni toutes les voix, ni la graphie, ni le son, ni tous les systèmes | Imports/export signalent pertes ; alignements et identités stables. |
| A06 — sessions transactionnelles et alternatives | Cocomposition et contrôle humain, pas de mutation opaque | Verrou respecté, révision de base contrôlée, historique et raisons récupérables. |
| A07 — savoir académique et empirique distincts mais reliés | Succès populaire non causal et biais du corpus | Statistiques/découvertes/mémoire contextualisées ; aucune promotion implicite en règle. |
| A08 — API Python canonique et JSON/HTTP mince | Utilisable depuis Python directement ou n'importe quel autre client sans UI imposée | Un même service pour CLI, SDK et HTTP ; schémas, erreurs et versions documentés. |
| A09 — audio et rendu modulaires locaux | L'autonomie et la perception exigent signal réel, sans DAW propriétaire | Rendu et mesures conditionnels, format d'artefact et capacités du backend explicites. |
| A10 — validation musicale verticale | Ni quotas arbitraires, ni recherche indéfinie, ni déclaration par couverture documentaire | Chaque lot livré a une exécution pertinente examinée selon la Definition of Done. |

Ces choix sont des décisions d'architecture recommandées, pas des faits déjà implémentés. Les noms exacts de classes, framework HTTP et bibliothèques de solveurs/rendering, seuils de similarité, valeurs de budgets par défaut et objectifs de performance seront arrêtés sur les premiers parcours mesurés. Ne pas choisir des dépendances nouvelles uniquement pour satisfaire un diagramme. La validation peut contredire une décision ; dans ce cas documenter la modification et ses effets sur les interfaces.

### Reproductibilité et performances

Ordre stable des opérations et candidats lorsque les scores sont égaux, graine explicite propagée dans toutes les branches stochastiques, version des backends, empreintes des entrées et configuration retenue. Si un backend numérique n'offre pas de reproductibilité bit à bit, préciser l'écart et les conditions. Pas de garanties quantitatives inventées : mesurer latence par opération, temps CPU, mémoire, invalidations, taille de recherche et coût de rendu sur des exemples pertinents avant de fixer des objectifs. Cacher la compilation du savoir par empreinte, indexer événements par portée, différer les rendus lourds, annuler les calculs inutiles. Les clients reçoivent le progrès de tâches réellement exécutées, pas un pourcentage musical synthétique.

### Transition normative

Le planificateur doit harmoniser `AGENTS.md`, `analysis/AGENTS.md`, `analysis/README.md`, `analysis/planning/PLAN_RAISONNEMENT_MUSICAL.md`, `docs/OBJECTIVES.md` et les passages historiques de `DEFINITION_OF_DONE.md` relatifs à l'interdiction de production ou à L01–L05 avec la décision explicite du goal. Les anciennes portes ne bloquent plus toute composition ; elles ne sont pas pour autant déclarées satisfaites. Conserver les critères de clôture et les contraintes de preuves, sources, CI et suites de tests. Le présent lot ne modifie pas ces fichiers. Il est interdit d'interpréter le nouveau goal comme une autorisation de modifier/exécuter des suites de tests ou de détourner les contrôles documentaires existants.

## Interfaces (API, UI, IO)

### API Python canonique

Proposer une façade `AnaMu` et des objets de requête/réponse typés. Les signatures suivantes sont des contrats cibles illustratifs, non des fonctions présentes :

```python
engine = AnaMu(knowledge_provider=provider, artifact_store=store)
caps = engine.capabilities()
concept = engine.knowledge.get(concept_id)
ops = engine.operations.list(domain="harmony", mode="evaluate")

asset = engine.import_asset(source, format="musicxml")
session = engine.sessions.create(assets=[asset], context=context)
rev = engine.sessions.update(session.id, base_revision=session.revision_id,
                             patch=intent_and_lock_patch)
report = engine.analyze(session.id, revision=rev.id, scope=scope)
result = engine.operations.invoke(operation_id, snapshot=rev,
                                  scope=scope, parameters=params)
proposals = engine.propose(session.id, revision=rev.id, request=request,
                           budget=budget, seed=seed)
new_rev = engine.sessions.adopt(session.id, base_revision=rev.id,
                               candidate_id=chosen_id)
critique = engine.evaluate(session.id, revision=new_rev.id, criteria=criteria)
artifact = engine.render(session.id, revision=new_rev.id, spec=render_spec)
export = engine.export(session.id, revision=new_rev.id, format="midi")
```

L'API directe doit fonctionner sans serveur. Les appelants peuvent opérer sur un document immuable sans session persistante pour les analyses et opérations élémentaires. Les services utilisent un registre versionné pour énumérer les opérations, leurs schémas, préconditions, coûts indicatifs et limites. Une requête est typée ; aucun code arbitraire ni texte naturel à exécuter. Une interface de haut niveau peut orchestrer des opérations, mais ne cache ni conflits ni sorties intermédiaires utiles.

### Transport externe

Choix : JSON UTF-8 sur HTTP versionné (/v1), en complément de Python ; documentation OpenAPI et schémas partagés générables à partir du contrat canonique. Le serveur n'est pas nécessaire à l'installation de base. Choix du framework laissé au chantier API (un adaptateur ASGI léger est recommandé, pas une nouvelle couche métier). D'abord local/loopback ; ne pas exposer un serveur multi-utilisateur à Internet sans authentification, isolation et limites de ressources.

| Route cible | Sémantique |
| --- | --- |
| GET /v1/capabilities, GET /v1/operations | Édition, version du moteur, modes, modalités, formats, backends, pagination/filtres. |
| GET /v1/knowledge/concepts, GET /v1/knowledge/concepts/{id}, GET /v1/knowledge/relations | Concepts, conditions, sources et voisinage typé, filtres de cadre. |
| POST /v1/assets, GET /v1/assets/{id} | Import d'artefacts ou références autorisées, modalités et empreintes. |
| POST /v1/sessions, GET /v1/sessions/{id}, GET /v1/sessions/{id}/revisions/{rev} | Création, inspection, instantanés, historique paginé. |
| POST /v1/sessions/{id}/revisions | Patch explicite d'intentions, préférences, contraintes, verrous ou édition musicale ; contrôle base_revision. |
| POST /v1/operations/{id}/invoke | Opération fine sans mutation, liée à un snapshot ou à des données inline bornées. |
| POST /v1/analysis, /v1/proposals, /v1/evaluations | Analyse, création/complétion/transformation, critique/comparaison, révision suggérée, avec portée et contraintes. |
| GET /v1/candidates/{id}, POST /v1/sessions/{id}/adoptions | Inspection d'une variante et adoption atomique ; rejet/abandon explicite si besoin. |
| GET /v1/evidence/{id}, GET /v1/claims/{id} | Explications, preuves, alternatives, statut et dépendances. |
| POST /v1/corpus/statistics, /v1/corpus/discover, /v1/memory/search | Requêtes empiriques contextualisées ; contrôle d'accès et provenance. |
| POST /v1/render, /v1/export, GET /v1/artifacts/{id} | Rendu, export et restitution des résultats binaires par référence, pas par gros JSON. |
| GET /v1/jobs/{id}, POST /v1/jobs/{id}/cancel | État, progression concrète, résultat ou diagnostic, annulation coopérative. |

Analyse rapide ou calcul long utilisent la même sémantique de résultat ; HTTP 200 pour une réponse valide y compris musicalement partielle ou conflictuelle, 202 + job_id pour travail long accepté, 409 pour révision périmée ou mutation transactionnelle refusée, 422 pour requête structurellement invalide, 404 pour ID absent ou non accessible selon politique, 429 pour limite de ressources, 5xx pour panne inattendue. Un conflit musical explicite n'est pas une exception système. Les écritures sensibles à la concurrence exigent base_revision et peuvent recevoir une clé d'idempotence scoped à l'appelant. Les opérations longues épinglent la révision de départ, ne mutent pas un état plus récent. Le polling suffit initialement ; SSE facultatif plus tard, sans nécessité de WebSocket.

Les erreurs structurées comportent code stable, message, portée, éléments concernés, action possible et références à la preuve lorsqu'elle existe. Les champs ajoutés compatibles dans v1 sont ignorables par les clients ; changement incompatible nécessite nouvelle version ou adaptateur. Garder `schema_version`, `engine_version`, versions des opérations et édition de savoir indépendantes. Préserver le format historique du CLI ou introduire explicitement un nouveau schéma, sans modifier silencieusement les champs existants.

### UI

Aucune nouvelle UI propriétaire requise. Le site statique `site/` et ses exemples restent préservés. Un outil client externe peut afficher une timeline, demander des variantes, les jouer et les comparer, gérer les contraintes et adopter une révision grâce aux services. Les données d'explication sont structurées pour permettre des vues d'arborescence, de graphe, de diff, d'écoute ou de partition sans que le moteur décide du design graphique. Les clients ne doivent pas recoder les règles musicales ou utiliser le texte d'un diagnostic comme une interface machine.

### IO et sécurité

| Format | Direction cible | Limites |
| --- | --- | --- |
| JSON AnaMu versionné | Entrée/sortie canonique, sessions, intentions, graphes référencés | Schémas typés, IDs stables, blobs externes, migrations explicites. |
| MIDI SMF | Import existant et export/round-trip progressif | Ticks, canal, programme et messages préservés quand possible ; notation, phonétique, microtonalité et synthèse non garanties. |
| MusicXML et adaptateurs spécialisés | Import existant borné, export pour les sous-ensembles représentables | Graphie, voix, mesure et articulations selon support ; annoncer les pertes. |
| Texte, paroles, contexte | Entrées distinctes et exports autorisés | Langue, syllabes, alignment et droits explicites ; pas d'interprétation automatique présumée. |
| WAV/PCM, stems et paramètres de production | Import analytique, rendu et restitution | Unités, format, canaux, fréquences et capacités du backend ; perte éventuelle signalée. |

Valider tailles, schémas, durées, arithmétique, encodage et chemins ; pas de chemin arbitraire d'un client HTTP vers les fichiers privés. Refuser les archives dangereuses, désactiver entités XML externes et exécution de code de corpus, ne pas charger de pickle non fiable. Les backends ne reçoivent que les ressources nécessaires. Exécuter les tâches coûteuses avec budgets de CPU/mémoire/temps configurables et quotas d'artefacts ; annulation et suppression selon la politique de session. Pour une future exposition multi-utilisateur, séparation des sessions et assets par identité, authentification, contrôle d'accès et journaux sans contenu privé. Aucune collecte automatique des œuvres de l'utilisateur dans la mémoire globale.

## Risques & dettes

| Risque | Réponse d'architecture et critère de vérification |
| --- | --- |
| Savoir dupliqué entre analyse et génération | Les stratégies invoquent des relations communes ; démontrer une verticale G01 avec évaluation réutilisée, pas deux implémentations synchronisées à la main. |
| Explosion combinatoire et cycles | Bornes, propagation, ordre stable, recherche heuristique et état d'arrêt explicite. Exposer une recherche incomplète sans certifier l'absence de solution. |
| Conflit des échelles / modules | Distinguer portée, hiérarchie et dépendance ; maintenir des alternatives et examiner les modifications inter-domaines. |
| Perte d'identité lors d'une conversion | Coordonnées source, mapping explicite et rapports de pertes ; vérifier les verrouillages avant et après transformation. |
| Hypothèses présentées comme vérité | Routes ET/OU, preuves externes aux cycles, statut de modalité et limites ; pas de déduction de voix, fonction, perception ou intention à partir de simples proxies. |
| Dette d'intégration du moteur historique | Façade et migration à la demande ; ne pas rendre obsolètes les parcours spécialisés avant parité utile. Le registre central doit rester compatible. |
| Lacunes de D05–D12 et matière académique incomplète | Reprendre code et preuves existantes, établir l'état réel, prioriser les lacunes essentielles ; non évalué ne signifie pas absent. Préserver D09/D10, traditions et contextes. |
| Corpus pop inaccessible, biais et droits | Catalogue distinct des fichiers privés, empreintes, subsets autorisés, statut bloqué. Les conclusions indiquent N effectif et sélection. Pas de republication ni mémorisation de fragments reconnaissables non autorisés. |
| Statistiques confondues avec qualité | Signal empirique non causal, contexte, références de comparaison, hypothèses et alternatives ; aucune optimisation Billboard comme objectif général. |
| Audio/voix/techniques instrumentales difficiles | Backends explicitement capables ou non ; mesures conditionnelles, rendu réel, jugement d'écoute et de jouabilité distinct. L'absence de données ou de moteur vocal reste une lacune à résoudre. |
| API surdimensionnée | Livrer les routes qui correspondent à de vraies opérations ; une déclaration de capability n'est pas une implémentation. Versionner les schémas après premier parcours. |
| États incohérents entre tâches concurrentes | Révision épinglée, patch atomique, contrôle de conflits, résultats obsolètes marqués, aucun agent n'écrit dans une autre session. |
| Validation interdite ou insuffisante | Conserver la règle sur suites de tests/CI ; employer les workflows musicaux autorisés, examiner les résultats réels, demander autorisation séparée pour changer la politique. |
| Règles de phase contradictoires dans les docs | Harmonisation explicite selon goal du 14 décembre, sans effacer l'historique ni les contraintes inchangées. |
| Conflits de merge entre agents | Propriétaire par zone partagée, petits lots utiles, PR intégrées sur main, relecture du dernier état et mise à jour des sections de suivi concernées. |
| Packaging hors clone | Aujourd'hui `knowledge.py` résout le dépôt et compile les sources. Pour API externe, fournir une édition portable de savoir avec manifestes et références autorisées, configurable sans dépendre du checkout. Démontrer installation hors arborescence avant de déclarer G09. |

Pas d'audit exhaustif des modules réalisé pour cette architecture. Les chiffres du résumé restent des observations historiques. Aucun résultat de performance, de génération, de rendu audio ni d'évaluation nouvelle n'est revendiqué par ce document.

## Découpage recommandé en chantiers (5-10, indépendants)

Neuf chantiers de responsabilités distinctes, parallélisables après accord sur les contrats minimaux. « Indépendant » signifie propriété de code et résultat musical propres, pas absence de dépendances musicales. Aucun chantier ne doit attendre la clôture totale d'un autre : les contrats sont stabilisés par petites verticales, les interfaces non encore disponibles sont explicitées et la livraison définitive utilise les vrais composants. Les anciens D01–D13 restent un référentiel de savoir, de sujets et de preuves ; ne pas effacer les sujets clos ou redémarrer leur progression à zéro.

| Chantier | Périmètre et propriété principale | Premier résultat utilisable et clôture attendue | Correspondance |
| --- | --- | --- | --- |
| 01 — Modèle commun, IO et savoir | `core/`, interfaces d'adaptation, connaissance compilée/versionnée, identités, coordonnées, représentation multi-modalité, provenance, packaging de savoir. Propriétaire des contrats d'objets et d'opérations. | Import réel MIDI/partition avec IDs et alignement explicite ; une relation historique appelée via le contrat commun ; export et round-trip bornés, consultation de savoir. Achever distinctions et modalités essentielles, sans bloquer sur une normalisation universelle. | D13, transversal ; G01,G02,G09,G10,G11 |
| 02 — Harmonie, mélodie et polyphonie | Relations tonales/chromatiques/jazz, systèmes modaux/post-tonals, mélodie, contrepoint et conduite des voix. Réemploi des H/C et évaluateurs existants. | Harmoniser une mélodie verrouillée avec intention de cadence, proposer une variante, expliquer substitution et conduite des voix ; étendre à complétion/réharmonisation/contrepoint et cadres non fonctionnels pertinents. Les règles d'évaluation et génération sont communes. | D01,D02,D09 ; G01,G02,G04,G05 |
| 03 — Motifs, rythme, forme et hiérarchie | Familles motiviques, transformation, développement, métrique, temps symbolique, segmentation, réduction, trajectoires formelles, tension/continuité. | Développer un motif fourni et produire une phrase/section avec variantes et analyse ; réviser un plan de forme sur observation locale et relier rythme/phrase/harmonie. | D03,D04,D05 ; G02,G03,G05,G08 |
| 04 — Arrangement, instrumentation et contexte stylistique | Texture, rôles, orchestration, tessitures, techniques, conventions historiques/culturelles, adaptation de style. Responsable des profils de contexte musicaux, pas des règles propres aux autres domaines. | Répartir une réalisation sur un effectif, comparer une variante, signaler contraintes de jeu et choix de style ; préserver les cadres non occidentaux et expérimentaux présents. | D06,D10 et partie D09 ; G02,G05,G07,G08 |
| 05 — Voix, texte, dramaturgie et interprétation | Paroles/prosodie/phonétique, mise en musique, phrasé, geste, nuance, articulation, microtiming et rubato ; plan de performance symbolique/expressif. | Aligner un texte autorisé avec une mélodie, proposer et critiquer prosodie/phrase et plan interprétatif ; montrer un cas vocal et un instrumental avec distinction intention/exécution/perception. | D08,D11 ; G01,G05,G07,G08 |
| 06 — Corpus, découverte et mémoire | Manifestes et résolveurs privés autorisés, extraction sur opérations communes, statistiques, découverte, abstractions et retrieval/adaptation. Responsable des artefacts empiriques. | Statistiques réelles sur sous-ensemble disponible, régularité examinée et mémoire réutilisée dans une nouvelle réalisation ; distinguer résultats Billboard effectifs et autres corpus. Achever les trois capacités, contrôle des biais/droits et similarité. | D12 (mémoire), corpus ; G06,G10,G11 |
| 07 — Acoustique, rendu et production sonore | Audio, perception conditionnelle, synthèse instrumentale/vocale, timbres, paramètres, effets, mixage, automation, spatialisation, mesures et corrections. Propriétaire du graphe de signal et des backends. | Réaliser un signal PCM depuis une pièce, comparer une modification de timbre/mix avec mesures et limites ; intégrer rendu chanté et parcours audio→critique→correction. Aucun DAW à construire. | D07 et aspects sonores D06/D08/D11 ; G07,G08,G09 |
| 08 — Raisonnement coopératif et sessions | `reasoning/`, `sessions/`, intentions, contraintes, verrous, propositions, patchs, invalidation, arbitrage, agents algorithmiques et historique. Responsable du moteur de coordination, pas des connaissances de chaque domaine. | Deux agents se rééclairent sur un problème réel ; conflit local/global, adoption transactionnelle, révision et arrêt borné. Étendre à l'ensemble des interactions nécessaires et explicables. | D12 (raisonnement), D13 (coordination) ; G03,G04,G05,G07,G10 |
| 09 — API externe et intégration musicale | `api/`, façades Python, transport HTTP, versionnement, CLI, sécurité et parcours d'intégration G01–G11, coordination des contrats avec 01/08. | Client externe indépendant réalise import, opérations fines, session, variantes, adoption et export ; ensuite parcours de bout en bout jusqu'au signal et révision, sans UI ni LLM. | D13 (interfaces), transversal ; G09,G11 et scénario intégrateur |

### Interfaces de chantier et ordre de démarrage

| Échange | Fournisseur | Consommateur | Contrat minimum à figer |
| --- | --- | --- | --- |
| Snapshot musical, scope, provenance, opération/résultat | 01 | Tous | IDs, temps, modalités, modes, preuves et dépendances. |
| Propositions, évaluations, contraintes de domaine | 02–05,07 | 08,09,06 | Patch typé, portée, verdict strict vs convention, conditions et source. |
| Profils de style et instrumentation | 04 | 02,03,05,07,08 | Cadre/portée, capacités et limites, pas d'application universelle. |
| Plan interprétatif et alignement vocal | 05 | 07,08,09 | Événements, courbes, temps physique, phonèmes et capacités requises. |
| Statistiques et mémoire contextualisées | 06 | 02–05,07,08,09 | Provenance, version, unités, contexte, score/mesure et limites. |
| Asset sonore, mesure, capacités backend | 07 | 05,08,09 | Artefact versionné, graphe/paramètres, unités et disponibilité. |
| Session, révision, adoption, jobs et explications | 08 | 09, tous agents | Snapshot, patch atomique, statuts, conflit, annulation et invalidation. |
| Schéma public, capacités et erreurs | 09 | Clients externes et autres chantiers | Requêtes/réponses versionnées ; aucune dépendance au transport dans les domaines. |

Le chantier 01 établit immédiatement le contrat minimal en s'appuyant sur les types existants ; 08 établit la transaction et une boucle minimale ; 09 expose le premier parcours. En parallèle 02–07 avancent sur les opérations pures et les validations musicales qui ne dépendent pas encore de l'ordonnanceur. Chaque chantier conserve ses primitives existantes et les branche dès que le contrat est disponible. Ne pas écrire un substitut définitif au composant d'un autre chantier. Les modifications de contrats communs sont coordonnées entre propriétaires et justifiées par un cas musical, avec adaptation des consommateurs. Les agents évitent les déplacements massifs de fichiers et les éditions simultanées du registre ou du suivi.

### Jalons intégrateurs, non séquentiels par domaine

- **J0 — transition et première verticale** : harmoniser les consignes de phase, inventorier les interfaces utiles et l'état réel des anciens sujets à partir du code et des preuves ; démontrer un petit parcours de proposition/évaluation avec le noyau commun, session et API Python, sans attendre l'intégralité du savoir.
- **J1 — cocomposition multiscalaire** : motif ou mélodie fournis/verrouillés, variantes d'harmonie/contrepoint, rythme et forme, révision causée par une observation locale ; conflits honnêtes ; premières opérations fines via transport externe.
- **J2 — élargissement de la création** : arrangement, voix/texte et interprétation, savoir contextuel, exploitation réelle du corpus accessible, mémoire adaptée à une nouvelle réalisation, intégration des domaines analytiques restants.
- **J3 — chaîne sonore et intégration complète** : rendu instrumental et vocal pertinent, production sonore, évaluation et correction ; démonstration du scénario intégrateur de goal.md depuis un client indépendant. Vérifier les lacunes essentielles de tous les domaines et les critères G01–G11, sans assimiler une démonstration au périmètre entier.

Ces jalons sont des points de démonstration croissante, non des barrières de phase. Le rendu, les corpus et la voix peuvent commencer dès J0 ; les propositions musicales doivent progresser en même temps que l'approfondissement du savoir.

### Matrice d'acceptation pour le planificateur

| Goal | Responsable de l'intégration | Preuve attendue (à produire, non existante par déclaration) |
| --- | --- | --- |
| G01 | 01/02 + domaines | Trace du même opérateur pour interpréter, proposer/transformer et évaluer, sur des entrées pertinentes. |
| G02 | 01/02/03/04/05/07/08 | Analyse de pièce et de passages, preuves localisées, alternatives et limites cross-domaines. |
| G03 | 03/08 | Réalisation descendante et changement de plan supérieur réellement motivé par une possibilité ou un défaut local. |
| G04 | 08/09 | Client verrouille, propose, compare, adopte, révise ; patch incompatible refusé sans perte de l'état. |
| G05 | 02–05/07/08 | Comparaison contextualisée distinguant invariant, contrainte explicite, convention transgressée et indéterminé. |
| G06 | 06 | Statistique et découverte sur données identifiées, mémoire abstraite adaptée, provenance et comparaison. |
| G07 | 08 + domaines | Objections et propagation effectives entre modules, résolution ou arrêt explicite. |
| G08 | 02–05/07 | Parcours des domaines de goal.md, voix et rendu réel compris, puis critique/correction avec limites. |
| G09 | 09/01/08 | Client indépendant hors checkout utilisant les opérations fines, session et résultats symboliques/sonores. |
| G10 | Tous | Exécution sans service LLM, paramètres/versions/graine et limites disponibles. |
| G11 | Tous, coordination 09 | Compatibilité, migration et preuves intégrées sur main, suivi conforme à Definition of Done. |

### Règles de livraison et planification

Le planificateur découpe les chantiers en lots de capacité musicale cohérents, pas en quotas de classes ou de fichiers. Pour chaque lot, identifier matière essentielle, interfaces touchées, démonstration appropriée, dépendances disponibles et limite restante. Lire et réutiliser les rapports et connaissances avant d'ajouter du code. Les validations passent par les exécutions musicales autorisées, sur de vraies entrées, avec examen des résultats et contre-cas significatifs ; une compilation, un test documentaire, un workflow démarré ou un simple exemple de JSON ne suffit pas. Les suites de tests et contrôles de CI existants restent hors autorisation de modification/exécution pour le chantier musical selon les consignes actuelles.

Les lots utiles sont intégrés à main via GitHub, avec PR circonscrite et coordination des fichiers partagés. `AVANCEMENT.md` conserve les acquis historiques et associe explicitement sujets Dxx et nouveaux chantiers ; les pourcentages restent proportionnés à la Definition of Done et ne sont pas inventés. Un blocage de corpus, de source ou de modalité ne bloque que les capacités qui en dépendent. Un sujet clos est rouvert seulement pour un défaut essentiel, un savoir indispensable oublié ou une évolution explicite de périmètre.

**Priorité de conception : livrer une intelligence musicale qui s'enrichit en composant et en analysant avec le même savoir.** Toute abstraction qui n'améliore ni une opération réelle, ni un parcours, ni une interface nécessaire doit être reportée au profit d'une verticale démontrable.
