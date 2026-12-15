# Architecture

> AnaMu — architecture cible de l'évolution bidirectionnelle, 14 décembre 2026.
> Statut : décisions de conception et contrats proposés pour la planification, pas inventaire de fonctionnalités livrées.
> Références : [goal.md](goal.md), [summary_of_existing_project.md](summary_of_existing_project.md), [DEFINITION_OF_DONE.md](DEFINITION_OF_DONE.md), [contrat P0](analysis/architecture/CONTRATS_PREUVES_ET_RAISONNEMENT.md). L'état des lieux est celui du commit `19ac7d03416c8c29d334c6e6b7d8cc861dc87905`, complété par la lecture ciblée de `main` (moteur, package, consignes). Aucune nouvelle exécution musicale n'a été réalisée pour cette architecture.

## Vue d'ensemble

### Produit et invariants

AnaMu devient un **moteur d'intelligence musicale programmable**, non une application de notation ou une DAW. Sa proposition de valeur est de pouvoir poser des questions musicales fines, comprendre des réalisations, proposer des réalisations nouvelles, expliquer leurs conséquences, et les modifier sous contrôle humain, en mobilisant le même savoir. Le propriétaire a explicitement ouvert la composition incrémentale dans goal.md ; l'ancien ordre « finir toute l'analyse avant de composer » n'est plus le chemin critique. Les règles de provenance, de validation, de périmètre et de collaboration restent applicables. Le planificateur doit harmoniser README, AGENTS (racine et analysis), OBJECTIVES, le plan analytique et les mentions de phase de DEFINITION_OF_DONE avec cette décision, sans réécrire les critères de clôture ni les restrictions de tests.

Les cinq principes non négociables sont :

1. Une seule sémantique des relations musicales ; plusieurs stratégies de raisonnement et de recherche.
2. Des entrées, observations, interprétations, conventions et intentions distinctes, avec leurs conditions et sources.
3. Un état compositionnel révisable, versionné, inspectable, à plusieurs échelles ; aucune violation silencieuse des verrouillages ou contraintes strictes.
4. Des agents algorithmiques spécialisés, sans LLM obligatoire ; leurs propositions et objections sont des données structurées, pas des messages libres.
5. Une API de capacités fines et composées, indépendante du client, qui rend visibles les limites, les preuves et l'état des opérations.

Le savoir académique reste la référence des mécanismes et de leurs conditions ; le corpus fournit des observations statistiques, de la découverte et une mémoire de solutions. Ni la fréquence ni le succès commercial n'est un axiome esthétique. Les intentions explicites du compositeur peuvent justifier de déroger à des conventions, mais pas faire disparaître une impossibilité physique ou une contradiction logique.

### Architecture logique cible

```mermaid
flowchart TD
    Client[Clients externes / CLI / SDK] --> API[API musicale versionnée]
    API --> Use[Services applicatifs : analyse / proposition / critique / révision]
    Use --> Session[État de composition et révisions]
    Use --> Scheduler[Ordonnanceur et boucle de recherche]
    Scheduler <--> Graph[Graphe dynamique de travail]
    Scheduler <--> Agents[Agents musicaux spécialisés]
    Agents --> Core[Noyau : relations / contraintes / transformations / évaluateurs]
    Agents --> Knowledge[Connaissances sourcées et capacités]
    Agents --> Memory[Statistiques / découverte / mémoire]
    Core --> Model[Représentation musicale commune]
    Session --> Model
    Sources[Documents / corpus] --> Knowledge
    Sources --> Memory
    Inputs[MIDI / notation / texte / audio] --> Adapters[Adaptateurs IO]
    Adapters --> Model
    Use --> Render[Réalisation symbolique et sonore]
    Render --> Adapters
    Render --> Outputs[Partition / MIDI / audio / rapports]
    Render --> Graph
```

Il s'agit d'un monolithe modulaire Python, exploitable en bibliothèque sans serveur. L'orchestration, la recherche et le graphe sont des modules internes et non des microservices. Les ports pour stockage, solveurs, synthèse, DSP et transport HTTP ne doivent pas figer un fournisseur. Le site pédagogique actuel reste indépendant. Le choix d'un même processus au départ évite de transformer chaque connaissance en appel réseau, permet de réutiliser le code et facilite l'exécution des parcours sur le dépôt.

### Transition depuis l'existant

Le package `analysis/anamu_analysis` demeure le point d'ancrage. Python >= 3.11, mido et l'extra NumPy restent la base. `engine.analyse` orchestre actuellement un parcours MIDI enrichi d'adaptateurs partiels : il compile les connaissances, lance des détecteurs, forme des rapports et expose la couverture. Ce n'est pas le futur ordonnanceur général, mais un parcours de référence à préserver. `detectors.py` est un point d'intégration existant, non le lieu où enfermer la nouvelle théorie ou toutes les stratégies de génération. `harmonic_intent.py` fournit déjà un évaluateur d'intentions bornées ; c'est un bon premier candidat de réutilisation directe par le générateur. Le contrat P0 prévoit déjà les identités, routes ET/OU, catégories épistémiques et dépendances de raisonnement : le compléter, ne pas le remplacer par un deuxième catalogue.

L'état des lieux décrit des modules opérationnels en harmonie, contrepoint, motifs, rythme, réduction, texture, notation, acoustique et mémoire. D05–D12 ne sont pas évalués dans le suivi audité ; ne pas en déduire une absence de code. Avant toute création de module, rechercher les primitives et preuves existantes. Conserver les IDs de connaissances, les coordonnées, les rapports versionnés et la CLI autant que possible. Les frontières ci-dessous sont logiques : une nouvelle sous-arborescence n'est justifiée que par un besoin de factorisation réel.

## Composants

### C01 — Représentation musicale et adaptateurs de normalisation

- Réutiliser les lecteurs et relations existants ; normaliser par adaptateur explicite, avec information de perte, capacités et coordonnées source.
- Supporter une œuvre partielle ou complète, des variantes, plusieurs interprétations d'une même entrée, parties et voix attestées ou hypothétiques, structures métriques, tempo, notes et objets non notés, texte et audio.
- Séparer le temps musical exact, la réalisation temporelle, les échantillons audio et la provenance de chacun. Conserver graphies et tempéraments, ne pas réduire une note à une classe MIDI.
- Fournir les requêtes d'intervalle, de voisinage, d'appartenance, de projection entre coordonnées et de modification par patch. Les agents ne réécrivent pas directement les objets d'un autre domaine.

### C02 — Savoir et noyau d'opérations musicales

`knowledge.py`, `analysis/knowledge/`, le contrat P0 et les modules de relations actuels fournissent le socle. Les sources et le registre de concepts restent la référence ; la compilation est cacheable par empreinte. Les connaissances curatées décrivent conditions, exceptions, cadre théorique, alternatives, provenance et relations. Ne pas créer un registre de théorie indépendant.

Une capacité opérationnelle possède un identifiant stable, une signature et les préconditions de ses modes effectivement disponibles. Un même opérateur peut offrir :

