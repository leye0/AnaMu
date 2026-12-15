# Avancement des chantiers

Plan du 14 décembre 2026 — reprise bidirectionnelle d'AnaMu.

Références : [goal.md](goal.md), [architecture.md](architecture.md), [état initial](summary_of_existing_project.md), [DEFINITION_OF_DONE.md](DEFINITION_OF_DONE.md), [suivi historique D01–D13](AVANCEMENT.md) et [contrat P0](analysis/architecture/CONTRATS_PREUVES_ET_RAISONNEMENT.md).

La décision du propriétaire dans goal.md ouvre le développement intégré analyse/composition/critique/transformation. Elle remplace les anciennes portes de phase, sans modifier les règles de preuve, de provenance, de droits, de tests ni de CI. Le chantier 09 doit harmoniser immédiatement les formulations normatives obsolètes. Aucune réécriture générale ni attente de la fin de l'analyse.

## Tableau des chantiers

| # | Chantier | Statut | Avancement | Agent | Notes |
|---|----------|--------|------------|-------|-------|
<!-- BEGIN C01 -->
| 01 | Modèle, représentation et IO | À démarrer / évaluer | — % | — | C01 ; D13 ; reprendre identités, coordonnées, patchs et import existants. |
<!-- END C01 -->
<!-- BEGIN C02 -->
| 02 | Savoir, graphe et raisonnement coopératif | À démarrer / évaluer | — % | — | C02 ; D12 transversal/D13 ; catalogue fin, preuve, recherche. |
<!-- END C02 -->
<!-- BEGIN C03 -->
| 03 | Harmonie et polyphonie | À démarrer / évaluer | — % | — | C03 ; D01/D02 ; H30 et contrepoint comme première verticale. |
<!-- END C03 -->
<!-- BEGIN C04 -->
| 04 | Matériau, rythme et architecture musicale | À démarrer / évaluer | — % | — | C04 ; D03/D04/D05/D09/D10 ; développement motivique et forme. |
<!-- END C04 -->
<!-- BEGIN C05 -->
| 05 | Arrangement, voix et interprétation | À démarrer / évaluer | — % | — | C05 ; D06/D08/D11 ; performance symbolique, arrangement et prosodie. |
<!-- END C05 -->
<!-- BEGIN C06 -->
| 06 | Acoustique, synthèse et production | À démarrer / évaluer | — % | — | C06 ; D07 ; rendu PCM et critique du signal. |
<!-- END C06 -->
<!-- BEGIN C07 -->
| 07 | Empirique et mémoire | À démarrer / évaluer | — % | — | C07 ; D12 empirique ; statistiques, découverte, mémoire ; Billboard privé. |
<!-- END C07 -->
<!-- BEGIN C08 -->
| 08 | API et service applicatif | À démarrer / évaluer | — % | — | C08 ; façade Python, révisions, REST et persistance. |
<!-- END C08 -->
<!-- BEGIN C09 -->
| 09 | Intégration verticale et clôture | À démarrer / évaluer | — % | — | C09 ; D01–D13 transversal ; consignes, compatibilité et parcours intégrateur. |
<!-- END C09 -->

**Initialisation honnête :** les neuf périmètres sont nouveaux, mais le moteur ne part pas de zéro. « — % » signifie non évalué ; aucun pourcentage numérique agrégé n'est justifié avant examen du code et des preuves de chaque périmètre. 0 % n'est utilisé que si aucun acquis opérationnel pertinent n'est recensé. Aucun lien de conversation d'agent C01–C09 n'est vérifié à la création. Inscrire le lien exact lorsqu'il est fourni ou connu, sans en inventer. Le titre exact de chaque conversation est le numéro à deux chiffres, un espace, un tiret, un espace, puis le titre ci-dessous.

**Attention aux noms de fichiers :** `avancement.md` est le tableau des nouveaux chantiers demandé ; `AVANCEMENT.md` conserve les sujets historiques et leurs preuves. GitHub distingue la casse, contrairement à certains systèmes de fichiers. Ne pas supprimer, écraser ou réinitialiser l'historique. C09 doit coordonner une éventuelle migration vers un nom historique distinct et corriger ses liens, sans perte de contenu ni de modifications concurrentes.

