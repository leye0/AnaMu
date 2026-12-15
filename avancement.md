# Avancement des chantiers

Plan de reprise bidirectionnelle du 14 décembre 2026 — [goal.md](goal.md), [architecture.md](architecture.md), [audit initial](summary_of_existing_project.md), [définition de clôture](DEFINITION_OF_DONE.md).

**Référentiel de suivi :** ce fichier pilote les neuf nouveaux chantiers (01–09 = C01–C09 de l'architecture). [AVANCEMENT.md](AVANCEMENT.md), en majuscules, reste le suivi détaillé des sujets analytiques hérités D01–D13 : leurs IDs, acquis, preuves et paliers sont conservés. Les deux chemins diffèrent par la casse sur GitHub ; ne pas les confondre (sur un système de fichiers insensible à la casse, préférer le connecteur GitHub). Aucun pourcentage historique n'est converti artificiellement en pourcentage du nouveau périmètre bidirectionnel.

| # | Chantier | Statut | Avancement | Agent | Notes |
|---|----------|--------|------------|-------|-------|
| 01 | Modèle, représentation et IO | À lancer (reprise) | — | — | D13 ; contrats minimaux prioritaires, acquis à reprendre. |
| 02 | Savoir, graphe et raisonnement coopératif | À lancer (reprise) | — | — | D12/D13 transversaux ; P0 et évaluateurs existants. |
| 03 | Harmonie et polyphonie | À lancer (reprise) | — | — | D01/D02 ; H30 et nombreux acquis contrapuntiques. |
| 04 | Matériau, rythme et architecture musicale | À lancer (reprise) | — | — | D03/D04/D05/D09/D10 ; acquis motiviques et rythmiques. |
| 05 | Arrangement, voix et interprétation | À lancer (reprise) | — | — | D06/D08/D11 ; état réel à établir. |
| 06 | Acoustique, synthèse et production | À lancer (reprise) | — | — | D07 ; audio existant, chaîne de production à développer. |
| 07 | Empirique et mémoire | À lancer (reprise) | — | — | D12 empirique ; Billboard privé, autres corpus disponibles. |
| 08 | API et service applicatif | À lancer (reprise) | — | — | Nouvelle façade ; fonctions Python et CLI existantes. |
| 09 | Intégration verticale et clôture | À lancer (reprise) | — | — | D01–D13 transversaux ; préservation et intégration. |

**— = non évalué pour le nouveau périmètre**, et non 0 %. Premier lot de chaque agent : reprendre les sujets/rapports/code existants, fixer le périmètre de clôture et publier le premier pourcentage justifié par les acquis réellement intégrés sur main (pas de moyenne des paliers historiques). Statuts : À lancer, En cours, Bloqué (raison + condition de reprise), Terminé. Aucun lien de conversation des neuf nouveaux agents n'est disponible lors de la création du plan ; inscrire le lien réel dans Agent dès attribution, avec le titre exact de la section correspondante.

## Briefs

### 01 - Modèle, représentation et IO

**Mission :** propriétaire des structures partagées, identités, horloges, alignements, formats et validation structurelle des éditions. Reprendre D13 sans déplacer massivement les modules.
- Fichiers : `analysis/anamu_analysis/model/`, `adapters/` (cibles), `midi_io.py` et lecteurs existants en coordination ; `analysis/architecture/` pour les contrats de représentation ; preuves sous `analysis/examples/` et `analysis/validation/` à préfixe propre.
- Lot 01-A, immédiatement : adapter les objets existants vers MusicalDocument, Event, Span, Pitch/Tuning et TimeMap ; IDs stables, fractions exactes, absence de voix/graphie explicite. Publier le contrat Python minimal et codec JSON avec des exemples d'entrées existantes.
- Lot 01-B : Intent, Constraint/Preference, Lock, Patch et Revision ; contrôle structurel des éditions directes et indirectes, préconditions, scission/duplication traçable. C08 possède l'adoption et la transaction, C02 l'évaluation musicale.
- Lot 01-C : importer/exporter MIDI et partitions et les formats réellement nécessaires, lier texte, performance et audio sans assimiler leurs horloges ; publier rapports de conversion et pertes. Préserver les capacités non tonales et accordages.
- Fin : document importé, édité et restitué avec identités préservées, pertes déclarées ; verrouillage structurel respecté, contre-cas de graphie/voix absente, temps irréguliers et cadre non tonal ; contrats consommés par 02/03/05/06/08. D13 et G01/G02/G04/G09/G11 tracés, lacunes essentielles traitées.
- Parallélisation : aucune dépendance de démarrage ; fournir aux consommateurs des objets minimaux plutôt qu'un modèle exhaustif. 02 possède la sémantique des preuves ; 08 l'état applicatif.

### 02 - Savoir, graphe et raisonnement coopératif

**Mission :** faire coopérer les opérateurs spécialisés et les preuves par un noyau de décision commun, sans LLM ni duplication théorique.
- Fichiers : `analysis/anamu_analysis/knowledge.py`, `analysis/knowledge/` (coordination des assertions propres aux domaines), `analysis/architecture/CONTRATS_PREUVES_ET_RAISONNEMENT.md`, `analysis/anamu_analysis/graph/`, `operations/`, `reasoning/` (cibles).
- Lot 02-A : reprendre P0 ; définir OperationSpec/Result et registre extensible, états d'incertitude, routes ET/OU, scope et provenance ; brancher un évaluateur harmonique existant et publier l'interface minimale.
- Lot 02-B : projections de savoir, réalisation, preuves et exécution ; dépendances explicites, invalidation ciblée et conservation des alternatives, observation vs interprétation ; agenda de questions et stratégies de proposition bornées.
- Lot 02-C : arbitrage multi-agents sur snapshots, retour arrière/beam search selon le besoin, déduplication, budgets et seed ; vecteur de critique, contraintes strictes vs préférences/conventions ; distinguer incompatibilité prouvée, non-résolution, données manquantes et arrêt par budget.
- Fin : une lecture concurrente révisée après preuve nouvelle ; deux modules proposent/contestent et une décision globale évolue après observation locale ; un verrouillage reste intact, un conflit ou un épuisement de budget est expliqué ; réutilisation du même opérateur dans analyse et création, traces reproductibles. G01–G05/G07/G10 ; D12/D13 transversaux.
- Parallélisation : contrat minimal 01 ; peut démarrer sur évaluateurs actuels et adaptateurs mémoire. 03–07 possèdent leurs algorithmes musicaux ; 07 possède la découverte empirique.

### 03 - Harmonie et polyphonie

**Mission :** rendre la théorie harmonique, contrapuntique et de conduite des voix réellement bidirectionnelle, de la cellule à l'œuvre.
- Fichiers : modules existants `analysis/anamu_analysis/harmonic_intent.py`, `cadential_relations.py`, `tonal_context.py` et familles harmony/voice-leading/counterpoint à identifier dans l'arbre ; `domains/` pour les opérateurs spécifiques ; preuves et sujets D01 (Hxx), D02 (Cxx) dans AVANCEMENT.md.
- Lot 03-A : partir de H30 (évaluation d'intentions), des cadences et du contrepoint écrit. Exposer opérations d'observation/évaluation et construire des réalisations paramétrées : cadence, harmonisation de mélodie ou ajout de voix.
- Lot 03-B : ouvrir réharmonisation, substitution, correction de conduite des voix, traitement des notes étrangères, modulation et trajectoires ; confronter aux critères d'intention littérale et aux conventions contextuelles. Achever les lacunes analytiques essentielles D01/D02 sans refaire les sujets clos.
- Lot 03-C : élargir aux systèmes tonals/chromatiques/jazz, polyphonie, imitation et interactions formelles ; enregistrer stratégies et critères dans le catalogue, recevoir contraintes de 04/05.
- Fin : plusieurs solutions d'un passage verrouillé, réanalysées par les mêmes évaluateurs ; substitution autorisée/interdite, conflit explicite, contre-cas, correction expliquée, export symbolique ; couverture essentielle des familles D01/D02 et G01–G05, G08. La première cadence n'est pas la clôture du domaine entier.
- Parallélisation : démarrer sur primitives existantes ; contrats 01/02 dès publication. Pas de modification privée des règles de 04 ou 05 ; registre partagé via 02.

### 04 - Matériau, rythme et architecture musicale

**Mission :** fournir les opérations de mélodie, motifs, développement, rythme/métrique, forme et réduction, ainsi que cadres modaux/post-tonaux, expérimentaux et stylistiques documentés.
- Fichiers : modules de motifs, segmentation, rythme, pulsation (notamment `analysis/anamu_analysis/pulse_relations.py`), réduction, forme, tonalité non fonctionnelle et profils dans `analysis/anamu_analysis/` et `domains/` ; D03/D04/D05/D09/D10 dans AVANCEMENT.md, sources de cours en lecture seule.
- Lot 04-A : reprendre les familles motiviques et transformations déjà validées, cellules rythmiques et repères métriques ; générer, développer et varier un motif en préservant ses invariants déclarés.
- Lot 04-B : opérations de phrase/section, transitions, hiérarchies concurrentes, réductions et tension multifactorielles ; plan descendant et découverte ascendante, révision du plan en réponse au matériau et aux observations.
- Lot 04-C : compléter les lacunes essentielles de D03/D04/D05 et établir D09/D10 ; systèmes d'accordage/cadres non tonals, traditions et style conditionnels. Relier aux conventions de 03/05 sans universaliser les règles occidentales.
- Fin : une même cellule développée selon plusieurs intentions, variations contrôlées, contre-cas métrique ou post-tonal, révision d'un plan après observation locale, explications et preuves localisées. Couverture essentielle D03/D04/D05/D09/D10, G01–G03/G05/G08.
- Parallélisation : commencer sur transformations pures existantes, modèles 01/registre 02 par adaptateurs, évaluation harmonique 03 par interface publique uniquement.

### 05 - Arrangement, voix et interprétation

**Mission :** transformer le matériau en arrangement, plan vocal/textuel et performance expressive, avec contraintes de faisabilité attestées.
- Fichiers : modules instrumentation/texture, prosodie/texte, expression et performance existants à cartographier ; `analysis/anamu_analysis/domains/` ; D06/D08/D11 dans AVANCEMENT.md ; exemples et corpus opéra en lecture seule. 06 possède le DSP et le signal, pas le plan de jeu.
- Lot 05-A : rôles, tessitures, doublures, densité, textures, instruments et contraintes ; proposer répartitions et réorchestrations en conservant la mélodie et les choix verrouillés.
- Lot 05-B : segmentation syllabique, phonétique, accents, alignement texte-musique, mélismes, souffle, dramaturgie et limites d'entrée ; critique puis révision prosodique, propositions textuelles bornées par les connaissances attestées.
- Lot 05-C : phrasé, timing, rubato, nuances, articulations et gestes ; produire Performance avec unités, paramètres, provenance et faisabilité explicite ; adapter aux intentions et objections d'autres domaines.
- Fin : arrangements contrastés du même matériau, conflit de registre/texture identifié et corrigé ou signalé ; parcours vocal avec modification de texte/rythme et révision ; performance expressive reproductible consommée par 06. Aucun proxy MIDI n'est présenté comme preuve d'écoute ou de jouabilité humaine. D06/D08/D11, G05/G07/G08.
- Parallélisation : travailler sur exemples de partition, MIDI et opéra existants ; contrat Performance 01 avec 06 ; 02 coordonne les conflits et 03/04 exposent leurs contraintes.

### 06 - Acoustique, synthèse et production

**Mission :** permettre une réalisation sonore réelle, mesurable et révisable, de la performance à la production, sans DAW obligatoire.
- Fichiers : `analysis/anamu_analysis/audio_relations.py`, `spectral_voicing.py` et modules audio existants ; `realization/` (cible) : synthèse, DSP, graphe audio, routing, automation, effets, export PCM ; D07 et production nouvelle.
- Lot 06-A : reprendre les mesures de signal et limites perceptives ; renderer hors temps réel déterministe sur performance simple, stems/master PCM, métadonnées de fréquence/canaux, alignement et ressources licenciées.
- Lot 06-B : choix et modification de timbres, synthèse ou SoundFont optionnel, pistes, bus, gains/pan, automation, effets et spatialisation ; validation du graphe, latence, clipping et contrôle des ressources.
- Lot 06-C : critique du résultat par niveaux, crêtes, spectre, enveloppes, dynamique et proxies d'équilibre/masquage ; comparer traitements et proposer corrections contextualisées. Parcours vocal avec 05 et limites clairement déclarées.
- Fin : vraie sortie audio d'une performance identifiée, stems et master, comparaison de variantes, défaut mesuré puis correction réévaluée ; chaîne/paramètres versionnés, unités, licences et limites d'écoute. Couvrir savoir D07 et les dimensions essentielles de production G08/G10.
- Parallélisation : commencer sur PCM et MIDI présents ; contrat Performance/AudioGraph 01/05 ; 08 fournit livraison d'artefacts. Pas de plugin externe non isolé ni dépendance obligatoire à un service neuronal.

### 07 - Empirique et mémoire

**Mission :** enrichir la connaissance avec les œuvres réelles, statistiques, découvertes et solutions abstraites réutilisables.
- Fichiers : `analysis/anamu_analysis/empirical/` (cible), modules mémoire et extracteurs existants, `corpus/opera/` et `corpus/pop/` en lecture seule, manifestes et dérivés autorisés sous `analysis/` ou stockage externe choisi. D12 empirique ; 02 conserve le raisonnement transversal.
- Lot 07-A : inventaire des fichiers réellement accessibles, identités/variantes et droits, extraction versionnée via le moteur actuel ; statistiques conditionnelles avec dénominateurs, couverture, données manquantes.
- Lot 07-B : découverte (séquences, transitions, associations ou clusters selon données), contrôle des variantes et biais, confrontation sur groupes d'œuvres distincts ; conserver contre-cas et statut hypothétique.
- Lot 07-C : mémoire de solutions abstraites paramétrées, recherche contextuelle, instanciation/transformation via opérateurs communs ; comparaison de proximité, droits et provenance. Préparer ingestion privée Billboard sans republier les œuvres.
- Fin : statistiques contextualisées sur œuvres identifiées, régularité confrontée hors données de découverte, solution abstraite retrouvée et transformée dans un autre contexte sans simple copie ; intégration aux décisions du moteur. G06/G10. Si fichiers Billboard indisponibles, qualifier ce sous-périmètre comme bloqué et continuer avec les autres corpus ; ne pas attribuer de résultat Billboard sans preuve.
- Parallélisation : commencer par rapports et corpus disponibles ; 01/02 et domaines fournissent les extracteurs versionnés. 08 expose consultation, pas d'accès privé présumé.

### 08 - API et service applicatif

**Mission :** livrer le produit principal : un moteur consommable par tout client, sans UI propriétaire ni LLM obligatoire.
- Fichiers : `analysis/anamu_analysis/application/`, `api/` (cibles), contrats de schémas et persistance mémoire/SQLite ; `analysis/pyproject.toml` (extra HTTP facultatif, coordination 09), documentation API.
- Lot 08-A : façade Python canonique et catalogue d'opérations ; projets/révisions en mémoire, import, analyse fine, patch/lock, propositions et résultats explicables, sans implémenter de règles musicales.
- Lot 08-B : transactions atomiques, expected_revision_id, adoption/rejet, undo en nouvelle révision, stockage d'artefacts et de traces ; REST/JSON versionné et OpenAPI comme adaptateur facultatif.
- Lot 08-C : travaux bornés/annulables, persistance SQLite et fichiers, erreurs structurées, concurrence, autorisations, limites d'entrée et ressources, séparation de données privées ; opérations composées et accès aux corpus/audio.
- Fin : client indépendant crée/importe, verrouille une mélodie, appelle opérations fines, demande variantes, adopte, change une intention, récupère preuves et artefacts ; conflit de révision, annulation et redémarrage sans corruption, schémas/versions documentés. G04/G09/G10. Aucun serveur requis pour la bibliothèque Python.
- Parallélisation : démarrer sur fonctions/CLI existantes et adaptateur mémoire, intégrer 01/02 minimaux puis verticales ; 09 possède la compatibilité historique.

### 09 - Intégration verticale et clôture

**Mission :** intégrer les capacités de tous les chantiers dans les parcours réels, préserver les acquis et organiser la clôture, sans constituer une équipe d'administration ou de tests.
- Fichiers : `analysis/anamu_analysis/engine.py`, `detectors.py`, `cli.py` (coordinateur), `analysis/validation/` pour parcours transversaux, `analysis/examples/` pour preuves intégratrices, documents normatifs et ce plan. Changements de registre ou domaines en coordination avec leurs propriétaires.
- Lot 09-A : harmoniser les restrictions de phase des consignes avec la décision de goal.md ; préserver politique tests/CI. Assurer la correspondance D01–D13 → 01–07 et les preuves existantes, préserver rapports historiques v1 et CLI. Intégrer la première verticale 01/02/03/08 (J1).
- Lot 09-B : faire fonctionner les interactions forme/rythme/harmonie (J2), arrangement/voix/jeu/audio (J3) et empirique (J4), examiner sorties et contre-cas, préserver indépendance des parcours de domaine.
- Lot 09-C : scénario intégrateur G01–G11 (J5), depuis client indépendant : mélodie verrouillée, intentions, développement, arrangement, performance, réalisation audio, critique et révision ; complément vocal, empirique, analyse d'œuvre et compatibilité historique.
- Fin : parcours réels intégrés et examinés, preuve des interactions et limites, couverture essentielle et clôtures des domaines tracées, critères G01–G11 reliés aux rapports/commits ; un seul scénario réussi ne vaut pas couverture de tous les sujets. Aucun test/CI non autorisé modifié.
- Parallélisation : commencer immédiatement par compatibilité, suivi des interfaces et intégration des primitives disponibles ; intégrer à chaque lot utile, ne pas attendre la fin des autres chantiers.

## Coordination et livraisons

- **Démarrage simultané.** 01 publie modèle/patch/lock et 02 le contrat d'opération minimal au premier besoin de 03 ; 08 branche la façade ; 03–07 travaillent immédiatement sur leurs modules existants. 09 intègre les premiers résultats. Les dépendances sont des contrats, pas des portes de phase.
- **Propriété.** 01 = modèle/IO ; 02 = opérations, graphe et décision ; 03–07 = théorie et stratégies de leur domaine ; 08 = état applicatif/transport ; 09 = intégration historique. Utiliser des extensions de modules et des interfaces publiques. Modifications de `knowledge.py`, registres, `engine.py`, `detectors.py`, `cli.py`, manifeste et workflows coordonnés avec le propriétaire ; éviter les écritures concurrentes.
- **Jalons (non bloquants) :** J1 import + réalisation harmonique/contrapuntique et adoption (01/02/03/08/09) ; J2 construction multiscalaire (02/03/04/08/09) ; J3 arrangement/voix/jeu/audio (04/05/06/09) ; J4 statistiques/découverte/mémoire (07 + domaines) ; J5 client externe et scénario intégré (tous). Aucun jalon n'est une autorisation préalable à la composition ni une garantie de couverture exhaustive.
- **Suivi.** Chaque agent tient sa ligne et son prochain lot, met à jour ses sujets hérités dans AVANCEMENT.md (sans réinitialiser leurs acquis) et inscrit les liens vers ses preuves et PR. Relire main avant chaque mise à jour ; fusionner les lots utiles via GitHub, puis vérifier main. Ne pas écraser les travaux concurrents.
- **Clôture.** Appliquer DEFINITION_OF_DONE.md avec goal.md : savoir essentiel, opérations réelles, intégration, preuve musicale examinée, robustesse et limites ; usage bidirectionnel lorsque pertinent, sans symétrie artificielle. Aucun quota, pas de validation infinie, ni de pourcentage fondé sur le volume de code. Ne pas modifier/créer/exécuter de suites de tests ou changer la CI documentaire/déploiement sans autorisation distincte ; workflows musicaux dédiés autorisés, avec preuve récupérée et examinée.
- **Périmètre.** Pas de réécriture générale ni de DAW/interface propriétaire obligatoire. Sources/corpus/site préservés. Les anciens D01–D13 restent le référentiel détaillé du savoir ; les nouveaux 01–09 suivent les livraisons élargies. La décision du 14 décembre autorise la composition incrémentale et les réalisations originales nécessaires sans attendre une clôture analytique globale.

## Traçabilité du goal

| Critère | Responsables principaux | Démonstration |
|---|---|---|
| G01 | 02, 03, 04 | Savoir identique mobilisé en analyse, proposition et évaluation. |
| G02 | 01, 02, 04 | Analyse locale/globale, preuves, alternatives. |
| G03 | 02, 03, 04 | Construction descendante et révision ascendante. |
| G04 | 01, 02, 08 | Cocomposition, verrouillages et adoption. |
| G05 | 02, 03–06 | Critique contextualisée, convention vs contrainte. |
| G06 | 07 | Statistiques, découverte, mémoire et provenance. |
| G07 | 02, 09 | Coopération et invalidation inter-domaines. |
| G08 | 03–06, 09 | Couverture des domaines et réalisation sonore/vocale. |
| G09 | 08, 09 | API externe fine et composée, état et artefacts. |
| G10 | 02, 06–08 | Autonomie algorithmique, versions, paramètres et graines. |
| G11 | 09, tous | Acquis conservés, preuves examinées et livraison. |
