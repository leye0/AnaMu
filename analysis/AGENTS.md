# Volet indépendant d'analyse musicale

Décision explicite de Léon du 21 novembre 2026 : mettre en commun **tous les cours disponibles** et commencer ici un système d'analyse de morceau tenant compte de leurs connaissances. Le développement de ce volet est autorisé; les limitations documentaires des autres dossiers ne doivent pas être interprétées comme l'interdiction de ce chantier. La génération de compositions de production reste fermée.

## Priorité normative — analyse opérationnelle puis composition fondée sur la même connaissance (29 novembre 2026)

La finalité est de transformer **l'intégralité de la matière musicale académique disponible** en connaissances mobilisables par AnaMu pour analyser des œuvres, puis de réutiliser cette même intelligence analytique pour composer. Le référentiel documentaire et le graphe sont des moyens, pas des livrables musicaux suffisants. La capacité d'analyse constitue le premier jalon fonctionnel ; la composition est l'objectif ultérieur, dont la génération de production demeure fermée jusqu'à décision dédiée.

- Travailler par ensembles cohérents d'apprentissages musicaux, en lisant les fiches complètes et les sources transversales pertinentes. Couvrir les contenus effectivement disponibles, pas les syllabi absents. Consolider les redondances entre sources tout en conservant les différences de cadre théorique et de contexte.
- Pour chaque ensemble, transformer la matière en représentations musicales, observations, relations, procédures de raisonnement, conditions d'application et interprétations ; implémenter et intégrer les opérations pertinentes au moteur immédiatement, sans attendre une clôture documentaire globale. Un seul mécanisme paramétré peut réaliser plusieurs apprentissages.
- Privilégier les analyses effectives de morceaux et de passages réels ou d'exemples pédagogiques existants. Les résultats doivent expliquer les phénomènes et leurs interactions à plusieurs échelles, pas seulement les nommer. Vérifier les parcours réels autorisés, les contre-cas et les limites ; ne pas créer/exécuter de suites de tests ni changer la CI sans autorisation.
- Relier les connaissances musicales aux fiches et passages qui les étayent, et les conclusions aux observations dans l'œuvre. Utiliser les sources directement ; ne pas recréer de catalogue de fragments, de harnais de revue ou de file documentaire parallèle. Les références des connaissances déjà acquises sont conservées dans `knowledge/source-provenance.json`.
- Mesurer la couverture par apprentissage ou capacité musicale réellement identifiée : matière disponible, opération intégrée, preuve d'exécution, interprétation produite, limites/entrées manquantes. Signaler les savoirs historiques, culturels, perceptifs et autres nécessitant des preuves contextuelles ou humaines ; ne pas les éliminer au profit des seuls phénomènes MIDI.
- Concevoir des connaissances réutilisables dans les deux directions : reconnaître, interpréter et expliquer une relation dans une œuvre ; ultérieurement proposer ou évaluer des réalisations satisfaisant cette relation, avec les autres contraintes musicales. Une propriété descriptive n'est pas automatiquement une prescription ni une règle inversible. Les choix, intentions et critères de composition devront être explicites. Ne pas lancer maintenant de moteur de composition de production.

En cas de divergence, cette priorité remplace le séquencement documentaire antérieur ; les autres règles de provenance, de périmètre et de preuve demeurent applicables.

## Invariant architectural obligatoire : une seule intelligence musicale

- Une connaissance musicale doit avoir une représentation et une sémantique communes, indépendantes du sens d'utilisation. Les relations, critères, contraintes, transformations, paramètres et conventions ne sont pas des détails privés d'un détecteur d'analyse.
- L'analyse observe une réalisation, formule et départage des interprétations, et évalue les relations en utilisant ce noyau. La composition utilisera les mêmes relations, transformations et évaluateurs pour construire des réalisations selon une intention. Elle peut avoir sa propre recherche de solutions et ses propres choix créatifs, mais ne doit pas réimplémenter la théorie musicale.
- Lors d'une évolution analytique, réutiliser ou faire émerger les primitives musicales communes réellement nécessaires. Séparer ce qui est observation d'une entrée, ce qui est savoir musical et ce qui relève d'une stratégie d'analyse ou de création. Une relation non inversible ou un savoir historique conserve sa place ; ne pas imposer artificiellement un générateur ou une interface symétrique à chaque concept.
- Exemple : la conduite des voix fournit des relations entre voix, intervalles, mouvements et conditions stylistiques. L'analyse reconnaît et évalue ces relations dans un passage ; la composition pourra choisir des notes et mouvements satisfaisant les mêmes relations. Ne pas écrire deux jeux de règles ni supposer qu'une seule réalisation est possible.
- Ce principe est un critère de conception pour chaque développement dès aujourd'hui, pas une phase d'architecture à terminer avant de coder. Ne pas créer de framework général abstrait, de registre parallèle ou de formulaire obligatoire pour l'appliquer.

