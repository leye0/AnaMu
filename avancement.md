# Avancement des chantiers

> Plan de reprise bidirectionnelle — 14 décembre 2026. Références : [goal.md](goal.md), [architecture.md](architecture.md), [état initial](summary_of_existing_project.md), [définition de clôture](DEFINITION_OF_DONE.md), [suivi détaillé historique D01–D13](AVANCEMENT.md). Les identifiants 01–09 correspondent aux C01–C09 de l'architecture, et ne remplacent pas les identifiants D/H/R/etc. Les chemins de sous-packages proposés sont des zones de responsabilité cibles, pas une obligation de déplacer le code existant.

| # | Chantier | Statut | Avancement | Agent | Notes |
|---|----------|--------|------------|-------|-------|
| 01 | Modèle, représentation et IO | À faire | 0% | — | D13 ; contrat minimal pour J1, acquis à requalifier |
| 02 | Savoir, graphe et raisonnement coopératif | À faire | 0% | — | D12/D13 transversal ; catalogue et coordination J1 |
| 03 | Harmonie et polyphonie | À faire | 0% | — | D01/D02 ; réutiliser H30 et contrepoint, première réalisation J1 |
| 04 | Matériau, rythme et architecture musicale | À faire | 0% | — | D03/D04/D05/D09/D10 ; développement et révision J2 |
| 05 | Arrangement, voix et interprétation | À faire | 0% | — | D06/D08/D11 ; arrangement, prosodie et performance J3 |
| 06 | Acoustique, synthèse et production | À faire | 0% | — | D07 et production ; rendu et correction J3 |
| 07 | Empirique et mémoire | À faire | 0% | — | D12 empirique ; statistiques, découverte, mémoire J4 |
| 08 | API et service applicatif | À faire | 0% | — | Façade Python J1, REST et persistance J5 |
| 09 | Intégration verticale et clôture | À faire | 0% | — | Harmonisation normative, compatibilité et parcours J1–J5 |

**Lecture des paliers.** 0% signifie que le travail de reprise du nouveau périmètre C n'a pas encore été évalué ou engagé dans ce tableau, et non qu'aucune capacité musicale n'existe. Les paliers détaillés de l'ancien suivi restent intacts ; D05–D12 non évalués ne sont pas réputés vides. Chaque agent commence par qualifier les acquis réellement réutilisables et les manques essentiels, puis publie un palier motivé par les capacités démontrées et intégrées sur main. Échelle indicative : 20% périmètre et matière identifiés, 40% opérations partielles, 60% verticale intégrée et exécutée, 80% couverture essentielle substantielle et interactions vérifiées, 100% périmètre démontré selon la définition de clôture. Aucun calcul de moyenne des anciens paliers ni quota de preuves. Statuts : À faire, En cours, Bloqué (préciser la partie), Terminé. Aucun lien de conversation confirmé au moment de la planification ; remplacer le tiret par un lien réel dès attribution. Les titres des conversations sont exactement « NN - Titre du chantier », comme les en-têtes ci-dessous.

**Priorité normative :** la décision du propriétaire dans goal.md du 14 décembre 2026 autorise désormais la composition incrémentale bidirectionnelle, y compris les réalisations originales nécessaires à la validation. Les anciennes portes de phase analyse-d'abord/L01–L05 ne constituent plus un préalable. Les autres exigences de preuve, provenance, périmètre et restrictions tests/CI restent applicables. C09 harmonise les consignes contradictoires en premier lot ; le suivi D reste un registre des acquis, non une porte de phase. Attention : avancement.md (nouveau tableau) et AVANCEMENT.md (historique) sont deux chemins Git distincts ; les systèmes de fichiers insensibles à la casse peuvent nécessiter une migration coordonnée ultérieure, sans perte de suivi.

## Briefs

### 01 - Modèle, représentation et IO

