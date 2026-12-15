# Architecture

> AnaMu — architecture cible et stratégie de reprise, 14 décembre 2026.
> Référence normative : [goal.md](goal.md), décision du propriétaire du 14 décembre 2026.
> État de départ : [summary_of_existing_project.md](summary_of_existing_project.md), audit au commit 19ac7d03416c8c29d334c6e6b7d8cc861dc87905.
> Statut : conception proposée pour le planificateur ; les interfaces et chemins cibles décrits ci-dessous ne sont pas déclarés implémentés.

## Vue d'ensemble

### Mission et architecture d'ensemble

AnaMu est un moteur d'intelligence musicale **bidirectionnel, algorithmique, symbolique et multiscalaire**, consommable par des applications tierces. Il doit comprendre une réalisation, en construire une autre sous intention, expliquer leurs relations, détecter les incompatibilités et modifier une réalisation sans perdre les décisions du compositeur. Le produit est l'API musicale, non un DAW ni un agent conversationnel.

L'architecture retenue est un **monolithe modulaire Python** avec noyau de connaissances partagé, graphe de dépendances explicites et agents algorithmiques spécialisés. Le découpage en processus n'est pas un découpage en domaines musicaux : les agents peuvent coopérer dans le même processus sur des instantanés immuables. Les tâches longues ou les rendus audio pourront être isolés dans des travailleurs, sans modifier les contrats musicaux.

~~~text
  Sources académiques       Exemples / corpus autorisés       Entrées du client
            |                          |                             |
            v                          v                             v
   Compilation / provenance    Analyse empirique           Adaptateurs multimodaux
            |                    et mémoire                          |
            v                          |                             v
     Graphe de savoir <----------------+                  État musical versionné
            |                                                        |
            +-----------> Noyau musical commun <--------------------+
                              |           ^
                    opérations, contraintes, évaluateurs
                              |           |
                        Graphe de travail / révision
                              |           ^
                    Ordonnanceur + agents spécialisés
                         /        |        \
                  analyser    proposer    critiquer/corriger
                         \        |        /
                        variantes + preuves + patches
                                  |
                       API Python / JSON / HTTP
                                  |
                        Client externe de cocomposition
                                  |
                        Exports symboliques et audio
~~~

Trois distinctions sont fondamentales :

- Le savoir académique et empirique est **versionné, général et conditionnel** ; l'état d'une composition est **particulier et révisable**. Une hypothèse de travail ne devient jamais une règle du savoir.
- Le noyau exprime les relations musicales et leurs critères ; les agents choisissent des stratégies pour les observer, les satisfaire ou les mettre à l'épreuve. L'analyse et la composition ne maintiennent pas deux copies de la théorie.
- Une partition, un plan musical, une performance et un signal sonore sont des objets reliés mais non interchangeables ; la perte d'information et l'incertitude sont des résultats normaux.

### Reprendre l'existant, pas le remplacer

Le dépôt comporte déjà un moteur Python >= 3.11, le package `anamu-analysis`, la CLI `anamu-analyze`, des mécanismes musicaux dans `analysis/anamu_analysis/`, une compilation de connaissances, des exemples et validations. Le site statique des cours reste indépendant. Les corpus et leurs conditions d'accès restent distincts.

La lecture ciblée de `engine.py`, `detectors.py`, `knowledge.py` et du contrat de raisonnement confirme une base substantielle mais centrée sur des parcours d'analyse : `analyse(path, profile, ...)` compile les connaissances, parse le MIDI, traite certaines entrées additionnelles, lance le registre de détecteurs et agrège les résultats. Certains parcours spécialisés sont accessibles séparément. La présence de modules ou de concepts n'est pas une preuve de couverture intégrée. Les paroles et le contexte fournis au parcours principal restent notamment distingués des modalités réellement interprétées.

| Existant | Destination / règle de migration |
|---|---|
| `knowledge.py`, `analysis/knowledge/` | Conserver compilation, sources, sens, identifiants et assertions ; ajouter une vue de consultation versionnée et liaisons vers opérations exécutables. |
| `engine.py`, `detectors.py`, `cli.py` | Maintenir leurs contrats publics ; encapsuler progressivement les parcours utiles dans les opérations communes, puis déléguer au nouvel orchestrateur lorsque la parité est démontrée. |
| `midi_io.py`, adaptateurs de partition/audio | Réutiliser les lecteurs et leurs avertissements ; projeter leurs résultats vers l'état partagé avec correspondance d'identités et pertes explicites. |
| `harmonic_intent.py`, `voice_leading.py`, `tonal_relations.py`, `contrapuntal_relations.py`, familles rythmiques et motiviques | Extraire seulement les primitives effectivement nécessaires et brancher proposition/évaluation sur elles ; ne pas recopier leurs règles. |
| `analysis/examples/`, `analysis/validation/` | Préserver les preuves existantes et leurs limites ; ajouter des parcours musicaux bidirectionnels ciblés. |
| `docs/`, `corpus/`, `site/` | Entrées en lecture seule pour le moteur ; aucune dépendance au site ni publication automatique des sources privées. |

La première tranche verticale doit aller de l'import d'un motif avec intention harmonique jusqu'à sa complétion, l'évaluation par les relations existantes, l'acceptation d'une variante et l'export. Ce parcours ne requiert ni la clôture de tous les anciens chantiers ni une nouvelle infrastructure. Les autres domaines progressent ensuite en parallèle sur les mêmes contrats.

### Frontières de portée

Le moteur peut produire des compositions originales sous délégation et traiter des choix créatifs. Il ne doit pas prétendre déduire l'intention d'un compositeur à partir de MIDI seul, ni certifier une qualité esthétique absolue. La musique occidentale savante et populaire est prioritaire, sans rendre obligatoires le tempérament égal, la tonalité fonctionnelle, la métrique régulière ou la notation occidentale pour toutes les données.

Une UI propriétaire, un LLM, un service cloud, un moteur de synthèse propriétaire et une base de données distribuée ne sont pas des prérequis.

## Composants

### Organisation cible du code

Les chemins suivants sont des frontières de responsabilité proposées dans le package existant ; les agents doivent vérifier les fichiers réellement présents avant toute création. Ne pas déplacer massivement les modules existants pour correspondre à ce dessin. Les nouvelles façades peuvent d'abord importer ces modules plats.

| Zone cible sous `analysis/anamu_analysis/` | Responsabilité | Dépendances autorisées |
|---|---|---|
| `core/` | Identités, unités, portées, événements, relations, intentions, contraintes, résultats, patches | Bibliothèque standard et types fondamentaux |
| `io/` | Adaptateurs import/export, correspondance des événements, rapports de perte | Core et lecteurs existants |
| `knowledge_runtime/` | Vue compilée du savoir, consultation, conditions, routes de preuve, registre des capacités | Core, compilateur existant |
| `domains/` | Façades de capacités musicales ; appels aux primitives existantes | Core, savoir et primitives musicales ; pas d'API transport |
| `reasoning/` | Graphe de travail, invalidation, ordonnanceur, recherche, résolution de conflits | Core, savoir, interfaces de capacités |
| `composition/` | Sessions, orchestration des propositions, sélection, application de patches, révision | Core, reasoning |
| `empirical/` | Corpus autorisés, features, statistiques, découverte, mémoire de solutions | Core, savoir, capacités de lecture/analyse |
| `sound/` | Performance rendue, synthèse, graphes DSP, analyse acoustique | Core, primitives audio ; adaptateurs backend |
| `api/` | Façade Python stable, sérialisation versionnée, service optionnel | Services applicatifs et contrats |
| `storage/` | Dépôt de sessions, snapshots, cache, artefacts et index locaux | Core ; aucune théorie musicale |