## Validation simple et proportionnée

Pour une capacité livrée, établir ce qu'elle apporte musicalement, l'utiliser sur un passage ou une œuvre appropriée avec les entrées disponibles, examiner le résultat et signaler les limites importantes. Montrer en quoi la connaissance ou les opérations communes restent réutilisables en composition lorsque cela a un sens musical. Un exemple bien choisi peut suffire à une première livraison ; élargir la confrontation si l'ambiguïté ou un défaut réel le justifie. Une démonstration ne certifie pas la généralisation à tout le répertoire.

Aucun quota de preuves, de citations, de cas, d'experts, de champs, de concepts ou de taux de réussite. Aucun formulaire ni revue exhaustive par aspect. Ne pas attendre une validation externe pour intégrer une capacité étayée. Les preuves nécessaires dépendent du phénomène, et la qualité du résultat musical prime. Les lacunes n'empêchent pas les autres capacités d'avancer. Le passage à la composition de production se décide sur les capacités réellement obtenues et les limites restantes, avec l'accord explicite de Léon.

## Règle de livraison et choix de la prochaine tâche

Lire le code et les rapports avant de créer une abstraction. Choisir une famille de phénomènes d'après la matière disponible et les lacunes B–K du référentiel universitaire. Réutiliser les opérateurs et exemples existants ; implémenter l'observation et le raisonnement, les intégrer à l'analyse complète, et vérifier un parcours musical réel. Ne pas livrer un nouveau registre, un plan ou un lot documentaire seul comme progrès du moteur. Un lot peut regrouper de nombreuses fiches et connaissances ; ne pas limiter sa taille à un nombre arbitraire de passages. Les anciens plans, dossiers pilotes et sources datées restent des ressources techniques ou historiques, non des prescriptions de séquencement. Voir [le plan opérationnel](planning/PLAN_RAISONNEMENT_MUSICAL.md).

## Contraintes de périmètre et de preuve conservées

- Tout le code, les contrats, exemples de rapports et sorties propres à ce volet restent sous `analysis/` ou dans une destination de sortie extérieure choisie explicitement.
- Les cours, leur site, leurs exemples et les corpus sont des entrées en lecture seule. Leurs registres ne sont pas promus par une exécution du moteur.
- Exploiter toute la matière disponible, y compris les compléments hors registre, les lots de sources et les données structurées. Réutiliser l'inventaire existant ; ne pas relancer une phase d'indexation. Les familles de choix restent des familles, pas des cours inventés.
- Distinguer inventaire exhaustif, fragments documentaires, rapprochement conceptuel curaté et mécanisme effectivement implémenté. Exposer toute lacune; ne pas annoncer « toutes les connaissances appliquées » parce que tous les fichiers ont été lus.
- Un concept commun relie définitions, prérequis, sources précises, modalités, observations, interprétations concurrentes et limites. Un titre ressemblant, un mot-clé ou le nom d'un instrument ne suffit pas à fusionner deux phénomènes.
- Ajouter un mécanisme générique seulement avec son contrat d'observation et ses références. Les champs déclarés dans un cours ne deviennent pas automatiquement des règles pour tous ses fragments.
- Toute conclusion doit renvoyer à des événements localisés et à ses sources de connaissance. Conserver les ambiguïtés et les alternatives; aucune fonction, cadence, voix ou forme ne doit être déduite d'une simple collection de notes.
- Signaler séparément MIDI, audio, partition, paroles et contexte. Un fichier supplémentaire fourni n'est pas un adaptateur d'interprétation implémenté.
- Conserver les sources et leur version par empreinte. Le code des corpus tiers, les pickles et les textes sources ne sont pas exécutés.
- Les anciennes suites, la CI et les workflows ne font pas partie de ce chantier. Vérifier les parcours réels de compilation et d'analyse sur les exemples disponibles et consigner leur portée sans en faire une validation musicologique indépendante.