**Mission :** fournir le socle partagé de représentation et d'édition sans conversion destructrice. Hérite de D13 pour les modèles et les formats ; la logique de preuve D13 relève de 02. G01, G02, G04, G09, G11.

**Fichiers concernés :** sous `analysis/anamu_analysis/`, `model/`, `adapters/`, `midi_io.py` et lecteurs notation/format existants (modifications ciblées) ; contrats de coordonnées et codec JSON sous `analysis/architecture/`. Lire D13 dans AVANCEMENT.md et les exemples d'import existants. Les corpus et fiches sont des entrées en lecture seule.

**Lots :**
- Reprendre événements, identifiants, graphies, temps rationnels, portées, voix et modalités ; adapter un passage MIDI et une partition sans supposer une voix absente.
- Livrer le contrat minimal de J1 : document, snapshot, intentions, contraintes, verrouillages, patchs et validation structurelle ; démontrer effets directs/indirects et distinction temps noté/exécuté.
- Étendre selon les besoins vers hiérarchie, accordages, texte, performance et alignements audio ; import/export versionnés MIDI, notation, JSON et autres formats réellement utiles, rapport de pertes et correspondances.

**Fin :** objets consommés par les domaines et la façade, import/édition/export d'un passage réellement exécutés, identité conservée, erreurs et pertes explicites, protections structurelles correctes y compris suppression et déplacement ; contre-cas d'information manquante et cadre non tonal. Les mécanismes existants restent accessibles.

**Parallélisme :** démarrage immédiat ; publier les interfaces par petits lots. 02 possède graphe/invalidation de raisonnement ; 08 possède transaction et autorité applicative ; 05/06 participent au contrat performance/audio, sans réécriture des modèles de leur côté.

### 02 - Savoir, graphe et raisonnement coopératif

**Mission :** faire fonctionner une intelligence commune de proposition, analyse, évaluation, correction et révision, sans LLM obligatoire. Hérite de D12 transversal et D13 preuve/contrats ; G01–G05, G07, G10.

**Fichiers concernés :** `analysis/anamu_analysis/knowledge.py`, `analysis/knowledge/` (évolution coordonnée), `analysis/anamu_analysis/graph/`, `operations/`, `reasoning/` ; `analysis/architecture/CONTRATS_PREUVES_ET_RAISONNEMENT.md`. Les agents de domaines fournissent les opérateurs musicaux, non une seconde théorie dans l'orchestrateur.

**Lots :**
- Réutiliser P0, exposer opérations fines stables et évaluateur existant ; distinguer observations, assertions, hypothèses, alternatives et routes ET/OU.
- Indexer dépendances et invalidations par révision/portée/version ; séparer projections de savoir, musique, preuves et exécution.
- Construire agenda et recherche bornée déterministe quand possible ; stratégies algorithmiques de proposition, objection et arbitrage, contraintes strictes distinctes des conventions/préférences ; révision ascendante et descendante, arrêt, annulation et conflits explicites.

**Fin :** au moins un parcours musical réel démontre lecture concurrente, proposition et évaluation via la même relation, échange entre domaines, modification d'un plan délégué après observation locale et invalidation pertinente ; les verrouillages sont respectés, une preuve absente n'est pas une satisfaction et un budget épuisé n'est pas une impossibilité. Couvrir les mécanismes transversaux essentiels, pas seulement la première démonstration ; versions, paramètres et graines accessibles.

**Parallélisme :** commencer avec évaluateurs et données présents, adapter 01 dès son contrat disponible ; 03/04 fournissent premières opérations musicales. 07 fournit données empiriques, 02 décide de leur rôle dans le raisonnement. Aucune logique HTTP.

### 03 - Harmonie et polyphonie

**Mission :** transformer les acquis D01/D02 en capacités harmoniques et contrapuntiques bidirectionnelles, poursuivre les lacunes essentielles (G01–G05).