## Règles communes

- Lire goal.md, architecture.md, la définition de clôture, les consignes applicables et les sujets D hérités avant de modifier le code. La décision du 14 décembre prime sur les anciennes restrictions de phase. Le code musical demeure sous analysis/ ; les cours, le site et les corpus sont des entrées en lecture seule.
- Le premier lot est un inventaire ciblé **couplé à une capacité concrète** : reprendre les primitives et preuves existantes, relever les lacunes essentielles, livrer l'extension la plus utile. Ne pas créer un nouveau catalogue de sujets ni une phase d'audit préalable générale.
- Travailler par verticales : une même connaissance sert à observer, interpréter, proposer/transformer et évaluer lorsque pertinent. Une règle descriptive n'est pas universelle ni nécessairement inversible. Pas de LLM obligatoire.
- Chaque agent possède les fichiers de sa frontière, ses preuves musicales et sa ligne Cxx. Les chemins des nouveaux sous-packages sont des cibles, pas une affirmation d'existence. Préserver les modules et IDs anciens ; faire des adaptateurs plutôt qu'un déplacement massif.
- Contrats : C01 possède les modèles/coordonnées/patchs et invariants structurels ; C02 possède opérations, preuves, invalidation et stratégie d'arbitrage ; C08 possède l'autorité applicative, transactions et contrat externe ; C09 coordonne les points d'entrée historiques. Ne pas modifier un contrat partagé sans accord de son propriétaire. Les domaines possèdent leurs règles et opérateurs ; pas d'imports privés croisés.
- Fusionner les lots utiles sur main par PR via le connecteur GitHub ; actualiser la ligne du chantier d'après la dernière version de main, jamais une copie obsolète. Conserver les autres lignes et les sujets D. Mentionner PR/commit, preuve examinée, lacune restante et prochain lot. Un travail non fusionné ne relève pas le pourcentage livré.
- Appliquer les six critères de DEFINITION_OF_DONE.md : savoir essentiel, capacité opérationnelle, robustesse/contre-cas, intégration, exécution réelle examinée, livraison traçable. 100 % signifie clôture du périmètre convenu, pas perfection théorique. Ni quota arbitraire, ni moyenne des paliers D, ni pourcentage inventé. Distinguer indisponibilité bloquante, limite non bloquante et recherche facultative.
- Ne pas créer, modifier ou exécuter de suites de tests, ni modifier CI documentaire, validateurs ou déploiement sans autorisation distincte. Les workflows dédiés à l'exécution musicale réelle demeurent autorisés conformément aux consignes. Inspecter leurs résultats, pas seulement leur statut. Préserver les données privées et les droits.
- En cas de contrat amont non livré, employer les primitives historiques ou un adaptateur local minimal dont les limites sont explicites. Aucune flèche de dépendance n'exige la clôture complète d'un autre chantier.

## Briefs

### 01 - Modèle, représentation et IO

**Mission et propriété.** C01 ; D13 (représentation). Sous `analysis/anamu_analysis/` : `model/`, `adapters/`, lecteurs existants dont `midi_io.py` et adaptateurs de partition, codecs et coordonnées. Préserver leurs interfaces historiques ; coordonner engine/CLI avec C09. C08 reste propriétaire des transactions ; C02 de l'invalidation.

**Lots prioritaires.**
1. Reprendre les événements et coordonnées existants ; définir identités stables, Span/Anchor, horloges rationnelles, écrit/sonnant, inconnus et provenance ; fournir un adaptateur MIDI/partition utilisable immédiatement.
2. Livrer document/révision immuable, intention, contrainte, préférence, lock et patch typés ; vérifier structure, suppressions et effets sur objets protégés. Exposer un codec JSON versionné.
3. Étendre aux systèmes d'accordage, texte, performance, audio et alignements ; import/export MIDI et MusicXML dans leur périmètre réel, préserver les autres lecteurs et déclarer les pertes.

