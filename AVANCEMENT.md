# AnaMu — Avancement par domaine

Tableau de bord commun des agents pour la phase d'intelligence musicale opérationnelle (analyse d'abord, composition de production fermée). Ce fichier de pilotage n'est pas un nouveau registre de connaissances ni un audit des cours. Les sources, concepts, preuves et contrats restent dans leurs fichiers de référence : [consignes](analysis/AGENTS.md), [registre](analysis/knowledge/concepts.json), [référentiel universitaire](docs/university-curriculum.md) et [rapports musicaux](analysis/examples/).

## Échelle commune

Chaque pourcentage est un **palier de maturité du sujet**, non une mesure statistique de couverture de la matière académique. Un sujet peut couvrir plusieurs apprentissages et mécanismes. Ne pas calculer une moyenne globale à partir de ces paliers.

| Palier | Sens |
|---:|---|
| — | Non évalué : aucune conclusion sur l'avancement. |
| 0 % | Lacune identifiée, aucun travail opérationnel recensé. |
| 20 % | Matière pertinente identifiée, travail opérationnel restant. |
| 40 % | Mécanisme partiel ou intégré, mais preuve musicale pertinente manquante ou insuffisante pour le sujet entier. |
| 60 % | Mécanisme intégré à main, exécution musicale ciblée documentée, limites explicites. Adaptateur local admis si déclaré. |
| 80 % | Parcours intégré vérifié sur des exemples contrastés, interprétations et interactions musicales réellement exploitables dans un périmètre défini. |
| 100 % | Périmètre du sujet défini et matière disponible couverte avec preuves proportionnées et limites documentées ; pas une prétention à maîtriser toute la musique. |

## Convention multi-agents

- Chaque agent modifie uniquement les lignes de son domaine, entre les marqueurs HTML BEGIN/END correspondants. Les identifiants D01 à D12 et les titres sont stables. Les sections non remplies sont réservées aux agents responsables.
- Une ligne par sujet, identifiant local stable (par exemple H01). Ajouter des lignes dans son propre bloc ; ne pas reformater ni trier le document entier. Les tables restent indépendantes, sans alignement des colonnes à coups d'espaces.
- Inscrire le palier atteint sur main, une preuve courte (lien vers un rapport ou un commit), puis la prochaine avancée concrète. Un travail uniquement sur branche/PR peut être signalé dans la dernière colonne mais ne relève pas le palier publié.
- Mettre à jour sa section à partir de la dernière version de main. Commits petits et fréquents ; résoudre un conflit en conservant toutes les sections des autres agents. Ne jamais remplacer le fichier par une ancienne copie ni forcer une mise à jour de main.
- Si deux agents interviennent dans le même domaine, se répartir les identifiants de sujets et modifier des lignes distinctes ; vérifier les lignes concurrentes avant publication. N'attribuer ni palier ni tâche détaillée aux domaines d'autrui.
- Le suivi ne remplace pas l'analyse musicale réelle ; il doit rester léger et être actualisé avec les livraisons. Pas de quota de preuves, pas de nouveau formulaire obligatoire.

## D01 — Harmonie tonale, chromatique et jazz

<!-- BEGIN D01 -->
Responsabilité : agent harmonie. Évaluation initiale : 2 décembre 2026, état de main `632a866`. Paliers conservateurs : les rapports attestent principalement des exécutions locales ciblées, pas une validation intégrale de la CLI ou de l'ensemble du répertoire. Les PR concurrentes non fusionnées ne sont pas créditées.

