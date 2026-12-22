# Architecture

## État d’implémentation après consolidation — 20 décembre 2026

Cette architecture reste la cible. Le [bilan de reprise](analysis/recovery/README.md) et [AVANCEMENT.md](AVANCEMENT.md) distinguent les composants présents de cette cible : moteur `analysis/anamu_analysis/`, opérateurs et stockage récupérés sous `analysis/anamu/`, prototype alternatif conservé hors du package actif dans le tag `archive/consolidation-20261220`. Le pont `anamu_analysis.application_bridge` réutilise le lecteur, l’analyseur et les identités historiques. La coexistence de plusieurs types musicaux reste une dette explicite à harmoniser ; l’importabilité des packages ne prouve pas une intelligence intégralement unifiée.

Aucun transport REST complet ni orchestrateur musical général n’est déclaré livré. Les opérateurs de référence C09 restent des démonstrateurs de contrat. Réutiliser les contrats, lecteurs et connaissances présents ; ne pas recréer leur implémentation à partir de cette architecture cible.


> Architecture cible d'AnaMu — 14 décembre 2026. Document directeur pour le planificateur et les agents de développement. Les interfaces et chemins nouveaux décrits ici sont des cibles de conception, pas des fonctionnalités déclarées livrées.

Références : [goal.md](goal.md) (décision du propriétaire du 14 décembre, blob `795da16569b9ed0cc09ca31e411ef88ea62a9ae5`), [summary_of_existing_project.md](summary_of_existing_project.md) (audit au commit `19ac7d03416c8c29d334c6e6b7d8cc861dc87905`), [contrat P0](analysis/architecture/CONTRATS_PREUVES_ET_RAISONNEMENT.md), [DEFINITION_OF_DONE.md](DEFINITION_OF_DONE.md). Lecture complémentaire des consignes, du manifeste Python et du moteur existant sur main. Aucun résultat d'exécution nouveau n'est revendiqué par ce document.

## Vue d'ensemble

### Mission et changement de phase

AnaMu est une bibliothèque et un service d'intelligence musicale **bidirectionnelle**, principalement symbolique et algorithmique, consommable par n'importe quel client. Son produit principal est l'API, pas un DAW, un chatbot ni une collection de détecteurs. Le système doit savoir proposer, comprendre, contester, corriger, transformer, orchestrer, interpréter et réaliser une idée musicale, du détail de la note au projet sonore global, sous le contrôle du compositeur.

La décision explicite inscrite dans goal.md remplace le séquencement « terminer l'analyse avant la composition ». Le planificateur doit harmoniser AGENTS.md, analysis/AGENTS.md, README.md, docs/OBJECTIVES.md, les plans de phase et les formulations concernées de la définition de clôture, sans retirer leurs exigences de preuve ni modifier les autorisations relatives aux tests et à la CI. Les anciennes portes de phase ne doivent plus constituer un préalable à une livraison bidirectionnelle. Ce document ne modifie pas lui-même ces fichiers.

Le noyau décrit les phénomènes, les conditions, les relations, les transformations et leur évaluation ; ses stratégies d'utilisation peuvent être asymétriques. Un savoir historique n'exige pas un générateur, une mesure spectrale ne détermine pas une partition unique, une règle descriptive ne devient pas automatiquement une contrainte. Les domaines incomplets avancent en parallèle ; l'objectif demeure l'intégralité des connaissances essentielles attestées, pas seulement un MVP tonal.

### Architecture logique

```mermaid
flowchart TD
  C[Clients externes: DAW, éditeur, CLI, scripts]
  A[API Python et transport HTTP local/serveur]
  S[Service applicatif: projets, révisions, opérations, travaux]
  O[Orchestrateur de recherche et de raisonnement]
  K[Noyau musical commun: modèles, relations, opérateurs]
  G[Graphe de savoir et dépendances]
  D[Modules musicaux spécialisés]
  M[Corpus, statistiques, découvertes et mémoire]
  I[Adaptateurs partition, MIDI, texte, audio]
  R[Réalisation sonore, interprétation, production]
  P[Stockage révisions, traces et artefacts]
  C <--> A
  A --> S
  S --> O
  S --> P
  S --> I
  O <--> K
  O <--> G
  O <--> D
  D <--> K
  D <--> G
  M <--> K
  M --> G
  O <--> M
  I <--> K
  O <--> R
  R <--> K
  R --> I
  O --> P
```

Trois boucles sont centrales :

- **Analyse** : réalisation → observations → relations/interprétations → hypothèses concurrentes → critique et possibilités.
- **Création/révision** : intention + état + contraintes → propositions → analyse et évaluation par le même noyau → arbitrage → adoption explicite ou déléguée.
- **Apprentissage empirique** : corpus acquis et licite → faits mesurables → régularités et contre-cas → mémoire abstraite → suggestions contextualisées → réévaluation sur la réalisation cible.

Une décision globale (forme, tension, orchestration, intention dramatique) peut imposer des conditions locales ; une observation locale (tessiture impossible, cadence déplacée, prosodie maladroite) peut invalider une hypothèse globale ou déclencher une alternative. Aucun agent ne doit écrire directement dans l'état canonique.

### Héritage à préserver

| Existant constaté | Trajectoire architecturale |
| --- | --- |
| Python >= 3.11, package anamu-analysis 0.1.0, mido, extra NumPy | Garder le package et la CLI installables. Étendre par modules internes ; dépendances audio/serveur facultatives. Pas de réécriture générale. |
| analysis/anamu_analysis/knowledge.py et analysis/knowledge/ | Conserver IDs, sources et compilation ; ajouter les relations opérationnelles et projections manquantes sans créer un référentiel rival. |
| engine.py: analyse(path, profile, repo, extra_inputs, ...) | Conserver la signature et le rapport historique v1 ; adapter progressivement le parcours au noyau et au service de raisonnement. |
| detectors.py: DETECTORS et run_detectors | Garder les mécanismes utiles ; adapter les détecteurs vers observations typées et opérations fines. Extraire les règles réellement communes, pas simplement renommer. |
| harmonic_intent.py, parcours contrapuntiques, motifs, rythmes, notation et audio | Réutiliser les évaluateurs et transformations comme premiers opérateurs bidirectionnels. |
| docs/courses/, docs/data/, corpus/, site/ | Sources en lecture seule pour le moteur. Site pédagogique autonome préservé. Artefacts générés dans l'espace de travail choisi. |
| analysis/examples/, analysis/validation/, workflows musicaux | Réutiliser les preuves et entrées existantes ; exécuter les nouveaux parcours autorisés et examiner les résultats musicaux. |

L'audit historique ne prouve ni que tous les parcours spécialisés sont déjà fédérés ni que les 219 concepts alors recensés sont maîtrisés. Le premier travail de chaque domaine est la reprise ciblée des capacités présentes et des lacunes essentielles, pas une réimplémentation.

## Composants

### 1. Organisation du code et frontières

Organisation cible à introduire progressivement sous `analysis/anamu_analysis/`. Les noms de sous-packages sont des frontières de responsabilité proposées, pas des déplacements obligatoires du code existant. Les fichiers existants peuvent rester là où ils sont et satisfaire les nouveaux contrats via adaptateurs.

| Frontière | Responsabilité / dépendances autorisées |
| --- | --- |
| model/ | Identités, temps, partitions, événements, intentions, révisions, observations, résultats. Ne dépend ni du moteur ni d'un transport. |
| knowledge.py + graph/ | Connaissance compilée, relations typées, provenance, index et invalidation. Dépend des modèles ; pas du HTTP. |
| operations/ | Contrat des opérations, catalogue, liaison entre capacités et implémentations. Dépend de model et des interfaces de lecture du savoir. |
| domains/ | Opérateurs musicaux spécialisés, évaluateurs, stratégies locales. Dépend de model, savoir et opérations communes ; coopération par contrats publics. |
| reasoning/ | Ordonnanceur, recherche, arbitrage, révision, preuves et dépendances. Ne connaît pas les règles privées des domaines. |
| empirical/ | Acquisition logique des manifestes, observations de corpus, statistiques, découverte, mémoire, index de recherche de solutions. Consomme les opérations du noyau. |
| realization/ | Interprétation, synthèse, traitement audio, mixage et export d'artefacts. Ne décide pas de la forme musicale à la place du noyau. |
| adapters/ | Import/export de formats et correspondances ; réutilise midi_io et adaptateurs existants. |
| application/ | Cas d'usage, sessions, stockage, transactions, travaux, contrôle des budgets. |
| api/ | Façade Python et adaptateur HTTP facultatif, validation externe et sérialisation. |
| engine.py, cli.py | Compatibilité historique ; migrer par délégation, éviter d'ajouter de nouvelles politiques musicales à la CLI. |

Aucun grand déplacement préventif. Lorsqu'un opérateur existant est déjà pur, l'enregistrer derrière le contrat commun sans le réécrire. Les dépendances cycliques entre savoirs musicaux sont légitimes ; les imports Python circulaires entre domaines ne le sont pas. Enregistrer les opérations dans un point de composition explicite ; éviter les effets de bord à l'import.

### 2. Noyau musical et catalogue d'opérations

Une opération est une fonction sur un contexte musical versionné. Elle ne fait pas nécessairement toutes les actions ci-dessous :

| Famille | Exemple |
| --- | --- |
| Observer | Mesurer les intervalles et mouvements effectivement encodés dans deux voix. |
| Interpréter | Proposer une lecture fonctionnelle d'une sonorité dans un contexte, avec alternatives. |
| Construire / proposer | Énumérer des réalisations compatibles avec une relation de conduite des voix. |
| Transformer | Transposer ou augmenter une cellule, redistribuer une texture. |
| Évaluer | Examiner une réalisation au regard d'une convention, d'une contrainte ou d'une intention. |
| Corriger | Proposer un patch local qui améliore un problème identifié sans violer les verrouillages. |

Contrat logique minimal : identifiant stable, version, question ou objectif musical, modes disponibles, schémas des entrées et paramètres, portées et modalités requises, sorties, limites, dépendances strictes/facultatives, règles d'invalidation, référence au savoir, fonction d'exécution. Les métadonnées sont proportionnées au mécanisme ; pas de formulaire exhaustif à remplir avant de coder. Une opération peut exposer plusieurs routes de preuve conformément à P0.

Les opérateurs retournent des résultats purs ou des propositions de changement. Les services d'IO, d'horloge, d'aléatoire et de stockage sont injectés. La recherche n'est pas une seconde théorie : un constructeur de voicings utilise les mêmes relations d'intervalles et évaluateurs de conduite des voix que l'analyste. Les règles encore privées d'un détecteur sont factorisées lorsqu'une utilisation concrète le justifie.

### 3. Modules musicaux coopératifs

Chaque module détient ses connaissances et algorithmes, expose ses opérations fines et annonce les informations utiles aux autres. Le coordinateur déclenche les opérations par capacités et dépendances, non par ordre pédagogique.

| Domaine | Observations et interprétations | Construction, transformation, critique |
| --- | --- | --- |
| Harmonie tonale, chromatique, jazz | Fonctions, voix, substitutions, centres, cadences, modulations, trajectoires | Plans harmoniques, voicings, harmonisation, réharmonisation, réalisation d'intention via évaluateurs existants |
| Contrepoint et polyphonie | Relations intervalliques, mouvements, dissonances, indépendance, imitation | Recherche de voix compatibles, imitation, corrections contextualisées, arbitrage avec harmonie |
| Mélodie, motifs, développement | Segmentation candidate, contour, familles, transformations, reprises, prolongements | Développer une cellule, compléter une phrase, varier et relier le matériau, préserver les invariants |
| Rythme, métrique, temporalité | Onsets, accents, syncopes, pulsations, subdivisions et métriques alternatives | Générer/transformer cellules rythmiques, superposer, déplacer, adapter au cadre et au texte |
| Forme, hiérarchie, tension | Sections, groupes, réductions, transitions, attentes, tensions multifactorielles | Plans formels, trajectoires, reprises, transitions et révision ascendante du plan |
| Modal, post-tonal, expérimental et traditions | Ensembles, axes, modes, cycles, contraintes et cadres documentés | Génération selon le système déclaré, transformations appropriées ; pas de tonalité/12-TET imposés |
| Orchestration, instrumentation, texture | Rôles, tessitures, doublures, densité, équilibre et interactions | Allocation de rôles, distributions, choix de registre, réorchestration et vérification de faisabilité |
| Voix, texte, dramaturgie | Syllabes, accents, phonétique, relations texte-musique, rôle/scène documentés | Alignement, mélismes, déclamation, révision de prosodie et adaptation au souffle ; génération textuelle bornée si étayée |
| Interprétation et geste | Articulations, timing, dynamique, phrasé, profils et limites de mesure | Nuances, rubato, microtiming, articulations et gestes cohérents avec le matériau |
| Acoustique et production | Spectre, enveloppe, résonance, mesures de niveau et signal ; limites perceptives | Synthèse, choix de timbre, effets, automation, mixage, espace et corrections mesurées |
| Style, contexte, mémoire et attentes | Conditions historiques, usages, indices empiriques, interprétations concurrentes | Préférences contextualisées, récupération de solutions abstraites, transformation et critique |

Les modules ne sont pas des agents LLM. Un agent algorithmique est une stratégie paramétrée capable de demander des preuves, proposer une action et contester une conclusion. Il peut être aussi simple qu'une fonction d'énumération suivie d'un évaluateur. Le module de forme peut demander une évaluation cadentielle et celui de prosodie signaler un accent incompatible ; ils n'ont pas à copier leurs règles respectives.

### 4. Graphe de savoir et dépendances

Conserver quatre projections distinctes, liées par IDs et versions :

- Graphe académique durable : concepts/sens, assertions conditionnelles, sources, exceptions, relations et opérations. Réutiliser P0 et les fichiers de provenance.
- Graphe musical d'une révision : événements, voix, groupes, sections, objets sonores, relations temporelles et structurelles ; plusieurs analyses possibles.
- Graphe de preuves : observations, hypothèses, objections, alternatives, routes ET/OU, décisions ; distinguer appui indépendant et réutilisation de la même preuve.
- Graphe d'exécution et de dépendances : lectures (IDs, plages, paramètres, version), résultats calculés, tâches prêtes/bloquées et invalidations.

Les relations `part_of`, `elaborates`, `alternative_to` ne sont pas des dépendances strictes de calcul ; `requires_evidence`, `benefits_from` et `revisits_on` gardent des sémantiques distinctes. Les cycles d'interprétation sont admis, mais une conclusion doit posséder un appui extérieur à son cycle. Utiliser index inverses (objet → dépendants), intervalles temporels et empreintes de versions pour invalider à granularité pertinente. Un changement de style peut affecter un passage complet ; ne pas prétendre que tout impact est local. Une hypothèse obsolète est conservée en historique, mais jamais utilisée silencieusement comme actuelle.