**Fichiers concernés :** `analysis/anamu_analysis/harmonic_intent.py`, modules harmoniques, jazz, contrapuntiques et de conduite des voix existants sous `analysis/anamu_analysis/` ; extensions ciblées `domains/` ; preuves propres sous `analysis/examples/` et scripts sous `analysis/validation/`. Lire D01/D02, H30 et les rapports correspondants ; ne pas écraser les paliers des sujets clos.

**Lots :**
- Partir de H30 et des relations intervalliques/évaluateurs contrapuntiques existants ; proposer cadences, voicings et voix complémentaires sur un matériau imposé ; confronter aux mêmes évaluateurs.
- Exposer harmonisation, réharmonisation, substitutions, transformations et corrections ; expliciter graphie, fonctions alternatives, contexte, dissonance et conflits entre voix et harmonie.
- Étendre les opérations au savoir académique tonal, chromatique, jazz et polyphonique attesté ; reprendre les lacunes héritées qui bloquent des capacités réelles.

**Fin :** réalisations originales distinctes sur une mélodie verrouillée, critique et correction contextualisées, conflit intention littérale/substitution et incompatibilité de conduite des voix explicites ; opérateurs intégrés et réutilisés pour analyse comme proposition, limites attestées et connaissances essentielles couvertes selon DOD.

**Parallélisme :** premières fonctions pures sur structures existantes, puis adaptation 01/02. Fournir contrats de cadence et voix à 04/05 ; ne pas écrire dans leurs modules ni dans le registre central sans coordination.

### 04 - Matériau, rythme et architecture musicale

**Mission :** maîtriser mélodie, motifs, rythme, métrique, forme, hiérarchie et tension, avec systèmes modaux/post-tonals/expérimentaux et cadres historiques/stylistiques attestés (D03/D04/D05/D09/D10 ; G01–G03, G05, G08).

**Fichiers concernés :** modules existants de motifs, transformations, segmentation, métrique, rythme, réduction, forme et systèmes musicaux sous `analysis/anamu_analysis/` ; extensions `domains/` ; preuves et parcours propres `analysis/examples/`, `analysis/validation/`. Lire les fiches et sujets hérités correspondants, notamment D05/D09/D10 non évalués lors de l'audit.

**Lots :**
- Réemployer segmentation, transformations motiviques et rythmiques ; développer cellules, phrases, variations et continuités à invariants déclarés.
- Construire et évaluer des plans de forme, réductions et trajectoires de tension ; proposer révision du plan en réponse aux observations locales, alternatives hiérarchiques et transitions.
- Intégrer métriques alternatives, modes, ensembles post-tonals et systèmes/traditions présents dans la matière ; conventions stylistiques conditionnelles et limites culturelles explicites.

**Fin :** développement ascendant et descendant à partir d'un même matériau, variantes identifiables, révision locale/globale observable, métriques et transformations exactes, contre-cas hors tonalité conventionnelle ; couverture des savoirs essentiels et intégration au catalogue.

**Parallélisme :** avancer sur les primitives présentes ; consommer les relations harmoniques de 03 par interface publique, ne pas les dupliquer ; 02 arbitre la révision inter-domaines.

### 05 - Arrangement, voix et interprétation

**Mission :** réutiliser D06/D08/D11 pour proposer, analyser et critiquer instrumentation, texture, paroles/prosodie, dramaturgie et interprétation (G05, G07, G08).

**Fichiers concernés :** modules existants d'instrumentation, texture, texte, phonétique, prosodie, articulation et expression sous `analysis/anamu_analysis/` ; `domains/` pour arrangement/voix/performance ; preuves propres et corpus opéra en lecture seule. Le format de performance est coordonné avec 01 et 06.