| ID | Sujet à approfondir | Avancement | Acquis / preuve | Suite prioritaire |
|---|---|---:|---|---|
| H01 | Sonorités, fondamentales, renversements et accords incomplets | 60 % | [Voicings jazz](analysis/examples/jazz-voicings-execution.md), coquilles et basse observée | Unifier lectures d'accord, basse indépendante et notes étrangères ; vérifier les arpèges et accords sans fondamentale. |
| H02 | Fonctions tonales, degrés et contexte de tonalité | 60 % | [Contexte tonal](analysis/examples/tonal-context-execution.md) | Hiérarchiser plusieurs centres et fonctions concurrents au fil d'une œuvre complète, sans chiffrage prématuré. |
| H03 | Prédominantes, ii/IV, napolitaine, préparation de V | 40 % | Préparations associées déjà présentes dans [chemins harmoniques](analysis/examples/harmonic-paths-execution.md) | Coordonner les développements de la PR #41 ; généraliser aux renversements et prédominantes chromatiques. |
| H04 | Cadences, demi-cadences, arrivées évitées et clôture | 60 % | [Continuations tonales](analysis/examples/tonal-continuations-execution.md), [dominantes terminales](analysis/examples/terminal-dominant-directions.md) | Confronter destination, résolution de voix, métrique et frontières de phrase ; inclure cadences plagal/évitée. |
| H05 | Dominantes secondaires, tonicisation et cibles locales | 60 % | [Continuations tonales](analysis/examples/tonal-continuations-execution.md) | Départager tonicisation, prolongation et changement de centre dans des passages moins segmentés. |
| H06 | Modulation, pivots et confirmations multi-échelles | 60 % | [Contexte tonal](analysis/examples/tonal-context-execution.md), [continuations](analysis/examples/tonal-continuations-execution.md) | Étudier plusieurs modulations dans une œuvre, pivots chromatiques et confirmation retardée. |
| H07 | Sixte et quarte cadentielle, de passage et de pédale | 40 % | Concept intégré `harmony.six_four_context` ; [lectures chromatiques](analysis/examples/chromatic-context-execution.md) | Comparer les fonctions de 6/4 sur des exemples contrastés avec indices de voix, basse et durée. |
| H08 | Mineur naturel, harmonique, mélodique et inflexions de degrés | 60 % | [Collections mineures](analysis/examples/minor-collection-context-execution.md) : VI diatonique, sensible haussée | Suivre les degrés 6 et 7 variables dans les lignes ascendantes et descendantes ; trouver témoins du VI haussé. |
| H09 | Emprunts modaux et échange majeur/mineur | 60 % | [Contexte tonal](analysis/examples/tonal-context-execution.md), [collections mineures](analysis/examples/minor-collection-context-execution.md) : IV/iv | Élargir à ♭II, ♭III, ♭VI, ♭VII, iv6 ; distinguer emprunt, appliquée et modulation. |
| H10 | Septièmes diminuées, symétrie, note commune et réinterprétation | 60 % | [Diminués](analysis/examples/diminished-paths-execution.md) : quatre lectures, arrivées enrichies et confirmations | Suivre les résolutions différées vers V, graphies réelles et fonctions de passage. |
| H11 | Triades augmentées, ambiguïté de fondamentale et destinations | 40 % | Concept intégré `harmony.augmented_symmetry` ; témoin non vérifiable signalé dans [altérations](analysis/examples/altered-dominant-execution.md) | Récupérer un MIDI vérifié ou une partition ; examiner trois lectures, continuité et résolutions. |
| H12 | Sixtes augmentées italienne, française, allemande ; équivalences enharmoniques | 60 % | [Lectures chromatiques](analysis/examples/chromatic-context-execution.md) : allemande vs dominante ; couverture des autres variantes incomplète | Coordonner la PR #41 ; approfondir chacune des variantes et leurs résolutions en partition. |
| H13 | Substitutions tritoniques et notes-guides | 60 % | [Contexte tonal](analysis/examples/tonal-context-execution.md), [chemins harmoniques](analysis/examples/harmonic-paths-execution.md) | Étendre aux accords sans fondamentale, graphies et résolutions concurrentes sans confusion avec +6. |
| H14 | ii–V–I majeurs/mineurs, ii associés et préparations imbriquées | 60 % | [Chemins harmoniques](analysis/examples/harmonic-paths-execution.md) | Confirmer davantage de ii demi-diminués, ii triadiques, résolutions détournées et ii associés sans I immédiat. |
| H15 | Chaînes de dominantes et mouvements de fondamentales | 60 % | [Chaînes](analysis/examples/harmonic-root-motion-chains.md), [chemins](analysis/examples/harmonic-paths-execution.md) | Comparer chaînes longues, cycles interrompus, inversions et arrivée terminale réelle. |
| H16 | Accords-gammes, coquilles, extensions et tensions disponibles | 60 % | [Voicings jazz](analysis/examples/jazz-voicings-execution.md), [mélodie et accord-gamme](analysis/examples/melodic-harmony-execution.md) | Distinguer couverture d'une collection, disponibilité stylistique et contexte d'accent/résolution ; élargir les modèles attestés. |
| H17 | Dominantes altérées, ♭9/♯9/♯11/♭13 et trajectoires de tension | 60 % | [Altérations](analysis/examples/altered-dominant-execution.md) : ♭9 mélodique et ♯11 de voicing | Trouver témoins ♯9 et ♯5/♭13 ; suivre plusieurs altérations simultanées et leurs destinations. |
| H18 | Notes mélodiques, notes étrangères et tensions contre un fond stable | 60 % | [Mélodie et accord-gamme](analysis/examples/melodic-harmony-execution.md) | Gérer accompagnement variable pendant le gate ; relier aux retards, passages, accents et résolutions du contrepoint. |
| H19 | Voicings enregistrés, omissions, doublures et redistribution | 60 % | [Voicings jazz](analysis/examples/jazz-voicings-execution.md) | Comparer disposition, fonction, conduite et tessiture avec les agents orchestration et contrepoint. |
| H20 | Réharmonisation d'une ligne invariante | 60 % | [Réharmonisation](analysis/examples/reharmonization-execution.md) : mêmes notes sous quatre harmonies | Comparer phrases entières, transpositions, revoicings et basses alternatives ; conserver les hypothèses de rôle. |
| H21 | Structures constantes, quartes, secondes et parallélisme | 60 % | [Structures de couche](analysis/examples/layered-harmony-execution.md) : dix déplacements quartaux | Élargir aux structures hybrides, clusters et parallélismes à fond variable ; séparer couleur et fonction. |
| H22 | Triades supérieures, accords composites et polyaccords | 40 % | [Structures de couche](analysis/examples/layered-harmony-execution.md) : quatre triades enchâssées, aucun témoin indépendant positif | Trouver deux couches triadiques réellement distinctes ; tester superposition stricte, enrichissement et autonomie fonctionnelle. |
| H23 | Pédales, ostinatos et mobilité harmonique au-dessus d'un appui | 60 % | [Appui grave](analysis/examples/persistent-bass-support.md), [structures de couche](analysis/examples/layered-harmony-execution.md) | Distinguer réattaques, appui tenu, pédales intérieures et changements fonctionnels au-dessus. |
| H24 | Dominantes non fonctionnelles et harmonie de couleur | 40 % | [Chaînes harmoniques](analysis/examples/harmonic-root-motion-chains.md) : parallélisme, absence d'arrivée immédiate | Comparer dominante déceptive, chaîne fonctionnelle, déplacement constant et absence de cible étayée. |
| H25 | Blues, harmonie de jazz non cadentielle et tournures idiomatiques | 20 % | Matière annoncée dans [HR-112](docs/courses/berklee/HR-112.md) ; mécanismes spécifiques non recensés | **Prochain lot** : identifier corpus et grille, fonctions I7/IV7/V7, blues mineur, substitutions et blue notes sans imposer la théorie classique. |
| H26 | Prolongation harmonique, hiérarchie et réduction | 20 % | Matière de [MUTH-251](docs/courses/mcgill/MUTH-251.md), primitives locales disponibles | Relier tensions, appuis, accords de passage et retours à plusieurs niveaux ; coordonner avec D05. |
| H27 | Ambiguïtés de graphie, symboles et confrontation MIDI/partition | 40 % | Concepts `harmony.notated_enharmonic_context`, `harmony.notated_guide_resolution` intégrés | Étendre les preuves de graphie à l'ensemble des trajectoires enrichies et chromatiques ; ne pas inventer de notation. |
| H28 | Analyse harmonique sur œuvres complètes et répertoire diversifié | 20 % | Rapports existants majoritairement ciblés sur des études pédagogiques | Exécuter le parcours intégré sur œuvres complètes disponibles, examiner faux positifs, abstentions et révisions contextuelles. |
| H29 | Convergence harmonique avec motifs, forme, rythme, contrepoint et mémoire | 60 % | [Mémoire harmonique](analysis/examples/memory-harmonic-execution.md), [réharmonisation](analysis/examples/reharmonization-execution.md) | Rendre les preuves complémentaires et conflits entre mécanismes explicites, sans score arbitraire ni duplication. |
| H30 | Réemploi de l'intelligence harmonique pour évaluer des réalisations | 40 % | Noyaux de relations réutilisables, dont [réharmonisation](analysis/examples/reharmonization-execution.md) | Exposer les conditions, alternatives et conséquences des relations communes ; pas de générateur de production sans autorisation. |

