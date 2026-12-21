# Goal

## Contexte

AnaMu est un projet existant d'intelligence musicale fondé sur la matière académique, les exemples pédagogiques, les corpus d'œuvres et un moteur d'analyse Python. L'état initial est décrit dans [summary_of_existing_project.md](summary_of_existing_project.md).

**Décisions du propriétaire du projet — 14 décembre 2026.** AnaMu doit évoluer vers une intelligence musicale bidirectionnelle, principalement algorithmique et symbolique, capable d'analyser, composer, critiquer, corriger et transformer la musique, sur l'intégralité de la chaîne de création. Son mode d'utilisation privilégié est la cocomposition interactive, à travers une API musicale riche et indépendante de toute interface utilisateur.

Le projet ne doit plus séparer chronologiquement l'achèvement de toute l'analyse et le début de la composition. Le propriétaire choisit le développement bidirectionnel : chaque connaissance doit, lorsque sa nature le permet, devenir simultanément exploitable en analyse, composition, critique et transformation. Les problèmes découverts en composition alimentent les travaux analytiques. Il s'agit de construire une seule intelligence musicale et non deux moteurs reproduisant les mêmes connaissances.

Cette décision ouvre le développement compositionnel incrémental, y compris les réalisations originales nécessaires à son fonctionnement et à sa validation, sans attendre l'achèvement intégral du volet analytique. Elle remplace l'ancien séquencement analyse d'abord / composition ensuite. Les documents de pilotage et restrictions de phase existants devront être harmonisés avec cette décision lors de la planification de l'évolution. Les autres exigences de rigueur, de provenance, de validation musicale et de coordination restent applicables ; le présent document ne déclare aucune capacité déjà livrée.

## Objectifs

### 1. Une intelligence musicale commune et autonome

- Exploiter et approfondir toute la matière musicale académique disponible, y compris les connaissances transversales et les limites documentées dans le dépôt.
- Construire des représentations, relations, transformations, contraintes, opérations et méthodes d'évaluation partagées entre analyse, composition, critique, correction et transformation.
- Maximiser les approches algorithmiques et symboliques explicites. Employer, lorsqu'ils sont utiles, recherche combinatoire, heuristiques, optimisation, méthodes statistiques et probabilistes ; l'intelligence musicale ne doit pas dépendre d'un LLM pour fonctionner.
- Organiser cette intelligence en modules spécialisés coopératifs, un graphe dynamique de connaissances et de dépendances, et des agents algorithmiques capables de proposer, examiner, contester et réviser des solutions. Ces agents sont des composants logiciels, pas des agents conversationnels LLM.
- Conserver les conditions d'application, alternatives, incertitudes, preuves et conséquences des décisions musicales.

### 2. Composition bidirectionnelle et cocomposition interactive

- Combiner les démarches descendantes (intention, forme, trajectoires, détails) et ascendantes (cellules, motifs, relations, structures émergentes).
- Analyser continuellement les réalisations proposées, détecter conflits et possibilités, réviser les décisions et propager leurs conséquences entre les niveaux de granularité et les domaines musicaux.
- Permettre au compositeur de fournir du matériel initial, d'imposer ou de modifier des intentions, contraintes et préférences locales ou globales, de verrouiller des éléments, et de déléguer le reste au moteur.
- Proposer des solutions et variantes contextualisées, expliquer leurs différences, permettre leur adoption, leur modification ou leur rejet. Préserver les choix humains et signaler les contraintes incompatibles plutôt que les violer silencieusement.
- Évaluer la musique à partir des conventions académiques pertinentes et de l'intention compositionnelle explicite. Une transgression peut être justifiée par l'intention ; une convention stylistique n'est pas nécessairement une contrainte absolue.

### 3. Savoir empirique et mémoire musicale

Exploiter le corpus de compositions ayant figuré au Billboard comme référence empirique de musique ayant rencontré un succès populaire, complémentaire au savoir académique. Ce succès est un signal de référence, pas une preuve absolue de qualité musicale ni une mesure causale de l'efficacité d'un procédé.

