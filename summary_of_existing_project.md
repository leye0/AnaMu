# Existing project summary

> État des lieux du 14 décembre 2026. Référence examinée : `main`, commit `19ac7d03416c8c29d334c6e6b7d8cc861dc87905`. Audit documentaire et lecture ciblée du code via GitHub ; aucune nouvelle exécution du moteur ni validation exhaustive de ses résultats. Ce document est un instantané, pas une nouvelle spécification ni une autorisation de changer de phase.

AnaMu vise à transformer les connaissances musicales académiques en intelligence opérationnelle pour comprendre des œuvres, puis composer à partir du même savoir. Le projet est actuellement centré sur l'analyse ; la composition générative de production n'est pas encore autorisée par les consignes existantes.

## Stack

| Couche | Technologies constatées |
|---|---|
| Moteur musical | Python >= 3.11 ; package `anamu-analysis` 0.1.0 ; setuptools ; `mido==1.3.3` ; extra audio NumPy >= 1.26. |
| Interface du moteur | CLI `anamu-analyze` (argparse), fonctions Python, fichiers JSON de configuration et de rapport. |
| Représentations | MIDI SMF, MusicXML restreint, Humdrum **kern et autres adaptateurs spécialisés (DCML TSV, grilles jazz, fragments LilyPond), audio PCM ; Markdown, JSON et CSV pour connaissances et provenance. Les capacités varient selon le parcours. |
| Bibliothèque pédagogique web | HTML/CSS/JavaScript sans framework applicatif déclaré ; SpessaSynth 4.4.8 et banque GeneralUser GS ; piano-roll et lecteur MIDI. |
| Construction et livraison | Constructeur statique Python 3.12, GitHub Pages via Actions ; workflows documentaires et workflows dédiés à l'exécution musicale ; tests documentaires existants. |

Aucun serveur applicatif, base de données de production, API HTTP du moteur, infrastructure d'inférence LLM ou application de composition complète n'a été identifié dans l'arborescence examinée. Ce n'est pas une exigence d'en ajouter.

Sources : [pyproject](analysis/pyproject.toml), [CLI](analysis/anamu_analysis/cli.py), [site](site/README.md), [workflows](.github/workflows/).

## Architecture actuelle

- **Matière académique** — `docs/courses/` conserve fiches par établissement et code, sources, apprentissages, procédures analytiques et pistes compositionnelles, exemples MIDI/audio/partition. `docs/data/` porte registres et manifestes ; les lots bruts et audits documentent l'origine et les lacunes du savoir.
- **Corpus distincts** — `corpus/opera/` contient œuvres et paroles, variantes, exports et provenance ; `corpus/pop/` conserve catalogue et procédures de réacquisition, les fichiers pop tiers étant dans un paquet privé distinct selon les documents. Un corpus est une entrée d'analyse, non une source automatique de règles universelles.
- **Couche de connaissances** — `analysis/anamu_analysis/knowledge.py` compile les sources et expose la couverture ; `analysis/knowledge/` conserve concepts, mentions, liens, assertions et provenance. Le contrat d'architecture distingue faits observés, connaissances conditionnelles, conclusions et routes de preuve alternatives ; sa présence ne signifie pas que l'intégralité du raisonnement prévu est implémentée.
- **Entrées et coordonnées musicales** — lecteurs MIDI, notation et adaptateurs spécialisés, événements identifiés, temps et positions, graphies et voix selon les données effectivement disponibles. Les hypothèses d'encodage (notamment GM1) sont explicites. Les données manquantes sont signalées.
- **Noyau musical** — relations et transformations pour harmonie, contrepoint, motifs, rythmes, texture, réduction, tonalité, mémoire, etc. Les primitives indépendantes du support sont conçues pour servir ultérieurement à la composition. Des modules évaluent déjà des intentions harmoniques ou des réalisations contrapuntiques existantes, sans produire de nouvelle œuvre.
- **Orchestration analytique** — `engine.py` compile les connaissances, lit un MIDI et ses éventuelles entrées associées, appelle le registre de détecteurs et construit un rapport par concepts, observations, exécutions et manques. `detectors.py` relie de nombreux mécanismes spécialisés ; la CLI expose également plusieurs parcours autonomes de notation, contrepoint, motifs, navigation, rythmes, etc. Tous ne sont pas nécessairement unifiés derrière le même parcours.
- **Validation et présentation** — `analysis/examples/` et `analysis/validation/` contiennent preuves, rapports et scripts de parcours ; des workflows dédiés permettent de confronter le moteur aux entrées réelles. Le site statique est construit depuis la matière pédagogique et ses fichiers, non présenté comme une interface générale du moteur.