<!-- END D01 -->


## D02 — Contrepoint, polyphonie et conduite des voix

<!-- BEGIN D02 -->
_À compléter par l'agent responsable. Avancement : non évalué._

<!-- END D02 -->


## D03 — Motifs, développement thématique et transformations

<!-- BEGIN D03 -->
_À compléter par l'agent responsable. Avancement : non évalué._

<!-- END D03 -->


## D04 — Rythme, métrique, pulsation et temporalité

<!-- BEGIN D04 -->
_À compléter par l'agent responsable. Avancement : non évalué._

<!-- END D04 -->


## D05 — Forme, hiérarchie structurelle et réduction

<!-- BEGIN D05 -->
_À compléter par l'agent responsable. Avancement : non évalué._

<!-- END D05 -->


## D06 — Orchestration, instrumentation et texture

<!-- BEGIN D06 -->
_À compléter par l'agent responsable. Avancement : non évalué._

<!-- END D06 -->


## D07 — Acoustique, psychoacoustique et perception

<!-- BEGIN D07 -->
_À compléter par l'agent responsable. Avancement : non évalué._

<!-- END D07 -->


## D08 — Interprétation, expressivité, articulation et geste

<!-- BEGIN D08 -->
_À compléter par l'agent responsable. Avancement : non évalué._

<!-- END D08 -->


## D09 — Musique post-tonale, modale et contemporaine

<!-- BEGIN D09 -->
_À compléter par l'agent responsable. Avancement : non évalué._

<!-- END D09 -->


## D10 — Histoire, styles, cultures et traditions musicales

<!-- BEGIN D10 -->
_À compléter par l'agent responsable. Avancement : non évalué._

<!-- END D10 -->


## D11 — Voix, texte, prosodie et dramaturgie musicale

<!-- BEGIN D11 -->
_À compléter par l'agent responsable. Avancement : non évalué._

<!-- END D11 -->


## D12 — Mémoire, attentes et raisonnement musical transversal

<!-- BEGIN D12 -->
_À compléter par l'agent responsable. Avancement : non évalué._

<!-- END D12 -->