Les lectures de collections doivent être déclarées comme des dépendances sur des sélecteurs (par exemple toutes les notes d'une mesure, pas seulement les IDs actuellement présents). L'insertion d'une note, même d'identité nouvelle, invalide ainsi les conclusions concernées. Quand un détecteur historique ne permet pas de déterminer ses lectures, réexécuter à une portée plus large et annoncer cette limite plutôt que de réutiliser un résultat potentiellement périmé. Regrouper les tâches cycliques en composantes fortement connexes et réévaluer sur snapshots bornés ; conserver un ordre stable de traitement et les résultats non stabilisés.

Initialement : structures Python et documents JSON existants, index adjacency et inverses en mémoire, persistance SQLite pour les projections et requêtes utiles. Pas de base graphe externe nécessaire ; le modèle de graphe est logique, non un choix de fournisseur.

### 5. Orchestrateur et recherche compositionnelle

Le coordinateur travaille sur un snapshot immuable et un agenda de problèmes/questions. Les agents renvoient des observations, propositions (patchs), exigences, objections ou alternatives, avec provenance, portée et coût. Ils ne mutent pas les résultats d'un autre domaine. Le coordinateur possède la politique de décision, le budget et les transactions.

Stratégies initiales : propagation de domaines de valeurs, recherche bornée avec retour arrière pour les contraintes discrètes, programmation dynamique lorsque les états locaux se factorisent, beam search pour les alternatives multiscalaires, transformations directes pour les cas déterministes, heuristiques musicales contextualisées et améliorations locales pour la révision. Des solveurs de contraintes/optimisation optionnels peuvent être intégrés si une lacune réelle le justifie. Le noyau doit rester utilisable sans eux pour les opérations élémentaires.

Priorité d'évaluation :

1. Validité structurelle (coordonnées, références, format, contraintes d'intégrité).
2. Verrouillages, contraintes strictes et faisabilité explicitement requise. Un candidat qui les viole ne peut être adopté ; une preuve manquante ne vaut pas satisfaction.
3. Intentions et préférences classées/priorisées, conventions conditionnelles, qualités et compromis expliqués.
4. Signaux empiriques contextuels (similarité, fréquence, surprise) et critères de diversification. Jamais de primauté automatique de la popularité.

Représenter un vecteur d'évaluation, pas un score esthétique universel. Comparer par dominance de Pareto ou ordre lexicographique/pondération déclarée ; scores uniquement comparables dans une même définition d'objectif et unités explicites. Une convention non satisfaite peut être une transgression souhaitée ; un verrouillage ne peut pas être neutralisé par une bonne moyenne.

Boucle de recherche (schéma, pas une implémentation existante) :

```text
base = revision demandée
agenda = compiler(intentions, objectifs, lacunes, dépendances)
frontière = initialiser(base, agenda)
tant que frontière non vide et budget disponible:
    état = sélectionner(frontière, politique déclarée, seed)
    analyser les données nouvelles et résoudre les tâches prêtes
    évaluer contraintes et preuves ; conserver objections et alternatives
    si objectif satisfait: enregistrer le candidat faisable
    sinon: demander aux agents les patchs et/ou preuves pertinents
    pour chaque patch:
        vérifier préconditions, intégrité et verrouillages
        dériver un état temporaire ; invalider ses dépendants
        dédupliquer les états équivalents et prioriser les successeurs
retourner candidats + explications + conflits + limites + état de recherche
```

Un candidat temporaire peut contenir des contraintes encore indéterminées et des violations réparables durant la recherche ; il n'est pas une réalisation adoptable. Les verrouillages restent des invariants dès la création d'un patch. Pour l'exploration ascendante, les agents proposent aussi des changements d'intention déléguée ou de plan formel ; ils ne modifient jamais une intention stricte humaine sans une nouvelle commande explicite.

Convergence : empreinte canonique d'état, détection de revisites/oscillations, budget configurable de nœuds, itérations et temps, annulation coopérative, arrêt au point fixe ou à la limite. Ne pas confondre aucun candidat trouvé, incompatibilité démontrée, données manquantes et recherche interrompue. Une preuve d'incompatibilité exige une déduction ou exploration exhaustive du domaine réellement spécifié ; sinon retourner conflits observés et limites. Un résultat partiel peut contenir des candidats valides déjà trouvés. Tri et graines stables, budgets en opérations pour le replay ; une limite murale peut introduire de la non-reproductibilité à signaler.

### Contrat d'échange interdomaines : premier incrément

Pour rendre les frontières de C01/C02 et des agents musicaux concrètes, convenir dès J1 d'un petit contrat d'échange stable (noms indicatifs, pas de classes déjà livrées). Un agent reçoit un snapshot et non un objet de projet mutable.

| Message | Données et effet |
| --- | --- |
| TaskRequest | task_id, operation_id, revision_id, édition du savoir, scope, objectifs pertinents, références d'entrées, budget et graine ; lecture seule. |
| ObservationResult | observations localisées, route de preuve, versions lues, sorties effectivement calculées, données manquantes. |
| ProposalResult | patch isolé, préconditions, IDs créés/préservés, dépendances affectées, évaluations disponibles et raisons ; aucune adoption automatique. |
| Objection | décision/candidat visé, portée, contrainte ou convention concernée, preuve, sévérité et réparations envisageables. |
| RevisitRequest | changement observé, résultats à réexaminer et justification ; le coordinateur choisit la tâche, pas l'agent émetteur. |

Un résultat émis sur une révision ancienne reste consultable mais ne satisfait pas une tâche de la révision courante sans vérification des entrées/version. Les tâches pures peuvent s'exécuter en parallèle ; la transaction d'adoption reste sérialisée. En cas de dépendance inverse non instrumentée, recalculer une portée plus large plutôt que revendiquer une invalidation incrémentale sûre.

Exemple de frontière C03/C04/C05 : C04 propose une trajectoire de retour thématique avec fenêtre de cadence ; C03 propose plusieurs basses et voix intérieures satisfaisant une mélodie verrouillée et évalue avec les relations existantes ; C05 retourne une objection de tessiture sur une attribution instrumentale. C02 peut demander un autre voicing à C03, une autre attribution à C05, ou une autre fenêtre à C04 si la forme est déléguée. Aucun agent ne change une intention stricte du compositeur. C08 expose ces choix et C09 démontre le parcours. Une objection documentée non résolue vaut mieux qu'une orchestration déclarée jouable sans preuve.

**Amorçage concret dans l'existant :** engine.py compile actuellement le savoir puis lit le MIDI et appelle run_detectors ; harmonic_intent.py est déjà invoqué dans ce chemin. En J1, isoler les entrées de l'évaluateur harmonique H30 et ses observations pertinentes derrière un port du noyau, construire un candidat par les primitives de voix/harmonie existantes et le confronter à ce même évaluateur. La compatibilité littérale d'un ii–V–I, une substitution et une lecture indéterminée doivent rester distinguées. Ne pas appeler tout le registre de détecteurs et recompiler toutes les sources à chaque branche si une route plus étroite produit la même preuve nécessaire. Conserver l'édition du savoir et les paramètres pour la durée du run. Ce premier incrément n'impose pas une migration simultanée des autres détecteurs.

### 6. Intelligence empirique et mémoire

Trois capacités séparées mais fondées sur les mêmes représentations :

**Statistiques.** Construire les ensembles à partir des manifestes d'œuvres réellement disponibles et de leur provenance. Extraire par le moteur les événements, relations, motifs, profils, formes, etc. Rapporter les distributions, fréquences conditionnelles, transitions, cooccurrences, dénominateurs, tailles et données manquantes. Les déductions provenant d'une interprétation incertaine gardent leur statut. Comparer par époque, style, instrumentation ou cadre de mesure quand ces métadonnées sont fiables. Ne pas transformer une fréquence en règle absolue.

**Découverte.** Motifs séquentiels, n-grammes, graphes de transitions, clusters de structures normalisées, associations conditionnelles, comparaison à un modèle de référence et estimation d'incertitude. Contrôler l'effet des variantes du même morceau, la multiplicité des explorations, le surajustement et les facteurs confondants. Séparer découverte et confrontation sur œuvres distinctes par groupe d'identité ; documenter les contre-cas. Une régularité devient une hypothèse empirique liée aux observations, pas une assertion académique validée automatiquement.

**Mémoire.** Indexer des solutions abstraites : plan de cadence, motif transformable, texture, parcours de tension, conduite de voix, alignement prosodique, etc. Associer rôle, conditions, invariants, paramètres libres, contexte, provenance, limites, transformations admissibles. Recherche par compatibilité structurelle et features symboliques, index inversés et distance pondérée ; optionnellement méthodes vectorielles non obligatoires. Réinstancier via les opérateurs du noyau, jamais copier un passage source par défaut. Vérifier la proximité avec les œuvres disponibles à l'échelle pertinente (séquences, contour et rythme combinés, structures) ; une alerte de similarité n'est ni preuve de plagiat ni garantie juridique. Les choix explicites du compositeur et les limites d'accès s'appliquent aussi à la mémoire.

Le catalogue pop recensait 1 331 identités candidates dans l'audit, non autant de chansons intégralement disponibles. Les MIDI/paroles acquis sont privés ; permettre une ingestion locale autorisée à partir d'un manifest, sans requérir leur publication. Les œuvres d'opéra, exemples originaux et autres sources disponibles peuvent débloquer immédiatement les parcours. Stocker dérivés autorisés, identifiants et empreintes ; isoler originaux et métadonnées privées. Pas d'envoi automatique à un fournisseur ni de redistribution via les exports. Une indisponibilité Billboard bloque les résultats qui prétendent spécifiquement utiliser ce corpus, pas l'architecture ni l'étude des autres corpus.

### Jonction corpus pop ↔ traits : premier lot borné de 100 chansons (besoin r_6112756f, chantier 54, 22 décembre 2026)

Complément additif à la boucle F4 (corpus → mémoire) et à ADR-10 ; aucun objectif existant n'est retiré, aucune théorie du moteur n'est modifiée. Détail : [analysis/requirements/r_6112756f-2db6-4575-8a4b-29b6f586a9b5.md](analysis/requirements/r_6112756f-2db6-4575-8a4b-29b6f586a9b5.md). Rien de ce qui suit n'est livré à ce stade.

**Emplacement canonique (anti-duplication, opposable dès la première tâche).** Les données privées du corpus pop vivent à un seul endroit stable hors de tout dépôt : `~/projects/anamu-data/pop/`, structuré en `lot-01/` (chansons matérialisées — `items/<id>/{score.mid,lyrics.txt,lyrics-timed.tsv?}` au format de `corpus/pop/tools/materialize.py`, source de vérité unique) et `cache/` (reprise des requêtes Range, réutilisée telle quelle). Le chantier vérifie d'abord, par recherche bornée (nom du paquet et sha256 du manifeste, chemins déclarés et timeout explicite — jamais de balayage récursif non borné de la machine), si un exemplaire privé existe déjà : s'il existe, il est déplacé ou référencé à l'emplacement canonique, jamais recopié ni re-téléchargé ; sinon, seules les chansons du lot y sont matérialisées via `cache/`, fichiers confrontés aux sha256 du manifeste. Interdits absolus : toute copie des MIDI/paroles dans le dépôt, un worktree, `$TMPDIR` ou tout dossier éphémère. Le dépôt ne contient qu'un pointeur documentaire (chemin canonique, procédure, sha du manifeste). Toute acquisition future du corpus pop se fait dans ce même dossier.

**Composants (réutilisation, aucune réimplémentation).** (1) Sélection reproductible depuis le catalogue committed (`corpus/pop/manifest.json`, `entries/*.json.gz`, `sources.json`) : priorité `song_top5` en premier, étiquette de genre source `pop`, structure multicanale déclarée (`midi_inventory.sounding_channel_count ≥ 3`), sha du MIDI au manifeste ; ordre de prise déterministe publié (date de première observation Hot 100, artiste normalisé, titre, identifiant catalogue). Au bilan (22 décembre 2026, lecture bornée du catalogue) : 114 identités répondent aux trois premiers critères catalogue, sans doublon de sha MIDI entre elles, 63 avec `lyrics-timed.tsv` au manifeste — le lot de 100 est donc sélectionnable avant même matérialisation, sous réserve de la mesure sha-conforme. (2) Matérialisation bornée : extension additive de `materialize.py` par une sélection explicite d'identités (fichier de sélection committé), comportement par défaut inchangé (les 1 331 identités), refus d'une destination dans le dépôt conservé, cache Range réutilisé, confrontation sha/octets au manifeste avant écriture (comportement actuel). (3) Mesure de réconciliation en lecture seule, publiée avant toute analyse : comptages par rôle pour les 100 identités, octets totaux comparés aux sommes du catalogue, sha256 recalculés en streaming confrontés au manifeste (classes `ok`/`manquant`/`mismatch`/`extra`), doublons de sha entre chansons, effectifs par priorité Billboard, étiquette de genre source et année de première observation ; toute discordance nommée, jamais réparée silencieusement (les 22 candidats invalides du manifeste restent des refus nommés s'ils entraient dans le lot). (4) Analyse bornée : `analyse-piece` existant, un run lourd à la fois (verrou/enveloppe chantiers 42/43 : RAM/CPU ≤50 %, rapport ≤25 Mio), timeout explicite ≤60 s par chanson, sorties complètes seulement sous `$TMPDIR` imposé puis purgées ; temps, taille de rapport, taux d'échec nommé et rendement en traits par chanson publiés. (5) Projection bornée par chanson (seul livrable conservé dans le dépôt) : identifiant catalogue et sha256 du MIDI source ; métadonnées du catalogue (titre, artiste normalisé, priorité Billboard et sa preuve datée, étiquettes de genre source, dates déclarées avec statut de vérification) ; facettes légères des traits (kind/détecteur, comptes, médianes : tempo, métriques et changements, tonalité/mode, progressions d'accords, patrons de batterie et touches, rôle et ligne de basse, densités, motifs récurrents et répétitions mesurées, positions) ; métriques d'enveloppe du run et limites applicables. (6) Lookup : module mince nouveau (`analysis/anamu/pop_lookup.py`) consommant `trait_index.TraitIndex`/`search` existants sans casser `INDEX_SCHEMA_VERSION = anamu.trait-index/1` — les métadonnées pop (genre source, année de classement, artiste, preuve Billboard) transitent par un bloc additif de déclaration/pièce préservé par l'index construit depuis les projections (les rapports complets étant purgés, l'index du lot se construit depuis les projections, pas depuis les rapports). Deux sens, classement déterministe et explicable (aucun score LLM) : traits surreprésentés par genre/sous-genre source, année ou plage d'années, ou artiste présent dans le lot — toujours avec effectif de chansons concernées, médianes et lift vs reste du lot, jamais un pourcentage sans dénominateur ; inverse — chansons, artistes ou genres les plus proches d'un faisceau de traits, avec distances, effectifs et limites. Citation systématique : titre, artiste, sha256 du MIDI, preuve Billboard.

**Honnêteté des étiquettes (opposable).** Le genre est celui de la source de paroles (manifeste global : 566 `pop`, 132 autre, 633 inconnu ; 0 vérifié indépendamment) : tout sous-genre inféré (p. ex. clustering de traits) est publié comme inféré, avec méthode et incertitude, jamais comme genre vérifié. L'année de référence est la date de première observation au Hot 100 ; les dates de sortie originale déclarées restent non vérifiées ; le lookup par année dit « année de classement ». Les MIDI sont des transcriptions tierces : programmes GM indicatifs, canaux batterie non garantis, partie chantée non validée, appariement des paroles non relu — les traits dépendant de l'identification vocale sont pondérés ou exclus du lookup principal, limite publiée. Aucune segmentation détectée n'est nommée « couplet » ou « refrain » comme vérité : répétitions mesurées ; les noms de forme restent des interprétations datées, sourcées, révisables.

**Données / migrations / compatibilité.** Aucune migration : catalogue, manifeste, shards et `trait_index` v1 restent lisibles inchangés ; les projections portent leur propre `schema_version` additif ; `materialize.py` gagne une option de sélection bornée à comportement par défaut inchangé. Le dépôt ne reçoit que sélection, mesure, projections et pointeur documentaire — aucun passage musical ou textuel copié, conformément aux garanties existantes de `trait_index` (abstractions et citations seulement).

**Risques.** Copie ou multiplication accidentelle des données privées (mitigée par l'emplacement canonique unique, le refus de destination dans le dépôt déjà présent dans `materialize.py`, et un garde-fou de validation qui échoue si un `score.mid`/`lyrics.txt`/rapport complet du lot apparaît dans l'arbre committé) ; biais de sélection (titres les plus chartés, les mieux étiquetés, les mieux transcrits — publié avec le lot : les résultats décrivent ce lot, pas le Billboard entier) ; étiquettes de genre source non vérifiées prises pour des vérités (statuts portés par chaque projection et chaque réponse de lookup) ; coût d'enveloppe de 100 runs (mesuré par chanson et au total avant toute décision d'extension) ; indisponibilité des sources Range distantes (cache de reprise réutilisé ; échec explicite nommé, jamais de substitution silencieuse).

**Tests et validation.** Politique inchangée : aucune suite de tests unitaires nouvelle sans autorisation distincte ; validation par rejeu borné depuis les seules projections committées (questions canoniques période/artiste/faisceau de traits, effectifs et citations revérifiés sans accès aux données privées), mesures d'enveloppe publiées par run, et contrôle d'absence de données sources dans l'arbre. Aucun quota de traits ni de chansons au-delà du lot borné de 100.

**Refactoring.** Borné à l'option de sélection de `materialize.py`, au bloc métadonnées additif traversant `trait_index`, et au module mince `pop_lookup.py` ; pas de déplacement, pas de second index, pas de réimplémentation d'`analyse-piece`, de `trait_index` ou du catalogue.

### Extension corpus pop entier : cache dédoublonné, projection v2, étiquetage, tranches bornées et lookup humain (besoin r_084c2cb5, chantiers 55–59, 22 décembre 2026)

Complément additif à la section r_6112756f ci-dessus ; aucun objectif existant retiré, aucune théorie du moteur modifiée. Détail : [analysis/requirements/r_084c2cb5-f30e-42db-8b6c-de5123492e6a.md](analysis/requirements/r_084c2cb5-f30e-42db-8b6c-de5123492e6a.md). Rien de ce qui suit n'est livré à ce stade.

**Contribution à l'usage idéal (transversale aux cinq chantiers).** Le compositeur interroge la mémoire empirique pop en français ordinaire sur le corpus entier acquis — genre/sous-genre, période de classement, artiste, comparaison en tempo/métriques/batterie, faisceaux de traits humains — et reçoit des réponses reproductibles et citées (titre, artiste, sha256, preuve Billboard, source d'étiquetage), avec effectifs, médianes en unités humaines, limites et refus nommés, rejouables depuis les seules projections committées, sans passage copié d'une œuvre source. Chaque chantier y contribue par un seul objet : A la sobriété de stockage qui rend l'extension possible, B les valeurs observées qui rendent les réponses humaines possibles, C les étiquettes sourcées qui rendent les questions de genre possibles, D la couverture complète mesurée tranche par tranche, E le lexique et la fiabilité qui rendent les réponses lisibles et dignes de confiance.

**A — Cache (chantier 55).** Constat mesuré au bilan : 166 Mio de cache = `genius-clean.zip` de 162 Mio téléchargé en entier par `materialize.py` — téléchargement sans Range pour 47 chansons du lot — + 52 intervalles `main-*` disjoints de 3 990 513 o dont chaque groupe ajoute 65 535 o de bourrage et fusionne à ≤128 Ko près. Correction : intervalles nécessaires exacts par membre (`[offset, offset+30+len(name)+compressed_size)`), fusion seulement sur recouvrement/contact ; pour genius, Range de queue borné (EOCD + répertoire central) puis Range des seuls membres retenus (MIDI sélectionnés : 274 945 o compressés pour le lot, mesuré au bilan) et du jsonl d'appariement (11 042 767 o compressés). Invariant opposable : somme des fichiers du cache = union des intervalles, aucun doublon par sha. Purge de l'existant seulement après vérification sha256 streaming complète de `lot-01/` contre le manifeste committé ; premier mismatch = arrêt nommé, rien n'est purgé. `lot-01/` reste la seule copie des chansons à `~/projects/anamu-data/pop/`.

**B — Projection v2 (chantier 56).** Schéma additif `anamu-pop-projection/v2`, ≤65 536 o sérialisés par chanson, aucune liste de notes. Deux sources nommées par champ : agrégats MIDI-directs en une passe (tempo en bpm **et** µs/noire source — médiane, étendue, changements/positions — signatures métriques et positions, durée en secondes via carte de tempo, classes de hauteur, histogramme de touches canal 9, patron rythmique de basse par méthode publiée, densités/étendues/vélocités par canal) et comptes de traits par détecteur + répétitions mesurées extraits du rapport avant purge. Tonalité/mode/degrés seulement si l'analyse les porte ; tout absent = `non_porte` nommé à raison fermée, jamais estimé. Dépassement de budget = refus nommé `projection_v2_trop_volumineuse` compté. Rejeu sur le lot de 100 depuis `lot-01/` (cache sha inchangé) et comparaison v1→v2 champ par champ avant toute analyse de masse.

**C — Étiquetage (chantier 57).** Taxonomie versionnée publiée en tête (pop et sous-genres, rock, country, rb/soul, rap/hip-hop, dance/électronique, folk, jazz, autres nommés ; sous-genres à critères musicaux écrits avec cas limites nommés). Annotations au schéma fermé {valeur, sources précises résolubles dans le catalogue committé, méthode ∈ règles automatiques / assistant LLM relu par un humain / annotation humaine, annotateur, date, confiance} ; désaccords conservés comme annotations concurrentes datées. Couverture fermée des 1 331 identités : genre+sous-genre documentés ou `inconnu_motive` à raison de la liste fermée publié et compté ; échantillon de contrôle stratifié relu, taux d'accord et désaccords classés publiés. Le schéma vaut pour toute acquisition future (outil sur catalogue courant, rien de codé pour les seules 1 331).

**D — Corpus entier par tranches (chantier 58).** Pilote de 25 chartées restantes fixant la taille bornée (≤100 chansons, ≤30 min cumulées) sur mesures réelles ; ordre charté (`song_top5`/`song_top10` restants : 340) puis catalogue d'artistes (891) ; par tranche : sélection publiée, matérialisation dans `lot-01/` seul via le cache A, réconciliation sha avant analyse, runs `analyse-piece` séquentiels sous l'enveloppe existante (≤60 s, ≤25 Mio, RAM/CPU ≤50 %), projection v2 seule conservée, rapports purgés un à un ; mesures par tranche publiées (projetées, refus par cause — les 22 invalides restent des refus nommés —, temps médian/total et queue, taux d'échec). Arrêt chiffré : taux de refus > max(2× pilote, pilote + 0,10), dépassement de plafond, ou >30 min cumulées → arrêt nommé et tranches suivantes bloquées. Réconciliation finale en partition exacte des 1 331.

**E — Langage humain et fiabilité (chantier 59).** Lexique opposable par famille (rythme/métrique, hauteur/harmonie, batterie, basse, densité, répétition/forme mesurée, voix) : nom français, définition relue contre le code du détecteur (fichier cité), sens à l'écoute, formulation-type ; inventaire fermé des couples exposés, couverture complète exigée ; aucune traduction fidèle → nom technique conservé avec limite écrite, aucune métaphore, répétitions jamais couplet/refrain comme vérité. Fiabilité : facette portée par <3 chansons du groupe exclue des lignes principales (bloc `effectif_unitaire` descriptif séparé), seuils revus à la hausse pour le corpus entier et publiés dans chaque réponse, effectifs k/N groupe et reste partout, refus sous seuil sans lift. Rendu : français d'abord (noms, comptes, bpm/secondes/mesures), codes en citation de fin ; genre/sous-genre avec source/méthode/confiance du chantier C.

**Données / migrations / compatibilité.** Aucune migration destructive : catalogue, manifeste, shards, `trait_index` v1 et projections v1 du lot restent lisibles ; v2 est un schéma additif séparé (lot : `projections-v2.json` ; corpus : shards `tranche-*.json` sous `corpus/pop/projections-v2/`). `materialize.py` garde son contrat (destinations hors dépôt, sha avant écriture, `--selection`, défaut 1 331 identités) ; seuls le calcul d'intervalles et le régime genius changent. `pop_lookup.py` garde ses commandes, codes de sortie et JSON machine ; le rendu humain est additif et les empreintes du rejeu r54 supersédées par les nouveaux seuils sont nommées comme telles dans le rejeu humain E11. Le dépôt ne reçoit que mesures, schéma, projections bornées, taxonomie, annotations, lexique et empreintes.

**Risques.** Purge du cache sur discordance sha manquée (mitigée : vérification streaming complète avant purge, arrêt au premier mismatch) ; disponibilité réseau Range des sources distantes pendant D (cache A réutilisé, échecs nommés par tranche) ; dérive d'étiquetage assistant hors taxonomie (contrainte au vocabulaire publié, relecture humaine nommée, désaccords publiés) ; lexique qui sur-interprète un détecteur (relecture contre le code, repli technique) ; coût total de D (~1 231 chansons aux temps mesurés du lot) maîtrisé uniquement par le découpage en tranches reprenables et ses arrêts chiffrés.

**Tests et validation.** Politique inchangée : aucune suite unitaire nouvelle sans autorisation distincte. Validation par rejeu borné depuis les seuls artefacts committés et gardes dédiées (`r55_pop_cache_guard`, `r56_pop_projection_v2_guard`, `r57_pop_genre_guard`, `r58_pop_corpus_guard`, `r59_pop_lookup_humain_guard`), chacune avec contre-cas rouge synthétique quand elle verrouille un invariant ; mesures de temps/coût publiées par étape et tranche, rejouées avant/après pour le cache (A) et la couverture (B).

**Refactoring.** Borné à `materialize.py` (intervalles exacts + genius par Range), à l'outil d'audit/purge du cache, au module `pop_projection_v2.py`, aux outils d'étiquetage sous `corpus/pop/tools/`, au runner de tranches et au rendu/seuils de `pop_lookup.py` ; pas de déplacement, pas de second index, pas de réimplémentation d'`analyse-piece`, de `trait_index` ou du catalogue committé.

### 7. Réalisation sonore et analyse du signal

La représentation musicale symbolique n'est pas l'audio. Maintenir trois niveaux : notation/intention, performance (événements exécutés avec timing et expression), rendu (signal et chaîne de production). Des liens d'alignement versionnés relient leurs coordonnées quand ils sont observables.

Pipeline de référence : partition/événements → interprétation → performance MIDI ou contrôle de synthèse → synthétiseurs/échantillons → pistes audio → graphe de bus/effets/automations → master PCM → analyse signal → révision. Envisager en premier un rendu hors temps réel avec synthèse algorithmique simple ou adaptateur SoundFont licencié ; aucune dépendance à un service neuronal ou à un plugin propriétaire. Le lecteur SpessaSynth du site n'est pas le moteur audio Python ; un partage de ressources licenciées ou un adaptateur est envisageable, pas imposé.

Pour le parcours vocal, prévoir un contrat de backend chanté distinct du rendu instrumental : phonèmes/syllabes alignés, langue, hauteurs et durées, courbes de phonation et de dynamique, capacités et provenance des ressources. Explorer une synthèse algorithmique locale (par exemple source-filtre) lorsque faisable ; la technologie définitive dépend de la preuve musicale et des licences. Une piste-guide jouée par un instrument ne constitue pas une réalisation chantée et ne suffit pas à G08. Si le backend vocal manque, signaler le blocage précisément sans empêcher les parcours instrumentaux et prosodiques.

Graphe de production acyclique par défaut (feedback uniquement via effet explicitement borné et retardé) ; formats de pistes, fréquence d'échantillonnage, canaux, gain, pan, envois, bus, latence, automation et références d'assets explicites. Mesurer niveau, crêtes, spectre, dynamique, masquage proxy, équilibre et spatialisation selon capacités réelles. Préserver headroom et signaler clipping ; aucun objectif de loudness unique. Le rendu vocal synthétique ou phonémique, quand disponible, ne prouve pas une diction humaine naturelle ni une faisabilité réelle ; distinguer paroles, prosodie, articulation, voix de rendu et jugement d'écoute. Les plugins externes éventuels s'exécutent hors du processus critique avec capacités déclarées et limites de ressources ; aucun code tiers arbitraire soumis par un client.

## Données / modèles

### Représentation canonique progressive

Ne pas imposer une conversion destructrice de tous les formats ni créer une classe géante. Utiliser des objets Python typés (dataclasses immuables aux frontières, enums et protocoles), avec un codec JSON documenté. Réutiliser les modèles/coordonnées existants chaque fois qu'ils couvrent la sémantique. Les noms ci-dessous définissent le contrat logique cible ; le mapping exact est à établir avec le code en place.

| Objet | Champs et invariants essentiels |
| --- | --- |
| Project / Revision | IDs opaques, révision parent (ou parents si fusion explicite), versions moteur/schéma/savoir, références aux objets et artefacts ; snapshot immuable après commit. |
| MusicalDocument | Œuvre/réalisation, parties, pistes, couches symbolique/performance/audio/texte, systèmes de coordonnées, contexte et liens explicites ; objets absents admis. |
| Span / Anchor | Horloge, intervalle demi-ouvert [start,end), portée (voix/partie/groupe), identité de l'événement si ponctuel. Une portée globale est explicite. |
| Note / Event | ID stable, onset/durée, hauteur ou type sonore, graphie si connue, voix/partie si attestée, articulation, dynamique et source. Une percussion n'est pas forcément une hauteur. |
| Pitch / Tuning | Hauteur écrite, sonnante, système d'accordage, éventuellement fréquence ou cents, classe relative au cadre ; pas de modulo 12 implicite. |
| TimeMap | Rationnels exacts pour temps noté, PPQ/ticks source, tempo, métriques, positions d'exécution, échantillons et conversions déclarées ; mesures irrégulières et anacrouses admises. |
| StructuralUnit | Cellule, motif, phrase, section, voix, texture, réduction ; parents et relations typées, chevauchements et alternatives possibles. |
| Context / StyleFrame | Cadres théoriques et culturels, instrumentation, langue, accordage, usages, conditions ; degré de certitude et source. |
| Intent | Objectif musical, portée, autorité (humain, délégué), statut, priorité, paramètres ; distingue intention déclarée et hypothèse d'intention. |
| Constraint / Preference | Prédicat ou évaluateur identifié/versionné, paramètres, portée, type strict/préférence/convention, politique d'inconnu et priorité. Pas de code client arbitraire. |
| Lock | Cible ID ou portée et type de protection (objet, champs, contenu, structure), révision d'origine ; contrôler modifications directes et effets indirects, suppression et déplacements. |
| Observation / EvidenceItem | Fait encodé ou dérivé, données et coordonnées, version d'entrée, algorithme, qualité/limites ; distinct de l'interprétation. |
| Claim / KnowledgeAssertion | Proposition conditionnelle, portée, statut épistémique, appuis, objections, alternatives, source/version, état de revue. Assertion générale distincte d'une conclusion sur une révision. |
| Proposal / Patch | Base, opérations d'édition typées, préconditions, modifications proposées, dépendances et effets attendus, évaluations, auteur stratégique. |
| Evaluation / Conflict | Statut satisfait/violé/inconnu/non applicable, niveau, portée, éléments explicatifs, alternative/relaxation possible ; mesures et unités déclarées. |
| CorpusItem / Feature / Pattern | Identité d'œuvre/version/fichier, source, droits, couverture, extracteur/version, scope, features et incertitude, dérivés autorisés. |
| MemorySolution | Abstraction paramétrée, contexte d'origine, contraintes, stratégie de réinstanciation et provenance. |
| Performance / AudioGraph | Événements exécutés, routing, nœuds et paramètres, enveloppes, automation, assets, format audio, liens vers symbolique et alignements. |
| Run / Artifact | Entrées, paramètres, seed, versions, budgets, état, traces, sorties par ID/empreinte, erreurs et limites. |

Temps noté en fractions exactes (JSON explicite numérateur/dénominateur), temps de performance en unités déclarées, audio en indices d'échantillons ; ne pas aligner arbitrairement des horloges. Conserver provenance MIDI, MusicXML et autres formats ; ne jamais inférer une voix ou graphie exacte du seul canal MIDI. Les liens de partition et de performance peuvent être plusieurs-à-plusieurs (ornements, répétitions, ornements réalisés). Des identifiants stables survivent aux modifications d'une note ; duplication ou scission crée de nouvelles identités avec `derived_from`.

Un résultat d'interprétation porte un cadre, des observations sources et sa portée maximale ; le degré de confiance n'est pas implicitement probabiliste. `unknown`, `not_provided`, `provided_not_interpreted`, `not_applicable` et `no_matching_observation` sont des états distincts. Les sorties ne comblent pas les données manquantes par défaut. Les catégories de preuve des cours (MIDI_DIRECT, MIDI_PROXY, AUDIO_REQUIRED, CONTEXT_REQUIRED, NOT_MUSIC_ALGORITHM, UNKNOWN) restent utiles.

### Sémantique opérationnelle des protections

Un verrouillage de note protège par défaut les valeurs et l'identité des événements sélectionnés, y compris leur suppression ; il n'interdit pas automatiquement les insertions d'autres événements autour d'eux. Un verrouillage de contenu ou de structure d'une portée peut, en revanche, interdire explicitement l'ajout, le déplacement ou la suppression d'éléments dans cette portée. Distinguer verrouillage de coordonnées notées et verrouillage de coordonnées d'exécution : une modification de tempo peut préserver l'un et changer l'autre. Les commandes de verrouillage/déverrouillage restent distinctes des propositions musicales. Les effets indirects d'une modification (par exemple une transposition de partie ou un changement d'accordage) sont vérifiés à l'adoption, pas seulement les champs directement édités.

### Édition et persistance

- Snapshot/révision immuable avec parent et patch ; journal minimal des choix (adoption/rejet/modification), verrouillages et intentions. Sauvegarde atomique et possibilité de reconstruire l'état. Historique append-only ; undo crée une révision restaurée, ne supprime pas l'historique. Révisions divergentes explicitement nommées.
- Implémentation initiale en mémoire pour la bibliothèque et les parcours reproductibles ; adaptateur SQLite + stockage fichiers par empreinte pour sessions persistantes et travaux. SQLite est une décision de simplicité, non un format public. Les connaissances compilées sont versionnées séparément et figées pour un run. Pas de migration implicite d'une révision vers un nouveau savoir.
- Contrôle de concurrence optimiste sur expected_revision_id : si la tête a changé, retourner conflit et nouvelle tête ; ne pas rebaser une proposition automatiquement. Une fusion explicite doit recalculer verrouillages, préconditions et dépendances. Un travail en cours sur ancienne révision peut finir mais ne peut l'adopter comme tête sans contrôle.
- Cache dérivé indexé par entrées, portée, versions opération/savoir/contexte et paramètres ; invalidation explicite, résultats reproductibles hors cache. Privilégier snapshots partageant leurs objets et patchs plutôt que des copies massives pour la recherche.
- Stocker blobs audio/notation, rapports volumineux et mémoire empirique séparément du journal. Éviter d'insérer des fichiers audio entiers en JSON. Politique de rétention/export explicite, nettoyage des candidats temporaires, protection des originaux de corpus. Migrations de schémas versionnées, sauvegarde préalable et compatibilité de lecture documentée.

## Flux

### F1 — Import et analyse intégrée (G01, G02, G07)

1. L'adaptateur lit une entrée et renvoie document + modalités + limites + empreinte ; si plusieurs formats sont présents, conserver sources et alignements séparés.
2. Le service crée une révision, choisit cadre et objectifs d'analyse, demande les opérations pertinentes plutôt que d'invoquer tous les détecteurs pour chaque question fine.
3. Les opérations émettent observations, interprétations et preuves ; le graphe réunit plusieurs échelles et routes alternatives. Les tâches bloquées restent visibles.
4. Le coordinateur confronte lectures concurrentes et réexamine les conclusions affectées ; il s'arrête selon budget, conserve hypothèses et objections.
5. Le client récupère rapport, observations filtrables, relations et explications, y compris absence de données nécessaires. Le parcours historique conserve son format.

### F2 — Cocomposition descendante et ascendante (G03, G04, G05)

Exemple directeur : un client fournit une mélodie et la verrouille, demande une phrase puis une section et exprime un cadre harmonique, un objectif de tension et une préférence de texture. Le plan formel propose des points d'arrivée et contraintes locales. Les agents élaborent plusieurs harmonisations, développements et répartitions de rôles. L'analyse de ces candidats peut détecter que le rythme réel de la mélodie ou une note verrouillée empêche la cadence envisagée. Une alternative de phrase ou de plan compatible est proposée (révision ascendante). Le moteur évalue les mêmes relations que pour une œuvre importée, produit des propositions distinctes et des compromis localisés. Le client choisit ; l'adoption vérifie à nouveau la base et les contraintes.

Si l'intention initiale exige strictement une cadence incompatible, le moteur conserve le verrouillage et retourne un conflit ou une recherche non résolue, avec les relaxations possibles soumises au compositeur. Une préférence de cadence peut être relâchée selon sa politique explicite. Les éléments délégués peuvent être adoptés automatiquement seulement dans les limites de délégation spécifiées.

### F3 — Révision et transformation incrémentale

Le client envoie une modification typée (ex. changement d'instrumentation ou remplacement d'un motif) avec la révision attendue. Le service valide droits de modification et invariants. Le graphe invalide les observations et décisions dépendantes (ex. registre, texture, équilibre, partie de la forme) et préserve les résultats indépendants. Le coordinateur réanalyse, propose des corrections, compare le delta avant/après. Si une décision de niveau supérieur doit être changée, distinguer choix délégué et choix humain. Les résultats portent la nouvelle révision ; les anciennes conclusions restent consultables mais obsolètes.

Exemples discriminants d'invalidation à employer dans les premières verticales, sans créer une suite de tests supplémentaire :

| Modification | Résultats à réexaminer | Résultats potentiellement conservés |
| --- | --- | --- |
| Tempo ou carte d'horloge | Conversions en secondes, microtiming relatif, alignement et rendu audio | Intervalles symboliques, transformations de hauteurs indépendantes |
| Nouvelle attribution de voix | Conduite des voix, lecture de cadence, texture et contraintes de registre | Attaques encodées et classes de hauteurs non modifiées |
| Nouvelle préférence stylistique | Applicabilité des conventions, classement des candidats, interprétations dépendantes | Observations encodées et contraintes strictes inchangées |

Les dépendances effectivement lues priment sur ce tableau. Pour des tâches indépendantes exécutées en parallèle, fusionner les résultats dans un ordre stable ; vérifier la révision et les versions lues avant de publier une conclusion. Si une dépendance a changé pendant le calcul, l'ancien résultat reste historique ou est recalculé : il ne remplace pas silencieusement le nouveau.

### F4 — Corpus vers mémoire (G06)

Manifest autorisé → groupement par œuvre/variante → extraction versionnée par opérations communes → contrôle qualité et couverture → statistiques et hypothèses → confrontation sur données distinctes → mémoire abstraite consultable. Lors d'une composition, recherche par contexte/intention, instanciation et transformation par noyau, évaluation et contrôle de proximité ; les candidats sont des propositions et non des passages copiés. Une découverte utile peut enrichir le catalogue de stratégies après revue, sans altérer silencieusement les assertions académiques ni les résultats historiques.

### F5 — Du symbolique au son et retour (G08)

Après adoption ou sur une proposition explicitement sélectionnée, produire performance et plan de production, puis rendre les pistes et bus. Mesurer l'audio, relier les mesures à leurs fenêtres et aux événements connus via alignement, proposer des ajustements de jeu, orchestration ou mixage. Conserver l'intention, la chaîne, les paramètres, les versions des synthétiseurs/effets et les limites. Si aucune donnée de signal n'est disponible, retourner le plan symbolique sans présenter de résultat audio. Un parcours vocal combine texte, segmentation syllabique, rythme, hauteurs, souffle, interprétation et rendu disponible avec limites explicites.

## Décisions structurantes

| ID | Décision cible | Raison / alternative |
| --- | --- | --- |
| ADR-01 | Monolithe modulaire Python, évolution du package actuel | Réutilisation, coûts bas, communication in-process ; pas de microservices ni réécriture. Isoler workers audio/corpus lorsque nécessaire. |
| ADR-02 | Noyau musical commun avec opérations asymétriques | Évite duplication analyse/création et fausse inversibilité. |
| ADR-03 | Graphe logique multi-projections, cycles de savoir autorisés | P0 préservé ; invalidation et preuves distinctes ; pas de dépendance à Neo4j ou autre infrastructure. |
| ADR-04 | Révisions immuables, patchs, verrouillages contrôlés centralement | Contrôle humain, traçabilité, concurrence et annulation ; pas d'état mutable partagé entre agents. |
| ADR-05 | Agents spécialisés algorithmiques et coordinateur borné | Priorité au symbolique, recherche inspectable ; pas de LLM obligatoire ni négociation opaque. |
| ADR-06 | Évaluation multidimensionnelle, contraintes strictes séparées | Une note globale ne doit pas masquer les violations ou l'incertitude ; style ≠ loi universelle. |
| ADR-07 | API Python canonique + REST/JSON HTTP versionné (OpenAPI), serveur facultatif | Utilisable localement et depuis n'importe quel langage ; pas de protocole binaire imposé. FastAPI + serveur ASGI proposés en extra facultatif ; pas de logique musicale dans le framework. |
| ADR-08 | SQLite et fichiers d'artefacts pour première persistance, adaptateur mémoire | Pas d'infrastructure lourde ; remplacer l'adaptateur si déploiement multi-instance le requiert. |
| ADR-09 | Modalités distinctes, temps explicite, import/export à pertes déclarées | Évite de confondre son, partition, performance et contexte ; respecte traditions non occidentales. |
| ADR-10 | Empirique contextualisé, mémoire abstraite et séparation des droits | Billboard enrichit mais ne définit pas le goût ; corpus privé non requis pour démarrer. |
| ADR-11 | Rendu audio hors temps réel d'abord, plugins optionnels | Éviter de faire du temps réel/DAW un préalable ; mesurer avant optimisation. |
| ADR-12 | Migration verticale, validation selon Definition of Done | Ne pas attendre un framework général ; pas de quota arbitraire ni nouvelle autorisation implicite pour tests/CI. |

Ces décisions fixent des défauts raisonnables pour le planificateur, sans prétendre que les dépendances proposées sont déjà installées. Pas de valeur arbitraire de latence, nombre de candidats, taux de réussite, mémoire ou qualité garantie. Les budgets opérationnels sont configurables ; mesurer sur des parcours réels avant de fixer des objectifs de performance.

### Interfaces produit : analyse d'une pièce et génération guidée par prompt (besoin r_32fc577b, 20 décembre 2026)

Complément additif à ADR-01…12 ; aucun objectif existant n'est retiré. Le détail et les tâches sont dans [analysis/requirements/r_32fc577b-fa04-41c7-9e95-3ecb351195a1.md](analysis/requirements/r_32fc577b-fa04-41c7-9e95-3ecb351195a1.md). Rien de ce qui suit n'est livré à ce stade.

**Composants.** (1) Couche produit d'analyse au-dessus de `engine.analyse`/`run_detectors` et des opérateurs `anamu.*` : schéma de traits, assemblage multi-échelles avec déduplication par identité de preuve, rendu doctoral (projection markdown des seuls traits). (2) CLI produit `anamu-analyze analyse-piece` (délègue à `cli.py` existant ; `analyse` historique inchangée). (3) Pour la génération, dépendante de (1) : adaptateur prompt→`Intent` (LLM optionnel en frontière, noyau valideur), index de traits des analyses produites — complété, si la pièce inspirante visée n'y figure pas encore, par une analyse à la demande via (1) avant indexation (recherche déterministe, provenance, alerte de similarité), planificateur réemployant les opérateurs communs, réalisation symbolique + boucle de réanalyse via (1), backend de rendu sonore par piste, utilitaires de mixage mesurés, et paquet de révision humaine. Le LLM ne produit ni notes ni verdicts musicaux : uniquement des paramètres d'`Intent`/de recherche validés.

**Données.** Nouveaux objets versionnés, additifs : `Trait` (kind, portée/coordonnées explicites, preuves, alternatives, limites, concept_ids, opérateur+version, empreinte d'entrée), `DoctoralAnalysisReport` (JSON source, markdown dérivé), `GenerationIntent`, `GenerationPlan`, `RenderGraph`/`MixGraph` (pistes, paramètres de synthétiseur/effets, mesures), `ListeningReview` (verdict humain daté, par pièce et par instrument). Les états `unknown`/`not_provided`/`not_applicable` restent distincts ; aucun blob audio en JSON.

**API.** CLI : `anamu-analyze analyse-piece <fichier> [--score|--audio|--context] [--out DIR] [--format json|md|both]` et, pour l'outil 2, une commande de génération (ex. `anamu-compose --prompt …|--intent fichier.json [--no-llm] [--seed] [--out DIR]`) produisant un dossier de run complet. La façade `AnaMuClient` reste le contrat primaire ; le CLI délègue, sans logique musicale propre, conformément au tableau des frontières du §1. Codes d'erreur explicites par étape ; pas de succès simulé quand une modalité, l'index de traits ou le verdict humain manque.

**Migrations et compatibilité.** Aucune migration de données ni de schéma existant : le `report.json` v1 et la commande `analyse` sont conservés à l'identique ; le nouveau rapport porte son propre `schema_version`. Seuls fichiers centraux touchés : `cli.py` (nouvelle sous-commande), `pyproject.toml` (entrée CLI de génération éventuelle, extra audio **optionnel**), `.gitignore` (`.env`). Aucun code ni aucune branche retiré.

**Risques.** Hallucination LLM (neutralisée par validation de schéma + réalisation par le noyau + réanalyse) ; secrets `.env` (gitignoré, noms seuls dans `.env.example`, valeurs jamais journalisées, fournisseur/modèle tracés au run) ; similarité et droits des œuvres inspirantes et des ressources sonores (provenance, abstractions seulement, licences vérifiées avant tout rendu, aucun sample non licencié) ; qualité sonore subjective (décision de stack par écoute comparative, `ListeningReview` humaine obligatoire — sans verdict le rendu est « en attente », jamais accepté) ; divergence « analyse complète » au registre vs limites du code (la revendication se fonde sur les traits produits, jamais sur le seul CLI).

**Tests et validation.** Politique inchangée : parcours musicaux réels relus (pièces du dépôt, confrontations publiés, écoutes), aucun nouveau jeu de tests unitaires sans autorisation distincte, workflows musicaux dédiés seulement si le local est impossible. Il n'y a ni quota de traits/pièces ni taux de réussite cible.

**Refactoring.** Borné aux adaptateurs ci-dessus : pas de déplacement massif, pas de seconde théorie dans les CLI ; la dette de convergence des types musicaux est contournée par conversions explicites aux frontières et reste déclarée.

### Production compacte, bornée et auto-nettoyante des rapports (besoin r_e5b471f9, 20 décembre 2026)

Complément additif à ADR-01…12 et à la section précédente ; aucun objectif existant n'est retiré, aucune théorie musicale ni le rendu doctoral ne changent de contenu. Le détail et les tâches sont dans [analysis/requirements/r_e5b471f9-4c74-4873-8e38-63afe1f6fe3b.md](analysis/requirements/r_e5b471f9-4c74-4873-8e38-63afe1f6fe3b.md). Rien de ce qui suit n'est livré à ce stade ; interdiction maintenue de relancer une analyse d'œuvre complète sous l'ancien régime avant le codec compact.

**Composants.** (1) Codec compact additif sous `analysis/anamu_analysis/` (extension versionnée de `traits.py` ou module dédié) : table unique de notes/contextes définis une fois, identifiés par empreinte du contenu canonique complet ; relations et traits réduits à des références + propriétés propres. (2) Adaptateur de lecture expansant les références vers les objets logiques historiques, pour tous les consommateurs actuels (`traits.loads`, rendu doctoral, validations qui relisent `report.json`). (3) Helper d'espace de run (`run_workspace`) : racine imposée unique (`$TMPDIR` résolu sur le chemin imposé du projet), sous-dossier par run, purge par défaut, quota avec éviction des plus anciens, verrou consultatif de run lourd. `cli.py` délègue écriture et espace de run à ces composants ; `engine.py`/détecteurs non modifiés dans leur sémantique.

**Données.** Nouveau format sous `schema_version` propre et additif ; le report v1 (`schema_version: 1`) et le doctoral `anamu.doctoral-analysis/1` restent lisibles inchangés. La table de contextes est une donnée de sérialisation dérivée du même run (jamais une seconde source de vérité musical) : son expansion doit redonner canoniquement l'original. Aucun blob audio en JSON (inchangé).

**API.** Défaut d'écriture JSON compact (sans indent) pour les rapports complets ; pretty-print seulement en option explicite bornée en taille. Conservation d'un run temporaire seulement sur opt-in (`--keep`) ; quota, racine temporaire et politique de concurrence réglables par variables d'environnement documentées. Un second run lourd concurrent est sérialisé ou refusé avec motif explicite ; les parcours légers ne sont pas verrouillés. Aucun nouveau transport ; les clients existants reçoivent les objets expansés.

**Migrations et compatibilité.** Aucune migration des rapports, preuves ou données existants. Coexistence en lecture v1 + `/1` + compact ; le basculement du défaut d'écriture n'intervient qu'avec l'adaptateur et la preuve d'équivalence. Migrations des scripts de validation limitées au périmètre 40/42 inventorié ; le reste est un backlog explicite, pas une réécriture massive.

**Risques.** Perte sémantique par clé d'interning incomplète (neutralisée par contenu canonique complet + comparaison expansion == original bloquante) ; lecteurs oubliés face aux références (inventaire des lecteurs avant bascule) ; éviction d'une preuve conservée (exclusion explicite des runs marqués, preuves datées hors espace temporaire) ; verrou orphelin après run tué (expiration/reprise explicite) ; mesure RAM dépendante de la plateforme (mécanismes disponibles, limites déclarées, aucune garantie chiffrée nouvelle). Le diagnostic opencode de l'hôte et la rotation correspondante sont hors dépôt : AnaMu borne ses propres journaux et documente l'exigence hôte sans la prétendre livrée.

**Tests et validation.** Politique inchangée, avec l'autorisation distincte et bornée de ce besoin : un script de validation dédié mesure la taille produite sur les deux plus gros opéras (échec > 25 Mo), temps et RAM pic, en runs sérialisés uniques après codec compact, et publie les métriques. Pas de suite de tests unitaires nouvelle, pas de modification de la CI documentaire. L'équivalence canonique expansion/original et le markdown doctoral inchangé sont les preuves musicales de non-régression de représentation (pas de théorie nouvelle à valider).

**Refactoring.** Borné aux émetteurs/lecteurs inventoriés : pas de déplacement des détecteurs, pas de seconde théorie dans le codec — le codec ne fait que projeter et référencer des contextes déjà produits. Dette assumée : coexistence transitoire de trois formats en lecture, résorbée par l'adaptateur unique.

### Plafonds d'exécution RAM/CPU ≤ 50 % (besoin r_6ed9a5b3, 21 décembre 2026)

Complément additif à la section précédente ; aucun objectif existant n'est retiré, aucune théorie musicale, aucun format de rapport ne change. Le détail et les tâches sont dans [analysis/requirements/r_6ed9a5b3-f4df-4552-873d-cb8f239690d8.md](analysis/requirements/r_6ed9a5b3-f4df-4552-873d-cb8f239690d8.md). Rien de ce qui suit n'est livré à ce stade ; interdiction maintenue de relancer 42.6 ou tout run lourd d'œuvre complète hors enveloppe bornée (constat : confrontation d'équivalence mesurée à 4,8 Gio / 97 % CPU, machine figée deux fois).

**Composants.** (1) Enveloppe d'exécution bornée (`analysis/anamu_analysis/resource_caps.py` proposé, adossée à `run_workspace`) : détection au démarrage de la RAM totale (`MemTotal`) et de la capacité CPU (affinité), calcul des plafonds, exécution de la commande lourde, collecte des pics et traduction des statuts d'arrêt en échec nommé. (2) Voie primaire cgroup v2 : `systemd-run --user --scope -p MemoryMax=<50 % MemTotal> -p MemorySwapMax=0 -p CPUQuota=50%` — scope sans unit file, stdout/env/cwd hérités, OOM confiné au scope, pas de swap storm. (3) Repli superviseur quand systemd-run/cgroup v2 est indisponible : sondage borné de l'arbre de processus (RSS+Swap, temps CPU) et arrêt SIGTERM→SIGKILL borné du groupe ; garantie déclarée comme surveillance/arrêt, jamais comme plafond noyau. (4) Garde CLI existante (`guard_heavy_run`, verrou flock, refus) conservée mais corrigée : la classification « lourd » se fait par parcours (analyse/analyse-piece sur œuvre complète, confrontation déclarée lourde), plus par la seule taille d'entrée — l'estimation `input_bytes × 64` et le seuil léger 512 Kio ne peuvent plus exonérer les opéras de 48–56 Ko ni les scripts chargeant plusieurs rapports expansés.

**Données.** Aucune donnée musicale nouvelle. Les métriques d'exécution (caps calculés, mécanisme réel, pic RAM en octets et % MemTotal avec source nommée `memory.peak`/`ru_maxrss`, CPU pic/moyen en % de capacité, temps mural, statut/motif d'arrêt) sont une donnée de run sous l'espace imposé, au même titre que les métriques taille/temps/RAM déjà publiées par `compact_report_budget.py` — extension de ce tableau, pas un second registre.