- **Statistiques :** mesurer les distributions et cooccurrences des phénomènes connus, selon les contextes et les données réellement disponibles.
- **Découverte :** identifier algorithmiquement des régularités, structures et relations nouvelles, les confronter aux œuvres et distinguer hypothèses, observations et connaissances établies.
- **Mémoire :** conserver des solutions compositionnelles structurées, abstraites, contextualisées et réutilisables, pour les retrouver, comparer, adapter et transformer.
- Relier ces trois capacités au même noyau musical afin d'enrichir le raisonnement analytique et compositionnel. Préserver la provenance des connaissances apprises, considérer les biais de corpus et éviter la reproduction non souhaitée d'une œuvre source.
- Exploiter également les autres corpus et exemples du dépôt lorsqu'ils apportent des connaissances pertinentes ; distinguer la disponibilité réelle des fichiers de la simple présence d'un catalogue.

### 4. Couverture de l'intégralité de la création musicale

| Domaine | Capacités visées, en analyse et en création |
| --- | --- |
| Intention, style, contexte | Représenter les intentions, cadres esthétiques, conventions, contraintes, objectifs expressifs et dramaturgiques. |
| Composition | Mélodie, harmonie tonale/chromatique/jazz, contrepoint, polyphonie, rythme, métrique, motifs, développement, forme, hiérarchie, tension et continuité. |
| Arrangement et orchestration | Instrumentation, tessitures, rôles, textures, doublures, équilibre, transformations, contraintes instrumentales et faisabilité. |
| Voix et texte | Paroles, structure textuelle, prosodie, phonétique, relation texte-musique, chant et dramaturgie. |
| Interprétation | Phrasé, articulations, nuances, temporalité expressive, microtiming, rubato, gestes et contraintes d'exécution. |
| Acoustique et perception | Timbre, spectre, enveloppes, résonance, relations entre signal et perception, avec distinction des mesures et des jugements non observables directement. |
| Production sonore | Synthèse et réalisation sonore, choix et transformation de timbres, effets, automatisations, mixage, spatialisation et évaluation du résultat audio. |
| Raisonnement transversal | Mémoire, attentes, relations entre domaines, révision des hypothèses, propagation des contraintes et cohérence de l'œuvre entière. |

Aucune de ces dimensions n'est exclue de l'ambition finale. Le périmètre prioritaire est la musique occidentale savante et populaire dans sa diversité. Les connaissances relatives aux traditions non occidentales et aux systèmes expérimentaux déjà présentes dans AnaMu doivent être préservées et exploitées ; l'architecture ne doit pas les rendre impossibles en imposant des conventions occidentales comme vérités universelles.

### 5. API musicale riche et indépendante

Fournir un moteur utilisable par n'importe quel outil externe, sans obliger ce dernier à réimplémenter le savoir musical ou le raisonnement d'AnaMu.

L'API doit donner accès aux opérations élémentaires et composées, à plusieurs échelles, et pas uniquement à des fonctions monolithiques de type analyse ou composition :

- Consultation des concepts, conventions, sources, relations et conditions d'application.
- Analyse locale ou globale de données musicales, explicitation des observations, hypothèses et conclusions.
- Composition, complétion, développement, transformation, arrangement, interprétation et production sonore.
- Évaluation, critique, correction, comparaison des variantes, conflits et explication des décisions.
- Gestion de l'intention, des contraintes, préférences, verrouillages, états compositionnels, dépendances et révisions.
- Exploration du corpus, statistiques, découvertes et mémoire musicale.
- Importation et restitution de représentations musicales et résultats sonores adaptés aux opérations.

L'API est le produit principal ; les outils externes choisissent leurs interfaces, leur expérience utilisateur et leurs intégrations. La forme du contrat d'API et son ou ses transports seront déterminés à l'étape d'architecture.

### 6. Développement intégré

Livrer des capacités musicales verticales utilisables dès qu'une connaissance et ses dépendances essentielles le permettent. Une capacité doit être accessible depuis le noyau et les parcours pertinents de l'API, utilisable dans les deux directions lorsqu'elles ont un sens, et confrontée à des réalisations musicales. Ne pas attendre une couverture académique parfaite pour commencer à composer ; ne pas contourner non plus une lacune essentielle en inventant un résultat.

### 7. Interfaces produit : analyser une pièce, puis générer sous critères (besoin r_32fc577b, 20 décembre 2026)

La partie analyse étant déclarée complète par le propriétaire (39 chantiers et 212 tâches terminés au registre), la priorité passe à deux interfaces produit construites **par-dessus le noyau existant, sans théorie musicale nouvelle** :

