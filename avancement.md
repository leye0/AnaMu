# Avancement des chantiers

Plan bidirectionnel du 14 décembre 2026 — [goal.md](goal.md), [architecture.md](architecture.md), [état des lieux](summary_of_existing_project.md), [Definition of Done](DEFINITION_OF_DONE.md).

Ce tableau suit les nouveaux chantiers C01–C09 ; le suivi historique [AVANCEMENT.md](AVANCEMENT.md) conserve les sujets D01–D13, leurs identifiants, preuves et paliers. Aucun acquis n'est remis à zéro. Les 0 % initiaux signifient « aucun lot du nouveau périmètre encore évalué et crédité dans ce tableau », **pas** une estimation de la maturité du moteur existant. Le premier lot de chaque agent établit un palier à partir du code et des preuves sur main ; ne pas moyenner les anciens paliers ni inventer de progression. Aucun lien de conversation n'est attesté pour les nouveaux agents à la date d'initialisation.

| # | Chantier | Statut | Avancement | Agent | Notes |
|---|----------|--------|------------|-------|-------|
| 01 | Modèle, représentation et IO | À faire | 0% | — | D13 ; contrats minimaux prioritaires |
| 02 | Savoir, graphe et raisonnement coopératif | À faire | 0% | — | D12/D13 ; P0 et recherche bornée |
| 03 | Harmonie et polyphonie | À faire | 0% | — | D01/D02 ; réutiliser H30 et contrepoint |
| 04 | Matériau, rythme et architecture musicale | À faire | 0% | — | D03/D04/D05/D09/D10 |
| 05 | Arrangement, voix et interprétation | À faire | 0% | — | D06/D08/D11 ; performance symbolique |
| 06 | Acoustique, synthèse et production | À faire | 0% | — | D07 ; rendu réel et retour signal |
| 07 | Empirique et mémoire | À faire | 0% | — | D12 empirique ; Billboard sous réserve d'accès |
| 08 | API et service applicatif | À faire | 0% | — | Façade Python, REST, état et travaux |
| 09 | Intégration verticale et clôture | À faire | 0% | — | Compatibilité, preuves transversales et migration |

## Briefs

Les titres ci-dessous sont les titres exacts des conversations à créer. Les chemins de nouveaux sous-packages sont des cibles d'architecture, non une exigence de déplacement systématique. Sauf mention contraire, ils sont relatifs à `analysis/anamu_analysis/`. Chaque chantier inclut sa propre reprise des preuves et de la matière académique utile, ainsi que la livraison des opérations fines et leur branchement sur les contrats communs.

### 01 - Modèle, représentation et IO

**Mission :** établir les représentations canoniques progressives sans détruire les informations des formats sources, et les invariants d'édition nécessaires au contrôle humain.
- Fichiers : `model/`, `adapters/`, `midi_io.py` et lecteurs historiques concernés, `analysis/architecture/` pour les contrats de modèles ; sujets D13 du suivi historique. Coordonner les modifications des lecteurs partagés.
- Lots : (1) inventorier les capacités D13 et livrer identités stables, portées, notes/événements, temps rationnel et adaptateur MIDI/notation ; (2) intentions, contraintes, patchs, verrouillages de champs/contenu/structure et effets indirects ; (3) codecs JSON versionnés, conversions, rapport de pertes et préservation des inconnus ; (4) performance/audio, texte, alignements et systèmes d'accordage selon besoins réels.
- Fin : importation d'un passage, édition, restitution et réimport dans les limites du format, identité et verrouillages préservés ; contre-cas de suppression/déplacement, voix ou graphie absente, horloges différentes et cadre non tonal. Formats utiles déclarés, rapports de pertes accessibles ; compatibilité historique maintenue, G01/G02/G04/G09/G11.
- Dépendances : aucune pour le premier lot. Publier rapidement les protocoles nécessaires à 02–08 ; 08 possède transactions et persistance, 02 les dépendances de raisonnement.

### 02 - Savoir, graphe et raisonnement coopératif