**Critères de fin.** Importer un passage réel, éditer/restituer en préservant identité et provenance ; démontrer verrouillage, conversion de temps et contre-cas de modalité/voix/graphie inconnue ; représenter un cadre non tonal sans modulo 12 forcé. Contrats effectivement consommés par domaines, C02 et C08, preuves existantes préservées ; couverture des capacités essentielles D13 selon DoD. G01/G02/G04/G09/G11.

**Dépendances :** aucune pour démarrer ; les consommateurs fournissent les besoins concrets de la première verticale.

### 02 - Savoir, graphe et raisonnement coopératif

**Mission et propriété.** C02 ; D12 raisonnement/D13 contrats. `analysis/anamu_analysis/knowledge.py`, `analysis/knowledge/` (évolution coordonnée des schémas), `graph/`, `operations/`, `reasoning/` sous le package ; contrat P0. C07 possède les régularités empiriques ; les domaines leurs opérateurs.

**Lots prioritaires.**
1. Adapter les assertions conditionnelles et routes de preuve P0 ; enregistrer une opération harmonique ou contrapuntique existante avec portée, paramètres, sorties, provenance et dépendances.
2. Relier graphes académique, musical, preuve et exécution ; index inverses, invalidation par révision/portée, alternatives et preuves obsolètes. Fournir agenda de tâches prêt/bloqué.
3. Construire recherche bornée sur patchs, agents algorithmiques, propagation descendante et révision ascendante, évaluation vectorielle et arbitrage strict/convention/préférence. Déduplication, budgets, graines, terminaison et impossibilité prouvée distincte de l'échec de recherche.

**Critères de fin.** Montrer une relation réutilisée en analyse/proposition/évaluation, lectures concurrentes révisées sur nouvelle preuve, coopération d'au moins deux domaines dans un cas pertinent, modification invalidant les conclusions concernées sans perdre les autres, choix humain intact. Conflits/absence de données/budget explicités ; résultats et versions rejouables sans LLM. G01–G05/G07/G10.

**Dépendances :** contrat C01 minimal et évaluateurs C03/C04 ; démarrer sur données historiques.

### 03 - Harmonie et polyphonie

**Mission et propriété.** C03 ; D01/D02 et sujets H/C hérités. Modules harmoniques/contrapuntiques sous `analysis/anamu_analysis/`, notamment `harmonic_intent.py`, relations, voicings, conduite des voix et futurs opérateurs spécialisés dans `domains/`. Sources dans docs/courses/, preuves dans analysis/examples/ et analysis/validation/.

**Lots prioritaires.**
1. Reprendre H30, les relations tonales et les évaluateurs contrapuntiques existants. Produire des réalisations paramétrées d'une cadence ou d'une harmonisation d'un fragment verrouillé, puis les analyser avec les mêmes évaluateurs.
2. Achever les lacunes essentielles des sujets D01/D02 ouverts ; étendre la proposition et la correction à la conduite polyphonique, aux substitutions, à la modulation, au jazz et au chromatisme selon les cadres attestés.
3. Exposer opérations fines et alternatives, coopération avec rythme/forme, critique contextualisée et correction qui conserve le matériau imposé.

**Critères de fin.** Passage verrouillé, variantes musicalement distinctes, distinction intention littérale/substitution permise/conflit, examen réel de voix, cadence et contre-cas. Les mécanismes analytiques déjà clos restent réutilisés et leurs preuves conservées ; les extensions essentielles de composition et les phénomènes académiques D01/D02 sont couverts et intégrés. G01–G05.

**Dépendances :** C01/C02 pour l'intégration, opérateurs purs existants pour démarrer ; C04 pour interactions formelles, pas comme barrière.

### 04 - Matériau, rythme et architecture musicale

**Mission et propriété.** C04 ; D03/D04/D05/D09/D10. Modules existants de mélodie/motifs, rythme/métrique, temporalité, forme/réduction, systèmes modaux/post-tonals/expérimentaux, histoire/styles/cultures et futurs opérateurs correspondants sous `analysis/anamu_analysis/domains/`. Consulter les fiches et exemples associés.