Les modules existants restent en place tant que leur migration n'apporte pas de valeur. Les dépendances entre domaines passent par les primitives ou leurs contrats, et non par des imports circulaires entre agents. Les zones nouvelles ne sont pas un prétexte pour créer des couches vides ; introduire une abstraction avec son premier usage concret.

### Noyau musical commun

Le noyau ne choisit pas une esthétique et ne contrôle pas la recherche. Il offre les représentations, opérations et évaluateurs communs : distances d'intervalles, relations entre voix, fonctions candidates, transformations motiviques, opérations rythmiques, réductions, modèles de timbre et autres primitives pertinentes.

Une capacité est identifiée par un ID stable, reliée aux concepts existants. Son descripteur déclare ses opérations disponibles, son domaine d'application, les entrées indispensables, les portées valides, ses effets possibles et ses limites. Les niveaux peuvent différer par opération : par exemple analyse supportée, proposition limitée, critique supportée, transformation non applicable. Il n'existe pas d'obligation d'implémenter une opération vide.

Contrat minimal illustratif en Python (types conceptuels à aligner sur les types présents) :

~~~python
class MusicalCapability(Protocol):
    def describe(self) -> CapabilityDescriptor: ...
    def evaluate(self, query: EvaluationQuery, ctx: Context) -> Evaluation: ...

class Observer(Protocol):
    def observe(self, query: ObservationQuery, ctx: Context) -> EvidenceSet: ...

class Proposer(Protocol):
    def propose(self, query: ProposalQuery, ctx: Context) -> Iterable[Candidate]: ...

class Transformer(Protocol):
    def transform(self, query: TransformationQuery, ctx: Context) -> Candidate: ...
~~~

Un évaluateur peut être réutilisé en analyse pour vérifier une hypothèse et en composition pour filtrer un candidat. Un proposeur peut utiliser une inversion directe, une construction constructive ou une recherche utilisant cet évaluateur. Quand la relation n'est pas inversible, il doit signaler le support borné plutôt que prétendre fournir un inverse. L'évaluation d'intention harmonique existante constitue un point d'ancrage concret.

Exemple : une relation de conduite des voix prend deux configurations identifiées, un contexte et une convention ; elle retourne mouvements, critères satisfaits, ambiguïtés et appuis. L'agent contrapuntique peut générer des positions de voix candidates puis appeler cette même relation. Un parallèle parfait peut être une observation, un conflit dans un exercice strict, ou un choix licite dans une texture parallèle explicitement recherchée.

### Graphe de savoir et graphe de travail

Le contrat existant [CONTRATS_PREUVES_ET_RAISONNEMENT.md](analysis/architecture/CONTRATS_PREUVES_ET_RAISONNEMENT.md) reste le fondement sémantique.

- **Graphe de savoir** : sens des concepts, assertions conditionnelles, exceptions, relations musicales, sources, voies ET/OU et références vers les capacités. Snapshot par version du savoir, interrogeable localement, commun aux sessions.
- **Graphe de travail** : objets musicaux, décisions, intentions, contraintes, observations, hypothèses, candidats, conflits, tâches et liens de provenance dans une session/révision. Il est enrichi au cours de l'analyse et de la création.
- **Index de dépendance opérationnelle** : projection du graphe de travail utilisée pour planifier les recalculs ; index par identifiant, portée et type d'entrée, distinct des liens musicaux et pédagogiques.

Les arêtes ont type, sens, portée et source. Exemples : `depends_on`, `supports`, `challenges`, `derived_from`, `alternative_to`, `revisits_on`, `part_of`, `transforms_into`. Les cycles musicaux et interprétatifs sont permis. Les conclusions retenues doivent avoir des appuis non circulaires et des révisions bornées. Les cycles de calcul sont regroupés en ensembles interdépendants traités itérativement ; une boucle sans convergence n'est pas un succès.

Implémentation initiale : structures Python et index d'adjacence, sérialisation JSON. Pas de Neo4j obligatoire. Une base graphe ne résoudrait ni la sémantique ni l'ordonnancement. L'accès au graphe passe par une interface de recherche et non par une technologie de stockage exposée aux domaines.

### Agents algorithmiques et ordonnanceur

Un agent est un composant de calcul spécialisé, **sans LLM nécessaire**, capable de lire un instantané, annoncer les capacités et entrées nécessaires, proposer une décision ou une objection et produire des résultats structurés. Il ne modifie jamais directement l'état commun.

| Famille d'agents | Proposition et examen |
|---|---|
| Intention, style, structure | Traduire une intention structurée en objectifs et sous-problèmes ; proposer plans et alternatives ; vérifier la pertinence des conventions. |
| Harmonie et contrepoint | Choisir trajectoires, positions, voix et résolutions ; évaluer les relations harmoniques et contrapuntiques existantes. |
| Motifs, rythme, forme | Générer transformations, cellules, développements, métriques, continuités et architectures hiérarchiques ; vérifier identité, variation et cohérence à plusieurs échelles. |
| Arrangement, voix et texte | Choisir distributions, tessitures, textures et alignements texte-musique ; confronter la faisabilité et les intentions expressives. |
| Interprétation | Proposer gestes encodables, phrasé, nuances, articulations, microtiming ; respecter notation et contraintes d'exécution. |
| Audio et production | Choisir et ajuster timbres, routage, traitements, automation ; évaluer mesures et limites perceptives du signal rendu. |
| Mémoire et critique transversale | Retrouver abstractions et précédents, comparer alternatives, détecter conflits, proposer révisions et signaler les limites d'évidence. |

Le critique transversal n'est pas un oracle : il agrège des évaluations justifiées, sollicite les agents pertinents et conserve les désaccords. L'autorité finale sur un choix créatif est le client ou la politique de délégation explicite de la session.

Contrat d'échange :

~~~text
Task(id, revision, operation, scope, inputs, prerequisites, budget)
AgentResult(task_id, revision, proposals[], observations[], claims[],
            objections[], dependencies[], missing_inputs[], metrics, status)
Proposal(id, base_revision, patch, intended_effects, explanation,
         evaluation, dependency_reads, affected_scope)
~~~

Un ordonnanceur sélectionne les tâches prêtes selon les dépendances, la portée modifiée et les objectifs du client. Il peut exécuter des tâches indépendantes en parallèle. Les résultats sont appliqués dans un ordre stable et réévalués si leur base est périmée. Une tâche longue peut être annulée ; elle ne valide pas une décision après annulation.

Stratégies de recherche à choisir selon le phénomène :

- Construction explicite ou transformation paramétrique pour les opérations dont la structure est connue.
- Propagation de contraintes, retour arrière, recherche à faisceau ou programmation dynamique pour les problèmes combinatoires ; solveur spécialisé optionnel si un besoin réel le justifie.
- Optimisation locale et recherche multiobjectif pour arbitrer des préférences ; échantillonnage contrôlé, modèles statistiques ou probabilistes pour varier les propositions.
- Analyse du candidat, réparation locale, puis réouverture des décisions amont non verrouillées si la solution locale ne suffit pas.

