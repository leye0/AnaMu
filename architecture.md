# Architecture

> AnaMu — architecture cible et trajectoire de reprise, 14 décembre 2026.
> Références : [goal.md](goal.md), [état initial](summary_of_existing_project.md), [définition de clôture](DEFINITION_OF_DONE.md), [contrats de preuve](analysis/architecture/CONTRATS_PREUVES_ET_RAISONNEMENT.md).
> Ce document distingue l'existant constaté des décisions de conception et des capacités à réaliser. Aucun nouveau résultat musical ni état de complétude n'est attesté ici.

## Vue d'ensemble

### Finalité et périmètre

AnaMu devient un moteur de raisonnement musical bidirectionnel, autonome et pilotable par une API externe. Il reçoit des œuvres, des fragments, des intentions et des contraintes ; il produit des analyses, des propositions de réalisation, des critiques, des transformations, des révisions et, lorsque les ressources le permettent, des résultats sonores. La cocomposition interactive est le scénario directeur. La création déléguée d'une œuvre entière est un cas du même moteur, pas un produit séparé.

L'ensemble des connaissances musicales disponibles dans le dépôt est la matière à exploiter. L'objectif prioritaire couvre la musique occidentale savante et populaire, y compris les pratiques tonales, modales, chromatiques, jazz, post-tonales et expérimentales. Les traditions non occidentales et connaissances contextuelles déjà présentes conservent leurs cadres propres. Aucune obligation de réduire toute musique à des notes, accords, mesures ou fonctions tonales.

Le produit est le moteur et ses contrats ; le site pédagogique existant reste indépendant. Ni DAW, ni UI propriétaire, ni LLM obligatoire, ni service cloud ne constituent un préalable.

### Point de départ vérifié

Le moteur Python >= 3.11 est dans `analysis/anamu_analysis/` (distribution `anamu-analysis`, mido 1.3.3, extra audio NumPy). L'entrée `engine.analyse` orchestre compilation des connaissances, lecture MIDI, modalités complémentaires, registre de détecteurs, observations et rapport. `harmonic_intent.evaluate_harmonic_intent` réutilise les observations et les formules harmoniques pour évaluer des contraintes explicites ; ses statuts distinguent notamment substitution, blocage et absence de preuve. C'est un point d'ancrage pour la composition, pas encore un générateur.

La CLI `anamu-analyze` et les parcours spécialisés doivent être conservés. Le registre et les sources sous `analysis/knowledge/`, les fiches de cours, les exemples, les validations, le corpus opéra, le catalogue pop et les contrats existants sont des actifs à réutiliser. L'état des lieux de référence recense 219 concepts et 225 entrées sous le package au commit audité ; ces chiffres ne mesurent pas les compétences opérationnelles. Les domaines D05–D12 n'y sont pas évalués dans le suivi, ce qui ne signifie pas qu'ils sont vierges.

L'état initial décrit une restriction historique sur la composition. La décision explicite du propriétaire dans goal.md du 14 décembre la remplace : chaque capacité peut maintenant être développée dans les deux directions, avec production de réalisations originales nécessaire à son fonctionnement et à sa preuve. Le planificateur doit harmoniser AGENTS.md, analysis/AGENTS.md, README, OBJECTIVES, plan opérationnel et clauses de phase de DEFINITION_OF_DONE.md avec cette décision, sans supprimer les critères de qualité ni modifier les autorisations relatives aux suites de tests, à la CI ou aux ressources tierces. La présente PR ne modifie que l'architecture.

### Architecture logique

```mermaid
flowchart TB
    Client[Clients externes / CLI] --> API[API musicale versionnée]
    API --> Session[Sessions, intentions, révisions]
    API --> Ops[Opérations musicales fines]
    Session --> Planner[Coordinateur et recherche bornée]
    Planner --> Ops
    Ops --> Domain[Modules musicaux et agents spécialisés]
    Domain --> Core[Noyau de représentations, relations et évaluateurs]
    Core --> Graph[Graphe de connaissances et preuves]
    Core --> State[État musical multiscalaire]
    Domain --> Emp[Statistiques, découverte, mémoire]
    Emp --> Graph
    Sources[Sources académiques et corpus autorisés] --> Graph
    Sources --> Emp
    IO[Adaptateurs notation, MIDI, texte, audio] --> State
    State --> Render[Interprétation, synthèse et production]
    Render --> IO
    IO --> API
    Graph --> Planner
```

Les flèches représentent des collaborations logiques, pas des imports Python cycliques. Le noyau ne dépend ni du transport API, ni des agents, ni des clients, ni d'un moteur de rendu particulier. Les modules spécialisés dépendent du noyau et exposent des opérations au coordinateur. Les adaptateurs traduisent les entrées et sorties ; aucun format particulier ne définit à lui seul le modèle interne.

### Stratégie de reprise

Monolithe modulaire Python, exécutable localement, avec extensions internes par interfaces explicites. Pas de réécriture générale, pas de microservices par discipline, pas de base graphe obligatoire. Extraire les primitives communes seulement lorsqu'une capacité concrète le justifie. D'abord connecter les modules existants par des adaptateurs, puis déplacer les règles dupliquées là où elles peuvent être utilisées réellement dans les deux directions. Préserver leurs sorties historiques et leurs preuves au cours de la migration.

Un premier parcours traversant le système doit livrer une capacité musicale utile avant toute généralisation du framework : par exemple mélodie verrouillée, intention de cadence, propositions de conduite des voix, critique commune, choix et révision. Il doit s'appuyer sur les connaissances harmoniques et contrapuntiques déjà présentes. La couverture complète s'élargit ensuite par tranches verticales, sans attendre une clôture totale de l'analyse.

## Composants

Les noms de nouveaux sous-packages ci-dessous sont des frontières cibles, pas des chemins affirmés existants. Le planificateur peut ajuster leur implantation après inspection des modules, mais doit préserver leurs responsabilités et interfaces.