- **Analyser au sens produit.** Un CLI unique analyse une pièce et produit les éléments d'une analyse musicale de niveau doctoral, définie opérationnellement : traits multi-échelles localisés avec preuves, alternatives et limites, assemblés des opérateurs déjà livrés. Un agent peut confronter ces traits aux éléments d'analyses exhaustives publiées sur des morceaux classiques. Le rapport historique v1 (`complete_piece_analysis=False` dans `engine.py`) reste compatible ; la complétude revendiquée est celle des traits effectivement produits.
- **Générer sous critères (dépend de l'outil d'analyse).** Un prompt est l'entrée : un LLM **optionnel et en frontière** le traduit en une intention compositionnelle validée par le noyau, repère les traits pertinents et peut s'inspirer de morceaux existants **analysés par l'outil précédent** (provenance, alertes de similarité, abstractions seulement). La réalisation est élaborée par les opérateurs communs, réanalysée et révisée dans la même boucle que l'analyse, puis rendue en son par instruments déclarés avec des utilitaires simples de mixage/effets. L'acceptation exige une **révision humaine des sons produits**, enregistrée comme verdict explicite.

Le chemin sans LLM (intention structurée déterministe) reste obligatoire et équivalent en droits musicaux : il préserve G10 et la ligne « Hors périmètre » ci-dessous. La configuration LLM éventuelle passe par des variables d'environnement ; un fichier `.env` local est accepté hors dépôt, jamais commité ni journalisé.

### 8. Production bornée des rapports (besoin r_e5b471f9, 20 décembre 2026)

La production de rapports d'analyse doit être compacte, bornée et auto-nettoyante, en préalable au chantier de génération (§7, outil 2) : les notes/contextes ré-embarqués dans chaque relation sont définis une seule fois et référencés par identifiant, le JSON complet est compact par défaut, le rapport d'une œuvre complète du dépôt tient dans un budget vérifiable (≤ 25 Mo), les temporaires de validation vivent dans l'espace imposé sous quota avec purge, et les analyses lourdes sont sérialisées sous budget mémoire explicite. Le contenu sémantique des traits et le rendu doctoral sont inchangés — seule la représentation change, avec preuve d'équivalence. Aucune analyse d'œuvre complète relancée sous l'ancien régime non borné (≈500 Mo par rapport, temporaires jamais purgés, runs parallèles saturant une machine de 8 Go) n'est admise. Détail : [analysis/requirements/r_e5b471f9-4c74-4873-8e38-63afe1f6fe3b.md](analysis/requirements/r_e5b471f9-4c74-4873-8e38-63afe1f6fe3b.md).

### 9. Plafonds d'exécution RAM/CPU (besoin r_6ed9a5b3, 21 décembre 2026)

Aucun processus lourd lancé par un agent ou par l'orchestrateur pour AnaMu (analyse CLI, scripts de validation, confrontations) ne doit dépasser **RAM ≤ 50 % de la RAM totale détectée au démarrage** ni **CPU ≤ 50 % de la capacité totale**, en pic mesuré. Les budgets de taille de rapports et la sérialisation existants (§8) ne couvraient ni la RAM ni le CPU : un script de confrontation d'équivalence est monté à 4,8 Gio / 97 % CPU et un run d'analyse à 3,6 Gio, au point de figer la machine deux fois (reboots forcés). La borne est donc une propriété d'exécution — enveloppe cgroup v2 (`systemd-run --user --scope`, `MemoryMax`/`CPUQuota`/`MemorySwapMax=0`) avec repli superviseur borné — appliquée autour des commandes lourdes, pas une discipline de prompt : dépassement → arrêt propre, échec explicite avec mesures dans le bilan de la tâche, jamais de relance parallèle du même run, machine utilisable pendant tout le run. Les analyses sur œuvres complètes restent sérialisées une à la fois avec métriques taille/temps/RAM pic/CPU publiées. Application immédiate à la tâche 42.6 (Équivalence sémantique), dont les runs repassent sous ces plafonds avant toute nouvelle exécution, sans changer ses critères sémantiques. Aucune fonctionnalité musicale nouvelle : protection de la machine hôte, préalable transversal à tous les chantiers qui lancent des runs lourds. Détail : [analysis/requirements/r_6ed9a5b3-f4df-4552-873d-cb8f239690d8.md](analysis/requirements/r_6ed9a5b3-f4df-4552-873d-cb8f239690d8.md).