**Mission :** faire coopérer les domaines algorithmiques sur le même savoir, avec preuves, propositions et révision bornée.
- Fichiers : `knowledge.py`, `analysis/knowledge/`, `graph/`, `operations/`, `reasoning/`, `analysis/architecture/CONTRATS_PREUVES_ET_RAISONNEMENT.md` ; parties transversales D12/D13. Coordination des modifications des registres de connaissances.
- Lots : (1) catalogue d'opérations fines avec modes, version, portée et routes de preuve P0, en adaptant un évaluateur existant ; (2) projections savoir/musique/preuves/exécution, lectures et invalidations ; (3) agenda et recherche bornée, déduplication, contraintes strictes, comparaison multidimensionnelle ; (4) propositions, objections et révision inter-domaines, budgets/annulation et traces reproductibles.
- Fin : mêmes relations réutilisées pour analyser, proposer/transformer et évaluer ; lectures concurrentes et nouvelle preuve entraînant une révision ; deux stratégies algorithmiques se contestent, une décision globale change ; incompatibilité démontrée distincte de budget épuisé et données manquantes. Aucune mutation silencieuse, aucun LLM obligatoire ; G01–G05/G07/G10.
- Dépendances : contrats minimaux 01 ; avancer sur les évaluateurs présents avec 03/04. 07 possède découverte et mémoire empirique, 02 la logique d'arbitrage.

### 03 - Harmonie et polyphonie

**Mission :** rendre bidirectionnelles les connaissances D01/D02 : harmonie tonale, chromatique, jazz, contrepoint, polyphonie et conduite des voix.
- Fichiers : `harmonic_intent.py`, modules harmoniques et contrapuntiques existants, opérateurs correspondants de `domains/`, preuves propres sous `analysis/examples/` et `analysis/validation/` ; blocs historiques D01/D02.
- Lots : (1) reprendre H30 et les évaluateurs contrapuntiques déjà prouvés, identifier les lacunes essentielles sans refaire les sujets clos ; (2) construire et évaluer cadences, harmonisations et voix complémentaires sous contraintes ; (3) réharmonisation, substitutions, voicings, modulations, imitation et corrections ; (4) traiter les connaissances essentielles restantes et arbitrer harmonie/contrepoint via 02.
- Fin : passage verrouillé, plusieurs réalisations distinctes réellement produites et réanalysées par le même noyau, conflits littéral/substitution et style/intention explicités, correction vérifiée ; couverture des phénomènes chromatiques, jazz et polyphoniques attestés et contre-cas essentiels. Opérations fines et intégration au catalogue ; G01–G05/G08.
- Dépendances : 01/02 pour contrats, pas pour démarrer les opérateurs purs. 04 consomme les relations par interface publique.

### 04 - Matériau, rythme et architecture musicale

**Mission :** relier mélodie, motifs, développement, rythme, métrique, forme, réduction, cadres stylistiques et systèmes modaux/post-tonaux/expérimentaux.
- Fichiers : modules motifs, temporalité, pulsation, réduction et structure existants (dont `pulse_relations.py`), opérateurs correspondants de `domains/`, preuves propres ; D03/D04/D05/D09/D10.
- Lots : (1) reprise des transformations, segmentations, rythmes et réductions avec audit ciblé des domaines non évalués ; (2) variation, développement et complétion de phrase ; (3) plan formel, hiérarchies concurrentes, tension et révision ascendante ; (4) cadres historiques/culturels conditionnels, systèmes non strictement tonals et interactions harmoniques.
- Fin : même cellule exploitée par construction ascendante et descendante, invariants de variation préservés, changement local conduisant à un nouveau plan, contre-cas non tonal sans cadre occidental imposé ; connaissances essentielles disponibles intégrées, limites et ambiguïtés explicites. G01–G03/G05/G08.
- Dépendances : 01/02 pour contrat, 03 pour relations harmoniques publiques ; primitives existantes exploitables immédiatement.

### 05 - Arrangement, voix et interprétation

**Mission :** proposer et critiquer instrumentation, textures, distribution des rôles, texte, prosodie, dramaturgie et performance expressive.
- Fichiers : modules d'orchestration, texture, voix/texte et interprétation existants ou sous `domains/` ; preuves propres ; D06/D08/D11. Produire une performance et un plan d'arrangement, non le moteur DSP.
- Lots : (1) inventaire ciblé des capacités et contraintes attestées, allocation de rôles et tessitures ; (2) réorchestration, faisabilité, équilibre et textures ; (3) texte, syllabes/phonèmes, accents, souffle, mélismes, dramaturgie et critique ; (4) nuances, phrasé, articulations, rubato, microtiming et gestes en performance.
- Fin : mélodie verrouillée arrangée pour plusieurs effectifs, conflit de registre traité sans faux verdict de jouabilité, modification de texte ou rythme avec révision prosodique, performance expressive reproductible et exportable ; distinguer proxy MIDI, données vocales et exécution humaine. G05/G07/G08.
- Dépendances : 01/02 ; 06 reçoit la performance via contrat et réalise le signal. Les parcours symboliques n'attendent pas un backend vocal.