**Lots prioritaires.**
1. Réutiliser segmentation, transformations exactes, familles motiviques et rythmes ; construire variations, complétion de phrase et développement conservant les invariants.
2. Relier cellule, phrase, section et forme ; plans de tension, transitions, reprises et réduction, avec révision du plan après analyse d'une réalisation locale.
3. Couvrir les lacunes essentielles des sujets historiques et les cadres modaux, post-tonals, expérimentaux et culturels attestés. Distinguer convention stylistique, contexte et contrainte de l'appelant.

**Critères de fin.** Développement à partir d'une cellule et d'un plan descendant, variation contrôlée, révision ascendante démontrée, rythme/métrique et hiérarchies concurrentes interprétables. Un contre-cas dans un cadre non tonal est traité sans conclusion tonale forcée. Les connaissances historiques non génératives restent accessibles ; couverture des savoirs essentiels hérités et opérations effectivement intégrées. G01–G03/G05/G08.

**Dépendances :** C01/C02 minimaux ; consommer C03 par contrat public lorsque nécessaire ; démarrer avec les transformations actuelles.

### 05 - Arrangement, voix et interprétation

**Mission et propriété.** C05 ; D06/D08/D11. Modules existants d'instrumentation, texture, voix/texte, prosodie, dramaturgie, gestes et interprétation sous `analysis/anamu_analysis/` et `domains/`. Fournit plans d'arrangement et performance symbolique, pas DSP, synthèse ni mixage (C06).

**Lots prioritaires.**
1. Établir les rôles, textures, registres, tessitures et contraintes de faisabilité attestés. Répartir et réorchestrer les voix d'un passage préservé.
2. Reprendre les données vocales licites : alignement de texte, syllabes, accents, phonèmes, mélismes, souffle, dramaturgie et critique texte-musique ; génération textuelle bornée si étayée.
3. Transformer nuances, phrasé, articulations, rubato et microtiming en événements de performance avec alignement et limites déclarées.

**Critères de fin.** Arranger une mélodie verrouillée pour des effectifs contrastés ; identifier un conflit instrumental réel et une alternative ; modifier le rythme ou le texte d'un passage vocal, réévaluer la prosodie ; restituer une performance expressive reproductible exploitable par C06. Ne pas assimiler proxy MIDI à chant, jeu humain ou écoute réelle. Couvrir D06/D08/D11 essentiels, limites non démontrées explicites. G05/G07/G08.

**Dépendances :** C01/C02 ; interface Performance livrée avec C01 et consommée par C06. Commencer sur œuvres et exemples existants.

### 06 - Acoustique, synthèse et production

**Mission et propriété.** C06 ; D07 et production nouvelle. Modules existants `audio_relations`, `spectral_voicing` et `realization/` sous `analysis/anamu_analysis/` : synthèse, DSP, analyse audio, routage, automation, effets, mixage, spatialisation et export PCM. Le choix d'interprétation symbolique revient à C05.

**Lots prioritaires.**
1. Reprendre les mesures audio existantes ; implémenter un rendu hors temps réel reproductible (synthèse algorithmique ou ressources autorisées), pistes, bus, master PCM et mesures reliées aux fenêtres.
2. Étendre aux timbres, enveloppes, effets, automation, panoramique et espace ; distinguer mesures et jugements perceptifs, signaler crêtes/clipping, limites de jouabilité et d'écoute.
3. Fermer la boucle audio : comparer des traitements, proposer un correctif, réévaluer après rendu ; restituer stems, master, plan et versions. Collaborer avec C05 sur une réalisation vocale licite, sans prétendre à une diction naturelle non démontrée.

**Critères de fin.** Rendu audio réel à partir de performance, pistes et master récupérables, paramètres/routage reproductibles, différence de traitement mesurée, défaut et correction examinés. Couvrir acoustique et production essentielles D07/goal ; distinguer clairement capacité de rendu et jugement perceptif ; aucune preuve audio remplacée par un MIDI. G08.