## Hors périmètre

- Construire un DAW, une interface graphique propriétaire de cocomposition ou des extensions spécifiques à des DAW comme livrables obligatoires de ce projet. Le site pédagogique existant reste préservé ; les intégrations externes peuvent consommer l'API.
- Rendre un LLM ou un générateur neuronal opaque indispensable au fonctionnement de l'intelligence musicale. Un éventuel adaptateur externe de langage naturel n'est ni exigé ni un substitut au noyau.
- Exiger la maîtrise exhaustive de toutes les traditions musicales humaines ou de tous les systèmes musicaux imaginables pour livrer le projet prioritaire. Cela n'autorise pas la suppression des connaissances non occidentales ou expérimentales déjà acquises.
- Faire de la reproduction fidèle de chansons du corpus, de la prédiction de leur succès commercial ou de l'optimisation pour le classement Billboard la finalité du moteur.
- Faire de la composition entièrement autonome sans intervention humaine le mode d'utilisation prioritaire : la cocomposition est le scénario directeur, sans interdire au moteur de réaliser des passages ou des œuvres entières lorsqu'il reçoit cette délégation.
- Transformer la collecte de sources, les indicateurs d'avancement ou une quête de perfection théorique en finalités indépendantes de la capacité musicale opérationnelle.

## Critères d'acceptation

Les critères ci-dessous traduisent l'objectif en comportements vérifiables ; ils définissent des résultats, non un plan de lots, un choix d'algorithme ou des quotas arbitraires de preuves. Chaque capacité peut être livrée et démontrée incrémentalement selon [DEFINITION_OF_DONE.md](DEFINITION_OF_DONE.md). La réussite d'une démonstration partielle ne clôt pas automatiquement le périmètre entier.