**Lots :**
- Reprendre savoir instrument/registre/rôle et contraintes attestées ; redistribuer et réorchestrer sans altérer le matériau protégé ; évaluer équilibre et faisabilité avec limites.
- Alignement texte-syllabes/phonèmes, accent, mélisme, rythme, souffle et dramaturgie ; proposer des révisions et transformations de texte-musique conditionnelles.
- Générer performance expressive à partir d'intentions de phrasé, nuance, timing, articulation et geste ; conserver lien avec le symbolique et paramètres reproductibles.

**Fin :** arrangement d'un passage verrouillé pour effectifs distincts, conflit de tessiture explicite, parcours vocal avec révision induite par un changement de texte/rythme, performance exploitable par 06 ; examen des résultats et des limites de jouabilité. Ne pas présenter proxy MIDI ou rendu synthétique comme preuve de chant humain naturel.

**Parallélisme :** avancer sur les entrées existantes ; 06 possède synthèse vocale/sonore et DSP, 05 la décision musicale de performance et prosodie. 04 fournit relations rythmiques/formelles via contrat.

### 06 - Acoustique, synthèse et production

**Mission :** analyser le signal et réaliser la musique en audio ; timbre, acoustique/perception, synthèse, effets, automation, mixage et spatialisation (D07 et production nouvelle ; G08).

**Fichiers concernés :** modules `audio_relations` et `spectral_voicing` existants sous `analysis/anamu_analysis/`, `realization/` pour rendu, DSP, effets, synthèse et graphe de production ; scripts et preuves audio sous `analysis/` ou espace de sortie choisi. 01 possède contrat AudioGraph ; 05 produit performance/plan.

**Lots :**
- Reprendre les mesures et capacités audio existantes ; rendre hors temps réel une performance avec ressources autorisées, PCM et stems, lien paramètres/événements.
- Mettre en place pistes, bus, synthèse/timbres, effets, automation, espace et gestion explicite du format, niveau, latence, assets et licences.
- Mesurer et comparer variantes réelles, proposer correction mesurée de gain, timbre, dynamique, masquage proxy ou traitement ; réévaluer le résultat. Collaborer au rendu vocal dans les limites du backend.

**Fin :** signal réel reproductible issu d'une performance, stems/master et chaîne versionnée, comparaison de traitements et correction réévaluée ; capacités essentielles de production et limites perceptives explicites, ressources tierces isolées. Un fichier MIDI seul n'est pas une preuve de réalisation audio ; une sortie vocale absente ou insuffisante reste signalée.

**Parallélisme :** utiliser audio/performance existants avant intégration 05 ; backend simple d'abord. Pas de DAW propriétaire, temps réel ou plugins tiers obligatoires.

### 07 - Empirique et mémoire

**Mission :** exploiter œuvres effectivement disponibles et autorisées, notamment Billboard quand acquis, pour statistiques, découverte et mémoire musicale réutilisable (D12 empirique ; G06, G10).

**Fichiers concernés :** `analysis/anamu_analysis/empirical/`, modules de mémoire/extraction existants, manifestes et dérivés propres sous `analysis/` ou espace privé ; `corpus/opera/` et `corpus/pop/` en lecture seule, catalogue distinct des fichiers réels. Ne jamais publier le paquet privé de MIDI/paroles.

**Lots :**
- Manifeste d'œuvres/versions réellement disponibles, droits et couverture ; regrouper variantes d'une même œuvre, extraction versionnée via opérations présentes.
- Statistiques contextualisées avec dénominateurs, données manquantes et incertitudes ; découverte de régularités par méthodes adaptées, confrontation à des œuvres distinctes et contre-cas.
- Mémoire de solutions abstraites paramétrées, recherche, réinstanciation et transformation via noyau, provenance, contrôle de proximité aux sources et conditions d'usage ; ingestion privée Billboard documentée.

**Fin :** distribution interprétable, régularité confrontée sur groupes d'œuvres distincts, mémoire instanciée dans un contexte nouveau puis évaluée ; API de consultation via 08, aucune assimilation fréquence/qualité ni copie non souhaitée. Si Billboard est indisponible, poursuivre les autres corpus mais laisser G06/Billboard explicitement partiel ou bloqué, sans chiffres inventés.