| Composant | Responsabilité / propriétaire | Reprise et évolution |
| --- | --- | --- |
| Référentiel et graphe (`knowledge`, `reasoning`) | Concepts, assertions, cadres, relations, conditions, preuves, dépendances | Étendre knowledge.py et les registres JSON existants ; indexer les relations réellement utilisées, sans second catalogue parallèle. |
| Modèle musical et IO (`model`, `io`) | Objets musicaux, identité, coordonnées, import/export, état multimodal | Adapter midi_io, notation, kern et autres lecteurs ; conserver graphie, événements et hypothèses de leurs rapports. |
| Modules de théorie (`domains`) | Analyse, contraintes, propositions, transformations et évaluations propres à une discipline | Réutiliser les modules existants ; ne déplacer que les primitives effectivement partagées ; conserver des adaptateurs pour les détecteurs. |
| Coordinateur (`reasoning`, `composition`) | Planification, dépendances, coopération, recherche, choix et révision | Faire évoluer l'orchestration de engine.py ; exploiter H30 et les évaluateurs de contrepoint comme premiers contrats opérationnels. |
| Corpus et mémoire (`empirical`) | Extraction, distributions, découverte, retrieval de solutions abstraites | Réutiliser corpus, représentations et opérations analytiques ; traitement hors ligne et snapshots versionnés. |
| Interprétation et production (`performance`, `rendering`) | Plan de performance, signal audio, synthèse, chaîne d'effets, mixage | Réutiliser analyses acoustiques/spectrales et preuves existantes ; ajouter des backends explicites, évaluables et remplaçables. |
| Façade produit (`api`) | Contrats Python publics, sessions, exécutions, sérialisation, erreurs, résultats | Adapter la CLI historique ; fournir accès direct aux opérations fines et parcours composés. Transport HTTP séparé. |
| Validation musicale | Parcours, preuves, examen, limites et continuité | Réutiliser analysis/examples, analysis/validation et workflows musicaux autorisés ; pas de nouvelle politique CI implicite. |

### Modules spécialisés et capacités attendues

Chaque module possède la responsabilité sémantique de ses connaissances ; il n'est pas propriétaire exclusif des objets musicaux qu'il examine. Il publie ses entrées nécessaires, opérations et sorties, et peut proposer des modifications à l'état commun, sans l'écrire directement. Les capacités existantes doivent être inventoriées au niveau du code et des preuves avant ajout d'un mécanisme.

| Domaine | Exemples d'observation / interprétation | Exemples d'action / critique |
| --- | --- | --- |
| Mélodie et harmonie | Tonalité candidate, degrés, fonctions, tensions, graphie, syntaxe, substitutions | Réaliser une intention harmonique, générer une ligne compatible, reharmoniser, résoudre des tensions et distinguer réalisations littérales et substituées. |
| Contrepoint et polyphonie | Identité des voix, mouvement, dissonance, indépendance, conventions d'école | Compléter des voix, produire imitations, transformer texture polyphonique, expliquer les écarts. |
| Motifs, rythme et métrique | Familles, invariants, accentuation, syncopes, groupements, polymétrie | Développer, varier, augmenter/diminuer, déplacer, redistribuer les accents, préserver un motif selon son identité déclarée. |
| Forme et hiérarchie | Phrases candidates, réductions concurrentes, fonction sectionnelle, trajectoires et attentes | Planifier, développer, raccourcir, étendre, réviser une structure et ses articulations. |
| Style, contexte, systèmes musicaux | Cadres, conventions, provenance, ambiguïtés historiques et culturelles | Choisir les conventions pertinentes, restreindre ou élargir un espace de recherche, signaler les transgressions et limites non calculables. |
| Arrangement et orchestration | Tessitures, rôles, doublures, densité, familles timbrales, texture | Distribuer voix et rôles, modifier instrumentation, équilibrer, vérifier faisabilité sous un profil explicite. |
| Voix, paroles et dramaturgie | Texte, syllabes, accent, phonétique, alignement, scène, relation mot/musique | Segmenter, placer syllabes et accents, produire ou transformer du matériau textuel selon langue et ressources, mettre en musique, adapter mélodie et phrasé. |
| Interprétation | Articulations, nuances, temporalité expressive, gestes, limites d'exécution | Établir un plan de performance, ajuster rubato, dynamique et articulation, contraindre la jouabilité. |
| Acoustique et production | Spectre, enveloppe, niveau, dynamique, résonance, spatialisation, masquage estimé | Choisir et transformer timbres, synthétiser, mixer, automatiser, appliquer des effets, évaluer les conséquences sonores mesurables. |

Le style et le contexte traversent tous les modules. Les connaissances historiques ne sont pas transformées artificiellement en générateurs. La mémoire et les attentes participent au raisonnement transversal : elles exposent des motifs, transitions, analogies et hypothèses contextualisés, et ne deviennent pas des règles universelles.

### Contrat d'une opération et d'un agent

Une opération est une unité musicale appelable, référencée par un identifiant stable, indépendante du mode de transport. Sa description annonce les versions, modalités, types de paramètres, routes de preuve et capacités disponibles. Elle peut publier une ou plusieurs fonctions :
- observer/interpréter un état et son contexte ;
- évaluer une relation, une contrainte ou une réalisation ;
- proposer des patchs candidats ; transformer du matériel ;
- estimer une borne ou un coût lorsque justifié.

Toutes les opérations n'ont pas les quatre fonctions. La génération n'est ni l'inversion automatique d'un détecteur ni une copie de ses règles. Une stratégie constructive peut exploiter les contraintes et opérateurs communs, puis être contrôlée par l'évaluateur existant.

Un agent algorithmique est une politique d'appel de ces opérations, pas un processus distant ni un LLM. Il reçoit une vue en lecture seule de la révision, une portée, un objectif, les hypothèses, contraintes et budgets. Il retourne des observations, propositions, objections, besoins d'information et références de preuve. Il n'écrit jamais de décision sur les autres domaines directement. Le coordinateur est le seul responsable de l'application des patchs et de la publication d'une révision.

Exemples de coopération : le module de forme requiert une articulation ; celui d'harmonie propose une cadence ; le contrepoint conteste un mouvement de voix ; l'orchestration détecte une tessiture impraticable ; le coordinateur compare les variantes ou remonte un conflit. Le module émetteur ne devient pas dépendant du code interne de ses pairs.

## Données / modèles

### Modèle canonique et compatibilité

Le modèle commun doit préserver plus d'information que le minimum MIDI, sans forcer toutes les sources à fournir des champs absents. Partir des événements et identités réellement présents ; ajouter des adaptateurs vers les nouveaux objets progressivement. Utiliser des types Python explicites, sérialisables en JSON documenté et versionné ; structures immuables à l'échelle d'une révision, patchs pour les modifications. Un objet inconnu ne reçoit pas une valeur par défaut qui constituerait une assertion musicale.