Flux simplifié : **sources → connaissances communes → entrées musicales et observations → relations/interprétations conditionnelles → rapports et limites**. Les connaissances et les entrées musicales sont distinctes ; la future composition doit réutiliser le noyau, plutôt que dupliquer la théorie.

Sources : [moteur](analysis/anamu_analysis/engine.py), [détecteurs](analysis/anamu_analysis/detectors.py), [README analyse](analysis/README.md), [contrat de raisonnement](analysis/architecture/CONTRATS_PREUVES_ET_RAISONNEMENT.md), [plan opérationnel](analysis/planning/PLAN_RAISONNEMENT_MUSICAL.md).

## Points forts

- Ambition musicale explicite, ancrée dans plusieurs cursus (Berklee, McGill, Université de Montréal et ressources complémentaires), avec provenance et limites pédagogiques.
- Base substantielle : l'arbre Git examiné contient 5 803 entrées (fichiers et répertoires), dont 225 entrées sous `analysis/anamu_analysis/`. Le registre de concepts lu à ce commit comporte 219 entrées, sans assimilation à 219 compétences entièrement maîtrisées.
- Séparation des connaissances, événements, interprétations et incertitudes ; conservation des contre-cas et alternatives. Les formats ne sont pas supposés interchangeables.
- Capacités opérationnelles développées au-delà des six mécanismes MIDI historiques : parcours de contrepoint écrit, familles motiviques, transformations, réductions, relations harmoniques et rythmiques, analyse audio conditionnelle, etc.
- Réutilisation déjà démontrée dans des parcours documentés : H30 évalue une intention harmonique à partir du moteur commun ; de nombreuses validations du contrepoint, des motifs et du rythme portent sur des réalisations musicales existantes.
- Définition de clôture commune : savoir essentiel, capacité opérationnelle, robustesse, intégration, preuve musicale et traçabilité. Elle distingue les lacunes bloquantes de l'amélioration facultative et évite une validation sans fin.
- Organisation multi-agents, suivi par domaine et intégration incrémentale ; bibliothèque pédagogique web séparée du moteur.

## Dette / risques

| Risque ou dette | Conséquence / point de vigilance |
|---|---|
| Couverture documentaire ≠ couverture sémantique | Les sources partielles, les apprentissages non intégrés et les mécanismes non implémentés restent à distinguer ; ne pas assimiler l'inventaire à la compréhension. |
| Orchestration et intégration transversale | Nombreux modules et parcours spécialisés, registre de détecteurs central et entrées hétérogènes : risque de silos, de duplication et de conclusions locales non réconciliées à l'échelle d'une œuvre. Vérifier les interfaces réellement communes. |
| Limites des entrées | MIDI ne garantit pas voix, graphie, instrument réel ni perception. MusicXML et autres lecteurs ont des périmètres bornés ; dans le parcours principal les paroles et le contexte fournis ne sont pas interprétés automatiquement. Audio PCM ≠ compréhension perceptive générale. |
| Évaluation musicale | Les preuves sont souvent ciblées et conditionnelles. Une exécution locale ou spécialisée ne démontre pas le parcours global ; les œuvres entières, contre-cas, interactions et résultats défavorables doivent être pris en compte selon le besoin. |
| Suivi incomplet | D05 à D12 non évalués dans AVANCEMENT.md au commit audité, malgré la présence de certains modules correspondants. Il faut établir leur état réel ; non évalué ne signifie pas zéro. |
| Maintenabilité et coordination | Taille croissante du code, registre et suivi partagés entre agents. Risques d'incohérences ou de conflits de modifications ; les primitives communes et contrats stables sont importants. |
| Tests et évolution | Les consignes actuelles interdisent de créer, modifier ou exécuter des suites de tests pour le chantier musical sans autorisation distincte. Les workflows musicaux sont autorisés ; la stratégie de non-régression à long terme reste une décision explicite. |
| Sources, droits et validation humaine | Matière de certains cours indisponible ; corpus pop privé et droits à vérifier pour réutilisation/distribution ; jugement d'écoute, jouabilité et intentions non déductibles automatiquement. |
| Écart jusqu'à un produit de composition | L'évaluation d'une réalisation existante n'est pas encore une stratégie de génération, de recherche de solutions, de révision et d'export de compositions. La phase de production demeure fermée. |