| Mode | Fonction |
| --- | --- |
| observe | Calculer les faits dérivés d'une réalisation et leurs limites. |
| interpret | Produire les lectures candidates étayées. |
| evaluate | Mesurer ou qualifier l'adéquation d'un état à une relation/intention. |
| propose | Énumérer, échantillonner ou construire des patches de réalisations possibles. |
| transform | Appliquer une transformation définie, avec effets et invariants. |
| explain | Restituer la chaîne de raisons et preuves de l'opération. |

Tous les modes sont facultatifs selon la nature du savoir. Une règle descriptive ou historique n'a pas nécessairement d'inverse ; une connaissance conditionnée par une écoute ou un document non fourni doit exposer un manque, non produire artificiellement un générateur. Le catalogue de capacités est une projection des mécanismes enregistrés et de leurs contrats, non un indicateur de maîtrise. Les détecteurs actuels pourront être enveloppés puis progressivement extraits en opérateurs purs réutilisables, sans réimplémenter les règles.

### C03 — Intention, état de travail et révision

Responsable des intentions, contraintes, préférences, verrous, plans, versions et branches de variantes. Il ne juge pas seul la musique. Un projet peut contenir des zones entièrement déterminées, d'autres partielles et des degrés de liberté délégués. Il distingue les choix humains de ceux du moteur. Toute proposition est un patch contre une révision donnée ; accepter est une opération explicite. Le stockage initial peut être en mémoire avec export/rechargement JSON versionné ; le port SessionStore permet ultérieurement SQLite ou un stockage serveur transactionnel. Le stockage ne doit pas être indispensable à l'usage ponctuel de la bibliothèque.

### C04 — Graphe dynamique et raisonnement

Trois espaces de graphe logiques reliés par IDs :

- **Graphe des connaissances** : concepts, assertions, sources, conditions, capacités, cadre stylistique ; révision éditoriale traçable.
- **Graphe musical** : événements et objets, parties, motifs, régions, sections, relations et alignements d'une révision de l'œuvre ; les lectures rivales restent distinctes.
- **Graphe de travail** : intentions, contraintes, tâches, observations, hypothèses, propositions, objections et dépendances de calcul ; invalidations et réexamens versionnés.

Implémentation initiale : structures Python indexées par ID et portée, listes d'adjacence et index inverses de dépendances ; sérialisation JSON. Pas de base de graphes obligatoire. Les arêtes portent un type, une portée, une justification et si nécessaire une version. Les quatre ordres de P0 (temps, hiérarchie, pédagogie, examen) ne sont jamais confondus. Les dépendances strictes d'une exécution doivent être satisfaites ; les relations de savoir et de révision peuvent être cycliques. Une justification circulaire sans observation ou assertion externe n'est pas une preuve.

L'ordonnanceur choisit les capacités par question, région, préconditions, dépendances, budget et incertitude. Pour chaque route ET/OU, il distingue prêt, bloqué, exécuté sans observation, exécuté avec résultat, partiel et réexamen requis. Une route MIDI moins informative ne produit pas par défaut la même conclusion qu'une lecture de partition. Les tâches ne sont pas assimilées aux conclusions. Les arêtes de dépendance servent à invalider les dérivés, pas à supprimer les données humaines.

### C05 — Agents musicaux spécialisés

Agents = modules déterministes ou stochastiques de logiciel, éventuellement parallélisables ; pas de discussion simulée entre LLM. Le contrat commun permet à chacun de traiter une portée et un sous-problème : sélectionner des observations utiles, formuler hypothèses ou propositions, signaler des incompatibilités et recommander des révisions. Chaque agent consomme une vue de révision immuable ; seuls le service transactionnel et l'arbitre appliquent les patches. Les agents ne se rappellent pas récursivement sans contrôle de l'ordonnanceur.

| Famille d'agents | Compétences et responsabilité |
| --- | --- |
| Harmonie et systèmes de hauteurs | Fonctions, conduites harmoniques, tonalités, modes, jazz, chromatismes, post-tonal, alternatives. |
| Mélodie et polyphonie | Lignes, contours, contrepoint, conduite des voix, dépendances entre voix, réalisations idiomatiques. |
| Rythme et motifs | Cellules, métrique, accent, groove, polyrythmie, transformations, segmentation et développement. |
| Forme et dramaturgie | Hiérarchie, réduction, continuité, tension, attentes, trajectoires, liens haut/bas. |
| Arrangement et orchestration | Rôles, effectifs, tessitures, textures, doublures, équilibre, contraintes de jeu. |
| Voix et texte | Structure linguistique, prosodie, phonétique, alignement syllabique, respiration, chant, dramaturgie textuelle. |
| Interprétation | Articulation, dynamique, phrasé, rubato, microtiming, gestes, faisabilité de l'exécution. |
| Acoustique et production | Signal, timbre, synthèse, enveloppes, effets, mixage, espace, mesures et limites perceptives. |
| Style et mémoire | Contextes historiques/culturels, références empiriques, précédents abstraits, écarts intentionnels. |

Les rôles sont des frontières de responsabilité, pas une obligation de neuf processus ni neuf moteurs. Chaque agent s'appuie sur le noyau et réutilise les opérateurs existants ; les connaissances contextuelles non occidentales restent admissibles. La coordination transversale appartient à C04 et C06.

### C06 — Proposition, optimisation et critique

Services de recherche indépendants des théories particulières. Les états partiels sont enrichis par construction, propagation de contraintes et choix de variables ; les évaluateurs musicaux du noyau servent à pruner et comparer. Stratégies interchangeables : énumération finie avec filtrage, backtracking, beam search, recherche locale, programmation dynamique quand la structure le permet, solveurs de contraintes via adaptateur si le besoin est démontré. Une stratégie n'est pas un nouvel endroit où coder les cadences ou les règles du contrepoint. L'heuristique doit référencer les évaluateurs et ses paramètres.

Objectif multicritère : faisabilité stricte d'abord ; ensuite adéquation à l'intention, cohérence, préférences et diversité des options. Présenter les dimensions séparément et les compromis ; un rang ou score agrégé est un outil de recherche, pas un verdict de qualité universelle. Les seuils, poids et paramètres par défaut sont explicites, contextualisés et substituables. Ne pas présenter une probabilité ou un coût heuristique comme une mesure calibrée de valeur musicale.

### C07 — Corpus, découverte et mémoire

Pipeline réexécutable par corpus/version : inventorier les fichiers réellement accessibles, vérifier provenance et droits, normaliser, calculer les observations via les mêmes opérations, agréger par contexte, extraire des candidats à la découverte, valider sur d'autres œuvres et proposer à la mémoire des abstractions de solutions. Maintenir les trois produits distincts :

- Statistiques descriptives : distribution, dénominateur, couverture, contexte, incertitude, définition d'une unité et biais.
- Hypothèses découvertes : motifs ou relations récurrentes, algorithme, échantillons, contre-exemples, statut exploratoire/confirmé sur données spécifiées ; elles n'entrent pas automatiquement dans le savoir normatif.
- Mémoire : solutions structurées avec problème, portée, invariant, transformation applicable, préconditions, conséquences, sources et limites. Recherche par clés musicales, similarité explicite et adéquation contextuelle ; adaptation via les opérateurs, non restitution mécanique de chansons.