| Objet logique | Contenu et contraintes |
| --- | --- |
| Work / Realization / Revision | Identité stable de l'œuvre, réalisation concrète, version parent, ressources et empreintes ; séparer œuvre et variantes. |
| MusicalEvent | Note, silence, percussion, objet sonore ou autre événement typé ; identité, portée, contenu encodé, coordonnées, provenance. Pitch peut inclure hauteur écrite, hauteur sonore, tempérament ou fréquence ; classe de hauteur n'est qu'une projection pertinente pour certains systèmes. |
| MusicalStructure | Segment, motif, phrase, voix, partie, section, couche, rôle ; relations d'inclusion ou de recouvrement, interprétations concurrentes autorisées. |
| Score / Performance / Signal | Couches distinctes : écriture symbolique, plan d'interprétation, réalisation temporelle expressive, audio échantillonné et observations du signal. Liens d'alignement explicites et révisables. |
| Intent / Constraint / Preference | Portée, auteur, type, paramètres, cadre, priorité, poids si pertinent, statut ; séparer objectif, exigence stricte, convention et préférence. |
| Lock | Objet et champs verrouillés, ou portée et propriété précisément définies, révision de référence et propriétaire. Définit si déplacement, réécriture, suppression ou modification d'appartenance sont interdits. |
| KnowledgeConcept / Assertion / Relation | IDs pérennes existants, définitions, sources, cadres, conditions, exceptions, liens ; distinction entre fait, convention, observation et hypothèse. |
| Observation / EvidenceItem / Claim | Objet ou passage observé, route utilisée, appuis, objections, alternatives, conclusion maximale, incertitude et provenance. |
| Proposal / Patch / Evaluation | Révision de base, opérations de modification, préconditions, impacts, critères détaillés, preuves, conflits et statut. |
| Execution / Artifact | Identifiants des opérations, versions, paramètres, graines, entrées, résultats, limites, erreurs, fichiers ou références privées. |
| CorpusItem / EmpiricalFinding / MemoryPattern | Identité de l'œuvre et variantes, licences, caractéristiques observables, contexte, population, statistiques, incertitude, abstractions et restrictions de réutilisation. |

### Temps, hauteur et alignement

- Position écrite rationnelle en unités musicales déclarées (par exemple numérateur/dénominateur en noires), avec mesure, temps et voix quand connus. Intervalles temporels semi-ouverts [début, fin) dans le modèle nouveau ; adapter explicitement les conventions historiques, dont les ancres harmoniques existantes.
- Conserver les ticks et PPQ d'origine, tempo/mètre, offsets et transformations. Le temps de performance et le temps audio utilisent une unité déclarée (secondes ou échantillons avec sample rate) et une carte d'alignement ; aucune synchronisation implicite. Gérer les répétitions/variantes comme correspondances potentiellement multiples.
- Une identité de voix n'est pas un canal MIDI, ni une partie, ni une piste. La graphie, l'accordage, la transposition et les techniques instrumentales peuvent être inconnus ou conditionnels.
- Les analyses qui dépendent d'un tempérament ou d'un système de hauteur doivent l'annoncer. Des formats limités (MIDI, par exemple) peuvent perdre la graphie, la microtonalité, les paroles ou certains gestes ; chaque export signale ses pertes.
- Les rapports historiques restent consultables dans leur système de coordonnées. Ne pas modifier silencieusement la signification de leurs champs.

### Graphe dynamique : trois plans distincts

**Connaissances** : graphe versionné des concepts, assertions, sources, cadres et opérations, ancré dans analysis/knowledge et les contrats existants. Une relation conditionnelle ne devient pas un fait universel. Les routes de preuve any_of/all_of, leurs conclusions maximales et prérequis doivent être conservées.

**État d'une réalisation** : événements, intentions, structures, analyses, hypothèses, décisions, propositions et preuves localisées. Plusieurs lectures incompatibles peuvent coexister jusqu'à arbitrage ou rester ouvertes. Les observations originales sont immuables ; les conclusions deviennent périmées ou contestées et peuvent être remplacées dans une nouvelle révision.

**Dépendances opérationnelles** : entrées lues par opération, résultats produits, prérequis stricts, appuis facultatifs et déclencheurs de réexamen. Les relations musicales (précède, appartient, transforme), les prérequis pédagogiques et l'ordre de calcul ne doivent jamais être confondus. Enregistrer les dépendances à la granularité disponible : objet, propriété, portée, version de connaissance ou ensemble d'entrées. Un changement de tempo peut invalider des mesures audio sans invalider un intervalle écrit.

Les graphes conceptuel et interprétatif peuvent être cycliques. Une preuve retenue doit cependant reposer sur une observation ou source extérieure au cycle de justification ; les dépendances circulaires de calcul sont traitées dans des groupes de révision bornés. Ne pas compter deux fois un même appui accessible par deux routes.

Implémentation initiale : index en mémoire par identifiant et adjacence typée, stockage JSON versionné du référentiel ; persistance des sessions et index de corpus dans SQLite locale et fichiers d'artefacts sous un répertoire de travail configurable. SQLite n'est pas la nouvelle source de vérité des cours : elle contient états dérivés, transactions de révisions et index reconstruisibles. Un backend plus lourd ne sera envisagé que sur mesure réelle d'un besoin.

### Empirique et mémoire