Le risque d'architecture décrit ici est une appréciation fondée sur le code et les contrats consultés, pas une mesure de performance ou un constat de régression. Aucun changement de code ni de règle de projet n'est proposé comme fait accompli.

## Ce qui existe déjà vs à faire

### État des chantiers analytiques

Lecture des lignes principales à pourcentage explicite d'[AVANCEMENT.md](AVANCEMENT.md), sans compter deux fois les sous-sujets. Les paliers sont ceux déclarés par les agents ; ils ne sont pas revérifiés par cet audit.

| Domaine | Sujets principaux évalués | Déclarés clos à 100 % | État |
|---|---:|---:|---|
| D01 Harmonie tonale, chromatique et jazz | 39 | 5 | Important socle ; nombreuses capacités encore à intégrer/approfondir. |
| D02 Contrepoint, polyphonie et conduite des voix | 28 | 27 | Presque tous les sujets déclarés clos ; un sujet à 80 %. |
| D03 Motifs et transformations | 30 | 18 | Familles et transformations avancées ; intégrations et fonctions restant ouvertes. |
| D04 Rythme, métrique et temporalité | 33 | 17 | Nombreux sujets clos, autres parcours ouverts. |
| D05 Forme, hiérarchie et réduction | — | — | Non évalué dans le suivi. |
| D06 Orchestration, instrumentation et texture | — | — | Non évalué. |
| D07 Acoustique, psychoacoustique et perception | — | — | Non évalué. |
| D08 Interprétation, expressivité et geste | — | — | Non évalué. |
| D09 Musique post-tonale, modale et contemporaine | — | — | Non évalué. |
| D10 Histoire, styles, cultures et traditions | — | — | Non évalué. |
| D11 Voix, texte, prosodie et dramaturgie | — | — | Non évalué. |
| D12 Mémoire, attentes et raisonnement transversal | — | — | Non évalué. |
| D13 Représentation musicale et architecture | 14 | 5 | Représentations et parcours partiellement clos ; autres contrats à achever. |

Il ne faut pas calculer un pourcentage global de maturité à partir de ces paliers. Certains domaines non évalués disposent déjà de mécanismes opérationnels (par exemple réduction, audio ou mémoire), et certains sujets clos restent volontairement bornés.

### Matière et corpus

D'après [STATUS.md](docs/STATUS.md), le registre compte 386 entrées (378 codes de cours évalués une première fois, huit familles de choix). 122 cours ont un exemple MIDI pédagogique initial, 256 évaluations sont limitées sans MIDI approprié ; 115 cartes thématiques sont partielles, dont 93 recherches publiques closes en meilleur effort et 22 bloquées. Ces axes sont distincts de la maîtrise analytique. Le corpus opéra documente 439 couples MIDI–paroles, 30 opéras et 11 compositeurs ; le catalogue pop comporte 1 331 identités candidates, pas 2 000 chansons complètes validées.

### Synthèse de l'écart

| Existe | Reste à faire ou à décider |
|---|---|
| Référentiel, corpus, exemples, site d'écoute | Approfondir la matière essentielle disponible, exploiter les corpus, combler les lacunes réellement bloquantes sans reprendre des recherches closes sans preuve nouvelle. |
| Registre et noyau de relations musicales | Poursuivre la couverture sémantique, factoriser les mécanismes communs et établir l'état des domaines non évalués. |
| CLI et nombreux parcours d'analyse | Renforcer l'analyse cohérente de pièces entières, les interactions entre domaines, la révision d'hypothèses, les sorties explicables et les formats nécessaires à l'objectif retenu. |
| Évaluateurs de réalisations et d'intentions bornées | Définir le prochain jalon de composition : représentation de l'intention, contraintes, stratégies de proposition/révision, évaluation via le noyau existant, formats de restitution. Ne l'implémenter qu'après décision explicite. |
| Outils et documentation de validation | Appliquer la définition de clôture existante, conserver les preuves utiles, clarifier la stratégie future de validation de bout en bout. |
| Site pédagogique statique | Décider si le prochain objectif nécessite une API, interface utilisateur, intégration à un autre outil ou uniquement le moteur Python. |

Références normatives actuelles : [AGENTS.md](AGENTS.md), [analysis/AGENTS.md](analysis/AGENTS.md), [DEFINITION_OF_DONE.md](DEFINITION_OF_DONE.md), [OBJECTIVES.md](docs/OBJECTIVES.md). Le futur `goal.md` devra expliciter tout changement de phase ou de contraintes ; le présent état des lieux ne les modifie pas.