**API.** Aucun transport nouveau. Le CLI (`analyse`, `analyse-piece`) exécute ses parcours lourds sous enveloppe ; fractions RAM/CPU configurables par env/flags avec **refus explicite au-delà de 0,5** pour un run lourd ; `--allow-parallel-heavy` ne lève que la sérialisation, jamais les plafonds ; en échec de cap, sortie explicite nommée (code distinct documenté par la tâche d'intégration), aucun rapport partiel promu (promotion seulement en succès). Les scripts de validation du périmètre 40/42 consomment la même enveloppe ; les ~100 scripts historiques restent en backlog inventorié, pas de réécriture massive.

**Migrations et compatibilité.** Aucune migration de rapports, preuves ou données ; formats v1/doctoral/compact inchangés et toujours lisibles. Seul comportement nouveau hors échec explicite : un run lourd peut être arrêté en cours de route au-delà des plafonds, et les résumés portent les pics mesurés. L'exigence que l'orchestrateur hôte invoque l'enveloppe pour toute commande lourde est documentée comme dépendance externe (hors dépôt), au même titre que le diagnostic opencode déjà traité en 42.4.

**Risques.** OOM silencieux côté Python (neutralisé par la traduction du statut du scope en échec nommé + `memory.peak`) ; pic CPU instantané multi-thread sous un quota moyen (méthode de mesure publiée avec les métriques, critère sur le pic `cpu.stat` rapporté à la fenêtre) ; indisponibilité systemd-run en CI (repli superviseur, limite déclarée) ; contournement par lancement nu hors CLI (fermé dans le périmètre par l'intégration + grep de validation, fermé côté hôte par le contrat documenté) ; classification « lourd » trop large bloquant les parcours légers (lecture/expansion de rapports et petites pièces pédagogiques explicitement hors verrou).

**Tests et validation.** Politique inchangée, avec l'autorisation distincte et bornée de ce besoin : validation dédiée sur les deux plus gros opéras désignés (runs sérialisés uniques sous enveloppe, pics RAM/CPU ≤ 50 % publiés, sonde de réactivité pendant le run) et dépassement forcé de test (enveloppe réduite sur synthétique, arrêt propre observé) — jamais de gel accepté comme résultat. Pas de suite de tests unitaires nouvelle, pas de modification de la CI documentaire. Les critères sémantiques de 42.6 sont inchangés ; seule son exécution devient bornée.

**Refactoring.** Borné à l'enveloppe, à la garde/classification de `run_workspace`/`cli.py` et au script de budget : aucun détecteur ni opérateur modifié, aucune sémantique de rapport touchée. Dette assumée : coexistence enveloppe dure / repli superviseur selon l'hôte, résorbée par la déclaration du mécanisme dans chaque résultat mesuré.

### Scan léger en une passe, expansion paresseuse et budgets temps/taille (besoin r_5f175830, 21 décembre 2026)

Complément à la section précédente et au chantier 42 ; aucun objectif existant n'est retiré, aucune théorie musicale ne change de contenu. Le détail et les tâches sont dans [analysis/requirements/r_5f175830-2ecb-4231-834b-c1a1351d64cf.md](analysis/requirements/r_5f175830-2ecb-4231-834b-c1a1351d64cf.md). Rien de ce qui suit n'est livré à ce stade ; **gel maintenu : aucun nouveau module détecteur tant que la porte ≤ 60 s / ≤ 25 Mio n'est pas tenue sur les deux plus gros opéras**, et les runs lourds des chantiers 40/41 restent subordonnés à cette porte (validation opéras mise à jour du chantier 42).

**Composants.** (1) **Passe de scan** (nouvelle couche type `analysis/anamu_analysis/scan.py`) au-dessus de `engine.analyse` (`engine.py:14`) et `run_detectors` (`detectors.py:2302`) : lecture MIDI unique, émission des seuls traits retenus (detector+version, kind, `concept_ids`, span, claim_level, statuts/limites, référence d'expansion stable) sans construire le graphe d'évidence complet par candidat ; ordre `DETECTORS`, statuts et identifiants des traits retenus inchangés. (2) **Expansion paresseuse** : le contexte complet d'un trait publié (relations, continuations, `rhythmic_context`) est matérialisé à la demande — recalcul du détecteur sur les features du run (clé stable vérifiée) ou résolution depuis la source relue une fois — avec niveaux explicites `evidence='traits'` (défaut) / `evidence='full'` (demande) et expansion ciblée ; cache borné au run via `run_workspace`. (3) **Codec compact généralisé** (extension versionnée de `compact_report.py`, ex. `/2`) : tables additionnelles pour listes/sous-objets répétées, d'abord `rhythmic_context` (`detectors.py:963` : `attacks`, `note_ids`, `pulse_levels`, candidates dupliqués), dédup par contenu canonique complet. Les détecteurs (236 modules) et `finding()` (`detectors.py:128`) ne sont pas déplacés ni modifiés dans leur sémantique ; l'instrumentation de timing de `run_detectors` est sobre et prouvée sans effet canonique.

**Données.** Le rapport par défaut devient le niveau *traits seuls* (≤ 25 Mio visé), portant son niveau et son `schema_version` propres ; l'artefact `evidence='full'` expansé à la demande est une mesure publiée séparée, jamais le substitut du rapport par défaut. La référence pré-scan (empreintes canoniques traits/statuts/concept_plan, corpus et commandes) est figée par le profilage avant tout refactoring — jamais régénérée après coup comme preuve. Les formats v1, doctoral `/1` et compact `/1` restent lisibles inchangés (`expand_value`/`read_report_value`) ; aucun blob audio en JSON (inchangé).

**API.** CLI/paramètres d'analyse : niveau d'evidence explicite (`--evidence traits|full`, défaut `traits`), expansion ciblée par identifiant(s) ou filtre detector/kind, plafonds temps (≤ 60 s) et taille (≤ 25 Mio) opposables avec refus de relevage avant lancement. Les consommateurs internes de `engine.py` (`harmonic_overview`, `evaluate_harmonic_intent`, comptages concept_plan) sont alimentés en traits légers + expansion ciblée des seuls champs inventoriés comme nécessaires. Aucun nouveau transport ; les clients existants reçoivent les traits expansés quand ils les demandent.

**Migrations et compatibilité.** Aucune migration de données ni de rapports existants ; coexistence en lecture v1 + doctoral /1 + compact /1 + nouveau format. Seul changement observable : le défaut d'écriture devient traits seuls et une analyse complète coûte des secondes au lieu de minutes ; l'evidence complète reste obtenable à la demande avec le même contenu canonique. Dette assumée : coexistence transitoire de deux niveaux d'evidence, résorbée par la porte d'équivalence.

**Risques.** Écart sémantique du nouveau chemin (neutralisé par la comparaison bloquante à la référence pré-scan + 42.6, zéro écart non expliqué accepté) ; consommateur interne exigeant un champ lourd non inventorié (expansion ciblée, jamais retour au graphe complet par défaut) ; niveau `full` expansé > 25 Mio confondu avec le rapport par défaut (mesures séparées, plafond appliqué au seul défaut) ; temps mural dépendant de l'hôte (mesure publiée avec machine/affinité/enveloppe ; plafond = propriété du contrôle sous enveloppe) ; référence pré-scan régénérée après refactoring (interdite comme preuve). Le gel sur les nouveaux détecteurs est la sanction de la porte non tenue.

**Tests et validation.** Politique inchangée, avec l'autorisation distincte et bornée existante de validation musicale réelle : script budget transformé en contrôle temps+taille (≤ 60 s, ≤ 25 Mio, timings par module, serrement monotone, échecs nommés) sur les deux opéras désignés en runs sérialisés uniques sous enveloppe ; confrontation d'équivalence scan vs référence sur le corpus déclaré. Pas de suite de tests unitaires nouvelle, pas de modification de la CI documentaire.

**Refactoring.** Borné à la couche scan, à l'inventaire des consommateurs de `engine.py`, au codec versionné, aux niveaux CLI et au script budget : aucun détecteur ni opérateur modifié dans sa sémantique, aucune théorie dupliquée dans le scan (il projette les findings, il ne les réinterprète pas).

### Génération symbolique instantanée : DP de l'harmonisation et budgets temps par étape (besoin r_5c11a61f, 21 décembre 2026)

Complément additif aux sections Interfaces produit et Scan léger ; aucun objectif existant n'est retiré, aucune règle musicale ne change. Le détail et les tâches sont dans [analysis/requirements/r_5c11a61f-aa2c-4e23-808e-74c98563b64f.md](analysis/requirements/r_5c11a61f-aa2c-4e23-808e-74c98563b64f.md). Rien de ce qui suit n'est livré à ce stade. Constat mesuré (reproduction bornée piano 12 créneaux, Intent structuré, seed 42) : plan 0,162 s, génération modale 0,009 s, génération majeure libre **> 240 s tuée sans résultat** ; appels `harmonize_soprano` faisables ~0,002 s, infaisables 4,639 s / 19,390 s / > 37 s (préfixe 11 pas, espace brut 75 937 500), 197 appels de revalidation de préfixe dès le créneau 11.

**Composants.** (1) Recherche d'harmonisation rendue polynomiale dans l'opérateur partagé `anamu.harmony.harmonize.harmonize_soprano` : mémoïsation des états morts `(index, voicing précédent, contexte de ton étranger du pas précédent)` ou DP avant sur ensembles d'états atteignables — les contrôles étant locaux au pas (`check_voice_leading`, `check_foreign_resolutions` avec hauteur mélodique figée dans le run), l'existence d'une chaîne se décide en O(N·V²). (2) Faisceau de soprano incrémental dans `composition_generation._choose_soprano` : propagation des états atteignables pas à pas, `parse_roman`/`_harmony_key` hoistés hors des boucles, options issues de `voicings_for`/`foreign_voicings_for` réutilisées par (roman, clé, soprano) dans le run — au lieu d'un appel complet sur le préfixe par candidat. (3) Budgets temps opposables dans `composition_product.compose()` publiés par étape dans `run-report.json` (le mécanisme `_step` existe déjà), garde-fou rejouable par script de validation `r44_benchmark_generation.py --assert-budgets`.

**Données.** Aucun schéma musical nouveau ; métriques de run additionnelles (durées d'étape, compteurs d'appels harmonize, dépassements nommés) dans le rapport de run et le JSON du benchmark. Aucune migration.

**API.** Signatures et statuts inchangés (`harmonize_soprano`, `generate_realisation`, `compose` ; `proposed`/`infeasible`/`adopted` et refus explicites conservés). Budgets : symbolique ≤ 2,0 s (≤ 16 créneaux) / ≤ 5 s (≤ 32 créneaux), appel harmonize ≤ 0,5 s (≤ 16 pas) ; dépassement = refus nommé de l'étape, jamais de partiel promu ni de relance. Réanalyse (chantier 43 : ≤ 60 s, ≤ 25 Mio, 3,484 s mesurées sur MIDI minuscule), audio (1,694 s mesurées en modal à 22050 Hz) et LLM (timeout transport existant 30 s/120 s, validation champ par champ, jamais de notes) sont chronométrés séparément et exclus du budget symbolique.

**Migrations et compatibilité.** Aucune migration de données. Compatibilité des consommateurs de `harmonize_soprano` (génération, cadence sur 3–4 pas, diagnosing, application, bridge) conditionnée à la preuve d'équivalence exacte (mêmes candidats, même ordre, même vide) sur corpus doré figé avant correction par la tâche benchmark. Dette assumée : budgets muraux relatifs à la machine de référence du benchmark, pas des garanties universelles.

**Risques.** État de DP incomplet pour les tons étrangers (l'état doit couvrir toutes les dépendances de chemin ; corpus doré avec tons étrangers bloquant) ; divergence d'ordre des candidats si DP remplace DFS (équivalence exacte exigée, sinon mémoïsation d'états morts seule) ; confusion entre temps symbolique et temps des étapes aval (publication séparée obligatoire, budgets jamais agrégés) ; plans > 32 créneaux hors budget déclaré (refus explicite, pas d'attente non bornée).

**Tests et validation.** Politique inchangée (AGENTS.md) : script de validation dédié `r44_benchmark_generation.py` rejouant la même reproduction avant/après avec `--assert-budgets` (échec si dépassement, dépassement forcé de test avec arrêt propre), parcours `r32_*` relus, écoute humaine du WAV livré avant acceptation (G13). Pas de suite de tests unitaires nouvelle.

**Refactoring.** Borné à `harmonize.py`, `composition_generation.py`, `composition_product.py` et au script de validation : hoisting des parsings, cache d'options par run, propagation incrémentale du faisceau. Aucune théorie dupliquée : la DP réutilise les mêmes `voicings_for`/`check_voice_leading`/`classify_foreign_tones` que la recherche actuelle.

### Chemin LLM→Intent fiable : contrat de schéma explicite et réessais bornés (besoin r_619c41d2, 21 décembre 2026)

Complément additif à la section Interfaces produit (§7 goal) et au chantier 44 ; aucun objectif existant n'est retiré, le schéma Intent et le validateur ne changent pas de décisions. Le détail et les tâches sont dans [analysis/requirements/r_619c41d2-5283-45e9-8a5b-17bfc2df5713.md](analysis/requirements/r_619c41d2-5283-45e9-8a5b-17bfc2df5713.md). Rien de ce qui suit n'est livré à ce stade. Constat mesuré (reproduction bornée à transport factice, aucun réseau) : `instrumentation` en chaîne → `liste non vide attendue` ; `lockings` à clés pointées `tonality.tonic`/`duration.bars` → `champ non verrouillable inconnu` ; valeur verrouillée `duration` sans `target_seconds` → rejet ; forme exacte complète → acceptée ; prompt système actuel (1130 caractères) = vocabulaires seuls, aucun type, aucun exemple ; adaptateur = un seul essai, premier rejet terminal.

**Composants.** (1) Prompt système-contract dans `composition_intent` : construit depuis les constantes du module (`INTENT_FIELDS`, `FORMS`, `INSTRUMENTS`, `MODES`, canoniques `TONICS`, `TRAITS`, `DURATION_FIELDS`, `TONALITY_FIELDS`, `LOCKABLE_FIELDS`) — types JSON par champ, requis/facultatif, `instrumentation` liste non vide, `duration`/`tonality` objets, `lockings` à clés de premier niveau verrouillables uniquement avec valeurs complètes valides (jamais de clé pointée), exemple complet valide construit par `build_structured_intent`. (2) Motifs de validation enrichis : chaque motif nomme le champ fautif et la forme attendue ; mêmes acceptations/rejets. (3) Boucle de réessais bornés dans `intent_from_prompt` : ≤ 3 essais au total, motif renvoyé entre essais, température bornée (0 par défaut), timeout par essai existant (30 s/120 s), budget global publié ; historique d'essais additif dans `RunReport` (prompt_sha256, sortie brute tronquée à plafond explicite, motifs, issue, choix retenu). (4) Campagne rejouable `analysis/validation/r45_llm_intent_campaign.py` pilotant `composition_product.compose()`.

**Données.** Aucun schéma musical nouveau, aucune migration ; le JSON Intent reste `schema_version 1.0`. Ajout additif borné au rapport de run : historique d'essais (nombre plafonné, sorties tronquées/hachées). Jamais de secret ni de prompt en clair (empreintes sha256, règle déjà en vigueur).

**API.** Signatures et statuts inchangés (`validate_intent`, `intent_from_prompt`, `resolve_intent`, `compose`) ; `RunReport` gagne un champ optionnel. Compatibilité totale des consommateurs (`composition_product`, `trait_index`, `composition_plan`, CLI) : candidats acceptés avant = acceptés à l'identique, rejetés avant = rejetés avec motifs plus précis. Le chemin structuré `--no-llm --intent` est inchangé.

**Risques.** Divergence prompt/validateur (neutralisée : prompt dérivé des constantes + garde-fou de contrat) ; coût réseau des réessais (borné essais × timeout, budget publié, épuisement = échec nommé) ; fuite par les traces (empreintes + troncature, jamais de secret) ; LLM réel dépendant d'un `.env`/réseau de l'opérateur (non exercé par le bilan, non prouvé tant que la campagne n'a pas tourné) ; qualité musicale (écoute humaine G13, jamais la commande).

**Tests et validation.** Garde-fou de contrat explicite (critère (d) du besoin) : test pytest borné au module sous autorisation distincte, ou script de validation rejouable équivalent — forme exacte acceptée, fautives rejetées nommément, réessais comptés au plafond ; campagne ≥ 3 créations LLM réelles jusqu'à l'audio + cas invalide volontaire corrigé, temps par étape publiés sous budgets chantiers 43/44, un seul run lourd à la fois sous enveloppe RAM/CPU ≤ 50 % ; écoute humaine des livrés avant acceptation.

**Refactoring.** Borné à l'adaptateur d'intention (`composition_intent.py`, publication additive éventuelle dans `composition_product.py`, noms de bornes seuls dans `.env.example`) : génération du prompt depuis les constantes au lieu de la chaîne libre, helper de consignation d'essai, formatage des motifs dans les validateurs existants. Aucun second validateur, aucune duplication de théorie.

### Vraie sonate violon-piano et conversion MIDI audible fidèle (besoin r_7658111d, 21 décembre 2026)

Complément additif au chantier 41 (génération) et aux chantiers 44/45 (budgets, LLM→Intent) ; aucun objectif existant n'est retiré, le schéma Intent, les contrôles `harmonize_soprano`/`check_voice_leading` et les paliers budget publiés (≤ 16 créneaux : 2,0 s ; 17–32 : 5,0 s) ne changent pas. Le détail et les tâches sont dans [analysis/requirements/r_7658111d-3781-45a2-8151-bc96bd86eff2.md](analysis/requirements/r_7658111d-3781-45a2-8151-bc96bd86eff2.md). Rien de ce qui suit n'est livré à ce stade. Constat vérifié (reproduction bornée le 21 décembre 2026) : les artefacts r45 font 12 créneaux (48 événements SATB à durée pleine de créneau, « aucune figuration interne » dans la limite publiée de `generate_realisation`) ; le plafond produit est `SYMBOLIC_MAX_SLOTS = 32` créneaux ; le rendu est la synthèse numpy par oscillateur unique de `rendering.py` qui ne convertit pas le MIDI ; **correction au besoin** : `midi_file_bytes` écrit un type 0 mono-piste avec **zéro `program_change`** (reproduction : 2 événements canaux 0/1 relus sans aucun programme) — brancher Timidity seul jouerait tout au piano GM par défaut ; et `_declared_parts` retombe en parties `voice_*` SATB pour `violin`/`cello`/`piano` déclarés (stems r45 nommés `voice_soprano_1`…). Moteur présent sur la machine de référence, vérifié de façon bornée : `timidity` 2.14.0 (mode `-Ow`), `FluidR3_GM.sf2` via le paquet `fluid-soundfont-gm` et `/etc/timidity/fluidr3_gm.cfg` ; binaire `fluidsynth` absent. Licence de la SoundFont à citer depuis le paquet par la tâche de rendu (non affirmée ici).

**Composants.** (1) Benchmark d'échelle borné (`analysis/validation/r46_benchmark_scale.py`, patron r44/r45) : rejeu 12/32 créneaux + sondes 48/64/96/120 timeoutées, temps par étape, compteurs `harmonize_soprano`, événements, constat `program_change`=0 — les paliers 33–64/65–120 créneaux sont fixés sur ces mesures (ou palier maximal prouvé moindre nommé), jamais par extrapolation. (2) Export MIDI par parties déclarées dans `adaptateurs.midi_file_bytes`/`export_midi_notes` : paramètre additif optionnel → fichier **type 1**, une piste + un canal + un `program_change` GM par partie (table GM unique partagée export/rendu : violon 40, alto 41, violoncelle 42, piano 0, chœur 52…, zéro-based), vélocités/durées exactes, pertes toujours déclarées ; sans paramètre, type 0 historique préservé à l'octet près. Instrument sans programme, percussion non allouée, > 15 parties : refus/perte nommés. (3) Rôles réels dans `composition_product._declared_parts` + génération : table déterministe partie déclarée ← lignes du squelette (violon←soprano, violoncelle←basse, piano←alto+ténor [+basse si libre], voix←leurs lignes), chaque événement revendiqué par exactement une partie (`instrumental_distribution` refuse déjà la double revendication), partie déclarée sans ligne = refus nommé au lieu du remplissage SATB ; MIDI de référence exporté depuis le **document distribué**. (4) Couche de figuration dans `composition_generation` après les voicings contrôlés, pilotée par un paramètre de plan validé liste blanche (LLM = paramètres seulement) : patrons par section (violon subdivisé/arpégié dans le registre de sa ligne avec notes contiguës classées par les opérateurs de tons étrangers existants ; piano plaqué/arpèges/pulsation selon la section, construit des seules hauteurs du voicing), subdivisions en fractions exactes partitionnant chaque créneau (somme vérifiée, refus sinon), métriques publiées (créneaux, événements squelette/figurés/par partie, onsets distincts). Défaut sans paramètre : comportement homorythmique historique inchangé. (5) Backend de rendu MIDI réel dans `rendering.py` à côté du backend numpy : découverte bornée (PATH, sonde de version timeoutée, SoundFont locale résolue/hachée/licenciée), conversions sous-processus timeoutées sous budget publié — mix de référence = conversion du MIDI complet publié (même sha256 d'entrée), stems = conversions de solos construits depuis les mêmes pistes ; rapport par conversion (moteur, version, SoundFont, programme/canal par piste, temps, sha256). Moteur/SoundFont absent ou conversion en échec : échec nommé (`moteur_midi_absent:*`), aucun WAV de référence, aucun repli silencieux ; numpy seulement en `--audio-engine numpy` explicite, libellé `synthese-numpy-locale`, limitations actuelles inchangées. (6) Garde-fou de conversion réelle (programme par piste au rapport, moteur factice borné ou conversion courte réelle, absence nommée) et campagne `r46_campaign_sonate.py` en commande unique (sonate forme complète au palier prouvé + trio + vocale + contre-cas), artefacts commités sous `analysis/examples/r46-*/` une seule fois.

**Données.** Aucun schéma musical nouveau, aucune migration de stockage : la figuration ajoute des événements ordinaires datés (fractions exactes, provenance `derived_from_slot`, motif déclaré) ; ajouts additifs aux rapports (programmes/canaux par piste, moteur/SoundFont, temps de conversion, comptes de densité) et aux paliers publiés de `_time_budgets_public` (version additionnelle). Anciens documents/runs inchangés et lisibles ; l'export type 0 historique reste le défaut sans parties.

**API.** Extensions additives à paramètres optionnels : `midi_file_bytes(..., parts=None)`, choix `--audio-engine midi|numpy` du produit (défaut `midi` sur le chemin de référence ; appels numpy directs existants inchangés et re-libellés proprement), paramètre de figuration de plan en liste blanche. Signatures et statuts existants (`proposed`/`infeasible`, refus nommés, `validate_intent`, `generate_realisation`, `compose`) inchangés. Le rapport de rendu garde ses clés `pistes`/`fichier` (consommateurs : panneau/`prepare_review_packet`) et gagne les champs MIDI.

**Compatibilité.** Consommateurs de l'export MIDI (génération, produit, validations r32/r44/r45) : sans parties, octets et rapports historiques identiques ; avec parties, type 1 assumé et journalisé. Les artefacts r44/r45 (numpy, 12 créneaux) ne sont pas requalifiés ; leurs limites publiées restent vraies. La tâche bloquée `r45-validation-acceptation-ecoute` est conservée comme trace historique : son verdict éventuel ne vaudra pas acceptation du chantier 46.

**Risques.** Échelle non tenue (critique/réanalyse ≤ 60 s/conversion sur 60–120 créneaux figurés) — neutralisée par le benchmark préalable et le palier moindre nommé plutôt que par un budget inventé ; moteur absent hors machine de référence — échec nommé exigé, garde-fou à moteur factice ; licence SoundFont à citer exactement (tâche de rendu), aucun téléchargement de samples ; inflation d'événements de la figuration — patrons plafonnés par créneau + refus si la partition des durées ne somme pas ; timbre GM ≠ instrument réel — l'exigence est l'identité audible violon/piano/voix et l'absence d'oscillateur générique, jouabilité et interprétation toujours non revendiquées ; taille des WAV longs commités — copies uniques à 22050 Hz, tailles au rapport.

**Tests et validation.** Politique inchangée (AGENTS.md) : scripts de validation dédiés rejouant benchmark avant/après, conversion réelle courte puis campagne complète en commande unique bornée chronométrée, contre-cas (moteur absent, > palier prouvé, programme manquant, mélodie infaisable) en échecs nommés ; garde-fou de conversion MIDI réelle — test du dépôt sous autorisation distincte ou script rejouable équivalent, forme nommée dans le bilan — avec suites concernées vertes ; écoute humaine `delivery_only` des WAV/MID commités avant toute acceptation (G13/G19).

**Refactoring.** Borné à `adaptateurs.py`, un module de table GM unique, `instrumentation.py` si nécessaire, `composition_product.py`, `composition_plan.py`, `composition_generation.py`, `rendering.py` et les scripts `r46_*` : extraction de la table GM (aujourd'hui absente), généralisation mono-piste→multi-pistes de l'export, table de rôles partie←ligne, couche de figuration consommatrice des voicings déjà contrôlés, backend moteur externe juxtaposé au backend numpy. Aucune théorie dupliquée : ni cadences, ni conduite, ni modulation ne sont réinterprétées par la figuration ou les rôles.

### Analyses en langage de composition : inventaire prouvé, hiérarchie horizontal×vertical, vocabulaire exécutable (besoin r_604b8f96, 21 décembre 2026)

Complément additif au chantier 41 (génération) et au chantier 46 (sonate) ; aucun objectif existant n'est retiré, aucun détecteur ni opérateur n'est modifié dans sa sémantique, le schéma Intent (v1.0), le validateur et les budgets des chantiers 42/43/44/46 ne changent pas. Le détail et les tâches sont dans [analysis/requirements/r_604b8f96-04bf-4348-b616-643b63544abc.md](analysis/requirements/r_604b8f96-04bf-4348-b616-643b63544abc.md). Rien de ce qui suit n'est livré à ce stade. Constat vérifié (lecture bornée du code, 21 décembre 2026) : `concepts.json` compte 220 concepts dont 209 avec détecteurs et 11 sans aucun détecteur (`harmony.function`, `harmony.cadence`, `motif.thematic_identity`, `rhythm.accent_grouping`, `rhythm.microtiming`, `orchestration.local_roles`, `orchestration.register`, `sound.masking`, `form.phrase_hierarchy`, `form.adaptive_transition`, `vocal.text_alignment`) ; le dict `DETECTORS` en compte 41, exactement les identifiants cités ; le planificateur remplit les créneaux hors clôture par le cycle fixe `_fill_labels` (`composition_plan.py:380`, tonique–sous-médiante–tonique–prédominante) et projette les motifs de traits par `position % sections` avec statut `declared`, sans réaliser de matériau ni citer de concept prouvé ; la convergence H29 (motifs×forme×régions), H26/H32/H35 prouvent ponctuellement des relations d'imbrication jamais assemblées en grammaire ni consommées par le plan ; aucun vocabulaire de composition machine n'existe dans le dépôt.

**Composants.** (1) Inventaire fermé (`analysis/knowledge/composition_inventory.json` + synthèse `analysis/examples/composition-language-inventory.md`) construit en lecture seule depuis `concepts.json`, `DETECTORS`, les 246 rapports d'exécution et les 117 scripts de validation : chaque concept classé *prouvé* (détecteur+version, preuve citée), *déclaré seul* ou *sans preuve* ; graphe d'imports statique des deux packages pour classer les modules jamais branchés au langage (non atteignables depuis `detectors+engine` ni depuis les racines composition) avec décision par module : *à brancher* au vocabulaire, *à retirer du périmètre du langage* (conservé dans le dépôt, jamais promu, aucune suppression dans ce chantier) ou *hors périmètre MIDI symbolique actuel* (voie audio/spectrale `spectral_*`/`audio_*`, microtonalité `microtonal_*`/`midi_pitch_bends` ; l'électroacoustique n'a pas de module propre). Aucune nouvelle analyse ad hoc, aucun run lourd. (2) Hiérarchie + vocabulaire (`analysis/examples/composition-language.md` + `analysis/knowledge/composition_vocabulary.json`, schémas versionnés additifs sous `analysis/knowledge/`) : niveaux admis seulement adossés à un opérateur existant de l'inventaire (événement/note, sonorité/voicing, accord/fonction, ligne et tons étrangers, motif/cellule et transformations, phrase/unité et cadence, section/forme et région, œuvre/trajectoire) ; relations d'imbrication (contenance, séquence, superposition, transformation, reprise/variation) et combinatoire horizontal×vertical par niveau avec points de contact (cadence, ponctuation, articulation), chaque relation portant `evidence_ref` ou le statut non promu `hypothese_a_verifier` ; unités nommées (motifs, cellules, patrons d'accords, schémas de cadence, textures, formes) avec conditions d'emploi, transformations attestées, incompatibilités prouvées ; garde-fou `r47_vocabulary_guard.py` refusant toute unité promue sans preuve et toute relation non marquée. (3) Branchement planificateur (`composition_plan.py` + nouveau chargeur `anamu/composition_vocabulary.py`, aucune théorie dupliquée) : sélection d'unités prouvées par section, citations `concept_id`+`evidence_ref` au journal de décisions (extension additive), `_fill_labels` retiré comme source par défaut — repli seulement libellé `generic_unproven` au rapport ou refus nommé ; statut réel des motifs publié (`realise`/`declare_only`/`refuse_nom`). (4) Rejeu borné (`r47_replay_sections.py` + garde-fou `r47_plan_guard.py`) : création structurée ≤ palier actuel rejouée section par section, table d'instanciation publiée (concepts retrouvés, zones génériques/non prouvées nommées) ; le rejeu définitif sur la sonate est porté par la campagne du chantier 46 mise à jour (longueur, figuration, campagne et validation/écoute dimensionnées en unités du vocabulaire, dépendances `r47-*` ajoutées).

**Données.** Deux registres JSON neufs et versionnés, additifs, sous `analysis/knowledge/` ; aucune migration : `concepts.json` lu seul en entrée, rapports v1/doctoral/compact, `schema_version` Intent et statuts de traits inchangés ; le vocabulaire référence les preuves, il ne les copie pas ; aucun blob audio en JSON.

**API.** `build_composition_plan` conserve signature et refus nommés ; paramétrage additif optionnel du vocabulaire chargé (défaut : vocabulaire versionné du dépôt) et champs additifs au journal de décisions (`vocabulary_version`, `concept_id`, `evidence_ref`, statut des motifs). Consommateurs (`composition_product.compose`, CLI, validations r32/r44/r45) inchangés sans le nouveau paramètre. Aucun champ Intent nouveau ; le LLM ne produit toujours que l'*Intent* et les paramètres de plan en liste blanche (G18), jamais de notes ni d'unités.

**Compatibilité.** Anciens plans et rapports lisibles inchangés ; un plan produit sans vocabulaire ne prétend plus une trajectoire « composée » là où il cyclait I–vi–I–IV (repli libellé). La tâche bloquée `r45-validation-acceptation-ecoute` reste une trace historique : son verdict éventuel ne vaudra acceptation ni du chantier 46 ni du langage (G20).

**Risques.** Catalogue déguisé en langage — neutralisé par les garde-fous (preuve ou hypothèse marquée par unité/relation) et par le rejeu section par section exigé plutôt qu'un inventaire seul ; sur-promotion des 11 concepts déclarés et des motifs `declared` actuels — l'inventaire les classe, le vocabulaire les exclut des unités prouvées, le plan publie le statut réel ; relations inventées — `evidence_ref` obligatoire ou `hypothese_a_verifier` ; faux orphelins (modules atteignables par CLI/validation) — décision module par module, aucune suppression dans ce chantier ; budgets — lectures bornées d'artefacts existants, rejeu ≤ palier actuel sous budgets 44/43, un run lourd à la fois.

**Tests et validation.** Politique inchangée (AGENTS.md) : scripts de validation dédiés rejouables (garde-fou vocabulaire vert/rouge sur contre-cas, garde-fou plan, rejeu chronométré borné), suites du dépôt concernées vertes republiées ; écoute humaine `delivery_only` du chantier 46 (étendue à l'identifiabilité audible des concepts annoncés) avant toute acceptation musicale (G13/G19/G20).

**Refactoring.** Borné et additif : nouveau chargeur du vocabulaire (consommateur unique du JSON), sélection d'unités et citations dans `composition_plan.py`, repli libellé, scripts `r47_*` ; aucun déplacement de détecteurs, aucune modification de `concepts.json` ni des opérateurs ; dette assumée : coexistence transitoire du cycle générique libellé tant que le vocabulaire ne couvre pas tous les rôles.

### Vocabulaire branché par défaut et promotion des concepts restants par preuve (besoin r_eb384e37, 21 décembre 2026)

Complément additif aux sections Interfaces produit et r_604b8f96 ; aucun objectif existant n'est retiré, le schéma Intent (v1.0), le validateur, les détecteurs/opérateurs et les budgets des chantiers 42–46 ne changent pas. Le détail et les tâches sont dans [analysis/requirements/r_eb384e37-8e54-475d-bd18-58aceabdc5b1.md](analysis/requirements/r_eb384e37-8e54-475d-bd18-58aceabdc5b1.md). Rien de ce qui suit n'est livré à ce stade. Constat vérifié par reproduction bornée (21 décembre 2026, Intent structuré sonate, timeout 60 s) : le chemin produit par défaut (`composition_product.py:531`, aucun argument `vocabulary`) rend un plan `not_loaded`, 100 % `generic_unproven` (`I vi I ii…`, cycle `_fill_labels`) — le défaut livré inverse le défaut promis au §API r47 (« défaut : vocabulaire versionné du dépôt ») ; avec vocabulaire explicite, seules `schema_predominant_dominante` et `cadence_schema_arrivee` pilotent les étiquettes, l'alternance intérieure tonique/prédominante est mécanique mais tous les emplacements sont libellés `vocabulary_prouve_r47` ; les 18 autres unités prouvées sont citées (`vocabulary_unit_details`) sans piloter de choix, les motifs restent `declare_only`, et les 164 concepts hors unités n'ont aucune décision nommée.

**Composants.** (1) Défaut du planificateur : `build_composition_plan(vocabulary=None)` charge le registre versionné via `anamu.composition_vocabulary.load_vocabulary()` (cache module existant) ; `_fill_labels` survit uniquement en repli explicite nommé (`generic_fallback_explicit` publié aux décisions quand le registre est illisible ou qu'un paramètre explicite le force, `generic_unproven` par emplacement non couvert sinon). (2) Provenance honnête par emplacement : `origin="vocabulary"` seulement quand une combinatoire prouvée gouverne le choix (adjacence prédominant→dominant, continuation dominante, queue de cadence aux articulations) ; l'alternance intérieure résiduelle est `generic_unproven` même vocabulaire chargé ; `chord_label_fill` ∈ {`vocabulary_prouve`, `mixte_*_generic_unproven`, `generic_unproven`}. (3) Instanciation `instanciation_hv` (bloc additif par section + résumé pièce) : par niveau du vocabulaire, unités **pilotantes** seulement, combinatoire horizontale (enchaînement/reprise/séquence/transformation/imitation seulement si opérateur existant + relation prouvée) et verticale (accord, voicing/espacement, conduite, couches), points de contact du vocabulaire marqués avec preuves ; statut des motifs inchangé tant que la génération ne réalise pas le matériau (`realise` exige le rejeu). (4) Registre de décisions `analysis/knowledge/composition_promotion_decisions.json` : 164 lignes (promu_sur_preuve / hors_perimetre_midi_actuel / conserve_catalogue_sans_combinatoire_prouvee / conserve_sans_preuve / redondant_avec_promu), chacune avec rationale et, pour une promotion, double preuve (inventaire `prouve` + rapport existant nommant la relation). (5) Rejeu bout en bout via le défaut produit (sonate au palier prouvé r46 + trio ou vocal), relecture section par section et comparaison avant/après contre le benchmark figé r48.

**Données.** Aucune migration : le vocabulaire reste `anamu.composition-vocabulary/1` sauf si des promotions justifient un bump additif `/2` (chargeur acceptant `/1` et `/2`, plans `/1` lisibles) ; le registre de décisions est un fichier neuf versionné sous `analysis/knowledge/`, référençant les preuves sans les copier ; `concepts.json`, inventaire r47, rapports et `schema_version` Intent inchangés ; les blocs de plan nouveaux sont additifs (`instanciation_hv`, décisions de repli nommé).

**API.** Signature de `build_composition_plan` conservée ; changement sémantique documenté du défaut `vocabulary=None` (désormais : registre versionné du dépôt) — l'alignement sur le contrat §API r47 déjà publié. `composition_product.compose()` consomme le vocabulaire sans nouvel argument (journalise le statut dans le run-report). Un forçage explicite du repli générique reste possible par paramètre nommé pour les contre-cas et la compatibilité des anciens parcours de validation. Aucun champ Intent nouveau ; le LLM ne produit toujours que l'Intent et les paramètres en liste blanche (G18), jamais d'unités ni de notes.

**Compatibilité.** Plans et rapports sérialisés anciens lisibles inchangés (le garde-fou r47 traite déjà l'absence de `generic_unproven_slots` en générique par défaut) ; les appelants qui passaient `vocabulary=` explicitement (scripts r47) sont inchangés ; les appelants par défaut recevront des plans citant le vocabulaire avec zones génériques nommées au lieu de plans entièrement génériques — changement de contenu de plan assumé et documenté, refus nommés et `executable` inchangés. La tâche bloquée `r45-validation-acceptation-ecoute` reste une trace historique ; `r46-validation-ecoute-sonate` reste requise pour G19, l'écoute r48 la complète sans la remplacer.

**Risques.** Relabeling (alternance générique présentée comme prouvée) — neutralisé par la provenance gouvernée + le garde-fou r48 rouge sur contre-cas ; sur-promotion des 164 — double preuve + statut d'inventaire opposable, aucun quota de promotions ; rupture silencieuse du défaut — le statut de chargement est publié au plan (`sources.vocabulary`) et le repli est une décision nommée, jamais un silence ; coût du chargement par défaut — mesuré à la reproduction (plan explicite 0,010 s), à re-confirmer au palier 65–120 créneaux dans le benchmark r48 ; budgets — un run lourd à la fois, timeouts explicites, sorties bornées sous `$TMPDIR`, enveloppes RAM/CPU ≤ 50 % inchangées.

**Tests et validation.** Politique inchangée (AGENTS.md) : scripts de validation dédiés rejouables `r48_*` (benchmark avant figé, garde-fou de consommation avec contre-cas rouge nommé, campagne chronométrée), garde-fous r47/r44/r46 rejoués verts sans modification de leurs critères, suites du dépôt concernées vertes ; écoute humaine `delivery_only` (chantier 48) des WAV/MID de la campagne via vocabulaire avant toute acceptation musicale (G13/G19/G21).

**Refactoring.** Borné aux frontières du branchement : défaut et provenance dans `composition_plan.py`, acceptation `/2` éventuelle dans `composition_vocabulary.py`, journalisation dans `composition_product.py`, pilotage éventuel d'un patron existant dans `composition_generation.py`, bump additif du registre + registre de décisions, scripts `r48_*`. Aucune théorie dupliquée (les combinatoires restent celles des unités et des évaluateurs communs), aucun détecteur/opérateur déplacé, `_fill_labels` conservé comme repli nommé ; dette assumée : les niveaux sans opérateur consommateur restent explicitement génériques/déclarés tant qu'aucune preuve ne les branche.

### Promotion totale cours→générateur : couverture complète, preuves modernes, vocabulaire étendu consommé sur le corps entier, pièce moderne (besoin r_80b101df, 21 décembre 2026)

Complément additif au §14 (G21) et à la section r_eb384e37 ; aucun objectif existant n'est retiré, le schéma Intent (v1.0), le validateur, les détecteurs/opérateurs et les budgets des chantiers 42–46 ne changent pas. Le détail et les tâches sont dans [analysis/requirements/r_80b101df-9757-47be-9757-cbfb56ded3fd.md](analysis/requirements/r_80b101df-9757-47be-9757-cbfb56ded3fd.md). Rien de ce qui suit n'est livré à ce stade. Constat vérifié (lecture bornée des registres et plans r48 commités, 21 décembre 2026) : `coverage.json` = 424 documents / 419 identités, 25 concepts curatés, 21 documents liés, **0 pleinement intégré** ; `course-coverage.csv` : 403 `indexed_not_reconciled` ; `concepts.json` = 220 concepts (188 prouvés / 21 déclarés seuls / 11 sans preuve à l'inventaire r47) ; vocabulaire : 21 unités prouvées couvrant 57 concepts, 163 hors unités ; registre r48 : 164 décisions dont 1 seule promotion sur double preuve et 129 conservations au catalogue ; plan sonate r48 via le défaut : **85/96 emplacements `generic_unproven`** (`mixte_29/29/27`), seules les queues prédominante→dominante et cadence gouvernées — le corps entier reste le cycle générique libellé. Les cours modernes (FILM-*, OCOMP-490/491/507, OCWPR-334, OVOIC-300, OPIAN-300, AR-228/323/331/340, CM-371…, jazz UdeM/McGill/MIT) attestent des phénomènes (structures de chanson, métriques/silences, rôles solo, idiomatismes) absents des unités consommées.

**Composants.** (1) Cartographie de couverture (`analysis/knowledge/course-concepts-coverage.json` + synthèse, script borné `r49_couverture_guard.py`) : croisement en lecture seule de `coverage.json`, `course-coverage.csv`, `concepts.json.sources` (fragments `path`+`heading`) et des apprentissages attestés des fiches ; une ligne nommée par document/identité (concepts attestés cités ou lacune motivée ; les 8 familles PIxx/ILxx/ENxx/LMAS-xxx/AMAS-xxx restent des familles). (2) Registre de preuves r49 (`r49-concept-proofs.json`, décisions prolongeant `composition_promotion_decisions.json` sans réécriture silencieuse des décisions r48) : chaque concept du périmètre (220 + nouveaux attestés par la couverture) classé prouvé sur observation localisée (détecteur/module existant + version, témoin/pièce du dépôt et span cités) / déclaré seul / sans preuve ; modernes au même titre que classiques ; décision (d) quand la promotion est impossible en l'état. (3) Vocabulaire étendu (`composition_vocabulary.json`, additif, bump `/3` seulement si champ nouveau avec acceptation `/2`+`/3`) : hiérarchie et relations d'imbrication H↔V étendues avec preuves, unités modernes prouvées seulement sur la tâche (2), hypothèses marquées non promues ; garde-fou r47 prolongé. (4) Consommation du corps (`composition_plan.py`) : unités étendues gouvernant l'alternance intérieure des sections, provenance honnête par emplacement, citations par position via `instanciation_hv` étendu ; `_fill_labels` seulement en zone nommée avec motif. (5) Campagne moderne : pièce complète (structure moderne prouvée par les cours, métriques changeantes ou silences écrits, rôles alternés/solo) via le défaut produit, conversion Timidity/SoundFont réelle (chaîne r46), relecture section par section, écoute humaine `delivery_only` des WAV commités sous `analysis/examples/r49-piece-moderne/`.

**Données.** Aucune migration destructive : deux registres versionnés additifs sous `analysis/knowledge/` (couverture, preuves r49) ; `concepts.json` lu seul en entrée (un concept nouveau promu au registre cite son fragment de cours) ; vocabulaire étendu additivement ; plans/rapports anciens lisibles inchangés ; Intent v1.0 inchangé ; aucun blob audio en JSON.

**API.** Signature de `build_composition_plan` conservée, défaut = registre étendu (déjà le défaut r48) ; champs additifs au plan publié (citations d'unités du corps par position, motif de zone générique). `composition_product.compose()` inchangé en signature. Aucun champ Intent nouveau ; le LLM ne produit toujours que l'Intent et les paramètres en liste blanche (G18), jamais d'unités ni de notes.

**Compatibilité.** Appelants r47/r48 inchangés ; plans `/1`/`/2` lisibles (absence de champs nouveaux traitée en générique nommé) ; les verdicts d'écoute r45/r46/r48 en attente restent des preuves requises sur leurs propres pièces et ne valent pas acceptation du chantier 49.

**Risques.** Promotion par décret ou quota — neutralisés par D2 (preuve citée ou décision (d)) appliqué par les garde-fous ; concepts/cours inventés — fragment cité obligatoire, familles PIxx jamais déclinées ; « intégré » sur-affirmé par la seule cartographie — la carte distingue attesté/lacune et « couvert » signifie ligne nommée, pas intégration sémantique ; relabeling du corps générique en prouvé — garde-fou r48 prolongé avec contre-cas rouge et benchmark figé avant promotion (tâche `r49-benchmark-avant-promotion`, référence actuelle 85/96 sonate) ; budgets — couverture = structuration bornée, preuves = détecteurs existants sous r42–r44, un run lourd à la fois, RAM/CPU ≤ 50 %, sorties sous l'espace imposé.

**Tests et validation.** Politique inchangée (AGENTS.md) : scripts dédiés rejouables `r49_*` (couverture fermée par comptage, preuves classées, vocabulaire étendu, consommation du corps avec avant/après, campagne moderne chronométrée), garde-fous r44/r46/r47/r48 rejoués verts sans desserrer leurs critères, suites du dépôt concernées vertes ; écoute humaine `delivery_only` de la pièce moderne avant toute acceptation musicale (G13/G19/G22).

**Livraison campagne pièce moderne (21 décembre 2026) :** commande unique `timeout 600 python3 analysis/validation/r49_campaign_moderne.py` — sonde de forme bornée rejouée en tête de campagne (`rondo` tenté d'abord en worker séparé ; retenu), puis `compose()` sans `vocabulary=` explicite (défaut produit chargeant le registre étendu `/2`), Intent structuré `no_llm=True`, flûte/guitare/piano en forme `rondo` (5 sections refrain/episode, 40 créneaux au palier 33-64), métriques par section alternées 4/4↔3/4 déclarées (`meter_by_section`, nouveau paramètre de liste blanche au schéma du plan : créneaux datés par métrique de section, changements publiés `meter_changes` et écrits au MIDI aux ticks de frontière relus par section), repos écrits (patron de figuration `silence` résolu par les unités prouvées `grille_notation_metrique`/`r49_familles_motif_variations`, 32 lignes `rests` publiées section/partie/voix), section solo nommée S2 déclarée au plan par les patrons (flûte `passage` seule ; guitare/piano `silence`, zéro événement relu), conversion MIDI réelle Timidity/SoundFont de la chaîne r46 (MIDI type 1 relu programmes 73/24/0 canaux 0/1/2 + signatures métriques, stems convertis vérifiés au run et hashés, mix sha d'entrée == MIDI publié, moteur absent simulé = échec nommé sans WAV), relecture section par section (slots == étiquettes plan sur les 5 sections, corps par position cité unités étendues `r49_collections_hauteurs_regions`/`r49_metrique_hierarchie_groupement`/`r49_rythme_periodes_subdivisions`, contrôle strict `r49_body_consumption_guard.check_plan_r49` vert sur le plan, cadence finale authentique relue ; `harmony.cadential_arrival_shape` sans articulation sur les sections intermédiaires S2/S4 publié comme écart nommé), table d'équivalence structure de chanson ↔ sections générées relue (refrain identique S1/S3 reprise exacte + S5 tête commune ; episode-1 ↔ couplet, episode-2 ↔ bridge comme équivalents prouvés du gabarit rondo ; intro dédiée absente nommée), table de concepts modernes par id concret relue par position (`rhythm.metric_grouping_change`, `rhythm.notated_grid`, `motif.measured_block_returns`, `jazz.aaba_form_development`, `arranging.vocal_groove_relay_across_voices`, `guitar.idiomatic_voicings`, `voice.writing_tessitura_and_breath`, `electroacoustic.sound_to_form_abstraction`, `piano.two_hand_keyboard_writing`/`piano.latin_cycle_hand_role_split` avec reste nommé par ligne), part `generic_unproven` 15/40 positions publiées par section (benchmark figé sonate96 85/96 avant, 33/96 après corps entier — demandes différentes, pas un contre-factuel même-pièce), temps par étape dans les budgets r44/r46 (symbolique ≤5 s, plan ≤10 s, critique ≤30 s, audio ≤20 s, conversions ≤20 s chacune), aucun dépassement. Correctifs moteur minimaux commités dans la même tâche : (i) faisceau de soprano — hauteurs d'origine des sections reprises resynchronisées sur le chemin élu à chaque pas (avant : chimère de chemins du faisceau rendant `rondo` infaisable en S3-4 sur 7 seeds, motif exact rejeu borné) ; (ii) paramètre `meter_by_section` + patron `silence` (planificateur, génération datée par métrique de section, critique consciente des repos déclarés, décision `section_vocabulaire` journalisant les positions génériques des sections reprises) ; (iii) export MIDI écrivant les changements de signature aux ticks de frontière. Artefacts commités sous `analysis/examples/r49-piece-moderne/` (`piece-moderne.mid`, `piece-moderne-mix.wav`, `campagne.md/.json`). **Restes nommés non promus :** intro dédiée absente et concept AABA non détecté (`d_detecteur_nouveau_requis_gel_r43`), changements de métrique aux frontières seulement, silences en blocs de section (pas de soupirs intra-créneau), rôle soliste comme concept détecté hors registre, piano deux mains non encodé (`d_main_non_encodee_midi`, piano en ligne de basse), voix chantée absente, doigté de guitare non encodé, 68 concepts hors unités prouvées au catalogue, concepts modernes en décision (d) (audio/spectral, électroacoustique live). Aucune acceptation avant écoute humaine (tâche suivante).

**Refactoring.** Borné et additif : script de couverture, extension des registres et du vocabulaire, consommation du corps dans `composition_plan.py`, acceptation `/3` éventuelle dans `composition_vocabulary.py`, scripts `r49_*`. Aucun détecteur/opérateur déplacé ni réécrit, aucune théorie dupliquée ; dette assumée : les concepts sans preuve possible en MIDI restent au catalogue nommés — décision (d), pas un échec caché.

### Promotion totale et branchement intégral jusqu'au générateur : restes r49 fermés sur preuve, percussions canal 9, corps entier réel et campagne de genres (besoin r_057be5b0, 21 décembre 2026)

Complément additif à la section r_80b101df (G22) et au §15 (G22) ; aucun objectif existant n'est retiré, Intent v1.0, validateur, détecteurs/opérateurs (sauf extension bornée D2) et budgets r42–r46 inchangés. Détail et tâches : [analysis/requirements/r_057be5b0-1040-4578-b741-6696f71ebed9.md](analysis/requirements/r_057be5b0-1040-4578-b741-6696f71ebed9.md). **Rien de ce qui suit n'est livré à ce stade** (chantier 50 à exécuter). Constat vérifié borné (registres commités + sondes pures, aucun run lourd) : couverture r49 fermée par classe (424/419, 78 attestés, 346 lacunes 309/19/18) ; preuves r49 236 concepts (180 prouvés / 29 déclarés / 27 sans preuve ; modernes 62, 40 en décision (d)) ; vocabulaire 49 unités, 185 prouvés utilisés, 68 hors unités ; corps r49 = cycles prédominant→dominante (sonate96 33/96 génériques résiduels aux ancres 0,3,6…), métriques aux frontières, silences en blocs ; percussions refusées par construction : `gm_program_for("drums")=None` (sonde 0,033 s), canal 9 non alloué (`midi_programs.py:33`), `declared_part_without_line` (`composition_generation.py:148`), export refusant « percussion non allouée » (`adaptateurs.midi_file_bytes`) — alors que les concepts `percussion.*` sont prouvés en analyse et les témoins MIDI batterie existent (OPERC-160 : swing 240/240, 320/160, 288/192 ; charleston/backbeat/shuffle/ghost-notes). Zéro concept samba/bossa/rock/funk ni couplet/refrain/bridge/solo nommé dans les 220+16 (recherche sur ids).

**Composants.** (1) Benchmark figé r50 (`r50_benchmark_before`, lecture seule + sondes pures) : comptes registres + parts génériques des 4 demandes + refus percussions, temps réels sous budgets. (2) Couverture détaillée (`course-concepts-coverage.json` étendu additivement + `r50_couverture_guard`) : motif précis par document pour les 346 lacunes, attestations `path`+`heading` exacts, catégories du gabarit conservées, familles jamais déclinées. (3) Preuves r50 (`r50-concept-proofs.json` prolongeant r49 sans réécriture) : rythmique complète (swing en rapports de ticks sur OPERC-160/CM-320, subdivisions/pulsations/groupement ; swing perçu = AUDIO_REQUIRED jamais inféré), percussions/batterie GM canal 9, latin/samba/bossa (OPIAN-300, MHIS-252, AR-111), jazz/blues, rock/funk attestés, formes chanson, solos/alternances, idiomatismes violon/guitare/piano/voix/batterie — prouvé (détecteur+version, témoin dépôt, span) / déclaré / sans preuve / hors périmètre MIDI avec décision (d). (4) Vocabulaire étendu additif (`/2` conservé sauf bump `/3` justifié double-accepté) : chaque prouvé r50 en ≥1 unité hiérarchie événement→œuvre + H×V prouvés, ou décision ; 68 hors-unités r49 et 5 grandfather rejugés sur preuve citée. (5) Écriture percussions canal 9 : allocation dans la table unique `midi_programs.py` (touches GM1 nominales déclarées, jamais inférées des hauteurs), piste type 1 dans `adaptateurs.midi_file_bytes` (nom de piste, absence de `program_change` mélodique sur canal 9 nommée), ligne batterie dans `composition_generation.py` (fin de `declared_part_without_line` pour batterie déclarée ; refus conservé pour mélodique sans ligne/programme). (6) Planificateur corps entier réel (`composition_plan.py` + datation `composition_generation.py`) : métriques/groupements intra-section, silences fins datés, rôles/solos écrits, gabarits modernes/classiques premier rang (prouvés seulement), figuration par instrument/section dont batterie, citations par position, générique résiduel nommé avec motif plan+run-report. (7) Campagne de genres (`r50_campaign_genres`, commandes uniques séquentielles bornées) : samba, jazz/blues, rock, pièce moderne complète via `compose()` sans `vocabulary=` explicite, MIDI relu (programmes + canal 9 + signatures), conversion Timidity/SoundFont réelle (stems hashés, mix sha==MIDI), temps publiés, contre-cas moteur absent/palier/programme ; genre non prouvé = écart nommé, jamais pièce fabriquée. (8) Porte (`r50_promotion_guard`) + écoute humaine `delivery_only` par genre (WAV committés sous `analysis/examples/r50-genres/<genre>/`).

**Données.** Aucune migration destructive : registres r50 additifs versionnés ; `concepts.json` lu seul ; vocabulaire étendu additivement ; ensembles de touches batterie publiés dans le plan (jamais en JSON audio) ; plans anciens lisibles (champs nouveaux absents = générique nommé) ; Intent v1.0 inchangé.

**API.** Signatures conservées (`build_composition_plan`, `compose()`, `midi_file_bytes(document, parties=…)`) ; champs plan additifs (canal/touches batterie par section, métriques intra-section, silences datés, unités par position, motifs génériques) ; liste blanche étendue seulement pour paramètres prouvés validés ; le LLM ne produit toujours que l'Intent/paramètres validés, jamais d'unités, de touches ni de notes.

**Compatibilité.** Chemin historique `midi_file_bytes` sans `parties` (type 0) inchangé ; parties mélodiques r46/r49 relu programmes inchangés ; refus nommés conservés (clé inconnue, touche hors GM1 déclaré, moteur absent) ; les verdicts r45/r46/r48/r49 ne valent pas promotion des genres r50.

**Risques.** Genre décrété sans preuve/pièce — D2/D6 + porte rouge ; relabeling pour baisser le générique — benchmark même demande + contre-cas conservés ; swing sur-affirmé — rapports de ticks + AUDIO_REQUIRED ; touches batterie inventées — déclaration nominale obligatoire ; coût campagne ×4 pièces — paliers r46, séquentiel, budgets par étape, un run lourd, RAM/CPU ≤ 50 %, sorties purgées ; concepts/cours inventés — fragment cité obligatoire.

**Tests et validation.** Scripts `r50_*` rejouables sous timeouts explicites (benchmark avant, couverture détaillée `--countercase`, preuves rythme/genres, vocabulaire, percussions, corps entier, campagne, porte `--countercase`) ; gardes r44/r46/r47/r48/r49 rejouées vertes sans desserrement ; suites du dépôt concernées vertes (politique AGENTS.md inchangée) ; écoute humaine `delivery_only` par genre avant toute promotion (G13/G19/G22/G23).

**Refactoring.** Borné aux frontières ci-dessus : registres additifs, `midi_programs.py` (canal 9), `adaptateurs.py` (piste percussion), `composition_generation.py` (allocation + datation intra-section), `composition_plan.py` (corps réel), `composition_vocabulary.py` (acceptation `/3` seulement si justifiée), scripts `r50_*`. Aucun détecteur déplacé, aucune théorie dupliquée ; `_fill_labels` conservé comme repli nommé ; dette assumée : spectral/électroacoustique, mains/doigté/respiration/contexte visuel restent décisions nommées hors périmètre MIDI actuel.

### Contenu stylistique réel, mesuré et opposable : patterns par genre, anti-recyclage et promotion par preuve d'usage (besoin r_0866cee0, 22 décembre 2026)

Complément additif à la section r_057be5b0 (G23) ; aucun objectif existant retiré, Intent v1.0, validateur, budgets r42–r46 et sobriété inchangés. Détail et tâches : [analysis/requirements/r_0866cee0-2180-44d3-a6bb-ed0516181dff.md](analysis/requirements/r_0866cee0-2180-44d3-a6bb-ed0516181dff.md). **Rien de ce qui suit n'est livré à ce stade** (chantier 51 à exécuter). Constat vérifié borné (22 décembre 2026, fichiers relus sur disque, aucun run lourd) : `analysis/examples/r50-genres/` ne contient que `jazz-blues/` et `piece-moderne/` (samba et rock absents) ; 0 occurrence de clave/montuno/walking/comping/riff dans `composition_generation`/`composition_product`/`rendering`, seuls patterns écrits `charleston`/`backbeat` (`composition_generation.py:228-243`, `composition_plan.py:157-175`, touches GM38/42/44 `midi_programs.py:110-114`) ; jazz/blues r50 sans grille/comping promus et squelette I–ii en boucle ; corps classique par `_fill_labels` générique (29/32 sonate r48). Les sources imposées existent toutes (`OPIAN-300`, `OMPRD-386`, `OPERC-160`, `OCOMP-493`, `CM-371/373/375`, `CM-320`, `MLAN-335`, `MHIS-322`, `MLAN-233`).

**Composants.** (1) Benchmark r51 avant contenu (`r51_benchmark_before`) : même demande r48 + mesures anti-recyclage r50 (suites de degrés, accords distincts, `generic_unproven` par section, diversité de patterns par instrument), temps réels par étape vs budgets (méthode métrique : reproduction bornée → benchmark figé → preuve par rejeu). (2) Patterns nommés par genre branchés dans `composition_plan.py` (gabarits de section : samba A/B, blues 12, chanson, sonate) et écrits avec datation ticks exacte dans `composition_generation.py` (pistes/canaux séparés piano dissocié, canal 9 touches nommées via `midi_programs.py`), chaque pattern cité par fragment source exact (chemin+heading). (3) Vocabulaire : unités nouvelles seulement adossées à un pattern instancié puis relu dans la pièce (fragment+mesure+unité exigés ensemble). (4) Campagnes par genre à commande unique bornée (`r51_campaign_<genre>`, sorties sous `$TMPDIR` puis copies uniques `analysis/examples/r51-<genre>/` : plan, MIDI type 1 relu, MusicXML, stems Timidity hashés, mix sha = MIDI committé, run-report temps/budgets). (5) Porte `r51_contenu_guard`. (6) Écoute humaine `delivery_only` des cinq WAV. La tâche `r50-validation-ecoute-genres` est resserrée aux deux WAV r50 réellement committés, sans valeur de promotion r51.

**Données.** Aucune migration destructive : registres/plans r48/r50 lisibles, benchmark r48 figé relu jamais réécrit ; sorties r51 nouvelles additatives ; aucun blob audio en JSON.

**API.** Signatures conservées (`build_composition_plan`, `compose()`, `midi_file_bytes(document, parties=…)`) ; champs plan additifs (pattern nommé par section touches/positions ticks, suite de degrés publiée, mesures anti-recyclage, écarts de tentative). Aucun champ Intent nouveau ; le LLM produit toujours seulement l'Intent validé, jamais patterns ni touches.

**Compatibilité.** Pièces r46/r48/r49/r50 inchangées ; refus mélodique sans ligne conservé ; WAV r50 = tentatives non promuees tant que les patterns r51 ne sont pas relus dans leurs MIDI committés.

**Seuils opposables.** Samba clave ≥80 % mesures ±1 tick, montuno ≥75 % mesures piano ; jazz/blues walking ≥90 % temps, swing médian hors [0,9;1,1] ; rock riff ≥80 % mesures, batterie kick 36 + snare 38 + hat 42/46 distincts ; moderne solo ≥4 mesures ; classique `generic_unproven` ≤25 % corps hors queue citée. Anti-recyclage : squelette partagé >80 % entre genres différents ou générique >25 % = échec nommé non promu. En dessous des seuils : tentative publiée avec écart nommé, jamais le genre.

**Risques.** Batterie générique renommée en samba/rock — relecture MIDI touches/positions par la porte ; squelette recyclé — seuil dur + comparaison r48 ; citations en queue promues comme corps — taux par section publiés ; swing affirmé sans mesure — ratios + seuil médian ; coût ×5 pièces — séquentiel, budgets par étape, RAM/CPU ≤50 %, sorties bornées.

**Tests et validation.** Scripts `r51_*` rejouables sous timeouts explicites (benchmark avant, patterns par genre `--countercase`, campagnes `--verify-only`, porte `--countercase`) ; gardes r48/r49/r50 vertes sans desserrement ; suites du dépôt concernées vertes (politique AGENTS.md inchangée : aucun test unitaire créé, aucun validateur/CI modifié) ; écoute humaine `delivery_only` avant promotion (G24).

**Refactoring.** Borné : `composition_plan.py`, `composition_generation.py`, `midi_programs.py` (touches nouvelles seulement déclarées), vocabulaire additif conditionné à la preuve d'usage, scripts `r51_*`. Aucun détecteur déplacé ni théorie dupliquée ; `_fill_labels` conservé comme repli nommé compté dans le taux générique ; dette assumée : mains/doigté non encodés au-delà des pistes séparées, spectral/électroacoustique et swing perçu hors écriture MIDI restent décisions nommées.

### Reconnaissance de style d'abord et contenu par genre instancié : profils validés, routage, porte étendue (besoin r_61bb476a, 22 décembre 2026)

Complément additif à la section r_0866cee0 (G24, chantier 51 conservé tel quel : pièces, porte et verdicts inchangés ; sa tâche d'écoute bloquée reste trace historique sans valeur de promotion r52). Intent v1.0, validateur, budgets r42–r46 et sobriété inchangés. Détail et tâches : [analysis/requirements/r_61bb476a-8a8c-4453-b8e1-6223da2ac18c.md](analysis/requirements/r_61bb476a-8a8c-4453-b8e1-6223da2ac18c.md). **Rien de ce qui suit n'est livré à ce stade** (chantier 52 à exécuter). Constat vérifié borné (22 décembre 2026) : les patterns r51 existent (`RIFF_CELLS`, walking, `cinq_coups_*_p7`, `blues12_labels` sous paramètre défaut `none`) mais aucun routage par genre dans `compose()` et 0 concept de style sur 220 dans `concepts.json` ; la samba r51 est non promue (fragments sans ticks de clave traditionnelle).

**Composants.** (1) `style_study` nouveau : profils par genre par projection des détecteurs existants (`swing_relations`, `rhythmic_*`, `pulse_*`, `clock_discovery`, `percussion_relations`, `tonal_context`, `formal_relations`, `orchestral_material`) sur témoins nommés du dépôt, puis classifieur déterministe borné (score, traits mesurés/contraires, confidence, refus nommé) — aucun détecteur nouveau ni modifié dans sa sémantique. (2) Routage genre→profil validé dans `composition_plan.py`/`composition_product.py` : demande sans reconnaissance = refus nommé avant génération ; gabarits §4–§8, rôles écrits, objectifs mélodiques par section, harmonie depuis unités prouvées (`_fill_labels` repli nommé compté), couches percussives nommées dans `composition_generation.py` (touches déclarées `midi_programs.py`). (3) Vocabulaire/registre : concepts de style et unités admis seulement sur profils validés puis sur mesures relues (fragment+mesure+unité). (4) Campagnes `r52_campaign_<genre>` à commande unique bornée (sorties `$TMPDIR` puis copies uniques `analysis/examples/r52-<genre>/`). (5) Porte `r52_contenu_guard` étendant `r51_contenu_guard` sans desserrement : rouge si génération sans reconnaissance, pattern absent, batterie à une touche, squelette >80 %, générique >25 % ou WAV sans sha concordant. (6) Écoute humaine `delivery_only` du panneau r52, puis promotion/clôture par genre.

**Données / API / compatibilité.** Aucune migration : profils et pièces additifs versionnés, registres r48–r51 lisibles inchangés, aucun blob audio en JSON. Signatures conservées ; champs plan additifs (profil validé + traits par section, rôles, objectif mélodique, écart de tentative) ; refus « style non identifiable » explicite et distinct des autres échecs. Pièces r46–r51 inchangées ; la samba r51 reste tentative non promue historique.

**Risques.** Sur-apprentissage des témoins étiquetés (contre-cas opéra/silence/entrée courte + refus nommés obligatoires) ; clave traditionnelle inventée (nom honnête + écart nommé si les fragments ne donnent pas les ticks) ; contournement du routage par les anciennes campagnes (la porte exige le profil dans le plan produit) ; coût profils + six pièces (séquentiel borné, un run lourd, timeouts par étape, RAM/CPU ≤50 %, budgets publiés par étape, méthode métrique : benchmark figé avant → rejeu après).

**Tests et validation.** Scripts `r52_*` rejouables sous timeouts explicites (benchmark avant, style-study/classifieur `--countercase`, campagnes `--verify-only`, porte `--countercase`) ; portes r44/r46/r48/r49/r50/r51 vertes sans desserrement ; politique de tests inchangée (aucun test unitaire créé, aucun validateur/CI modifié) ; écoute humaine `delivery_only` avant promotion (G25).

**Refactoring.** Borné à `composition_plan.py`, `composition_generation.py`, `composition_product.py`, `midi_programs.py` (touches déclarées), registre/vocabulaire additifs conditionnés aux profils, scripts `r52_*` ; le nouveau `style_study` consomme les détecteurs sans les déplacer. Dette assumée et nommée : mains/doigté non encodés au-delà des pistes séparées, swing perçu au-delà des ratios écrits, spectral/électroacoustique hors périmètre MIDI, ticks traditionnels absents des fragments sources le cas échéant.

**Clôture promotion par l'usage (21 décembre 2026, escalade §5).** [analysis/examples/r52-promotion-usage.md](analysis/examples/r52-promotion-usage.md) fige, par genre, la règle d'admission d'un pattern : fragment source exact (chemin + heading) ∧ mesure relue dans la pièce committée (positions/touches/hauteurs/silences, porte r52) ∧ unité de vocabulaire d'accueil non vide ; à défaut, décision nommée à motif technique précis (D1 mains non encodées au-delà des pistes séparées ; D2 ticks de clave traditionnelle absents des fragments — cycle P-7 seul nommé ; D3 surdo/tamborim/téléco-téco sans touche ni tick sourcé ; D4 swing perçu non inférable des rapports de ticks ; D5 doigtés/cordes/gestes guitare non modélisés ; D6 funk pur sans profil propre ; D7 spectral/électroacoustique hors périmètre MIDI ; D8 voix chantée/prosodie non encodées ; D9 film sans image, viola non instanciée ; D10 profil classique borné n=1 routant sans prouver un style, formes déclarées ; D11 pas de promotion par analogie entre moderne/film/voix ; D12 écoute humaine absente). Vingt-trois lignes de patterns instanciés (samba 4, jazz-blues 4, rock 4, moderne 3, film 2, voix 3, classique 3) portent les trois preuves ; la samba reste tentative non promue machine. Anti-recyclage publié par la porte : squelette max inter-genres 0,7308 (avant routage 1,0), `generic_unproven` ≤0,0233 du corps (avant 0,25), accords distincts 3–7 par pièce ; paire même-kind moderne~voix 0,9062 publiée hors verdict. **Aucun genre n'est déclaré composé/prouvé à l'écoute** : le panneau r52 (`r52-validation-ecoute-genres.md`) ne porte aucun verdict enregistré (sept cases vides) ; « promue » aux run-reports est rabaissé en instancié mesuré non promu (seuil machine reconnaissance préalable + patterns relus + WAV sha-vérifié), pas verdict d'écoute ni promotion. Porte : verte sur les pièces mesurées, rouge nommée sur pattern absent / samba promue par erreur / promotion sans fragment, mesure ou unité (contrôle synthétique borné consigné au bilan de clôture). Aucun seuil desserré, aucune migration, aucun nouveau run musical. Escalade (§5 de la clôture) : passe audio bornée sur les WAV committés (ratios d'onsets vrai/contrôle de 118,1 samba à 0,34 voix ; inconclusive pour le legato film/voix après balayage de décalage) et statut unique sans promotion avant verdict — instancié mesuré non promu par genre, preuve à l'écoute (verdict humain signé par sha WAV) seule en lacune D12 pour les sept genres ; rouge PROMOTION_SANS_PREUVE intégré à la porte r52 committée.

### Pièce contemporaine alternative complète : basse gouvernante, batterie complète, subtilités écrites (besoin r_72405ac2, 21 décembre 2026)

Complément additif aux sections r_0866cee0 (G24, chantier 51) et r_61bb476a (G25, chantier 52), conservés tels quels : pièces, portes et verdicts inchangés ; le verdict éventuel du panneau r52 ne vaudra ni promotion r53 ni preuve de la pièce ci-dessous. Intent v1.0, validateur, budgets r42–r46, planification par défaut du vocabulaire et sobriété (LLM cantonné à l'Intent validé) inchangés. Détail et tâches : [analysis/requirements/r_72405ac2-3403-48e2-b208-3a04d1448947.md](analysis/requirements/r_72405ac2-3403-48e2-b208-3a04d1448947.md). **Rien de ce qui suit n'est livré à ce stade** (chantier 53 à exécuter). Constat vérifié borné (21 décembre 2026, relecture mido des MIDI committés, aucun run lancé) : vélocité 64 uniforme (écart-type 0) sur rock/moderne-film-voix/jazz-blues r52 ; batterie moderne sans kick (38/42/44), jazz-blues réduite à 42/44, rock à 4 touches sans fills ni crash/ride ; aucune pièce ne porte voix + 2 guitares + basse gouvernante continue.

**Composants.** (1) Couche basse d'abord dans `composition_plan.py`/`composition_generation.py` : ligne de basse complète publiée par mesure au plan et au run-report (hauteurs, rôle par section pulse/walking/ostinato-pédale/silence écrit, approches nommées), écrite **avant** les autres parties qui s'y conforment ; tessiture/motifs de basse exigés (ligne SATB renommée = échec nommé). Sources citées par fragment exact avant instanciation (`harmony.persistent_bass_support`, `harmony.modal_bass_center`, `style.walking_bass_ligne`, `style.riff_rock_basse_pontee`, cours basse/guitare/batterie du dépôt). (2) Batterie complète canal 9 : couches nommées par section (kick 36, snare 38 + ghost notes, hi-hat 42/46 distincts, toms 41-50 fills aux transitions, crash 49/52, ride 51/59 aux articulations), positions en ticks publiées ; OPERC-160/OMPRD-386/`percussion.*` cités. (3) Parties voix/guitares : piste voix lead chantable alignée (tessiture/texte), guitare 1 rythmique, guitare 2 lead/texture, rôles/alternance et solo écrits au plan, tacet relu par absence d'événements. (4) Objets de subtilités au plan (notes étrangères ≥3 types, suspensions ≥2, préparation→résolution, position métrique) écrits au MIDI et relus à la position exacte ; vélocités par partie (min/médiane/max publiés), microtimings mesurés si le genre l'exige, articulations sonore vs notée. (5) Campagne `r53_campaign_piece_alternative` à commande unique bornée chronométrée (un run lourd, enveloppe ≤50 % RAM/CPU, conversion Timidity ≤20 s/conversion) livrant `analysis/examples/r53-piece-alternative/` (plan, MIDI type 1, MusicXML, stems, mix sha = MIDI committé, run-report). (6) Porte `r53_contenu_guard` étendant `r52_contenu_guard` sans desserrement. (7) Écoute humaine `delivery_only` du panneau devagent, puis promotion par l'usage.

**Données / API / compatibilité.** Aucune migration : artefacts additifs versionnés sous `analysis/examples/r53-*/`, registres et rapports historiques lus inchangés, aucun blob audio en JSON. Signatures conservées ; paramètres de génération additifs (ligne de basse publiée, rôles par section, patterns batterie, subtilités, politique de vélocités) avec valeurs par défaut non dégradantes pour les parcours r46–r52 ; refus nommés conservés et étendus (basse absente/non gouvernante, batterie à une touche, vélocités uniformes, subtilité annoncée absente du MIDI, promotion sans WAV committé). Le gabarit classique reste disponible pour le répertoire classique.

**Risques.** Basse de racines plaquée (motifs nommés + relecture mesure par mesure exigés) ; batterie « complète » en patron répété décoratif (seuils par touche/section + fills aux transitions) ; subtilités déclarées non écrites (garde-fou à la position exacte, rouge nominatif) ; vélocités différenciées inaudibles ou agressives (écoute avant promotion) ; coût d'une pièce complète au-delà des paliers r44 (benchmark figé avant, commande unique chronométrée, dépassement = échec nommé, aucun relèvement de budget par décret) ; confusion avec les verdicts r52 toujours vierges (la pièce r53 a son propre panneau `delivery_only`).

**Tests et validation.** Scripts `r53_*` rejouables sous timeouts explicites (benchmark avant sur reproduction bornée unique, campagne `--verify-only`, porte `--countercase` avec rouges synthétiques par échec nommé) ; portes r44/r46/r51/r52 vertes sans desserrement ; politique de tests inchangée (aucun test unitaire créé, aucun validateur/CI modifié) ; écoute humaine `delivery_only` avant promotion (G26).

**Refactoring.** Borné aux couches de génération existantes (`composition_plan.py`, `composition_generation.py`, `composition_product.py`, touches déclarées dans `midi_programs.py` le cas échéant), aucun détecteur ni opérateur r44/r46 déplacé, aucune théorie dupliquée ; `_fill_labels` reste le repli nommé compté dans `generic_unproven`. Dette assumée et nommée : doigtés/slides non encodés au-delà du GM honnête, voix chantée réelle hors ligne guide, spectral/électroacoustique hors périmètre MIDI, microtiming perçu au-delà des ticks mesurés.

**Clôture promotion par l'usage (22 décembre 2026, documentaire seulement).** [analysis/examples/r53-promotion-usage.md](analysis/examples/r53-promotion-usage.md) fige, pour la pièce committée `r53-piece-alternative`, la règle d'admission d'un pattern : fragment source exact (chemin + heading) ∧ mesure relue dans la pièce committée (positions/hauteurs/touches/silences, porte r53) ∧ unité de vocabulaire d'accueil non vide ; à défaut, décision nommée à motif technique précis (D1 écoute humaine absente — promotion suspendue, pièce jamais déclarée terminée ; D2 doigtés/cordes/slides/bends/vibrato non modélisés au-delà du GM honnête, articulations notées vs sonores publiées ; D3 voix chantée réelle au-delà de la ligne guide GM ; D4 microtiming perçu non inféré des +12 ticks écrits ; D5 spectral/électroacoustique hors périmètre MIDI ; D6 pédale en hauteur étrangère assumée et nommée ; D7 formes déclarées au plan jamais détectées ; D8 une mesure = un créneau, `meter_at_slot` refusé avec la basse gouvernante). Dix-sept lignes de patterns instanciés mesurés (basse pulse/walking/ostinato/pédale 24/24 concordantes, batterie 11 touches canal 9 avec ghost notes/fills/crash/ride, voix + 2 guitares à rôles alternés avec tacets vérifiés et solo 4 mesures, 5 types de notes étrangères + 2 suspensions au tick exact, forme alternative et métriques relues) portent les trois preuves. Anti-recyclage publié par la porte : partage max 0,6786 sur 20 suites r46-r52 (seuil 0,80), `generic_unproven` 0,0 du corps (seuil 0,25), 6 accords distincts, commande unique 6,292 s sous budgets r42-r46. **Aucun pattern n'est déclaré prouvé à l'écoute** : aucun verdict du panneau devagent n'est enregistré au dépôt pour cette pièce ; « promu » au run-report est rabaissé en instancié mesuré non promu à l'écoute (seuil machine critique+gates+WAV sha-vérifié), pas verdict d'écoute ni promotion. Porte : verte sur la pièce mesurée, rouge nommée `PROMOTION_SANS_PREUVE` (relue dans le document de clôture à chaque rejeu) sur promotion sans fragment, mesure ou unité manquants — contre-cas synthétique committé dans `--countercase`, aucun seuil desserré, aucune migration, aucun nouveau run musical.

### Politique de migration et livraison

- Introduire les contrats minimaux au premier besoin vertical. Commencer par une relation harmonique et contrapuntique déjà étayée, l'exposer comme observation/évaluation/proposition sans recopier la théorie. Unifier progressivement les autres parcours et éliminer la duplication quand elle est démontrée.
- Ne pas renommer massivement le package ni les IDs de concepts ; préserver rapports et CLI existants via adaptateurs. Les clients anciens conservent la sémantique v1 ; les nouveaux rapports portent leur propre version. Les extensions de contrat sont compatibles ou accompagnées d'une migration explicite.
- Chaque lot utile contient capacité, intégration, preuve musicale appropriée et limites ; intégrer sur main selon le flux convenu. Ne pas rouvrir un sujet clos sans manque essentiel ou extension de périmètre explicitée ; l'ajout d'un usage compositionnel est une extension, non une négation des acquis analytiques.
- Les validations existantes restent une ressource. Exécuter le vrai moteur sur entrées pertinentes, y compris réalisations originales nécessaires au nouveau volet, examiner sorties et contre-cas, garder preuves proportionnées. Workflows musicaux dédiés autorisés selon les consignes ; ne pas créer/modifier/exécuter des suites de tests ni modifier CI documentaire/déploiement sans autorisation distincte. Le planificateur peut proposer une décision de stratégie de non-régression future mais ne la présume pas.
- Les agents disposent de zones d'écriture identifiées ; le responsable d'un contrat partagé approuve ses changements. Pas de modification simultanée des mêmes fichiers centralisés sans coordination ; préférer des extensions de modules et intégrations étroites. Le suivi AVANCEMENT.md reste la référence des sujets anciens, à relier aux chantiers sans inventer un pourcentage global.

## Interfaces (API, UI, IO)

### API interne et transport

La façade Python est le contrat d'usage primaire (nommage indicatif à stabiliser en premier lot). Le transport HTTP est une adaptation sans logique musicale. Le SDK Python ne requiert pas un serveur pour exécuter les opérations.

```python
# Exemple de contrat cible, non exécutable tant que la façade n'est pas livrée.
client = AnaMu(workspace=workspace, knowledge_version=version)
p = client.projects.create(document=imported_document)
r = client.revisions.apply(p.id, expected_revision_id=p.head,
    patch=[AddIntent(...), AddLock(...)])
ops = client.operations.list(mode="propose", domain="harmony")
job = client.compose(project=p.id, revision=r.id,
    intent_ids=[...], scope=..., budget=..., seed=42)
result = client.runs.get(job.id)
client.proposals.adopt(p.id, result.proposals[0].id,
    expected_revision_id=r.id)
```

Les opérations élémentaires doivent être accessibles indépendamment d'un projet persistant (contexte temporaire ou snapshot fourni), pour permettre un éditeur de notes, un outil de recherche, un logiciel de notation ou une intégration DAW. Les opérations composées réutilisent le même contrat. Pas d'obligation d'utiliser un format MIDI comme interface universelle.

| Groupe REST /v1 (cible) | Exemples de ressources et actions |
| --- | --- |
| Capacités | GET /capabilities ; GET /operations?domain=&mode= ; GET /operations/{id} ; POST /operations/{id}/runs |
| Savoir | GET /knowledge/concepts ; GET /knowledge/concepts/{id} ; GET /knowledge/relations ; GET /knowledge/sources/{id} (selon droits) |
| Entrées / projets | POST /imports ; POST /projects ; GET /projects/{id} ; GET /projects/{id}/revisions/{rev} ; POST /projects/{id}/revisions (patchs) |
| Analyse et édition | POST /analyses ; POST /compositions ; POST /evaluations ; POST /transformations ; POST /corrections ; POST /arrangements ; POST /performances ; POST /renders |
| Propositions | GET /runs/{id}/proposals ; GET /proposals/{id} ; POST /projects/{id}/adoptions ; POST /projects/{id}/rejections ; POST /comparisons |
| Graphe et preuves | GET /projects/{id}/revisions/{rev}/observations ; GET .../claims ; GET .../dependencies ; GET .../conflicts ; GET /explanations/{id} |
| Corpus et mémoire | GET /corpora ; POST /corpus-extractions ; POST /statistics ; POST /discoveries ; POST /memory/search ; POST /memory/instantiate |
| Travaux et artefacts | GET /runs/{id} ; POST /runs/{id}/cancel ; GET /runs/{id}/events ; POST /exports ; GET /artifacts/{id} |

Les routes avec ... sont relatives à la même révision. Les intentions/verrouillages sont édités par commandes typées de révision ; des endpoints de commodité peuvent déléguer à ces commandes. Les ressources listées sont des cibles, à exposer au fil des verticales ; une capacité indisponible doit être annoncée dans /capabilities, pas simulée.

Appels rapides synchrones possibles ; travaux longs (recherche, corpus, rendu) retournent un run ID, avec état, progression par étapes, annulation, résultats partiels et expiration documentée. HTTP 202 pour acceptation asynchrone ; polling obligatoire supporté, SSE facultatif pour événements de run (pas de WebSocket obligatoire). Une déconnexion client ne vaut pas annulation. Travaux en processus séparé lorsque charge ou isolation l'exige. Pagination et filtrage des grands graphes/observations. Préférer fichiers binaires ou flux pour les artefacts volumineux.

### Contrats externes

Exemple simplifié d'entrée de proposition :

```json
{
  "schema_version": 1,
  "project_id": "p-opaque",
  "revision_id": "r-opaque",
  "scope": {"clock_id": "score-qn", "start": [0, 1], "end": [8, 1]},
  "intent_ids": ["i-harmony", "i-form"],
  "operation": "compose.develop",
  "parameters": {"allow_plan_alternatives": true},
  "seed": 42,
  "budget": {"max_expansions": 5000}
}
```

Les valeurs numériques ci-dessus ne sont que des exemples de paramètres, pas des objectifs du projet.

Exemple simplifié de résultat :

```json
{
  "schema_version": 1,
  "run_id": "run-opaque",
  "base_revision_id": "r-opaque",
  "status": "partial",
  "termination": "budget_exhausted",
  "proposals": [{"id": "prop-opaque", "feasibility": "satisfied", "patch_ref": "patch-opaque",
    "evaluation_ref": "eval-opaque", "explanation_ref": "exp-opaque"}],
  "conflicts": [],
  "missing_inputs": [],
  "limits": ["Alternatives non exhaustives"],
  "reproducibility": {"seed": 42, "engine_version": "...", "knowledge_fingerprint": "..."}
}
```

Le statut de run (queued, running, completed, partial, blocked, cancelled, failed) est séparé du statut musical et de la terminaison de recherche (objective_satisfied, frontier_exhausted, proven_infeasible, budget_exhausted, missing_evidence, cancelled...). Une demande valide mais musicalement incompatible n'est pas une erreur HTTP 500 ; retourner résultat de domaine et explication. Erreurs de transport structurées : code stable, message, détails localisés, révision attendue/actuelle si pertinent, caractère récupérable. HTTP 400/422 pour contrat invalide, 404 pour ID absent, 409 pour conflit de révision, 413 pour taille excessive, 429 pour capacité de travail limitée, 5xx pour erreur système. Idempotency key pour création/adoption à distance lorsque réessayable. Version majeure dans URL et schémas ; changements incompatibles par nouvelle version, champs inconnus compatibles selon règles documentées.

### Sécurité et déploiement

La portabilité du savoir est une exigence d'intégration : le compilateur historique résout actuellement les sources depuis le checkout (REPO_ROOT dans knowledge.py). C02 et C08 doivent fournir un fournisseur de savoir configurable et une édition portable versionnée (manifestes, IDs, assertions, opérations, empreintes et références autorisées), installable ou chargeable sans disposer du clone complet. Ne pas embarquer les corpus privés ni des textes tiers non redistribuables ; les ressources optionnelles manquantes restent signalées. Démontrer un client réellement externe dans un environnement hors checkout, utilisant une édition de savoir identifiée, avant de déclarer G09 satisfait.

Par défaut bibliothèque locale ou serveur lié à loopback. Si exposé au réseau : authentification, autorisation par projet/corpus, TLS via couche de déploiement, isolation des espaces, quotas et limitation de concurrence, journal sans contenu privé non nécessaire. Le serveur n'accepte pas de chemin arbitraire du système de fichiers ni de code, pickle, plugin ou URL distante à exécuter ; les entrées passent par IDs/flux autorisés, contrôle de format et limites d'expansion XML/archives/audio. Désactiver entités XML externes et téléchargements implicites ; workers à privilèges minimaux, budgets et répertoires dédiés. L'adoption d'un patch contrôle autorité et verrouillages côté service, même si le client les a déjà contrôlés. Les exports ne donnent pas accès aux originaux privés. Pas de télémétrie musicale externe obligatoire.

### Contrat de reprise, idempotence et artefacts

La première façade réseau peut utiliser une file locale bornée et une persistance des états de run ; pas de broker obligatoire. Au redémarrage, un run interrompu est signalé comme tel, sauf si un vrai mécanisme de checkpoint compatible a été livré. Un checkpoint référence le snapshot et les versions, la frontière de recherche, la politique et l'état aléatoire nécessaires à la reprise ; un simple pourcentage ne suffit pas. La reprise n'adopte jamais implicitement un résultat sur une nouvelle tête.

Pour une commande réessayable, stocker la clé d'idempotence avec le principal, la ressource, l'empreinte de la requête et le résultat : même clé/même requête → même résultat ; même clé/payload différent → conflit explicite. Un résultat de run et son artifact manifest identifient version, taille, hash, MIME, portée, origine temporelle (si pertinente) et droits. Les fichiers binaires ne transitent pas dans des objets de graphe JSON ; l'accès par ID vérifie l'autorisation de l'appelant. Les sorties privées et caches dérivés restent hors Git sauf preuve partageable explicitement choisie.

Ne fixer des objectifs de performance qu'après instrumentation sur de vrais parcours : temps par opération, expansions/évaluations de recherche, taille des snapshots, invalidations et volume d'artefacts. Les limites de ressources de sécurité demeurent configurables dès le premier service.

### IO et interfaces humaines

| Format / interface | Politique |
| --- | --- |
| JSON canonique | État, graphes, intentions, patchs, résultats, métadonnées. Versionné, documenté ; préserve identités et inconnus. |
| MIDI SMF | Import via mido et export de performance/notes ; perte de graphie, identité vocale, accordages et gestes selon encodage ; signaler pertes. |
| MusicXML | Import/export progressif de notation, voix, articulations, mesures ; sous-ensemble déclaré, répétitions et graphies complexes non supposées supportées. |
| Humdrum, DCML, grilles jazz, LilyPond borné | Préserver lecteurs existants, annoncer capacités réelles et limites ; exporter uniquement si opération implémentée. |
| Texte / paroles | Texte encodé, langue, syllabes/phonèmes, repères temporels explicites ; ne pas déduire la voix chantée d'un timbre GM. |
| PCM WAV et pistes | Signal de référence, formats/canaux/fréquences explicites ; autres codecs via adaptateurs facultatifs. Rendre stems/master et chaîne de production. |
| CLI | anamu-analyze demeure compatible ; nouveaux cas d'usage via sous-commandes ou nouvelle entrée CLI sans changer silencieusement les anciens rapports. |
| UI | Site pédagogique existant préservé ; les clients externes gèrent édition, navigation, audition, affichage des alternatives. API et contrats suffisants pour leur intégration, aucun DAW propriétaire requis. |

Pour chaque import/export, retourner rapport de conversion : modalités réellement interprétées, transformations, avertissements, pertes, identifiants et correspondances. Aucun aller-retour sans perte promis pour un format qui ne peut exprimer tous les objets.

## Risques & dettes

| Risque | Traitement / signal de blocage |
| --- | --- |
| Silos et duplication de théorie | Réutiliser évaluateurs existants via opérateurs communs ; démontrer analyse et construction utilisant la même relation. Dépendances par contrats, pas appels privés croisés. |
| Graphe/plateforme construits avant le savoir | Introduire les primitives au premier besoin musical, aucune phase de réarchitecture globale ; fermer des verticales opérationnelles. |
| Explosion combinatoire et oscillations | Domaines bornés, heuristiques, déduplication, budgets, invalidation locale, retour partiel. Ne pas présenter échec heuristique comme impossibilité. |
| Contradictions entre agents ou objectif humain | Arbitrage explicite, vecteur d'évaluation, verrouillages centralisés, preuve/objection et alternatives ; ne jamais écraser un choix humain. |
| Couverture académique incomplète | Reprendre sujets D01–D13, vérifier savoir essentiel et capacité démontrée ; distinguer indexation, savoir, opération et preuve. |
| Cadres culturels et perception | Systèmes de coordonnées/cadres paramétrables, modalités et statut épistémique ; aucun diagnostic tonal, culturel ou émotionnel universel. |
| Formats et preuves partielles | Adaptateurs à pertes explicites, alignements versionnés ; traiter entrées absentes plutôt que faux résultats. |
| Corpus pop indisponible, droits et biais | Ingestion privée sur autorisation, séparation des variantes, provenance et couverture ; pas de copie brute ni d'attribution causale du succès. |
| Réalisation audio et voix | Backend simple d'abord, ressources licenciées, limites de jouabilité/écoute, contrôle de latence des effets ; ne pas promettre rendu vocal naturel ni jugement humain automatisé. |
| Performance et taille des états | Mesurer compilations, analyses, recherche et rendu sur parcours réels ; cache versionné, partage structurel, stockage externe d'artefacts, instrumentation ciblée. |
| Dette de non-régression et consignes obsolètes | Harmoniser les documents de phase, conserver politique tests/CI ; preuves musicales existantes et autorisées, stratégie de tests à décider explicitement. |
| Concurrence de développement | Propriétaires de frontières, adaptateurs temporaires, commits petits et intégrés, conflits de contrats traités avant fusion. Pas de registre central édité par tous. |
| Sécurité des entrées et données privées | Contrôle de ressources, isolation, validation formats, accès explicite, pas d'exécution de code tiers ni de publication automatique. |
| Promotion totale sur-affirmée (catalogue/générique présentés comme langage, genre sans pièce, swing inféré du MIDI quantifié, batterie inventée) | Preuve citée ou décision nommée avant toute promotion (D2) ; benchmark figé même demande, part générique publiée par pièce ; genre promu seulement avec pièce écoutée ; swing en rapports de ticks, swing perçu AUDIO_REQUIRED ; touches canal 9 déclarées, jamais inférées ; porte r50 rouge sur chaque contre-cas. Risque ouvert tant que le chantier 50 n'est pas exécuté : preuves des genres nommés, écriture batterie et corps intra-section restent à livrer. |

Le suivi de l'audit indiquait D05–D12 non évalués, et des capacités très inégalement documentées dans D01–D04/D13. Aucun pourcentage de maturité globale n'est dérivé de ces chiffres. Les capacités de ces domaines doivent être vérifiées dans le code et les preuves, non déclarées absentes ou acquises selon les seuls paliers. L'audit ne constitue pas un benchmark. Les dépendances exactes, les performances et la maturité des implémentations audio, corpus et API restent à établir par les chantiers.

## Découpage recommandé en chantiers (5-10, indépendants)

Neuf chantiers à propriétaires distincts. Indépendance signifie zones de code et résultats propres, travail possible en parallèle via contrats et adaptateurs, pas absence de dépendance musicale. Les interfaces minimales partagées sont livrées en premier dans C01/C02, tandis que les autres chantiers avancent sur leurs modules existants. Les IDs C01–C09 sont propres à cette architecture ; conserver les références historiques D01–D13 et leurs sous-sujets (H, C, R, etc.) sans les renommer. Le planificateur doit en dériver les lots, pas recopier un nouveau catalogue administratif.

| Chantier | Responsabilité exclusive | Héritage et objectifs |
| --- | --- | --- |
| C01 — Modèle, représentation et IO | Modèles, coordonnées, identités, patchs, alignements, codecs/import/export | D13 ; G01, G02, G04, G09, G11 |
| C02 — Savoir, graphe et raisonnement coopératif | Contrat d'opérations, graphe, agenda, recherche et arbitrage, preuves | D12/D13 transversaux ; G01–G05, G07, G10 |
| C03 — Harmonie et polyphonie | Harmonie, contrepoint, voix, évaluateurs et constructeurs | D01, D02 ; G01–G05 |
| C04 — Matériau, rythme et architecture musicale | Mélodie, motifs, temporalité, forme, réduction, systèmes modaux/post-tonaux et cadres stylistiques | D03, D04, D05, D09, D10 ; G01–G03, G05, G08 |
| C05 — Arrangement, voix et interprétation | Instrumentation, texture, prosodie, texte, dramaturgie, performance | D06, D08, D11 ; G05, G07, G08 |
| C06 — Acoustique, synthèse et production | Signal, rendu, synthèse, mixage, spatialisation et effets | D07 et production nouvelle ; G08 |
| C07 — Empirique et mémoire | Corpus, extraction, statistiques, découverte, mémoire abstraite | D12 empirique ; G06, G10 |
| C08 — API et service applicatif | Façade Python, REST, persistance, sessions, jobs, concurrence et sécurité | Nouvelle couche produit ; G04, G09, G10 |
| C09 — Intégration verticale et clôture | Adaptation du moteur historique, parcours de bout en bout, preuves communes, coordination de migration | D01–D13 transversal ; G07, G08, G09, G11 |

### C01 — Modèle, représentation et IO

- **Zone** : model/, adapters/, contrats de coordonnées et codecs ; coordination avec mainteneurs des lecteurs historiques.
- **Premiers lots** : adapter les événements MIDI et partition existants vers identités/portées explicites, représentation de l'intention et patch/lock, conservation de sources et rapports de conversion. Étendre vers performance/audio, texte et systèmes d'accordage au fil des besoins.
- **Livrables** : objets communs consommables par domaines et application, validation structurelle des patchs, import/export explicite et compatible.
- **Preuve de clôture** : import d'un passage, édition/restitution préservant les identités et déclarant pertes, verrouillage de champs et comparaison d'horloges ; contre-cas de voix/graphie absente ou cadre non tonal. Couvrir les formats utiles réellement disponibles, pas les déclarer équivalents.
- **Dépendances** : aucune pour les modèles de base ; C08 possède les transactions et l'autorité applicative, C02 les dépendances de raisonnement.

### C02 — Savoir, graphe et raisonnement coopératif

- **Zone** : knowledge.py/knowledge/ (évolution coordonnée), graph/, operations/, reasoning/.
- **Premiers lots** : adapter le contrat P0, catalogue fin réutilisant un évaluateur existant, relations de preuve et invalidation ; agenda simple et recherche bornée sur propositions, puis arbitrage multi-agents et propagation multiscalaire.
- **Livrables** : orchestration commune, routes ET/OU, états bloqués, preuves, contraintes, objections, comparateur, mécanismes de recherche et convergence reproductibles.
- **Preuve** : lectures harmoniques concurrentes et révision après nouvelle preuve ; deux agents proposent/contestent et une décision globale est révisée ; contraintes incompatibles ou budget épuisé signalés sans faux succès. Réutilisation réelle du savoir, pas uniquement un graphe.
- **Dépendances** : contrats C01 et premiers opérateurs C03/C04 ; peut commencer sur données et évaluateurs présents. C07 possède la découverte empirique, C02 la logique de décision.

### C03 — Harmonie et polyphonie

- **Zone** : modules de relations harmoniques/contrapuntiques, évaluateurs et opérateurs correspondants.
- **Premiers lots** : reprendre H30 et les capacités contrapuntiques déjà documentées, proposer réalisations paramétrées (cadence, harmonisation d'une voix, voix complémentaires) puis les soumettre aux mêmes évaluateurs. Achever les lacunes essentielles des sujets hérités sans refaire ceux clos.
- **Livrables** : bibliothèque d'opérations fines, stratégies de réalisation et transformation, critique de style/intentions, résolution conditionnelle des conflits entre harmonie et voix.
- **Preuve** : passage initial verrouillé, réalisations distinctes, analyse des substitutions et de la conduite des voix, conflit d'intention littérale, correction expliquée ; extension progressive aux phénomènes chromatiques, jazz et polyphoniques attestés.
- **Dépendances** : adaptateurs C01/C02 ; exécuter les opérateurs purs avec modèles présents avant intégration complète.

### C04 — Matériau, rythme et architecture musicale

- **Zone** : motifs, mélodie, métrique, temporalité, forme, réduction, systèmes non strictement tonals, profils historiques/stylistiques documentés.
- **Premiers lots** : réutiliser transformations et segmentation existantes ; construire phrase/variation à partir d'une cellule, plan formel et révision ascendante ; exposer métriques et transformations exactes, cadres de style conditionnels.
- **Livrables** : développement mélodique et motivique, structures rythmiques, hiérarchies concurrentes, trajectoires de forme/tension et opérations adaptées aux systèmes représentés.
- **Preuve** : développement ascendant et descendant d'un même matériau, variation contrôlée conservant ses invariants, révision de plan après observation locale, contre-cas hors tonalité conventionnelle. Cartographier les savoirs D05/D09/D10 réellement présents et manquants.
- **Dépendances** : C01/C02 ; relation harmonique de C03 via contrat, pas par import privé.

### C05 — Arrangement, voix et interprétation

- **Zone** : domaines instrumentation/texture, texte/phonétique/prosodie, dramaturgie, interprétation et gestes ; produit performance et plan d'arrangement, pas le moteur DSP.
- **Premiers lots** : établir contraintes instrumentales/roles et limites attestées, proposer redistribution de notes/voix ; aligner texte et rythme avec entrées explicites ; convertir articulations/nuances en performance.
- **Livrables** : opérateurs d'arrangement et réorchestration, contraintes de tessiture et faisabilité documentées, alignement et critique vocale, phrasé et expression.
- **Preuve** : mélodie verrouillée arrangée pour plusieurs effectifs, conflit de registre signalé, parcours vocal où changement de texte ou rythme déclenche révision, performance expressive reproductible. Ne pas confondre proxy MIDI avec jeu réel.
- **Dépendances** : C01/C02 ; C06 reçoit performance/plan ; les connaissances existantes D06/D08/D11 sont à auditer de façon ciblée.

### C06 — Acoustique, synthèse et production

- **Zone** : realization/ pour DSP, synthèse, graphe audio, effets, automation, mixage, analyse du signal et export PCM. C05 possède les décisions de performance symbolique.
- **Premiers lots** : reprendre audio_relations et spectral_voicing, établir un rendu hors temps réel reproductible, pistes/bus, analyse mesurée du rendu ; développer synthèse, timbres, effets et automation selon savoir musical.
- **Livrables** : audio et stems, plan de production versionné, mesures et propositions de correction, gestion des ressources/licences et limites perceptives.
- **Preuve** : réalisation sonore issue d'une performance, comparaison de variantes de traitement, mesure d'un défaut et correction réévaluée ; pas seulement un fichier MIDI. Les parcours vocaux collaborent avec C05.
- **Dépendances** : contrat performance/AudioGraph C01 et C05 ; peut avancer avec des entrées audio existantes sans attendre la composition.

### C07 — Empirique et mémoire

- **Zone** : empirical/, adaptateurs de manifestes et artefacts dérivés privés, statistiques/découverte et recherche de mémoire.
- **Premiers lots** : manifest d'œuvres disponibles et groupement des variantes ; extraction via moteur existant, statistiques conditionnelles ; découverte vérifiable et abstraction paramétrée. Préparer ingestion Billboard privée sans en faire un préalable général.
- **Livrables** : API de consultation/statistiques, découverte avec provenance, mémoire réutilisable et contrôles de similarité/droits.
- **Preuve** : données identifiées, distribution contextualisée, régularité confrontée à des œuvres distinctes et solution abstraite instanciée puis transformée ; préciser couverture, contre-cas et limites du corpus.
- **Dépendances** : C01/C02 et opérations des domaines ; commencer sur sorties existantes. Aucun accès privé inventé.

### C08 — API et service applicatif

- **Zone** : application/, api/, persistance, transports et jobs ; pas de règles de musique.
- **Premiers lots** : façade Python sur opérations existantes, création de révision et patch/lock, contrat de résultat, puis REST versionné et découverte d'opérations. Persistance SQLite, travaux bornés, artefacts et sécurité au besoin.
- **Livrables** : client externe capable d'analyse fine et composition/révision, adoption atomique, erreurs et provenance, documentation de schémas, gestion de concurrence et stockage.
- **Preuve** : client indépendant soumet matériau, verrouille, demande variantes, adopte, modifie une intention, récupère preuve et artefact ; conflit de révision et annulation sans corruption. Pas de dépendance à UI ni LLM.
- **Dépendances** : C01/C02 minimaux ; intégrer d'abord les fonctions existantes, puis les verticales. C09 coordonne la compatibilité CLI historique.

### C09 — Intégration verticale et clôture

- **Zone** : intégration engine.py/detectors.py/cli.py (en coordination avec propriétaires d'opérateurs), analysis/validation/, preuves de parcours et documents de pilotage partagés.
- **Premiers lots** : harmoniser les documents normatifs avec goal.md, définir mapping D→C sans réinitialiser les sujets, relier une verticale C03/C01/C02/C08. Préserver rapports existants et preuves utiles.
- **Livrables** : parcours musicaux composés et compatibilité historique, démonstration des interactions, suivi des écarts de goal et des blocages. N'est pas une équipe de tests/administration ni une autorisation de modifier CI.
- **Preuve** : scénario intégrateur de goal.md avec mélodie verrouillée, développement, arrangement, interprétation, réalisation audio, critique et révision ; complément vocal et empirique, examen des résultats et contre-cas. Les preuves de domaines restent aux propriétaires ; un scénario unique ne suffit pas pour déclarer toute la matière couverte.
- **Dépendances** : verticales livrées par les autres chantiers ; peut avancer dès les premières capacités et parcours historiques, sans attendre leur clôture.

### Livrables verticaux et responsabilité des preuves

Pour éviter que le planificateur transforme les neuf chantiers en couches à terminer séquentiellement, une livraison de domaine doit identifier l'opération réellement utilisable, la provenance académique, le contrat partagé concerné, un parcours musical effectivement exécuté et examiné, et le manque essentiel restant. Une capacité non générative ne reçoit pas de générateur artificiel. Pour une capacité générative, distinguer analyse/évaluation réutilisée, stratégie de proposition, révision et restitution. Le premier parcours de chaque chantier peut être borné, mais ne certifie pas la totalité de son domaine.

Le partage des responsabilités reste celui des C01–C09 ci-dessus : C05 possède ensemble arrangement/voix/interprétation (les sous-domaines peuvent être livrés en lots distincts), C06 possède le signal et la chaîne de rendu, C07 l'empirique, C08 la façade, C09 les démonstrations transversales. Les agents du moteur sont des composants algorithmiques ; les agents de développement GitHub sont des propriétaires de lots, et ne doivent pas être confondus avec eux. Le premier travail du planificateur est de relier les anciens sujets D01–D13 et les preuves existantes à ces propriétaires, sans renumérotation des sujets historiques ni réévaluation artificielle des pourcentages. Le 100 % d'un sujet analytique n'atteste pas automatiquement le nouvel usage de création, mais ses preuves valables restent acquises.

### Frontières opérationnelles et blocages partiels

C09 conserve les preuves des parcours transversaux ; C08 fournit un client de référence minimal indépendant (script Python puis exemple HTTP), pas une application de composition propriétaire. Un parcours sans session persistante peut valider les opérations pures avant la livraison du service. Si les fichiers Billboard sont indisponibles, C07 poursuit sur les exemples et œuvres autorisés et déclare la partie Billboard non démontrée ; aucune statistique de substitution n'est présentée comme résultat de ce corpus. Si un backend vocal ou audio est insuffisant, C05 et C06 conservent les sorties symboliques et les preuves déjà valides, avec le résultat sonore correspondant explicitement bloqué ou partiel. Ces limites n'autorisent pas à déclarer G06 ou G08 entièrement satisfaits.

### Coordination, ordre de démarrage et jalons

```mermaid
flowchart LR
 C01[C01 contrats modèles] --> C02[C02 opérations et coordination]
 C01 --> C08[C08 façade]
 C02 --> C08
 C01 --> C03[C03 harmonie et voix]
 C01 --> C04[C04 matériau et forme]
 C01 --> C05[C05 arrangement/voix/jeu]
 C01 --> C06[C06 audio]
 C02 --> C03
 C02 --> C04
 C02 --> C05
 C02 --> C07[C07 corpus/mémoire]
 C05 --> C06
 C03 --> C09[C09 intégration]
 C04 --> C09
 C05 --> C09
 C06 --> C09
 C07 --> C09
 C08 --> C09
```

Les flèches indiquent la dépendance de contrat ou d'intégration, **pas une barrière de fin de chantier**. C03–C07 peuvent travailler immédiatement sur leurs primitives actuelles ; des adaptateurs en mémoire permettent les premiers parcours. Les changements de contrats C01/C02 font l'objet de lots ciblés en coordination avec consommateurs. C08 est propriétaire du contrat externe, C09 des parcours transversaux, pas du savoir musical des domaines.

Jalons fonctionnels indicatifs, sans calendrier ni quotas :

| Jalon | Résultat démontrable | Chantiers principalement impliqués |
| --- | --- | --- |
| J1 — Première verticale bidirectionnelle | Import, intention, verrouillage, réalisation harmonique/contrapuntique proposée et évaluée par le même noyau, adoption depuis client Python. | C01/C02/C03/C08/C09 |
| J2 — Construction multiscalaire | Motif développé, forme/rythme, révision ascendante et coopération inter-domaines, alternatives et conflits visibles. | C02/C03/C04/C08/C09 |
| J3 — Réalisation élargie | Arrangement, texte/prosodie, interprétation, rendu audio et critique de signal ; intégration des cadres musicaux supplémentaires. | C04/C05/C06/C09 |
| J4 — Intelligence empirique | Statistiques, découverte et solution abstraite réutilisée sur données autorisées, parcours Billboard si fichiers disponibles. | C07 et domaines concernés |
| J5 — API et scénario intégrateur | Client externe sans LLM ni DAW obligatoire, opérations fines et composées, révision persistante, artefacts et preuves accessibles ; parcours complet examiné. | C01–C09 |

J1–J5 sont des parcours de démonstration et peuvent se chevaucher. J5 ne signifie pas automatiquement clôture totale. Chaque chantier continue d'intégrer les connaissances essentielles disponibles de son domaine au-delà des premiers parcours. Le planificateur doit identifier les connaissances couvertes ou encore bloquantes, les interfaces réellement nécessaires, le prochain lot utile et ses preuves proportionnées.

### Traçabilité des critères du goal

| Critère | Propriétaire de preuve principale | Dépendances / preuve attendue |
| --- | --- | --- |
| G01 | C02 + C03/C04 | Même relation musicale analysée, proposée/transformée, évaluée. |
| G02 | C02 + C01/C04 | Analyse locale/globale, preuves, alternatives, limites, plusieurs domaines. |
| G03 | C02 + C03/C04 | Construction descendante, révision ascendante observée. |
| G04 | C08 + C01/C02 | Client indépendant, locks, variantes, adoption et révision. |
| G05 | C02 + domaines | Distinction strict/convention/transgression voulue, critique contextualisée. |
| G06 | C07 | Statistiques, découverte, mémoire réinstanciée, provenance et anti-copie. |
| G07 | C02 + C09 | Échange entre agents, invalidation et conflit inter-domaines. |
| G08 | C03/C04/C05/C06 + C09 | Couverture de chaque domaine et chaîne sonore/vocale réelle, limites. |
| G09 | C08 + C09 | Contrat externe fin et composé, état, explications et restitution. |
| G10 | C02 + C08/C07/C06 | Fonctionnement autonome algorithmique, versions/seed/paramètres. |
| G11 | C09 + tous | Acquis préservés, preuve musicale réelle, limites, livraison et suivi. |
| G22 | Chantier 49 (r_80b101df) | Couverture fermée 424 documents, preuves classées des concepts (modernes inclus), vocabulaire étendu consommé sur le corps entier, pièce moderne relue en forme `rondo` (équivalence publiée, métriques changeantes au MIDI, 32 repos écrits, solo flûte S2, 15/40 `generic_unproven`, conversion réelle vérifiée) et écoute humaine restant à faire ; reste catalogue nommé, jamais promu par décret. |
| G27 | Chantier 54 (r_6112756f) | Lot borné de 100 chansons pop Billboard : sélection reproductible, mesure sha-conforme dans l'emplacement canonique unique `~/projects/anamu-data/pop/`, projections bornées committées (rapports purgés), lookup bidirectionnel déterministe avec effectifs/lift/citations ; extension au-delà de 100 seulement sur les mesures publiées du lot. |

La définition de clôture demeure le guide pour chaque sujet : couverture essentielle, opération réelle, robustesse, intégration, preuve examinée, livraison et traçabilité. Pour les nouveaux sujets bidirectionnels, examiner les sens d'usage pertinents, pas imposer une symétrie artificielle. Ne pas retarder la livraison pour une variante marginale ni contourner une lacune essentielle. Un chantier est clos quand son périmètre convenu est démontré ; les améliorations facultatives restent distinctes. La qualité d'AnaMu résulte de la profondeur du savoir musical mobilisable ensemble et de sa capacité à servir le compositeur, non du nombre de classes, d'opérations ou de pages de documentation.