### 06 - Acoustique, synthèse et production

**Mission :** produire et mesurer un résultat sonore, puis exploiter ces observations pour proposer des corrections.
- Fichiers : `audio_relations.py`, `spectral_voicing.py`, `realization/`, opérateurs acoustiques et preuves propres ; D07. 05 reste propriétaire de l'interprétation symbolique ; 01 des formats/coordonnées.
- Lots : (1) reprendre mesures existantes et livrer un rendu PCM hors temps réel reproductible ; (2) synthèse/timbres, assets licenciés, pistes, bus et alignement symbolique-signal ; (3) effets, automation, mixage, spatialisation, headroom et mesures ; (4) critique et correction du résultat, parcours vocal avec 05 et limites de perception explicites.
- Fin : vrai rendu audio avec stems/master et chaîne versionnée, variantes de production comparées, défaut mesuré puis correction réévaluée ; disponibilité et licences des backends déclarées. Ne pas assimiler synthèse à audition humaine, ni MIDI à audio. G08/G10.
- Dépendances : 01/05 pour performance et AudioGraph ; début possible sur audio et performance existants, sans moteur de composition terminé.

### 07 - Empirique et mémoire

**Mission :** exploiter les corpus autorisés pour statistiques contextualisées, découvertes vérifiables et mémoire de solutions abstraites réutilisables.
- Fichiers : `empirical/`, modules existants de mémoire, manifestes et adaptateurs de corpus (sources `corpus/opera/`, `corpus/pop/` en lecture seule), preuves propres ; partie empirique D12.
- Lots : (1) manifest des œuvres réellement accessibles, droits, groupement des variantes et extraction versionnée via moteur ; (2) distributions et cooccurrences contextualisées, dénominateurs et inconnus ; (3) découverte et confrontation sur identités d'œuvres distinctes, biais et contre-cas ; (4) abstraction paramétrée, recherche, réinstanciation via opérateurs et contrôle de proximité ; (5) ingestion privée Billboard si autorisée/disponible, sans publier les sources.
- Fin : sur corpus identifié, statistiques contextualisées, régularité examinée sur données distinctes et solution abstraite réinstanciée puis transformée ; preuve de provenance, couverture et limitations. Le catalogue seul ne prouve aucun résultat Billboard ; si les fichiers restent inaccessibles, conserver ce sous-périmètre explicitement bloqué. G06/G10.
- Dépendances : 01/02 et opérateurs des domaines ; commencer sur les sorties existantes et les œuvres licites disponibles, sans attendre l'accès pop.

### 08 - API et service applicatif

**Mission :** faire de l'API le produit principal, sans logique musicale dupliquée, interface propriétaire ou LLM obligatoire.
- Fichiers : `application/`, `api/`, adaptateurs de stockage et jobs, `analysis/pyproject.toml` (extras optionnels, coordination), documentation des contrats externes ; exemple de client indépendant. 09 possède la migration CLI/engine.
- Lots : (1) façade Python sur opérations présentes, découverte et exécution hors projet persistant ; (2) révisions immuables, commandes d'édition, adoption atomique, verrouillages et concurrence ; (3) REST /v1 et OpenAPI, erreurs structurées, artefacts, opérations fines et composées ; (4) SQLite/fichiers, travaux longs bornés, annulation, idempotence, isolation et sécurité des entrées ; (5) intégration progressive des capacités musicales réelles et documentation.
- Fin : client indépendant importe, verrouille, demande variantes, sélectionne, révise et récupère preuves et artefacts ; démontrer conflit de révision, annulation et maintien de l'historique ; capacité absente annoncée, aucun faux succès. G04/G09/G10.
- Dépendances : 01/02 minimaux ; façade initiale sur fonctions déjà présentes, puis extension au fil des livraisons.

### 09 - Intégration verticale et clôture