**Dépendances :** Performance/AudioGraph C01, plan C05 ; commencer immédiatement avec PCM et événements existants.

### 07 - Empirique et mémoire

**Mission et propriété.** C07 ; D12 empirique. `analysis/anamu_analysis/empirical/`, extraction et mémoire existantes à reprendre, manifestes d'entrées et dérivés autorisés. Lire `corpus/opera/` et `corpus/pop/` sans modifier ni republier les œuvres privées. C02 possède le raisonnement de décision et le statut des preuves.

**Lots prioritaires.**
1. Définir manifestes d'œuvres réellement disponibles, identités/variantes, couverture, droits et extraction versionnée via les opérations communes ; démarrer sur corpus autorisés et exemples.
2. Calculer statistiques conditionnelles avec dénominateurs et manques ; découvrir régularités et les confronter à des œuvres distinctes par groupe d'identité ; signaler biais et incertitudes.
3. Stocker des solutions abstraites paramétrées, recherche structurée, réinstanciation et transformation via les opérateurs ; contrôle de proximité et provenance. Préparer l'ingestion privée Billboard, sans assimiler catalogue à fichiers acquis.

**Critères de fin.** Sur œuvres identifiées et disponibles, produire distribution contextualisée, découverte avec contre-cas, solution abstraite retrouvée et adaptée à un contexte différent, signaler droits et risques de copie. Accès par API et intégration au raisonnement. Si les fichiers Billboard ne sont pas accessibles, leur volet demeure explicitement bloqué/non démontré, sans bloquer les autres lots ni substituer des statistiques fictives. G06/G10.

**Dépendances :** C01/C02 et opérateurs de domaine ; extraction à partir des rapports existants possible immédiatement.

### 08 - API et service applicatif

**Mission et propriété.** C08 ; nouvelle couche produit. `analysis/anamu_analysis/application/`, `api/`, persistance et travaux ; `analysis/pyproject.toml` uniquement pour les extras nécessaires et en coordination. Propriétaire du contrat externe et de l'autorité applicative ; aucune règle de musique dans le transport.

**Lots prioritaires.**
1. Façade Python sur une opération existante, découverte de capacités, projet/révision, patch, verrouillage, proposition/adoption et conflits structurés ; adaptateur mémoire.
2. REST/JSON v1 versionné, OpenAPI et exemple de client indépendant ; exposer opérations fines et parcours composés, preuves et résultats partiels ; travaux bornés et annulation.
3. Persistance SQLite et fichiers d'artefacts, historique et reconstruction, concurrence optimiste, erreurs et idempotence ; sécurité des entrées, limites de ressources et protection des corpus privés.

**Critères de fin.** Client indépendant soumet matériau, impose lock et intention, demande variantes, adopte puis révise ; conflit de révision/annulation traités sans corruption, artefacts symboliques et sonores, explications et savoir accessibles. Les fonctions fines sont utilisables sans session persistante ; transports documentés, autonomie sans LLM ni UI/DAW imposé. G04/G09/G10.

**Dépendances :** modèles C01 et catalogue C02 minimaux ; commencer en exposant fonctions historiques, intégrer les autres opérations à mesure. C09 pilote compatibilité CLI.

### 09 - Intégration verticale et clôture

**Mission et propriété.** C09 ; D01–D13 transversal. `analysis/anamu_analysis/engine.py`, `detectors.py`, `cli.py` pour intégration coordonnée ; parcours et preuves transversaux dans `analysis/validation/` et `analysis/examples/` ; documents de pilotage et consignes partagés. N'est ni un chantier de tests/CI ni le propriétaire de la théorie des autres domaines.