**Parallélisme :** commencer avec rapports et œuvres autorisées existants ; 02 reçoit des hypothèses/preuves et conserve sa politique d'arbitrage. Pas de service LLM requis.

### 08 - API et service applicatif

**Mission :** livrer l'API musicale principale, locale et externe, indépendante d'une UI et du transport, avec révisions et opérations composables (G04, G09, G10).

**Fichiers concernés :** `analysis/anamu_analysis/application/`, `api/`, stockage SQLite/adaptateur mémoire, codecs externes et documentation API sous `analysis/` ; `analysis/pyproject.toml` pour extras facultatifs uniquement, en coordination avec 09. Pas de théorie musicale dans la façade.

**Lots :**
- Façade Python sur opérations pures et existantes, découverte des capacités, contrats typés de résultat et erreurs, client minimal indépendant.
- Sessions et snapshots, commandes d'intention/lock/patch, adoption/rejet, vérification atomique expected_revision_id et autorité, stockage mémoire puis SQLite et artefacts.
- REST/JSON /v1 facultatif, OpenAPI, jobs, polling/annulation, résultat partiel, accès aux observations/explications et exports ; sécurité des entrées, quotas et isolation si réseau. Exposer progressivement toutes les familles d'opérations, y compris corpus et audio.

**Fin :** depuis un client indépendant, fournir matériau, verrouiller, demander variantes, adopter, changer contrainte, réviser, récupérer artefacts et explications ; conflit de révision et annulation sans corruption, contrats et erreurs documentés, persistance et reprise vérifiées. Aucun LLM, serveur ou interface propriétaire obligatoire pour la bibliothèque.

**Parallélisme :** façade initiale sur fonctions présentes ; adapter les contrats 01/02 ; utiliser doubles/adaptateurs en mémoire pour développement local des interfaces, sans les compter comme preuves musicales. 09 coordonne CLI/engine historiques et parcours intégrateurs.

### 09 - Intégration verticale et clôture

**Mission :** livrer l'intelligence musicale unifiée, préserver la compatibilité et examiner les parcours transversaux (G07–G09, G11 et couverture G01–G10). Ce chantier n'est ni une équipe de tests ni un substitut aux domaines.

**Fichiers concernés :** `analysis/anamu_analysis/engine.py`, `detectors.py`, `cli.py` ; `analysis/validation/` pour parcours communs ; `analysis/examples/` pour preuves intégrées ; `AGENTS.md`, `analysis/AGENTS.md`, `README.md`, `analysis/README.md`, `docs/OBJECTIVES.md`, `analysis/planning/PLAN_RAISONNEMENT_MUSICAL.md`, `DEFINITION_OF_DONE.md` et documents de phase actifs. Coordonne les changements de registre/manifestes partagés, sans déposséder les autres agents.

**Lots :**
- Harmoniser d'abord les formulations analyse-d'abord et composition fermée avec goal.md ; distinguer décisions historiques et consignes actives, préserver DOD, règles de tests/CI et tous les acquis du suivi D.
- Première verticale J1 : passage importé, intentions/verrouillages, proposition harmonique/polyphonique évaluée via le même savoir, client Python et adoption ; garder compatibilité CLI/rapport v1.
- Intégrer J2–J5 au fil des livraisons, révision ascendante, arrangement/voix, performance/audio, empirique et API ; constater interactions, contre-cas et résultats défavorables. Exécuter et examiner le scénario intégrateur de goal.md et ses compléments.

**Fin :** compatibilité historique et nouveau parcours client réel démontrés ; mélodie verrouillée, développement, arrangement, interprétation, rendu audio, critique et révision expliquée ; complément vocal et empirique, preuves G01–G11 rattachées aux responsables, blocages essentiels résolus et limites résiduelles documentées. Une seule démonstration ne clôt pas toute la matière. Pas de validation de façade ou de métrique administrative substituée à l'exécution musicale.