Chaque recherche est bornée par un budget d'expansions et/ou durée, profondeur et nombre de résultats demandés. Les limites sont configurables ; aucune cible chiffrée de performance n'est présumée. Une amélioration est comparée à la meilleure variante précédente ; détection de répétition d'états et arrêt sur stagnation. La recherche conserve les candidats partiels utiles mais ne les applique pas comme s'ils étaient valides.

### Mémoire, statistiques et découverte

Trois fonctions distinctes, toutes fondées sur les observations du même noyau :

1. **Statistiques** : features versionnées (p. ex. transition fonctionnelle contextualisée, distribution de longueurs, position d'entrée, texture), dénominateurs, couverture et groupes comparables.
2. **Découverte** : séquences fréquentes, motifs transformés, cooccurrences conditionnelles, regroupements ou anomalies ; hypothèses examinées sur d'autres œuvres et contre-cas, sans promotion automatique en convention.
3. **Mémoire de solutions** : abstraction d'un procédé (structure, rôle, paramètres, contraintes, contexte, contre-indications), recherche par compatibilité et similarité, adaptation via les capacités de transformation et d'évaluation.

Le pipeline doit pouvoir utiliser les œuvres pédagogiques et opératiques existantes même si le paquet Billboard n'est pas disponible. Le catalogue pop est un inventaire d'identités candidates, pas un dataset de chansons complètes. Les œuvres/versions/arrangements et leurs licences sont gérés séparément. Dédupliquer les variantes et éviter que des versions de la même œuvre contaminent des comparaisons sur données réservées.

La mémoire propose par exemple un schéma de tension et résolution compatible avec une intention, non une mélodie source recopiée. Conserver des références d'origine internes, des indicateurs de proximité et, lorsque pertinent, un mécanisme de rejet ou d'examen des ressemblances excessives (mélodie, rythme ou combinaison). Une distance de similarité n'est pas une garantie juridique. L'usage empirique demeure un signal contextuel parmi d'autres, non une règle universelle.

### Performance et production sonore

Distinguer le plan d'arrangement (qui joue quoi et pourquoi), les événements d'interprétation (comment et quand), le graphe de production (comment le signal est produit et traité), et le rendu (signal effectivement mesuré).

Une architecture initiale peut utiliser un backend de synthèse déterministe simple ou une banque de sons disponible avec licence adéquate, puis ajouter des backends spécialisés par interfaces. Le moteur peut produire un plan de mixage, des automations et un rendu hors temps réel ; le temps réel à faible latence n'est pas exigé.

Graphe DSP orienté : sources instrumentales/voix -> pistes -> traitements -> bus -> master. Ports typés audio/contrôle, fréquence d'échantillonnage, canaux, gains, unités, automation et compensation de latence déclarées. Rejeter les boucles de routage non prises en charge ; un feedback intentionnel doit être explicite et borné. Prévoir des primitives de gain, panoramique, filtrage, dynamique, délais/réverbération et analyse de niveau/spectre ; leur présence réelle et les autres techniques se déduisent du plan de couverture académique, pas du seul dessin.

Un backend vocal peut exploiter des événements de hauteur, durée, phonèmes et expression ; ne pas confondre voix synthétique approximative, articulation linguistique et interprétation chantée crédible. Un backend neuronal optionnel ou externe reste remplaçable ; le noyau d'intention, de prosodie et d'évaluation doit fonctionner sans lui. Les décisions d'écoute non établies sont signalées ; les métriques audio ne prouvent ni intelligibilité, ni équilibre perceptif, ni qualité artistique.

## Données / modèles

### Modèle musical commun

Utiliser des types Python simples, immuables lorsque possible, et des représentations JSON documentées aux frontières. Les types ci-dessous décrivent des responsabilités ; éviter de remplacer les structures existantes si un adaptateur suffit.

| Objet | Contenu et invariants |
|---|---|
| `Work / Realization` | Identité logique, version, sources, modalités, cadre, références aux représentations ; une œuvre peut avoir plusieurs réalisations. |
| `MusicalState` | Snapshot de session : événements, structures, intentions, contraintes, décisions, graphe, références d'artefacts ; révision immuable. |
| `NoteEvent` | Identité stable, onset/durée, hauteur, graphie facultative, voix déclarée ou hypothétique, attributs notation/performance, origine. Un unisson simultané peut contenir plusieurs événements. |
| `Pitch` | Hauteur symbolique, classe de hauteur et graphie si connues, système d'accordage, valeur fréquentielle/cents si pertinente ; pas d'enharmonie forcée. |
| `TimeMap` | Temps musical rationnel, coordonnées natives (ticks, mesure, échantillon), cartes de tempo/métrique et alignements ; incertitudes distinctes. |
| `Part / Voice / Layer` | Partie/instrument, voix musicale, piste/canal, rôle et relations d'appartenance ; ne jamais les identifier automatiquement les uns aux autres. |
| `Span / StructureNode` | Portée, membres, niveau hiérarchique, candidats de groupement et relations ; chevauchements et hiérarchies concurrentes possibles. |
| `Text / LyricAlignment` | Segments, langue, syllabes/phonèmes, accents, liens à notes et temps ; identité du texte, statut et droits. |
| `PerformanceEvent / Automation` | Réalisation temporelle, articulation, contrôles continus/discrets, paramètres typés et interpolation. |
| `SoundObject / AudioArtifact` | Intervalles en secondes/échantillons, signal/rendu identifié, canaux, fréquence, paramètres et liens aux événements lorsque justifiés. |
| `Relation / Transform` | Participants, type, paramètres, domaine, préconditions, résultats et identités dérivées ; comparaison paramétrique partagée. |
| `EvidenceItem / AnalysisClaim` | Faits ou conclusions distincts, provenance, appuis, objections, contexte, portée, alternative et statut épistémique. |
| `Intent / Constraint / Preference / Lock` | Ce que le client souhaite, impose, privilégie ou protège, avec portée et justification ; aucune conversion implicite entre catégories. |
| `Decision / Candidate / Patch` | Choix, variante, différence entre révisions, effet recherché, évaluations et dépendances. |
| `CorpusItem / Feature / Pattern / MemorySolution` | Œuvre et version, disponibilité, droits, observations et abstractions versionnées ; pas de confusion entre découverte et théorie établie. |

Coordonnées : adopter le temps musical rationnel (fraction de noire ou unité déclarée) pour les opérations symboliques ; conserver ticks PPQ natifs, tempo et positions métriques. Les intervalles sont demi-ouverts [début, fin) lorsqu'ils représentent une durée, avec convention explicite pour les attaques ponctuelles. Les secondes et échantillons sont des coordonnées d'exécution distinctes. La conversion qui quantifie doit rendre son erreur et sa résolution. Les systèmes non métriques et non tempérés ne doivent pas être forcés à des mesures et classes MIDI.

Identité : réutiliser les IDs stables existants, ajouter un namespace pour les nouvelles entités. Une édition conserve l'identité logique d'une note modifiée ; une dérivation ou scission crée des identités reliées à l'original. Les offsets ne servent pas d'IDs globaux. Les révisions, versions de connaissance et empreintes d'entrée sont conservées séparément.

### Intention, contraintes, verrouillages et évaluation

Une intention est structurée et peut être globale, locale ou hiérarchique. Exemples : climat, trajectoire de tension, style, fonction d'une section, relation motivique, densité, harmonie, prosodie, couleur sonore. Pour les notions non réductibles à un critère observable, conserver le libellé et les interprétations opérationnelles acceptées ; ne pas fabriquer une fonction de score.

~~~json
{
  "id": "intent:cadence-1",
  "scope": {"structure_id": "section:A"},
  "concept_id": "example:functional-cadence",
  "parameters": {"target": "I", "allow_substitution": false},
  "origin": "user",
  "interpretation": "literal",
  "priority": "required"
}
~~~

Cet ID de concept est illustratif ; le code doit employer les IDs réels du registre.

- **Contrainte stricte** : propriété exigée par le client, les invariants structurels ou une limite matérielle applicable. Une violation empêche l'acceptation normale ; une inconnue essentielle doit être signalée et ne constitue pas une satisfaction.
- **Convention contextuelle** : savoir applicable selon style, pratique et niveau ; une transgression peut être justifiée, sans modifier la règle ni transformer un écart en conformité littérale.
- **Préférence** : objectif souple, avec ordre ou poids explicite, jamais assimilé à une interdiction.
- **Verrouillage** : protection de champs identifiés ou de la structure d'une portée. Distinguer valeurs, positions, appartenance, et interdiction éventuelle d'insérer/supprimer dans la portée. Par défaut, verrouiller des notes empêche leurs changements et suppressions, pas toute insertion autour d'elles ; le client peut verrouiller la portée entière.

Ordre d'arbitrage : invariants de données et verrouillages, contraintes strictes, objectifs explicites, conventions applicables, préférences et signaux empiriques. Un choix humain explicite peut modifier une préférence ou la portée d'une convention, mais pas effacer silencieusement une contrainte ni une preuve. Toute modification d'un verrou passe par une commande distincte.

L'évaluation retourne un vecteur de dimensions, des états `satisfied / violated / unknown / not_applicable` et les preuves, plutôt qu'une note esthétique globale. Les contraintes strictes filtrent avant tout classement. Les autres dimensions peuvent être comparées par dominance de Pareto ou une politique d'arbitrage explicite et versionnée. Des scores normalisés n'ont de sens que pour les critères calibrés ; conserver leur unité et leur dénominateur. Une alternative moins conventionnelle peut être préférée si elle réalise mieux une intention.

Un conflit comporte les contraintes ou lectures concernées, les portées, les preuves, les éléments verrouillés, les candidats de réparation et le statut de résolution. Un ensemble conflictuel identifié n'est pas nécessairement minimal ni preuve d'insatisfiabilité globale : distinguer `conflict_detected`, `unsatisfiable_proven` si le solveur le prouve, et `search_exhausted` ou `budget_exceeded` sinon.

### Graphe de provenance et persistance

Conserver les statuts épistémiques du contrat existant : observation encodée/dérivée, fait documenté, convention, hypothèse, interprétation, jugement perceptif, question ouverte. Les voies de preuve alternatives ET/OU conservent leurs conclusions maximales et leurs entrées manquantes.

Une décision dérivée référence les lectures exactes : révision, portée, opération et version, paramètres, provenance du savoir et des artefacts, ainsi que graine de recherche si pertinente. Les résultats rejetés gardent leur statut sans devenir des faits de l'œuvre. Le stockage de la session conserve l'état accepté et son journal de révisions ; le client peut récupérer et comparer des snapshots.

Choix de stockage initial :
- Sources et connaissances : fichiers versionnés dans le dépôt, snapshot compilé/cache par empreinte ; jamais de modification des fiches lors d'une session.
- Sessions et artefacts : implémentation mémoire et stockage local de JSON/artefacts adressés par empreinte. Pour persistance transactionnelle et requêtes locales, SQLite (stdlib) derrière une interface de dépôt. Les blobs audio restent dans un magasin de fichiers, pas dans les réponses JSON.
- Corpus et statistiques : manifestes et tables indexées localement ; SQLite et exports JSON/CSV selon taille. Aucun corpus tiers privé dans Git ou dans les artefacts publics.
- Caches dérivés : clé composée de version d'opération, révision/empreinte des entrées effectivement lues, paramètres, contexte et version du savoir ; ne pas réutiliser un résultat si un élément de cette clé change.

Le journal peut enregistrer les patches avec snapshots périodiques sans adopter un système distribué d'event sourcing. Toute acceptation est atomique et conditionnée par `base_revision`. Les jobs ou calculs provisoires ne changent pas le snapshot accepté. Versionner les schémas et prévoir migrations explicites, avec round-trip et signalement des champs non supportés.

## Flux

### 1. Analyse d'une réalisation existante

1. L'appelant importe le MIDI, la partition, les paroles, le contexte ou le signal pertinents, avec profils et métadonnées déclarés. Les adaptateurs rendent disponibilité et fidélité par modalité.
2. Le système crée une représentation musicale et un graphe de travail ; les événements sources gardent leur identité. Les voies de preuve déterminent ce qui est prêt ou bloqué.
3. Les observateurs réutilisent les mécanismes existants ; les interprètes confrontent les observations à des connaissances conditionnelles. Les alternatives incompatibles restent distinguées.
4. Les agents relient les niveaux (p. ex. articulation locale et fonction de phrase) et relancent seulement les dépendances nécessaires ; les limites restent visibles.
5. La façade restitue un rapport local ou global, les conclusions avec appuis, les hypothèses concurrentes, l'état des capacités et les opérations manquantes. Le rapport historique de `analyse` reste disponible.

Une route analytique qui ne traite que des notes MIDI ne peut pas prétendre établir graphie, voix ou prosodie. Une preuve absente n'est pas une observation négative.

### 2. Cocomposition : proposition et révision

~~~text
client: import motif -> create session -> set intentions -> lock melody
engine: validate context -> select ready capabilities
        top-down: structure, tonal trajectory, texture roles
        bottom-up: motif extensions, local voice/metric possibilities
        combine candidates -> analyze -> evaluate -> objections
        repair locally or revisit unlocked upstream decision
        return ranked/diverse alternatives, conflicts and proofs
client: inspect -> accept candidate against base revision
engine: atomic patch -> invalidate affected derivations -> new revision
client: update intention -> ask revise -> repeat
~~~

La recherche peut fonctionner sur une portée partielle et conserver des trous explicitement délégués. Elle ne doit pas appeler « complet » un fragment sans les entrées essentielles à son intention. Les opérations fines (transposer, harmoniser, compléter une voix, varier une cellule) ne nécessitent pas une session persistante si elles sont pures ; les parcours composés en bénéficient.

Les alternatives sont évaluées par les mêmes relations que l'analyse. Les agents ne refont pas tout un morceau lorsqu'une petite modification suffit ; en revanche une modification structurante peut légitimement toucher toute l'œuvre. Le client choisit le niveau de délégation et la politique de préservation.

### 3. Invalidation et convergence

Lors d'une édition acceptée :
1. Vérifier que le patch cible la révision courante et respecte verrous, types, références et contraintes strictes applicables.
2. Calculer le delta exact des entités, attributs et portées, plus les dépendances contextuelles (par ex. tonalité de section, carte de tempo).
3. Marquer les observations, assertions, décisions dérivées et caches affectés comme périmés ; conserver l'historique.
4. Enfiler les tâches prêtes, propager les sorties modifiées à leurs lecteurs, regrouper les cycles de révision.
5. Arrêter sur stabilité du résultat pertinent, budget, annulation ou conflit. Retourner les résultats valides et les dépendances non résolues.

Une modification de tempo invalide les conversions vers secondes et les placements audio dépendants ; elle n'invalide pas forcément la suite d'intervalles symboliques. Une réinterprétation de voix peut invalider une lecture contrapuntique et une lecture de cadence même si les notes sont inchangées. Les dépendances de lecture et de portée, pas seulement les noms de modules, déterminent ces conséquences.

Pour une itération d'agents, travailler sur un état candidat isolé, vérifier les contraintes strictes, comparer les préférences puis retenir/brancher/réparer. Conserver une empreinte des états visités ; pour deux états équivalents, ne pas répéter inutilement le travail. Si aucune réparation compatible n'est trouvée, conserver la dernière révision valide et expliquer la limite. Aucun agent ne peut s'attribuer une priorité universelle ; une décision amont n'est rouverte que si les dépendances et la politique de délégation le permettent.

### 4. Corpus vers savoir opérationnel

`manifest -> vérification des droits/disponibilités -> import -> capacités d'analyse -> features -> statistiques/discovery -> hypothèse -> confrontation -> solution abstraite ou assertion revue`.

La version des features et du moteur doit accompagner toute statistique. Publier les effectifs réellement disponibles, les échecs de parsing et les biais de sélection (popularité, époque, transcription, arrangement, disponibilité). Les résultats exploratoires peuvent informer un candidat avec ce statut, mais ne modifient pas le savoir académique. Un motif réutilisable doit pouvoir être instancié puis évalué dans un contexte distinct, sans dépendre du fichier source lors de son exécution.

### 5. De l'intention au son et retour

À partir d'un état musical accepté, produire un arrangement, une performance et un graphe de rendu versionnés ; rendre hors ligne avec paramètres et backend enregistrés. Analyser le signal (niveaux, spectre, enveloppe, événements temporels selon les capacités) et comparer aux intentions opérationnalisées. Une objection audio peut demander une correction du mixage, du timbre, de l'orchestration, ou une révision en amont : suivre les dépendances, préserver les verrous, proposer un patch au bon niveau et rendre de nouveau. Si le backend ne permet pas une réalisation fidèle, le rapport distingue proposition, proxy et rendu réel.

### 6. Parcours intégrateur de référence

Une application tierce importe une mélodie, la verrouille, demande une harmonisation et une forme compatibles avec des intentions, puis un développement et un arrangement. AnaMu fournit des variantes avec critères et preuves ; le client en accepte une. Le moteur propose phrasé et production, exporte partition/MIDI et un rendu audio, puis le réexamine. Le client modifie une intention locale ; la révision conserve la mélodie, et le moteur expose les conflits ou modifie seulement les décisions déléguées. Une variante de ce parcours incorpore texte et voix chantée, et une autre exploite une abstraction issue du corpus.

Les premières livraisons peuvent ne couvrir qu'un sous-parcours. Ne pas assimiler une démonstration intégratrice à la couverture exhaustive de chaque domaine.

## Décisions structurantes

| ID | Décision | Motivation / conséquences |
|---|---|---|
| ADR-01 | Python existant >= 3.11 ; monolithe modulaire | Réutiliser les centaines de mécanismes et preuves existants ; éviter réécriture ou synchronisation distribuée. |
| ADR-02 | Une relation musicale, plusieurs usages | Analyse, génération et critique partagent les évaluateurs, conditions et transformations. La stratégie de recherche reste distincte. |
| ADR-03 | Livraison bidirectionnelle incrémentale | Le goal du 14 décembre remplace l'ancien séquencement. Dès qu'une capacité est utilisable dans les deux sens, intégrer les deux parcours et les confronter. |
| ADR-04 | Modèle hybride et coordonnées explicites | Notes, structures, performances, audio, texte et contexte sont reliés sans équivalence abusive ; rationalité symbolique, native et audio distinctes. |
| ADR-05 | Graphe de savoir + graphe de session + index de dépendance | Éviter de mélanger taxonomie, causalité, planification et conclusions ; commencer sans base graphe externe. |
| ADR-06 | Agents déterministes ou stochastiques contrôlés, patches et snapshots | Pas de LLM obligatoire ni d'écritures concurrentes implicites ; coopération inspectable et reproductibilité conditionnelle. |
| ADR-07 | Contraintes et évaluations multiobjectifs | Préserver intention et verrouillages ; pas de score musical universel ni de confusion entre convention et vérité. |
| ADR-08 | Contrat Python primaire et API HTTP/JSON versionnée optionnelle | Interopérabilité externe sans faire dépendre le noyau d'un transport. Service léger FastAPI recommandé comme adaptateur optionnel, non dépendance obligatoire du package. |
| ADR-09 | Persistance locale et artefacts séparés | JSON/SQLite derrière ports ; aucun service cloud obligatoire, blobs et droits gérés explicitement. |
| ADR-10 | Empirisme traçable, pas de copie ni causalité présumée | Corpus Billboard comme observation contextualisée, mémoire abstraite ; connaissances apprises distinctes des conventions académiques. |
| ADR-11 | Backends de rendu interchangeables | Rendu réel et analyse de signal séparés du plan de production ; préserver autonomie du noyau et signaler les limites du backend. |
| ADR-12 | Compatibilité par migration verticale | Conserver CLI, rapports, preuves et IDs ; ne retirer un parcours qu'après remplacement démontré ou décision explicite. |

Ces choix fixent les frontières et la direction. Ils n'imposent pas une bibliothèque de solveur, de graphes, de synthèse, de NLP ou d'optimisation sans besoin démontré. L'intégration de dépendances supplémentaires doit tenir compte du coût, de la licence, du fonctionnement hors ligne, de la reproductibilité et du maintien. FastAPI est un choix d'architecture proposé, non une dépendance déjà installée ; son introduction effective appartient au chantier API.

### Politique de migration et de validation

Le planificateur doit d'abord harmoniser les documents opérationnels qui contredisent la décision de phase : `AGENTS.md`, `analysis/AGENTS.md`, `README.md`, `analysis/README.md`, `docs/OBJECTIVES.md`, le plan d'analyse et les passages pertinents de `DEFINITION_OF_DONE.md`. Cette harmonisation doit modifier le séquencement et les références de phase, **pas supprimer les critères de preuve ni les protections existantes**. Le goal autorise explicitement la composition incrémentale ; il ne donne pas l'autorisation de modifier ou exécuter les suites de tests ou la CI existantes. Les modalités de validation musicale autorisées restent applicables ; adapter leur libellé au parcours bidirectionnel sans élargir d'autres autorisations par implication.

Le présent document ne modifie pas ces fichiers. Le planificateur doit rendre cette harmonisation explicite au début du plan afin d'éviter des instructions contradictoires aux agents. Le répertoire `analysis/` reste le périmètre du code du moteur, malgré son nom historique. Le site et les sources ne sont pas des dépendances modifiables par les agents du moteur.

Pour chaque lot : identifier le savoir essentiel et les conditions, réutiliser les primitives, rendre l'opération accessible dans le noyau et les parcours pertinents, exécuter le vrai moteur sur un cas musical discriminant, examiner la sortie et les limites, mettre à jour le suivi. Les compositions originales nécessaires à la validation sont autorisées par goal.md. Ne pas imposer de quota de cas ou de taux de concordance ; reprendre les preuves suffisantes existantes. En cas de besoin de régression automatisée non couvert par l'autorisation actuelle, demander la décision correspondante, sans contourner les règles.

## Interfaces (API, UI, IO)

### Contrat public et composition des opérations

Façade Python proposée : `anamu_analysis.api`, accessible indépendamment du serveur. Une opération déclarée prend des données typées, un contexte et des options de budget ; renvoie des valeurs sérialisables et un statut, sans écrire de fichiers ou modifier une session par défaut. La façade expose une liste de capacités versionnée avec entrées, sorties, unités, portées, modes disponibles, limites et sources.

Transport secondaire : HTTP/JSON sous `/v1`, descriptions OpenAPI, mêmes services et résultats que la façade Python. Les routes sont une proposition à figer avec la première tranche d'intégration ; les clients n'utilisent pas des modules privés. Les opérations élémentaires et composées sont adressables par ID ; aucune obligation de passer par un appel monolithique.

| Python (nom proposé) | HTTP (route proposée) | Usage |
|---|---|---|
| `list_capabilities / get_capability` | GET /v1/capabilities, GET /v1/capabilities/{id} | Découvrir ce qui fonctionne, entrées nécessaires, granularité et limites. |
| `query_knowledge` | POST /v1/knowledge/query | Concepts, assertions, conditions, sources, relations et opérations. |
| `import_artifact` | POST /v1/imports | Importer une modalité avec profil, format, provenance et rapport de pertes. |
| `create_session / get_state` | POST /v1/sessions, GET /v1/sessions/{id} | État initial, révision, snapshot et références des modalités. |
| `apply_commands` | POST /v1/sessions/{id}/commands | Modifier intention, contraintes et verrous, éditer matériel, accepter/rejeter variante ; base_revision obligatoire pour mutations. |
| `invoke` | POST /v1/operations/{id}/invoke | Opérations fines : intervalles, évaluation d'une relation, transformations, analyse bornée, etc. |
| `analyze / evaluate` | POST /v1/analyses, POST /v1/evaluations | Analyse locale/globale, critique, évaluation d'intention et confrontation. |
| `propose / revise` | POST /v1/proposals, POST /v1/revisions | Propositions, complétion, développement, arrangement, correction, révision déléguée, sans commit implicite. |
| `compare / explain` | POST /v1/comparisons, GET /v1/explanations/{id} | Comparer alternatives, preuves, conflits et conséquences. |
| `query_corpus / statistics / discover / retrieve_memory` | POST /v1/corpus/query, /v1/statistics, /v1/discoveries, /v1/memory/query | Corpus autorisé, statistiques et abstractions avec provenance. |
| `render / export` | POST /v1/renders, POST /v1/exports | Rendu ou restitution symbolique/audio selon capacité. |
| `get_job / cancel_job / get_artifact` | GET /v1/jobs/{id}, POST /v1/jobs/{id}/cancel, GET /v1/artifacts/{id} | Tâches longues et récupération de résultats, artefacts et progression. |

Les noms d'opérations musicales sont stables et indépendants du transport, par exemple une opération de transposition, une évaluation d'intention harmonique ou une transformation motivique. Le descripteur n'annonce pas une opération avant sa livraison ; les noms d'exemples ne constituent pas une promesse de support.

Exemple conceptuel de requête :

~~~json
{
  "session_id": "session:42",
  "base_revision": "r7",
  "operation": "example:harmonize",
  "scope": {"structure_id": "section:A"},
  "intent_refs": ["intent:cadence-1"],
  "options": {"max_candidates": 4, "seed": 17},
  "delegation": {"allow_change": ["harmony", "accompaniment"], "preserve": ["melody"]}
}
~~~

La réponse renvoie une liste de candidats avec patchs, évaluation multidimensionnelle, sources, explications, conflits éventuels et limites. Aucun candidat ne change r7. Pour accepter :

~~~json
{
  "base_revision": "r7",
  "commands": [{"type": "accept_candidate", "candidate_id": "candidate:9"}]
}
~~~

Les valeurs d'exemple ne constituent pas des résultats exécutés ni des valeurs par défaut.

### Enveloppe, erreurs et tâches longues

Enveloppe commune : `schema_version`, `operation_id`, `operation_version`, `status`, `result`, `diagnostics`, `provenance`, `dependencies` et, selon cas, révision, identifiant de job et liens d'artefacts. Statuts métier : `ok`, `partial`, `blocked`, `conflict`, `search_exhausted`, `budget_exceeded`, `cancelled`, `unsupported`. Une exécution réussie qui n'a trouvé aucun phénomène se distingue d'un blocage de modalité ou d'une recherche interrompue.

Erreurs transport : 400 pour requête malformée, 404 pour ressource absente ou non accessible, 409 pour révision obsolète, 422 pour entrée structurellement invalide ou opération incompatible avec le contrat déclaré, 429 pour limites de service, 500 pour défaut inattendu. Les conflits musicaux calculés sont des résultats métier, non des erreurs serveur. Les réponses longues peuvent être paginées par curseur avec ordre stable.

Pour une opération longue, possibilité de retourner 202 et un job avec snapshot de départ. Les phases de job incluent pending/running/completed/failed/cancelled ; le résultat métier reste distinct. Lecture de progression et annulation ; événements SSE optionnels ultérieurement, sans dépendance du noyau. Les jobs ne peuvent appliquer un résultat périmé. Les commandes mutantes acceptent une clé d'idempotence dans le transport si nécessaire.

### Formats et UI

| Format | Contrat |
|---|---|
| MIDI SMF | Réutiliser mido et profils existants ; export des événements encodables, signaler pertes (graphie, microtonalité, voix, annotations). |
| MusicXML | Étendre les lecteurs bornés au besoin ; conserver graphie, notation, voix et limites, exporter seulement les fonctionnalités prises en charge. |
| JSON AnaMu versionné | Format natif d'échange des états, intentions, graphes, résultats, patches et preuves ; représentation fidèle des objets internes pertinents. |
| Humdrum/TSV et formats spécialisés existants | Maintenir parcours supportés et leurs portées ; ne pas les déclarer interchangeables ou garantir un export non livré. |
| Audio PCM/WAV initial | Artefacts binaires avec métadonnées, empreintes, provenance de rendu et unités ; conversions optionnelles selon besoins. |
| Texte/paroles | UTF-8 et alignements structurés ; droits, langue, statut et provenance ; ne pas supposer que syllabes, phonèmes et accents sont connus. |
| Plan de production | JSON de graphe/routage/automation et paramètres ; adaptateurs tiers facultatifs. |

Le site pédagogique reste tel quel. Une application tierce peut construire son propre éditeur, navigateur de variantes ou DAW, afficher les portées et les preuves, écouter les rendus, envoyer des commandes et choisir les décisions. AnaMu ne dépend pas de l'existence d'une UI. Livrer au moins un client d'exemple minimal (script d'utilisation de l'API), non une nouvelle application graphique.

### Exploitation, sécurité et observabilité

Le mode initial est local, mono-utilisateur, sans réseau obligatoire. Le service HTTP optionnel écoute localement par défaut. Avant exposition distante : authentification, autorisations de session/artefact/corpus, isolation des espaces clients, limites de fichiers, durée, mémoire et concurrence, protection contre références de chemins arbitraires et téléchargements non autorisés. Les fichiers importés sont traités comme données ; ne pas exécuter de code tiers ni de pickles. Les traitements audio et parseurs lourds peuvent être confinés dans un processus à ressources bornées. Un service déployé ne doit pas exposer les chemins locaux, paroles privées, secrets ou corpus non distribuables.

Journaliser IDs d'opérations et révisions, durées, raisons de blocage, invalidations, limites de recherche et version de backend ; ne pas journaliser inutilement contenu musical privé. Mesurer séparément import, compilation, recherche, évaluation et rendu. La reproductibilité exige entrées, code/savoir, paramètres et graine fixés ; les backends numériques, plateformes ou dépendances peuvent limiter l'identité bit à bit. Aucun SLA n'est fixé avant mesure sur des parcours réels.

## Risques & dettes

| Risque / dette constatée ou anticipée | Réponse / critère de décision |
|---|---|
| Ancien séquencement encore normatif dans plusieurs fichiers | Harmonisation explicite initiale par le planificateur ; maintenir les autres règles. |
| Silos analytiques et centralisation de `detectors.py` | Adapter les capacités existantes une à une ; intégrer par relations communes, éviter réécriture massive. |
| Couverture documentaire confondue avec capacité | Suivre séparément savoir, opérations, preuves, limites et exposition API ; aucun pourcentage global dérivé de compteurs. |
| D05–D12 non évalués dans l'instantané | Lire code et preuves avant estimation ; reclasser les acquis sans remettre arbitrairement à zéro. |
| Explosion combinatoire | Recherche bornée, pruning par contraintes, hiérarchie et réparation locale ; conserver conflits et budgets. Ne promettre ni optimalité ni exhaustivité en général. |
| Cycles de dépendance et incohérences | Appuis non circulaires, versions, invalidation, budgets, réexamen des décisions et conservation des alternatives. |
| Conflits de verrous ou d'objectifs | Validation atomique et révision optimiste ; signaler conflit et réparations autorisables, pas de relâchement silencieux. |
| MIDI utilisé comme vérité musicale complète | Conserver coordonnées natives et modalités ; voix, graphie, acoustique et contexte distincts. |
| Dépendance du savoir à des conventions occidentales | Conditions de style et d'accordage explicites ; représentation non tonale, non métrique, microtonale et contextuelle lorsque les sources l'exigent. |
| Biais et disponibilité Billboard | Manifeste d'accès réel, déduplication, couverture, analyses contextualisées et hypothèses, pas de causalité ni de réédition des fichiers privés. |
| Découverte et mémoire reproduisant une œuvre | Abstraire les relations et paramètres, examiner proximité, droits et provenance, signaler les limites du filtrage. |
| Écart entre données symboliques et réalisation crédible | Backends séparés, mesures du signal et écoute humaine lorsque nécessaire ; pas de promesse de jouabilité ou qualité vocale universelle. |
| Interfaces instables et versions incompatibles | Façade publique, schémas, migration et compatibilité des parcours existants ; contrat partagé par responsables. |
| Validation musicale insuffisante ou interminable | Appliquer Definition of Done : preuves adaptées, cas discriminants, lacunes essentielles seulement. Respecter la politique tests/CI. |
| Coordination multi-agents et changements de fichiers partagés | Un propriétaire de contrat par zone, branches courtes, PRs ciblées, integration progressive, suivi unique. |
| Dépendances lourdes, cloud ou droits de banques audio | Extras facultatifs, backends interchangeables, vérification des licences et accès, dégradation explicite. |

Les chiffres du résumé (p. ex. 1 331 identités pop candidates et 439 couples MIDI–paroles d'opéra) sont des constats datés et non des garanties d'accès ou de qualité. Les principaux domaines de production et de composition générative restent à auditer et à développer. L'architecture ne prétend pas que les agents, le graphe dynamique, les API ou le rendu cible sont opérationnels aujourd'hui.

## Découpage recommandé en chantiers (5-10, indépendants)

Neuf chantiers de responsabilité, parallélisables après accord sur les contrats de base. « Indépendant » signifie propriétaire clair et possibilité de livrer un résultat avec des interfaces convenues ; il ne signifie pas que l'harmonie ou l'arrangement n'a aucune dépendance musicale. Les anciens domaines D01–D13 et sujets existants restent des références de couverture, avec conservation des IDs, preuves et états réels. Le planificateur doit dériver les sous-lots de l'audit des capacités et de goal.md, non inventer des quotas.

| Chantier | Responsabilité exclusive / ancien domaine | Livrable concret / condition de sortie de référence |
|---|---|---|
| C01 — Représentations, IO et savoir commun | Core, adaptateurs, knowledge runtime ; D13, fondements D10/D12 | Un état musical multimodal versionné, IDs stables, coordonnées, consultation du savoir et routes de preuve ; import et projections compatibles avec un parcours existant. |
| C02 — Raisonnement, contraintes, agents et révision | Graphe de travail, invalidation, recherche et contrats d'agents ; D12 transversal | Un parcours top-down et bottom-up, proposition/critique/révision, refus d'un patch incompatible et invalidation ciblée. |
| C03 — Harmonie, mélodie, contrepoint et systèmes de hauteurs | D01, D02, composantes mélodiques et D09 | Générer et évaluer harmonisation, conduite des voix et alternatives contextuelles, avec lectures non tonales/modales adaptées aux connaissances ; préserver une ligne verrouillée. |
| C04 — Motifs, rythme, forme et hiérarchie | D03, D04, D05 | Transformer et développer du matériau sous intention métrique et formelle, relier observations locales et structures, expliquer une révision amont issue du détail. |
| C05 — Arrangement, instrumentation, style et traditions | D06, D10 appliqué | Réaliser des distributions/roles/textures compatibles avec les contraintes instrumentales et stylistiques, analyser la réalisation et proposer une alternative avec limites de jouabilité. |
| C06 — Voix, texte, dramaturgie et interprétation | D11, D08 | Aligner texte et musique, proposer prosodie, phrasé et performance expressive ; réviser un passage sans confondre articulation encodée et perception. |
| C07 — Acoustique, synthèse et production sonore | D07 et matière de production | Graphe de rendu, synthèse/traitements/automation et artefact audio ; évaluation mesurable du résultat et correction contextualisée, avec backend et limites explicites. |
| C08 — Corpus empirique, découverte et mémoire | D12 empirique, corpus et contextualisation D10 | Pipeline sur œuvres disponibles, statistiques traçables, découverte examinée et solution abstraite réutilisée dans une réalisation nouvelle. |
| C09 — API, sessions, stockage et intégration | Façade publique, transports, persistence et client de référence | Client indépendant capable de créer une session, verrouiller, appeler des opérations, comparer, accepter, réviser et récupérer résultats symboliques et audio ; contrats et erreurs documentés. |

### Contrats de coordination

- C01 est propriétaire des types musicaux, IDs, unités, représentation de preuve et façades de savoir. Il ne décide pas des règles de chaque domaine. Les domaines C03–C07 peuvent continuer à utiliser leurs structures existantes avec adaptateurs pendant que ce contrat mûrit.
- C02 est propriétaire des protocoles de tâches, résultats, conflits, recherche et invalidation. C03–C08 publient leurs capacités et les dépendances réellement lues ; C02 ne réimplémente pas les règles musicales.
- C03 possède les relations de hauteur/harmonie/contrepoint, C04 les relations motiviques, temporelles et formelles. Les interfaces transversales sont des objets et capacités communs ; une transformation de rythme peut être proposée par C04 et évaluée harmoniquement par C03.
- C05 possède les décisions d'arrangement et les conditions stylistiques appliquées à sa réalisation, C06 les alignements et événements de performance, C07 les signaux et graphes DSP. C05 ne développe pas de mixeur, C07 ne décide pas de la théorie orchestrale et C06 ne prétend pas rendre un signal par lui-même.
- C08 possède l'ingestion analytique empirique, features, mémoire et découverte ; les agents des autres domaines consomment les abstractions. C08 ne promeut pas automatiquement une hypothèse dans le graphe académique.
- C09 possède les schémas de transport, services applicatifs, sessions, persistance, jobs et client intégrateur. Les services appellent C02 et les capacités ; pas de logique harmonique dans une route HTTP.

Répartition des zones partagées : chaque propriétaire documente les changements de contrat et les consommateurs ; modification additive préférée, sinon migration coordonnée. Maintenir un seul registre de concepts et un seul suivi de capacités/avancement. Les chantiers métiers ne modifient pas indépendamment le registre global des opérations ou `engine.py` sans coordination. Une PR doit être ciblée et fusionnée sur main dès qu'un lot utile est démontré et autorisé. La documentation et les preuves accompagnent les capacités, sans programme administratif parallèle.

### Séquencement sans barrière générale

| Jalon | Résultat vérifiable | Dépendances et parallélisme |
|---|---|---|
| J0 — Reprise alignée | Contradictions de phase harmonisées, responsabilités attribuées, capacités existantes et contrats essentiels identifiés. | Action du planificateur ; C01/C02/C09 définissent interfaces minimales conjointement. Les autres chantiers auditent et continuent les lots utiles, sans inventaire exhaustif préalable. |
| J1 — Première tranche bidirectionnelle | Import motif, intention harmonique, proposition, évaluation, verrou et acceptation/export. | C01/C02/C03/C09 ; C04 peut livrer en parallèle une transformation motivique branchée sur ces contrats. |
| J2 — Cocomposition multiscalaire | Développement, forme, interaction rythme/harmonie, révision amont/aval et explications. | C02–C04, C09 ; C05–C08 développent leurs capacités sur les contrats et entrées réelles. |
| J3 — Arrangement, interprétation et son | Réalisation symbolique puis sonore, critique et réparation dans les domaines pertinents ; parcours vocal/prosodique. | C05–C07 et noyau/API ; C08 apporte des abstractions empiriques utilisables quand le corpus est disponible. |
| J4 — Intégration et approfondissement | Parcours intégrateurs de goal.md, capacités essentielles restantes de chaque domaine, preuves et limites inspectées. | Tous les chantiers, sans attendre J4 pour livrer des capacités indépendantes. |

J0 n'est pas une phase d'architecture interminable. Les premiers contrats ne doivent contenir que ce qui débloque des parcours concrets. J1–J4 ne sont pas des portes interdisant de travailler en parallèle : une capacité audio, contrapuntique ou empirique peut être livrée avant un jalon intégrateur si ses dépendances sont satisfaites. C08 ne bloque pas la composition si le paquet Billboard est indisponible ; il doit le déclarer et poursuivre sur des entrées autorisées, sans prétendre satisfaire intégralement G06. C07 ne bloque pas les opérations symboliques, et une interface JSON/Python locale peut précéder le service HTTP.

### Traçabilité avec les critères du goal

| Critère | Responsabilité principale | Preuve intégratrice attendue |
|---|---|---|
| G01 Noyau partagé | C01, C03–C07 | Même relation utilisée en observation, proposition et évaluation pertinente. |
| G02 Analyse multiscalaire | C01, C02–C07 | Interprétations localisées, hiérarchie, alternatives et limites. |
| G03 Construction bidirectionnelle | C02, C03, C04 | Réalisation descendante et retour d'une observation locale sur un choix amont. |
| G04 Contrôle humain | C02, C09 | Variante inspectée, verrou intact, révision ou conflit explicite. |
| G05 Critique selon intention | C02, C03–C07 | Convention contextualisée, contrainte stricte, transgression intentionnelle distinguées. |
| G06 Corpus et mémoire | C08 | Statistiques contextualisées, découverte examinée et adaptation d'une abstraction. |
| G07 Coopération | C01, C02 et domaines | Décision d'un domaine invalidant et révisant un autre, résolution ou objection. |
| G08 Chaîne musicale | C03–C07 | Intention jusqu'au rendu, analyse en retour et parcours vocal ; limites perceptives explicites. |
| G09 API externe | C09 et tous | Client indépendant, opérations fines/composées, révisions, symbolique et audio. |
| G10 Autonomie | Tous ; C02/C09 intégrateurs | Exécution sans LLM, versions, paramètres, limites et graines accessibles. |
| G11 Continuité | Tous | Capacités préservées/migrées, preuves musicales examinées, lots sur main et suivi honnête. |

### Définition de livraison par capacité

Le planificateur doit conserver la [Definition of Done](DEFINITION_OF_DONE.md) : couverture essentielle du savoir, capacité opérationnelle, robustesse musicale, intégration, preuve réellement exécutée et traçabilité. La nouvelle phase ajoute la vérification du sens compositionnel lorsque pertinent, sans imposer un inverse artificiel aux savoirs historiques ou descriptifs. Une capacité clôturée dans son périmètre ne rouvre que pour défaut essentiel, exigence omise ou évolution explicite.

Suivre les états réellement constatés, pas le nombre de fichiers ou le déclenchement d'un workflow. Pour les sujets anciens déclarés terminés, conserver les preuves et ne pas imposer de répétition redondante ; distinguer leur acquis analytique de la nouvelle extension compositionnelle. Les limites essentielles restent bloquantes pour le résultat correspondant, pas pour tous les chantiers. Les performances et dépendances à optimiser sont choisies sur des mesures et des problèmes réels.

### Décisions restantes pour le planificateur

1. Harmoniser les consignes de phase selon goal.md et expliciter la portée des workflows musicaux autorisés ; ne pas modifier la politique de tests/CI sans autorisation.
2. Établir l'état réel des domaines historiques, notamment D05–D12 non évalués, et identifier les capacités proches de la livraison bidirectionnelle.
3. Fixer les premiers contrats minimaux de C01/C02/C09 en s'appuyant sur les structures et IDs existants, puis les stabiliser avec J1.
4. Confirmer l'accès, les droits et la couverture effective du corpus pop ; choisir les backends audio/voix sur leur adéquation et licence, sans bloquer les autres lots.
5. Établir les objectifs de performance après mesures des parcours, et demander toute autorisation de validation supplémentaire réellement nécessaire.

### Références de conception et limites de cet audit

Documents lus : goal.md, summary_of_existing_project.md, README.md, DEFINITION_OF_DONE.md, AGENTS.md, analysis/AGENTS.md, contrat de preuves et raisonnement, pyproject.toml ; lecture ciblée du moteur, des détecteurs, du compilateur et du README d'analyse. Le résumé décrit l'audit plus étendu du dépôt. Cette architecture est fondée sur ces sources ; elle ne constitue ni un audit exhaustif des implémentations ni une exécution musicale. Les noms de nouveaux types, routes, modules et stratégies sont des choix de conception à confronter au code, pas une attestation de disponibilité.

**Principe final :** construire une intelligence musicale commune qui analyse, propose, critique, corrige et apprend de manière traçable ; livrer des capacités verticales utiles à la cocomposition, sans dupliquer le savoir ni attendre une perfection analytique globale.