| ID | Résultat attendu | Démonstration attendue |
| --- | --- | --- |
| G01 | Noyau musical partagé | Une connaissance opérationnelle est utilisée pour analyser une réalisation, produire ou transformer une proposition et évaluer sa conformité ou son adéquation à l'intention, sans duplication de la théorie. Les connaissances non génératives restent utilisables selon leur nature. |
| G02 | Analyse explicable et multiscalaire | Une œuvre ou réalisation existante peut être examinée de la note à la structure globale, avec relations entre domaines, preuves localisées, interprétations alternatives et limites signalées. |
| G03 | Construction bidirectionnelle | Un parcours compositionnel démontre à la fois la réalisation de contraintes descendantes et la révision d'une décision de niveau supérieur en réponse à des observations locales ; l'analyse intervient effectivement dans la boucle de proposition et de révision. |
| G04 | Cocomposition et contrôle humain | Un appelant externe peut fournir un motif, verrouiller des notes ou passages, ajouter une intention ou contrainte, demander des variantes, sélectionner une proposition et demander une révision. Les verrouillages restent intacts ; les dépendances affectées et conflits non résolus sont explicités. |
| G05 | Critique selon conventions et intentions | Le moteur distingue une violation de contrainte stricte, une convention stylistique non satisfaite et une transgression justifiée par une intention explicite. Il compare des réalisations et explique les conséquences musicales sans prétendre à une qualité esthétique absolue. |
| G06 | Corpus et mémoire | Sur des œuvres disponibles et identifiées, AnaMu produit des statistiques contextualisées, découvre et examine des régularités et conserve une solution abstraite réutilisable dans un contexte nouveau. Les résultats sont traçables et ne reposent pas sur la simple copie de l'œuvre. |
| G07 | Intégration et coopération | Des modules spécialisés et agents algorithmiques échangent propositions, contraintes, observations et objections par le modèle de connaissances commun. Une modification dans un domaine déclenche un réexamen pertinent dans un autre, avec résolution ou signalement du conflit. |
| G08 | Couverture de la chaîne musicale | Des capacités opérationnelles existent pour chacun des domaines de la section 4, notamment voix/paroles/prosodie, arrangement, interprétation, acoustique et production sonore. Les parcours intégrés permettent de passer de l'intention à une réalisation sonore et de réutiliser son analyse pour la corriger. Les limites perceptives et de jouabilité sont explicites. |
| G09 | API musicale externe | Un client indépendant peut utiliser les opérations fines et les parcours composés, manipuler un état compositionnel, obtenir des explications, réviser une réalisation et récupérer les résultats symboliques et sonores pertinents. Aucun écran propriétaire ni LLM obligatoire n'est nécessaire au parcours. |
| G10 | Autonomie algorithmique | L'analyse, la proposition, l'évaluation et la révision fonctionnent sans appel obligatoire à un LLM. Les hypothèses, paramètres, sources, versions et éventuelles graines aléatoires nécessaires à l'examen ou à la reproduction du résultat sont accessibles. |
| G11 | Continuité et livraison | Les connaissances et capacités existantes utiles sont préservées ou migrées de manière traçable ; les preuves musicales sont examinées, les lacunes essentielles traitées et les limites non bloquantes documentées. Les capacités livrées sont intégrées au dépôt et accessibles selon le flux convenu. |
| G12 | Analyse produit d'une pièce | Un client externe lance le CLI produit sur une pièce (MIDI, plus score/audio fournis) et obtient un rapport de traits multi-échelles localisés — preuves, alternatives, limites, provenance — confrontable trait par trait à une analyse exhaustive publiée d'un morceau classique. Aucune affirmation du rapport sans trait. |
| G13 | Génération guidée par prompt sous révision humaine | Depuis un prompt (ou une intention structurée équivalente sans LLM), le système produit une réalisation originale traçable, réanalysée contre les critères demandés, rendue en son par instruments déclarés et mixée simplement ; elle n'est acceptée qu'après verdict d'écoute humaine enregistré. |
| G14 | Production de rapports bornée (préalable au chantier 42) | Après plusieurs runs de validation sur les opéras du dépôt, le total des temporaires reste borné et mesuré (quota respecté, purge par défaut), aucun rapport complet ne dépasse le budget de 25 Mo, et les traits expansés depuis la représentation compacte sont canoniquement identiques à ceux de la représentation historique ; les analyses lourdes ne tournent jamais en parallèle non borné. |
| G15 | Exécution bornée RAM/CPU (transversal, chantier 42 étendu) | Sur les deux plus gros opéras du dépôt, un run complet de confrontation/analyse respecte RAM ≤ 50 % de la RAM totale détectée et CPU ≤ 50 % de la capacité totale en pic mesuré, la machine reste responsive pendant le run (pas de swap storm), chaque run lourd publie taille/temps/RAM pic/CPU, et un dépassement forcé en test produit un arrêt propre avec échec explicite mesuré — jamais un gel du PC ni une relance parallèle de contournement. |

**Scénario intégrateur de référence.** Un logiciel externe soumet une mélodie et des intentions harmoniques, formelles, stylistiques et expressives ; il verrouille la mélodie. AnaMu propose un développement, un arrangement, une interprétation et une réalisation sonore, puis les examine selon les conventions, l'intention et les références empiriques pertinentes. Le logiciel modifie une contrainte ; AnaMu réévalue les dépendances, propose une révision qui préserve les verrouillages ou expose l'incompatibilité, et restitue ses résultats et explications. Des parcours vocaux et de production sonore complètent cette démonstration, sans faire de ce seul exemple une preuve de toute la couverture académique.

## Contraintes techniques