**Mission :** préserver les acquis, coordonner les verticales, prouver les interactions et la compatibilité de l'ensemble.
- Fichiers : `engine.py`, `detectors.py`, `cli.py` en coordination avec propriétaires ; parcours transversaux `analysis/validation/` et `analysis/examples/`, documentation de pilotage et de migration. Pas de réécriture des opérateurs des autres domaines.
- Lots : (1) vérifier la mise en cohérence de AGENTS.md, analysis/AGENTS.md, README, objectifs, plans de phase et Definition of Done avec goal.md ; conserver l'historique et les restrictions tests/CI. Rapprocher D→C sans remettre les sujets à zéro ; (2) première verticale harmonique/contrapuntique import → intention → proposition → critique → adoption et compatibilité CLI ; (3) développement/forme et invalidation inter-domaines ; (4) arrangement/voix/performance/audio et empirique ; (5) scénario intégrateur complet, contre-cas et écarts G01–G11 explicités.
- Fin : client externe fournit une mélodie verrouillée, reçoit développement, arrangement, interprétation et véritable réalisation audio, puis modifie une contrainte ; révision ou conflit expliqué, preuves localisées, verrouillages intacts. Parcours vocal et empirique complémentaires, rapport/CLI historiques préservés. Les 11 critères du goal sont démontrés dans leurs périmètres ; une seule démo ne clôt pas tout le savoir. G07/G08/G09/G11.
- Dépendances : livraisons incrémentales des autres agents ; démarrer immédiatement sur les parcours existants. C09 coordonne les preuves communes, pas une équipe de tests générique.

## Coordination et jalons

Tous les chantiers peuvent commencer en parallèle : 01/02 stabilisent uniquement les contrats indispensables, 03–07 livrent d'abord des opérateurs et parcours sur les représentations présentes, 08 expose les capacités déjà disponibles, 09 assemble les verticales dès leur première livraison. Aucun chantier ne doit attendre la clôture totale d'un autre.

| Jalon | Résultat démontrable | Chantiers |
|---|---|---|
| J1 | Intention, réalisation harmonique/contrapuntique et adoption Python avec verrouillage | 01/02/03/08/09 |
| J2 | Motif, rythme, forme, révision ascendante et conflit inter-domaines | 02/03/04/08/09 |
| J3 | Arrangement, voix, interprétation, rendu et critique sonore | 04/05/06/09 |
| J4 | Statistiques, découverte et mémoire réutilisable ; Billboard si accès autorisé | 07 + domaines |
| J5 | API externe fine et composée, scénario intégrateur, révisions et preuves accessibles | 01–09 |

Ces jalons se chevauchent ; ils ne sont ni des portes de phase ni des quotas. Les exigences G01–G11 et la cartographie de leurs propriétaires de preuve dans architecture.md demeurent la référence.

## Règles de suivi

- La décision du propriétaire du 14 décembre dans goal.md autorise explicitement le développement compositionnel incrémental, sans attendre la fin de l'analyse. Les anciennes formulations de phase fermée sont historiques lorsqu'elles contredisent cette décision. Les restrictions relatives aux suites de tests, à la CI et aux sources restent applicables.
- Chaque agent renseigne uniquement sa ligne (statut, palier, lien réel de conversation s'il existe, preuve sur main et prochain manque essentiel). Relire main avant écriture, préserver les lignes concurrentes. Un changement de contrat partagé est coordonné avec son propriétaire.
- Paliers selon la Definition of Done et le suivi historique : distinguer non évalué, matière identifiée, mécanisme partiel, opération intégrée et prouvée, parcours robuste, puis clôture réelle. Un pourcentage n'est pas une estimation arbitraire du code écrit ; ne pas publier de moyenne globale. Une capacité existante prouvée peut immédiatement être créditée après examen du périmètre nouveau.
- Intégrer via le connecteur GitHub les lots utiles sur main ; conserver preuves d'exécution musicale examinées, sources, limites et contre-cas déterminants. Aucun progrès fondé uniquement sur documentation ou PR non fusionnée ; aucune nouvelle autorisation de créer/modifier/exécuter des suites de tests ni de modifier la CI existante.
- Un blocage (source indisponible, backend, contrat) doit préciser sa portée et la condition de reprise ; poursuivre les autres lots. N'inventer ni liens de conversation, ni preuves, ni données. Ne pas rouvrir les sujets historiques clos sauf extension bidirectionnelle ou lacune essentielle constatée.
- Les deux noms `avancement.md` et `AVANCEMENT.md` diffèrent uniquement par la casse. Le maintien provisoire des deux chemins protège le suivi historique des agents ; ils nécessitent un système de fichiers sensible à la casse pour un checkout fiable. Une éventuelle migration vers un nom distinct doit être coordonnée avec les agents et les références existantes, sans perdre l'historique.