**Lots prioritaires.**
1. Immédiatement : harmoniser AGENTS.md, analysis/AGENTS.md, README.md, docs/OBJECTIVES.md, plans de phase, DEFINITION_OF_DONE.md et suivi historique lorsque nécessaire avec la décision du 14 décembre. Préserver les exigences de preuve et les interdictions de tests/CI ; aucun effacement de sujets D. Résoudre les noms de suivi sensibles à la casse par migration coordonnée si nécessaire.
2. Relier J1 : passage importé, verrouillage, réalisation harmonique/contrapuntique générée et évaluée par le même noyau, adoption depuis client Python. Préserver la signature analyse et le rapport historique v1.
3. Intégrer progressivement forme, arrangement, voix, performance, audio, mémoire et API ; démontrer la propagation inter-domaines et conserver les preuves examinées, contre-cas et blocages.
4. Tenir la correspondance G01–G11 et les jalons ci-dessous ; clôturer uniquement les exigences réellement satisfaites, sans déclarer toutes les connaissances couvertes par un seul parcours.

**Critères de fin.** Scénario intégrateur de goal.md réellement exécuté via client externe : mélodie verrouillée, développement, arrangement, interprétation, réalisation sonore, critique et révision avec explications ; compléments vocaux et empiriques. Compatibilité des anciens parcours et preuves ; traçabilité des lacunes essentielles et preuves de chaque domaine. Aucune phase obsolete bloquante, aucun contournement des contrôles. G07/G08/G09/G11.

**Dépendances :** commence par consignes et parcours existants ; intègre les verticales de chaque chantier sans attendre sa clôture.

## Coordination et jalons

Correspondance des sujets historiques : D01–D02 → 03 ; D03–D05/D09–D10 → 04 ; D06/D08/D11 → 05 ; D07 → 06 ; D12 → 02 (raisonnement) et 07 (empirique/mémoire) ; D13 → 01 (modèle/IO) et 02 (preuves/opérations), intégrations → 09. Les identifiants historiques ne sont ni renommés ni effacés. Les paliers historiques restent valables dans leur périmètre démontré, pas dans un périmètre nouveau non évalué.

| Jalon | Résultat à démontrer | Propriétaires principaux |
|---|---|---|
| J1 | Première verticale : importer, verrouiller, proposer, évaluer, adopter | 01, 02, 03, 08, 09 |
| J2 | Construction multiscalaire et révision ascendante | 02, 03, 04, 08, 09 |
| J3 | Arrangement, texte, prosodie, performance, rendu et critique audio | 04, 05, 06, 09 |
| J4 | Statistiques, découverte et mémoire réinstanciée ; volet Billboard selon accès réel | 07 et domaines concernés |
| J5 | Client indépendant, persistance, scénario complet, preuves et artefacts | 01–09 |

Tous les agents peuvent démarrer en parallèle. 01 et 02 livrent d'abord les plus petits contrats requis par J1 ; 03 et 04 fournissent des opérateurs réels ; 05 et 06 définissent leur interface de performance, 07 travaille sur données disponibles, 08 expose le noyau actuel, 09 l'intègre et harmonise les consignes. J1–J5 peuvent se chevaucher et ne remplacent pas la clôture des connaissances essentielles.

Les risques de données Billboard privées, de rendu vocal insuffisant, de couverture académique incomplète et de contrats partagés doivent rester localisés aux résultats concernés. Un agent ne doit pas attendre le 100 % d'un autre pour livrer un lot utile.

## Traçabilité des critères du goal

| Critère | Propriétaire de preuve principal | Collaborateurs |
|---|---|---|
| G01 — Noyau commun | 02, 03, 04 | 01, 05, 06 |
| G02 — Analyse multiscalaire | 02 | 01, 03, 04 |
| G03 — Construction bidirectionnelle | 02, 03, 04 | 08, 09 |
| G04 — Cocomposition et contrôle | 08 | 01, 02, 03 |
| G05 — Critique contextualisée | 02 et domaines | 03, 04, 05 |
| G06 — Corpus et mémoire | 07 | 02, 08 |
| G07 — Coopération | 02, 09 | Tous les domaines |
| G08 — Chaîne musicale complète | 03–06, 09 | 01, 02, 08 |
| G09 — API externe | 08, 09 | Tous |
| G10 — Autonomie algorithmique | 02, 08 | 06, 07 et domaines |
| G11 — Continuité et livraison | 09 | Tous |