Les fichiers pop privés ne doivent pas être publiés ; le catalogue (1 331 identités candidates dans l'audit) ne représente pas autant d'œuvres disponibles. Dédupliquer versions et éditions, séparer groupes d'œuvres entre découverte et vérification, tenir compte du biais Billboard. Aucun résultat inventé si le paquet privé n'est pas accessible. Les parcours doivent aussi fonctionner sur les entrées pédagogiques et l'opéra disponibles, sans en tirer des conclusions sur le Billboard.

### C08 — Réalisation et production sonore

Chaîne de réalisation : structure symbolique + plan d'interprétation + instrumentation -> événements temporels et contrôles expressifs -> synthèse ou instruments configurés -> pistes -> graphe de traitement audio -> mixage -> mesures et rapport. Le rendu n'est pas un juge de la justesse de la composition ; l'analyse du signal complète et peut contester les hypothèses symboliques.

Introduire des ports de renderer et de processeur audio. Première réalisation autonome bornée avec synthèse paramétrique ou moteur de rendu local explicitement choisi, puis adaptateurs d'instruments et effets selon les besoins. Le choix exact du synthétiseur, du format de plugin et des banques licenciées appartient au chantier après inventaire des outils existants. Aucune dépendance obligatoire à un service vocal ou audio externe. Les capacités vocale et phonétique peuvent proposer un plan de chant même si un rendu de voix chantée réaliste est indisponible ; pour satisfaire le périmètre final G08, intégrer et démontrer une réalisation vocale dans un parcours approprié, en qualifiant précisément son réalisme.

Le modèle de production couvre sources, routage, gains, panoramique, automations, filtres, dynamique, réverbération, délais, spatialisation, bus et export. Les unités et paramètres sont typés. Les mesures de niveau, spectre ou transitoires ne sont pas des jugements d'écoute. Pas de DAW, d'éditeur web de pistes ou d'hébergement de plugins web imposé. Les composants de production restent réutilisables par une DAW externe.

### C09 — Services applicatifs, API et IO

La façade Python appelle les cas d'utilisation ; elle ne doit ni réimplémenter la théorie ni contourner la transaction. Un transport HTTP optionnel expose les mêmes contrats. La CLI actuelle reste compatible et pourra déléguer progressivement aux services ; le site pédagogique ne devient pas l'UI du moteur. Les opérations synchrones restent disponibles en Python ; les traitements lourds (recherche, corpus, audio) peuvent être exécutés sous forme de jobs avec suivi et annulation.

### Dépendances autorisées et organisation

| Zone logique (sous analysis/anamu_analysis) | Peut dépendre de | Ne doit pas dépendre de |
| --- | --- | --- |
| model, ports | types standard et primitives existantes | HTTP, stockage concret, recherche, UI |
| knowledge, relations existantes | model, provenance | transport, état global mutable |
| domains | model, knowledge, relations, ports | HTTP, autres agents concrets, fichiers clients arbitraires |
| reasoning, search | model, ports, registre de capacités | règles musicales dupliquées, UI |
| sessions, application | model, reasoning, search, ports | détails du client, accès direct non contrôlé aux corpus |
| adapters (IO, stockage, render, corpus, HTTP) | ports, model, bibliothèques externes | décisions de composition cachées |
| api | contrats et application | implémentations musicales internes |

Les noms sont des emplacements cibles, pas des répertoires obligatoires à créer immédiatement. Conserver les modules plats existants là où ils fonctionnent ; éviter les déplacements massifs, imports cassés et renommages simultanés. Utiliser la composition d'objets et des protocoles simples ; isoler le couplage réel au fil des parcours livrés.

## Données / modèles

### Représentation canonique et coordonnées

Le contrat ci-dessous est conceptuel ; les types, champs et IDs existants compatibles sont prioritaires. Les structures Python peuvent rester dataclasses ou structures typées tant que l'API sérialisée est validée. Ne pas imposer un énorme objet universel ou remplacer toute la représentation MIDI.

| Entité | Contenu essentiel |
| --- | --- |
| MusicalDocument | ID, révision, sources, parties, cartes de tempo/mètre/accordage, annotations et références vers assets. |
| Event | ID opaque pérenne, partie/voix si connue, début et durée musicales, hauteur éventuellement absente, intensité/articulation facultatives, identité source. Notes, silences, événements non tonals et contrôles sont distingués. |
| Pitch | Représentation encodée, graphie si connue, système de hauteurs/accordage, fréquence calculée ou mesurée si pertinente. Aucune graphie déduite d'une classe seule. |
| MusicalSpan | Référence au document/révision, domaine de coordonnées, intervalle semi-ouvert, filtre de partie/voix ou ensemble d'événements. Les événements ponctuels ont une sémantique explicite. |
| Structure | Motif, phrase, section, groupe, couche, réduction, plan ou autre objet identifié ; relations part_of, overlaps, elaborates, transforms_into, etc. |
| Alignment | Relation entre événements de notation, MIDI, paroles, gestes ou intervalles audio, méthode, erreur/incertitude et alternatives ; pas une égalité implicite. |
| PerformancePlan | Gestes, articulations, courbes temporelles, dynamiques et contrôle, lien aux événements et contraintes de l'interprète. |
| ProductionPlan | Pistes, sources, bus, routage, traitement, paramètres, automations, unités, assets et choix du rendu. |

Temps musical : rationnels réduits en unités définies (p. ex. noire), indépendants du PPQ ; le tick original et sa résolution restent conservés. Ne pas confondre index de mesure, position métrique, temps en secondes et sample index. Chaque projection est explicitement liée à une carte de tempo ou d'alignement versionnée. Les répétitions écrites et occurrences de performance sont distinctes. Un objet peut avoir plusieurs lectures de voix, tonalité, mètre ou forme ; choisir une lecture pour une action ne détruit pas les autres.

Les relations et intentions peuvent être locales, globales, à plusieurs parties, ou porter sur des objets émergents ; conserver leur portée plutôt que répéter la même information sur chaque note. Les identifiants ne sont pas dérivés du pitch, du temps ou du chemin de fichier : modifier une note ne doit pas rendre son verrou inopérant. Scission/fusion/duplication produisent des nouveaux IDs avec correspondance de filiation. Les formats existants sont adaptés progressivement ; pas de migration destructive des sources.

### Connaissances, preuves et conclusions

Adopter les distinctions déjà établies dans P0 : SourceDocument/SourceSpan, ConceptSense, KnowledgeAssertion, Relation, EvidenceItem, AnalysisClaim, AnalysisOperation et AnalysisTask. Étendre les opérations et leurs usages avec les contrats suivants.

| Objet | Champs ou sémantique |
| --- | --- |
| OperationDescriptor | ID stable, version, domaines, modes, signature d'entrée/sortie, routes de preuve, effets et capacités, limites. |
| EvidenceItem | ID, objet/portée localisée, valeur/unité, méthode, versions et empreinte source. Une preuve réutilisée n'est pas deux observations indépendantes. |
| Claim | Proposition candidate, cadre, supports/challenges, alternatives, portée, état épistémique, limites et dépendances. |
| Conflict | Identifiants des éléments incompatibles, portée, raison, caractère strict ou négociable, preuve, pistes de résolution non appliquées. |
| CapabilityResult | Statut opérationnel, résultats typés, références de preuves, préconditions manquantes, avertissements, version d'opération et contexte. |

Un manque d'entrée n'est pas l'absence du phénomène. Une assertion de théorie n'est pas un résultat de détection. Une préférence n'est pas une preuve. Les scores issus de méthodes distinctes ne sont pas comparables sans justification.

### Composition : intention, contraintes et décisions

| Objet | Contenu essentiel |
| --- | --- |
| Intent | But musical explicite, portée, auteur, révision, cadre stylistique, critères et priorité si précisée ; un but vague peut nécessiter une clarification ou des hypothèses déclarées. |
| Constraint | ID, relation ou prédicat référencé, paramètres, scope, force (hard/soft), provenance, statut, règle d'évaluation et éventuelle négociabilité. |
| Preference | Ordre partiel ou poids explicitement choisi, critères concernés, contexte, pas de pouvoir de violer une contrainte dure. |
| Lock | Cible stable, propriétés protégées (hauteur, onset, durée, texte, orchestration, etc.), auteur, valeur de référence et portée. |
| Delegation | Zone/propriétés modifiables par le moteur, limites de l'autorisation et stratégie de choix. |
| CompositionState | ID session, head revision, document/références, intentions, contraintes, locks, décisions, claims, objets en attente et références de rendu. |
| Patch | base_revision, modifications atomiques typées, cibles, conditions, auteur, provenance, dépendances et justification. |
| Proposal | ID, patch, état de faisabilité, profil d'évaluation, alternatives, objets affectés, objections, coût/budget consommé et graine si pertinente. |
| Decision | Choix adopté, rejeté ou modifié, auteur, explication et propositions considérées. |
| Revision | ID immuable, parent(s), delta et version des connaissances/algorithmes ; les variantes sont des branches, non des écrasements. |

Les verrous humains sont des invariants de la transaction, y compris pour une suppression, une scission, une transformation de tempo affectant une propriété verrouillée ou un déplacement indirect. Préciser si le verrou porte sur le temps musical ou la réalisation absolue. Une exception de style est un changement d'intention ou de cadre, non une dérogation implicite à un verrou. La levée d'un verrou exige une action humaine autorisée. La conservation des propriétés verrouillées doit être vérifiée sur l'état résultant, pas seulement par la présence de l'ID dans le patch.

Le profil d'évaluation distingue : contraintes satisfaites/violées/indéterminées, conventions pertinentes satisfaites/contredites/non applicables, transgressions intentionnelles, préférences et mesures. Une indétermination portant sur une contrainte dure empêche d'annoncer la faisabilité démontrée. Pas de pondération des erreurs strictes pour les faire disparaître.

### Persistance, provenance et reproductibilité

- Stockage source en lecture seule : docs, corpus, manifestes et versions du savoir. Ne pas déposer les sessions, données privées ou assets clients dans le dépôt.
- Stockage de travail : sérialisation JSON versionnée des objets et références, journal des patches/révisions append-only logique et snapshots facultatifs. En mémoire pour la bibliothèque ; export/import explicites. Le port de stockage gère la mise à jour conditionnelle de la révision courante.
- Artefacts binaires : identifiant, empreinte, type média, taille, format, origine, paramètres du rendu et restrictions ; stockage fichier local contrôlé puis backend configurable.
- Index dérivés de connaissances/corpus : reconstruisibles à partir des entrées autorisées et version des opérations ; invalidation sur changement d'empreinte. SQLite est une option initiale de matérialisation des statistiques volumineuses, pas une source normative.
- Manifest d'exécution : version du moteur, fingerprint du savoir, hashes des entrées, versions des capacités, paramètres, budgets et seed ; identifier aussi versions des dépendances externes et limites de reproductibilité numérique. Ne pas promettre l'identité binaire de tout rendu entre plateformes.

## Flux

### F01 — Analyse et critique d'une œuvre

1. Le client importe une ou plusieurs modalités et indique son cadre/sa question. Les adaptateurs produisent le document normalisé et le rapport de pertes/manques.
2. Le service sélectionne les opérations pertinentes et évalue leurs routes de preuve, sans exécuter tout le catalogue pour une question locale.
3. Les agents observent et interprètent, déposent claims et alternatives ; l'ordonnanceur réconcilie les échelles et les interprétations, conserve les objections et replanifie si une information nouvelle apparaît.
4. Le service renvoie observations, interprétations, dépendances, portée, provenance et capacités manquantes. Une critique optionnelle utilise les intentions explicites ou des conventions conditionnelles ; sans intention, ne pas deviner l'intention de l'auteur.
5. L'ancienne CLI et son rapport v1 restent une voie de compatibilité : ne pas changer silencieusement ses champs ni assimiler les résultats des nouveaux parcours à des champs existants de sémantique différente.

### F02 — Cocomposition descendante et ascendante

Le client fournit une mélodie, l'intention et les verrous. Une décomposition descendante produit des buts formels, harmoniques, expressifs et d'arrangement, avec des variables ouvertes. Les agents peuvent également proposer des cellules, motifs, groupements ou lignes puis en inférer des structures supérieures candidates. Les deux directions alimentent un seul graphe.

Exemple : le compositeur verrouille une mélodie et souhaite une cadence ii–V–I littérale. L'agent harmonique propose des basses et réalisations compatibles ; le contrepoint et le rythme proposent leurs compléments. L'évaluateur d'intention existant distingue réalisation littérale et substitution. Une réalisation IV–V–I n'est pas automatiquement acceptée sous intention littérale. L'orchestrateur et l'agent vocal peuvent détecter une tessiture ou une respiration problématique ; le moteur peut proposer de revoir l'harmonie, l'arrangement, voire une décision structurelle non verrouillée, mais pas modifier la mélodie protégée. Les options sont classées selon les intentions explicites. Si aucune solution démontrée n'émerge, exposer le conflit ou le budget épuisé, et éventuellement les relaxations envisageables, sans les appliquer.

### F03 — Boucle de coopération et convergence

Pseudo-code de référence, indépendant des détails de solveur :

```text
snapshot := read_revision()
agenda := tasks_for(changed_scope, intents, requested_operations)
frontier := [snapshot]
while agenda_or_frontier and budget_available:
    select task or candidate by priority and dependency readiness
    ask eligible agents against immutable candidate and context
    collect observations, hypotheses, patches, objections
    validate route prerequisites and provenance
    for patch in candidate_patches:
        reject if preconditions or edit permissions fail
        next := apply_to_candidate_only(patch)
        check locks and hard constraints on affected state
        prune proved infeasible; preserve unknown as unresolved
        invalidate affected derivations through dependency index
        schedule affected agents; compare candidate profiles
    deduplicate equivalent states; retain meaningful alternatives
    stop at requested solutions, convergence, cancellation or budget
return proposals, conflicts, unresolved requirements, trace
```

L'ordonnanceur impose un budget configurable (temps, expansions, profondeur, nombre de candidats) et une stratégie de sélection. Une nouvelle tâche est motivée par une dépendance invalidée, une hypothèse contestée ou un objectif non satisfait. Empêcher les boucles par empreinte d'état, détection des répétitions, limitation des réouvertures sans information nouvelle et bornes par opération. En cas de cycle musical, rechercher un point stable ou des alternatives, plutôt que forcer un ordre topologique sur la théorie. Aucun agent ne peut masquer un conflit en réécrivant une intention. Les calculs parallèles lisent le même snapshot ; l'arbitrage et les commits sont sérialisés. Distinguer résultat complet, partiel, budget épuisé, annulation, preuve d'infaisabilité (rare et limitée au domaine exhaustivement examiné) et aucune solution trouvée.

### F04 — Révision interactive et corrections

- Le client demande un changement sur la révision r. Vérifier la permission, l'existence des cibles et la concordance de la version ; sinon retourner un conflit de révision.
- Générer une proposition locale, calculer son cône d'impact (voix/accords voisins, motifs, phrase, arrangement, rendu, etc.), invalider uniquement les résultats concernés quand c'est démontrable ; élargir la portée si une dépendance est globale ou inconnue.
- Comparer avant/après par le même évaluateur. Conserver les choix humains, présenter effets secondaires et alternatives. Réanalyser les contraintes globales potentiellement affectées ; l'invalidation n'est pas limitée artificiellement à la mesure modifiée.
- Accepter une proposition applique atomiquement son patch contre r, crée r+1 avec provenance et met à jour les dérivés. En cas de révision obsolète, recalculer/rebaser explicitement et vérifier les conflits ; jamais écraser.
- Annuler = créer ou sélectionner une révision dont le sens est explicite. Les propositions rejetées ne deviennent pas des règles musicales ; elles peuvent constituer des préférences de session si l'utilisateur l'indique.

### F05 — Acquisition et exploitation empirique

Découvrir les actifs accessibles -> enregistrer provenance/version/licence -> dédupliquer -> analyser avec les capacités actuelles -> extraire métriques contextualisées -> comparer avec témoins et contre-cas -> produire statistiques/hypothèses -> abstraire les solutions pertinentes -> réutiliser sur une nouvelle intention -> évaluer le résultat et tracer l'adaptation. Grouper les variantes d'une même œuvre pour ne pas les compter comme observations indépendantes. Ne pas apprendre et vérifier sur les mêmes groupes lorsque le résultat revendique une généralisation. Une indisponibilité de données est un blocage du résultat empirique concerné, pas de la composition algorithmique.

### F06 — De l'intention au son, retour du signal vers le symbole

Le plan d'arrangement fournit une attribution de rôles et contraintes instrumentales. L'interprétation établit les contrôles temporels/expressifs. Le renderer produit les pistes et le plan de mixage. Les opérateurs acoustiques mesurent le résultat, confrontent par exemple l'équilibre spectral/dynamique à l'intention explicite et proposent des révisions du plan de production, du timbre, de la texture ou de l'orchestration. L'agent ne change pas silencieusement les événements symboliques. Garder les alignements du signal aux événements lorsque disponibles. Distinguer lecture synthétique, faisabilité réelle d'un geste, mesures et appréciation perceptive humaine.

## Décisions structurantes

| ID | Décision | Justification / limite |
| --- | --- | --- |
| ADR-01 | Continuer Python et anamu_analysis ; monolithe modulaire. | Réutilisation des capacités, faible coût d'intégration ; pas de réécriture générale. |
| ADR-02 | Un noyau de relations musicales et plusieurs stratégies de recherche. | Évite divergences analyse/composition ; les modes non applicables restent absents. |
| ADR-03 | Graphe logique typé et versionné, indexé en mémoire au départ. | P0 est compatible ; base graphe externe uniquement si un besoin mesuré le justifie. |
| ADR-04 | État immuable par révision, patches transactionnels et verrous vérifiés après application. | Cocomposition concurrente et explicable ; pas de CRDT ni édition collaborative temps réel obligatoire. |
| ADR-05 | Ordonnanceur central, agents spécialisés sans effets directs et budgets bornés. | Coopération, traçabilité et maîtrise des cycles ; pas de LLM ni de microservices requis. |
| ADR-06 | Évaluations multicritères et faisabilité séparée. | Respecte l'intention et les contextes ; éviter le score esthétique absolu. |
| ADR-07 | Façade Python canonique + HTTP/JSON versionné optionnel, contrats partagés. | Clients locaux et distants ; OpenAPI pour transport, aucun couplage du noyau à un framework. |
| ADR-08 | JSON versionné et stockage d'assets par référence ; SQLite possible pour index volumineux. | Simplicité, portabilité et reconstruction ; pas de serveur de données obligatoire. |
| ADR-09 | Distinguer observation, interprétation, connaissance normative, hypothèse empirique. | Provenance et limites, prévention des généralisations abusives. |
| ADR-10 | Rendu symbolique/audio via ports, DSP et synthèse locale privilégiés. | Découplage des connaissances et du matériel ; dépendances optionnelles motivées. |
| ADR-11 | Livraisons verticales bidirectionnelles, compatibilité par adaptateurs. | Décision du goal ; ne pas attendre une migration exhaustive ou la clôture de tous les D01–D13. |
| ADR-12 | Exécutions musicales autorisées, preuves proportionnées ; aucune modification des suites de tests/CI existantes sans autorisation distincte. | DEFINITION_OF_DONE reste applicable ; documenter les besoins de non-régression sans contourner les consignes. |

Décisions laissées ouvertes : framework HTTP concret (un adaptateur ASGI avec validation de schéma est une option, pas une dépendance du noyau), solveur tiers éventuel, moteur de synthèse/chant, objectifs de performance quantifiés, politique de déploiement/authentification des clients distants, précision des formats de notation et d'audio. Ces choix sont à faire sur les parcours réels, avec mesure et contraintes de licence, pas à transformer en préalables généraux. L'architecture ne suppose ni budget cloud ni accès au paquet Billboard privé.

## Interfaces (API, UI, IO)

### Contrat de la façade musicale

Proposer une façade versionnée dans le package existant (nom public de travail : `anamu_analysis.api`). Les signatures ci-dessous décrivent les services attendus, non les fonctions déjà présentes. Les contrats de données et les capacités supportées sont publiés par l'API ; pas d'accès par import arbitraire de module interne. Un même appel peut prendre un document ponctuel ou une référence de révision, selon le service.

| Service | Opérations Python indicatives | Résultat |
| --- | --- | --- |
| Knowledge | list_concepts, get_concept, get_assertion, related, explain_source | Savoir, références et portée. |
| Capabilities | list_operations, describe_operation, check_requirements, invoke | Signature, modes, disponibilité et résultat typé d'une opération fine. |
| IO | import_document, inspect_modalities, export_document, get_asset | Représentation ou artefact + rapport de fidélité. |
| Analysis | analyze(scope, questions, context), explain(claim_id), compare_analyses | Claims, preuves et exécutions. |
| Composition | propose, complete, develop, transform, arrange, interpret | Propositions/patches versionnés, non appliqués par défaut. |
| Evaluation | evaluate, critique, compare_proposals, suggest_repairs | Profil multicritère, conflits et explications. |
| Session | create, get_revision, edit_intents, lock, unlock, fork, apply, history | État et décisions ; contrôle concurrent. |
| Corpus | list_available, statistics, discover, search_memory, adapt_solution | Provenance, agrégats et solutions abstraites. |
| Production | plan_render, render, analyze_signal, propose_mix_revision | Assets audio, mesures, patches et limites. |
| Execution | get_job, cancel_job, get_result | État de travail et résultats disponibles. |

Les opérations composées appellent les mêmes primitives que invoke ; les paramètres d'opération sont validés selon leur schéma (pas de dictionnaire opaque sans contrat). Les résultats volumineux sont paginables ou récupérables par référence. Il doit être possible de récupérer l'explication d'une seule décision sans transférer un rapport de toute l'œuvre. Les erreurs attendues de domaine sont des résultats explicites, distincts d'une exception technique.

### Contrat HTTP/JSON proposé (facultatif pour le moteur)

L'API réseau reprend les cas d'utilisation et leurs types, sous /v1. Les noms ci-dessous peuvent être affinés par le chantier propriétaire sans changer la sémantique :

| Méthode et route | Usage |
| --- | --- |
| GET /v1/capabilities | Découverte des opérations et modes disponibles. |
| GET /v1/knowledge/concepts/{id} | Concept, relations, provenance. |
| POST /v1/operations/{id}/invoke | Opération fine et portée explicitement typées. |
| POST /v1/documents/import | Import et rapport de fidélité. |
| POST /v1/analyses | Analyse locale/globale, immédiate ou job. |
| POST /v1/evaluations | Critique et comparaison selon intentions. |
| POST /v1/sessions | Créer un état de composition. |
| GET /v1/sessions/{id}/revisions/{revision} | Lire un snapshot. |
| POST /v1/sessions/{id}/edits | Modifier une intention, un verrou, une délégation ou le matériau (base_revision). |
| POST /v1/sessions/{id}/proposals | Proposer, compléter, transformer, arranger ou réviser. |
| POST /v1/sessions/{id}/proposals/{proposal}/apply | Accepter atomiquement une proposition ; base_revision obligatoire. |
| POST /v1/sessions/{id}/forks | Créer une variante isolée. |
| POST /v1/corpus/queries | Statistiques, découverte et recherche de mémoire. |
| POST /v1/renders | Demander une réalisation symbolique/sonore. |
| GET /v1/jobs/{id}, POST /v1/jobs/{id}/cancel | État, résultat ou annulation. |
| GET /v1/assets/{id} | Métadonnées ou contenu selon type et autorisation. |

Les identités sont opaques et stables. Le format JSON utilise une version de schéma, des unités explicites et des rationnels sérialisés sous forme de paires entières ou d'une chaîne canonique à préciser. Une version mineure ajoute des champs compatibles ; une version majeure incompatible requiert migration documentée. Le numéro de version API est distinct du numéro de version des connaissances ou d'un opérateur.

Exemple indicatif de demande de proposition :

```json
{
  "schema_version": 1,
  "base_revision": "rev-12",
  "operation": "complete",
  "scope": {"document_id": "doc-4", "span_id": "phrase-2"},
  "intent_ids": ["intent-cadence", "intent-style"],
  "budget": {"max_expansions": 2000, "max_proposals": 4},
  "seed": 42
}
```

Les nombres sont des exemples de paramètres client, pas des seuils obligatoires de performance ou de validation.

```json
{
  "schema_version": 1,
  "status": "partial",
  "base_revision": "rev-12",
  "proposals": [{
    "id": "proposal-a",
    "patch_ref": "patch-a",
    "feasibility": "unknown",
    "evaluation_ref": "evaluation-a",
    "affected_refs": ["phrase-2"],
    "explanation_refs": ["claim-15"]
  }],
  "conflicts": [],
  "unresolved": [{"code": "MISSING_VOICE_RANGE", "scope_ref": "phrase-2"}],
  "execution_ref": "run-93"
}
```

Ces objets illustrent un contrat cible et ne sont pas des sorties exécutées. Statuts de résultat : success, partial, blocked, no_solution_found, infeasible_proven, budget_exhausted, canceled, failed. Les statuts de faisabilité/épistémiques restent distincts du statut d'exécution. HTTP 400/422 pour contrat invalide, 404 pour identifiant inconnu, 409 pour concurrence de révision, 413 pour limite d'asset, 429 pour saturation, 500 pour erreur interne ; un résultat musical partiel ou une recherche sans solution n'est pas une panne HTTP. Une acceptation non faisable ou indéterminée au regard des contraintes strictes est refusée, avec détails.

Les jobs renvoient un ID et une représentation d'état (queued/running/terminal) ; 202 pour opération différée par le serveur, avec consultation du résultat. Prévoir annulation coopérative et conservation explicite des résultats partiels ; pas de promesse de tâche en arrière-plan dans le mode bibliothèque sans exécuteur. Pas de file distribuée requise au démarrage.

### UI et sécurité

Aucune UI propriétaire de cocomposition n'est requise. Le client reste responsable de l'édition, de l'écoute, du piano-roll, de la notation graphique et de l'affichage des explications. Le moteur fournit les objets éditables, les options, contraintes, conflits, références et artefacts nécessaires. Maintenir le site statique existant sans modification fonctionnelle imposée. Une intégration tierce ne doit pas accéder à la base interne pour réaliser un flux normal.

Pour une exposition HTTP : écoute locale par défaut tant que le déploiement n'est pas décidé ; authentification et autorisation par session/asset si multi-utilisateur, limites de taille, de temps et de mémoire, validation de formats, isolation des espaces de travail, pas de chemin arbitraire vers le serveur. Import XML sans entités externes, traitement des archives avec limites et protection de chemins, pas d'exécution de code de corpus, de macros ni de plugins non fiables. Secrets et fichiers privés hors rapports/artefacts publics. Les opérations déclarées n'acceptent pas de code Python fourni par le client. Une API distante non sécurisée ne doit pas être déployée publiquement.

### IO et fidélité

| Entrée/sortie | Cible et limites |
| --- | --- |
| MIDI SMF | Lecture existante, export des réalisations compatibles ; perte possible de graphie, accordage, voix, articulations, structure. |
| MusicXML | Étendre par besoins musicaux réels le lecteur restreint et l'export ; rapporter les éléments non supportés. |
| Humdrum, DCML, jazz, LilyPond | Préserver adaptateurs spécialisés ; déclarer les capacités propres à chaque format et ne pas promettre un aller-retour universel. |
| Texte/paroles/phonétique | Texte et langues explicites, segmentation et alignement versionnés ; distinguer texte brut, texte aligné et contexte interprété. |
| Audio PCM/WAV | Signal, échantillonnage, canaux, alignements, métadonnées et rendu avec limites ; MIDI et audio ne sont pas interchangeables. |
| AnaMu JSON | Format natif pour session, données musicales riches, plans, patch, preuves, provenance et révisions ; versionnement et migrations. |

Tout export annonce les informations perdues, approximées ou non représentables. Le format natif conserve les relations, intentions et preuves même quand l'export média ne les porte pas. Pas de garantie de reconstruction exacte d'une partition depuis l'audio. Les assets des tiers restent soumis à leurs droits.

## Risques & dettes

| Risque / dette | Conséquence | Mitigation et propriétaire |
| --- | --- | --- |
| Duplications des règles lors de la génération | Analyse et composition divergent. | C02/C06 : extraire les relations réutilisées, démontrer leur double usage dès le premier parcours. |
| Centralisation de engine.py/detectors.py | Couplage, conflits multi-agents, parcours indépendants non intégrés. | C01/C04/C09 : façade et adaptateurs, intégration incrémentale et maintien des anciens parcours. |
| Contrats P0 partiellement implémentés | Graphe décoratif, dépendances non opérationnelles. | C04 : exécuter une invalidation et révision interdomaines réelle ; pas de nouveau catalogue parallèle. |
| Explosion combinatoire ou boucles | Recherche lente ou non terminante. | C06 : budgets, pruning, empreintes, granularité, stratégies interchangeables, statut d'échec honnête. |
| Contrainte dure mal interprétée ou verrou perdu | Le client perd le contrôle créatif. | C03 : validation atomique des propriétés et portées, contrôle de concurrence, distinguer inconnu et satisfait. |
| Unification excessive des représentations | Perte de voix, graphie, rythme, modes, texte ou signal. | C01 : conserver provenance et projections, distinguer encodage et hypothèse ; pas de MIDI universel. |
| Biais tonal/occidental ou esthétique absolue | Conclusions erronées sur d'autres traditions. | Agents : cadres théoriques conditionnels, systèmes de hauteurs et contextes extensibles. |
| Matière académique incomplète | Compétences essentielles inconnues. | Chaque domaine : partir des sources réelles, traiter les lacunes essentielles, ne pas relancer les recherches closes sans preuve nouvelle. |
| D05–D12 non évalués et preuves localisées | Planification erronée, progrès artificiels. | Chaque chantier : lire mécanismes et preuves avant estimation, distinguer état non évalué et absent. |
| Catalogue Billboard ≠ corpus acquis ; droits | Statistiques trompeuses, publication non autorisée. | C07 : manifeste des actifs réels, accès privé explicite, agrégats traçables et contrôle de proximité aux sources. |
| Surapprentissage et fuite entre variantes | Régularités non généralisables, plagiat involontaire. | C07 : séparation par œuvre, comparaison externe, abstraction/transformations, alerte proximité, pas de copie. |
| Audio et voix de qualité variable | Rendu synthétique confondu avec écoute ou chant plausible. | C08 : renderer interchangeable, mesures et jugements distincts, limites phonétiques et instrumentales documentées. |
| Restriction actuelle sur suites de tests/CI | Régressions possibles et validation coûteuse. | Tous : parcours musicaux autorisés, preuves inspectées ; propriétaire seul autorise nouvelle stratégie de tests. |
| Documents d'ancienne phase | Agents bloquent la composition pourtant ouverte. | Planificateur : harmoniser les prescriptions selon goal.md, conserver autres règles. |
| Contrat API/stockage trop tôt figé | Abstractions lourdes avant validation musicale. | C09 : contrats par cas d'utilisation, versionnement, façade Python avant serveur, changements compatibles. |
| Sécurité des imports, sessions et assets | Fichiers privés exposés, coûts ou exécution indésirable. | C01/C09 : formats validés, isolation, limites et autorisations ; aucun déploiement public implicite. |

### Validation et objectifs non fonctionnels

La performance doit être observée par portée d'opération, nombre d'événements, taille de graphe, expansions, temps et mémoire ; établir les références sur des parcours existants puis convenir des budgets, sans inventer un SLA. D'abord : ne pas recomposer toute l'œuvre pour une question locale si les dépendances permettent une portée réduite ; cache par empreinte, sélection des tâches et annulation. Le comportement doit être reproductible sous entrées/versions/paramètres fixés dans les limites documentées.

La preuve de livraison est un parcours musical exécuté, résultats examinés, principales alternatives et contre-cas, intégration et limites. Se conformer à DEFINITION_OF_DONE : aucune nouvelle grille de quotas. Les workflows musicaux dédiés autorisés restent la voie d'exécution lorsque le connecteur GitHub est le seul accès ; déclencher un workflow n'est pas preuve de réussite, lire les résultats. Les suites de tests existantes restent hors périmètre. Enregistrer les résultats sous analysis/validation ou selon les conventions existantes, sans publier de fichier tiers privé. Pour la documentation seule, vérifier les liens, versions et contrats ; ne pas revendiquer une exécution du moteur.

## Découpage recommandé en chantiers (5-10, indépendants)

Dix chantiers au maximum, organisés par frontières de responsabilité plutôt que par séquence de phases. Le planificateur les décline en lots concrets après lecture du code et d'AVANCEMENT.md. Ce découpage conserve la couverture D01–D13 et ajoute le travail de création, empirique, production et API. Il ne clôt ni ne réouvre automatiquement les sujets existants. Chaque chantier peut livrer des capacités isolées sur contrats stables, puis les brancher sur les parcours composés ; les dépendances d'intégration sont explicites, non une interdiction de commencer en parallèle.

| Chantier | Périmètre / frontières | Premier lot vertical et résultat concret | Dépendances d'intégration / critères goal |
| --- | --- | --- | --- |
| 01 — Modèle musical et IO | D13, identités, coordonnées, représentations et adaptateurs. Propriétaire des contrats de document, span, alignement et import/export. | Importer une réalisation existante, conserver ses coordonnées, modifier un événement par ID, exporter une représentation avec rapport de pertes. | Contrats utilisés partout ; G01, G02, G09, G11. |
| 02 — Connaissances, graphe, agents et révision | D12 transversal + P0. Propriétaire des contrats de capacité, preuves, graphe de dépendances, agent et ordonnanceur. | Réexaminer effectivement une interprétation après changement d'un fait pertinent, exposer les routes manquantes et deux lectures non fusionnées ; brancher un agent de proposition. | 01 pour portées, 03–09 pour agents ; G01, G02, G07, G10. |
| 03 — Harmonie, hauteurs, mélodie et contrepoint | D01, D02, D09 ; primitives et agents des systèmes de hauteurs, harmonie et conduites mélodiques/polyphoniques. | Réutiliser H30 et évaluateurs contrapuntiques pour proposer, comparer et corriger des réalisations harmoniques/à voix multiples sur mélodie imposée. | Contrats 01/02 ; 07 pour boucle ; G01, G02, G05, G08. |
| 04 — Rythme, motifs, forme et développement | D03, D04, D05. Propriétaire des relations temporelles, transformations motiviques, hiérarchie et plans formels. | Développer une cellule selon contraintes de rythme/formes, analyser le résultat, proposer une révision du plan en réponse à une structure émergente. | Contrats 01/02 ; 03 et 07 pour intégration ; G01–G03, G08. |
| 05 — Orchestration, interprétation et geste | D06, D08. Instrumentation, textures, rôles, jeu, expression et plans de performance. | Arranger une phrase existante pour un effectif spécifié, détecter incompatibilités de tessiture/jeu, proposer un arrangement alternatif et plan d'interprétation. | 01, 02 ; 03/04 pour matériau, 09 pour rendu ; G05, G07, G08. |
| 06 — Voix, texte, prosodie et dramaturgie | D11 et relations textuelles pertinentes de D05/D10 ; propriétaires des contrats d'alignement vocal et de prosodie. | Aligner des syllabes sur une mélodie, critiquer accents/respiration dans un cadre donné et proposer une adaptation qui préserve les éléments verrouillés. | 01/02, 03/04 ; 05/09 pour réalisation ; G02, G05, G08. |
| 07 — Composition, contraintes et cocomposition | C03/C06 : état, verrous, patches, stratégies de recherche, évaluation et arbitrage de variantes. Ne code pas les règles musicales des autres chantiers. | État révisionné, demande d'intention, propositions par l'évaluateur et l'agent harmonique existants, acceptation atomique et révision respectant un verrou. | Contrats 01/02 et opérateurs 03 ; autres agents intégrables en continu ; G03–G05, G07, G10. |
| 08 — Corpus, styles, découverte et mémoire | D10 et composante empirique D12 ; provenance, actifs, statistiques, abstraction et réutilisation. | Exécuter un parcours sur corpus accessible : distributions avec dénominateur, régularité vérifiable, solution abstraite adaptée dans un passage neuf ; publier limites Billboard. | 01/02, capacités des domaines ; G06, G07, G10. |
| 09 — Acoustique, synthèse et production sonore | D07, C08 ; moteur de rendu, signal, timbre, effets, mixage, espace et rétroaction. | Rendre un arrangement avec paramètres explicites, mesurer une propriété pertinente, proposer une correction de mixage et comparer le résultat. | 01/02, plans 05/06 ; 07 pour révision ; G05, G08–G10. |
| 10 — API, intégration et livraison | Façade Python, HTTP optionnel, schémas, CLI compatible, orchestration applicative, jobs, sécurité et preuves intégrées. Pas de règles musicales privées. | Client externe minimal : découvrir, importer, analyser, demander des variantes, accepter/réviser, récupérer un résultat et ses explications ; brancher rendu dès disponibilité. | Tous par ports, premiers lots avec 01–03/07 ; G09, G11 et scénario intégrateur. |

### Propriété des interfaces et travail simultané

Chantiers 01, 02, 07 et 10 sont propriétaires des contrats partagés respectifs : modèle/IO, savoir/agents/raisonnement, état/recherche, application/API. Ils publient les signatures minimales à mesure qu'un premier besoin réel apparaît. Les autres agents peuvent avancer dès maintenant dans leurs modules actuels et écrire des adaptateurs locaux à ces contrats. Une évolution incompatible est coordonnée avant merge. Les fichiers partagés (registre, engine, CLI, avancement, schémas) sont modifiés en lots courts et vérifiés contre main ; ne pas refactoriser toute l'arborescence en parallèle. Les agents de domaine gardent leurs capacités et preuves, la façade intègre progressivement.

Pour chaque chantier, relire le périmètre musical existant, réutiliser les travaux clos, distinguer les lacunes essentielles des variantes secondaires. Les domaines non évalués doivent établir leur état à partir des capacités existantes. Le suivi doit conserver la traçabilité des anciens sujets D01–D13 lors du changement d'organisation, plutôt que repartir de zéro. Les sources et corpus restent lisibles par tous mais en lecture seule pour les agents du moteur. La mise à jour des prescriptions de phase est un premier lot documentaire du planificateur, pas une autorisation de changer la politique des tests.

### Jalons d'intégration (sans barrières de phase)

| Jalon | Démonstration concrète | Chantiers impliqués |
| --- | --- | --- |
| J1 — Première boucle commune | Sur une mélodie fixée, proposer plusieurs réalisations selon intention harmonique, les évaluer avec les opérateurs existants, préserver les verrous, accepter et réviser via façade Python. Expliquer une substitution non littérale. | 01/02/03/07/10 |
| J2 — Cohérence multi-échelle | Développer un motif selon plan et préférences, faire remonter une observation locale vers une proposition de changement formel ; montrer propagation et alternative non destructrice. | 02/03/04/07/10 |
| J3 — Arrangement, voix et réalisation | Arranger/interpréter un passage, parcours vocal/prosodique approprié, produire un résultat sonore et faire remonter une observation vers une correction symbolique ou audio. | 05/06/07/09/10 |
| J4 — Raisonnement empirique | Calculer des statistiques contextualisées sur des œuvres disponibles, confronter une régularité et adapter une solution mémoire dans une composition originale ; démontrer la provenance. | 08 + domaines |
| J5 — Parcours externe intégré | Le client indépendant pilote la totalité du scénario intégrateur G01–G11 applicable ; comparer variantes, réviser un état, exporter représentation et audio, exposer limites et capacités. | Tous |

Les jalons sont des intégrations cumulatives, réalisables en parallèle par morceaux. J1 ne bloque ni l'orchestration, ni la recherche sur corpus, ni l'acoustique. J5 n'atteste pas à lui seul toute la couverture musicale : chaque sujet essentiel conserve sa propre définition de clôture et ses preuves.

### Traçabilité des critères d'acceptation

| Goal | Contrats et preuves d'intégration à planifier |
| --- | --- |
| G01 | Opérateur commun, démonstration analyse/proposition/évaluation ; 03/04/07, J1. |
| G02 | Portées, coordonnées, routes et claims alternatifs ; 01/02 + domaines, J2. |
| G03 | Recherche descendante et ascendante, révision de décision supérieure ; 04/07, J2. |
| G04 | Sessions, patches, locks, conflits et choix client ; 07/10, J1 et J5. |
| G05 | Profil séparant contrainte, convention et transgression intentionnelle ; 03–07/09, J1–J3. |
| G06 | Données réellement accessibles, statistiques, découverte et solution abstraite ; 08, J4. |
| G07 | Graphe, échanges d'agents et réexamen interdomaines ; 02/07, J2/J3. |
| G08 | Couverture de tous les domaines, dont voix et production, et boucle de rendu ; 03–06/09, J3. |
| G09 | Façade utilisable indépendamment de l'UI, contrats fins/composés et IO ; 10, J5. |
| G10 | Aucun LLM obligatoire ; manifest, budgets et seed ; tous, J1–J5. |
| G11 | Migration traçable, anciennes capacités et preuves préservées, lots intégrés ; tous. |

Le premier chemin critique est un petit parcours bidirectionnel utilisant le moteur réel, avec verrou et évaluation, pas la construction d'une infrastructure générale. Le résultat de chaque lot est une capacité musicale intégrée ou un contrat technique effectivement utilisé par cette capacité. Le planificateur doit conserver les chantiers en mouvement, signaler les blocages réels et appliquer la définition de clôture existante sans ajouter de quotas ni de pourcentages spéculatifs.