**Parallélisme :** démarrage immédiat sur harmonisation et intégration de primitives existantes ; orchestrer les lots J1–J5 sans attendre 100% des chantiers. Les preuves propres aux domaines leur appartiennent. Ne pas modifier les contrôles ou suites de tests sans autorisation distincte.

## Coordination et jalons

| Jalon | Résultat démontrable | Chantiers |
|---|---|---|
| J1 | Première verticale bidirectionnelle, import/lock, harmonisation et voix, évaluation commune, adoption Python | 01, 02, 03, 08, 09 |
| J2 | Développement et forme, révision ascendante, dépendances et objections inter-domaines | 02, 03, 04, 08, 09 |
| J3 | Arrangement, voix/prosodie, interprétation, audio et critique de signal, cadres musicaux élargis | 04, 05, 06, 09 |
| J4 | Statistiques, découverte et mémoire réinstanciée sur corpus autorisés ; Billboard selon disponibilité | 07 et domaines, 08, 09 |
| J5 | API externe et parcours complet, révisions persistantes et artefacts accessibles | 01–09 |

Les jalons peuvent se chevaucher. Les contrats 01/02 sont à stabiliser en premier au besoin de J1 ; tous les autres chantiers peuvent avancer dès maintenant avec primitives présentes, entrées réelles et adaptateurs temporaires. Les flèches de dépendance de l'architecture sont des interfaces, pas des barrières de fin. Un manque de corpus ou de backend vocal ne bloque pas les opérations indépendantes.

| Critères goal | Responsabilité principale de preuve |
|---|---|
| G01–G03 | 02 avec 01, 03, 04 |
| G04 | 08 avec 01, 02 |
| G05 | 02 avec les domaines |
| G06 | 07 |
| G07 | 02 et 09 |
| G08 | 03, 04, 05, 06 avec 09 |
| G09 | 08 et 09 |
| G10 | 02, 06, 07, 08 |
| G11 | 09 avec tous les propriétaires |

## Règles de livraison et de suivi

- Chaque agent lit goal, architecture, DOD, consignes actives et ses sujets D avant de coder. Choisir une lacune musicale réelle, réutiliser le savoir et les preuves existantes, livrer une capacité opérationnelle intégrée avec une preuve proportionnée examinée ; aucune réouverture administrative de sujet clos.
- Chaque agent possède ses modules et sa ligne du tableau ; 01 possède modèles/codecs, 02 catalogue/graphe/raisonnement, 08 contrat public/persistance, 09 intégration et pilotage partagé. Toute évolution d'interface est annoncée aux consommateurs ; pas de modification concurrente des mêmes fichiers centraux sans coordination.
- Opérations de dépôt exclusivement via le connecteur GitHub dans ce projet. Branches et PR ciblées, fusion de chaque lot utile sur main ; préserver les modifications d'autrui et vérifier la fusion. Actualiser sa ligne sur la version récente de main, avec lien PR/preuve et prochaine lacune. Maintenir la traçabilité des sujets D dans AVANCEMENT.md sans réinitialiser leurs paliers. Ne jamais utiliser un instantané ancien pour remplacer le suivi entier.
- Les validations sont des exécutions musicales réelles (workflows dédiés autorisés selon les consignes) et un examen des résultats ; aucun nouveau quota, aucune modification/exécution des suites de tests ou de la CI documentaire/déploiement sans autorisation distincte. Les réalisations originales nécessaires au nouveau volet sont autorisées par goal.md.
- En cas d'évidence manquante, signaler la limite, le blocage partiel, les alternatives et le prochain lot indépendant. Un progrès sur branche ne change pas le palier intégré ; aucune preuve, URL de conversation, capacité, réussite d'exécution ou pourcentage ne doit être inventé. Fin à 100% seulement selon DOD et périmètre convenu.