Le corpus opéra et les exemples pédagogiques peuvent être exploités immédiatement selon les licences et les modalités réellement disponibles. Le catalogue Billboard (1 331 identités candidates dans l'audit) ne prouve pas la présence de 1 331 réalisations complètes. Les MIDI et paroles pop acquis ont été remis en paquet privé ; le pipeline doit accepter une racine de corpus autorisée, sans exiger de commit de ces fichiers. Une œuvre, une version et un fichier sont des entités distinctes.

Trois services séparés, utilisant les observations du même moteur :
1. **Statistiques** : fréquences, cooccurrences, transitions, distributions contextuelles (style, époque, section, métrique, instrumentation), couverture, dénominateurs, échantillons manquants et incertitudes. Préférer des modèles explicites ; comparaison aux autres corpus quand pertinent.
2. **Découverte** : motifs séquentiels, structures récurrentes, clustering ou règles d'association, confrontés à des références indépendantes si possible. Séparer exploration et confirmation, partitionner par œuvre/famille de variantes pour éviter les fuites, conserver hypothèses réfutées. Une découverte ne devient une assertion académique qu'après qualification et provenance.
3. **Mémoire musicale** : mémoriser une solution abstraite (contour, schéma rythmique, relation, geste, transformation, conditions et résultat). Recherche par caractéristiques et contexte, adaptation par transposition, variation, revoicing ou transformation appropriée ; réévaluation par le noyau. Prévoir détection de proximité avec les œuvres sources et éviter restitution non souhaitée de passages reconnaissables.

Le classement Billboard signale un succès populaire observé, non une qualité objective ni une causalité. Les scores empiriques sont optionnels et ne l'emportent jamais sur un verrou humain. Les statistiques et la mémoire doivent rester utilisables hors ligne après préparation des artefacts autorisés.

## Flux

### 1. Import et analyse

1. L'adaptateur lit les ressources autorisées, conserve leur empreinte, modalités et pertes, et construit une réalisation.
2. Le coordinateur identifie les routes de preuve pertinentes selon la question, le cadre, la portée et les modalités présentes. Les routes inaccessibles restent visibles.
3. Les opérations produisent des observations et des interprétations ; les agents rapprochent les lectures, y compris entre domaines.
4. La révision contient résultats, alternatives, obstacles et dépendances. Le client demande une analyse complète, une opération fine ou une explication locale.
5. Une nouvelle entrée (graphie fiable, texte, contexte, audio) invalide et réexamine les conclusions concernées ; la version antérieure reste accessible.

Migration de engine.analyse : conserver le rapport actuel en façade de compatibilité, extraire la construction d'une vue musicale et l'exécution d'opérations réutilisables, puis raccorder les parcours spécialisés. Ne pas forcer les modules à passer tous par MIDI ou par un fichier temporaire pour analyser une proposition interne. Une conversion transitoire est admissible si elle est exacte pour les propriétés évaluées et signale les pertes.

### 2. Cocomposition et résolution

Entrées : révision de départ, matériel fourni, intentions à plusieurs échelles, cadre, préférences, verrouillages, délégation explicite et budget de recherche.

Le coordinateur sélectionne des sous-problèmes et fait dialoguer les deux sens :
- Descendant : intention expressive et forme → objectifs de sections → fonctions, matériaux, orchestration et performances → candidats détaillés.
- Ascendant : cellule, motif, figure rythmique ou matériau sonore → possibilités de développement → structures et trajectoires candidates → proposition de modification des objectifs délégués.
- Évaluation continue : exécuter les mêmes relations et évaluateurs que sur des œuvres importées ; proposer des réparations localisées avant une régénération globale. Les choix humains restent immuables sauf modification explicite de l'appelant.

Algorithmes : construction par règles paramétrées, filtrage de domaines admissibles, backtracking borné ou faisceau de candidats, recherche locale, programmation dynamique lorsqu'une décomposition le permet, optimisation multiobjectif pour les interactions. Un solveur externe facultatif peut être intégré par adaptateur si un problème musical concret le justifie. Les problèmes non inversibles utilisent proposition puis évaluation, pas une inversion artificielle.

La faisabilité est évaluée avant le classement esthétique. Une contrainte stricte contredite ou non démontrée ne peut être marquée satisfaite ; distinguer violation, satisfaction prouvée, non applicable, inconnu, absence d'observation. Une préférence, une convention et une statistique restent des dimensions séparées de l'évaluation. Les poids éventuels sont explicites ; conserver des alternatives non dominées ou des compromis intelligibles. Aucune note absolue de qualité musicale par défaut.

Chaque candidat se présente sous forme d'un patch avec références d'objets, révision de base, justification, impacts et évaluations. Un candidat dont les contraintes strictes ne sont pas établies peut être exposé comme brouillon non validé, mais ne peut pas être appliqué comme réalisation conforme. Les contraintes incompatibles sont retournées avec un ensemble de conflits explicable et des options de relaxation ; seul le client autorise la relaxation d'une exigence stricte.

### 3. Coordination, convergence et invalidation

Le coordinateur maintient une file de travail d'opérations prêtes et un index des dépendances. Les changements sont propagés par invalidation des lecteurs affectés ; en cas d'incertitude sur la portée, réexaminer plus large plutôt que conserver une conclusion potentiellement périmée. Les modules peuvent émettre des objections et une demande de relecture, pas modifier silencieusement une décision.

```text
charger une révision et figer le snapshot des connaissances
construire les tâches pertinentes et les routes réalisables
tant que le budget le permet et qu'il existe du travail :
    sélectionner une tâche (ordre stable / priorité musicale explicite)
    produire observations, objections ou propositions
    enregistrer dépendances, preuves, limites et candidats
    réévaluer les candidats affectés par les nouvelles informations
    si une décision déléguée est retenue :
        vérifier le patch, les préconditions et les verrous
        actualiser l'état de travail et invalider les dépendances
    si un conflit exige une décision humaine : exposer le conflit
terminer : stable, partiel, bloqué, conflit, budget épuisé ou annulé
publier une révision atomique seulement si application autorisée
```

Convergence opérationnelle : empreinte des états et hypothèses significatifs, détection de répétition, nombre d'itérations et de candidats bornés par le budget, délai et annulation configurables. Un cycle peut être examiné jusqu'à stabilité ou arrêter avec ses hypothèses concurrentes et ses causes ; aucun résultat n'est garanti optimal. Ne pas confondre échec à trouver une solution dans un budget donné et preuve d'insatisfiabilité. Pour une preuve stricte d'insatisfiabilité, indiquer méthode et domaine fini/exhaustivité.

Une révision de travail peut être évaluée sans commit. L'acceptation d'un patch utilise un contrôle optimiste de révision, vérifie les verrouillages structurels, puis persiste état et dépendances dans une transaction. Si le client a modifié l'état entre-temps : conflit de révision ; rebaser explicitement et réévaluer, jamais appliquer implicitement une ancienne proposition.

### 4. Interprétation et production sonore

Le plan symbolique devient un plan de performance : tempo, timing, articulation, dynamique, intonation, gestes réalisables, attribution instrumentale ou vocale. Préserver la séparation entre intention et exécution. Le rendu est un graphe de signal explicite : sources/instruments → traitements de piste → bus, envois, effets → mix final ; paramètres et courbes d'automation versionnés et unités déclarées. Les dépendances de signal définissent un ordre calculable ; refuser les cycles sans mécanisme de délai/feedback explicite et borné.

Commencer par synthèse et traitement PCM hors ligne reproductibles (backend Python/NumPy et/ou synthétiseur local autorisé), réutiliser les ressources GM existantes seulement si leur licence et usage le permettent. Contrat backend : capacité, paramètres, sample rate, canaux, latence, version et limites. Des backends instrumentaux, banques de sons, synthèse vocale ou plugins pourront être branchés sans modifier les objets de théorie. Pas d'obligation de qualité studio, de temps réel, de VST ou de voix humaine réaliste comme préalable au premier parcours ; mais la cible finale comprend une production sonore effectivement manipulable et évaluable, pas seulement une exportation MIDI.

La chaîne vocale comprend contenu textuel, syllabes, phonèmes, accents, notes, durées et gestes. Les opérations de génération textuelle peuvent exploiter lexiques, grammaires, modèles statistiques ou recherche sous contraintes sans LLM obligatoire ; un texte humain peut être importé. La synthèse chantée relève d'un backend audio distinct, alimenté par ce plan. La diction, la qualité artistique et la jouabilité humaine ne sont pas certifiées par un signal synthétique.

Analyser le rendu (niveau, clipping, spectre, enveloppes, dynamique, estimations de masquage et autres mesures selon données) et réviser des décisions de performance, d'orchestration ou de mix. Distinguer mesure, proxy perceptif et jugement d'écoute. Les outils externes récupèrent stems, mix, plan de performance et rapport d'analyse selon capacités et droits.

### 5. Parcours intégrateur de référence

Un client importe une mélodie, verrouille ses événements et précise style, forme, harmonie et expression. AnaMu propose des sections, harmonisations, voix, instrumentation et un plan de performance. Il montre des alternatives, dont une variante rejetée pour conflit ou convention non satisfaite. Le client sélectionne une proposition ; AnaMu rend le passage, analyse le résultat, puis le client modifie une intention (par exemple tessiture instrumentale ou tension finale). Les dépendances entre harmonie, texture, forme et performance sont réévaluées ; une nouvelle réalisation préserve la mélodie ou signale l'incompatibilité. Le client récupère les deux révisions, leurs différences, représentations symboliques et sonores, et preuves. Un parcours vocal distinct montre texte, prosodie, mise en musique, chant rendu ou limite motivée, puis critique/révision.

Ce scénario doit être construit par livraisons cumulatives ; il ne démontre pas à lui seul la couverture de toutes les connaissances.

## Décisions structurantes

| ID | Décision retenue | Justification / conséquence |
| --- | --- | --- |
| A01 | Conserver Python et le package existant, monolithe modulaire | Continuité des capacités et preuves ; éviter les coûts de distribution et de migration. |
| A02 | Une seule sémantique musicale, plusieurs stratégies d'utilisation | Analyse, génération, correction, transformation et critique partagent relations, contraintes et évaluateurs. Une convention n'est pas nécessairement générative. |
| A03 | Modèle multimodal et révisions immuables | Respect des coordonnées, verrous, provenance et alternatives ; patchs transactionnels et auditabilité. |
| A04 | Graphe dynamique logique, index en mémoire ; SQLite locale pour états et index persistants | Besoin de relations et d'invalidation sans service obligatoire ; stockage remplaçable derrière des interfaces. |
| A05 | Agents déterministes par défaut, recherche bornée et graines explicites | Reproductibilité et maîtrise des conflits ; pas d'obligation LLM ni de promesse d'optimalité générale. |
| A06 | Évaluation multidimensionnelle et contrôle humain | Respect des intentions, conventions conditionnelles et incertitudes ; aucune modification silencieuse des verrous. |
| A07 | API Python publique d'abord, HTTP JSON versionné comme transport externe de référence | Usage local et intégration indépendante, sans framework dans le noyau. Un adaptateur HTTP léger suffit initialement ; framework à choisir à son implantation. |
| A08 | Traitement audio hors ligne d'abord, backend interchangeable | Validation effective de la production sonore, sans imposer moteur propriétaire, temps réel ou cloud. |
| A09 | Corpus empirique distinct de la théorie, snapshots privés et traçables | Biais, droits, reproductibilité ; pas de causalité ni copie d'œuvres présumée acceptable. |
| A10 | Migration incrémentale et preuves musicales proportionnées | Préserver les contrats historiques, faire avancer l'analyse et la composition ensemble, ne pas repousser les livraisons vers une phase future. |

Ces choix dérivent de goal.md. Les détails de solveurs, schémas physiques, dépendances tierces, qualité de rendu, volumes, latences et objectifs chiffrés ne sont pas imposés sans mesure ou besoin validé. La première implantation peut les affiner avec justification et sans réduire le périmètre final.

## Interfaces (API, UI, IO)

### API musicale publique

Le contrat logique est indépendant du transport. Les signatures et routes suivantes sont cibles, pas des fonctions existantes. Les opérations sont exposées directement en Python et via un adaptateur HTTP JSON sous /v1 ; la CLI réutilise la façade pour les nouveaux parcours, sans casser les anciennes commandes. Documenter les schémas JSON et produire une description OpenAPI pour le transport. Les médias volumineux sont transférés comme fichiers/flux, non encodés dans chaque rapport JSON.

| Fonction logique | Route indicative | Contrat |
| --- | --- | --- |
| capabilities / operations.list | GET /v1/operations | Identifiants, versions, modes, paramètres, modalités, limites, backends et prérequis. |
| knowledge.query / explain | POST /v1/knowledge/query | Concepts, assertions, cadres, relations, sources et conditions ; résultats paginés. |
| realizations.import | POST /v1/realizations | Import contrôlé et diagnostic de pertes ; identifiant de réalisation. |
| sessions.create / get | POST /v1/sessions ; GET /v1/sessions/{id} | État, références de ressources, révision et intentions. |
| revisions.get / diff | GET /v1/sessions/{id}/revisions/{rev} ; POST /v1/diffs | Snapshot, changements, dépendances et historique. |
| sessions.patch | PATCH /v1/sessions/{id} | Changement d'intentions, contraintes, locks ou matériau, avec base_revision et validation atomique. |
| operations.invoke | POST /v1/operations/{id}/invoke | Appel fin : observation, évaluation, transformation ou proposition selon capacités déclarées. |
| analyse / critique / compare | POST /v1/analyses ; POST /v1/evaluations | Parcours composés, résultats localisés, alternatives, conflits et limites. |
| compose / develop / arrange / perform / render | POST /v1/runs | Demande composée ou plan d'opérations ; retourne propositions ou exécution. |
| proposals.accept / reject | POST /v1/sessions/{id}/decisions | Sélection ou rejet, patch et vérification des verrous ; adoption explicite. |
| runs.get / cancel | GET /v1/runs/{id} ; POST /v1/runs/{id}/cancel | Suivi, budgets consommés, résultat complet ou partiel, annulation. |
| empirical.query / discover / memory.retrieve | POST /v1/empirical/query ; POST /v1/empirical/discover ; POST /v1/memory/query | Population, provenance, limites, patterns et propositions d'adaptation. |
| export / artifacts.get | POST /v1/exports ; GET /v1/artifacts/{id} | Format explicite, ressources disponibles, pertes et accès contrôlé. |

Une opération courte peut être synchrone ; les calculs longs sont représentés par un identifiant d'exécution consultable et annulable. Le moteur fonctionne également sans serveur, avec appels Python directs. Le serveur de référence peut commencer localement et mono-utilisateur ; aucun déploiement public n'est requis. Avant exposition réseau multi-utilisateur : isolation des sessions et répertoires, quotas, authentification et autorisations par ressource, contrôle des entrées et de l'accès aux corpus, stratégie de concurrence et gestion de secrets. Ne jamais accepter une chaîne de chemin arbitraire du client pour lire des fichiers du serveur.

### Exemple de requête de proposition

```json
{
  "session_id": "s-example",
  "base_revision": "r1",
  "operation": "harmonic.realize_intent",
  "scope": {"start": [0,1], "end": [8,1], "unit": "quarter_note"},
  "intents": [{"id": "i1", "kind": "harmonic_formula",
    "parameters": {"formula": "ii-V-I", "allow_substitution": false},
    "strength": "required"}],
  "locks": [{"target_ids": ["melody:n1","melody:n2"], "fields": ["pitch","position","duration"]}],
  "preferences": [{"kind": "voice_motion", "direction": "minimize"}],
  "budget": {"max_candidates": 128, "max_iterations": 32},
  "seed": 42
}
```

Les IDs, valeurs de budget et noms d'opération illustrent le contrat, sans prétendre correspondre aux identifiants exacts de harmonic_syntax.py ni fixer des quotas de projet. En pratique, la requête réutilise les IDs et paramètres publiés dans capabilities. L'adaptateur H30 traduit les coordonnées et préserve ses distinctions de résultat ; il ne transforme pas une substitution en réalisation littérale.

Réponse indicative :
```json
{
  "schema_version": "1.0",
  "run_id": "run-example",
  "base_revision": "r1",
  "status": "partial",
  "proposals": [{"id": "p1", "patch_ref": "patch:p1",
    "evaluation_ref": "evaluation:p1", "feasibility": "unknown",
    "unresolved_constraints": ["i1"], "affected_domains": ["harmony","counterpoint"]}],
  "explanations_ref": "report:example",
  "limits": ["Cadential evidence not yet established"],
  "reproducibility": {"seed": 42, "knowledge_fingerprint": "example-only"}
}
```

Une absence de preuve ne signifie ni faute musicale ni satisfaction. Les statuts de transport sont indépendants des statuts musicaux : erreur de schéma, ressource absente, révision obsolète, modalité manquante, conflit de contraintes, capacité non disponible et budget épuisé sont distingués. HTTP 409 pour concurrence de révision ; une analyse musicale avec conflit est un résultat structuré, non une panne de transport. Les erreurs fournissent code stable, message, localisation et remédiation possible. Les résultats reproductibles incluent versions, empreintes, choix et graines, sans révéler secrets ou chemins privés.

### UI et intégration

Aucune UI propriétaire à construire. Le site pédagogique existant reste inchangé. La richesse de l'API doit permettre à un éditeur de partition, un DAW, un outil de composition ou un script indépendant de contrôler chaque échelle et de construire sa propre interface de propositions, verrous, écoute et révision. Un client indépendant de démonstration (script, CLI ou appels HTTP documentés) constitue une preuve d'intégration ; il ne doit pas réimplémenter de règles musicales. Pas de dépendance obligatoire à un format ou client particulier.

### IO et formats

| Format | Stratégie |
| --- | --- |
| JSON canonique | Échanges structurés, révisions, intentions, claims, rapports, graphe et contrats versionnés. |
| MIDI SMF | Conserver lecture existante et profils explicites ; export de réalisations et performances compatibles avec limites déclarées. |
| MusicXML | Étendre le lecteur linéaire restreint selon besoins réels ; export symbolique avec graphie, voix, articulations et pertes explicites. |
| Humdrum kern, DCML TSV, grilles jazz, LilyPond restreint | Préserver les adaptateurs et parcours existants ; exposer leurs capacités réelles, pas de promesse générale de round-trip. |
| Texte / paroles | UTF-8 et données structurées de langue, syllabes, phonèmes et alignement ; distinguer texte source, variantes et texte généré. |
| Audio | PCM WAV en référence initiale, métadonnées d'échantillonnage et canaux ; mix/stems et mesures, formats supplémentaires selon backend. |
| Corpus et connaissances | Sources en lecture seule, manifestes et index dérivés, droits et identités de versions ; aucun fichier tiers privé dans une sortie publique non autorisée. |

Les importateurs doivent borner tailles, temps et ressources, refuser formats non pris en charge proprement et éviter toute exécution de code tiers. Les exports sont vérifiés quant à leurs propriétés musicales essentielles et pertes. L'API ne doit pas réclamer un MIDI lorsque l'objet à analyser est un signal, un texte, une convention historique ou une structure non notée.

## Risques & dettes

| Risque | Traitement et signal de réussite |
| --- | --- |
| Restrictions de phase historiques contradictoires | Harmoniser les documents de pilotage avant délégation des nouveaux lots ; préserver les autres règles. |
| Silos et registre de détecteurs central | Adaptateurs et opérations fines, un propriétaire par règle ; démontrer réutilisation réelle en analyse et composition. |
| Abstraction générale prématurée | Premier parcours musical utilisant le noyau existant ; refactoriser lorsque des besoins concrets se recoupent. |
| Couverture documentaire confondue avec maîtrise | Cartographier les apprentissages essentiels et capacités prouvées, notamment D05–D12 ; garder les cinq dimensions de couverture existantes. |
| Explosion combinatoire / oscillation | Budget, filtrage, recherche progressive, empreintes, objectifs et conflit explicite ; mesurer les coûts sur de vrais parcours avant objectifs chiffrés. |
| Invalidation incomplète | Dépendances versionnées et réexamen conservateur ; démontrer qu'une modification inter-domaines ne laisse pas d'anciennes conclusions actives. |
| Qualité esthétique arbitraire | Évaluation contextualisée, préférences et conventions séparées, explications, alternatives et limites perceptives. |
| Verrouillages contournés par changement indirect | Vérification structurale au commit, y compris suppression, déplacement, changement d'identité et effets d'une transformation ; pas de relaxation automatique. |
| Perte de graphie, voix ou synchronisation | Provenance des coordonnées et des alignements ; diagnostics et blocage des routes exigeant des informations absentes. |
| Ressources pop privées et biais | Manifestes séparés, droits, extraction contrôlée, partitions par œuvre, aucun contenu privé publié ; documenter les analyses réalisables avec les sources présentes. |
| Voix et production sous-représentées | Chantiers propres et preuves texte-musique, plan vocal, signal, rendu et révision ; ne pas remplacer par des simples étiquettes ou un timbre GM. |
| Dépendances de rendu et audio | Backends facultatifs, versions et licences, exécutions hors ligne ; expliciter limites et mesurer les sorties réelles. |
| Régression pendant reprise | Maintenir CLI, contrats, rapports et preuves existants ; exécutions musicales autorisées sur parcours appropriés, sans toucher aux suites de tests/CI sans accord distinct. |
| Conflits Git entre agents | Attribuer clairement les fichiers partagés, adapter les modules locaux, intégrer de petits lots utiles et synchroniser sur main ; aucun écrasement du travail parallèle. |

### Validation, preuve et suivi

Appliquer DEFINITION_OF_DONE.md à chaque capacité verticale : couverture du savoir essentiel, opération réelle, robustesse musicale déterminante, intégration, exécution et examen, traçabilité et livraison. Les clauses de phase doivent être mises en conformité avec goal.md, pas les exigences de preuve affaiblies.

Le rapport de validation conserve révision du moteur, empreintes, paramètres et entrées, résultat observé, contre-cas significatif, interprétation et limites. L'ancien rapport peut suffire si le contrat est toujours applicable et la preuve réutilisable ; ne pas rejouer indéfiniment des cas déjà concluants. Pour les nouveaux parcours compositionnels, créer les réalisations originales autorisées et les confronter au noyau ; vérifier également des œuvres ou exemples existants quand cela répond à une question de validité. Utiliser le vrai moteur via les workflows musicaux dédiés autorisés. Ne pas inventer de résultat, de quota, de score de réussite ou de validation humaine. Ne pas créer, modifier ou exécuter de suites de tests ni modifier la CI existante sans autorisation distincte.

Le suivi AVANCEMENT.md doit conserver les acquis historiques et leurs limites, mapper les sujets D01–D13 au nouveau découpage et afficher les résultats réellement restants. Pas de pourcentage global déduit des nombres de fichiers, concepts ou anciens sujets clos.

## Découpage recommandé en chantiers (5-10, indépendants)

Neuf chantiers, indépendants en responsabilité et en livraisons ; ils partagent des contrats, pas un calendrier séquentiel. Les dépendances indiquées sont des interfaces minimales nécessaires, non l'obligation d'attendre la clôture d'un autre chantier. Chaque agent commence par lire les modules pertinents, leurs preuves, les connaissances sources et le suivi, puis livre des tranches verticales sur main. Les chemins proposés doivent être affinés par le planificateur après inventaire du dépôt.

### C01 — Représentation, coordonnées et IO (D13)

**Possède** : modèle commun, identité des objets, adaptateurs, coordonnées, alignements, import/export, sérialisation de réalisation. Réutilise midi_io et les lecteurs de notation existants. Ne possède pas les règles de musique ni la logique de session.

**Premier lot** : transformer une réalisation MIDI/notation existante en vue musicale réutilisable, conserver graphie/coordonnées et signaler les pertes ; rendre cette vue disponible à une opération existante et à l'export. Puis étendre modèle de performance, objets sonores, texte et formats selon les besoins.

**Interface livrée** : lecture de snapshot, références stables, sélecteurs de portée, cartes d'alignement et patch structurel validable. C02 possède l'application transactionnelle des patchs, C09 leur représentation externe. **Clôture** : G02/G04/G08/G09/G11 pour les propriétés de représentation et d'IO ; continuité des lecteurs et compatibilité vérifiées.

### C02 — Graphe, raisonnement, orchestration et révision (D12, D13)

**Possède** : contrats d'opération, graphe de connaissances et preuves, dépendances dynamiques, planificateur, coordinateur, recherche générale, sessions internes, verrous et transactions. Réutilise knowledge.py, les contrats existants, engine.py et le registre de détecteurs ; coordonne leurs modifications. Ne possède pas les règles de théorie ni le transport HTTP.

**Premier lot** : enregistrer deux opérations réellement existantes, les exécuter sur une vue musicale, suivre leurs dépendances et les réexaminer après patch ; démontrer un verrou et un conflit. Puis intégrer agents, hypothèses concurrentes, recherche bornée, révision bidirectionnelle et mémoire d'état.

**Interface livrée** : Operation, Evidence/Claim, Proposal/Evaluation, contexte d'exécution, Run, Session/Revision et mécanisme d'invalidation. **Clôture** : G01/G03/G04/G05/G07/G10/G11 démontrés par parcours multi-domaines avec preuve et révision effective.

### C03 — Mélodie, harmonie, contrepoint et polyphonie (D01, D02)

**Possède** : connaissances et opérations harmoniques/mélodiques/contrapuntiques, conduite des voix, syntaxes tonales/chromatiques/jazz ; interactions avec systèmes modaux et post-tonals en coordination avec C04. Préserve les acquis H30 et les évaluateurs de contrepoint, sans recréer une théorie de génération.

**Premier lot** : réutiliser un évaluateur existant pour réaliser une intention de cadence autour d'une mélodie verrouillée, produire des variantes et expliquer le cas de substitution et les conflits de voix. Adapter une opération à C02 sans attendre le graphe complet.

**Interface livrée** : contraintes et paramètres musicaux, générateurs de candidats et évaluateurs partagés. **Clôture** : G01/G02/G03/G05/G11 pour les connaissances essentielles du domaine, avec preuves d'analyse et de réalisation/transformation.

### C04 — Motifs, rythme, forme, styles et systèmes musicaux (D03, D04, D05, D09, D10)

**Possède** : familles motiviques, transformations temporelles, métrique, structure et réduction, relations multi-échelles, cadres stylistiques/historiques, opérations post-tonales, modales et expérimentales relevant de ce périmètre. Les règles harmoniques restent C03 ; les connaissances transversales ne sont pas dupliquées.

**Premier lot** : développer un motif fourni par variation rythmique et transformation, organiser deux lectures de phrase ou de section, réviser une proposition descendante à partir d'une observation locale. Faire l'état des capacités D05/D09/D10 à partir du code et des preuves, sans assimiler non évalué à non commencé.

**Interface livrée** : transformations, plans formels, cadres et relations de structure avec alternatives et portée. **Clôture** : G01/G02/G03/G05/G07/G11 dans le domaine, incluant pluralité des cadres et conditions d'application.

### C05 — Arrangement, orchestration et interprétation (D06, D08)

**Possède** : rôles, instrumentation, tessiture, texture, techniques, équilibre symbolique, faisabilité, phrasé, geste et plan de performance. C07 possède le moteur de signal, C06 la prosodie et les paramètres vocaux.

**Premier lot** : arranger une réalisation existante, proposer plusieurs distributions, détecter une tessiture incompatible, générer un plan expressif temporel et restituer une performance MIDI en lien avec le modèle. Évaluer les acquis D06/D08.

**Interface livrée** : plans d'instrumentation et de performance, profils instrumentaux avec sources, contraintes de jouabilité et demandes de rendu. **Clôture** : G01/G05/G07/G08 pour orchestration/interprétation, preuve symbolique et son rendu quand pertinent.

### C06 — Voix, texte, prosodie et dramaturgie (D11)

**Possède** : représentation et analyse linguistique musicale, syllabation, phonétique, accents, relation texte-musique, dramaturgie, mise en musique et plans vocaux. C01 possède les objets communs, C07 les backends de synthèse.

**Premier lot** : exploiter une œuvre opéra et son texte effectivement alignable, distinguer alignements attestés et hypothèses, proposer une nouvelle mise en musique syllabique sous contraintes puis critiquer son accentuation. Étendre vers variations, création textuelle sous contraintes et chant rendu.

**Interface livrée** : segments de texte, syllabes et phonèmes reliés aux événements, intentions prosodiques et plans vocaux. **Clôture** : G01/G02/G05/G08/G11 dans le domaine, avec exemple vocal intégré et limites linguistiques ou perceptives explicites.

### C07 — Acoustique, perception et production sonore (D07 et domaine de production nouveau)

**Possède** : analyse PCM, acoustique, modèles perceptifs conditionnels, synthèse et rendu, graphe audio, effets, automation, mixage, spatialisation. Réutilise audio_relations et spectral_voicing ainsi que les sources correspondantes. Pas de DAW ni de plugins web obligatoires.

**Premier lot** : rendre une réalisation symbolique autorisée en audio, appliquer un traitement ou une automation, analyser le signal avant/après et montrer une révision concrète. Rendre accessibles les analyses existantes et leurs conditions, évaluer l'état de D07.

**Interface livrée** : paramètres de rendu versionnés, backend et capacités, piste/bus/effets, artefacts PCM et observations. **Clôture** : G05/G07/G08/G09 pour le parcours sonore, retour vers la composition/interprétation et limites perceptives ; backend vocal avec C06 selon les capacités.

### C08 — Corpus, statistiques, découverte et mémoire musicale (D12 empirique)

**Possède** : manifestes et préparation dérivée de corpus autorisés, extraction par opérations communes, statistiques, découvertes, mémoire de solutions abstraites, recherche et adaptation. Ne possède pas les sources privées ou le graphe académique ; C02 valide les relations intégrées.

**Premier lot** : établir la disponibilité réelle des entrées, exécuter une opération existante sur un ensemble pertinent, produire distribution contextualisée et limites, extraire une structure abstraite et la réutiliser sur une nouvelle réalisation. Puis développer découverte et qualification, corpus Billboard privé lorsque disponible.

**Interface livrée** : snapshots de corpus, requêtes empiriques, patterns avec provenance, retrieval et contraintes d'adaptation. **Clôture** : G06/G07/G10/G11 ; démontrer les trois services, les limites de corpus et non-assimilation du succès à une qualité absolue.

### C09 — API produit, compatibilité, intégration et preuves de bout en bout

**Possède** : façade Python, contrats publics et sérialisation externe, transport HTTP, documentation client, CLI de compatibilité, scénarios intégrateurs. Ne réimplémente pas le raisonnement, la persistance, les règles ou le rendu.

**Premier lot** : exposer une opération fine existante, une analyse et leurs résultats structurés à un client indépendant ; brancher sessions et propositions C02 dès que disponibles. Préserver le comportement de la CLI et construire progressivement le scénario intégrateur complet.

**Interface livrée** : API /v1, capabilities, erreurs, versions, parcours composés, gestion d'exécutions et artefacts. **Clôture** : G04/G08/G09/G10/G11 et scénario intégrateur du goal, avec accès aux opérations fines et révision humaine, parcours vocal et audio.

### Coordination et jalons cumulables

| Livraison | Capacité musicale vérifiable | Coopération principale |
| --- | --- | --- |
| J1 — Premier cycle bidirectionnel | Sur un passage concret : import, intention harmonique, mélodie verrouillée, propositions, évaluation et conflit, client indépendant | C01+C02+C03+C09 ; les autres chantiers avancent en parallèle sur leurs premiers lots. |
| J2 — Construction multiscalaire | Développement de motifs, forme, contraintes descendantes et révision ascendante, variantes et réexamens ciblés | C02+C03+C04+C09. |
| J3 — Réalisation instrumentale et vocale | Arrangement, interprétation, texte/prosodie et plans exportables ; diagnostic de jouabilité et de relation texte-musique | C01+C05+C06+C07+C09. |
| J4 — Empirique et production intégrée | Statistiques, découverte et mémoire opérationnelles ; rendu, mix, mesures et boucle de révision | C02+C07+C08+C09, avec les domaines concernés. |
| J5 — Scénario complet et couverture essentielle | Du motif et des intentions à la réalisation sonore révisable via API ; couverture G01–G11 et des connaissances essentielles par domaines | Tous ; clôtures séparées selon DEFINITION_OF_DONE. |

Les jalons sont des preuves d'intégration progressives, pas des portes de phase qui immobilisent d'autres capacités. Le planificateur doit transformer les premiers lots en tâches exécutables et suivre les manques essentiels. Les travaux proches de la clôture du plan historique peuvent se poursuivre s'ils contribuent à ces objectifs.

### Règles de partage des fichiers et dépendances

C01 publie le modèle musical minimal et les adaptateurs ; C02 publie le contrat d'opération et de révision ; C09 est responsable des contrats publics. Ces trois interfaces doivent être mises en place par évolution additive sur un cas musical réel, avec versions et adaptateurs, non par un long préalable documentaire. Les agents C03–C08 peuvent développer localement des opérations à partir des représentations existantes, puis les brancher dès que le contrat partagé pertinent est disponible. Ils ne doivent pas chacun créer leur propre modèle de session ou couche d'API.

C02 coordonne les écritures sur engine.py, detectors.py et registres de connaissances ; C09 coordonne la CLI et les contrats de transport ; C01 coordonne les schémas d'objets et adaptateurs communs. Chaque domaine conserve la propriété de son code et de ses preuves. Une évolution partagée passe par son propriétaire avec un cas d'usage et une migration compatible. Les interactions transversales passent par contrats, événements d'invalidation, observations et propositions, pas par imports des implémentations privées d'un autre agent.

Le planificateur harmonise les documents normatifs, attribue les sujets historiques et les fichiers partagés, et coordonne les merges GitHub incrémentaux sur main. Les fichiers de suivi ne remplacent pas les exécutions musicales. Les décisions d'architecture restent révisables sur preuve d'un besoin ; toute modification substantielle de stack, droits, CI ou périmètre requiert la justification ou l'autorisation appropriée.

### Traçabilité des critères du goal

| Critère | Responsabilité principale | Preuve attendue |
| --- | --- | --- |
| G01 | C02–C07 | Relation commune observée, utilisée pour proposer ou transformer, puis évaluée ; savoir non génératif conservé. |
| G02 | C01–C04, C06–C07 | Lecture multiscalaire avec preuves, alternatives, coordonnées et limites. |
| G03 | C02–C04 | Construction dans les deux sens et révision d'une décision supérieure à partir d'un constat local. |
| G04 | C01–C02, C09 | Client externe : matériau, verrouillage, proposition, adoption et révision explicite ou conflit. |
| G05 | C02–C07 | Contrainte stricte, convention, transgression justifiée et comparaison explicable. |
| G06 | C08 | Statistiques, découverte qualifiée et solution abstraite réutilisée, sources et biais identifiés. |
| G07 | C02, C03–C08 | Proposition, objection et invalidation transversale avec résolution ou conflit. |
| G08 | C03–C07, C09 | Capacités dans tous les domaines du goal, réalisation sonore analysée et corrigée ; parcours vocal. |
| G09 | C01, C02, C09 | API externe fine et composée, états, explications, exports symboliques et audio. |
| G10 | Tous, C02/C09 intégrateurs | Exécution sans LLM, paramètres, versions, preuves, graines et reproductibilité lorsque applicable. |
| G11 | Tous | Continuité des capacités et preuves existantes, intégration sur main, suivi et limites explicites. |