- **Projet existant :** faire évoluer le dépôt AnaMu et réutiliser son moteur Python, ses représentations, contrats, connaissances, preuves et corpus. Pas de réécriture générale par défaut. Tout changement de stack ou migration substantielle doit être justifié par les besoins de l'objectif.
- **Noyau autonome :** privilégier les méthodes algorithmiques et symboliques ; les méthodes probabilistes, statistiques et d'optimisation sont admissibles et utiles. Aucun service d'inférence LLM obligatoire. Les modules doivent rester réutilisables entre les usages.
- **Architecture :** modules musicaux spécialisés, graphe dynamique de connaissances et de dépendances, agents algorithmiques coopératifs. Les structures concrètes, stratégies de recherche, mécanismes de convergence et protocoles d'échange restent à concevoir. Ne pas supposer que tout problème musical est inversible ni que toutes les règles sont universelles.
- **Représentation et raisonnement :** distinguer événements encodés, observations dérivées, interprétations, assertions, intentions, contraintes et jugements. Conserver identité, portée, provenance, unités et coordonnées musicales, hiérarchie, alternatives et incertitude. Les formes symboliques et sonores doivent pouvoir se relier sans assimilation abusive.
- **API :** séparation stricte du moteur et des interfaces clientes ; contrats documentés, cohérents et composables, gestion explicite des états et erreurs, compatibilité et versionnement adaptés à l'évolution. Aucun protocole HTTP, schéma de stockage, framework ou fournisseur particulier n'est imposé à ce stade.
- **Contrôle et révision :** les contraintes explicites du compositeur et les éléments verrouillés ne doivent pas être modifiés silencieusement. Les stratégies itératives doivent pouvoir signaler un conflit ou arrêter une recherche non résolue. Reproductibilité lorsque les entrées et conditions sont fixées ; variabilité contrôlable pour les opérations stochastiques.
- **Corpus :** respecter provenance, droits et disponibilité des œuvres. Le catalogue Billboard n'est pas à confondre avec les fichiers effectivement acquis ; les fichiers tiers privés ne doivent pas être republiés sans autorisation. Les conclusions empiriques doivent rester proportionnées aux sources et à leur représentativité.
- **Validation :** conserver la définition de clôture existante et privilégier les exécutions musicales réelles, les résultats examinés, les contre-cas pertinents et l'intégration. Ne pas inventer de preuve, quota de validation, objectif de performance ou garantie de qualité. La décision d'évolution n'autorise pas implicitement la modification des suites de tests ou de la CI existantes en dehors des autorisations convenues ; toute évolution de cette politique doit être explicitée.
- **Collaboration :** préserver le travail des agents, intégrer les lots utiles sur `main` via le connecteur GitHub, coordonner les interfaces et dépendances, et tenir le suivi d'avancement à jour sans pourcentage artificiel.
- **Secrets et adaptateur LLM :** toute clé fournisseur éventuelle vit uniquement dans des variables d'environnement (fichier `.env` local gitignoré, jamais commité ni journalisé ; `.env.example` ne porte que des noms). L'adaptateur LLM, s'il est configuré, ne produit que des paramètres validés par le noyau ; son fournisseur, modèle et version sont tracés dans le run pour reproductibilité.
- **Ressources et temporaires (r_e5b471f9) :** tous les temporaires volumineux s'écrivent dans l'espace imposé du projet (`$TMPDIR` résolu sur ce chemin, jamais `/tmp`, `/var/tmp` ni le dossier personnel) ; ils sont purgés par run par défaut, plafonnés par quota configurable avec éviction des plus anciens, et aucun artefact volumineux n'est conservé après validation sans demande explicite. Les analyses lourdes sur œuvre complète sont sérialisées sous budget mémoire explicite ; le pretty-print JSON est réservé aux petits extraits explicites, jamais au rapport complet par défaut. Le script de contrôle du budget de taille (≤ 25 Mo) est autorisé par ce besoin comme validation bornée unique, sans nouvelle suite de tests ni modification de la CI documentaire.
- **Plafonds RAM/CPU d'exécution (r_6ed9a5b3) :** tout processus lourd (analyse sur œuvre complète, script de validation ou de confrontation) s'exécute sous enveloppe dure — RAM ≤ 50 % de la RAM totale détectée au démarrage, CPU ≤ 50 % de la capacité totale, `MemorySwapMax=0` en voie cgroup v2 — avec métriques pic publiées et arrêt propre explicite en cas de dépassement ; les fractions au-delà de 50 % sont refusées avant lancement et aucune option de contournement de la sérialisation ne lève les plafonds. La borne s'applique via le CLI et les scripts du périmètre ; l'orchestrateur hôte est tenu de passer par cette enveloppe pour toute commande lourde (exigence documentée, hors dépôt). Aucune fonctionnalité musicale n'y est adossée.

Les choix d'architecture détaillés, le découpage en chantiers, les jalons intermédiaires, les objectifs chiffrés de performance, le protocole d'API et les formats de restitution définitifs ne sont pas arrêtés dans ce goal. Ils devront être dérivés du besoin musical, du code existant et des décisions ultérieures, sans réduire l'ambition définie ici.
